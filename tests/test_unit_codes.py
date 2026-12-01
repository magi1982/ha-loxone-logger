"""A unit as code (`HA;Bad;CO2;ppm;<v>`) and the CO2 code (0.2.4)."""

from __future__ import annotations

import pytest

from logic import codes, lineparser


@pytest.mark.parametrize(
    ("code", "device_class", "unit", "state_class"),
    [
        ("ppm", "carbon_dioxide", "ppm", "measurement"),
        ("PPM", "carbon_dioxide", "ppm", "measurement"),
        ("kW", "power", "kW", "measurement"),
        ("W", "power", "W", "measurement"),
        ("kWh", "energy", "kWh", "total_increasing"),
        ("Wh", "energy", "Wh", "total_increasing"),
        ("°C", "temperature", "°C", "measurement"),
        ("V", "voltage", "V", "measurement"),
        ("A", "current", "A", "measurement"),
        ("%", None, "%", "measurement"),
    ],
)
def test_unit_as_code(code, device_class, unit, state_class):
    spec, hint = codes.lookup(code)
    assert hint is None
    assert spec.known
    assert spec.platform == codes.SENSOR
    assert spec.device_class == device_class
    assert spec.unit == unit
    assert spec.state_class == state_class


def test_co2_code():
    spec, _ = codes.lookup("CO2")
    assert (spec.device_class, spec.unit, spec.state_class) == ("carbon_dioxide", "ppm", "measurement")


def test_ppm_after_number_is_co2():
    spec, _ = codes.lookup("AI", "ppm")
    assert spec.device_class == "carbon_dioxide"
    assert spec.unit == "ppm"


def test_unit_code_wins_over_unit_after_number():
    spec, _ = codes.lookup("kWh", "W")
    assert spec.device_class == "energy"


def test_real_codes_are_unchanged():
    assert codes.lookup("Mo")[0].platform == codes.BINARY
    assert codes.lookup("Br")[0].device_class == "illuminance"
    assert not codes.lookup("Zz")[0].known


def test_line_with_ppm_code_is_known():
    rec = lineparser.parse_datagram(b"2026-01-01 12:00:00;Object;HA;Bath;CO2;ppm;446", "HA")[0]
    assert rec.code == "ppm"
    assert rec.number == 446
    spec, _ = codes.lookup(rec.code, rec.unit)
    assert spec.known
    assert spec.device_class == "carbon_dioxide"


@pytest.mark.parametrize("code", ["°C", "°c", "%", "ppm", "kWh", "W", "lx"])
def test_unit_codes_pass_the_parser(code):
    rec = lineparser.parse_line(f"2026-01-01 12:00:00;Object;HA;Tech;Supply;{code};19.4", "HA")
    assert isinstance(rec, lineparser.Record), rec
    assert rec.code == code
    assert rec.number == 19.4
    assert codes.lookup(rec.code, rec.unit)[0].known


@pytest.mark.parametrize("code", ["°X", "%%", "k/h", "ä", "1A"])
def test_other_odd_codes_are_still_rejected(code):
    rec = lineparser.parse_line(f"HA;Room;Name;{code};1", "HA")
    assert isinstance(rec, lineparser.Rejected)
    assert rec.reason == "bad_code"


def test_unit_after_number_with_slash_and_superscript():
    rec = lineparser.parse_line("HA;Central;Abs_humidity;AI;9.25g/m³", "HA")
    assert isinstance(rec, lineparser.Record)
    assert (rec.number, rec.unit) == (9.25, "g/m³")
