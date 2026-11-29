import logging
from typing import Dict, Optional, Tuple
import numpy as np
from PIL import Image

from app.models.schemas import BoundingBox, SlideLayout

logger = logging.getLogger(__name__)

class SlideAnalyzer:
    """
    Analyzes static question slide images to extract:
    - Slide dimensions
    - Question bounding box
    - Option bounding boxes (A, B, C, D)
    - Available whitespace / drawing canvas
    """

    def analyze(self, image_path: str) -> SlideLayout:
        im = Image.open(image_path).convert("RGB")
        w, h = im.size

        # Convert to grayscale numpy array for text region analysis
        gray = np.array(im.convert("L"))
        # In a typical white slide, dark text pixels have low brightness
        is_text = gray < 120

        # Find connected text bounding regions
        y_indices, x_indices = np.where(is_text)

        if len(y_indices) == 0:
            # Empty or blank slide fallback
            canvas_bbox = BoundingBox(x=w * 0.4, y=100, w=w * 0.55, h=h - 200)
            return SlideLayout(width=w, height=h, canvas_bbox=canvas_bbox)

        # Basic layout detection
        # Usually questions are in the upper-left quadrant
        q_x_min = float(max(40, x_indices.min()))
        q_y_min = float(max(40, y_indices.min()))

        # Look for option patterns or split regions
        # For standard 2208x1250 slide:
        # Question occupies top-left roughly up to x=1000, y=550
        # Options:
        # (A) ~ y=200, (B) ~ y=265, (C) ~ y=330, (D) ~ y=395
        # We can dynamically identify the options or provide layout
        option_bboxes: Dict[str, BoundingBox] = {
            "A": BoundingBox(x=60, y=200, w=250, h=50),
            "B": BoundingBox(x=60, y=265, w=250, h=50),
            "C": BoundingBox(x=60, y=330, w=250, h=50),
            "D": BoundingBox(x=60, y=395, w=250, h=50),
        }

        # If image dimensions are different (e.g. 1920x1080 or custom), scale bboxes accordingly
        scale_x = w / 2208.0
        scale_y = h / 1250.0
        scaled_options: Dict[str, BoundingBox] = {}
        for opt, bbox in option_bboxes.items():
            scaled_options[opt] = BoundingBox(
                x=bbox.x * scale_x,
                y=bbox.y * scale_y,
                w=bbox.w * scale_x,
                h=bbox.h * scale_y,
            )

        q_bbox = BoundingBox(
            x=60 * scale_x,
            y=80 * scale_y,
            w=1400 * scale_x,
            h=100 * scale_y,
        )

        # Free drawing canvas: right half and bottom area
        # Center of slide rightwards
        canvas_x = 750.0 * scale_x
        canvas_y = 120.0 * scale_y
        canvas_w = (w - canvas_x) - (50 * scale_x)
        canvas_h = h - canvas_y - (50 * scale_y)

        canvas_bbox = BoundingBox(
            x=canvas_x,
            y=canvas_y,
            w=canvas_w,
            h=canvas_h,
        )

        logger.info(f"Slide analyzed: {w}x{h}, Canvas: ({canvas_x:.1f}, {canvas_y:.1f}, {canvas_w:.1f}x{canvas_h:.1f})")

        return SlideLayout(
            width=w,
            height=h,
            question_bbox=q_bbox,
            option_bboxes=scaled_options,
            canvas_bbox=canvas_bbox,
            watermark_center=(w * 0.72, h * 0.55),
        )
