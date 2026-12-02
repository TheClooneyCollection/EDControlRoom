"""Command-line entry point for the Control Room web server."""

from __future__ import annotations

import argparse
import ipaddress
import socket
import sys

DEFAULT_OBSERVER_ACCESS_TOKEN = "edcr"


# Ranges we never want to advertise as a LAN address, even when the OS hands
# them to us. VPN tunnels (Cloudflare WARP in particular) park local endpoints
# in 198.18/15, and CGNAT/link-local ranges are unreachable from the LAN too.
_EXCLUDED_LAN_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),  # loopback
    ipaddress.ip_network("169.254.0.0/16"),  # link-local
    ipaddress.ip_network("100.64.0.0/10"),  # CGNAT (also used by Tailscale)
    ipaddress.ip_network("198.18.0.0/15"),  # RFC 2544 benchmark; used by WARP
)

_PRIVATE_LAN_NETWORKS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)


def _classify_lan_candidate(host: str) -> int | None:
    """Return a sort rank for a candidate LAN address, or None to reject it."""
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return None
    if not isinstance(addr, ipaddress.IPv4Address):
        return None
    for network in _EXCLUDED_LAN_NETWORKS:
        if addr in network:
            return None
    for network in _PRIVATE_LAN_NETWORKS:
        if addr in network:
            return 0
    return 1


def _iter_local_ipv4() -> list[str]:
    """Best-effort enumeration of this machine's IPv4 interface addresses (see `edcr.platform.lan`)."""
    from edcr.platform.lan import local_ipv4_interfaces

    return [str(interface.ip) for interface in local_ipv4_interfaces(sys.platform)]


def _route_ipv4() -> list[str]:
    """The address the default route leaves from, if any."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("8.8.8.8", 80))
            return [probe.getsockname()[0]]
    except OSError:
        return []


def _ranked_lan_hosts(candidates: list[str]) -> list[str]:
    """Accepted LAN addresses, private ranges first, otherwise in candidate order."""
    ranked: list[tuple[int, int, str]] = []
    seen: set[str] = set()
    for order, host in enumerate(candidates):
        if not host or host in seen:
            continue
        seen.add(host)
        rank = _classify_lan_candidate(host)
        if rank is None:
            continue
        ranked.append((rank, order, host))
    return [host for _, _, host in sorted(ranked)]


def _detect_lan_host() -> str:
    candidates = _route_ipv4()
    try:
        for info in socket.getaddrinfo(
            socket.gethostname(), None, socket.AF_INET, socket.SOCK_STREAM
        ):
            candidates.append(info[4][0])
    except OSError:
        pass
    candidates.extend(_iter_local_ipv4())

    ranked = _ranked_lan_hosts(candidates)
    if ranked:
        return ranked[0]

    raise RuntimeError("could not determine a LAN IPv4 address; use --host explicitly")


def _detect_lan_hosts() -> list[str]:
    """Every LAN interface address, for `[control_room] lan_all_interfaces`. Only addresses the machine
    reports on an interface: a stale host name entry would fail the bind."""
    return _ranked_lan_hosts(_route_ipv4() + _iter_local_ipv4())


def _no_lan_hosts() -> list[str]:
    return []


def main() -> None:
    parser = argparse.ArgumentParser(
        description="EDControlRoom Control Room — web server"
    )
    parser.add_argument(
        "mode",
        nargs="?",
        default="local",
        choices=["serve", "lan", "local", "hub", "peer"],
        help="default: local; hub / peer: lan as that hub role, whatever [hub] role says",
    )
    parser.add_argument("--config", default="config.toml")
    parser.add_argument("--host", help="serve bind host (default: 127.0.0.1)")
    parser.add_argument(
        "--lan",
        action="store_true",
        help="serve on the detected non-loopback LAN IPv4 address",
    )
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--token", help="shared access token for server observer mode")
    parser.add_argument(
        "--no-tts",
        action="store_true",
        help="serve/lan/local: do not speak callouts on the server host",
    )
    args = parser.parse_args()

    if args.lan and args.mode not in {"serve", "lan", "hub", "peer"}:
        parser.error("--lan is only valid with serve")

    hub_role = args.mode if args.mode in {"hub", "peer"} else None
    serve_lan = args.lan or args.mode == "lan" or hub_role is not None
    serve_local = args.mode == "local"
    from edcr.control_room.server.serve import serve_observer_mode
    from edcr.hub.discovery import advertise_address

    if serve_lan and args.host:
        parser.error("LAN serve mode cannot be combined with --host")
    if serve_local and args.host:
        parser.error(
            "--host requires serve mode: use serve --host <address>, or lan for automatic LAN detection"
        )
    access_token = args.token or DEFAULT_OBSERVER_ACCESS_TOKEN
    web_default_access_token = "" if args.token else DEFAULT_OBSERVER_ACCESS_TOKEN
    try:
        if serve_lan:
            host = _detect_lan_host()
        elif serve_local:
            host = "127.0.0.1"
        else:
            host = args.host or "127.0.0.1"
    except RuntimeError as exc:
        parser.error(str(exc))
    serve_observer_mode(
        config_path=args.config,
        host=host,
        port=args.port,
        # The hub advertises where peers can reach it: `lan` binds the detected LAN address already.
        advertise_host=advertise_address(host, _detect_lan_host),
        # Every other LAN interface, when `[control_room] lan_all_interfaces` is on.
        lan_hosts=_detect_lan_hosts if serve_lan else _no_lan_hosts,
        access_token=access_token,
        speak_tts=not args.no_tts,
        hub_role=hub_role,
        web_default_access_token=web_default_access_token,
    )
