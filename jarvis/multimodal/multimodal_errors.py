"""Typed errors for JARVIS Stage 13 Multimodal subsystem."""


class MultimodalError(RuntimeError):
    """Base exception for multimodal processing."""


class MediaValidationError(MultimodalError):
    """Raised when an uploaded image or document fails validation."""


class VisionProviderError(MultimodalError):
    """Raised when a vision provider is unavailable, unauthorized, or fails."""
