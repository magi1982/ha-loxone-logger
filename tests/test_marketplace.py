"""Marketplace readiness and findability (llms.txt, docs site, README sections, issue templates). Example data only."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "Loxone Logger"
VERSION = "0.3.2"


def _manifest() -> dict:
    return json.loads(next((ROOT / "custom_components").glob("*/manifest.json")).read_text(encoding="utf-8"))


def test_version_and_changelog():
    assert _manifest()["version"] == VERSION
    assert re.search(
        rf"^## \[?{re.escape(VERSION)}\]? – \d{{4}}-\d{{2}}-\d{{2}}", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.MULTILINE
    )


def test_marketplace_requirements():
    man = _manifest()
    for key in ("domain", "name", "version", "documentation", "issue_tracker", "codeowners"):
        assert man[key], key
    assert 1 <= len(man.get("categories", [])) <= 3
    assert list(man)[:2] == ["domain", "name"] and list(man)[2:] == sorted(list(man)[2:])
    assert (
        len([p for p in (ROOT / "custom_components").iterdir() if p.is_dir() and not p.name.startswith((".", "__"))]) == 1
    )  # one integration per repository
    assert (ROOT / "custom_components" / man["domain"] / "brand" / "icon.png").exists()
    assert (ROOT / "custom_components" / man["domain"] / "translations" / "en.json").exists()
    hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
    assert hacs["name"] == NAME and hacs["homeassistant"]
    workflows = "".join(p.read_text(encoding="utf-8") for p in (ROOT / ".github" / "workflows").glob("*.y*ml"))
    assert "hacs/action@" in workflows and "hassfest" in workflows and "ignore:" not in workflows


def test_findability_files():
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    assert llms.startswith(f"# {NAME}\n\n> ") and "## Installation" in llms and "## FAQ" in llms
    pairs = (
        ("README.md", ("### At a glance", "## Quick start", "## Compatibility", "## FAQ")),
        ("README.de.md", ("### Auf einen Blick", "## Schnellstart", "## Kompatibilität", "## Häufige Fragen")),
    )
    for fn, words in pairs:
        text = (ROOT / fn).read_text(encoding="utf-8")
        for word in words:
            assert word in text, (fn, word)
    assert (ROOT / "tools" / "site.py").exists() and (ROOT / ".github" / "workflows" / "pages.yaml").exists()
    for f in ("bug_report.yml", "feature_request.yml", "config.yml"):
        assert (ROOT / ".github" / "ISSUE_TEMPLATE" / f).exists()


def test_no_private_data_in_new_files():
    pat = re.compile(r"[\w.+-]+@(?!users\.noreply\.github\.com)[\w-]+\.[a-z]{2,}|\b192\.168\.\d+\.\d+\b")
    for f in ("llms.txt", ".github/ISSUE_TEMPLATE/bug_report.yml"):
        assert not pat.search((ROOT / f).read_text(encoding="utf-8")), f
