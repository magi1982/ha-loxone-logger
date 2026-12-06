"""Constants of the Loxone Logger integration."""

from __future__ import annotations

DOMAIN = "loxone_logger"
VERSION = "0.3.2"
PLATFORMS = ["binary_sensor", "event", "sensor"]

# setup (entry.data)
CONF_PORT = "port"
CONF_PREFIX = "prefix"
DEFAULT_PORT = 7000
DEFAULT_PREFIX = "HA"

# options (entry.options) – every option has a description in translations/*.json
OPT_SOURCE = "allowed_source"  # only accept datagrams from this IP ("" = all)
OPT_LISTEN = "listen_address"  # "auto" (main address of HA), one own IPv4 address, or 0.0.0.0 (all interfaces)
OPT_OPEN_HINT = "open_receiver_hint"  # Repairs hint while the receiver accepts every sender or listens everywhere
OPT_AUTO_ADOPT = "auto_adopt"  # new values become entities at once (else: confirm in Repairs)
OPT_LEARN_LIGHTS = "learn_lights"  # learn the light kind from the values
OPT_ASSIGN_AREAS = "assign_areas"  # put a new room device into the area with the same name
OPT_EVENTS = "fire_events"  # fire `loxone_logger_received` for every value
OPT_ORPHAN_DAYS = "orphan_days"
OPT_ORPHAN_DELETE = "orphan_auto_delete"
OPT_LIMIT = "entity_limit"
OPT_ALARM_ARMED = "alarm_armed_sensor"  # AL.S: add a binary sensor "armed" next to the status
OPT_IMPULSE_EVENTS = "impulse_events"  # NFC.As/Ad/Bell: event entity and `loxone_logger_impulse` event
OPT_PROBLEM_ISSUE = "problem_issue"  # Repairs issue with the lines that we do not take
OPT_RENAME_SUGGEST = "rename_suggest"  # suggest in Repairs that a new value is a renamed old one

DEFAULTS: dict[str, object] = {
    OPT_SOURCE: "",
    OPT_LISTEN: "auto",  # also for entries from 0.2.7 and older: they listened on all interfaces before
    OPT_OPEN_HINT: True,
    OPT_AUTO_ADOPT: True,
    OPT_LEARN_LIGHTS: True,
    OPT_ASSIGN_AREAS: True,
    OPT_EVENTS: False,
    OPT_ORPHAN_DAYS: 30,
    OPT_ORPHAN_DELETE: False,
    OPT_LIMIT: 1000,
    OPT_ALARM_ARMED: True,
    OPT_IMPULSE_EVENTS: True,
    OPT_PROBLEM_ISSUE: False,  # off: the user did not want more Repairs; the sensor always shows the list
    # off: the logger sends only on change, so a quiet value often looks like a renamed one (false suggestions)
    OPT_RENAME_SUGGEST: False,
}

EVENT_RECEIVED = "loxone_logger_received"
EVENT_IMPULSE = "loxone_logger_impulse"
IMPULSE_DELAY = 1.0  # seconds: wait for the user text (NFC.Ula) that Loxone may send after the pulse

# extra entities of one value: suffix of the unique id → platform
EXTRA_ARMED = "armed"
EXTRA_EVENT = "event"
EXTRA_PLATFORMS = {EXTRA_ARMED: "binary_sensor", EXTRA_EVENT: "event"}
STORAGE_VERSION = 1
SAVE_DELAY = 60  # seconds; Home Assistant also writes on shutdown
STATS_INTERVAL = 10  # seconds between updates of the diagnostic entities
ORPHAN_CHECK_INTERVAL = 3600  # seconds
PROBLEM_CHECK_INTERVAL = 600  # seconds: remove problems older than a day
LAST_LINES = 50  # lines kept for diagnostics

SIGNAL_STATS = "loxone_logger_stats_{}"  # format with entry_id
