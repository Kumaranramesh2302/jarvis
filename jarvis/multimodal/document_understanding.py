"""Document understanding reusing Stage 11 DocumentParser and chunker."""

from __future__ import annotations

from pathlib import Path
from typing import List

from jarvis.knowledge.chunker import chunk_text
from jarvis.knowledge.document_parser import DocumentParser
from jarvis.multimodal.media_models import VisionAnalysis


class DocumentUnderstanding:
    """Extracts and chunks user-approved documents using Stage 11's DocumentParser."""

    def __init__(self, parser: DocumentParser | None = None) -> None:
        self._parser = parser or DocumentParser()

    def analyze_document(self, path: Path, question: str = "") -> VisionAnalysis:
        text = self._parser.parse(path)
        chunks: List[str] = chunk_text(text, chunk_size=600, overlap=50)
        preview = chunks[0] if chunks else ""
        summary = (
            f"Document '{path.name}' extracted ({len(chunks)} chunk(s)). "
            f"Preview: {preview[:200]}"
        )
        return VisionAnalysis(
            summary=summary,
            extracted_text=text,
            provider="stage11_document_parser",
            uncertain=not bool(text.strip()),
        )
