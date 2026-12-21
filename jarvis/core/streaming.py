"""Stage 43: Real-time chunked streaming pipeline with cancellation."""

from __future__ import annotations

from typing import AsyncIterator

from jarvis.core.brain import JarvisBrain


class StreamingPipeline:
    """Streams JarvisBrain responses in incremental chunks with cancellation."""

    def __init__(self, brain: JarvisBrain) -> None:
        self._brain = brain
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    async def stream_response(self, user_input: str, chunk_size: int = 24) -> AsyncIterator[str]:
        self._cancelled = False
        reply = await self._brain.respond(user_input)
        text = reply.text
        for i in range(0, len(text), chunk_size):
            if self._cancelled:
                break
            yield text[i : i + chunk_size]
