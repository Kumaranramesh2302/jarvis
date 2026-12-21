"""Stage 49: ConnectorRegistry and OAuth PKCE state validation."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class ConnectorManifest:
    connector_id: str
    category: str
    auth_method: str
    scopes: tuple[str, ...]


class ConnectorRegistry:
    def __init__(self) -> None:
        self._connectors: Dict[str, ConnectorManifest] = {}

    def register(self, manifest: ConnectorManifest) -> None:
        self._connectors[manifest.connector_id] = manifest

    def get(self, connector_id: str) -> ConnectorManifest | None:
        return self._connectors.get(connector_id)


class OAuthStateManager:
    def __init__(self) -> None:
        self._states: set[str] = set()

    def create_state(self) -> str:
        st = secrets.token_urlsafe(16)
        self._states.add(st)
        return st

    def consume_state(self, state: str) -> bool:
        if state in self._states:
            self._states.remove(state)
            return True
        return False
