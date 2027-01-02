#!/usr/bin/env python3
"""The same security scanners for every project. Every scanner must prove that it works.

Each scanner first gets a planted error (the probe). It must find the probe and it must read at least one file of the
project. If not, the result is red: "0 findings" alone proves nothing.

Usage: python3 security_check.py [repo] [--only name,name] [--rules <semgrep-rules folder>] [--write-old]
  --write-old   add all open findings to `.security-ok` as "old, not reviewed"
Scanners: secrets, semgrep, bandit, pip, npm, actions, ha
Exceptions: `.security-ok`, one per line: `<rule>|<place>|<hash of the code>  # reason`. Changed code is a new finding.
The same code more than once in a file: `...|<hash>|x3`. One more of it is a new finding.
Ignore comments and ignore files of the scanners do not count or are a finding themselves. Only a nosec comment with the rule
and a reason counts (bandit). Code in tests/ is not read by semgrep and bandit, pages in docs/ are not read by semgrep.
A file that semgrep shall never read: `semgrep:*|<file>|-  # built from ...` (then the sources must be checked).
Exit code: 0 = clean, 1 = finding, 2 = a scanner did not work. Standard library only.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
OK_FILE = ".security-ok"
OLD = "old, not reviewed"
RULES_REPO = "https://github.com/semgrep/semgrep-rules"
RULES_COMMIT = "58d30412abfcfc47500ad2c6ffd5915741b18916"
RULES = {
    "python": ["python/lang/security", "python/requests/security", "python/sqlalchemy/security", "dockerfile/security"],
    "web": ["javascript/browser/security", "javascript/lang/security", "html/security"],
}
SOURCES = ("*.py", "*.js", "*.mjs", "*.cjs", "*.jsx", "*.ts", "*.mts", "*.tsx", "*.html", "*Dockerfile")
# These two see a whole <script> as one hit. The check reads the code of the <script> as JavaScript instead.
WHOLE_SCRIPT = {"insecure-document-method.yaml", "eval-detected.yaml"}
SCRIPT = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script\b[^>]*>", re.S | re.I)
ZIZMOR_IGNORE = re.compile(r"#\s*zizmor:\s*ignore")
TESTS = re.compile(r"(^|/)tests?(_\w+)?/")  # not shipped. Semgrep and bandit leave them out, on purpose.
NOSEC = re.compile(r"#\s*nosec\b[\s:]*((?:B\d{3}[\s,]*)*)(.*)", re.I)
# Rules that hit almost every line of a normal project, or that only repeat another rule. Nobody reads 1000 hits.
SKIP = {"html-in-template-string", "insecure-innerhtml", "dangerous-subprocess-use-audit", "sqlalchemy-execute-raw-query"}
PROBE_PY = "import subprocess\n\n\ndef run(name):\n    subprocess.call('ls ' + name, shell=True)\n    return eval(name)\n"
PROBE_JS = "window.addEventListener('message', function (e) { document.body.innerHTML = e.data; });\neval(location.hash);\n"
PROBE_WORKFLOW = ("name: probe\non: issues\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n"
                  "      - run: echo ${{ github.event.issue.title }}\n")
PROBE_LOCK = {"name": "probe", "version": "1.0.0", "lockfileVersion": 3, "requires": True, "packages": {
    "": {"name": "probe", "version": "1.0.0", "dependencies": {"lodash": "4.17.10"}},
    "node_modules/lodash": {"version": "4.17.10", "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.10.tgz"}}}
PROBE_WS = ("from homeassistant.components import websocket_api\n\n\n"
            "@websocket_api.websocket_command({\"type\": \"probe/save\"})\n"
            "def save(hass, connection, msg):\n    connection.send_result(msg[\"id\"])\n")


class CheckError(Exception):
    """A scanner did not work, so nothing is proven."""


@dataclass
class Result:
    name: str
    read: str = ""  # what was read, for the report
    found: list[tuple[str, str, str]] = field(default_factory=list)  # (rule, place without line, text of the line)
    notes: list[str] = field(default_factory=list)
    error: str = ""


def run(args: list[str], cwd: Path, ok: tuple[int, ...] = (0, 1)) -> str:
    if not shutil.which(args[0]):
        raise CheckError(f"{args[0]} is not installed")
    res = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if res.returncode not in ok:
        raise CheckError(f"{args[0]}: exit code {res.returncode}: {(res.stderr or res.stdout).strip()[-300:]}")
    return res.stdout


def files(repo: Path, *patterns: str) -> list[str]:
    return [f for f in run(["git", "ls-files", "-z", "--", *patterns], repo, (0,)).split("\0") if f]


def code_of(repo: Path, file: str, first: int, last: int = 0) -> str:
    """The code from line `first` to `last`. It is the identity of a finding, so it must be all of it, not only the start."""
    try:
        lines = (repo / file).read_text(encoding="utf-8", errors="replace").splitlines()[first - 1:max(first, last)]
    except OSError:
        return ""
    return "\n".join(x.strip() for x in lines)


def function_of(repo: Path, file: str, line: int) -> str:
    """The whole function at this line, with its decorators. Something new in it must be a new finding."""
    try:
        tree = ast.parse((repo / file).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return code_of(repo, file, line, 10_000)  # cannot be parsed here: the rest of the file
    best = (line, line + 2)
    for node in ast.walk(tree):  # from the outside to the inside
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            if first <= line <= (node.end_lineno or first):
                best = (first, node.end_lineno or first)
    return code_of(repo, file, *best)


def scripts_of_pages(repo: Path, target: Path) -> dict[str, str]:
    """Write the JavaScript of every HTML page to its own file, on the same lines. Pages in docs/ are not shipped."""
    names: dict[str, str] = {}
    for page in files(repo, "*.html"):
        if page.startswith("docs/"):
            continue
        text = (repo / page).read_text(encoding="utf-8", errors="replace")
        code, end = "", 0
        for m in SCRIPT.finditer(text):
            code += "\n" * text.count("\n", end, m.start(1)) + m.group(1)
            end = m.end(1)
        if code.strip():
            file = target / f"page{len(names)}.js"
            file.write_text(code, encoding="utf-8")
            names[str(file)] = page
    return names


def need(condition: object, text: str) -> None:
    if not condition:
        raise CheckError(text)


def secrets(repo: Path, tmp: Path, res: Result) -> None:
    sys.path.insert(0, str(HERE))
    import secret_scan
    missed = secret_scan.self_test(bool(shutil.which("trufflehog")))
    need(not missed, "probe not found: " + ", ".join(missed))
    found, commits = secret_scan.scan(repo, bool(shutil.which("trufflehog")))
    res.read = f"{commits} commits"
    res.found = [(rule, place, "") for rule, place in found]
    if not shutil.which("trufflehog"):
        res.notes.append("trufflehog is not installed here. It runs on GitHub.")


def semgrep(repo: Path, tmp: Path, res: Result, rules: Path | None = None) -> None:
    if not files(repo, *SOURCES):
        res.read = "nothing to read"
        return
    if rules is None:
        rules = tmp / "rules"
        rules.mkdir()
        run(["git", "init", "-q"], rules, (0,))
        run(["git", "fetch", "-q", "--depth", "1", RULES_REPO, RULES_COMMIT], rules, (0,))
        run(["git", "checkout", "-q", "FETCH_HEAD"], rules, (0,))
    probe = tmp / "probe_semgrep"
    probe.mkdir()
    (probe / "probe.py").write_text(PROBE_PY)
    (probe / "probe.js").write_text(PROBE_JS)

    pages = tmp / "pages"
    pages.mkdir()
    names = scripts_of_pages(repo, pages)

    built = [k.split("|")[1] for k in known(repo) if k.startswith("semgrep:*|")]  # the sources are checked

    def one(part: str) -> dict:
        configs: list[Path] = []
        for folder in (rules / r for r in RULES[part]):  # a wrong path once gave "0 findings"
            need(folder.is_dir(), f"rule folder is missing: {folder.name}")
            html = folder.parent.name == "html"
            configs += [f for f in sorted(folder.rglob("*.yaml")) if f.name not in WHOLE_SCRIPT] if html else [folder]
        out = tmp / f"semgrep_{part}.json"
        args = ["semgrep", "scan", "--metrics=off", "--disable-version-check", "--disable-nosem", "--quiet", "--json",
                "-o", str(out), "--timeout", "30", "--timeout-threshold", "0",
                "--max-target-bytes", "0", "--severity", "ERROR", "--severity", "WARNING"]
        args += [f"--exclude=/{f}" for f in built]
        # Exit code 2 and 3 also come when one single file has a syntax error. The JSON then says which one.
        run([*args, *(x for f in configs for x in ("--config", str(f))), ".", str(probe), str(pages)], repo, (0, 1, 2, 3))
        need(out.is_file(), "semgrep gave no result")
        return json.loads(out.read_text(encoding="utf-8"))

    with ThreadPoolExecutor(2) as pool:
        parts = dict(zip(RULES, pool.map(one, RULES), strict=True))
    read: set[str] = set()
    for part, name in (("python", "probe.py"), ("web", "probe.js")):
        data = parts[part]
        need(any(Path(r["path"]).name == name and str(probe) in r["path"] for r in data["results"]), f"probe {name} not found")
        scanned = {p for p in data["paths"]["scanned"] if str(probe) not in p}
        need(part != "web" or set(names) <= scanned, "the scripts of the pages were not read")
        read |= {names.get(p, p) for p in scanned}
        for r in data["results"]:
            rule = r["check_id"].rsplit(".", 1)[-1]
            if str(probe) not in r["path"] and rule not in SKIP:
                file = names.get(r["path"], r["path"])
                res.found.append((f"semgrep:{rule}", file, code_of(repo, file, r["start"]["line"], r["end"]["line"])))
        res.found += unread(repo, data["errors"], names)
    need(read, "semgrep read no file of the project")
    res.read = f"{len(read)} files"
    # Semgrep leaves out some folders and files without a word (dist, vendor, *.min.js).
    known_unread = {f[1] for f in res.found if f[0] == "semgrep:file-not-read"}
    res.found += [("semgrep:file-not-read", f, code_of(repo, f, 1, 10**9)) for f in files(repo, *SOURCES)
                  if f not in read and f not in known_unread and not TESTS.search(f) and not f.startswith("docs/")
                  and (repo / f).is_file() and (repo / f).stat().st_size]
    res.found += [("semgrep:ignore-file", f, code_of(repo, f, 1, 10_000)) for f in files(repo, "*.semgrepignore")]


def unread(repo: Path, errors: list[dict], names: dict[str, str]) -> list[tuple[str, str, str]]:
    """Everything that semgrep did not read is a finding, with the code that it left out."""
    found: set[tuple[str, str, str]] = set()
    for e in errors:
        kind, path = e.get("type"), e.get("path", "?")
        file = names.get(path, path)
        if isinstance(kind, list) and kind[0] == "PartialParsing":
            if file.endswith(".html") and path == file:
                continue  # its code is read as JavaScript, see scripts_of_pages
            found |= {("semgrep:part-not-read", file, code_of(repo, file, p["start"]["line"], p["end"]["line"])) for p in kind[1]}
        elif kind == "Timeout":
            found.add(("semgrep:rule-too-slow", file, str(e.get("rule_id", "")).rsplit(".", 1)[-1]))
        else:
            found.add(("semgrep:file-not-read", file, code_of(repo, file, 1, 10**9)))
    return sorted(found)


def bandit(repo: Path, tmp: Path, res: Result) -> None:
    targets = [f for f in files(repo, "*.py") if not TESTS.search(f)]
    if not targets:
        res.read = "no Python"
        return
    probe = tmp / "probe_bandit.py"
    probe.write_text(PROBE_PY)
    args = ["bandit", "-q", "-ll", "-f", "json"]
    data = json.loads(run([*args, *targets, str(probe)], repo))
    need(any(r["filename"] == str(probe) for r in data["results"]), "probe not found")
    read = [f for f in data["metrics"] if f not in ("_totals", str(probe))]
    need(read, "bandit read no file of the project")
    res.read = f"{len(read)} files"
    for r in data["results"]:
        if r["filename"] != str(probe):
            name = r["filename"].removeprefix("./")
            res.found.append((f"bandit:{r['test_id']}", name, code_of(repo, name, min(r["line_range"]), max(r["line_range"]))))
    for name in (e["filename"].removeprefix("./") for e in data["errors"]):
        res.found.append(("bandit:file-not-read", name, code_of(repo, name, 1, 10**9)))
    for name in targets:
        for line in (repo / name).read_text(encoding="utf-8", errors="replace").splitlines():
            if (m := NOSEC.search(line)) and not (m.group(1) and re.search(r"\w{3}", m.group(2))):
                res.found.append(("bandit:nosec-without-reason", name, line.strip()))


def pip(repo: Path, tmp: Path, res: Result) -> None:
    lists = [f for f in files(repo, "*requirements*.txt") if not re.search(r"test|dev", Path(f).name)]
    # An integration names its packages in manifest.json.
    wanted = [r for m in files(repo, "custom_components/*/manifest.json")
              for r in json.loads((repo / m).read_text(encoding="utf-8")).get("requirements", [])]
    if wanted:
        (tmp / "manifest-requirements.txt").write_text("\n".join(wanted) + "\n")
        lists.append(str(tmp / "manifest-requirements.txt"))
    if not lists:
        res.read = "no packages"
        return

    def audit(file: Path) -> list[dict]:
        args = ["pip-audit", "--progress-spinner", "off", "-f", "json", "-r", str(file)]
        return json.loads(run(args, repo))["dependencies"]

    probe = tmp / "probe.txt"
    probe.write_text("jinja2==2.10\n")
    need(any(d.get("vulns") for d in audit(probe)), "probe not found")
    count = 0
    for name in lists:
        packages = audit(repo / name)
        count += len(packages)
        for p in packages:
            if "skip_reason" in p:
                res.found.append(("pip:package-not-checked", p["name"], ""))
            res.found += [(f"pip:{v['id']}", f"{p['name']} {p['version']}", "") for v in p.get("vulns", [])]
    res.read = f"{count} packages"


def npm(repo: Path, tmp: Path, res: Result) -> None:
    locks = files(repo, "package-lock.json", "**/package-lock.json")
    if not locks:
        res.read = "no packages"
        return

    def audit(folder: Path) -> dict:
        data = json.loads(run(["npm", "audit", "--package-lock-only", "--json"], folder))
        need("vulnerabilities" in data and "metadata" in data, "npm audit gave no result")
        return data

    probe = tmp / "probe_npm"
    probe.mkdir()
    (probe / "package-lock.json").write_text(json.dumps(PROBE_LOCK))
    (probe / "package.json").write_text(json.dumps(PROBE_LOCK["packages"][""]))  # type: ignore[index]
    need("lodash" in audit(probe)["vulnerabilities"], "probe not found")
    count = 0
    for lock in locks:
        data = audit((repo / lock).parent)
        count += data["metadata"]["dependencies"]["total"]
        res.found += [(f"npm:{v['severity']}", f"{lock}: {name}", "") for name, v in data["vulnerabilities"].items()
                      if v["severity"] not in ("info", "low")]
    res.read = f"{count} packages in {len(locks)} lists"


def actions(repo: Path, tmp: Path, res: Result) -> None:
    flows = files(repo, ".github/workflows/*.yml", ".github/workflows/*.yaml")
    if not flows:
        res.read = "no workflows"
        return
    probe = tmp / "probe.yml"
    probe.write_text(PROBE_WORKFLOW)
    args = ["zizmor", "--offline", "--no-config", "--no-exit-codes", "--min-severity", "medium", "--format", "json"]
    need("template-injection" in run([*args, str(probe)], repo), "probe not found")
    for item in json.loads(run([*args, *flows], repo)):
        where = item["locations"][0]
        name = Path(where["symbolic"]["key"]["Local"]["given_path"]).name
        res.found.append((f"actions:{item['ident']}", name, str(where["concrete"].get("feature", ""))[:200]))
    for flow in flows:
        for line in (repo / flow).read_text(encoding="utf-8", errors="replace").splitlines():
            if ZIZMOR_IGNORE.search(line):  # it hides a finding, so it needs its own line in .security-ok
                res.found.append(("actions:ignore-comment", Path(flow).name, line.strip()))
    res.read = f"{len(flows)} workflows"


def ha(repo: Path, tmp: Path, res: Result) -> None:
    script = HERE / "ha_pruefen.py"
    if not script.is_file():
        script = HERE.parents[2] / "scripts" / "ha_pruefen.py"  # in the template repository
    need(script.is_file(), "ha_pruefen.py is missing")
    probe = tmp / "probe_ha" / "custom_components" / "probe"
    probe.mkdir(parents=True)
    (probe / "manifest.json").write_text('{"domain": "probe"}')
    (probe / "websocket.py").write_text(PROBE_WS)
    rows = re.compile(r"^\| (\w+) \| hoch \| ([^|]+?)(?::(\d+))? \|", re.M)
    hits = {m[0] for m in rows.findall(run([sys.executable, str(script), str(tmp / "probe_ha")], repo))}
    need("H2" in hits, "probe not found")  # other rules also hit the probe, they prove nothing for the code
    out = run([sys.executable, str(script), str(repo)], repo)
    if "Kein HA-Projekt" in out:
        need(not files(repo, "custom_components/*", "*/config.yaml"), "Home Assistant project not recognised")
        res.read = "no Home Assistant project"
        return
    res.read = "whole project"
    for rule, place, number in rows.findall(out):
        res.found.append((f"ha:{rule}", place, function_of(repo, place, int(number)) if number else code_of(repo, place, 1, 10**9)))


SCANNERS: dict[str, Callable[..., None]] = {"secrets": secrets, "semgrep": semgrep, "bandit": bandit, "pip": pip, "npm": npm,
                                            "actions": actions, "ha": ha}


def key(finding: tuple[str, str, str]) -> str:
    rule, place, text = finding
    return f"{rule}|{place}|{hashlib.sha256(text.encode()).hexdigest()[:8] if text else '-'}"


def without_built_files(found: list[tuple[str, str, str]], allowed: dict[str, tuple[int, str]]) -> list[tuple[str, str, str]]:
    return [f for f in found if f"{f[0].split(':')[0]}:*|{f[1]}|-" not in allowed]


def known(repo: Path) -> dict[str, tuple[int, str]]:
    """key -> (how often it is allowed, reason)"""
    out: dict[str, tuple[int, str]] = {}
    file = repo / OK_FILE
    for line in file.read_text(encoding="utf-8").splitlines() if file.is_file() else []:
        entry, _, reason = line.partition("  #")
        entry = entry.strip()
        if entry and not entry.startswith("#"):
            need(reason.strip(), f"{OK_FILE}: no reason for {entry}")
            count = re.fullmatch(r"(.*)\|x(\d+)", entry)
            out[count.group(1) if count else entry] = (int(count.group(2)) if count else 1, reason.strip())
    return out


def compare(found: list[tuple[str, str, str]], allowed: dict[str, tuple[int, str]]) -> tuple[list[str], int, int]:
    """(new findings, old and not reviewed, accepted). Something that is there more often than allowed is new."""
    counts = Counter(key(f) for f in without_built_files(found, allowed))
    fresh, old, accepted = [], 0, 0
    for k, n in sorted(counts.items()):
        limit, reason = allowed.get(k, (0, ""))
        if n > limit and not (limit and k.endswith("|-")):
            fresh.append(f"{k}|x{n}" if n > 1 else k)
        elif reason == OLD:
            old += 1
        else:
            accepted += 1
    return fresh, old, accepted


def check(repo: Path, names: list[str], rules: Path | None = None) -> list[Result]:
    def one(name: str) -> Result:
        res = Result(name)
        with tempfile.TemporaryDirectory() as tmp:
            try:
                extra = {"rules": rules} if name == "semgrep" else {}
                SCANNERS[name](repo, Path(tmp), res, **extra)
            except Exception as err:  # noqa: BLE001 - every problem of a scanner means: nothing is proven
                res.error = f"{type(err).__name__}: {err}"
        return res

    with ThreadPoolExecutor(3) as pool:
        return list(pool.map(one, names))


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("repo", nargs="?", default=".", type=Path)
    parser.add_argument("--only", default=",".join(SCANNERS))
    parser.add_argument("--rules", type=Path)
    parser.add_argument("--write-old", action="store_true")
    args = parser.parse_args()
    names = args.only.split(",")
    if unknown := set(names) - set(SCANNERS):
        parser.error(f"unknown scanner: {', '.join(sorted(unknown))}")
    repo = args.repo.resolve()
    try:
        allowed = known(repo)
    except (CheckError, OSError) as err:
        print(f"RED: {err}")
        return 2
    results = check(repo, names, args.rules.resolve() if args.rules else None)
    new: list[str] = []
    print("| Scanner | Probe | Read | New | Old, not reviewed | Accepted |\n|---|---|---|---|---|---|")
    for r in results:
        fresh, old, accepted = compare(r.found, allowed)
        new += fresh
        state = "FAILED" if r.error else ("-" if r.read.startswith(("no ", "nothing")) else "found")
        print(f"| {r.name} | {state} | {r.read or '-'} | {len(fresh)} | {old} | {accepted} |")
    for r in results:
        for note in r.notes:
            print(f"Note: {note}")
        if r.error:
            print(f"FAILED {r.name}: {r.error}")
    for k in new:
        print(f"  {k}")
    if args.write_old and new:
        with (repo / OK_FILE).open("a", encoding="utf-8") as file:
            file.writelines(f"{k}  # {OLD}\n" for k in new)
        print(f"{len(new)} findings written to {OK_FILE} as '{OLD}'.")
        new = []
    if any(r.error for r in results):
        print("RED: a scanner did not work. Nothing is proven for it.")
        return 2
    if new:
        print(f"RED: {len(new)} new findings. Fix them, or add the line to {OK_FILE} with a reason.")
        return 1
    print("GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
