"""Map Loxone abbreviations (`Mo`, `Br`, `Lc` …) to Home Assistant entity types.

Values are plain strings that match the Home Assistant enums, so this module needs no Home Assistant import.
Extend `CODES` when you need more abbreviations; unknown codes fall back to a plain sensor.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

BINARY = "binary_sensor"
SENSOR = "sensor"
LIGHT = "light"  # phase 1: shown as a read-only sensor with light attributes


@dataclass(frozen=True)
class Spec:
    platform: str
    device_class: str | None = None
    unit: str | None = None
    state_class: str | None = None
    known: bool = True
    # value 0, 1, 2 … → state key (translated in translations/*.json under `translation_key`)
    states: tuple[str, ...] | None = None
    translation_key: str | None = None
    text: bool = False  # the value is free text: keep `;`, never read it as a number, allow empty text
    impulse: str | None = None  # a short pulse: every value ≠ 0 is one event of this type
    partner: str | None = None  # code (last part) of a text value in the same room that names the user of the pulse
    armed: bool = False  # add a binary sensor "armed" (value > 0)
    fraction: bool = False  # Loxone sends 0…1 (blinds, gates): show it as 0…100 %


ALARM_STATES = ("disarmed", "armed_with_motion", "armed_without_motion")


# Keys are case-insensitive. Source: Loxone block inputs/outputs and hardware types.
CODES: dict[str, Spec] = {
    # presence and motion
    "mo": Spec(BINARY, "motion"),
    "p": Spec(BINARY, "occupancy"),
    # brightness (lux) – Lichtsteuerung/Konstantlicht input "Br"
    "br": Spec(SENSOR, "illuminance", "lx", "measurement"),
    # window/door contact – Automatikbeschattung input "Dwc"
    "dwc": Spec(BINARY, "window"),
    # wind alarm – Automatikbeschattung input "Wa"
    "wa": Spec(BINARY, "safety"),
    # shading position and slats in %
    "pos": Spec(SENSOR, None, "%", "measurement", fraction=True),
    "slat": Spec(SENSOR, None, "%", "measurement", fraction=True),
    # number of active lights – Licht Zentral output "Na"
    "na": Spec(SENSOR, None, None, "measurement"),
    # hardware types: digital in/out, analog in/out
    "di": Spec(BINARY),
    "dq": Spec(BINARY),
    "q": Spec(BINARY),
    "ai": Spec(SENSOR, None, None, "measurement"),
    "aq": Spec(SENSOR, None, None, "measurement"),
    # light circuit – Lichtsteuerung output "Lc1…Lc18"
    "lc": Spec(LIGHT),
    # free text – any text output; `XY.TXT` also works (the last part is used)
    "txt": Spec(SENSOR, text=True),
    # burglar alarm (Alarmanlage) output "S": 0 disarmed, 1 armed with motion sensors, 2 armed without
    "al.s": Spec(SENSOR, "enum", states=ALARM_STATES, translation_key="alarm_status", armed=True),
    # NFC Code Touch outputs
    "nfc.ula": Spec(SENSOR, text=True),  # user of last authorization (tag, code or user name)
    "nfc.as": Spec(BINARY, impulse="access_granted", partner="ula"),  # authentication successful
    "nfc.ad": Spec(BINARY, impulse="access_denied"),  # authentication denied
    "nfc.bell": Spec(BINARY, impulse="doorbell"),  # doorbell
    # air quality
    "co2": Spec(SENSOR, "carbon_dioxide", "ppm", "measurement"),
}

# Explicit light kinds: `Lc.sw`, `Lc.dim`, `Lc.rgb`, `Lc.tw`
LIGHT_SUFFIXES = {"sw": "switch", "dim": "dimmer", "rgb": "rgb", "tw": "tw"}

# A unit as code (`HA;Bad;CO2;ppm;<v>`) or a unit that Loxone wrote after the number: choose the device class
# from the unit.
UNIT_SPECS: dict[str, Spec] = {
    "°c": Spec(SENSOR, "temperature", "°C", "measurement"),
    "°f": Spec(SENSOR, "temperature", "°F", "measurement"),
    "%": Spec(SENSOR, None, "%", "measurement"),
    "lx": Spec(SENSOR, "illuminance", "lx", "measurement"),
    "w": Spec(SENSOR, "power", "W", "measurement"),
    "kw": Spec(SENSOR, "power", "kW", "measurement"),
    "wh": Spec(SENSOR, "energy", "Wh", "total_increasing"),
    "kwh": Spec(SENSOR, "energy", "kWh", "total_increasing"),
    "v": Spec(SENSOR, "voltage", "V", "measurement"),
    "a": Spec(SENSOR, "current", "A", "measurement"),
    "ppm": Spec(SENSOR, "carbon_dioxide", "ppm", "measurement"),
}

FALLBACK = Spec(SENSOR, known=False)


def lookup(code: str, unit: str | None = None) -> tuple[Spec, str | None]:
    """Return (spec, light kind hint). `LS.P` is tried as a whole first, then as `P`."""
    low = code.casefold()
    parts = low.split(".")
    if parts[0] == "lc":
        return CODES["lc"], LIGHT_SUFFIXES.get(parts[1]) if len(parts) > 1 else None
    spec = CODES.get(low) or (CODES.get(parts[-1]) if len(parts) > 1 and parts[-1] != "lc" else None)
    if spec is None:
        spec = UNIT_SPECS.get(low)  # the code is a unit: `ppm`, `kW`, `kWh`, `°C` …
    by_unit = UNIT_SPECS.get(unit.casefold()) if unit else None
    if spec is None:
        return by_unit or FALLBACK, None
    if by_unit is not None and spec.platform == SENSOR and spec.device_class is None:
        return by_unit, None  # e.g. AI with "°C" → temperature
    return spec, None


def shown_number(spec: Spec, number: int | float | None) -> int | float | None:
    """The number that Home Assistant shows. A position 0…1 becomes 0…100 %.

    Values above 1 are already percent (someone sent 0…100): they stay as they are.
    """
    if number is None or not spec.fraction or not math.isfinite(number) or abs(number) > 1:
        return number
    return round(number * 100, 4)


def is_text(code: str) -> bool:
    """True when the code carries free text (see `Spec.text`)."""
    return lookup(code)[0].text


def code_base(code: str) -> str:
    """Last part of a code in lower case: `NFC.Ula` → `ula`."""
    return code.casefold().split(".")[-1]


def state_of(spec: Spec, number: int | float | None) -> str | None:
    """Translate a number into a state key of `spec.states`. None when the value is not a known state."""
    if spec.states is None or number is None or not math.isfinite(number) or number != int(number):
        return None
    index = int(number)
    return spec.states[index] if 0 <= index < len(spec.states) else None


_TRUE_TEXT = {"on", "ein", "an", "true", "yes", "ja", "open", "offen", "auf"}


def is_on(number: int | float | None, text: str | None) -> bool | None:
    """Binary state of a value: number ≠ 0 is on; a few words are understood. None = unknown."""
    if number is not None:
        return number != 0
    if text is None:
        return None
    word = text.strip().casefold()
    if word in _TRUE_TEXT:
        return True
    if word in {"off", "aus", "false", "no", "nein", "closed", "zu", "geschlossen"}:
        return False
    return None
