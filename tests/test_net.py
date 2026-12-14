"""Receiver address and sender filter (example addresses from the documentation ranges only)."""

import ast
import re
from pathlib import Path

from logic import net

COMP = Path(__file__).resolve().parent.parent / "custom_components" / "loxone_logger"

ADAPTERS = [
    {"name": "lo", "enabled": True, "ipv4": [{"address": "127.0.0.1", "network_prefix": 8}]},
    {"name": "eth0", "enabled": True, "ipv4": [{"address": "192.0.2.20", "network_prefix": 24}]},
    {
        "name": "vlan30",
        "enabled": True,
        "ipv4": [{"address": "198.51.100.5", "network_prefix": 24}, {"address": "169.254.1.1", "network_prefix": 16}],
    },
    {"name": "wlan0", "enabled": False, "ipv4": [{"address": "203.0.113.9", "network_prefix": 24}]},
    {"name": "eth1", "enabled": True, "ipv4": [{"address": "192.0.2.20", "network_prefix": 24}, {"address": "not an ip"}]},
    {"name": "eth2", "enabled": True, "ipv6": [{"address": "2001:db8::1"}]},
]


def test_adapter_addresses_skip_loopback_link_local_disabled_and_duplicates():
    assert net.adapter_addresses(ADAPTERS) == ["192.0.2.20", "198.51.100.5"]
    assert net.adapter_addresses([]) == []


def test_choices_start_with_auto_and_end_with_all_interfaces():
    own = ["192.0.2.20", "198.51.100.5"]
    assert net.listen_choices(own) == [net.LISTEN_AUTO, *own, net.ANY_IPV4]
    # an address that is gone now stays selectable, so the options dialog still opens
    assert net.listen_choices(own, "203.0.113.9") == [net.LISTEN_AUTO, *own, "203.0.113.9", net.ANY_IPV4]
    assert net.listen_choices([], net.ANY_IPV4) == [net.LISTEN_AUTO, net.ANY_IPV4]


def test_check_listen_accepts_only_listed_values():
    choices = net.listen_choices(["192.0.2.20"])
    assert net.check_listen("auto", choices) == net.LISTEN_AUTO
    assert net.check_listen(" 192.0.2.20 ", choices) == "192.0.2.20"
    assert net.check_listen(net.ANY_IPV4, choices) == net.ANY_IPV4
    assert net.check_listen("198.51.100.5", choices) is None  # not an own address
    assert net.check_listen("2001:db8::1", choices) is None
    assert net.check_listen("192.0.2.20; rm -rf /", choices) is None
    assert net.check_listen(None, choices) is None
    assert net.check_listen("", choices) is None


def test_resolve_listen():
    own = ["192.0.2.20", "198.51.100.5"]
    assert net.resolve_listen("auto", "198.51.100.5", own) == "198.51.100.5"
    assert net.resolve_listen("auto", None, own) == "192.0.2.20"
    assert net.resolve_listen("auto", "127.0.0.1", own) == "192.0.2.20"  # loopback is never the main address
    assert net.resolve_listen("auto", "127.0.0.1", []) is None
    assert net.resolve_listen("192.0.2.20", None, []) == "192.0.2.20"
    assert net.resolve_listen(net.ANY_IPV4, None, []) == net.ANY_IPV4  # only when the user selected it


def test_open_reasons():
    assert net.open_reasons("auto", "192.0.2.10") == []
    assert net.open_reasons("192.0.2.20", "") == [net.OPEN_NO_SENDER]
    assert net.open_reasons(net.ANY_IPV4, "192.0.2.10") == [net.OPEN_ALL_INTERFACES]
    assert net.open_reasons(net.ANY_IPV4, "") == [net.OPEN_NO_SENDER, net.OPEN_ALL_INTERFACES]


def test_sender_log_suggests_the_busiest_sender_and_is_capped():
    log = net.SenderLog(limit=3)
    assert log.suggestion() == ""
    for sender in ["192.0.2.10", "192.0.2.10", "192.0.2.11"]:
        log.add(sender)
    assert log.suggestion() == "192.0.2.10"
    for i in range(100):  # flood with spoofed addresses
        log.add(f"198.51.100.{i}")
    assert len(log) == 3
    log.add("192.0.2.10")
    assert log.counts["192.0.2.10"] == 3


def test_new_receivers_do_not_listen_on_all_interfaces():
    """CodeQL py/bind-socket-all-network-interfaces: no fixed 0.0.0.0 in a bind, and "auto" is the default."""
    consts = (COMP / "const.py").read_text(encoding="utf-8")
    assert re.search(r'OPT_LISTEN:\s*"auto"', consts)
    assert re.search(r"OPT_OPEN_HINT:\s*True", consts)
    for name in ("hub.py", "config_flow.py"):
        src = (COMP / name).read_text(encoding="utf-8")
        assert "0.0.0.0" not in src, name  # noqa: S104
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("bind", "create_datagram_endpoint"):
                assert not any(isinstance(c, ast.Constant) and c.value in ("", "0.0.0.0") for c in ast.walk(node)), name  # noqa: S104


def test_receiver_hint_has_a_fix_flow():
    repairs = (COMP / "repairs.py").read_text(encoding="utf-8")
    assert 'kind == "open_receiver"' in repairs
    hub = (COMP / "hub.py").read_text(encoding="utf-8")
    assert '"kind": "open_receiver"' in hub and 'translation_key="open_receiver"' in hub


def test_rate_limit_token_bucket():
    limit = net.RateLimit(rate=10.0, burst=5)
    assert [limit.allow(0.0) for _ in range(7)] == [True] * 5 + [False] * 2  # burst, then drop
    assert limit.allow(0.05) is False  # half a token
    assert limit.allow(0.1) is True  # one token back after 0.1 s
    assert sum(limit.allow(100.0) for _ in range(20)) == 5  # never more than the burst
    assert limit.allow(50.0) is False  # a clock that goes back gives no tokens


def test_rate_limit_defaults():
    assert net.MAX_RATE == 200.0 and net.MAX_BURST >= net.MAX_RATE
    limit = net.RateLimit()
    assert sum(limit.allow(0.0) for _ in range(1000)) == net.MAX_BURST


def test_sender_throttle_once_per_minute():
    throttle = net.SenderThrottle(interval=60.0)
    assert throttle.allow("198.51.100.7", 0.0)
    assert not throttle.allow("198.51.100.7", 30.0)
    assert throttle.allow("198.51.100.8", 30.0)  # another sender has its own minute
    assert throttle.allow("198.51.100.7", 60.0)


def test_sender_throttle_memory_is_limited():
    throttle = net.SenderThrottle(interval=60.0, limit=3)
    for i in range(10):
        assert throttle.allow(f"198.51.100.{i}", float(i))
    assert len(throttle.last) == 3
