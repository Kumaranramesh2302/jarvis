"""Typed errors for Stage 17 External Integrations."""


class IntegrationError(RuntimeError):
    """Base exception for external integrations."""


class IntegrationAuthError(IntegrationError):
    """Raised when credentials are missing, expired, or revoked."""


class IntegrationApprovalError(IntegrationError):
    """Raised when an external write action lacks explicit approval."""
