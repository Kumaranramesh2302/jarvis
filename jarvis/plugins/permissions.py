"""Explicit deny-by-default permission model for JARVIS plugins."""

from __future__ import annotations

import logging
from typing import Dict, Set

from jarvis.plugins.plugin_errors import PluginPermissionError

logger = logging.getLogger("jarvis.plugins.permissions")

VALID_PERMISSIONS = frozenset(
    {
        "memory.read",
        "memory.write",
        "workspace.read",
        "workspace.write",
        "network.access",
        "notifications.send",
        "scheduler.create",
        "automation.execute",
        "ui.display",
    }
)


class PluginPermissionStore:
    """Manages explicit permission grants and revocations per plugin."""

    def __init__(self) -> None:
        self._grants: Dict[str, Set[str]] = {}

    def grant(self, plugin_id: str, permission: str) -> None:
        if permission not in VALID_PERMISSIONS:
            raise PluginPermissionError(f"Unknown permission '{permission}'.")
        self._grants.setdefault(plugin_id, set()).add(permission)
        logger.info("Granted permission '%s' to plugin '%s'.", permission, plugin_id)

    def revoke(self, plugin_id: str, permission: str) -> None:
        if plugin_id in self._grants:
            self._grants[plugin_id].discard(permission)
            logger.info("Revoked permission '%s' from plugin '%s'.", permission, plugin_id)

    def has_permission(self, plugin_id: str, permission: str) -> bool:
        return permission in self._grants.get(plugin_id, set())

    def get_permissions(self, plugin_id: str) -> Set[str]:
        return set(self._grants.get(plugin_id, set()))

    def require_permission(self, plugin_id: str, permission: str) -> None:
        if not self.has_permission(plugin_id, permission):
            raise PluginPermissionError(
                f"Plugin '{plugin_id}' lacks required permission '{permission}'."
            )
