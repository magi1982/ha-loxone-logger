"""Diagnostics download (Settings → Devices & services → Loxone Logger → ⋮ → Download diagnostics)."""

from __future__ import annotations

from collections import Counter
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import OPT_LISTEN, OPT_SOURCE, VERSION
from .logic import codes

TO_REDACT = {OPT_LISTEN, OPT_SOURCE}
REDACTED = "**REDACTED**"


def mask(text: str) -> str:
    """ "Lea's room" → "Xxx'x xxxx": the kind of characters stays (that is what makes a line valid), the name goes."""
    return "".join("0" if c.isdigit() else ("X" if c.isupper() else "x") if c.isalpha() else c for c in text)


def _safe_code(code: str) -> str:
    """A known code stays. Anything else can be a name or a value that slipped into this field."""
    return code if codes.lookup(code)[0].known else mask(code)


def _safe_line(status: str, line: str) -> str:
    """Keep the shape of room and name, and the code, of a received line. The value can be a person's name (NFC, text codes)."""
    if status != "ok":
        return REDACTED  # rejected lines are raw datagrams: header, values, anything
    parts = line.split(";")
    return ";".join([mask(parts[0]), mask(parts[1]), _safe_code(parts[2]), REDACTED]) if len(parts) > 3 else REDACTED


def redact_hub(data: dict[str, Any]) -> dict[str, Any]:
    """No names of rooms or objects, no addresses, no raw values and no echoed datagrams in the file: safe to share."""
    out = dict(data)
    stats = dict(out.get("stats") or {})
    stats["last_lines"] = [
        {**row, "line": _safe_line(str(row.get("status", "")), str(row.get("line", "")))} for row in stats.get("last_lines", [])
    ]
    unknown: Counter[str] = Counter()
    for code, count in (stats.get("unknown_codes") or {}).items():
        unknown[mask(str(code))] += count
    stats["unknown_codes"] = dict(unknown)
    out["stats"] = stats
    out["problems"] = [
        {
            **item,
            **{key: mask(str(item.get(key) or "")) for key in ("object", "room", "name")},
            "code": _safe_code(str(item.get("code") or "")),
            "solution": REDACTED,  # holds the room, the name or the address of a sender
            "last_line": REDACTED,
        }
        for item in out.get("problems", [])
    ]
    return out


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    hub = entry.runtime_data
    return {
        "version": VERSION,
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        "hub": redact_hub(hub.diagnostics()),
    }
