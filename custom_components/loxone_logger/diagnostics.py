"""Diagnostics download (Settings → Devices & services → Loxone Logger → ⋮ → Download diagnostics)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import OPT_LISTEN, OPT_SOURCE, VERSION

TO_REDACT = {OPT_LISTEN, OPT_SOURCE}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    hub = entry.runtime_data
    return {
        "version": VERSION,
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        "hub": hub.diagnostics(),
    }
