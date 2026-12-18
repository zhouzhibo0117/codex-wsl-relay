"""Check WSL resolution and TLS with no credentials or application requests."""
from concurrent.futures import ThreadPoolExecutor
import socket
import ssl
import subprocess
import sys


def probe(host, port):
    try:
        if port == 443:
            peers = {row[4][0] for row in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
            if peers != {"127.0.0.1"}:
                return False, "unexpected resolution"
        context = ssl.create_default_context()
        with socket.create_connection(("127.0.0.1", port), timeout=10) as tcp:
            with context.wrap_socket(tcp, server_hostname=host) as tls:
                return True, tls.version()
    except (OSError, ValueError) as error:
        return False, type(error).__name__


def main(names, port=443):
    service = "codex-wsl-relay.service"
    for action in (("is-active", "is-enabled") if port == 443 else ()):
        subprocess.run(["systemctl", action, "--quiet", service], check=True, timeout=8)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda host: probe(host, port), names))
    for index, (ok, detail) in enumerate(results, start=1):
        print(f"Host {index}: {'OK' if ok else 'FAIL'} ({detail})")
    return int(not all(ok for ok, _ in results))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1].split(","), int(sys.argv[2]) if len(sys.argv) == 3 else 443))
