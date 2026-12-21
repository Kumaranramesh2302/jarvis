"""Stage 160: Least-Privilege Google OAuth 2.0 Adapter (Drive, Docs, Sheets, Gmail, Calendar)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

MINIMAL_GOOGLE_SCOPES: Dict[str, str] = {
    "drive": "https://www.googleapis.com/auth/drive.readonly",
    "docs": "https://www.googleapis.com/auth/documents.readonly",
    "sheets": "https://www.googleapis.com/auth/spreadsheets.readonly",
    "gmail_read": "https://www.googleapis.com/auth/gmail.readonly",
    "gmail_draft": "https://www.googleapis.com/auth/gmail.compose",
    "calendar": "https://www.googleapis.com/auth/calendar.readonly",
}

TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
REVOKE_ENDPOINT = "https://oauth2.googleapis.com/revoke"


class GoogleOAuthError(RuntimeError):
    """Raised when Google OAuth configuration, token, or API call fails."""


@dataclass(frozen=True)
class GoogleOAuthStatus:
    configured: bool
    authenticated: bool
    services: List[str]
    reason: str


class GoogleOAuthAdapter:
    """Secure, zero-dependency OAuth 2.0 client for authorized Google Workspace APIs.

    Never collects or stores Google passwords, and never fabricates authorization.
    """

    def __init__(
        self,
        client_secret_path: Optional[Path] = None,
        token_path: Optional[Path] = None,
    ) -> None:
        self._client_secret_path = client_secret_path or Path(
            os.getenv("JARVIS_GOOGLE_CLIENT_SECRET", "data/google_client_secret.json")
        )
        self._token_path = token_path or Path(
            os.getenv("JARVIS_GOOGLE_TOKEN_PATH", "data/google_oauth_token.json")
        )

    def status(self) -> GoogleOAuthStatus:
        if not self._client_secret_path.is_file():
            return GoogleOAuthStatus(
                configured=False,
                authenticated=False,
                services=[],
                reason=(
                    f"OAuth client secret not found at '{self._client_secret_path}'. "
                    "Provide an official Google Cloud OAuth 2.0 Desktop client JSON to enable API access."
                ),
            )
        if not self._token_path.is_file():
            return GoogleOAuthStatus(
                configured=True,
                authenticated=False,
                services=[],
                reason=(
                    f"OAuth token not found at '{self._token_path}'. "
                    "User consent via Google OAuth flow is required."
                ),
            )
        try:
            token_data = json.loads(self._token_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return GoogleOAuthStatus(
                configured=True,
                authenticated=False,
                services=[],
                reason="Stored OAuth token file is unreadable or corrupted.",
            )
        scope_str = str(token_data.get("scope", ""))
        active = [name for name, uri in MINIMAL_GOOGLE_SCOPES.items() if uri in scope_str]
        has_token = bool(token_data.get("access_token") or token_data.get("refresh_token"))
        return GoogleOAuthStatus(
            configured=True,
            authenticated=has_token,
            services=active,
            reason="Authenticated via stored OAuth token." if has_token else "Token missing access/refresh credential.",
        )

    def _load_access_token(self) -> str:
        st = self.status()
        if not st.authenticated:
            raise GoogleOAuthError(st.reason)
        data = json.loads(self._token_path.read_text(encoding="utf-8"))
        tok = str(data.get("access_token", "")).strip()
        if not tok:
            raise GoogleOAuthError("Stored OAuth token has no active access_token.")
        return tok

    def _get_json(self, url: str, params: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        tok = self._load_access_token()
        full_url = f"{url}?{urllib.parse.urlencode(params)}" if params else url
        req = urllib.request.Request(
            full_url,
            headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            # Never expose bearer token in errors
            if exc.code == 401:
                raise GoogleOAuthError("Google OAuth token expired or revoked (HTTP 401).") from exc
            raise GoogleOAuthError(f"Google API HTTP error {exc.code}: {exc.reason}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise GoogleOAuthError(f"Google API request failed: {exc}") from exc

    def search_drive(self, query: str, page_size: int = 10) -> Dict[str, Any]:
        q = f"name contains '{query.replace(chr(39), '')}' and trashed = false"
        return self._get_json(
            "https://www.googleapis.com/drive/v3/files",
            {"q": q, "pageSize": str(max(1, min(25, page_size))), "fields": "files(id,name,mimeType,modifiedTime)"},
        )

    def search_gmail(self, query: str, max_results: int = 10) -> Dict[str, Any]:
        return self._get_json(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages",
            {"q": query, "maxResults": str(max(1, min(25, max_results)))},
        )

    def list_calendar_events(self, max_results: int = 10) -> Dict[str, Any]:
        return self._get_json(
            "https://www.googleapis.com/calendar/v3/calendars/primary/events",
            {"maxResults": str(max(1, min(25, max_results))), "singleEvents": "true", "orderBy": "startTime"},
        )

    def revoke_local_token(self) -> Dict[str, Any]:
        """Revoke stored OAuth token remotely (best-effort) and remove local file."""
        revoked_remote = False
        if self._token_path.is_file():
            try:
                data = json.loads(self._token_path.read_text(encoding="utf-8"))
                tok = str(data.get("access_token") or data.get("refresh_token") or "").strip()
                if tok:
                    body = urllib.parse.urlencode({"token": tok}).encode("utf-8")
                    req = urllib.request.Request(REVOKE_ENDPOINT, data=body, method="POST")
                    with urllib.request.urlopen(req, timeout=10):
                        revoked_remote = True
            except Exception:
                pass
            self._token_path.unlink(missing_ok=True)
        return {"local_removed": not self._token_path.exists(), "revoked_remote": revoked_remote}
