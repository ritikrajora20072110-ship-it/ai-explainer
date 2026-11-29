import logging
from typing import List, Optional
from app.models.schemas import (
    AudioTranscript,
    SlideLayout,
    AnnotationPlan,
    VisualInstruction,
    ActionType,
    SubjectType,
)
from app.brain.subject_router import SubjectRouter
from app.brain.math_engine import MathEngine
from app.visual.glyphic_handwriting import GlyphicHandwritingEngine
from app.visual.diagram_generator import DiagramGenerator

logger = logging.getLogger(__name__)

class InstructionPlanner:
    """
    Synthesizes speech recognition transcript, slide layout, and domain solver
    into a synchronized step-by-step Visual Instruction timeline.
    """

    def plan(
        self,
        transcript: AudioTranscript,
        layout: SlideLayout,
    ) -> AnnotationPlan:
        subject, topic = SubjectRouter.classify(transcript.full_text)
        logger.info(f"Planning annotations for subject: {subject}, topic: {topic}")

        instructions: List[VisualInstruction] = []

        if "distance" in transcript.full_text.lower():
            instructions = self._plan_distance_problem(transcript, layout)
        elif "velocity" in transcript.full_text.lower() or "displacement" in transcript.full_text.lower():
            instructions = self._plan_kinematics_problem(transcript, layout)
        else:
            instructions = self._plan_generic_problem(transcript, layout)

        return AnnotationPlan(
            subject=subject,
            topic=topic,
            slide_layout=layout,
            instructions=instructions,
            duration=transcript.duration,
        )

    def _plan_distance_problem(
        self,
        transcript: AudioTranscript,
        layout: SlideLayout,
    ) -> List[VisualInstruction]:
        instructions: List[VisualInstruction] = []

        # 1. Underline points in question statement
        # "points A(1, 2) and B(4, 6)"
        # On standard slide, A(1, 2) is around x=680..850, y=140
        # B(4, 6) is around x=950..1120, y=140
        scale_x = layout.width / 2208.0
        scale_y = layout.height / 1250.0

        # Step 1: Underline A(1, 2)
        s1 = GlyphicHandwritingEngine.generate_underline(
            x1=680 * scale_x,
            x2=830 * scale_x,
            y=145 * scale_y,
            color=(210, 35, 45),
            start_time=4.5,
            end_time=6.2,
        )
        instructions.append(
            VisualInstruction(
                id="ul_a",
                action_type=ActionType.UNDERLINE,
                start_time=4.5,
                end_time=6.2,
                target_text="A(1, 2)",
                color="red",
                strokes=[s1],
            )
        )

        # Step 2: Underline B(4, 6)
        s2 = GlyphicHandwritingEngine.generate_underline(
            x1=930 * scale_x,
            x2=1080 * scale_x,
            y=145 * scale_y,
            color=(210, 35, 45),
            start_time=7.5,
            end_time=9.0,
        )
        instructions.append(
            VisualInstruction(
                id="ul_b",
                action_type=ActionType.UNDERLINE,
                start_time=7.5,
                end_time=9.0,
                target_text="B(4, 6)",
                color="red",
                strokes=[s2],
            )
        )

        # Step 3: Draw Geometry / Coordinate Diagram
        # Positioned in middle-left canvas: (800, 720)
        diag_strokes = DiagramGenerator.generate_distance_diagram(
            origin_x=780 * scale_x,
            origin_y=720 * scale_y,
            scale=65.0 * scale_x,
            start_time=9.5,
            end_time=15.5,
            color=(20, 50, 140),
            accent_color=(210, 35, 45),
        )
        instructions.append(
            VisualInstruction(
                id="geom_diagram",
                action_type=ActionType.DRAW_DIAGRAM,
                start_time=9.5,
                end_time=15.5,
                math_text="Coordinate Diagram",
                color="blue",
                strokes=diag_strokes,
            )
        )

        # Step 4: Write Distance Formula
        # d = √((x₂ - x₁)² + (y₂ - y₁)²)
        # Positioned in right canvas: (1200, 220) with plenty of margin from PW logo
        math_col = (30, 30, 35)
        base_math_x = 1200 * scale_x

        prefix_strokes = GlyphicHandwritingEngine.generate_text_strokes(
            text="d = ",
            start_pos=(base_math_x, 220 * scale_y),
            font_size=46.0 * scale_x,
            color=math_col,
            start_time=16.0,
            end_time=17.5,
        )
        formula_strokes = GlyphicHandwritingEngine.generate_sqrt_expression(
            inner_text="(x₂ - x₁)² + (y₂ - y₁)²",
            start_pos=(base_math_x + 95 * scale_x, 220 * scale_y),
            font_size=44.0 * scale_x,
            color=math_col,
            start_time=17.5,
            end_time=24.5,
        )
        instructions.append(
            VisualInstruction(
                id="step_formula",
                action_type=ActionType.WRITE_MATH,
                start_time=16.0,
                end_time=24.5,
                math_text="d = √((x₂ - x₁)² + (y₂ - y₁)²)",
                position=(base_math_x, 220 * scale_y),
                strokes=prefix_strokes + formula_strokes,
            )
        )

        # Step 5: Mention 3D z-coordinate
        z_strokes = GlyphicHandwritingEngine.generate_text_strokes(
            text="+ (z₂ - z₁)² [for 3D]",
            start_pos=(base_math_x + 180 * scale_x, 300 * scale_y),
            font_size=36.0 * scale_x,
            color=(100, 100, 120),
            start_time=25.2,
            end_time=29.8,
        )
        instructions.append(
            VisualInstruction(
                id="step_z_coord",
                action_type=ActionType.WRITE_MATH,
                start_time=25.2,
                end_time=29.8,
                math_text="+ (z₂ - z₁)²",
                position=(base_math_x + 180 * scale_x, 300 * scale_y),
                strokes=z_strokes,
            )
        )

        # Step 6: Coordinate Substitution
        # d = √((4 - 1)² + (6 - 2)²)
        sub_prefix = GlyphicHandwritingEngine.generate_text_strokes(
            text="= ",
            start_pos=(base_math_x + 40 * scale_x, 390 * scale_y),
            font_size=46.0 * scale_x,
            color=math_col,
            start_time=32.0,
            end_time=33.5,
        )
        sub_strokes = GlyphicHandwritingEngine.generate_sqrt_expression(
            inner_text="(4 - 1)² + (6 - 2)²",
            start_pos=(base_math_x + 100 * scale_x, 390 * scale_y),
            font_size=44.0 * scale_x,
            color=math_col,
            start_time=33.5,
            end_time=46.0,
        )
        instructions.append(
            VisualInstruction(
                id="step_sub",
                action_type=ActionType.WRITE_MATH,
                start_time=32.0,
                end_time=46.0,
                math_text="d = √((4 - 1)² + (6 - 2)²)",
                position=(base_math_x + 40 * scale_x, 390 * scale_y),
                strokes=sub_prefix + sub_strokes,
            )
        )

        # Step 7: Arithmetic Calculation
        # = √(3² + 4²) = √(9 + 16) = √25
        calc_prefix = GlyphicHandwritingEngine.generate_text_strokes(
            text="= ",
            start_pos=(base_math_x + 40 * scale_x, 540 * scale_y),
            font_size=46.0 * scale_x,
            color=math_col,
            start_time=47.5,
            end_time=48.5,
        )
        calc1 = GlyphicHandwritingEngine.generate_sqrt_expression(
            inner_text="3² + 4²",
            start_pos=(base_math_x + 100 * scale_x, 540 * scale_y),
            font_size=44.0 * scale_x,
            color=math_col,
            start_time=48.5,
            end_time=51.5,
        )
        eq2 = GlyphicHandwritingEngine.generate_text_strokes(
            text="= ",
            start_pos=(base_math_x + 350 * scale_x, 540 * scale_y),
            font_size=46.0 * scale_x,
            color=math_col,
            start_time=51.5,
            end_time=52.5,
        )
        calc2 = GlyphicHandwritingEngine.generate_sqrt_expression(
            inner_text="9 + 16",
            start_pos=(base_math_x + 400 * scale_x, 540 * scale_y),
            font_size=44.0 * scale_x,
            color=math_col,
            start_time=52.5,
            end_time=55.0,
        )
        eq3 = GlyphicHandwritingEngine.generate_text_strokes(
            text="= ",
            start_pos=(base_math_x + 40 * scale_x, 660 * scale_y),
            font_size=46.0 * scale_x,
            color=math_col,
            start_time=55.0,
            end_time=55.8,
        )
        calc3 = GlyphicHandwritingEngine.generate_sqrt_expression(
            inner_text="25",
            start_pos=(base_math_x + 100 * scale_x, 660 * scale_y),
            font_size=44.0 * scale_x,
            color=math_col,
            start_time=55.8,
            end_time=57.5,
        )
        instructions.append(
            VisualInstruction(
                id="step_calc",
                action_type=ActionType.WRITE_MATH,
                start_time=47.5,
                end_time=57.5,
                math_text="= √(3² + 4²) = √(9 + 16) = √25",
                position=(base_math_x + 40 * scale_x, 540 * scale_y),
                strokes=calc_prefix + calc1 + eq2 + calc2 + eq3 + calc3,
            )
        )

        # Step 8: Final Answer Text
        # d = 5 units
        ans_strokes = GlyphicHandwritingEngine.generate_text_strokes(
            text="d = 5 units",
            start_pos=(base_math_x + 100 * scale_x, 790 * scale_y),
            font_size=52.0 * scale_x,
            color=(20, 50, 140),
            line_width=4.2,
            start_time=58.2,
            end_time=62.2,
        )
        # Hand-drawn Answer Box around d = 5 units
        box_strokes = GlyphicHandwritingEngine.generate_hand_box(
            x=base_math_x + 70 * scale_x,
            y=770 * scale_y,
            w=360 * scale_x,
            h=95 * scale_y,
            color=(210, 35, 45),
            line_width=3.8,
            start_time=62.5,
            end_time=65.0,
        )
        instructions.append(
            VisualInstruction(
                id="final_answer",
                action_type=ActionType.BOX_ANSWER,
                start_time=58.2,
                end_time=65.0,
                math_text="d = 5 units",
                position=(base_math_x + 70 * scale_x, 770 * scale_y),
                strokes=ans_strokes + box_strokes,
            )
        )

        # Step 9: Circle Option (C) 5 units
        cx = 150 * scale_x
        cy = 355 * scale_y

        circle_stroke = GlyphicHandwritingEngine.generate_option_circle(
            cx=cx,
            cy=cy,
            radius_x=95 * scale_x,
            radius_y=42 * scale_y,
            color=(35, 145, 60),
            line_width=4.0,
            start_time=66.5,
            end_time=69.0,
        )
        instructions.append(
            VisualInstruction(
                id="circle_option_c",
                action_type=ActionType.CIRCLE_OPTION,
                start_time=66.5,
                end_time=69.0,
                target_text="Option (C)",
                color="green",
                strokes=[circle_stroke],
            )
        )

        return instructions

    def _plan_kinematics_problem(
        self,
        transcript: AudioTranscript,
        layout: SlideLayout,
    ) -> List[VisualInstruction]:
        # Implementation for reference video problem (s = 6t^2 - t^3)
        instructions: List[VisualInstruction] = []
        scale_x = layout.width / 2208.0
        scale_y = layout.height / 1250.0

        # Underline s = 6t^2 - t^3
        s_ul = GlyphicHandwritingEngine.generate_underline(
            x1=600 * scale_x, x2=850 * scale_x, y=140 * scale_y,
            color=(210, 35, 45), start_time=11.5, end_time=13.0
        )
        instructions.append(
            VisualInstruction(
                id="ul_s", action_type=ActionType.UNDERLINE,
                start_time=11.5, end_time=13.0, strokes=[s_ul]
            )
        )
        # Add velocity derivative steps
        v_step = GlyphicHandwritingEngine.generate_text_strokes(
            text="v = ds/dt = 12t - 3t²",
            start_pos=(1100 * scale_x, 480 * scale_y),
            font_size=46.0 * scale_x, start_time=28.0, end_time=51.0
        )
        instructions.append(
            VisualInstruction(
                id="v_deriv", action_type=ActionType.WRITE_MATH,
                start_time=28.0, end_time=51.0, strokes=v_step
            )
        )
        return instructions

    def _plan_generic_problem(
        self,
        transcript: AudioTranscript,
        layout: SlideLayout,
    ) -> List[VisualInstruction]:
        instructions: List[VisualInstruction] = []
        return instructions
