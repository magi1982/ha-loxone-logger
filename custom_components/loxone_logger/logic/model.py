"""Known values, pending values, orphans and rename candidates (no Home Assistant imports)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from . import codes, lights
from .lineparser import Record

DAY = 86_400.0
DEFAULT_LIMIT = 1000
RENAME_WINDOW = 7 * DAY  # an old value that went silent at most this long before a new one appeared
RENAME_MIN_VALUES = 3  # the new value must have arrived this often (and the old one not once since) before we ask


_AREA_CHARS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", " ": "", "_": "", "-": "", "&": "", "+": ""})


def area_key(name: str) -> str:
    """Compare a Loxone room with a Home Assistant area: `Office_Studio` = `Office & Studio`."""
    return name.casefold().translate(_AREA_CHARS)


def _common_start(a: str, b: str) -> int:
    n = 0
    for x, y in zip(a, b, strict=False):
        if x != y:
            break
        n += 1
    return n


@dataclass
class Entry:
    """One value that Home Assistant knows (or that waits for confirmation)."""

    key: str
    room: str
    name: str
    code: str
    platform: str
    first_seen: float
    last_seen: float
    light_kind: str = lights.UNKNOWN
    light_fixed: bool = False  # kind comes from `Lc.rgb` etc., do not learn
    fixed_id: str | None = None
    last_raw: str | None = None
    unit: str | None = None
    seen: int = 1  # how often the value arrived (counts up to RENAME_MIN_VALUES only)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Entry | None:
        """Read a stored entry; return None when the data is broken."""
        try:
            entry = cls(
                key=str(data["key"]),
                room=str(data["room"]),
                name=str(data["name"]),
                code=str(data["code"]),
                platform=str(data["platform"]),
                first_seen=float(data["first_seen"]),
                last_seen=float(data["last_seen"]),
                light_kind=str(data.get("light_kind", lights.UNKNOWN)),
                light_fixed=bool(data.get("light_fixed", False)),
                fixed_id=data.get("fixed_id"),
                last_raw=data.get("last_raw"),
                unit=data.get("unit"),
                seen=int(data.get("seen", RENAME_MIN_VALUES)),  # stored before 0.2.5: no new rename check
            )
        except (KeyError, TypeError, ValueError):
            return None
        if entry.light_kind not in lights.KINDS:
            entry.light_kind = lights.UNKNOWN
        return entry


@dataclass
class Observation:
    """What happened when a record arrived."""

    action: str  # "update", "new", "pending", "replace", "limit"
    entry: Entry
    kind_changed: bool = False


@dataclass
class Model:
    entries: dict[str, Entry] = field(default_factory=dict)
    pending: dict[str, Entry] = field(default_factory=dict)
    limit: int = DEFAULT_LIMIT

    # ---------- incoming values

    def observe(
        self, rec: Record, now: float, auto_adopt: bool = True, learn_lights: bool = True, allow_replace: bool = True
    ) -> Observation:
        spec, hint = codes.lookup(rec.code, rec.unit)
        entry = self.entries.get(rec.key)
        if entry is not None:
            replace = entry.platform != spec.platform
            other = replace or codes.lookup(rec.code) != codes.lookup(entry.code)  # AI → TXT, DI → doorbell, Lc.rgb → Lc
            if other and not allow_replace:
                return Observation("type_change", entry)  # nothing changes: a stranger could send this line
            entry.room, entry.name, entry.code, entry.platform = rec.room, rec.name, rec.code, spec.platform
            entry.last_seen, entry.last_raw = now, rec.raw
            entry.unit = rec.unit or entry.unit
            entry.seen = min(entry.seen + 1, RENAME_MIN_VALUES)
            changed = self._learn(entry, rec, hint, learn_lights)
            return Observation("replace" if replace else "update", entry, changed)
        pend = self.pending.get(rec.key)
        if pend is not None:
            pend.last_seen, pend.last_raw, pend.code, pend.platform = now, rec.raw, rec.code, spec.platform
            self._learn(pend, rec, hint, learn_lights)
            return Observation("pending", pend)
        if len(self.entries) + len(self.pending) >= self.limit:
            return Observation("limit", self._new_entry(rec, spec.platform, now))
        entry = self._new_entry(rec, spec.platform, now)
        self._learn(entry, rec, hint, learn_lights)
        if auto_adopt:
            self.entries[rec.key] = entry
            return Observation("new", entry)
        self.pending[rec.key] = entry
        return Observation("pending", entry)

    @staticmethod
    def _new_entry(rec: Record, platform: str, now: float) -> Entry:
        return Entry(rec.key, rec.room, rec.name, rec.code, platform, now, now, fixed_id=rec.fixed_id, last_raw=rec.raw, unit=rec.unit)

    @staticmethod
    def _learn(entry: Entry, rec: Record, hint: str | None, learn_lights: bool) -> bool:
        if entry.platform != codes.LIGHT:
            return False
        old = entry.light_kind
        if hint:
            entry.light_kind, entry.light_fixed = hint, True
        elif entry.light_fixed:
            entry.light_fixed = False  # the user removed the suffix: learn again from here
            entry.light_kind = lights.UNKNOWN
        if not entry.light_fixed and learn_lights and rec.number is not None:
            entry.light_kind = lights.learn(entry.light_kind, rec.number)
        return entry.light_kind != old

    # ---------- pulses

    def partner(self, entry: Entry) -> Entry | None:
        """The text value that names the user of a pulse (for example `NFC.Ula` for `NFC.As`).

        Rule: same room, code with the partner code as last part. With more than one candidate (two NFC Code Touch
        in one room), the candidate whose name has the longest common start with the pulse name wins:
        `Gate_Access_ok` → `Gate_Access_user`, not `Door_Access_user`.
        """
        spec, _hint = codes.lookup(entry.code)
        if spec.partner is None:
            return None
        room = entry.room.casefold()
        name = entry.name.casefold()
        found = [e for e in self.entries.values() if e.room.casefold() == room and codes.code_base(e.code) == spec.partner]
        if not found:
            return None
        return max(found, key=lambda e: (_common_start(e.name.casefold(), name), -len(e.name)))

    # ---------- maintenance

    def orphans(self, now: float, days: float) -> list[Entry]:
        """Entries that sent nothing for `days` days."""
        limit = now - days * DAY
        return sorted((e for e in self.entries.values() if e.last_seen < limit), key=lambda e: e.last_seen)

    def rename_candidates(self, new: Entry) -> list[Entry]:
        """Old entries that may be the same object under an old room or name.

        Rule: same room, same code and platform, other name. The old value went silent before the new one appeared
        (at most RENAME_WINDOW earlier) and stayed silent while the new one arrived RENAME_MIN_VALUES times.
        Never across rooms: many rooms use the same name (`Bewegung`, `CO2`), so that gave false suggestions.
        Never for values with a fixed id (their identity does not depend on names).
        """
        if new.fixed_id or new.seen < RENAME_MIN_VALUES:
            return []
        found = [
            e
            for e in self.entries.values()
            if e.key != new.key
            and not e.fixed_id
            and e.code.casefold() == new.code.casefold()
            and e.platform == new.platform
            and e.room.casefold() == new.room.casefold()
            and e.last_seen <= new.first_seen
            and new.first_seen - e.last_seen <= RENAME_WINDOW
        ]
        return sorted(found, key=lambda e: new.first_seen - e.last_seen)

    def rename(self, old_key: str, new_key: str) -> Entry | None:
        """The old entry takes over the identity of the new one. The new entry is dropped."""
        old = self.entries.get(old_key)
        new = self.entries.get(new_key) or self.pending.get(new_key)
        if old is None or new is None or old_key == new_key:
            return None
        self.entries.pop(new_key, None)
        self.pending.pop(new_key, None)
        del self.entries[old_key]
        old.key, old.room, old.name = new.key, new.room, new.name
        old.last_seen, old.last_raw = max(old.last_seen, new.last_seen), new.last_raw
        if new.light_kind != lights.UNKNOWN and not old.light_fixed:
            old.light_kind = new.light_kind
        self.entries[old.key] = old
        return old

    def adopt(self, keys: list[str]) -> list[Entry]:
        """Move pending values to the known values (respects the limit)."""
        done = []
        for key in keys:
            entry = self.pending.get(key)
            if entry is None or len(self.entries) >= self.limit:
                continue
            self.entries[key] = self.pending.pop(key)
            done.append(entry)
        return done

    def remove(self, keys: list[str]) -> list[Entry]:
        removed = []
        for key in keys:
            entry = self.entries.pop(key, None) or self.pending.pop(key, None)
            if entry is not None:
                removed.append(entry)
        return removed

    # ---------- storage

    def to_dict(self) -> dict[str, Any]:
        return {
            "entries": [e.to_dict() for e in self.entries.values()],
            "pending": [e.to_dict() for e in self.pending.values()],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None, limit: int = DEFAULT_LIMIT) -> Model:
        model = cls(limit=limit)
        if not isinstance(data, dict):
            return model
        for target, name in ((model.entries, "entries"), (model.pending, "pending")):
            for raw in data.get(name) or []:
                if isinstance(raw, dict) and (entry := Entry.from_dict(raw)) is not None:
                    target[entry.key] = entry
        return model
