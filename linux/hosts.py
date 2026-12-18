"""Manage the relay's exact hosts mappings and boot service on one WSL distro."""
# Managed by codex-wsl-relay v1
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

HOSTS = Path("/etc/hosts")
HELPER = Path("/usr/local/lib/codex-wsl-relay.py")
UNIT = Path("/etc/systemd/system/codex-wsl-relay.service")
TAG = b"# codex-wsl-relay:v1"
OWNER = b"# Managed by codex-wsl-relay v1"
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def validate(csv):
    names = csv.split(",")
    if not 1 <= len(names) <= 32 or len(set(names)) != len(names):
        raise ValueError("Expected 1-32 unique DNS names")
    for name in names:
        labels = name.split(".")
        if (len(name) > 253 or len(labels) < 2 or
                any(not LABEL.fullmatch(s) for s in labels) or
                not labels[-1][0].isalpha() or labels[-1] == "localhost"):
            raise ValueError("Invalid DNS name")
    return names


def render(original, names):
    """Return the new bytes without changing unrelated lines or line endings."""
    wanted = {host.encode("ascii") for host in names}
    kept = []
    for line in original.splitlines(keepends=True):
        content, sep, comment = line.partition(b"#")
        fields = content.lower().split()
        if sep and comment.strip() == TAG[1:].strip():
            if len(fields) != 2 or fields[0] != b"127.0.0.1":
                raise ValueError("Unexpected managed line; inspect /etc/hosts")
            continue
        if any(field.rstrip(b".") in wanted for field in fields[1:]):
            raise ValueError("Unmanaged hostname conflict in /etc/hosts")
        kept.append(line)
    output = b"".join(kept)
    if names and output and not output.endswith(b"\n"):
        output += b"\n"
    for host in names:
        output += b"127.0.0.1 " + host.encode("ascii") + b" " + TAG + b"\n"
    return output


def read_owned(path):
    if path.is_symlink():
        raise ValueError(f"Refusing symlink {path}")
    if not path.exists():
        return None
    data = path.read_bytes()
    if OWNER not in data.splitlines()[:3]:
        raise ValueError(f"Unmanaged file at {path}")
    return data


def replace(path, data):
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            os.fchmod(tmp.fileno(), 0o644)
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def systemctl(*args):
    subprocess.run(["systemctl", *args], check=True)


def update(names):
    if HOSTS.is_symlink() or not HOSTS.is_file():
        raise ValueError("Expected a regular /etc/hosts")
    original = HOSTS.read_bytes()
    result = render(original, names)
    if result != original:
        # WSL manages this file. Keep its inode, owner and permissions.
        try:
            HOSTS.write_bytes(result)
        except OSError:
            HOSTS.write_bytes(original)
            raise


def install(names):
    if HOSTS.is_symlink():
        raise ValueError("Refusing symlink /etc/hosts")
    render(HOSTS.read_bytes(), names)
    old_helper, old_unit = read_owned(HELPER), read_owned(UNIT)
    unit = f"""# Managed by codex-wsl-relay v1
[Unit]
Description=WSL loopback mappings for Codex WSL Relay
After=local-fs.target
Before=multi-user.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -B {HELPER} apply {','.join(names)}
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
"""
    try:
        replace(HELPER, Path(__file__).read_bytes())
        replace(UNIT, unit.encode("ascii"))
        systemctl("daemon-reload")
        systemctl("enable", UNIT.name)
        systemctl("restart", UNIT.name)
    except Exception:
        if old_unit is None and UNIT.exists():
            subprocess.run(["systemctl", "disable", "--now", UNIT.name], check=False)
        replace(HELPER, old_helper)
        replace(UNIT, old_unit)
        systemctl("daemon-reload")
        if old_unit is not None:
            systemctl("restart", UNIT.name)
        raise


def remove():
    read_owned(HELPER)
    if read_owned(UNIT) is not None:
        systemctl("disable", "--now", UNIT.name)
    update([])
    replace(UNIT, None)
    replace(HELPER, None)
    systemctl("daemon-reload")


def main(args):
    if args == ["remove"]:
        remove()
    elif len(args) == 2 and args[0] in {"apply", "install", "preflight"}:
        names = validate(args[1])
        if args[0] == "apply":
            update(names)
        elif args[0] == "install":
            install(names)
        else:
            read_owned(HELPER)
            read_owned(UNIT)
            if not Path("/run/systemd/system").is_dir():
                raise ValueError("Enable systemd in WSL first")
            if HOSTS.is_symlink():
                raise ValueError("Refusing symlink /etc/hosts")
            render(HOSTS.read_bytes(), names)
    else:
        raise ValueError("Usage: hosts.py preflight|install|apply HOSTS or remove")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
