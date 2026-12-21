"""Automated tests for Stage 9: Windows Release Packaging."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.build_release import build_release

ROOT_DIR = Path(__file__).resolve().parent.parent


class TestReleaseStage9(unittest.TestCase):
    def test_pyproject_exists(self) -> None:
        pyproject = (ROOT_DIR / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('name = "jarvis-assistant"', pyproject)
        self.assertIn('requires-python = ">=3.11"', pyproject)

    def test_release_bundle_excludes_sensitive_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = build_release(Path(tmp) / "jarvis-windows")
            self.assertTrue((out / "main.py").is_file())
            self.assertTrue((out / "install.bat").is_file())
            self.assertTrue((out / "run_jarvis.bat").is_file())
            self.assertTrue((out / "doctor.bat").is_file())
            self.assertTrue((out / "VERSION.txt").is_file())
            self.assertFalse((out / ".env").exists())
            self.assertFalse((out / "data").exists())
            self.assertFalse((out / "logs").exists())

            proc = subprocess.run(
                [sys.executable, str(out / "main.py"), "--doctor", "--offline"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertIn("Overall: PASS", proc.stdout)
