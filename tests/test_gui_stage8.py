"""Automated tests for Stage 8: Optional Desktop GUI."""

import tempfile
import unittest
from pathlib import Path

from jarvis.automation.notifications import MockNotifier
from jarvis.automation.scheduler import PersistentScheduler
from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.gui.app import JarvisGUIApp
from jarvis.interface.unified_desktop import UnifiedDesktopController
from jarvis.plugins.plugin_manager import PluginManager


class TestGUIStage8(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp.name)
        self.brain = JarvisBrain(
            JarvisConfig(provider_type="mock", memory_db_path=str(tmp_path / "mem.db"))
        )
        self.sched = PersistentScheduler(
            db_path=tmp_path / "rem.db", notifier=MockNotifier()
        )
        self.pm = PluginManager()
        self.pm.load_builtins()
        self.ctrl = UnifiedDesktopController(brain=self.brain, scheduler=self.sched)
        self.gui = JarvisGUIApp(
            controller=self.ctrl,
            brain=self.brain,
            scheduler=self.sched,
            plugin_manager=self.pm,
        )

    def tearDown(self) -> None:
        self.gui.close()
        self._tmp.cleanup()

    def test_dashboard_state_and_shared_chat(self) -> None:
        state = self.gui.get_dashboard_state()
        self.assertEqual(state["mode"], "text")
        self.assertEqual(state["provider"], "mock")
        self.assertEqual(state["plugins_enabled"], "3/3")

        reply = self.gui.send_chat("Vanakkam Jarvis, epdi irukka?")
        self.assertIn("Vanakkam", reply)
