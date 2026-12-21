"""Built-in example plugins for JARVIS Stage 8."""

from __future__ import annotations

import ast
import operator
from typing import Any, Dict, List

from jarvis.automation.registry import ActionRegistry
from jarvis.plugins.manifest import PluginManifest
from jarvis.plugins.registry import PluginTool

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def _eval_ast(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_eval_ast(node.left), _eval_ast(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_eval_ast(node.operand))
    raise ValueError("Unsupported mathematical expression.")


def calculator_manifest() -> PluginManifest:
    return PluginManifest(
        plugin_id="builtin-calculator",
        name="Calculator",
        version="1.0.0",
        description="Offline safe mathematical calculator.",
        author="JARVIS",
        entry_point="jarvis.plugins.builtin:calculator",
        tools=("calculate",),
        trust_level="builtin",
    )


def calculator_tools() -> List[PluginTool]:
    def _calc(args: Dict[str, Any]) -> str:
        expr = str(args.get("expression", "")).strip()
        if not expr:
            raise ValueError("Missing 'expression' argument.")
        tree = ast.parse(expr, mode="eval")
        return str(_eval_ast(tree.body))

    return [PluginTool(name="calculate", description="Evaluate math expression.", handler=_calc)]


def notes_manifest() -> PluginManifest:
    return PluginManifest(
        plugin_id="builtin-notes",
        name="Local Notes",
        version="1.0.0",
        description="Permission-controlled local notes.",
        author="JARVIS",
        entry_point="jarvis.plugins.builtin:notes",
        required_permissions=("memory.write",),
        tools=("add_note",),
        trust_level="builtin",
    )


def notes_tools() -> List[PluginTool]:
    _notes: List[str] = []

    def _add_note(args: Dict[str, Any]) -> str:
        text = str(args.get("text", "")).strip()
        if not text:
            raise ValueError("Note text cannot be empty.")
        _notes.append(text)
        return f"Note saved (total={len(_notes)})."

    return [
        PluginTool(
            name="add_note",
            description="Save a local note.",
            handler=_add_note,
            required_permission="memory.write",
        )
    ]


def sysinfo_manifest() -> PluginManifest:
    return PluginManifest(
        plugin_id="builtin-sysinfo",
        name="System Info",
        version="1.0.0",
        description="Safe read-only system diagnostics.",
        author="JARVIS",
        entry_point="jarvis.plugins.builtin:sysinfo",
        tools=("plugin_system_info",),
        trust_level="builtin",
    )


def sysinfo_tools() -> List[PluginTool]:
    reg = ActionRegistry()

    def _info(_args: Dict[str, Any]) -> str:
        spec = reg.get("system_info")
        assert spec is not None
        return spec.handler({}, reg.workspace_root)

    return [
        PluginTool(
            name="plugin_system_info",
            description="Read OS and Python runtime info.",
            handler=_info,
        )
    ]
