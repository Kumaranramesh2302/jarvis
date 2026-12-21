"""Typed errors for Stage 16 Desktop Intelligence."""


class DesktopError(RuntimeError):
    """Base exception for desktop intelligence."""


class DesktopPermissionError(DesktopError):
    """Raised when screen capture or desktop interaction is not authorized."""


class ApplicationNotAllowedError(DesktopError):
    """Raised when an unapproved application is targeted."""
