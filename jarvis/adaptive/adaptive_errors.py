"""Typed errors for JARVIS Stage 15 Adaptive subsystem."""


class AdaptiveError(RuntimeError):
    """Base exception for adaptive learning."""


class FeedbackValidationError(AdaptiveError):
    """Raised when feedback is empty or invalid."""


class AdaptationPermissionError(AdaptiveError):
    """Raised when an adaptation is attempted without explicit approval."""
