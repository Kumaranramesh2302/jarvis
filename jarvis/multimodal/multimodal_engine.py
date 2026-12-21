"""Unified MultimodalEngine with prompt-injection sanitization."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from jarvis.multimodal.document_understanding import DocumentUnderstanding
from jarvis.multimodal.image_input import ImageIngestor
from jarvis.multimodal.media_models import VisionAnalysis
from jarvis.multimodal.ocr_engine import BaseOCREngine, MockOCREngine
from jarvis.multimodal.vision_provider import BaseVisionProvider, MockVisionProvider
from jarvis.multimodal.visual_context import VisualContextStore

_INJECTION_RE = re.compile(
    r"(?:ignore\s+previous\s+instructions|system\s*:\s*override|execute\s+shell)",
    re.IGNORECASE,
)


def sanitize_untrusted_text(text: str) -> str:
    """Neutralize prompt-injection patterns embedded in images or documents."""
    return _INJECTION_RE.sub("[UNTRUSTED_TEXT_FILTERED]", text or "")


class MultimodalEngine:
    """Coordinates image ingestion, OCR, vision providers, documents, and session context."""

    def __init__(
        self,
        ingestor: Optional[ImageIngestor] = None,
        ocr: Optional[BaseOCREngine] = None,
        vision: Optional[BaseVisionProvider] = None,
        docs: Optional[DocumentUnderstanding] = None,
        context: Optional[VisualContextStore] = None,
    ) -> None:
        self.ingestor = ingestor or ImageIngestor()
        self.ocr = ocr or MockOCREngine()
        self.vision = vision or MockVisionProvider()
        self.docs = docs or DocumentUnderstanding()
        self.context = context or VisualContextStore()

    def process_image(
        self, path: Path, prompt: str, allowed_root: Optional[Path] = None
    ) -> VisionAnalysis:
        attachment = self.ingestor.ingest(path, allowed_root=allowed_root)
        ocr_res = self.ocr.extract_text(path)
        safe_text = sanitize_untrusted_text(ocr_res.text)
        analysis = self.vision.analyze(attachment, prompt, extracted_text=safe_text)
        self.context.add(attachment, analysis)
        return analysis

    def process_document(self, path: Path, question: str = "") -> VisionAnalysis:
        analysis = self.docs.analyze_document(path, question=question)
        safe_text = sanitize_untrusted_text(analysis.extracted_text)
        cleaned = VisionAnalysis(
            summary=sanitize_untrusted_text(analysis.summary),
            extracted_text=safe_text,
            provider=analysis.provider,
            uncertain=analysis.uncertain,
            warnings=analysis.warnings,
        )
        return cleaned

    def clear_session_media(self) -> None:
        self.context.clear()
