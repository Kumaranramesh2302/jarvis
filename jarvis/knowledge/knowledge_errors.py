"""Exceptions for JARVIS Knowledge Engine."""


class KnowledgeError(RuntimeError):
    """Base exception for knowledge subsystem."""


class DocumentParseError(KnowledgeError):
    """Raised when a document cannot be parsed or exceeds safety limits."""


class ResearchError(KnowledgeError):
    """Raised when online research fails."""


class CitationError(KnowledgeError):
    """Raised when citation validation fails."""
