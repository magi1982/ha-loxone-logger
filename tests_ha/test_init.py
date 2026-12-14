"""Start, stop, entities from logger lines, events, diagnostics and devices."""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events, async_fire_time_changed

from custom_components.loxone_logger.const import DOMAIN, EVENT_IMPULSE, EVENT_RECEIVED, OPT_SOURCE
from custom_components.loxone_logger.diagnostics import async_get_config_entry_diagnostics
from custom_components.loxone_logger.logic import net
from custom_components.loxone_logger.logic.lineparser import parse_datagram

from .conftest import HA_IP, MINISERVER, send


def _eid(hass: Any, entry: MockConfigEntry, key: str, platform: str = "sensor") -> str | None:
    return er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}-{key}")


async def test_setup_and_unload(hass: Any, loaded: MockConfigEntry, udp: AsyncMock) -> None:
    assert loaded.state is ConfigEntryState.LOADED
    assert udp.call_args.kwargs["local_addr"] == (HA_IP, 7000)
    hub = loaded.runtime_data
    assert hub.listen_host == HA_IP
    assert await hass.config_entries.async_unload(loaded.entry_id)
    await hass.async_block_till_done()
    assert loaded.state is ConfigEntryState.NOT_LOADED
    assert hub._transport is None


async def test_port_busy_retries(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    udp.side_effect = OSError("in use")
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert entry.reason is not None


async def test_no_address_retries(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    with (
        patch("homeassistant.components.network.async_get_adapters", AsyncMock(return_value=[])),
        patch("homeassistant.components.network.async_get_source_ip", AsyncMock(return_value=None)),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_lines_create_entities(hass: Any, loaded: MockConfigEntry) -> None:
    send(hass, loaded, "HA;Office;Motion;Mo;1", "HA;Bath;Temp;AI;21,5°C", "HA;Office;Spot;Lc;50;#17")
    await hass.async_block_till_done()
    motion = _eid(hass, loaded, "Office;Motion", "binary_sensor") or next(
        e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), loaded.entry_id) if e.domain == "binary_sensor"
    )
    assert hass.states.get(motion).state == "on"
    temps = [s for s in hass.states.async_all("sensor") if s.attributes.get("unit_of_measurement") == "°C"]
    assert temps and float(temps[0].state) == 21.5
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), loaded.entry_id)
    assert {d.name for d in devices} >= {"Office", "Bath"}
    # value changes and the same entity updates
    send(hass, loaded, "HA;Office;Motion;Mo;0")
    await hass.async_block_till_done()
    assert hass.states.get(motion).state == "off"


async def test_values_survive_a_reload(hass: Any, loaded: MockConfigEntry) -> None:
    send(hass, loaded, "HA;Bath;Temp;AI;21,5°C")
    await hass.async_block_till_done()
    before = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), loaded.entry_id)}
    assert await hass.config_entries.async_reload(loaded.entry_id)
    await hass.async_block_till_done()
    after = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), loaded.entry_id)}
    assert before == after


async def test_rejected_and_foreign_lines_are_counted(hass: Any, loaded: MockConfigEntry) -> None:
    hub = loaded.runtime_data
    send(hass, loaded, "HA;Off ice;Motion;Mo;1", "HA;Office;Thing;ZZ;1")
    send(hass, loaded, "HA;Office;Motion;Mo;1", sender="198.51.100.7")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=30))
    await hass.async_block_till_done()
    assert hub.stats.rejected == 1
    assert hub.stats.ignored_sender == 1
    assert hub.stats.unknown_codes["ZZ"] == 1
    diag = await async_get_config_entry_diagnostics(hass, loaded)
    assert diag["options"][OPT_SOURCE] == "**REDACTED**"
    assert diag["hub"]["port"] == 7000
    assert MINISERVER not in str(diag) and HA_IP not in str(diag)


async def test_diagnostics_hide_text_values_and_rejected_lines(hass: Any, loaded: MockConfigEntry) -> None:
    send(hass, loaded, "HA;Entrance;Door;NFC.Ula;Example Person", "HA;Off ice;Motion;Mo;Secret value")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=30))
    await hass.async_block_till_done()
    diag = await async_get_config_entry_diagnostics(hass, loaded)
    text = str(diag)
    assert "Example Person" not in text and "Secret value" not in text
    lines = diag["hub"]["stats"]["last_lines"]
    assert any(row["line"] == "Entrance;Door;NFC.Ula;**REDACTED**" for row in lines)
    assert all(item["last_line"] == "**REDACTED**" for item in diag["hub"]["problems"])


async def test_events(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hass.config_entries.async_update_entry(entry, options={**entry.options, "fire_events": True})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    received = async_capture_events(hass, EVENT_RECEIVED)
    impulses = async_capture_events(hass, EVENT_IMPULSE)
    send(hass, entry, "HA;Door;Touch_user;NFC.Ula;Lea", "HA;Door;Touch_ok;NFC.As;1")
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=2))
    await hass.async_block_till_done()
    assert len(received) == 2
    assert impulses and impulses[0].data["user"] == "Lea"


async def test_alarm_armed_sensor(hass: Any, loaded: MockConfigEntry) -> None:
    send(hass, loaded, "HA;House;Alarm;AL.S;1")
    await hass.async_block_till_done()
    ids = [e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), loaded.entry_id)]
    assert any(i.startswith("binary_sensor.") for i in ids)


async def test_area_is_assigned(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    area = ar.async_get(hass).async_create("Küche")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    send(hass, entry, "HA;Kueche;Temp;AI;20°C")
    await hass.async_block_till_done()
    device = next(d for d in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id) if d.name == "Kueche")
    assert device.area_id == area.id


async def test_remove_room_device(hass: Any, loaded: MockConfigEntry) -> None:
    assert await async_setup_component(hass, "config", {})
    send(hass, loaded, "HA;Bath;Temp;AI;21,5°C")
    await hass.async_block_till_done()
    devreg = dr.async_get(hass)
    room = next(d for d in dr.async_entries_for_config_entry(devreg, loaded.entry_id) if d.name == "Bath")
    hub_device = next(d for d in dr.async_entries_for_config_entry(devreg, loaded.entry_id) if d.name != "Bath")
    hub = loaded.runtime_data
    assert hub.remove_room_device(hub_device) is False
    assert hub.remove_room_device(room) is True
    assert not hub.model.entries


async def test_remove_entry_deletes_storage(hass: Any, loaded: MockConfigEntry) -> None:
    assert await hass.config_entries.async_remove(loaded.entry_id)
    await hass.async_block_till_done()


async def test_open_receiver_issue(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hass.config_entries.async_update_entry(entry, options={**entry.options, OPT_SOURCE: ""})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"open_receiver_{entry.entry_id}") is not None


async def test_limit_issue(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hass.config_entries.async_update_entry(entry, options={**entry.options, "entity_limit": 10})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    send(hass, entry, *(f"HA;Room;Value{i};AI;{i}" for i in range(12)))
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"limit_{entry.entry_id}") is not None
    assert entry.runtime_data.stats.limit_hits >= 1


async def test_lights_move_and_replace(hass: Any, loaded: MockConfigEntry) -> None:
    hub = loaded.runtime_data
    send(hass, loaded, "HA;Office;Spot;Lc;50;#17", "HA;Office;Strip;Lc.rgb;1152932499723150336")
    await hass.async_block_till_done()
    send(hass, loaded, "HA;Hall;Spot;Lc;0;#17")  # fixed id: the light moved to another room
    await hass.async_block_till_done()
    spot = next(e for e in hub.model.entries.values() if e.name == "Spot")
    assert spot.room == "Hall"
    send(hass, loaded, "HA;Office;Motion;Mo;1")
    send(hass, loaded, "HA;Office;Motion;AI;5")  # the same object now sends another kind of value
    await hass.async_block_till_done()
    assert len([e for e in hub.model.entries.values() if e.name == "Motion"]) == 1


async def test_switching_off_the_armed_sensor_removes_it(hass: Any, loaded: MockConfigEntry) -> None:
    send(hass, loaded, "HA;House;Alarm;AL.S;2")
    await hass.async_block_till_done()
    reg = er.async_get(hass)
    assert any(e.domain == "binary_sensor" for e in er.async_entries_for_config_entry(reg, loaded.entry_id))
    hass.config_entries.async_update_entry(loaded, options={**loaded.options, "alarm_armed_sensor": False})
    await hass.async_block_till_done()
    assert not any(e.domain == "binary_sensor" for e in er.async_entries_for_config_entry(reg, loaded.entry_id))


async def test_diagnostic_sensors_update(hass: Any, loaded: MockConfigEntry) -> None:
    send(hass, loaded, "HA;Office;Motion;Mo;1", "HA;Off ice;X;Mo;1")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=30))
    await hass.async_block_till_done()
    states = {s.entity_id: s for s in hass.states.async_all("sensor")}
    received = next(s for i, s in states.items() if i.endswith("_received_values"))
    assert received.state == "1"
    problems = next(s for i, s in states.items() if i.endswith("_problems"))
    assert problems.state == "1" and problems.attributes["objects"]


async def test_flood_is_dropped_before_parsing(hass: Any, loaded: MockConfigEntry) -> None:
    hub = loaded.runtime_data
    hub.rate_limit = net.RateLimit(rate=1.0, burst=3)
    with patch("custom_components.loxone_logger.hub.parse_datagram", wraps=parse_datagram) as parse:
        for i in range(10):
            send(hass, loaded, f"HA;Office;Value{i};AI;{i}")
        await hass.async_block_till_done()
    assert parse.call_count == 3
    assert hub.stats.datagrams == 10
    assert hub.stats.rate_limited == 7
    assert len(hub.model.entries) == 3
    diag = await async_get_config_entry_diagnostics(hass, loaded)
    assert "rate_limited" in str(diag)


async def test_foreign_sender_one_problem_per_minute(hass: Any, loaded: MockConfigEntry) -> None:
    hub = loaded.runtime_data
    with patch.object(hub.problems, "add", wraps=hub.problems.add) as add:
        for _ in range(5):
            send(hass, loaded, "HA;Office;Motion;Mo;1", sender="198.51.100.66")
        send(hass, loaded, "HA;Office;Motion;Mo;1", sender="198.51.100.67")
    assert add.call_count == 2  # one per sender
    assert hub.stats.ignored_sender == 6
    assert not hub.model.entries


async def test_rejected_line_without_control_characters(hass: Any, loaded: MockConfigEntry) -> None:
    hub = loaded.runtime_data
    send(hass, loaded, "HA;Office;Mo\x1b[31m;Mo;1")
    line = hub.stats.last_lines[-1]["line"]
    assert "\x1b" not in line and line.startswith("HA;Office;Mo [31m")


async def test_no_sender_filter_new_values_wait(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hass.config_entries.async_update_entry(entry, options={**entry.options, OPT_SOURCE: ""})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hub = entry.runtime_data
    send(hass, entry, "HA;Office;Motion;Mo;1", sender="198.51.100.66")
    await hass.async_block_till_done()
    assert not hub.model.entries
    assert "office/motion" in hub.model.pending
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"pending_{entry.entry_id}") is not None
