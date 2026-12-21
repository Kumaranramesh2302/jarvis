"""Visual state verification and unexpected-dialog detection (Stage 33)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class VisualStateSnapshot:
    active_app: str
    window_title: str
    visible_dialogs: List[str]


class VisualActionVerifier:
    """Verifies desktop state transitions and detects unexpected dialogs."""

    def verify_transition(
        self, expected_app: str, snapshot: VisualStateSnapshot
    ) -> tuple[bool, str]:
        if snapshot.visible_dialogs:
            return False, f"Unexpected dialog detected: {snapshot.visible_dialogs[0]}"
        if snapshot.active_app.lower() != expected_app.lower():
            return False, f"Expected '{expected_app}', observed '{snapshot.active_app}'."
        return True, "Visual state verified."
