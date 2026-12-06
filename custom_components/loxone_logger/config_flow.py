"""Setup (UDP port and prefix) and options."""

from __future__ import annotations

import ipaddress
import socket
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_PORT,
    CONF_PREFIX,
    DEFAULT_PORT,
    DEFAULT_PREFIX,
    DEFAULTS,
    DOMAIN,
    OPT_ALARM_ARMED,
    OPT_ASSIGN_AREAS,
    OPT_AUTO_ADOPT,
    OPT_EVENTS,
    OPT_IMPULSE_EVENTS,
    OPT_LEARN_LIGHTS,
    OPT_LIMIT,
    OPT_LISTEN,
    OPT_OPEN_HINT,
    OPT_ORPHAN_DAYS,
    OPT_ORPHAN_DELETE,
    OPT_PROBLEM_ISSUE,
    OPT_RENAME_SUGGEST,
    OPT_SOURCE,
)
from .logic import net
from .logic.lineparser import PREFIX_RE
from .netinfo import async_listen_field, async_resolve

# Ports that Loxone itself uses on the local network – never offer them.
RESERVED_PORTS = {7070, 7071, 7091, 7095, 7700, 7707, 7777, 7788, 11883, 61263}


def _port_free(host: str, port: int) -> bool:
    """Test if the receiver can use this address and port. Same address as the receiver; closed at once."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.bind((host, port))
    except OSError:
        return False
    finally:
        sock.close()
    return True


def _check_source(value: str) -> str | None:
    """Return the cleaned IP, "" for none, or None when invalid."""
    value = (value or "").strip()
    if not value:
        return ""
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


class LoxoneLoggerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _async_check(self, user_input: dict[str, Any], choices: list[str]) -> tuple[dict[str, str], dict[str, Any]]:
        """Validate port, prefix, sender and receiver address. Returns (errors, clean values)."""
        errors: dict[str, str] = {}
        port = int(user_input[CONF_PORT])
        prefix = str(user_input[CONF_PREFIX]).strip()
        source = _check_source(user_input.get(OPT_SOURCE, ""))
        listen = net.check_listen(user_input.get(OPT_LISTEN, net.LISTEN_AUTO), choices)
        if not PREFIX_RE.match(prefix):
            errors[CONF_PREFIX] = "bad_prefix"
        if source is None:
            errors[OPT_SOURCE] = "bad_source"
        host = await async_resolve(self.hass, listen) if listen else None
        if listen is None:
            errors[OPT_LISTEN] = "bad_listen"
        elif host is None:
            errors[OPT_LISTEN] = "no_address"
        elif port in RESERVED_PORTS:
            errors[CONF_PORT] = "reserved_port"
        elif not await self.hass.async_add_executor_job(_port_free, host, port):
            errors[CONF_PORT] = "port_in_use"
        return errors, {CONF_PORT: port, CONF_PREFIX: prefix, OPT_SOURCE: source, OPT_LISTEN: listen}

    @staticmethod
    def _schema(defaults: dict[str, Any], listen_field: selector.SelectSelector) -> vol.Schema:
        return vol.Schema(
            {
                vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)): vol.All(
                    vol.Coerce(int), vol.Range(min=1024, max=65535)
                ),
                vol.Required(CONF_PREFIX, default=defaults.get(CONF_PREFIX, DEFAULT_PREFIX)): str,
                vol.Optional(OPT_SOURCE, default=defaults.get(OPT_SOURCE) or ""): str,
                vol.Required(OPT_LISTEN, default=defaults.get(OPT_LISTEN, net.LISTEN_AUTO)): listen_field,
            }
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        choices, listen_field = await async_listen_field(self.hass)
        if user_input is not None:
            await self.async_set_unique_id(f"udp_{int(user_input[CONF_PORT])}")
            self._abort_if_unique_id_configured()
            errors, clean = await self._async_check(user_input, choices)
            if not errors:
                return self.async_create_entry(
                    title=f"Loxone Logger (UDP {clean[CONF_PORT]})",
                    data={CONF_PORT: clean[CONF_PORT], CONF_PREFIX: clean[CONF_PREFIX]},
                    options={**DEFAULTS, OPT_SOURCE: clean[OPT_SOURCE], OPT_LISTEN: clean[OPT_LISTEN]},
                )
        return self.async_show_form(step_id="user", data_schema=self._schema(user_input or {}, listen_field), errors=errors)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Change port, prefix, sender and receiver address without removing the integration."""
        entry = self._get_reconfigure_entry()
        current = {**entry.data, **DEFAULTS, **entry.options}
        errors: dict[str, str] = {}
        choices, listen_field = await async_listen_field(self.hass, str(current[OPT_LISTEN]))
        if user_input is not None:
            port = int(user_input[CONF_PORT])
            if port != int(entry.data[CONF_PORT]):
                await self.async_set_unique_id(f"udp_{port}")
                self._abort_if_unique_id_configured()
                errors, clean = await self._async_check(user_input, choices)
            else:
                # the running receiver holds its own port: only check the other fields
                errors, clean = await self._async_check_same_port(user_input, choices)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=f"udp_{clean[CONF_PORT]}",
                    title=f"Loxone Logger (UDP {clean[CONF_PORT]})",
                    data={CONF_PORT: clean[CONF_PORT], CONF_PREFIX: clean[CONF_PREFIX]},
                    options={**entry.options, OPT_SOURCE: clean[OPT_SOURCE], OPT_LISTEN: clean[OPT_LISTEN]},
                )
            current = {**current, **user_input}
        return self.async_show_form(step_id="reconfigure", data_schema=self._schema(current, listen_field), errors=errors)

    async def _async_check_same_port(self, user_input: dict[str, Any], choices: list[str]) -> tuple[dict[str, str], dict[str, Any]]:
        errors: dict[str, str] = {}
        prefix = str(user_input[CONF_PREFIX]).strip()
        source = _check_source(user_input.get(OPT_SOURCE, ""))
        listen = net.check_listen(user_input.get(OPT_LISTEN, net.LISTEN_AUTO), choices)
        if not PREFIX_RE.match(prefix):
            errors[CONF_PREFIX] = "bad_prefix"
        if source is None:
            errors[OPT_SOURCE] = "bad_source"
        if listen is None:
            errors[OPT_LISTEN] = "bad_listen"
        elif await async_resolve(self.hass, listen) is None:
            errors[OPT_LISTEN] = "no_address"
        return errors, {CONF_PORT: int(user_input[CONF_PORT]), CONF_PREFIX: prefix, OPT_SOURCE: source, OPT_LISTEN: listen}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> LoxoneLoggerOptionsFlow:
        return LoxoneLoggerOptionsFlow()


class LoxoneLoggerOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        current = {**DEFAULTS, **self.config_entry.options}
        choices, listen_field = await async_listen_field(self.hass, str(current[OPT_LISTEN]))
        if user_input is not None:
            source = _check_source(user_input.get(OPT_SOURCE, ""))
            listen = net.check_listen(user_input.get(OPT_LISTEN), choices)
            if source is None:
                errors[OPT_SOURCE] = "bad_source"
            if listen is None:
                errors[OPT_LISTEN] = "bad_listen"
            if not errors:
                return self.async_create_entry(
                    data={
                        OPT_SOURCE: source,
                        OPT_LISTEN: listen,
                        OPT_OPEN_HINT: bool(user_input[OPT_OPEN_HINT]),
                        OPT_AUTO_ADOPT: bool(user_input[OPT_AUTO_ADOPT]),
                        OPT_LEARN_LIGHTS: bool(user_input[OPT_LEARN_LIGHTS]),
                        OPT_ASSIGN_AREAS: bool(user_input[OPT_ASSIGN_AREAS]),
                        OPT_EVENTS: bool(user_input[OPT_EVENTS]),
                        OPT_ORPHAN_DAYS: int(user_input[OPT_ORPHAN_DAYS]),
                        OPT_ORPHAN_DELETE: bool(user_input[OPT_ORPHAN_DELETE]),
                        OPT_LIMIT: int(user_input[OPT_LIMIT]),
                        OPT_ALARM_ARMED: bool(user_input[OPT_ALARM_ARMED]),
                        OPT_IMPULSE_EVENTS: bool(user_input[OPT_IMPULSE_EVENTS]),
                        OPT_PROBLEM_ISSUE: bool(user_input[OPT_PROBLEM_ISSUE]),
                        OPT_RENAME_SUGGEST: bool(user_input[OPT_RENAME_SUGGEST]),
                    }
                )
            current = {**current, **user_input}

        def number(lo: int, hi: int, unit: str | None = None) -> selector.NumberSelector:
            # Never pass unit_of_measurement=None: the selector schema rejects it, and Home Assistant answers
            # the options dialog with "400: Bad Request".
            config = selector.NumberSelectorConfig(min=lo, max=hi, step=1, mode=selector.NumberSelectorMode.BOX)
            if unit:
                config["unit_of_measurement"] = unit
            return selector.NumberSelector(config)

        schema = vol.Schema(
            {
                vol.Optional(OPT_SOURCE, default=current[OPT_SOURCE]): str,
                vol.Required(OPT_LISTEN, default=current[OPT_LISTEN]): listen_field,
                vol.Required(OPT_OPEN_HINT, default=current[OPT_OPEN_HINT]): bool,
                vol.Required(OPT_AUTO_ADOPT, default=current[OPT_AUTO_ADOPT]): bool,
                vol.Required(OPT_LEARN_LIGHTS, default=current[OPT_LEARN_LIGHTS]): bool,
                vol.Required(OPT_ASSIGN_AREAS, default=current[OPT_ASSIGN_AREAS]): bool,
                vol.Required(OPT_EVENTS, default=current[OPT_EVENTS]): bool,
                vol.Required(OPT_ORPHAN_DAYS, default=current[OPT_ORPHAN_DAYS]): number(1, 365, "d"),
                vol.Required(OPT_ORPHAN_DELETE, default=current[OPT_ORPHAN_DELETE]): bool,
                vol.Required(OPT_LIMIT, default=current[OPT_LIMIT]): number(10, 5000),
                vol.Required(OPT_ALARM_ARMED, default=current[OPT_ALARM_ARMED]): bool,
                vol.Required(OPT_IMPULSE_EVENTS, default=current[OPT_IMPULSE_EVENTS]): bool,
                vol.Required(OPT_PROBLEM_ISSUE, default=current[OPT_PROBLEM_ISSUE]): bool,
                vol.Required(OPT_RENAME_SUGGEST, default=current[OPT_RENAME_SUGGEST]): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
