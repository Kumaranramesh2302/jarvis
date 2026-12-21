"""Stage 128: Thread-Safe Zero-Budget Usage Metering & Subscription Entitlements."""

from dataclasses import dataclass
import threading
from typing import Dict


@dataclass(frozen=True)
class PlanEntitlement:
    plan_id: str
    daily_request_limit: int
    byok_allowed: bool
    desktop_automation_allowed: bool


PLANS: Dict[str, PlanEntitlement] = {
    "free": PlanEntitlement("free", daily_request_limit=50, byok_allowed=True, desktop_automation_allowed=False),
    "personal": PlanEntitlement("personal", daily_request_limit=500, byok_allowed=True, desktop_automation_allowed=True),
    "pro": PlanEntitlement("pro", daily_request_limit=2000, byok_allowed=True, desktop_automation_allowed=True),
    "business": PlanEntitlement("business", daily_request_limit=10000, byok_allowed=True, desktop_automation_allowed=True),
}


class UsageMeter:
    """Thread-safe per-user request, token, and error metering with plan rate limits."""

    def __init__(self) -> None:
        self._user_plans: Dict[str, str] = {}
        self._requests: Dict[str, int] = {}
        self._tokens: Dict[str, int] = {}
        self._errors: Dict[str, int] = {}
        self._lock = threading.Lock()

    def set_plan(self, user_id: str, plan_id: str) -> None:
        if plan_id not in PLANS:
            raise ValueError(f"Unknown plan: {plan_id}")
        with self._lock:
            self._user_plans[user_id] = plan_id

    def get_plan(self, user_id: str) -> PlanEntitlement:
        with self._lock:
            return PLANS[self._user_plans.get(user_id, "free")]

    def record_request(self, user_id: str, tokens: int = 0) -> Dict[str, object]:
        with self._lock:
            plan = PLANS[self._user_plans.get(user_id, "free")]
            used = self._requests.get(user_id, 0)
            if used >= plan.daily_request_limit:
                raise PermissionError(f"Daily request limit reached for plan '{plan.plan_id}' ({plan.daily_request_limit})")
            self._requests[user_id] = used + 1
            self._tokens[user_id] = self._tokens.get(user_id, 0) + max(0, tokens)
            return {
                "user_id": user_id,
                "plan": plan.plan_id,
                "requests_used": self._requests[user_id],
                "daily_limit": plan.daily_request_limit,
                "tokens_used": self._tokens[user_id],
                "errors": self._errors.get(user_id, 0),
            }

    def record_error(self, user_id: str) -> int:
        with self._lock:
            self._errors[user_id] = self._errors.get(user_id, 0) + 1
            return self._errors[user_id]
