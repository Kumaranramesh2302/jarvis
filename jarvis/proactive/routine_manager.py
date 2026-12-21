"""Stage 50: User-controlled routines."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass
class UserRoutine:
    name: str
    schedule: str
    enabled: bool = True


class RoutineManager:
    def __init__(self) -> None:
        self._routines: Dict[str, UserRoutine] = {}

    def add(self, name: str, schedule: str) -> UserRoutine:
        r = UserRoutine(name=name, schedule=schedule, enabled=True)
        self._routines[name] = r
        return r

    def disable(self, name: str) -> None:
        if name in self._routines:
            self._routines[name].enabled = False
