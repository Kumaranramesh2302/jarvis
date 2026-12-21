import unittest
from jarvis.agents.bus import AgentCollaborationBus


class TestStage58Agents(unittest.TestCase):
    def test_agent_send_and_broadcast(self):
        bus = AgentCollaborationBus()
        bus.register_agent("researcher", lambda m: {"status": "ok", "topic": m.topic})
        bus.register_agent("verifier", lambda m: {"verified": True, "from": m.sender})

        res = bus.send("coordinator", "researcher", "lookup_docs", {"query": "python"})
        self.assertEqual(res["status"], "ok")

        bcast = bus.broadcast("coordinator", "sync_state", {"step": 1})
        self.assertIn("researcher", bcast)
        self.assertIn("verifier", bcast)
        self.assertEqual(len(bus.get_history()), 3)


if __name__ == "__main__":
    unittest.main()
