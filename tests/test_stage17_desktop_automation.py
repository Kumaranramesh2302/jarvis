"""Stage 17 tests: Intelligent Desktop Automation & Closed-Loop Verification."""

from __future__ import annotations

import unittest

from jarvis.os.action_verifier import (
    DesktopActionVerifier,
    is_protected_window_title,
    validate_screen_coords,
    validate_scroll_delta,
)


class TestStage17DesktopAutomation(unittest.TestCase):
    def test_coord_and_scroll_bounds_and_protected_windows(self) -> None:
        self.assertTrue(validate_screen_coords(100, 200, 1536, 864))
        self.assertFalse(validate_screen_coords(-1, 200, 1536, 864))
        self.assertFalse(validate_screen_coords(1600, 200, 1536, 864))
        self.assertTrue(validate_scroll_delta(-120))
        self.assertFalse(validate_scroll_delta(0))
        self.assertFalse(validate_scroll_delta(5000))
        self.assertTrue(is_protected_window_title("User Account Control"))
        self.assertFalse(is_protected_window_title("notes.txt - Notepad"))

    def test_act_observe_verify_and_unverified_detection(self) -> None:
        v = DesktopActionVerifier()
        titles = iter(["Desktop", "notes.txt - Notepad"])
        res = v.execute_verified(
            "launch_app",
            lambda: None,
            lambda: next(titles),
            expected_title_contains="Notepad",
        )
        self.assertTrue(res.ok)
        self.assertTrue(res.verified)
        self.assertEqual(res.status, "verified")

        titles2 = iter(["Desktop", "Desktop"])
        res2 = v.execute_verified(
            "focus_window",
            lambda: None,
            lambda: next(titles2),
            expected_title_contains="Chrome",
        )
        self.assertTrue(res2.ok)
        self.assertFalse(res2.verified)
        self.assertEqual(res2.status, "unverified")

    def test_level3_approval_uac_block_and_stop_cancellation(self) -> None:
        v = DesktopActionVerifier()
        ran = []
        blocked = v.execute_verified("delete_file", lambda: ran.append(1), lambda: "Explorer")
        self.assertEqual(blocked.status, "approval_required")
        self.assertEqual(ran, [])

        uac = v.execute_verified("type_text", lambda: ran.append(2), lambda: "User Account Control")
        self.assertEqual(uac.status, "blocked_protected")
        self.assertEqual(ran, [])

        v.cancel()
        cancelled = v.execute_verified("scroll", lambda: ran.append(3), lambda: "Chrome", scroll_delta=120)
        self.assertEqual(cancelled.status, "cancelled")
        self.assertEqual(ran, [])

    def test_audit_log_never_records_sensitive_text(self) -> None:
        v = DesktopActionVerifier()
        v.execute_verified("type_text", lambda: None, lambda: "Notepad")
        self.assertEqual(v.audit_log, ["type_text:verified"])


if __name__ == "__main__":
    unittest.main()
