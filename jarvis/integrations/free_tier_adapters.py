"""Zero-cost pluggable provider adapter registry for JARVIS."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class FreeProviderOption:
    domain: str
    provider_id: str
    label: str
    cost: str
    requires_env: Tuple[str, ...]
    signup_url: str
    active_by_default: bool = False


FREE_PROVIDER_CATALOG: Tuple[FreeProviderOption, ...] = (
    FreeProviderOption(
        domain="ai",
        provider_id="gemini_free",
        label="Google Gemini 3.5 Flash-Lite (Free Tier)",
        cost="$0.00",
        requires_env=("JARVIS_GEMINI_API_KEY",),
        signup_url="https://aistudio.google.com/",
        active_by_default=True,
    ),
    FreeProviderOption(
        domain="stt",
        provider_id="speech_recognition_google",
        label="SpeechRecognition (Google Free Web Speech)",
        cost="$0.00",
        requires_env=(),
        signup_url="https://pypi.org/project/SpeechRecognition/",
        active_by_default=True,
    ),
    FreeProviderOption(
        domain="tts",
        provider_id="windows_sapi",
        label="Windows SAPI SpeechSynthesizer (Offline)",
        cost="$0.00",
        requires_env=(),
        signup_url="https://learn.microsoft.com/windows/",
        active_by_default=True,
    ),
    FreeProviderOption(
        domain="email",
        provider_id="gmail_oauth",
        label="Gmail API (OAuth 2.0 Minimal Scope)",
        cost="$0.00",
        requires_env=("JARVIS_GOOGLE_CLIENT_SECRET",),
        signup_url="https://console.cloud.google.com/",
    ),
    FreeProviderOption(
        domain="database",
        provider_id="sqlite_plus_supabase_free",
        label="Local SQLite + Supabase Free Tier",
        cost="$0.00",
        requires_env=("JARVIS_SUPABASE_URL", "JARVIS_SUPABASE_ANON_KEY"),
        signup_url="https://supabase.com/",
        active_by_default=True,
    ),
    FreeProviderOption(
        domain="remote",
        provider_id="lan_http_companion",
        label="Local LAN HTTP Companion Bridge",
        cost="$0.00",
        requires_env=(),
        signup_url="https://github.com/Kumaranramesh2302/jarvis",
        active_by_default=True,
    ),
    FreeProviderOption(
        domain="smart_home",
        provider_id="home_assistant_local",
        label="Home Assistant Local REST/MQTT (Open Source)",
        cost="$0.00",
        requires_env=("JARVIS_HA_URL", "JARVIS_HA_TOKEN"),
        signup_url="https://www.home-assistant.io/",
    ),
    FreeProviderOption(
        domain="automation",
        provider_id="local_sqlite_scheduler",
        label="JARVIS PersistentScheduler + ActionExecutionEngine",
        cost="$0.00",
        requires_env=(),
        signup_url="https://github.com/Kumaranramesh2302/jarvis",
        active_by_default=True,
    ),
)


def get_free_provider_status() -> Dict[str, Dict[str, object]]:
    """Return runtime readiness of every zero-cost provider without exposing secret values."""
    status: Dict[str, Dict[str, object]] = {}
    for opt in FREE_PROVIDER_CATALOG:
        missing = [k for k in opt.requires_env if not os.getenv(k, "").strip()]
        status[opt.domain] = {
            "provider_id": opt.provider_id,
            "label": opt.label,
            "cost": opt.cost,
            "ready": len(missing) == 0,
            "missing_env": missing,
            "signup_url": opt.signup_url,
        }
    return status
