"""Automated tests for Stage 9: Subprocess Plugin Isolation & JSON-RPC."""

import os
import unittest
from unittest.mock import patch

from jarvis.plugins.plugin_errors import PluginExecutionError
from jarvis.plugins.rpc_protocol import (
    RPCProtocolError,
    RPCRequest,
    decode_response,
    encode_request,
)
from jarvis.plugins.sandbox_policy import SandboxPolicy, build_sanitized_env
from jarvis.plugins.subprocess_runner import SubprocessPluginRunner


def sample_worker_handler(tool: str, args: dict) -> str:
    if tool == "echo":
        return f"echo:{args.get('msg', '')}"
    if tool == "check_env":
        return os.environ.get("SECRET_API_KEY", "MISSING")
    raise ValueError(f"Unknown tool: {tool}")


class TestSubprocessPluginsStage9(unittest.TestCase):
    def test_rpc_protocol_validation(self) -> None:
        req = RPCRequest(id="1", method="execute", params={"tool": "echo"})
        encoded = encode_request(req)
        self.assertIn('"jsonrpc": "2.0"', encoded)

        with self.assertRaises(RPCProtocolError):
            decode_response("not-json", expected_id="1")

        with self.assertRaises(RPCProtocolError):
            decode_response('{"jsonrpc": "2.0", "id": "2", "result": 1}', expected_id="1")

    def test_environment_sanitization_strips_secrets(self) -> None:
        with patch.dict(os.environ, {"SECRET_API_KEY": "sk-supersecret", "PATH": "C:\\Windows"}):
            env = build_sanitized_env(SandboxPolicy())
            self.assertNotIn("SECRET_API_KEY", env)
            self.assertIn("PATH", env)

    def test_subprocess_runner_executes_and_isolates_secrets(self) -> None:
        runner = SubprocessPluginRunner(SandboxPolicy(startup_timeout=5.0, execution_timeout=5.0))
        with patch.dict(os.environ, {"SECRET_API_KEY": "sk-supersecret"}):
            out = runner.run_tool(
                "tests.test_subprocess_plugins_stage9:sample_worker_handler",
                "echo",
                {"msg": "Vanakkam"},
            )
            self.assertEqual(out, "echo:Vanakkam")

            env_check = runner.run_tool(
                "tests.test_subprocess_plugins_stage9:sample_worker_handler",
                "check_env",
                {},
            )
            self.assertEqual(env_check, "MISSING")

    def test_subprocess_runner_handles_invalid_entrypoint(self) -> None:
        runner = SubprocessPluginRunner()
        with self.assertRaises(PluginExecutionError):
            runner.run_tool("nonexistent.module:fn", "echo", {})
