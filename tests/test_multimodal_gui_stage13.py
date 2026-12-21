"""Tests for Stage 13: Multimodal GUI Integration."""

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


class TestMultimodalGUIStage13(unittest.TestCase):
    def test_gui_has_shared_multimodal_engine(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            brain = JarvisBrain(JarvisConfig(provider_type="mock", memory_db_path=str(tmp_path / "m.db")))
            sched = PersistentScheduler(db_path=tmp_path / "r.db", notifier=MockNotifier())
            pm = PluginManager()
            ctrl = UnifiedDesktopController(brain=brain, scheduler=sched)
            gui = JarvisGUIApp(ctrl, brain, sched, pm)
            self.assertIsNotNone(gui.multimodal)
            gui.close()
