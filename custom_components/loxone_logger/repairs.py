"""Fix flows for the Repairs dashboard: new values, orphans, renamed values and the open receiver."""

from __future__ import annotations

import ipaddress
from typing import Any

import voluptuous as vol
from homeassistant import data_entry_flow
from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import OPT_LISTEN, OPT_SOURCE
from .hub import Hub
from .logic import net
from .logic.problems import md
from .netinfo import async_listen_field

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
        data: dict[str, Any] = dict(self.data or {})
        old, new = str(data.get("old", "")), str(data.get("new", ""))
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
            description_placeholders={"old": md(f"{o.room} / {o.name}"), "new": md(f"{n.room} / {n.name}")},
        )


class OpenReceiverFlow(_BaseFlow):
    """The receiver accepts every sender or listens on all interfaces: limit it."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> data_entry_flow.FlowResult:
        hub = _hub(self.hass, self.data)
        if hub is None:
            return self._gone()
        current_listen = str(hub.opts[OPT_LISTEN])
        current_source = str(hub.opts[OPT_SOURCE] or "")
        if not hub.open_reasons:
            return self.async_abort(reason="nothing_left")
        choices, listen_field = await async_listen_field(self.hass, current_listen)
        errors: dict[str, str] = {}
        if user_input is not None:
            listen = net.check_listen(user_input.get(OPT_LISTEN), choices)
            source = str(user_input.get(OPT_SOURCE, "") or "").strip()
            if listen is None:
                errors[OPT_LISTEN] = "bad_listen"
            if not source:
                errors[OPT_SOURCE] = "need_source"
            else:
                try:
                    source = str(ipaddress.ip_address(source))
                except ValueError:
                    errors[OPT_SOURCE] = "bad_source"
            if not errors and listen is not None:
                hub.limit_receiver(listen, source)  # reloads; the issue comes back only if still needed
                return self.async_create_entry(data={})
        # suggest: automatic address instead of all interfaces, and the sender that sent the most datagrams
        listen_default = net.LISTEN_AUTO if current_listen == net.ANY_IPV4 else current_listen
        source_default = current_source or hub.senders.suggestion()
        if user_input is not None:
            listen_default = str(user_input.get(OPT_LISTEN, listen_default))
            source_default = str(user_input.get(OPT_SOURCE, source_default))
        schema = vol.Schema(
            {
                vol.Required(OPT_LISTEN, default=listen_default): listen_field,
                vol.Optional(OPT_SOURCE, default=source_default): str,
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
            description_placeholders={"sender": hub.senders.suggestion() or "–", "port": str(hub.port)},
        )


async def async_create_fix_flow(hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None) -> RepairsFlow:
    kind = (data or {}).get("kind")
    if kind == "pending":
        return PendingFlow(data)
    if kind == "orphans":
        return OrphansFlow(data)
    if kind == "open_receiver":
        return OpenReceiverFlow(data)
    return RenameFlow(data)
