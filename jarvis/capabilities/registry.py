"""Stage 111: Universal Access Architecture."""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional
from jarvis.security.permission_governance import RiskLevel


@dataclass
class CapabilityDescriptor:
    capability_id: str
    description: str
    permission: str
    risk: RiskLevel
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]
    enabled: bool = True
    version: str = "1.0.0"


@dataclass
class CapabilityResult:
    capability_id: str
    status: str  # ok, rejected, disabled, error
    output: Dict[str, Any] = field(default_factory=dict)
    error: str = ""


class UniversalCapabilityRegistry:
    """Unified, permission-gated capability registry with risk classification."""

    def __init__(self) -> None:
        self._caps: Dict[str, CapabilityDescriptor] = {}
        self._revoked_permissions: set = set()

    def register(self, desc: CapabilityDescriptor) -> None:
        if desc.capability_id in self._caps:
            raise ValueError(f"Duplicate capability: {desc.capability_id}")
        self._caps[desc.capability_id] = desc

    def revoke_permission(self, permission: str) -> None:
        self._revoked_permissions.add(permission)

    def set_enabled(self, capability_id: str, enabled: bool) -> None:
        if capability_id not in self._caps:
            raise KeyError(f"Unknown capability: {capability_id}")
        self._caps[capability_id].enabled = enabled

    def list_capabilities(self) -> List[str]:
        return sorted(self._caps.keys())

    def execute(self, capability_id: str, params: Optional[Dict[str, Any]] = None, approved: bool = False) -> CapabilityResult:
        desc = self._caps.get(capability_id)
        if not desc:
            return CapabilityResult(capability_id=capability_id, status="rejected", error="Unknown capability")
        if not desc.enabled:
            return CapabilityResult(capability_id=capability_id, status="disabled", error="Capability is disabled")
        if desc.permission in self._revoked_permissions:
            return CapabilityResult(capability_id=capability_id, status="rejected", error=f"Permission revoked: {desc.permission}")
        if desc.risk == RiskLevel.HIGH and not approved:
            return CapabilityResult(capability_id=capability_id, status="rejected", error="High-risk capability requires explicit approval")
        try:
            out = desc.handler(params or {})
            return CapabilityResult(capability_id=capability_id, status="ok", output=out)
        except Exception as exc:
            return CapabilityResult(capability_id=capability_id, status="error", error=str(exc))
