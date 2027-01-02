#!/usr/bin/env python3
"""Search for secrets everywhere in a repository, not only in files.

Places: every file in the whole history, commit messages, author and committer, tags, branch names.
Scanners: gitleaks, trufflehog (only if installed, or with --need-trufflehog) and own rules for plain passwords.
Self-test first: the scan plants made-up secrets in a throw-away repository. If one is not found, the result is red.
A found value is never printed, only the rule and the place.

Usage: python3 secret_scan.py [repo] [--need-trufflehog] [--self-test]
Ignore comments, `.gitleaks.toml` and `.gitleaksignore` of the repository do not count. An ignore comment for trufflehog
is a finding itself, because trufflehog always follows it.
Exceptions: `.security-ok` in the repo, one per line: `<rule>|<place>|-  # reason` (the reason is a must).
Exit code: 0 = clean, 1 = finding, 2 = the scan did not work. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Detectors with a clear format. All detectors together gave only false alarms on map and sensor data.
DETECTORS = ("github,gitlab,anthropic,openai,aws,slack,slackwebhook,telegrambottoken,discordwebhook,sendgrid,stripe,"
             "npmtoken,pypi,dockerhub,privatekey,uri,postgres,mongodb,jdbc,googleapikey,gcp,huggingface")
CONFIG_FILE = re.compile(r"(^|/)(docker-compose[^/]*|compose[^/]*|[^/]*\.(ya?ml|env|ini|conf|cfg|toml|properties)|\.env[^/]*)$", re.I)
# A name with "password" in it, then a fixed value. \b does not fit: POSTGRES_PASSWORD has no word border.
PASSWORD = re.compile(r"(?i)(?:passwor[td]|passwd|passwort|kennwort|api[_-]?key|client[_-]?secret|access[_-]?token)"
                      r"[\"']?\s*[:=]\s*[\"']?([^\s\"'#,;]{6,})")
# No fixed value: a reference, a placeholder, a type or a translation key.
NO_VALUE = re.compile(r"(?i)^(!secret|!env_var|\$|\{|<|\*{3}|x{4}|your[_-]|example|changeme|change_me|placeholder|"
                      r"password\??$|str\??$|string$|optional|required|null$|none$|true$|false$|\[%key)")
MAIL = re.compile(r"[^@\s<>]+@[^@\s<>]+\.[A-Za-z]{2,}")
HIDDEN = re.compile("trufflehog" + r":\s*ignore", re.I)  # trufflehog has no switch to read such a line in spite of it
# Also what somebody added by hand in a merge commit, and files that .gitattributes hides from the diff.
LOG = "--all --diff-merges=remerge --text"
SEP = "\x1f"
Finding = tuple[str, str]  # (rule, place)


class ScanError(Exception):
    """The scan did not work, so nothing is proven."""


def run(*args: str, cwd: Path | None = None, ok: tuple[int, ...] = (0,)) -> str:
    res = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if res.returncode not in ok:
        raise ScanError(f"{Path(args[0]).name} {args[1] if len(args) > 1 else ''}: exit code {res.returncode}")
    return res.stdout


def plain_password(text: str) -> bool:
    return any(not NO_VALUE.match(m.group(1)) for m in PASSWORD.finditer(text))


def metadata(repo: Path) -> list[tuple[str, str, bool]]:
    """(place, text, is a mail field) for everything in git that is not a file."""
    out: list[tuple[str, str, bool]] = []
    log = run("git", "log", "--all", "-z", f"--format=%h{SEP}%an{SEP}%ae{SEP}%cn{SEP}%ce{SEP}%B", cwd=repo)
    for entry in filter(None, log.split("\0")):
        sha, an, ae, cn, ce, body = entry.split(SEP, 5)
        sha = sha.strip()
        out += [(f"commit {sha} author mail", ae, True), (f"commit {sha} committer mail", ce, True),
                (f"commit {sha} author name", an, False), (f"commit {sha} committer name", cn, False),
                (f"commit {sha} message", body, False)]
    refs = run("git", "for-each-ref", f"--format=%(refname){SEP}%(objecttype){SEP}%(taggeremail){SEP}%(contents)%00", cwd=repo)
    for entry in filter(str.strip, refs.split("\0")):
        name, kind, mail, text = entry.strip("\n").split(SEP, 3)
        out.append((f"ref {name[:60]}", name, False))
        if kind == "tag":
            out.append((f"tag {name} message", text, False))
            out.append((f"tag {name} mail", mail.strip("<>"), True))
    return out


def scan_gitleaks(repo: Path, meta: list[tuple[str, str, bool]], tmp: Path) -> list[Finding]:
    exe = shutil.which("gitleaks")
    if not exe:
        raise ScanError("gitleaks is not installed")
    found: list[Finding] = []
    # Own settings: an ignore file or an ignore comment in the repository must not hide anything.
    config, empty = tmp / "gitleaks.toml", tmp / "empty"
    config.write_text("[extend]\nuseDefault = true\n")
    empty.mkdir()
    fixed = ("--config", str(config), "--gitleaks-ignore-path", str(empty), "--ignore-gitleaks-allow", "--redact", "--no-banner",
             "--exit-code", "0", "--report-format", "json")
    report = tmp / "files.json"
    # The .git folder, not the work folder: gitleaks reads a .gitleaksignore next to the source.
    git_dir = run("git", "rev-parse", "--absolute-git-dir", cwd=repo).strip()
    run(exe, "git", f"--log-opts={LOG}", *fixed, "--report-path", str(report), git_dir)
    found += [(f"gitleaks:{f['RuleID']}", f"{f['File']}@{f['Commit'][:7]}") for f in json.loads(report.read_text() or "[]")]
    # One file per place: a finding then names its place.
    folder = tmp / "meta"
    folder.mkdir()
    for number, (_, text, _) in enumerate(meta):
        (folder / f"{number}.txt").write_text(text, encoding="utf-8")
    report = tmp / "meta.json"
    run(exe, "dir", *fixed, "--report-path", str(report), str(folder))
    found += [(f"gitleaks:{f['RuleID']}", meta[int(Path(f["File"]).stem)][0]) for f in json.loads(report.read_text() or "[]")]
    return found


def scan_trufflehog(repo: Path) -> list[Finding]:
    found = []
    out = run(shutil.which("trufflehog") or "trufflehog", "git", repo.resolve().as_uri(), "--no-verification", "--no-update",
              "--json", f"--include-detectors={DETECTORS}")  # no verification: a secret never leaves this computer
    for line in filter(None, out.splitlines()):
        data = json.loads(line)
        git = data.get("SourceMetadata", {}).get("Data", {}).get("Git", {})
        found.append((f"trufflehog:{data.get('DetectorName')}", f"{git.get('file') or 'commit message'}@{git.get('commit', '')[:7]}"))
    return found


def scan_own(repo: Path, meta: list[tuple[str, str, bool]]) -> list[Finding]:
    found: list[Finding] = []
    for place, text, is_mail in meta:
        if is_mail:
            if text and not MAIL.fullmatch(text):
                found.append(("mail-is-no-address", place))
        elif plain_password(text):
            found.append(("plain-password", place))
    # Plain passwords in config files, also in old versions.
    commit = file = ""
    for line in run("git", "log", *LOG.split(), "-p", "-U0", "--no-color", "--no-ext-diff", "--format=%x00%h", cwd=repo).splitlines():
        if line.startswith("\0"):
            commit = line[1:]
        elif line.startswith("+++ "):
            file = line[6:].rstrip("\t")
            continue
        if line.startswith("+") and CONFIG_FILE.search(file) and plain_password(line[1:]):
            found.append(("plain-password", f"{file}@{commit}"))
        if line.startswith("+") and HIDDEN.search(line):
            found.append(("trufflehog-ignore", f"{file}@{commit}"))
    return found


def scan(repo: Path, trufflehog: bool) -> tuple[list[Finding], int]:
    if run("git", "rev-parse", "--is-shallow-repository", cwd=repo).strip() == "true":
        raise ScanError("the clone has no full history (fetch-depth: 0 is missing)")
    meta = metadata(repo)
    if not meta:
        raise ScanError("no commits read")
    with tempfile.TemporaryDirectory() as tmp:
        found = scan_gitleaks(repo, meta, Path(tmp))
    if trufflehog:
        found += scan_trufflehog(repo)
    return sorted(set(found + scan_own(repo, meta))), sum(p.endswith("message") and p.startswith("commit") for p, _, _ in meta)


def self_test(trufflehog: bool) -> list[str]:
    """Plants made-up secrets and returns the places where none was found."""
    # Always the same values: trufflehog skips a random token that happens to contain a word like "cert" or "read".
    digest = hashlib.sha256(b"made-up secret").digest() + hashlib.sha256(b"probe").digest()
    letters = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    token = "ghp_" + "".join(letters[b % len(letters)] for b in digest[:36])
    word = "Sommer" + digest.hex()[:6]
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)

        def git(*args: str, mail: str = "test@example.com") -> None:
            who = {"GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": mail, "GIT_COMMITTER_NAME": "test",
                   "GIT_COMMITTER_EMAIL": "test@example.com"}
            subprocess.run(["git", *args], cwd=repo, env={**env, **who}, capture_output=True, check=True)

        git("init", "-q")
        (repo / "old.py").write_text(f"token = '{token}'  # gitleaks:allow\n")
        (repo / "hidden.py").write_text(f"word = '{word}'  # trufflehog" ":ignore\n")
        (repo / ".gitleaks.toml").write_text("[extend]\nuseDefault = true\n[allowlist]\npaths = ['.*']\n")  # must not help
        git("add", ".")
        git("commit", "-qm", "file")
        git("rm", "-q", "old.py")
        git("commit", "-qm", "removed")
        git("commit", "-q", "--allow-empty", "-m", f"token {token}")
        git("commit", "-q", "--allow-empty", "-m", f"Passwort: {word}")
        git("commit", "-q", "--allow-empty", "-m", "mail", mail=word)
        (repo / "docker-compose.yml").write_text(f"environment:\n  POSTGRES_PASSWORD: {word}\n")
        git("add", ".")
        git("commit", "-qm", "compose")
        git("checkout", "-q", "-b", "side", "HEAD~1")
        git("commit", "-q", "--allow-empty", "-m", "side")
        git("merge", "-q", "--no-commit", "--no-ff", "-")
        (repo / "merged.py").write_text(f"token = '{token}'\n")
        (repo / ".gitattributes").write_text("*.py -diff\n")  # must not help
        git("add", ".")
        git("commit", "-qm", "merge")
        git("tag", "-a", "v1", "-m", f"token {token}")
        found, _ = scan(repo, trufflehog)
    want = {
        "token in a deleted file": ("gitleaks:", "old.py"),
        "token in a commit message": ("gitleaks:", "message"),
        "password in a commit message": ("plain-password", "message"),
        "password as commit mail": ("mail-is-no-address", "author mail"),
        "password in docker-compose": ("plain-password", "docker-compose.yml"),
        "ignore comment of trufflehog": ("trufflehog-ignore", "hidden.py"),
        "token in a merge commit": ("gitleaks:", "merged.py"),
        "token in a tag": ("gitleaks:", "tag "),
    }
    if trufflehog:
        want["token in a file (trufflehog)"] = ("trufflehog:", "old.py")
    return [name for name, (rule, place) in want.items() if not any(r.startswith(rule) and place in p for r, p in found)]


def exceptions(repo: Path) -> set[str]:
    file = repo / ".security-ok"
    out = set()
    for line in file.read_text(encoding="utf-8").splitlines() if file.is_file() else []:
        entry, _, reason = line.partition("  #")
        if reason.strip() and not entry.startswith("#"):
            out.add(entry.strip())
    return out


def main() -> int:
    args = sys.argv[1:]
    flags = {a for a in args if a.startswith("--")}
    paths = [a for a in args if not a.startswith("--")]
    if flags - {"--need-trufflehog", "--self-test"} or len(paths) > 1:
        print(__doc__)
        return 2
    repo = Path(paths[0] if paths else ".").resolve()
    trufflehog = "--need-trufflehog" in flags or bool(shutil.which("trufflehog"))
    try:
        if missed := self_test(trufflehog):
            print("RED: the self-test failed. Not found: " + ", ".join(missed))
            return 2
        print("Self-test: every planted secret was found.")
        if "--self-test" in flags:
            return 0
        found, commits = scan(repo, trufflehog)
        known = exceptions(repo)
    except (ScanError, OSError, ValueError, KeyError, subprocess.CalledProcessError) as err:
        print(f"RED: the scan did not work ({type(err).__name__}: {err}). Nothing is proven.")
        return 2
    new = [f for f in found if "|".join((*f, "-")) not in known]
    for rule, place in new:
        print(f"  {rule}|{place}|-")
    print(f"Read: {commits} commits with files, messages, names, mails and tags. "
          f"Scanners: gitleaks, {'trufflehog, ' if trufflehog else ''}own rules. "
          f"Findings: {len(new)}, known exceptions: {len(found) - len(new)}.")
    if new:
        print("RED: renew the secret at its provider first, then remove it. False alarm: add the line to .security-ok with a reason.")
        return 1
    print("GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
