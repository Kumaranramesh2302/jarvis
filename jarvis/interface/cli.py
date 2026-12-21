"""Async command-line interface for JARVIS (Stage 1)."""

from __future__ import annotations

import asyncio
import sys
from typing import Optional

from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig

_HELP_TEXT = """
Commands:
  /help                  Show this help message
  /lang <mode>           Set response language (auto, tamil, english, tanglish)
  /status                Show current provider, language mode, and context size
  /clear                 Clear conversation history
  /exit                  Exit JARVIS
""".strip()


def _configure_utf8_streams() -> None:
    """Ensure stdin/stdout/stderr use UTF-8 on Windows for Tamil Unicode support."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


class JarvisCLI:
    """Interactive async CLI for JARVIS."""

    def __init__(self, brain: JarvisBrain) -> None:
        self._brain = brain

    async def handle_command(self, line: str) -> bool:
        """Handle slash commands. Returns False if the CLI should exit."""
        parts = line.strip().split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd in ("/exit", "/quit"):
            print("JARVIS: Goodbye! / போய் வருகிறேன்!")
            return False
        if cmd == "/help":
            print(_HELP_TEXT)
            return True
        if cmd == "/clear":
            self._brain.clear_context()
            print("JARVIS: Conversation context cleared.")
            return True
        if cmd == "/status":
            print(
                f"Provider: {self._brain.provider_name} | "
                f"Language mode: {self._brain.preferred_language} | "
                f"Stored messages: {self._brain.turn_count()}"
            )
            return True
        if cmd == "/lang":
            if not arg:
                print(f"Current language mode: {self._brain.preferred_language}")
                return True
            try:
                self._brain.set_preferred_language(arg)
                print(f"JARVIS: Language mode set to '{self._brain.preferred_language}'.")
            except ValueError as exc:
                print(f"JARVIS: {exc}")
            return True

        print(f"Unknown command '{cmd}'. Type /help for available commands.")
        return True

    async def run_once(self, prompt: str) -> int:
        """Process a single prompt and print the response."""
        reply = await self._brain.respond(prompt)
        print(
            f"[detected={reply.analysis.primary_language}, "
            f"response={reply.analysis.response_language}, "
            f"provider={reply.provider_name}]"
        )
        print(f"JARVIS: {reply.text}")
        return 1 if reply.error else 0

    async def run_interactive(self) -> None:
        """Run the interactive REPL loop."""
        print("=" * 56)
        print("  JARVIS — Personal AI Operating System (Tamil / English / Tanglish)")
        print(f"  Provider: {self._brain.provider_name} | Type /help for commands")
        print("=" * 56)

        while True:
            try:
                user_input = await asyncio.to_thread(input, "\nYou: ")
            except (EOFError, KeyboardInterrupt):
                print("\nJARVIS: Goodbye!")
                break

            stripped = user_input.strip()
            if not stripped:
                continue

            if stripped.startswith("/"):
                should_continue = await self.handle_command(stripped)
                if not should_continue:
                    break
                continue

            reply = await self._brain.respond(stripped)
            print(
                f"JARVIS [{reply.analysis.primary_language} -> "
                f"{reply.analysis.response_language}]: {reply.text}"
            )


def launch_cli(once_prompt: Optional[str] = None) -> int:
    """Initialize configuration, brain, and run the CLI."""
    _configure_utf8_streams()
    config = JarvisConfig.from_env()
    brain = JarvisBrain(config=config)
    cli = JarvisCLI(brain=brain)

    if once_prompt is not None:
        return asyncio.run(cli.run_once(once_prompt))

    asyncio.run(cli.run_interactive())
    return 0
