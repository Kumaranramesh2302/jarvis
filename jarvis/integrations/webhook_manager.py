"""Stage 62: Real-World API, Cloud & Productivity Integrations."""

from dataclasses import dataclass, field
import hashlib
import hmac
from typing import Any, Dict, List


@dataclass
class WebhookEvent:
    source: str
    event_type: str
    payload: Dict[str, Any]
    verified: bool = False


class WebhookIntegrationManager:
    """Signature-verified webhook receiver and integration registry."""

    def __init__(self) -> None:
        self._secrets: Dict[str, str] = {}
        self._events: List[WebhookEvent] = []

    def register_source(self, source: str, secret: str) -> None:
        if not source or not secret:
            raise ValueError("Source and secret are required")
        self._secrets[source] = secret

    def verify_signature(self, source: str, body: bytes, signature_hex: str) -> bool:
        secret = self._secrets.get(source)
        if not secret:
            return False
        expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature_hex)

    def ingest_event(
        self,
        source: str,
        event_type: str,
        body: bytes,
        signature_hex: str,
        payload: Dict[str, Any],
    ) -> WebhookEvent:
        if not self.verify_signature(source, body, signature_hex):
            raise PermissionError(f"Invalid webhook signature for source: {source}")
        event = WebhookEvent(source=source, event_type=event_type, payload=payload, verified=True)
        self._events.append(event)
        return event

    def list_events(self) -> List[WebhookEvent]:
        return list(self._events)
