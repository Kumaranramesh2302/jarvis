"""Stage 52: User-controlled privacy export."""

from __future__ import annotations

import json
from typing import Any, Dict

from jarvis.memory.manager import MemoryManager


class PrivacyExporter:
    def export_memories_json(self, memory_manager: MemoryManager) -> str:
        recs = memory_manager._long_term.list_all(limit=100)
        payload: Dict[str, Any] = {
            "memories": [
                {"id": r.id, "category": r.category.value, "content": r.content, "project": r.project}
                for r in recs
            ]
        }
        return json.dumps(payload, indent=2, ensure_ascii=False)
