<p align="center">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/banner.de.png" width="100%" alt="Loxone Logger – jeder Loxone-Wert in Home Assistant, per UDP">
</p>

<h1 align="center">Jeder Loxone-Wert in Home Assistant – mit einem Logger.</h1>

<p align="center">
  <a href="https://github.com/magi1982/ha-loxone-logger/releases"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmagi1982%2Fha-loxone-logger%2Fmain%2Fcustom_components%2Floxone_logger%2Fmanifest.json&amp;query=%24.version&amp;label=version&amp;color=1E63E9&amp;style=for-the-badge" alt="Version"></a>
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-2025.1%2B-18A0D8?style=for-the-badge" alt="Home Assistant"></a>
  <a href="https://github.com/magi1982/ha-loxone-logger/actions/workflows/ci.yaml"><img src="https://img.shields.io/github/actions/workflow/status/magi1982/ha-loxone-logger/ci.yaml?branch=main&amp;label=CI&amp;style=for-the-badge" alt="CI"></a>
  <a href="https://github.com/magi1982/ha-loxone-logger/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-2DA44E?style=for-the-badge" alt="License: MIT"></a>
</p>

<p align="center">
  <a href="README.md"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/pill-en-off.png" height="32" alt="English"></a>
  <a href="README.de.md"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/pill-de-on.png" height="32" alt="Deutsch"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/stats-de-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/stats-de-light.png" width="100%" alt="Zahlen">
</picture>

> Stand: Home Assistant 2025.1 oder neuer · Qualitätsstufe: **Platinum** (Selbsteinschätzung, siehe [quality_scale.yaml](custom_components/loxone_logger/quality_scale.yaml))

Loxone Logger holt **jeden** Loxone-Wert nach Home Assistant: Eingänge, Ausgänge, jeden einzelnen Lichtkreis, Relais, Sensoren. Du musst die Werte **nicht** in der Loxone-App anzeigen und brauchst **keine** virtuellen Ausgänge. Der Miniserver sendet jede Änderung mit seinem eigenen **Logger** per UDP. Die Integration hört nur zu. Sie sendet nie Befehle an Loxone.

<!-- magi-glance:start -->
### Auf einen Blick

- **Was es macht:** Loxone Logger bringt jeden Wert eines Loxone Miniservers nach Home Assistant: Eingänge, Ausgänge, Lichtkreise, Relais, Sensoren und den Alarmzustand. Der Miniserver sendet jede Änderung mit einem Logger über UDP. Die Integration hört nur zu.
- **Für wen:** Loxone-Nutzer, die Loxone-Werte in Home Assistant wollen – ohne virtuelle Ausgänge und ohne jeden Wert in der Loxone-App anzuzeigen.
- **Was es ersetzt:** Eine lokale Alternative, die nur liest, statt eines virtuellen Ausgangs pro Wert. Läuft neben PyLoxone. Funktioniert mit Miniserver Gen 1 und Gen 2. Es braucht kein Loxone-Passwort.
<!-- magi-glance:end -->

## Das Wichtigste

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/tiles-de-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/tiles-de-light.png" width="100%" alt="Das Wichtigste">
</picture>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=magi1982&repository=ha-loxone-logger&category=integration"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/btn-install-de.png" height="48" alt="Zu Home Assistant hinzufügen"></a>
  <a href="https://buymeacoffee.com/magibuilds"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/btn-coffee-de.png" height="48" alt="Kaffee spendieren"></a>
</p>

> Echte Screenshots aus einer Home-Assistant-Installation. Raum- und Personennamen sind durch Beispiele ersetzt.

## So funktioniert es
1. Lege in Loxone Config **einen** Logger mit der Adresse `/dev/udp/<IP von Home Assistant>/<Port>` an.
2. Weise den Logger jedem gewünschten Objekt zu und schreibe einen kurzen Text nach festem Schema.
3. Der Miniserver sendet bei jeder Änderung eine Zeile. Home Assistant legt für jeden neuen Wert eine Entität an.

Der Miniserver sendet nur Änderungen und hält keine Verbindung offen. Die Last ist sehr klein.

## Installation

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=magi1982&repository=ha-loxone-logger&category=integration"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/btn-install-de.png" height="48" alt="Zu Home Assistant hinzufügen"></a>
  <a href="https://buymeacoffee.com/magibuilds"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/btn-coffee-de.png" height="48" alt="Kaffee spendieren"></a>
</p>

  <ul>
    <li><b>Home Assistant 2026.11 und neuer:</b> <i>Einstellungen → Marketplace</i> → «Loxone Logger» suchen → installieren. Noch nicht im Katalog? <i>Marketplace → Über Link hinzufügen</i> → <code>https://github.com/magi1982/ha-loxone-logger</code></li>
    <li><b>Home Assistant 2025.1 – 2026.10:</b> HACS → ⋮ → <i>Benutzerdefinierte Repositories</i> → <code>https://github.com/magi1982/ha-loxone-logger</code>, Typ <i>Integration</i> → installieren → Home Assistant neu starten.</li>
  </ul>
  <p><b>Danach:</b> <i>Einstellungen → Geräte &amp; Dienste → Integration hinzufügen → Loxone Logger</i>.</p>
  <p>UDP-Port (Standard <code>7000</code>), Kennung (Standard <code>HA</code>) und – empfohlen – die IP-Adresse deines Miniservers eingeben. Lass die <b>Empfangsadresse</b> auf <i>Automatisch</i>.</p>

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
| Neue Werte sofort anlegen | ein | Aus: Neue Werte warten unter Reparaturen, bis du sie bestätigst. Ohne Absender-Filter warten neue Werte immer unter Reparaturen und bekannte Werte behalten ihren Typ. |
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

<!-- magi-marketplace:start -->
## Schnellstart

1. Installiere **Loxone Logger** im Marketplace (*Einstellungen → Marketplace*) oder mit dem Knopf oben. Füge ihn unter *Einstellungen → Geräte & Dienste* hinzu.
2. Lege in Loxone Config einen Logger mit der Adresse `/dev/udp/<Home-Assistant-IP>/7000` an.
3. Gib den Logger den gewünschten Objekten und schreibe den Text `HA;<Raum>;<Name>;<Code>;<v>`. Jeder neue Wert wird eine Entität.

## Kompatibilität

| Punkt | Details |
|---|---|
| Home Assistant | 2025.1 oder neuer (Marketplace: ab 2026.11; ältere Versionen: HACS) |
| Installationsarten | Home Assistant OS, Container, Core und Supervised. Keine App (Add-on) nötig. Mit Container: Host-Netzwerk nutzen oder den UDP-Port freigeben. |
| Loxone | Miniserver Gen 1 und Gen 2 mit einem Logger mit UDP-Ziel. |
| Netzwerk | Der Miniserver muss Home Assistant im lokalen Netz auf einem UDP-Port erreichen (Standard 7000). |
| Sprachen | Deutsch und Englisch. |
| Grenzen | Nur lesen – schaltet nichts in Loxone. UDP hat keine Anmeldung; nutze den Absenderfilter und lass den Port lokal. |

## Häufige Fragen

### Wie bekomme ich Loxone-Werte in Home Assistant?

Installiere Loxone Logger. Lege in Loxone Config einen Logger mit UDP-Ziel auf Home Assistant an und gib ihn den gewünschten Objekten. Jede Änderung kommt als Entität in Home Assistant an.

### Brauche ich für jeden Loxone-Wert einen virtuellen Ausgang?

Nein. Ein Logger reicht für alle Objekte. Du musst die Werte auch nicht in der Loxone-App anzeigen.

### Kann ich damit Loxone-Lichter aus Home Assistant schalten?

Nein. Loxone Logger liest nur. Um Loxone aus Home Assistant zu schalten, nutze PyLoxone. Um Home-Assistant-Lichter aus Loxone zu schalten, nutze Loxone Light Bridge.

### Funktioniert es mit der Loxone-Alarmanlage und dem NFC Code Touch?

Ja. Der Alarmzustand (`AL.S`) und der NFC Code Touch haben eigene Codes. Siehe den Abschnitt zur Einbruchmeldeanlage.

Dokumentation als Webseite: [https://magi1982.github.io/ha-loxone-logger/](https://magi1982.github.io/ha-loxone-logger/) · Zusammenfassung für KI-Assistenten: [llms.txt](llms.txt)
<!-- magi-marketplace:end -->

<!-- magi-builds-more:start:de -->
## Mehr von magi builds

<p>
  <a href="https://github.com/magi1982/ha-family-planer"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-fp-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-fp-de-light.png" width="49%" alt="Family Planer"></picture></a>
  <a href="https://github.com/magi1982/ha-family-lists"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-fl-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-fl-de-light.png" width="49%" alt="Family Lists"></picture></a>
  <a href="https://github.com/magi1982/ha-bifrost"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-bf-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-bf-de-light.png" width="49%" alt="Bifrost"></picture></a>
  <a href="https://github.com/magi1982/ha-worldmap"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-wm-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-wm-de-light.png" width="49%" alt="Worldmap"></picture></a>
  <a href="https://github.com/magi1982/ha-loxone-light-bridge"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-lb-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-loxone-logger/main/docs/images/readme/more-lb-de-light.png" width="49%" alt="Loxone Light Bridge"></picture></a>
</p>
<!-- magi-builds-more:end:de -->
