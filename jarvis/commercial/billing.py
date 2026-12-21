"""Stage 132: Safe, Testable Billing Lifecycle Abstraction (No Live Payment Collection)."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import threading
from typing import Dict, Set
from jarvis.commercial.plans import PLANS


@dataclass
class SubscriptionRecord:
    user_id: str
    plan_id: str
    status: str = "active"  # active, cancelled, past_due
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class BillingLifecycleManager:
    """Manages subscription state transitions and idempotent billing webhook events."""

    def __init__(self) -> None:
        self._subs: Dict[str, SubscriptionRecord] = {}
        self._processed_events: Set[str] = set()
        self._lock = threading.Lock()

    def create_or_update_subscription(self, user_id: str, plan_id: str) -> SubscriptionRecord:
        if plan_id not in PLANS:
            raise ValueError(f"Unknown plan: {plan_id}")
        with self._lock:
            rec = SubscriptionRecord(user_id=user_id, plan_id=plan_id, status="active")
            self._subs[user_id] = rec
            return rec

    def cancel_subscription(self, user_id: str) -> SubscriptionRecord:
        with self._lock:
            rec = self._subs.get(user_id)
            if not rec:
                raise KeyError(f"No subscription for user: {user_id}")
            rec.status = "cancelled"
            rec.updated_at = datetime.now(timezone.utc).isoformat()
            return rec

    def handle_webhook_event(self, event_id: str, user_id: str, plan_id: str) -> bool:
        """Idempotent webhook handler. Returns False if event_id was already processed."""
        with self._lock:
            if event_id in self._processed_events:
                return False
            self._processed_events.add(event_id)
        self.create_or_update_subscription(user_id, plan_id)
        return True
