"""Zero-cost Google Gemini AI provider (Google AI Studio REST API)."""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from jarvis.intelligence.provider import (
    BaseProvider,
    MissingCredentialsError,
    ProviderError,
    ProviderResponse,
)


class QuotaExceededError(ProviderError):
    """Raised when the free-tier Gemini API quota is exhausted (hard failure)."""


FREE_TIER_MODELS = frozenset(
    {
        "gemini-3.5-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-flash-latest",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
    }
)
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


class GeminiProvider(BaseProvider):
    """Connects to Google AI Studio Gemini API using free-tier models only."""

    def __init__(
        self,
        api_key: Optional[str],
        model: str = DEFAULT_GEMINI_MODEL,
        timeout: float = 30.0,
        max_retries: int = 2,
        base_url: str = GEMINI_API_BASE,
    ) -> None:
        self._api_key = (api_key or "").strip()
        self._model = (model or DEFAULT_GEMINI_MODEL).strip()
        if self._model not in FREE_TIER_MODELS:
            raise ProviderError(
                f"Model '{self._model}' is not in the zero-cost free-tier allowlist: "
                f"{', '.join(sorted(FREE_TIER_MODELS))}."
            )
        self._timeout = timeout
        self._max_retries = max(0, max_retries)
        self._base_url = base_url.rstrip("/")

    @property
    def name(self) -> str:
        return "gemini"

    def _ensure_credentials(self) -> str:
        if not self._api_key:
            raise MissingCredentialsError(
                "Gemini API key is missing. Set JARVIS_GEMINI_API_KEY in your "
                "environment or .env file."
            )
        return self._api_key

    @staticmethod
    def _build_payload(
        messages: List[Dict[str, str]], temperature: float
    ) -> Dict[str, Any]:
        system_parts: List[str] = []
        contents: List[Dict[str, Any]] = []

        for msg in messages:
            role = (msg.get("role") or "user").strip().lower()
            text = msg.get("content") or ""
            if role == "system":
                if text:
                    system_parts.append(text)
            elif role == "assistant":
                contents.append({"role": "model", "parts": [{"text": text}]})
            else:
                contents.append({"role": "user", "parts": [{"text": text}]})

        if not contents:
            contents.append({"role": "user", "parts": [{"text": "Hello"}]})

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {"temperature": temperature},
        }
        if system_parts:
            payload["systemInstruction"] = {
                "parts": [{"text": "\n\n".join(system_parts)}]
            }
        return payload

    def _post_sync(self, payload: Dict[str, Any], api_key: str) -> Dict[str, Any]:
        url = f"{self._base_url}/models/{self._model}:generateContent"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body)
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="ignore")
            except Exception:
                pass
            if exc.code == 429 or "RESOURCE_EXHAUSTED" in err_body:
                raise QuotaExceededError(
                    "Gemini free-tier quota exceeded (HTTP 429). "
                    "Hard-failing to prevent any paid usage."
                ) from exc
            if exc.code in (401, 403) or "API_KEY_INVALID" in err_body:
                raise ProviderError(
                    "Gemini API key is invalid or unauthorized. "
                    "Check JARVIS_GEMINI_API_KEY."
                ) from exc
            raise ProviderError(
                f"Gemini provider HTTP error {exc.code}: {exc.reason}"
            ) from exc
        except urllib.error.URLError as exc:
            raise ProviderError(
                f"Cannot reach Gemini API at {self._base_url}: {exc.reason}"
            ) from exc
        except (TimeoutError, json.JSONDecodeError) as exc:
            raise ProviderError(f"Gemini provider request failed: {exc}") from exc

    async def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float = 0.7,
    ) -> ProviderResponse:
        if not messages:
            raise ProviderError("Cannot generate a response from empty messages.")

        api_key = self._ensure_credentials()
        payload = self._build_payload(messages, temperature)

        last_exc: Optional[ProviderError] = None
        data: Optional[Dict[str, Any]] = None
        for attempt in range(self._max_retries + 1):
            try:
                data = await asyncio.to_thread(self._post_sync, payload, api_key)
                break
            except (QuotaExceededError, MissingCredentialsError):
                raise
            except ProviderError as exc:
                last_exc = exc
                msg = str(exc)
                # Do not retry invalid-key errors
                if "invalid or unauthorized" in msg or attempt >= self._max_retries:
                    raise
                await asyncio.sleep(0.5 * (attempt + 1))

        if data is None:
            raise last_exc or ProviderError("Gemini provider returned no data.")

        try:
            candidates = data.get("candidates") or []
            parts = candidates[0]["content"]["parts"]
            content = "".join(p.get("text", "") for p in parts).strip()
        except (IndexError, KeyError, TypeError) as exc:
            raise ProviderError(
                f"Unexpected Gemini response format: {data}"
            ) from exc

        if not content:
            raise ProviderError("Gemini provider returned an empty response.")

        return ProviderResponse(
            content=content,
            model=self._model,
            provider=self.name,
            metadata={"usage": data.get("usageMetadata", {})},
        )
