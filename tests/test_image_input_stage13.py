"""Tests for Stage 13: Image Ingestion & Validation."""

import struct
import tempfile
import unittest
from pathlib import Path

from jarvis.multimodal.image_input import ImageIngestor
from jarvis.multimodal.multimodal_errors import MediaValidationError


def make_png_bytes(width: int = 100, height: int = 50) -> bytes:
    return b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", width, height) + b"\x08\x02\x00\x00\x00"


class TestImageInputStage13(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.ingestor = ImageIngestor()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_valid_png_and_dimensions(self) -> None:
        img = self.tmp_path / "test.png"
        img.write_bytes(make_png_bytes(320, 240))
        att = self.ingestor.ingest(img, allowed_root=self.tmp_path)
        self.assertEqual(att.mime_type, "image/png")
        self.assertEqual(att.width, 320)
        self.assertEqual(att.height, 240)

    def test_unsupported_and_corrupted_rejected(self) -> None:
        bad_ext = self.tmp_path / "a.bmp"
        bad_ext.write_bytes(b"BM123")
        with self.assertRaises(MediaValidationError):
            self.ingestor.ingest(bad_ext)

        corrupt_png = self.tmp_path / "bad.png"
        corrupt_png.write_bytes(b"not a png")
        with self.assertRaises(MediaValidationError):
            self.ingestor.ingest(corrupt_png)
