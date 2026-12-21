"""Document parser for TXT, Markdown, JSON, CSV, DOCX, and PDF."""

from __future__ import annotations

import csv
import io
import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from jarvis.knowledge.knowledge_errors import DocumentParseError

MAX_DOCUMENT_BYTES = 5 * 1024 * 1024  # 5 MB safety limit


class DocumentParser:
    """Parses user-approved local documents into plain text."""

    SUPPORTED_EXTENSIONS = {".txt", ".md", ".json", ".csv", ".docx", ".pdf"}

    def parse(self, path: Path) -> str:
        resolved = path.resolve()
        if not resolved.is_file():
            raise DocumentParseError(f"Document not found: '{resolved.name}'.")
        if resolved.stat().st_size > MAX_DOCUMENT_BYTES:
            raise DocumentParseError(
                f"Document '{resolved.name}' exceeds max size ({MAX_DOCUMENT_BYTES} bytes)."
            )

        ext = resolved.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise DocumentParseError(f"Unsupported document format: '{ext}'.")

        if ext in (".txt", ".md"):
            return self._read_utf8(resolved)
        if ext == ".json":
            return self._parse_json(resolved)
        if ext == ".csv":
            return self._parse_csv(resolved)
        if ext == ".docx":
            return self._parse_docx(resolved)
        if ext == ".pdf":
            return self._parse_pdf(resolved)
        raise DocumentParseError(f"Unhandled format: '{ext}'.")

    @staticmethod
    def _read_utf8(path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise DocumentParseError(f"Cannot read text file '{path.name}': {exc}") from exc

    @staticmethod
    def _parse_json(path: Path) -> str:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return json.dumps(data, indent=2, ensure_ascii=False)
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise DocumentParseError(f"Malformed JSON '{path.name}': {exc}") from exc

    @staticmethod
    def _parse_csv(path: Path) -> str:
        try:
            raw = path.read_text(encoding="utf-8")
            reader = csv.reader(io.StringIO(raw))
            return "\n".join(" | ".join(row) for row in reader)
        except (OSError, csv.Error, UnicodeDecodeError) as exc:
            raise DocumentParseError(f"Malformed CSV '{path.name}': {exc}") from exc

    @staticmethod
    def _parse_docx(path: Path) -> str:
        try:
            with zipfile.ZipFile(path, "r") as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            texts = [el.text for el in root.iter() if el.tag.endswith("}t") and el.text]
            return " ".join(texts)
        except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
            raise DocumentParseError(f"Malformed DOCX '{path.name}': {exc}") from exc

    @staticmethod
    def _parse_pdf(path: Path) -> str:
        try:
            import pypdf  # type: ignore[import-not-found]

            reader = pypdf.PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except ImportError:
            # Lightweight fallback for plain-text/uncompressed PDF streams
            raw = path.read_bytes()
            if not raw.startswith(b"%PDF"):
                raise DocumentParseError(f"Invalid PDF header in '{path.name}'.")
            return raw.decode("latin-1", errors="ignore")
        except Exception as exc:
            raise DocumentParseError(f"Cannot parse PDF '{path.name}': {exc}") from exc
