from logic.lineparser import (
    MAX_DATAGRAM,
    MAX_ECHO,
    MAX_LINES,
    Record,
    Rejected,
    clean_line,
    make_key,
    parse_datagram,
    parse_line,
    parse_value,
)

# Example data only – no real room names or logger lines.


def rec(line: str, prefix: str = "HA") -> Record:
    result = parse_line(line, prefix)
    assert isinstance(result, Record), result
    return result


def test_plain_line():
    r = rec("HA;Office;Motion;Mo;1")
    assert (r.room, r.name, r.code, r.number, r.text, r.key) == ("Office", "Motion", "Mo", 1, None, "office/motion")


def test_header_in_front_is_ignored():
    # syslog-like header as seen in the Loxone community; our record follows the logger name
    line = "<13>1 2026-12-01T06:33:38+01:00 192.0.2.10 Miniserver - - - Miniserver 33:38;Logger HA;HA;Kitchen;Island;Lc;100100100"
    r = rec(line)
    assert (r.room, r.name, r.number) == ("Kitchen", "Island", 100100100)


def test_header_with_space_before_prefix():
    assert rec("12:00:01 HA;Hall;Door;Dwc;0").number == 0


def test_prefix_inside_a_word_is_not_matched():
    assert parse_line("CHA;Office;Motion;Mo;1", "HA") is None
    assert parse_line("nothing for us", "HA") is None


def test_comma_decimal_and_unit():
    r = rec("HA;Bath;Temp;AI;21,5°C")
    assert r.number == 21.5 and r.unit == "°C"


def test_value_forms():
    assert parse_value("42") == (42, None, None)
    assert parse_value("-3.25") == (-3.25, None, None)
    assert parse_value("1e3") == (1000.0, None, None)
    assert parse_value("230 V") == (230, None, "V")
    assert parse_value("Enabled") == (None, "Enabled", None)


def test_big_integer_stays_exact():
    assert rec("HA;Office;Strip;Lc;1152932499723150336").number == 1152932499723150336


def test_fixed_id():
    r = rec("HA;Office;Spot;Lc;50;#17")
    assert r.fixed_id == "#17" and r.key == "#17"
    assert make_key("A", "B", "#X") == "#x"


def test_umlauts_allowed():
    r = rec("HA;Küche;Insel;Lc;10")
    assert r.room == "Küche" and r.key == "küche/insel"


def test_rejections():
    cases = {
        "HA;Office;Motion;Mo": "too_few_fields",
        "HA;Office;Motion;Mo;1;#1;x": "too_many_fields",
        "HA;Office;Motion;Mo;1;17": "bad_id",
        "HA;Off ice;Motion;Mo;1": "bad_room",
        "HA;Office;<script>;Mo;1": "bad_name",
        "HA;Office;Motion;1Mo;1": "bad_code",
        "HA;Office;Motion;Mo;": "empty_value",
        "HA;Office;Motion;Mo;" + "x" * 300: "value_too_long",
    }
    for line, reason in cases.items():
        result = parse_line(line, "HA")
        assert isinstance(result, Rejected) and result.reason == reason, (line, result)


def test_datagram_multi_line_and_limits():
    data = b"HA;A;One;Mo;1\r\nnoise\nHA;A;Two;Mo;0\x00"
    assert [r.name for r in parse_datagram(data, "HA")] == ["One", "Two"]
    many = "\n".join(f"HA;A;N{i};Mo;1" for i in range(MAX_LINES + 10)).encode()
    assert len(parse_datagram(many, "HA")) == MAX_LINES
    big = parse_datagram(b"x" * (MAX_DATAGRAM + 1), "HA")
    assert isinstance(big[0], Rejected) and big[0].reason == "datagram_too_long"


def test_cp1252_fallback():
    out = parse_datagram("HA;Küche;Insel;Lc;10".encode("cp1252"), "HA")
    assert isinstance(out[0], Record) and out[0].room == "Küche"


def test_other_prefix():
    assert rec("HA2;A;B;Mo;1", "HA2").name == "B"
    assert parse_line("HA;A;B;Mo;1", "HA2") is None


def test_logger_name_that_contains_the_prefix():
    # header ends with a logger called "HA" → the line contains "HA;" twice; our record is the last one
    assert rec("Miniserver 10:00;HA;HA;Office;Motion;Mo;1").name == "Motion"
    assert rec("Miniserver 10:00;Logger HA;HA;Office;Motion;Mo;0").number == 0


def test_rejected_line_has_no_control_characters():
    result = parse_line("HA;Office;Mo\x1b[2J;Mo;1\x07", "HA")
    assert isinstance(result, Rejected)
    assert not any(ord(c) < 32 or ord(c) == 127 for c in result.line)
    assert "HA;Office;Mo [2J;Mo;1" in result.line


def test_clean_line():
    assert clean_line("a\tb\x1bc\x7f") == "a b c"
    assert len(clean_line("x" * 1000)) == MAX_ECHO
    assert len(clean_line("x" * 1000, length=512)) == 512
