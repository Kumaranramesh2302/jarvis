"""Tests for Stage 51: Mobile Companion Sync Bridge."""

import unittest

from jarvis.companion.companion_server import DeviceAuthManager
from jarvis.companion.sync_bridge import MobileSyncBridge
from jarvis.sync.sync_engine import OfflineSyncQueue, SyncItem


class TestStage51Mobile(unittest.TestCase):
    def test_revoked_device_blocked_from_sync(self) -> None:
        auth = DeviceAuthManager()
        code = auth.create_pairing_code()
        dev = auth.pair_device("mob-1", "Phone", code)
        bridge = MobileSyncBridge(auth, OfflineSyncQueue())

        self.assertTrue(bridge.push_item("mob-1", dev.token, SyncItem("i1", "x", "t")))
        auth.revoke_device("mob-1")
        with self.assertRaises(PermissionError):
            bridge.push_item("mob-1", dev.token, SyncItem("i2", "y", "t"))
