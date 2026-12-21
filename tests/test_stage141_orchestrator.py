"""Unit tests for Stage 141 PersistentDevQueue, report parser, and orchestrator."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from jarvis.autonomous.stage141_orchestrator import (
    PersistentDevQueue,
    Stage141Orchestrator,
    parse_unittest_report,
)
from jarvis.intelligence.provider import MockProvider


class TestStage141Orchestrator(unittest.TestCase):
    def test_queue_persistence_and_restart_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "q.db")
            q1 = PersistentDevQueue(db)
            t = q1.enqueue("Build Stage 141")
            dequeued = q1.dequeue_next()
            self.assertIsNotNone(dequeued)
            self.assertEqual(dequeued.task_id, t.task_id)

            # Simulate restart before completion
            q2 = PersistentDevQueue(db)
            recovered = q2.recover_in_progress()
            self.assertEqual(recovered, 1)
            requeued = q2.dequeue_next()
            self.assertIsNotNone(requeued)
            self.assertEqual(requeued.task_id, t.task_id)

    def test_parse_unittest_report(self) -> None:
        ok = parse_unittest_report("Ran 247 tests in 30.647s\n\nOK\n")
        self.assertTrue(ok["passed"])
        self.assertEqual(ok["tests_ran"], 247)

        fail = parse_unittest_report("Ran 10 tests in 1.2s\n\nFAILED (failures=1)\n")
        self.assertFalse(fail["passed"])

    def test_orchestrator_bounded_instruction_and_next_task(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "orch.db")
            notes: list[str] = []
            orch = Stage141Orchestrator(
                MockProvider(), db, Path(td), notify=notes.append
            )
            instr = asyncio.run(orch.generate_instruction("Add health endpoint"))
            self.assertTrue(len(instr) > 0)
            self.assertTrue(any("[PLAN]" in n for n in notes))


if __name__ == "__main__":
    unittest.main()
