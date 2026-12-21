"""Long-term persistent memory operations."""

from __future__ import annotations

from typing import List, Optional

from jarvis.memory.models import MemoryCategory, MemoryRecord, PermissionStatus
from jarvis.memory.storage import SQLiteMemoryStorage


class LongTermMemory:
    """High-level interface for persistent memory storage."""

    def __init__(self, storage: SQLiteMemoryStorage) -> None:
        self._storage = storage

    def save(
        self,
        content: str,
        category: MemoryCategory = MemoryCategory.PERSONAL_CONTEXT,
        project: Optional[str] = None,
        importance: float = 0.7,
        language: str = "english",
    ) -> MemoryRecord:
        record = MemoryRecord(
            id=None,
            category=category,
            content=content,
            project=project,
            importance=importance,
            permission_status=PermissionStatus.EXPLICIT_APPROVED,
            language=language,
        )
        return self._storage.insert_memory(record)

    def get(self, memory_id: int) -> Optional[MemoryRecord]:
        return self._storage.get_memory(memory_id)

    def list_all(
        self,
        category: Optional[MemoryCategory] = None,
        project: Optional[str] = None,
        limit: int = 50,
    ) -> List[MemoryRecord]:
        return self._storage.list_memories(category=category, project=project, limit=limit)

    def update(self, memory_id: int, new_content: str) -> bool:
        return self._storage.update_memory(memory_id, new_content)

    def delete(self, memory_id: int) -> bool:
        return self._storage.delete_memory(memory_id)
