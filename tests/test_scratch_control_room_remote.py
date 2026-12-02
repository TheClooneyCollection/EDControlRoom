from __future__ import annotations

import unittest

from edcr.control_room.protocol import (
    ACCESS_TOKEN_QUERY_PARAMETER,
    AUTHENTICATION_SCHEME_BEARER_TOKEN,
    REQUIRED_AUTHENTICATION_TRANSPORTS,
    build_remote_observer_capabilities_payload,
)
from edcr.control_room.protocol.target import (
    ObserverServerTarget,
    parse_observer_server_target,
)
from tools.scratch.scratch_control_room_remote import _session_url_from_capabilities


def _target() -> ObserverServerTarget:
    return ObserverServerTarget(
        host="bridge.local",
        port=8765,
        http_base_url="http://bridge.local:8765",
        websocket_url="ws://bridge.local:8765/session",
    )


def _capabilities() -> dict[str, object]:
    return build_remote_observer_capabilities_payload(
        capability_names=["remote_observer"],
        server_version="1.2.3",
        authentication_required=True,
        authentication_scheme=AUTHENTICATION_SCHEME_BEARER_TOKEN,
        authentication_supported_transports=REQUIRED_AUTHENTICATION_TRANSPORTS,
        authentication_query_parameter_name=ACCESS_TOKEN_QUERY_PARAMETER,
        message_schema_url="/schema/control_room_message.json",
        browser_probe_url="/browser-probe",
    )


class ScratchControlRoomRemoteTests(unittest.TestCase):
    def test_parse_target_defaults_to_http_and_default_port(self) -> None:
        target = parse_observer_server_target("192.168.1.44")

        self.assertEqual(target.host, "192.168.1.44")
        self.assertEqual(target.port, 8765)
        self.assertEqual(target.http_base_url, "http://192.168.1.44:8765")
        self.assertEqual(target.websocket_url, "ws://192.168.1.44:8765/session")

    def test_parse_target_keeps_explicit_https_port(self) -> None:
        target = parse_observer_server_target("https://bridge.local:9443")

        self.assertEqual(target.host, "bridge.local")
        self.assertEqual(target.port, 9443)
        self.assertEqual(target.http_base_url, "https://bridge.local:9443")
        self.assertEqual(target.websocket_url, "wss://bridge.local:9443/session")

    def test_session_url_uses_current_capability_contract(self) -> None:
        url = _session_url_from_capabilities(
            _target(),
            token="secret token",
            client_name="browser probe",
            capabilities=_capabilities(),
        )

        self.assertEqual(
            url,
            "ws://bridge.local:8765/session?client_name=browser%20probe",
        )

    def test_session_url_rejects_missing_query_parameter_transport(self) -> None:
        capabilities = _capabilities()
        capabilities["authentication_supported_transports"] = ["authorization_header"]

        with self.assertRaises(SystemExit) as ctx:
            _session_url_from_capabilities(
                _target(),
                token="secret-token",
                client_name="scratch-probe",
                capabilities=capabilities,
            )

        self.assertIn(
            "does not support required authentication transports: query_parameter",
            str(ctx.exception),
        )


if __name__ == "__main__":
    unittest.main()
