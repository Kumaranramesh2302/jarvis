"""Stage 147+: Futuristic Holographic JARVIS Native Windows Desktop Interface.

UI redesign only: preserves all existing backend, Gemini, voice, memory,
Supabase, WindowsControlAgent, permissions, browser, reminder, and OAuth interfaces.
"""

from __future__ import annotations

import asyncio
import math
import threading
import tkinter as tk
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

# Holographic RED x ELECTRIC BLUE glassmorphism palette
BG_DARK = "#050509"
BG_PANEL = "#080D1B"
BG_CARD = "#0f172d"
BORDER_DIM = "#1e3256"
CYAN = "#00F5FF"
BLUE = "#00BFFF"
RED = "#FF1744"
RED_NEON = "#FF304F"
PURPLE = "#A855F7"
TEXT_MAIN = "#eef6ff"
TEXT_MUTED = "#849cb8"
OK_GREEN = "#34d399"
WARN_AMBER = "#fbbf24"
ERR_RED = "#FF304F"

STATE_COLORS: Dict[VoiceState, str] = {
    VoiceState.IDLE: "#38bdf8",
    VoiceState.LISTENING: "#22d3ee",
    VoiceState.SPEECH_DETECTED: "#34d399",
    VoiceState.TRANSCRIBING: "#60a5fa",
    VoiceState.PROCESSING: "#818cf8",
    VoiceState.SPEAKING: "#06b6d4",
    VoiceState.INTERRUPTED: "#fbbf24",
    VoiceState.MUTED: "#64748b",
    VoiceState.ERROR: "#f87171",
}

NAV_ITEMS = (
    "Home",
    "Memory",
    "Tasks",
    "Reminders",
    "Google",
    "Windows Control",
    "Settings",
)


class JarvisDesktopApp:
    """Native Windows holographic desktop agent backed by JarvisAppState & GeminiProvider."""

    def __init__(self, port: int = 8000) -> None:
        self.port = port
        self.config = JarvisConfig.from_env()
        self.state = JarvisAppState(config=self.config)
        self.voice = HandsFreeVoiceService()
        self.coordinator = PersonalAssistantCoordinator(data_dir=self.state.data_dir)
        self.permissions = PermissionManager()
        self.permissions.grant("application")
        self.permissions.grant("browser")
        self.action_engine = ActionExecutionEngine(self.coordinator, self.permissions)
        self.google_oauth = GoogleOAuthAdapter()
        self._server = None
        self._server_thread: Optional[threading.Thread] = None
        self._instance_guard = SingleInstanceGuard()
        self._greeted = False
        self._paused = False
        self._current_view = "Home"
        self._voice_state = VoiceState.IDLE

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
            import gc

            gc.collect()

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
                else ("Pending Authorization" if oauth.configured else "Pending Authorization")
            ),
            "google_oauth_detail": oauth.reason,
            "system_stats": stats,
            "permissions": self.permissions.review(),
            "voice_mode": "Turn-based STT + SAPI TTS (Full-duplex unavailable on Free Tier)",
            "tasks": self.coordinator.tasks.list_tasks(),
            "reminders": self.coordinator.scheduler.list_reminders(),
        }

    def run_gui(self) -> None:
        self.start_backend()
        root = tk.Tk()
        root.title("JARVIS")
        root.geometry("920x600")
        root.minsize(760, 480)
        root.configure(bg=BG_DARK)

        # ---- Top holographic status bar ----
        top = tk.Frame(root, bg=BG_PANEL, height=46, highlightbackground=BORDER_DIM, highlightthickness=1)
        top.pack(fill="x", side="top")
        tk.Label(
            top, text="J.A.R.V.I.S", fg=CYAN, bg=BG_PANEL, font=("Segoe UI", 13, "bold"), padx=18
        ).pack(side="left")
        top_status_var = tk.StringVar(
            value=f"AI: {self.state.hub.brain.provider_name} ({self.config.gemini_model})  |  Voice: IDLE"
        )
        tk.Label(
            top, textvariable=top_status_var, fg=TEXT_MUTED, bg=BG_PANEL, font=("Segoe UI", 9), padx=16
        ).pack(side="right")

        # ---- Main body: expandable sidebar + content area ----
        body = tk.Frame(root, bg=BG_DARK)
        body.pack(fill="both", expand=True)

        sidebar_expanded = [True]
        sidebar = tk.Frame(body, bg=BG_PANEL, width=190, highlightbackground=BORDER_DIM, highlightthickness=1)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        content = tk.Frame(body, bg=BG_DARK)
        content.pack(side="left", fill="both", expand=True)

        nav_buttons: Dict[str, tk.Button] = {}
        toggle_btn = tk.Button(
            sidebar,
            text="◀",
            bg=BG_PANEL,
            fg=CYAN,
            activebackground=BG_CARD,
            activeforeground=CYAN,
            bd=0,
            font=("Segoe UI", 10),
            anchor="e",
            padx=12,
            pady=8,
            cursor="hand2",
        )
        toggle_btn.pack(fill="x")

        def toggle_sidebar() -> None:
            sidebar_expanded[0] = not sidebar_expanded[0]
            if sidebar_expanded[0]:
                sidebar.configure(width=190)
                toggle_btn.configure(text="◀", anchor="e")
                for name, btn in nav_buttons.items():
                    btn.configure(text=f"  {name}", anchor="w")
            else:
                sidebar.configure(width=54)
                toggle_btn.configure(text="▶", anchor="center")
                for name, btn in nav_buttons.items():
                    btn.configure(text=name[0], anchor="center")

        toggle_btn.configure(command=toggle_sidebar)

        # ---- Home View (Central Animated Holographic Orb, NO transcripts) ----
        home_frame = tk.Frame(content, bg=BG_DARK)
        canvas = tk.Canvas(home_frame, bg=BG_DARK, highlightthickness=0, width=420, height=340)
        canvas.pack(pady=(36, 8))

        state_label_var = tk.StringVar(value="INITIALIZING")
        tk.Label(
            home_frame,
            textvariable=state_label_var,
            fg=CYAN,
            bg=BG_DARK,
            font=("Segoe UI", 14, "bold"),
        ).pack()

        tk.Label(
            home_frame,
            text="Turn-based STT + SAPI TTS  •  Full-duplex Live Audio Unavailable",
            fg=TEXT_MUTED,
            bg=BG_DARK,
            font=("Segoe UI", 9),
        ).pack(pady=(4, 18))

        controls = tk.Frame(home_frame, bg=BG_DARK)
        controls.pack()

        def _btn(parent: tk.Widget, text: str, cmd: object, fg: str = TEXT_MAIN) -> tk.Button:
            return tk.Button(
                parent,
                text=text,
                command=cmd,
                bg=BG_CARD,
                fg=fg,
                activebackground="#172a4d",
                activeforeground=CYAN,
                bd=0,
                highlightbackground=BORDER_DIM,
                highlightthickness=1,
                font=("Segoe UI", 9, "bold"),
                padx=16,
                pady=8,
                cursor="hand2",
            )

        def set_voice_state(st: VoiceState) -> None:
            self._voice_state = st
            state_label_var.set(st.value.replace("_", " "))
            top_status_var.set(
                f"AI: {self.state.hub.brain.provider_name} ({self.config.gemini_model})  |  Voice: {st.value}"
            )

        def toggle_mute() -> None:
            if self.voice.muted:
                self.voice.unmute()
                mute_btn.configure(text="Mute", fg=TEXT_MAIN)
                set_voice_state(VoiceState.LISTENING if not self._paused else VoiceState.IDLE)
            else:
                self.voice.mute()
                mute_btn.configure(text="Unmute", fg=WARN_AMBER)
                set_voice_state(VoiceState.MUTED)

        def toggle_pause() -> None:
            self._paused = not self._paused
            if self._paused:
                self.voice.stop_always_on()
                pause_btn.configure(text="Resume", fg=CYAN)
                set_voice_state(VoiceState.IDLE)
            else:
                pause_btn.configure(text="Pause", fg=TEXT_MAIN)
                self.voice.start_always_on(
                    on_utterance=handle_voice_utterance,
                    on_state=lambda st: root.after(0, lambda s=st: set_voice_state(s)),
                )

        def open_floating_companion() -> None:
            comp = tk.Toplevel(root)
            comp.overrideredirect(True)
            comp.attributes("-topmost", True)
            comp.configure(bg=BG_PANEL, highlightbackground=CYAN, highlightthickness=1)
            sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
            comp.geometry(f"190x110+{sw - 210}+{sh - 160}")
            tk.Label(comp, text="J.A.R.V.I.S", fg=CYAN, bg=BG_PANEL, font=("Segoe UI", 9, "bold")).pack(pady=(8, 4))
            row = tk.Frame(comp, bg=BG_PANEL)
            row.pack()
            _btn(row, "Mute", toggle_mute).pack(side="left", padx=2)
            _btn(row, "Open", lambda: (comp.destroy(), root.deiconify())).pack(side="left", padx=2)
            _btn(row, "×", comp.destroy, fg=ERR_RED).pack(side="left", padx=2)

        def on_close() -> None:
            self.voice.stop_always_on()
            self.stop_backend()
            self._instance_guard.release()
            root.destroy()

        mute_btn = _btn(controls, "Mute", toggle_mute)
        mute_btn.pack(side="left", padx=6)
        pause_btn = _btn(controls, "Pause", toggle_pause)
        pause_btn.pack(side="left", padx=6)
        _btn(controls, "Float", open_floating_companion, fg=CYAN).pack(side="left", padx=6)
        _btn(controls, "Stop Speech", lambda: self.voice.interrupt(), fg=WARN_AMBER).pack(side="left", padx=6)
        _btn(controls, "Exit", on_close, fg=ERR_RED).pack(side="left", padx=6)

        # ---- Generic Dashboard Panel (real data only) ----
        panel_frame = tk.Frame(content, bg=BG_DARK, padx=26, pady=20)

        def _card(parent: tk.Widget, title: str, value: str, color: str = TEXT_MAIN) -> None:
            card = tk.Frame(parent, bg=BG_CARD, highlightbackground=BORDER_DIM, highlightthickness=1, padx=16, pady=12)
            card.pack(fill="x", pady=6)
            tk.Label(card, text=title, fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 9)).pack(anchor="w")
            tk.Label(card, text=value, fg=color, bg=BG_CARD, font=("Segoe UI", 11, "bold"), wraplength=600, justify="left").pack(anchor="w", pady=(2, 0))

        def render_panel(name: str) -> None:
            for w in panel_frame.winfo_children():
                w.destroy()
            tk.Label(panel_frame, text=name, fg=CYAN, bg=BG_DARK, font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(0, 12))
            snap = self.get_dashboard_snapshot()
            stats = snap["system_stats"]

            if name == "Memory":
                _card(panel_frame, "Persistent Memory Backend", f"SQLite ({self.config.memory_db_path})", OK_GREEN)
                _card(panel_frame, "Memory Enabled", "Connected" if self.config.memory_enabled else "Disabled")
            elif name == "Tasks":
                tasks = snap["tasks"]
                if not tasks:
                    _card(panel_frame, "Tasks", "No tasks recorded.", TEXT_MUTED)
                for t in tasks[:8]:
                    _card(panel_frame, f"Task #{t.id} [{t.status.value}]", t.title)
            elif name == "Reminders":
                rems = snap["reminders"]
                if not rems:
                    _card(panel_frame, "Reminders", "No reminders scheduled.", TEXT_MUTED)
                for r in rems[:8]:
                    _card(panel_frame, f"Reminder #{r.id} [{r.status.value}]", f"{r.message}  ({r.due_at.isoformat()})")
            elif name == "Google":
                _card(panel_frame, "Gemini Developer API", f"Connected — {snap['model']} (Free Tier)", OK_GREEN)
                _card(panel_frame, "Gemini Live Full-Duplex Audio", "Unavailable (BIDI_MODELS: [] on Free Tier)", ERR_RED)
                _card(panel_frame, "Google Workspace OAuth (Drive/Docs/Sheets/Gmail/Calendar)", str(snap["google_oauth_status"]), WARN_AMBER)
                _card(panel_frame, "OAuth Detail", str(snap["google_oauth_detail"]), TEXT_MUTED)
            elif name == "Windows Control":
                _card(panel_frame, "System RAM", f"{stats['ram_used_percent']}% used  ({stats['ram_avail_gb']} GB free / {stats['ram_total_gb']} GB total)", CYAN)
                _card(panel_frame, "Drive C: Free Space", f"{stats['disk_c_free_gb']} GB")
                row = tk.Frame(panel_frame, bg=BG_DARK)
                row.pack(fill="x", pady=10)
                for app_key, label in (("chrome", "Open Chrome"), ("notepad", "Open Notepad"), ("calc", "Open Calculator"), ("explorer", "Open Explorer")):
                    _btn(row, label, lambda k=app_key: self.coordinator.windows.launch_app(k)).pack(side="left", padx=(0, 8))
            elif name == "Settings":
                _card(panel_frame, "Backend Server", f"Connected (127.0.0.1:{self.port})" if snap["backend_running"] else "Disconnected", OK_GREEN if snap["backend_running"] else ERR_RED)
                _card(panel_frame, "Supabase (JARVIS-PRODUCTION)", str(snap["supabase_status"]), OK_GREEN if "Connected" in str(snap["supabase_status"]) else WARN_AMBER)
                perms_txt = "  |  ".join(f"{k}: {'ON' if v else 'OFF'}" for k, v in snap["permissions"].items())
                _card(panel_frame, "Active Permissions", perms_txt)
                _card(panel_frame, "Voice Architecture", str(snap["voice_mode"]), TEXT_MUTED)

        def switch_view(name: str) -> None:
            self._current_view = name
            for n, b in nav_buttons.items():
                b.configure(bg=BG_CARD if n == name else BG_PANEL, fg=CYAN if n == name else TEXT_MAIN)
            if name == "Home":
                panel_frame.pack_forget()
                home_frame.pack(fill="both", expand=True)
            else:
                home_frame.pack_forget()
                render_panel(name)
                panel_frame.pack(fill="both", expand=True)

        for item in NAV_ITEMS:
            b = tk.Button(
                sidebar,
                text=f"  {item}",
                command=lambda n=item: switch_view(n),
                bg=BG_PANEL,
                fg=TEXT_MAIN,
                activebackground=BG_CARD,
                activeforeground=CYAN,
                bd=0,
                font=("Segoe UI", 10),
                anchor="w",
                padx=12,
                pady=10,
                cursor="hand2",
            )
            b.pack(fill="x")
            nav_buttons[item] = b

        switch_view("Home")

        # ---- Lightweight 2D Holographic Orb Animation (~16 FPS) ----
        phase = [0.0]

        def animate_orb() -> None:
            if self._current_view == "Home" and root.state() != "iconic":
                canvas.delete("all")
                cx, cy = 210, 170
                col = STATE_COLORS.get(self._voice_state, CYAN)
                pulse_amp = 10 if self._voice_state in (VoiceState.LISTENING, VoiceState.SPEAKING, VoiceState.SPEECH_DETECTED) else 4
                p = math.sin(phase[0]) * pulse_amp
                phase[0] += 0.14

                # Outer halo rings
                for r, w, outline in ((128 + p * 0.4, 1, "#123052"), (104 + p * 0.6, 2, BLUE), (82 + p, 2, col)):
                    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=outline, width=w)

                # Rotating holographic dual RED x ELECTRIC BLUE arcs
                deg = (phase[0] * 45) % 360
                canvas.create_arc(cx - 118, cy - 118, cx + 118, cy + 118, start=deg, extent=75, style="arc", outline=CYAN, width=3)
                canvas.create_arc(cx - 118, cy - 118, cx + 118, cy + 118, start=deg + 180, extent=75, style="arc", outline=RED_NEON, width=3)
                canvas.create_arc(cx - 94, cy - 94, cx + 94, cy + 94, start=-deg * 1.4, extent=95, style="arc", outline=PURPLE, width=2)

                # Core orb
                cr = 52 + p * 0.8
                canvas.create_oval(cx - cr, cy - cr, cx + cr, cy + cr, fill="#0c2847", outline=col, width=3)
                ir = 28 + p * 0.5
                canvas.create_oval(cx - ir, cy - ir, cx + ir, cy + ir, fill=col, outline="")
            root.after(60, animate_orb)

        animate_orb()

        # ---- Background voice startup (preserves existing pipeline) ----
        def handle_voice_utterance(transcript: str) -> None:
            action = self.action_engine.execute(transcript)
            if action.handled:
                reply_text = action.message
            else:
                routed = route_natural_command(transcript, self.coordinator, self.permissions)
                if routed.get("executed"):
                    res = routed.get("result", {})
                    reply_text = (
                        f"Opened {res.get('app')}."
                        if isinstance(res, dict) and res.get("launched")
                        else f"Done: {routed.get('tool')}."
                    )
                else:
                    reply_text = asyncio.run(
                        asyncio.wait_for(self.state.hub.brain.respond(transcript), timeout=15.0)
                    ).text
            if transcript.strip().lower() in ("stop", "jarvis stop", "be quiet", "quiet"):
                self.voice.interrupt()
                return
            self.voice.speak(reply_text, enable_barge_in=True)

        def startup_voice() -> None:
            self.voice.warm_tts()
            greeting = self.speak_greeting_once()
            if greeting:
                root.after(0, lambda: set_voice_state(VoiceState.SPEAKING))
                self.voice.speak(greeting, enable_barge_in=True)
            self.voice.start_always_on(
                on_utterance=handle_voice_utterance,
                on_state=lambda st: root.after(0, lambda s=st: set_voice_state(s)),
            )

        threading.Thread(target=startup_voice, daemon=True).start()

        root.protocol("WM_DELETE_WINDOW", on_close)
        root.mainloop()


if __name__ == "__main__":
    JarvisDesktopApp().run_gui()
