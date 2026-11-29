from typing import List, Tuple, Optional
import math
from PIL import Image, ImageDraw
import numpy as np

from app.models.schemas import StrokePath, StrokePoint, AnnotationPlan

class CanvasRenderer:
    """
    Renders live whiteboard frames at any given timestamp t.
    Interpolates stroke progress, handles anti-aliased pen drawing,
    and renders progressive stylus movement.
    """

    def __init__(self, base_image: Image.Image):
        self.base_image = base_image.convert("RGB")
        self.width, self.height = self.base_image.size

    def render_frame(
        self,
        t: float,
        plan: AnnotationPlan,
        draw_stylus_indicator: bool = True,
    ) -> Image.Image:
        """
        Renders the canvas state at time t (in seconds).
        """
        # Copy base slide image
        frame = self.base_image.copy()
        draw = ImageDraw.Draw(frame)

        active_pen_pos: Optional[Tuple[float, float]] = None

        # Gather all stroke paths across instructions
        for instr in plan.instructions:
            for path in instr.strokes:
                if t < path.start_time:
                    continue

                if t >= path.end_time:
                    # Stroke fully drawn
                    self._draw_stroke_points(draw, path.points, path.color, path.width)
                else:
                    # Stroke partially drawn
                    progress = (t - path.start_time) / max(0.001, (path.end_time - path.start_time))
                    progress = max(0.0, min(1.0, progress))
                    active_pt = self._draw_partial_stroke(draw, path.points, path.color, path.width, progress)
                    if active_pt:
                        active_pen_pos = active_pt

        # Draw subtle digital pen / stylus tip at active writing head
        if draw_stylus_indicator and active_pen_pos is not None:
            px, py = active_pen_pos
            # Glowing red or blue stylus tip
            tip_r = 4.0
            draw.ellipse(
                [(px - tip_r, py - tip_r), (px + tip_r, py + tip_r)],
                fill=(230, 40, 40),
                outline=(255, 255, 255),
                width=1,
            )

        return frame

    def _draw_stroke_points(
        self,
        draw: ImageDraw.ImageDraw,
        points: List[StrokePoint],
        color: Tuple[int, int, int],
        width: float,
    ):
        if len(points) < 2:
            if len(points) == 1:
                p = points[0]
                r = width / 2.0
                draw.ellipse([(p.x - r, p.y - r), (p.x + r, p.y + r)], fill=color)
            return

        coords = [(p.x, p.y) for p in points]
        int_width = max(1, int(round(width)))
        draw.line(coords, fill=color, width=int_width, joint="curve")

        # Smooth joints & caps with circles
        r = width / 2.0
        for p in coords:
            draw.ellipse([(p[0] - r, p[1] - r), (p[0] + r, p[1] + r)], fill=color)

    def _draw_partial_stroke(
        self,
        draw: ImageDraw.ImageDraw,
        points: List[StrokePoint],
        color: Tuple[int, int, int],
        width: float,
        progress: float,
    ) -> Optional[Tuple[float, float]]:
        if not points:
            return None

        # Interpolate along stroke points by progress
        n_pts = len(points)
        if n_pts == 1:
            p = points[0]
            r = width / 2.0
            draw.ellipse([(p.x - r, p.y - r), (p.x + r, p.y + r)], fill=color)
            return (p.x, p.y)

        # Target point index / fraction
        float_idx = progress * (n_pts - 1)
        k = int(math.floor(float_idx))
        frac = float_idx - k

        drawn_pts = points[: k + 1]

        active_pt = (points[k].x, points[k].y)
        if k < n_pts - 1 and frac > 0.0:
            p0 = points[k]
            p1 = points[k + 1]
            interp_x = p0.x + frac * (p1.x - p0.x)
            interp_y = p0.y + frac * (p1.y - p0.y)
            interp_pt = StrokePoint(x=interp_x, y=interp_y, progress=progress)
            drawn_pts.append(interp_pt)
            active_pt = (interp_x, interp_y)

        self._draw_stroke_points(draw, drawn_pts, color, width)
        return active_pt
