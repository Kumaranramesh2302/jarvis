"""Stage 150: Unified Personal Assistant Coordinator."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict

from jarvis.automation.notifications import WindowsBalloonNotifier
from jarvis.automation.scheduler import PersistentScheduler
from jarvis.browser.chrome_automation import SafeBrowserController
from jarvis.os.windows_control import WindowsControlAgent
from jarvis.personal_intelligence.task_manager import TaskManager


class PersonalAssistantCoordinator:
    """Coordinates reminders, personal tasks, Windows control, and browser actions."""

    def __init__(self, data_dir: Path | str = "data") -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.scheduler = PersistentScheduler(
            db_path=self.data_dir / "jarvis_reminders.db",
            notifier=WindowsBalloonNotifier(),
        )
        self.tasks = TaskManager(db_path=self.data_dir / "jarvis_personal.db")
        self.windows = WindowsControlAgent()
        self.browser = SafeBrowserController()

    def create_reminder_in_minutes(self, message: str, minutes: int = 5) -> Dict[str, Any]:
        due = datetime.now(timezone.utc) + timedelta(minutes=max(1, minutes))
        rem = self.scheduler.create_reminder(message=message, due_at=due)
        return {"id": rem.id, "message": rem.message, "due_at": rem.due_at.isoformat()}

    def add_task(self, title: str, project: str = "personal") -> Dict[str, Any]:
        t = self.tasks.create_task(title=title, project=project)
        return {"id": t.id, "title": t.title, "status": t.status.value}
