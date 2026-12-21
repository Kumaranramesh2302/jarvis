"""Automated tests for Stage 17: External Integrations."""

import unittest
from datetime import datetime, timedelta, timezone

from jarvis.integrations.adapters import MockCalendarAdapter, MockEmailAdapter, SyncEngine
from jarvis.integrations.credential_manager import CredentialManager
from jarvis.integrations.integration_errors import (
    IntegrationApprovalError,
    IntegrationAuthError,
)
from jarvis.integrations.integration_models import CalendarEvent


class TestIntegrationsStage17(unittest.TestCase):
    def test_calendar_auth_conflict_and_approval(self) -> None:
        creds = CredentialManager()
        cal = MockCalendarAdapter(creds)
        with self.assertRaises(IntegrationAuthError):
            cal.list_events()

        creds.store_token("calendar", "tok-123")
        now = datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc)
        ev = CalendarEvent("e1", "Meeting", now, now + timedelta(hours=1))

        with self.assertRaises(IntegrationApprovalError):
            cal.create_event(ev, confirmed=False)

        cal.create_event(ev, confirmed=True)
        self.assertEqual(len(cal.list_events()), 1)

        with self.assertRaises(ValueError):
            cal.create_event(CalendarEvent("e2", "Overlap", now, now + timedelta(minutes=30)), confirmed=True)

    def test_email_draft_send_and_sync_idempotency(self) -> None:
        creds = CredentialManager()
        creds.store_token("email", "tok-456")
        email = MockEmailAdapter(creds)
        d = email.draft("m1", "user@example.com", "Hi", "Body")
        self.assertTrue(d.is_draft)

        with self.assertRaises(IntegrationApprovalError):
            email.send(d, confirmed=False)

        sent = email.send(d, confirmed=True)
        self.assertFalse(sent.is_draft)

        sync = SyncEngine()
        self.assertTrue(sync.sync_item("ext-1"))
        self.assertFalse(sync.sync_item("ext-1"))
