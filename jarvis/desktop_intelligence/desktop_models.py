"""Data models for Stage 16 Desktop Intelligence."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class WindowInfo:
    window_id: str
    title: str
    app_id: str
    is_active: bool = False


@dataclass(frozen=True)
class UIElement:
    element_id: str
    name: str
    control_type: str
    value: Optional[str] = None


@dataclass(frozen=True)
class ScreenCaptureResult:
    image_path: str
    width: int
    height: int
    authorized: bool = True


@dataclass(frozen=True)
class DesktopActionResult:
    action: str
    target: str
    success: bool
    verified: bool
    detail: str
    warnings: List[str] = field(default_factory=list)
