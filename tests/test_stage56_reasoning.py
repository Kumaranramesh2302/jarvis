import unittest
from jarvis.reasoning.engine import AdvancedReasoningEngine


class TestStage56Reasoning(unittest.TestCase):
    def test_decompose_and_verify_plan(self):
        engine = AdvancedReasoningEngine()
        plan = engine.decompose_goal("Organize project workspace and run diagnostics", {"env": "local"})
        self.assertEqual(len(plan.steps), 4)
        self.assertGreaterEqual(plan.confidence, 0.8)

        result = engine.verify_plan(plan.plan_id)
        self.assertTrue(result["valid"])
        self.assertEqual(result["contradictions"], [])

    def test_detect_invalid_dependency(self):
        engine = AdvancedReasoningEngine()
        plan = engine.decompose_goal("Test broken plan")
        plan.steps[0].dependencies.append("nonexistent_step")
        result = engine.verify_plan(plan.plan_id)
        self.assertFalse(result["valid"])
        self.assertEqual(len(result["contradictions"]), 1)


if __name__ == "__main__":
    unittest.main()
