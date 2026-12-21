"""SQLite-backed offline knowledge index manager."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List

from jarvis.knowledge.chunker import chunk_text
from jarvis.knowledge.knowledge_errors import KnowledgeError
from jarvis.knowledge.knowledge_models import DocumentChunk

_TOKEN_RE = re.compile(r"[A-Za-z0-9\u0B80-\u0BFF]+")


class KnowledgeIndexManager:
    """Stores and searches chunked local documents in SQLite."""

    def __init__(self, db_path: str | Path = "data/jarvis_knowledge.db") -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn: sqlite3.Connection | None = None
        try:
            conn = sqlite3.connect(str(self._db_path), timeout=10.0)
            conn.row_factory = sqlite3.Row
            with conn:
                yield conn
        except sqlite3.Error as exc:
            raise KnowledgeError(f"Knowledge DB error: {exc}") from exc
        finally:
            if conn is not None:
                conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    source_path TEXT NOT NULL,
                    content_hash TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    FOREIGN KEY (doc_id) REFERENCES documents(doc_id) ON DELETE CASCADE
                )
                """
            )

    def index_document(self, title: str, source_path: str, text: str) -> int:
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        doc_id = hashlib.sha256(source_path.encode("utf-8")).hexdigest()[:16]

        with self._connect() as conn:
            existing = conn.execute(
                "SELECT content_hash FROM documents WHERE doc_id = ?", (doc_id,)
            ).fetchone()
            if existing and existing["content_hash"] == content_hash:
                return 0  # Deduplicated: unchanged document

            conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
            conn.execute(
                """
                INSERT OR REPLACE INTO documents (doc_id, title, source_path, content_hash)
                VALUES (?, ?, ?, ?)
                """,
                (doc_id, title, source_path, content_hash),
            )
            chunks = chunk_text(text)
            for idx, chunk in enumerate(chunks):
                conn.execute(
                    "INSERT INTO chunks (doc_id, chunk_index, content) VALUES (?, ?, ?)",
                    (doc_id, idx, chunk),
                )
            return len(chunks)

    def remove_document(self, source_path: str) -> bool:
        doc_id = hashlib.sha256(source_path.encode("utf-8")).hexdigest()[:16]
        with self._connect() as conn:
            conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
            cur = conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
            return cur.rowcount > 0

    def search(self, query: str, top_k: int = 3) -> List[DocumentChunk]:
        q_tokens = {t.lower() for t in _TOKEN_RE.findall(query or "") if len(t) > 2}
        if not q_tokens:
            return []

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT c.doc_id, d.title, d.source_path, c.chunk_index, c.content
                FROM chunks c
                JOIN documents d ON c.doc_id = d.doc_id
                """
            ).fetchall()

        scored: List[DocumentChunk] = []
        for r in rows:
            c_tokens = {t.lower() for t in _TOKEN_RE.findall(r["content"])}
            overlap = len(q_tokens & c_tokens)
            if overlap > 0:
                scored.append(
                    DocumentChunk(
                        doc_id=r["doc_id"],
                        title=r["title"],
                        source_path=r["source_path"],
                        chunk_index=int(r["chunk_index"]),
                        content=r["content"],
                        score=float(overlap),
                    )
                )

        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:top_k]
