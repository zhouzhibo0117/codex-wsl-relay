# Codex WSL Relay

**Use the Windows network path for selected HTTPS services in WSL 2.** A small, loopback-only TLS relay for the case where Codex can connect from Windows but times out in Linux.

[简体中文](README.zh-CN.md) · [Setup and recovery](docs/usage.md) · [Design](docs/design.md) · [Test harness](docs/harness.md) · [Security](SECURITY.md) · [MIT](LICENSE)

```text
WSL 2 client                  Windows                         Destination
chatgpt.com ── TLS ──► 127.0.0.1:443 ── TCP via Windows ──► chatgpt.com:443
                            │
                            └── Match the exact TLS server name
```

The client keeps its original hostname and validates the destination certificate. The relay reads the TLS ClientHello to select a configured host and forwards the original bytes. It has no package dependencies, installs no certificates and needs no API keys.

## Is this the right tool?

Use it when Windows already has authorized access to a service, WSL can reach ordinary websites and connections to that particular service stall. Test both paths before installing.

- **Windows fails too** — check the upstream service or your network first.
- **Both paths already work** — keep your current setup.
- **Only WSL fails** — try the temporary TLS check below. A successful handshake confirms transport, not account permissions.

## Try it without installing

Use Windows 11 with WSL 2 in [mirrored mode](https://learn.microsoft.com/windows/wsl/networking#mirrored-mode-networking), Node.js 22 or newer on Windows, and Python 3.10 or newer in Linux. From a Windows PowerShell prompt in the checkout, substitute your distro name from `wsl --list --verbose`.

```powershell
node --version
wsl --list --verbose
node tools/smoke.cjs Ubuntu
```

This contacts the two default hosts over TLS using an ephemeral loopback port. It sends no HTTP request and makes no persistent changes.

## Enable

Read [what changes](docs/usage.md#system-changes) first. The installed mode needs systemd in WSL, a free Windows IPv4 loopback port 443, and a trusted, stable checkout on a local Windows drive. Only use it where local forwarding is allowed.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Enable -Distro Ubuntu
.\check.cmd
```

For the default WSL distribution, double-click **enable.cmd** instead. Retry a chat in your WSL project after both hosts pass. To reverse the installation, run **disable.cmd** before moving or deleting the checkout.

| Entry point | What it does |
| --- | --- |
| `enable.cmd` | Starts the listener, configures the default distro and enables login startup |
| `check.cmd` | Verifies the listener, startup entry, systemd unit, resolution and certificate chains |
| `disable.cmd` | Removes managed mappings, service, login entry and relay process |

## Choose the domains

The default list contains exactly `chatgpt.com` and `api.openai.com`. All applications in the selected distro see the mappings. To customize, copy `config.example.json` to `config.local.json` and edit the local copy before enabling. If already enabled, disable first. Keep the local file private.

```json
{
  "hosts": ["chatgpt.com", "api.openai.com", "service.example.org"]
}
```

The third name is a placeholder. Use only services you control or have permission to access. See [limitations and configuration](docs/usage.md#configuration) before adding a host.

## Development

```sh
node --test
python3 -B -m unittest discover -v -s tests -p 'test_*.py'
```

The default tests run offline. See the [harness](docs/harness.md) for Windows tests, integration checks and release criteria. Contributions are welcome under the [MIT license](LICENSE).

Independent community project. No affiliation with OpenAI or Microsoft.
