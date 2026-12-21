import time
import unittest
from jarvis.conversation.personality import HumanConversationEngine
from jarvis.commercial.byok import BYOKVault
from jarvis.commercial.plans import UsageMeter


class TestStage131BetaValidation(unittest.TestCase):
    def test_multilingual_beta_latency_and_isolation(self):
        eng = HumanConversationEngine()
        start = time.perf_counter()
        r_en = eng.respond("Hello Jarvis, how are you?")
        r_ta = eng.respond("வணக்கம் ஜார்விஸ்")
        r_tg = eng.respond("Intha project-la pending tasks enna?")
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        self.assertEqual(r_en.language, "en")
        self.assertEqual(r_ta.language, "ta")
        self.assertEqual(r_tg.language, "tanglish")
        self.assertLess(elapsed_ms, 1000.0)

    def test_beta_byok_and_rate_limit_enforcement(self):
        vault = BYOKVault(master_secret="beta-secret")
        vault.set_key("beta_user_1", "openai", "sk-beta-123456")
        self.assertIsNone(vault.get_masked_status("beta_user_2", "openai"))

        meter = UsageMeter()
        meter.set_plan("beta_user_1", "free")
        res = meter.record_request("beta_user_1", tokens=20)
        self.assertEqual(res["requests_used"], 1)


if __name__ == "__main__":
    unittest.main()
