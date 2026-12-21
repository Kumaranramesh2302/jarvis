"""Cloud AI provider (OpenAI-compatible HTTP API)."""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from typing import Dict, List, Optional

from jarvis.intelligence.provider import (
    BaseProvider,
    MissingCredentialsError,
    ProviderError,
    ProviderResponse,
)


class CloudProvider(BaseProvider):
    """Connects to an OpenAI-compatible cloud chat completions endpoint."""

    def __init__(
        self,
        api_key: Optional[str],
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        timeout: float = 30.0,
    ) -> None:
        self._api_key = (api_key or "").strip()
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout

    @property
    def name(self) -> str:
        return "cloud"

    def _ensure_credentials(self) -> str:
        if not self._api_key:
            raise MissingCredentialsError(
                "Cloud provider API key is missing. Set JARVIS_CLOUD_API_KEY "
                "or OPENAI_API_KEY in your environment or .env file."
            )
        return self._api_key

    def _post_sync(self, payload: Dict[str, object], api_key: str) -> Dict[str, object]:
        url = f"{self._base_url}/chat/completions"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body)
        except urllib.error.HTTPError as exc:
            # Never include Authorization header or key in error messages
            raise ProviderError(
                f"Cloud provider HTTP error {exc.code}: {exc.reason}"
            ) from exc
        except urllib.error.URLError as exc:
            raise ProviderError(
                f"Cannot reach cloud provider at {self._base_url}: {exc.reason}"
            ) from exc
        except (TimeoutError, json.JSONDecodeError) as exc:
            raise ProviderError(f"Cloud provider request failed: {exc}") from exc

    async def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float = 0.7,
    ) -> ProviderResponse:
        if not messages:
            raise ProviderError("Cannot generate a response from empty messages.")

        api_key = self._ensure_credentials()
        payload = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
        }
        result = await asyncio.to_thread(self._post_sync, payload, api_key)
        choices = result.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ProviderError("Cloud provider returned no choices.")

        first = choices[0]
        message = first.get("message") if isinstance(first, dict) else None
        if not isinstance(message, dict) or not message.get("content"):
            raise ProviderError("Cloud provider returned an empty message.")

        return ProviderResponse(
            content=str(message["content"]).strip(),
            model=self._model,
            provider=self.name,
            metadata={"base_url": self._base_url},
        )
