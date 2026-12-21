"""Stage 58: Advanced Multi-Agent Collaboration Bus."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional
import uuid


@dataclass
class AgentMessage:
    message_id: str
    sender: str
    recipient: str
    topic: str
    payload: Dict[str, Any]
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class AgentCollaborationBus:
    """In-memory structured message bus for specialized JARVIS agents."""

    def __init__(self) -> None:
        self._agents: Dict[str, Callable[[AgentMessage], Any]] = {}
        self._history: List[AgentMessage] = []

    def register_agent(self, name: str, handler: Callable[[AgentMessage], Any]) -> None:
        if not name or not callable(handler):
            raise ValueError("Agent name and callable handler are required")
        self._agents[name] = handler

    def unregister_agent(self, name: str) -> None:
        self._agents.pop(name, None)

    def send(self, sender: str, recipient: str, topic: str, payload: Optional[Dict[str, Any]] = None) -> Any:
        if recipient not in self._agents:
            raise KeyError(f"Recipient agent not registered: {recipient}")
        msg = AgentMessage(
            message_id=f"msg_{uuid.uuid4().hex[:8]}",
            sender=sender,
            recipient=recipient,
            topic=topic,
            payload=payload or {},
        )
        self._history.append(msg)
        return self._agents[recipient](msg)

    def broadcast(self, sender: str, topic: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        results: Dict[str, Any] = {}
        for name in list(self._agents.keys()):
            if name != sender:
                results[name] = self.send(sender, name, topic, payload)
        return results

    def get_history(self, limit: int = 50) -> List[AgentMessage]:
        return self._history[-limit:]
