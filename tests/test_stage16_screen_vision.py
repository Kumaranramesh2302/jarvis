"""Stage 16 tests: Permission-gated Screen Vision & Understanding."""

from __future__ import annotations

import tempfile
import unittest
from unittest.mock import patch

from jarvis.backend.server import JarvisAppState
from jarvis.vision.screen_vision import ScreenMetadata, ScreenVisionEngine


class TestStage16ScreenVision(unittest.TestCase):
    def test_permission_denied_by_default_and_after_revoke(self) -> None:
        eng = ScreenVisionEngine()
        self.assertFalse(eng.permission_granted)
        res = eng.understand_screen("What is on my screen?")
        self.assertFalse(res.ok)
        self.assertEqual(res.status, "permission_denied")
        with self.assertRaises(PermissionError):
            eng.capture_metadata()

        eng.grant_permission()
        self.assertTrue(eng.permission_granted)
        eng.revoke_permission()
        self.assertFalse(eng.permission_granted)
        self.assertIsNone(eng.last_metadata)

    def test_metadata_capture_and_external_consent_flag(self) -> None:
        eng = ScreenVisionEngine(permission_granted=True)
        fake = ScreenMetadata(width=1920, height=1080, active_window_title="JARVIS 3D", captured_at="2026-12-24T00:00:00Z")
        with patch("jarvis.vision.screen_vision._read_win32_metadata", return_value=fake):
            res_no_consent = eng.understand_screen("Read my screen", external_consent=False)
            self.assertTrue(res_no_consent.ok)
            self.assertFalse(res_no_consent.external_upload_allowed)
            self.assertIn("JARVIS 3D", res_no_consent.inferred_context)

            res_consent = eng.understand_screen("Read my screen", external_consent=True)
            self.assertTrue(res_consent.external_upload_allowed)

    def test_capture_failure_handled_gracefully(self) -> None:
        eng = ScreenVisionEngine(permission_granted=True)
        with patch("jarvis.vision.screen_vision._read_win32_metadata", side_effect=OSError("display_error")):
            res = eng.understand_screen("Check screen")
            self.assertFalse(res.ok)
            self.assertEqual(res.status, "error")
            self.assertIn("OSError", res.error or "")

    def test_app_state_lazy_exposes_screen_vision_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            st = JarvisAppState(data_dir=tmp)
            status = st.screen_vision.get_status()
            self.assertFalse(status["permission_granted"])
            self.assertTrue(status["read_only"])

    def test_screen_query_intent_and_reply_formatting(self) -> None:
        from jarvis.vision.screen_vision import (
            format_screen_reply,
            format_universal_screen_context,
            is_screen_query,
        )

        for phrase in (
            "Hey Jarvis, read this screen.",
            "Jarvis, what's on my screen?",
            "What is on my screen?",
            "Read everything here.",
            "Explain this page.",
            "What is this error?",
            "Explain the code I'm viewing.",
            "Summarize this PDF.",
            "What is this application doing?",
            "Summarize this page",
            "Explain this error",
        ):
            self.assertTrue(is_screen_query(phrase), f"Expected match: {phrase!r}")
        self.assertFalse(is_screen_query("What is the capital of Japan?"))

        denied = ScreenVisionEngine().understand_screen("read this screen")
        self.assertIn("not granted", format_screen_reply(denied).lower())
        ctx = format_universal_screen_context(denied)
        self.assertEqual(ctx["line_count"], 0)
        self.assertFalse(ctx["external_upload_allowed"])

    def test_persistent_permission_survives_restart_and_revoke(self) -> None:
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            pfile = Path(tmp) / "screen_permission.json"
            eng1 = ScreenVisionEngine(permission_file=pfile)
            self.assertFalse(eng1.permission_granted)
            self.assertFalse(eng1.external_consent)

            eng1.grant_permission()
            eng1.set_external_consent(True)

            # Simulate restart
            eng2 = ScreenVisionEngine(permission_file=pfile)
            self.assertTrue(eng2.permission_granted)
            self.assertTrue(eng2.external_consent)

            # Revoke clears both and persists across restart
            eng2.revoke_permission()
            eng3 = ScreenVisionEngine(permission_file=pfile)
            self.assertFalse(eng3.permission_granted)
            self.assertFalse(eng3.external_consent)

    def test_corrupted_permission_file_fails_closed(self) -> None:
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            pfile = Path(tmp) / "screen_permission.json"
            pfile.write_text("{corrupt json", encoding="utf-8")
            eng = ScreenVisionEngine(permission_file=pfile)
            self.assertFalse(eng.permission_granted)
            self.assertFalse(eng.external_consent)


if __name__ == "__main__":
    unittest.main()
