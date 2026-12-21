"""Skill manifest, registry, permissions, and execution engine (Stage 25)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Set


@dataclass(frozen=True)
class SkillManifest:
    skill_id: str
    name: str
    version: str
    description: str
    required_permissions: tuple[str, ...] = field(default_factory=tuple)
    offline_capable: bool = True


class SkillEngine:
    """Manages skill installation approval, permissions, and safe execution."""

    def __init__(self) -> None:
        self._skills: Dict[str, tuple[SkillManifest, Callable[[Dict[str, Any]], str]]] = {}
        self._granted: Dict[str, Set[str]] = {}

    def install(
        self,
        manifest: SkillManifest,
        handler: Callable[[Dict[str, Any]], str],
        *,
        approved: bool = False,
    ) -> None:
        if not approved:
            raise PermissionError("Explicit user approval required to install skill.")
        if manifest.skill_id in self._skills:
            raise ValueError(f"Duplicate skill_id '{manifest.skill_id}'.")
        self._skills[manifest.skill_id] = (manifest, handler)

    def grant_permission(self, skill_id: str, permission: str) -> None:
        self._granted.setdefault(skill_id, set()).add(permission)

    def uninstall(self, skill_id: str) -> bool:
        self._granted.pop(skill_id, None)
        return self._skills.pop(skill_id, None) is not None

    def execute(self, skill_id: str, args: Dict[str, Any]) -> str:
        if skill_id not in self._skills:
            raise ValueError(f"Skill '{skill_id}' is not installed.")
        manifest, handler = self._skills[skill_id]
        granted = self._granted.get(skill_id, set())
        for req in manifest.required_permissions:
            if req not in granted:
                raise PermissionError(
                    f"Skill '{skill_id}' lacks required permission '{req}'."
                )
        return handler(args)
