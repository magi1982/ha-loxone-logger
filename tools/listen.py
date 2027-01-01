#!/usr/bin/env python3
"""Show the lines that a Loxone logger sends to this computer (standard library only).

Use it for the first test: set the logger address in Loxone Config to /dev/udp/<IP of this PC>/7000,
then run:  python3 tools/listen.py --port 7000
Every datagram is printed raw and parsed. Add --save captures/test.local.txt to keep a copy (git-ignored).
Before you share lines, replace real room names and IP addresses with example data.
"""

from __future__ import annotations

import argparse
import socket
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "custom_components" / "loxone_logger"))

from logic.lineparser import Record, Rejected, decode, parse_datagram  # noqa: E402


def describe(data: bytes, prefix: str) -> list[str]:
    out = [f"  raw   : {data!r}", f"  text  : {decode(data).rstrip()}"]
    results = parse_datagram(data, prefix)
    if not results:
        out.append(f"  parsed: (no '{prefix};' found)")
    for res in results:
        if isinstance(res, Record):
            out.append(f"  parsed: room={res.room} name={res.name} code={res.code} key={res.key}")
            out.append(f"          number={res.number} text={res.text} unit={res.unit}")
        elif isinstance(res, Rejected):
            out.append(f"  parsed: REJECTED ({res.reason})")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=7000)
    parser.add_argument("--prefix", default="HA")
    parser.add_argument("--bind", default="0.0.0.0", help="address to listen on (default: all)")  # nosec B104 – test tool, the user chooses the address
    parser.add_argument("--save", type=Path, help="append the output to this file")
    args = parser.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.bind, args.port))  # nosec B104 – test tool, the user chooses the address
    print(f"Listening on UDP {args.bind}:{args.port}, prefix '{args.prefix}'. Stop with Ctrl+C.")
    try:
        while True:
            data, addr = sock.recvfrom(8192)
            lines = [f"{datetime.now():%H:%M:%S} from {addr[0]}:{addr[1]} ({len(data)} bytes)", *describe(data, args.prefix)]
            print("\n".join(lines), flush=True)
            if args.save:
                args.save.parent.mkdir(parents=True, exist_ok=True)
                with args.save.open("a", encoding="utf-8") as fh:
                    fh.write("\n".join(lines) + "\n")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        sock.close()


if __name__ == "__main__":
    main()
