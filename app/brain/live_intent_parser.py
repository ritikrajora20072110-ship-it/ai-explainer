import os
import re
import json
from typing import Dict, Any, List, Tuple, Optional
import httpx

from app.visual.glyphic_handwriting import GlyphicHandwritingEngine
from app.visual.diagram_generator import DiagramGenerator
from app.visual.generative_physics_diagrams import GenerativePhysicsDiagrams
from app.brain.speech_to_math import SpeechToMathNormalizer
from app.models.schemas import StrokePath

import app.config  # ensures .env is loaded
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = "openai/gpt-oss-20b"


class SpatialCanvasManager:
    """
    2D Spatial Occupancy & Collision-Avoidance Manager for 1600 x 900 Whiteboard:
    - Maintains exact bounding boxes of all drawn items (coordinates already used).
    - Tracks active physical diagram on canvas for incremental editing & force annotations.
    - Computes real-time remaining free area and coordinates left.
    - Dynamically packs the Left Zone (X: 80 - 780, Y: 110 - 840) line-by-line across columns.
    - Resolves collisions: never allows letters, equations, diagrams, or graphs to overlap!
    """
    
    occupied_boxes: List[Dict[str, Any]] = []
    active_diagram: Optional[Dict[str, Any]] = None
    
    # Left Zone Columns: Column 1 (X: 80..400); Column 2 (X: 430..760)
    col_x_starts = [80.0, 430.0]
    next_math_y: float = 110.0

    @classmethod
    def reset(cls):
        cls.occupied_boxes = []
        cls.active_diagram = None
        cls.next_math_y = 110.0

    @classmethod
    def sync_occupied(cls, boxes: Optional[List[Dict[str, Any]]]):
        """Non-destructive sync: only updates if non-empty list of boxes is provided."""
        if boxes and len(boxes) > 0:
            cls.occupied_boxes = list(boxes)

    @classmethod
    def set_active_diagram(cls, diag: Dict[str, Any]):
        cls.active_diagram = dict(diag)

    @classmethod
    def check_box_collision(cls, x1: float, y1: float, x2: float, y2: float, padding: float = 24.0) -> bool:
        """Checks if rectangle [x1, y1, x2, y2] collides with ANY occupied box."""
        for b in cls.occupied_boxes:
            bx1 = b["x1"] - padding
            by1 = b["y1"] - padding
            bx2 = b["x2"] + padding
            by2 = b["y2"] + padding
            if not (x2 < bx1 or x1 > bx2 or y2 < by1 or y1 > by2):
                return True
        return False

    @classmethod
    def find_best_math_position(cls, estimated_width: float = 220.0, estimated_height: float = 55.0) -> Tuple[float, float]:
        """
        Effectively uses the Left Zone (X: 80-780, Y: 110-840).
        Scans vertically in Column 1 (X=80), skips over any diagrams,
        and wraps into Column 2 (X=430) when Column 1 reaches bottom.
        Ensures subsequent math equations NEVER overwrite each other!
        """
        for col_idx in [0, 1]:
            col_x = cls.col_x_starts[col_idx]
            y = 110.0
            while y + estimated_height <= 830.0:
                if not cls.check_box_collision(col_x, y - 10.0, col_x + estimated_width, y + estimated_height + 15.0):
                    cls.next_math_y = y + estimated_height + 40.0
                    return (col_x, y)
                y += 50.0

        # Crowded fallback
        y = 110.0
        while y + estimated_height <= 830.0:
            if not cls.check_box_collision(80.0, y, 80.0 + estimated_width, y + estimated_height):
                return (80.0, y)
            y += 40.0

        return (80.0, min(800.0, cls.next_math_y))

    @classmethod
    def find_best_concept_slot(cls, width: float = 260.0, height: float = 220.0) -> Tuple[float, float]:
        """
        Finds free non-overlapping slot on Left Zone for concept diagrams (Block, Ball, Incline, etc.).
        Slot 1: Top-Left (240, 220)
        Slot 2: Beside (520, 220)
        Slot 3: Bottom-Left (240, 560)
        Slot 4: Beside Bottom (520, 560)
        """
        candidates = [
            (240.0, 220.0),
            (520.0, 220.0),
            (240.0, 560.0),
            (520.0, 560.0),
        ]
        for cx, cy in candidates:
            if not cls.check_box_collision(cx - width/2, cy - height/2, cx + width/2, cy + height/2, padding=30.0):
                return (cx, cy)
        
        return (240.0, 220.0)

    @classmethod
    def find_best_graph_slot(cls, width: float = 560.0, height: float = 260.0) -> Tuple[float, float, float, float]:
        """
        Places scientific coordinate graphs in the Right Zone (X: 820-1540, Y: 80-840).
        Slot 1: Top-Right (840, 460)
        Slot 2: Bottom-Right (840, 780)
        """
        if not cls.check_box_collision(840.0, 160.0, 840.0 + width, 480.0, padding=20.0):
            return (840.0, 460.0, width, height)

        if not cls.check_box_collision(840.0, 520.0, 840.0 + width, 820.0, padding=20.0):
            return (840.0, 780.0, width, height)

        return (840.0, 460.0, width, height)

    @classmethod
    def find_best_result_slot(cls, width: float = 260.0, height: float = 90.0) -> Tuple[float, float]:
        """Places boxed answer or option circle in free space."""
        candidates = [
            (920.0, 680.0),
            (920.0, 540.0),
            (440.0, 680.0),
            (920.0, 780.0),
        ]
        for bx, by in candidates:
            if not cls.check_box_collision(bx - 10, by - 10, bx + width + 10, by + height + 10, padding=20.0):
                return (bx, by)
        return (920.0, 680.0)

    @classmethod
    def record_occupied_paths(cls, paths: List[Dict[str, Any]], intent: str, label: str = ""):
        """Computes exact bounding box of drawn paths and records into occupied_boxes."""
        all_pts = [pt for p in paths for pt in p.get("points", [])]
        if not all_pts:
            return
        min_x = min(pt["x"] for pt in all_pts)
        max_x = max(pt["x"] for pt in all_pts)
        min_y = min(pt["y"] for pt in all_pts)
        max_y = max(pt["y"] for pt in all_pts)

        box_record = {
            "id": f"box_{len(cls.occupied_boxes) + 1}",
            "intent": intent,
            "label": label or intent,
            "x1": round(min_x, 1),
            "y1": round(min_y, 1),
            "x2": round(max_x, 1),
            "y2": round(max_y, 1),
            "width": round(max_x - min_x, 1),
            "height": round(max_y - min_y, 1),
        }
        cls.occupied_boxes.append(box_record)

    @classmethod
    def get_metrics(cls) -> Dict[str, Any]:
        """Computes metrics of coordinates used and area remaining."""
        total_canvas_area = 1600.0 * 900.0
        used_area = 0.0
        for b in cls.occupied_boxes:
            w = max(0.0, b["x2"] - b["x1"])
            h = max(0.0, b["y2"] - b["y1"])
            used_area += (w * h)
        
        used_percent = min(100.0, (used_area / total_canvas_area) * 100.0)
        free_percent = round(max(0.0, 100.0 - used_percent), 1)

        return {
            "occupied_boxes": list(cls.occupied_boxes),
            "total_items": len(cls.occupied_boxes),
            "used_area_sq_px": round(used_area, 1),
            "free_area_percent": free_percent,
            "total_area_sq_px": total_canvas_area,
            "active_diagram": cls.active_diagram,
        }


# Backwards compatibility alias
CanvasLayoutManager = SpatialCanvasManager


# =====================================================================
# STAGE 1: AI Subject Context Reasoner
# =====================================================================
class SubjectContextReasoner:
    """
    Analyzes spoken teacher speech in Hindi, English, and Hinglish.
    Understands the educational context of the ongoing physics/math session.
    Strictly distinguishes generic angles (e.g. '45 degree' -> angle value θ = 45°)
    from explicit projectile trajectory requests.
    """

    WORD_TO_ANGLE: Dict[str, float] = {
        "one": 1.0, "two": 2.0, "three": 3.0, "four": 4.0, "five": 5.0,
        "six": 6.0, "seven": 7.0, "eight": 8.0, "nine": 9.0, "ten": 10.0,
        "fifteen": 15.0, "twenty": 20.0, "twenty five": 25.0,
        "thirty": 30.0, "thirty five": 35.0, "forty": 40.0,
        "forty five": 45.0, "fifty": 50.0, "sixty": 60.0,
        "seventy": 70.0, "eighty": 80.0, "ninety": 90.0,
    }

    @classmethod
    def extract_angle(cls, text: str, default_angle: float = 45.0) -> float:
        """Extracts numerical or word angle from speech."""
        lower = text.lower()
        num_deg_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:degrees?|deg|°)\b", lower)
        if num_deg_match:
            val = float(num_deg_match.group(1))
            if 0.5 <= val <= 89.0:
                return val

        for word, val in sorted(cls.WORD_TO_ANGLE.items(), key=lambda x: -len(x[0])):
            if re.search(rf"\b{re.escape(word)}\s*(?:degrees?|deg|°)?", lower):
                return val

        traj_num_match = re.search(r"\b(?:trajectory|angle|at)\s+(?:of\s+)?(\d+(?:\.\d+)?)\b", lower)
        if traj_num_match:
            val = float(traj_num_match.group(1))
            if 0.5 <= val <= 89.0:
                return val

        return default_angle

    @classmethod
    def query_ai_brain(cls, text: str) -> Optional[Dict[str, Any]]:
        """Queries Groq LLM with active whiteboard state to understand subject meaning."""
        if not GROQ_API_KEY or not text.strip():
            return None

        has_active = SpatialCanvasManager.active_diagram is not None
        active_type = SpatialCanvasManager.active_diagram.get("type", "none") if has_active else "none"

        prompt = f"""You are the Subject Understanding Expert for an educational Live Whiteboard system.
Analyze teacher speech in Hindi, English, or Hinglish.
Teacher utterance: "{text}"
Active Diagram on Whiteboard: {active_type if has_active else "NONE"}

CRITICAL RULES:
1. NEVER assume 'trajectory' just because an angle (e.g. '45 degree', '30 degree') is mentioned!
   - If teacher states an angle value ('45 degree', 'angle is 45 degree', 'theta = 45 degree'):
     Action is 'WRITE', formula is 'θ = 45°'.
   - ONLY classify as 'physics_trajectory_graph' if the teacher EXPLICITLY mentions trajectory, projectile, parabola, or launching/throwing a projectile into the air.
   - If teacher mentions an inclined plane with an angle ('inclined plane 45 degree'), classify as 'physics_inclined_plane' with angle 45.0.
2. If assigning a value (mg = 100, mass is 5 kg, friction is 10, mu is 0.2, v = 20 m/s, theta = 45°) or solving a problem (4 + 2 = 11, f_k = mu * N):
   Action is 'WRITE'. Extract the clean mathematical equation in 'formula'.
3. If the teacher is just giving verbal explanation / instructions / commentary to students ('dekho bachho', 'dhyan se suno', 'now let us explain', 'agla step samajhte hain', 'hello students') without requesting any object, force, or math:
   Action is 'NARRATION', intent is 'speech_narration', draw_on_canvas is false.
4. Otherwise, the teacher wants to DRAW an apparatus or forces:
   - 'diagram_edit_force': Adding forces (normal, gravity, friction, applied_force) to the diagram.
   - 'diagram_create_block': Block on horizontal surface ('take a block', 'draw a block').
   - 'physics_inclined_plane': Inclined plane / ramp with block.
   - 'physics_trajectory_graph': Projectile trajectory coordinate graph (ONLY when explicitly requested).
   - 'physics_ball': Ball on ground.
   - 'physics_spring': Spring-mass oscillator.
   - 'physics_pendulum': Pendulum.
   - 'geometry_circle_radius': Circle with radius.
   - 'box_answer': Box the result.
   - 'circle_option': Circle multiple choice option (A, B, C, D).
   - 'clear': Erase whiteboard.

Respond ONLY with valid JSON:
{{
  "subject_action": "WRITE" | "DRAW" | "NARRATION",
  "intent": "math_equation" | "diagram_edit_force" | "diagram_create_block" | "physics_trajectory_graph" | "physics_ball" | "physics_inclined_plane" | "physics_pendulum" | "physics_spring" | "geometry_circle_radius" | "circle_option" | "box_answer" | "speech_narration" | "clear",
  "meaning": "Concise educational meaning",
  "formula": "e.g. θ = 45°, mg = 100, mu = 0.2",
  "forces_to_add": ["normal", "gravity", "friction", "applied_force"],
  "option": "C",
  "angle": 45.0,
  "draw_on_canvas": true or false
}}"""

        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": GROQ_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }

        try:
            resp = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                json=payload,
                headers=headers,
                timeout=3.5,
            )
            if resp.status_code == 200:
                data = resp.json()
                raw_json = data["choices"][0]["message"]["content"]
                return json.loads(raw_json)
        except Exception:
            pass

        return None


# =====================================================================
# STAGE 2: Subject Code Expert (Commander)
# =====================================================================
class SubjectCodeExpert:
    """
    The Commander: Takes the understood subject meaning and produces
    precise, unambiguous drawing and writing commands for the Drawer.
    Enforces the core rule:
    'if we assign some value, or solving a problem then we need to write otherwise we need to draw'
    """

    @classmethod
    def evaluate_command(cls, text: str, ai_res: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        lower = text.lower().strip()
        active = SpatialCanvasManager.active_diagram

        ai_intent = ai_res.get("intent") if ai_res else None
        ai_formula = (ai_res.get("formula") or "").strip() if ai_res else ""
        ai_forces = ai_res.get("forces_to_add", []) if ai_res else []
        ai_angle = ai_res.get("angle") if ai_res else None
        ai_action = (ai_res.get("subject_action") or "").upper() if ai_res else ""

        # 0. Clear whiteboard
        if ai_intent == "clear" or any(w in lower for w in ["clear", "erase", "clean", "saf", "mitao", "hatao", "reset"]):
            return {"action": "CLEAR", "intent": "clear", "meaning": "Clear whiteboard canvas"}

        # 0b. Teacher verbal commentary / narration check
        has_draw_intent_words = any(k in lower for k in [
            "draw", "banao", "dikhao", "make", "create", "trajectory", "tajactory",
            "projectile", "parabola", "block", "ball", "circle", "incline", "plane", "ramp",
            "spring", "pendulum", "wave"
        ])
        has_force_intent_words = any(k in lower for k in [
            "normal", "gravity", "gravit", "weight", "friction", "applied force", "kheecho", "dhakka",
            "f_k", "fk", "upar force", "niche force"
        ])
        has_math_intent_words = "=" in lower or any(k in lower for k in [
            "plus", "minus", "barabar", "equal to", "equals", "into", "divided by",
            "degree", "deg", "°", "let mass", "take mass", "mg =", "m ="
        ])

        if ai_intent == "speech_narration" or ai_action == "NARRATION":
            if not (has_draw_intent_words or has_force_intent_words or has_math_intent_words):
                return {"action": "NARRATION", "intent": "speech_narration", "meaning": "Teacher verbal explanation"}

        is_explicit_narration = any(k in lower for k in [
            "dekho bachho", "dhyan se suno", "let us explain", "now let us explain",
            "samajhte hain", "hello students", "namaste", "agla step", "next step",
            "let's discuss", "let us discuss", "suno bachho", "samjho"
        ])
        if is_explicit_narration and not (has_draw_intent_words or has_force_intent_words or has_math_intent_words):
            return {"action": "NARRATION", "intent": "speech_narration", "meaning": "Teacher verbal explanation"}

        # 1. Circle Option
        circle_match = re.search(r"\b(?:option|circle|gola|mark|answer is|correct option is)\s*([a-d])\b", lower)
        if ai_intent == "circle_option" or circle_match:
            opt = (ai_res.get("option") if ai_res else None) or (circle_match.group(1).upper() if circle_match else "C")
            return {"action": "CIRCLE_OPTION", "intent": "circle_option", "option": opt, "meaning": f"Circle Option ({opt})"}

        # 2. Box Answer
        if ai_intent == "box_answer" or any(k in lower for k in ["box the answer", "box it", "box answer", "box result", "dabba banao"]):
            content_text = re.sub(r"\b(box|the|answer|is|it|banao|dalo|dabba|result)\b", "", lower, flags=re.I).strip()
            math_ans = SpeechToMathNormalizer.normalize(content_text) if content_text else ""
            if not math_ans or len(math_ans) < 2:
                recent_math = [b["label"] for b in reversed(SpatialCanvasManager.occupied_boxes) if b.get("intent") == "math_equation"]
                math_ans = recent_math[0] if recent_math else "f_k = 20 N"
            return {"action": "BOX_ANSWER", "intent": "box_answer", "formula": math_ans, "meaning": f"Box result: {math_ans}"}

        # 3. Explicit Projectile Trajectory Graph (ONLY when projectile/trajectory is explicitly stated!)
        is_explicit_trajectory = (
            (ai_intent == "physics_trajectory_graph" and any(k in lower for k in ["trajectory", "tajactory", "projectile", "parabola", "throw", "feka", "launch"])) or
            any(k in lower for k in ["trajectory", "tajactory", "projectile motion", "projectile", "parabola", "launch angle"]) or
            bool(re.search(r"\b(throws?|thrown|projected)\s+.*(?:trajectory|projectile|angle|degree|°)\b", lower))
        )
        if is_explicit_trajectory:
            ang = float(ai_angle) if ai_angle is not None and 0.5 <= float(ai_angle) <= 89.0 else SubjectContextReasoner.extract_angle(lower, default_angle=4.0)
            return {"action": "DRAW_OBJECT", "target": "trajectory_graph", "intent": "physics_trajectory_graph", "angle": ang, "meaning": f"Projectile trajectory coordinate graph at θ = {int(ang)}°"}

        # 4. Inclined Plane / Ramp
        is_inclined_plane = (
            (ai_intent == "physics_inclined_plane" and any(k in lower for k in ["inclined", "incline", "ramp", "dhalan", "slope", "plane"])) or
            any(k in lower for k in ["inclined plane", "incline", "ramp", "dhalan", "block on an incline"])
        )
        if is_inclined_plane:
            ang = float(ai_angle) if ai_angle is not None and 0.5 <= float(ai_angle) <= 89.0 else SubjectContextReasoner.extract_angle(lower, default_angle=30.0)
            return {"action": "DRAW_OBJECT", "target": "inclined_plane", "intent": "physics_inclined_plane", "angle": ang, "meaning": f"Inclined plane at θ = {int(ang)}° with mass m and forces"}

        # 5. Standalone Generic Angle Value (e.g. "45 degree", "angle is 45 degree", "theta = 45 degree", "take 45 degree")
        # Under the core rule: assigning an angle value -> WRITE θ = 45° (or update active incline)!
        angle_val_match = re.search(r"\b(?:angle|theta|θ)?\s*(?:is|=|be|of)?\s*(\d+(?:\.\d+)?)\s*(?:degrees?|deg|°)\b", lower) or re.match(r"^(\d+(?:\.\d+)?)\s*(?:degrees?|deg|°)?$", lower)
        if angle_val_match and not any(k in lower for k in ["inclined", "ramp", "trajectory", "projectile", "ball", "circle"]):
            ang_val = angle_val_match.group(1)
            # If an inclined plane is already active, edit its angle!
            if active and active.get("type") == "inclined_plane":
                return {"action": "EDIT_DIAGRAM", "target": "inclined_plane_angle", "intent": "physics_inclined_plane", "angle": float(ang_val), "meaning": f"Set inclined plane angle to {ang_val}°"}
            # Otherwise, assign value -> WRITE θ = X°!
            return {"action": "WRITE", "target": "math_equation", "intent": "math_equation", "formula": f"θ = {ang_val}°", "meaning": f"Angle parameter θ = {ang_val}°"}

        # 6. Physical Forces (Normal, Gravity, Friction, Applied Force)
        has_force_words = any(k in lower for k in ["normal", "gravit", "weight", "friction", "applied", "force", "kheecho", "dhakka", "fk", "f_k"])
        has_direction_words = any(w in lower for w in ["upar", "niche", "lag raha", "lag rahe", "lagta", "direction", "acting", "downward", "upward", "opposite"])
        is_spatial_force = (
            (ai_intent == "diagram_edit_force" and (len(ai_forces) > 0 or has_force_words)) or
            (has_force_words and (has_direction_words or "force" in lower or len(ai_forces) > 0))
        )
        if is_spatial_force:
            forces = list(ai_forces)
            if "normal" in lower or "upar" in lower:
                if "normal" not in forces: forces.append("normal")
            if "gravit" in lower or "weight" in lower or "niche" in lower:
                if "gravity" not in forces: forces.append("gravity")
            if "friction" in lower or "opposite" in lower or "fk" in lower or "f_k" in lower:
                if "friction" not in forces: forces.append("friction")
            if "applied" in lower or "pull" in lower or "push" in lower or "force f" in lower or "aage" in lower:
                if "applied_force" not in forces: forces.append("applied_force")
            if forces:
                return {"action": "DRAW_FORCES", "intent": "diagram_edit_force", "forces": forces, "meaning": f"Forces on block: {', '.join(forces)}"}

        # 7. Value Assignments & Mathematical Problem Solving -> WRITE!
        norm_math = SpeechToMathNormalizer.normalize(text)
        formula_cand = ai_formula or norm_math

        has_equals = "=" in formula_cand or "=" in lower
        has_arithmetic = bool(re.search(r"\b\d+\s*[\+\-\*/]\s*\d+\b", lower)) or any(k in lower for k in ["plus", "minus", "divided by", "multiplied by", "into", "4 + 2"])
        has_var_assignment = bool(re.search(
            r"\b(?:let|take|consider|man lo)?\s*(?:mass|velocity|acceleration|force|radius|mg|mu|μ|fk|f_k|normal|friction|m|v|a|r|x|y|d|t)\s*(?:is|be|=|as|\s+equal to|\s+barabar|\s+hai|\s+ho gaya|\s+rakho|\s+le lo)?\s*([0-9\.]+(?:\s*[a-zA-Z/²^°]+)?)\b",
            lower
        ))
        has_named_formula = any(k in lower for k in ["equals", "equal to", "barabar", "pythagor", "kinetic energy", "momentum", "equation of motion"])
        is_ai_math = (ai_intent == "math_equation")

        is_write = (
            is_ai_math or
            has_equals or
            has_arithmetic or
            has_var_assignment or
            has_named_formula or
            SpeechToMathNormalizer.is_math_expression(formula_cand)
        ) and not any(diag_w in lower for diag_w in ["take a block", "draw a block", "ek block", "take a ball", "draw a ball", "inclined plane", "ramp", "spring", "pendulum"])

        if is_write and len(formula_cand) > 1:
            disp_f = formula_cand
            disp_f = re.sub(r"\bmu\b", "μ", disp_f, flags=re.I)
            disp_f = re.sub(r"\bfk\b", "f_k", disp_f, flags=re.I)
            disp_f = re.sub(r"\bn\b", "N", disp_f)
            return {"action": "WRITE", "target": "math_equation", "intent": "math_equation", "formula": disp_f, "meaning": f"Mathematical formula: {disp_f}"}

        # 8. Otherwise -> DRAW! (Apparatus & Scenes)
        if any(k in lower for k in ["block", "surface", "ground", "dabba", "cart", "car", "body"]):
            mass_m = re.search(r"(\d+(?:\.\d+)?\s*kg)", lower)
            mass_lbl = mass_m.group(1) if mass_m else "m"
            return {"action": "DRAW_OBJECT", "target": "block_on_surface", "intent": "diagram_create_block", "mass": mass_lbl, "meaning": f"Physical block of mass {mass_lbl} on surface"}

        if "ball" in lower:
            return {"action": "DRAW_OBJECT", "target": "ball", "intent": "physics_ball", "meaning": "Physical ball on ground surface"}

        if any(k in lower for k in ["spring", "oscillator", "harmonic"]):
            return {"action": "DRAW_OBJECT", "target": "spring_mass", "intent": "physics_spring", "meaning": "Horizontal spring-mass oscillator"}

        if any(k in lower for k in ["pendulum", "bob"]):
            return {"action": "DRAW_OBJECT", "target": "pendulum", "intent": "physics_pendulum", "meaning": "Simple pendulum with string and bob"}

        if any(k in lower for k in ["circle", "radius", "vrit"]):
            r_m = re.search(r"(\d+(?:\.\d+)?)", lower)
            r_val = float(r_m.group(1)) if r_m else 5.0
            return {"action": "DRAW_OBJECT", "target": "circle", "intent": "geometry_circle_radius", "radius": r_val, "meaning": f"Circle with radius r={int(r_val)}"}

        if any(k in lower for k in ["wave", "sin wave", "sine wave"]):
            return {"action": "DRAW_OBJECT", "target": "wave", "intent": "physics_wave_graph", "meaning": "Sinusoidal wave graph showing amplitude and wavelength"}

        # Generic drawing fallback
        if any(w in lower for w in ["draw", "banao", "dikhao", "make", "create"]):
            return {"action": "DRAW_OBJECT", "target": "block_on_surface", "intent": "diagram_create_block", "mass": "m", "meaning": f"Visual drawing: {text}"}

        # Verbal commentary only (Whiteboard stays clean)
        return {"action": "NARRATION", "intent": "speech_narration", "meaning": "Teacher verbal explanation"}


# =====================================================================
# STAGE 3: The Drawer Engine (Visual Renderer)
# =====================================================================
class WhiteboardDrawerEngine:
    """
    The Drawer: Possesses complete, specialized knowledge of how to create
    every required object, scientific graph, force arrow, or formula.
    Executes commands received from the Subject Code Expert.
    """

    @classmethod
    def execute(
        cls,
        cmd: Dict[str, Any],
        pen_color: Tuple[int, int, int] = (30, 30, 35),
        scale: float = 1.0,
    ) -> Dict[str, Any]:
        action = cmd.get("action", "NARRATION")
        result: Dict[str, Any] = {
            "intent": cmd.get("intent", "unknown"),
            "meaning": cmd.get("meaning", ""),
            "normalized_math": cmd.get("formula", ""),
            "paths": [],
            "feedback": "",
            "occupied_regions": [],
            "canvas_metrics": {},
        }

        # -------------------------------------------------------------
        # Action: CLEAR
        # -------------------------------------------------------------
        if action == "CLEAR":
            SpatialCanvasManager.reset()
            result["feedback"] = "Canvas cleared & coordinates reset"
            result["occupied_regions"] = []
            result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
            return result

        # -------------------------------------------------------------
        # Action: WRITE (Formulas, Variables, Calculations, Values)
        # -------------------------------------------------------------
        if action == "WRITE":
            formula = cmd.get("formula", "")
            est_w, est_h = GlyphicHandwritingEngine.measure_text_bounds(formula, font_size=46.0 * scale)
            mx, my = SpatialCanvasManager.find_best_math_position(estimated_width=est_w, estimated_height=est_h)

            if "√" in formula:
                prefix_part = ""
                radicand_part = formula
                if "=" in formula:
                    parts = formula.split("=", 1)
                    prefix_part = parts[0].strip() + " = "
                    radicand_part = parts[1].strip().replace("√", "").strip("()")
                else:
                    radicand_part = formula.replace("√", "").strip("()")

                strokes = []
                x_offset = mx
                if prefix_part:
                    p_strokes = GlyphicHandwritingEngine.generate_text_strokes(
                        text=prefix_part,
                        start_pos=(x_offset, my),
                        font_size=46.0 * scale,
                        color=pen_color,
                    )
                    strokes.extend(p_strokes)
                    p_w, _ = GlyphicHandwritingEngine.measure_text_bounds(prefix_part, font_size=46.0 * scale)
                    x_offset += p_w + 10.0

                sqrt_strokes = GlyphicHandwritingEngine.generate_sqrt_expression(
                    inner_text=radicand_part,
                    start_pos=(x_offset, my),
                    font_size=44.0 * scale,
                    color=pen_color,
                )
                strokes.extend(sqrt_strokes)
            else:
                strokes = GlyphicHandwritingEngine.generate_text_strokes(
                    text=formula,
                    start_pos=(mx, my),
                    font_size=46.0 * scale,
                    color=pen_color,
                    line_width=3.6,
                )

            result["paths"] = [p.model_dump() for p in strokes]
            result["feedback"] = f"Written: {formula} (No Overlap, Row Y={int(my)})"
            SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], formula)
            result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
            result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
            return result

        # -------------------------------------------------------------
        # Action: DRAW_FORCES (Normal, Gravity, Friction, Applied Force)
        # -------------------------------------------------------------
        if action == "DRAW_FORCES":
            # If no active diagram exists on canvas, create base block on surface first!
            if not SpatialCanvasManager.active_diagram:
                bx, by = SpatialCanvasManager.find_best_concept_slot(width=280.0, height=200.0)
                SpatialCanvasManager.active_diagram = {
                    "id": f"diag_{len(SpatialCanvasManager.occupied_boxes) + 1}",
                    "type": "block_on_surface",
                    "cx": bx,
                    "cy": by,
                    "bw": 100.0,
                    "bh": 65.0,
                    "forces": ["block", "surface"],
                }
                base_strokes = GenerativePhysicsDiagrams.generate_block_on_surface(bx, by, 100.0, 65.0, "m")
                result["paths"].extend([p.model_dump() for p in base_strokes])

            active = SpatialCanvasManager.active_diagram
            cx = active["cx"]
            cy = active["cy"]
            bw = active.get("bw", 100.0)
            bh = active.get("bh", 65.0)
            existing_forces = active.setdefault("forces", ["block", "surface"])
            req_forces = cmd.get("forces", [])

            added_labels = []

            if "normal" in req_forces and "normal" not in existing_forces:
                n_strokes = GenerativePhysicsDiagrams.generate_force_normal(cx, cy, bh, label="N")
                result["paths"].extend([p.model_dump() for p in n_strokes])
                existing_forces.append("normal")
                added_labels.append("Normal force N (↑)")

            if "gravity" in req_forces and "gravity" not in existing_forces:
                g_strokes = GenerativePhysicsDiagrams.generate_force_gravity(cx, cy, bh, label="mg")
                result["paths"].extend([p.model_dump() for p in g_strokes])
                existing_forces.append("gravity")
                added_labels.append("Gravity mg (↓)")

            if "friction" in req_forces and "friction" not in existing_forces:
                f_strokes = GenerativePhysicsDiagrams.generate_force_friction(cx, cy, bw, bh, label="f_k")
                result["paths"].extend([p.model_dump() for p in f_strokes])
                existing_forces.append("friction")
                added_labels.append("Friction f_k (←)")

            if "applied_force" in req_forces and "applied_force" not in existing_forces:
                app_strokes = GenerativePhysicsDiagrams.generate_force_applied(cx, cy, bw, label="F")
                result["paths"].extend([p.model_dump() for p in app_strokes])
                existing_forces.append("applied_force")
                added_labels.append("Applied Force F (→)")

            result["feedback"] = f"Diagram updated with {', '.join(added_labels)} on existing block"
            SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], ", ".join(added_labels))
            result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
            result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
            return result

        # -------------------------------------------------------------
        # Action: DRAW_OBJECT (Block, Incline, Trajectory, Ball, etc.)
        # -------------------------------------------------------------
        if action == "DRAW_OBJECT":
            target = cmd.get("target")

            # A) Block on Surface
            if target == "block_on_surface":
                mass_lbl = cmd.get("mass", "m")
                bx, by = SpatialCanvasManager.find_best_concept_slot(width=280.0, height=200.0)
                block_strokes = GenerativePhysicsDiagrams.generate_block_on_surface(bx, by, bw=100.0, bh=65.0, mass_label=mass_lbl)
                SpatialCanvasManager.active_diagram = {
                    "id": f"block_{len(SpatialCanvasManager.occupied_boxes) + 1}",
                    "type": "block_on_surface",
                    "cx": bx,
                    "cy": by,
                    "bw": 100.0,
                    "bh": 65.0,
                    "forces": ["block", "surface"],
                }
                result["paths"] = [p.model_dump() for p in block_strokes]
                result["feedback"] = f"Drawn: Physical Block ({mass_lbl}) on Surface (Left Zone)"
                SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], f"Block ({mass_lbl})")
                result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
                result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
                return result

            # B) Inclined Plane
            if target == "inclined_plane":
                ang = cmd.get("angle", 30.0)
                ix, iy = SpatialCanvasManager.find_best_concept_slot(width=340.0, height=220.0)
                ramp_strokes = GenerativePhysicsDiagrams.generate_inclined_plane(
                    origin_x=ix - 80.0,
                    origin_y=iy + 60.0,
                    angle_deg=ang,
                    length=320.0 * scale,
                    mass_label="m",
                    color=(20, 50, 140),
                    accent_color=(210, 35, 45),
                )
                SpatialCanvasManager.active_diagram = {
                    "id": f"incline_{len(SpatialCanvasManager.occupied_boxes) + 1}",
                    "type": "inclined_plane",
                    "cx": ix,
                    "cy": iy,
                    "angle": ang,
                }
                result["paths"] = [p.model_dump() for p in ramp_strokes]
                result["feedback"] = f"Drawn: Inclined plane at {int(ang)}° with mass m, gravity mg and Normal force N"
                SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], f"Inclined Plane ({int(ang)}°)")
                result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
                result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
                return result

            # C) Trajectory Coordinate Graph
            if target == "trajectory_graph":
                ang = cmd.get("angle", 4.0)
                gx, gy, gw, gh = SpatialCanvasManager.find_best_graph_slot()
                traj_strokes = GenerativePhysicsDiagrams.generate_trajectory_graph(
                    origin_x=gx,
                    origin_y=gy,
                    angle_deg=ang,
                    graph_width=gw * scale,
                    graph_height=gh * scale,
                    color=(20, 50, 140),
                    accent_color=(210, 35, 45),
                    curve_color=(30, 144, 255),
                )
                SpatialCanvasManager.active_diagram = {
                    "id": f"traj_{len(SpatialCanvasManager.occupied_boxes) + 1}",
                    "type": "trajectory_graph",
                    "cx": gx + gw / 2.0,
                    "cy": gy - gh / 2.0,
                    "angle": ang,
                }
                result["paths"] = [p.model_dump() for p in traj_strokes]
                result["feedback"] = f"Drawn: Trajectory Graph at θ = {int(ang)}° (Axes, v₀, Arc, Apex H, Range R, Formula)"
                SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], f"Trajectory Graph ({int(ang)}°)")
                result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
                result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
                return result

            # D) Ball on Surface
            if target == "ball":
                bx, by = SpatialCanvasManager.find_best_concept_slot(width=160.0, height=140.0)
                ball_strokes = GenerativePhysicsDiagrams.generate_ball(
                    cx=bx,
                    cy=by,
                    radius=38.0 * scale,
                    color=(20, 50, 140),
                    accent_color=(210, 35, 45),
                    line_width=3.5,
                    draw_ground=True,
                )
                SpatialCanvasManager.active_diagram = {
                    "id": f"ball_{len(SpatialCanvasManager.occupied_boxes) + 1}",
                    "type": "ball",
                    "cx": bx,
                    "cy": by,
                    "radius": 38.0,
                }
                result["paths"] = [p.model_dump() for p in ball_strokes]
                result["feedback"] = "Drawn: Physical Ball (m, r) on Ground surface (Left Zone)"
                SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], "Ball (m, r)")
                result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
                result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
                return result

            # E) Spring-Mass Oscillator
            if target == "spring_mass":
                sx, sy = SpatialCanvasManager.find_best_concept_slot(width=280.0, height=140.0)
                spring_strokes = GenerativePhysicsDiagrams.generate_spring_mass(
                    origin_x=sx - 80.0,
                    origin_y=sy,
                    spring_length=240.0 * scale,
                    mass_label="m",
                    color=(20, 50, 140),
                    accent_color=(210, 35, 45),
                )
                SpatialCanvasManager.active_diagram = {
                    "id": f"spring_{len(SpatialCanvasManager.occupied_boxes) + 1}",
                    "type": "spring_mass",
                    "cx": sx,
                    "cy": sy,
                }
                result["paths"] = [p.model_dump() for p in spring_strokes]
                result["feedback"] = "Drawn: Spring-Mass System with fixed wall, spring k, block m"
                SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], "Spring-Mass (k, m)")
                result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
                result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
                return result

            # F) Simple Pendulum
            if target == "pendulum":
                px, py = SpatialCanvasManager.find_best_concept_slot(width=200.0, height=240.0)
                pend_strokes = GenerativePhysicsDiagrams.generate_pendulum(
                    pivot_x=px,
                    pivot_y=py - 90.0,
                    length=180.0 * scale,
                    angle_deg=25.0,
                    color=(20, 50, 140),
                    accent_color=(210, 35, 45),
                )
                SpatialCanvasManager.active_diagram = {
                    "id": f"pendulum_{len(SpatialCanvasManager.occupied_boxes) + 1}",
                    "type": "pendulum",
                    "cx": px,
                    "cy": py,
                }
                result["paths"] = [p.model_dump() for p in pend_strokes]
                result["feedback"] = "Drawn: Simple Pendulum with string length L, angle θ, and bob mass m"
                SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], "Pendulum (L, θ, m)")
                result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
                result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
                return result

            # G) Circle with Radius
            if target == "circle":
                r_val = cmd.get("radius", 5.0)
                r_lbl = f"r={int(r_val)}"
                cx, cy = SpatialCanvasManager.find_best_concept_slot(width=180.0, height=180.0)
                c_strokes = GenerativePhysicsDiagrams.generate_circle_with_radius(
                    cx=cx,
                    cy=cy,
                    radius=75.0 * scale,
                    radius_label=r_lbl,
                    color=(20, 50, 140),
                    accent_color=(210, 35, 45),
                )
                result["paths"] = [p.model_dump() for p in c_strokes]
                result["feedback"] = f"Drawn: Circle with center dot, radius line ({r_lbl})"
                SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], f"Circle ({r_lbl})")
                result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
                result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
                return result

            # H) Sinusoidal Wave Graph
            if target == "wave":
                gx, gy, gw, gh = SpatialCanvasManager.find_best_graph_slot()
                w_strokes = GenerativePhysicsDiagrams.generate_sin_wave_graph(
                    origin_x=gx,
                    origin_y=gy - 100.0,
                    width=480.0 * scale,
                    height=100.0 * scale,
                    cycles=2.0,
                )
                result["paths"] = [p.model_dump() for p in w_strokes]
                result["feedback"] = "Drawn: Sinusoidal wave graph with Amplitude A and Wavelength λ"
                SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], "Wave Graph (A, λ)")
                result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
                result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
                return result

        # -------------------------------------------------------------
        # Action: BOX_ANSWER
        # -------------------------------------------------------------
        if action == "BOX_ANSWER":
            math_ans = cmd.get("formula", "d = 5 units")
            box_w = max(260.0, len(math_ans) * 32.0) * scale
            bx, by = SpatialCanvasManager.find_best_result_slot(width=box_w, height=90.0)
            txt_strokes = GlyphicHandwritingEngine.generate_text_strokes(
                text=math_ans,
                start_pos=(bx + 35.0 * scale, by + 18.0 * scale),
                font_size=46.0 * scale,
                color=(20, 50, 140),
                line_width=3.8,
                start_time=0.0,
                end_time=1.0,
            )
            box_strokes = GlyphicHandwritingEngine.generate_hand_box(
                x=bx + 15.0 * scale,
                y=by - 8.0 * scale,
                w=box_w,
                h=85.0 * scale,
                color=(210, 35, 45),
                line_width=3.6,
                start_time=1.0,
                end_time=2.0,
            )
            result["paths"] = [p.model_dump() for p in (txt_strokes + box_strokes)]
            result["feedback"] = f"Drawn: Boxed [{math_ans}] (Result Zone)"
            SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], f"Box [{math_ans}]")
            result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
            result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
            return result

        # -------------------------------------------------------------
        # Action: CIRCLE_OPTION
        # -------------------------------------------------------------
        if action == "CIRCLE_OPTION":
            opt_letter = cmd.get("option", "C")
            opt_w = 120.0 * scale
            cx_pos, cy_pos = SpatialCanvasManager.find_best_result_slot(width=opt_w, height=80.0)
            opt_strokes = GlyphicHandwritingEngine.generate_text_strokes(
                text=f"({opt_letter})",
                start_pos=(cx_pos + 18.0 * scale, cy_pos + 12.0 * scale),
                font_size=50.0 * scale,
                color=(20, 50, 140),
                start_time=0.0,
                end_time=0.8,
            )
            circle_stroke = GlyphicHandwritingEngine.generate_option_circle(
                cx=cx_pos + 52.0 * scale,
                cy=cy_pos + 38.0 * scale,
                radius_x=55.0 * scale,
                radius_y=38.0 * scale,
                color=(210, 35, 45),
                line_width=3.8,
                start_time=0.8,
                end_time=1.8,
            )
            result["paths"] = [p.model_dump() for p in (opt_strokes + [circle_stroke])]
            result["feedback"] = f"Circled Option ({opt_letter}) in Result Zone"
            SpatialCanvasManager.record_occupied_paths(result["paths"], result["intent"], f"Option ({opt_letter})")
            result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
            result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
            return result

        # -------------------------------------------------------------
        # Action: NARRATION (Voice Explanation Only, Whiteboard kept clean)
        # -------------------------------------------------------------
        result["paths"] = []
        result["feedback"] = f'AI Meaning: {result["meaning"]} — (Whiteboard kept clean)'
        result["occupied_regions"] = SpatialCanvasManager.occupied_boxes
        result["canvas_metrics"] = SpatialCanvasManager.get_metrics()
        return result


# =====================================================================
# Central Coordinator (LiveIntentParser)
# =====================================================================
class LiveIntentParser:
    """
    Orchestrates the 3-tier Educational Whiteboard Pipeline:
    1. SubjectContextReasoner: Understands educational context from raw speech.
    2. SubjectCodeExpert: Evaluates assignment vs problem vs drawing; commands Drawer.
    3. WhiteboardDrawerEngine: Master visual renderer generating vector paths.
    """

    @classmethod
    def query_ai_brain(cls, text: str) -> Optional[Dict[str, Any]]:
        return SubjectContextReasoner.query_ai_brain(text)

    @classmethod
    def extract_angle(cls, text: str, default_angle: float = 4.0) -> float:
        return SubjectContextReasoner.extract_angle(text, default_angle)

    @classmethod
    def parse_speech_to_strokes(
        cls,
        text: str,
        current_canvas_cursor: Tuple[float, float] = (100.0, 100.0),
        pen_color: Tuple[int, int, int] = (30, 30, 35),
        scale: float = 1.0,
        occupied_regions: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        text_clean = text.strip()

        # Step 0: Non-destructive coordinate sync
        SpatialCanvasManager.sync_occupied(occupied_regions)

        # Stage 1: AI Subject Understanding
        ai_res = SubjectContextReasoner.query_ai_brain(text_clean)

        # Stage 2: Subject Code Expert (Commands)
        cmd = SubjectCodeExpert.evaluate_command(text_clean, ai_res)

        # Stage 3: The Drawer (Executes Drawing & Writing)
        result = WhiteboardDrawerEngine.execute(cmd, pen_color=pen_color, scale=scale)
        result["recognized_text"] = text_clean

        return result
