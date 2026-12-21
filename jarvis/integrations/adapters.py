"""Calendar, Email, and Sync adapters for Stage 17."""

from __future__ import annotations

from typing import List, Set

from jarvis.integrations.credential_manager import CredentialManager
from jarvis.integrations.integration_errors import (
    IntegrationApprovalError,
    IntegrationAuthError,
)
from jarvis.integrations.integration_models import CalendarEvent, EmailMessage


class MockCalendarAdapter:
    """Provider-neutral calendar adapter with conflict detection and approval gates."""

    def __init__(self, creds: CredentialManager, service_id: str = "calendar") -> None:
        self._creds = creds
        self._service_id = service_id
        self._events: List[CalendarEvent] = []

    def list_events(self) -> List[CalendarEvent]:
        if not self._creds.has_token(self._service_id):
            raise IntegrationAuthError("Calendar integration is not connected.")
        return list(self._events)

    def create_event(self, event: CalendarEvent, *, confirmed: bool = False) -> CalendarEvent:
        if not self._creds.has_token(self._service_id):
            raise IntegrationAuthError("Calendar integration is not connected.")
        if not confirmed:
            raise IntegrationApprovalError("Explicit approval required to create calendar event.")
        for existing in self._events:
            if not (event.end_at <= existing.start_at or event.start_at >= existing.end_at):
                raise ValueError(f"Scheduling conflict with '{existing.title}'.")
        self._events.append(event)
        return event


class MockEmailAdapter:
    """Provider-neutral email adapter separating draft from approval-gated send."""

    def __init__(self, creds: CredentialManager, service_id: str = "email") -> None:
        self._creds = creds
        self._service_id = service_id
        self.sent: List[EmailMessage] = []

    def draft(self, msg_id: str, recipient: str, subject: str, body: str) -> EmailMessage:
        return EmailMessage(msg_id, recipient, subject, body, is_draft=True)

    def send(self, draft_msg: EmailMessage, *, confirmed: bool = False) -> EmailMessage:
        if not self._creds.has_token(self._service_id):
            raise IntegrationAuthError("Email integration is not connected.")
        if not confirmed:
            raise IntegrationApprovalError("Explicit approval required to send email.")
        sent_msg = EmailMessage(
            draft_msg.message_id,
            draft_msg.recipient,
            draft_msg.subject,
            draft_msg.body,
            is_draft=False,
        )
        self.sent.append(sent_msg)
        return sent_msg


class SyncEngine:
    """Controlled synchronization with idempotency protection."""

    def __init__(self) -> None:
        self._synced_ids: Set[str] = set()

    def sync_item(self, source_id: str) -> bool:
        if source_id in self._synced_ids:
            return False  # Duplicate prevented
        self._synced_ids.add(source_id)
        return True
