"""Stage 60: Always-On Voice & Ambient Intelligence."""

from dataclasses import dataclass
from typing import Dict


@dataclass
class AmbientVoiceState:
    listening: bool = False
    muted: bool = False
    kill_switch_active: bool = False
    wake_word_detected: bool = False
    barge_in_supported: bool = True
    hardware_verified: bool = False


class AmbientVoiceController:
    """Privacy-first ambient voice state machine with mute and kill-switch enforcement."""

    def __init__(self) -> None:
        self.state = AmbientVoiceState()

    def start_listening(self) -> bool:
        if self.state.kill_switch_active or self.state.muted:
            self.state.listening = False
            return False
        self.state.listening = True
        return True

    def stop_listening(self) -> None:
        self.state.listening = False
        self.state.wake_word_detected = False

    def mute(self) -> None:
        self.state.muted = True
        self.state.listening = False

    def unmute(self) -> None:
        self.state.muted = False

    def activate_kill_switch(self) -> None:
        self.state.kill_switch_active = True
        self.state.muted = True
        self.state.listening = False
        self.state.wake_word_detected = False

    def reset_kill_switch(self) -> None:
        self.state.kill_switch_active = False

    def process_wake_phrase(self, phrase: str) -> bool:
        if self.state.kill_switch_active or self.state.muted:
            return False
        if "hey jarvis" in phrase.lower():
            self.state.wake_word_detected = True
            return True
        return False

    def status(self) -> Dict[str, object]:
        return {
            "listening": self.state.listening,
            "muted": self.state.muted,
            "kill_switch_active": self.state.kill_switch_active,
            "wake_word_detected": self.state.wake_word_detected,
            "hardware_verified": self.state.hardware_verified,
        }
