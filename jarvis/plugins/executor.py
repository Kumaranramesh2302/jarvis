"""Permission-checked, timeout-protected plugin tool executor."""

from __future__ import annotations

import concurrent.futures
from dataclasses import dataclass
from typing import Any, Dict, Optional

from jarvis.automation.executor import AuditLogger, redact_secrets
from jarvis.plugins.permissions import PluginPermissionStore
from jarvis.plugins.plugin_errors import PluginPermissionError
from jarvis.plugins.registry import PluginRegistry


@dataclass(frozen=True)
class PluginExecutionResult:
    plugin_id: str
    tool_name: str
    success: bool
    output: str
    error: Optional[str] = None


class PluginExecutor:
    """Executes registered plugin tools with permission checks, timeouts, and audit logs."""

    def __init__(
        self,
        registry: PluginRegistry,
        permissions: PluginPermissionStore,
        audit_logger: Optional[AuditLogger] = None,
        timeout_seconds: float = 5.0,
    ) -> None:
        self._registry = registry
        self._permissions = permissions
        self._audit = audit_logger or AuditLogger()
        self._timeout = timeout_seconds

    def execute_tool(
        self, tool_name: str, args: Optional[Dict[str, Any]] = None
    ) -> PluginExecutionResult:
        found = self._registry.find_tool(tool_name)
        if found is None:
            msg = f"Plugin tool '{tool_name}' not found or plugin is disabled."
            return PluginExecutionResult("", tool_name, False, "", error=msg)

        plugin, tool = found
        pid = plugin.manifest.plugin_id

        if tool.required_permission:
            try:
                self._permissions.require_permission(pid, tool.required_permission)
            except PluginPermissionError as exc:
                self._audit.record(pid, f"plugin:{tool_name}", "denied", "blocked", str(exc))
                return PluginExecutionResult(pid, tool_name, False, "", error=str(exc))

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(tool.handler, args or {})
            try:
                raw_out = future.result(timeout=self._timeout)
                if raw_out is None or not isinstance(raw_out, (str, int, float, dict, list)):
                    raise ValueError("Malformed plugin response type.")
                safe_out = redact_secrets(str(raw_out))
                self._audit.record(pid, f"plugin:{tool_name}", "approved", "success")
                return PluginExecutionResult(pid, tool_name, True, safe_out)
            except concurrent.futures.TimeoutError:
                msg = f"Plugin tool '{tool_name}' timed out after {self._timeout}s."
                self._audit.record(pid, f"plugin:{tool_name}", "approved", "timeout", msg)
                return PluginExecutionResult(pid, tool_name, False, "", error=msg)
            except Exception as exc:
                msg = redact_secrets(str(exc))
                self._audit.record(pid, f"plugin:{tool_name}", "approved", "failed", msg)
                return PluginExecutionResult(pid, tool_name, False, "", error=msg)
