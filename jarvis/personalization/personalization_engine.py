"""User-controlled personalization profiles, routine detection, and privacy (Stage 28)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class PersonalizationProfile:
    preferred_language: str = "auto"
    response_length: str = "concise"  # concise | detailed
    enabled: bool = True
    overrides: Dict[str, str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.overrides is None:
            self.overrides = {}


class PersonalizationEngine:
    """Manages user-controlled communication preferences and routine suggestions."""

    def __init__(self) -> None:
        self.profile = PersonalizationProfile()
        self._observed_routines: Dict[str, int] = {}

    def record_routine_observation(self, routine_name: str) -> None:
        if self.profile.enabled:
            self._observed_routines[routine_name] = self._observed_routines.get(routine_name, 0) + 1

    def suggest_routines(self, min_count: int = 3) -> List[str]:
        if not self.profile.enabled:
            return []
        return [name for name, cnt in self._observed_routines.items() if cnt >= min_count]

    def reset(self) -> None:
        self.profile = PersonalizationProfile()
        self._observed_routines.clear()
