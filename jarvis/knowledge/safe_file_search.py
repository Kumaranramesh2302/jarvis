"""Stage 13: Safe authorized-folder file search and document reader."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

_BLOCKED_NAMES = {
    ".env",
    "google_client_secret.json",
    "credentials.json",
    "id_rsa",
    "id_ed25519",
}
_BLOCKED_SUFFIXES = {".env", ".pem", ".key", ".pfx", ".p12", ".kdbx", ".db", ".sqlite", ".sqlite3", ".db-wal", ".db-shm"}
_BLOCKED_SUBSTRINGS = ("client_secret", "token", "credential", "secret")


@dataclass(frozen=True)
class FileMetadata:
    path: str
    name: str
    extension: str
    size_bytes: int


class SafeFileSecurityError(PermissionError):
    """Raised on path traversal or attempts to access unauthorized/secret files."""


def is_secret_file(path: Path) -> bool:
    name = path.name.lower()
    if name in _BLOCKED_NAMES or path.suffix.lower() in _BLOCKED_SUFFIXES:
        return True
    if any(tok in name for tok in _BLOCKED_SUBSTRINGS) and path.suffix.lower() in (".json", ".txt", ".env", ".yaml", ".yml"):
        return True
    return False


class SafeFileSearch:
    """Searches and reads documents strictly inside explicitly authorized directories."""

    def __init__(self, authorized_roots: Iterable[Path | str], max_results: int = 50) -> None:
        self._roots: List[Path] = [Path(r).resolve() for r in authorized_roots]
        self._max_results = max(1, int(max_results))
        self.history: List[str] = []

    def _assert_authorized(self, target: Path) -> Path:
        resolved = target.resolve()
        if not any(resolved == root or root in resolved.parents for root in self._roots):
            raise SafeFileSecurityError(f"Access denied outside authorized folders: {target.name}")
        if is_secret_file(resolved):
            raise SafeFileSecurityError(f"Access denied to sensitive file: {target.name}")
        return resolved

    def search(
        self,
        query: str = "",
        extensions: Optional[Sequence[str]] = None,
    ) -> List[FileMetadata]:
        q = (query or "").strip().lower()
        exts = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in (extensions or [])}
        results: List[FileMetadata] = []
        self.history.append(f"search:{q}")

        for root in self._roots:
            if not root.is_dir():
                continue
            for item in root.rglob("*"):
                if len(results) >= self._max_results:
                    return results
                if not item.is_file() or is_secret_file(item):
                    continue
                if exts and item.suffix.lower() not in exts:
                    continue
                if q and q not in item.name.lower():
                    continue
                try:
                    stat = item.stat()
                except OSError:
                    continue
                results.append(
                    FileMetadata(
                        path=str(item.resolve()),
                        name=item.name,
                        extension=item.suffix.lower(),
                        size_bytes=stat.st_size,
                    )
                )
        return results

    def read_text(self, target: Path | str, max_chars: int = 8000) -> str:
        resolved = self._assert_authorized(Path(target))
        if not resolved.is_file():
            raise FileNotFoundError(str(resolved.name))
        self.history.append(f"read:{resolved.name}")
        return resolved.read_text(encoding="utf-8", errors="replace")[:max_chars]
