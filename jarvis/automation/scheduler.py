"""SQLite-backed persistent scheduler and multilingual time parser (Stage 6)."""

from __future__ import annotations

import asyncio
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Iterator, List, Optional

from jarvis.automation.notifications import BaseNotifier, MockNotifier, NotificationError, NotificationPayload


class SchedulerStorageError(RuntimeError):
    """Raised when the scheduler SQLite database fails."""


class ReminderStatus(str, Enum):
    PENDING = "pending"
    DELIVERED = "delivered"
    DISMISSED = "dismissed"
    CANCELLED = "cancelled"


class RecurrenceType(str, Enum):
    NONE = "none"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    INTERVAL = "interval"


@dataclass(frozen=True)
class Reminder:
    id: Optional[int]
    message: str
    due_at: datetime
    recurrence: RecurrenceType = RecurrenceType.NONE
    interval_seconds: int = 0
    status: ReminderStatus = ReminderStatus.PENDING
    last_delivered_at: Optional[datetime] = None


@dataclass(frozen=True)
class ParsedTimeResult:
    due_at: Optional[datetime]
    recurrence: RecurrenceType = RecurrenceType.NONE
    interval_seconds: int = 0
    message: str = ""
    ambiguous: bool = False
    clarification: Optional[str] = None


_REL_MIN_RE = re.compile(
    r"(?:after|in|innum)\s+(\d+)\s+(?:minute|minutes|min|mins|நிமிடங்களில்)\b",
    re.IGNORECASE,
)
_REL_HR_RE = re.compile(
    r"(?:after|in|innum)\s+(\d+)\s+(?:hour|hours|hr|hrs)\b",
    re.IGNORECASE,
)
_TIME_OF_DAY_RE = re.compile(
    r"\b(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm|manikku)?\b",
    re.IGNORECASE,
)
_TOMORROW_RE = re.compile(r"\b(?:tomorrow|naalaikku|நாளை)\b", re.IGNORECASE)
_DAILY_RE = re.compile(r"\b(?:every\s+day|daily|தினமும்)\b", re.IGNORECASE)
_NIGHT_RE = re.compile(r"\b(?:night|evening|raathiri)\b", re.IGNORECASE)
_MORNING_RE = re.compile(r"\b(?:morning|kaalai)\b", re.IGNORECASE)


class MultilingualTimeParser:
    """Parses English, Tamil, and Tanglish time expressions into timezone-aware datetimes."""

    def parse(
        self, text: str, now: Optional[datetime] = None
    ) -> ParsedTimeResult:
        ref = now or datetime.now().astimezone()
        cleaned = (text or "").strip()
        if not cleaned:
            return ParsedTimeResult(
                due_at=None,
                ambiguous=True,
                clarification="Please specify what and when you want to be reminded.",
            )

        # 1. Relative minutes
        m_min = _REL_MIN_RE.search(cleaned)
        if m_min:
            mins = int(m_min.group(1))
            return ParsedTimeResult(
                due_at=ref + timedelta(minutes=mins),
                recurrence=RecurrenceType.NONE,
                message=cleaned,
            )

        # 2. Relative hours
        m_hr = _REL_HR_RE.search(cleaned)
        if m_hr:
            hrs = int(m_hr.group(1))
            return ParsedTimeResult(
                due_at=ref + timedelta(hours=hrs),
                recurrence=RecurrenceType.NONE,
                message=cleaned,
            )

        # 3. Daily / Tomorrow with explicit hour
        is_daily = bool(_DAILY_RE.search(cleaned))
        is_tomorrow = bool(_TOMORROW_RE.search(cleaned))
        m_tod = _TIME_OF_DAY_RE.search(cleaned)

        if m_tod and (m_tod.group(3) or is_daily or is_tomorrow or _NIGHT_RE.search(cleaned) or _MORNING_RE.search(cleaned)):
            hour = int(m_tod.group(1))
            minute = int(m_tod.group(2) or 0)
            meridiem = (m_tod.group(3) or "").lower()
            if meridiem == "pm" and hour < 12:
                hour += 12
            elif meridiem == "am" and hour == 12:
                hour = 0
            elif _NIGHT_RE.search(cleaned) and hour < 12:
                hour += 12

            target = ref.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if is_tomorrow or target <= ref:
                target += timedelta(days=1)

            return ParsedTimeResult(
                due_at=target,
                recurrence=RecurrenceType.DAILY if is_daily else RecurrenceType.NONE,
                message=cleaned,
            )

        return ParsedTimeResult(
            due_at=None,
            ambiguous=True,
            message=cleaned,
            clarification="Could you specify the exact time (e.g., 'at 8 AM' or 'after 10 minutes')?",
        )


class PersistentScheduler:
    """SQLite-backed persistent reminder scheduler."""

    def __init__(
        self,
        db_path: str | Path = "data/jarvis_reminders.db",
        notifier: Optional[BaseNotifier] = None,
    ) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._notifier = notifier or MockNotifier()
        self._running = False
        self._task: Optional[asyncio.Task[None]] = None
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = sqlite3.connect(str(self._db_path), timeout=10.0)
            conn.row_factory = sqlite3.Row
            with conn:
                yield conn
        except sqlite3.Error as exc:
            raise SchedulerStorageError(f"Scheduler database error: {exc}") from exc
        finally:
            if conn is not None:
                conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message TEXT NOT NULL,
                    due_at TEXT NOT NULL,
                    recurrence TEXT NOT NULL DEFAULT 'none',
                    interval_seconds INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'pending',
                    last_delivered_at TEXT
                )
                """
            )

    @staticmethod
    def _row_to_reminder(row: sqlite3.Row) -> Reminder:
        return Reminder(
            id=int(row["id"]),
            message=str(row["message"]),
            due_at=datetime.fromisoformat(str(row["due_at"])),
            recurrence=RecurrenceType(str(row["recurrence"])),
            interval_seconds=int(row["interval_seconds"]),
            status=ReminderStatus(str(row["status"])),
            last_delivered_at=(
                datetime.fromisoformat(str(row["last_delivered_at"]))
                if row["last_delivered_at"]
                else None
            ),
        )

    def create_reminder(
        self,
        message: str,
        due_at: datetime,
        recurrence: RecurrenceType = RecurrenceType.NONE,
        interval_seconds: int = 0,
    ) -> Reminder:
        if not message or not message.strip():
            raise ValueError("Reminder message cannot be empty.")
        aware_due = due_at if due_at.tzinfo else due_at.astimezone()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO reminders (message, due_at, recurrence, interval_seconds, status)
                VALUES (?, ?, ?, ?, 'pending')
                """,
                (message.strip(), aware_due.isoformat(), recurrence.value, interval_seconds),
            )
            rid = cur.lastrowid
        return Reminder(
            id=rid,
            message=message.strip(),
            due_at=aware_due,
            recurrence=recurrence,
            interval_seconds=interval_seconds,
            status=ReminderStatus.PENDING,
        )

    def list_reminders(self, status: Optional[ReminderStatus] = None) -> List[Reminder]:
        sql = "SELECT * FROM reminders"
        params: tuple[object, ...] = ()
        if status is not None:
            sql += " WHERE status = ?"
            params = (status.value,)
        sql += " ORDER BY due_at ASC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_reminder(r) for r in rows]

    def snooze_reminder(self, reminder_id: int, minutes: int = 10) -> bool:
        new_due = datetime.now().astimezone() + timedelta(minutes=minutes)
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE reminders SET due_at = ?, status = 'pending' WHERE id = ?",
                (new_due.isoformat(), reminder_id),
            )
            return cur.rowcount > 0

    def cancel_reminder(self, reminder_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE reminders SET status = 'cancelled' WHERE id = ?",
                (reminder_id,),
            )
            return cur.rowcount > 0

    def dismiss_reminder(self, reminder_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE reminders SET status = 'dismissed' WHERE id = ?",
                (reminder_id,),
            )
            return cur.rowcount > 0

    def _next_due(self, rem: Reminder) -> Optional[datetime]:
        if rem.recurrence == RecurrenceType.DAILY:
            return rem.due_at + timedelta(days=1)
        if rem.recurrence == RecurrenceType.WEEKLY:
            return rem.due_at + timedelta(weeks=1)
        if rem.recurrence == RecurrenceType.MONTHLY:
            return rem.due_at + timedelta(days=30)
        if rem.recurrence == RecurrenceType.INTERVAL and rem.interval_seconds > 0:
            return rem.due_at + timedelta(seconds=rem.interval_seconds)
        return None

    def check_due_reminders(self, now: Optional[datetime] = None) -> List[Reminder]:
        """Deliver due pending reminders and advance recurring ones."""
        ref = now or datetime.now().astimezone()
        delivered: List[Reminder] = []
        for rem in self.list_reminders(status=ReminderStatus.PENDING):
            if rem.due_at <= ref:
                try:
                    self._notifier.send(
                        NotificationPayload(title="JARVIS Reminder", message=rem.message)
                    )
                except NotificationError:
                    # Leave as pending for retry on next tick
                    continue

                next_due = self._next_due(rem)
                with self._connect() as conn:
                    if next_due is not None:
                        conn.execute(
                            "UPDATE reminders SET due_at = ?, last_delivered_at = ? WHERE id = ?",
                            (next_due.isoformat(), ref.isoformat(), rem.id),
                        )
                    else:
                        conn.execute(
                            "UPDATE reminders SET status = 'delivered', last_delivered_at = ? WHERE id = ?",
                            (ref.isoformat(), rem.id),
                        )
                delivered.append(rem)
        return delivered

    async def start_background(self, poll_seconds: float = 1.0) -> None:
        if self._running:
            return
        self._running = True

        async def _loop() -> None:
            while self._running:
                self.check_due_reminders()
                await asyncio.sleep(poll_seconds)

        self._task = asyncio.create_task(_loop())

    async def stop_background(self) -> None:
        self._running = False
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
