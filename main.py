"""Entry point for JARVIS (Stages 1–7)."""

from __future__ import annotations

import argparse
import sys

from jarvis import __version__
from jarvis.core.config import ConfigError
from jarvis.diagnostics.doctor import (
    format_doctor_json,
    format_doctor_text,
    run_doctor,
)
from jarvis.interface.cli import launch_cli
from jarvis.interface.voice_ui import launch_voice_ui
from jarvis.observability.logging_config import configure_logging


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="JARVIS Personal AI Assistant")
    parser.add_argument("--version", action="version", version=f"JARVIS {__version__}")
    parser.add_argument(
        "--once",
        type=str,
        default=None,
        help="Run a single prompt non-interactively and exit.",
    )
    parser.add_argument(
        "--voice",
        action="store_true",
        help="Launch Stage 2 Voice Intelligence UI.",
    )
    parser.add_argument(
        "--doctor",
        action="store_true",
        help="Run system diagnostics and exit.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output diagnostics as JSON (with --doctor).",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Run diagnostics without network checks (with --doctor).",
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Start the JARVIS HTTP REST backend server.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port for --serve (default 8000).",
    )
    args = parser.parse_args(argv)

    configure_logging()

    if args.serve:
        from jarvis.backend.server import create_server

        srv = create_server(port=args.port)
        print(f"JARVIS Backend listening on http://127.0.0.1:{args.port}")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            srv.shutdown()
        return 0

    if args.doctor:
        report = run_doctor(offline=args.offline)
        print(format_doctor_json(report) if args.json else format_doctor_text(report))
        return 1 if report["overall_status"] == "FAIL" else 0

    try:
        if args.voice:
            return launch_voice_ui()
        return launch_cli(once_prompt=args.once)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
