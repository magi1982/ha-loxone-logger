<p align="center">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/banner.png" width="100%" alt="Loxone Logger – any Loxone value in Home Assistant, via UDP">
</p>

# Loxone Logger for Home Assistant

<p align="center">
  <a href="https://github.com/magi1982/ha-loxone-logger/releases"><img src="https://img.shields.io/badge/version-0.3.0-1E63E9" alt="Version"></a>
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-2025.1%2B-18A0D8" alt="Home Assistant"></a>
  <a href="https://github.com/magi1982/ha-loxone-logger/actions/workflows/ci.yaml"><img src="https://github.com/magi1982/ha-loxone-logger/actions/workflows/ci.yaml/badge.svg" alt="CI"></a>
  <a href="https://github.com/magi1982/ha-loxone-logger/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-2DA44E" alt="License: MIT"></a>
  <a href="https://buymeacoffee.com/magibuilds"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-%E2%98%95-FFDD00" alt="Buy me a coffee"></a>
</p>

<p align="center">🇬🇧 <b>English</b> · 🇩🇪 <a href="#deutsch">Deutsch</a></p>

> Status: **0.3.0** · Home Assistant 2025.1 or newer · Quality scale: **Platinum** (self-assessed, see [quality_scale.yaml](custom_components/loxone_logger/quality_scale.yaml))

Loxone Logger brings **any** Loxone value into Home Assistant: inputs, outputs, every single light circuit, relays, sensors. You do **not** need to show the values in the Loxone app, and you do **not** need virtual outputs. The Miniserver sends each change with its own **logger** over UDP. The integration only listens. It never sends commands to Loxone.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-01-logger-text-in-loxone-config-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-01-logger-text-in-loxone-config.png" width="100%" alt="Logger text in Loxone Config">
</picture>

> The screenshots show the German interface with sample data. With Home Assistant set to English, everything appears in English.

## Highlights

<table>
  <tr>
    <td width="50%" valign="top"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-02-geraet-mit-entitaeten.png" width="100%" alt="Device with entities"><br><b>Device with entities</b><br><sub>Every room becomes a device, every value an entity – also lights, alarm and NFC Code Touch.</sub></td>
    <td width="50%" valign="top"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-03-diagnose-probleme.png" width="100%" alt="Diagnostics &amp; problems"><br><b>Diagnostics &amp; problems</b><br><sub>Sensors show what arrives – and which objects are not taken, and why.</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-04-reparaturen.png" width="100%" alt="Repairs"><br><b>Repairs</b><br><sub>Limit the receiver, confirm new values, keep the history after a rename.</sub></td>
    <td width="50%"></td>
  </tr>
</table>

## How it works
1. In Loxone Config, create **one** logger with the address `/dev/udp/<Home Assistant IP>/<port>`.
2. Give the logger to each object you want, and write a short text with a fixed scheme.
3. The Miniserver sends a line on every change. Home Assistant creates an entity for each new value.

The Miniserver sends only changes and keeps no connection open. The load is very small.

## Installation

<table>
  <tr>
    <td width="58%" valign="top">
      <ul>
        <li><b>Home Assistant 2026.11 and newer:</b> <i>Settings → Marketplace</i> → search “Loxone Logger” → install. Not in the catalogue yet? <i>Marketplace → Add from link</i> → <code>https://github.com/magi1982/ha-loxone-logger</code></li>
        <li><b>Home Assistant 2025.1 – 2026.10:</b> HACS → ⋮ → <i>Custom repositories</i> → <code>https://github.com/magi1982/ha-loxone-logger</code>, type <i>Integration</i> → install → restart Home Assistant.</li>
      </ul>
      <p><b>Then:</b> <i>Settings → Devices &amp; services → Add integration → Loxone Logger</i>.</p>
      <p>Enter the UDP port (default <code>7000</code>), the prefix (default <code>HA</code>) and – recommended – the IP address of your Miniserver. Keep <b>Receiver address</b> on <i>Automatic</i>.</p>
    </td>
    <td width="42%" valign="top">
      <b>☕ Buy me a coffee</b>
      <p>Enjoy Loxone Logger? A coffee keeps magi builds going – thank you!</p>
      <p><a href="https://buymeacoffee.com/magibuilds"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-%E2%98%95-FFDD00?style=for-the-badge" alt="Buy me a coffee"></a></p>
    </td>
  </tr>
</table>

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
| Create new values at once | on | Off: new values wait in Repairs until you confirm them. |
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


<!-- magi-builds-more:start:en -->
## More from magi builds

| Project | What it does |
|---|---|
| [Family Planer](https://github.com/magi1982/ha-family-planer) | Chores with fair coins, rewards, calendars, school timetable and pets – the family dashboard for Home Assistant. |
| [Family Lists](https://github.com/magi1982/ha-family-lists) | Every to-do and shopping list, sorted like the aisles of your shop – with an optional secure web page. |
| [Bifrost](https://github.com/magi1982/ha-bifrost) | Local, explainable presence detection: is the house empty? With confidence and reasons. |
| [Worldmap](https://github.com/magi1982/ha-worldmap) | All your trips on one map – from GPS, photos and Google Timeline, with a travel film and postcards. |
<!-- magi-builds-more:end:en -->

<a id="deutsch"></a>

<p align="center">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/banner.de.png" width="100%" alt="Loxone Logger – jeder Loxone-Wert in Home Assistant, per UDP">
</p>

# Loxone Logger für Home Assistant (Deutsch)

<p align="center">🇬🇧 <a href="#loxone-logger-for-home-assistant">English</a> · 🇩🇪 <b>Deutsch</b></p>

> Stand: **0.3.0** · Home Assistant 2025.1 oder neuer · Qualitätsstufe: **Platinum** (Selbsteinschätzung, siehe [quality_scale.yaml](custom_components/loxone_logger/quality_scale.yaml))

Loxone Logger holt **jeden** Loxone-Wert nach Home Assistant: Eingänge, Ausgänge, jeden einzelnen Lichtkreis, Relais, Sensoren. Du musst die Werte **nicht** in der Loxone-App anzeigen und brauchst **keine** virtuellen Ausgänge. Der Miniserver sendet jede Änderung mit seinem eigenen **Logger** per UDP. Die Integration hört nur zu. Sie sendet nie Befehle an Loxone.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-01-logger-text-in-loxone-config-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-01-logger-text-in-loxone-config.png" width="100%" alt="Logger-Text in Loxone Config">
</picture>

> Die Bilder zeigen die deutsche Oberfläche mit Beispieldaten.

## Das Wichtigste

<table>
  <tr>
    <td width="50%" valign="top"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-02-geraet-mit-entitaeten.png" width="100%" alt="Gerät mit Entitäten"><br><b>Gerät mit Entitäten</b><br><sub>Jeder Raum wird ein Gerät, jeder Wert eine Entität – auch Licht, Alarm und NFC Code Touch.</sub></td>
    <td width="50%" valign="top"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-03-diagnose-probleme.png" width="100%" alt="Diagnose &amp; Probleme"><br><b>Diagnose &amp; Probleme</b><br><sub>Sensoren zeigen, was ankommt – und welche Objekte nicht übernommen werden und warum.</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/screenshot-04-reparaturen.png" width="100%" alt="Reparaturen"><br><b>Reparaturen</b><br><sub>Empfänger einschränken, neue Werte bestätigen, nach dem Umbenennen den Verlauf behalten.</sub></td>
    <td width="50%"></td>
  </tr>
</table>

## So funktioniert es
1. Lege in Loxone Config **einen** Logger mit der Adresse `/dev/udp/<IP von Home Assistant>/<Port>` an.
2. Weise den Logger jedem gewünschten Objekt zu und schreibe einen kurzen Text nach festem Schema.
3. Der Miniserver sendet bei jeder Änderung eine Zeile. Home Assistant legt für jeden neuen Wert eine Entität an.

Der Miniserver sendet nur Änderungen und hält keine Verbindung offen. Die Last ist sehr klein.

## Installation

<table>
  <tr>
    <td width="58%" valign="top">
      <ul>
        <li><b>Home Assistant 2026.11 und neuer:</b> <i>Einstellungen → Marketplace</i> → «Loxone Logger» suchen → installieren. Noch nicht im Katalog? <i>Marketplace → Über Link hinzufügen</i> → <code>https://github.com/magi1982/ha-loxone-logger</code></li>
        <li><b>Home Assistant 2025.1 – 2026.10:</b> HACS → ⋮ → <i>Benutzerdefinierte Repositories</i> → <code>https://github.com/magi1982/ha-loxone-logger</code>, Typ <i>Integration</i> → installieren → Home Assistant neu starten.</li>
      </ul>
      <p><b>Danach:</b> <i>Einstellungen → Geräte &amp; Dienste → Integration hinzufügen → Loxone Logger</i>.</p>
      <p>UDP-Port (Standard <code>7000</code>), Kennung (Standard <code>HA</code>) und – empfohlen – die IP-Adresse deines Miniservers eingeben. Lass die <b>Empfangsadresse</b> auf <i>Automatisch</i>.</p>
    </td>
    <td width="42%" valign="top">
      <b>☕ Kaffee spendieren</b>
      <p>Gefällt dir Loxone Logger? Ein Kaffee hält magi builds am Laufen – danke!</p>
      <p><a href="https://buymeacoffee.com/magibuilds"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-%E2%98%95-FFDD00?style=for-the-badge" alt="Buy me a coffee"></a></p>
    </td>
  </tr>
</table>

## Logger in Loxone Config einrichten
1. Peripheriebaum → **Mitteilungen** → **Logger** hinzufügen.
2. **Logger Adresse** auf `/dev/udp/192.0.2.20/7000` setzen (IP deines Home Assistant und dein Port).
3. Ein Objekt im Peripheriebaum wählen (zum Beispiel Bewegungsmelder, Dimmerkanal oder Relais).
4. Im Eigenschaftenfenster **Logging/Mail/Call/Track** öffnen und deinen Logger wählen.
5. **Einen** Text in **Meldung bei EIN/Analogänderung** schreiben, mit `<v>` als Wert: `HA;Buero;BWM;Mo;<v>`.
   **Meldung bei AUS** leer lassen. Mit `<v>` sendet Loxone auch die `0`. Das gilt für Digital- und Analogwerte.
   Für Nachkommastellen `<v.1>` oder `<v.2>` schreiben (zum Beispiel eine Temperatur: `HA;Buero;Temp;AI;<v.1>`).
6. Das Programm in den Miniserver speichern.

Tipp: Viele Objekte markieren und den Logger in einem Schritt zuweisen (Massenänderung). Der Text muss pro Objekt verschieden sein.

Nimm das Objekt selbst, nicht den Eingang eines Bausteins. Für Lichter nimm den Dimmerkanal oder das Relais, das der Lichtkreis ansteuert. Manche Bausteine (zum Beispiel Alarmanlage oder NFC Code Touch) haben ein eigenes Logging-Feld. Hat ein Baustein keines, verbinde seinen Ausgang mit einem Merker und gib dem Merker den Logger.

Für Impulse (`NFC.As`, `NFC.Ad`, `NFC.Bell`) setze **Minimaler Zeitabstand** auf 0. Sonst kann Loxone die `0` nach dem Impuls verschlucken.

## Text-Schema
`KENNUNG;Raum;Name;Kürzel;Wert[;#id]`

| Feld | Bedeutung | Beispiel |
|---|---|---|
| Kennung | Markiert unsere Zeilen. Andere Logger-Zeilen werden ignoriert. | `HA` |
| Raum | Wird ein Gerät und, wenn ein passender Bereich existiert, dessen Bereich. | `Buero` |
| Name | Name des Werts. Muss im Raum eindeutig sein. | `BWM` |
| Kürzel | Loxone-Kürzel. Legt die Art der Entität fest. | `Mo` |
| Wert | `1`/`0`, eine Zahl, `<v>` oder ein kurzer Text. | `<v>` |
| `#id` (optional) | Feste Identität. Dann kannst du Raum und Name frei ändern. | `#17` |

Regeln: kein `;` und keine Leerzeichen in Raum und Name. `21,5` und `21.5` funktionieren beide. Eine Einheit hinter der Zahl (`21,5°C`) legt die Geräteklasse fest.

Raum und Name zusammen sind die Identität eines Werts. Änderst du sie in Loxone, sieht Home Assistant einen neuen Wert. Dann fragt Reparaturen, ob der alte Wert umbenannt wurde, und kann ihn übernehmen (Entitäts-ID und Verlauf bleiben).

## Kürzel
| Kürzel | Entität | Klasse / Einheit |
|---|---|---|
| `Mo` | Binärsensor | Bewegung |
| `P` | Binärsensor | Anwesenheit |
| `Dwc` | Binärsensor | Fenster |
| `Wa` | Binärsensor | Sicherheit (Windalarm) |
| `DI`, `DQ`, `Q` | Binärsensor | Ein/Aus |
| `Br` | Sensor | Helligkeit, lx |
| `Pos`, `Slat` | Sensor | %. Loxone sendet 0…1, Home Assistant zeigt 0…100 %. |
| `Na` | Sensor | Anzahl eingeschalteter Lichter |
| `AI`, `AQ` | Sensor | Aus der Einheit (°C, W, kWh …) |
| `CO2` | Sensor | Kohlendioxid, ppm |
| Eine Einheit: `ppm`, `°C`, `W`, `kW`, `Wh`, `kWh`, `V`, `A`, `lx`, `%` | Sensor | Aus dieser Einheit (`ppm` = Kohlendioxid). Beispiel: `HA;Bad;CO2;ppm;<v>` |
| `Lc`, `Lc.sw`, `Lc.dim`, `Lc.rgb`, `Lc.tw` | Lichtwert (nur lesen) | Helligkeit %, Farbe, Kelvin |
| `TXT` (auch `XY.TXT`) | Sensor (Text) | Freier Text, darf `;` enthalten |
| `AL.S` | Sensor (Status) + Binärsensor „scharf“ | Status der Alarmanlage, siehe unten |
| `NFC.Ula` | Sensor (Text) | NFC Code Touch: Benutzer des letzten Zutritts |
| `NFC.As`, `NFC.Ad`, `NFC.Bell` | Binärsensor + Ereignis | NFC Code Touch: Zutritt erlaubt, Zutritt abgelehnt, Klingel |
| andere | Sensor | Aus der Einheit, sonst keine |

Kürzel mit Baustein-Präfix wie `LS.P` sind erlaubt: Die Integration prüft `LS.P`, dann `P`.

## Alarmanlage und NFC Code Touch
**Alarmanlage (`AL.S`).** Logge den Ausgang `S` des Bausteins Alarmanlage: `HA;Flur;Alarm_status;AL.S;<v>`. Die Integration übersetzt den Wert:

| Wert | Zustand |
|---|---|
| 0 | Entschärft |
| 1 | Aktiviert mit Bewegungsmeldern |
| 2 | Aktiviert ohne Bewegungsmelder |

Ein unbekannter Wert zeigt den Zustand *unbekannt*. Neben dem Status ist der Binärsensor „… scharf“ bei 1 und 2 ein (Option).

Das Kürzel `S` allein ist nicht die Alarmanlage: Viele Bausteine haben einen Ausgang `S` mit anderer Bedeutung. Schreibe immer `AL.S`.

**Alarmgrund (`TXT`).** Logge den Textausgang mit dem Grund: `HA;Flur;Alarm_grund;TXT;<v>`. Der Text darf `;` enthalten. Ein leerer Text zeigt `–`.

**NFC Code Touch.** Logge diese vier Ausgänge (Beispiel mit zwei Geräten in einem Raum):

| Ausgang | Text |
|---|---|
| `As` Zutritt erlaubt | `HA;Eingang;Tor_Zutritt_ok;NFC.As;<v>` |
| `Ula` Benutzer | `HA;Eingang;Tor_Zutritt_Benutzer;NFC.Ula;<v>` |
| `Ad` Zutritt abgelehnt | `HA;Eingang;Tor_Zutritt_abgelehnt;NFC.Ad;<v>` |
| `Bell` Klingel | `HA;Eingang;Tor_Klingel;NFC.Bell;<v>` |

Jeder Impuls (Wert ≠ 0) erzeugt ein Ereignis auf der Ereignis-Entität „… Ereignis“ und das Ereignis `loxone_logger_impulse` (Option). Bei `NFC.As` wartet die Integration 1 Sekunde und fügt den Benutzer aus `NFC.Ula` im selben Raum an. Bei zwei Code Touch in einem Raum nimmt sie den `NFC.Ula`-Wert, dessen Name gleich beginnt (`Tor_…` → `Tor_…`). Nimm verschiedene Namensanfänge, zum Beispiel `Tor_` und `Tuer_`.

Loxone sendet `Ula` nur, wenn sich der Text ändert. Der Impuls `As` löst aus; `Ula` liefert nur den Namen. Es kommen nur Namen von Tags und Codes an, nie ein Code selbst.

Andere Ausgänge (`Cla`, `Tla`, `Unla`, `Uidla`, `Nlo`, `Nco`) sind nicht nötig: Home Assistant ergänzt die Zeit selbst.

## Lichter
Loxone sendet pro Lichtkreis eine Zahl. Das Format hängt von der Lichtart ab:

| Art | Wert | Beispiel |
|---|---|---|
| Schalter | 0 / 1 | `1` |
| Dimmer | 0 … 100 % | `45` |
| RGB | Blau% · 1 000 000 + Grün% · 1000 + Rot% | `47080054` = R 54, G 80, B 47 |
| Tunable White | 200 000 000 + Helligkeit% · 10 000 + Kelvin | `200702700` = 70 %, 2700 K |

Mit dem Kürzel `Lc` **lernt** die Integration die Art aus den Werten. Die Art wird nur genauer, nie ungenauer. Zwei Fälle sehen zuerst gleich aus: reines Rot (sendet 0 … 100 wie ein Dimmer) und der Wert 1 (Ein oder Dimmer 1 %). Der erste eindeutige Wert korrigiert das. Nimm `Lc.rgb` usw., wenn die Art sofort feststehen soll.

Version 0.1 zeigt ein Licht als Sensor zum Lesen: Zustand = Helligkeit in %, Attribute `is_on`, `rgb_color`, `color_temp_kelvin`, `light_kind`.

**Smart Aktoren senden über den Logger keine Farbe.** Loxone codiert die Farbe eines Smart Aktors intern; `<v>` liefert nur 0 oder eine Stimmungsnummer. Für Lichter an einer Lichtsteuerung nimm PyLoxone mit der Option für LightControllerV2-Unterkanäle. Nimm den Logger für Werte, die nicht in der Visualisierung sind.

## Optionen
Alle Optionen haben im Dialog eine Beschreibung.

| Option | Standard | Wirkung |
|---|---|---|
| Nur diesen Absender annehmen | leer | Ignoriert Datagramme von anderen IP-Adressen. Empfohlen. |
| Empfangsadresse | Automatisch | Die Adresse von Home Assistant, die die Zeilen empfängt. *Automatisch* nimmt die Hauptadresse. *Alle Netzwerkkarten* ist nicht empfohlen. |
| Vor offenem Empfänger warnen | ein | Meldung unter Reparaturen, solange der Empfänger jeden Absender annimmt oder auf allen Netzwerkkarten empfängt. Der Dialog schlägt den Absender vor. |
| Neue Werte sofort anlegen | ein | Aus: Neue Werte warten unter Reparaturen, bis du sie bestätigst. |
| Lichtart automatisch erkennen | ein | Lernt die Art bei `Lc`. |
| Räume den Bereichen zuordnen | ein | Ein neues Raum-Gerät kommt in den Bereich mit gleichem Namen. |
| Für jeden Wert ein Ereignis senden | aus | Ereignis `loxone_logger_received` (zum Mitschauen und für Automationen). |
| Verwaist nach | 30 Tage | Werte, die so lange nichts senden, erscheinen unter Reparaturen. |
| Verwaiste Werte automatisch löschen | aus | Ein: ohne Rückfrage. |
| Höchstzahl der Werte | 1000 | Schutz vor einer Flut neuer Namen. |
| Alarm: Sensor „scharf“ anlegen | ein | Binärsensor neben `AL.S`. |
| NFC Code Touch: Ereignisse anlegen | ein | Ereignis-Entität und Ereignis `loxone_logger_impulse` für `NFC.As`, `NFC.Ad`, `NFC.Bell`. |
| Umbenennungen vorschlagen | aus | Ein: Reparaturen schlägt vor, die alte Entität zu behalten, wenn ein Wert im selben Raum umbenannt scheint. Aus ist empfohlen: Der Logger sendet nur bei Änderung, darum können Vorschläge falsch sein. |
| Nicht angenommene Zeilen melden | aus | Reparatur-Meldung mit Objekt, Grund und Lösung. Verschwindet nach 24 Stunden ohne solche Zeile. |

## Ankommende Daten sehen
- **Diagnose-Sensoren** am Gerät *Loxone Logger*: empfangene Werte, verworfene Zeilen, ignorierte Datagramme, letzter Wert, bekannte/wartende/verwaiste Werte, unbekannte Kürzel, Probleme.
- **Probleme:** Der Sensor *Probleme* zählt die Loxone-Objekte, deren Zeilen Home Assistant nicht annimmt (oder ohne Typ annimmt). Das Attribut `objects` nennt pro Objekt Grund und Lösung. Eine gute Zeile vom Objekt entfernt den Eintrag. Probleme älter als 24 Stunden verschwinden. Dashboard-Karte (Entitäts-ID an deine anpassen):
  ```yaml
  type: markdown
  title: Loxone Logger – Probleme
  content: >
    {% set rows = state_attr('sensor.loxone_logger_udp_7000_probleme', 'objects') or [] %}
    {% if rows %}| Objekt | Grund | Lösung |
    |---|---|---|
    {% for r in rows %}| {{ r.room }} · {{ r.name }} · {{ r.code }} | {{ r.reason_text }} | {{ r.solution }} |
    {% endfor %}{% else %}Keine Probleme.{% endif %}
  ```
- **Live:** Ereignis-Option einschalten, dann Entwicklerwerkzeuge → Ereignisse öffnen und `loxone_logger_received` abonnieren.
- **Protokoll:** `logger: logs: custom_components.loxone_logger: debug` in `configuration.yaml` eintragen.
- **Diagnose herunterladen:** Einstellungen → Geräte & Dienste → Loxone Logger → ⋮ → Diagnose herunterladen.

## Vor der Installation testen
`tools/listen.py` zeigt, was der Logger an einen PC sendet:
```bash
python3 tools/listen.py --port 7000
```
Setze die Logger-Adresse auf die IP dieses PCs. `tools/send_lines.py` sendet Beispielzeilen an Home Assistant:
```bash
python3 tools/send_lines.py <ha-ip> 7000 demo
```

## Einrichtung ändern
Einstellungen → Geräte & Dienste → Loxone Logger → ⋮ → **Neu konfigurieren**. Ändere Port, Präfix, Absender oder Empfangsadresse. Deine Werte und Entitäten bleiben. Wenn du den Port änderst, ändere auch die Logger-Adresse in Loxone Config.

## Aktualisierung der Daten
Der Miniserver sendet bei jeder Änderung eines Objekts eine Zeile. Home Assistant aktualisiert die Entität sofort (Push). Nichts wird abgefragt. Die Diagnose-Sensoren aktualisieren alle 10 Sekunden.

## Unterstützte Geräte
Jeder Loxone Miniserver (Gen 1 und Gen 2) mit einem Logger mit UDP-Ziel. Jedes Objekt, das einen Logger nutzen kann, funktioniert: digitale und analoge Ein- und Ausgänge, Lichtkreise, Relais, Status der Alarmanlage (`AL.S`) und der NFC Code Touch.

## Anwendungsfälle und Beispiele
- Werte in Home Assistant sehen, die nicht in der Loxone-App sind, zum Beispiel einen einzelnen Lichtkreis oder ein Relais.
- Den Verlauf von Loxone-Werten in Home Assistant speichern (Statistik, Energie, CO₂).
- Eine Automation starten, wenn der NFC Code Touch Zutritt gibt:
  ```yaml
  triggers:
    - trigger: event
      event_type: loxone_logger_impulse
      event_data:
        type: access_granted
  actions:
    - action: notify.notify
      data:
        message: "Tür geöffnet von {{ trigger.event.data.user }}"
  ```

## Fehlerbehebung
- **Es kommen keine Werte an:** Prüfe die Logger-Adresse in Loxone Config (`/dev/udp/<HA-IP>/<Port>`). Schau den Sensor *Empfangene Werte* an. Starte `tools/listen.py` auf einem PC und sieh, was der Miniserver sendet.
- **Zeilen werden abgewiesen:** Öffne den Sensor *Probleme*. Jede Zeile nennt Objekt, Grund und Lösung.
- **„Port ist nicht frei“:** Ein anderes Programm nutzt den Port. Wähle mit **Neu konfigurieren** einen anderen Port und ändere die Logger-Adresse in Loxone Config.
- **Falscher Absender:** Der Sensor *Ignorierte Datagramme* (standardmässig aus, schalte ihn beim Gerät ein) zeigt den letzten Absender. Korrigiere den Absender-Filter mit **Neu konfigurieren**.

## Sicherheit und Datenschutz
- **Nur lokal.** Die Integration hört auf einem UDP-Port an einer Adresse von Home Assistant. Keine Cloud, keine Telemetrie, keine ausgehenden Verbindungen.
- **Nichts verlässt dein Netzwerk.** Die Werte bleiben in Home Assistant. Die Integration braucht kein Passwort, kein Token und keinen Schlüssel.
- **Nur lesen.** Sie sendet nie Befehle an den Miniserver.
- **Strenge Prüfung.** Jedes Datagramm ist in der Grösse begrenzt. Raum, Name und Kürzel müssen erlaubten Mustern entsprechen. Nichts wird ausgeführt.
- **Schütze den Port.** UDP hat keine Anmeldung. Stell den Absender-Filter auf deinen Miniserver und öffne den Port nicht ins Internet.

Details und wie du eine Sicherheitslücke meldest: [SECURITY.md](SECURITY.md).

## Integration entfernen
1. Einstellungen → Geräte & Dienste → Loxone Logger → ⋮ → **Löschen**. Home Assistant entfernt die Entitäten und die gespeicherten Werte.
2. Im Marketplace deinstallieren (oder HACS → Loxone Logger → ⋮ → **Entfernen**), danach Home Assistant neu starten.
3. Entferne in Loxone Config den Logger bei den Objekten oder lösche den Logger.

## Grenzen
- UDP hat keine Anmeldung. Nutze den Absender-Filter, lass die Empfangsadresse auf *Automatisch* und öffne den Port nicht ins Internet. Siehe [SECURITY.md](SECURITY.md).
- Der Logger sendet und vergisst. Startet Home Assistant während einer Änderung neu, fehlt diese Änderung. Der letzte bekannte Wert wird wiederhergestellt.
- Die Integration liest nur. Sie kann keine Lichter oder Ausgänge schalten. Dafür gibt es PyLoxone.

## Dank
Aufbau und Benennung orientieren sich an [PyLoxone](https://github.com/JoDehli/PyLoxone) (Apache 2.0). Es ist kein Code übernommen. Loxone ist eine Marke der Loxone Electronics GmbH. Dieses Projekt steht in keiner Verbindung zu Loxone.

<!-- magi-builds-more:start:de -->
## Mehr von magi builds

| Projekt | Was es macht |
|---|---|
| [Family Planer](https://github.com/magi1982/ha-family-planer) | Ämtli mit fairen Münzen, Belohnungen, Kalender, Stundenplan und Tierchen – das Familien-Dashboard für Home Assistant. |
| [Family Lists](https://github.com/magi1982/ha-family-lists) | Alle To-do- und Einkaufslisten, sortiert wie die Gänge im Laden – mit optionaler sicherer Webseite. |
| [Bifrost](https://github.com/magi1982/ha-bifrost) | Lokale, erklärbare Anwesenheitserkennung: Ist das Haus leer? Mit Sicherheit und Begründung. |
| [Worldmap](https://github.com/magi1982/ha-worldmap) | Alle Reisen auf einer Karte – aus GPS, Fotos und Google Timeline, mit Reisefilm und Postkarten. |
<!-- magi-builds-more:end:de -->
