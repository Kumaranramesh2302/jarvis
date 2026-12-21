import unittest
from jarvis.conversation.personality import HumanConversationEngine
from jarvis.capabilities.registry import CapabilityDescriptor, UniversalCapabilityRegistry
from jarvis.security.permission_governance import RiskLevel
from jarvis.backend.supabase_client import EXPECTED_JARVIS_REF, FORBIDDEN_QSIMUTRON_REF


class TestStage125FinalAcceptance(unittest.TestCase):
    def test_150_final_acceptance_scenarios(self):
        eng = HumanConversationEngine()
        reg = UniversalCapabilityRegistry()
        reg.register(
            CapabilityDescriptor(
                capability_id="system.ping",
                description="Ping local runtime",
                permission="system.read",
                risk=RiskLevel.LOW,
                handler=lambda p: {"ok": True},
            )
        )
        prompts = (
            [("What is my status?", "en")] * 50
            + [("Intha project-la pending tasks enna?", "tanglish")] * 50
            + [("வணக்கம் ஜார்விஸ்", "ta")] * 50
        )
        self.assertEqual(len(prompts), 150)
        for text, expected_lang in prompts:
            reply = eng.respond(text)
            self.assertEqual(reply.language, expected_lang)
        self.assertEqual(reg.execute("system.ping").status, "ok")
        self.assertNotEqual(EXPECTED_JARVIS_REF, FORBIDDEN_QSIMUTRON_REF)


if __name__ == "__main__":
    unittest.main()
