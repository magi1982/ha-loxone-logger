"""Loxone Logger: Loxone values in Home Assistant through the Loxone UDP logger (read only)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store

from .const import DOMAIN, PLATFORMS, STORAGE_VERSION
from .hub import Hub

type LoxoneLoggerConfigEntry = ConfigEntry[Hub]


async def async_setup_entry(hass: HomeAssistant, entry: LoxoneLoggerConfigEntry) -> bool:
    hub = Hub(hass, entry)
    await hub.async_load()
    await hub.async_start_listener()  # raises ConfigEntryNotReady when the port is taken
    entry.runtime_data = hub
    hub.ensure_hub_device()
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        await hub.async_stop()
        raise
    hub.start_timers()
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: LoxoneLoggerConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: LoxoneLoggerConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        await entry.runtime_data.async_stop()
    return ok


async def async_remove_config_entry_device(hass: HomeAssistant, entry: LoxoneLoggerConfigEntry, device: dr.DeviceEntry) -> bool:
    """Allow deleting a room device in the UI; its values are forgotten."""
    return entry.runtime_data.remove_room_device(device)


async def async_remove_entry(hass: HomeAssistant, entry: LoxoneLoggerConfigEntry) -> None:
    """Delete the stored values when the integration is removed."""
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
    for domain, issue_id in list(ir.async_get(hass).issues):  # the messages hold names of rooms and objects
        if domain == DOMAIN and entry.entry_id in issue_id:
            ir.async_delete_issue(hass, DOMAIN, issue_id)
