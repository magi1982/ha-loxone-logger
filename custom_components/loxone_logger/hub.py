"""The hub: UDP listener, known values, entities, storage, events and Repairs issues."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from collections import Counter, deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store

from .const import (
    CONF_PORT,
    CONF_PREFIX,
    DEFAULTS,
    DOMAIN,
    EVENT_RECEIVED,
    LAST_LINES,
    OPT_ASSIGN_AREAS,
    OPT_AUTO_ADOPT,
    OPT_EVENTS,
    OPT_LEARN_LIGHTS,
    OPT_LIMIT,
    OPT_ORPHAN_DAYS,
    OPT_ORPHAN_DELETE,
    OPT_SOURCE,
    ORPHAN_CHECK_INTERVAL,
    SAVE_DELAY,
    SIGNAL_STATS,
    STATS_INTERVAL,
    STORAGE_VERSION,
)
from .logic import codes
from .logic.lineparser import Record, Rejected, parse_datagram
from .logic.model import Entry, Model

LOG = logging.getLogger(__package__)

# model platform → Home Assistant platform (phase 1: lights are read-only sensors)
HA_PLATFORM = {codes.SENSOR: "sensor", codes.LIGHT: "sensor", codes.BINARY: "binary_sensor"}

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", " ": "", "_": "", "-": ""})


def _norm(name: str) -> str:
    return name.casefold().translate(_UMLAUTS)


def _short(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


@dataclass
class Stats:
    datagrams: int = 0
    received: int = 0
    rejected: int = 0
    ignored_sender: int = 0
    limit_hits: int = 0
    last_ignored_sender: str | None = None
    unknown_codes: Counter = field(default_factory=Counter)
    reject_reasons: Counter = field(default_factory=Counter)
    last_lines: deque = field(default_factory=lambda: deque(maxlen=LAST_LINES))
    last_value: str | None = None

    def add_line(self, status: str, line: str) -> None:
        self.last_lines.append({"time": datetime.now(UTC).isoformat(timespec="seconds"), "status": status, "line": line})

    def as_dict(self) -> dict[str, Any]:
        return {
            "datagrams": self.datagrams,
            "received": self.received,
            "rejected": self.rejected,
            "reject_reasons": dict(self.reject_reasons),
            "ignored_sender": self.ignored_sender,
            "limit_hits": self.limit_hits,
            "unknown_codes": dict(self.unknown_codes.most_common(20)),
            "last_lines": list(self.last_lines),
        }


class _Protocol(asyncio.DatagramProtocol):
    def __init__(self, hub: Hub) -> None:
        self.hub = hub

    def datagram_received(self, data: bytes, addr: tuple[str | Any, int]) -> None:
        self.hub.handle_datagram(data, str(addr[0]))

    def error_received(self, exc: Exception) -> None:
        LOG.debug("UDP error: %s", exc)


class Hub:
    """State of one config entry (one UDP port)."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.port = int(entry.data[CONF_PORT])
        self.prefix = str(entry.data[CONF_PREFIX])
        self.opts: dict[str, Any] = {**DEFAULTS, **entry.options}
        self.store: Store[dict] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self.model = Model(limit=int(self.opts[OPT_LIMIT]))
        self.stats = Stats()
        self.entities: dict[str, Any] = {}
        self.orphans: list[Entry] = []
        self._adders: dict[str, Callable[[list[Any]], None]] = {}
        self._factories: dict[str, Callable[[Hub, Entry], Any]] = {}
        self._transport: asyncio.DatagramTransport | None = None
        self._stats_dirty = True

    # ---------- identities

    @property
    def entry_id(self) -> str:
        return self.entry.entry_id

    def unique(self, key: str) -> str:
        return f"{self.entry_id}-{key}"

    def room_identifier(self, room: str) -> tuple[str, str]:
        return (DOMAIN, f"{self.entry_id}-room-{room.casefold()}")

    @property
    def hub_identifier(self) -> tuple[str, str]:
        return (DOMAIN, self.entry_id)

    # ---------- life cycle

    async def async_load(self) -> None:
        self.model = Model.from_dict(await self.store.async_load(), limit=int(self.opts[OPT_LIMIT]))

    async def async_start_listener(self) -> None:
        loop = asyncio.get_running_loop()
        try:
            # Loxone sends to the HA host address, so we must listen on all interfaces. Read-only, validated input.
            self._transport, _ = await loop.create_datagram_endpoint(
                lambda: _Protocol(self),
                local_addr=("0.0.0.0", self.port),  # noqa: S104  # nosec B104
            )
        except OSError as err:
            raise ConfigEntryNotReady(f"UDP port {self.port} is not free: {err}") from err
        LOG.debug("Listening on UDP port %s", self.port)

    @callback
    def start_timers(self) -> None:
        self.entry.async_on_unload(async_track_time_interval(self.hass, self._publish_stats, timedelta(seconds=STATS_INTERVAL)))
        self.entry.async_on_unload(async_track_time_interval(self.hass, self._check_orphans, timedelta(seconds=ORPHAN_CHECK_INTERVAL)))
        self._check_orphans()
        self._update_pending_issue()

    async def async_stop(self) -> None:
        if self._transport is not None:
            self._transport.close()
            self._transport = None
        await self.store.async_save(self._data())

    def _data(self) -> dict:
        return self.model.to_dict()

    @callback
    def _save_later(self) -> None:
        self.store.async_delay_save(self._data, SAVE_DELAY)

    # ---------- devices

    @callback
    def ensure_hub_device(self) -> None:
        dr.async_get(self.hass).async_get_or_create(
            config_entry_id=self.entry_id,
            identifiers={self.hub_identifier},
            name=self.entry.title,
            manufacturer="Loxone",
            model="UDP logger receiver",
            entry_type=dr.DeviceEntryType.SERVICE,
        )

    @callback
    def room_device(self, room: str) -> dr.DeviceEntry:
        reg = dr.async_get(self.hass)
        ident = self.room_identifier(room)
        existing = reg.async_get_device(identifiers={ident})
        if existing is not None:
            return existing
        device = reg.async_get_or_create(
            config_entry_id=self.entry_id,
            identifiers={ident},
            name=room,
            manufacturer="Loxone",
            model="Logger values",
            via_device=self.hub_identifier,
        )
        if self.opts[OPT_ASSIGN_AREAS] and device.area_id is None and (area := self._find_area(room)) is not None:
            device = reg.async_update_device(device.id, area_id=area.area_id) or device
        return device

    @callback
    def _find_area(self, room: str) -> ar.AreaEntry | None:
        want = _norm(room)
        for area in ar.async_get(self.hass).async_list_areas():
            if _norm(area.name) == want:
                return area
        return None

    @callback
    def _cleanup_devices(self) -> None:
        devreg, entreg = dr.async_get(self.hass), er.async_get(self.hass)
        for device in dr.async_entries_for_config_entry(devreg, self.entry_id):
            if self.hub_identifier in device.identifiers:
                continue
            if not er.async_entries_for_device(entreg, device.id, include_disabled_entities=True):
                devreg.async_remove_device(device.id)

    # ---------- entities

    @callback
    def register_platform(self, platform: str, add: Callable[[list[Any]], None], factory: Callable[[Hub, Entry], Any]) -> None:
        """Called by a platform during setup: create the entities that are already known."""
        self._adders[platform] = add
        self._factories[platform] = factory
        for entry in list(self.model.entries.values()):
            if HA_PLATFORM.get(entry.platform) == platform:
                self._create(entry)

    @callback
    def _create(self, entry: Entry) -> None:
        platform = HA_PLATFORM.get(entry.platform, "sensor")
        add = self._adders.get(platform)
        if add is None or entry.key in self.entities:
            return  # the platform creates it when it registers
        self.room_device(entry.room)
        entity = self._factories[platform](self, entry)
        self.entities[entry.key] = entity
        add([entity])

    @callback
    def _entity_ids(self, key: str) -> list[str]:
        reg = er.async_get(self.hass)
        ids = [reg.async_get_entity_id(platform, DOMAIN, self.unique(key)) for platform in ("sensor", "binary_sensor")]
        return [eid for eid in ids if eid]

    @callback
    def _remove_entity(self, key: str) -> None:
        self.entities.pop(key, None)
        reg = er.async_get(self.hass)
        for eid in self._entity_ids(key):
            reg.async_remove(eid)

    @callback
    def _move_room(self, entry: Entry) -> None:
        """A value with a fixed id changed its room: move the entity to the new room device."""
        entity = self.entities.get(entry.key)
        if entity is None or entity.room_key == entry.room.casefold():
            return
        device = self.room_device(entry.room)
        reg = er.async_get(self.hass)
        for eid in self._entity_ids(entry.key):
            reg.async_update_entity(eid, device_id=device.id)
        entity.room_key = entry.room.casefold()
        self._cleanup_devices()

    # ---------- incoming data

    @callback
    def handle_datagram(self, data: bytes, sender: str) -> None:
        self.stats.datagrams += 1
        self._stats_dirty = True
        allowed = str(self.opts[OPT_SOURCE] or "")
        if allowed and sender != allowed:
            self.stats.ignored_sender += 1
            self.stats.last_ignored_sender = sender
            return
        for result in parse_datagram(data, self.prefix):
            if isinstance(result, Rejected):
                self.stats.rejected += 1
                self.stats.reject_reasons[result.reason] += 1
                self.stats.add_line(result.reason, result.line)
                LOG.debug("Rejected (%s): %s", result.reason, result.line)
                continue
            try:
                self._handle_record(result)
            except Exception:  # noqa: BLE001 – one bad value must never stop the listener
                LOG.exception("Could not handle %s", result)

    @callback
    def _handle_record(self, rec: Record) -> None:
        now = time.time()
        obs = self.model.observe(rec, now, auto_adopt=bool(self.opts[OPT_AUTO_ADOPT]), learn_lights=bool(self.opts[OPT_LEARN_LIGHTS]))
        self.stats.received += 1
        line = f"{rec.room};{rec.name};{rec.code};{rec.raw}"
        self.stats.last_value = line
        self.stats.add_line("ok", line)
        LOG.debug("Received %s (%s)", line, obs.action)
        if not codes.lookup(rec.code, rec.unit)[0].known:
            self.stats.unknown_codes[rec.code] += 1

        if obs.action == "update":
            self._move_room(obs.entry)
            if (entity := self.entities.get(obs.entry.key)) is not None:
                entity.update_from(obs.entry)
        elif obs.action == "new":
            self._create(obs.entry)
            self._suggest_rename(obs.entry)
        elif obs.action == "replace":
            self._remove_entity(obs.entry.key)
            self._create(obs.entry)
        elif obs.action == "pending":
            self._update_pending_issue()
        elif obs.action == "limit":
            self.stats.limit_hits += 1
            self._limit_issue()

        if self.opts[OPT_EVENTS] and obs.action != "limit":
            self.hass.bus.async_fire(
                EVENT_RECEIVED,
                {
                    "entry_id": self.entry_id,
                    "key": rec.key,
                    "room": rec.room,
                    "name": rec.name,
                    "code": rec.code,
                    "value": rec.number if rec.number is not None else rec.text,
                    "raw": rec.raw,
                    "unit": rec.unit,
                },
            )
        if obs.action != "limit":
            self._save_later()

    @callback
    def _publish_stats(self, _now: Any = None) -> None:
        if self._stats_dirty:
            self._stats_dirty = False
            async_dispatcher_send(self.hass, SIGNAL_STATS.format(self.entry_id))

    @callback
    def refresh_issues(self) -> None:
        """Create the pending and orphans issues again if they still apply."""
        self._update_pending_issue()
        self._check_orphans()

    # ---------- Repairs: rename

    @callback
    def _suggest_rename(self, new: Entry) -> None:
        candidates = self.model.rename_candidates(new)
        if not candidates:
            return
        old = candidates[0]
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            f"rename_{self.entry_id}_{_short(new.key)}",
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key="rename",
            translation_placeholders={"old": f"{old.room} / {old.name}", "new": f"{new.room} / {new.name}"},
            data={"entry_id": self.entry_id, "kind": "rename", "old": old.key, "new": new.key},
        )

    async def async_apply_rename(self, old_key: str, new_key: str) -> bool:
        """Keep the old entity (history, entity id) under the new name. Reloads the entry."""
        old_ids = self._entity_ids(old_key)
        if self.model.rename(old_key, new_key) is None:
            return False
        self._remove_entity(new_key)  # the new duplicate goes away
        ir.async_delete_issue(self.hass, DOMAIN, f"rename_{self.entry_id}_{_short(new_key)}")
        reg = er.async_get(self.hass)
        for eid in old_ids:
            reg.async_update_entity(eid, new_unique_id=self.unique(new_key))
        await self.store.async_save(self._data())
        self.hass.async_create_task(self.hass.config_entries.async_reload(self.entry_id))
        return True

    # ---------- Repairs: pending values

    @callback
    def _update_pending_issue(self) -> None:
        issue_id = f"pending_{self.entry_id}"
        pending = list(self.model.pending.values())
        if not pending:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key="pending",
            translation_placeholders={"count": str(len(pending)), "names": ", ".join(f"{e.room} / {e.name}" for e in pending[:10])},
            data={"entry_id": self.entry_id, "kind": "pending"},
        )
        self._stats_dirty = True

    @callback
    def adopt(self, keys: list[str], discard_rest: bool = False) -> None:
        for entry in self.model.adopt(keys):
            self._create(entry)
        if discard_rest:
            self.model.remove([k for k in list(self.model.pending) if k not in keys])
        self._update_pending_issue()
        self._save_later()

    # ---------- Repairs: limit

    @callback
    def _limit_issue(self) -> None:
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            f"limit_{self.entry_id}",
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key="limit",
            translation_placeholders={"limit": str(self.model.limit)},
        )

    # ---------- orphans and removal

    @callback
    def _check_orphans(self, _now: Any = None) -> None:
        self.orphans = self.model.orphans(time.time(), float(self.opts[OPT_ORPHAN_DAYS]))
        issue_id = f"orphans_{self.entry_id}"
        if self.orphans and self.opts[OPT_ORPHAN_DELETE]:
            LOG.info("Removing %s orphaned values", len(self.orphans))
            self.remove_keys([e.key for e in self.orphans])
            return
        if not self.orphans:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        else:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=True,
                severity=ir.IssueSeverity.WARNING,
                translation_key="orphans",
                translation_placeholders={
                    "count": str(len(self.orphans)),
                    "days": str(self.opts[OPT_ORPHAN_DAYS]),
                    "names": ", ".join(f"{e.room} / {e.name}" for e in self.orphans[:10]),
                },
                data={"entry_id": self.entry_id, "kind": "orphans"},
            )
        self._stats_dirty = True

    @callback
    def remove_keys(self, keys: list[str]) -> None:
        for entry in self.model.remove(keys):
            self._remove_entity(entry.key)
        self._cleanup_devices()
        self._save_later()
        self.orphans = [e for e in self.orphans if e.key not in keys]
        if not self.orphans:
            ir.async_delete_issue(self.hass, DOMAIN, f"orphans_{self.entry_id}")
        self._update_pending_issue()
        self._stats_dirty = True

    @callback
    def remove_room_device(self, device: dr.DeviceEntry) -> bool:
        """The user deletes a room device in the UI: forget all values of that room."""
        if self.hub_identifier in device.identifiers:
            return False
        keys = [e.key for e in self.model.entries.values() if self.room_identifier(e.room) in device.identifiers]
        self.remove_keys(keys)
        return True

    # ---------- diagnostics

    def diagnostics(self) -> dict[str, Any]:
        kinds = Counter(e.light_kind for e in self.model.entries.values() if e.platform == codes.LIGHT)
        platforms = Counter(e.platform for e in self.model.entries.values())
        return {
            "port": self.port,
            "prefix": self.prefix,
            "listening": self._transport is not None,
            "entries": len(self.model.entries),
            "pending": len(self.model.pending),
            "orphans": len(self.orphans),
            "platforms": dict(platforms),
            "light_kinds": dict(kinds),
            "stats": self.stats.as_dict(),
        }
