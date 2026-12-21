"""Browser intelligence with URL validation, prompt-injection guard, and confirmation gates (Stage 47)."""

from __future__ import annotations

from urllib.parse import urlparse

from jarvis.multimodal.multimodal_engine import sanitize_untrusted_text


class BrowserEngine:
    """Safe browser automation interface (Playwright-compatible)."""

    def validate_url(self, url: str) -> bool:
        parsed = urlparse(url or "")
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)

    def sanitize_page_text(self, text: str) -> str:
        return sanitize_untrusted_text(text)

    def submit_form(self, url: str, *, confirmed: bool = False) -> str:
        if not self.validate_url(url):
            raise ValueError(f"Unsafe URL rejected: '{url}'.")
        if not confirmed:
            raise PermissionError("Explicit confirmation required before submitting external form.")
        return f"Form submission authorized for {url}."
