"""Plugin registry for managing loaded plugins and their tools."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from jarvis.plugins.manifest import PluginManifest
from jarvis.plugins.plugin_errors import PluginError


@dataclass
class PluginTool:
    name: str
    description: str
    handler: Callable[[Dict[str, Any]], Any]
    required_permission: Optional[str] = None


@dataclass
class RegisteredPlugin:
    manifest: PluginManifest
    enabled: bool = True
    tools: Dict[str, PluginTool] = field(default_factory=dict)
    last_error: Optional[str] = None


class PluginRegistry:
    """Central registry preventing duplicate plugin IDs and managing enable/disable."""

    def __init__(self) -> None:
        self._plugins: Dict[str, RegisteredPlugin] = {}

    def register(self, manifest: PluginManifest, tools: List[PluginTool]) -> None:
        if manifest.plugin_id in self._plugins:
            raise PluginError(f"Duplicate plugin_id '{manifest.plugin_id}'.")
        tool_map = {t.name: t for t in tools}
        self._plugins[manifest.plugin_id] = RegisteredPlugin(
            manifest=manifest, enabled=True, tools=tool_map
        )

    def unregister(self, plugin_id: str) -> bool:
        return self._plugins.pop(plugin_id, None) is not None

    def set_enabled(self, plugin_id: str, enabled: bool) -> None:
        if plugin_id not in self._plugins:
            raise PluginError(f"Plugin '{plugin_id}' is not registered.")
        self._plugins[plugin_id].enabled = enabled

    def get(self, plugin_id: str) -> Optional[RegisteredPlugin]:
        return self._plugins.get(plugin_id)

    def list_plugins(self) -> List[RegisteredPlugin]:
        return list(self._plugins.values())

    def find_tool(self, tool_name: str) -> Optional[tuple[RegisteredPlugin, PluginTool]]:
        for plugin in self._plugins.values():
            if plugin.enabled and tool_name in plugin.tools:
                return plugin, plugin.tools[tool_name]
        return None
