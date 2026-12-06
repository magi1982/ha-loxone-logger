"""Sensors: analog values, lights (read only in phase 1) and the diagnostic sensors of the hub."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import SIGNAL_STATS
from .entity import LoggerEntity
from .hub import Hub
from .logic import codes, lights
from .logic.model import Entry

# Push only: entities never poll or call a device, so no limit is needed.
PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    hub: Hub = entry.runtime_data
    async_add_entities([DiagnosticSensor(hub, desc) for desc in DIAGNOSTICS])
    hub.register_platform("sensor", async_add_entities, _make)


def _make(hub: Hub, entry: Entry) -> LoggerEntity:
    return LightValueSensor(hub, entry) if entry.platform == codes.LIGHT else ValueSensor(hub, entry)


EMPTY_TEXT = "–"  # shown when a text value is empty (for example the alarm cause after the reset)


class ValueSensor(LoggerEntity, SensorEntity):
    """An analog value, a text value or a status with fixed states (enum)."""

    def __init__(self, hub: Hub, entry: Entry) -> None:
        spec, _hint = codes.lookup(entry.code, entry.unit)
        self._spec = spec
        try:
            self._attr_device_class = SensorDeviceClass(spec.device_class) if spec.device_class else None
        except ValueError:
            self._attr_device_class = None
        if spec.states is not None:
            self._attr_options = list(spec.states)
            self._attr_translation_key = spec.translation_key  # translates the states; the name stays the Loxone name
        self._attr_native_unit_of_measurement = None if (spec.text or spec.states) else (spec.unit or entry.unit)
        state_class = spec.state_class
        if state_class is None and not spec.known and entry.unit:
            state_class = "measurement"  # unknown code with a unit: a measured number
        try:
            self._attr_state_class = SensorStateClass(state_class) if state_class else None
        except ValueError:
            self._attr_state_class = None
        super().__init__(hub, entry)

    def _apply(self, entry: Entry) -> None:
        spec = self._spec
        if spec.states is not None:
            self._attr_native_value = codes.state_of(spec, self._number)  # unknown number → unknown state
        elif spec.text:
            self._attr_native_value = self._text or EMPTY_TEXT
        elif self._number is not None:
            self._attr_native_value = codes.shown_number(spec, self._number)
        elif self._attr_native_unit_of_measurement or self._attr_device_class or self._attr_state_class:
            self._attr_native_value = None  # text where a number is expected
        else:
            self._attr_native_value = self._text


class LightValueSensor(LoggerEntity, SensorEntity):
    """A light circuit: state = brightness in %, colour and Kelvin as attributes."""

    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def _apply(self, entry: Entry) -> None:
        self._light: lights.LightState | None = None
        if self._number is None:
            self._attr_native_value = None
            self._attr_icon = "mdi:lightbulb-question-outline"
            return
        self._light = lights.decode(entry.light_kind, self._number)
        self._attr_native_value = self._light.brightness
        self._attr_icon = "mdi:lightbulb-on" if self._light.is_on else "mdi:lightbulb-outline"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = super().extra_state_attributes
        attrs["light_kind"] = self._entry.light_kind
        attrs["light_kind_fixed"] = self._entry.light_fixed
        light = getattr(self, "_light", None)
        if light is not None:
            attrs["is_on"] = light.is_on
            if light.rgb is not None:
                attrs["rgb_color"] = list(lights.rgb_255(light.rgb))
                attrs["rgb_percent"] = list(light.rgb)
            if light.kelvin is not None:
                attrs["color_temp_kelvin"] = light.kelvin
        return attrs


# ---------- diagnostic sensors of the hub device


@dataclass(frozen=True)
class DiagDesc:
    key: str
    value: Callable[[Hub], Any]
    attrs: Callable[[Hub], dict[str, Any]] | None = None
    state_class: SensorStateClass | None = None
    enabled: bool = True  # less used diagnostics start switched off (switch them on under the device)


def _names(entries: list[Entry]) -> dict[str, Any]:
    return {"values": [f"{e.room} / {e.name}" for e in entries[:50]]}


DIAGNOSTICS: tuple[DiagDesc, ...] = (
    DiagDesc("received", lambda h: h.stats.received, state_class=SensorStateClass.TOTAL_INCREASING),
    DiagDesc(
        "rejected",
        lambda h: h.stats.rejected,
        lambda h: {"reasons": dict(h.stats.reject_reasons)},
        SensorStateClass.TOTAL_INCREASING,
    ),
    DiagDesc(
        "ignored_sender",
        lambda h: h.stats.ignored_sender,
        lambda h: {"last_sender": h.stats.last_ignored_sender},
        SensorStateClass.TOTAL_INCREASING,
        enabled=False,
    ),
    DiagDesc("last_value", lambda h: (h.stats.last_value or "")[:255] or None, enabled=False),
    DiagDesc("values", lambda h: len(h.model.entries)),
    DiagDesc("pending", lambda h: len(h.model.pending), lambda h: _names(list(h.model.pending.values()))),
    DiagDesc("orphans", lambda h: len(h.orphans), lambda h: _names(h.orphans)),
    DiagDesc(
        "unknown_codes",
        lambda h: len(h.stats.unknown_codes),
        lambda h: {"codes": dict(h.stats.unknown_codes.most_common(20))},
        enabled=False,
    ),
    DiagDesc("problems", lambda h: len(h.problems), lambda h: {"objects": _problem_rows(h)}),
)


def _problem_rows(hub: Hub) -> list[dict[str, Any]]:
    rows = hub.problems.as_list(hub.language)
    for row in rows:
        row["last_seen"] = datetime.fromtimestamp(row["last_seen"], UTC).isoformat(timespec="seconds")
    return rows


class DiagnosticSensor(SensorEntity):
    _unrecorded_attributes = frozenset({"objects"})  # the problem list can be long: do not write it to the database
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, hub: Hub, desc: DiagDesc) -> None:
        self.hub = hub
        self.desc = desc
        self._attr_translation_key = desc.key
        self._attr_unique_id = f"{hub.entry_id}-diag-{desc.key}"
        self._attr_state_class = desc.state_class
        self._attr_entity_registry_enabled_default = desc.enabled
        self._attr_device_info = DeviceInfo(identifiers={hub.hub_identifier})

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_STATS.format(self.hub.entry_id), self._refresh))

    @callback
    def _refresh(self) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> Any:
        return self.desc.value(self.hub)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self.desc.attrs(self.hub) if self.desc.attrs else None
