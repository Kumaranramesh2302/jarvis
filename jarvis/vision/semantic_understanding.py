"""Stage 16: Lightweight Desktop Semantic Understanding & Context Tracking.

Zero heavy local models, zero screenshot retention, zero fabricated observations.
Transforms real ScreenUnderstandingResult (window title + OCR lines) into structured
application category, workflow hints, error/warning/success signals, and next steps.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from jarvis.vision.screen_vision import ScreenUnderstandingResult

_APP_RULES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("code_editor", ("visual studio code", "vs code", "pycharm", "intellij", "sublime", "cursor")),
    ("browser", ("google chrome", "microsoft edge", "firefox", "brave", "opera", "safari")),
    ("terminal", ("powershell", "command prompt", "cmd.exe", "windows terminal", "bash", "wsl")),
    ("document_reader", ("adobe", "acrobat", "foxit", "sumatra", ".pdf", "pdf viewer")),
    ("file_manager", ("file explorer", "windows explorer")),
    ("text_editor", ("notepad", "notepad++")),
    ("office", ("microsoft word", "excel", "powerpoint", "outlook")),
    ("media", ("youtube", "vlc", "spotify", "media player")),
    ("system", ("settings", "task manager", "control panel", "device manager")),
)

_ERROR_RE = re.compile(
    r"(?:traceback|typeerror|syntaxerror|nameerror|valueerror|keyerror|importerror|"
    r"modulenotfounderror|permissionerror|oserror|exception|failed|error:|http\s+[45]\d\d)",
    re.IGNORECASE,
)
_WARN_RE = re.compile(r"\b(?:warning|warn|deprecated|timeout|pending)\b", re.IGNORECASE)
_OK_RE = re.compile(r"\b(?:passed|success|succeeded|completed|connected|ok\b)", re.IGNORECASE)


def classify_application(window_title: str) -> str:
    title = (window_title or "").strip().lower()
    if not title:
        return "unknown"
    for category, keywords in _APP_RULES:
        if any(k in title for k in keywords):
            return category
    return "desktop_app"


def detect_signals(text: str) -> Tuple[List[str], List[str], List[str]]:
    errors, warnings, successes = [], [], []
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if _ERROR_RE.search(line):
            errors.append(line[:180])
        elif _WARN_RE.search(line):
            warnings.append(line[:180])
        elif _OK_RE.search(line):
            successes.append(line[:180])
    return errors[:8], warnings[:6], successes[:6]


def _workflow_hint(category: str, errors: List[str], line_count: int) -> Tuple[str, str]:
    if errors:
        return (
            f"Troubleshooting an error inside {category.replace('_', ' ')}.",
            "Inspect the first highlighted error line, verify the missing/invalid input or dependency, and re-run.",
        )
    if category == "code_editor":
        return ("Editing or reviewing source code.", "Review the active file or run relevant tests.")
    if category == "browser":
        return ("Browsing a web page or dashboard.", "Summarize the visible section or verify key details.")
    if category == "terminal":
        return ("Running commands or inspecting CLI output.", "Review the latest output status before running the next command.")
    if category == "document_reader":
        return ("Reading a document or PDF.", "Ask for a summary of the currently visible page.")
    if category == "file_manager":
        return ("Browsing local folders and files.", "Open or organize the target file after checking permissions.")
    if category == "text_editor":
        return ("Reading or editing plain text notes.", "Review, summarize, or continue editing the visible note.")
    if line_count == 0:
        return ("No readable screen text detected.", "Ensure the window is visible and Screen Intelligence permission is granted.")
    return (f"Using {category.replace('_', ' ')}.", "Ask a specific question about the visible content.")


@dataclass(frozen=True)
class SemanticScreenContext:
    app_category: str
    window_title: str
    line_count: int
    paragraph_count: int
    detected_errors: List[str]
    detected_warnings: List[str]
    detected_success: List[str]
    workflow_hint: str
    suggested_next_step: str
    content_hash: str
    external_upload_allowed: bool


def analyze_screen_context(res: ScreenUnderstandingResult) -> SemanticScreenContext:
    title = res.metadata.active_window_title if res.metadata else ""
    text = res.extracted_text or ""
    category = classify_application(title)
    lines = [l for l in text.splitlines() if l.strip()]
    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    errors, warnings, successes = detect_signals(text)
    workflow, next_step = _workflow_hint(category, errors, len(lines))
    digest = hashlib.sha256(f"{title}\n{text}".encode("utf-8")).hexdigest()[:16]
    return SemanticScreenContext(
        app_category=category,
        window_title=title,
        line_count=len(lines),
        paragraph_count=len(paragraphs),
        detected_errors=errors,
        detected_warnings=warnings,
        detected_success=successes,
        workflow_hint=workflow,
        suggested_next_step=next_step,
        content_hash=digest,
        external_upload_allowed=res.external_upload_allowed,
    )


class ScreenContextTracker:
    """Bounded change-detecting tracker preventing redundant processing of unchanged screens."""

    def __init__(self) -> None:
        self.last_context: Optional[SemanticScreenContext] = None
        self.last_changed: bool = False

    def update(self, res: ScreenUnderstandingResult) -> Tuple[SemanticScreenContext, bool]:
        ctx = analyze_screen_context(res)
        changed = (
            self.last_context is None
            or self.last_context.content_hash != ctx.content_hash
        )
        self.last_context = ctx
        self.last_changed = changed
        return ctx, changed

    def clear(self) -> None:
        self.last_context = None
        self.last_changed = False
