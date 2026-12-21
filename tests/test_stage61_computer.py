import unittest
from jarvis.computer.controller import UniversalComputerController


class TestStage61Computer(unittest.TestCase):
    def test_allowlist_and_approval_gate(self):
        ctrl = UniversalComputerController()

        rejected = ctrl.execute_action("open_app", "powershell.exe", dry_run=False, approved=True)
        self.assertEqual(rejected["status"], "rejected")

        pending = ctrl.execute_action("open_app", "notepad", dry_run=False, approved=False)
        self.assertEqual(pending["status"], "awaiting_approval")

        ok = ctrl.execute_action("open_app", "notepad", dry_run=False, approved=True)
        self.assertEqual(ok["status"], "executed")


if __name__ == "__main__":
    unittest.main()
