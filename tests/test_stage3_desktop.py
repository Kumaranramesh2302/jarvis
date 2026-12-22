"""Stage 3: Unit tests for SingleInstanceGuard and JarvisDesktopApp."""

from __future__ import annotations

import unittest

from jarvis.desktop.desktop_agent import JarvisDesktopApp
from jarvis.desktop.single_instance import SingleInstanceGuard


class TestStage3Desktop(unittest.TestCase):
    def test_single_instance_guard_prevents_duplicates(self) -> None:
        g1 = SingleInstanceGuard(port=47199)
        g2 = SingleInstanceGuard(port=47199)
        try:
            self.assertTrue(g1.acquire())
            self.assertFalse(g2.acquire())
        finally:
            g1.release()
        self.assertTrue(g2.acquire())
        g2.release()

    def test_desktop_app_dashboard_snapshot_and_greeting_once(self) -> None:
        app = JarvisDesktopApp(port=0)
        self.assertTrue(bool(app.speak_greeting_once()))
        self.assertEqual(app.speak_greeting_once(), "")
        snap = app.get_dashboard_snapshot()
        self.assertIn("provider", snap)
        self.assertIn("system_stats", snap)
        self.assertIn("permissions", snap)


if __name__ == "__main__":
    unittest.main()
