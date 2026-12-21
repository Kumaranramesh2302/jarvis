import unittest
from jarvis.backend.supabase_client import FORBIDDEN_QSIMUTRON_REF, EXPECTED_JARVIS_REF


class TestStage67BackendHardening(unittest.TestCase):
    def test_supabase_project_identity_constants(self):
        self.assertEqual(EXPECTED_JARVIS_REF, "yoceiahrvhazzrmytcwy")
        self.assertEqual(FORBIDDEN_QSIMUTRON_REF, "eprgqndgxuycxqnbfznb")
        self.assertNotEqual(EXPECTED_JARVIS_REF, FORBIDDEN_QSIMUTRON_REF)


if __name__ == "__main__":
    unittest.main()
