"""Tests for Stage 15: Outcome Evaluator."""

import unittest

from jarvis.adaptive.feedback_models import OutcomeStatus
from jarvis.adaptive.outcome_evaluator import OutcomeEvaluator
from jarvis.orchestration.workflow_verifier import WorkflowReport


class TestOutcomeEvaluatorStage15(unittest.TestCase):
    def test_unverified_and_successful(self) -> None:
        ev = OutcomeEvaluator()
        r_unv = WorkflowReport("wf-1", "Obj", [], [], 0.0, False)
        self.assertEqual(ev.evaluate(r_unv).status, OutcomeStatus.UNVERIFIED)

        r_ok = WorkflowReport("wf-1", "Obj", ["s1"], [], 100.0, True)
        self.assertEqual(ev.evaluate(r_ok, user_satisfied=False).status, OutcomeStatus.SUCCESSFUL)
