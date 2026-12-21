"""Automated tests for Stage 4: Intelligence & Reasoning Engine."""

import tempfile
import unittest
from pathlib import Path

from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.intelligence.nlu import IntentType, NaturalLanguageUnderstanding
from jarvis.intelligence.planner import TaskPlanner, TaskStatus
from jarvis.intelligence.reasoning import ReasoningEngine, SelfVerifier


class TestNLUAndPlanner(unittest.TestCase):
    def setUp(self) -> None:
        self.nlu = NaturalLanguageUnderstanding()
        self.planner = TaskPlanner()

    def test_multilingual_intent_recognition(self) -> None:
        self.assertEqual(self.nlu.analyze("What is Python?").intent, IntentType.QUESTION)
        self.assertEqual(
            self.nlu.analyze("Compare PostgreSQL vs MongoDB").intent,
            IntentType.COMPARISON,
        )
        self.assertEqual(
            self.nlu.analyze("Plan step by step deployment").intent,
            IntentType.PLANNING,
        )
        self.assertEqual(
            self.nlu.analyze("No, actually use FastAPI").intent,
            IntentType.CORRECTION,
        )
        self.assertEqual(self.nlu.analyze("Seri").intent, IntentType.CONFIRMATION)

    def test_ambiguous_instruction_triggers_clarification(self) -> None:
        res_en = self.nlu.analyze("do it", language="english")
        self.assertTrue(res_en.is_ambiguous)
        self.assertIsNotNone(res_en.clarification_question)

        res_tg = self.nlu.analyze("itha pannu", language="tanglish")
        self.assertTrue(res_tg.is_ambiguous)
        self.assertIn("clear-aa", res_tg.clarification_question or "")

    def test_multi_step_task_planning_and_failure_recovery(self) -> None:
        plan = self.planner.create_plan("Build API, then run tests, then deploy")
        self.assertEqual(len(plan.steps), 3)
        self.assertEqual(plan.steps[1].depends_on, [1])
        self.assertEqual(plan.steps[2].depends_on, [2])

        def _failing_runner(step):
            if step.step_id == 2:
                raise RuntimeError("Unit tests failed")
            return f"Done: {step.description}"

        executed = self.planner.execute_plan(plan, _failing_runner)
        self.assertEqual(executed.steps[0].status, TaskStatus.COMPLETED)
        self.assertEqual(executed.steps[1].status, TaskStatus.FAILED)
        self.assertEqual(executed.steps[2].status, TaskStatus.FAILED)
        self.assertFalse(executed.is_complete())


class TestReasoningAndBrainStage4(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "stage4_test.db"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_self_verifier_redacts_secrets_and_rejects_empty(self) -> None:
        verifier = SelfVerifier()
        res_empty = verifier.verify("")
        self.assertFalse(res_empty.passed)

        res_secret = verifier.verify("Here is your key: sk-1234567890abcdef1234")
        self.assertFalse(res_secret.passed)
        self.assertIn("[REDACTED]", res_secret.final_text)

    def test_reasoning_detects_missing_context(self) -> None:
        nlu = NaturalLanguageUnderstanding().analyze("Continue that project")
        ctx = ReasoningEngine().analyze_context("Continue that project", nlu, [], None)
        self.assertTrue(len(ctx.missing_info) > 0)

    async def test_brain_safety_gate_and_clarification(self) -> None:
        cfg = JarvisConfig(provider_type="mock", memory_db_path=str(self.db_path))
        brain = JarvisBrain(config=cfg)

        r_auth = await brain.respond("delete all files now")
        self.assertEqual(r_auth.provider_name, "safety_gate")
        self.assertIn("Authorization required", r_auth.text)

        r_clarify = await brain.respond("fix that")
        self.assertEqual(r_clarify.provider_name, "reasoning")
        self.assertIn("clarify", r_clarify.text.lower())
