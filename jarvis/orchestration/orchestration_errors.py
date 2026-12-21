"""Typed errors for JARVIS Stage 14 Orchestration."""


class OrchestrationError(RuntimeError):
    """Base exception for orchestration."""


class WorkflowValidationError(OrchestrationError):
    """Raised when a workflow graph has cycles or invalid references."""


class ApprovalRequiredError(OrchestrationError):
    """Raised when a Level 3 consequential step lacks valid approval."""


class WorkflowExecutionError(OrchestrationError):
    """Raised when workflow execution fails."""
