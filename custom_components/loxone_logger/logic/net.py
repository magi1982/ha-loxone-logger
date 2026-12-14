"""Receiver address and sender filter: choices, checks and the "open receiver" hint. No Home Assistant imports."""

from __future__ import annotations

import ipaddress
from collections import Counter
from collections.abc import Iterable, Mapping
from typing import Any

# Values of the option "listen address"
LISTEN_AUTO = "auto"  # the main address of Home Assistant, found again at every start (default)
ANY_IPV4 = "0.0.0.0"  # noqa: S104  # nosec B104 – only an option value that the user must select; never the default

OPEN_NO_SENDER = "no_sender_filter"
OPEN_ALL_INTERFACES = "all_interfaces"

MAX_SENDERS = 8  # distinct senders that we remember (a flood with spoofed addresses must not grow memory)
MAX_RATE = 200.0  # datagrams per second that we parse; more are dropped and only counted
MAX_BURST = 400  # datagrams that may arrive at once after a quiet time
SENDER_PROBLEM_INTERVAL = 60.0  # seconds: at most one new problem per foreign sender in this time
MAX_THROTTLED_SENDERS = 256  # foreign senders that the throttle remembers


def _usable(value: Any) -> str | None:
    """The IPv4 address as text, or None for invalid, loopback, link-local and 0.0.0.0."""
    try:
        ip = ipaddress.IPv4Address(str(value or "").strip())
    except ValueError:
        return None
    if ip.is_loopback or ip.is_link_local or ip.is_unspecified:
        return None
    return str(ip)


def adapter_addresses(adapters: Iterable[Mapping[str, Any]]) -> list[str]:
    """IPv4 addresses of the enabled network adapters of Home Assistant, in order, without duplicates.

    `adapters` has the form of `homeassistant.components.network.async_get_adapters`.
    Loopback and link-local addresses are left out: Loxone cannot send to them.
    """
    out: list[str] = []
    for adapter in adapters:
        if not adapter.get("enabled", True):
            continue
        for item in adapter.get("ipv4") or []:
            ip = _usable(item.get("address"))
            if ip and ip not in out:
                out.append(ip)
    return out


def listen_choices(addresses: Iterable[str], current: str = "") -> list[str]:
    """Values for the selector: automatic, the own addresses, the current value (if it is gone now), all interfaces."""
    out = [LISTEN_AUTO]
    out += [a for a in addresses if a not in (LISTEN_AUTO, ANY_IPV4)]
    if current and current not in out and current != ANY_IPV4:
        out.append(current)
    out.append(ANY_IPV4)
    return out


def check_listen(value: Any, allowed: Iterable[str]) -> str | None:
    """Return the cleaned value, or None when it is not one of `allowed`."""
    text = str(value or "").strip()
    allowed = set(allowed)
    if text == LISTEN_AUTO and LISTEN_AUTO in allowed:
        return LISTEN_AUTO
    try:
        ip = str(ipaddress.IPv4Address(text))
    except ValueError:
        return None
    return ip if ip in allowed else None


def resolve_listen(value: str, primary: str | None, addresses: Iterable[str] = ()) -> str | None:
    """The address to bind for the option value. None when "auto" finds no usable address.

    "auto" takes the main address of Home Assistant, else the first own address.
    """
    if value and value != LISTEN_AUTO:
        return value
    main = _usable(primary)
    if main:
        return main
    for address in addresses:
        if _usable(address):
            return address
    return None


def open_reasons(listen: str, source: str) -> list[str]:
    """Why the receiver accepts more than needed. Empty list: it is limited."""
    reasons = []
    if not source:
        reasons.append(OPEN_NO_SENDER)
    if listen == ANY_IPV4:
        reasons.append(OPEN_ALL_INTERFACES)
    return reasons


class SenderLog:
    """Counts the IP addresses that sent datagrams, for the suggestion "accept only this sender"."""

    def __init__(self, limit: int = MAX_SENDERS) -> None:
        self.limit = limit
        self.counts: Counter[str] = Counter()

    def add(self, sender: str) -> None:
        if sender in self.counts or len(self.counts) < self.limit:
            self.counts[sender] += 1

    def suggestion(self) -> str:
        """The sender with the most datagrams ("" when none arrived)."""
        if not self.counts:
            return ""
        return self.counts.most_common(1)[0][0]

    def __len__(self) -> int:
        return len(self.counts)


class RateLimit:
    """Token bucket: at most `rate` datagrams per second on average, `burst` at once."""

    def __init__(self, rate: float = MAX_RATE, burst: int = MAX_BURST) -> None:
        self.rate = rate
        self.burst = float(burst)
        self.tokens = float(burst)
        self.stamp: float | None = None

    def allow(self, now: float) -> bool:
        if self.stamp is not None and now > self.stamp:
            self.tokens = min(self.burst, self.tokens + (now - self.stamp) * self.rate)
        self.stamp = now if self.stamp is None else max(self.stamp, now)
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False


class SenderThrottle:
    """At most one problem per sender and `interval`. The memory stays small also with spoofed senders."""

    def __init__(self, interval: float = SENDER_PROBLEM_INTERVAL, limit: int = MAX_THROTTLED_SENDERS) -> None:
        self.interval = interval
        self.limit = limit
        self.last: dict[str, float] = {}

    def allow(self, sender: str, now: float) -> bool:
        last = self.last.get(sender)
        if last is not None and now - last < self.interval:
            return False
        if sender not in self.last and len(self.last) >= self.limit:
            for key in [k for k, t in self.last.items() if now - t >= self.interval]:
                del self.last[key]
            if len(self.last) >= self.limit:
                del self.last[min(self.last, key=self.last.__getitem__)]
        self.last[sender] = now
        return True
