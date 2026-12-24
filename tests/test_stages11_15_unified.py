"""Unified tests for Stages 11-15: Personal Management, Email, Files, Research, Workflows."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from jarvis.automation.scheduler import PersistentScheduler
from jarvis.automation.workflow_engine import WorkflowEngine, WorkflowStep
from jarvis.knowledge.knowledge_models import SearchResult
from jarvis.knowledge.safe_file_search import SafeFileSearch, SafeFileSecurityError
from jarvis.knowledge.web_research import MockSearchProvider, WebResearchEngine
from jarvis.personal_intelligence.daily_briefing import DailyBriefingGenerator
from jarvis.personal_intelligence.goal_manager import GoalManager
from jarvis.personal_intelligence.task_manager import TaskManager


class TestStages11To15(unittest.TestCase):
    def test_stage11_daily_briefing_persists_real_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            sched = PersistentScheduler(db_path=tdir / "rem.db")
            tasks = TaskManager(db_path=tdir / "tasks.db")
            goals = GoalManager(db_path=tdir / "goals.db")
            tasks.create_task("Complete JARVIS Stage 11")
            brief = DailyBriefingGenerator(sched, tasks, goals).generate()
            self.assertIn("1 pending task(s)", brief)

    def test_stage13_safe_file_search_blocks_secrets_and_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "docs"
            root.mkdir()
            secret_outside = Path(tmp) / "outside.txt"
            secret_outside.write_text("nope", encoding="utf-8")
            (root / "report.txt").write_text("Project summary.", encoding="utf-8")
            (root / ".env").write_text("KEY=secret", encoding="utf-8")
            (root / "google_client_secret.json").write_text("{}", encoding="utf-8")

            searcher = SafeFileSearch([root])
            found = searcher.search("report", extensions=[".txt"])
            self.assertEqual([f.name for f in found], ["report.txt"])
            self.assertIn("Project summary", searcher.read_text(root / "report.txt"))
            self.assertEqual(searcher.search(".env"), [])
            with self.assertRaises(SafeFileSecurityError):
                searcher.read_text(root / ".env")
            with self.assertRaises(SafeFileSecurityError):
                searcher.read_text(root / ".." / "outside.txt")

    def test_stage14_web_research_honest_offline_and_dedup(self) -> None:
        offline = WebResearchEngine(provider=None, online_enabled=False)
        self.assertEqual(offline.search("quantum"), [])

        prov = MockSearchProvider(
            results=[
                SearchResult(title="A", url="https://example.com/a", snippet="one"),
                SearchResult(title="Dup", url="https://example.com/a", snippet="dup"),
                SearchResult(title="Bad", url="javascript:alert(1)", snippet="bad"),
            ]
        )
        online = WebResearchEngine(provider=prov, online_enabled=True)
        res = online.search("test")
        self.assertEqual([r.url for r in res], ["https://example.com/a"])

    def test_stage15_workflow_engine_enforces_level3_approval_and_cancel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = WorkflowEngine(db_path=Path(tmp) / "wf.db")
            ran: list[str] = []
            eng.register_handler("summarize_tasks", lambda p: ran.append("tasks"))
            eng.register_handler("send_email", lambda p: ran.append("email"))

            run = eng.start(
                "morning_flow",
                [
                    WorkflowStep("s1", "summarize_tasks", {}),
                    WorkflowStep("s2", "send_email", {"to": "test@example.com"}),
                ],
            )
            self.assertEqual(run.status, "AWAITING_APPROVAL")
            self.assertEqual(run.pending_action, "send_email")
            self.assertEqual(ran, ["tasks"])  # Level 3 did NOT auto-execute

            done = eng.resume(run.run_id, approved=True)
            self.assertEqual(done.status, "COMPLETED")
            self.assertEqual(ran, ["tasks", "email"])

            cancelled = eng.cancel(run.run_id)
            self.assertEqual(cancelled.status, "CANCELLED")

    def test_app_state_lazy_wires_stages_11_to_15(self) -> None:
        from jarvis.backend.server import JarvisAppState

        with tempfile.TemporaryDirectory() as tmp:
            st = JarvisAppState(data_dir=tmp)
            self.assertIn("Daily Briefing:", st.get_daily_briefing())
            self.assertEqual(st.file_search.search(".env"), [])
            self.assertEqual(st.file_search._roots, [])
            self.assertEqual(st.web_research.search("test"), [])
            self.assertIsNotNone(st.workflows)

    def test_stage13_blocks_sqlite_databases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "docs"
            root.mkdir()
            db_file = root / "jarvis_auth.db"
            db_file.write_bytes(b"SQLite format 3\x00")
            searcher = SafeFileSearch([root])
            self.assertEqual(searcher.search("jarvis_auth"), [])
            with self.assertRaises(SafeFileSecurityError):
                searcher.read_text(db_file)

    def test_stage15_workflow_list_status_and_reject(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = WorkflowEngine(db_path=Path(tmp) / "wf.db")
            run = eng.start("danger_flow", [WorkflowStep("s1", "delete_file", {"path": "x"})])
            self.assertEqual(run.status, "AWAITING_APPROVAL")
            self.assertEqual(len(eng.list_runs()), 1)
            self.assertEqual(eng.get_run(run.run_id).pending_action, "delete_file")

            rejected = eng.reject(run.run_id)
            self.assertEqual(rejected.status, "CANCELLED")
            with self.assertRaises(ValueError):
                eng.reject(run.run_id)


if __name__ == "__main__":
    unittest.main()
