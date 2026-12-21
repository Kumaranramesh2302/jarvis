"""Vision provider abstraction with offline-first and explicit online permission."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from jarvis.multimodal.media_models import MediaAttachment, VisionAnalysis
from jarvis.multimodal.multimodal_errors import VisionProviderError


class BaseVisionProvider(ABC):
    @abstractmethod
    def analyze(
        self,
        attachment: MediaAttachment,
        prompt: str,
        extracted_text: str = "",
    ) -> VisionAnalysis:
        """Analyze an image attachment."""


class MockVisionProvider(BaseVisionProvider):
    """Offline mock vision provider for deterministic testing."""

    def analyze(
        self,
        attachment: MediaAttachment,
        prompt: str,
        extracted_text: str = "",
    ) -> VisionAnalysis:
        dims = (
            f"{attachment.width}x{attachment.height}"
            if attachment.width and attachment.height
            else "unknown dimensions"
        )
        summary = f"Image ({attachment.mime_type}, {dims})."
        if extracted_text:
            summary += f" Visible text: {extracted_text}"
        return VisionAnalysis(
            summary=summary,
            extracted_text=extracted_text,
            provider="mock_vision",
            uncertain=not bool(extracted_text),
        )


class OnlineVisionProvider(BaseVisionProvider):
    """Optional online vision provider requiring explicit permission and API key."""

    def __init__(self, api_key: Optional[str], allow_online: bool = False) -> None:
        self._api_key = (api_key or "").strip()
        self._allow_online = allow_online

    def analyze(
        self,
        attachment: MediaAttachment,
        prompt: str,
        extracted_text: str = "",
    ) -> VisionAnalysis:
        if not self._allow_online:
            raise VisionProviderError(
                "Online vision transmission is disabled in offline mode."
            )
        if not self._api_key:
            raise VisionProviderError("Online vision API key is missing.")
        raise VisionProviderError(
            "Online vision HTTP client is not configured in this environment."
        )
