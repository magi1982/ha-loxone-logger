"""Lines that Home Assistant does not take (or takes without a type), one entry per Loxone object.

No Home Assistant imports. The hub feeds rejected lines, unknown codes, the entity limit and foreign senders in;
the diagnostic sensor and the Repairs issue read `as_list()`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

MAX_PROBLEMS = 50  # objects; the oldest problem goes first
MAX_AGE = 24 * 3600.0  # seconds without the problem → the problem is gone
MAX_LINE = 120  # characters of the line that we show

UNKNOWN_CODE = "unknown_code"
LIMIT = "limit"
IGNORED_SENDER = "ignored_sender"
TYPE_CHANGE = "type_change"

_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_STAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2})?$")

# Solution per reason. {room} {name} {code} {limit} {sender} are filled in.
HINTS: dict[str, dict[str, str]] = {
    "de": {
        "bad_code": (
            "Kürzel „{code}“ ist ungültig. "
            "Erlaubt: Buchstaben und Ziffern (AI, DI, Mo, TXT …) oder eine Einheit (°C, %, ppm, W, kW, kWh, V, A, lx)."
        ),
        "bad_room": "Raum „{room}“ hat ungültige Zeichen. Nur Buchstaben, Ziffern, _ . - und keine Leerzeichen, z. B. Bad_1.",
        "bad_name": "Name „{name}“ hat ungültige Zeichen. Nur Buchstaben, Ziffern, _ . - und keine Leerzeichen, z. B. Luftfeuchte_Wand.",
        "too_few_fields": "Zu wenige Felder. Format: HA;Raum;Name;Kürzel;<v>",
        "too_many_fields": "Zu viele „;“. Ein Text mit „;“ geht nur mit dem Kürzel TXT.",
        "bad_id": "Die feste ID am Ende muss mit # beginnen, z. B. #flur_1 (Buchstaben, Ziffern, _ -).",
        "empty_value": "Kein Wert. Prüfe, ob <v> im Text steht. Für Text, der leer sein darf: Kürzel TXT.",
        "value_too_long": "Der Wert ist zu lang. Für Text das Kürzel TXT verwenden.",
        "datagram_too_long": "Das Datagramm ist zu gross. Weniger Text pro Meldung senden.",
        UNKNOWN_CODE: (
            "Kürzel „{code}“ ist unbekannt. Der Wert kommt an, aber ohne Einheit und Typ. "
            "Besser: AI (Zahl), DI (Ein/Aus), TXT (Text) oder eine Einheit wie °C, %, ppm."
        ),
        LIMIT: "Die Grenze von {limit} Werten ist erreicht. Erhöhe die Grenze in den Optionen oder lösche alte Werte.",
        IGNORED_SENDER: "Daten von {sender} ignoriert. Erlaubt ist nur der Absender in den Optionen.",
        TYPE_CHANGE: (
            "Der Wert kommt jetzt mit einem anderen Kürzel ({code}). "
            "Ohne Absender-Filter ersetzt Home Assistant ihn nicht. Stelle den Absender-Filter auf deinen Miniserver."
        ),
    },
    "en": {
        "bad_code": (
            "Code “{code}” is not valid. Allowed: letters and digits (AI, DI, Mo, TXT …) or a unit (°C, %, ppm, W, kW, kWh, V, A, lx)."
        ),
        "bad_room": "Room “{room}” has invalid characters. Use only letters, digits, _ . - and no spaces, e.g. Bath_1.",
        "bad_name": "Name “{name}” has invalid characters. Use only letters, digits, _ . - and no spaces, e.g. Humidity_Wall.",
        "too_few_fields": "Too few fields. Format: HA;Room;Name;Code;<v>",
        "too_many_fields": "Too many “;”. Text with “;” needs the code TXT.",
        "bad_id": "The fixed id at the end must start with #, e.g. #hall_1 (letters, digits, _ -).",
        "empty_value": "No value. Check that <v> is in the text. For text that may be empty: code TXT.",
        "value_too_long": "The value is too long. For text use the code TXT.",
        "datagram_too_long": "The datagram is too large. Send less text per message.",
        UNKNOWN_CODE: (
            "Code “{code}” is unknown. The value arrives, but without unit and type. "
            "Better: AI (number), DI (on/off), TXT (text) or a unit such as °C, %, ppm."
        ),
        LIMIT: "The limit of {limit} values is reached. Raise the limit in the options or delete old values.",
        IGNORED_SENDER: "Data from {sender} ignored. Only the sender in the options is allowed.",
        TYPE_CHANGE: (
            "The value now arrives with another code ({code}). "
            "Without a sender filter, Home Assistant does not replace it. Set the sender filter to your Miniserver."
        ),
    },
}

REASON_TEXT: dict[str, dict[str, str]] = {
    "de": {
        "bad_code": "Kürzel ungültig",
        "bad_room": "Raum ungültig",
        "bad_name": "Name ungültig",
        "too_few_fields": "Zu wenige Felder",
        "too_many_fields": "Zu viele Felder",
        "bad_id": "Feste ID ungültig",
        "empty_value": "Kein Wert",
        "value_too_long": "Wert zu lang",
        "datagram_too_long": "Datagramm zu gross",
        UNKNOWN_CODE: "Kürzel unbekannt (ohne Typ angenommen)",
        LIMIT: "Grenze erreicht",
        IGNORED_SENDER: "Fremder Absender",
        TYPE_CHANGE: "Anderes Kürzel (nicht übernommen)",
    },
    "en": {
        "bad_code": "Invalid code",
        "bad_room": "Invalid room",
        "bad_name": "Invalid name",
        "too_few_fields": "Too few fields",
        "too_many_fields": "Too many fields",
        "bad_id": "Invalid fixed id",
        "empty_value": "No value",
        "value_too_long": "Value too long",
        "datagram_too_long": "Datagram too large",
        UNKNOWN_CODE: "Unknown code (taken without type)",
        LIMIT: "Limit reached",
        IGNORED_SENDER: "Foreign sender",
        TYPE_CHANGE: "Other code (not taken)",
    },
}


_LINK_RE = re.compile(r"(?i)[a-z][a-z0-9+.-]*:/|www\.|@")
_MD_RE = re.compile(r"([\\`*_\[\]()<>#|!])")


def md(text: str) -> str:
    """Escape Markdown: the text comes from the network and is shown in a Repairs message. An address becomes no link."""
    text = _LINK_RE.sub(lambda m: m.group(0)[:-1] + "\u200b" + m.group(0)[-1], text)
    return _MD_RE.sub(r"\\\1", text)


def _clean(text: str, length: int = MAX_LINE) -> str:
    text = _CONTROL_RE.sub(" ", text).strip()
    return text if len(text) <= length else text[: length - 1] + "…"


@dataclass(frozen=True)
class Parts:
    """What we can read from a line, even from a broken one."""

    obj: str  # Loxone object description (the field before the prefix), may be empty
    room: str
    name: str
    code: str


def split_line(line: str, prefix: str) -> Parts:
    """Read object, room, name and code from a (maybe broken) line. Missing parts are empty."""
    token = f"{prefix};"
    idx = line.rfind(token)
    while idx > 0 and line[idx - 1] not in " \t;":
        idx = line.rfind(token, 0, idx)
    if idx < 0:
        return Parts("", "", "", "")
    head = [f.strip() for f in line[:idx].split(";") if f.strip()]
    head = [f for f in head if not _STAMP_RE.match(f)]
    fields = [f.strip() for f in line[idx + len(token) :].split(";")]
    fields += [""] * (3 - len(fields))
    return Parts(_clean(head[-1], 60) if head else "", _clean(fields[0], 64), _clean(fields[1], 64), _clean(fields[2], 16))


def object_key(room: str, name: str) -> str:
    return f"{room.casefold()};{name.casefold()}"


@dataclass
class Problem:
    key: str
    reason: str
    parts: Parts
    line: str
    first: float
    last: float
    count: int = 1
    detail: str = ""  # limit or sender


class ProblemLog:
    """One problem per Loxone object (room + name), the newest reason wins."""

    def __init__(self, max_problems: int = MAX_PROBLEMS, max_age: float = MAX_AGE) -> None:
        self.max_problems = max_problems
        self.max_age = max_age
        self.problems: dict[str, Problem] = {}
        self.version = 0  # goes up on every change: the hub updates sensor and issue only then

    def add(self, reason: str, parts: Parts, line: str, now: float, detail: str = "") -> None:
        key = object_key(parts.room, parts.name) if (parts.room or parts.name) else f"#{reason};{detail}"
        old = self.problems.get(key)
        if old is not None and old.reason == reason:
            old.count += 1
            old.last, old.line, old.parts, old.detail = now, _clean(line), parts, detail
        else:
            self.problems[key] = Problem(key, reason, parts, _clean(line), now, now, detail=detail)
            self._trim()
        self.version += 1

    def resolve(self, room: str, name: str) -> bool:
        """A good line for this object arrived: its problem is gone."""
        if self.problems.pop(object_key(room, name), None) is None:
            return False
        self.version += 1
        return True

    def resolve_reason(self, reason: str) -> None:
        keys = [k for k, p in self.problems.items() if p.reason == reason]
        for key in keys:
            del self.problems[key]
        if keys:
            self.version += 1

    def expire(self, now: float) -> bool:
        old = [k for k, p in self.problems.items() if now - p.last > self.max_age]
        for key in old:
            del self.problems[key]
        if old:
            self.version += 1
        return bool(old)

    def _trim(self) -> None:
        while len(self.problems) > self.max_problems:
            oldest = min(self.problems.values(), key=lambda p: p.last)
            del self.problems[oldest.key]

    def signature(self) -> tuple[tuple[str, str], ...]:
        """Objects and reasons: changes only when an object or a reason changes, not for repeated lines."""
        return tuple(sorted((p.key, p.reason) for p in self.problems.values()))

    def __len__(self) -> int:
        return len(self.problems)

    def as_list(self, language: str = "en") -> list[dict[str, Any]]:
        """Newest first, with reason text and solution in the language of Home Assistant (de or en)."""
        lang = "de" if language.casefold().startswith("de") else "en"
        out = []
        for p in sorted(self.problems.values(), key=lambda p: p.last, reverse=True):
            values = {"room": p.parts.room, "name": p.parts.name, "code": p.parts.code, "limit": p.detail, "sender": p.detail}
            out.append(
                {
                    "object": p.parts.obj,
                    "room": p.parts.room,
                    "name": p.parts.name,
                    "code": p.parts.code,
                    "reason": p.reason,
                    "reason_text": REASON_TEXT[lang].get(p.reason, p.reason),
                    "solution": HINTS[lang].get(p.reason, "").format(**values),
                    "count": p.count,
                    "last_line": p.line,
                    "last_seen": p.last,
                }
            )
        return out

    def summary(self, language: str = "en", limit: int = 10) -> str:
        """Markdown list for the Repairs issue."""
        rows = []
        for item in self.as_list(language)[:limit]:
            label = " · ".join(x for x in (item["room"], item["name"], item["code"]) if x) or item["object"] or "–"
            rows.append(f"- **{md(label)}**: {md(item['reason_text'])}. {md(item['solution'])}")
        more = len(self.problems) - limit
        if more > 0:
            rows.append(f"- … (+{more})")
        return "\n".join(rows)
