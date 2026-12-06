"""Setup, reconfigure and options dialogs."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.loxone_logger.config_flow import (
    LoxoneLoggerConfigFlow,
    LoxoneLoggerOptionsFlow,
    _check_source,
    _port_free,
)
from custom_components.loxone_logger.const import (
    CONF_PORT,
    CONF_PREFIX,
    DEFAULTS,
    DOMAIN,
    OPT_LIMIT,
    OPT_LISTEN,
    OPT_SOURCE,
)
from custom_components.loxone_logger.netinfo import async_main_address, async_own_addresses

from .conftest import HA_IP, MINISERVER

USER = {CONF_PORT: 7000, CONF_PREFIX: "HA", OPT_SOURCE: MINISERVER, OPT_LISTEN: "auto"}


async def _start(hass: Any) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return result


async def test_user_creates_entry(hass: Any) -> None:
    result = await _start(hass)
    with patch("custom_components.loxone_logger.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Loxone Logger (UDP 7000)"
    assert result["data"] == {CONF_PORT: 7000, CONF_PREFIX: "HA"}
    assert result["options"][OPT_SOURCE] == MINISERVER
    assert result["options"][OPT_LISTEN] == "auto"
    assert result["result"].unique_id == "udp_7000"


@pytest.mark.parametrize(
    ("changes", "field", "error"),
    [
        ({CONF_PREFIX: "H A"}, CONF_PREFIX, "bad_prefix"),
        ({OPT_SOURCE: "miniserver"}, OPT_SOURCE, "bad_source"),
        ({CONF_PORT: 7777}, CONF_PORT, "reserved_port"),
    ],
)
async def test_user_errors_then_recover(hass: Any, changes: dict[str, Any], field: str, error: str) -> None:
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {**USER, **changes})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {field: error}
    with patch("custom_components.loxone_logger.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_port_in_use(hass: Any, port_free: MagicMock) -> None:
    port_free.return_value = False
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["errors"] == {CONF_PORT: "port_in_use"}
    port_free.assert_called_with(HA_IP, 7000)


async def test_user_no_address(hass: Any) -> None:
    with (
        patch("homeassistant.components.network.async_get_adapters", AsyncMock(return_value=[])),
        patch("homeassistant.components.network.async_get_source_ip", AsyncMock(return_value=None)),
    ):
        result = await _start(hass)
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["errors"] == {OPT_LISTEN: "no_address"}


async def test_network_errors_give_no_addresses(hass: Any) -> None:
    with patch("custom_components.loxone_logger.netinfo.network") as network:
        network.async_get_adapters = AsyncMock(side_effect=RuntimeError)
        network.async_get_source_ip = AsyncMock(side_effect=RuntimeError)
        assert await async_own_addresses(hass) == []
        assert await async_main_address(hass) is None


async def test_listen_value_outside_the_list(hass: Any, entry: MockConfigEntry) -> None:
    """The dropdown allows only listed values; the server checks again (old or changed adapters)."""
    flow = LoxoneLoggerConfigFlow()
    flow.hass = hass
    flow.handler = DOMAIN
    flow.context = {"source": config_entries.SOURCE_USER}
    result = await flow.async_step_user({**USER, CONF_PORT: 7005, OPT_LISTEN: "203.0.113.9"})
    assert result["errors"] == {OPT_LISTEN: "bad_listen"}
    result = await flow._async_check_same_port({**USER, OPT_LISTEN: "203.0.113.9"}, ["auto"])
    assert result[0] == {OPT_LISTEN: "bad_listen"}


async def test_user_already_configured(hass: Any, entry: MockConfigEntry) -> None:
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_german_labels(hass: Any) -> None:
    hass.config.language = "de"
    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM


# ------------------------------------------------------------------ reconfigure


async def test_reconfigure_same_port(hass: Any, entry: MockConfigEntry) -> None:
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"
    with patch("custom_components.loxone_logger.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {**USER, CONF_PREFIX: "LX", OPT_SOURCE: ""})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_PREFIX] == "LX"
    assert entry.options[OPT_SOURCE] == ""
    assert entry.options[OPT_LIMIT] == DEFAULTS[OPT_LIMIT]  # other options stay


async def test_reconfigure_new_port(hass: Any, entry: MockConfigEntry) -> None:
    result = await entry.start_reconfigure_flow(hass)
    with patch("custom_components.loxone_logger.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {**USER, CONF_PORT: 7001})
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_PORT] == 7001
    assert entry.unique_id == "udp_7001"
    assert entry.title == "Loxone Logger (UDP 7001)"


async def test_reconfigure_to_a_port_that_is_set_up(hass: Any, entry: MockConfigEntry) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id="udp_7001", data={CONF_PORT: 7001, CONF_PREFIX: "HA"}).add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {**USER, CONF_PORT: 7001})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("changes", "field", "error"),
    [
        ({CONF_PREFIX: "!"}, CONF_PREFIX, "bad_prefix"),
        ({OPT_SOURCE: "x"}, OPT_SOURCE, "bad_source"),
    ],
)
async def test_reconfigure_errors(hass: Any, entry: MockConfigEntry, changes: dict[str, Any], field: str, error: str) -> None:
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {**USER, **changes})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {field: error}


async def test_reconfigure_no_address(hass: Any, entry: MockConfigEntry) -> None:
    result = await entry.start_reconfigure_flow(hass)
    with (
        patch("homeassistant.components.network.async_get_adapters", AsyncMock(return_value=[])),
        patch("homeassistant.components.network.async_get_source_ip", AsyncMock(return_value=None)),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["errors"] == {OPT_LISTEN: "no_address"}


async def test_reconfigure_new_port_in_use(hass: Any, entry: MockConfigEntry, port_free: MagicMock) -> None:
    port_free.return_value = False
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {**USER, CONF_PORT: 7002})
    assert result["errors"] == {CONF_PORT: "port_in_use"}


# ------------------------------------------------------------------ options

OPTIONS = {
    OPT_SOURCE: MINISERVER,
    OPT_LISTEN: HA_IP,
    "open_receiver_hint": True,
    "auto_adopt": False,
    "learn_lights": True,
    "assign_areas": False,
    "fire_events": True,
    "orphan_days": 10,
    "orphan_auto_delete": True,
    OPT_LIMIT: 50,
    "alarm_armed_sensor": False,
    "impulse_events": False,
    "problem_issue": True,
    "rename_suggest": True,
}


async def test_options(hass: Any, entry: MockConfigEntry) -> None:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(result["flow_id"], OPTIONS)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[OPT_LISTEN] == HA_IP
    assert entry.options[OPT_LIMIT] == 50
    assert entry.options["auto_adopt"] is False


async def test_options_errors(hass: Any, entry: MockConfigEntry) -> None:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {**OPTIONS, OPT_SOURCE: "x"})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {OPT_SOURCE: "bad_source"}


async def test_options_listen_outside_the_list(hass: Any, entry: MockConfigEntry) -> None:
    flow = LoxoneLoggerOptionsFlow()
    flow.hass = hass
    flow.handler = entry.entry_id
    with patch.object(LoxoneLoggerOptionsFlow, "config_entry", entry):
        result = await flow.async_step_init({**OPTIONS, OPT_LISTEN: "203.0.113.9"})
    assert result["errors"] == {OPT_LISTEN: "bad_listen"}


# ------------------------------------------------------------------ helpers


def test_check_source() -> None:
    assert _check_source("") == ""
    assert _check_source(" 192.0.2.10 ") == "192.0.2.10"
    assert _check_source("nope") is None


def test_port_free_closes_the_socket() -> None:
    sock = MagicMock()
    with patch("custom_components.loxone_logger.config_flow.socket.socket", return_value=sock):
        assert _port_free(HA_IP, 7000) is True
        sock.bind.side_effect = OSError
        assert _port_free(HA_IP, 7000) is False
    assert sock.close.call_count == 2
