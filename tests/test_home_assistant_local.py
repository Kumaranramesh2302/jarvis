"""Unit & mock tests for HomeAssistantLocalAdapter."""

from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from jarvis.integrations.home_assistant_local import HomeAssistantLocalAdapter


class _Resp:
    def __init__(self, status: int = 200, payload: object = None) -> None:
        self.status = status
        self._b = json.dumps(payload if payload is not None else {}).encode("utf-8")

    def __enter__(self) -> "_Resp":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return self._b


class TestHomeAssistantLocalAdapter(unittest.TestCase):
    def test_unconfigured_status_and_blocked_calls(self) -> None:
        ha = HomeAssistantLocalAdapter(base_url="", token="")
        st = ha.status()
        self.assertFalse(st.configured)
        self.assertFalse(st.reachable)
        self.assertEqual(ha.discover_states(), [])
        res = ha.call_service("light", "turn_on", "light.desk")
        self.assertFalse(res["ok"])

    def test_discover_and_call_service_mocked(self) -> None:
        ha = HomeAssistantLocalAdapter(base_url="http://127.0.0.1:8123", token="tok")
        with patch("urllib.request.urlopen", return_value=_Resp(200)):
            self.assertTrue(ha.status().reachable)
        with patch(
            "urllib.request.urlopen",
            side_effect=[_Resp(200), _Resp(200, [{"entity_id": "light.desk", "state": "off"}])],
        ):
            states = ha.discover_states()
            self.assertEqual(states[0]["entity_id"], "light.desk")
        with patch("urllib.request.urlopen", side_effect=[_Resp(200), _Resp(200)]):
            out = ha.call_service("light", "turn_on", "light.desk")
            self.assertTrue(out["ok"])


if __name__ == "__main__":
    unittest.main()
