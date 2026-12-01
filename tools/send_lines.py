#!/usr/bin/env python3
"""Send example logger lines to Home Assistant, as a Miniserver would (standard library only).

  python3 tools/send_lines.py <ha-ip> 7000 demo            # the demo set below
  python3 tools/send_lines.py <ha-ip> 7000 "HA;Office;Motion;Mo;1"

Note: if the option "accept only this sender" is set, Home Assistant ignores lines from this computer.
"""

from __future__ import annotations

import argparse
import socket
import time

# Example data only – invented rooms and names.
DEMO = [
    "HA;Office;Motion;Mo;1",
    "HA;Office;Lux;Br;312",
    "HA;Office;Spot;Lc;1",
    "HA;Office;Spot;Lc;45",
    "HA;Kitchen;Island;Lc;100100100",
    "HA;Kitchen;Island;Lc;47080054",
    "HA;Living;Ceiling;Lc;201002700",
    "HA;Living;Ceiling;Lc;200702700",
    "HA;Bath;Window;Dwc;1",
    "HA;Bath;Temp;AI;21,5°C",
    "HA;Garden;Pump;Q;1",
    "HA;Garden;Blind;Pos;35",
    "HA;Garden;Note;Zz;Hello",
    "Miniserver 12:00:00;Logger HA;HA;Hall;Door;Dwc;0",
    "HA;Office;Motion;Mo;0",
    "HA;Hall;Alarm_status;AL.S;1",
    "HA;Hall;Alarm_cause;TXT;Motion Hall; Zone 2",
    "HA;Entrance;Gate_Access_user;NFC.Ula;Tag A",
    "HA;Entrance;Gate_Access_ok;NFC.As;1",
    "HA;Entrance;Gate_Access_ok;NFC.As;0",
    "HA;Entrance;Gate_Bell;NFC.Bell;1",
    "HA;Entrance;Gate_Bell;NFC.Bell;0",
    "HA;Hall;Alarm_cause;TXT;",
    "HA;Hall;Alarm_status;AL.S;0",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("host")
    parser.add_argument("port", type=int)
    parser.add_argument("lines", nargs="+", help='"demo" or one or more lines')
    parser.add_argument("--pause", type=float, default=0.3, help="seconds between lines")
    args = parser.parse_args()
    lines = DEMO if args.lines == ["demo"] else args.lines
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        for line in lines:
            sock.sendto(line.encode("utf-8"), (args.host, args.port))
            print("sent:", line)
            time.sleep(args.pause)
    finally:
        sock.close()


if __name__ == "__main__":
    main()
