import hashlib
import hmac
import unittest
from jarvis.integrations.webhook_manager import WebhookIntegrationManager


class TestStage62Integrations(unittest.TestCase):
    def test_webhook_signature_verification(self):
        mgr = WebhookIntegrationManager()
        mgr.register_source("github", "test_secret_123")
        body = b'{"action":"opened"}'
        sig = hmac.new(b"test_secret_123", body, hashlib.sha256).hexdigest()

        ev = mgr.ingest_event("github", "pull_request", body, sig, {"action": "opened"})
        self.assertTrue(ev.verified)
        self.assertEqual(len(mgr.list_events()), 1)

        with self.assertRaises(PermissionError):
            mgr.ingest_event("github", "pull_request", body, "bad_sig", {"action": "opened"})


if __name__ == "__main__":
    unittest.main()
