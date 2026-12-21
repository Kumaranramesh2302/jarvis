"""Strict JSON-RPC protocol over stdin/stdout for isolated plugin workers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, Optional


class RPCProtocolError(ValueError):
    """Raised when an RPC message is malformed, oversized, or invalid."""


@dataclass(frozen=True)
class RPCRequest:
    id: str
    method: str
    params: Dict[str, Any]
    jsonrpc: str = "2.0"


@dataclass(frozen=True)
class RPCResponse:
    id: str
    result: Any = None
    error: Optional[Dict[str, Any]] = None
    jsonrpc: str = "2.0"


def encode_request(req: RPCRequest, max_bytes: int = 65536) -> str:
    payload = {
        "jsonrpc": req.jsonrpc,
        "id": req.id,
        "method": req.method,
        "params": req.params,
    }
    raw = json.dumps(payload, ensure_ascii=False)
    if len(raw.encode("utf-8")) > max_bytes:
        raise RPCProtocolError(f"RPC request exceeds max size ({max_bytes} bytes).")
    return raw + "\n"


def encode_response(resp: RPCResponse, max_bytes: int = 65536) -> str:
    payload: Dict[str, Any] = {"jsonrpc": resp.jsonrpc, "id": resp.id}
    if resp.error is not None:
        payload["error"] = resp.error
    else:
        payload["result"] = resp.result
    raw = json.dumps(payload, ensure_ascii=False)
    if len(raw.encode("utf-8")) > max_bytes:
        raise RPCProtocolError(f"RPC response exceeds max size ({max_bytes} bytes).")
    return raw + "\n"


def decode_response(raw_line: str, expected_id: str, max_bytes: int = 65536) -> RPCResponse:
    if len(raw_line.encode("utf-8")) > max_bytes:
        raise RPCProtocolError(f"RPC response exceeds max size ({max_bytes} bytes).")
    try:
        data = json.loads(raw_line)
    except json.JSONDecodeError as exc:
        raise RPCProtocolError(f"Malformed JSON-RPC response: {exc}") from exc

    if not isinstance(data, dict) or data.get("jsonrpc") != "2.0":
        raise RPCProtocolError("Invalid JSON-RPC response envelope.")
    if str(data.get("id")) != expected_id:
        raise RPCProtocolError(
            f"Mismatched RPC response id: expected '{expected_id}', got '{data.get('id')}'."
        )
    return RPCResponse(
        id=str(data["id"]),
        result=data.get("result"),
        error=data.get("error"),
    )
