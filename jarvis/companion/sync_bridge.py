"""Stage 51: Mobile Companion sync bridge with device revocation checks."""

from __future__ import annotations

from jarvis.companion.companion_server import DeviceAuthManager
from jarvis.sync.sync_engine import OfflineSyncQueue, SyncItem


class MobileSyncBridge:
    def __init__(self, auth: DeviceAuthManager, queue: OfflineSyncQueue) -> None:
        self._auth = auth
        self._queue = queue

    def push_item(self, device_id: str, token: str, item: SyncItem) -> bool:
        if not self._auth.authenticate(device_id, token):
            raise PermissionError("Unauthorized or revoked mobile device.")
        return self._queue.enqueue(item)
