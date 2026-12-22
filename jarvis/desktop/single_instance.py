"""Stage 3: Lightweight single-instance guard for JARVIS desktop app."""

from __future__ import annotations

import socket
from typing import Optional


class SingleInstanceGuard:
    """Prevents duplicate desktop instances by binding a localhost TCP port."""

    def __init__(self, port: int = 47123) -> None:
        self.port = port
        self._sock: Optional[socket.socket] = None

    def acquire(self) -> bool:
        if self._sock is not None:
            return True
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", self.port))
            s.listen(1)
            self._sock = s
            return True
        except OSError:
            s.close()
            return False

    def release(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            finally:
                self._sock = None
