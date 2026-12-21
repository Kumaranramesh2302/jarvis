"""Automated tests for Stage 16: Context-Aware Desktop Intelligence."""

import struct
import tempfile
import unittest
from pathlib import Path

from jarvis.desktop_intelligence.desktop_engine import DesktopEngine
from jarvis.desktop_intelligence.desktop_errors import (
    ApplicationNotAllowedError,
    DesktopPermissionError,
)
from jarvis.desktop_intelligence.desktop_models import WindowInfo
from jarvis.desktop_intelligence.screen_capture import ScreenAnalyzer
from jarvis.desktop_intelligence.window_manager import WindowManager
from jarvis.multimodal.multimodal_engine import MultimodalEngine
from jarvis.multimodal.ocr_engine import MockOCREngine


class TestDesktopStage16(unittest.TestCase):
    def test_window_discovery_and_allowlist(self) -> None:
        wm = WindowManager(
            mock_windows=[WindowInfo("w1", "Untitled - Notepad", "notepad", is_active=False)]
        )
        focused = wm.focus_window("notepad")
        self.assertTrue(focused.is_active)

        with self.assertRaises(ApplicationNotAllowedError):
            wm.focus_window("powershell")

    def test_screen_capture_requires_permission_and_analyzes(self) -> None:
        eng = DesktopEngine()
        with tempfile.TemporaryDirectory() as tmp:
            shot = Path(tmp) / "screen.png"
            shot.write_bytes(
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", 1280, 720) + b"\x08\x02\x00\x00\x00"
            )
            with self.assertRaises(DesktopPermissionError):
                eng.capture.capture(shot)

            eng.capture.authorize()
            cap = eng.capture.capture(shot)
            analyzer = ScreenAnalyzer(
                MultimodalEngine(ocr=MockOCREngine("ModuleNotFoundError: No module named 'foo'"))
            )
            analysis = analyzer.analyze_screenshot(cap, "Indha screen-la enna error irukku?")
            self.assertIn("ModuleNotFoundError", analysis.summary)

    def test_desktop_executor_pause_and_dry_run(self) -> None:
        eng = DesktopEngine()
        res = eng.executor.execute_app_action("notepad", "open", dry_run=True)
        self.assertTrue(res.success)

        eng.executor.pause()
        with self.assertRaises(DesktopPermissionError):
            eng.executor.execute_app_action("notepad", "open", dry_run=True)
