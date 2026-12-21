"""Stage 77: Real-Time Voice Hardware Integration."""

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class AudioDevice:
    device_id: str
    name: str
    kind: str  # input | output
    connected: bool = True


class WindowsAudioDeviceManager:
    """Manages Windows audio device selection, disconnection recovery, and privacy gating."""

    def __init__(self) -> None:
        self._devices: Dict[str, AudioDevice] = {}
        self.active_input_id: str = ""
        self.active_output_id: str = ""
        self.hardware_verified: bool = False

    def register_device(self, device: AudioDevice) -> None:
        self._devices[device.device_id] = device

    def select_input(self, device_id: str, listening_authorized: bool) -> bool:
        if not listening_authorized:
            return False
        dev = self._devices.get(device_id)
        if not dev or dev.kind != "input" or not dev.connected:
            return False
        self.active_input_id = device_id
        return True

    def mark_disconnected(self, device_id: str) -> None:
        if device_id in self._devices:
            self._devices[device_id].connected = False
        if self.active_input_id == device_id:
            self.active_input_id = ""
        if self.active_output_id == device_id:
            self.active_output_id = ""

    def list_connected(self, kind: str) -> List[AudioDevice]:
        return [d for d in self._devices.values() if d.kind == kind and d.connected]
