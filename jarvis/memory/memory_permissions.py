"""Explicit memory permission, secret filtering, and multilingual command parsing."""

from __future__ import annotations

import re
from typing import Optional

from jarvis.memory.models import MemoryCategory, MemoryCommand

_SAVE_PATTERNS = re.compile(
    r"(?:"
    r"\bremember\s+(?:this|that)\b|"
    r"\bsave\s+(?:this|that)(?:\s+information)?\b|"
    r"\bidha\s+(?:nyabagam|remember)\s+(?:vachiko|panniko|pannungo)\b|"
    r"\bnyabagam\s+vachiko\b|"
    r"இதை\s*(?:நினைவில்|நியாபகம்)\s*(?:வைத்துக்கொள்|வச்சுக்கோ)"
    r")",
    re.IGNORECASE,
)

_LIST_PATTERNS = re.compile(
    r"(?:"
    r"\bshow\s+(?:my\s+)?saved\s+memories\b|"
    r"\bwhat\s+do\s+you\s+remember\b|"
    r"\benna\s+nyabagam\s+irukku\b|"
    r"சேமித்த\s+நினைவுகள்"
    r")",
    re.IGNORECASE,
)

_DELETE_PATTERNS = re.compile(
    r"(?:"
    r"\bforget\s+(?:this|that)(?:\s+information)?\b|"
    r"\bdelete\s+memory\s+(\d+)\b|"
    r"\bidha\s+maranthudu\b|"
    r"இதை\s*மறந்துவிடு"
    r")",
    re.IGNORECASE,
)

_UPDATE_PATTERN = re.compile(
    r"\bupdate\s+memory\s+(\d+)\s+(?:to|as)\s+(.+)$",
    re.IGNORECASE,
)

_PAUSE_PATTERN = re.compile(r"\bpause\s+memory\b", re.IGNORECASE)
_RESUME_PATTERN = re.compile(r"\bresume\s+memory\b", re.IGNORECASE)

_PROJECT_PATTERN = re.compile(
    r"\b([A-Za-z0-9_-]+)\s+project\b",
    re.IGNORECASE,
)

_SECRET_PATTERN = re.compile(
    r"(?:"
    r"\bsk-[A-Za-z0-9]{12,}\b|"
    r"\b(?:password|passwd|api_key|apikey|secret|token)\s*[:=]\s*\S+"
    r")",
    re.IGNORECASE,
)


class MemoryPermissionManager:
    """Enforces explicit user permission and secret-blocking for persistent memory."""

    def __init__(self, paused: bool = False) -> None:
        self._paused = paused

    @property
    def is_paused(self) -> bool:
        return self._paused

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    @staticmethod
    def contains_secret(text: str) -> bool:
        return bool(_SECRET_PATTERN.search(text or ""))

    @staticmethod
    def extract_project(text: str) -> Optional[str]:
        match = _PROJECT_PATTERN.search(text or "")
        if match:
            candidate = match.group(1)
            if candidate.lower() not in ("my", "the", "this", "that", "a", "intha"):
                return candidate
        return None

    def parse_command(self, text: str) -> MemoryCommand:
        cleaned = (text or "").strip()
        if not cleaned:
            return MemoryCommand(action="none")

        if _PAUSE_PATTERN.search(cleaned):
            return MemoryCommand(action="pause")
        if _RESUME_PATTERN.search(cleaned):
            return MemoryCommand(action="resume")

        upd = _UPDATE_PATTERN.search(cleaned)
        if upd:
            new_content = upd.group(2).strip()
            if self.contains_secret(new_content):
                return MemoryCommand(action="update", secret_blocked=True)
            return MemoryCommand(
                action="update",
                memory_id=int(upd.group(1)),
                content=new_content,
            )

        del_match = _DELETE_PATTERNS.search(cleaned)
        if del_match:
            mem_id = int(del_match.group(1)) if del_match.lastindex and del_match.group(1) else None
            return MemoryCommand(
                action="delete",
                memory_id=mem_id,
                project=self.extract_project(cleaned),
                content=cleaned,
            )

        if _LIST_PATTERNS.search(cleaned):
            return MemoryCommand(
                action="list",
                project=self.extract_project(cleaned),
                content=cleaned,
            )

        if _SAVE_PATTERNS.search(cleaned):
            if self.contains_secret(cleaned):
                return MemoryCommand(action="save", secret_blocked=True)

            # Strip the trigger phrase to see if actual content was provided
            stripped_content = _SAVE_PATTERNS.sub("", cleaned).strip(" .,!?:;-")
            if len(stripped_content) < 4:
                return MemoryCommand(action="save", ambiguous=True)

            project = self.extract_project(stripped_content)
            category = (
                MemoryCategory.PROJECT_MEMORY
                if project
                else MemoryCategory.PERSONAL_CONTEXT
            )
            if any(k in stripped_content.lower() for k in ("prefer", "always respond", "language")):
                category = MemoryCategory.USER_PREFERENCE
            elif any(k in stripped_content.lower() for k in ("task", "todo", "deadline", "reminder")):
                category = MemoryCategory.TASK_MEMORY

            return MemoryCommand(
                action="save",
                category=category,
                project=project,
                content=stripped_content,
            )

        return MemoryCommand(action="none", project=self.extract_project(cleaned))
