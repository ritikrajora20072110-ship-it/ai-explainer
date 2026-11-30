import math
from typing import List, Tuple, Dict, Any, Optional
import numpy as np
try:
    from scipy.interpolate import splprep, splev
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False

from app.models.schemas import StrokePath, StrokePoint

class GlyphicHandwritingEngine:
    """
    Synthesizes authentic handwritten pen strokes and math expressions
    for whiteboard animations using parametric spline curves and ink dynamics.
    Full alphabet support (A-Z, a-z, 0-9, and math/Greek symbols).
    """

    # Higher fidelity control points for smooth handwritten strokes
    GLYPH_STROKES: Dict[str, List[List[Tuple[float, float]]]] = {
        # Digits
        "0": [[(0.5, 0.08), (0.22, 0.22), (0.16, 0.52), (0.24, 0.82), (0.5, 0.94), (0.76, 0.82), (0.84, 0.52), (0.76, 0.22), (0.5, 0.08)]],
        "1": [[(0.3, 0.24), (0.5, 0.08), (0.5, 0.94)], [(0.26, 0.94), (0.74, 0.94)]],
        "2": [[(0.18, 0.32), (0.28, 0.12), (0.52, 0.08), (0.74, 0.16), (0.82, 0.34), (0.72, 0.56), (0.22, 0.92), (0.84, 0.92)]],
        "3": [[(0.22, 0.16), (0.5, 0.1), (0.74, 0.18), (0.78, 0.36), (0.56, 0.48), (0.82, 0.62), (0.78, 0.84), (0.52, 0.94), (0.22, 0.88)]],
        "4": [[(0.68, 0.1), (0.18, 0.64), (0.88, 0.64)], [(0.68, 0.32), (0.68, 0.94)]],
        "5": [[(0.78, 0.12), (0.26, 0.12), (0.22, 0.48), (0.48, 0.44), (0.78, 0.54), (0.82, 0.78), (0.68, 0.94), (0.28, 0.92)]],
        "6": [[(0.72, 0.18), (0.42, 0.38), (0.2, 0.64), (0.24, 0.88), (0.52, 0.96), (0.8, 0.84), (0.8, 0.62), (0.54, 0.54), (0.24, 0.66)]],
        "7": [[(0.18, 0.14), (0.82, 0.14), (0.44, 0.94)]],
        "8": [[(0.5, 0.5), (0.28, 0.34), (0.34, 0.14), (0.5, 0.08), (0.68, 0.14), (0.72, 0.34), (0.5, 0.5), (0.24, 0.68), (0.28, 0.9), (0.5, 0.96), (0.74, 0.9), (0.76, 0.68), (0.5, 0.5)]],
        "9": [[(0.76, 0.44), (0.5, 0.54), (0.24, 0.42), (0.24, 0.22), (0.48, 0.08), (0.74, 0.16), (0.78, 0.46), (0.68, 0.8), (0.4, 0.96)]],

        # Lowercase letters (a-z)
        "a": [[(0.74, 0.48), (0.48, 0.4), (0.24, 0.54), (0.22, 0.78), (0.46, 0.92), (0.74, 0.82), (0.76, 0.38), (0.76, 0.94), (0.86, 0.96)]],
        "b": [[(0.24, 0.08), (0.24, 0.94)], [(0.24, 0.54), (0.48, 0.4), (0.76, 0.54), (0.76, 0.8), (0.52, 0.94), (0.24, 0.86)]],
        "c": [[(0.78, 0.48), (0.54, 0.38), (0.24, 0.56), (0.24, 0.8), (0.52, 0.94), (0.78, 0.84)]],
        "d": [[(0.74, 0.08), (0.74, 0.94), (0.84, 0.96)], [(0.74, 0.76), (0.5, 0.94), (0.24, 0.8), (0.22, 0.56), (0.48, 0.4), (0.74, 0.48)]],
        "e": [[(0.22, 0.68), (0.76, 0.68), (0.74, 0.48), (0.52, 0.38), (0.24, 0.54), (0.24, 0.8), (0.52, 0.94), (0.78, 0.86)]],
        "f": [[(0.68, 0.12), (0.46, 0.08), (0.36, 0.22), (0.36, 0.94)], [(0.22, 0.44), (0.64, 0.44)]],
        "g": [[(0.74, 0.48), (0.48, 0.4), (0.24, 0.54), (0.24, 0.78), (0.48, 0.92), (0.74, 0.82), (0.76, 0.42), (0.76, 1.18), (0.52, 1.34), (0.28, 1.24)]],
        "h": [[(0.24, 0.08), (0.24, 0.94)], [(0.24, 0.56), (0.48, 0.4), (0.74, 0.52), (0.74, 0.94)]],
        "i": [[(0.5, 0.42), (0.5, 0.94)], [(0.49, 0.22), (0.51, 0.24)]],
        "j": [[(0.62, 0.42), (0.62, 1.18), (0.42, 1.32), (0.22, 1.2)], [(0.61, 0.22), (0.63, 0.24)]],
        "k": [[(0.24, 0.08), (0.24, 0.94)], [(0.72, 0.42), (0.3, 0.68)], [(0.38, 0.62), (0.76, 0.94)]],
        "l": [[(0.48, 0.1), (0.48, 0.92), (0.62, 0.94)]],
        "m": [[(0.18, 0.44), (0.18, 0.94)], [(0.18, 0.58), (0.36, 0.42), (0.5, 0.52), (0.5, 0.94)], [(0.5, 0.58), (0.68, 0.42), (0.82, 0.52), (0.82, 0.94)]],
        "n": [[(0.24, 0.44), (0.24, 0.94)], [(0.24, 0.6), (0.46, 0.42), (0.74, 0.5), (0.74, 0.94)]],
        "o": [[(0.5, 0.4), (0.24, 0.54), (0.22, 0.78), (0.48, 0.94), (0.76, 0.8), (0.76, 0.54), (0.5, 0.4)]],
        "p": [[(0.24, 0.44), (0.24, 1.28)], [(0.24, 0.54), (0.48, 0.4), (0.76, 0.54), (0.76, 0.8), (0.52, 0.94), (0.24, 0.86)]],
        "q": [[(0.74, 0.44), (0.74, 1.28), (0.86, 1.18)], [(0.74, 0.76), (0.5, 0.94), (0.24, 0.8), (0.24, 0.56), (0.48, 0.4), (0.74, 0.48)]],
        "r": [[(0.26, 0.44), (0.26, 0.94)], [(0.26, 0.64), (0.48, 0.44), (0.74, 0.48)]],
        "s": [[(0.72, 0.48), (0.48, 0.4), (0.24, 0.52), (0.36, 0.66), (0.68, 0.74), (0.72, 0.86), (0.52, 0.94), (0.24, 0.88)]],
        "t": [[(0.46, 0.18), (0.46, 0.88), (0.64, 0.94)], [(0.22, 0.42), (0.72, 0.42)]],
        "u": [[(0.24, 0.44), (0.24, 0.8), (0.48, 0.94), (0.74, 0.82), (0.74, 0.44)], [(0.74, 0.74), (0.74, 0.94)]],
        "v": [[(0.22, 0.44), (0.5, 0.94), (0.78, 0.42)]],
        "w": [[(0.18, 0.44), (0.36, 0.94), (0.52, 0.54), (0.68, 0.94), (0.84, 0.42)]],
        "x": [[(0.22, 0.44), (0.78, 0.94)], [(0.76, 0.44), (0.24, 0.94)]],
        "y": [[(0.22, 0.44), (0.48, 0.82)], [(0.78, 0.44), (0.42, 1.02), (0.24, 1.22)]],
        "z": [[(0.22, 0.44), (0.78, 0.44), (0.24, 0.94), (0.8, 0.94)]],

        # Uppercase letters (A-Z)
        "A": [[(0.18, 0.94), (0.48, 0.1), (0.82, 0.94)], [(0.32, 0.62), (0.68, 0.62)]],
        "B": [[(0.24, 0.1), (0.24, 0.94)], [(0.24, 0.12), (0.64, 0.12), (0.76, 0.28), (0.66, 0.48), (0.24, 0.48)], [(0.24, 0.48), (0.7, 0.48), (0.82, 0.7), (0.68, 0.94), (0.24, 0.94)]],
        "C": [[(0.8, 0.28), (0.56, 0.1), (0.28, 0.32), (0.24, 0.68), (0.52, 0.94), (0.8, 0.78)]],
        "D": [[(0.24, 0.1), (0.24, 0.94)], [(0.24, 0.1), (0.56, 0.1), (0.8, 0.34), (0.8, 0.7), (0.56, 0.94), (0.24, 0.94)]],
        "E": [[(0.24, 0.1), (0.24, 0.94)], [(0.24, 0.12), (0.76, 0.12)], [(0.24, 0.52), (0.66, 0.52)], [(0.24, 0.92), (0.78, 0.92)]],
        "F": [[(0.24, 0.1), (0.24, 0.94)], [(0.24, 0.12), (0.78, 0.12)], [(0.24, 0.52), (0.68, 0.52)]],
        "G": [[(0.8, 0.26), (0.54, 0.1), (0.26, 0.32), (0.24, 0.7), (0.52, 0.94), (0.78, 0.8), (0.78, 0.56), (0.52, 0.56)]],
        "H": [[(0.24, 0.1), (0.24, 0.94)], [(0.76, 0.1), (0.76, 0.94)], [(0.24, 0.52), (0.76, 0.52)]],
        "I": [[(0.3, 0.1), (0.7, 0.1)], [(0.5, 0.1), (0.5, 0.94)], [(0.3, 0.94), (0.7, 0.94)]],
        "J": [[(0.3, 0.1), (0.74, 0.1)], [(0.62, 0.1), (0.62, 0.76), (0.48, 0.94), (0.24, 0.8)]],
        "K": [[(0.24, 0.1), (0.24, 0.94)], [(0.76, 0.16), (0.3, 0.56)], [(0.42, 0.48), (0.8, 0.94)]],
        "L": [[(0.26, 0.1), (0.26, 0.94), (0.78, 0.94)]],
        "M": [[(0.2, 0.94), (0.2, 0.1), (0.5, 0.62), (0.8, 0.1), (0.8, 0.94)]],
        "N": [[(0.24, 0.94), (0.24, 0.1), (0.76, 0.94), (0.76, 0.1)]],
        "O": [[(0.5, 0.08), (0.22, 0.24), (0.2, 0.72), (0.5, 0.94), (0.8, 0.72), (0.78, 0.24), (0.5, 0.08)]],
        "P": [[(0.24, 0.1), (0.24, 0.94)], [(0.24, 0.12), (0.62, 0.12), (0.78, 0.28), (0.66, 0.54), (0.24, 0.54)]],
        "Q": [[(0.5, 0.08), (0.22, 0.24), (0.2, 0.72), (0.5, 0.94), (0.8, 0.72), (0.78, 0.24), (0.5, 0.08)], [(0.54, 0.66), (0.82, 0.96)]],
        "R": [[(0.24, 0.1), (0.24, 0.94)], [(0.24, 0.12), (0.62, 0.12), (0.78, 0.28), (0.66, 0.54), (0.24, 0.54)], [(0.54, 0.54), (0.8, 0.94)]],
        "S": [[(0.76, 0.24), (0.54, 0.1), (0.28, 0.24), (0.34, 0.46), (0.72, 0.58), (0.74, 0.78), (0.52, 0.94), (0.24, 0.82)]],
        "T": [[(0.18, 0.12), (0.82, 0.12)], [(0.5, 0.12), (0.5, 0.94)]],
        "U": [[(0.24, 0.12), (0.24, 0.72), (0.5, 0.94), (0.76, 0.72), (0.76, 0.12)]],
        "V": [[(0.2, 0.12), (0.5, 0.94), (0.8, 0.12)]],
        "W": [[(0.16, 0.12), (0.34, 0.94), (0.5, 0.46), (0.66, 0.94), (0.84, 0.12)]],
        "X": [[(0.2, 0.14), (0.8, 0.92)], [(0.8, 0.14), (0.2, 0.92)]],
        "Y": [[(0.2, 0.14), (0.5, 0.54), (0.5, 0.94)], [(0.8, 0.14), (0.5, 0.54)]],
        "Z": [[(0.22, 0.14), (0.78, 0.14), (0.24, 0.92), (0.8, 0.92)]],

        # Math and Punctuation Symbols
        "=": [[(0.18, 0.44), (0.82, 0.44)], [(0.18, 0.62), (0.82, 0.62)]],
        "+": [[(0.18, 0.52), (0.82, 0.52)], [(0.5, 0.22), (0.5, 0.82)]],
        "-": [[(0.18, 0.52), (0.82, 0.52)]],
        "×": [[(0.22, 0.32), (0.78, 0.72)], [(0.78, 0.32), (0.22, 0.72)]],
        "·": [[(0.48, 0.52), (0.52, 0.52)]],
        "*": [[(0.22, 0.32), (0.78, 0.72)], [(0.78, 0.32), (0.22, 0.72)], [(0.5, 0.24), (0.5, 0.8)]],
        "/": [[(0.22, 0.94), (0.78, 0.08)]],
        "(": [[(0.72, 0.08), (0.44, 0.28), (0.3, 0.52), (0.44, 0.76), (0.72, 0.94)]],
        ")": [[(0.28, 0.08), (0.56, 0.28), (0.7, 0.52), (0.56, 0.76), (0.28, 0.94)]],
        "[": [[(0.68, 0.1), (0.32, 0.1), (0.32, 0.94), (0.68, 0.94)]],
        "]": [[(0.32, 0.1), (0.68, 0.1), (0.68, 0.94), (0.32, 0.94)]],
        ",": [[(0.5, 0.82), (0.46, 0.92), (0.36, 1.04)]],
        ".": [[(0.48, 0.86), (0.52, 0.88)]],
        ":": [[(0.49, 0.38), (0.51, 0.38)], [(0.49, 0.74), (0.51, 0.74)]],
        "°": [[(0.42, 0.14), (0.34, 0.22), (0.42, 0.3), (0.5, 0.22), (0.42, 0.14)]],
        "θ": [[(0.5, 0.1), (0.26, 0.3), (0.26, 0.74), (0.5, 0.94), (0.74, 0.74), (0.74, 0.3), (0.5, 0.1)], [(0.26, 0.52), (0.74, 0.52)]],
        "π": [[(0.2, 0.36), (0.8, 0.36)], [(0.38, 0.36), (0.34, 0.94)], [(0.66, 0.36), (0.7, 0.94)]],
        "λ": [[(0.34, 0.16), (0.74, 0.94)], [(0.56, 0.56), (0.24, 0.94)]],
        "Δ": [[(0.5, 0.1), (0.2, 0.94), (0.8, 0.94), (0.5, 0.1)]],
    }

    # Proportional character width multiplier
    CHAR_WIDTHS: Dict[str, float] = {
        "i": 0.35, "l": 0.35, "I": 0.42, "j": 0.4,
        "m": 0.85, "w": 0.85, "M": 0.92, "W": 0.95,
        "f": 0.45, "t": 0.45, "r": 0.48, "1": 0.48,
        "(": 0.38, ")": 0.38, "[": 0.38, "]": 0.38,
        ",": 0.28, ".": 0.28, ":": 0.28, " ": 0.4,
        "=": 0.65, "+": 0.65, "-": 0.55, "×": 0.6,
        "A": 0.72, "B": 0.68, "C": 0.68, "D": 0.7, "E": 0.65, "F": 0.62,
        "G": 0.72, "H": 0.72, "J": 0.55, "K": 0.68, "L": 0.6, "N": 0.72,
        "O": 0.72, "P": 0.65, "Q": 0.74, "R": 0.7, "S": 0.65, "T": 0.62,
        "U": 0.7, "V": 0.68, "X": 0.68, "Y": 0.66, "Z": 0.65,
    }

    @classmethod
    def get_char_width(cls, char: str, font_size: float) -> float:
        """Computes proportional advance width for a character."""
        mult = cls.CHAR_WIDTHS.get(char, 0.6)
        return font_size * mult

    @classmethod
    def measure_text_bounds(cls, text: str, font_size: float = 48.0) -> Tuple[float, float]:
        """Calculates total pixel width and height of a string."""
        total_w = 0.0
        for c in text:
            total_w += cls.get_char_width(c, font_size)
        return (max(40.0, total_w), font_size * 1.2)

    @classmethod
    def _smooth_spline(cls, points: List[Tuple[float, float]], num_points: int = 24) -> List[Tuple[float, float]]:
        if len(points) < 3:
            return points
        pts = np.array(points)
        # Remove consecutive duplicate points
        diff = np.diff(pts, axis=0)
        mask = np.any(diff != 0, axis=1)
        pts = np.vstack([pts[0], pts[1:][mask]])
        if len(pts) < 3:
            return points

        if HAS_SCIPY:
            k_val = min(2, len(pts) - 1)
            try:
                tck, u = splprep([pts[:, 0], pts[:, 1]], k=k_val, s=0.002)
                u_fine = np.linspace(0, 1, num_points)
                x_fine, y_fine = splev(u_fine, tck)
                return list(zip(x_fine, y_fine))
            except Exception:
                pass

        # Pure Python smooth spline subdivision (Chaikin algorithm)
        p = [(float(pt[0]), float(pt[1])) for pt in pts]
        for _ in range(2):
            new_p = [p[0]]
            for i in range(len(p) - 1):
                p0 = p[i]
                p1 = p[i + 1]
                q = (0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1])
                r = (0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1])
                new_p.append(q)
                new_p.append(r)
            new_p.append(p[-1])
            p = new_p
        return p

    @classmethod
    def _compute_length(cls, pts: List[Tuple[float, float]]) -> float:
        length = 0.0
        for i in range(1, len(pts)):
            length += math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        return length

    @classmethod
    def generate_text_strokes(
        cls,
        text: str,
        start_pos: Tuple[float, float],
        font_size: float = 48.0,
        color: Tuple[int, int, int] = (30, 30, 35),
        line_width: float = 3.5,
        start_time: float = 0.0,
        end_time: float = 1.0,
        slant_deg: float = 5.0,
    ) -> List[StrokePath]:
        paths: List[StrokePath] = []
        cur_x, cur_y = start_pos
        slant_rad = math.radians(slant_deg)

        chars = list(text)
        total_chars = max(1, len(chars))
        time_per_char = (end_time - start_time) / total_chars

        for idx, char in enumerate(chars):
            t_char_start = start_time + idx * time_per_char
            t_char_end = t_char_start + time_per_char

            is_superscript = False
            glyph_key = char
            c_size = font_size
            y_offset = 0.0

            # Superscripts / Subscripts
            if char in ["²", "^2"] or (char == "2" and idx > 0 and chars[idx - 1] in [")", "x", "y", "z", "t", "s", "c"]):
                glyph_key = "2"
                is_superscript = True
                c_size = font_size * 0.55
                y_offset = -font_size * 0.45
            elif char in ["³", "^3"]:
                glyph_key = "3"
                is_superscript = True
                c_size = font_size * 0.55
                y_offset = -font_size * 0.45
            elif char == "₁" or (char == "1" and idx > 0 and chars[idx - 1] in ["x", "y", "z", "m"]):
                glyph_key = "1"
                c_size = font_size * 0.55
                y_offset = font_size * 0.25
            elif char == "₂" or (char == "2" and idx > 0 and chars[idx - 1] in ["x", "y", "z", "m"]):
                glyph_key = "2"
                c_size = font_size * 0.55
                y_offset = font_size * 0.25

            if char == " ":
                cur_x += cls.get_char_width(" ", font_size)
                continue

            # Check primary glyph or case-insensitive fallback
            if glyph_key not in cls.GLYPH_STROKES:
                if glyph_key.lower() in cls.GLYPH_STROKES:
                    glyph_key = glyph_key.lower()
                elif glyph_key.upper() in cls.GLYPH_STROKES:
                    glyph_key = glyph_key.upper()

            char_adv = cls.get_char_width(char, c_size)

            if glyph_key in cls.GLYPH_STROKES:
                strokes_raw = cls.GLYPH_STROKES[glyph_key]
                n_strokes = len(strokes_raw)
                t_sub = (t_char_end - t_char_start) / max(1, n_strokes)

                for s_i, stroke_def in enumerate(strokes_raw):
                    smooth_pts = cls._smooth_spline(stroke_def, num_points=max(10, len(stroke_def) * 4))
                    tot_len = cls._compute_length(smooth_pts)

                    pts: List[StrokePoint] = []
                    cum_len = 0.0
                    for p_i, (nx, ny) in enumerate(smooth_pts):
                        x_slanted = nx + (1.0 - ny) * math.tan(slant_rad) * 0.35
                        px = cur_x + x_slanted * c_size
                        py = cur_y + ny * c_size + y_offset

                        if p_i > 0:
                            prev_nx, prev_ny = smooth_pts[p_i - 1]
                            cum_len += math.hypot(nx - prev_nx, ny - prev_ny)

                        prog = (cum_len / tot_len) if tot_len > 0 else 1.0
                        pts.append(StrokePoint(x=px, y=py, pressure=1.0, progress=prog))

                    paths.append(
                        StrokePath(
                            points=pts,
                            color=color,
                            width=line_width * (0.85 if is_superscript else 1.0),
                            start_time=t_char_start + s_i * t_sub,
                            end_time=t_char_start + (s_i + 1) * t_sub,
                        )
                    )
            elif char != "√":
                # Fallback simple line marker for unknown symbol
                pts = [
                    StrokePoint(x=cur_x + char_adv * 0.2, y=cur_y + c_size * 0.8, progress=0.0),
                    StrokePoint(x=cur_x + char_adv * 0.8, y=cur_y + c_size * 0.8, progress=1.0),
                ]
                paths.append(StrokePath(points=pts, color=color, width=line_width, start_time=t_char_start, end_time=t_char_end))

            cur_x += char_adv + 3.0 # Proportional advance + tiny kerning

        return paths

    @classmethod
    def generate_sqrt_expression(
        cls,
        inner_text: str,
        start_pos: Tuple[float, float],
        font_size: float = 48.0,
        color: Tuple[int, int, int] = (30, 30, 35),
        line_width: float = 3.5,
        start_time: float = 0.0,
        end_time: float = 2.0,
    ) -> List[StrokePath]:
        paths: List[StrokePath] = []
        x0, y0 = start_pos
        root_w = font_size * 0.55
        root_h = font_size * 1.35

        t_root = start_time + (end_time - start_time) * 0.22
        t_inner_end = start_time + (end_time - start_time) * 0.88

        # Radical symbol √
        root_pts = [
            StrokePoint(x=x0, y=y0 + root_h * 0.58, progress=0.0),
            StrokePoint(x=x0 + root_w * 0.35, y=y0 + root_h * 0.88, progress=0.3),
            StrokePoint(x=x0 + root_w * 0.75, y=y0 - root_h * 0.08, progress=1.0),
        ]
        paths.append(
            StrokePath(
                points=root_pts,
                color=color,
                width=line_width * 1.15,
                start_time=start_time,
                end_time=t_root,
            )
        )

        inner_x = x0 + root_w * 0.95
        inner_y = y0 + root_h * 0.15
        inner_strokes = cls.generate_text_strokes(
            text=inner_text,
            start_pos=(inner_x, inner_y),
            font_size=font_size,
            color=color,
            line_width=line_width,
            start_time=t_root,
            end_time=t_inner_end,
        )
        paths.extend(inner_strokes)

        inner_width, _ = cls.measure_text_bounds(inner_text, font_size)
        total_w = inner_width + root_w * 0.5

        # Top vinculum horizontal overline bar
        vinculum_pts = [
            StrokePoint(x=x0 + root_w * 0.75, y=y0 - root_h * 0.08, progress=0.0),
            StrokePoint(x=x0 + root_w * 0.75 + total_w + 12.0, y=y0 - root_h * 0.08, progress=1.0),
        ]
        paths.append(
            StrokePath(
                points=vinculum_pts,
                color=color,
                width=line_width * 1.05,
                start_time=t_inner_end,
                end_time=end_time,
            )
        )

        return paths

    @classmethod
    def generate_hand_box(
        cls,
        x: float,
        y: float,
        w: float,
        h: float,
        color: Tuple[int, int, int] = (210, 35, 45),
        line_width: float = 3.6,
        start_time: float = 0.0,
        end_time: float = 1.0,
    ) -> List[StrokePath]:
        """Draws an organic hand-drawn rectangular box around a solution."""
        paths: List[StrokePath] = []
        p1 = (x, y)
        p2 = (x + w, y + 2.0)
        p3 = (x + w - 2.0, y + h)
        p4 = (x + 1.0, y + h - 1.0)

        box_ctrl = [p1, p2, p3, p4, (x - 3.0, y + 4.0)]
        smooth_box = cls._smooth_spline(box_ctrl, num_points=40)
        tot_len = cls._compute_length(smooth_box)

        pts: List[StrokePoint] = []
        cum_len = 0.0
        for i, (bx, by) in enumerate(smooth_box):
            if i > 0:
                cum_len += math.hypot(bx - smooth_box[i - 1][0], by - smooth_box[i - 1][1])
            prog = (cum_len / tot_len) if tot_len > 0 else 1.0
            pts.append(StrokePoint(x=bx, y=by, pressure=1.0, progress=prog))

        paths.append(
            StrokePath(
                points=pts,
                color=color,
                width=line_width,
                start_time=start_time,
                end_time=end_time,
            )
        )
        return paths

    @classmethod
    def generate_option_circle(
        cls,
        cx: float,
        cy: float,
        radius_x: float = 65.0,
        radius_y: float = 40.0,
        color: Tuple[int, int, int] = (35, 145, 60),
        line_width: float = 4.0,
        start_time: float = 0.0,
        end_time: float = 1.0,
    ) -> StrokePath:
        """Draws an authentic hand-drawn loop circling an answer option."""
        n_pts = 36
        pts: List[StrokePoint] = []
        for i in range(n_pts + 1):
            t = i / float(n_pts)
            theta = t * (2.0 * math.pi + 0.35)
            r_wobble_x = radius_x * (1.0 + 0.06 * math.sin(theta * 3))
            r_wobble_y = radius_y * (1.0 + 0.05 * math.cos(theta * 2))
            px = cx + r_wobble_x * math.cos(theta)
            py = cy + r_wobble_y * math.sin(theta)
            pts.append(StrokePoint(x=px, y=py, pressure=1.0, progress=t))

        return StrokePath(
            points=pts,
            color=color,
            width=line_width,
            start_time=start_time,
            end_time=end_time,
        )

    @classmethod
    def generate_underline(
        cls,
        x1: float,
        x2: float,
        y: float,
        color: Tuple[int, int, int] = (210, 35, 45),
        line_width: float = 4.0,
        start_time: float = 0.0,
        end_time: float = 1.0,
    ) -> StrokePath:
        """Generates an organic handwritten underline stroke with a slight wave."""
        n_pts = 24
        pts: List[StrokePoint] = []
        for i in range(n_pts + 1):
            t = i / float(n_pts)
            px = x1 + t * (x2 - x1)
            py = y + 1.8 * math.sin(t * math.pi)
            pts.append(StrokePoint(x=px, y=py, pressure=1.0, progress=t))

        return StrokePath(
            points=pts,
            color=color,
            width=line_width,
            start_time=start_time,
            end_time=end_time,
        )

    @classmethod
    def generate_arrow(
        cls,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: Tuple[int, int, int] = (20, 50, 140),
        line_width: float = 3.0,
        arrow_head_size: float = 14.0,
        start_time: float = 0.0,
        end_time: float = 0.5,
    ) -> List[StrokePath]:
        """Draws a clean directional vector arrow with arrowhead."""
        paths: List[StrokePath] = []
        t_shaft_end = start_time + (end_time - start_time) * 0.75

        shaft_pts = [
            StrokePoint(x=x1, y=y1, progress=0.0),
            StrokePoint(x=x2, y=y2, progress=1.0),
        ]
        paths.append(StrokePath(points=shaft_pts, color=color, width=line_width, start_time=start_time, end_time=t_shaft_end))

        angle = math.atan2(y2 - y1, x2 - x1)
        head_angle = math.radians(28.0)

        h1_x = x2 - arrow_head_size * math.cos(angle - head_angle)
        h1_y = y2 - arrow_head_size * math.sin(angle - head_angle)
        h2_x = x2 - arrow_head_size * math.cos(angle + head_angle)
        h2_y = y2 - arrow_head_size * math.sin(angle + head_angle)

        head_pts = [
            StrokePoint(x=h1_x, y=h1_y, progress=0.0),
            StrokePoint(x=x2, y=y2, progress=0.5),
            StrokePoint(x=h2_x, y=h2_y, progress=1.0),
        ]
        paths.append(StrokePath(points=head_pts, color=color, width=line_width, start_time=t_shaft_end, end_time=end_time))

        return paths
