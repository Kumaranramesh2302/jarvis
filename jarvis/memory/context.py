"""Session-scoped conversation context manager."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Deque, Dict, List


@dataclass(frozen=True)
class Message:
    """Represents a single turn message in a conversation."""

    role: str  # "system" | "user" | "assistant"
    content: str
    language: str = "english"
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_chat_dict(self) -> Dict[str, str]:
        """Convert to standard role/content dictionary for AI providers."""
        return {"role": self.role, "content": self.content}


class ConversationContext:
    """Maintains a bounded sliding window of session conversation messages."""

    def __init__(self, max_turns: int = 12) -> None:
        if max_turns < 1:
            raise ValueError("max_turns must be at least 1.")
        self._max_turns = max_turns
        # Each turn has up to 2 messages (user + assistant)
        self._messages: Deque[Message] = deque(maxlen=max_turns * 2)

    @property
    def max_turns(self) -> int:
        return self._max_turns

    def add_user_message(self, content: str, language: str = "english") -> None:
        """Append a user message to the session context."""
        self._messages.append(Message(role="user", content=content, language=language))

    def add_assistant_message(self, content: str, language: str = "english") -> None:
        """Append an assistant message to the session context."""
        self._messages.append(
            Message(role="assistant", content=content, language=language)
        )

    def get_messages(self) -> List[Dict[str, str]]:
        """Return messages formatted for provider chat APIs."""
        return [msg.to_chat_dict() for msg in self._messages]

    def get_history(self) -> List[Message]:
        """Return a copy of raw Message objects."""
        return list(self._messages)

    def clear(self) -> None:
        """Clear all messages from the current session."""
        self._messages.clear()

    def __len__(self) -> int:
        return len(self._messages)
