"""Print the release notes for a version from CHANGELOG.md.

Usage: python3 tools/release_notes.py 0.2.2 [previous-version]

Prints every CHANGELOG section that is newer than the previous version (all sections when there is none), so the
first numbered release also lists the changes of earlier, untagged versions.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"
_SECTION_RE = re.compile(r"^## \[(\d+\.\d+\.\d+)\][^\n]*$", re.M)


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(p) for p in version.split("."))


def notes(text: str, version: str, previous: str | None = None) -> str:
    """Return the sections from `version` down to (not including) `previous`."""
    matches = list(_SECTION_RE.finditer(text))
    if not any(m.group(1) == version for m in matches):
        raise ValueError(f"CHANGELOG.md has no section for {version}")
    parts = []
    for i, match in enumerate(matches):
        found = match.group(1)
        if _key(found) > _key(version):
            continue
        if previous and _key(found) <= _key(previous):
            break
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        parts.append(text[match.start() : end].strip())
    return "\n\n".join(parts) + "\n"


def main() -> None:
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    version = sys.argv[1].removeprefix("v")
    previous = sys.argv[2].removeprefix("v") if len(sys.argv) == 3 and sys.argv[2] else None
    sys.stdout.write(notes(CHANGELOG.read_text(encoding="utf-8"), version, previous))


if __name__ == "__main__":
    main()
