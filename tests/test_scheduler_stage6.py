"""Automated tests for Stage 6: Persistent Scheduler, Reminders & Unified Interface."""

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jarvis.automation.notifications import MockNotifier
from jarvis.automation.scheduler import (
    MultilingualTimeParser,
    PersistentScheduler,
    RecurrenceType,
    ReminderStatus,
)
from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.interface.unified_desktop import UnifiedDesktopController


class TestSchedulerStage6(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "reminders.db"
        self.notifier = MockNotifier()
        self.parser = MultilingualTimeParser()
        self.now = datetime(2026, 12, 16, 10, 0, 0, tzinfo=timezone.utc)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_multilingual_time_parsing_and_ambiguity(self) -> None:
        r_en = self.parser.parse("Remind me after 10 minutes.", now=self.now)
        self.assertFalse(r_en.ambiguous)
        self.assertEqual(r_en.due_at, self.now + timedelta(minutes=10))

        r_tg = self.parser.parse("Innum 30 minutes la remind pannu.", now=self.now)
        self.assertFalse(r_tg.ambiguous)
        self.assertEqual(r_tg.due_at, self.now + timedelta(minutes=30))

        r_daily = self.parser.parse("Daily night 9 manikku notify pannu.", now=self.now)
        self.assertFalse(r_daily.ambiguous)
        self.assertEqual(r_daily.recurrence, RecurrenceType.DAILY)
        self.assertEqual(r_daily.due_at.hour, 21)

        r_ambig = self.parser.parse("Monday meeting pathi remind pannu.", now=self.now)
        self.assertTrue(r_ambig.ambiguous)
        self.assertIsNone(r_ambig.due_at)

    def test_persistence_across_restart_and_duplicate_prevention(self) -> None:
        sched1 = PersistentScheduler(db_path=self.db_path, notifier=self.notifier)
        rem = sched1.create_reminder("Standup meeting", self.now + timedelta(minutes=5))
        self.assertIsNotNone(rem.id)

        # Simulate restart
        sched2 = PersistentScheduler(db_path=self.db_path, notifier=self.notifier)
        pending = sched2.list_reminders(status=ReminderStatus.PENDING)
        self.assertEqual(len(pending), 1)

        # Deliver at due time
        delivered1 = sched2.check_due_reminders(now=self.now + timedelta(minutes=5))
        self.assertEqual(len(delivered1), 1)
        self.assertEqual(len(self.notifier.sent), 1)

        # Second check must not duplicate
        delivered2 = sched2.check_due_reminders(now=self.now + timedelta(minutes=6))
        self.assertEqual(len(delivered2), 0)
        self.assertEqual(len(self.notifier.sent), 1)

    def test_recurring_snooze_cancel_and_retry_on_failure(self) -> None:
        failing_notifier = MockNotifier(fail_next=True)
        sched = PersistentScheduler(db_path=self.db_path, notifier=failing_notifier)
        rem = sched.create_reminder(
            "Drink water", self.now, recurrence=RecurrenceType.DAILY
        )

        # First attempt fails -> stays pending
        d1 = sched.check_due_reminders(now=self.now)
        self.assertEqual(len(d1), 0)

        # Retry succeeds -> advances to next day
        d2 = sched.check_due_reminders(now=self.now)
        self.assertEqual(len(d2), 1)
        updated = sched.list_reminders(status=ReminderStatus.PENDING)[0]
        self.assertEqual(updated.due_at, self.now + timedelta(days=1))

        self.assertTrue(sched.snooze_reminder(rem.id, minutes=15))
        self.assertTrue(sched.cancel_reminder(rem.id))
        self.assertEqual(len(sched.list_reminders(status=ReminderStatus.PENDING)), 0)

    async def test_unified_desktop_controller_and_tray(self) -> None:
        sched = PersistentScheduler(db_path=self.db_path, notifier=self.notifier)
        sched.create_reminder("Check build", self.now + timedelta(hours=1))
        brain = JarvisBrain(JarvisConfig(provider_type="mock", memory_enabled=False))
        ctrl = UnifiedDesktopController(brain=brain, scheduler=sched)

        self.assertEqual(ctrl.switch_mode("voice"), "voice")
        self.assertEqual(ctrl.switch_mode("text"), "text")
        self.assertIn("Check build", ctrl.handle_tray_action("View Reminders"))
        self.assertIn("Shutting down", ctrl.handle_tray_action("Exit"))
        self.assertFalse(ctrl.is_running)
        await ctrl.shutdown()
