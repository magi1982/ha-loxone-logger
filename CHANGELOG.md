# Changelog

All notable changes are listed here. Format: [Keep a Changelog](https://keepachangelog.com/), versions: [SemVer](https://semver.org/).

## [0.1.0] – 2026-12-01
First version for tests. Not released.

### Added
- UDP listener for the Loxone logger (`/dev/udp/<HA-IP>/<port>`), read only.
- Line format `PREFIX;room;name;code;value[;#id]`. The parser finds the prefix anywhere in the line, so the Loxone header does not matter.
- Values with `,` or `.` as decimal sign, units after the number (`21,5°C`), text values, UTF-8 with Windows-1252 fallback.
- Mapping of Loxone codes (`Mo`, `P`, `Br`, `Dwc`, `Wa`, `Pos`, `Slat`, `Na`, `DI`, `DQ`, `Q`, `AI`, `AQ`, `Lc`) to binary sensors and sensors. Unknown codes become sensors; the unit selects the device class.
- Lights (`Lc`): decoding of switch, dimmer, RGB (`B·10⁶ + G·10³ + R`) and tunable white (`2·10⁸ + brightness·10⁴ + Kelvin`); the light kind is learned from the values and never becomes less exact. Explicit kinds: `Lc.sw`, `Lc.dim`, `Lc.rgb`, `Lc.tw`. Shown as read-only sensor (brightness %) with colour and Kelvin attributes.
- One device per room; new room devices go to the area with the same name (option).
- Values and learned light kinds are stored and restored after a restart.
- Repairs: confirm new values (option), delete orphaned values (selection), take over a renamed value (keeps entity ID and history), limit reached.
- Options with descriptions: sender filter, create new values at once, learn light kinds, assign areas, event `loxone_logger_received`, orphan days, delete orphans automatically, maximum number of values.
- Diagnostic sensors (received, rejected, ignored, last value, known, waiting, orphaned, unknown codes) and diagnostics download.
- Tools: `tools/listen.py` (show what the logger sends) and `tools/send_lines.py` (send example lines).
- CI: ruff, pytest, bandit, hassfest, HACS check, gitleaks; Dependabot for GitHub Actions.
