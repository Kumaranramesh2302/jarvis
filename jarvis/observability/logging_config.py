"""Centralized structured logging with rotating files and secret redaction."""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

_SECRET_RE = re.compile(
    r"(?:\bsk-[A-Za-z0-9]{12,}\b|\b(?:api_key|apikey|password|passwd|secret|token)\s*[:=]\s*\S+)",
    re.IGNORECASE,
)


def redact_sensitive(text: str) -> str:
    return _SECRET_RE.sub("[REDACTED]", text or "")


class SecretRedactingFilter(logging.Filter):
    """Redacts API keys, passwords, and tokens from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_sensitive(record.msg)
        if record.args:
            record.args = tuple(
                redact_sensitive(a) if isinstance(a, str) else a for a in record.args
            )
        return True


def configure_logging(
    level: str = "INFO",
    log_dir: Path | str = "logs",
    max_bytes: int = 1_048_576,
    backup_count: int = 3,
) -> logging.Logger:
    """Configure rotating file logging with secret redaction."""
    root = logging.getLogger("jarvis")
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    if root.handlers:
        return root

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    redactor = SecretRedactingFilter()

    try:
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)
        fh = RotatingFileHandler(
            log_path / "jarvis.log",
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )
        fh.setFormatter(fmt)
        fh.addFilter(redactor)
        root.addHandler(fh)
    except OSError:
        # Safe fallback if log directory is read-only
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        sh.addFilter(redactor)
        root.addHandler(sh)

    return root
