from __future__ import annotations

import logging
import shutil
import socket
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.request import urlopen

if TYPE_CHECKING:
    from edcr.market_snapshot import FileImport

import uvicorn

from edcr.ardent import ArdentLookup, httpx_fetch_json
from edcr.config import with_hub_role
from edcr.control_room import error_text
from edcr.control_room.app import _ALL_ROUTINE_ACTIONS, DefaultVersionSource
from edcr.control_room.protocol.data_messages import hydrate_message
from edcr.control_room.server.app import build_observer_server_app
from edcr.control_room.server.auth import SharedAccessTokenAuth
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from edcr.control_room.server.host import HeadlessControlRoomHost
from edcr.control_room.server.log_files import (
    LOG_FORMAT,
    log_server_to_file,
    log_uvicorn_to_files,
)
from edcr.control_room.server.peer_recommendations import PeerRecommendations
from edcr.control_room.server.recommendations import (
    PeerRecommendationInputs,
    query_recommendations,
    recommendation_inputs,
)
from edcr.control_room.server.session_ws import _server_hydrate_data
from edcr.control_room.server.sink import (
    DataHydrateFanoutSink,
    FanoutControlRoomEventSink,
    ServerActivityLogSink,
)
from edcr.control_room_state import write_text_atomically
from edcr.eddn.game_markets import import_game_markets_every
from edcr.eddn.listener import open_zmq_socket
from edcr.eddn.service import EddnService, EddnServiceHolder, start_eddn_service
from edcr.haul_history import load_runs
from edcr.haul_search_config import load_haul_search_config
from edcr.hub.discovery import (
    BROWSE_S,
    KNOWN_HUB_FILE_NAME,
    DiscoveredHub,
    KnownHub,
    advert_properties,
    bind_hosts,
    lan_browse,
    zeroconf_advertise,
)
from edcr.hub.discovery import (
    lan_hosts as lan_hosts_with,
)
from edcr.hub.history import CentralHistory, HubRuns
from edcr.hub.nodes import HubSide, NodeRegistry, store_link_item
from edcr.hub.outbox import Outbox
from edcr.hub.peer import (
    NODE_ID_FILE_NAME,
    NodeHello,
    PeerLink,
    load_node_id,
    new_node_id,
    websocket_dialer,
)
from edcr.hub.relay import HubRelay, PeerRelay, node_state
from edcr.hub.voice import HubVoice, callout_text, node_muter
from edcr.journal_store import JournalStore
from edcr.journal_sync import sync_journal_every
from edcr.market_db import open_market_store, station_facts_writer
from edcr.market_snapshot_refresh import start_snapshot_refresh
from edcr.platform.lan import local_ipv4_interfaces
from edcr.recent_markets import (
    load_recent_markets,
    market_items,
    record_market,
    watch_file,
)
from edcr.route_recommend_night import NightMode
from edcr.route_recommend_node import RecommendationAnnouncer, RecommendationReceiver
from edcr.route_recommend_service import RecommendationLoop
from edcr.runtime import build_runtime_context, load_config_with_fallback
from edcr.trip_time_fit import TripTimeModels, connect_read_only
from edcr.tts import NullSpeechBackend, PiperSpeechBackend, build_speech_backend
from edcr.version import REPOSITORY_NAME, get_current_version


def serve_observer_mode(
    *,
    config_path: str,
    host: str,
    port: int,
    advertise_host: str,
    lan_hosts: Callable[[], list[str]],
    access_token: str,
    speak_tts: bool,
    hub_role: str | None,
    web_default_access_token: str = "",
) -> None:
    """`hub_role`: `hub` or `peer` from the command line, overriding `[hub] role`; None keeps the config's.
    `lan_hosts` lists the machine's other LAN interfaces, bound and advertised beside `host` when
    `[control_room] lan_all_interfaces` is on. They are read once: a new interface needs a restart."""
    loaded = load_config_with_fallback(config_path)
    other_lan_hosts = (
        lan_hosts() if loaded.config.control_room.lan_all_interfaces else []
    )
    listen_hosts = lan_hosts_with(host, other_lan_hosts)
    advertise_hosts = (
        lan_hosts_with(advertise_host, other_lan_hosts) if advertise_host else []
    )
    if hub_role is not None:
        loaded = replace(
            loaded, config=with_hub_role(loaded.config, hub_role, access_token)
        )
    ctx = build_runtime_context(
        loaded.config,
        config_path=loaded.config_path,
        used_example_config_fallback=loaded.used_example_config_fallback,
        actions=_ALL_ROUTINE_ACTIONS,
    )
    journal_dir = ctx.journal.effective_path

    if journal_dir is None:
        print(
            "ERROR: "
            + error_text.render(
                loaded.config,
                "journal_dir_not_found",
                source_status=ctx.journal.cli_source_status(),
            ),
            file=sys.stderr,
        )
        sys.exit(1)

    broker = InMemoryObserverSessionBroker()
    # The server speaks on its own host so a headless Deck needs no TUI; `--no-tts` avoids
    # a double callout when a `connect` TUI runs on the same machine.
    speech_backend = (
        build_speech_backend(ctx.config.runtime.platform, ctx.config.tts.piper)
        if speak_tts
        else NullSpeechBackend()
    )
    hub_config = loaded.config.hub
    hub_logger = logging.getLogger("edcr.hub")
    # Hub and standalone own the market and station database, with or without the EDDN listener.
    store = open_market_store(loaded.config)
    node: NodeHello | None = None
    if hub_config.role != "standalone":
        node = NodeHello(
            node_id=load_node_id(
                Path(loaded.config_path).parent / NODE_ID_FILE_NAME, new_node_id
            ),
            name=hub_config.name or socket.gethostname(),
            version=get_current_version(),
        )
    peer_link: PeerLink | None = None

    def mute_own_callouts(muted: bool) -> None:
        # The hub voices this node: its speaker, pages and TUIs stay quiet but callouts still go up the link.
        runtime_host.mute_callouts(muted)
        broker.mute_callouts(muted)

    if node is not None and hub_config.enabled:
        # Hub pages looking at this peer. The app is built further down; these run only once the link is up.
        peer_relay = PeerRelay(
            open_session=lambda channel_id: app.state.open_node_session(channel_id),
            add_listener=broker.add_listener,
            answer_command=lambda channel_id, message: app.state.answer_node_command(
                channel_id, message
            ),
            answer_read=lambda path, params: app.state.answer_node_read(path, params),
            answer_action=lambda path, body: app.state.answer_node_action(path, body),
            state=lambda: node_state(data_provider()),
            set_muted=mute_own_callouts,
            receive_recommendation=lambda result: recommendation_receiver.receive(
                result
            ),
            run_in_background=lambda work: threading.Thread(
                target=work, name="hub-relay", daemon=True
            ).start(),
            log=hub_logger.info,
        )
        dial = websocket_dialer(hub_config.token, timeout_s=hub_config.timeout_s)
        if hub_config.url:
            # A hub the user named is trusted as named.
            hub_url = lambda: hub_config.url
            connect = lambda: dial(hub_config.url)
            accept_hub = lambda hub_id, name, url: ""
        else:
            # Found over mDNS; the first hub that welcomes this peer is remembered and the only one dialled.
            known_hub = KnownHub(
                Path(loaded.config_path).parent / KNOWN_HUB_FILE_NAME,
                hub_logger.warning,
            )
            discovered = DiscoveredHub(
                browse=lan_browse(sys.platform, BROWSE_S),
                known=known_hub,
                dial=dial,
                local_interfaces=lambda: local_ipv4_interfaces(sys.platform),
                log=hub_logger.warning,
            )
            hub_url = lambda: discovered.url
            connect = discovered
            accept_hub = known_hub.accept
        peer_link = PeerLink(
            hello=node,
            hub_url=hub_url,
            outbox=Outbox.open(hub_config.outbox_file, now=time.time()),
            relay=peer_relay,
            connect=connect,
            accept_hub=accept_hub,
            now=time.time,
            log=hub_logger.info,
            heartbeat_s=hub_config.heartbeat_s,
            request_timeout_s=hub_config.timeout_s,
            search_timeout_s=hub_config.search_timeout_s,
        )
    # A peer sends its journal's station facts up the link; a hub or standalone keeps them.
    record_station_facts = (
        peer_link.enqueue_station_facts
        if peer_link is not None
        else station_facts_writer(store, logging.getLogger("edcr.market_db").warning)
    )
    runtime_host = HeadlessControlRoomHost(
        ctx,
        speech_backend=speech_backend,
        version_source=DefaultVersionSource(),
        record_station_facts=record_station_facts,
        write_state_file=write_text_atomically,
    )

    def data_provider():
        return _server_hydrate_data(
            runtime_host.dependencies.data_source.current(),
            broker=broker,
        )

    night_mode = NightMode(
        settings_file=loaded.config.eddn.recommend_night_file,
        local_hour=lambda: time.localtime().tm_hour,
        write_text=write_text_atomically,
        log=logging.getLogger("edcr.route_recommend").warning,
    )
    recommendation_receiver = RecommendationReceiver(
        store=broker.server_state.set_route_recommendations,
        current=broker.server_state.route_recommendations,
        publish=lambda: broker.publish_data_message(hydrate_message(data_provider())),
        announcer=RecommendationAnnouncer(
            settings=loaded.config.eddn.recommend,
            time_fn=time.time,
            announce=runtime_host._announce_tts,
            quiet=night_mode.quiet,
        ),
    )

    runtime_host._protocol_event_sink = FanoutControlRoomEventSink(
        [
            broker,
            DataHydrateFanoutSink(
                data_provider=data_provider,
                broker=broker,
            ),
            ServerActivityLogSink(),
        ]
    )
    runtime_host.start()
    logging.basicConfig(
        level=logging.INFO,
        format=LOG_FORMAT,
        stream=sys.stderr,
    )
    server_log_handler = log_server_to_file(loaded.config.control_room.log_file)
    if server_log_handler is not None:
        hub_logger.info("Logging to %s too", loaded.config.control_room.log_file)
    eddn_config = loaded.config.eddn
    db_logger = logging.getLogger("edcr.market_db")
    if store is not None:
        db_logger.info(
            "Market DB (role %s): %s", hub_config.role, eddn_config.database_file
        )
    else:
        db_logger.info(
            "Market DB: none on a peer; the hub owns market and station data"
        )

    def create_eddn() -> EddnService:
        if store is None:
            raise RuntimeError("EDDN listens on the hub; enable it on the hub")
        eddn_logger = logging.getLogger("edcr.eddn")
        service = start_eddn_service(
            eddn_config,
            store=store,
            open_socket=lambda: open_zmq_socket(eddn_config.relay),
            time_fn=time.time,
            log=eddn_logger.info,
        )
        eddn_logger.info(
            "EDDN listener started: %s -> %s",
            eddn_config.relay,
            eddn_config.database_file,
        )
        return service

    eddn = EddnServiceHolder(create_eddn)
    if store is not None and eddn_config.enabled:
        eddn.start()
    elif eddn_config.enabled:
        logging.getLogger("edcr.eddn").info(
            "EDDN listener off: a peer never listens; the hub does"
        )
    recent_markets_file = loaded.config.control_room.recent_markets_file
    haul_runs_file = loaded.config.control_room.haul_runs_file
    stop_background = threading.Event()
    database_io_guard = threading.Lock()
    snapshot = None
    if store is not None and eddn_config.snapshot_url:
        snapshot = start_snapshot_refresh(
            store,
            manifest_url=eddn_config.snapshot_url,
            refresh_s=eddn_config.snapshot_refresh_hours * 3600,
            listener_on=eddn.running,
            max_age_s=eddn_config.max_age_days * 86400,
            urlopen=urlopen,
            now=time.time,
            log=logging.getLogger("edcr.eddn").info,
            stop=stop_background,
        )

    def export_market_db(include_services: bool) -> Path:
        from edcr.market_snapshot import write_export_file

        with database_io_guard:
            if stop_background.is_set():
                raise RuntimeError("Market store is shutting down")
            directory = Path(tempfile.mkdtemp(prefix="edcr-export-"))
            try:
                return write_export_file(
                    eddn_config.database_file,
                    directory,
                    now=lambda: datetime.now(UTC),
                    include_services=include_services,
                )
            except BaseException:
                shutil.rmtree(directory)
                raise

    def import_market_db(path: Path) -> FileImport:
        from edcr.market_snapshot import import_file

        with database_io_guard:
            if stop_background.is_set():
                raise RuntimeError("Market store is shutting down")
            return import_file(
                path,
                snapshot if snapshot is not None else store,
                backup=lambda: store.backup_to(
                    Path(str(eddn_config.database_file) + ".pre-import.bak")
                ),
                now=time.time,
                max_age_s=eddn_config.max_age_days * 86400,
            )

    def market_status() -> dict[str, Any]:
        status = eddn.status()
        if store is not None:
            status["store"] = asdict(store.counts())
            status["snapshot"] = (
                snapshot.status() if snapshot is not None else {"mode": "off"}
            )
        return status

    # Recent markets are recorded by the Control Room whenever Market.json changes; a peer queues
    # them for the hub, a hub or standalone writes them into its own database.
    if peer_link is not None:
        hub_logger.info(
            "Hub link: %s as %s (node %s)",
            hub_config.url or "found on the LAN over mDNS",
            node.name,
            node.node_id,
        )
        watch_file(
            recent_markets_file,
            5.0,
            lambda path: peer_link.enqueue_markets(load_recent_markets(path)),
            stop=stop_background,
            log=hub_logger.warning,
            name="hub-markets",
        )
        # Every finished haul run goes up too; the first link backfills the whole file once.
        watch_file(
            haul_runs_file,
            5.0,
            lambda path: peer_link.enqueue_runs(load_runs(path)[0]),
            stop=stop_background,
            log=hub_logger.warning,
            name="hub-runs",
        )
    # Hub and standalone keep every node's journal events under its node id; a peer sends its own up.
    journal_logger = logging.getLogger("edcr.journal")
    journal_store: JournalStore | None = None
    if hub_config.owns_data:
        journal_store = JournalStore.open(hub_config.journal_events_file)
        own_node_id = (
            node.node_id
            if node is not None
            else load_node_id(
                Path(loaded.config_path).parent / NODE_ID_FILE_NAME, new_node_id
            )
        )
        journal_logger.info(
            "Journal events: %s -> %s (node %s)",
            journal_dir,
            hub_config.journal_events_file,
            own_node_id,
        )
        deliver_journal = lambda batch: journal_store.add(
            own_node_id, batch.file, batch.lines
        )
    elif peer_link is not None:
        journal_logger.info("Journal events: %s -> the hub's outbox", journal_dir)
        deliver_journal = peer_link.enqueue_journal
    else:
        deliver_journal = None
    if deliver_journal is not None:
        sync_journal_every(
            journal_dir,
            hub_config.journal_sync_file,
            deliver_journal,
            5.0,
            stop=stop_background,
            log=journal_logger.info,
        )
    hub_side: HubSide | None = None
    if store is not None and node is not None and journal_store is not None:
        hub_logger.info(
            "Hub %s (node %s): peers link at /api/peer-link", node.name, node.node_id
        )
        hub_runs = HubRuns.open(hub_config.runs_file, hub_logger.warning)
        hub_logger.info(
            "Hub haul history: own runs %s, peer runs %s",
            haul_runs_file,
            hub_config.runs_file,
        )
        hub_relay = HubRelay(
            log=hub_logger.info,
            read_timeout_s=hub_config.timeout_s,
            slow_read_timeout_s=hub_config.search_timeout_s,
        )
        local_node = node
        # Piper clips for listening pages, made one at a time in callout order.
        voice_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="hub-voice")
        hub_voice = HubVoice(
            local_node_id=node.node_id,
            settings_file=hub_config.voice_file,
            # The hub's own speaker queue, so a voiced node never talks over the hub's own callouts.
            speak=runtime_host.say,
            # Piper only: the platform voices cannot write a file, so pages then speak the text themselves.
            synthesize=speech_backend.synthesize_wav
            if isinstance(speech_backend, PiperSpeechBackend)
            else None,
            names=lambda node_id: (
                local_node.name
                if node_id == local_node.node_id
                else hub_relay.name(node_id)
            ),
            set_muted=node_muter(node.node_id, mute_own_callouts, hub_relay.send),
            run_in_background=voice_worker.submit,
            log=hub_logger.info,
        )
        voice_settings = hub_voice.settings()
        hub_logger.info(
            "Hub voice: %s, hub speakers %s, mute %s (%s)",
            voice_settings["node_name"],
            "on" if voice_settings["speakers"] else "off",
            "on" if voice_settings["mute"] else "off",
            hub_config.voice_file,
        )
        # The hub's own game reaches the voice through its broker; a peer's through its link.
        broker.add_listener(
            lambda message: hub_voice.callout(
                local_node.node_id, callout_text(message) or ""
            )
        )
        hub_side = HubSide(
            registry=NodeRegistry(node, time.time),
            store_item=store_link_item(
                store,
                hub_runs,
                journal_store,
                lambda snapshot: record_market(
                    recent_markets_file,
                    snapshot,
                    hub_logger.warning,
                    limit=loaded.config.control_room.recent_markets_limit,
                ),
                hub_logger.info,
            ),
            token=hub_config.token,
            history=CentralHistory(
                local=node, local_file=haul_runs_file, runs=hub_runs
            ),
            relay=hub_relay,
            voice=hub_voice,
        )
    stop_advert = None
    if hub_side is not None:
        if advertise_hosts:
            try:
                stop_advert = zeroconf_advertise(
                    addresses=advertise_hosts,
                    port=port,
                    properties=advert_properties(
                        hub_id=node.node_id, name=node.name, version=node.version
                    ),
                )
                hub_logger.info(
                    "Hub advertised over mDNS as %s at %s (port %s)",
                    node.name,
                    ", ".join(advertise_hosts),
                    port,
                )
            except Exception as exc:  # No multicast: peers can still use `[hub] url`.
                hub_logger.warning(
                    "Hub not advertised over mDNS (%s); peers need `[hub] url`", exc
                )
        else:
            hub_logger.info(
                "Hub not advertised over mDNS: bound to %s; serve with `lan` so peers find it",
                host,
            )
    if store is not None:
        import_game_markets_every(
            store, recent_markets_file, 5.0, db_logger.info, stop=stop_background
        )
    ardent_lookup: ArdentLookup | None = None
    if store is not None:
        ardent_lookup = ArdentLookup(
            httpx_fetch_json(
                f"{REPOSITORY_NAME}/{get_current_version()} (Best deal lookups)"
            ),
            now=time.time,
            # Rows land in the store, so /routes gains them too.
            save=store.save,
            log=logging.getLogger("edcr.ardent").info,
        )
    broker.server_state.set_selected_trade_route(
        runtime_host._saved_state.selected_trade_route
    )
    broker.server_state.set_running_trade_route(
        runtime_host._saved_state.running_trade_route
    )
    time_models = TripTimeModels(
        configured=eddn_config.time_model,
        source=eddn_config.time_model_source,
        fit_days=eddn_config.time_model_fit_days,
        fit_ship=eddn_config.time_model_fit_ship,
        # A peer's hub fits for it.
        connect=connect_read_only(hub_config.journal_events_file)
        if journal_store is not None
        else None,
        clock=time.time,
    )
    peer_recommendations = (
        PeerRecommendations(
            settings=eddn_config.recommend,
            time_fn=time.time,
            send=hub_side.relay.send,
            render=runtime_host._tts.render_announcement,
            callout=hub_side.voice.callout,
            name=hub_side.relay.name,
            quiet=night_mode.quiet,
        )
        if hub_side is not None
        else None
    )
    app = build_observer_server_app(
        data_provider=data_provider,
        command_handler=runtime_host,
        broker=broker,
        auth=SharedAccessTokenAuth(access_token),
        web_default_access_token=web_default_access_token,
        journal_dir=journal_dir,
        haul_runs_file=haul_runs_file,
        recent_markets_file=recent_markets_file,
        eddn_status=market_status,
        start_eddn=eddn.start,
        export_market_db=export_market_db if store is not None else None,
        import_market_db=import_market_db if store is not None else None,
        market_database_file=eddn_config.database_file if store is not None else None,
        journal_events_file=hub_config.journal_events_file
        if journal_store is not None
        else None,
        # Never save into the example config a server without config.toml runs on.
        config_file=None
        if loaded.used_example_config_fallback
        else Path(loaded.config_path),
        time_models=time_models,
        ardent_lookup=ardent_lookup,
        peer_link=peer_link,
        hub_side=hub_side,
        peer_recommendations=peer_recommendations,
        night_mode=night_mode,
        route_compare_navroute_wait_seconds=loaded.config.control_room.route_compare_navroute_wait_seconds,
        route_compare_compare_retry_attempts=loaded.config.control_room.route_compare_compare_retry_attempts,
    )
    recommendation_thread = None
    if store is not None and eddn_config.recommend.enabled:
        recommend_logger = logging.getLogger("edcr.route_recommend")
        own_id = node.node_id if node is not None else "local"

        peer_inputs = (
            PeerRecommendationInputs(
                nodes=hub_side.registry.nodes,
                time_model=lambda ship_id: time_models.active(ship_id).model,
                log=recommend_logger.info,
            )
            if hub_side is not None
            else None
        )

        def recommend_nodes():
            data = data_provider()
            ship_id = getattr(getattr(data, "ship", None), "ship_id", None)
            own = recommendation_inputs(
                own_id,
                data,
                selected_route=broker.server_state.selected_trade_route(),
                search_defaults=load_haul_search_config(),
                time_model=time_models.active(ship_id).model,
                connection="local",
            )
            peers = (
                peer_inputs.collect(load_haul_search_config())
                if peer_inputs is not None
                else []
            )
            if peer_recommendations is not None:
                for peer in peers:
                    peer_recommendations.selection(peer.node_id, peer.selected_route)
            return ([own] if own is not None else []) + peers

        def deliver_recommendation(node_id, recommendations):
            if stop_background.is_set():
                return False
            if node_id == own_id:
                recommendation_receiver.receive(recommendations)
                return True
            return peer_recommendations.deliver(node_id, recommendations)

        recommend_loop = RecommendationLoop(
            settings=eddn_config.recommend,
            time_fn=time.time,
            store_counts=store.counts,
            node_inputs=recommend_nodes,
            run_query=lambda inputs, now: query_recommendations(
                inputs,
                settings=eddn_config.recommend,
                database_file=eddn_config.database_file,
                now=now,
                display_names={
                    item.commodity: item.name
                    for snapshot in load_recent_markets(recent_markets_file)
                    for item in market_items(snapshot)
                },
            ),
            deliver=deliver_recommendation,
            log=recommend_logger.warning,
        )

        def check_recommendations():
            while not stop_background.is_set():
                try:
                    recommend_loop.check()
                except Exception as exc:
                    recommend_logger.warning(
                        "Route recommendation check failed: %s", exc
                    )
                if stop_background.wait(eddn_config.recommend.check_every_s):
                    break

        recommendation_thread = threading.Thread(
            target=check_recommendations, name="route-recommend", daemon=True
        )
        recommendation_thread.start()

    if peer_link is not None:
        # Started once the app exists: hub page channels and reads answer through it.
        threading.Thread(
            target=lambda: peer_link.run(stop_background.wait),
            name="hub-link",
            daemon=True,
        ).start()
    try:
        hosts = bind_hosts(listen_hosts, loaded.config.control_room.lan_also_localhost)
        hub_logger.info("Listening on %s (port %s)", ", ".join(hosts), port)
        server_config = uvicorn.Config(app, log_level="info")
        socket_configs = [uvicorn.Config(app, host=h, port=port) for h in hosts]
        log_uvicorn_to_files(
            server_log_handler, loaded.config.control_room.access_log_file
        )
        sockets = [config.bind_socket() for config in socket_configs]
        uvicorn.Server(server_config).run(sockets=sockets)
    finally:
        stop_background.set()
        if recommendation_thread is not None:
            recommendation_thread.join(timeout=5.0)
        if snapshot is not None:
            snapshot.stop()
        if stop_advert is not None:
            stop_advert()
        eddn.close()
        runtime_host.close()
        if store is not None:
            with database_io_guard:
                store.close()
