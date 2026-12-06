"""Build the documentation site (GitHub Pages) from README.md, README.de.md and llms.txt.

Usage: python3 tools/site.py _site
Needs the package "markdown" (only in the Pages workflow). Example data only; the READMEs are the single source.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import markdown

SITE = {
    "repo": "ha-loxone-logger",
    "name": "Loxone Logger",
    "keywords": "loxone home assistant, loxone miniserver, loxone values in home assistant, loxone logger udp, "
    "loxone without virtual outputs, pyloxone alternative, local push",
    "en": {
        "title": "Loxone Logger – Home Assistant integration",
        "description": "Loxone Logger gets any value of a Loxone Miniserver into Home Assistant: inputs, "
        "outputs, light circuits, relays, sensors and the alarm state.",
    },
    "de": {
        "title": "Loxone Logger – Home-Assistant-Integration",
        "description": "Loxone Logger bringt jeden Wert eines Loxone Miniservers nach Home Assistant: "
        "Eingänge, Ausgänge, Lichtkreise, Relais, Sensoren und den Alarmzustand.",
    },
}
ROOT = Path(__file__).resolve().parent.parent
BLOB = f"https://github.com/magi1982/{SITE['repo']}/blob/main/"
BASE = f"https://magi1982.github.io/{SITE['repo']}/"

CSS = """
:root{color-scheme:light dark;--bg:#fafafa;--fg:#1c1c1c;--muted:#5f6368;--card:#fff;--line:#e0e0e0;--accent:#03a9f4}
@media (prefers-color-scheme:dark){:root{--bg:#111318;--fg:#e1e1e1;--muted:#9aa0a6;--card:#1c1f26;
--line:#2c313a;--accent:#4fc3f7}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 Roboto,"Segoe UI",system-ui,sans-serif}
main{max-width:980px;margin:0 auto;padding:24px 18px 64px}a{color:var(--accent)}img{max-width:100%;height:auto}
h1,h2,h3{line-height:1.25}h2{margin-top:2.2em;padding-bottom:.3em;border-bottom:1px solid var(--line)}
table{border-collapse:collapse;width:100%;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:6px 10px;vertical-align:top}
code{background:var(--card);border:1px solid var(--line);border-radius:4px;padding:0 4px;font-size:.92em}
pre{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px;overflow-x:auto}
pre code{border:0;padding:0}
blockquote{margin:1em 0;padding:.2em 1em;border-left:4px solid var(--accent);background:var(--card)}
nav.top{display:flex;gap:12px;justify-content:flex-end;font-size:.9em}footer{margin-top:48px;color:var(--muted);font-size:.85em}
"""


def _link(target: str, lang: str) -> str:
    if re.match(r"^(https?:|mailto:|#|data:)", target):
        return target
    path, _, frag = target.partition("#")
    frag = f"#{frag}" if frag else ""
    up = "../" if lang == "de" else ""
    if path == "":
        return frag
    if path == "README.md":
        return (up or "./") + frag
    if path == "README.de.md":
        return ("./" if lang == "de" else "de/") + frag
    if path == "llms.txt":
        return up + "llms.txt"
    return BLOB + path.lstrip("./") + frag


def render(src: Path, lang: str) -> str:
    text = src.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    body = re.sub(r'(href|src|srcset)="([^"]+)"', lambda m: f'{m[1]}="{_link(m[2], lang)}"', body)
    meta = SITE[lang]
    url = BASE + ("de/" if lang == "de" else "")
    ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": SITE["name"],
        "applicationCategory": "HomeAutomationApplication",
        "operatingSystem": "Home Assistant",
        "description": SITE["en"]["description"],
        "url": BASE,
        "codeRepository": f"https://github.com/magi1982/{SITE['repo']}",
        "license": "https://opensource.org/licenses/MIT",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "author": {"@type": "Person", "name": "magi1982", "url": "https://github.com/magi1982"},
        "keywords": SITE["keywords"],
    }
    other = (BASE, "en") if lang == "de" else (BASE + "de/", "de")
    e = html.escape
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(meta["title"])}</title>
<meta name="description" content="{e(meta["description"])}">
<meta name="keywords" content="{e(SITE["keywords"])}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{BASE}">
<link rel="alternate" hreflang="de" href="{BASE}de/">
<link rel="alternate" hreflang="x-default" href="{BASE}">
<link rel="alternate" type="text/plain" title="llms.txt" href="{BASE}llms.txt">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(meta["title"])}">
<meta property="og:description" content="{e(meta["description"])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://raw.githubusercontent.com/magi1982/{SITE["repo"]}/main/docs/images/banner.png">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style>
</head>
<body>
<main>
<nav class="top"><a href="{other[0]}" hreflang="{other[1]}">{"English" if lang == "de" else "Deutsch"}</a> · <a href="https://github.com/magi1982/{SITE["repo"]}">GitHub</a></nav>
{body}
<footer>{e(SITE["name"])} · MIT License · <a href="https://github.com/magi1982/{SITE["repo"]}">github.com/magi1982/{SITE["repo"]}</a></footer>
</main>
</body>
</html>
"""


def main(out: str) -> None:
    dest = ROOT / out
    (dest / "de").mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text(render(ROOT / "README.md", "en"), encoding="utf-8")
    (dest / "de" / "index.html").write_text(render(ROOT / "README.de.md", "de"), encoding="utf-8")
    (dest / "llms.txt").write_text((ROOT / "llms.txt").read_text(encoding="utf-8"), encoding="utf-8")
    (dest / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    (dest / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"<url><loc>{BASE}</loc></url>\n<url><loc>{BASE}de/</loc></url>\n<url><loc>{BASE}llms.txt</loc></url>\n</urlset>\n",
        encoding="utf-8",
    )
    (dest / ".nojekyll").write_text("", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "_site")
