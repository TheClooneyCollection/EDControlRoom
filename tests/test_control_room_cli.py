from __future__ import annotations

import io
import unittest
from unittest.mock import patch

from edcr.control_room.cli import (
    DEFAULT_OBSERVER_ACCESS_TOKEN,
    _detect_lan_host,
    _detect_lan_hosts,
    _no_lan_hosts,
    main,
)


class ControlRoomCliTests(unittest.TestCase):
    def test_default_start_serves_local(self) -> None:
        from control_room import main as launch

        starts = []
        with (
            patch("sys.argv", ["control_room.py"]),
            patch(
                "edcr.control_room.server.serve.serve_observer_mode",
                side_effect=lambda **kwargs: starts.append(kwargs),
            ),
        ):
            launch()
        self.assertEqual(
            starts,
            [
                dict(
                    config_path="config.toml",
                    host="127.0.0.1",
                    port=8765,
                    advertise_host="",
                    lan_hosts=_no_lan_hosts,
                    access_token=DEFAULT_OBSERVER_ACCESS_TOKEN,
                    speak_tts=True,
                    hub_role=None,
                    web_default_access_token=DEFAULT_OBSERVER_ACCESS_TOKEN,
                )
            ],
        )

    def test_removed_connect_mode_and_client_options_are_rejected(self) -> None:
        for args in (
            ["connect", "server:8765"],
            ["--market", "aluminium"],
            ["local", "--client-name", "observer"],
            ["local", "--claim-operator"],
            ["local", "server:8765"],
        ):
            with (
                self.subTest(args=args),
                patch("sys.argv", ["control_room.py", *args]),
                patch("sys.stderr", new_callable=io.StringIO) as stderr,
            ):
                with self.assertRaises(SystemExit) as raised:
                    main()
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("error:", stderr.getvalue())

    def test_detect_lan_host_uses_udp_route_address(self) -> None:
        class FakeSocket:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb) -> None:
                pass

            def connect(self, address) -> None:
                self.address = address

            def getsockname(self):
                return ("192.168.1.42", 53621)

        fake_socket = FakeSocket()
        with (
            patch("edcr.control_room.cli.socket.socket", return_value=fake_socket),
            patch(
                "edcr.control_room.cli.socket.getaddrinfo",
                return_value=[],
            ),
            patch("edcr.control_room.cli._iter_local_ipv4", return_value=[]),
        ):
            self.assertEqual(_detect_lan_host(), "192.168.1.42")
        self.assertEqual(fake_socket.address, ("8.8.8.8", 80))

    def test_detect_lan_host_falls_back_to_hostname_address(self) -> None:
        with (
            patch("edcr.control_room.cli.socket.socket") as socket_factory,
            patch(
                "edcr.control_room.cli.socket.getaddrinfo",
                return_value=[
                    (None, None, None, None, ("127.0.0.1", 0)),
                    (None, None, None, None, ("10.0.0.12", 0)),
                ],
            ),
            patch("edcr.control_room.cli._iter_local_ipv4", return_value=[]),
        ):
            socket_factory.return_value.__enter__.return_value.connect.side_effect = (
                OSError("no route")
            )
            self.assertEqual(_detect_lan_host(), "10.0.0.12")

    def test_detect_lan_host_skips_vpn_benchmark_range(self) -> None:
        # Cloudflare WARP-style: default route hands us 198.19.0.1, but the
        # real Wi-Fi interface is 192.168.0.107. Prefer the RFC1918 address.
        class FakeSocket:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb) -> None:
                pass

            def connect(self, address) -> None:
                pass

            def getsockname(self):
                return ("198.19.0.1", 53621)

        with (
            patch("edcr.control_room.cli.socket.socket", return_value=FakeSocket()),
            patch(
                "edcr.control_room.cli.socket.getaddrinfo",
                return_value=[],
            ),
            patch(
                "edcr.control_room.cli._iter_local_ipv4",
                return_value=["127.0.0.1", "198.19.0.1", "192.168.0.107"],
            ),
        ):
            self.assertEqual(_detect_lan_host(), "192.168.0.107")

    def test_every_lan_interface_is_listed_without_vpns_or_host_name_guesses(
        self,
    ) -> None:
        # Wi-Fi and Ethernet on two subnets, plus Tailscale; the host name resolves to a stale address.
        with (
            patch("edcr.control_room.cli.socket.socket") as socket_factory,
            patch(
                "edcr.control_room.cli.socket.getaddrinfo",
                return_value=[(None, None, None, None, ("10.9.9.9", 0))],
            ),
            patch(
                "edcr.control_room.cli._iter_local_ipv4",
                return_value=[
                    "127.0.0.1",
                    "192.168.1.128",
                    "100.100.1.2",
                    "192.168.2.8",
                ],
            ),
        ):
            socket_factory.return_value.__enter__.return_value.getsockname.return_value = (
                "192.168.2.8",
                1,
            )
            self.assertEqual(_detect_lan_hosts(), ["192.168.2.8", "192.168.1.128"])
        self.assertEqual(_no_lan_hosts(), [])

    def test_detect_lan_host_prefers_rfc1918_over_public(self) -> None:
        with (
            patch("edcr.control_room.cli.socket.socket") as socket_factory,
            patch(
                "edcr.control_room.cli.socket.getaddrinfo",
                return_value=[
                    (None, None, None, None, ("203.0.113.5", 0)),
                    (None, None, None, None, ("192.168.5.10", 0)),
                ],
            ),
            patch("edcr.control_room.cli._iter_local_ipv4", return_value=[]),
        ):
            socket_factory.return_value.__enter__.return_value.connect.side_effect = (
                OSError("no route")
            )
            self.assertEqual(_detect_lan_host(), "192.168.5.10")

    def test_serve_lan_passes_detected_host(self) -> None:
        with (
            patch("sys.argv", ["control_room.py", "serve", "--lan", "--token", "1001"]),
            patch(
                "edcr.control_room.cli._detect_lan_host",
                return_value="192.168.1.42",
            ),
            patch("edcr.control_room.server.serve.serve_observer_mode") as serve,
        ):
            main()

        serve.assert_called_once_with(
            config_path="config.toml",
            host="192.168.1.42",
            port=8765,
            advertise_host="192.168.1.42",
            lan_hosts=_detect_lan_hosts,
            access_token="1001",
            speak_tts=True,
            hub_role=None,
            web_default_access_token="",
        )

    def test_lan_alias_passes_detected_host(self) -> None:
        with (
            patch("sys.argv", ["control_room.py", "lan", "--token", "1001"]),
            patch(
                "edcr.control_room.cli._detect_lan_host",
                return_value="192.168.1.42",
            ),
            patch("edcr.control_room.server.serve.serve_observer_mode") as serve,
        ):
            main()

        serve.assert_called_once_with(
            config_path="config.toml",
            host="192.168.1.42",
            port=8765,
            advertise_host="192.168.1.42",
            lan_hosts=_detect_lan_hosts,
            access_token="1001",
            speak_tts=True,
            hub_role=None,
            web_default_access_token="",
        )

    def test_hub_and_peer_serve_on_the_lan_with_that_role(self) -> None:
        for mode in ("hub", "peer"):
            with (
                self.subTest(mode=mode),
                patch("sys.argv", ["control_room.py", mode]),
                patch(
                    "edcr.control_room.cli._detect_lan_host",
                    return_value="192.168.1.42",
                ),
                patch("edcr.control_room.server.serve.serve_observer_mode") as serve,
            ):
                main()

            serve.assert_called_once_with(
                config_path="config.toml",
                host="192.168.1.42",
                port=8765,
                advertise_host="192.168.1.42",
                lan_hosts=_detect_lan_hosts,
                access_token="edcr",
                speak_tts=True,
                hub_role=mode,
                web_default_access_token="edcr",
            )

    def test_local_alias_binds_loopback(self) -> None:
        with (
            patch("sys.argv", ["control_room.py", "local", "--token", "1001"]),
            patch("edcr.control_room.server.serve.serve_observer_mode") as serve,
        ):
            main()

        serve.assert_called_once_with(
            config_path="config.toml",
            host="127.0.0.1",
            port=8765,
            advertise_host="",
            lan_hosts=_no_lan_hosts,
            access_token="1001",
            speak_tts=True,
            hub_role=None,
            web_default_access_token="",
        )

    def test_serve_on_every_interface_advertises_the_detected_lan_host(self) -> None:
        with (
            patch("sys.argv", ["control_room.py", "serve", "--host", "0.0.0.0"]),
            patch(
                "edcr.control_room.cli._detect_lan_host",
                return_value="192.168.1.42",
            ),
            patch("edcr.control_room.server.serve.serve_observer_mode") as serve,
        ):
            main()

        self.assertEqual(
            (serve.call_args.kwargs["host"], serve.call_args.kwargs["advertise_host"]),
            ("0.0.0.0", "192.168.1.42"),
        )

    def test_no_tts_keeps_the_server_silent(self) -> None:
        with (
            patch(
                "sys.argv", ["control_room.py", "local", "--token", "1001", "--no-tts"]
            ),
            patch("edcr.control_room.server.serve.serve_observer_mode") as serve,
        ):
            main()

        self.assertFalse(serve.call_args.kwargs["speak_tts"])

    def test_local_or_default_with_host_explains_how_to_bind_an_address(self) -> None:
        for mode in ([], ["local"]):
            with (
                self.subTest(mode=mode),
                patch("sys.argv", ["control_room.py", *mode, "--host", "0.0.0.0"]),
                patch("sys.stderr", new_callable=io.StringIO) as stderr,
                self.assertRaises(SystemExit) as raised,
            ):
                main()
            self.assertEqual(raised.exception.code, 2)
            self.assertIn("serve --host <address>", stderr.getvalue())
            self.assertIn("lan for automatic LAN detection", stderr.getvalue())

    def test_serve_uses_default_token_when_token_is_omitted(self) -> None:
        with (
            patch("sys.argv", ["control_room.py", "serve"]),
            patch("edcr.control_room.server.serve.serve_observer_mode") as serve,
        ):
            main()

        serve.assert_called_once_with(
            config_path="config.toml",
            host="127.0.0.1",
            port=8765,
            advertise_host="",
            lan_hosts=_no_lan_hosts,
            access_token=DEFAULT_OBSERVER_ACCESS_TOKEN,
            speak_tts=True,
            hub_role=None,
            web_default_access_token=DEFAULT_OBSERVER_ACCESS_TOKEN,
        )

    def test_serve_lan_rejects_explicit_host(self) -> None:
        argv = [
            "control_room.py",
            "serve",
            "--lan",
            "--host",
            "0.0.0.0",
            "--token",
            "1001",
        ]
        with (
            patch("sys.argv", argv),
            patch("sys.stderr", io.StringIO()),
            self.assertRaises(SystemExit) as raised,
        ):
            main()

        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
