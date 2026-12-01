"""Decode Loxone light values and learn the light kind from the values that arrive.

Formats of the Lichtsteuerung outputs (Loxone community, checked 2026-12):
- switch: 0 / 1
- dimmer: 0 … 100 (%)
- RGB: blue% · 1 000 000 + green% · 1000 + red%  (leading zeros drop: pure red 100 % = 100)
- tunable white / Lumitech: 200 000 000 + brightness% · 10 000 + Kelvin  (e.g. 201002700 = 100 %, 2700 K)

The kind only becomes more exact, never less: switch → dimmer → rgb / tw → color (rgb and tw both seen).
"""

from __future__ import annotations

from dataclasses import dataclass

UNKNOWN = "unknown"
SWITCH = "switch"
DIMMER = "dimmer"
RGB = "rgb"
TW = "tw"
COLOR = "color"  # Lumitech: sends rgb and tw values
RAW = "raw"  # values we cannot decode (e.g. a format we do not know yet)

KINDS = (UNKNOWN, SWITCH, DIMMER, RGB, TW, COLOR, RAW)

TW_BASE = 200_000_000
TW_MAX = TW_BASE + 100 * 10_000 + 9_999
RGB_MAX = 100_100_100


@dataclass(frozen=True)
class LightState:
    is_on: bool
    brightness: int | None  # 0 … 100 %
    rgb: tuple[int, int, int] | None  # each 0 … 100 %
    kelvin: int | None


def _as_int(value: float | int) -> int | None:
    if isinstance(value, float):
        if not value.is_integer():
            return None
        return int(value)
    return value


def _rgb_parts(value: int) -> tuple[int, int, int]:
    return value % 1000, (value // 1000) % 1000, value // 1_000_000


def classify(value: float | int) -> str | None:
    """What does one value tell us? None = nothing (0 says only 'off')."""
    if value == 0:
        return None
    if isinstance(value, float) and not value.is_integer():
        return DIMMER if 0 < value <= 100 else RAW
    v = _as_int(value)
    if v is None or v < 0:
        return RAW
    if v == 1:
        return SWITCH
    if v <= 100:
        return DIMMER
    if TW_BASE <= v <= TW_MAX:
        return TW
    if v <= RGB_MAX and all(part <= 100 for part in _rgb_parts(v)):
        return RGB
    return RAW


def learn(current: str, value: float | int) -> str:
    """Return the light kind after `value` arrived. The kind never becomes less exact."""
    evidence = classify(value)
    if current not in KINDS:
        current = UNKNOWN
    if evidence is None:
        return current
    if evidence == SWITCH:
        return SWITCH if current == UNKNOWN else current
    if evidence == DIMMER:
        return DIMMER if current in (UNKNOWN, SWITCH) else current
    if evidence == RGB:
        return COLOR if current in (TW, COLOR) else RGB
    if evidence == TW:
        return COLOR if current in (RGB, COLOR) else TW
    # RAW: keep a better kind; a dimmer or switch never sends such values
    return RAW if current in (UNKNOWN, SWITCH, DIMMER, RAW) else current


def decode(kind: str, value: float | int) -> LightState:
    """Turn a raw value into on/off, brightness, colour and Kelvin."""
    v = _as_int(value)
    if v is not None and TW_BASE <= v <= TW_MAX and kind != RAW:
        x = v - TW_BASE
        brightness = min(x // 10_000, 100)
        return LightState(brightness > 0, brightness, None, x % 10_000 or None)
    if kind in (RGB, COLOR) and v is not None and 0 <= v <= RGB_MAX:
        r, g, b = _rgb_parts(v)
        rgb = (min(r, 100), min(g, 100), min(b, 100))
        brightness = max(rgb)
        return LightState(brightness > 0, brightness, rgb if brightness else None, None)
    if kind == RAW:
        return LightState(value != 0, None, None, None)
    if kind == SWITCH:
        on = value != 0
        return LightState(on, 100 if on else 0, None, None)
    brightness = round(max(0.0, min(float(value), 100.0)))
    return LightState(value > 0, brightness, None, None)


def rgb_255(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    """Loxone percent (0 … 100) → Home Assistant colour (0 … 255)."""
    return tuple(round(c * 255 / 100) for c in rgb)  # type: ignore[return-value]
