import unittest
from jarvis.computer.controller import UniversalComputerController


class TestStage72DesktopSafety(unittest.TestCase):
    def test_blocked_apps_and_approval_enforcement(self):
        ctrl = UniversalComputerController()
        for bad_app in ("cmd.exe", "powershell.exe", "regedit.exe"):
            res = ctrl.execute_action("open_app", bad_app, dry_run=False, approved=True)
            self.assertEqual(res["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
