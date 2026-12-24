"""Stage 16 Semantic Desktop Understanding & Context Tracker tests."""

from __future__ import annotations

import unittest

from jarvis.vision.screen_vision import ScreenMetadata, ScreenUnderstandingResult
from jarvis.vision.semantic_understanding import (
    ScreenContextTracker,
    analyze_screen_context,
    classify_application,
)


def _make_res(title: str, text: str) -> ScreenUnderstandingResult:
    return ScreenUnderstandingResult(
        ok=True,
        status="ok",
        metadata=ScreenMetadata(width=1920, height=1080, active_window_title=title, captured_at="2026-12-24T00:00:00Z"),
        extracted_text=text,
        inferred_context=f"Active window: {title}",
        unavailable_info="",
        ocr_available=True,
        external_upload_allowed=False,
    )


class TestStage16Semantic(unittest.TestCase):
    def test_universal_app_classification(self) -> None:
        self.assertEqual(classify_application("app.py - Visual Studio Code"), "code_editor")
        self.assertEqual(classify_application("GitHub - Google Chrome"), "browser")
        self.assertEqual(classify_application("Windows PowerShell"), "terminal")
        self.assertEqual(classify_application("report.pdf - Adobe Acrobat"), "document_reader")
        self.assertEqual(classify_application("Downloads - File Explorer"), "file_manager")
        self.assertEqual(classify_application("notes.txt - Notepad"), "text_editor")
        self.assertEqual(classify_application("Settings"), "system")

    def test_error_warning_success_and_workflow_reasoning(self) -> None:
        res = _make_res(
            "server.py - Visual Studio Code",
            "def run():\n    pass\n\nTypeError: missing argument x\nWARNING: deprecated call\n10 tests passed",
        )
        ctx = analyze_screen_context(res)
        self.assertEqual(ctx.app_category, "code_editor")
        self.assertEqual(ctx.paragraph_count, 2)
        self.assertTrue(any("TypeError" in e for e in ctx.detected_errors))
        self.assertTrue(any("WARNING" in w for w in ctx.detected_warnings))
        self.assertTrue(any("passed" in s for s in ctx.detected_success))
        self.assertIn("error", ctx.workflow_hint.lower())
        self.assertFalse(ctx.external_upload_allowed)

    def test_context_tracker_detects_screen_changes_and_clear(self) -> None:
        tracker = ScreenContextTracker()
        r1 = _make_res("notes.txt - Notepad", "Hello world")
        _, changed1 = tracker.update(r1)
        _, changed2 = tracker.update(r1)
        r2 = _make_res("GitHub - Google Chrome", "Repository overview")
        _, changed3 = tracker.update(r2)

        self.assertTrue(changed1)
        self.assertFalse(changed2)  # unchanged screen skipped
        self.assertTrue(changed3)
        tracker.clear()
        self.assertIsNone(tracker.last_context)


if __name__ == "__main__":
    unittest.main()
