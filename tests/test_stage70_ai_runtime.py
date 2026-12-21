import unittest
from jarvis.reasoning.engine import AdvancedReasoningEngine


class TestStage70AIRuntime(unittest.TestCase):
    def test_offline_reasoning_confidence_and_assumptions(self):
        engine = AdvancedReasoningEngine()
        plan_no_ctx = engine.decompose_goal("Summarize status")
        self.assertEqual(plan_no_ctx.confidence, 0.70)
        self.assertTrue(len(plan_no_ctx.assumptions) >= 1)

        plan_with_ctx = engine.decompose_goal("Summarize status", {"offline": True})
        self.assertEqual(plan_with_ctx.confidence, 0.85)


if __name__ == "__main__":
    unittest.main()
