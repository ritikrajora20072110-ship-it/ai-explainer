import unittest
from PIL import Image

from app.models.schemas import AudioTranscript, SlideLayout, ActionType, SubjectType
from app.brain.math_engine import MathEngine
from app.brain.subject_router import SubjectRouter
from app.vision.slide_analyzer import SlideAnalyzer
from app.visual.glyphic_handwriting import GlyphicHandwritingEngine
from app.visual.diagram_generator import DiagramGenerator
from app.brain.instruction_planner import InstructionPlanner
from app.compositor.canvas_renderer import CanvasRenderer
from app.speech.transcriber import AudioTranscriber

class TestPipeline(unittest.TestCase):
    def test_math_engine_distance(self):
        res = MathEngine.solve_distance_2d((1, 2), (4, 6))
        self.assertEqual(res["distance"], 5.0)
        self.assertEqual(res["dx"], 3.0)
        self.assertEqual(res["dy"], 4.0)
        self.assertGreaterEqual(len(res["steps"]), 5)

    def test_subject_router(self):
        subj, topic = SubjectRouter.classify("Find the distance between the points A(1, 2) and B(4, 6)")
        self.assertEqual(subj, SubjectType.MATH)
        self.assertIn("Distance", topic)

        subj_phys, topic_phys = SubjectRouter.classify("The displacement of a particle starting from rest")
        self.assertEqual(subj_phys, SubjectType.PHYSICS)

    def test_slide_analyzer(self):
        analyzer = SlideAnalyzer()
        layout = analyzer.analyze("question_slide.png")
        self.assertEqual(layout.width, 2208)
        self.assertEqual(layout.height, 1250)
        self.assertGreater(layout.canvas_bbox.w, 500)
        self.assertGreater(layout.canvas_bbox.h, 500)
        self.assertIn("C", layout.option_bboxes)

    def test_glyphic_strokes(self):
        strokes = GlyphicHandwritingEngine.generate_text_strokes(
            text="d = 5 units",
            start_pos=(100, 100),
            font_size=40.0,
            start_time=0.0,
            end_time=1.0,
        )
        self.assertGreater(len(strokes), 0)
        for s in strokes:
            self.assertGreater(len(s.points), 0)
            self.assertLessEqual(s.start_time, s.end_time)

    def test_sqrt_expression(self):
        sqrt_strokes = GlyphicHandwritingEngine.generate_sqrt_expression(
            inner_text="3² + 4²",
            start_pos=(100, 100),
            font_size=40.0,
            start_time=0.0,
            end_time=2.0,
        )
        self.assertGreaterEqual(len(sqrt_strokes), 3)

    def test_diagram_generator(self):
        diag_strokes = DiagramGenerator.generate_distance_diagram(
            origin_x=500,
            origin_y=500,
            scale=50.0,
            start_time=0.0,
            end_time=5.0,
        )
        self.assertGreaterEqual(len(diag_strokes), 5)

    def test_canvas_renderer_frame(self):
        analyzer = SlideAnalyzer()
        layout = analyzer.analyze("question_slide.png")
        transcriber = AudioTranscriber()
        transcript = transcriber.transcribe(
            audio_path="sample_audio.mp3",
            cache_path="sample_audio_transcript.json",
        )
        planner = InstructionPlanner()
        plan = planner.plan(transcript=transcript, layout=layout)

        base_img = Image.open("question_slide.png")
        renderer = CanvasRenderer(base_image=base_img)

        frame_15 = renderer.render_frame(t=15.0, plan=plan)
        self.assertEqual(frame_15.size, (2208, 1250))

        frame_end = renderer.render_frame(t=68.0, plan=plan)
        self.assertEqual(frame_end.size, (2208, 1250))

if __name__ == "__main__":
    unittest.main()
