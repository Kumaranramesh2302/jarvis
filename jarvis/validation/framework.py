"""Stage 76: Real-World Validation Framework."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List


class VerificationStatus(str, Enum):
    IMPLEMENTED = "IMPLEMENTED"
    AUTOMATED_TESTED = "AUTOMATED TESTED"
    LOCAL_INTEGRATION_TESTED = "LOCAL INTEGRATION TESTED"
    LIVE_SERVICE_TESTED = "LIVE SERVICE TESTED"
    HARDWARE_TESTED = "HARDWARE TESTED"
    EXTERNALLY_VERIFIED = "EXTERNALLY VERIFIED"
    NOT_VERIFIED = "NOT VERIFIED"
    BLOCKED = "BLOCKED"


@dataclass
class ValidationResult:
    capability: str
    status: VerificationStatus
    evidence: str
    hardware_required: bool = False
    external_service_required: bool = False
    limitation: str = ""


class CapabilityRegistry:
    """Tracks JARVIS capabilities and their verified execution status."""

    def __init__(self) -> None:
        self._results: Dict[str, ValidationResult] = {}

    def register(self, result: ValidationResult) -> None:
        self._results[result.capability] = result

    def get(self, capability: str) -> ValidationResult:
        if capability not in self._results:
            raise KeyError(f"Unknown capability: {capability}")
        return self._results[capability]

    def summary(self) -> Dict[str, Any]:
        counts: Dict[str, int] = {}
        for res in self._results.values():
            counts[res.status.value] = counts.get(res.status.value, 0) + 1
        return {
            "total": len(self._results),
            "by_status": counts,
            "unverified": [r.capability for r in self._results.values() if r.status in (VerificationStatus.NOT_VERIFIED, VerificationStatus.BLOCKED)],
        }
