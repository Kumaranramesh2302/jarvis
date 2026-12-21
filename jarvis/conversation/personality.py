"""Stages 101-102: Human-Like Conversation Engine & Configurable Personality."""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional
from jarvis.conversation.orchestrator import ContextualConversationOrchestrator


class ToneMode(str, Enum):
    CASUAL = "casual"
    FRIENDLY = "friendly"
    PROFESSIONAL = "professional"


@dataclass
class ConversationReply:
    text: str
    language: str
    intent: str
    tone: ToneMode
    clarification_needed: bool = False


class PersonalityEngine:
    """Configurable, context-aware personality and social intelligence engine."""

    def __init__(self, default_tone: ToneMode = ToneMode.FRIENDLY) -> None:
        self.tone = default_tone

    def set_tone(self, tone: ToneMode) -> None:
        self.tone = tone

    def is_serious_context(self, text: str) -> bool:
        lower = text.lower()
        return any(w in lower for w in ("error", "crash", "urgent", "security", "delete", "failed", "bug"))

    def is_playful(self, text: str) -> bool:
        lower = text.lower()
        return any(w in lower for w in ("bore", "joke", "enna da", "haha", "lol", "fun"))

    def format_reply(self, core_message: str, language: str, user_text: str) -> str:
        if self.is_serious_context(user_text) or self.tone == ToneMode.PROFESSIONAL:
            return core_message
        if self.is_playful(user_text) and self.tone in (ToneMode.FRIENDLY, ToneMode.CASUAL):
            if language == "tanglish":
                return f"{core_message} — sollunga, enna mission innaiku?"
            if language == "ta":
                return f"{core_message} — இன்று என்ன செய்யலாம்?"
            return f"{core_message} — what's our next mission?"
        return core_message


class HumanConversationEngine:
    """Unified multi-turn human-like conversation engine with reference resolution and honesty."""

    def __init__(self, orchestrator: Optional[ContextualConversationOrchestrator] = None) -> None:
        self.orchestrator = orchestrator or ContextualConversationOrchestrator()
        self.personality = PersonalityEngine()
        self._memory_facts: Dict[str, str] = {}

    def remember_fact(self, key: str, value: str) -> None:
        self._memory_facts[key.lower()] = value

    def forget_fact(self, key: str) -> bool:
        return self._memory_facts.pop(key.lower(), None) is not None

    def classify_intent(self, text: str) -> str:
        lower = text.lower().strip()
        if lower.endswith("?") or any(q in lower for q in ("what", "how", "why", "enna", "epdi", "என்ன")):
            return "question"
        if any(c in lower for c in ("open", "set", "run", "pannu", "fix", "create", "delete")):
            return "command"
        if self.personality.is_playful(lower):
            return "banter"
        return "statement"

    def respond(self, user_text: str) -> ConversationReply:
        turn = self.orchestrator.add_turn("user", user_text)
        intent = self.classify_intent(user_text)
        resolved = self.orchestrator.resolve_reference(user_text)

        if len(user_text.strip()) <= 2:
            return ConversationReply(
                text="Could you clarify what you'd like me to help with?",
                language=turn.language,
                intent="clarification",
                tone=self.personality.tone,
                clarification_needed=True,
            )

        base = f"Understood ({intent}): {resolved}"
        styled = self.personality.format_reply(base, turn.language, user_text)
        self.orchestrator.add_turn("assistant", styled, intent=intent)
        return ConversationReply(
            text=styled,
            language=turn.language,
            intent=intent,
            tone=self.personality.tone,
        )
