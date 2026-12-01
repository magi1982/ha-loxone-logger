"""Map Loxone abbreviations (`Mo`, `Br`, `Lc` …) to Home Assistant entity types.

Values are plain strings that match the Home Assistant enums, so this module needs no Home Assistant import.
Extend `CODES` when you need more abbreviations; unknown codes fall back to a plain sensor.
"""

from __future__ import annotations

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
    "pos": Spec(SENSOR, None, "%", "measurement"),
    "slat": Spec(SENSOR, None, "%", "measurement"),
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
}

# Explicit light kinds: `Lc.sw`, `Lc.dim`, `Lc.rgb`, `Lc.tw`
LIGHT_SUFFIXES = {"sw": "switch", "dim": "dimmer", "rgb": "rgb", "tw": "tw"}

# Unknown code, but Loxone wrote a unit after the number: choose the device class from the unit.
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
    "ppm": Spec(SENSOR, None, "ppm", "measurement"),
}

FALLBACK = Spec(SENSOR, known=False)


def lookup(code: str, unit: str | None = None) -> tuple[Spec, str | None]:
    """Return (spec, light kind hint). `LS.P` is tried as a whole first, then as `P`."""
    low = code.casefold()
    parts = low.split(".")
    if parts[0] == "lc":
        return CODES["lc"], LIGHT_SUFFIXES.get(parts[1]) if len(parts) > 1 else None
    spec = CODES.get(low) or (CODES.get(parts[-1]) if len(parts) > 1 and parts[-1] != "lc" else None)
    by_unit = UNIT_SPECS.get(unit.casefold()) if unit else None
    if spec is None:
        return by_unit or FALLBACK, None
    if by_unit is not None and spec.platform == SENSOR and spec.device_class is None:
        return by_unit, None  # e.g. AI with "°C" → temperature
    return spec, None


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
