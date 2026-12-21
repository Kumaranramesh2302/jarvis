"""Provider-independent AI engine (the Brain) for JARVIS."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from jarvis.core.config import JarvisConfig
from jarvis.core.conversation import ConversationManager
from jarvis.core.language import LanguageAnalysis, LanguageAnalyzer
from jarvis.intelligence.cloud_provider import CloudProvider
from jarvis.intelligence.gemini_provider import GeminiProvider
from jarvis.intelligence.local_provider import LocalProvider
from jarvis.intelligence.nlu import IntentType, NaturalLanguageUnderstanding
from jarvis.intelligence.planner import TaskPlanner
from jarvis.intelligence.provider import BaseProvider, MockProvider, ProviderError
from jarvis.intelligence.reasoning import ReasoningEngine, SelfVerifier
from jarvis.memory.context import ConversationContext
from jarvis.memory.manager import MemoryManager

logger = logging.getLogger(__name__)


def build_provider(config: JarvisConfig) -> BaseProvider:
    """Instantiate the configured AI provider."""
    if config.provider_type == "local":
        return LocalProvider(
            base_url=config.local_base_url,
            model=config.local_model,
            timeout=config.request_timeout,
        )
    if config.provider_type == "cloud":
        return CloudProvider(
            api_key=config.cloud_api_key,
            base_url=config.cloud_base_url,
            model=config.cloud_model,
            timeout=config.request_timeout,
        )
    if config.provider_type == "gemini":
        return GeminiProvider(
            api_key=config.gemini_api_key,
            model=config.gemini_model,
            timeout=config.request_timeout,
        )
    return MockProvider()


@dataclass(frozen=True)
class BrainReply:
    """Structured response from JarvisBrain."""

    text: str
    analysis: LanguageAnalysis
    provider_name: str
    model_name: str
    error: Optional[str] = None


class JarvisBrain:
    """Coordinates language analysis, conversation context, and AI provider calls."""

    def __init__(
        self,
        config: JarvisConfig,
        provider: Optional[BaseProvider] = None,
        analyzer: Optional[LanguageAnalyzer] = None,
        memory_manager: Optional[MemoryManager] = None,
    ) -> None:
        self._config = config
        self._provider = provider or build_provider(config)
        self._analyzer = analyzer or LanguageAnalyzer()
        self._context = ConversationContext(max_turns=config.max_context_turns)
        self._conversation = ConversationManager(self._context)
        self._preferred_language = config.default_language
        self._active_project: Optional[str] = None
        self._nlu = NaturalLanguageUnderstanding()
        self._planner = TaskPlanner()
        self._reasoning = ReasoningEngine()
        self._verifier = SelfVerifier()
        self._memory = (
            memory_manager
            if memory_manager is not None
            else (
                MemoryManager(db_path=config.memory_db_path)
                if config.memory_enabled
                else None
            )
        )

    @property
    def provider_name(self) -> str:
        return self._provider.name

    @property
    def preferred_language(self) -> str:
        return self._preferred_language

    def set_preferred_language(self, language: str) -> None:
        """Override the response language ('auto', 'tamil', 'english', 'tanglish')."""
        normalized = language.strip().lower()
        if normalized not in JarvisConfig.VALID_LANGUAGES:
            raise ValueError(
                f"Invalid language '{language}'. Choose from: {', '.join(JarvisConfig.VALID_LANGUAGES)}."
            )
        self._preferred_language = normalized

    def clear_context(self) -> None:
        """Clear session conversation history."""
        self._conversation.reset()

    def turn_count(self) -> int:
        """Return number of messages currently stored in session context."""
        return len(self._context)

    async def respond(self, user_input: str) -> BrainReply:
        """Process user input, call the AI provider, and update session context."""
        cleaned = (user_input or "").strip()
        analysis = self._analyzer.analyze(
            cleaned, preferred_language=self._preferred_language
        )

        if not cleaned:
            return BrainReply(
                text="Please enter a message so I can help.",
                analysis=analysis,
                provider_name=self._provider.name,
                model_name="none",
                error="empty_input",
            )

        if self._memory is not None:
            mem_res = self._memory.handle_command(
                cleaned, language=analysis.primary_language
            )
            if mem_res.handled:
                if mem_res.records and mem_res.records[0].project:
                    self._active_project = mem_res.records[0].project
                return BrainReply(
                    text=mem_res.message,
                    analysis=analysis,
                    provider_name="memory",
                    model_name="sqlite",
                )

        nlu = self._nlu.analyze(cleaned, language=analysis.response_language)
        if nlu.entities.get("projects"):
            self._active_project = nlu.entities["projects"][0]

        if nlu.requires_authorization:
            return BrainReply(
                text=(
                    "Authorization required: This looks like a potentially destructive "
                    "operation. Please confirm explicitly before proceeding."
                ),
                analysis=analysis,
                provider_name="safety_gate",
                model_name="nlu",
            )

        if nlu.is_ambiguous and nlu.clarification_question:
            return BrainReply(
                text=nlu.clarification_question,
                analysis=analysis,
                provider_name="reasoning",
                model_name="nlu",
            )

        retrieved = (
            self._memory.retrieve_for_prompt(cleaned)
            if self._memory is not None
            else []
        )
        _ = self._reasoning.analyze_context(
            cleaned, nlu, retrieved, self._active_project
        )
        messages = self._conversation.build_messages(
            cleaned, analysis, retrieved_memories=retrieved
        )
        try:
            response = await self._provider.generate(messages)
        except ProviderError as exc:
            logger.warning("Provider error (%s): %s", self._provider.name, exc)
            return BrainReply(
                text=f"[Provider Error] {exc}",
                analysis=analysis,
                provider_name=self._provider.name,
                model_name="unavailable",
                error=str(exc),
            )

        verified = self._verifier.verify(response.content)
        self._conversation.record_turn(cleaned, verified.final_text, analysis)
        return BrainReply(
            text=verified.final_text,
            analysis=analysis,
            provider_name=response.provider,
            model_name=response.model,
        )
