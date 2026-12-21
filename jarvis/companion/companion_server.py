"""Device pairing, authentication, revocation, and cross-device bridge (Stage 24)."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional


@dataclass
class PairedDevice:
    device_id: str
    name: str
    token: str
    expires_at: datetime
    revoked: bool = False


class DeviceAuthManager:
    """Manages short-lived pairing codes, revocable device tokens, and lockouts."""

    def __init__(self, max_failed_attempts: int = 3) -> None:
        self._pairing_codes: Dict[str, datetime] = {}
        self._devices: Dict[str, PairedDevice] = {}
        self._failed_attempts: Dict[str, int] = {}
        self._max_failed = max_failed_attempts

    def create_pairing_code(self, ttl_seconds: int = 120) -> str:
        code = secrets.token_hex(3).upper()
        self._pairing_codes[code] = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
        return code

    def pair_device(self, device_id: str, name: str, code: str) -> PairedDevice:
        if self._failed_attempts.get(device_id, 0) >= self._max_failed:
            raise PermissionError("Device locked due to too many failed pairing attempts.")
        exp = self._pairing_codes.get(code)
        if exp is None or datetime.now(timezone.utc) > exp:
            self._failed_attempts[device_id] = self._failed_attempts.get(device_id, 0) + 1
            raise PermissionError("Invalid or expired pairing code.")
        self._pairing_codes.pop(code, None)
        dev = PairedDevice(
            device_id=device_id,
            name=name,
            token=secrets.token_urlsafe(24),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        )
        self._devices[device_id] = dev
        return dev

    def authenticate(self, device_id: str, token: str) -> bool:
        dev = self._devices.get(device_id)
        if dev is None or dev.revoked:
            return False
        if datetime.now(timezone.utc) > dev.expires_at:
            return False
        return secrets.compare_digest(dev.token, token)

    def revoke_device(self, device_id: str) -> None:
        if device_id in self._devices:
            self._devices[device_id].revoked = True
