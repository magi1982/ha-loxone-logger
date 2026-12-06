"""Release zip for HACS: hacs.json points to the zip, and the release workflow builds and attaches it."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = "loxone_logger"
WORKFLOW = ROOT / ".github" / "workflows" / "release.yaml"


def test_hacs_json_uses_release_zip():
    hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
    assert hacs["zip_release"] is True
    assert hacs["filename"] == f"{DOMAIN}.zip"
    assert hacs["name"] and hacs["homeassistant"] and hacs["render_readme"] is True


def test_integration_stays_in_place():
    assert (ROOT / "custom_components" / DOMAIN / "manifest.json").is_file()
    manifest = json.loads((ROOT / "custom_components" / DOMAIN / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == DOMAIN


def test_release_workflow_builds_and_attaches_zip():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert f"cd custom_components/{DOMAIN} && zip -r -X" in text
    assert f'"$GITHUB_WORKSPACE/{DOMAIN}.zip"' in text
    assert "manifest.json" in text and "__pycache__" in text
    assert ("gh release create" in text and f'"{DOMAIN}.zip"' in text) or (
        "gh release upload" in text and f"{DOMAIN}.zip --clobber" in text
    )
