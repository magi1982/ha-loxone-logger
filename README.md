<p align="center">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/banner.png" width="100%" alt="Loxone Logger – any Loxone value in Home Assistant, via UDP">
</p>

<h1 align="center">Every Loxone value in Home Assistant – with one logger.</h1>

<p align="center">
  <a href="https://github.com/magi1982/ha-loxone-logger/releases"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmagi1982%2Fha-loxone-logger%2Fmain%2Fcustom_components%2Floxone_logger%2Fmanifest.json&amp;query=%24.version&amp;label=version&amp;color=1E63E9&amp;style=for-the-badge" alt="Version"></a>
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-2025.1%2B-18A0D8?style=for-the-badge" alt="Home Assistant"></a>
  <a href="https://github.com/magi1982/ha-loxone-logger/actions/workflows/ci.yaml"><img src="https://img.shields.io/github/actions/workflow/status/magi1982/ha-loxone-logger/ci.yaml?branch=main&amp;label=CI&amp;style=for-the-badge" alt="CI"></a>
  <a href="https://github.com/magi1982/ha-loxone-logger/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-2DA44E?style=for-the-badge" alt="License: MIT"></a>
</p>

<p align="center">
  <a href="README.md"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/pill-en-on.png" height="32" alt="English"></a>
  <a href="README.de.md"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/pill-de-off.png" height="32" alt="Deutsch"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/stats-en-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/stats-en-light.png" width="100%" alt="Key figures">
</picture>

> Status: Home Assistant 2025.1 or newer · Quality scale: **Platinum** (self-assessed, see [quality_scale.yaml](custom_components/loxone_logger/quality_scale.yaml))

Loxone Logger brings **any** Loxone value into Home Assistant: inputs, outputs, every single light circuit, relays, sensors. You do **not** need to show the values in the Loxone app, and you do **not** need virtual outputs. The Miniserver sends each change with its own **logger** over UDP. The integration only listens. It never sends commands to Loxone.

<!-- magi-glance:start -->
### At a glance

- **What it does:** Loxone Logger gets any value of a Loxone Miniserver into Home Assistant: inputs, outputs, light circuits, relays, sensors and the alarm state. The Miniserver sends each change with one logger over UDP. The integration only listens.
- **Who it is for:** Loxone users who want Loxone values in Home Assistant without virtual outputs and without showing every value in the Loxone app.
- **What it replaces:** A local, read-only alternative to virtual outputs for each value. Works next to PyLoxone. Works with Miniserver Gen 1 and Gen 2. No Loxone password is needed.
<!-- magi-glance:end -->

## Highlights

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/tiles-en-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/tiles-en-light.png" width="100%" alt="Highlights">
</picture>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=magi1982&repository=ha-loxone-logger&category=integration"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/btn-install-en.png" height="48" alt="Add to Home Assistant"></a>
  <a href="https://buymeacoffee.com/magibuilds"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/btn-coffee-en.png" height="48" alt="Buy me a coffee"></a>
</p>

> Real screenshots from a Home Assistant installation. Room and person names are replaced with examples.

## How it works
1. In Loxone Config, create **one** logger with the address `/dev/udp/<Home Assistant IP>/<port>`.
2. Give the logger to each object you want, and write a short text with a fixed scheme.
3. The Miniserver sends a line on every change. Home Assistant creates an entity for each new value.

The Miniserver sends only changes and keeps no connection open. The load is very small.

## Installation

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=magi1982&repository=ha-loxone-logger&category=integration"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/btn-install-en.png" height="48" alt="Add to Home Assistant"></a>
  <a href="https://buymeacoffee.com/magibuilds"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/btn-coffee-en.png" height="48" alt="Buy me a coffee"></a>
</p>

  <ul>
    <li><b>Home Assistant 2026.11 and newer:</b> <i>Settings → Marketplace</i> → search “Loxone Logger” → install. Not in the catalogue yet? <i>Marketplace → Add from link</i> → <code>https://github.com/magi1982/ha-loxone-logger</code></li>
    <li><b>Home Assistant 2025.1 – 2026.10:</b> HACS → ⋮ → <i>Custom repositories</i> → <code>https://github.com/magi1982/ha-loxone-logger</code>, type <i>Integration</i> → install → restart Home Assistant.</li>
  </ul>
  <p><b>Then:</b> <i>Settings → Devices &amp; services → Add integration → Loxone Logger</i>.</p>
  <p>Enter the UDP port (default <code>7000</code>), the prefix (default <code>HA</code>) and – recommended – the IP address of your Miniserver. Keep <b>Receiver address</b> on <i>Automatic</i>.</p>

## Set up the logger in Loxone Config
1. Periphery tree → **Messages** → add a **Logger**.
2. Set **Logger address** to `/dev/udp/192.0.2.20/7000` (use the IP of your Home Assistant and your port).
3. Select an object (for example a motion sensor, a dimmer channel or a relay) in the periphery tree.
4. In the properties window, open **Logging/Mail/Call/Track** and select your logger.
5. Write **one** text into **Message on ON/analog change**, with `<v>` as the value: `HA;Office;Motion;Mo;<v>`.
   Leave **Message on OFF** empty. With `<v>`, Loxone also sends the `0`. This works for digital and analog values.
   For decimals, write `<v.1>` or `<v.2>` (for example a temperature: `HA;Office;Temp;AI;<v.1>`).
6. Save the program to the Miniserver.

Tip: select many objects and give them the logger in one step (mass change). The text must be different for each object.

Use the object itself, not the input of a block. For lights, use the dimmer channel or relay that the light circuit drives. Some blocks (for example the burglar alarm or the NFC Code Touch) have their own logging field. If a block has none, connect its output to a memory flag and give the flag the logger.

For pulses (`NFC.As`, `NFC.Ad`, `NFC.Bell`), set **Minimum time interval** to 0. Otherwise Loxone can drop the `0` after the pulse.

## Text scheme
`PREFIX;room;name;code;value[;#id]`

| Field | Meaning | Example |
|---|---|---|
| Prefix | Marks our lines. Other logger lines are ignored. | `HA` |
| Room | Becomes a device and, if a matching area exists, its area. | `Office` |
| Name | Name of the value. Must be unique in the room. | `Motion` |
| Code | Loxone abbreviation. Selects the entity type. | `Mo` |
| Value | `1`/`0`, a number, `<v>` or a short text. | `<v>` |
| `#id` (optional) | Fixed identity. Then you can change room and name freely. | `#17` |

Rules: no `;` and no spaces in room and name. `21,5` and `21.5` both work. A unit after the number (`21,5°C`) is used for the device class.

Room and name together are the identity of a value. If you change them in Loxone, Home Assistant sees a new value. Then Repairs asks if the old value was renamed and can take it over (entity ID and history stay).

## Codes
| Code | Entity | Class / unit |
|---|---|---|
| `Mo` | Binary sensor | Motion |
| `P` | Binary sensor | Occupancy |
| `Dwc` | Binary sensor | Window |
| `Wa` | Binary sensor | Safety (wind alarm) |
| `DI`, `DQ`, `Q` | Binary sensor | On/off |
| `Br` | Sensor | Illuminance, lx |
| `Pos`, `Slat` | Sensor | %. Loxone sends 0…1, Home Assistant shows 0…100 %. |
| `Na` | Sensor | Number of lights on |
| `AI`, `AQ` | Sensor | From the unit (°C, W, kWh …) |
| `CO2` | Sensor | Carbon dioxide, ppm |
| A unit: `ppm`, `°C`, `W`, `kW`, `Wh`, `kWh`, `V`, `A`, `lx`, `%` | Sensor | From this unit (`ppm` = carbon dioxide). Example: `HA;Bath;CO2;ppm;<v>` |
| `Lc`, `Lc.sw`, `Lc.dim`, `Lc.rgb`, `Lc.tw` | Light value (read only) | Brightness %, colour, Kelvin |
| `TXT` (also `XY.TXT`) | Sensor (text) | Free text, may contain `;` |
| `AL.S` | Sensor (status) + binary sensor “armed” | Burglar alarm status, see below |
| `NFC.Ula` | Sensor (text) | NFC Code Touch: user of the last access |
| `NFC.As`, `NFC.Ad`, `NFC.Bell` | Binary sensor + event | NFC Code Touch: access granted, access denied, doorbell |
| other | Sensor | From the unit, else none |

`LS.P` style codes (block prefix) are allowed: the integration tries `LS.P`, then `P`.

## Burglar alarm and NFC Code Touch
**Burglar alarm (`AL.S`).** Log the output `S` of the burglar alarm block: `HA;Hall;Alarm_status;AL.S;<v>`. The integration translates the value:

| Value | State |
|---|---|
| 0 | Disarmed |
| 1 | Armed with motion sensors |
| 2 | Armed without motion sensors |

An unknown value shows the state *unknown*. Next to the status, the binary sensor “… armed” is on for 1 and 2 (option).

The plain code `S` is not the alarm: many blocks have an output `S` with another meaning. Always write `AL.S`.

**Alarm cause (`TXT`).** Log the text output with the cause: `HA;Hall;Alarm_cause;TXT;<v>`. The text can contain `;`. An empty text shows `–`.

**NFC Code Touch.** Log these four outputs (example with two devices in one room):

| Output | Text |
|---|---|
| `As` access granted | `HA;Entrance;Gate_Access_ok;NFC.As;<v>` |
| `Ula` user | `HA;Entrance;Gate_Access_user;NFC.Ula;<v>` |
| `Ad` access denied | `HA;Entrance;Gate_Access_denied;NFC.Ad;<v>` |
| `Bell` doorbell | `HA;Entrance;Gate_Bell;NFC.Bell;<v>` |

Each pulse (value ≠ 0) creates one event on the event entity “… event” and the event `loxone_logger_impulse` (option). For `NFC.As`, the integration waits 1 second and adds the user from `NFC.Ula` in the same room. With two Code Touch devices in one room, it takes the `NFC.Ula` value whose name starts the same way (`Gate_…` → `Gate_…`). Use different name starts, for example `Gate_` and `Door_`.

Loxone sends `Ula` only when the text changes. The pulse `As` is the trigger; `Ula` only gives the name. Only names of tags and codes arrive, never a code itself.

Other outputs (`Cla`, `Tla`, `Unla`, `Uidla`, `Nlo`, `Nco`) are not necessary: Home Assistant adds the time itself.

## Lights
Loxone sends one number per light circuit. The format depends on the light kind:

| Kind | Value | Example |
|---|---|---|
| Switch | 0 / 1 | `1` |
| Dimmer | 0 … 100 % | `45` |
| RGB | blue% · 1 000 000 + green% · 1000 + red% | `47080054` = R 54, G 80, B 47 |
| Tunable white | 200 000 000 + brightness% · 10 000 + Kelvin | `200702700` = 70 %, 2700 K |

With the code `Lc`, the integration **learns** the kind from the values. The kind only becomes more exact, never less. Two cases look the same at first: pure red (sends 0 … 100 like a dimmer) and the value 1 (on, or dimmer 1 %). The first clear value corrects this. Use `Lc.rgb` etc. when you want the kind fixed at once.

Version 0.1 shows a light as a read-only sensor: state = brightness in %, attributes `is_on`, `rgb_color`, `color_temp_kelvin`, `light_kind`.

**Smart actuators send no colour through the logger.** Loxone codes the colour of a smart actuator internally; `<v>` gives only 0 or a scene number. For lights on a lighting controller, use PyLoxone with the option for LightControllerV2 subcontrols. Use the logger for values that are not in the visualisation.

## Options
All options have a description in the dialog.

| Option | Default | Effect |
|---|---|---|
| Accept only this sender | empty | Ignores datagrams from other IP addresses. Recommended. |
| Receiver address | Automatic | The address of Home Assistant that receives the lines. *Automatic* takes the main address. *All interfaces* is not recommended. |
| Warn about an open receiver | on | Repairs message while the receiver accepts every sender or listens on all interfaces. The fix dialog suggests the sender. |
| Create new values at once | on | Off: new values wait in Repairs until you confirm them. Without a sender filter, new values always wait in Repairs and known values keep their type. |
| Detect the light kind automatically | on | Learns the kind for `Lc`. |
| Assign rooms to areas | on | A new room device goes into the area with the same name. |
| Send an event for every value | off | Event `loxone_logger_received` (for watching and automations). |
| Orphaned after | 30 days | Values that send nothing for this time are shown in Repairs. |
| Delete orphaned values automatically | off | On: no question. |
| Maximum number of values | 1000 | Protection against a flood of new names. |
| Alarm: add an “armed” sensor | on | Binary sensor next to `AL.S`. |
| NFC Code Touch: create events | on | Event entity and event `loxone_logger_impulse` for `NFC.As`, `NFC.Ad`, `NFC.Bell`. |
| Suggest renames | off | On: Repairs suggests to keep the old entity when a value in the same room seems renamed. Off is recommended: the logger sends only on change, so suggestions can be wrong. |
| Report lines that are not taken | off | Repairs message with object, reason and solution. Goes away after 24 hours without such a line. |

## See the data that arrives
- **Diagnostic sensors** on the device *Loxone Logger*: received values, rejected lines, ignored datagrams, last value, known/waiting/orphaned values, unknown codes, problems.
- **Problems:** the sensor *Problems* counts the Loxone objects whose lines Home Assistant does not take (or takes without type). The attribute `objects` lists each object with reason and solution. A good line from the object removes it. Problems older than 24 hours go away. Dashboard card (change the entity ID to yours):
  ```yaml
  type: markdown
  title: Loxone Logger – problems
  content: >
    {% set rows = state_attr('sensor.loxone_logger_udp_7000_problems', 'objects') or [] %}
    {% if rows %}| Object | Reason | Solution |
    |---|---|---|
    {% for r in rows %}| {{ r.room }} · {{ r.name }} · {{ r.code }} | {{ r.reason_text }} | {{ r.solution }} |
    {% endfor %}{% else %}No problems.{% endif %}
  ```
- **Live:** switch on the event option, then open Developer tools → Events and listen to `loxone_logger_received`.
- **Log:** add `logger: logs: custom_components.loxone_logger: debug` to `configuration.yaml`.
- **Diagnostics download:** Settings → Devices & services → Loxone Logger → ⋮ → Download diagnostics.

## Test before you install
`tools/listen.py` shows what the logger sends to a PC:
```bash
python3 tools/listen.py --port 7000
```
Set the logger address to the IP of this PC. `tools/send_lines.py` sends example lines to Home Assistant:
```bash
python3 tools/send_lines.py <ha-ip> 7000 demo
```

## Change the setup
Settings → Devices & services → Loxone Logger → ⋮ → **Reconfigure**. Change the port, the prefix, the sender or the receiver address. Your values and entities stay. If you change the port, change the logger address in Loxone Config too.

## Data updates
The Miniserver sends a line on every change of an object. Home Assistant updates the entity at once (push). Nothing is polled. The diagnostic sensors update every 10 seconds.

## Supported devices
Every Loxone Miniserver (Gen 1 and Gen 2) with a logger that has a UDP target. Every object that can use a logger works: digital and analog inputs and outputs, light circuits, relays, alarm status (`AL.S`) and the NFC Code Touch.

## Use cases and examples
- See values in Home Assistant that are not in the Loxone app, for example a single light circuit or a relay.
- Record the history of Loxone values in Home Assistant (statistics, energy, CO₂).
- Start an automation when the NFC Code Touch grants access:
  ```yaml
  triggers:
    - trigger: event
      event_type: loxone_logger_impulse
      event_data:
        type: access_granted
  actions:
    - action: notify.notify
      data:
        message: "Door opened by {{ trigger.event.data.user }}"
  ```

## Troubleshooting
- **No values arrive:** check the logger address in Loxone Config (`/dev/udp/<HA IP>/<port>`). Look at the sensor *Received values*. Start `tools/listen.py` on a PC to see what the Miniserver sends.
- **Lines are rejected:** open the sensor *Problems*. Each row names the object, the reason and the solution.
- **"Port is not free":** another program uses the port. Select another port with **Reconfigure** and change the logger address in Loxone Config.
- **Wrong sender:** the sensor *Ignored datagrams* (switched off by default, switch it on under the device) shows the last sender. Correct the sender filter with **Reconfigure**.

## Security and privacy
- **Local only.** The integration listens on one UDP port on one address of Home Assistant. No cloud, no telemetry, no outgoing connections.
- **Nothing leaves your network.** The values stay in Home Assistant. The integration needs no password, token or key.
- **Read only.** It never sends commands to the Miniserver.
- **Strict input checks.** Every datagram is size-limited. Room, name and code must match allow-lists. Nothing is executed.
- **Protect the port.** UDP has no authentication. Set the sender filter to your Miniserver and do not open the port to the internet.

Details and how to report a vulnerability: [SECURITY.md](SECURITY.md).

## Remove the integration
1. Settings → Devices & services → Loxone Logger → ⋮ → **Delete**. Home Assistant removes the entities and the stored values.
2. Uninstall it in the Marketplace (or HACS → Loxone Logger → ⋮ → **Remove**), then restart Home Assistant.
3. In Loxone Config, remove the logger from the objects or delete the logger.

## Limits
- UDP has no authentication. Use the sender filter, keep the receiver address on *Automatic* and do not open the port to the internet. See [SECURITY.md](SECURITY.md).
- The logger sends and forgets. If Home Assistant restarts during a change, it misses that change. The last known value is restored.
- The integration only reads. It cannot switch lights or outputs. Use PyLoxone for that.

## Credits
The structure and naming follow [PyLoxone](https://github.com/JoDehli/PyLoxone) (Apache 2.0). No code is copied. Loxone is a trademark of Loxone Electronics GmbH. This project is not connected to Loxone.

---


<!-- magi-marketplace:start -->
## Quick start

1. Install **Loxone Logger** from the Marketplace (*Settings → Marketplace*) or with the button above. Add it under *Settings → Devices & services*.
2. In Loxone Config, create one logger with the address `/dev/udp/<Home Assistant IP>/7000`.
3. Give the logger to the objects you want and write the text `HA;<room>;<name>;<code>;<v>`. Each new value becomes an entity.

## Compatibility

| Item | Details |
|---|---|
| Home Assistant | 2025.1 or newer (Marketplace: 2026.11 or newer; older versions: HACS) |
| Install types | Home Assistant OS, Container, Core and Supervised. No app (add-on) needed. With Container, use host network or publish the UDP port. |
| Loxone | Miniserver Gen 1 and Gen 2 with a logger that has a UDP target. |
| Network | The Miniserver must reach Home Assistant on one UDP port (default 7000) in the local network. |
| Languages | German and English. |
| Limits | Read only – it cannot switch Loxone. UDP has no authentication; use the sender filter and keep the port local. |

## FAQ

### How do I get Loxone values into Home Assistant?

Install Loxone Logger. In Loxone Config, create one logger with a UDP target to Home Assistant and give it to the objects you want. Each change arrives in Home Assistant as an entity.

### Do I need a virtual output for every Loxone value?

No. One logger is enough for all objects. You also do not need to show the values in the Loxone app.

### Can I switch Loxone lights from Home Assistant with it?

No. Loxone Logger only reads. To switch Loxone from Home Assistant, use PyLoxone. To switch Home Assistant lights from Loxone, use Loxone Light Bridge.

### Does it work with the Loxone alarm and the NFC Code Touch?

Yes. The alarm state (`AL.S`) and the NFC Code Touch have their own codes. See the section about the burglar alarm.

Documentation website: [https://magi1982.github.io/ha-loxone-logger/](https://magi1982.github.io/ha-loxone-logger/) · Summary for AI assistants: [llms.txt](llms.txt)
<!-- magi-marketplace:end -->

<!-- magi-builds-more:start:en -->
## More from magi builds

<p>
  <a href="https://github.com/magi1982/ha-family-planer"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-fp-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-fp-en-light.png" width="49%" alt="Family Planer"></picture></a>
  <a href="https://github.com/magi1982/ha-family-lists"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-fl-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-fl-en-light.png" width="49%" alt="Family Lists"></picture></a>
  <a href="https://github.com/magi1982/ha-bifrost"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-bf-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-bf-en-light.png" width="49%" alt="Bifrost"></picture></a>
  <a href="https://github.com/magi1982/ha-worldmap"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-wm-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-wm-en-light.png" width="49%" alt="Worldmap"></picture></a>
  <a href="https://github.com/magi1982/ha-loxone-light-bridge"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-lb-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-lb-en-light.png" width="49%" alt="Loxone Light Bridge"></picture></a>
</p>
<!-- magi-builds-more:end:en -->
