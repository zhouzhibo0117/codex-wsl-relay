# Installation and recovery

[English home](../README.md) · [中文使用说明](usage.zh-CN.md) · [Test harness](harness.md)

## Before installation

Use a trusted Git checkout on a local Windows drive. The login entry runs code from this path, and the Linux installer executes the checked-out helper as root in the selected distribution. Review changes before pulling updates. Avoid shared writable directories. No package manager or build step is needed.

In Windows PowerShell, replace `Ubuntu` with a development distro from the list.

```powershell
wsl --list --verbose
wsl -d Ubuntu -- wslinfo --networking-mode
wsl -d Ubuntu -- systemctl is-system-running
wsl -d Ubuntu -- /usr/bin/python3 --version
node --version
Get-NetTCPConnection -LocalPort 443 -State Listen -ErrorAction SilentlyContinue
```

Check for WSL 2, `mirrored`, a running systemd manager, Python 3.10+ and Node.js 22+. A service bound to `127.0.0.1:443` or a wildcard can conflict. Identify its owner before changing anything.

For mirrored networking, merge the following setting into the existing `[wsl2]` section of `%UserProfile%\.wslconfig`. Keep unrelated settings. Changes apply to every WSL 2 distro and may require restarting WSL. Save work before doing so. See [Microsoft's networking guide](https://learn.microsoft.com/windows/wsl/networking#mirrored-mode-networking) and [systemd setup](https://learn.microsoft.com/windows/wsl/systemd).

```ini
[wsl2]
networkingMode=mirrored
```

Run `node tools/smoke.cjs Ubuntu` to test the default public domains on a temporary port. The smoke test ignores local overrides, uses the Linux trust store and exits after the handshake. It requires no elevated shell.

## Configuration

`config.local.json` takes precedence over `config.example.json`. It replaces the entire list. Keep 1–32 unique lowercase ASCII DNS names with at least two labels. No IPs, wildcards, schemes, path segments or ports. Add only approved endpoints you trust. Private hosts stay in the ignored local file.

```powershell
Copy-Item -LiteralPath .\config.example.json -Destination .\config.local.json
# Edit the copy, then validate it.
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Validate
```

Use the public defaults unless you need a different list. To change it later, run Disable, edit the local config and run Enable. The relay handles a single distribution at a time. The initial Enable uses the default distribution unless you pass `-Distro`. Further commands use the recorded distro.

## Operations

Run commands from the repository root in Windows PowerShell.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Enable -Distro Ubuntu
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Status
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Check
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Disable
```

Run the last command only to remove the installation. `Status` is local. `Check` performs live TLS handshakes in config order. It checks the server certificate and hostname without sending credentials or HTTP requests. A successful check does not verify a subscription, model entitlement or streaming. Test the original WSL chat with a short message.

The launchers use a per-process RemoteSigned execution policy. Organization policy still applies. If a downloaded archive is blocked, use a trusted Git checkout or ask your administrator about signed scripts.

## System changes

| Location | Purpose |
| --- | --- |
| Windows `127.0.0.1:443` | Active Node.js TCP listener |
| `%LOCALAPPDATA%\CodexWslRelay\install.json` | Checkout path, distro and active names |
| `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\CodexWslRelay` | Login command for the current user |
| `/etc/systemd/system/codex-wsl-relay.service` | Boot-time oneshot for the selected distro |
| `/usr/local/lib/codex-wsl-relay.py` | Linux copy of the mapping helper |
| `/etc/hosts` | Tagged loopback records ending in `# codex-wsl-relay:v1` |

All applications in the distro use those host records unless they supply their own DNS or proxy. No changes are made to Windows hosts, DNS servers, WSL networking mode, firewall rules, trust stores or Codex settings. The relay does not install a crash supervisor.

## Recovery

| Symptom | Next check |
| --- | --- |
| Smoke test fails | Verify the Windows path, mirrored networking, Linux CA trust, and loopback access. |
| Port conflict | Identify the owner. Disable any older relay from its own directory. |
| Unmanaged hostname | Inspect the existing record. The helper refuses to replace an untagged mapping. |
| Check fails after login | Verify Node.js is on the Windows user PATH and the checkout has not moved. Run Enable again. |
| Certificate error | Check the system clock and the approved trust chain. Keep verification enabled. |
| HTTPS works, chat fails | Check the selected model, provider, account and service status. Other login domains may need separate access. |

Disable from the original directory **before** upgrading, switching distro, moving the folder or deleting files. Re-enable from the new checkout. To recover from an interrupted removal, restore the same checkout and distro and repeat Disable. If the distro was deleted, inspect the table above with your administrator and remove only entries whose ownership you have verified. Keep any pre-existing `.wslconfig` and unrelated hosts records intact.

Only TLS over TCP with a visible, supported SNI name is routed. The relay does not handle UDP/QUIC, plain HTTP, general CONNECT requests or hidden SNI. An external proxy or application-managed DNS may bypass host mappings. For trust boundaries, see [SECURITY.md](../SECURITY.md).
