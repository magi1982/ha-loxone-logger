"""Fixtures: a Home Assistant with one network adapter and a fake UDP socket (no real network in tests)."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.loxone_logger.const import CONF_PORT, CONF_PREFIX, DEFAULTS, DOMAIN, OPT_LISTEN, OPT_SOURCE

HA_IP = "192.0.2.20"  # documentation address (RFC 5737)
MINISERVER = "192.0.2.10"
ADAPTERS = [{"name": "eth0", "enabled": True, "ipv4": [{"address": HA_IP, "network_prefix": 24}], "ipv6": []}]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: Any) -> None:
    """Load the integration from custom_components."""


@pytest.fixture(autouse=True)
def network() -> Generator[None]:
    """One adapter with a documentation address; the main address is the same."""
    with (
        patch("homeassistant.components.network.async_get_adapters", AsyncMock(return_value=ADAPTERS)),
        patch("homeassistant.components.network.async_get_source_ip", AsyncMock(return_value=HA_IP)),
    ):
        yield


@pytest.fixture(autouse=True)
def port_free() -> Generator[MagicMock]:
    """The port test of the setup dialog: free unless a test says otherwise."""
    with patch("custom_components.loxone_logger.config_flow._port_free", return_value=True) as mock:
        yield mock


@pytest.fixture
def udp(hass: Any) -> Generator[AsyncMock]:
    """Replace the UDP socket: the hub listens without a real network."""
    transport = MagicMock()
    endpoint = AsyncMock(return_value=(transport, None))
    with patch.object(hass.loop, "create_datagram_endpoint", endpoint):
        yield endpoint


@pytest.fixture
def entry(hass: Any) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Loxone Logger (UDP 7000)",
        unique_id="udp_7000",
        data={CONF_PORT: 7000, CONF_PREFIX: "HA"},
        options={**DEFAULTS, OPT_SOURCE: MINISERVER, OPT_LISTEN: "auto"},
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def loaded(hass: Any, entry: MockConfigEntry, udp: AsyncMock) -> MockConfigEntry:
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def send(hass: Any, entry: MockConfigEntry, *lines: str, sender: str = MINISERVER) -> None:
    """Hand logger lines to the hub as if they came over UDP."""
    entry.runtime_data.handle_datagram("\n".join(lines).encode(), sender)
