"""Test-only server defaults; runtime callers supply their configured node ID."""

from edcr.control_room.server.app import build_observer_server_app as build_app


def build_observer_server_app(**options):
    options.setdefault("local_journal_node_id", "local")
    return build_app(**options)
