"""Zero-cost local Home Assistant REST adapter (device discovery & status)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class HomeAssistantStatus:
    configured: bool
    reachable: bool
    reason: str


class HomeAssistantLocalAdapter:
    """Connects to a local open-source Home Assistant instance without cloud fees."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        token: Optional[str] = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("JARVIS_HA_URL") or "").strip().rstrip("/")
        self._token = (token or os.getenv("JARVIS_HA_TOKEN") or "").strip()

    def status(self) -> HomeAssistantStatus:
        if not self.base_url or not self._token:
            return HomeAssistantStatus(
                configured=False,
                reachable=False,
                reason="Set JARVIS_HA_URL and JARVIS_HA_TOKEN for a local Home Assistant instance.",
            )
        req = urllib.request.Request(
            f"{self.base_url}/api/",
            headers={"Authorization": f"Bearer {self._token}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return HomeAssistantStatus(True, resp.status == 200, "Local Home Assistant reachable.")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return HomeAssistantStatus(True, False, f"Unreachable: {exc}")

    def discover_states(self) -> List[Dict[str, Any]]:
        st = self.status()
        if not st.reachable:
            return []
        req = urllib.request.Request(
            f"{self.base_url}/api/states",
            headers={"Authorization": f"Bearer {self._token}"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def call_service(
        self, domain: str, service: str, entity_id: str, extra: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Invoke a local Home Assistant service (e.g. light.turn_on)."""
        st = self.status()
        if not st.reachable:
            return {"ok": False, "reason": st.reason}
        payload: Dict[str, Any] = {"entity_id": entity_id}
        if extra:
            payload.update(extra)
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/api/services/{domain}/{service}",
            data=data,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return {"ok": resp.status in (200, 201), "status": resp.status}
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return {"ok": False, "reason": f"Service call failed: {exc}"}
