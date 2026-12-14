"""Diagnostics download (Settings → Devices & services → Loxone Logger → ⋮ → Download diagnostics)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import OPT_LISTEN, OPT_SOURCE, VERSION

TO_REDACT = {OPT_LISTEN, OPT_SOURCE}
REDACTED = "**REDACTED**"


def _safe_line(status: str, line: str) -> str:
    """Keep room, name and code of a received line. The value can be a person's name (NFC, text codes)."""
    if status != "ok":
        return REDACTED  # rejected lines are raw datagrams: header, values, anything
    parts = line.split(";")
    return ";".join([*parts[:3], REDACTED]) if len(parts) > 3 else REDACTED


def redact_hub(data: dict[str, Any]) -> dict[str, Any]:
    """No raw values and no echoed datagrams in the file: it must be safe to share in an issue."""
    out = dict(data)
    stats = dict(out.get("stats") or {})
    stats["last_lines"] = [
        {**row, "line": _safe_line(str(row.get("status", "")), str(row.get("line", "")))} for row in stats.get("last_lines", [])
    ]
    out["stats"] = stats
    out["problems"] = [{**item, "last_line": REDACTED} for item in out.get("problems", [])]
    return out


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    hub = entry.runtime_data
    return {
        "version": VERSION,
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        "hub": redact_hub(hub.diagnostics()),
    }
