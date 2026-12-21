"""Build reproducible Windows release bundle in dist/jarvis-windows/."""

from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist" / "jarvis-windows"

INCLUDE_FILES = (
    "main.py",
    "pyproject.toml",
    "requirements.txt",
    "install.bat",
    "run_jarvis.bat",
    "doctor.bat",
    "README.md",
    ".env.example",
)


def build_release(target_dir: Path = DIST_DIR) -> Path:
    if target_dir.exists():
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    shutil.copytree(
        ROOT / "jarvis",
        target_dir / "jarvis",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
    )

    for rel in INCLUDE_FILES:
        src = ROOT / rel
        if src.is_file():
            shutil.copy2(src, target_dir / rel)

    docs_dst = target_dir / "docs"
    docs_dst.mkdir(exist_ok=True)
    user_guide = ROOT / "docs" / "USER_GUIDE.md"
    if user_guide.is_file():
        shutil.copy2(user_guide, docs_dst / "USER_GUIDE.md")

    (target_dir / "VERSION.txt").write_text(
        f"JARVIS 0.1.0\nBuilt: {datetime.now(timezone.utc).isoformat()}\n",
        encoding="utf-8",
    )
    return target_dir


if __name__ == "__main__":
    out = build_release()
    print(f"Release bundle built at: {out}")
