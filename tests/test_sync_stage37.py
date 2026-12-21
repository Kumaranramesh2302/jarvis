"""Tests for Stage 37: Multi-Device Sync."""

import unittest

from jarvis.sync.sync_engine import OfflineSyncQueue, SyncItem


class TestSyncStage37(unittest.TestCase):
    def test_offline_queue_idempotency(self) -> None:
        q = OfflineSyncQueue()
        item = SyncItem("s-1", "task_done", "2026-12-16T10:00:00Z")
        self.assertTrue(q.enqueue(item))
        flushed = q.flush()
        self.assertEqual(len(flushed), 1)
        self.assertFalse(q.enqueue(item))
