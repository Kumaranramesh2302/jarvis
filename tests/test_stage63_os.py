import unittest
from jarvis.os.controller import PersonalOSController


class TestStage63OS(unittest.TestCase):
    def test_unified_personal_os_request(self):
        os_ctrl = PersonalOSController()
        res = os_ctrl.handle_request("Naalaikku morning 8 manikku reminder set pannu")
        self.assertEqual(res["language"], "tanglish")
        self.assertTrue(res["plan_valid"])
        self.assertIn("voice_status", res)


if __name__ == "__main__":
    unittest.main()
