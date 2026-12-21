import unittest
from jarvis.commercial.byok import BYOKVault
from jarvis.commercial.plans import UsageMeter
from jarvis.commercial.billing import BillingLifecycleManager
from jarvis.backend.production_config import load_production_config_from_env
from jarvis.conversation.personality import HumanConversationEngine


class TestStage133FullIntegration(unittest.TestCase):
    def test_end_to_end_commercial_and_os_integration(self):
        cfg = load_production_config_from_env()
        self.assertEqual(cfg.supabase_project_ref, "yoceiahrvhazzrmytcwy")

        billing = BillingLifecycleManager()
        sub = billing.create_or_update_subscription("user_133", "personal")
        self.assertEqual(sub.status, "active")

        meter = UsageMeter()
        meter.set_plan("user_133", sub.plan_id)
        usage = meter.record_request("user_133", tokens=25)
        self.assertEqual(usage["requests_used"], 1)

        vault = BYOKVault(master_secret="stage133-secret")
        vault.set_key("user_133", "groq", "gsk_test_133_key")
        self.assertEqual(vault.get_masked_status("user_133", "groq")["masked_key"], "gsk***key")

        eng = HumanConversationEngine()
        reply = eng.respond("Vanakkam Jarvis, epdi irukka?")
        self.assertEqual(reply.language, "tanglish")


if __name__ == "__main__":
    unittest.main()
