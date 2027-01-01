"""Repairs: new values to confirm, orphans, renamed values, the open receiver and the problem list."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock

from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.loxone_logger.const import DOMAIN, OPT_LISTEN, OPT_SOURCE
from custom_components.loxone_logger.repairs import (
    FIELD_DISCARD,
    FIELD_KEYS,
    OpenReceiverFlow,
    OrphansFlow,
    PendingFlow,
    RenameFlow,
    async_create_fix_flow,
)

from .conftest import MINISERVER, send


async def _setup(hass: Any, entry: MockConfigEntry, **options: Any) -> Any:
    hass.config_entries.async_update_entry(entry, options={**entry.options, **options})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry.runtime_data


async def _flow(hass: Any, entry: MockConfigEntry, kind: str, **data: Any) -> Any:
    flow = await async_create_fix_flow(hass, f"{kind}_x", {"entry_id": entry.entry_id, "kind": kind, **data})
    flow.hass = hass
    return flow


async def test_fix_flow_kinds(hass: Any, entry: MockConfigEntry) -> None:
    assert isinstance(await async_create_fix_flow(hass, "a", {"kind": "pending"}), PendingFlow)
    assert isinstance(await async_create_fix_flow(hass, "a", {"kind": "orphans"}), OrphansFlow)
    assert isinstance(await async_create_fix_flow(hass, "a", {"kind": "open_receiver"}), OpenReceiverFlow)
    assert isinstance(await async_create_fix_flow(hass, "a", {"kind": "rename"}), RenameFlow)


async def test_flows_abort_when_the_entry_is_gone(hass: Any) -> None:
    for flow_class in (PendingFlow, OrphansFlow, OpenReceiverFlow, RenameFlow):
        flow = flow_class({"entry_id": "nope"})
        flow.hass = hass
        result = await flow.async_step_init()
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "not_loaded"


async def test_pending_values(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hub = await _setup(hass, entry, auto_adopt=False)
    send(hass, entry, "HA;Office;Motion;Mo;1", "HA;Hall;Motion;Mo;0")
    await hass.async_block_till_done()
    assert len(hub.model.pending) == 2
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"pending_{entry.entry_id}") is not None
    flow = await _flow(hass, entry, "pending")
    result = await flow.async_step_init()
    assert result["type"] is FlowResultType.FORM
    keep = next(iter(hub.model.pending))
    result = await flow.async_step_init({FIELD_KEYS: [keep], FIELD_DISCARD: True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert keep in hub.model.entries and not hub.model.pending
    result = await flow.async_step_init()
    assert result["reason"] == "nothing_left"


async def test_orphans(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hub = await _setup(hass, entry)
    send(hass, entry, "HA;Office;Motion;Mo;1", "HA;Bath;Temp;AI;20°C")
    await hass.async_block_till_done()
    for value in hub.model.entries.values():
        value.last_seen = 0
    hub._check_orphans()
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"orphans_{entry.entry_id}") is not None
    flow = await _flow(hass, entry, "orphans")
    result = await flow.async_step_init()
    assert result["type"] is FlowResultType.FORM
    result = await flow.async_step_init({FIELD_KEYS: [k for k in hub.model.entries]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert not hub.model.entries
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"orphans_{entry.entry_id}") is None
    result = await flow.async_step_init()
    assert result["reason"] == "nothing_left"


async def test_orphans_are_deleted_automatically(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hub = await _setup(hass, entry, orphan_auto_delete=True)
    send(hass, entry, "HA;Office;Motion;Mo;1")
    await hass.async_block_till_done()
    for value in hub.model.entries.values():
        value.last_seen = 0
    hub._check_orphans()
    assert hub.model.entries  # data arrives only since now: after a long break every value looks old
    hub._alive_since -= 25 * 3600
    hub._last_data -= 25 * 3600
    hub._check_orphans()
    assert hub.model.entries  # nothing arrives any more: the Miniserver is off, not the value
    send(hass, entry, "HA;Hall;Motion;Mo;1")  # a gap of more than a day: wait again
    hub._check_orphans()
    assert len(hub.model.entries) == 2
    hub._alive_since -= 25 * 3600
    hub._check_orphans()
    assert [e.room for e in hub.model.entries.values()] == ["Hall"]


async def test_rename(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hub = await _setup(hass, entry, rename_suggest=True)
    send(hass, entry, "HA;Office;Motion;Mo;1")
    for _ in range(3):
        send(hass, entry, "HA;Office;Presence;Mo;1")
    await hass.async_block_till_done()
    issues = [i for (d, i) in ir.async_get(hass).issues if d == DOMAIN and i.startswith(f"rename_{entry.entry_id}")]
    assert issues
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issues[0])
    flow = await _flow(hass, entry, "rename", old=issue.data["old"], new=issue.data["new"])
    result = await flow.async_step_init()
    assert result["type"] is FlowResultType.FORM
    result = await flow.async_step_confirm({})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert issue.data["old"] not in entry.runtime_data.model.entries
    flow = await _flow(hass, entry, "rename", old=issue.data["old"], new=issue.data["new"])
    assert (await flow.async_step_confirm())["reason"] == "nothing_left"
    assert hub is not None


async def test_open_receiver(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hub = await _setup(hass, entry, **{OPT_SOURCE: "", OPT_LISTEN: "0.0.0.0"})  # noqa: S104 – the test needs the open setting
    send(hass, entry, "HA;Office;Motion;Mo;1")
    flow = await _flow(hass, entry, "open_receiver")
    result = await flow.async_step_init()
    assert result["type"] is FlowResultType.FORM
    assert result["description_placeholders"]["sender"] == MINISERVER
    result = await flow.async_step_init({OPT_LISTEN: "auto", OPT_SOURCE: ""})
    assert result["errors"] == {OPT_SOURCE: "need_source"}
    result = await flow.async_step_init({OPT_LISTEN: "auto", OPT_SOURCE: "x"})
    assert result["errors"] == {OPT_SOURCE: "bad_source"}
    result = await flow.async_step_init({OPT_LISTEN: "203.0.113.9", OPT_SOURCE: MINISERVER})
    assert result["errors"] == {OPT_LISTEN: "bad_listen"}
    result = await flow.async_step_init({OPT_LISTEN: "auto", OPT_SOURCE: MINISERVER})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[OPT_SOURCE] == MINISERVER
    assert entry.options[OPT_LISTEN] == "auto"
    flow = await _flow(hass, entry, "open_receiver")
    assert (await flow.async_step_init())["reason"] == "nothing_left"
    assert hub is not None


async def test_problem_issue(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> None:
    hub = await _setup(hass, entry, problem_issue=True)
    send(hass, entry, "HA;Off ice;Motion;Mo;1")
    hub._publish_stats()
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"problems_{entry.entry_id}") is not None
    send(hass, entry, "HA;Office;Motion;Mo;1")
    hub._expire_problems()
    hub._publish_stats()
