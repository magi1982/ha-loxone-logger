"""Binary sensors: motion, presence, contacts, digital inputs and outputs."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import EXTRA_ARMED
from .entity import LoggerEntity
from .hub import Hub
from .logic import codes
from .logic.model import Entry

# Push only: entities never poll or call a device, so no limit is needed.
PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    hub: Hub = entry.runtime_data
    hub.register_platform("binary_sensor", async_add_entities, ValueBinarySensor, {EXTRA_ARMED: ArmedBinarySensor})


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


class ArmedBinarySensor(LoggerEntity, BinarySensorEntity):
    """Extra entity of an alarm status (AL.S): on when the alarm is armed (value 1 or 2)."""

    suffix = EXTRA_ARMED

    def _apply(self, entry: Entry) -> None:
        self._attr_is_on = None if self._number is None else self._number > 0
