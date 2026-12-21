"""Tests for Stage 14: Multilingual Objective Handling."""

import tempfile
import unittest
from pathlib import Path

from jarvis.core.language import LanguageAnalyzer
from jarvis.orchestration.orchestration_engine import OrchestrationEngine
from jarvis.orchestration.workflow_models import WorkflowStep
from jarvis.orchestration.workflow_state import WorkflowStateStore


class TestOrchestrationMultilingualStage14(unittest.TestCase):
    def test_tanglish_objective_workflow(self) -> None:
        lang = LanguageAnalyzer().analyze("Indha PDF analyze panni important points summarize pannu.")
        self.assertEqual(lang.response_language, "tanglish")
        with tempfile.TemporaryDirectory() as tmp:
            eng = OrchestrationEngine(state_store=WorkflowStateStore(Path(tmp) / "wf.db"))
            wf = eng.create_and_save(
                "Indha PDF analyze panni important points summarize pannu.",
                [WorkflowStep("s1", "Analyze", "system_info")],
            )
            rep = eng.execute(wf.workflow_id)
            self.assertTrue(rep.verified)
