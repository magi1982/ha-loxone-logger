"""0.2.7: positions 0…1 become percent; areas with & match (example names only)."""

from __future__ import annotations

import pytest

from logic import codes
from logic.model import area_key


@pytest.mark.parametrize(("raw", "shown"), [(0.0, 0.0), (0.5, 50.0), (1.0, 100.0), (0.29, 29.0), (0.333333, 33.3333)])
def test_position_fraction_becomes_percent(raw, shown):
    spec, _ = codes.lookup("Pos")
    assert codes.shown_number(spec, raw) == shown
    assert spec.unit == "%"


def test_slat_and_prefixed_codes_too():
    assert codes.shown_number(codes.lookup("Slat")[0], 0.25) == 25.0
    assert codes.shown_number(codes.lookup("Gate.Pos")[0], 0.5) == 50.0


def test_values_above_one_are_already_percent():
    spec, _ = codes.lookup("Pos")
    assert codes.shown_number(spec, 50) == 50
    assert codes.shown_number(spec, None) is None
    assert codes.shown_number(spec, float("nan")) != codes.shown_number(spec, 0.5)


def test_other_codes_are_not_scaled():
    assert codes.shown_number(codes.lookup("AI")[0], 0.5) == 0.5
    assert codes.shown_number(codes.lookup("%")[0], 0.5) == 0.5


def test_area_key_ignores_ampersand_spaces_and_umlauts():
    assert area_key("Office_Studio") == area_key("Office & Studio")
    assert area_key("Kitchen_Dining") == area_key("Kitchen + Dining")
    assert area_key("Kueche") == area_key("Küche")
    assert area_key("Bath_1") != area_key("Bath 2")
