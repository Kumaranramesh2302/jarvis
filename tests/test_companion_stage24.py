"""Automated tests for Stage 24: Secure Mobile Companion."""

import unittest

from jarvis.companion.companion_server import DeviceAuthManager


class TestCompanionStage24(unittest.TestCase):
    def test_pairing_auth_revocation_and_lockout(self) -> None:
        mgr = DeviceAuthManager(max_failed_attempts=2)
        code = mgr.create_pairing_code()
        dev = mgr.pair_device("phone-1", "Pixel", code)
        self.assertTrue(mgr.authenticate("phone-1", dev.token))

        mgr.revoke_device("phone-1")
        self.assertFalse(mgr.authenticate("phone-1", dev.token))

        with self.assertRaises(PermissionError):
            mgr.pair_device("phone-2", "Bad", "WRONGCODE")
        with self.assertRaises(PermissionError):
            mgr.pair_device("phone-2", "Bad", "WRONGCODE")
        with self.assertRaises(PermissionError):
            mgr.pair_device("phone-2", "Bad", mgr.create_pairing_code())
