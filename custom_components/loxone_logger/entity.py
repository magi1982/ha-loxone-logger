"""Base class of the value entities."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .logic.lineparser import value_of
from .logic.model import Entry

if TYPE_CHECKING:
    from .hub import Hub


class LoggerEntity(Entity):
    """One Loxone value. The state comes from the model entry (one source of truth, kept over restarts)."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _unrecorded_attributes = frozenset({"last_received", "raw_value"})  # change with every line; the state is in the history

    # Extra entities of one value (for example "armed" next to an alarm status) set a suffix. They get the
    # unique id `<key>|<suffix>` and a translated name with the placeholder {name}.
    suffix: str | None = None

    def __init__(self, hub: Hub, entry: Entry) -> None:
        self.hub = hub
        self.key = entry.key
        self.room_key = entry.room.casefold()
        if self.suffix:
            self._attr_unique_id = hub.unique(f"{entry.key}|{self.suffix}")
            self._attr_translation_key = self.suffix
            self._attr_translation_placeholders = {"name": entry.name}
        else:
            self._attr_unique_id = hub.unique(entry.key)
            self._attr_name = entry.name
        self._attr_device_info = DeviceInfo(identifiers={hub.room_identifier(entry.room)})
        self._entry = entry
        self._number: int | float | None = None
        self._text: str | None = None
        self._read(entry)

    def _read(self, entry: Entry) -> None:
        self._entry = entry
        if entry.last_raw is None:
            self._number, self._text = None, None
        else:
            self._number, self._text, _unit = value_of(entry.code, entry.last_raw)
        self._apply(entry)

    def _apply(self, entry: Entry) -> None:
        """Set the state attributes of the subclass."""

    @callback
    def update_from(self, entry: Entry) -> None:
        if self.suffix:
            self._attr_translation_placeholders = {"name": entry.name}
        else:
            self._attr_name = entry.name
        self._read(entry)
        if self.hass is not None:
            self.async_write_ha_state()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        entry = self._entry
        return {
            "loxone_room": entry.room,
            "loxone_name": entry.name,
            "loxone_code": entry.code,
            "raw_value": entry.last_raw,
            "last_received": datetime.fromtimestamp(entry.last_seen, UTC).isoformat(timespec="seconds"),
        }
