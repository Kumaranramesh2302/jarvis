"""Bounded specialist registry and multi-agent coordinator (Stage 23)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List


@dataclass(frozen=True)
class SpecialistSpec:
    agent_id: str
    role: str
    supported_tasks: tuple[str, ...]
    offline_capable: bool = True


@dataclass(frozen=True)
class DelegationResult:
    agent_id: str
    output: str
    verified: bool


class MultiAgentCoordinator:
    """Coordinates bounded specialist agents with depth/count limits and conflict preservation."""

    def __init__(self, max_agents: int = 6) -> None:
        self._max_agents = max_agents
        self._specialists: Dict[str, SpecialistSpec] = {}
        self._handlers: Dict[str, Callable[[str], str]] = {}

    def register(self, spec: SpecialistSpec, handler: Callable[[str], str]) -> None:
        if spec.agent_id in self._specialists:
            raise ValueError(f"Duplicate agent_id '{spec.agent_id}'.")
        if len(self._specialists) >= self._max_agents:
            raise RuntimeError("Maximum specialist agent limit reached.")
        self._specialists[spec.agent_id] = spec
        self._handlers[spec.agent_id] = handler

    def delegate(self, agent_id: str, task: str) -> DelegationResult:
        if agent_id not in self._specialists:
            raise ValueError(f"Unknown specialist '{agent_id}'.")
        out = self._handlers[agent_id](task)
        return DelegationResult(agent_id=agent_id, output=out, verified=bool(out.strip()))

    def synthesize(self, results: List[DelegationResult]) -> Dict[str, object]:
        outputs = [r.output for r in results]
        conflict = len(set(outputs)) > 1
        return {
            "agents_used": [r.agent_id for r in results],
            "outputs": outputs,
            "conflict_detected": conflict,
        }
