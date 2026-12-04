"""Network data of Home Assistant for the receiver address (setup, options and Repairs)."""

from __future__ import annotations

import logging

from homeassistant.components import network
from homeassistant.core import HomeAssistant
from homeassistant.helpers import selector

from .logic import net

LOG = logging.getLogger(__package__)

_LABELS = {
    "en": {
        net.LISTEN_AUTO: "Automatic: main address of Home Assistant ({ip})",
        net.ANY_IPV4: "All interfaces (not recommended)",
        "unknown": "not found",
    },
    "de": {
        net.LISTEN_AUTO: "Automatisch: Hauptadresse von Home Assistant ({ip})",
        net.ANY_IPV4: "Alle Netzwerkkarten (nicht empfohlen)",
        "unknown": "nicht gefunden",
    },
}


async def async_own_addresses(hass: HomeAssistant) -> list[str]:
    """IPv4 addresses of the enabled network adapters (Settings → System → Network)."""
    try:
        adapters = await network.async_get_adapters(hass)
    except Exception:  # noqa: BLE001 – without the list, "automatic" and "all interfaces" stay
        LOG.debug("Could not read the network adapters", exc_info=True)
        return []
    return net.adapter_addresses(adapters)


async def async_main_address(hass: HomeAssistant) -> str | None:
    """The address that Home Assistant uses to reach the local network."""
    try:
        return await network.async_get_source_ip(hass)
    except Exception:  # noqa: BLE001 – "automatic" then takes the first own address
        LOG.debug("Could not find the main address", exc_info=True)
        return None


async def async_resolve(hass: HomeAssistant, value: str) -> str | None:
    """The address to bind for the option value (None: "automatic" found no address)."""
    if value and value != net.LISTEN_AUTO:
        return value
    return net.resolve_listen(value, await async_main_address(hass), await async_own_addresses(hass))


async def async_listen_field(hass: HomeAssistant, current: str = "") -> tuple[list[str], selector.SelectSelector]:
    """The allowed values and the dropdown for the option "listen address"."""
    addresses = await async_own_addresses(hass)
    main = net.resolve_listen(net.LISTEN_AUTO, await async_main_address(hass), addresses)
    choices = net.listen_choices(addresses, current)
    language = "de" if str(hass.config.language or "").startswith("de") else "en"
    labels = _LABELS[language]
    options = []
    for value in choices:
        if value == net.LISTEN_AUTO:
            label = labels[value].format(ip=main or labels["unknown"])
        else:
            label = labels.get(value, value)
        options.append(selector.SelectOptionDict(value=value, label=label))
    field = selector.SelectSelector(selector.SelectSelectorConfig(options=options, mode=selector.SelectSelectorMode.DROPDOWN))
    return choices, field
