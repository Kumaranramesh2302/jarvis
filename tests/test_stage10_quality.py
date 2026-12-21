"""Automated tests for Stage 10: Benchmarking & Release Smoke Verification."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from scripts.benchmark_stage10 import run_benchmarks

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist" / "jarvis-windows"


class TestStage10Quality(unittest.TestCase):
    def test_benchmarks_run_within_bounds(self) -> None:
        metrics = run_benchmarks()
        self.assertIn("doctor_offline_ms", metrics)
        self.assertIn("brain_turn_ms", metrics)
        self.assertLess(metrics["brain_turn_ms"], 2000.0)

    def test_dist_release_smoke(self) -> None:
        if not DIST_DIR.exists():
            self.skipTest("dist/jarvis-windows not built")
        proc = subprocess.run(
            [sys.executable, str(DIST_DIR / "main.py"), "--doctor", "--json", "--offline"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(data["overall_status"], "PASS")
