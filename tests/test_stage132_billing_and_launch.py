import unittest
from jarvis.commercial.billing import BillingLifecycleManager


class TestStage132BillingAndLaunch(unittest.TestCase):
    def test_subscription_lifecycle_and_webhook_idempotency(self):
        mgr = BillingLifecycleManager()
        sub = mgr.create_or_update_subscription("cust_1", "personal")
        self.assertEqual(sub.plan_id, "personal")
        self.assertEqual(sub.status, "active")

        sub2 = mgr.create_or_update_subscription("cust_1", "pro")
        self.assertEqual(sub2.plan_id, "pro")

        self.assertTrue(mgr.handle_webhook_event("evt_100", "cust_1", "business"))
        self.assertFalse(mgr.handle_webhook_event("evt_100", "cust_1", "business"))

        cancelled = mgr.cancel_subscription("cust_1")
        self.assertEqual(cancelled.status, "cancelled")


if __name__ == "__main__":
    unittest.main()
