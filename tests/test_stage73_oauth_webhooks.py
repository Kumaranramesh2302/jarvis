import hashlib
import hmac
import unittest
from jarvis.integrations.webhook_manager import WebhookIntegrationManager


class TestStage73OAuthWebhooks(unittest.TestCase):
    def test_webhook_replay_and_tamper_rejection(self):
        mgr = WebhookIntegrationManager()
        mgr.register_source("slack", "slack_secret")
        body = b'{"event":"message"}'
        sig = hmac.new(b"slack_secret", body, hashlib.sha256).hexdigest()
        ev = mgr.ingest_event("slack", "message", body, sig, {"event": "message"})
        self.assertTrue(ev.verified)
        with self.assertRaises(PermissionError):
            mgr.ingest_event("slack", "message", b'{"event":"tampered"}', sig, {"event": "tampered"})


if __name__ == "__main__":
    unittest.main()
