"""Stage 142: Real Development Environment Inspection, Safe Workspace Executor, and Checkpoint/Rollback."""

from __future__ import annotations

import difflib
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


@dataclass(frozen=True)
class DevEnvironmentInfo:
    antigravity_dir: Optional[str]
    agy_cli_path: Optional[str]
    git_path: Optional[str]
    python_path: str


def inspect_dev_environment() -> DevEnvironmentInfo:
    """Inspect actual Windows paths for Antigravity, agy CLI, Git, and Python."""
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    ag_dir = local_app / "Programs" / "antigravity"
    agy_cli = shutil.which("agy")
    git_path = shutil.which("git")
    if not git_path:
        for candidate in (
            Path("C:/Program Files/Git/cmd/git.exe"),
            Path("C:/Program Files (x86)/Git/cmd/git.exe"),
            local_app / "Programs" / "Git" / "cmd" / "git.exe",
        ):
            if candidate.is_file():
                git_path = str(candidate)
                break
    return DevEnvironmentInfo(
        antigravity_dir=str(ag_dir) if ag_dir.is_dir() else None,
        agy_cli_path=agy_cli,
        git_path=git_path,
        python_path=shutil.which("python") or os.sys.executable,
    )


class WorkspaceDevExecutor:
    """Executes bounded, reversible workspace edits with Git or file-backup checkpoints."""

    def __init__(
        self,
        workspace: Path,
        approval_gate: Optional[Callable[[str], bool]] = None,
    ) -> None:
        self.workspace = workspace
        self.env = inspect_dev_environment()
        self.approval_gate = approval_gate or (lambda _op: False)
        self._backups: Dict[Path, Optional[str]] = {}

    def checkpoint_file(self, rel_path: str) -> None:
        target = self.workspace / rel_path
        self._backups[target] = (
            target.read_text(encoding="utf-8") if target.is_file() else None
        )

    def apply_text_change(self, rel_path: str, new_content: str) -> Dict[str, Any]:
        target = self.workspace / rel_path
        if target not in self._backups:
            self.checkpoint_file(rel_path)
        old_content = self._backups[target] or ""
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(new_content, encoding="utf-8")
        diff = "".join(
            difflib.unified_diff(
                old_content.splitlines(keepends=True),
                new_content.splitlines(keepends=True),
                fromfile=f"a/{rel_path}",
                tofile=f"b/{rel_path}",
            )
        )
        return {
            "execution_source": "workspace_executor",
            "file": rel_path,
            "diff": diff,
        }

    def rollback_file(self, rel_path: str) -> bool:
        target = self.workspace / rel_path
        if target not in self._backups:
            return False
        prev = self._backups.pop(target)
        if prev is None:
            if target.is_file():
                target.unlink()
        else:
            target.write_text(prev, encoding="utf-8")
        return True

    def run_destructive_operation(self, description: str) -> Dict[str, Any]:
        if not self.approval_gate(description):
            return {"approved": False, "executed": False, "reason": "Approval required."}
        return {"approved": True, "executed": True, "description": description}
