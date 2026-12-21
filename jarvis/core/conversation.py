"""Conversation orchestration and system prompt construction."""

from __future__ import annotations

from typing import Dict, List, Optional

from jarvis.core.language import LanguageAnalysis
from jarvis.memory.context import ConversationContext
from jarvis.memory.models import MemoryRecord

_BASE_SYSTEM_PROMPT = (
    "You are JARVIS, a helpful, concise, and intelligent personal AI assistant "
    "for Windows. You understand Tamil (Unicode), English, and Tanglish "
    "(Tamil-English code-switching) fluently."
)


class ConversationManager:
    """Builds provider-ready message payloads from session context and language analysis."""

    def __init__(self, context: ConversationContext) -> None:
        self._context = context

    @property
    def context(self) -> ConversationContext:
        return self._context

    def build_messages(
        self,
        user_input: str,
        analysis: LanguageAnalysis,
        retrieved_memories: Optional[List[MemoryRecord]] = None,
    ) -> List[Dict[str, str]]:
        """Build system + memory + history + current user message list without mutating context yet."""
        memory_block = ""
        if retrieved_memories:
            lines = [f"- [{m.category.value}] {m.content}" for m in retrieved_memories]
            memory_block = "\nRelevant saved memories:\n" + "\n".join(lines)

        system_content = (
            f"{_BASE_SYSTEM_PROMPT}\n"
            f"Detected input language: {analysis.primary_language} "
            f"(script={analysis.script}, confidence={analysis.confidence}).\n"
            f"Response style requirement: {analysis.style_instruction}"
            f"{memory_block}"
        )
        messages: List[Dict[str, str]] = [{"role": "system", "content": system_content}]
        messages.extend(self._context.get_messages())
        messages.append({"role": "user", "content": user_input})
        return messages

    def record_turn(
        self,
        user_input: str,
        assistant_reply: str,
        analysis: LanguageAnalysis,
    ) -> None:
        """Persist a completed user/assistant turn into session context."""
        self._context.add_user_message(user_input, language=analysis.primary_language)
        self._context.add_assistant_message(
            assistant_reply, language=analysis.response_language
        )

    def reset(self) -> None:
        """Clear the current conversation session."""
        self._context.clear()
