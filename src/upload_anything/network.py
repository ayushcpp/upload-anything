import socket

LOOPBACK_ADDRESS = "127.0.0.1"

# Any public address works here: it is only used to ask the operating system
# which network interface it would route through. No data is sent.
_ROUTE_PROBE_ADDRESS = ("8.8.8.8", 80)


def get_lan_ip() -> str:
    """Return the address other devices on the local network can reach us at.

    Falls back to the loopback address when the machine has no network route,
    so the server can still start and be used from the machine itself.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(_ROUTE_PROBE_ADDRESS)
        except OSError:
            return LOOPBACK_ADDRESS
        return probe.getsockname()[0]


def build_url(host: str, port: int) -> str:
    return f"http://{host}:{port}"
