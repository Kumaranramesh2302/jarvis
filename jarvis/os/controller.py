"""Stage 63: Intelligent Personal Operating System Controller."""

from typing import Any, Dict, Optional
from jarvis.reasoning.engine import AdvancedReasoningEngine
from jarvis.conversation.orchestrator import ContextualConversationOrchestrator
from jarvis.voice.ambient import AmbientVoiceController
from jarvis.computer.controller import UniversalComputerController


class PersonalOSController:
    """Unified Personal OS shell coordinating conversation, reasoning, voice, and automation."""

    def __init__(self, hub: Optional[Any] = None) -> None:
        self.hub = hub
        self.reasoning = AdvancedReasoningEngine()
        self.conversation = ContextualConversationOrchestrator()
        self.voice = AmbientVoiceController()
        self.computer = UniversalComputerController()

    def handle_request(self, text: str) -> Dict[str, Any]:
        turn = self.conversation.add_turn("user", text)
        resolved = self.conversation.resolve_reference(text)
        plan = self.reasoning.decompose_goal(resolved, {"language": turn.language})
        verification = self.reasoning.verify_plan(plan.plan_id)
        return {
            "language": turn.language,
            "resolved_input": resolved,
            "plan_id": plan.plan_id,
            "plan_valid": verification["valid"],
            "voice_status": self.voice.status(),
        }
