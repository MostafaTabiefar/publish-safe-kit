"""Scan a folder (or the files git would commit) for things that must not be published:
secrets, internal hosts and IPs, personal data, and YOUR OWN denylist of company/project/person names.

    python publish_scan.py <folder> [--denylist ~/.publish-denylist.txt] [--staged] [--all-files]

- Inside a git repo it scans what git would commit (tracked + untracked-not-ignored), or only staged files with --staged.
  Outside git (or with --all-files) it walks everything except common build/vendor folders.
- The denylist is a plain text file, one term per line (case-insensitive, '#' comments). Keep it OUTSIDE the repo:
  the list of your confidential names is itself confidential.
- Matches are printed masked. Exit code 1 if anything is found, so it works as a pre-commit hook or CI step.
Standard library only.
"""
import argparse
import os
import re
import subprocess
import sys

SKIP_DIRS = {".git", "node_modules", "dist", "build", "__pycache__", ".venv", "venv", ".pytest_cache", ".mypy_cache"}
BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".pbix", ".pbiviz", ".woff", ".woff2", ".ttf", ".otf",
              ".xlsx", ".docx", ".pptx", ".sqlite", ".db", ".bak", ".mdf", ".ldf", ".pyc", ".exe", ".dll"}

LOCKFILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "pipfile.lock", "composer.lock"}

PATTERNS = [
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("Grafana token", re.compile(r"\bglsa_[A-Za-z0-9_]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("OpenAI/Anthropic-style key", re.compile(r"\b(?:sk|sk-ant|sk-proj)-[A-Za-z0-9_\-]{20,}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}")),
    # skip code like password=conn.password / password=os.environ[...]
    ("password in connection string", re.compile(r"(?i)\b(?:password|pwd)\s*=\s*(?![A-Za-z_]\w*[.\[(])[^;'\"\s<>{}$,)]{3,}")),
    ("secret assignment", re.compile(r"(?i)\b(?:api[_-]?key|secret|token|passwd|password)\b\s*[:=]\s*['\"][^'\"<>{}$\s]{8,}['\"]")),
    ("private IPv4", re.compile(r"\b(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}\b")),
    ("Windows user path", re.compile(r"(?i)\b[A-Z]:\\Users\\(?!Public\\|Default\\|<)[A-Za-z0-9._-]+")),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("Iranian mobile number", re.compile(r"(?<!\d)(?:\+98|0)9\d{9}(?!\d)")),
    ("Windows SID", re.compile(r"\bS-1-5-21-\d+-\d+-\d+-\d+\b")),
]
# addresses and numbers that are fine to publish
ALLOW = [
    re.compile(r"@(?:example\.(?:com|org|net)|users\.noreply\.github\.com|anthropic\.com)\b", re.I),
    re.compile(r"no-?reply@", re.I),
    re.compile(r"(?:\+98|0)9\d{2}0{4,}\d{0,3}"),          # obviously fake: 0912000000x
]


def mask(s):
    return s if len(s) <= 6 else s[:3] + "…" + s[-2:]


def git_files(folder, staged):
    try:
        cmd = ["git", "-C", folder, "diff", "--cached", "--name-only", "--relative", "--diff-filter=ACMR", "-z"] if staged else \
              ["git", "-C", folder, "ls-files", "-co", "--exclude-standard", "-z"]
        # -z: without it git quotes non-ASCII names, and those files could not be opened
        out = subprocess.run(cmd, capture_output=True, check=True).stdout.decode("utf-8", "replace")
        return [os.path.join(folder, p) for p in out.split("\0") if p]
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def read_text(folder, path, staged):
    """What will be committed: the staged version with --staged, else the file on disk. None if unreadable."""
    if staged:
        rel = os.path.relpath(path, folder).replace(os.sep, "/")
        p = subprocess.run(["git", "-C", folder, "show", f":./{rel}"], capture_output=True)
        return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def walk(folder):
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            yield os.path.join(root, f)


def load_denylist(path):
    if not path or not os.path.exists(path):
        return []
    terms = []
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line:
            terms.append((line, re.compile(re.escape(line), re.I)))
    return terms


def load_owner(path):
    """Owner names and accounts that may appear in LICENSE files (copyright lines), even if denylisted."""
    if not path or not os.path.exists(path):
        return []
    names = [ln.split("#", 1)[0].strip() for ln in open(path, encoding="utf-8")]
    return [re.compile(re.escape(n), re.I) for n in sorted(filter(None, names), key=len, reverse=True)]


def owner_paths(owner):
    """The owner's account as part of a repo path (owner/repo, github.com/owner/...) is fine in any file."""
    return [re.compile(rx.pattern + r"(?=/)", re.I) for rx in owner]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--denylist", default=os.environ.get("PUBLISH_DENYLIST", os.path.expanduser("~/.publish-denylist.txt")))
    ap.add_argument("--owner", default=os.environ.get("PUBLISH_OWNER", os.path.expanduser("~/.publish-owner.txt")),
                    help="names/accounts allowed in LICENSE* files only (one per line)")
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--all-files", action="store_true")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    deny = load_denylist(a.denylist)
    owner = load_owner(a.owner)
    owner_in_path = owner_paths(owner)
    files = None if a.all_files else git_files(a.folder, a.staged)
    mode = "git" if files is not None else "walk"
    files = files if files is not None else list(walk(a.folder))
    findings, binaries, unread = 0, [], []
    for path in files:
        ext = os.path.splitext(path)[1].lower()
        rel = os.path.relpath(path, a.folder)
        for t, rx in deny:                       # file NAMES can leak too
            if rx.search(rel):
                print(f"{rel}: [denylist in path] {mask(t)}")
                findings += 1
        if ext in BINARY_EXT:
            binaries.append(rel)
            continue
        text = read_text(a.folder, path, a.staged and mode == "git")
        if text is None:
            unread.append(rel)
            continue
        # lockfiles carry third-party package metadata (authors' public emails): check them for secrets only
        is_lock = os.path.basename(path).lower() in LOCKFILES
        is_license = os.path.basename(path).upper().startswith("LICENSE")
        for n, line in enumerate(text.splitlines(), 1):
            checked = line
            for rx_o in (owner if is_license else owner_in_path):   # copyright holder / own repo paths
                checked = rx_o.sub("", checked)
            for t, rx in deny:
                if rx.search(checked):
                    print(f"{rel}:{n}: [denylist] {mask(t)}")
                    findings += 1
            for label, rx in PATTERNS:
                if is_lock and label in ("email", "Iranian mobile number"):
                    continue
                for m in rx.finditer(line):
                    s = m.group(0)
                    if any(al.search(s) for al in ALLOW):
                        continue
                    print(f"{rel}:{n}: [{label}] {mask(s)}")
                    findings += 1
    print(f"\nscanned {len(files)} files ({mode}), denylist terms: {len(deny)}, findings: {findings}")
    if binaries:
        print(f"binary files to review by eye ({len(binaries)}): " + ", ".join(binaries[:20]) + (" …" if len(binaries) > 20 else ""))
    if unread:
        print(f"WARNING: could not read, NOT scanned ({len(unread)}): " + ", ".join(unread[:20]) + (" …" if len(unread) > 20 else ""))
    if not deny:
        print("WARNING: no denylist loaded; company/person/project names are NOT being checked.")
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
