"""Manifest schema and validation for JARVIS plugins."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from jarvis.plugins.plugin_errors import ManifestValidationError

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,48}$")
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass(frozen=True)
class PluginManifest:
    """Validated plugin manifest."""

    plugin_id: str
    name: str
    version: str
    description: str
    author: str
    entry_point: str
    min_jarvis_version: str = "0.1.0"
    required_permissions: tuple[str, ...] = field(default_factory=tuple)
    optional_permissions: tuple[str, ...] = field(default_factory=tuple)
    tools: tuple[str, ...] = field(default_factory=tuple)
    dependencies: tuple[str, ...] = field(default_factory=tuple)
    trust_level: str = "user_approved"  # "builtin" | "user_approved" | "untrusted"


def validate_manifest(data: Dict[str, Any]) -> PluginManifest:
    """Validate raw manifest dictionary and return PluginManifest."""
    required_fields = (
        "plugin_id",
        "name",
        "version",
        "description",
        "author",
        "entry_point",
    )
    for f_name in required_fields:
        if not data.get(f_name) or not isinstance(data[f_name], str):
            raise ManifestValidationError(f"Missing or invalid required field: '{f_name}'.")

    pid = data["plugin_id"].strip()
    if not _ID_RE.match(pid):
        raise ManifestValidationError(f"Invalid plugin_id '{pid}'.")

    ver = data["version"].strip()
    if not _SEMVER_RE.match(ver):
        raise ManifestValidationError(f"Invalid semantic version '{ver}'.")

    min_ver = str(data.get("min_jarvis_version", "0.1.0")).strip()
    if not _SEMVER_RE.match(min_ver):
        raise ManifestValidationError(f"Invalid min_jarvis_version '{min_ver}'.")

    trust = str(data.get("trust_level", "user_approved")).strip()
    if trust not in ("builtin", "user_approved", "untrusted"):
        raise ManifestValidationError(f"Invalid trust_level '{trust}'.")

    return PluginManifest(
        plugin_id=pid,
        name=data["name"].strip(),
        version=ver,
        description=data["description"].strip(),
        author=data["author"].strip(),
        entry_point=data["entry_point"].strip(),
        min_jarvis_version=min_ver,
        required_permissions=tuple(data.get("required_permissions", [])),
        optional_permissions=tuple(data.get("optional_permissions", [])),
        tools=tuple(data.get("tools", [])),
        dependencies=tuple(data.get("dependencies", [])),
        trust_level=trust,
    )


def load_manifest(path: Path) -> PluginManifest:
    """Load and validate a JSON plugin manifest."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestValidationError(f"Cannot read manifest '{path}': {exc}") from exc
    if not isinstance(raw, dict):
        raise ManifestValidationError("Manifest root must be a JSON object.")
    return validate_manifest(raw)
