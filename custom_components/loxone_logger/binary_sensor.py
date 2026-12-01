"""Binary sensors: motion, presence, contacts, digital inputs and outputs."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import LoggerEntity
from .hub import Hub
from .logic import codes
from .logic.model import Entry


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    hub: Hub = entry.runtime_data
    hub.register_platform("binary_sensor", async_add_entities, ValueBinarySensor)


class ValueBinarySensor(LoggerEntity, BinarySensorEntity):
    def __init__(self, hub: Hub, entry: Entry) -> None:
        spec, _hint = codes.lookup(entry.code, entry.unit)
        try:
            self._attr_device_class = BinarySensorDeviceClass(spec.device_class) if spec.device_class else None
        except ValueError:
            self._attr_device_class = None
        super().__init__(hub, entry)

    def _apply(self, entry: Entry) -> None:
        self._attr_is_on = codes.is_on(self._number, self._text)
