"""Configuration management and validation for JARVIS."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


class ConfigError(ValueError):
    """Raised when configuration is invalid or incomplete."""


def _load_dotenv(env_path: Path) -> None:
    """Load key=value pairs from a .env file into os.environ if not already set."""
    if not env_path.is_file():
        return
    try:
        content = env_path.read_text(encoding="utf-8")
    except OSError:
        return

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class JarvisConfig:
    """Validated runtime configuration for JARVIS."""

    provider_type: str = "mock"
    local_base_url: str = "http://localhost:11434"
    local_model: str = "llama3.2"
    cloud_base_url: str = "https://api.openai.com/v1"
    cloud_model: str = "gpt-4o-mini"
    cloud_api_key: Optional[str] = None
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_api_key: Optional[str] = None
    request_timeout: float = 30.0
    max_context_turns: int = 12
    default_language: str = "auto"
    log_level: str = "INFO"
    memory_db_path: str = "data/jarvis_memory.db"
    memory_enabled: bool = True

    VALID_PROVIDERS = ("mock", "local", "cloud", "gemini")
    VALID_LANGUAGES = ("auto", "tamil", "english", "tanglish")

    def validate(self) -> None:
        """Validate configuration values and raise ConfigError on invalid settings."""
        if self.provider_type not in self.VALID_PROVIDERS:
            raise ConfigError(
                f"Invalid JARVIS_PROVIDER '{self.provider_type}'. "
                f"Must be one of: {', '.join(self.VALID_PROVIDERS)}."
            )
        if self.default_language not in self.VALID_LANGUAGES:
            raise ConfigError(
                f"Invalid JARVIS_DEFAULT_LANGUAGE '{self.default_language}'. "
                f"Must be one of: {', '.join(self.VALID_LANGUAGES)}."
            )
        if self.request_timeout <= 0:
            raise ConfigError("JARVIS_TIMEOUT must be greater than 0.")
        if self.max_context_turns < 1:
            raise ConfigError("JARVIS_MAX_CONTEXT_TURNS must be at least 1.")
        if not self.local_base_url.startswith(("http://", "https://")):
            raise ConfigError("JARVIS_LOCAL_URL must start with http:// or https://.")
        if not self.cloud_base_url.startswith(("http://", "https://")):
            raise ConfigError("JARVIS_CLOUD_URL must start with http:// or https://.")

    @classmethod
    def from_env(cls, env_file: Optional[Path] = None) -> "JarvisConfig":
        """Build and validate JarvisConfig from environment variables."""
        if env_file is not None:
            _load_dotenv(env_file)
        else:
            _load_dotenv(Path.cwd() / ".env")

        def _parse_float(name: str, default: float) -> float:
            raw = os.getenv(name)
            if raw is None or not raw.strip():
                return default
            try:
                return float(raw)
            except ValueError as exc:
                raise ConfigError(f"{name} must be a valid number, got '{raw}'.") from exc

        def _parse_int(name: str, default: int) -> int:
            raw = os.getenv(name)
            if raw is None or not raw.strip():
                return default
            try:
                return int(raw)
            except ValueError as exc:
                raise ConfigError(f"{name} must be a valid integer, got '{raw}'.") from exc

        cfg = cls(
            provider_type=os.getenv("JARVIS_PROVIDER", "mock").strip().lower(),
            local_base_url=os.getenv("JARVIS_LOCAL_URL", "http://localhost:11434").strip(),
            local_model=os.getenv("JARVIS_LOCAL_MODEL", "llama3.2").strip(),
            cloud_base_url=os.getenv("JARVIS_CLOUD_URL", "https://api.openai.com/v1").strip(),
            cloud_model=os.getenv("JARVIS_CLOUD_MODEL", "gpt-4o-mini").strip(),
            cloud_api_key=os.getenv("JARVIS_CLOUD_API_KEY") or os.getenv("OPENAI_API_KEY"),
            gemini_model=os.getenv("JARVIS_GEMINI_MODEL", "gemini-3.5-flash-lite").strip(),
            gemini_api_key=os.getenv("JARVIS_GEMINI_API_KEY"),
            request_timeout=_parse_float("JARVIS_TIMEOUT", 30.0),
            max_context_turns=_parse_int("JARVIS_MAX_CONTEXT_TURNS", 12),
            default_language=os.getenv("JARVIS_DEFAULT_LANGUAGE", "auto").strip().lower(),
            log_level=os.getenv("JARVIS_LOG_LEVEL", "INFO").strip().upper(),
            memory_db_path=os.getenv("JARVIS_MEMORY_DB", "data/jarvis_memory.db").strip(),
            memory_enabled=os.getenv("JARVIS_MEMORY_ENABLED", "true").strip().lower()
            in ("1", "true", "yes"),
        )
        cfg.validate()
        return cfg
