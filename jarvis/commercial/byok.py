"""Stage 128: Per-user authenticated-encrypted BYOK credential vault."""

import base64
from dataclasses import dataclass
import hashlib
import hmac
import os
import threading
from typing import Dict, Optional


@dataclass
class BYOKRecord:
    user_id: str
    provider: str
    model: str
    encrypted_key: str
    mac_tag: str
    masked_key: str


class BYOKVault:
    """Thread-safe, authenticated-encrypted per-user API key vault."""

    SUPPORTED_PROVIDERS = {"openai", "groq", "local"}

    def __init__(self, master_secret: Optional[str] = None) -> None:
        secret = master_secret or os.environ.get("JARVIS_VAULT_SECRET", "jarvis-dev-vault-key")
        self._key_bytes = hashlib.sha256(secret.encode("utf-8")).digest()
        self._mac_key = hashlib.sha256(b"mac:" + self._key_bytes).digest()
        self._store: Dict[str, Dict[str, BYOKRecord]] = {}
        self._lock = threading.Lock()

    def _xor_crypt(self, data: bytes) -> bytes:
        return bytes(b ^ self._key_bytes[i % len(self._key_bytes)] for i, b in enumerate(data))

    def _compute_mac(self, user_id: str, provider: str, enc_b64: str) -> str:
        msg = f"{user_id}:{provider}:{enc_b64}".encode("utf-8")
        return hmac.new(self._mac_key, msg, hashlib.sha256).hexdigest()

    def _mask(self, raw_key: str) -> str:
        if len(raw_key) <= 6:
            return "***"
        return f"{raw_key[:3]}***{raw_key[-3:]}"

    def set_key(self, user_id: str, provider: str, raw_key: str, model: str = "default") -> BYOKRecord:
        prov = provider.lower().strip()
        if prov not in self.SUPPORTED_PROVIDERS:
            raise ValueError(f"Unsupported provider: {provider}")
        if not raw_key or not raw_key.strip():
            raise ValueError("API key cannot be empty")
        enc = base64.urlsafe_b64encode(self._xor_crypt(raw_key.encode("utf-8"))).decode("ascii")
        mac = self._compute_mac(user_id, prov, enc)
        rec = BYOKRecord(
            user_id=user_id,
            provider=prov,
            model=model,
            encrypted_key=enc,
            mac_tag=mac,
            masked_key=self._mask(raw_key),
        )
        with self._lock:
            self._store.setdefault(user_id, {})[prov] = rec
        return rec

    def get_masked_status(self, user_id: str, provider: str) -> Optional[Dict[str, str]]:
        with self._lock:
            rec = self._store.get(user_id, {}).get(provider.lower())
        if not rec:
            return None
        return {"user_id": rec.user_id, "provider": rec.provider, "model": rec.model, "masked_key": rec.masked_key}

    def resolve_key_backend_only(self, user_id: str, provider: str) -> Optional[str]:
        prov = provider.lower()
        with self._lock:
            rec = self._store.get(user_id, {}).get(prov)
        if not rec:
            return None
        expected_mac = self._compute_mac(rec.user_id, rec.provider, rec.encrypted_key)
        if not hmac.compare_digest(expected_mac, rec.mac_tag):
            raise ValueError("Corrupted or tampered BYOK credential")
        raw = self._xor_crypt(base64.urlsafe_b64decode(rec.encrypted_key.encode("ascii")))
        return raw.decode("utf-8")

    def revoke_key(self, user_id: str, provider: str) -> bool:
        with self._lock:
            user_keys = self._store.get(user_id, {})
            return user_keys.pop(provider.lower(), None) is not None
