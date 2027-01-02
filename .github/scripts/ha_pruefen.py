#!/usr/bin/env python3
"""HA-Prüfer: sucht im GANZEN Repo nach Stellen, die gegen die HA-Checkliste verstossen könnten.

Nur Standard-Bibliothek. Findet Kandidaten, der Agent bewertet sie (Checkliste:
wissen/security/ha-checkliste.md). Prüft Integrationen (custom_components/*) und Apps (*/config.yaml).

Aufruf: python3 scripts/ha_pruefen.py [Repo-Pfad]   (Standard: aktueller Ordner)
Exit-Code 1, wenn ein Fund der Stufe "hoch" dabei ist.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

# Module anderer Integrationen, die öffentlich und üblich sind (H13).
OEFFENTLICH = {
    "http", "websocket_api", "diagnostics", "frontend", "panel_custom", "webhook", "repairs", "network",
    "persistent_notification", "lovelace", "sensor", "binary_sensor", "light", "switch", "button", "select",
    "number", "text", "event", "todo", "calendar", "climate", "cover", "media_player", "tts", "conversation",
    "notify", "device_tracker", "person", "zone", "camera", "image", "update", "scene", "script",
    "automation", "recorder", "history", "logbook", "system_health", "bluetooth", "zeroconf", "ssdp", "dhcp",
    "usb", "mqtt", "hassio", "homeassistant", "group", "alarm_control_panel", "lock", "fan", "vacuum",
    "weather", "humidifier", "water_heater", "valve", "siren", "date", "time", "datetime", "input_boolean",
    "energy", "stt", "assist_pipeline", "ai_task", "application_credentials", "onboarding",
}
SCHREIBEND = re.compile(r"/(save|set|add|remove|delete|import|reset|change|update|pair|unpair|rollover|"
                        r"refresh|assign|optimize|sync|apply|create|move|clear|test|unlock|upload)\b")
funde: list[tuple[str, str, str, str]] = []  # (regel, stufe, ort, text)


def fund(regel: str, stufe: str, datei: pathlib.Path, zeile: int, text: str, basis: pathlib.Path) -> None:
    ort = f"{datei.relative_to(basis)}:{zeile}" if zeile else str(datei.relative_to(basis))
    funde.append((regel, stufe, ort, text))


def lesen(p: pathlib.Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def nr(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def integration(ordner: pathlib.Path, basis: pathlib.Path) -> None:
    domain = ordner.name
    py = sorted(ordner.rglob("*.py"))
    alles = {p: lesen(p) for p in py}
    gesamt = "\n".join(alles.values())

    # Eigene Prüf-Funktionen (Body enthält is_admin/Unauthorized) zählen als Rechte-Prüfung.
    funktionen = {m.group(1): m.group(0) for t in alles.values() for m in
                  re.finditer(r"\n(?:async )?def (\w+)\(.*?(?=\n(?:async )?def |\n@|\nclass |\Z)", t, re.S)}
    pruefung = r"is_admin|Unauthorized|ERR_UNAUTHORIZED|pin_required|check_pin|_token_ok"
    pruefer = {n for n, b in funktionen.items() if re.search(pruefung, b)}
    for _ in range(3):  # Helfer, die Prüf-Funktionen aufrufen, zählen auch
        pruefer |= {n for n, b in funktionen.items() if any(re.search(rf"\b{re.escape(x)}\(", b.split("\n", 2)[-1])
                                                          for x in pruefer)}
    hat_pruefung = re.compile(r"is_admin|Unauthorized|ERR_UNAUTHORIZED" +
                              "".join(rf"|\b{re.escape(n)}\(" for n in sorted(pruefer)))

    for p, t in alles.items():
        # H1 Services ohne Admin
        for m in re.finditer(r"hass\.services\.async_register\(\s*[A-Za-z_\.]+\s*,\s*([^,]+),\s*(\w+)", t):
            body = re.search(rf"def {re.escape(m.group(2))}\(.*?(?=\n\s*(?:async )?def |\Z)", t, re.S)
            if body and hat_pruefung.search(body.group(0)):
                fund("H1", "tief", p, nr(t, m.start()), f"Service {m.group(1).strip()} prüft selbst: besser "
                     "async_register_admin_service (klarer, von HA geprüft).", basis)
                continue
            fund("H1", "prüfen", p, nr(t, m.start()), f"Service {m.group(1).strip()} ohne Admin-Prüfung: "
                 "ändert er Daten? Dann async_register_admin_service.", basis)
        # H2 WebSocket-Befehle ohne require_admin
        for m in re.finditer(r"websocket_api\.websocket_command\(", t):
            start = max(0, t.rfind("\n\n", 0, m.start()))
            ende = t.find("\ndef ", m.start())
            ende2 = t.find("\nasync def ", m.start())
            ende = min(x for x in (ende, ende2, len(t)) if x != -1)
            kopf = t[start:ende]
            koerper = t[ende:ende + 1500].split("\n@", 1)[0]
            if "require_admin" in kopf or hat_pruefung.search(koerper):
                continue
            typ = re.search(r'"type"\)?\s*:\s*f?"([^"]+)"', t[m.start():m.start() + 300])
            name = typ.group(1) if typ else "?"
            stufe = "hoch" if SCHREIBEND.search(name) else "prüfen"
            fund("H2", stufe, p, nr(t, m.start()), f"WebSocket {name} ohne require_admin/is_admin", basis)
        # H3 Views ohne Login
        for m in re.finditer(r"requires_auth\s*=\s*False", t):
            fund("H3", "hoch", p, nr(t, m.start()), "View ohne Login: prüft JEDE Methode (auch GET) selbst?", basis)
        # H4 statische Pfade (immer ohne Login)
        for m in re.finditer(r"StaticPathConfig\(([^)]*)\)", t):
            arg = m.group(1)
            url = arg.split(",")[0]
            stufe = "hoch" if re.search(r"(?i)file|media|upload|avatar|photo|foto|image|bild|data|www", url) else "prüfen"
            fund("H4", stufe, p, nr(t, m.start()), f"Statischer Pfad ohne Login ({arg[:60]}): nur Code/Icons? "
                 "Fotos/Nutzerdaten → View mit Login oder async_sign_path.", basis)
        # H5 Panel für alle
        for m in re.finditer(r"require_admin\s*=\s*False", t):
            fund("H5", "prüfen", p, nr(t, m.start()), "Panel für alle Nutzer: prüft jeder schreibende Befehl Rechte?",
                 basis)
        # H6 Webhook ohne local_only
        for m in re.finditer(r"webhook\.async_register\(", t):
            if "local_only" not in t[m.start():m.start() + 400]:
                fund("H6", "prüfen", p, nr(t, m.start()), "Webhook ohne local_only=True", basis)
        # H9 Geheimnisse im Log
        for m in re.finditer(r"_LOGGER\.\w+\(([^\n]*)", t):
            if re.search(r"(?i)token|passw|secret|api_key|webhook_id|\bpin\b", m.group(1)):
                fund("H9", "prüfen", p, nr(t, m.start()), "Log-Zeile nennt Token/Passwort/PIN/Webhook?", basis)
        # H13 fremde Interna
        for m in re.finditer(r"from homeassistant\.components\.(\w+)(\.\w+)?\s+import", t):
            if m.group(1) not in OEFFENTLICH and m.group(1) != domain:
                fund("H13", "hoch", p, nr(t, m.start()), f"Import aus Integration '{m.group(1)}' (intern?)", basis)
        for m in re.finditer(r"async_entries\(\s*\"(\w+)\"", t):
            if m.group(1) != domain and "runtime_data" in t[m.start():m.start() + 600]:
                fund("H13", "hoch", p, nr(t, m.start()), f"Liest runtime_data von '{m.group(1)}' (intern)", basis)
        for m in re.finditer(r"getattr\(\s*\w+\s*,\s*[\"']runtime_data|async_get_entry\(", t):
            fenster = t[m.start():m.start() + 400]
            if "runtime_data" in fenster and re.search(r"\.domain\s*[!=]=\s*(?!DOMAIN\b)[\w\"']", fenster):
                fund("H13", "hoch", p, nr(t, m.start()), "Liest runtime_data einer fremden Integration (intern)", basis)
                break
        for m in re.finditer(r"hass\.data\[\s*\"(\w+)\"", t):
            if m.group(1) != domain:
                fund("H13", "hoch", p, nr(t, m.start()), f"Liest hass.data['{m.group(1)}'] (intern)", basis)
        # H22 Zeitstempel in Attributen
        for m in re.finditer(r"def (?:extra_state_attributes|_attributes)\(.*?(?=\n    (?:async )?def |\n    @|\nclass |\Z)", t, re.S):
            feld = re.search(r"[\"'](last_(?:received|seen|update[d]?|message|contact)|received_at|timestamp)[\"']", m.group(0))
            liste = " ".join(re.findall(r"_unrecorded_attributes[^=]*=\s*frozenset\((.*?)\)", t, re.S))
            if feld and feld.group(1) not in liste:
                fund("H22", "prüfen", p, nr(t, m.start() + feld.start()), f"Attribut '{feld.group(1)}' ändert sich bei "
                     "jeder Meldung? Dann in _unrecorded_attributes.", basis)
        # H14 Event-Loop, Netz, SSL, Code-Ausführung
        for muster, text, stufe in [
            (r"verify_ssl\s*=\s*False|ssl\s*=\s*False", "SSL-Prüfung aus", "hoch"),
            (r"aiohttp\.ClientSession\(", "Eigene ClientSession → async_get_clientsession(hass)", "prüfen"),
            (r"^\s*import requests|time\.sleep\(", "Blockierender Aufruf im Event-Loop?", "prüfen"),
            (r"\beval\(|\bexec\(|shell\s*=\s*True|os\.system\(", "Code-/Shell-Ausführung", "hoch"),
        ]:
            for m in re.finditer(muster, t, re.M):
                fund("H14", stufe, p, nr(t, m.start()), text, basis)

    # H8 Diagnose
    diag = ordner / "diagnostics.py"
    if not diag.exists():
        fund("H8", "tief", ordner, 0, "Keine diagnostics.py (Gold-Regel)", basis)
    else:
        t = lesen(diag)
        if "async_redact_data" not in t:
            persoenlich = r"entry\.(data|options)\b|\b(name|title|entity_id|message|text|lines?)\b"
            stufe = "hoch" if re.search(persoenlich, t) else "prüfen"
            fund("H8", stufe, diag, 0, "Diagnose ohne async_redact_data: nur Zahlen/Schalter? Sonst Namen, Orte, IDs "
                 "schwärzen.", basis)
        else:
            roh = [m for m in re.finditer(r'^\s+"(\w+)":\s*(?!async_redact_data|len\(|VERSION|\d)', t, re.M)]
            if roh:
                namen = ", ".join(m.group(1) for m in roh[:6])
                fund("H8", "prüfen", diag, nr(t, roh[0].start()), f"Felder ohne Schwärzung: {namen} – "
                     "enthalten sie Namen, Texte, Log-Zeilen, IPs?", basis)
        if not any("diagnostics" in lesen(x) for x in basis.glob("tests*/**/*.py")):
            fund("H8", "prüfen", diag, 0, "Kein Diagnose-Test (Snapshot zeigt, was Nutzer teilen)", basis)
    # H11 Aufräumen
    if "Store(" in gesamt:
        init = lesen(ordner / "__init__.py")
        m = re.search(r"async def async_remove_entry\(.*?(?=\nasync def |\ndef |\Z)", init, re.S)
        if not m:
            fund("H11", "hoch", ordner / "__init__.py", 0, "Store genutzt, aber kein async_remove_entry "
                 "(Daten bleiben nach dem Entfernen liegen)", basis)
        elif "async_remove" not in m.group(0) and "unlink" not in m.group(0):
            fund("H11", "prüfen", ordner / "__init__.py", nr(init, m.start()), "async_remove_entry löscht den Store?",
                 basis)
    if "async_unload_entry" not in gesamt:
        fund("H11", "hoch", ordner / "__init__.py", 0, "Kein async_unload_entry", basis)
    # H12 deaktivierte Entitäten: Listener im Konstruktor, Entitäten von aussen aufgerufen
    for p, t in alles.items():
        for m in re.finditer(r"\b(?!self\b)\w+\.async_(?:write_ha_state|schedule_update_ha_state)\(", t):
            umfeld = t[max(0, m.start() - 300):m.start()]
            if not re.search(r"\.hass\b(?! *is None)|\.hass is not None|\bif not \w+\.hass", umfeld):
                fund("H12", "hoch", p, nr(t, m.start()), "Entität von aussen aktualisiert: deaktiviert/noch nicht "
                     "hinzugefügt → hass ist None. Vorher `obj.hass` prüfen + Test.", basis)
        for m in re.finditer(r"def __init__\(self[^)]*\).*?(?=\n    (?:async )?def |\nclass |\Z)", t, re.S):
            if re.search(r"async_track_|async_listen\(|async_dispatcher_connect\(", m.group(0)) and \
                    re.search(r"Entity\)|Entity,", t):
                fund("H12", "prüfen", p, nr(t, m.start()), "Listener im __init__: bei deaktivierter Entität ist "
                     "self.hass None → in async_added_to_hass + async_on_remove", basis)
    # H18 Veröffentlichung
    try:
        mani = json.loads(lesen(ordner / "manifest.json") or "{}")
    except json.JSONDecodeError:
        mani = {}
        fund("H18", "hoch", ordner / "manifest.json", 0, "manifest.json ungültig", basis)
    for k in ("domain", "name", "version", "documentation", "issue_tracker", "codeowners", "iot_class"):
        if k not in mani:
            fund("H18", "hoch", ordner / "manifest.json", 0, f"manifest.json ohne '{k}'", basis)
    if not (ordner / "brand" / "icon.png").exists():
        fund("H18", "mittel", ordner, 0, "brand/icon.png fehlt", basis)
    if not (ordner / "translations" / "en.json").exists():
        fund("H18", "mittel", ordner, 0, "translations/en.json fehlt", basis)


def frontend(basis: pathlib.Path) -> None:
    for p in sorted(basis.rglob("*.js")):
        if any(x in p.parts for x in ("node_modules", "tests", "test", "tools", "vendor", "dist")) or p.name.endswith(".min.js"):
            continue
        t = lesen(p)
        n = 0
        stellen = []
        for m in re.finditer(r"\.innerHTML\s*\+?=\s*`", t):
            vorlage = t[m.end():m.end() + 3000].split("`;", 1)[0]
            for x in re.finditer(r"\$\{([^{}]{0,120})\}", vorlage):
                ausdruck = x.group(1)
                if re.search(r"(?i)\b(name|friendly_name|attributes|title|label|message|text|note|comment)\b", ausdruck) \
                        and not re.match(r"\s*(esc|escape|escHtml|h)\(", ausdruck) and "esc(" not in ausdruck:
                    n += 1
                    stellen.append(nr(t, m.start()))
                    break
        for z in stellen[:3]:
            fund("H17", "prüfen", p, z, "innerHTML mit Name/Text ohne esc(): escaped?", basis)
        if n > 3:
            fund("H17", "prüfen", p, 0, f"… und {n - 3} weitere innerHTML-Stellen mit Namen/Text", basis)
        hat_esc = re.search(r"function (esc|escape|escHtml)\b|const (esc|escape)\s*=|"
                            r"(esc|escape)\s*\(\w+\)\s*\{|import[^;]*\b(esc|escape)\b", t)
        if re.search(r"\.innerHTML\s*\+?=\s*`[^`]*\$\{", t) and not hat_esc:
            fund("H17", "prüfen", p, 0, "innerHTML mit ${…}, aber keine esc()-Funktion in der Datei", basis)
        for m in re.finditer(r"href\s*=\s*\$\{|\.href\s*=\s*(?!['\"])", t):
            fund("H17", "prüfen", p, nr(t, m.start()), "Link aus Daten: nur http(s) erlaubt?", basis)
            break


CODE = {".py", ".js", ".mjs", ".ts", ".go", ".rs", ".php", ".rb", ".lua", ".sh", ".conf", ".gtpl", ".template"}


def liest_benutzer(ordner: pathlib.Path) -> bool:
    """Kommt X-Remote-User-Id im App-Code vor? Kommentare, Docstrings und Tests zählen nicht."""
    for p in ordner.rglob("*"):
        if p.suffix not in CODE or not p.is_file() or {"node_modules", "tests", "test"} & set(p.relative_to(ordner).parts):
            continue
        t = lesen(p)
        if p.suffix == ".py":
            t = re.sub(r"\"{3}.*?\"{3}|'{3}.*?'{3}", "", t, flags=re.S)
        t = re.sub(r"^\s*(#|//).*$", "", t, flags=re.M)
        if re.search(r"x[-_]remote[-_]user[-_]id", t, re.I):
            return True
    return False


def app(cfg: pathlib.Path, basis: pathlib.Path) -> None:
    t = lesen(cfg)
    def ja(schluessel: str) -> re.Match | None:
        return re.search(rf"^{schluessel}:\s*true", t, re.M)
    for k, stufe, text in [
        ("host_network", "hoch", "host_network: alle Endpunkte mit Login? Senkt Rating."),
        ("privileged", "hoch", "privileged: wirklich nötig?"),
        ("full_access", "hoch", "full_access: lieber devices"),
        ("docker_api", "hoch", "docker_api: fast nie nötig"),
        ("host_pid", "hoch", "host_pid"),
    ]:
        if ja(k):
            fund("A3", stufe, cfg, 0, text, basis)
    if re.search(r"^apparmor:\s*false", t, re.M):
        fund("A5", "mittel", cfg, 0, "AppArmor aus", basis)
    if not ja("ingress"):
        fund("A1", "mittel", cfg, 0, "Kein Ingress: Web-UI über offenen Port?", basis)
    if re.search(r"^ports:\s*\n(\s+\S+:\s*(?!null)\S+)", t, re.M):
        fund("A1", "prüfen", cfg, 0, "Port standardmässig offen: Login auf jedem Endpunkt?", basis)
    elif re.search(r"^ports:", t, re.M):
        fund("A1", "prüfen", cfg, 0, "Optionaler Port: Endpunkte dort mit Login/Token, nur nötige Pfade?", basis)
    if re.search(r"^hassio_role:\s*(manager|admin)", t, re.M):
        fund("A4", "mittel", cfg, 0, "hassio_role hoch: kleinste Rolle?", basis)
    for k in ("hassio_api", "auth_api", "homeassistant_api"):
        if ja(k):
            fund("A4", "prüfen", cfg, 0, f"{k}: wird es wirklich genutzt?", basis)
    if ja("ingress") and not liest_benutzer(cfg.parent):
        fund("A2", "hoch", cfg, 0, "Ingress, aber der App-Code liest X-Remote-User-Id nirgends: Jeder angemeldete "
             "HA-Benutzer kommt an alle Daten. panel_admin blendet nur das Menü aus.", basis)
    if re.search(r"^panel_admin:\s*false", t, re.M):
        fund("A2", "prüfen", cfg, 0, "Panel für alle: schreibende Endpunkte prüfen Admin/Recht?", basis)
    if not (cfg.parent / "apparmor.txt").exists():
        fund("A5", "tief", cfg, 0, "Kein eigenes apparmor.txt", basis)


def main() -> int:
    basis = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    gefunden = False
    for ordner in sorted((basis / "custom_components").glob("*/")):
        if (ordner / "manifest.json").exists():
            gefunden = True
            integration(ordner, basis)
    for cfg in sorted(basis.glob("*/config.yaml")):
        if re.search(r"^slug:", lesen(cfg), re.M):
            gefunden = True
            app(cfg, basis)
    if not gefunden:
        print("Kein HA-Projekt (keine custom_components/*/manifest.json, keine App config.yaml).")
        return 0
    frontend(basis)
    if not (basis / "LICENSE").exists():
        fund("H18", "mittel", basis, 0, "LICENSE fehlt (HACS braucht OSI-Lizenz)", basis)
    if (basis / "custom_components").exists() and not (basis / "hacs.json").exists():
        fund("H18", "mittel", basis, 0, "hacs.json fehlt", basis)
    reihe = {"hoch": 0, "mittel": 1, "prüfen": 2, "tief": 3}
    funde.sort(key=lambda f: (reihe[f[1]], f[0], f[2]))
    print(f"HA-Prüfer: {len(funde)} Kandidaten (Checkliste: wissen/security/ha-checkliste.md)")
    print("| Regel | Stufe | Ort | Hinweis |\n|---|---|---|---|")
    for r, s, o, t in funde:
        print(f"| {r} | {s} | {o} | {t} |")
    return 1 if any(f[1] == "hoch" for f in funde) else 0


if __name__ == "__main__":
    sys.exit(main())
