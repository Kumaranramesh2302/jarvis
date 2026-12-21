import unittest
from jarvis.validation.framework import CapabilityRegistry, ValidationResult, VerificationStatus


class TestStage76Validation(unittest.TestCase):
    def test_capability_registry_and_unverified_tracking(self):
        reg = CapabilityRegistry()
        reg.register(ValidationResult("reasoning_engine", VerificationStatus.AUTOMATED_TESTED, "test_stage56_reasoning.py"))
        reg.register(ValidationResult("mic_hardware", VerificationStatus.NOT_VERIFIED, "No physical mic", hardware_required=True))
        summary = reg.summary()
        self.assertEqual(summary["total"], 2)
        self.assertIn("mic_hardware", summary["unverified"])


if __name__ == "__main__":
    unittest.main()
