"""Stage 143: Autonomous Software Engineering Engine (UNDERSTAND -> PLAN -> BACKUP -> CODE -> TEST -> DEBUG -> VERIFY -> REPORT)."""

from __future__ import annotations

import ast
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from jarvis.autonomous.stage141_orchestrator import parse_unittest_report
from jarvis.autonomous.stage142_env import WorkspaceDevExecutor, inspect_dev_environment


@dataclass
class EngineeringReport:
    objective: str
    phases_completed: List[str] = field(default_factory=list)
    changed_files: List[str] = field(default_factory=list)
    diffs: Dict[str, str] = field(default_factory=dict)
    tests_ran: int = 0
    passed: bool = False
    debug_attempts: int = 0
    last_error: str = ""
    rolled_back: bool = False


def parse_dev_command(text: str) -> str:
    """Parse natural English, Tamil, and Tanglish development commands."""
    low = text.lower()
    if any(k in low for k in ("inspect", "scan", "structure", "ஆய்வு")):
        return "inspect"
    if any(k in low for k in ("fix", "debug", "error", "சரி")):
        return "debug"
    if any(k in low for k in ("continue", "next", "resume", "தொடர்")):
        return "continue"
    if any(k in low for k in ("status", "mudichirukka", "report", "நிலை")):
        return "status"
    return "develop"


class AutonomousEngineeringEngine:
    """Multi-file autonomous software engineering engine with bounded debug retries."""

    def __init__(
        self,
        workspace: Path,
        *,
        max_debug_retries: int = 2,
        notify: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.workspace = workspace.resolve()
        self.executor = WorkspaceDevExecutor(self.workspace)
        self.env = inspect_dev_environment()
        self.max_debug_retries = max(0, min(3, max_debug_retries))
        self.notify = notify or (lambda _m: None)

    def _ensure_in_workspace(self, rel_path: str) -> Path:
        target = (self.workspace / rel_path).resolve()
        if not str(target).startswith(str(self.workspace)):
            raise PermissionError(f"Path '{rel_path}' is outside approved workspace.")
        return target

    def understand_project(self) -> Dict[str, Any]:
        """Read Python files in the workspace and summarize modules/symbols."""
        modules: Dict[str, List[str]] = {}
        for py_file in sorted(self.workspace.rglob("*.py")):
            if "__pycache__" in py_file.parts:
                continue
            rel = str(py_file.relative_to(self.workspace))
            try:
                tree = ast.parse(py_file.read_text(encoding="utf-8"))
                symbols = [
                    node.name
                    for node in tree.body
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                ]
            except SyntaxError:
                symbols = []
            modules[rel] = symbols
        return {"workspace": str(self.workspace), "modules": modules}

    def run_engineering_cycle(
        self,
        objective: str,
        *,
        planned_edits: Dict[str, str],
        test_command: Optional[List[str]] = None,
        debugger: Optional[Callable[[str, Dict[str, str]], Dict[str, str]]] = None,
        rollback_on_complete: bool = False,
    ) -> EngineeringReport:
        report = EngineeringReport(objective=objective)

        # 1. UNDERSTAND
        self.notify("[UNDERSTAND] Scanning workspace...")
        self.understand_project()
        report.phases_completed.append("UNDERSTAND")

        # 2. PLAN
        report.phases_completed.append("PLAN")

        # 3. BACKUP
        self.notify("[BACKUP] Creating file checkpoints...")
        for rel in planned_edits:
            self._ensure_in_workspace(rel)
            self.executor.checkpoint_file(rel)
        report.phases_completed.append("BACKUP")

        # 4. CODE
        self.notify("[CODE] Applying multi-file edits...")
        for rel, content in planned_edits.items():
            res = self.executor.apply_text_change(rel, content)
            report.changed_files.append(rel)
            report.diffs[rel] = res["diff"]
        report.phases_completed.append("CODE")

        # 5. TEST & 6. DEBUG
        cmd = test_command or [sys.executable, "-m", "unittest", "discover", "-s", ".", "-q"]
        for attempt in range(self.max_debug_retries + 1):
            self.notify(f"[TEST] Running tests (attempt {attempt + 1})...")
            proc = subprocess.run(
                cmd,
                cwd=str(self.workspace),
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            output = proc.stdout + "\n" + proc.stderr
            parsed = parse_unittest_report(output)
            report.tests_ran = parsed["tests_ran"]
            report.passed = parsed["passed"]
            if parsed["passed"]:
                break
            report.last_error = output.strip()[-800:]
            if debugger is None or attempt >= self.max_debug_retries:
                break
            report.debug_attempts += 1
            self.notify(f"[DEBUG] Fixing failure (retry {report.debug_attempts})...")
            fixes = debugger(report.last_error, dict(planned_edits))
            for rel, fixed_content in fixes.items():
                self._ensure_in_workspace(rel)
                res = self.executor.apply_text_change(rel, fixed_content)
                report.diffs[rel] = res["diff"]

        report.phases_completed.append("TEST")
        if report.debug_attempts > 0:
            report.phases_completed.append("DEBUG")

        # 7. VERIFY & 8. REPORT
        report.phases_completed.append("VERIFY")
        if rollback_on_complete:
            for rel in list(report.changed_files):
                self.executor.rollback_file(rel)
            report.rolled_back = True
        report.phases_completed.append("REPORT")
        return report
