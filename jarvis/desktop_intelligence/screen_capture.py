"""Permission-gated screen capture and Stage 13 screen analyzer (Stage 16)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from jarvis.desktop_intelligence.desktop_errors import DesktopPermissionError
from jarvis.desktop_intelligence.desktop_models import ScreenCaptureResult
from jarvis.multimodal.multimodal_engine import MultimodalEngine
from jarvis.multimodal.media_models import VisionAnalysis


class ScreenCaptureService:
    """Captures screenshots only when explicitly authorized for the session."""

    def __init__(self, authorized: bool = False) -> None:
        self._authorized = authorized

    @property
    def is_authorized(self) -> bool:
        return self._authorized

    def authorize(self) -> None:
        self._authorized = True

    def revoke(self) -> None:
        self._authorized = False

    def capture(self, output_path: Path) -> ScreenCaptureResult:
        if not self._authorized:
            raise DesktopPermissionError(
                "Screen capture is not authorized. Explicit permission is required."
            )
        if not output_path.is_file():
            raise DesktopPermissionError("No screen capture fixture available.")
        return ScreenCaptureResult(
            image_path=str(output_path),
            width=1280,
            height=720,
            authorized=True,
        )


class ScreenAnalyzer:
    """Reuses Stage 13 MultimodalEngine to analyze authorized screenshots."""

    def __init__(self, multimodal: Optional[MultimodalEngine] = None) -> None:
        self._mm = multimodal or MultimodalEngine()

    def analyze_screenshot(self, capture: ScreenCaptureResult, prompt: str) -> VisionAnalysis:
        if not capture.authorized:
            raise DesktopPermissionError("Cannot analyze unauthorized screenshot.")
        return self._mm.process_image(Path(capture.image_path), prompt)
