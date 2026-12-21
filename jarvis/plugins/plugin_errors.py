"""Exceptions for JARVIS plugin system."""


class PluginError(RuntimeError):
    """Base exception for plugin failures."""


class ManifestValidationError(PluginError):
    """Raised when a plugin manifest is invalid or incompatible."""


class PluginPermissionError(PluginError):
    """Raised when a plugin lacks a required permission."""


class PluginExecutionError(PluginError):
    """Raised when a plugin tool execution fails or times out."""
