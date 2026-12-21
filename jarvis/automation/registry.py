"""Whitelisted Windows action registry with strict workspace path validation."""

from __future__ import annotations

import platform
import subprocess
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


class ActionRisk(str, Enum):
    READ_ONLY = "read_only"
    STATE_CHANGING = "state_changing"


@dataclass(frozen=True)
class ActionSpec:
    """Definition of a whitelisted automation action."""

    name: str
    description: str
    risk: ActionRisk
    handler: Callable[[Dict[str, Any], Path], str]
    required_params: tuple[str, ...] = field(default_factory=tuple)


_APPROVED_APPS = {
    "notepad": "notepad.exe",
    "calc": "calc.exe",
    "calculator": "calc.exe",
    "explorer": "explorer.exe",
}


def resolve_workspace_path(raw_path: str, workspace_root: Path) -> Path:
    """Resolve a path and enforce that it stays strictly inside workspace_root."""
    root = workspace_root.resolve()
    candidate = (root / raw_path).resolve() if not Path(raw_path).is_absolute() else Path(raw_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ValueError(
            f"Access denied: '{raw_path}' escapes the allowed workspace '{root}'."
        ) from exc
    return candidate


def _handle_system_info(_params: Dict[str, Any], _root: Path) -> str:
    return (
        f"OS: {platform.system()} {platform.release()} | "
        f"Machine: {platform.machine()} | "
        f"Python: {sys.version.split()[0]}"
    )


def _handle_list_workspace(params: Dict[str, Any], root: Path) -> str:
    target = resolve_workspace_path(str(params.get("path", ".")), root)
    if not target.exists() or not target.is_dir():
        raise ValueError(f"Directory not found: {target}")
    entries = sorted(p.name for p in target.iterdir())[:50]
    return f"Workspace ({target.name}): " + (", ".join(entries) if entries else "(empty)")


def _handle_read_file(params: Dict[str, Any], root: Path) -> str:
    target = resolve_workspace_path(str(params["path"]), root)
    if not target.is_file():
        raise ValueError(f"File not found: {target.name}")
    return target.read_text(encoding="utf-8")


def _handle_create_file(params: Dict[str, Any], root: Path) -> str:
    target = resolve_workspace_path(str(params["path"]), root)
    overwrite = bool(params.get("overwrite", False))
    if target.exists() and not overwrite:
        raise ValueError(f"File '{target.name}' already exists (overwrite=False).")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(str(params.get("content", "")), encoding="utf-8")
    return f"Created file '{target.name}' in workspace."


def _handle_open_app(params: Dict[str, Any], _root: Path) -> str:
    app_key = str(params["app"]).strip().lower()
    if app_key not in _APPROVED_APPS:
        raise ValueError(
            f"App '{app_key}' is not in the approved whitelist: {', '.join(_APPROVED_APPS)}."
        )
    exe = _APPROVED_APPS[app_key]
    subprocess.Popen([exe])
    return f"Launched approved application: {exe}"


class ActionRegistry:
    """Maintains the strict whitelist of allowed Windows and workspace actions."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self._workspace_root = (workspace_root or Path.cwd()).resolve()
        self._actions: Dict[str, ActionSpec] = {}
        self._register_defaults()

    @property
    def workspace_root(self) -> Path:
        return self._workspace_root

    def _register_defaults(self) -> None:
        self.register(
            ActionSpec(
                name="system_info",
                description="Read OS and Python runtime information.",
                risk=ActionRisk.READ_ONLY,
                handler=_handle_system_info,
            )
        )
        self.register(
            ActionSpec(
                name="list_workspace",
                description="List files in the workspace directory.",
                risk=ActionRisk.READ_ONLY,
                handler=_handle_list_workspace,
            )
        )
        self.register(
            ActionSpec(
                name="read_file",
                description="Read a text file inside the workspace.",
                risk=ActionRisk.READ_ONLY,
                handler=_handle_read_file,
                required_params=("path",),
            )
        )
        self.register(
            ActionSpec(
                name="create_file",
                description="Create or update a text file inside the workspace.",
                risk=ActionRisk.STATE_CHANGING,
                handler=_handle_create_file,
                required_params=("path",),
            )
        )
        self.register(
            ActionSpec(
                name="open_app",
                description="Open an approved Windows application (notepad, calc, explorer).",
                risk=ActionRisk.STATE_CHANGING,
                handler=_handle_open_app,
                required_params=("app",),
            )
        )

    def register(self, spec: ActionSpec) -> None:
        self._actions[spec.name] = spec

    def get(self, name: str) -> Optional[ActionSpec]:
        return self._actions.get(name)

    def list_actions(self) -> List[ActionSpec]:
        return list(self._actions.values())
