"""Stage 16: Lightweight, permission-gated Computer Vision & Screen Understanding.

Read/understand only. Zero heavy local models, zero background surveillance,
zero permanent screenshot storage, and strict explicit consent for external uploads.
"""

from __future__ import annotations

import ctypes
import json
import re
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

_SCREEN_QUERY_RE = re.compile(
    r"\b(?:(?:read|what(?:'s|\s+is)\s+on|summarize|explain|inspect|check|look\s+at)\s+(?:what\s+i(?:'m|\s+am)\s+looking\s+at|everything\s+here|(?:this|my|the)\s+(?:screen|page|error|window|paragraph|pdf|document|code(?:\s+i(?:'m|\s+am)\s+viewing)?|vs\s*code\s+error|application))|what\s+is\s+(?:this\s+error|this\s+application\s+doing)|what\s+does\s+this\s+code\s+do|important\s+information\s+on\s+this\s+page)\b",
    re.IGNORECASE,
)


def format_universal_screen_context(res: "ScreenUnderstandingResult") -> Dict[str, Any]:
    """Return structured, app-agnostic context from a ScreenUnderstandingResult."""
    text = res.extracted_text or ""
    lines = [l for l in text.splitlines() if l.strip()]
    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    return {
        "window_title": res.metadata.active_window_title if res.metadata else "",
        "resolution": f"{res.metadata.width}x{res.metadata.height}" if res.metadata else "0x0",
        "ocr_available": res.ocr_available,
        "line_count": len(lines),
        "paragraph_count": len(paragraphs),
        "extracted_text": text,
        "external_upload_allowed": res.external_upload_allowed,
    }


def is_screen_query(text: str) -> bool:
    """Return True if the utterance asks JARVIS to read/inspect the current screen."""
    return bool(_SCREEN_QUERY_RE.search((text or "").strip()))


def format_screen_reply(res: "ScreenUnderstandingResult") -> str:
    """Format an honest spoken/text reply from a local ScreenUnderstandingResult."""
    if not res.ok:
        if res.status == "permission_denied":
            return "Screen permission is not granted yet. Click Screen Intelligence and grant permission first."
        return f"I couldn't inspect the screen: {res.error or res.unavailable_info}"
    if res.extracted_text:
        snippet = res.extracted_text[:450]
        return f"On your screen, I read: {snippet}"
    if res.unavailable_info:
        return f"Screen capture checked, {res.unavailable_info}"
    return "I inspected your screen locally, and no readable text was detected."


@dataclass(frozen=True)
class ScreenCapabilities:
    display_metrics_available: bool
    active_window_available: bool
    image_capture_available: bool
    ocr_available: bool
    ocr_engine: Optional[str]


@dataclass(frozen=True)
class ScreenMetadata:
    width: int
    height: int
    active_window_title: str
    captured_at: str


@dataclass(frozen=True)
class ScreenUnderstandingResult:
    ok: bool
    status: str  # "ok" | "permission_denied" | "ocr_unavailable" | "error"
    metadata: Optional[ScreenMetadata]
    extracted_text: str
    inferred_context: str
    unavailable_info: str
    ocr_available: bool
    external_upload_allowed: bool
    error: Optional[str] = None


def detect_capabilities() -> ScreenCapabilities:
    """Honest runtime detection of screen capture and OCR dependencies."""
    is_win = sys.platform == "win32"
    img_cap = is_win  # Native Win32 GDI BitBlt/GetDIBits available with zero deps
    if not img_cap:
        for mod in ("mss", "PIL"):
            try:
                __import__(mod)
                img_cap = True
                break
            except ImportError:
                continue

    winrt_ocr = False
    if is_win:
        try:
            __import__("winrt.windows.media.ocr")
            __import__("winrt.windows.graphics.imaging")
            __import__("winrt.windows.storage.streams")
            winrt_ocr = True
        except ImportError:
            winrt_ocr = False

    tess_exe = shutil.which("tesseract")
    pytess = False
    try:
        __import__("pytesseract")
        pytess = True
    except ImportError:
        pytess = False

    ocr_ok = bool(winrt_ocr or (tess_exe and pytess))
    ocr_engine = "windows_media_ocr" if winrt_ocr else ("tesseract" if (tess_exe and pytess) else None)
    return ScreenCapabilities(
        display_metrics_available=is_win,
        active_window_available=is_win,
        image_capture_available=img_cap,
        ocr_available=ocr_ok,
        ocr_engine=ocr_engine,
    )


def extract_text_from_bgra(width: int, height: int, bgra_bytes: bytes) -> str:
    """Run local Windows.Media.Ocr on an in-memory BGRA8 pixel buffer (zero disk writes)."""
    if sys.platform != "win32":
        raise RuntimeError("Windows.Media.Ocr is only supported on Windows.")
    if width <= 0 or height <= 0 or len(bgra_bytes) != width * height * 4:
        raise ValueError("Invalid BGRA8 buffer dimensions.")

    import asyncio
    from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter

    async def _run() -> str:
        engine = OcrEngine.try_create_from_user_profile_languages()
        if engine is None:
            raise RuntimeError("Windows.Media.Ocr engine unavailable for current user languages.")
        writer = DataWriter()
        writer.write_bytes(bgra_bytes)
        buf = writer.detach_buffer()
        bmp = SoftwareBitmap.create_copy_from_buffer(
            buf, BitmapPixelFormat.BGRA8, width, height, BitmapAlphaMode.IGNORE
        )
        result = await engine.recognize_async(bmp)
        # Preserve reading order, line breaks, and paragraph gaps using OCR line geometry.
        items: list[tuple[float, float, float, str]] = []
        for line in result.lines:
            txt = (line.text or "").strip()
            if not txt:
                continue
            words = list(line.words)
            if words:
                rect = words[0].bounding_rect
                items.append((float(rect.y), float(rect.x), float(rect.height), txt))
            else:
                items.append((0.0, 0.0, 14.0, txt))
        if not items:
            return (result.text or "").strip()
        items.sort(key=lambda t: (round(t[0] / 8.0), t[1]))
        heights = sorted(t[2] for t in items if t[2] > 0)
        med_h = heights[len(heights) // 2] if heights else 14.0
        out_lines: list[str] = [items[0][3]]
        prev_y = items[0][0]
        for y, _x, _h, txt in items[1:]:
            if (y - prev_y) > med_h * 2.2:
                out_lines.append("")
            out_lines.append(txt)
            prev_y = y
        return "\n".join(out_lines).strip()

    return asyncio.run(_run())


def capture_primary_screen_bgra() -> tuple[int, int, bytes]:
    """Capture actual primary display pixels in memory via Win32 GDI (zero disk writes)."""
    if sys.platform != "win32":
        raise RuntimeError("Native Win32 GDI screen capture is only supported on Windows.")

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    width = int(user32.GetSystemMetrics(0))
    height = int(user32.GetSystemMetrics(1))
    if width <= 0 or height <= 0:
        raise RuntimeError("Invalid primary display dimensions.")

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", ctypes.c_uint32),
            ("biWidth", ctypes.c_int32),
            ("biHeight", ctypes.c_int32),
            ("biPlanes", ctypes.c_uint16),
            ("biBitCount", ctypes.c_uint16),
            ("biCompression", ctypes.c_uint32),
            ("biSizeImage", ctypes.c_uint32),
            ("biXPelsPerMeter", ctypes.c_int32),
            ("biYPelsPerMeter", ctypes.c_int32),
            ("biClrUsed", ctypes.c_uint32),
            ("biClrImportant", ctypes.c_uint32),
        ]

    hdc_screen = user32.GetDC(0)
    hdc_mem = None
    hbmp = None
    old_obj = None
    try:
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
        hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, width, height)
        old_obj = gdi32.SelectObject(hdc_mem, hbmp)
        SRCCOPY = 0x00CC0020
        ok = gdi32.BitBlt(hdc_mem, 0, 0, width, height, hdc_screen, 0, 0, SRCCOPY)
        if not ok:
            raise OSError("Win32 BitBlt failed.")
        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = width
        bmi.biHeight = -height  # top-down DIB
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        buf_size = width * height * 4
        buf = ctypes.create_string_buffer(buf_size)
        lines = gdi32.GetDIBits(hdc_mem, hbmp, 0, height, buf, ctypes.byref(bmi), 0)
        if lines == 0:
            raise OSError("Win32 GetDIBits returned 0 scan lines.")
        return width, height, buf.raw
    finally:
        if hdc_mem and old_obj:
            gdi32.SelectObject(hdc_mem, old_obj)
        if hbmp:
            gdi32.DeleteObject(hbmp)
        if hdc_mem:
            gdi32.DeleteDC(hdc_mem)
        if hdc_screen:
            user32.ReleaseDC(0, hdc_screen)


def _read_win32_metadata() -> ScreenMetadata:
    now = datetime.now(timezone.utc).isoformat()
    if sys.platform != "win32":
        return ScreenMetadata(width=0, height=0, active_window_title="", captured_at=now)
    user32 = ctypes.windll.user32
    width = int(user32.GetSystemMetrics(0))
    height = int(user32.GetSystemMetrics(1))
    hwnd = user32.GetForegroundWindow()
    title = ""
    if hwnd:
        length = int(user32.GetWindowTextLengthW(hwnd))
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value
    return ScreenMetadata(width=width, height=height, active_window_title=title, captured_at=now)


class ScreenVisionEngine:
    """Permission-gated screen metadata & OCR understanding engine (read-only)."""

    def __init__(
        self,
        permission_granted: bool = False,
        permission_file: Optional[Path | str] = None,
    ) -> None:
        self._permission_file: Optional[Path] = Path(permission_file) if permission_file else None
        self._permission_granted = bool(permission_granted)
        self._external_consent = False
        if self._permission_file is not None and not permission_granted:
            loaded = self._load_persisted_state()
            self._permission_granted = loaded["permission_granted"]
            self._external_consent = loaded["external_consent"]
        self._caps = detect_capabilities()
        self.last_status: str = "permission_granted" if self._permission_granted else "idle"
        self.last_error: Optional[str] = None
        self.last_metadata: Optional[ScreenMetadata] = None

    def _load_persisted_state(self) -> Dict[str, bool]:
        """Fail-closed load of persistent screen permission flags (never stores screenshots)."""
        if self._permission_file is None or not self._permission_file.is_file():
            return {"permission_granted": False, "external_consent": False}
        try:
            raw = json.loads(self._permission_file.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return {"permission_granted": False, "external_consent": False}
            return {
                "permission_granted": bool(raw.get("permission_granted", False)),
                "external_consent": bool(raw.get("external_consent", False)),
            }
        except Exception:
            return {"permission_granted": False, "external_consent": False}

    def _save_persisted_state(self) -> None:
        if self._permission_file is None:
            return
        self._permission_file.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "permission_granted": bool(self._permission_granted),
            "external_consent": bool(self._external_consent),
        }
        tmp = self._permission_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self._permission_file)

    @property
    def permission_granted(self) -> bool:
        return self._permission_granted

    @property
    def external_consent(self) -> bool:
        return self._external_consent

    def grant_permission(self) -> None:
        self._permission_granted = True
        self._save_persisted_state()
        self.last_status = "permission_granted"

    def revoke_permission(self) -> None:
        self._permission_granted = False
        self._external_consent = False
        self.last_metadata = None  # release retained metadata on revoke
        self._save_persisted_state()
        self.last_status = "permission_revoked"

    def set_external_consent(self, allowed: bool) -> None:
        self._external_consent = bool(allowed) and self._permission_granted
        self._save_persisted_state()

    def get_status(self) -> Dict[str, Any]:
        c = self._caps
        return {
            "permission_granted": self._permission_granted,
            "external_consent": self._external_consent,
            "persistent": self._permission_file is not None,
            "display_metrics_available": c.display_metrics_available,
            "active_window_available": c.active_window_available,
            "image_capture_available": c.image_capture_available,
            "ocr_available": c.ocr_available,
            "ocr_engine": c.ocr_engine,
            "last_status": self.last_status,
            "last_error": self.last_error,
            "read_only": True,
        }

    def capture_screen_pixels(self) -> tuple[int, int, bytes]:
        """Permission-gated in-memory Win32 GDI pixel capture (never saved to disk)."""
        if not self._permission_granted:
            self.last_status = "permission_denied"
            raise PermissionError("Screen capture permission has not been granted by the user.")
        try:
            w, h, raw = capture_primary_screen_bgra()
            self.last_status = "captured"
            self.last_error = None
            return w, h, raw
        except Exception as exc:
            self.last_status = "error"
            self.last_error = f"{type(exc).__name__}: {exc}"
            raise

    def capture_metadata(self) -> ScreenMetadata:
        if not self._permission_granted:
            self.last_status = "permission_denied"
            raise PermissionError("Screen capture permission has not been granted by the user.")
        try:
            meta = _read_win32_metadata()
            self.last_metadata = meta
            self.last_status = "ok"
            self.last_error = None
            return meta
        except Exception as exc:
            self.last_status = "error"
            self.last_error = f"{type(exc).__name__}: {exc}"
            raise

    def understand_screen(
        self,
        question: str = "",
        *,
        external_consent: bool = False,
    ) -> ScreenUnderstandingResult:
        """Inspect active screen metadata and honestly report OCR availability."""
        if not self._permission_granted:
            self.last_status = "permission_denied"
            return ScreenUnderstandingResult(
                ok=False,
                status="permission_denied",
                metadata=None,
                extracted_text="",
                inferred_context="",
                unavailable_info="Screen permission is not granted. Please enable Screen Intelligence first.",
                ocr_available=self._caps.ocr_available,
                external_upload_allowed=False,
                error="permission_denied",
            )
        try:
            meta = self.capture_metadata()
        except Exception as exc:
            return ScreenUnderstandingResult(
                ok=False,
                status="error",
                metadata=None,
                extracted_text="",
                inferred_context="",
                unavailable_info="Display metadata capture failed.",
                ocr_available=self._caps.ocr_available,
                external_upload_allowed=False,
                error=f"{type(exc).__name__}: {exc}",
            )

        inferred = (
            f"Active window: {meta.active_window_title}"
            if meta.active_window_title
            else "No active foreground window title exposed."
        )
        extracted = ""
        unavailable = ""
        if self._caps.ocr_available:
            try:
                w, h, raw = capture_primary_screen_bgra()
                extracted = extract_text_from_bgra(w, h, raw)
                del raw  # release pixel memory immediately
            except Exception as exc:
                self.last_error = f"{type(exc).__name__}: {exc}"
                unavailable = f"OCR capture skipped/unavailable in this session: {self.last_error}"
        else:
            unavailable = "Local OCR engine (Windows.Media.Ocr bindings or Tesseract) is not installed."
        return ScreenUnderstandingResult(
            ok=True,
            status="ok" if self._caps.ocr_available and not unavailable else "ocr_unavailable",
            metadata=meta,
            extracted_text=extracted,
            inferred_context=inferred,
            unavailable_info=unavailable,
            ocr_available=self._caps.ocr_available,
            external_upload_allowed=bool(external_consent),
            error=None,
        )
