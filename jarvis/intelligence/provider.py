"""Abstract AI provider interface, errors, and built-in MockProvider."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List


class ProviderError(RuntimeError):
    """Base exception for AI provider failures."""


class MissingCredentialsError(ProviderError):
    """Raised when required provider credentials are missing."""


@dataclass(frozen=True)
class ProviderResponse:
    """Normalized response returned by any AI provider."""

    content: str
    model: str
    provider: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseProvider(ABC):
    """Abstract base class for local, cloud, and mock AI providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable provider identifier."""

    @abstractmethod
    async def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float = 0.7,
    ) -> ProviderResponse:
        """Generate an assistant response given chat messages."""


class MockProvider(BaseProvider):
    """Lightweight offline mock provider for development and testing."""

    def __init__(self, model: str = "jarvis-mock-v1") -> None:
        self._model = model

    @property
    def name(self) -> str:
        return "mock"

    async def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float = 0.7,
    ) -> ProviderResponse:
        if not messages:
            raise ProviderError("Cannot generate a response from empty messages.")

        system_prompt = ""
        user_messages: List[str] = []
        for msg in messages:
            if msg.get("role") == "system":
                system_prompt = msg.get("content", "")
            elif msg.get("role") == "user":
                user_messages.append(msg.get("content", ""))

        last_user = user_messages[-1] if user_messages else ""
        turn_count = len(user_messages)

        lower_sys = system_prompt.lower()
        if "tamil (unicode tamil script)" in lower_sys:
            reply = (
                f"வணக்கம்! உங்கள் கேள்வி: '{last_user}'. "
                f"(MockProvider — அமர்வு சுற்று: {turn_count})"
            )
        elif "tanglish" in lower_sys:
            reply = (
                f"Vanakkam! Neenga kettathu: '{last_user}'. "
                f"Naan ready-aa irukken! (MockProvider — turn {turn_count})"
            )
        else:
            reply = (
                f"I received your message: '{last_user}'. "
                f"(MockProvider — turn {turn_count})"
            )

        return ProviderResponse(
            content=reply,
            model=self._model,
            provider=self.name,
            metadata={"turns_seen": turn_count, "temperature": temperature},
        )
