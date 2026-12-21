"""Central permission governance, risk classification, and emergency stop (Stage 36)."""

from __future__ import annotations

from enum import Enum


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class PermissionGovernance:
    """Centralized risk-based authorization and global emergency stop."""

    def __init__(self) -> None:
        self._emergency_stopped = False

    @property
    def is_emergency_stopped(self) -> bool:
        return self._emergency_stopped

    def trigger_emergency_stop(self) -> None:
        self._emergency_stopped = True

    def clear_emergency_stop(self) -> None:
        self._emergency_stopped = False

    def authorize(self, risk: RiskLevel, *, confirmed: bool = False) -> bool:
        if self._emergency_stopped:
            return False
        if risk == RiskLevel.HIGH and not confirmed:
            return False
        return True
