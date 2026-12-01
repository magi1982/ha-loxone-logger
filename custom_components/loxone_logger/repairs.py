"""Fix flows for the Repairs dashboard: new values, orphans and renamed values."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import data_entry_flow
from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .hub import Hub

FIELD_KEYS = "values"
FIELD_DISCARD = "discard_rest"


def _hub(hass: HomeAssistant, data: dict[str, Any] | None) -> Hub | None:
    entry = hass.config_entries.async_get_entry(str((data or {}).get("entry_id", "")))
    if entry is None or not hasattr(entry, "runtime_data"):
        return None
    hub = entry.runtime_data
    return hub if isinstance(hub, Hub) else None


class _BaseFlow(RepairsFlow):
    def __init__(self, data: dict[str, Any] | None) -> None:
        self.data = data or {}

    def _gone(self) -> data_entry_flow.FlowResult:
        return self.async_abort(reason="not_loaded")


class PendingFlow(_BaseFlow):
    """New values wait for confirmation (option "create new values at once" is off)."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> data_entry_flow.FlowResult:
        hub = _hub(self.hass, self.data)
        if hub is None:
            return self._gone()
        options = {e.key: f"{e.room} / {e.name} ({e.code})" for e in hub.model.pending.values()}
        if not options:
            return self.async_abort(reason="nothing_left")
        if user_input is not None:
            keys = [k for k in user_input.get(FIELD_KEYS, []) if k in options]
            hub.adopt(keys, discard_rest=bool(user_input.get(FIELD_DISCARD, False)))
            # Repairs deletes the issue when this flow ends; show it again if values still wait
            self.hass.loop.call_later(1, hub.refresh_issues)
            return self.async_create_entry(data={})
        schema = vol.Schema(
            {
                vol.Optional(FIELD_KEYS, default=list(options)): cv.multi_select(options),
                vol.Optional(FIELD_DISCARD, default=False): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, description_placeholders={"count": str(len(options))})


class OrphansFlow(_BaseFlow):
    """Values that sent nothing for a long time."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> data_entry_flow.FlowResult:
        hub = _hub(self.hass, self.data)
        if hub is None:
            return self._gone()
        options = {e.key: f"{e.room} / {e.name} ({e.code})" for e in hub.orphans}
        if not options:
            return self.async_abort(reason="nothing_left")
        if user_input is not None:
            keys = [k for k in user_input.get(FIELD_KEYS, []) if k in options]
            hub.remove_keys(keys)
            self.hass.loop.call_later(1, hub.refresh_issues)
            return self.async_create_entry(data={})
        schema = vol.Schema({vol.Optional(FIELD_KEYS, default=[]): cv.multi_select(options)})
        return self.async_show_form(step_id="init", data_schema=schema, description_placeholders={"count": str(len(options))})


class RenameFlow(_BaseFlow):
    """A new value looks like an old value under a new room or name."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> data_entry_flow.FlowResult:
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> data_entry_flow.FlowResult:
        hub = _hub(self.hass, self.data)
        if hub is None:
            return self._gone()
        old, new = str(self.data.get("old", "")), str(self.data.get("new", ""))
        if old not in hub.model.entries or (new not in hub.model.entries and new not in hub.model.pending):
            return self.async_abort(reason="nothing_left")
        if user_input is not None:
            if not await hub.async_apply_rename(old, new):
                return self.async_abort(reason="nothing_left")
            return self.async_create_entry(data={})
        o, n = hub.model.entries[old], hub.model.entries.get(new) or hub.model.pending[new]
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema({}),
            description_placeholders={"old": f"{o.room} / {o.name}", "new": f"{n.room} / {n.name}"},
        )


async def async_create_fix_flow(hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None) -> RepairsFlow:
    kind = (data or {}).get("kind")
    if kind == "pending":
        return PendingFlow(data)
    if kind == "orphans":
        return OrphansFlow(data)
    return RenameFlow(data)
