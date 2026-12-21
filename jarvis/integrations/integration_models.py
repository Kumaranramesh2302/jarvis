"""Data models for Stage 17 External Integrations."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass(frozen=True)
class IntegrationSpec:
    service_id: str
    capabilities: tuple[str, ...]
    auth_method: str
    connected: bool = False


@dataclass(frozen=True)
class CalendarEvent:
    event_id: str
    title: str
    start_at: datetime
    end_at: datetime


@dataclass(frozen=True)
class EmailMessage:
    message_id: str
    recipient: str
    subject: str
    body: str
    is_draft: bool = True
    attachments: List[str] = field(default_factory=list)
