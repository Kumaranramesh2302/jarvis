"""Stage 160: Least-Privilege Google OAuth 2.0 Adapter (Drive, Docs, Sheets, Gmail, Calendar)."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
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

    @staticmethod
    def generate_pkce_pair() -> Dict[str, str]:
        """Generate RFC 7636 PKCE verifier and S256 challenge for Desktop OAuth."""
        verifier = secrets.token_urlsafe(64)
        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        return {"code_verifier": verifier, "code_challenge": challenge, "code_challenge_method": "S256"}

    def build_authorization_url(
        self,
        client_id: str,
        redirect_uri: str = "http://127.0.0.1:8765/callback",
        services: Optional[List[str]] = None,
    ) -> Dict[str, str]:
        """Build official Google OAuth 2.0 consent URL with PKCE (never stores passwords)."""
        chosen = services or ["gmail_read", "gmail_draft"]
        scopes = " ".join(MINIMAL_GOOGLE_SCOPES[s] for s in chosen if s in MINIMAL_GOOGLE_SCOPES)
        pkce = self.generate_pkce_pair()
        state = secrets.token_urlsafe(24)
        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": scopes,
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
            "code_challenge": pkce["code_challenge"],
            "code_challenge_method": pkce["code_challenge_method"],
        }
        return {
            "auth_url": f"https://accounts.google.com/o/oauth2/v2/auth?{urllib.parse.urlencode(params)}",
            "state": state,
            "code_verifier": pkce["code_verifier"],
        }

    def create_gmail_draft(self, to_addr: str, subject: str, body_text: str) -> Dict[str, Any]:
        """Create a Gmail draft (never sends email without explicit user approval)."""
        tok = self._load_access_token()
        raw_mime = f"To: {to_addr}\r\nSubject: {subject}\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n{body_text}"
        encoded = base64.urlsafe_b64encode(raw_mime.encode("utf-8")).decode("ascii")
        payload = json.dumps({"message": {"raw": encoded}}).encode("utf-8")
        req = urllib.request.Request(
            "https://gmail.googleapis.com/gmail/v1/users/me/drafts",
            data=payload,
            headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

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
