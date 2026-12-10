from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from edcr.control_room.server.context import ServerContext

if TYPE_CHECKING:
    pass


from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, Response
from starlette.routing import BaseRoute, Route

from edcr.control_room.server.auth import ObserverServerAuth

MESSAGE_SCHEMA_URL_PATH = "/schema/control_room_message.json"
BROWSER_PROBE_URL_PATH = "/browser-probe"
HAUL_WEB_ENTRY_URL_PATH = "/"
HAUL_WEB_URL_PATH = "/haul"
MULTI_HAUL_WEB_URL_PATH = "/multi-haul"
CONTROLS_WEB_URL_PATH = "/controls"
MARKETS_WEB_URL_PATH = "/markets"
CHEAPEST_WEB_URL_PATH = "/cheapest"
SERVICES_WEB_URL_PATH = "/services"
ROUTES_WEB_URL_PATH = "/routes"
TRAVEL_WEB_URL_PATH = "/travel"
FC_MANAGEMENT_WEB_URL_PATH = "/fleet-carrier"
MISSIONS_WEB_URL_PATH = "/missions"
WAYFINDER_WEB_URL_PATH = "/wayfinder"
STANDINGS_WEB_URL_PATH = "/standings"
CONFIG_WEB_URL_PATH = "/config"
HAUL_WEB_ASSET_URL_PATH = "/assets/{asset_name:path}"
_MESSAGE_SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "schemas"
    / "control_room_message.schema.json"
)
_BROWSER_PROBE_PATH = (
    Path(__file__).resolve().parents[3]
    / "tools"
    / "scratch"
    / "control_room_remote_browser.html"
)
_HAUL_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "haul-v1.html"
_MULTI_HAUL_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "multi-haul.html"
_CONTROLS_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "controls.html"
_SERVICES_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "services.html"
_CHEAPEST_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "cheapest.html"
_MARKETS_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "markets.html"
_ROUTES_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "routes.html"
_TRAVEL_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "travel.html"
_FC_MANAGEMENT_WEB_PATH = (
    Path(__file__).resolve().parents[3] / "web" / "fc-management.html"
)
_MISSIONS_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "missions.html"
_STANDINGS_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "standings.html"
_WAYFINDER_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "wayfinder.html"
_CONFIG_WEB_PATH = Path(__file__).resolve().parents[3] / "web" / "config.html"
_HAUL_WEB_ASSET_DIR = Path(__file__).resolve().parents[3] / "web"
CONTROL_ROOM_MESSAGE_SCHEMA = json.loads(
    _MESSAGE_SCHEMA_PATH.read_text(encoding="utf-8")
)
CONTROL_ROOM_BROWSER_PROBE_HTML = _BROWSER_PROBE_PATH.read_text(encoding="utf-8")
_HAUL_WEB_CONFIG_SENTINEL = "window.EDCR_WEB_CONFIG = {};"


def _render_haul_web_html(
    *, web_config: dict[str, Any] | None = None, web_default_access_token: str = ""
) -> str:
    return _render_web_html(
        _HAUL_WEB_PATH,
        web_config=web_config,
        web_default_access_token=web_default_access_token,
    )


def _render_multi_haul_web_html(
    *,
    web_config: dict[str, Any] | None = None,
    web_default_access_token: str = "",
) -> str:
    return _render_web_html(
        _MULTI_HAUL_WEB_PATH,
        web_config=web_config,
        web_default_access_token=web_default_access_token,
    )


def _render_controls_web_html(
    *,
    web_config: dict[str, Any] | None = None,
    web_default_access_token: str = "",
) -> str:
    return _render_web_html(
        _CONTROLS_WEB_PATH,
        web_config=web_config,
        web_default_access_token=web_default_access_token,
    )


def _render_web_html(
    path: Path,
    *,
    web_config: dict[str, Any] | None = None,
    web_default_access_token: str = "",
) -> str:
    resolved_config = dict(web_config or {})
    if web_default_access_token and "defaultAccessToken" not in resolved_config:
        resolved_config["defaultAccessToken"] = web_default_access_token
    html = path.read_text(encoding="utf-8").replace(
        _HAUL_WEB_CONFIG_SENTINEL,
        f"window.EDCR_WEB_CONFIG = {json.dumps(resolved_config, sort_keys=True)};",
    )
    return html


def _haul_web_config(
    data: object,
    *,
    auth: ObserverServerAuth,
    request: Request,
    web_default_access_token: str,
) -> dict[str, Any]:
    auth_description = auth.describe()
    server_status = getattr(data, "server_status", None)
    session = getattr(data, "session", None)
    return {
        "authQueryParameterName": auth_description.query_parameter_name
        or "access_token",
        "clientName": "web-haul",
        "defaultAccessToken": web_default_access_token,
        "hostLabel": request.url.netloc,
        "serverName": getattr(server_status, "server_name", "ED Control Room"),
        "serverVersion": getattr(server_status, "server_version", ""),
        "serverCommit": getattr(server_status, "server_commit", ""),
        "runtimePlatform": getattr(server_status, "runtime_platform", ""),
        "journalStatus": getattr(server_status, "journal_source_status", ""),
        "bindingsStatus": getattr(server_status, "bindings_source_status", ""),
        "inputTargetSummary": getattr(
            server_status, "input_target_summary", "foreground window"
        ),
        "sessionRole": getattr(session, "client_role", "observer"),
        "webDefaults": dict(getattr(server_status, "web_form_defaults", {}) or {}),
    }


def register(ctx: ServerContext) -> list[BaseRoute]:
    async def message_schema(request):
        return JSONResponse(CONTROL_ROOM_MESSAGE_SCHEMA)

    async def browser_probe(request):
        return HTMLResponse(CONTROL_ROOM_BROWSER_PROBE_HTML)

    async def haul_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_haul_web_html(
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                )
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def multi_haul_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_multi_haul_web_html(
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                )
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def controls_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_controls_web_html(
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                )
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def markets_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_web_html(
                _MARKETS_WEB_PATH,
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def cheapest_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_web_html(
                _CHEAPEST_WEB_PATH,
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def services_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_web_html(
                _SERVICES_WEB_PATH,
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def routes_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_web_html(
                _ROUTES_WEB_PATH,
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def config_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_web_html(
                _CONFIG_WEB_PATH,
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def travel_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_web_html(
                _TRAVEL_WEB_PATH,
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def fc_management_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_web_html(
                _FC_MANAGEMENT_WEB_PATH,
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def missions_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_web_html(
                _MISSIONS_WEB_PATH,
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def standings_web(request):
        return HTMLResponse(
            _render_web_html(
                _STANDINGS_WEB_PATH,
                web_config=_haul_web_config(
                    ctx.data_provider(),
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def wayfinder_web(request):
        data = ctx.data_provider()
        return HTMLResponse(
            _render_web_html(
                _WAYFINDER_WEB_PATH,
                web_config=_haul_web_config(
                    data,
                    auth=ctx.auth,
                    request=request,
                    web_default_access_token=ctx.web_default_access_token,
                ),
            ),
            headers={"Cache-Control": "no-store"},
        )

    async def haul_web_asset(request):
        asset_name = request.path_params["asset_name"]
        media_type = {
            ".js": "text/javascript; charset=utf-8",
            ".mjs": "text/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".png": "image/png",
            ".svg": "image/svg+xml",
        }.get(Path(asset_name).suffix)
        if (
            media_type is None
            or asset_name.startswith("/")
            or "\\" in asset_name
            or ":" in asset_name
            or ".." in asset_name.split("/")
        ):
            return JSONResponse({"detail": "not found"}, status_code=404)
        try:
            root = _HAUL_WEB_ASSET_DIR.resolve()
            asset_path = (root / asset_name).resolve()
            if not asset_path.is_relative_to(root) or not asset_path.is_file():
                return JSONResponse({"detail": "not found"}, status_code=404)
            content = asset_path.read_bytes()
        except (OSError, ValueError, RuntimeError):
            return JSONResponse({"detail": "not found"}, status_code=404)
        return Response(
            content,
            media_type=media_type,
            headers={"Cache-Control": "no-store"},
        )

    async def favicon(request):
        # Browsers ask for /favicon.ico before (or without) reading the page's icon link.
        return Response(
            (_HAUL_WEB_ASSET_DIR / "favicon.png").read_bytes(), media_type="image/png"
        )

    return [
        Route(MESSAGE_SCHEMA_URL_PATH, message_schema),
        Route(BROWSER_PROBE_URL_PATH, browser_probe),
        Route(HAUL_WEB_ENTRY_URL_PATH, haul_web),
        Route(HAUL_WEB_URL_PATH, haul_web),
        Route(MULTI_HAUL_WEB_URL_PATH, multi_haul_web),
        Route(CONTROLS_WEB_URL_PATH, controls_web),
        Route(MARKETS_WEB_URL_PATH, markets_web),
        Route(CHEAPEST_WEB_URL_PATH, cheapest_web),
        Route(SERVICES_WEB_URL_PATH, services_web),
        Route(ROUTES_WEB_URL_PATH, routes_web),
        Route(TRAVEL_WEB_URL_PATH, travel_web),
        Route(FC_MANAGEMENT_WEB_URL_PATH, fc_management_web),
        Route(MISSIONS_WEB_URL_PATH, missions_web),
        Route(STANDINGS_WEB_URL_PATH, standings_web),
        Route(WAYFINDER_WEB_URL_PATH, wayfinder_web),
        Route(CONFIG_WEB_URL_PATH, config_web),
        Route(HAUL_WEB_ASSET_URL_PATH, haul_web_asset),
        Route("/favicon.ico", favicon),
    ]
