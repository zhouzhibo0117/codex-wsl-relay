# Changelog

## 1.0.0

First public version.

- Routes TLS connections for exact hostnames through a Windows loopback listener.
- Includes public Codex defaults and an ignored local configuration for additional services.
- Manages one WSL distribution, boot-time hosts mappings and Windows user login startup.
- Provides a temporary TLS smoke test, installed diagnostics, offline test harness and bilingual setup and recovery guides.
- Requires mirrored WSL 2 networking and systemd for installed use. Only TCP/TLS connections with visible SNI are supported.
