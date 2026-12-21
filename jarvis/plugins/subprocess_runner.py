"""Subprocess plugin runner with sanitized environment, timeouts, and cleanup."""

from __future__ import annotations

import subprocess
import sys
import uuid
from typing import Any, Dict, Optional

from jarvis.plugins.plugin_errors import PluginExecutionError
from jarvis.plugins.rpc_protocol import (
    RPCProtocolError,
    RPCRequest,
    decode_response,
    encode_request,
)
from jarvis.plugins.sandbox_policy import SandboxPolicy, build_sanitized_env


class SubprocessPluginRunner:
    """Executes a plugin tool in an isolated subprocess over JSON-RPC."""

    def __init__(self, policy: Optional[SandboxPolicy] = None) -> None:
        self._policy = policy or SandboxPolicy()

    def run_tool(
        self,
        entry_point: str,
        tool_name: str,
        args: Optional[Dict[str, Any]] = None,
    ) -> Any:
        env = build_sanitized_env(self._policy)
        req_hs = RPCRequest(id=str(uuid.uuid4()), method="handshake", params={})
        req_exec = RPCRequest(
            id=str(uuid.uuid4()),
            method="execute",
            params={"tool": tool_name, "args": args or {}},
        )
        req_bye = RPCRequest(id=str(uuid.uuid4()), method="shutdown", params={})

        stdin_payload = (
            encode_request(req_hs, max_bytes=self._policy.max_request_bytes)
            + encode_request(req_exec, max_bytes=self._policy.max_request_bytes)
            + encode_request(req_bye, max_bytes=self._policy.max_request_bytes)
        )

        proc = subprocess.Popen(
            [sys.executable, "-m", "jarvis.plugins.worker", entry_point],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
        )
        try:
            stdout_data, stderr_data = proc.communicate(
                input=stdin_payload,
                timeout=self._policy.startup_timeout + self._policy.execution_timeout,
            )
        except subprocess.TimeoutExpired as exc:
            proc.kill()
            proc.communicate()
            raise PluginExecutionError(
                f"Subprocess plugin '{entry_point}' timed out."
            ) from exc

        if proc.returncode != 0:
            raise PluginExecutionError(
                f"Subprocess plugin exited with code {proc.returncode}: {stderr_data.strip()}"
            )

        lines = [ln for ln in stdout_data.splitlines() if ln.strip()]
        if len(lines) < 2:
            raise PluginExecutionError("Subprocess plugin did not return execute response.")

        try:
            decode_response(lines[0], expected_id=req_hs.id, max_bytes=self._policy.max_response_bytes)
            exec_resp = decode_response(
                lines[1], expected_id=req_exec.id, max_bytes=self._policy.max_response_bytes
            )
        except RPCProtocolError as exc:
            raise PluginExecutionError(f"RPC protocol error: {exc}") from exc

        if exec_resp.error is not None:
            raise PluginExecutionError(
                str(exec_resp.error.get("message", "Unknown plugin error"))
            )
        return exec_resp.result
