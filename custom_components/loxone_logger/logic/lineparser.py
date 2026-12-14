"""Find and validate `PREFIX;room;name;code;value[;#id]` records in a Loxone logger datagram.

Loxone puts its own header in front of the text (time, Miniserver name, logger name). The exact header is not
documented, so the parser does not depend on it: it looks for the prefix token anywhere in the line.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import codes

MAX_DATAGRAM = 4096  # bytes; longer datagrams are rejected as a whole
MAX_LINES = 32  # lines per datagram; more lines are ignored
MAX_TEXT = 255  # characters of a text value (the Home Assistant state limit)
MAX_ECHO = 200  # characters of a rejected line that we keep for diagnostics

PREFIX_RE = re.compile(r"^[A-Za-z0-9]{1,8}$")
_NAME_RE = re.compile(r"^[^\W_][\w.\-]{0,63}$")  # room and name: letters/digits (umlauts allowed), . _ -
_CODE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,7}(\.[A-Za-z0-9]{1,8})?$")  # Loxone abbreviation, optional block prefix
_ID_RE = re.compile(r"^#[A-Za-z0-9_\-]{1,32}$")
_NUMBER_RE = re.compile(r"^([+-]?\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?)\s*([^\s\d;][^\s;]{0,7})?$")
_INT_RE = re.compile(r"^[+-]?\d+$")
_LINE_SPLIT_RE = re.compile(r"\r\n|\r|\n|\x00")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


@dataclass(frozen=True)
class Record:
    """One valid value from Loxone."""

    room: str
    name: str
    code: str
    raw: str  # value text exactly as received (stripped)
    number: int | float | None  # parsed number (int when the text is an integer), else None
    text: str | None  # value text when it is not a number
    unit: str | None  # unit that Loxone wrote after the number, e.g. "°C"
    fixed_id: str | None  # optional "#17"
    key: str  # stable identity: fixed id, else "room/name" (case-insensitive)


@dataclass(frozen=True)
class Rejected:
    """A line that contains the prefix but is not valid."""

    reason: str
    line: str


def make_key(room: str, name: str, fixed_id: str | None = None) -> str:
    """Return the identity of a value. A fixed id wins, so room and name can change."""
    if fixed_id:
        return fixed_id.casefold()
    return f"{room}/{name}".casefold()


def decode(data: bytes) -> str:
    """Decode a datagram. Loxone normally sends UTF-8; fall back to Windows-1252 for old firmware."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def _find_payloads(line: str, prefix: str) -> list[str]:
    """Return every text after `PREFIX;`, last one first.

    The prefix must start the line or follow a space or `;`. Our text always ends the line, so the last
    match is tried first. Earlier matches can come from the header, e.g. a logger named "Logger HA".
    """
    token = f"{prefix};"
    found = []
    idx = line.find(token)
    while idx >= 0:
        if idx == 0 or line[idx - 1] in " \t;":
            found.append(line[idx + len(token) :])
        idx = line.find(token, idx + 1)
    return found[::-1]


def parse_value(raw: str) -> tuple[int | float | None, str | None, str | None]:
    """Return (number, text, unit). Accepts `21.5`, `21,5`, `21,5°C`, `1e3`; anything else is text."""
    match = _NUMBER_RE.match(raw)
    if match:
        num_text = match.group(1).replace(",", ".")
        number: int | float = int(num_text) if _INT_RE.match(num_text) else float(num_text)
        return number, None, match.group(2)
    return None, raw[:MAX_TEXT], None


def clean_text(raw: str) -> str:
    """Text value: remove control characters and limit the length to the Home Assistant state limit."""
    return _CONTROL_RE.sub("", raw).strip()[:MAX_TEXT]


def clean_line(line: str, length: int = MAX_ECHO) -> str:
    """A line for logs and diagnostics: control characters become spaces, the length is limited."""
    return _CONTROL_RE.sub(" ", line).strip()[:length]


def value_of(code: str, raw: str) -> tuple[int | float | None, str | None, str | None]:
    """Like `parse_value`, but a text code (`TXT`, `NFC.Ula` …) always gives text, also when it looks like a number."""
    if codes.is_text(code):
        return None, clean_text(raw), None
    return parse_value(raw)


def parse_line(line: str, prefix: str) -> Record | Rejected | None:
    """Parse one line. None means: the line does not belong to us (no prefix)."""
    payloads = _find_payloads(line, prefix)
    if not payloads:
        return None
    echo = clean_line(line)
    first_error: Rejected | None = None
    for payload in payloads:
        result = _parse_payload(payload, echo)
        if isinstance(result, Record):
            return result
        first_error = first_error or result
    return first_error


def _parse_payload(payload: str, echo: str) -> Record | Rejected:
    fields = [f.strip() for f in payload.strip().split(";")]
    if len(fields) < 4:
        return Rejected("too_few_fields", echo)
    room, name, code = fields[0], fields[1], fields[2]
    if not _NAME_RE.match(room):
        return Rejected("bad_room", echo)
    if not _NAME_RE.match(name):
        return Rejected("bad_name", echo)
    if not _CODE_RE.match(code) and code.casefold() not in codes.UNIT_SPECS:
        return Rejected("bad_code", echo)  # a unit (`°C`, `%`, `ppm` …) is also a valid code
    fixed_id = None
    if codes.is_text(code):
        # Free text may contain ";" and may be empty (for example an alarm cause after the reset).
        rest = payload.strip().split(";")[3:]  # not stripped: keep the spaces inside the text
        if len(rest) > 1 and _ID_RE.match(rest[-1].strip()):
            fixed_id = rest.pop().strip()
        raw = clean_text(";".join(rest))
        return Record(room, name, code, raw, None, raw, None, fixed_id, make_key(room, name, fixed_id))
    if len(fields) > 5:
        return Rejected("too_many_fields", echo)
    if len(fields) == 5 and fields[4]:
        fixed_id = fields[4]
        if not _ID_RE.match(fixed_id):
            return Rejected("bad_id", echo)
    raw = fields[3]
    if not raw:
        return Rejected("empty_value", echo)
    if len(raw) > MAX_TEXT:
        return Rejected("value_too_long", echo)
    number, text, unit = parse_value(raw)
    return Record(room, name, code, raw, number, text, unit, fixed_id, make_key(room, name, fixed_id))


def parse_datagram(data: bytes, prefix: str) -> list[Record | Rejected]:
    """Parse a whole datagram. Lines without the prefix are skipped silently."""
    if len(data) > MAX_DATAGRAM:
        return [Rejected("datagram_too_long", "")]
    results: list[Record | Rejected] = []
    lines = [ln for ln in _LINE_SPLIT_RE.split(decode(data)) if ln.strip()]
    for line in lines[:MAX_LINES]:
        result = parse_line(line, prefix)
        if result is not None:
            results.append(result)
    return results
