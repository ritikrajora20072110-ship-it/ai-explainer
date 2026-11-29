import unittest
from app.brain.live_intent_parser import LiveIntentParser, CanvasLayoutManager
from app.brain.speech_to_math import SpeechToMathNormalizer

class TestLiveVoiceIntentParser(unittest.TestCase):

    def setUp(self):
        CanvasLayoutManager.reset()

    def test_trajectory_graph_4_degree(self):
        result = LiveIntentParser.parse_speech_to_strokes("create 4 degree trajectory")
        self.assertEqual(result["intent"], "physics_trajectory_graph")
        self.assertGreater(len(result["paths"]), 0)
        self.assertIn("4°", result["feedback"])

    def test_trajectory_graph_phrasing_variants(self):
        # Phonetic / typing variants
        res1 = LiveIntentParser.parse_speech_to_strokes("trajectory of 4 degree")
        self.assertEqual(res1["intent"], "physics_trajectory_graph")

        res2 = LiveIntentParser.parse_speech_to_strokes("four degree trajectory")
        self.assertEqual(res2["intent"], "physics_trajectory_graph")
        self.assertIn("4°", res2["feedback"])

        res3 = LiveIntentParser.parse_speech_to_strokes("draw a graph and show the trajectory of 4 degree")
        self.assertEqual(res3["intent"], "physics_trajectory_graph")
        self.assertIn("4°", res3["feedback"])

    def test_trajectory_graph_higher_angles(self):
        res_45 = LiveIntentParser.parse_speech_to_strokes("trajectory at 45 degrees")
        self.assertEqual(res_45["intent"], "physics_trajectory_graph")
        self.assertIn("45°", res_45["feedback"])

    def test_speech_to_math_normalization(self):
        result = LiveIntentParser.parse_speech_to_strokes("four plus two is equal to eleven")
        self.assertEqual(result["intent"], "math_equation")
        self.assertEqual(result["normalized_math"], "4 + 2 = 11")
        self.assertGreater(len(result["paths"]), 0)

    def test_take_a_ball(self):
        result = LiveIntentParser.parse_speech_to_strokes("take a ball")
        self.assertEqual(result["intent"], "physics_ball")
        self.assertGreater(len(result["paths"]), 0)

    def test_suppress_narrative_text(self):
        # Spoken explanation should NOT produce written text strokes on canvas
        narrative = "now let us explain what happens to the particle during this flight"
        result = LiveIntentParser.parse_speech_to_strokes(narrative)
        self.assertEqual(result["intent"], "speech_narration")
        self.assertEqual(len(result["paths"]), 0)
        self.assertIn("Whiteboard kept clean", result["feedback"])

    def test_hinglish_hindi_meaning_parsing(self):
        # Teacher speaking in Hinglish / Hindi
        res1 = LiveIntentParser.parse_speech_to_strokes("ek ball lo aur usko 4 degree angle pe throw karo trajectory dikhao")
        self.assertEqual(res1["intent"], "physics_trajectory_graph")
        self.assertGreater(len(res1["paths"]), 0)

        res2 = LiveIntentParser.parse_speech_to_strokes("maan lo ek inclined plane hai 30 degree ka")
        self.assertEqual(res2["intent"], "physics_inclined_plane")

        res3 = LiveIntentParser.parse_speech_to_strokes("is question me option C sahi hai usko gola laga do")
        self.assertEqual(res3["intent"], "circle_option")

        res4 = LiveIntentParser.parse_speech_to_strokes("dekho bachho ab dhyan se suno agla step samajhte hain")
        self.assertEqual(res4["intent"], "speech_narration")
        self.assertEqual(len(res4["paths"]), 0)

    def test_spatial_layout_spacing(self):
        # Step 1: Ball on left
        ball_res = LiveIntentParser.parse_speech_to_strokes("take a ball")
        ball_pts = ball_res["paths"][0]["points"]
        ball_cx = ball_pts[0]["x"]

        # Step 2: Trajectory graph on right
        traj_res = LiveIntentParser.parse_speech_to_strokes("create 4 degree trajectory", occupied_regions=ball_res["occupied_regions"])
        traj_pts = traj_res["paths"][0]["points"]
        traj_x = traj_pts[0]["x"]

        # Spatial spacing separation between ball and trajectory graph must be >= 400px
        self.assertGreater(traj_x - ball_cx, 400.0)

    def test_sequential_collision_avoidance_left_packing(self):
        # Sequential multi-step drawing on the left side
        r1 = LiveIntentParser.parse_speech_to_strokes("take a ball")
        b1 = r1["occupied_regions"][0]

        r2 = LiveIntentParser.parse_speech_to_strokes("four plus two is equal to eleven", occupied_regions=r1["occupied_regions"])
        b2 = r2["occupied_regions"][1]

        r3 = LiveIntentParser.parse_speech_to_strokes("F = m · a", occupied_regions=r2["occupied_regions"])
        b3 = r3["occupied_regions"][2]

        # Ensure no bounding box overlap
        def collides(boxA, boxB):
            return not (boxA["x2"] < boxB["x1"] or boxA["x1"] > boxB["x2"] or boxA["y2"] < boxB["y1"] or boxA["y1"] > boxB["y2"])

        self.assertFalse(collides(b1, b2), "Ball and Math 1 should not collide")
        self.assertFalse(collides(b2, b3), "Math 1 and Math 2 should not collide")

    def test_complete_alphabet_rendering(self):
        from app.visual.glyphic_handwriting import GlyphicHandwritingEngine
        import string
        
        # Test full lowercase and uppercase
        text_lower = string.ascii_lowercase
        strokes_lower = GlyphicHandwritingEngine.generate_text_strokes(text_lower, start_pos=(50, 100))
        self.assertGreater(len(strokes_lower), 20)

        text_upper = string.ascii_uppercase
        strokes_upper = GlyphicHandwritingEngine.generate_text_strokes(text_upper, start_pos=(50, 200))
        self.assertGreater(len(strokes_upper), 20)

        # Physics variables: F = m · a, KE = 1/2 m v^2, PE = m g h
        p_strokes = GlyphicHandwritingEngine.generate_text_strokes("F = m · a", start_pos=(50, 300))
        self.assertGreater(len(p_strokes), 4)

    def test_canvas_metrics_area_tracking(self):
        r = LiveIntentParser.parse_speech_to_strokes("take a ball")
        self.assertIn("canvas_metrics", r)
        self.assertIn("free_area_percent", r["canvas_metrics"])
        self.assertGreater(r["canvas_metrics"]["free_area_percent"], 90.0)
        self.assertIn("occupied_regions", r)
        self.assertGreater(len(r["occupied_regions"]), 0)

if __name__ == "__main__":
    unittest.main()
