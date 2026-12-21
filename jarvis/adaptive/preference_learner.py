"""User-approved preference learner with explicit priority and rollback."""

from __future__ import annotations

from typing import Dict, Optional


class PreferenceLearner:
    """Manages explicit and proposed preferences; explicit always takes priority."""

    def __init__(self) -> None:
        self._explicit: Dict[str, str] = {}
        self._proposals: Dict[str, str] = {}

    def set_explicit(self, key: str, value: str) -> None:
        self._explicit[key] = value
        self._proposals.pop(key, None)

    def propose(self, key: str, value: str) -> bool:
        if key in self._explicit:
            return False  # Explicit preference takes priority
        self._proposals[key] = value
        return True

    def approve_proposal(self, key: str) -> bool:
        if key not in self._proposals:
            return False
        self._explicit[key] = self._proposals.pop(key)
        return True

    def get(self, key: str) -> Optional[str]:
        return self._explicit.get(key)

    def get_proposal(self, key: str) -> Optional[str]:
        return self._proposals.get(key)
