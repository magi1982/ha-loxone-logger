# NEXT – Loxone-Logger-Integration für Home Assistant (Arbeitstitel)

Stand: 01.12.2026 · Status: **0.2.0 gebaut (Testversion, „mach es“ am 01.12.2026)** – erster Test mit echtem Logger gemacht, siehe unten

## Umgesetzt in 0.1.0
- UDP-Empfänger, Parser (Kennung irgendwo in der Zeile, letzter Treffer zuerst), Kürzel-Tabelle, Einheit → Geräteklasse.
- Lichter: Zerlegen RGB/Tunable White, lernende Erkennung, `Lc.sw/.dim/.rgb/.tw`; Anzeige als Sensor (nur lesen).
- Ein Gerät pro Raum, Bereich per Namensvergleich (ä = ae).
- Werte + Lichtart gespeichert und nach Neustart wiederhergestellt.
- Reparaturen: neue Werte bestätigen (Option), verwaiste löschen (Auswahl-Dialog, kein Sofort-Knopf), Umbenennung übernehmen (Entitäts-ID + Verlauf bleiben), Grenze erreicht.
- Optionen mit Beschreibung, Diagnose-Sensoren, Diagnose-Download, Ereignis `loxone_logger_received`.
- Werkzeuge `tools/listen.py`, `tools/send_lines.py`; CI mit ruff, pytest, bandit, hassfest, HACS, gitleaks.

## Umgesetzt in 0.2.0
- `AL.S` (Alarmanlage, Ausgang `S`): Enum-Sensor 0 Entschärft · 1 Aktiviert mit BWM · 2 Aktiviert ohne BWM; dazu Binärsensor „… scharf“ (Option).
- `TXT` / `XY.TXT`: freier Text, darf `;` enthalten und leer sein (`–`), wird nie als Zahl gelesen, Steuerzeichen raus, max. 255 Zeichen.
- NFC Code Touch: `NFC.Ula` (Text), `NFC.As` / `NFC.Ad` / `NFC.Bell` (Binärsensor + Ereignis-Entität + Bus-Ereignis `loxone_logger_impulse`, Option). Bei `As` nach 1 s der Benutzer aus `Ula` im selben Raum (gleicher Namensanfang bei zwei Geräten).
- Zusatz-Entitäten über Suffix in der unique_id (`<key>|armed`, `<key>|event`); Option aus → Zusatz-Entitäten werden entfernt; Umbenennung übernimmt auch die Zusatz-Entitäten.

## Umgesetzt in 0.2.8 („mach es“ am 04.12.2026)
- **CodeQL-Meldung „Binding a socket to all network interfaces“** (config_flow.py, Port-Test) behoben.
- Neue Option **Empfangsadresse**: Automatisch (Standard, Hauptadresse von HA), eine eigene Adresse von HA oder Alle Netzwerkkarten (nicht empfohlen). Port-Test und Empfänger nutzen dieselbe Adresse. Bestehende Einrichtungen wechseln auch auf Automatisch.
- Neue Reparatur-Meldung **„Empfänger einschränken“** (Option, Standard ein): solange kein Absender-Filter gesetzt ist oder auf allen Netzwerkkarten empfangen wird. Der Dialog schlägt den Absender mit den meisten Datagrammen vor und speichert Adresse + Filter.

## Ergebnisse vom ersten Test (01.12.2026, Beispieldaten)
- Zeile: `<Datum Zeit>;<Objekt-Bezeichnung>;HA;Raum;Name;Mo;1` – Objekt-Bezeichnung kommt automatisch mit, kein Miniserver- oder Logger-Name. Parser passt.
- `<v>` ist der offizielle Platzhalter und liefert bei Digitalwerten 1 und 0 → **ein** Text in „Meldung bei EIN/Analogänderung“ reicht.
- `<v.1>`, `<v.2>` für Nachkommastellen; `<v.t>` Zeitdauer, `<v.u>` Datum/Uhrzeit.
- **Smart Aktoren**: `<v>` liefert 0 bzw. eine Stimmungsnummer, keine Farbe → Lichter an Lichtsteuerungen über PyLoxone (Unterkanäle), Logger für nicht visualisierte Werte.

## Umgesetzt in 0.2.4 („mach es“ am 01.12.2026)
- **Einheiten als Kürzel:** Heute ist `ppm`, `kW`, `kWh`, `W`, `Wh`, `V`, `A`, `lx`, `°C` nur als Einheit *nach* der Zahl bekannt. Als Kürzel (`HA;Bad;CO2;ppm;<v>`) landen sie bei „Unbekannte Kürzel“ und die Entität hat keine Einheit, keine Geräteklasse, keine Statistik. → Jede Einheit aus `UNIT_SPECS` auch als Kürzel annehmen. Test: `ppm` als Kürzel → CO₂-Sensor mit ppm.
- **CO₂:** `ppm` → Geräteklasse `carbon_dioxide` (als Kürzel und als Einheit). Zusätzlich Kürzel `CO2`.
- **Bestehende Entitäten:** Nach dem Update bekommen schon angelegte Werte die neue Einheit und Klasse (gleiche unique_id, Verlauf bleibt).
- Beobachtung Test 01.12.: `NFC.Ula` mit `<v>` liefert `1` statt Benutzername → prüfen, welcher Platzhalter den Text liefert (`<v>` am Textausgang? Statusbaustein?).

## Umgesetzt in 0.2.5 („mach es“ am 01.12.2026): Zeigen, was nicht angenommen wird
Problem: Abgewiesene Zeilen sieht man heute nur als Zahl (`Verworfene Zeilen`, Grund-Zähler) oder im Diagnose-Download. Man weiss nicht, **welches Loxone-Objekt** betroffen ist und **was man ändern muss**.
- **Sensor „Probleme“** (Diagnose): Zustand = Anzahl betroffener Objekte. Attribut `objects`: pro Objekt (Raum;Name;Kürzel bzw. Objekt-Bezeichnung) Grund, Anzahl, letzte Zeile (gekürzt), Zeitpunkt, Lösungshinweis. Max. 50 Objekte, älteste fallen weg. Nach Neustart leer (nur Laufzeit).
- **Gründe mit Hinweis (DE/EN übersetzt):** falsches Kürzel → erlaubte Kürzel nennen · Raum/Name mit Leerzeichen oder Sonderzeichen → `_` verwenden · zu wenige Felder → Format `HA;Raum;Name;Kürzel;<v>` · unbekanntes Kürzel (angenommen, aber ohne Typ) → passendes Kürzel vorschlagen · Grenze erreicht · fremder Absender.
- **Reparatur-Meldung** „Loxone-Zeilen werden nicht angenommen“ mit derselben Liste; verschwindet von selbst, wenn 24 h keine Abweisung mehr kam (Option: an/aus).
- **Dashboard-Karte** (Markdown, Vorlage in README): Tabelle Objekt · Grund · Lösung.
- Datenschutz: Zeilen kommen nur aus dem eigenen Miniserver; Anzeige nur lokal in HA, Text auf 120 Zeichen gekürzt, Steuerzeichen entfernt.
- Gleich mitprüfen: Umbenennungs-Vorschlag ist zu locker (gleicher Name „CO2“ in anderem Raum → Vorschlag). Regel verschärfen: anderer Raum nur, wenn der alte Wert danach nie mehr kam und der neue schon mehrmals.

## Nach dem Test klären
- Dezimaltrenner bei `<v.1>` (Punkt oder Komma) – Parser kann beides.
- RGB-Wert von Standard-Aktoren mit `<v>`: ganze Zahl oder Exponent? Sonst `<v.0>` empfehlen.
- Umlaute: UTF-8 oder Windows-1252?
- Was sendet `NFC.Ula` mit `<v>` genau, und kommt `Ula` vor oder nach `As`? (1 s Wartezeit ggf. anpassen)
- Haben Alarm-Baustein und NFC Code Touch ein eigenes Logging-Feld, oder braucht es Merker?

## Umgesetzt in 0.3.2 („mach es“ am 06.12.2026): Downloads zählen über Release-zip
- **Was:** Bei jedem Release hängt ein Workflow automatisch ein zip an (`loxone_logger.zip` mit dem Inhalt von `custom_components/loxone_logger`). In `hacs.json` kommen `"zip_release": true` und `"filename": "loxone_logger.zip"`. HACS lädt dann genau dieses zip.
- **Warum:** Heute zählt GitHub keine Installationen (keine Release-Dateien → 0 Downloads; HACS lädt das Repo-Archiv, das wird nicht gezählt). Mit dem zip zählt GitHub jeden Download pro Release (`download_count` über die API).
- **Grenzen:** zählt Downloads, nicht Nutzer – jedes Update zählt neu; manuelle Installationen fehlen. Für aktive Installationen zusätzlich die Home-Assistant-Analytics anschauen (nur Nutzer mit eingeschalteten Analytics, also eine Untergrenze).
- **Prüfen bei der Umsetzung:** Release-Workflow erweitern (zip bauen + anhängen), Version im zip = Tag; HACS-Validierung und hassfest grün; Test, der `hacs.json` und den Dateinamen prüft; README EN/DE: Installation unverändert.
- **Optional:** kleines Skript `tools/download_stats.py` (Downloads pro Release, nur lesend, ohne Token) oder Anzeige im Diagnose-Download.
- **Einstellung nötig?** Nein – betrifft nur die Auslieferung, nicht die Nutzer.

## Ideen für später
- Taster als Ereignis (`DI` oder eigenes Kürzel) für „manuelle Bedienung“.
- Briefkasten (MailBox-Baustein).
- **Fehler:** Löscht man eine einzelne Entität in HA, behält die Integration den gespeicherten Wert. Der alte Wert
  bleibt so Partner für Zutritt/Klingel (Benutzer) und die Entität kommt nach einem Neustart zurück.
  Idee: auf das Löschen im Entitäts-Register reagieren und den Wert vergessen (wie `remove_room_device`). Test dazu.
- Klingel bleibt auf „On“, wenn die „0“ nicht kommt. Idee: Impulse (`NFC.Bell`, `NFC.As`) nach ein paar Sekunden
  selbst auf „Off“ setzen (Option mit Beschreibung).

## Später
- UDP-Senden HA → Loxone, eigene Seite, Websocket-Teil.
- Startwerte nach Neustart über Websocket holen.

## Entscheidungen (01.12.2026)
- **Nur den Logger bauen.** Eigenständige Integration, kein Fork von PyLoxone, keine Änderungen an fremdem Code.
- PyLoxone bleibt (falls genutzt) separat installiert; UDP-Senden an Loxone, eigene Seite und Websocket-Teil sind **später/optional**.
- **PyLoxone (Apache 2.0) dient als Vorlage** für Aufbau, Struktur, Benennung, Tests und Übersetzungen. Wird Code übernommen: Lizenz-/Copyright-Hinweis behalten und Datei als geändert markieren, README nennt die Quelle.
- Hinweis: PyLoxone bekommt Farben über den Websocket als Text (`hsv(h,s,v)`, `temp(helligkeit,kelvin)`); der Logger liefert dagegen die **numerischen Ausgangswerte** (siehe Lichter). Parser daher nicht direkt übernehmbar, Umrechnungs-Helfer (z. B. Farbtemperatur) schon.

## Ziel
Beliebige Loxone-Werte (Ein-/Ausgänge, jede einzelne Lampe, Relais, Sensoren, Status) live in Home Assistant als Entitäten – **ohne** Visualisierung in der Loxone-App, **ohne** viele virtuelle Ausgänge, **ohne** den Miniserver zu belasten.

## Prinzip
- In Loxone Config **ein** Logger (Mitteilungen → Logger), Adresse `/dev/udp/<HA-IP>/<Port>`.
- Beim gewünschten Objekt (Peripherie-Objekt, nicht Baustein-Pin) im Eigenschaftenfenster unter **Logging/Mail/Call/Track** den Logger wählen und einen Text nach Namensschema eintragen.
- Miniserver sendet bei jeder Änderung eine UDP-Zeile („push and forget“), sehr wenig Last.
- Eigene HA-Integration (HACS, Custom Integration – keine App) hört auf den UDP-Port, erkennt neue Kennungen und legt Entitäten an.

## Was der Logger sendet (Recherche, noch per Test bestätigen)
- Objektname wird **nicht** automatisch mitgeschickt → Text pro Objekt nötig.
- Bekanntes Beispiel (Syslog): `… Loxone_Miniserver 33:38;Logger_Fenster;FK_10_Buero_AUF` → Miniserver-Name, mm:ss, **Logger-Name**, eigener Text.
- Platzhalter: Loxone-Doku `<v>`, LoxBerry-Doku `\v` → testen.
- Keine periodische Wiederholung → nach HA-Neustart fehlen Werte bis zur nächsten Änderung.

## Namensschema
`HA;<Raum>;<Name>;<Kürzel>;<Wert>`

- `HA` = Kennung/Version (später `HA2;` möglich), fremde Logger-Zeilen werden ignoriert.
- Raum = HA-Bereich (gleich schreiben wie in HA → automatische Zuordnung).
- Name = im Raum eindeutig. Raum + Name = feste unique_id.
- Kürzel = **Loxone-eigenes Kürzel** (Baustein-Pin bzw. Hardware-Typ); Integration übersetzt per Mapping-Tabelle.
- Regeln: kein `;`, keine Leerzeichen, bis zum Test ae/oe/ue statt Umlaute.
- Bei mehrdeutigen Kürzeln Baustein-Präfix, z. B. `LS.P`.

Beispiele (Beispieldaten):
- Bewegungsmelder: EIN `HA;Buero;BWM;Mo;1` / AUS `HA;Buero;BWM;Mo;0`
- Lux: `HA;Buero;Lux;Br;<v>`
- Fensterkontakt: `HA;Bad;Fenster;Dwc;1` / `…;0`
- Jalousie: `HA;Wohnen;Storen;Pos;<v>`
- Freier Sensor: `HA;Keller;Feuchte;AI;<v>`
- Licht: `HA;Kueche;Insel;Lc;<v>`

## Mapping-Tabelle (Start)
| Kürzel | HA-Entität | Einheit/Klasse |
|---|---|---|
| Mo | binary_sensor | motion |
| P | binary_sensor | presence/occupancy |
| Br | sensor | lx (illuminance) |
| Dwc | binary_sensor | window |
| Pos | sensor | % |
| Q / DQ / DI | binary_sensor | an/aus |
| AQ / AI | sensor | ohne Einheit (überschreibbar) |
| Lc / Lc.* | siehe Lichter | |
| unbekannt | sensor | ohne Einheit |

## Lichter – Formate (laut Loxforum, Stand Recherche 01.12.2026)
| Lichtart | Wertformat | Beispiele |
|---|---|---|
| Ein/Aus | 0 / 1 | |
| Dimmer | 0–100 (%) | 50 |
| RGB (Lichtsteuerung) | **Blau% · 1 000 000 + Grün% · 1000 + Rot%**, führende Nullen fallen weg; Bereich 0 … 100 100 100 | Weiss 100 % = 100100100; Blau 50 % = 50000000; **Rot 100 % = 100** |
| Tunable White / Lumitech | **200 000 000 + Helligkeit% · 10 000 + Kelvin**; Kelvin in der App 2700–6500; kleinster Wert 200 002 700 | 100 % / 2700 K = 201002700; 70 % / 2700 K = 200702700 |
| Smart Aktor RGBW | im Forum sehr grosse Zahlen (z. B. 1152932499723150336) als Eingabewerte genannt – Ausgabe-/Logger-Format **ungeklärt**, testen | |

Zerlegen:
- RGB: Rot = Wert mod 1000; Grün = (Wert div 1000) mod 1000; Blau = Wert div 1 000 000.
- Tunable White: x = Wert − 200 000 000; Helligkeit = x div 10 000; Kelvin = x mod 10 000.

## Lichter – automatische Erkennung (lernend)
Kürzel einfach `Lc`; Integration erkennt die Lichtart selbst. Lichtart wird nur **genauer**, nie zurückgestuft:
- ≥ 200 000 000 → Tunable White (eindeutig)
- \> 100 → RGB (eindeutig, Dimmer/Schalter gehen nie über 100)
- 2–100 → mindestens Dimmer
- nur 0/1 → vorläufig Schalter

Mehrdeutig bleiben nur:
- **reines Rot**: RGB mit Grün = Blau = 0 sendet 0–100 wie ein Dimmer (führende Nullen fallen weg).
- **1**: Ein oder Dimmer 1 %.
→ Wird spätestens beim ersten „richtigen“ Wert korrigiert. Optional explizit: `Lc.sw`, `Lc.dim`, `Lc.rgb`, `Lc.tw`.
→ **Einstellungen**: „Lichtart automatisch erkennen“ (an/aus) und Lichtart pro Entität manuell überschreiben – jeweils mit Beschreibung.
- Phase 1 nur **lesen** → Sensor mit Attributen (Helligkeit, RGB, Kelvin), keine steuerbare `light`-Entität. Steuern ggf. später über Websocket.

## Integration – Funktionen (Ideen)
1. Einrichtung: UDP-Port, optional Miniserver-Name/Filter, Kennung (`HA`).
2. Neue Kennungen → Entität. **Einstellung**: „Neue Werte automatisch übernehmen“ oder „erst als gefunden anzeigen, bestätigen“.
3. Bereich automatisch aus Raum.
4. Letzte Werte und erkannte Lichtart speichern/wiederherstellen (RestoreEntity) nach HA-Neustart.
5. Später: beim Start aktuelle Werte für visualisierte Objekte über Websocket holen.
6. Diagnose: zuletzt empfangene Zeilen, unbekannte Kürzel, fehlerhafte Zeilen.
7. Anleitung (EN + DE): Logger anlegen, Texte, Massenänderung, Firewall/VLAN (UDP Miniserver → HA-Port erlauben).
8. Später/optional: Loxone Config MCP (ab Config 17.3, Partner) zum automatischen Setzen von Logger + Text.

## Test vor Entwicklung (nächster Schritt)
1. Config UDP-Monitor auf PC, Port 7000 (oder `nc -ul 7000`).
2. Logger `/dev/udp/<PC-IP>/7000`.
3. Bewegungsmelder mit `HA;Test;BWM;Mo;1` / `…;0`.
4. Dimmerkanal mit `HA;Test;Spot;Lc;<v>` (und Variante `\v`).
5. Ein RGB-Kreis (inkl. reines Rot), ein Tunable-White-Kreis, ein Smart-Aktor-RGBW-Ausgang, ein Objekt ohne Text, Umlaut-Test.
6. Empfangene Zeilen notieren (anonymisiert: Beispiel-IP, Beispielnamen) → Parser-Format festlegen.

## Offene Fragen
- Exaktes UDP-Zeilenformat (Zeitstempel, Miniserver-Name, Logger-Name)?
- `<v>` oder `\v`? Nachkommastellen?
- Umlaute/UTF-8?
- Loggen Bausteine selbst (Eigenschaft Logger am Baustein) – was genau?
- Smart Aktor RGBW / Air-/Tree-Leuchten: welches Format kommt im Logger an?
- Kommt der RGB-/TW-Wert im Logger als ganze Zahl oder mit Nachkommastellen/Exponent?

## Arbeitsweise (gilt für die Umsetzung)
- [ ] Security-Check bei jedem Update (Eingabeprüfung der UDP-Zeilen, nur lokales Netz, keine Geheimnisse im Code, Abhängigkeiten prüfen)
- [ ] Tests für Parser, Mapping, Lichterkennung – alle grün vor Auslieferung
- [ ] Datenschutz: nur Beispieldaten in Code, README, Screenshots, Commits
- [ ] HA-/HACS-Best-Practices (Config Flow, Options Flow, unique_id, Diagnose)
- [ ] Doku: README EN + DE ausführlich, Changelog/Release Notes EN
- [ ] Vor jedem Release/Veröffentlichung fragen
