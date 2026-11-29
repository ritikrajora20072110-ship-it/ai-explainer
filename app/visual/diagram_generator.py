from typing import List, Tuple
import math
from app.models.schemas import StrokePath, StrokePoint
from app.visual.glyphic_handwriting import GlyphicHandwritingEngine

class DiagramGenerator:
    """
    Generates educational diagrams (coordinate axes, points, vectors,
    geometric shapes, right-angle triangles, connecting lines) as timed strokes.
    """

    @classmethod
    def generate_distance_diagram(
        cls,
        origin_x: float,
        origin_y: float,
        scale: float = 65.0,
        start_time: float = 2.0,
        end_time: float = 8.0,
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
    ) -> List[StrokePath]:
        """
        Draws a coordinate diagram for points A(1, 2) and B(4, 6):
        - Coordinate axes (X and Y with arrows)
        - Point A(1, 2) with dot and label
        - Point B(4, 6) with dot and label
        - Hypotenuse line segment connecting A and B
        - Dashed/solid right triangle with Delta x = 3 and Delta y = 4
        """
        paths: List[StrokePath] = []
        tot_time = end_time - start_time

        # 1. Coordinate Axes
        t_axes_end = start_time + tot_time * 0.25
        # Y axis (going up from origin)
        y_axis_len = 7.5 * scale
        x_axis_len = 6.5 * scale

        # Y axis
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=origin_x,
                y1=origin_y,
                x2=origin_x,
                y2=origin_y - y_axis_len,
                color=(120, 120, 130),
                line_width=2.5,
                start_time=start_time,
                end_time=start_time + tot_time * 0.12,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="Y",
                start_pos=(origin_x - 30, origin_y - y_axis_len - 15),
                font_size=28.0,
                color=(100, 100, 115),
                start_time=start_time + tot_time * 0.1,
                end_time=start_time + tot_time * 0.15,
            )
        )
        # X axis
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=origin_x,
                y1=origin_y,
                x2=origin_x + x_axis_len,
                y2=origin_y,
                color=(120, 120, 130),
                line_width=2.5,
                start_time=start_time + tot_time * 0.12,
                end_time=t_axes_end,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="X",
                start_pos=(origin_x + x_axis_len + 15, origin_y + 10),
                font_size=28.0,
                color=(100, 100, 115),
                start_time=t_axes_end - 0.3,
                end_time=t_axes_end,
            )
        )

        # Map point coordinates (A=(1,2), B=(4,6)) to screen
        ax = origin_x + 1.0 * scale
        ay = origin_y - 2.0 * scale

        bx = origin_x + 4.0 * scale
        by = origin_y - 6.0 * scale

        # 2. Point A and Point B (dots & labels)
        t_points_end = t_axes_end + tot_time * 0.35

        # Point A dot
        dot_a = [
            StrokePoint(x=ax - 3, y=ay - 3, progress=0.0),
            StrokePoint(x=ax + 3, y=ay + 3, progress=0.5),
            StrokePoint(x=ax, y=ay, progress=1.0),
        ]
        paths.append(StrokePath(points=dot_a, color=accent_color, width=6.0, start_time=t_axes_end, end_time=t_axes_end + 0.3))

        # Label A(1, 2)
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="A(1,2)",
                start_pos=(ax - 130, ay + 10),
                font_size=32.0,
                color=color,
                start_time=t_axes_end + 0.3,
                end_time=t_axes_end + 1.0,
            )
        )

        # Point B dot
        dot_b = [
            StrokePoint(x=bx - 3, y=by - 3, progress=0.0),
            StrokePoint(x=bx + 3, y=by + 3, progress=0.5),
            StrokePoint(x=bx, y=by, progress=1.0),
        ]
        paths.append(StrokePath(points=dot_b, color=accent_color, width=6.0, start_time=t_axes_end + 1.0, end_time=t_axes_end + 1.3))

        # Label B(4, 6)
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="B(4,6)",
                start_pos=(bx + 15, by - 15),
                font_size=32.0,
                color=color,
                start_time=t_axes_end + 1.3,
                end_time=t_points_end,
            )
        )

        # 3. Connecting Hypotenuse Line AB (distance d)
        t_line_end = t_points_end + tot_time * 0.2
        hypot = [
            StrokePoint(x=ax, y=ay, progress=0.0),
            StrokePoint(x=bx, y=by, progress=1.0),
        ]
        paths.append(
            StrokePath(
                points=hypot,
                color=accent_color,
                width=4.0,
                start_time=t_points_end,
                end_time=t_line_end,
            )
        )

        # Label d along hypotenuse
        mx = (ax + bx) / 2.0 - 30.0
        my = (ay + by) / 2.0 - 25.0
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="d",
                start_pos=(mx, my),
                font_size=40.0,
                color=accent_color,
                start_time=t_line_end,
                end_time=t_line_end + 0.5,
            )
        )

        # 4. Right triangle legs: Delta x and Delta y
        cx = bx
        cy = ay

        # Horizontal leg from A to C
        leg_x = [
            StrokePoint(x=ax, y=ay, progress=0.0),
            StrokePoint(x=cx, y=cy, progress=1.0),
        ]
        paths.append(
            StrokePath(
                points=leg_x,
                color=(100, 100, 110),
                width=2.5,
                start_time=t_line_end + 0.5,
                end_time=t_line_end + 0.9,
            )
        )

        # Vertical leg from C to B
        leg_y = [
            StrokePoint(x=cx, y=cy, progress=0.0),
            StrokePoint(x=bx, y=by, progress=1.0),
        ]
        paths.append(
            StrokePath(
                points=leg_y,
                color=(100, 100, 110),
                width=2.5,
                start_time=t_line_end + 0.9,
                end_time=end_time - 0.3,
            )
        )

        # Right angle mark at C
        ra_size = 14.0
        ra_mark = [
            StrokePoint(x=cx - ra_size, y=cy, progress=0.0),
            StrokePoint(x=cx - ra_size, y=cy - ra_size, progress=0.5),
            StrokePoint(x=cx, y=cy - ra_size, progress=1.0),
        ]
        paths.append(
            StrokePath(
                points=ra_mark,
                color=(100, 100, 110),
                width=2.0,
                start_time=end_time - 0.3,
                end_time=end_time,
            )
        )

        return paths
