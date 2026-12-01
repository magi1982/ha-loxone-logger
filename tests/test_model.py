from logic import codes, lights
from logic.lineparser import parse_line
from logic.model import DAY, Model


def rec(line):
    return parse_line(line, "HA")


def test_new_update_and_learning():
    m = Model()
    o = m.observe(rec("HA;Office;Spot;Lc;1"), 100.0)
    assert o.action == "new" and o.entry.platform == codes.LIGHT and o.entry.light_kind == lights.SWITCH
    o = m.observe(rec("HA;Office;Spot;Lc;40"), 200.0)
    assert o.action == "update" and o.kind_changed and o.entry.light_kind == lights.DIMMER
    assert o.entry.last_seen == 200.0 and o.entry.first_seen == 100.0


def test_explicit_kind_and_removing_the_suffix():
    m = Model()
    o = m.observe(rec("HA;Office;Strip;Lc.rgb;100"), 1.0)
    assert o.entry.light_kind == lights.RGB and o.entry.light_fixed
    o = m.observe(rec("HA;Office;Strip;Lc;40"), 2.0)
    assert not o.entry.light_fixed and o.entry.light_kind == lights.DIMMER


def test_learning_can_be_switched_off():
    m = Model()
    o = m.observe(rec("HA;Office;Spot;Lc;40"), 1.0, learn_lights=False)
    assert o.entry.light_kind == lights.UNKNOWN


def test_platform_change_asks_for_replace():
    m = Model()
    m.observe(rec("HA;Office;X;AI;1"), 1.0)
    assert m.observe(rec("HA;Office;X;Mo;1"), 2.0).action == "replace"


def test_pending_and_adopt():
    m = Model()
    assert m.observe(rec("HA;Office;Motion;Mo;1"), 1.0, auto_adopt=False).action == "pending"
    assert m.observe(rec("HA;Office;Motion;Mo;0"), 2.0, auto_adopt=False).action == "pending"
    assert not m.entries and "office/motion" in m.pending
    assert [e.key for e in m.adopt(["office/motion", "missing"])] == ["office/motion"]
    assert m.observe(rec("HA;Office;Motion;Mo;1"), 3.0, auto_adopt=False).action == "update"


def test_limit():
    m = Model(limit=2)
    m.observe(rec("HA;A;One;Mo;1"), 1.0)
    m.observe(rec("HA;A;Two;Mo;1"), 1.0)
    assert m.observe(rec("HA;A;Three;Mo;1"), 1.0).action == "limit"
    assert len(m.entries) == 2


def test_orphans():
    m = Model()
    m.observe(rec("HA;A;Old;Mo;1"), 0.0)
    m.observe(rec("HA;A;Fresh;Mo;1"), 29 * DAY)
    assert [e.name for e in m.orphans(31 * DAY, 30)] == ["Old"]


def test_rename_candidates_and_rename():
    m = Model()
    m.observe(rec("HA;Office;Spot;Lc;50"), 0.0)
    m.observe(rec("HA;Office;Motion;Mo;1"), 0.0)
    m.observe(rec("HA;Hall;Other;Lc;50"), 0.0)  # other room and name → no candidate
    new = m.observe(rec("HA;Office;CeilingSpot;Lc;60"), 3600.0).entry
    assert m.rename_candidates(new) == []  # wait: the new value must arrive a few times first
    m.observe(rec("HA;Office;CeilingSpot;Lc;61"), 3700.0)
    new = m.observe(rec("HA;Office;CeilingSpot;Lc;62"), 3800.0).entry
    assert [e.name for e in m.rename_candidates(new)] == ["Spot"]
    moved = m.rename("office/spot", new.key)
    assert moved is not None and moved.key == "office/ceilingspot" and moved.first_seen == 0.0
    assert "office/spot" not in m.entries and len(m.entries) == 3


def test_no_rename_when_old_is_still_alive_or_too_old():
    m = Model()
    m.observe(rec("HA;Office;Spot;Lc;50"), 0.0)
    m.observe(rec("HA;Office;Spot;Lc;50"), 5000.0)  # still sends after the new one appeared
    for t in (3600.0, 3700.0, 3800.0):
        new = m.observe(rec("HA;Office;Spot2;Lc;60"), t).entry
    assert m.rename_candidates(new) == []
    m2 = Model()
    m2.observe(rec("HA;Office;Spot;Lc;50"), 0.0)
    for t in (8 * DAY, 8 * DAY + 1, 8 * DAY + 2):
        new = m2.observe(rec("HA;Office;Spot2;Lc;60"), t).entry
    assert m2.rename_candidates(new) == []


def test_no_rename_across_rooms():
    """Many rooms use the same name (Motion, CO2). A new room is never a rename of another room."""
    m = Model()
    m.observe(rec("HA;Living;CO2;ppm;600"), 0.0)
    m.observe(rec("HA;Hall;Motion;Mo;1"), 0.0)
    for t in (100.0, 200.0, 300.0):
        co2 = m.observe(rec("HA;Bath;CO2;ppm;450"), t).entry
        motion = m.observe(rec("HA;Cloakroom;Motion;Mo;1"), t).entry
    assert m.rename_candidates(co2) == []
    assert m.rename_candidates(motion) == []


def test_seen_counts_up_and_is_stored():
    m = Model()
    for t in range(5):
        e = m.observe(rec("HA;Office;Spot;Lc;50"), float(t)).entry
    assert e.seen == 3  # stops at the rename limit
    old_data = {**e.to_dict()}
    old_data.pop("seen")
    assert Model.from_dict({"entries": [old_data]}).entries["office/spot"].seen == 3  # stored before 0.2.5


def test_fixed_id_survives_renames():
    m = Model()
    m.observe(rec("HA;Office;Spot;Lc;50;#7"), 0.0)
    o = m.observe(rec("HA;Kitchen;Island;Lc;50;#7"), 1.0)
    assert o.action == "update" and o.entry.room == "Kitchen" and len(m.entries) == 1


def test_storage_roundtrip_and_broken_data():
    m = Model()
    m.observe(rec("HA;Office;Spot;Lc;100100100"), 1.0)
    m.observe(rec("HA;Office;Motion;Mo;1"), 1.0, auto_adopt=False)
    m2 = Model.from_dict(m.to_dict())
    assert m2.entries["office/spot"].light_kind == lights.RGB and "office/motion" in m2.pending
    broken = Model.from_dict({"entries": [{"key": "x"}, "nonsense", {**m.entries["office/spot"].to_dict(), "light_kind": "evil"}]})
    assert list(broken.entries) == ["office/spot"] and broken.entries["office/spot"].light_kind == lights.UNKNOWN
    assert Model.from_dict(None).entries == {}
