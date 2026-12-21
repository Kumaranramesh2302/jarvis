"""Stage 46: Multimodal reasoning combining text, images, and documents."""

from __future__ import annotations

from pathlib import Path
from typing import List

from jarvis.multimodal.multimodal_engine import MultimodalEngine


class MultimodalReasoner:
    """Combines text queries with image OCR and document extractions."""

    def __init__(self, engine: MultimodalEngine | None = None) -> None:
        self._engine = engine or MultimodalEngine()

    def reason(
        self,
        query: str,
        *,
        image_paths: List[Path] | None = None,
        doc_paths: List[Path] | None = None,
    ) -> dict[str, object]:
        sources: List[str] = []
        snippets: List[str] = []
        for img in image_paths or []:
            res = self._engine.process_image(img, query)
            sources.append(str(img.name))
            snippets.append(res.summary)
        for doc in doc_paths or []:
            res = self._engine.process_document(doc, query)
            sources.append(str(doc.name))
            snippets.append(res.summary)
        return {"query": query, "sources": sources, "evidence": snippets}
