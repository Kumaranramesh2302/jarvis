"""Credential manager with token revocation and secret-safe status (Stage 17)."""

from __future__ import annotations

from typing import Dict

from jarvis.integrations.integration_errors import IntegrationAuthError


class CredentialManager:
    """Manages integration tokens without ever exposing raw values in logs."""

    def __init__(self) -> None:
        self._tokens: Dict[str, str] = {}

    def store_token(self, service_id: str, token: str) -> None:
        if not token.strip():
            raise IntegrationAuthError("Token cannot be empty.")
        self._tokens[service_id] = token.strip()

    def has_token(self, service_id: str) -> bool:
        return service_id in self._tokens

    def revoke(self, service_id: str) -> None:
        self._tokens.pop(service_id, None)
