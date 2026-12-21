"""Tests for application startup and CLI entry point."""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


class TestStartup(unittest.TestCase):
    def test_main_version(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT_DIR / "main.py"), "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("JARVIS", proc.stdout)

    def test_main_once_tanglish(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT_DIR / "main.py"),
                "--once",
                "Vanakkam Jarvis, epdi irukka?",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("tanglish", proc.stdout)
