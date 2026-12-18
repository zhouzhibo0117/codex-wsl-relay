# Security policy

## Trust model

This utility is for services you are authorized to reach through Windows. Confirm local network and device policy before using it. Review the checkout before enabling it. The Windows login entry runs code from this checkout as your user. The Linux installer runs the mapping helper as root inside one WSL distribution. Do not install from an untrusted or shared writable directory.

The listener binds to IPv4 loopback only. **Loopback is not user authentication.** Other local processes and guests with loopback access may connect to the permitted services. A configured name is resolved by Windows. An exact SNI allowlist does not constrain destination IP ranges or validate a DNS server. Use trusted names and trusted DNS. The relay does not provide access control for applications behind those names.

The relay reads unencrypted TLS handshake metadata, including the server name. It does not terminate TLS, install CAs, log requests or store API credentials. The original TLS client remains responsible for certificate and hostname checks. Hosts and distro names are visible in the local configuration, install state, helper arguments and systemd unit. Treat them as potentially sensitive.

## Boundaries

The parser accepts a maximum 64 KiB ClientHello in at most 128 TLS records. Each record is limited to 16 KiB. The listener allows 256 concurrent sockets, waits up to 10 seconds for a supported hello and 15 seconds for an upstream connection, and closes sockets after 15 minutes of inactivity. Unsupported or missing names are rejected. These limits reduce accidental resource exhaustion without isolating a hostile local user.

Enabling changes name resolution for every process using the distro's hosts file. If forwarding stops, the entries remain. Use Disable to remove them. Keep the project directory until removal is complete.

## Reporting a vulnerability

Use the repository's **Security → Report a vulnerability** option if available. If private reporting is unavailable, ask the maintainer for a private channel without including exploit details. Include the affected release, minimal reproduction with fictional domains, impact and any workaround. Remove personal information, local paths, session contents, keys and internal addresses. Security fixes target the latest release.
