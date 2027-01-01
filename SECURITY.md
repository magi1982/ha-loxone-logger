# Security policy

## Reporting a vulnerability
Please **do not open a public issue**. Use GitHub's private vulnerability reporting (Security → Report a vulnerability) on this repository.

## Design principles
- **Local only.** The integration listens on one UDP port on one address of Home Assistant (default: the main address). No cloud, no telemetry, no outgoing connections.
- **Read only.** It only receives values. It never sends commands to the Miniserver.
- **No secrets.** The integration needs no password, token or key.
- **Strict input validation.** Every datagram is size-limited (4 KB, 32 lines). Room, name and code must match allow-lists. Values are parsed as numbers or as short text (max. 255 characters). Nothing is ever executed.
- **Sender filter.** You can accept datagrams from one IP address only (recommended: the Miniserver). While the filter is empty, a Repairs message suggests the sender (option).
- **No listening on all interfaces by default.** *All interfaces* is an option that you must select.
- **Resource limits.** The number of entities is capped (default 1000). Unknown senders and broken lines are counted, not stored.
- **No dependencies.** The logic uses the Python standard library only.

## Threat model (short)
| Threat | Mitigation |
|---|---|
| A device in the LAN sends fake values | Sender IP filter (with a Repairs hint while it is empty); values are read only and never trigger actions by themselves |
| A device in another network of the HA host (VLAN, second interface) sends values | Receiver listens on one address only (default) |
| Flood of new names creates thousands of entities | Entity cap; option "confirm new values first" |
| Malformed or huge datagrams | Size and line limits, allow-list validation, broken lines are discarded |
| Private data in the repository | Examples use invented names; captures are git-ignored; secret scan in CI |

UDP has no authentication. Use the sender filter and keep the port closed to the internet.

## Updates

Known gaps in packages: critical and high within 7 days, all others within 30 days. A weekly check looks for them.
Every scanner must first find a planted error (`.github/scripts/security_check.py`). If it does not, the check is red.
