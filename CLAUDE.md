# Loxone Logger – working notes for Claude

Home Assistant custom integration (`loxone_logger`). It receives the lines of a Loxone **logger** with UDP target and creates entities from them. Read only.

## Working rules (from the maintainer)
- Answer in **German**. Changelog and release notes in English; README in English **and** German.
- Ideas go to `NEXT.md` first; write code only after the maintainer says "mach es".
- Simple language (ASD-STE100) for answers, UI texts, README and changelog: short sentences, active voice, imperative for instructions.
- Every update: security check (input validation, permissions, no secrets, bandit), tests for new logic, all tests green, then show a checklist (Security, Tests, Privacy, Best practices, Docs).
- **Privacy:** never put real names, family data, addresses, room names of the maintainer's house or real logger lines into code, tests, docs or commits – use example data. Private context belongs in `CLAUDE.local.md` (git-ignored).
- Ask before every release or before the repository goes public.
- Every new function: check if it should be an option with a description.
- Bump the version in `manifest.json`, `const.py` and `pyproject.toml` together and add a `CHANGELOG.md` entry (a test checks this).
- Release (only after the maintainer agrees): the maintainer starts Actions → Release → Run workflow on `main` (Claude sessions cannot push tags or create releases). `.github/workflows/release.yaml` takes the version from `manifest.json`, creates tag and release, and writes the notes from `CHANGELOG.md` (`tools/release_notes.py`).

## Commands
```bash
pytest -q
ruff check . && ruff format --check .
bandit -q -r custom_components tools -c pyproject.toml
python3 tools/listen.py --port 7000               # show logger lines that arrive on this PC
python3 tools/send_lines.py <ha-ip> 7000 demo     # send example lines to Home Assistant
```

## Architecture (custom_components/loxone_logger)
- `logic/` – pure Python, no Home Assistant imports, fully tested:
  `lineparser.py` (find `PREFIX;room;name;code;value[;#id]` in a datagram), `codes.py` (Loxone abbreviation → entity type),
  `lights.py` (decode RGB / tunable white, learning light kind), `model.py` (known values, orphans, rename candidates, limits).
- `hub.py` – UDP listener, state, storage, entity creation, events, repairs issues.
- `sensor.py`, `binary_sensor.py`, `entity.py` – entities. `repairs.py` – fix flows (orphans, pending, rename).
- `config_flow.py` – setup (port, prefix) and options. `diagnostics.py` – download.
- PyLoxone (Apache 2.0) is the reference for structure and naming. No code is copied so far.

## Agent team (plugin `agenten-team`)
- General rules, UX and security come from the plugin `agenten-team` (repo `magi1982/claude-agents`).
- German answers use Swiss spelling: always "ss", never the Eszett.
- When the maintainer says "**mach es**": run the skill `agenten-team:mach-es` (plan → build on a `claude/…` branch → UX → tester → security → review → reflect → report). Ask before every push.
- If the plugin is not loaded: follow the same steps with built-in subagents and say in the report that the plugin was missing.
- UI work follows the shared design system (skill `agenten-team:design-system`).
