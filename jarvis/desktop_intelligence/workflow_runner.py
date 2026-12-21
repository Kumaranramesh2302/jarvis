"""Stage 48: Desktop workflow runner with pre/post visual state verification."""

from __future__ import annotations

from jarvis.desktop.visual_state import VisualActionVerifier, VisualStateSnapshot


class DesktopWorkflowRunner:
    def __init__(self) -> None:
        self._verifier = VisualActionVerifier()

    def verify_step(self, expected_app: str, snapshot: VisualStateSnapshot) -> tuple[bool, str]:
        return self._verifier.verify_transition(expected_app, snapshot)
