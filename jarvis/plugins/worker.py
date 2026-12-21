"""Isolated subprocess worker for JARVIS plugins (JSON-RPC over stdin/stdout)."""

from __future__ import annotations

import importlib
import json
import sys
from typing import Any, Callable, Dict

from jarvis.plugins.rpc_protocol import RPCResponse, encode_response


def _load_entrypoint(entry_point: str) -> Callable[[str, Dict[str, Any]], Any]:
    module_name, _, attr_name = entry_point.partition(":")
    if not module_name or not attr_name:
        raise ValueError(f"Invalid entry_point '{entry_point}'.")
    mod = importlib.import_module(module_name)
    fn = getattr(mod, attr_name)
    if not callable(fn):
        raise ValueError(f"Entry point '{entry_point}' is not callable.")
    return fn


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("Missing entry_point argument.", file=sys.stderr)
        return 2

    entry_point = args[0]
    try:
        handler = _load_entrypoint(entry_point)
    except Exception as exc:
        print(f"Worker init failed: {exc}", file=sys.stderr)
        return 3

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        req_id = "unknown"
        try:
            data = json.loads(line)
            req_id = str(data.get("id", "unknown"))
            method = str(data.get("method", ""))
            params = data.get("params") or {}

            if method == "handshake":
                resp = RPCResponse(id=req_id, result={"status": "ready", "entry_point": entry_point})
            elif method == "shutdown":
                resp = RPCResponse(id=req_id, result={"status": "bye"})
                sys.stdout.write(encode_response(resp))
                sys.stdout.flush()
                return 0
            elif method == "execute":
                tool_name = str(params.get("tool", ""))
                tool_args = params.get("args") or {}
                out = handler(tool_name, tool_args)
                resp = RPCResponse(id=req_id, result=out)
            else:
                resp = RPCResponse(
                    id=req_id,
                    error={"code": -32601, "message": f"Unknown method '{method}'."},
                )
        except Exception as exc:
            resp = RPCResponse(
                id=req_id,
                error={"code": -32000, "message": str(exc)},
            )

        sys.stdout.write(encode_response(resp))
        sys.stdout.flush()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
