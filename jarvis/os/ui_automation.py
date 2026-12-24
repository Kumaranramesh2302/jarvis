"""Stage 17: Lightweight Windows UI Automation Accessibility-Tree Reader.

Uses built-in Windows .NET UIAutomationClient via bounded PowerShell subprocess.
Zero extra Python packages, skips password controls, respects protected/UAC windows.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from typing import List, Optional

from jarvis.os.action_verifier import is_protected_window_title


@dataclass(frozen=True)
class UIControl:
    name: str
    control_type: str
    automation_id: str
    is_enabled: bool
    is_password: bool


_UIA_SCRIPT = r"""
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::FocusedElement
if ($null -eq $root) { Write-Output '[]'; exit 0 }
$cond = [System.Windows.Automation.Condition]::TrueCondition
$items = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
$out = @()
$max = [Math]::Min($items.Count, 40)
for ($i = 0; $i -lt $max; $i++) {
    $c = $items[$i].Current
    $isPw = [bool]$c.IsPassword
    $out += @{
        name = $(if ($isPw) { '[REDACTED_PASSWORD_FIELD]' } else { [string]$c.Name })
        control_type = [string]$c.ControlType.ProgrammaticName
        automation_id = [string]$c.AutomationId
        is_enabled = [bool]$c.IsEnabled
        is_password = $isPw
    }
}
$out | ConvertTo-Json -Compress -Depth 3
"""


def parse_uia_json(raw_json: str) -> List[UIControl]:
    """Parse JSON control array returned by the UIA PowerShell bridge."""
    text = (raw_json or "").strip()
    if not text:
        return []
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data]
    controls: List[UIControl] = []
    for item in data:
        is_pw = bool(item.get("is_password", False))
        controls.append(
            UIControl(
                name="[REDACTED_PASSWORD_FIELD]" if is_pw else str(item.get("name", "")),
                control_type=str(item.get("control_type", "")),
                automation_id=str(item.get("automation_id", "")),
                is_enabled=bool(item.get("is_enabled", False)),
                is_password=is_pw,
            )
        )
    return controls


def find_controls(
    controls: List[UIControl],
    *,
    control_type: str = "",
    name_contains: str = "",
) -> List[UIControl]:
    ct = (control_type or "").strip().lower()
    nm = (name_contains or "").strip().lower()
    out: List[UIControl] = []
    for c in controls:
        if c.is_password:
            continue
        if ct and ct not in c.control_type.lower():
            continue
        if nm and nm not in c.name.lower():
            continue
        out.append(c)
    return out


def inspect_active_ui_controls(
    window_title: str = "",
    timeout_s: float = 4.0,
) -> List[UIControl]:
    """Inspect controls in the active Windows application safely (returns [] if unavailable)."""
    if sys.platform != "win32":
        return []
    if is_protected_window_title(window_title):
        return []
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", _UIA_SCRIPT],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        if proc.returncode != 0:
            return []
        return parse_uia_json(proc.stdout)
    except Exception:
        return []
