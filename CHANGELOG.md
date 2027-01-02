# Changelog

All notable changes are listed here. Format: [Keep a Changelog](https://keepachangelog.com/), versions: [SemVer](https://semver.org/).

## [0.3.4] – 2027-01-01
### Security
- **No sender filter:** without a sender filter, a line with another type or code no longer replaces a known value. The problem list shows it. Set the sender filter to your Miniserver.
- **Unknown codes:** the counter keeps at most 200 different codes.
- **Messages in Repairs:** an address in a line from the network is no longer a link.
### Privacy
- **Diagnostics:** the file no longer shows the names of rooms and objects or the address of a foreign sender. It shows only the kind of characters, for example `Xxxxxx`.
- **Log:** an error while handling a line no longer writes the line to the log.
- **Removal:** when you delete the integration, its messages in Repairs go away too.
### Fixed
- **Delete orphaned values automatically:** after a long break, Home Assistant no longer deletes all values at the start. It deletes only when data has arrived for one day.
- **Smaller database:** `last_received` and `raw_value` are no longer stored in the history.

## [0.3.3] – 2026-12-14
### Privacy
- **Diagnostics without names:** the diagnostics file no longer shows raw values and rejected lines. Text values (for example `NFC.Ula`, `TXT`) can be the name of a person. The last lines show only room, name and code; rejected lines and the last line of each problem show `**REDACTED**`. You can share the file in an issue.
### Security
- **Flood protection:** the receiver parses at most 200 datagrams per second (short bursts up to 400). It drops more datagrams before it reads them and counts them in the diagnostics (`rate_limited`).
- **Foreign senders:** the problem list gets at most one new "foreign sender" entry per sender and minute. The counter *Ignored datagrams* still counts every datagram.
- **Clean log lines:** control characters in rejected lines and in received lines become spaces in the debug log and in the diagnostics.
- **No sender filter:** without a sender filter, new values do not become entities at once. They wait in Repairs until you confirm them. Set the sender filter to your Miniserver to create new values at once again.
### Tests
- Tests for the rate limit, the sender throttle, the clean lines and the pending values without a sender filter.

## [0.3.2] – 2026-12-06
### Changed
- **Release zip for HACS:** every release now has the file `loxone_logger.zip`. HACS downloads this file (`hacs.json`: `zip_release`). GitHub counts the downloads per release. Install and update stay the same.
### Tests
- `hacs.json` and the release workflow are checked for the zip.

## [0.3.1] – 2026-12-06
### Changed
- **Marketplace ready:** `categories` in `manifest.json`; the HACS check now runs without `ignore` (brands, topics and description are set).
### Docs
- README (English and German): "At a glance" (what it does, who it is for, what it replaces), quick start, compatibility and FAQ.
- **`llms.txt`:** a short summary for AI assistants. A documentation website on GitHub Pages (English and German) is built from the README.
- Issue templates for bugs and ideas, `CONTRIBUTING.md`.
### Tests
- Version, changelog, Marketplace rules and the new findability files are checked.

## [0.3.0] – 2026-12-06
### Added
- **Reconfigure:** change the port, the prefix, the sender and the receiver address under ⋮ → *Reconfigure*. Values and entities stay.
- Icons for the diagnostic sensors and the "armed" sensor come from icon translations.
- README: sections for data updates, supported devices, use cases with an example automation, troubleshooting and removal (English and German).
- `quality_scale.yaml`: the integration meets every rule of the Home Assistant quality scale up to **Platinum** (self-assessed; rules that do not apply are marked exempt with a reason).
### Changed
- New installations start with the diagnostic sensors *Ignored datagrams*, *Last value* and *Unknown codes* switched off. Switch them on under the device. Existing installations keep them.
- Start-up errors ("no address", "port not free") are translated.
### Tests
- New tests that run inside Home Assistant: setup, reconfigure and options dialogs (100 % covered), start and stop, entities from logger lines, lights, events, alarm and NFC Code Touch, every Repairs dialog, diagnostics. Total coverage ≥ 95 % is checked in CI.
- The whole integration passes `mypy --strict`.

## [0.2.8] – 2026-12-04
### Security
- The receiver no longer listens on all network interfaces. New option **Receiver address**: *Automatic* (default, the main address of Home Assistant), one address of Home Assistant, or *All interfaces* (not recommended). The port test in the setup uses the same address. Fixes the CodeQL alert “Binding a socket to all network interfaces”.
- New Repairs message “Limit the receiver”: it shows while the receiver accepts every sender or listens on all interfaces. The fix dialog suggests the sender that sent the most datagrams (normally the Miniserver) and saves the address and the sender filter. New option **Warn about an open receiver** (on by default).

### Changed
- Existing setups also change to *Automatic*. If Loxone sends to another address of Home Assistant, select this address (or *All interfaces*) in the options.
- Diagnostics: the receiver address is redacted. New fields `listen_mode`, `open_reasons` and `senders_seen` (a number, no addresses).
- `network` is now a dependency of the integration.

## [0.2.7] – 2026-12-01
### Fixed
- `Pos` and `Slat` (blinds, gates): Loxone sends 0…1. The sensor now shows 0…100 % (0.5 → 50 %). A value above 1 is taken as percent already and stays as it is.
- Area assignment: a room like `Office_Studio` now finds the area “Office & Studio” (“&” and “+” are ignored, like spaces and umlauts).

## [0.2.6] – 2026-12-01
### Changed
- Rename suggestions are now an option and **off by default**. The logger sends only on change, so a value that does not change (for example a stable temperature) looked like a renamed one, even in the same room. With the option off, a renamed Loxone object becomes a new entity, and the old one shows up as orphaned later. All open rename suggestions are removed at start.

## [0.2.5] – 2026-12-01
### Added
- Diagnostic sensor “Problems”: lists every Loxone object whose lines Home Assistant does not take (or takes without type), with reason, count, last line and solution (in German or English). A good line from the object removes it; problems older than 24 hours go away. The list is not written to the database.
- Repairs message “Loxone lines are not taken” with the same list (new option, off by default). It goes away by itself.
- Diagnostics download: the problem list.

### Fixed
- False rename suggestions in Repairs. Many rooms use the same name (`Motion`, `CO2`), and a new room was offered as a rename of another room. Now a rename is only suggested in the same room, and only after the new value arrived three times while the old one stayed silent. Old suggestions are removed at start.

## [0.2.4] – 2026-12-01
### Added
- A unit can be the code: `ppm`, `°C`, `W`, `kW`, `Wh`, `kWh`, `V`, `A`, `lx`, `%`. Example: `HA;Bath;CO2;ppm;<v>`. Before, these codes showed up under “Unknown codes”, and the sensor had no unit, no device class and no long-term statistics.
- New code `CO2`: carbon dioxide sensor in ppm.

### Fixed
- Lines with `°C` or `%` as code were rejected as “bad code”. The parser now accepts every unit from the list above as code.

### Changed
- The unit `ppm` gives the device class carbon dioxide (also when Loxone writes `ppm` after the number).
- Sensors that already exist get the new unit and device class after the restart. Entity ID and history stay the same.

## [0.2.3] – 2026-12-01
### Fixed
- Room devices that were created by 0.2.1 (before the area fix) stayed without area. The integration now also gives an existing room device without area the area with the same name. A device that has an area never changes.

## [0.2.2] – 2026-12-01
First numbered release.

### Added
- Release workflow (Actions → Release → Run workflow, or a pushed tag `vX.Y.Z`): creates the GitHub release for the version in `manifest.json` with the notes from this file. The Marketplace then shows version numbers instead of commit IDs.

### Fixed
- No entity was created when a room matched an area: the code read `area.area_id`, but an area entry has `id`. The values were known (diagnostics showed them), but the room devices stayed empty. After the update, the integration creates the missing entities at start.
- Device registry: use `async_get_device_by_identifier` and `via_device_id` on Home Assistant 2026.8 and newer (the old calls are deprecated and stop working in 2027.8). Older versions keep the old calls.

## [0.2.1] – 2026-12-01
### Fixed
- The options dialog did not open ("Config flow could not be loaded: 400: Bad Request"). A number field got an empty unit, and Home Assistant rejected the form. The unit is now set only when there is one.

## [0.2.0] – 2026-12-01
Second version for tests. Not released.

### Added
- Code `AL.S` (status of the burglar alarm): an enum sensor with the states disarmed, armed with motion sensors and armed without motion sensors. An unknown value gives the state unknown.
- Binary sensor “… armed” next to `AL.S` (on for 1 and 2). New option “Alarm: add an armed sensor” (default on).
- Code `TXT` (also `XY.TXT`) for free text: the text can contain `;`, can be empty (shown as `–`) and is never read as a number. Control characters are removed; the length is limited to 255 characters.
- NFC Code Touch: `NFC.Ula` (user, text), `NFC.As` (access granted), `NFC.Ad` (access denied), `NFC.Bell` (doorbell).
- Event platform: each pulse of `NFC.As`, `NFC.Ad` and `NFC.Bell` creates an event on the entity “… event” and the bus event `loxone_logger_impulse`. For `NFC.As`, the user from `NFC.Ula` in the same room is added after 1 second. With two devices in one room, the `NFC.Ula` value with the same name start is used. New option “NFC Code Touch: create events” (default on).
- Example lines for the new codes in `tools/send_lines.py`.

### Changed
- Docs: write one text with `<v>` in “Message on ON/analog change” and leave “Message on OFF” empty (tested: `<v>` also sends 0). `<v.1>` and `<v.2>` for decimals.
- Docs: smart actuators send no colour through the logger. Use PyLoxone for lights on a lighting controller.
- Switching off an option removes the extra entities of that option.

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
