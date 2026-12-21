import unittest
from jarvis.os.controller import PersonalOSController
from jarvis.agents.bus import AgentCollaborationBus
from jarvis.integrations.webhook_manager import WebhookIntegrationManager


class TestStage65Acceptance(unittest.TestCase):
    def test_end_to_end_stages_56_65_integration(self):
        os_ctrl = PersonalOSController()
        res = os_ctrl.handle_request("Check my project status and prepare a plan")
        self.assertTrue(res["plan_valid"])

        bus = AgentCollaborationBus()
        bus.register_agent("planner", lambda m: {"plan_id": res["plan_id"], "ok": True})
        agent_res = bus.send("os", "planner", "verify", {"plan_id": res["plan_id"]})
        self.assertTrue(agent_res["ok"])

        wh = WebhookIntegrationManager()
        wh.register_source("local_ci", "ci_secret")
        self.assertFalse(wh.verify_signature("local_ci", b"{}", "invalid"))


if __name__ == "__main__":
    unittest.main()
