"""Performance & latency benchmark suite for JARVIS (Stage 10)."""

from __future__ import annotations

import asyncio
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict

from jarvis.automation.notifications import MockNotifier
from jarvis.automation.scheduler import PersistentScheduler
from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.diagnostics.doctor import run_doctor


def run_benchmarks() -> Dict[str, float]:
    """Measure local latency in milliseconds for core JARVIS subsystems."""
    results: Dict[str, float] = {}

    t0 = time.perf_counter()
    run_doctor(offline=True)
    results["doctor_offline_ms"] = round((time.perf_counter() - t0) * 1000, 2)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        t1 = time.perf_counter()
        cfg = JarvisConfig(provider_type="mock", memory_db_path=str(tmp_path / "mem.db"))
        brain = JarvisBrain(config=cfg)
        results["brain_and_memory_init_ms"] = round((time.perf_counter() - t1) * 1000, 2)

        t2 = time.perf_counter()
        asyncio.run(brain.respond("Vanakkam Jarvis, epdi irukka?"))
        results["brain_turn_ms"] = round((time.perf_counter() - t2) * 1000, 2)

        t3 = time.perf_counter()
        sched = PersistentScheduler(
            db_path=tmp_path / "rem.db", notifier=MockNotifier()
        )
        now = datetime.now(timezone.utc)
        sched.create_reminder("Bench", now + timedelta(minutes=1))
        sched.check_due_reminders(now=now + timedelta(minutes=1))
        results["scheduler_init_and_tick_ms"] = round((time.perf_counter() - t3) * 1000, 2)

    return results


if __name__ == "__main__":
    for k, v in run_benchmarks().items():
        print(f"{k}: {v} ms")
