"""Consistency checks: versions, translations, pure logic, demo lines, tools."""

import ast
import json
import re
import tomllib
from pathlib import Path

from logic.lineparser import Record, parse_line

ROOT = Path(__file__).resolve().parent.parent
COMP = ROOT / "custom_components" / "loxone_logger"


def _keys(data, prefix=""):
    out = set()
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        out |= _keys(value, path) if isinstance(value, dict) else {path}
    return out


def test_versions_match_and_changelog():
    manifest = json.loads((COMP / "manifest.json").read_text())["version"]
    const = re.search(r'VERSION = "([^"]+)"', (COMP / "const.py").read_text()).group(1)
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    assert manifest == const == project
    assert f"## [{manifest}]" in (ROOT / "CHANGELOG.md").read_text()


def test_translations_have_the_same_keys():
    en = json.loads((COMP / "translations" / "en.json").read_text())
    de = json.loads((COMP / "translations" / "de.json").read_text())
    assert _keys(en) == _keys(de)


def test_every_option_has_a_description():
    en = json.loads((COMP / "translations" / "en.json").read_text())
    step = en["options"]["step"]["init"]
    assert set(step["data"]) == set(step["data_description"])
    consts = (COMP / "const.py").read_text()
    for key in step["data"]:
        assert f'"{key}"' in consts


def test_diagnostic_sensors_are_translated():
    en = json.loads((COMP / "translations" / "en.json").read_text())
    names = set(en["entity"]["sensor"]) - {"alarm_status"}  # alarm_status translates the states of AL.S
    found = set(re.findall(r'DiagDesc\(\s*"([a-z_]+)"', (COMP / "sensor.py").read_text()))
    assert found and found == names


def test_states_and_extra_entities_are_translated():
    from logic import codes

    en = json.loads((COMP / "translations" / "en.json").read_text())
    for spec in codes.CODES.values():
        if spec.states:
            assert set(en["entity"]["sensor"][spec.translation_key]["state"]) == set(spec.states)
        if spec.impulse:
            assert spec.impulse in en["entity"]["event"]["event"]["state_attributes"]["event_type"]["state"]
    assert "{name}" in en["entity"]["binary_sensor"]["armed"]["name"]
    assert "{name}" in en["entity"]["event"]["event"]["name"]


def test_logic_has_no_home_assistant_imports():
    for path in (COMP / "logic").glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import | ast.ImportFrom):
                module = getattr(node, "module", None) or ""
                names = [a.name for a in getattr(node, "names", [])]
                assert not module.startswith("homeassistant") and not any(n.startswith("homeassistant") for n in names), path


def test_all_python_files_compile():
    for path in [*COMP.rglob("*.py"), *(ROOT / "tools").glob("*.py")]:
        compile(path.read_text(), str(path), "exec")


def test_demo_lines_are_valid():
    import send_lines

    for line in send_lines.DEMO:
        assert isinstance(parse_line(line, "HA"), Record), line


def test_listen_tool_describes_lines():
    import listen

    out = listen.describe(b"HA;Office;Motion;Mo;1", "HA")
    assert any("room=Office" in line for line in out)
    assert any("no 'HA;' found" in line for line in listen.describe(b"other", "HA"))


def test_translations_contain_no_html():
    # hassfest rejects strings that look like HTML, e.g. "<port>"
    for path in (COMP / "translations").glob("*.json"):
        assert "<" not in path.read_text() and ">" not in path.read_text().replace("→", ""), path


def test_number_selectors_get_no_empty_unit():
    # unit_of_measurement=None makes the options dialog fail with "400: Bad Request" (bug in 0.2.0)
    tree = ast.parse((COMP / "config_flow.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "NumberSelectorConfig":
            for kw in node.keywords:
                assert kw.arg != "unit_of_measurement", "set the unit only when it is not None"


def test_area_entry_uses_id():
    # AreaEntry has `id`, not `area_id` (bug in 0.2.1: no entity was created when a matching area existed)
    src = (COMP / "hub.py").read_text()
    assert "area.area_id" not in src
    assert "via_device=self.hub_identifier" not in src or "via_device_id" in src


def test_release_notes_cover_untagged_versions():
    import release_notes

    text = (ROOT / "CHANGELOG.md").read_text()
    manifest = json.loads((COMP / "manifest.json").read_text())["version"]
    out = release_notes.notes(text, manifest)
    assert out.startswith(f"## [{manifest}]")
    assert "## [0.1.0]" in out  # first release: all sections
    assert "## [0.1.0]" not in release_notes.notes(text, "0.2.0", "0.1.0")


def test_noisy_repairs_are_off_by_default():
    """The user did not want a stream of Repairs: rename suggestions and the problem message are opt-in."""
    src = (COMP / "const.py").read_text(encoding="utf-8")
    assert re.search(r"OPT_RENAME_SUGGEST:\s*False", src)
    assert re.search(r"OPT_PROBLEM_ISSUE:\s*False", src)
    hub = (COMP / "hub.py").read_text(encoding="utf-8")
    body = hub.split("def _suggest_rename", 1)[1].split("\n    def ", 1)[0]
    assert "if not self.opts[OPT_RENAME_SUGGEST]" in body
