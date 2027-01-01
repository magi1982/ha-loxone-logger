"""Problem list: which Loxone objects send lines that we do not take, and why (0.2.5)."""

from __future__ import annotations

from logic import problems
from logic.lineparser import Rejected, parse_line
from logic.problems import MAX_AGE, ProblemLog, split_line


def reject(line):
    result = parse_line(line, "HA")
    assert isinstance(result, Rejected)
    return result


def test_split_line_reads_object_room_name_code():
    parts = split_line("2026-01-01 12:00:00;Hall motion;HA;Hall;Motion;M o;1", "HA")
    assert parts == problems.Parts("Hall motion", "Hall", "Motion", "M o")


def test_split_line_ignores_prefix_inside_a_word_and_handles_short_lines():
    assert split_line("CHA;x;y", "HA") == problems.Parts("", "", "", "")
    assert split_line("Obj;HA;Hall", "HA") == problems.Parts("Obj", "Hall", "", "")


def test_one_problem_per_object_counts_and_newest_first():
    log = ProblemLog()
    bad = reject("2026-01-01 12:00:00;Supply air;HA;Tech;Supply air;°X;19")
    log.add(bad.reason, split_line(bad.line, "HA"), bad.line, 10.0)
    log.add(bad.reason, split_line(bad.line, "HA"), bad.line, 20.0)
    other = reject("HA;Bath;Humidity;AI")
    log.add(other.reason, split_line(other.line, "HA"), other.line, 30.0)
    rows = log.as_list("de")
    assert [r["room"] for r in rows] == ["Bath", "Tech"]
    assert rows[1]["count"] == 2 and rows[1]["reason"] == "bad_name"  # "Supply air" has a space
    assert "Leerzeichen" in rows[1]["solution"]
    assert rows[0]["reason"] == "too_few_fields" and "HA;Raum;Name;Kürzel;<v>" in rows[0]["solution"]


def test_english_and_placeholders():
    log = ProblemLog()
    log.add(problems.UNKNOWN_CODE, problems.Parts("", "Bath", "Humidity", "RF"), "Bath;Humidity;RF;45", 1.0)
    row = log.as_list("en")[0]
    assert row["reason_text"].startswith("Unknown code")
    assert "“RF”" in row["solution"]


def test_good_line_resolves_and_expiry():
    log = ProblemLog()
    log.add("bad_code", problems.Parts("", "Tech", "Supply", "°X"), "x", 0.0)
    log.add("bad_code", problems.Parts("", "Bath", "CO2", "pp"), "y", 0.0)
    v = log.version
    assert log.resolve("tech", "SUPPLY") and len(log) == 1 and log.version > v
    assert not log.resolve("tech", "supply")
    assert not log.expire(MAX_AGE)  # exactly one day: still there
    assert log.expire(MAX_AGE + 1) and len(log) == 0


def test_size_limit_drops_the_oldest():
    log = ProblemLog(max_problems=3)
    for i in range(5):
        log.add("bad_code", problems.Parts("", f"Room{i}", "X", "?"), "line", float(i))
    assert [r["room"] for r in log.as_list()] == ["Room4", "Room3", "Room2"]


def test_sender_and_limit_problems_without_object():
    log = ProblemLog()
    log.add(problems.IGNORED_SENDER, problems.Parts("", "", "", ""), "10.0.0.99", 1.0, detail="10.0.0.99")
    log.add(problems.LIMIT, problems.Parts("", "Hall", "Motion", "Mo"), "Hall;Motion;Mo;1", 2.0, detail="1000")
    text = log.summary("de")
    assert "10.0.0.99" in text and "1000" in text


def test_line_text_is_cleaned_and_shortened():
    log = ProblemLog()
    log.add("bad_code", problems.Parts("", "A", "B", "?"), "x\x00y" + "z" * 500, 1.0)
    line = log.as_list()[0]["last_line"]
    assert "\x00" not in line and len(line) <= problems.MAX_LINE


def test_summary_limits_rows():
    log = ProblemLog()
    for i in range(12):
        log.add("bad_code", problems.Parts("", f"R{i}", "N", "?"), "l", float(i))
    text = log.summary("en", limit=10)
    assert text.count("\n- ") == 10 and text.endswith("(+2)")


def test_summary_escapes_markdown_from_the_network():
    log = ProblemLog()
    log.add("bad_code", problems.Parts("", "[x](http://evil)", "<b>", "*"), "l", 1.0)
    text = log.summary("en")
    assert "](http" not in text.replace("\\](", "")
    assert "\\[x\\]\\(http:\u200b//evil\\)" in text and "\\<b\\>" in text


def test_signature_ignores_repeated_lines():
    log = ProblemLog()
    log.add("bad_code", problems.Parts("", "A", "B", "?"), "l", 1.0)
    sig = log.signature()
    log.add("bad_code", problems.Parts("", "A", "B", "?"), "l", 2.0)
    assert log.signature() == sig
    log.add("bad_room", problems.Parts("", "A", "B", "?"), "l", 3.0)
    assert log.signature() != sig


def test_addresses_are_no_links():
    from custom_components.loxone_logger.logic.problems import md

    for text in ("https://example.org/x", "www.example.org", "HTTP://example.org", "a@example.org"):
        out = md(text)
        assert "://" not in out and "www." not in out and "\u200b" in out
    assert md("Bad_1: °C") == "Bad\\_1: °C"
