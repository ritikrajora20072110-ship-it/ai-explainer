import logging
from typing import Optional, Callable
from PIL import Image

from app.speech.transcriber import AudioTranscriber
from app.vision.slide_analyzer import SlideAnalyzer
from app.brain.instruction_planner import InstructionPlanner
from app.compositor.canvas_renderer import CanvasRenderer
from app.compositor.video_exporter import VideoExporter
from app.models.schemas import AnnotationPlan, AudioTranscript

logger = logging.getLogger(__name__)

class AnnotationPipeline:
    """
    End-to-end Automated Educational Annotation & Video Generation Pipeline.
    Combines speech transcription, slide visual analysis, AI subject reasoning,
    handwriting stroke generation, and video composition.
    """

    def __init__(
        self,
        whisper_model: str = "base",
        ffmpeg_path: Optional[str] = None,
    ):
        self.transcriber = AudioTranscriber(model_name=whisper_model)
        self.slide_analyzer = SlideAnalyzer()
        self.instruction_planner = InstructionPlanner()
        self.exporter = VideoExporter(ffmpeg_path=ffmpeg_path)

    def run(
        self,
        image_path: str,
        audio_path: str,
        output_path: str,
        cache_transcript: Optional[str] = None,
        progress_callback: Optional[Callable[[float, int, int], None]] = None,
    ) -> AnnotationPlan:
        logger.info(f"--- Step 1: Transcribing Audio ({audio_path}) ---")
        transcript = self.transcriber.transcribe(
            audio_path=audio_path,
            cache_path=cache_transcript,
        )
        logger.info(f"Transcript length: {len(transcript.full_text)} chars, duration: {transcript.duration:.2f}s")

        logger.info(f"--- Step 2: Analyzing Slide Layout ({image_path}) ---")
        layout = self.slide_analyzer.analyze(image_path)

        logger.info(f"--- Step 3: Planning Visual Annotations & Handwriting ---")
        plan = self.instruction_planner.plan(transcript=transcript, layout=layout)
        logger.info(f"Generated {len(plan.instructions)} visual instructions with {sum(len(i.strokes) for i in plan.instructions)} stroke paths")

        logger.info(f"--- Step 4: Initializing Canvas Renderer & Exporting Video ---")
        base_img = Image.open(image_path)
        renderer = CanvasRenderer(base_image=base_img)

        self.exporter.export(
            renderer=renderer,
            plan=plan,
            audio_path=audio_path,
            output_path=output_path,
            progress_callback=progress_callback,
        )

        return plan
