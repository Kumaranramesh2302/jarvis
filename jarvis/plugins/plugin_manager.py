"""Unified PluginManager coordinating discovery, lifecycle, permissions, and execution."""

from __future__ import annotations

from typing import Optional

from jarvis.automation.executor import AuditLogger
from jarvis.plugins.builtin import (
    calculator_manifest,
    calculator_tools,
    notes_manifest,
    notes_tools,
    sysinfo_manifest,
    sysinfo_tools,
)
from jarvis.plugins.executor import PluginExecutionResult, PluginExecutor
from jarvis.plugins.permissions import PluginPermissionStore
from jarvis.plugins.registry import PluginRegistry


class PluginManager:
    """High-level manager for JARVIS plugins."""

    def __init__(self, audit_logger: Optional[AuditLogger] = None) -> None:
        self.registry = PluginRegistry()
        self.permissions = PluginPermissionStore()
        self.executor = PluginExecutor(
            self.registry, self.permissions, audit_logger=audit_logger
        )

    def load_builtins(self) -> None:
        """Register built-in offline plugins safely."""
        for manifest, tools in (
            (calculator_manifest(), calculator_tools()),
            (notes_manifest(), notes_tools()),
            (sysinfo_manifest(), sysinfo_tools()),
        ):
            if self.registry.get(manifest.plugin_id) is None:
                self.registry.register(manifest, tools)

    def execute(self, tool_name: str, args: Optional[dict] = None) -> PluginExecutionResult:
        return self.executor.execute_tool(tool_name, args)
