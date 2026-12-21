"""Unified MemoryManager coordinating permissions, storage, and retrieval."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from jarvis.memory.long_term import LongTermMemory
from jarvis.memory.memory_permissions import MemoryPermissionManager
from jarvis.memory.models import MemoryRecord
from jarvis.memory.retrieval import MemoryRetriever
from jarvis.memory.storage import SQLiteMemoryStorage


@dataclass(frozen=True)
class MemoryActionResult:
    """Result of handling an explicit memory command."""

    handled: bool
    message: str = ""
    records: tuple[MemoryRecord, ...] = ()


class MemoryManager:
    """Coordinates explicit memory commands and context retrieval."""

    def __init__(
        self,
        db_path: str | Path = "data/jarvis_memory.db",
        paused: bool = False,
    ) -> None:
        self._storage = SQLiteMemoryStorage(db_path=db_path)
        self._long_term = LongTermMemory(self._storage)
        self._retriever = MemoryRetriever(self._long_term)
        self._permissions = MemoryPermissionManager(paused=paused)

    @property
    def is_paused(self) -> bool:
        return self._permissions.is_paused

    def handle_command(self, text: str, language: str = "english") -> MemoryActionResult:
        """Process explicit memory commands (save, list, update, delete, pause, resume)."""
        cmd = self._permissions.parse_command(text)
        if cmd.action == "none":
            return MemoryActionResult(handled=False)

        if cmd.action == "pause":
            self._permissions.pause()
            return MemoryActionResult(True, "Persistent memory saving is now paused.")

        if cmd.action == "resume":
            self._permissions.resume()
            return MemoryActionResult(True, "Persistent memory saving is resumed.")

        if cmd.secret_blocked:
            return MemoryActionResult(
                True,
                "For your security, I cannot save passwords, API keys, or secrets in memory.",
            )

        if cmd.action == "save":
            if self._permissions.is_paused:
                return MemoryActionResult(
                    True,
                    "Memory saving is currently paused. Say 'resume memory' to re-enable.",
                )
            if cmd.ambiguous:
                return MemoryActionResult(
                    True,
                    "Please specify what you would like me to remember.",
                )
            rec = self._long_term.save(
                content=cmd.content,
                category=cmd.category,
                project=cmd.project,
                language=language,
            )
            proj_note = f" (project: {rec.project})" if rec.project else ""
            return MemoryActionResult(
                True,
                f"Saved to memory #{rec.id}{proj_note}: {rec.content}",
                records=(rec,),
            )

        if cmd.action == "list":
            recs = self._long_term.list_all(project=cmd.project, limit=10)
            if not recs:
                return MemoryActionResult(True, "No saved memories found.")
            lines = [
                f"#{r.id} [{r.category.value}"
                + (f" | {r.project}" if r.project else "")
                + f"]: {r.content}"
                for r in recs
            ]
            return MemoryActionResult(
                True,
                "Saved memories:\n" + "\n".join(lines),
                records=tuple(recs),
            )

        if cmd.action == "update":
            if cmd.memory_id is None:
                return MemoryActionResult(True, "Please provide a valid memory ID to update.")
            updated = self._long_term.update(cmd.memory_id, cmd.content)
            if not updated:
                return MemoryActionResult(
                    True, f"Memory #{cmd.memory_id} was not found."
                )
            return MemoryActionResult(True, f"Updated memory #{cmd.memory_id}.")

        if cmd.action == "delete":
            if cmd.memory_id is None:
                return MemoryActionResult(
                    True,
                    "Please specify the memory ID to delete (e.g., 'Delete memory 1').",
                )
            deleted = self._long_term.delete(cmd.memory_id)
            if not deleted:
                return MemoryActionResult(
                    True, f"Memory #{cmd.memory_id} was not found; nothing was deleted."
                )
            return MemoryActionResult(True, f"Deleted memory #{cmd.memory_id} from database.")

        return MemoryActionResult(handled=False)

    def retrieve_for_prompt(self, query: str, top_k: int = 3) -> List[MemoryRecord]:
        """Retrieve relevant memories for the current query with project isolation."""
        project = self._permissions.extract_project(query)
        return self._retriever.retrieve(query=query, project=project, top_k=top_k)
