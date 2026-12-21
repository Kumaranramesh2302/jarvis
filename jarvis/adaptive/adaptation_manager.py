"""Controlled adaptation manager with explicit approval and rollback."""

from __future__ import annotations

from typing import Dict, List

from jarvis.adaptive.adaptive_errors import AdaptationPermissionError
from jarvis.adaptive.feedback_models import AdaptationProposal
from jarvis.adaptive.preference_learner import PreferenceLearner


class AdaptationManager:
    """Applies adaptations only after explicit approval and supports rollback."""

    def __init__(self, preferences: PreferenceLearner) -> None:
        self._prefs = preferences
        self._proposals: Dict[str, AdaptationProposal] = {}
        self.audit_history: List[str] = []

    def submit(self, proposal: AdaptationProposal) -> None:
        self._proposals[proposal.proposal_id] = proposal

    def approve_and_apply(self, proposal_id: str, *, confirmed: bool = False) -> None:
        if not confirmed:
            raise AdaptationPermissionError(
                "Explicit authorization required to apply adaptation."
            )
        prop = self._proposals[proposal_id]
        prop.approved = True
        self._prefs.set_explicit(prop.setting_key, prop.proposed_value)
        self.audit_history.append(f"applied:{proposal_id}:{prop.setting_key}={prop.proposed_value}")

    def rollback(self, proposal_id: str) -> None:
        prop = self._proposals[proposal_id]
        prop.rolled_back = True
        self._prefs.set_explicit(prop.setting_key, prop.current_value)
        self.audit_history.append(f"rollback:{proposal_id}:{prop.setting_key}={prop.current_value}")
