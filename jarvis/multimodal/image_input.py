"""User-provided image ingestion with magic-byte, size, and dimension validation."""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Optional, Tuple

from jarvis.multimodal.media_models import MediaAttachment
from jarvis.multimodal.multimodal_errors import MediaValidationError

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB

_IMAGE_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


class ImageIngestor:
    """Validates and ingests PNG, JPG/JPEG, and WEBP images."""

    def ingest(
        self, path: Path, allowed_root: Optional[Path] = None
    ) -> MediaAttachment:
        resolved = path.resolve()
        if allowed_root is not None:
            root = allowed_root.resolve()
            try:
                resolved.relative_to(root)
            except ValueError as exc:
                raise MediaValidationError(
                    f"Access denied: '{path}' escapes allowed root."
                ) from exc

        if not resolved.is_file():
            raise MediaValidationError(f"Image not found: '{resolved.name}'.")

        size = resolved.stat().st_size
        if size == 0:
            raise MediaValidationError("Image file is empty.")
        if size > MAX_IMAGE_BYTES:
            raise MediaValidationError(
                f"Image exceeds max size ({MAX_IMAGE_BYTES} bytes)."
            )

        ext = resolved.suffix.lower()
        if ext not in _IMAGE_MIME:
            raise MediaValidationError(f"Unsupported image format: '{ext}'.")

        header = resolved.read_bytes()[:32]
        width, height = self._validate_and_read_dimensions(ext, header)
        return MediaAttachment(
            path=str(resolved),
            media_type="image",
            mime_type=_IMAGE_MIME[ext],
            size_bytes=size,
            width=width,
            height=height,
        )

    @staticmethod
    def _validate_and_read_dimensions(
        ext: str, header: bytes
    ) -> Tuple[Optional[int], Optional[int]]:
        if ext == ".png":
            if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
                raise MediaValidationError("Corrupted or invalid PNG file.")
            w, h = struct.unpack(">II", header[16:24])
            return int(w), int(h)
        if ext in (".jpg", ".jpeg"):
            if len(header) < 3 or header[:2] != b"\xff\xd8":
                raise MediaValidationError("Corrupted or invalid JPEG file.")
            return None, None
        if ext == ".webp":
            if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WEBP":
                raise MediaValidationError("Corrupted or invalid WEBP file.")
            return None, None
        return None, None
