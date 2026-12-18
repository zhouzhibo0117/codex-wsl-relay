# Test harness

The project separates byte forwarding, operating system changes and real network checks. Most changes can be verified with no GitHub account, model subscription, administrator session or third-party packages.

| Layer | Command | Side effects |
| --- | --- | --- |
| Node | `node --test` | Loopback sockets on ephemeral ports |
| Linux | `python3 -B -m unittest discover -v -s tests -p 'test_*.py'` | Temporary directory and simulated systemd |
| Windows | `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\tests\control.ps1` | Temporary state file and simulated OS actions |
| Configuration | `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\relay.ps1 Validate` | Reads local config only |
| Integration | `node tools/smoke.cjs Ubuntu` | Temporary listener, two outbound TLS handshakes |
| Installed checks | `.\check.cmd` | Checks active state and connects to configured destinations |
| Publication | `python3 tools/audit.py` | Reads Git index blobs, prints categories and paths |

## Offline tests

Run from the repository root. Node 22+ uses the built-in test runner. Use a Linux filesystem or WSL for the Python suite because the installer uses POSIX file permissions. Windows tests cover both Windows PowerShell 5.1 and PowerShell 7. Substitute `pwsh.exe` for `powershell.exe` to test the latter.

- `tests/relay.test.cjs` builds synthetic handshakes for each split point and tests a real TLS client against a local sink. Unknown names, oversized records, duplicate SNI and malformed lengths must fail before the dialer sees them. The echo fixture checks the original wire bytes.
- `tests/test_hosts.py` patches every OS path and replaces service commands. It exercises mapping conflicts, a failed restart, boot recreation and repeat removal. Never run these tests with sudo.
- `tests/control.ps1` imports controller functions, replaces process, registry and WSL operations, and checks enable, repeat enable, disable, repeat disable and rollback against a temporary file.

CI checks Node on Linux and Windows, the two Windows shells and the Python suite on Linux. It never edits a real distribution, uses a model key or calls an external model. The live checks below require an authorized workstation.

## Integration without installing

1. Confirm the selected distro uses mirrored networking.
2. From a Windows checkout, run `node tools/smoke.cjs Ubuntu`, substituting the distro name.
3. Expect two lines containing `OK` and a TLS version, followed by exit code 0. The smoke harness binds only to `127.0.0.1` on an OS-assigned port and tests the public defaults even if local overrides exist.
4. Verify the process exits. No systemd unit, registry entry or managed mapping is needed.

The TLS handshake proves certificate and server-name validation. It does not exercise authentication, billing, model availability, WebSocket streaming or automatic login startup.

## Full lifecycle on a disposable test machine

Use a clean user profile and disposable WSL distro. Never point this test at a workstation running a different relay.

1. Record the pre-test WSL hosts file and startup state locally. Do not attach those files to a public issue.
2. Run Enable twice. Confirm a single owned listener, one login value and a single marked line per configured name. Run Check.
3. Reboot the test environment. Verify boot-time mappings, login startup and Check. If changing a distro, disable the previous installation first.
4. With a test account and permission to consume a small amount of quota, open a WSL chat and ask for a unique short phrase. Confirm an exact, completed reply. Never include account credentials in a test case.
5. Disable twice. Confirm unrelated records remain, managed files are removed and the process stops. Simulate a port conflict and an untagged hosts entry separately. Both attempts must fail without changing their owners.

## Release checklist

- Review every changed executable, including the Linux helper run as root and the Windows login command.
- Run the offline matrix and the temporary integration check. Distinguish completed live checks from untested environments in release notes.
- Stage only intentional files. Review `git diff --cached --check`, `git diff --cached`, `git ls-files` and `python3 tools/audit.py`. The scanner covers common credential formats and local paths. Manually check private domains, company identifiers and author metadata too.
- Confirm that the example configuration contains only the two documented public hosts. Test documentation links and recovery instructions.
- Update the changelog and version together. Publish from a clean commit after review. Never upload a raw installation directory or test logs.
