"""Tests for Stage 43: Real-Time Streaming & Cancellation."""

import tempfile
import unittest
from pathlib import Path

from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.core.streaming import StreamingPipeline


class TestStage43Realtime(unittest.IsolatedAsyncioTestCase):
    async def test_streaming_and_cancellation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            brain = JarvisBrain(JarvisConfig(provider_type="mock", memory_db_path=str(Path(tmp) / "m.db")))
            pipe = StreamingPipeline(brain)
            chunks = []
            async for ch in pipe.stream_response("Vanakkam Jarvis, epdi irukka?", chunk_size=10):
                chunks.append(ch)
                if len(chunks) == 2:
                    pipe.cancel()
            self.assertEqual(len(chunks), 2)
