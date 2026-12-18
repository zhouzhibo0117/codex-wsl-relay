"""Conservative pre-publication checks over Git's index, including file names."""
import re
import subprocess
import sys
from pathlib import PurePosixPath

# Only print file names and categories, never matched text or secrets.
RULES = {
    "local account path": rb"(?i)(?:[a-z]:[\\/]+users[\\/]|/(?:home|Users)/[a-z0-9_.-]+|/mnt/[a-z]/Users/)",
    "private address": rb"(?<![\d.])(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2,3}\b",
    "private key": rb"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "credential": rb"\b(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[a-zA-Z0-9_-]{20,}",
    "authenticated URL": rb"(?i)https?[:]//[^\s/]+:[^\s/]+@",
    "bearer token": rb"(?i)\bbearer\s+[a-z0-9._-]{18,}",
}
BLOCKED = {".log", ".pem", ".key", ".zip", ".bak", ".sqlite", ".pyc", ".pid"}


def audit():
    failures = []
    paths = subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0")
    for raw in filter(None, paths):
        path = raw.decode("utf-8")
        item = PurePosixPath(path)
        if (item.suffix.lower() in BLOCKED or item.name.startswith(".env") or
                ".local." in item.name or {"node_modules", "backups"} & set(item.parts)):
            failures.append((path, "local or generated file"))
            continue
        data = subprocess.check_output(["git", "show", ":" + path])
        if b"\0" in data:
            failures.append((path, "unexpected binary"))
        for label, pattern in RULES.items():
            if re.search(pattern, data):
                failures.append((path, label))
    for path, label in failures:
        print(f"{path}: {label}")
    print(f"Checked {len(paths)-1} tracked files; {len(failures)} finding(s).")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(audit())
