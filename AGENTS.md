# Working in this repository

Read [the test harness](docs/harness.md) and [security policy](SECURITY.md) first.

- Keep production listening on IPv4 loopback only. Derive upstream destinations exclusively from the validated, exact allowlist.
- Preserve the original TLS bytes and client-side certificate verification. Do not add content logging, telemetry or credential handling.
- Keep one Windows configuration and one active distro. Ownership checks, preflight validation and repeatable cleanup are part of the interface.
- Exercise Windows orchestration using `tests/control.ps1` and Linux changes using `tests/test_hosts.py`. Real installation changes affect the user's environment. Use an authorized disposable setup for lifecycle testing.
- Keep private overrides, local machine details, generated state and test outputs out of Git. Review the staged diff and run `python3 tools/audit.py` before publishing.
- When behavior changes, update both README files, usage guides, the harness and release notes as relevant. Report which tests actually ran.
