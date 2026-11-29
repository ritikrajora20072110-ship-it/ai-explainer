from enum import Enum
from typing import List, Optional, Tuple, Dict, Any
from pydantic import BaseModel, Field

class SubjectType(str, Enum):
    MATH = "mathematics"
    PHYSICS = "physics"
    CHEMISTRY = "chemistry"
    BIOLOGY = "biology"
    OTHER = "other"

class ActionType(str, Enum):
    UNDERLINE = "underline"
    WRITE_MATH = "write_math"
    DRAW_DIAGRAM = "draw_diagram"
    DRAW_ARROW = "draw_arrow"
    BOX_ANSWER = "box_answer"
    CIRCLE_OPTION = "circle_option"

class WordTimestamp(BaseModel):
    word: str
    start: float
    end: float
    probability: Optional[float] = 1.0

class SegmentTranscript(BaseModel):
    id: int
    start: float
    end: float
    text: str
    words: List[WordTimestamp] = Field(default_factory=list)

class AudioTranscript(BaseModel):
    language: str
    duration: float
    full_text: str
    segments: List[SegmentTranscript]

class BoundingBox(BaseModel):
    x: float
    y: float
    w: float
    h: float

    @property
    def x2(self) -> float:
        return self.x + self.w

    @property
    def y2(self) -> float:
        return self.y + self.h

    @property
    def center(self) -> Tuple[float, float]:
        return (self.x + self.w / 2.0, self.y + self.h / 2.0)

class SlideLayout(BaseModel):
    width: int
    height: int
    question_bbox: Optional[BoundingBox] = None
    option_bboxes: Dict[str, BoundingBox] = Field(default_factory=dict)
    canvas_bbox: BoundingBox
    watermark_center: Optional[Tuple[float, float]] = None

class StrokePoint(BaseModel):
    x: float
    y: float
    pressure: float = 1.0
    progress: float = 0.0 # 0.0 to 1.0 along the stroke

class StrokePath(BaseModel):
    points: List[StrokePoint]
    color: Tuple[int, int, int] = (30, 30, 35)
    width: float = 3.5
    start_time: float
    end_time: float

class VisualInstruction(BaseModel):
    id: str
    action_type: ActionType
    start_time: float
    end_time: float
    target_text: Optional[str] = None
    math_text: Optional[str] = None
    position: Tuple[float, float] = (0.0, 0.0)
    color: str = "black"
    scale: float = 1.0
    strokes: List[StrokePath] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

class AnnotationPlan(BaseModel):
    subject: SubjectType
    topic: str
    slide_layout: SlideLayout
    instructions: List[VisualInstruction]
    duration: float
