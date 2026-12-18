# Design and failure modes

[User guide](usage.md) · [Test plan](harness.md) · [Trust assumptions](../SECURITY.md)

## Data path

```mermaid
sequenceDiagram
    participant C as Linux TLS client
    participant L as Windows loopback listener
    participant D as Windows DNS
    participant S as HTTPS service
    C->>L: TCP to 127.0.0.1:443
    C->>L: TLS ClientHello with server name
    L->>L: Validate sizes and exact hostname
    L->>D: Resolve the configured hostname
    D-->>L: Windows address
    L->>S: Connect to port 443
    L->>S: Replay buffered wire bytes
    S-->>L: Certificate and handshake
    L-->>C: Same bytes
    C->>C: Validate the original server identity
    C->>L: Encrypted application bytes
    L->>S: Same bytes
```

Windows resolves the original DNS name independently. A Windows hosts entry pointing the same name back to loopback would cause a forwarding loop. Keep Windows resolution unchanged.

`src/hello.cjs` accepts incomplete TCP reads and reassembles a bounded sequence of TLS records for parsing. It returns a configured DNS name, requests more data, or rejects the connection. `src/relay.cjs` pauses the client until Windows connects, writes the original buffered bytes exactly once, then uses Node streams for backpressure. Unsupported traffic has no fallback destination.

## Control path

`relay.ps1` acquires a per-session mutex. `windows/control.ps1` coordinates the steps below.

1. Validate the input with `src/config.cjs`. Check the selected distro, networking mode, file ownership markers, hosts conflicts and login entry.
2. Verify the listener owner and launch `src/main.cjs` when required. Confirm its process owns the bound port before continuing.
3. Save local state and register the login command. Run the Linux helper to install a root-owned copy and a systemd oneshot.
4. The oneshot rebuilds tagged lines at boot without reading files from a Windows mount. It preserves unrelated records.
5. Disable removes the mappings before the process, then removes the owned startup value and install state. A missing distro or conflicting owner requires manual review.

Runtime exceptions trigger best-effort rollback. A crash or loss of power between operating system operations can leave partial state. See [recovery instructions](usage.md#recovery).

## Design limits

There is one local listener and one selected distro. This keeps startup, ownership and removal unambiguous. Scope changes require updates to validation, privacy review and tests.
