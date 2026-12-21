"""Stage 59: Advanced Human Conversation & Contextual Interaction."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ConversationTurn:
    role: str
    text: str
    language: str
    intent: str = "general"


class ContextualConversationOrchestrator:
    """Maintains multi-turn Tamil/English/Tanglish conversation state and resolves references."""

    def __init__(self, max_turns: int = 20) -> None:
        self.max_turns = max_turns
        self._turns: List[ConversationTurn] = []
        self._active_topic: Optional[str] = None
        self._preferred_language: str = "en"

    def detect_style(self, text: str) -> str:
        if any("\u0b80" <= ch <= "\u0bff" for ch in text):
            return "ta"
        tanglish_markers = ("pannu", "irukka", "enna", "naalaikku", "innum", "pathi", "epdi", "vanakkam")
        lower = text.lower()
        if any(marker in lower for marker in tanglish_markers):
            return "tanglish"
        return "en"

    def add_turn(self, role: str, text: str, intent: str = "general") -> ConversationTurn:
        lang = self.detect_style(text)
        if role == "user":
            self._preferred_language = lang
            if len(text.split()) >= 3:
                self._active_topic = text[:60]
        turn = ConversationTurn(role=role, text=text, language=lang, intent=intent)
        self._turns.append(turn)
        if len(self._turns) > self.max_turns:
            self._turns = self._turns[-self.max_turns :]
        return turn

    def resolve_reference(self, text: str) -> str:
        lower = text.lower()
        if self._active_topic and any(ref in lower for ref in ("that", "it", "idha", "indha")):
            return f"{text} [context: {self._active_topic}]"
        return text

    def get_state(self) -> Dict[str, object]:
        return {
            "turn_count": len(self._turns),
            "preferred_language": self._preferred_language,
            "active_topic": self._active_topic,
        }
