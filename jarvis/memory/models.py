"""Data models for JARVIS Stage 3 Persistent Memory."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class MemoryCategory(str, Enum):
    USER_PREFERENCE = "user_preference"
    PERSONAL_CONTEXT = "personal_context"
    PROJECT_MEMORY = "project_memory"
    CONVERSATION_MEMORY = "conversation_memory"
    TASK_MEMORY = "task_memory"


class PermissionStatus(str, Enum):
    EXPLICIT_APPROVED = "explicit_approved"
    PAUSED = "paused"
    DENIED = "denied"


@dataclass(frozen=True)
class MemoryRecord:
    """Represents a single persisted memory entry."""

    id: Optional[int]
    category: MemoryCategory
    content: str
    project: Optional[str] = None
    importance: float = 0.5
    permission_status: PermissionStatus = PermissionStatus.EXPLICIT_APPROVED
    language: str = "english"
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@dataclass(frozen=True)
class MemoryCommand:
    """Parsed user intent regarding persistent memory."""

    action: str  # "save" | "list" | "retrieve" | "update" | "delete" | "pause" | "resume" | "none"
    category: MemoryCategory = MemoryCategory.CONVERSATION_MEMORY
    project: Optional[str] = None
    content: str = ""
    memory_id: Optional[int] = None
    ambiguous: bool = False
    secret_blocked: bool = False
