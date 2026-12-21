"""Unit tests for Stage 160 GoogleOAuthAdapter."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from jarvis.integrations.google_oauth import (
    MINIMAL_GOOGLE_SCOPES,
    GoogleOAuthAdapter,
    GoogleOAuthError,
)


class TestGoogleOAuthAdapter(unittest.TestCase):
    def test_missing_client_secret_reports_unconfigured(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            adapter = GoogleOAuthAdapter(
                client_secret_path=Path(td) / "missing_secret.json",
                token_path=Path(td) / "missing_token.json",
            )
            st = adapter.status()
            self.assertFalse(st.configured)
            self.assertFalse(st.authenticated)
            with self.assertRaises(GoogleOAuthError):
                adapter.search_drive("report")

    def test_secret_present_without_token_requires_consent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            secret = Path(td) / "client_secret.json"
            secret.write_text("{}", encoding="utf-8")
            adapter = GoogleOAuthAdapter(
                client_secret_path=secret,
                token_path=Path(td) / "missing_token.json",
            )
            st = adapter.status()
            self.assertTrue(st.configured)
            self.assertFalse(st.authenticated)

    def test_token_status_and_local_revoke(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            secret = Path(td) / "client_secret.json"
            token = Path(td) / "token.json"
            secret.write_text("{}", encoding="utf-8")
            token.write_text(
                json.dumps(
                    {
                        "access_token": "dummy-local-test-token",
                        "scope": f"{MINIMAL_GOOGLE_SCOPES['drive']} {MINIMAL_GOOGLE_SCOPES['calendar']}",
                    }
                ),
                encoding="utf-8",
            )
            adapter = GoogleOAuthAdapter(client_secret_path=secret, token_path=token)
            st = adapter.status()
            self.assertTrue(st.authenticated)
            self.assertIn("drive", st.services)
            self.assertIn("calendar", st.services)

            # Remove local file cleanly without hitting network on dummy token
            revoked = adapter.revoke_local_token()
            self.assertTrue(revoked["local_removed"])
            self.assertFalse(token.exists())


if __name__ == "__main__":
    unittest.main()
