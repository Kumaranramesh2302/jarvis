"""Stage 61: Universal Computer & Application Automation Controller."""

from typing import Any, Dict, Optional
from jarvis.security.permission_governance import PermissionGovernance, RiskLevel


class UniversalComputerController:
    """Permission-gated computer automation controller with dry-run and explicit approval."""

    ALLOWED_APPS = {"notepad", "calc", "explorer", "code"}

    def __init__(self, governance: Optional[PermissionGovernance] = None) -> None:
        self.governance = governance or PermissionGovernance()

    def execute_action(
        self,
        action_type: str,
        target: str,
        dry_run: bool = True,
        approved: bool = False,
    ) -> Dict[str, Any]:
        if action_type == "open_app" and target.lower() not in self.ALLOWED_APPS:
            return {
                "status": "rejected",
                "reason": f"Application '{target}' is not in the allowlist.",
            }

        risk = RiskLevel.LOW if dry_run else RiskLevel.HIGH
        if not dry_run and not approved:
            return {
                "status": "awaiting_approval",
                "action_type": action_type,
                "target": target,
                "risk": risk.value,
            }

        return {
            "status": "dry_run_ok" if dry_run else "executed",
            "action_type": action_type,
            "target": target,
            "risk": risk.value,
        }
