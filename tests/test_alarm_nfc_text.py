"""0.2.0: alarm status (AL.S), free text (TXT), NFC Code Touch (NFC.As/Ad/Bell/Ula). Example data only."""

from logic import codes
from logic.lineparser import Record, Rejected, parse_line, value_of
from logic.model import Model


def rec(line):
    return parse_line(line, "HA")


# ---------- alarm status


def test_alarm_status_spec():
    spec, _ = codes.lookup("AL.S")
    assert spec.platform == codes.SENSOR and spec.device_class == "enum" and spec.armed
    assert spec.states == ("disarmed", "armed_with_motion", "armed_without_motion")
    assert spec.translation_key == "alarm_status"


def test_alarm_status_values():
    spec, _ = codes.lookup("al.s")
    assert codes.state_of(spec, 0) == "disarmed"
    assert codes.state_of(spec, 1) == "armed_with_motion"
    assert codes.state_of(spec, 2.0) == "armed_without_motion"
    for bad in (3, -1, 1.5, None, float("inf"), float("nan")):
        assert codes.state_of(spec, bad) is None, bad


def test_alarm_line_with_loxone_header():
    r = rec("2026-01-01 12:00:00;Alarm;HA;Hall;Alarm_status;AL.S;2")
    assert isinstance(r, Record) and r.code == "AL.S" and r.number == 2


def test_plain_s_is_not_the_alarm():
    spec, _ = codes.lookup("S")
    assert spec.states is None and not spec.known


# ---------- free text


def test_text_keeps_semicolons_and_numbers_stay_text():
    r = rec("HA;Hall;Alarm_cause;TXT;Motion Hall; Zone 2")
    assert isinstance(r, Record)
    assert r.text == "Motion Hall; Zone 2" and r.number is None and r.unit is None
    r = rec("HA;Hall;Tag;TXT;17")
    assert r.text == "17" and r.number is None


def test_text_may_be_empty():
    r = rec("HA;Hall;Alarm_cause;TXT;")
    assert isinstance(r, Record) and r.raw == "" and r.text == ""


def test_text_with_fixed_id():
    r = rec("HA;Hall;Alarm_cause;TXT;Window open;#a7")
    assert r.text == "Window open" and r.fixed_id == "#a7" and r.key == "#a7"


def test_text_removes_control_characters_and_is_limited():
    r = rec("HA;Hall;Note;TXT;a\tb\x1bc")
    assert r.text == "abc"
    r = rec("HA;Hall;Note;TXT;" + "x" * 400)
    assert len(r.text) == 255


def test_text_suffix_on_other_block():
    assert codes.is_text("AL.TXT") and codes.is_text("NFC.Ula") and codes.is_text("txt")
    assert not codes.is_text("AI") and not codes.is_text("NFC.As")


def test_value_of_matches_the_parser():
    assert value_of("TXT", "21,5") == (None, "21,5", None)
    assert value_of("AI", "21,5") == (21.5, None, None)


def test_numbers_still_reject_extra_fields():
    assert isinstance(rec("HA;Hall;Temp;AI;1;2;3"), Rejected)


# ---------- NFC Code Touch


def test_nfc_specs():
    granted, _ = codes.lookup("NFC.As")
    assert granted.platform == codes.BINARY and granted.impulse == "access_granted" and granted.partner == "ula"
    assert codes.lookup("NFC.Ad")[0].impulse == "access_denied"
    assert codes.lookup("NFC.Bell")[0].impulse == "doorbell"
    user, _ = codes.lookup("NFC.Ula")
    assert user.platform == codes.SENSOR and user.text


def test_partner_picks_the_matching_code_touch():
    m = Model()
    for line in (
        "HA;Garage;Gate_Access_ok;NFC.As;1",
        "HA;Garage;Gate_Access_user;NFC.Ula;Tag A",
        "HA;Garage;Door_Access_ok;NFC.As;1",
        "HA;Garage;Door_Access_user;NFC.Ula;Code B",
        "HA;Hall;Access_user;NFC.Ula;Tag C",
    ):
        m.observe(rec(line), 1.0)
    gate = m.entries["garage/gate_access_ok"]
    door = m.entries["garage/door_access_ok"]
    assert m.partner(gate).last_raw == "Tag A"
    assert m.partner(door).last_raw == "Code B"


def test_partner_single_candidate_and_none():
    m = Model()
    m.observe(rec("HA;Hall;Entry_ok;NFC.As;1"), 1.0)
    assert m.partner(m.entries["hall/entry_ok"]) is None  # no user value yet
    m.observe(rec("HA;Hall;Who;NFC.Ula;Tag C"), 2.0)
    assert m.partner(m.entries["hall/entry_ok"]).name == "Who"
    m.observe(rec("HA;Hall;Bell;NFC.Bell;1"), 3.0)
    assert m.partner(m.entries["hall/bell"]) is None  # the doorbell has no partner
