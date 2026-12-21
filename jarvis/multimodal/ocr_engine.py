"""OCR engine abstraction with optional Tesseract and deterministic mock support."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from jarvis.multimodal.media_models import OCRResult
from jarvis.multimodal.multimodal_errors import MultimodalError


class BaseOCREngine(ABC):
    @abstractmethod
    def extract_text(self, image_path: Path) -> OCRResult:
        """Extract readable text from an image."""


class TesseractOCREngine(BaseOCREngine):
    """Offline OCR using optional `pytesseract` + `PIL`."""

    def extract_text(self, image_path: Path) -> OCRResult:
        try:
            import pytesseract  # type: ignore[import-not-found]
            from PIL import Image  # type: ignore[import-not-found]
        except ImportError as exc:
            raise MultimodalError(
                "TesseractOCREngine requires 'pytesseract' and 'Pillow' (not installed)."
            ) from exc
        with Image.open(image_path) as img:
            text = pytesseract.image_to_string(img).strip()
        return OCRResult(text=text, engine="tesseract", confidence=0.85 if text else 0.0)


class MockOCREngine(BaseOCREngine):
    """Deterministic OCR engine for automated testing."""

    def __init__(self, canned_text: str = "") -> None:
        self._canned_text = canned_text

    def extract_text(self, image_path: Path) -> OCRResult:
        return OCRResult(
            text=self._canned_text,
            engine="mock_ocr",
            confidence=0.95 if self._canned_text else 0.0,
        )
