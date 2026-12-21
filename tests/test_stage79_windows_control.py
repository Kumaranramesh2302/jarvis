import unittest
from jarvis.computer.controller import UniversalComputerController


class TestStage79WindowsControl(unittest.TestCase):
    def test_allowlist_and_approval_gate(self):
        ctrl = UniversalComputerController()
        self.assertEqual(ctrl.execute_action("open_app", "notepad", dry_run=False, approved=False)["status"], "awaiting_approval")
        self.assertEqual(ctrl.execute_action("open_app", "notepad", dry_run=False, approved=True)["status"], "executed")
        self.assertEqual(ctrl.execute_action("open_app", "powershell.exe", dry_run=False, approved=True)["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
