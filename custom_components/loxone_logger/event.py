"""Event entities: one event per pulse (NFC Code Touch: access granted, access denied, doorbell)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import EXTRA_EVENT
from .entity import LoggerEntity
from .hub import Hub
from .logic import codes
from .logic.model import Entry

# Push only: entities never poll or call a device, so no limit is needed.
PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    hub: Hub = entry.runtime_data
    hub.register_platform("event", async_add_entities, None, {EXTRA_EVENT: PulseEvent})


class PulseEvent(LoggerEntity, EventEntity):
    """Extra entity of a pulse value. The state is the time of the last pulse; `user` names who it was (if known)."""

    suffix = EXTRA_EVENT

    def __init__(self, hub: Hub, entry: Entry) -> None:
        spec, _hint = codes.lookup(entry.code)
        self._attr_event_types = [spec.impulse or "pulse"]
        super().__init__(hub, entry)

    @callback
    def fire(self, event_type: str, attributes: dict[str, Any]) -> None:
        if event_type not in self.event_types:
            return
        self._trigger_event(event_type, attributes)
        if self.hass is not None:
            self.async_write_ha_state()

    @callback
    def update_from(self, entry: Entry) -> None:
        """A new value does not change an event entity; only `fire` does. Keep the name up to date."""
        self._entry = entry
        self._attr_translation_placeholders = {"name": entry.name}
