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
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store

from .const import (
    CONF_PORT,
    CONF_PREFIX,
    DEFAULTS,
    DOMAIN,
    EVENT_IMPULSE,
    EVENT_RECEIVED,
    EXTRA_ARMED,
    EXTRA_EVENT,
    EXTRA_PLATFORMS,
    IMPULSE_DELAY,
    LAST_LINES,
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
    ORPHAN_CHECK_INTERVAL,
    PROBLEM_CHECK_INTERVAL,
    SAVE_DELAY,
    SIGNAL_STATS,
    STATS_INTERVAL,
    STORAGE_VERSION,
)
from .logic import codes, net, problems
from .logic.lineparser import Record, Rejected, clean_line, parse_datagram
from .logic.model import RENAME_MIN_VALUES, Entry, Model, area_key
from .netinfo import async_resolve

LOG = logging.getLogger(__package__)

# model platform → Home Assistant platform (phase 1: lights are read-only sensors)
HA_PLATFORM = {codes.SENSOR: "sensor", codes.LIGHT: "sensor", codes.BINARY: "binary_sensor"}

_norm = area_key


def _label(entry: Entry) -> str:
    """Room and name for a message in Repairs. They come from the network: no link, no Markdown."""
    return problems.md(f"{entry.room} / {entry.name}")


def _short(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


ALIVE_GAP = 24 * 3600.0  # seconds
MAX_UNKNOWN_CODES = 200


@dataclass
class Stats:
    datagrams: int = 0
    received: int = 0
    rejected: int = 0
    ignored_sender: int = 0
    limit_hits: int = 0
    rate_limited: int = 0  # datagrams dropped because too many arrived
    last_ignored_sender: str | None = None
    unknown_codes: Counter[str] = field(default_factory=Counter)
    reject_reasons: Counter[str] = field(default_factory=Counter)
    last_lines: deque[dict[str, str]] = field(default_factory=lambda: deque(maxlen=LAST_LINES))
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
            "rate_limited": self.rate_limited,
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
        self.store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self.model = Model(limit=int(self.opts[OPT_LIMIT]))
        self.stats = Stats()
        self._last_data = 0.0  # last accepted datagram
        self._alive_since = 0.0  # since then data arrives without a gap of more than a day
        self.entities: dict[str, Any] = {}
        self.orphans: list[Entry] = []
        self._adders: dict[str, Callable[[list[Any]], None]] = {}
        self._factories: dict[str, Callable[[Hub, Entry], Any] | None] = {}
        self._extra_factories: dict[str, Callable[[Hub, Entry], Any]] = {}  # suffix → factory
        self._cancel_timers: list[Callable[[], None]] = []
        self._transport: asyncio.DatagramTransport | None = None
        self._stats_dirty = True
        self._hub_device_id: str | None = None
        self.problems = problems.ProblemLog()
        self._problems_shown = -1  # version of the problem log that the sensor shows
        self._issue_shown: tuple[Any, ...] | None = None  # objects and reasons in the Repairs issue
        self._rename_checked: set[str] = set()
        self.senders = net.SenderLog()  # senders while no sender filter is set (suggestion in Repairs)
        self.rate_limit = net.RateLimit()  # drop floods before we parse them
        self.sender_throttle = net.SenderThrottle()  # one "foreign sender" problem per sender and minute
        self.listen_host: str | None = None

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
        # Listen only on the address that Loxone sends to (option; default: the main address of Home Assistant).
        host = await async_resolve(self.hass, str(self.opts[OPT_LISTEN]))
        if host is None:
            raise ConfigEntryNotReady(translation_domain=DOMAIN, translation_key="no_address")
        try:
            self._transport, _ = await loop.create_datagram_endpoint(lambda: _Protocol(self), local_addr=(host, self.port))
        except OSError as err:
            raise ConfigEntryNotReady(
                translation_domain=DOMAIN,
                translation_key="port_busy",
                translation_placeholders={"port": str(self.port), "host": host, "error": str(err)},
            ) from err
        self.listen_host = host
        LOG.debug("Listening on %s, UDP port %s", host, self.port)

    @callback
    def start_timers(self) -> None:
        self.entry.async_on_unload(async_track_time_interval(self.hass, self._publish_stats, timedelta(seconds=STATS_INTERVAL)))
        self.entry.async_on_unload(async_track_time_interval(self.hass, self._check_orphans, timedelta(seconds=ORPHAN_CHECK_INTERVAL)))
        self.entry.async_on_unload(async_track_time_interval(self.hass, self._expire_problems, timedelta(seconds=PROBLEM_CHECK_INTERVAL)))
        self._clear_rename_issues()
        self._update_problem_issue()
        self._check_orphans()
        self._update_pending_issue()
        self._update_open_issue()
        self._cleanup_extras()

    @callback
    def _cleanup_extras(self) -> None:
        """Remove extra entities that an option switched off (for example the "armed" sensor)."""
        reg = er.async_get(self.hass)
        for entry in self.model.entries.values():
            wanted = set(self.extras_for(entry))
            for suffix, eid in self._entity_ids(entry.key).items():
                if suffix and suffix not in wanted:
                    reg.async_remove(eid)

    async def async_stop(self) -> None:
        for cancel in self._cancel_timers:
            cancel()
        self._cancel_timers.clear()
        if self._transport is not None:
            self._transport.close()
            self._transport = None
        await self.store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return self.model.to_dict()

    @callback
    def _save_later(self) -> None:
        self.store.async_delay_save(self._data, SAVE_DELAY)

    # ---------- devices

    @callback
    def ensure_hub_device(self) -> None:
        device = dr.async_get(self.hass).async_get_or_create(
            config_entry_id=self.entry_id,
            identifiers={self.hub_identifier},
            name=self.entry.title,
            manufacturer="Loxone",
            model="UDP logger receiver",
            entry_type=dr.DeviceEntryType.SERVICE,
        )
        self._hub_device_id = device.id

    @callback
    def _get_device(self, reg: dr.DeviceRegistry, ident: tuple[str, str]) -> dr.DeviceEntry | None:
        """Find a device of this config entry. Home Assistant 2026.8+ scopes identifiers to the config entry."""
        if hasattr(reg, "async_get_device_by_identifier"):
            found: dr.DeviceEntry | None = reg.async_get_device_by_identifier(ident, self.entry_id)
            return found
        return reg.async_get_device(identifiers={ident})  # older Home Assistant

    @callback
    def room_device(self, room: str) -> dr.DeviceEntry:
        reg = dr.async_get(self.hass)
        ident = self.room_identifier(room)
        existing = self._get_device(reg, ident)
        if existing is not None:
            return self._assign_area(reg, existing, room)
        link: dict[str, Any]
        if hasattr(reg, "async_get_device_by_identifier") and self._hub_device_id:
            link = {"via_device_id": self._hub_device_id}  # Home Assistant 2026.8+
        else:
            link = {"via_device": self.hub_identifier}  # older Home Assistant
        device = reg.async_get_or_create(
            config_entry_id=self.entry_id,
            identifiers={ident},
            name=room,
            manufacturer="Loxone",
            model="Logger values",
            **link,
        )
        return self._assign_area(reg, device, room)

    @callback
    def _assign_area(self, reg: dr.DeviceRegistry, device: dr.DeviceEntry, room: str) -> dr.DeviceEntry:
        """Put a room device without area into the area with the same name. A device with an area never changes."""
        if self.opts[OPT_ASSIGN_AREAS] and device.area_id is None and (area := self._find_area(room)) is not None:
            device = reg.async_update_device(device.id, area_id=area.id) or device  # AreaEntry has `id`, not `area_id`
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
    def register_platform(
        self,
        platform: str,
        add: Callable[[list[Any]], None],
        factory: Callable[[Hub, Entry], Any] | None,
        extras: dict[str, Callable[[Hub, Entry], Any]] | None = None,
    ) -> None:
        """Called by a platform during setup: create the entities that are already known.

        `factory` creates the main entity of a value on this platform (None: the platform has no main entities).
        `extras` creates additional entities, keyed by suffix (see `EXTRA_PLATFORMS`).
        """
        self._adders[platform] = add
        self._factories[platform] = factory
        self._extra_factories.update(extras or {})
        for entry in list(self.model.entries.values()):
            self._create(entry)

    def extras_for(self, entry: Entry) -> list[str]:
        """Suffixes of the extra entities of a value. Options can switch them off."""
        spec, _hint = codes.lookup(entry.code, entry.unit)
        found = []
        if spec.armed and self.opts[OPT_ALARM_ARMED]:
            found.append(EXTRA_ARMED)
        if spec.impulse and self.opts[OPT_IMPULSE_EVENTS]:
            found.append(EXTRA_EVENT)
        return found

    @callback
    def _create(self, entry: Entry) -> None:
        """Create the main entity and the extra entities of a value, as far as their platforms are ready."""
        platform = HA_PLATFORM.get(entry.platform, "sensor")
        factory = self._factories.get(platform)
        if factory is not None and entry.key not in self.entities:
            self.room_device(entry.room)
            entity = factory(self, entry)
            self.entities[entry.key] = entity
            self._adders[platform]([entity])
        for suffix in self.extras_for(entry):
            ekey = f"{entry.key}|{suffix}"
            extra_platform = EXTRA_PLATFORMS[suffix]
            make = self._extra_factories.get(suffix)
            if make is None or extra_platform not in self._adders or ekey in self.entities:
                continue  # the platform creates it when it registers
            self.room_device(entry.room)
            entity = make(self, entry)
            self.entities[ekey] = entity
            self._adders[extra_platform]([entity])

    def _own_entities(self, key: str) -> list[Any]:
        return [e for k, e in self.entities.items() if k == key or k.startswith(f"{key}|")]

    @callback
    def _entity_ids(self, key: str) -> dict[str, str]:
        """unique-id suffix ("" for the main entity) → entity id, for every entity of a value."""
        reg = er.async_get(self.hass)
        found: dict[str, str] = {}
        for platform in ("sensor", "binary_sensor"):
            if eid := reg.async_get_entity_id(platform, DOMAIN, self.unique(key)):
                found[""] = eid
        for suffix, platform in EXTRA_PLATFORMS.items():
            if eid := reg.async_get_entity_id(platform, DOMAIN, self.unique(f"{key}|{suffix}")):
                found[suffix] = eid
        return found

    @callback
    def _remove_entity(self, key: str) -> None:
        for k in [k for k in self.entities if k == key or k.startswith(f"{key}|")]:
            self.entities.pop(k, None)
        reg = er.async_get(self.hass)
        for eid in self._entity_ids(key).values():
            reg.async_remove(eid)

    @callback
    def _move_room(self, entry: Entry) -> None:
        """A value with a fixed id changed its room: move the entity to the new room device."""
        entity = self.entities.get(entry.key)
        if entity is None or entity.room_key == entry.room.casefold():
            return
        device = self.room_device(entry.room)
        reg = er.async_get(self.hass)
        for eid in self._entity_ids(entry.key).values():
            reg.async_update_entity(eid, device_id=device.id)
        for own in self._own_entities(entry.key):
            own.room_key = entry.room.casefold()
        self._cleanup_devices()

    # ---------- incoming data

    @callback
    def handle_datagram(self, data: bytes, sender: str) -> None:
        self.stats.datagrams += 1
        self._stats_dirty = True
        if not self.rate_limit.allow(time.monotonic()):
            self.stats.rate_limited += 1  # too many datagrams: drop them before we parse them
            return
        allowed = str(self.opts[OPT_SOURCE] or "")
        if not allowed:
            self.senders.add(sender)
        elif sender != allowed:
            self.stats.ignored_sender += 1
            self.stats.last_ignored_sender = sender
            if self.sender_throttle.allow(sender, time.monotonic()):
                self.problems.add(problems.IGNORED_SENDER, problems.Parts("", "", "", ""), sender, time.time(), detail=sender)
            return
        for result in parse_datagram(data, self.prefix):
            if isinstance(result, Rejected):
                self.stats.rejected += 1
                self.stats.reject_reasons[result.reason] += 1
                self.stats.add_line(result.reason, result.line)
                self.problems.add(result.reason, problems.split_line(result.line, self.prefix), result.line, time.time())
                LOG.debug("Rejected (%s): %s", result.reason, result.line)
                continue
            try:
                self._handle_record(result)
            except Exception:  # noqa: BLE001 – one bad value must never stop the listener
                LOG.exception("Could not handle a line with the code %s", result.code)  # room, name and value can be private

    @callback
    def _handle_record(self, rec: Record) -> None:
        now = time.time()
        if now - self._last_data > ALIVE_GAP:
            self._alive_since = now
        self._last_data = now
        # Without a sender filter anybody in the network can send values: new values wait in Repairs.
        auto_adopt = bool(self.opts[OPT_AUTO_ADOPT]) and bool(self.opts[OPT_SOURCE])
        obs = self.model.observe(
            rec, now, auto_adopt=auto_adopt, learn_lights=bool(self.opts[OPT_LEARN_LIGHTS]), allow_replace=bool(self.opts[OPT_SOURCE])
        )
        self.stats.received += 1
        line = clean_line(f"{rec.room};{rec.name};{rec.code};{rec.raw}", length=512)
        self.stats.last_value = line
        self.stats.add_line("ok", line)
        LOG.debug("Received %s (%s)", line, obs.action)
        if not codes.lookup(rec.code, rec.unit)[0].known:
            if rec.code in self.stats.unknown_codes or len(self.stats.unknown_codes) < MAX_UNKNOWN_CODES:
                self.stats.unknown_codes[rec.code] += 1
            self.problems.add(problems.UNKNOWN_CODE, problems.Parts("", rec.room, rec.name, rec.code), line, now)
        elif obs.action not in ("limit", "type_change"):
            self.problems.resolve(rec.room, rec.name)

        if obs.action == "type_change":  # before the events: a stranger must not trigger an automation with it
            self.problems.add(problems.TYPE_CHANGE, problems.Parts("", rec.room, rec.name, rec.code), line, now)
            return
        if obs.action == "update":
            self._move_room(obs.entry)
            for entity in self._own_entities(obs.entry.key):
                entity.update_from(obs.entry)
            if obs.entry.seen >= RENAME_MIN_VALUES and obs.entry.key not in self._rename_checked:
                self._rename_checked.add(obs.entry.key)  # ask once, after the new value arrived a few times
                self._suggest_rename(obs.entry)
        elif obs.action == "new":
            self._create(obs.entry)
        elif obs.action == "replace":
            self._remove_entity(obs.entry.key)
            self._create(obs.entry)
        elif obs.action == "pending":
            self._update_pending_issue()
        elif obs.action == "limit":
            self.stats.limit_hits += 1
            self.problems.add(problems.LIMIT, problems.Parts("", rec.room, rec.name, rec.code), line, now, detail=str(self.model.limit))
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
        if obs.action in ("update", "new", "replace"):
            self._maybe_pulse(obs.entry, rec)

    # ---------- pulses (NFC Code Touch)

    @callback
    def _maybe_pulse(self, entry: Entry, rec: Record) -> None:
        """A pulse value ≠ 0 is one event. Wait a moment: Loxone may send the user text right after the pulse."""
        spec, _hint = codes.lookup(rec.code, rec.unit)
        if not spec.impulse or not self.opts[OPT_IMPULSE_EVENTS] or not codes.is_on(rec.number, rec.text):
            return
        key, event_type = entry.key, spec.impulse

        @callback
        def _fire(_now: Any) -> None:
            if cancel in self._cancel_timers:
                self._cancel_timers.remove(cancel)
            self._fire_pulse(key, event_type)

        cancel = async_call_later(self.hass, IMPULSE_DELAY, _fire)
        self._cancel_timers.append(cancel)

    @callback
    def _fire_pulse(self, key: str, event_type: str) -> None:
        entry = self.model.entries.get(key)
        if entry is None:
            return
        partner = self.model.partner(entry)
        user = (partner.last_raw or None) if partner is not None else None
        self.hass.bus.async_fire(
            EVENT_IMPULSE,
            {
                "entry_id": self.entry_id,
                "key": entry.key,
                "room": entry.room,
                "name": entry.name,
                "code": entry.code,
                "type": event_type,
                "user": user,
            },
        )
        if (entity := self.entities.get(f"{key}|{EXTRA_EVENT}")) is not None:
            entity.fire(event_type, {"user": user, "loxone_room": entry.room, "loxone_name": entry.name})

    @callback
    def _publish_stats(self, _now: Any = None) -> None:
        if self._problems_shown != self.problems.version:
            self._update_problem_issue()
            self._stats_dirty = True
        if self._stats_dirty:
            self._stats_dirty = False
            async_dispatcher_send(self.hass, SIGNAL_STATS.format(self.entry_id))

    # ---------- lines that we do not take

    @property
    def language(self) -> str:
        return str(self.hass.config.language or "en")

    @callback
    def _expire_problems(self, _now: Any = None) -> None:
        if self.problems.expire(time.time()):
            self._publish_stats()

    @callback
    def _update_problem_issue(self) -> None:
        """One Repairs issue with the list of objects whose lines we do not take. Gone when the list is empty.

        Written again only when objects or reasons change (not for every repeated line).
        """
        self._problems_shown = self.problems.version
        issue_id = f"problems_{self.entry_id}"
        shown = self.problems.signature() if self.opts[OPT_PROBLEM_ISSUE] else ()
        if shown == self._issue_shown:
            return
        self._issue_shown = shown
        if not shown:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="problems",
            translation_placeholders={"count": str(len(self.problems)), "list": self.problems.summary(self.language)},
        )

    # ---------- Repairs: open receiver

    @property
    def open_reasons(self) -> list[str]:
        return net.open_reasons(str(self.opts[OPT_LISTEN]), str(self.opts[OPT_SOURCE] or ""))

    @callback
    def _update_open_issue(self) -> None:
        """Hint while the receiver accepts every sender or listens on all interfaces (option)."""
        issue_id = f"open_receiver_{self.entry_id}"
        if not self.opts[OPT_OPEN_HINT] or not self.open_reasons:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key="open_receiver",
            translation_placeholders={"port": str(self.port)},
            data={"entry_id": self.entry_id, "kind": "open_receiver"},
        )

    @callback
    def limit_receiver(self, listen: str, source: str) -> None:
        """Save the receiver address and the sender filter. The update listener reloads the entry."""
        self.hass.config_entries.async_update_entry(self.entry, options={**self.entry.options, OPT_LISTEN: listen, OPT_SOURCE: source})

    @callback
    def _clear_rename_issues(self) -> None:
        """Rename suggestions do not survive a restart (and the option may be off). Before 0.2.5 the rule was too loose."""
        start = f"rename_{self.entry_id}_"
        for domain, issue_id in list(ir.async_get(self.hass).issues):
            if domain == DOMAIN and issue_id.startswith(start):
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    @callback
    def refresh_issues(self) -> None:
        """Create the pending, open receiver and orphans issues again if they still apply."""
        self._update_pending_issue()
        self._update_open_issue()
        self._check_orphans()

    # ---------- Repairs: rename

    @callback
    def _suggest_rename(self, new: Entry) -> None:
        if not self.opts[OPT_RENAME_SUGGEST]:
            return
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
            translation_placeholders={"old": _label(old), "new": _label(new)},
            data={"entry_id": self.entry_id, "kind": "rename", "old": old.key, "new": new.key},
        )

    async def async_apply_rename(self, old_key: str, new_key: str) -> bool:
        """Keep the old entity (history, entity id) under the new name. Reloads the entry."""
        old_ids = self._entity_ids(old_key)
        if self.model.rename(old_key, new_key) is None:
            return False
        self._remove_entity(new_key)  # the new duplicates go away
        ir.async_delete_issue(self.hass, DOMAIN, f"rename_{self.entry_id}_{_short(new_key)}")
        reg = er.async_get(self.hass)
        for suffix, eid in old_ids.items():
            reg.async_update_entity(eid, new_unique_id=self.unique(f"{new_key}|{suffix}" if suffix else new_key))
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
            translation_placeholders={"count": str(len(pending)), "names": ", ".join(map(_label, pending[:10]))},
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
        now = time.time()
        # After a long break (Home Assistant or the Miniserver was off) every value is old. Delete only when data
        # has arrived for a day: values that are still in use had the time to report.
        alive = bool(self._alive_since) and now - self._last_data < ALIVE_GAP <= now - self._alive_since
        if self.orphans and self.opts[OPT_ORPHAN_DELETE] and not alive:
            return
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
                    "names": ", ".join(map(_label, self.orphans[:10])),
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
            # no addresses here (privacy): only the kind of address and the number of senders
            "listen_mode": {net.LISTEN_AUTO: "auto", net.ANY_IPV4: "all_interfaces"}.get(str(self.opts[OPT_LISTEN]), "address"),
            "open_reasons": self.open_reasons,
            "senders_seen": len(self.senders),
            "entries": len(self.model.entries),
            "pending": len(self.model.pending),
            "orphans": len(self.orphans),
            "platforms": dict(platforms),
            "light_kinds": dict(kinds),
            "stats": self.stats.as_dict(),
            "problems": self.problems.as_list("en"),
        }
