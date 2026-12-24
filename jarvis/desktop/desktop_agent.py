"""JARVIS Native Desktop Agent — Single 3D WebGL Application Entry Point.

Replaces the legacy tkinter desktop UI completely: launches the backend,
initializes the hands-free voice engine (wake word, clap detector, warm SAPI
TTS, barge-in interruption, and live pitch/RMS telemetry), and opens ONE
borderless hardware-accelerated 3D WebGL window pointing at the JARVIS 3D Home.
"""

from __future__ import annotations

import asyncio
import logging
import shutil
import subprocess
import threading
import time
import webbrowser
from typing import Dict, Optional

from jarvis.assistant.action_engine import ActionExecutionEngine
from jarvis.assistant.coordinator import PersonalAssistantCoordinator
from jarvis.assistant.tool_router import route_natural_command
from jarvis.backend.server import JarvisAppState, create_server
from jarvis.core.config import JarvisConfig
from jarvis.desktop.single_instance import SingleInstanceGuard
from jarvis.integrations.google_oauth import GoogleOAuthAdapter
from jarvis.security.permissions import PermissionManager
from jarvis.voice.hands_free import HandsFreeVoiceService, VoiceState

logger = logging.getLogger("jarvis.desktop")


class JarvisDesktopApp:
    """Single-window 3D-first JARVIS desktop agent backed by JarvisAppState & Gemini."""

    def __init__(self, port: int = 8000) -> None:
        self.port = port
        self.config = JarvisConfig.from_env()
        self.state = JarvisAppState(config=self.config)
        self.voice = HandsFreeVoiceService()
        self.state.voice_service = self.voice
        self.state.voice_state_fn = lambda: self._voice_state
        self.coordinator = PersonalAssistantCoordinator(data_dir=self.state.data_dir)
        self.permissions = PermissionManager()
        self.permissions.grant("application")
        self.permissions.grant("browser")
        self.permissions.grant("input")
        self.action_engine = ActionExecutionEngine(self.coordinator, self.permissions)
        self.google_oauth = GoogleOAuthAdapter()
        self._server = None
        self._server_thread: Optional[threading.Thread] = None
        self._instance_guard = SingleInstanceGuard()
        self._greeted = False
        self._voice_state = VoiceState.IDLE
        self._ui_proc: Optional[subprocess.Popen[bytes]] = None
        self._shutdown_event = threading.Event()

    def speak_greeting_once(self) -> str:
        greeting = "Hi Kumaran! I'm here. What are we doing today?"
        if self._greeted:
            return ""
        self._greeted = True
        return greeting

    def start_backend(self) -> None:
        if self._server is not None:
            return
        self._server = create_server("127.0.0.1", self.port, state=self.state)
        self._server_thread = threading.Thread(
            target=self._server.serve_forever, daemon=True
        )
        self._server_thread.start()

    def stop_backend(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def get_dashboard_snapshot(self) -> Dict[str, object]:
        """Collect real, non-fabricated runtime stats and integration statuses."""
        stats = self.coordinator.windows.get_system_stats()
        oauth = self.google_oauth.status()
        sb_ok = self.state.supabase.is_configured
        return {
            "provider": self.state.hub.brain.provider_name,
            "model": self.config.gemini_model,
            "backend_running": self._server is not None,
            "supabase_status": "Connected (configured)" if sb_ok else "Disconnected",
            "google_oauth_status": (
                "Connected"
                if oauth.authenticated
                else "Pending Authorization"
            ),
            "google_oauth_detail": oauth.reason,
            "system_stats": stats,
            "permissions": self.permissions.review(),
            "voice_mode": "Turn-based STT + Warm SAPI TTS (Full-duplex unavailable on Free Tier)",
            "tasks": self.coordinator.tasks.list_tasks(),
            "reminders": self.coordinator.scheduler.list_reminders(),
        }

    def handle_voice_utterance(self, transcript: str) -> None:
        """Process a voice signal, clap sentinel, stop command, action, or Gemini query."""
        cleaned = (transcript or "").strip()
        if not cleaned:
            return
        if cleaned == "__CLAP__":
            self._voice_state = VoiceState.LISTENING
            self.voice.speak("Yes, I'm listening.", enable_barge_in=True)
            return
        if cleaned.lower() in ("stop", "jarvis stop", "be quiet", "quiet"):
            self.voice.interrupt()
            self._voice_state = VoiceState.INTERRUPTED
            return

        from jarvis.vision.screen_vision import format_screen_reply, is_screen_query
        if is_screen_query(cleaned):
            self._voice_state = VoiceState.PROCESSING
            screen_res = self.state.screen_vision.understand_screen(cleaned, external_consent=False)
            reply_text = format_screen_reply(screen_res)
            self._voice_state = VoiceState.SPEAKING
            self.voice.speak(reply_text, enable_barge_in=True)
            if self._voice_state == VoiceState.SPEAKING:
                self._voice_state = VoiceState.IDLE
            return

        self._voice_state = VoiceState.PROCESSING
        action = self.action_engine.execute(cleaned)
        if action.handled:
            reply_text = action.message
        else:
            routed = route_natural_command(cleaned, self.coordinator, self.permissions)
            if routed.get("executed"):
                res = routed.get("result", {})
                reply_text = (
                    f"Opened {res.get('app')}."
                    if isinstance(res, dict) and res.get("launched")
                    else f"Done: {routed.get('tool')}."
                )
            else:
                try:
                    reply_text = asyncio.run(
                        asyncio.wait_for(self.state.hub.brain.respond(cleaned), timeout=15.0)
                    ).text
                except Exception as exc:
                    self._voice_state = VoiceState.ERROR
                    logger.warning("Gemini voice response failed: %s", exc)
                    reply_text = "I ran into a timeout reaching Gemini. Please try again."

        self._voice_state = VoiceState.SPEAKING
        self.voice.speak(reply_text, enable_barge_in=True)
        if self._voice_state == VoiceState.SPEAKING:
            self._voice_state = VoiceState.IDLE

    def _open_3d_window(self) -> Optional[subprocess.Popen[bytes]]:
        """Launch a single borderless GPU-accelerated 3D WebGL desktop window."""
        url = f"http://127.0.0.1:{self.port}/"
        for exe in (
            shutil.which("msedge"),
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            shutil.which("chrome"),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        ):
            if exe:
                try:
                    return subprocess.Popen([exe, f"--app={url}", "--window-size=1280,760"])
                except Exception:
                    continue
        webbrowser.open(url)
        return None

    def shutdown(self) -> None:
        """Gracefully stop voice monitoring, warm SAPI worker, backend, and single-instance lock."""
        self._shutdown_event.set()
        self.voice.stop_always_on()
        self.voice.shutdown_tts()
        self.stop_backend()
        self._instance_guard.release()

    def run_gui(self) -> None:
        """Start the single primary 3D JARVIS desktop application."""
        if not self._instance_guard.acquire():
            logger.info("JARVIS is already running on this machine.")
            return

        try:
            self.start_backend()
            time.sleep(0.25)

            def startup_voice() -> None:
                self.voice.warm_tts()
                greeting = self.speak_greeting_once()
                if greeting:
                    self._voice_state = VoiceState.SPEAKING
                    self.voice.speak(greeting, enable_barge_in=True)
                    self._voice_state = VoiceState.IDLE
                self.voice.start_always_on(
                    on_utterance=self.handle_voice_utterance,
                    on_state=lambda st: setattr(self, "_voice_state", st),
                )

            threading.Thread(target=startup_voice, daemon=True).start()
            launched_at = time.monotonic()
            self._ui_proc = self._open_3d_window()

            if self._ui_proc is not None:
                # Keep backend & voice alive while the 3D app window is open
                self._ui_proc.wait()
                # Edge/Chrome may hand off to an existing process and exit immediately.
                if (time.monotonic() - launched_at) < 5.0:
                    while not self._shutdown_event.is_set():
                        time.sleep(0.5)
            else:
                # Browser fallback: stay alive until interrupted
                while not self._shutdown_event.is_set():
                    time.sleep(0.5)
        except KeyboardInterrupt:
            pass
        finally:
            self.shutdown()


if __name__ == "__main__":
    JarvisDesktopApp().run_gui()
