"""Coordinates existing JARVIS services for workflow step execution."""

from __future__ import annotations

from typing import Any, Callable, Dict

from jarvis.automation.executor import ActionExecutor
from jarvis.orchestration.orchestration_errors import WorkflowExecutionError


class AgentCoordinator:
    """Routes authorized workflow tool calls to registered JARVIS services."""

    def __init__(self, action_executor: ActionExecutor | None = None) -> None:
        self._executor = action_executor or ActionExecutor()
        self._handlers: Dict[str, Callable[[Dict[str, Any]], str]] = {
            "system_info": self._run_system_info,
        }

    def register_tool(
        self, name: str, handler: Callable[[Dict[str, Any]], str]
    ) -> None:
        self._handlers[name] = handler

    def has_tool(self, name: str) -> bool:
        return name in self._handlers

    def _run_system_info(self, _params: Dict[str, Any]) -> str:
        res = self._executor.execute("system_info")
        if not res.success:
            raise WorkflowExecutionError(res.error or "system_info failed")
        return res.output

    def execute_tool(self, tool_name: str, params: Dict[str, Any]) -> str:
        handler = self._handlers.get(tool_name)
        if handler is None:
            raise WorkflowExecutionError(f"Unregistered orchestration tool: '{tool_name}'.")
        return handler(params)
