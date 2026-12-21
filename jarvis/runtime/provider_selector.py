"""Hardware-aware and privacy-preserving provider selection (Stage 35)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RuntimeSelection:
    provider: str
    reason: str


class ProviderSelector:
    """Selects local/offline providers first and blocks external fallback for private data."""

    def select(
        self,
        *,
        local_available: bool,
        online_allowed: bool,
        contains_private_data: bool,
    ) -> RuntimeSelection:
        if local_available:
            return RuntimeSelection("local", "Local runtime available.")
        if contains_private_data or not online_allowed:
            return RuntimeSelection("mock", "Offline/private fallback; external provider blocked.")
        return RuntimeSelection("cloud", "Online provider permitted.")
