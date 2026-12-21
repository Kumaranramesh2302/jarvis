"""Local AI provider (Ollama-compatible HTTP API)."""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from typing import Dict, List

from jarvis.intelligence.provider import BaseProvider, ProviderError, ProviderResponse


class LocalProvider(BaseProvider):
    """Connects to a local Ollama-compatible inference server."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3.2",
        timeout: float = 30.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout

    @property
    def name(self) -> str:
        return "local"

    def _post_sync(self, payload: Dict[str, object]) -> Dict[str, object]:
        url = f"{self._base_url}/api/chat"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body)
        except urllib.error.HTTPError as exc:
            raise ProviderError(
                f"Local provider HTTP error {exc.code}: {exc.reason}"
            ) from exc
        except urllib.error.URLError as exc:
            raise ProviderError(
                f"Cannot reach local provider at {self._base_url}. "
                f"Ensure the local model server (e.g. Ollama) is running. ({exc.reason})"
            ) from exc
        except (TimeoutError, json.JSONDecodeError) as exc:
            raise ProviderError(f"Local provider request failed: {exc}") from exc

    async def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float = 0.7,
    ) -> ProviderResponse:
        if not messages:
            raise ProviderError("Cannot generate a response from empty messages.")

        payload = {
            "model": self._model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        result = await asyncio.to_thread(self._post_sync, payload)
        message = result.get("message")
        if not isinstance(message, dict) or not message.get("content"):
            raise ProviderError("Local provider returned an unexpected response format.")

        return ProviderResponse(
            content=str(message["content"]).strip(),
            model=self._model,
            provider=self.name,
            metadata={"base_url": self._base_url},
        )
