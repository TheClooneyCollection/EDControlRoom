let routes = [];
    let selectedRouteIndex = 0;
    let selectedRouteOutsideResults = null;
    let searchBusy = false;
    let searchSummary = "";
    let routeRecommendations = null;
    let recommendationPending = false;
    let recommendationMessage = "";
    let hasSearchedRoutes = false;
    // Why the last search failed, shown in the results table instead of an empty list.
    let searchError = "";
    let routePage = 1;
    let travelTargetDirty = false;
    const ROUTES_PER_PAGE = 12;
    const RECONNECT_INITIAL_DELAY_MS = 1000;
    const RECONNECT_MAX_DELAY_MS = 30000;
    const TOKEN_STORAGE_KEY = "edcr.haul.accessToken";
    const WEB_CONFIG = window.EDCR_WEB_CONFIG || {};
    const AUTH_QUERY_PARAMETER_NAME = WEB_CONFIG.authQueryParameterName || "access_token";
    const SERVER_DEFAULT_ACCESS_TOKEN = WEB_CONFIG.defaultAccessToken || "";
    const queryParams = new URLSearchParams(window.location.search);
    const queryAccessToken = queryParams.get(AUTH_QUERY_PARAMETER_NAME) || queryParams.get("access_token") || "";
    let cachedAccessToken = "";
    try { cachedAccessToken = window.localStorage.getItem(TOKEN_STORAGE_KEY) || ""; } catch (_) {}
    let accessToken = queryAccessToken || cachedAccessToken || SERVER_DEFAULT_ACCESS_TOKEN;
    let socket = null;
    let clientRole = "observer";
    let commandSequence = 1;
    let hydratedCurrentSystem = "";
    let lastHydratedRouteKey = "";
    let currentRoutine = {};
    let haulTracking = false;
    let reconnectDelayMs = RECONNECT_INITIAL_DELAY_MS;
    let reconnectTimer = null;
    let reconnectCountdownTimer = null;
    let reconnectDeadlineMs = 0;
    let reconnectAttempts = 0;
    const pendingCommands = new Map();
    const activityEntries = new Map();
    const WEB_DEFAULTS = {
      cargoCapacity: "",
      recommendMaxRouteLy: 100,
      maxStationDistanceLs: "any",
      minSupply: "",
      surfaceStations: "no",
      galaxyMapSettle: "2.0",
      dockTimeout: "1200",
      ...(WEB_CONFIG.webDefaults || {})
    };

    const HISTORY_WINDOW_KEY = "edcr.haul.historyWindow";
    const HISTORY_WINDOWS = ["today", "48h", "week", "month", "all"];
    let historyWindow = "today";
    try {
      const saved = window.localStorage.getItem(HISTORY_WINDOW_KEY);
      if (HISTORY_WINDOWS.includes(saved)) historyWindow = saved;
    } catch (_) {}
    // Node and ship filters: shown once the history has more than one to pick (hub, or a peer asking it).
    const HISTORY_NODE_KEY = "edcr.haul.historyNode";
    const HISTORY_SHIP_KEY = "edcr.haul.historyShip";
    let historyNode = "all";
    let historyShip = "all";
    try {
      historyNode = window.localStorage.getItem(HISTORY_NODE_KEY) || "all";
      historyShip = window.localStorage.getItem(HISTORY_SHIP_KEY) || "all";
    } catch (_) {}
    let historyCompletedRuns = null;
    let historyRequest = 0;

    function fillHistoryFilter(id, everyLabel, options, selected) {
      const select = document.getElementById(id);
      // A remembered pick with no runs in the history any more stays listed, so it can be cleared.
      if (selected !== "all" && !options.some(([value]) => value === selected)) options = [...options, [selected, selected]];
      select.hidden = options.length < 2 && selected === "all";
      select.innerHTML = [["all", everyLabel], ...options].map(([value, label]) =>
        `<option value="${escapeHtml(value)}"${value === selected ? " selected" : ""}>${escapeHtml(label)}</option>`).join("");
    }

    function renderHistoryFilters(payload) {
      const nodes = (payload.nodes || []).map((node) => [node.id, node.local ? `${node.name} (hub)` : node.name]);
      const ships = (payload.ships || []).map((ship) => [String(ship.id), [ship.name, ship.type].filter(Boolean).join(" · ") || `Ship ${ship.id}`]);
      fillHistoryFilter("history-node", "All nodes", nodes, String(payload.node || "all"));
      fillHistoryFilter("history-ship", "All ships", ships, String(payload.ship || "all"));
    }

    function historyMoney(value) {
      return value == null ? "n/a" : formatCredits(Math.round(Number(value)));
    }

    function historyTable(headers, rows) {
      return `<div class="history-table-scroll"><table class="history-table"><thead><tr>${
        headers.map((name) => `<th scope="col">${name}</th>`).join("")
      }</tr></thead><tbody>${rows.length ? rows.join("") :
        `<tr><td colspan="${headers.length}">No records in this window.</td></tr>`}</tbody></table></div>`;
    }

    function renderHaulHistory(payload) {
      const runs = payload.runs;
      const completed = runs.completed;
      // Total counts aborted runs too: a stop, pause or relaunch splits a run's buy and sell into aborted halves.
      const metrics = [
        ["Total profit", historyMoney(runs.all_in.profit)], ["Total / hour", historyMoney(runs.all_in_profit_per_hour)],
        ["Total time", formatDuration(runs.all_in_duration_s)], ["Runs", `${completed.count} done, ${runs.routine_failures.count} failures, ${runs.operator_aborts.count} operator aborts`]
      ].map(([name, value]) => `<div class="metric"><div class="metric-label">${name}</div><div class="metric-value mono">${value}</div></div>`).join("");
      const expected = completed.expected_count ? `<p>Expected vs actual (${completed.expected_count} completed): ${
        historyMoney(completed.expected_profit)} / ${historyMoney(completed.expected_actual_profit)}; delta ${historyMoney(completed.profit_delta)}</p>` : "";
      const routes = (runs.routes || []).map((route) => `<tr><td>${escapeHtml(route.station_1)} ↔ ${escapeHtml(route.station_2)}</td><td>${route.completed.count} / ${route.routine_failures.count} / ${route.operator_aborts.count}</td><td>${historyMoney(route.completed.duration_s > 0 ? route.completed.profit * 3600 / route.completed.duration_s : null)}</td><td>${historyMoney(route.all_in.profit)}</td><td>${historyMoney(route.all_in.cost)}</td><td>${historyMoney(route.all_in.revenue)}</td></tr>`);
      const commodities = (runs.commodities || []).map((item) => `<tr><td>${escapeHtml(item.commodity)}</td><td>${item.all_in.tons_bought} / ${item.all_in.tons_sold} t</td><td>${historyMoney(item.all_in.cost)}</td><td>${historyMoney(item.all_in.revenue)}</td></tr>`);
      const reasons = [["Routine failure", runs.routine_failure_reasons], ["Operator abort", runs.operator_abort_reasons]]
        .flatMap(([label, counts]) => Object.entries(counts || {}).map(([reason, count]) =>
          `<li>${label}: ${escapeHtml(reason)} (${count})</li>`)).join("");
      const journal = payload.journal;
      const coverage = journal && journal.coverage;
      const journalLine = journal ? `${payload.journal_node ? `${escapeHtml(payload.journal_node)}: ` : ""}Trade profit ${historyMoney(journal.profit)}; balance change ${historyMoney(journal.net_balance_change)}. Coverage: ${coverage.files} files, ${escapeHtml(coverage.first_event_at || "unknown")} to ${escapeHtml(coverage.last_event_at || "unknown")}${coverage.window_start_before_oldest_journal ? "; window predates oldest journal" : ""}; ${coverage.skipped_lines} skipped / ${coverage.unreadable_files} unreadable.` : payload.node !== "all" && payload.journal_node ? `Journal ledger only for ${escapeHtml(payload.journal_node)}, the game this page shows.` : "Journal data unavailable on this server.";
      const content = document.getElementById("history-content");
      // The panel re-renders on refresh; keep Details open if the user opened it.
      const detailsOpen = content.querySelector(".history-details")?.open ? " open" : "";
      content.innerHTML = `
        <div class="history-metrics">${metrics}</div>
        <details class="rc-details history-details"${detailsOpen}><summary class="rc-details-toggle">Details</summary>
        <p>Completed: ${completed.count} runs; profit ${historyMoney(completed.profit)}; ${historyMoney(completed.profit_per_hour)} / hour; mean ${historyMoney(completed.mean_profit)}; best ${historyMoney(completed.best_profit)}</p>
        <p>Routine failures: ${runs.routine_failures.count} runs; realized profit ${historyMoney(runs.routine_failures.profit)}</p>
        <p>Operator aborts: ${runs.operator_aborts.count} runs; realized profit ${historyMoney(runs.operator_aborts.profit)}</p>
        ${reasons ? `<ul>${reasons}</ul>` : ""}
        <p>All-in revenue ${historyMoney(runs.all_in.revenue)}; cost ${historyMoney(runs.all_in.cost)}</p>
        ${expected}<h3>Routes</h3>${historyTable(["Route", "Completed / Failures / Operator aborts", "Completed / hour", "Profit", "Cost", "Revenue"], routes)}
        <h3>Commodities</h3>${historyTable(["Commodity", "Bought / Sold", "Cost", "Revenue"], commodities)}
        <p class="history-journal"><strong>All trading (journal):</strong> ${journalLine}</p></details>`;
    }

    async function refreshHaulHistory() {
      const request = ++historyRequest;
      const status = document.getElementById("history-status");
      status.textContent = "Loading";
      document.querySelectorAll("[data-history-window]").forEach((button) => {
        button.setAttribute("aria-pressed", String(button.dataset.historyWindow === historyWindow));
      });
      const url = new URL("/api/haul-stats", window.location.origin);
      url.searchParams.set("window", historyWindow);
      url.searchParams.set("node", historyNode);
      url.searchParams.set("ship", historyShip);
      // `node` filters the history; the journal ledger is the one of the node this page looks at.
      if (window.EDCRNode.id()) url.searchParams.set("view_node", window.EDCRNode.id());
      if (accessToken) url.searchParams.set(AUTH_QUERY_PARAMETER_NAME, accessToken);
      try {
        const response = await fetch(url, { method: "GET" });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
        if (request !== historyRequest) return;
        renderHistoryFilters(payload);
        renderHaulHistory(payload);
        status.textContent = runsHistoryStatus(payload.runs.skipped_lines) + (payload.hub ? ` (from hub ${payload.hub})` : "");
      } catch (error) {
        if (request !== historyRequest) return;
        status.textContent = `History unavailable: ${error.message}`;
        document.getElementById("history-content").textContent = "History could not be loaded. Select a window to retry.";
      }
    }

    function runsHistoryStatus(skipped) {
      return skipped ? `Updated; ${skipped} invalid lines skipped` : "Updated";
    }

    // Inara marks supply and demand with its own icon font: U+E84E high, U+E84D low. Show them as arrows and
    // drop any other private-use glyph, which would render as a box.
    // A fleet carrier's station name is its callsign; its display name comes from the market database
    // (`/api/carrier-names`), asked once per callsign, and the rows redraw when it answers.
    const CARRIER_CALLSIGN = /^[A-Z0-9]{3}-[A-Z0-9]{3}$/;
    const carrierNames = {};
    const askedCarrierNames = new Set();

    function stationLabel(station) {
      const name = carrierNames[station];
      return name ? `${name} (${station})` : station;
    }

    async function requestCarrierNames(stations) {
      const callsigns = [...new Set(stations)].filter((station) => CARRIER_CALLSIGN.test(station || "") && !askedCarrierNames.has(station));
      if (!callsigns.length) {
        return;
      }
      callsigns.forEach((callsign) => askedCarrierNames.add(callsign));
      const url = new URL("/api/carrier-names", window.location.origin);
      callsigns.forEach((callsign) => url.searchParams.append("callsign", callsign));
      if (accessToken) url.searchParams.set(AUTH_QUERY_PARAMETER_NAME, accessToken);
      try {
        const response = await fetch(url, { method: "GET" });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
        Object.assign(carrierNames, payload.names || {});
      } catch (error) {
        // Ask again on the next redraw; names are a nicety, the callsign still docks.
        callsigns.forEach((callsign) => askedCarrierNames.delete(callsign));
        return;
      }
      if (callsigns.some((callsign) => carrierNames[callsign])) {
        renderRows();
        renderSelected();
      }
    }

    const stationTypes = new Map();
    const askedStationTypes = new Set();
    const stationKey = (system, station) => JSON.stringify([system.toLowerCase(), station.toLowerCase()]);

    function rememberStationType(station) {
      if (station.type || typeof station.is_surface === "boolean") {
        stationTypes.set(stationKey(station.system, station.station), station);
      }
    }

    function stationHtml(system, station) {
      const facts = stationTypes.get(stationKey(system, station));
      return window.EDCRStation.surfaceMark(facts?.type, facts?.is_surface) + escapeHtml(stationLabel(station));
    }

    async function requestStationTypes(visibleRoutes) {
      const pairs = visibleRoutes.flatMap((route) => [
        {system: route.buySystem, station: route.buyStation},
        {system: route.sellSystem, station: route.sellStation}
      ]).filter(({system, station}) => {
        if (!system || !station) return false;
        const key = stationKey(system, station);
        if (stationTypes.has(key) || askedStationTypes.has(key)) return false;
        askedStationTypes.add(key);
        return true;
      });
      // Each pair is asked once, including unknowns and failures; a redraw never loops requests.
      for (let offset = 0; offset < pairs.length; offset += 200) {
        const url = new URL("/api/station-types", window.location.origin);
        pairs.slice(offset, offset + 200).forEach(({system, station}) => {
          url.searchParams.append("system", system);
          url.searchParams.append("station", station);
        });
        if (accessToken) url.searchParams.set(AUTH_QUERY_PARAMETER_NAME, accessToken);
        try {
          const response = await fetch(url, {method: "GET"});
          const payload = await response.json();
          if (!response.ok) continue;
          (payload.stations || []).forEach(rememberStationType);
          if (payload.stations?.length) {
            renderRows();
            renderSelected();
          }
        } catch (error) {
          // Missing station facts leave the original name visible and usable.
        }
      }
    }

    function creditNumber(value) {
      const digits = String(value || "").replace(/[^\d]/g, "");
      return digits ? Number(digits) : null;
    }

    // One cargo leg: bought at one station, sold at the other. Routes saved before prices were kept have none.
    function cargoLegHtml(name, buyPrice, sellPrice, supply, demand) {
      if (!name) {
        return "";
      }
      const buy = creditNumber(buyPrice);
      const sell = creditNumber(sellPrice);
      const prices = buy !== null && sell !== null
        ? `<div class="route-sub mono">${buy.toLocaleString("en-US")} → ${sell.toLocaleString("en-US")} (${sell >= buy ? "+" : "−"}${Math.abs(sell - buy).toLocaleString("en-US")}/t)</div>`
        : "";
      return `<div class="route-main">${escapeHtml(name)}</div>
            ${prices}
            <div class="route-sub mono">Sup ${escapeHtml(marketAmount(supply))} · Dem ${escapeHtml(marketAmount(demand))}</div>`;
    }

    function cargoCellHtml(route) {
      const legs = [
        cargoLegHtml(route.commodity, route.buyStationPrices.buy, route.sellStationPrices.sell, route.buyStationSupply, route.sellStationDemand),
        cargoLegHtml(route.targetCommodity, route.sellStationPrices.buy, route.buyStationPrices.sell, route.sellStationSupply, route.buyStationDemand)
      ].filter(Boolean);
      return legs.length ? legs.join("") : `<div class="route-main">No buy commodity</div>`;
    }

    function marketAmount(value) {
      return String(value ?? "")
        .replace(/\ue84e\ufe0e?/g, " ▲")
        .replace(/\ue84d\ufe0e?/g, " ▼")
        .replace(/[\ue000-\uf8ff]\ufe0e?/g, "")
        .replace(/\s+/g, " ")
        .trim();
    }

    function routeByIndex(index) {
      return routes.find((route) => route.index === index && route.selectable !== false)
        || (index === -1 ? selectedRouteOutsideResults : null);
    }

    function escapeHtml(value) {
      return String(value ?? "").replace(/[&<>"']/g, (char) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        "\"": "&quot;",
        "'": "&#39;"
      }[char]));
    }

    function setText(id, value) {
      const element = document.getElementById(id);
      if (element) {
        element.textContent = value;
      }
    }

    function roleLabel(role) {
      return String(role || "observer").replace(/_/g, " ");
    }

    function setElementValue(id, value) {
      const element = document.getElementById(id);
      if (element) {
        element.value = String(value ?? "");
      }
    }

    function selectHasValue(select, value) {
      return Array.from(select.options).some((option) => option.value === value);
    }

    function setSelectValue(id, value) {
      const select = document.getElementById(id);
      if (!select) {
        return;
      }
      const resolved = String(value ?? "");
      if (resolved && !selectHasValue(select, resolved)) {
        select.add(new Option(resolved, resolved));
      }
      select.value = resolved;
    }

    function serverVersionLabel(version, commit) {
      if (!version) {
        return "-";
      }
      return commit ? `${version} (${commit})` : version;
    }


    function applyWebConfigLabels() {
      setText("session-host", WEB_CONFIG.hostLabel || window.location.host || "-");
      setText("session-target", WEB_CONFIG.inputTargetSummary || "-");
      setText("session-role", roleLabel(WEB_CONFIG.sessionRole));
      setText("status-runtime", WEB_CONFIG.runtimePlatform || "-");
      setText("status-journal", WEB_CONFIG.journalStatus || "-");
      setText("status-input-target", WEB_CONFIG.inputTargetSummary || "-");
      setText("status-version", serverVersionLabel(WEB_CONFIG.serverVersion, WEB_CONFIG.serverCommit));
    }

    function recommendationRouteLimit() {
      return String(WEB_DEFAULTS.recommendMaxRouteLy || 100);
    }

    function applySearchDefaults() {
      for (const id of ["origin", "station-distance", "capacity", "min-supply", "max-age"]) {
        setElementValue(id, "");
      }
      setElementValue("route-distance", recommendationRouteLimit());
      document.getElementById("route-distance").placeholder = recommendationRouteLimit();
      setSelectValue("route-distance-preset", "");
      setSelectValue("surface-stations", "");
      document.getElementById("origin").placeholder = hydratedCurrentSystem || "Current system";
      document.getElementById("capacity").placeholder = WEB_DEFAULTS.cargoCapacity || "Current ship";
      for (const [id, value] of [["station-distance", WEB_DEFAULTS.maxStationDistanceLs],
        ["min-supply", WEB_DEFAULTS.minSupply], ["max-age", WEB_DEFAULTS.maxPriceAgeHours]]) {
        document.getElementById(id).placeholder = value ? `${value} (haul search)` : "Haul search default";
      }
    }

    function searchScopeLabel() {
      return "EDDN routes";
    }

    function applyHaulDefaults() {
      setElementValue("galaxy-settle", WEB_DEFAULTS.galaxyMapSettle);
      setElementValue("dock-timeout", WEB_DEFAULTS.dockTimeout);
    }

    function routeFlag(value) {
      return value === true || ["1", "true", "yes", "y", "on"].includes(String(value ?? "").trim().toLowerCase());
    }

    function routeFromApi(route, fallbackIndex) {
      const stationDistances = [route.from_station_distance, route.to_station_distance].filter(Boolean);
      const index = Number(route.index || fallbackIndex);
      // Routes saved or copied before the rename carry `from_on_land` / `to_on_land`.
      const buyManualLanding = routeFlag(route.from_manual_landing ?? route.from_on_land);
      const sellManualLanding = routeFlag(route.to_manual_landing ?? route.to_on_land);
      return {
        index,
        profitHour: route.profit_per_hour || "-",
        profitTrip: route.profit_per_trip || "-",
        commodity: route.source_buy_commodity || "",
        targetCommodity: route.target_buy_commodity || "",
        buyStation: route.from_station || "",
        buySystem: route.from_system || "",
        buyStationDistance: route.from_station_distance || "-",
        buyManualLanding,
        sellStation: route.to_station || "",
        sellSystem: route.to_system || "",
        sellStationDistance: route.to_station_distance || "-",
        sellManualLanding,
        distanceFromSystem: route.distance_from_system || "-",
        routeDistance: route.route_distance || "-",
        stationDistance: stationDistances.length ? stationDistances.join(" / ") : "-",
        buyStationSupply: route.from_supply || "-",
        buyStationDemand: route.from_demand || "-",
        sellStationSupply: route.to_supply || "-",
        sellStationDemand: route.to_demand || "-",
        buyStationPrices: { buy: route.from_buy_price || "", sell: route.from_sell_price || "" },
        sellStationPrices: { buy: route.to_buy_price || "", sell: route.to_sell_price || "" },
        apiRoute: { ...route, index, from_manual_landing: buyManualLanding, to_manual_landing: sellManualLanding }
      };
    }

    function routeFromEddn(row, offset) {
      const a = row.station_1, b = row.station_2;
      rememberStationType(a);
      rememberStationType(b);
      const out = row.outbound, back = row.inbound;
      // Unknown in-game names remain visible, but cannot become a runnable route.
      const display = row.trade_route || {
        from_station: a.station, from_system: a.system,
        to_station: b.station, to_system: b.system,
        from_station_distance: a.dist_ls == null ? "-" : `${a.dist_ls} Ls`,
        to_station_distance: b.dist_ls == null ? "-" : `${b.dist_ls} Ls`,
        source_buy_commodity: out?.name, target_buy_commodity: back?.name,
        from_supply: out?.supply, to_demand: out?.demand,
        to_supply: back?.supply, from_demand: back?.demand,
        from_buy_price: out?.buy_price, to_sell_price: out?.sell_price,
        to_buy_price: back?.buy_price, from_sell_price: back?.sell_price,
        profit_per_trip: formatCredits(row.profit_per_trip),
        route_distance: `${row.distance_ly} Ly`
      };
      return {
        ...routeFromApi(display, offset + 1), index: offset + 1,
        selectable: Boolean(row.trade_route), edcrTrip: row,
        buyAway: a.ly_from_system, sellAway: b.ly_from_system,
        routeDistance: `${row.distance_ly} Ly`, routeJumps: row.jumps
      };
    }

    function marketsLeftOutLabel(result) {
      const filters = result.query?.filters || {};
      const labels = {
        age: `older than ${filters.max_age_s / 3600} h`, coordinates: "missing coordinates",
        carriers: "fleet carriers excluded", construction_depot: "construction depots",
        departed_carrier: "departed carriers", carrier_access: "carriers not open to all",
        pad: `pad smaller than ${filters.min_pad} or unknown`, surface: "surface stations excluded",
        station_distance: `over ${filters.max_station_distance_ls} Ls`,
        no_trade_prices: `no usable buy/sell prices (min export supply ${filters.min_supply})`
      };
      return Object.entries(result.markets_left_out || {}).filter(([, count]) => count > 0)
        .map(([reason, count]) => `${count} left out: ${labels[reason] || reason}`).join("; ");
    }

    function recommendationsHubUnreachable() {
      const picker = document.getElementById("node-picker");
      const chip = document.getElementById("hub-chip");
      return Boolean((picker && !picker.hidden && picker.dataset.state === "down")
        || (chip && !chip.hidden && ["down", "unknown"].includes(chip.dataset.state))
        || ((window.EDCRNode.id() || (chip && !chip.hidden)) && !isSocketReady()));
    }

    function recommendationAge(seconds) {
      if (seconds == null || !Number.isFinite(Number(seconds))) return "unknown";
      const minutes = Math.floor(Math.max(0, Number(seconds)) / 60);
      if (minutes < 1) return "just now";
      if (minutes < 60) return `${minutes} min ago`;
      const hours = Math.floor(minutes / 60);
      return hours < 24 ? `${hours} h ago` : `${Math.floor(hours / 24)} d ago`;
    }

    function renderRecommendations() {
      const panel = document.getElementById("route-recommendations");
      panel.hidden = routeRecommendations == null;
      if (!routeRecommendations) return;
      const recs = routeRecommendations;
      const unavailable = recommendationsHubUnreachable();
      const disabled = recommendationPending || unavailable || !isSocketReady() || clientRole !== "active_operator";
      const checkedAgo = Math.max(0, Date.now() / 1000 - recs.generated_at);
      const baseline = recs.baseline_cr_h;
      const rows = recs.routes || [];
      const content = rows.map((row) => {
        const a = row.station_1, b = row.station_2;
        rememberStationType(a);
        rememberStationType(b);
        const gain = baseline == null ? "" : row.profit_per_hour - baseline;
        const gainLabel = baseline == null ? "" : baseline > 0
          ? `+${(gain / baseline * 100).toFixed(0)}% / +${(gain / 1000000).toFixed(1)} m/h`
          : `+${(gain / 1000000).toFixed(1)} m/h (baseline 0 Cr/h)`;
        const age = (station) => recommendationAge(station.age_s == null ? null : station.age_s + checkedAgo);
        return `<li class="recommendation-row">
          <div class="recommendation-detail">
            <div class="route-main">${stationHtml(a.system, a.station)} (${escapeHtml(a.system)}) → ${stationHtml(b.system, b.station)} (${escapeHtml(b.system)})</div>
            <div class="route-sub">${escapeHtml([row.outbound?.name, row.inbound?.name].filter(Boolean).join(" / "))}</div>
            <div class="recommendation-rate mono">EDCR: ${escapeHtml(perHourLabel(row.profit_per_hour))}${gainLabel ? ` · ${escapeHtml(gainLabel)}` : ""}</div>
            <div class="route-sub mono">${escapeHtml(row.jumps)} jumps · ${escapeHtml(row.distance_ly)} Ly</div>
            <div class="route-sub">Prices: ${escapeHtml(a.station)} ${age(a)}; ${escapeHtml(b.station)} ${age(b)}</div>
          </div>
          <div class="recommendation-actions">
            <button class="btn primary" type="button" data-recommend-action="select" data-recommend-key="${escapeHtml(row.key)}"${disabled ? " disabled" : ""}>Select</button>
            <button class="btn ghost" type="button" data-recommend-action="dismiss" data-recommend-key="${escapeHtml(row.key)}"${disabled ? " disabled" : ""}>Dismiss</button>
          </div>
        </li>`;
      }).join("");
      const list = document.getElementById("recommendation-rows");
      // Journal hydrates often carry the same list; don't replace buttons under a pending click.
      if (list.innerHTML !== content) list.innerHTML = content;
      const empty = document.getElementById("recommendations-empty");
      empty.hidden = rows.length > 0;
      empty.textContent = `No better route (${recs.below_threshold || 0} below threshold)`;
      const missing = recs.baseline_missing || [];
      setText("recommendations-baseline", baseline == null && missing.length
        ? `Selected route not priced: ${missing.join(", ")}` : "");
      setText("recommendations-footer", `${recs.below_threshold || 0} below threshold of the top ${recs.searched_limit || 200}, ${recs.name_unknown || 0} names unknown, ${recs.dismissed || 0} dismissed · EDDN, checked ${recommendationAge(checkedAgo)}`);
      setText("recommendations-connection", unavailable ? "Hub unreachable — showing the last checked routes." : "");
      setText("recommendations-message", recommendationMessage);
    }

    // Night mode belongs to the server this page talks to: it quiets the Better routes callouts it speaks.
    let nightMode = null;
    let nightModeMessage = "";

    function nightModeUrl() {
      const url = new URL("/api/recommend-night", window.location.origin);
      if (accessToken) url.searchParams.set(AUTH_QUERY_PARAMETER_NAME, accessToken);
      return url;
    }

    function renderNightMode() {
      const toggle = document.getElementById("night-toggle");
      const note = document.getElementById("night-mode-note");
      toggle.hidden = note.hidden = nightMode == null;
      if (!nightMode) return;
      const on = nightMode.enabled;
      const hours = `${String(nightMode.start_hour).padStart(2, "0")}:00–${String(nightMode.end_hour).padStart(2, "0")}:00`;
      toggle.textContent = on ? "Night mode on" : "Night mode off";
      toggle.classList.toggle("on", on);
      toggle.setAttribute("aria-pressed", on ? "true" : "false");
      toggle.title = `Mute Better routes callouts ${hours}`;
      note.textContent = nightModeMessage || (on
        ? `Callouts muted ${hours}${nightMode.quiet ? " · muted now" : ""}.`
        : `Callouts play all night; night mode would mute them ${hours}.`);
    }

    async function loadNightMode() {
      try {
        const response = await fetch(nightModeUrl(), { method: "GET" });
        const payload = await response.json();
        nightMode = response.ok ? payload : null;
      } catch (_) {
        // Keep the last known switch; the next poll tries again.
      }
      renderNightMode();
    }

    async function toggleNightMode() {
      if (!nightMode) return;
      try {
        const response = await fetch(nightModeUrl(), {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ enabled: !nightMode.enabled })
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
        nightMode = payload;
        nightModeMessage = "";
      } catch (error) {
        nightModeMessage = `Night mode not saved: ${error.message}`;
      }
      renderNightMode();
    }

    async function actOnRecommendation(event) {
      const button = event.target.closest("button[data-recommend-action]");
      if (!button || recommendationPending || recommendationsHubUnreachable()
          || !isSocketReady() || clientRole !== "active_operator") return;
      const row = routeRecommendations?.routes.find((item) => item.key === button.dataset.recommendKey);
      if (!row) return;
      const action = button.dataset.recommendAction;
      if (action !== "select" && action !== "dismiss") return;
      recommendationPending = true;
      recommendationMessage = "";
      renderRecommendations();
      try {
        if (action === "select") {
          // A hydrate can precede the response; keep the supplied estimate available for both paths.
          edcrTrips.set(routeKey(routeFromApi(row.trade_route, 0)), row);
          await sendCommand("command.select_trade_route", { route: row.trade_route });
          mergeHydratedRoute(row.trade_route);
          travelTargetDirty = false;
          renderRows();
          renderSelected();
          routeRecommendations = null;
          appendActivity("Recommended route selected. Travel or start it when ready.", "Haul", "success");
        } else {
          await sendCommand("command.dismiss_route_recommendation", { key: row.key });
          // The node owns dismissals and sends a fresh hydrate, including its updated count.
        }
      } catch (error) {
        recommendationMessage = error.message;
        appendActivity(error.message, "Haul", "warning");
      } finally {
        recommendationPending = false;
        renderRecommendations();
      }
    }

    function tradeRoutePayload(route) {
      if (!route || route.selectable === false) {
        return null;
      }
      return {
        ...route.apiRoute,
        index: Number(route.index || 0),
        from_station: route.buyStation || "",
        from_system: route.buySystem || "",
        to_station: route.sellStation || "",
        to_system: route.sellSystem || "",
        source_buy_commodity: route.commodity || null,
        target_buy_commodity: route.targetCommodity || null,
        from_station_distance: route.buyStationDistance !== "-" ? route.buyStationDistance : null,
        to_station_distance: route.sellStationDistance !== "-" ? route.sellStationDistance : null,
        distance_from_system: route.distanceFromSystem !== "-" ? route.distanceFromSystem : null,
        route_distance: route.routeDistance !== "-" ? route.routeDistance : null,
        profit_per_trip: route.profitTrip !== "-" ? route.profitTrip : null,
        profit_per_hour: route.profitHour !== "-" ? route.profitHour : null,
        from_supply: route.buyStationSupply !== "-" ? route.buyStationSupply : null,
        from_demand: route.buyStationDemand !== "-" ? route.buyStationDemand : null,
        to_supply: route.sellStationSupply !== "-" ? route.sellStationSupply : null,
        to_demand: route.sellStationDemand !== "-" ? route.sellStationDemand : null,
        from_manual_landing: route.buyManualLanding,
        to_manual_landing: route.sellManualLanding,
        raw_text: route.apiRoute?.raw_text || "",
        url_links: route.apiRoute?.url_links || []
      };
    }

    // Copy only what another Control Room needs to run the route; index, Inara text and market snapshots stay local.
    const ROUTE_TRANSFER_FIELDS = [
      "from_system", "from_station", "source_buy_commodity", "from_station_distance",
      "to_system", "to_station", "target_buy_commodity", "to_station_distance",
      "route_distance", "profit_per_trip", "profit_per_hour", "from_manual_landing", "to_manual_landing"
    ];

    function routeTransferPayload(route) {
      const payload = tradeRoutePayload(route);
      return Object.fromEntries(ROUTE_TRANSFER_FIELDS
        .filter((field) => payload[field] !== null && payload[field] !== "" && payload[field] !== false)
        .map((field) => [field, payload[field]]));
    }

    function routeKey(route) {
      return [
        route.buyStation,
        route.buySystem,
        route.sellStation,
        route.sellSystem,
        route.commodity,
        route.targetCommodity
      ].join("\u001f").toLowerCase();
    }

    function mergeHydratedRoute(apiRoute) {
      if (!apiRoute || typeof apiRoute !== "object") {
        return null;
      }
      const hydratedRoute = routeFromApi(apiRoute, routes.length + 1);
      const hydratedKey = routeKey(hydratedRoute);
      const existingIndex = routes.findIndex((route) => routeKey(route) === hydratedKey);
      if (existingIndex >= 0) {
        hydratedRoute.index = routes[existingIndex].index;
        routes[existingIndex] = { ...routes[existingIndex], ...hydratedRoute };
      } else {
        hydratedRoute.index = Math.max(0, ...routes.map((route) => route.index)) + 1;
        routes = [hydratedRoute, ...routes];
      }
      hasSearchedRoutes = true;
      searchError = "";
      selectedRouteIndex = hydratedRoute.index;
      requestEdcrTrips([routeByIndex(selectedRouteIndex)]);
      const routeOffset = routes.findIndex((route) => route.index === selectedRouteIndex);
      routePage = routeOffset >= 0 ? Math.floor(routeOffset / ROUTES_PER_PAGE) + 1 : 1;
      return hydratedRoute;
    }

    function persistSelectedRoute(route) {
      const payload = tradeRoutePayload(route);
      if (!payload || !accessToken || clientRole !== "active_operator" || !isSocketReady()) {
        return;
      }
      sendCommand("command.select_trade_route", { route: payload })
        .catch((error) => {
          appendActivity(error.message, "Haul", "warning");
        });
    }

    async function copySelectedRoute() {
      const route = routeByIndex(selectedRouteIndex);
      if (!route) {
        appendActivity("Select a route before copying it.", "Route", "warning");
        return;
      }
      const textarea = document.getElementById("route-transfer-text");
      textarea.value = JSON.stringify(routeTransferPayload(route), null, 2);
      textarea.focus();
      textarea.select();
      // The Clipboard API only exists on https or localhost; a LAN http page falls back to execCommand.
      try {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(textarea.value);
        } else if (!document.execCommand("copy")) {
          throw new Error("copy rejected");
        }
        appendActivity("Selected route copied to the clipboard.", "Route", "success");
      } catch (error) {
        appendActivity("Route text is selected in the box; press Ctrl+C to copy it.", "Route", "warning");
      }
    }

    function importPastedRoute() {
      const text = document.getElementById("route-transfer-text").value.trim();
      let pasted;
      try {
        pasted = JSON.parse(text);
      } catch (error) {
        appendActivity("Pasted text is not a copied route.", "Route", "warning");
        return;
      }
      const required = ["from_system", "from_station", "to_system", "to_station"];
      if (!pasted || typeof pasted !== "object" || Array.isArray(pasted)
          || required.some((field) => typeof pasted[field] !== "string" || !pasted[field].trim())) {
        appendActivity("Pasted route needs from/to systems and stations.", "Route", "warning");
        return;
      }
      // Keep the index of a matching route; otherwise take a fresh one so it cannot collide with local results.
      const existing = routes.find((route) => routeKey(route) === routeKey(routeFromApi(pasted, 0)));
      const index = existing ? existing.index : routes.reduce((max, route) => Math.max(max, route.index), 0) + 1;
      const route = mergeHydratedRoute({ ...pasted, index });
      renderRows();
      renderSelected();
      persistSelectedRoute(route);
      appendActivity(`Imported route ${route.buySystem} -> ${route.sellSystem}.`, "Route", "success");
    }

    // /markets "Open in haul" links here with the route in a #route= fragment. Importing it after a hydrate
    // keeps the server's saved selection from replacing it, and lets the selection reach the server.
    function importLinkedRoute() {
      const match = window.location.hash.match(/^#route=(.+)$/);
      if (!match) {
        return;
      }
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
      try {
        document.getElementById("route-transfer-text").value = decodeURIComponent(match[1]);
      } catch (error) {
        appendActivity("Linked route is not readable.", "Route", "warning");
        return;
      }
      importPastedRoute();
    }

    // EDCR's own trip time and profit per hour for each route (`/api/haul-trips`), by `routeKey`, for the
    // ship the page looks at; `edcrTripShip` is that ship.
    const edcrTrips = new Map();
    let edcrTripShip = null;
    let edcrTripsStatus = "";
    let edcrTripsRequest = 0;

    async function requestEdcrTrips(list) {
      const wanted = list.filter((route) => route && !route.edcrTrip && route.selectable !== false && !edcrTrips.has(routeKey(route)));
      if (!wanted.length || !accessToken) {
        return;
      }
      const request = ++edcrTripsRequest;
      edcrTripsStatus = "estimating...";
      const url = new URL("/api/haul-trips", window.location.origin);
      window.EDCRNode.addTo(url.searchParams);
      if (accessToken) url.searchParams.set(AUTH_QUERY_PARAMETER_NAME, accessToken);
      const body = {
        routes: wanted.map((route) => ({
          from_station: route.buyStation, from_system: route.buySystem,
          to_station: route.sellStation, to_system: route.sellSystem,
          from_station_distance: route.buyStationDistance, to_station_distance: route.sellStationDistance,
          profit_per_trip: route.profitTrip, profit_per_hour: route.profitHour
        }))
      };
      try {
        const response = await fetch(url, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
        if (request !== edcrTripsRequest) return;
        wanted.forEach((route, i) => edcrTrips.set(routeKey(route), payload.trips[i]));
        edcrTripShip = payload.ship;
        edcrTripsStatus = payload.hint || "";
      } catch (error) {
        if (request !== edcrTripsRequest) return;
        edcrTripsStatus = `unavailable: ${error.message}`;
      }
      renderRows();
    }

    function perHourLabel(value) {
      return value == null ? "-" : formatCredits(value).replace(/ CR$/, " Cr/h");
    }

    function minutesPerTrip(seconds) {
      return seconds ? `${Math.round(seconds / 60)} m/trip` : "- m/trip";
    }

    function edcrShipLabel() {
      return (edcrTripShip && edcrTripShip.label) || "current ship";
    }

    // EDDN rows already carry the EDCR estimate; imported routes request it separately.
    function profitCompareCell(route) {
      const trip = route.edcrTrip || edcrTrips.get(routeKey(route));
      let edcr;
      if (!trip) {
        edcr = `EDCR: ${edcrTripsStatus || "-"}`;
      } else if (trip.trip_s) {
        edcr = `EDCR: ${perHourLabel(trip.profit_per_hour)} ${minutesPerTrip(trip.trip_s)} (${edcrShipLabel()})`;
      } else {
        edcr = `EDCR: - (${edcrShipLabel()}; missing ${(trip.missing || []).join(", ") || "profit per trip"})`;
      }
      return `<div class="route-main mono">${escapeHtml(edcr)}</div>`;
    }

    function setResultCount(text) {
      document.getElementById("result-count").textContent = text;
    }

    function isSocketReady() {
      return socket && socket.readyState === WebSocket.OPEN;
    }

    function setConnectionBanner(state, title, message) {
      const banner = document.getElementById("connection-banner");
      banner.classList.toggle("hidden", state === "connected");
      banner.classList.toggle("danger", state === "danger");
      banner.classList.toggle("connecting", state === "connecting");
      document.getElementById("connection-title").textContent = title;
      document.getElementById("connection-message").textContent = message;
    }

    function clearReconnectTimer({ resetBackoff = false } = {}) {
      if (reconnectTimer !== null) {
        window.clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }
      if (reconnectCountdownTimer !== null) {
        window.clearInterval(reconnectCountdownTimer);
        reconnectCountdownTimer = null;
      }
      reconnectDeadlineMs = 0;
      if (resetBackoff) {
        reconnectDelayMs = RECONNECT_INITIAL_DELAY_MS;
        reconnectAttempts = 0;
      }
    }

    function resetConnectionRecovery() {
      clearReconnectTimer({ resetBackoff: true });
      setConnectionBanner("connected", "Connected", "Websocket connected.");
    }

    function updateReconnectBanner(reason) {
      const remainingSeconds = Math.max(1, Math.ceil((reconnectDeadlineMs - Date.now()) / 1000));
      setConnectionBanner(
        "danger",
        "Connection issue",
        `${reason} Retrying in ${remainingSeconds}s (attempt ${reconnectAttempts}).`
      );
    }

    function scheduleReconnect(reason) {
      if (!accessToken) {
        setConnectionBanner("danger", "Access token required", "Enter the shared access token to reconnect.");
        return;
      }
      if (reconnectTimer !== null) {
        updateReconnectBanner(reason);
        return;
      }
      const delayMs = reconnectDelayMs;
      reconnectDelayMs = Math.min(reconnectDelayMs * 2, RECONNECT_MAX_DELAY_MS);
      reconnectAttempts += 1;
      reconnectDeadlineMs = Date.now() + delayMs;
      updateReconnectBanner(reason);
      reconnectCountdownTimer = window.setInterval(() => updateReconnectBanner(reason), 1000);
      reconnectTimer = window.setTimeout(() => {
        clearReconnectTimer();
        connectWebsocket({ automatic: true });
      }, delayMs);
    }

    function reconnectNow() {
      if (!accessToken) {
        showAccessTokenPrompt("Enter the shared access token for this server.");
        setConnectionBanner("danger", "Access token required", "Enter the shared access token to reconnect.");
        return;
      }
      appendActivity("Manual websocket reconnect requested.", "Session", "warning");
      clearReconnectTimer({ resetBackoff: true });
      connectWebsocket({ manual: true });
    }

    function updateOperatorState() {
      renderRecommendations();
      const active = clientRole === "active_operator";
      const routineActive = Boolean(currentRoutine.routine_active);
      const instantMode = Boolean(currentRoutine.instant_mode);
      const instantToggle = document.getElementById("instant-toggle");
      setText("session-role", roleLabel(clientRole));
      document.getElementById("start-haul").disabled = !active || !routeByIndex(selectedRouteIndex);
      document.getElementById("set-destination").disabled = !active || !routeByIndex(selectedRouteIndex);
      document.getElementById("track-haul").disabled = !active || !routeByIndex(selectedRouteIndex) || routineActive;
      instantToggle.disabled = !active;
      instantToggle.textContent = instantMode ? "Instant on" : "Instant off";
      instantToggle.classList.toggle("on", instantMode);
      instantToggle.setAttribute("aria-pressed", instantMode ? "true" : "false");
      // Track only runs no routine; its stop buttons end the tracking.
      document.getElementById("stop-after-run").disabled = !active || !(routineActive || haulTracking);
      document.getElementById("stop-now").disabled = !active || !(routineActive || haulTracking);
      document.getElementById("pause-haul").disabled = !active || !routineActive || currentRoutine.active_routine_name !== "haul" || Boolean(currentRoutine.haul_pause_requested);
      document.getElementById("resume-haul").disabled = !active || !routineActive || currentRoutine.active_routine_name !== "haul" || (!currentRoutine.haul_pause_requested && !currentRoutine.haul_paused);
      document.getElementById("clear-haul-stats").disabled = !active;
      document.getElementById("stop-haul-stats").disabled = !active || routineActive;
      document.getElementById("reconnect-websocket").disabled = !accessToken;
      document.getElementById("connection-reconnect").disabled = !accessToken;
      document.querySelector("#search-form .btn.primary").disabled = !active || searchBusy;
      document.getElementById("access-token").value = accessToken;
      if (!accessToken) {
        setResultCount("Backend token required");
      } else if (!isSocketReady()) {
        setResultCount("Connecting to backend...");
      } else if (!active) {
        setResultCount("Operator connection required");
      } else if (!searchBusy && searchSummary) {
        setResultCount(searchSummary);
      }
    }

    function sendCommand(messageType, payload) {
      if (!isSocketReady()) {
        setConnectionBanner("danger", "Disconnected", "Websocket is not connected. Wait for retry or reconnect now.");
        scheduleReconnect("Websocket is not connected.");
        return Promise.reject(new Error("Websocket is not connected."));
      }
      const messageId = `web-haul-${commandSequence++}`;
      const message = {
        message_type: messageType,
        message_id: messageId,
        payload
      };
      return new Promise((resolve, reject) => {
        const timeout = window.setTimeout(() => {
          pendingCommands.delete(messageId);
          reject(new Error("Timed out waiting for backend response."));
        }, 60000);
        pendingCommands.set(messageId, { resolve, reject, timeout });
        socket.send(JSON.stringify(message));
      });
    }

    window.EDCR_HAUL = window.EDCR_HAUL || {};
    window.EDCR_HAUL.sendCommand = sendCommand;
    window.EDCR_HAUL.galmapSettleTime = galmapSettleTime;

    function websocketUrl() {
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      const params = new URLSearchParams({
        client_name: WEB_CONFIG.clientName || "web-haul"
      });
      params.set(AUTH_QUERY_PARAMETER_NAME, accessToken);
      // On a hub, the node picked in the sidebar (nav.js).
      window.EDCRNode.addTo(params);
      return `${protocol}//${window.location.host}/session?${params.toString()}`;
    }

    function disconnectWebsocket() {
      if (!socket) {
        return;
      }
      const existingSocket = socket;
      socket = null;
      existingSocket.edcrIntentionalClose = true;
      existingSocket.close();
    }

    function connectWebsocket({ automatic = false, manual = false } = {}) {
      refreshHaulHistory();
      if (!accessToken) {
        clearReconnectTimer({ resetBackoff: true });
        setConnectionBanner("danger", "Access token required", "Enter the shared access token to connect.");
        showAccessTokenPrompt("Enter the shared access token for this server.");
        appendActivity("Set an access token to connect backend.", "Session", "warning");
        updateOperatorState();
        return;
      }
      disconnectWebsocket();
      setConnectionBanner(
        "connecting",
        automatic ? "Reconnecting" : "Connecting",
        manual ? "Manual websocket reconnect in progress." : "Opening websocket session."
      );
      updateOperatorState();
      socket = new WebSocket(websocketUrl());
      let receivedConnectionReady = false;
      socket.addEventListener("open", () => {
        appendActivity("Websocket connected.", "Session", "success");
        resetConnectionRecovery();
        updateOperatorState();
      });
      socket.addEventListener("close", (event) => {
        if (event.currentTarget.edcrIntentionalClose) {
          return;
        }
        if (socket === event.currentTarget) {
          socket = null;
        }
        clientRole = "observer";
        if (accessToken && event.code === 4401) {
          clearReconnectTimer({ resetBackoff: true });
          handleAccessTokenRejected();
          updateOperatorState();
          return;
        }
        const reason = receivedConnectionReady ? "Websocket disconnected." : "Unable to open websocket session.";
        appendActivity(reason, "Session", "warning");
        scheduleReconnect(reason);
        updateOperatorState();
      });
      socket.addEventListener("error", () => {
        appendActivity("Websocket error.", "Session", "warning");
        setConnectionBanner("danger", "Websocket error", "The websocket reported an error. Retrying after disconnect.");
        scheduleReconnect("Websocket error.");
      });
      socket.addEventListener("message", (event) => {
        const message = JSON.parse(event.data);
        if (message.message_type === "event.connection_ready") {
          receivedConnectionReady = true;
          clientRole = message.payload.client_role || "observer";
          appendActivity(`Connected as ${clientRole.replace("_", " ")}.`, "Session", "success");
          updateOperatorState();
          return;
        }
        if (message.message_type === "event.active_operator_changed") {
          clientRole = "active_operator";
          updateOperatorState();
          return;
        }
        if (message.message_type === "control_room.hydrate") {
          applyHydratePayload(message.payload || {});
          return;
        }
        if (message.message_type === "event.announcement_emitted") {
          window.dispatchEvent(new CustomEvent("edcr:announcement", { detail: message.payload || {} }));
          return;
        }
        if (message.message_type === "event.activity_log_appended") {
          addActivityEntry(message.payload.entry || {});
          renderActivityLog();
          return;
        }
        const pending = pendingCommands.get(message.correlation_message_id);
        if (!pending) {
          return;
        }
        window.clearTimeout(pending.timeout);
        pendingCommands.delete(message.correlation_message_id);
        if (message.message_type === "response.error") {
          pending.reject(new Error(message.payload.error_message || "Backend command failed."));
        } else {
          pending.resolve(message.payload);
        }
      });
    }

    function saveAccessToken() {
      accessToken = document.getElementById("access-token").value.trim();
      if (accessToken) {
        window.localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
        appendActivity("Access token saved locally.", "Session", "success");
      } else {
        window.localStorage.removeItem(TOKEN_STORAGE_KEY);
        appendActivity("Access token cleared.", "Session", "warning");
      }
      clientRole = "observer";
      updateOperatorState();
      connectWebsocket();
    }

    function setAccessTokenPromptMessage(message, badgeClass = "neutral") {
      const promptMessage = document.getElementById("token-dialog-message");
      promptMessage.textContent = message;
      promptMessage.classList.toggle("warning", badgeClass === "warning");
    }

    function showAccessTokenPrompt(message = "Enter the shared access token for this server.", badgeClass = "neutral") {
      const dialog = document.getElementById("token-dialog");
      setAccessTokenPromptMessage(message, badgeClass);
      if (dialog.open) {
        return;
      }
      document.getElementById("prompt-access-token").value = accessToken;
      dialog.showModal();
      window.requestAnimationFrame(() => document.getElementById("prompt-access-token").focus());
    }

    function closeAccessTokenPrompt() {
      const dialog = document.getElementById("token-dialog");
      if (dialog.open) {
        dialog.close();
      }
    }

    function handleAccessTokenRejected() {
      clearReconnectTimer({ resetBackoff: true });
      accessToken = "";
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
      document.getElementById("access-token").value = "";
      document.getElementById("prompt-access-token").value = "";
      appendActivity("Access token rejected by backend. Enter the shared token for this server.", "Session", "warning");
      setConnectionBanner("danger", "Access token rejected", "Enter the shared token for this server.");
      showAccessTokenPrompt("Access token rejected. Enter the shared token for this server.", "warning");
    }

    function submitAccessTokenPrompt() {
      accessToken = document.getElementById("prompt-access-token").value.trim();
      document.getElementById("access-token").value = accessToken;
      if (!accessToken) {
        appendActivity("Access token is required to connect backend.", "Session", "warning");
        updateOperatorState();
        return;
      }
      window.localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
      appendActivity("Access token saved locally.", "Session", "success");
      closeAccessTokenPrompt();
      clientRole = "observer";
      updateOperatorState();
      connectWebsocket();
    }

    function appendActivity(text, label, badgeClass = "neutral") {
      addActivityEntry({
        entry_id: `local-${Date.now()}-${Math.random()}`,
        timestamp: new Date().toISOString(),
        message_text: text,
        severity: badgeClass === "warning" ? "warning" : "info",
        label
      });
      renderActivityLog();
    }

    function addActivityEntry(entry) {
      const id = String(entry.entry_id || `entry-${activityEntries.size + 1}`);
      activityEntries.set(id, {
        entry_id: id,
        timestamp: entry.timestamp || new Date().toISOString(),
        message_text: entry.message_text || "",
        severity: entry.severity || "info",
        label: entry.label || activityLabel(entry.message_text || "")
      });
    }

    function activityLabel(message) {
      const text = String(message).toLowerCase();
      if (text.includes("haul") || text.includes("route")) {
        return "Haul";
      }
      if (text.includes("market") || text.includes("bought") || text.includes("sold")) {
        return "Market";
      }
      if (text.includes("dock") || text.includes("jump") || text.includes("destination")) {
        return "Nav";
      }
      return "Log";
    }

    function activityBadgeClass(entry) {
      if (entry.severity === "warning" || entry.severity === "error") {
        return "warning";
      }
      if (entry.label === "Market") {
        return "success";
      }
      return entry.label === "Haul" ? "warning" : "neutral";
    }

    function activityTime(timestamp) {
      const parsed = Date.parse(timestamp);
      if (Number.isNaN(parsed)) {
        return "--:--:--";
      }
      return new Date(parsed).toLocaleTimeString([], { hour12: false });
    }

    function renderActivityLog() {
      const list = document.getElementById("activity-list");
      const entries = Array.from(activityEntries.values()).reverse();
      document.getElementById("activity-status").textContent = entries.length ? `${entries.length} entries` : "No entries";
      if (!entries.length) {
        list.innerHTML = `<div class="activity-row"><div class="activity-time mono">--:--:--</div><div class="activity-text">Waiting for backend activity.</div><span class="badge neutral">Log</span></div>`;
        return;
      }
      list.innerHTML = entries.map((entry) => `
        <div class="activity-row">
          <div class="activity-time mono">${escapeHtml(activityTime(entry.timestamp))}</div>
          <div class="activity-text">${escapeHtml(stripMarkup(entry.message_text))}</div>
          <span class="badge ${activityBadgeClass(entry)}">${escapeHtml(entry.label)}</span>
        </div>
      `).join("");
    }

    function stripMarkup(value) {
      return String(value || "").replace(/\[\/?[a-zA-Z0-9_#= .-]*\]/g, "");
    }

    function formatDuration(seconds) {
      const safeSeconds = Math.max(0, Number(seconds || 0));
      const hours = Math.floor(safeSeconds / 3600);
      const minutes = Math.floor((safeSeconds % 3600) / 60);
      const secs = Math.floor(safeSeconds % 60);
      return [hours, minutes, secs].map((value) => String(value).padStart(2, "0")).join(":");
    }

    function formatCredits(value) {
      const amount = Number(value || 0);
      const abs = Math.abs(amount);
      if (abs >= 1000000000) {
        return `${(amount / 1000000000).toFixed(2)}b CR`;
      }
      if (abs >= 1000000) {
        return `${(amount / 1000000).toFixed(1)}m CR`;
      }
      if (abs >= 1000) {
        return `${(amount / 1000).toFixed(1)}k CR`;
      }
      return `${amount} CR`;
    }

    function sessionProfit(haulSession) {
      return Number(haulSession.accumulated_profit || 0) + Number(haulSession.current_run_profit || 0);
    }

    function formatPhaseDuration(seconds) {
      if (typeof seconds !== "number" || !Number.isFinite(seconds) || seconds < 0) return "—";
      const total = Math.floor(seconds);
      const minutes = Math.floor(total / 60);
      const secs = String(total % 60).padStart(2, "0");
      return minutes < 60
        ? `${String(minutes).padStart(2, "0")}:${secs}`
        : `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, "0")}:${secs}`;
    }

    function updateRoutinePanel(routine, haulSession, ship) {
      const phase = routine.haul_phase || null;
      const stationIndex = routine.haul_phase_station_index || null;
      const stationLabel = stationIndex ? `Station ${stationIndex}` : "";
      const phaseOrder = ["buy", "undock", "depart", "transit", "sell"];
      const phaseIndex = phase ? phaseOrder.indexOf(phase) : -1;
      const tracking = Boolean(haulSession.tracking && haulSession.active);
      const showSteps = tracking || (routine.routine_active && routine.active_routine_name === "haul");
      let routineStatus = tracking ? "Tracking" : "Running";
      if (routine.haul_paused) {
        routineStatus = "Paused";
      } else if (routine.haul_pause_requested) {
        routineStatus = "Pause requested";
      } else if (routine.haul_stop_requested) {
        routineStatus = "Stop requested";
      }
      document.getElementById("routine-status").textContent =
        showSteps
          ? `${routineStatus}${stationLabel ? ` · ${stationLabel}` : ""}`
          : "Idle";
      document.querySelectorAll("#routine-steps .step").forEach((step, index) => {
        const stepPhase = step.dataset.phase;
        const value = step.querySelector(".step-value");
        const timing = routine.haul_phase_timings?.[stepPhase];
        const timings = step.querySelector(".step-timings");
        if (timings) {
          timings.title = `Current session · same direction · ${timing?.samples ?? 0} completed samples`;
          timings.querySelectorAll("[data-time]").forEach((field) => {
            field.textContent = formatPhaseDuration(timing?.[field.dataset.time]);
          });
        }
        step.classList.remove("done", "current");
        if (!showSteps) {
          value.textContent = "Pending";
        } else if (stepPhase === phase) {
          step.classList.add("current");
          value.textContent = phase === "transit" && stationLabel ? `To ${stationLabel}` : stationLabel || "Active";
        } else if (phaseIndex > index) {
          step.classList.add("done");
          value.textContent = "Complete";
        } else {
          value.textContent = "Pending";
        }
      });
      document.getElementById("routine-elapsed").textContent = formatDuration(haulSession.session_elapsed_s || 0);
      const runs = Number(haulSession.completed_runs || 0);
      const runTime = (seconds) => (seconds == null ? "-" : formatDuration(seconds));
      document.getElementById("routine-run-elapsed").textContent = runTime(haulSession.current_run_elapsed_s);
      document.getElementById("routine-last-run").textContent = runTime(haulSession.last_run_elapsed_s);
      document.getElementById("routine-average-run").textContent =
        runs ? formatDuration(Number(haulSession.total_run_elapsed_s || 0) / runs) : "-";
      // Projected is the session's earning rate; "-" until the session has a sale.
      const elapsed = Number(haulSession.session_elapsed_s || 0);
      const rate = elapsed > 0 ? sessionProfit(haulSession) / elapsed * 3600 : 0;
      const projected = rate ? `~${formatCredits(rate).replace(/ CR$/, "/h")}` : "-";
      document.getElementById("routine-current-run").textContent =
        `${formatCredits(haulSession.current_run_profit || 0)} / ${formatCredits(haulSession.accumulated_profit || 0)} / ${projected}`;
      document.getElementById("routine-cargo-moved").textContent =
        `${Number(haulSession.cargo_moved_t || 0).toLocaleString()} t`;
    }

    function updateRoutePager(start, end, total, totalPages) {
      document.getElementById("route-page-status").textContent = `${start}-${end} of ${total}`;
      document.getElementById("prev-routes").disabled = routePage <= 1;
      document.getElementById("next-routes").disabled = routePage >= totalPages || total === 0;
    }

    function renderRows() {
      const tbody = document.getElementById("route-rows");
      if (!routes.length) {
        const message = searchError
          ? `Search failed: ${searchError}`
          : hasSearchedRoutes
            ? `No ${searchScopeLabel()} found.`
            : `Search routes to load ${searchScopeLabel()}.`;
        tbody.innerHTML = `<tr><td colspan="8" class="route-sub empty-route-message">${escapeHtml(message)}</td></tr>`;
        routePage = 1;
        updateRoutePager(0, 0, 0, 1);
        return;
      }
      const totalPages = Math.max(1, Math.ceil(routes.length / ROUTES_PER_PAGE));
      routePage = Math.min(Math.max(1, routePage), totalPages);
      const startIndex = (routePage - 1) * ROUTES_PER_PAGE;
      const visibleRoutes = routes.slice(startIndex, startIndex + ROUTES_PER_PAGE);
      tbody.innerHTML = visibleRoutes.map((route) => `
        <tr class="${route.index === selectedRouteIndex ? "selected" : ""}" data-index="${route.index}" aria-disabled="${route.selectable === false}">
          <td class="mono" data-label="#">${escapeHtml(route.index)}</td>
          <td class="num profit" data-label="Profit / hr">${profitCompareCell(route)}</td>
          <td class="num profit" data-label="Profit / trip">${escapeHtml(route.profitTrip || "-")}</td>
          <td class="cargo-legs" data-label="Cargo">
            ${cargoCellHtml(route)}
            ${route.selectable === false ? '<div class="route-sub">commodity name unknown</div>' : ""}
          </td>
          <td data-label="Station 1">
            <div class="route-main">${stationHtml(route.buySystem, route.buyStation)}</div>
            <div class="route-sub mono">${escapeHtml(route.buySystem)} / ${escapeHtml(route.buyStationDistance)}${route.buyManualLanding ? " / manual landing" : ""}${route.buyAway == null ? "" : ` / ${escapeHtml(route.buyAway)} Ly away`}</div>
          </td>
          <td data-label="Station 2">
            <div class="route-main">${stationHtml(route.sellSystem, route.sellStation)}</div>
            <div class="route-sub mono">${escapeHtml(route.sellSystem)} / ${escapeHtml(route.sellStationDistance)}${route.sellManualLanding ? " / manual landing" : ""}${route.sellAway == null ? "" : ` / ${escapeHtml(route.sellAway)} Ly away`}</div>
          </td>
          <td class="num" data-label="Distance">${escapeHtml(route.distanceFromSystem)}</td>
          <td class="num" data-label="Route">${escapeHtml(route.routeDistance)}${route.routeJumps == null ? "" : ` / ${escapeHtml(route.routeJumps)} jumps`}</td>
        </tr>
      `).join("");
      updateRoutePager(startIndex + 1, startIndex + visibleRoutes.length, routes.length, totalPages);
      requestStationTypes(visibleRoutes);
      requestCarrierNames(visibleRoutes.flatMap((route) => [route.buyStation, route.sellStation]));
    }

    function renderSelected() {
      const route = routeByIndex(selectedRouteIndex);
      const startButton = document.getElementById("start-haul");
      const destinationButton = document.getElementById("set-destination");
      const trackButton = document.getElementById("track-haul");
      if (!route) {
        document.getElementById("selected-title").textContent = "Select a route before starting.";
        document.getElementById("command-preview").textContent = "";
        updateTravelTarget(null, { force: true });
        startButton.disabled = true;
        destinationButton.disabled = true;
        trackButton.disabled = true;
        return;
      }
      startButton.disabled = clientRole !== "active_operator";
      destinationButton.disabled = clientRole !== "active_operator";
      trackButton.disabled = clientRole !== "active_operator" || Boolean(currentRoutine.routine_active);
      document.getElementById("selected-title").innerHTML =
        `${escapeHtml(route.buySystem)} (${stationHtml(route.buySystem, route.buyStation)}) -> ${escapeHtml(route.sellSystem)} (${stationHtml(route.sellSystem, route.sellStation)})`;
      updateTravelTarget(route);
      updateCommandPreview();
    }

    function updateTravelTarget(route, options = {}) {
      if (travelTargetDirty && !options.force) {
        return;
      }
      document.getElementById("travel-system").value = route ? route.buySystem || "" : "";
      document.getElementById("travel-station").value = route ? route.buyStation || "" : "";
    }

    // The travel target defaults to the route's first station, so it inherits that station's surface flag.
    function travelTargetManualLanding(system, station) {
      const route = routeByIndex(selectedRouteIndex);
      if (!route || !station) {
        return false;
      }
      const matches = (left, right) => String(left || "").toLowerCase() === String(right || "").toLowerCase();
      if (matches(system, route.buySystem) && matches(station, route.buyStation)) {
        return route.buyManualLanding;
      }
      return matches(system, route.sellSystem) && matches(station, route.sellStation) ? route.sellManualLanding : false;
    }

    function selectedHaulParams() {
      const route = routeByIndex(selectedRouteIndex);
      if (!route) {
        return {};
      }
      const settle = document.getElementById("galaxy-settle").value || WEB_DEFAULTS.galaxyMapSettle;
      const timeout = document.getElementById("dock-timeout").value || WEB_DEFAULTS.dockTimeout;
      return {
        station_1_buying: route.commodity || "",
        station_1: route.buyStation || "",
        station_1_system: route.buySystem || "",
        station_1_manual_landing: route.buyManualLanding ? "true" : "false",
        station_2_buying: route.targetCommodity || "",
        station_2: route.sellStation || "",
        station_2_system: route.sellSystem || "",
        station_2_manual_landing: route.sellManualLanding ? "true" : "false",
        route_profit_per_trip: route.profitTrip !== "-" ? route.profitTrip : "",
        galaxy_map_settle: settle,
        dock_timeout: timeout
      };
    }

    function galmapSettleTime() {
      const fallback = Number(WEB_DEFAULTS.galaxyMapSettle || 0);
      const value = Number(document.getElementById("galaxy-settle").value || WEB_DEFAULTS.galaxyMapSettle);
      return Number.isFinite(value) ? value : fallback;
    }

    function updateCommandPreview() {
      const params = selectedHaulParams();
      document.getElementById("command-preview").textContent =
        "command.dispatch_haul_loop\n" +
        Object.entries(params).map(([key, value]) => `  ${key}=${value}`).join("\n");
    }

    function applyHydratePayload(payload) {
      const ship = payload.ship || {};
      const haulSession = payload.haul_session || {};
      if (historyCompletedRuns !== haulSession.completed_runs) {
        historyCompletedRuns = haulSession.completed_runs;
        refreshHaulHistory();
      }
      const routine = payload.routine || {};
      const activity = payload.activity_log || {};
      const serverStatus = payload.server_status || {};
      if (Object.hasOwn(payload, "route_recommendations")) {
        routeRecommendations = payload.route_recommendations;
        recommendationMessage = "";
      }
      currentRoutine = routine;
      haulTracking = Boolean(haulSession.tracking && haulSession.active);
      setText("status-runtime", serverStatus.runtime_platform || WEB_CONFIG.runtimePlatform || "-");
      setText("status-journal", serverStatus.journal_source_status || WEB_CONFIG.journalStatus || "-");
      setText("status-input-target", serverStatus.input_target_summary || WEB_CONFIG.inputTargetSummary || "-");
      setText("status-version", serverVersionLabel(serverStatus.server_version, serverStatus.server_commit));
      setText("session-target", serverStatus.input_target_summary || WEB_CONFIG.inputTargetSummary || "-");
      document.getElementById("summary-current").textContent = ship.system || "-";
      document.getElementById("summary-home").textContent = payload.home_system || "-";
      document.getElementById("summary-destination").textContent = ship.destination_system || "-";
      document.getElementById("summary-cargo").textContent =
        `${ship.cargo_count || 0} / ${ship.cargo_capacity || 0} t`;
      document.getElementById("summary-runs").textContent = haulSession.completed_runs || 0;
      if (ship.system) {
        hydratedCurrentSystem = ship.system;
        document.getElementById("origin").placeholder = hydratedCurrentSystem;
      }
      window.EDCR_HAUL = window.EDCR_HAUL || {};
      window.EDCR_HAUL.shipState = {
        system: ship.system || "",
        supercharge_multiplier: ship.supercharge_multiplier || null,
        max_jump_range_ly: ship.max_jump_range_ly || null,
      };
      window.dispatchEvent(new CustomEvent("edcr:ship-state", { detail: window.EDCR_HAUL.shipState }));
      window.EDCR_HAUL.lastHydrate = payload;
      window.dispatchEvent(new CustomEvent("edcr:hydrate", { detail: payload }));
      if (ship.cargo_capacity) {
        WEB_DEFAULTS.cargoCapacity = String(ship.cargo_capacity);
        document.getElementById("capacity").placeholder = String(ship.cargo_capacity);
      }
      // Only a route change from the server moves the selection: repeat hydrates must not undo the operator's
      // row or page choice, or re-render rows under a tap between mousedown and mouseup.
      const hydratedApiRoute = payload.selected_trade_route || payload.running_trade_route;
      const hydratedRouteKey = hydratedApiRoute ? routeKey(routeFromApi(hydratedApiRoute, 0)) : "";
      if (hydratedRouteKey !== lastHydratedRouteKey) {
        lastHydratedRouteKey = hydratedRouteKey;
        if (mergeHydratedRoute(hydratedApiRoute)) {
          renderRows();
          renderSelected();
        }
      }
      importLinkedRoute();
      document.getElementById("summary-profit").textContent = formatCredits(sessionProfit(haulSession));
      updateRoutinePanel(routine, haulSession, ship);
      updateOperatorState();
      activityEntries.clear();
      (activity.entries || []).forEach(addActivityEntry);
      renderActivityLog();
    }

    document.getElementById("recommendation-rows").addEventListener("click", actOnRecommendation);
    // Reuse nav.js and hub-status.js link state; no additional polling requests or peer traffic.
    const recommendationLinkObserver = new MutationObserver(renderRecommendations);
    for (const id of ["node-picker", "hub-chip"]) {
      const element = document.getElementById(id);
      if (element) recommendationLinkObserver.observe(element, { attributes: true, attributeFilter: ["data-state", "hidden"] });
    }
    window.setInterval(renderRecommendations, 30000);

    document.getElementById("route-rows").addEventListener("click", (event) => {
      const row = event.target.closest("tr[data-index]");
      if (!row || searchBusy || !routeByIndex(Number(row.dataset.index))) {
        return;
      }
      selectedRouteIndex = Number(row.dataset.index);
      renderRows();
      renderSelected();
      persistSelectedRoute(routeByIndex(selectedRouteIndex));
    });

    document.getElementById("copy-route").addEventListener("click", copySelectedRoute);
    document.getElementById("import-route").addEventListener("click", importPastedRoute);

    document.getElementById("search-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      if (searchBusy) return;
      if (!accessToken || clientRole !== "active_operator") {
        setResultCount("Operator connection and token required");
        return;
      }
      let selected = routeByIndex(selectedRouteIndex);
      searchBusy = true;
      searchSummary = "";
      document.querySelector("#search-form .btn.primary").disabled = true;
      document.getElementById("route-rows").inert = true;
      setResultCount(`Searching ${searchScopeLabel()}...`);
      const url = new URL("/api/eddn-routes", window.location.origin);
      const fields = {
        system: "origin", max_route_ly: "route-distance", capacity: "capacity",
        max_station_distance_ls: "station-distance", min_supply: "min-supply",
        surface: "surface-stations", max_age_hours: "max-age"
      };
      url.searchParams.set("view", "global");
      for (const [key, id] of Object.entries(fields)) {
        const value = document.getElementById(id).value.trim();
        url.searchParams.set(key, key === "max_route_ly" ? value || recommendationRouteLimit() : value);
      }
      window.EDCRNode.addTo(url.searchParams);
      url.searchParams.set(AUTH_QUERY_PARAMETER_NAME, accessToken);
      try {
        const response = await fetch(url, { method: "GET" });
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || `HTTP ${response.status}`);
        selected = routeByIndex(selectedRouteIndex);
        routes = (result.routes || []).map(routeFromEddn);
        searchError = "";
        const leftOut = marketsLeftOutLabel(result);
        searchSummary = `Found ${routes.length} EDDN routes, from ${result.markets_considered || 0} markets${result.hub ? ` via hub ${result.hub}` : ""}${leftOut ? `; ${leftOut}` : ""}`;
        appendActivity(`Route search returned ${routes.length} result(s).`, "Search", "success");
      } catch (error) {
        selected = routeByIndex(selectedRouteIndex);
        routes = [];
        searchError = error.message;
        searchSummary = `Search failed: ${error.message}`;
        appendActivity(error.message, "Search", "warning");
      } finally {
        hasSearchedRoutes = true;
        routePage = 1;
        // Searching never changes the node's selected route, including when it is absent from results.
        const match = selected && routes.find((route) => route.selectable && routeKey(route) === routeKey(selected));
        selectedRouteOutsideResults = selected;
        selectedRouteIndex = match ? match.index : selected ? -1 : 0;
        searchBusy = false;
        document.getElementById("route-rows").inert = false;
        renderRows();
        renderSelected();
        updateOperatorState();
        setResultCount(searchSummary);
      }
    });

    document.getElementById("reset-search").addEventListener("click", () => {
      applySearchDefaults();
    });

    document.getElementById("route-distance-preset").addEventListener("change", (event) => {
      const value = event.target.value;
      if (value) {
        document.getElementById("route-distance").value = value;
        event.target.value = "";
      }
    });

    document.getElementById("prev-routes").addEventListener("click", () => {
      routePage = Math.max(1, routePage - 1);
      renderRows();
    });

    document.getElementById("next-routes").addEventListener("click", () => {
      const totalPages = Math.max(1, Math.ceil(routes.length / ROUTES_PER_PAGE));
      routePage = Math.min(totalPages, routePage + 1);
      renderRows();
    });

    document.getElementById("set-destination").addEventListener("click", () => {
      const route = routeByIndex(selectedRouteIndex);
      if (!route) {
        appendActivity("Select a route before setting destination.", "Nav", "warning");
        return;
      }
      if (!accessToken) {
        appendActivity("Enter and save an access token to set destination.", "Nav", "warning");
        return;
      }
      if (clientRole !== "active_operator") {
        appendActivity("Connect to the backend before setting destination.", "Nav", "warning");
        return;
      }
      const destination = route.buySystem || "";
      if (!destination) {
        appendActivity("Selected route is missing a Station 1 system.", "Nav", "warning");
        return;
      }
      sendCommand("command.dispatch_destination", {
        destination,
        galaxy_map_settle: galmapSettleTime(),
        skip_delay: false,
        raw_command: `web set destination ${destination}`
      })
        .then(() => {
          appendActivity(`Destination set for ${destination}.`, "Nav", "success");
        })
        .catch((error) => {
          appendActivity(error.message, "Nav", "warning");
        });
    });

    document.getElementById("travel-from-selected").addEventListener("click", () => {
      const route = routeByIndex(selectedRouteIndex);
      if (!route) {
        appendActivity("Select a route before loading travel target.", "Travel", "warning");
        return;
      }
      travelTargetDirty = false;
      updateTravelTarget(route, { force: true });
    });

    ["travel-system", "travel-station"].forEach((id) => {
      document.getElementById(id).addEventListener("input", () => {
        travelTargetDirty = true;
      });
    });

    document.getElementById("clear-travel-target").addEventListener("click", () => {
      travelTargetDirty = true;
      document.getElementById("travel-system").value = "";
      document.getElementById("travel-station").value = "";
    });

    document.getElementById("start-travel").addEventListener("click", () => {
      const system = document.getElementById("travel-system").value.trim();
      const station = document.getElementById("travel-station").value.trim();
      if (!system) {
        appendActivity("Enter a target system before starting travel.", "Travel", "warning");
        return;
      }
      if (!accessToken) {
        appendActivity("Enter and save an access token to start travel.", "Travel", "warning");
        return;
      }
      if (clientRole !== "active_operator") {
        appendActivity("Connect to the backend before starting travel.", "Travel", "warning");
        return;
      }
      sendCommand("command.dispatch_travel", {
        system,
        station,
        manual_landing: travelTargetManualLanding(system, station),
        raw_command: station ? `web travel ${system} / ${station}` : `web travel ${system}`
      })
        .then(() => {
          appendActivity(station ? `Travel accepted for ${station}.` : `Travel accepted for ${system}.`, "Travel", "success");
        })
        .catch((error) => {
          appendActivity(error.message, "Travel", "warning");
        });
    });

    // Track only sends the same dispatch with mode "track": the backend starts stats and runs no routine.
    function startSelectedHaul(track) {
      const route = routeByIndex(selectedRouteIndex);
      if (!route) {
        appendActivity("Select a route before starting haul.", "Haul", "warning");
        return;
      }
      if (!accessToken) {
        appendActivity("Enter and save an access token to start haul.", "Haul", "warning");
        return;
      }
      if (clientRole !== "active_operator") {
        appendActivity("Connect to the backend before starting haul.", "Haul", "warning");
        return;
      }
      const params = track ? { ...selectedHaulParams(), mode: "track" } : selectedHaulParams();
      sendCommand("command.dispatch_haul_loop", {
        params,
        raw_command: `web haul ${track ? "track" : "start"} ${route.buyStation} -> ${route.sellStation}`,
        trade_route: tradeRoutePayload(route)
      })
        .then(() => {
          appendActivity(track ? "Haul tracking accepted by backend." : "Two-way haul accepted by backend.", "Haul", "success");
        })
        .catch((error) => {
          appendActivity(error.message, "Haul", "warning");
        });
    }

    document.getElementById("start-haul").addEventListener("click", () => startSelectedHaul(false));
    document.getElementById("track-haul").addEventListener("click", () => startSelectedHaul(true));

    function requestRoutineStop(mode) {
      if (!accessToken) {
        appendActivity("Enter and save an access token to control the active routine.", "Haul", "warning");
        return;
      }
      if (clientRole !== "active_operator") {
        appendActivity("Connect to the backend before stopping routines.", "Haul", "warning");
        return;
      }
      if (!currentRoutine.routine_active && !haulTracking) {
        appendActivity("No active routine to stop.", "Haul", "warning");
        return;
      }
      sendCommand("command.cancel_active_routine", { mode })
        .then(() => {
          appendActivity(mode === "after_run" ? "Stop after run requested." : "Immediate stop requested.", "Haul", "warning");
        })
        .catch((error) => {
          appendActivity(error.message, "Haul", "warning");
        });
    }

    function requestHaulPauseCommand(rawInput, successMessage) {
      if (!accessToken) {
        appendActivity("Enter and save an access token to control the active haul.", "Haul", "warning");
        return;
      }
      if (clientRole !== "active_operator") {
        appendActivity("Connect to the backend before controlling haul pause.", "Haul", "warning");
        return;
      }
      if (!currentRoutine.routine_active || currentRoutine.active_routine_name !== "haul") {
        appendActivity("No active haul to control.", "Haul", "warning");
        return;
      }
      sendCommand("command.submit_input", {
        raw_input: rawInput,
        skip_delay: true
      })
        .then(() => {
          appendActivity(successMessage, "Haul", "warning");
        })
        .catch((error) => {
          appendActivity(error.message, "Haul", "warning");
        });
    }

    function requestInstantToggle() {
      if (!accessToken) {
        appendActivity("Enter and save an access token to change instant mode.", "Session", "warning");
        return;
      }
      if (clientRole !== "active_operator") {
        appendActivity("Connect to the backend before changing instant mode.", "Session", "warning");
        return;
      }
      const nextMode = currentRoutine.instant_mode ? "off" : "on";
      sendCommand("command.submit_input", {
        raw_input: `instant ${nextMode}`,
        skip_delay: true
      })
        .then(() => {
          appendActivity(`Instant mode ${nextMode} requested.`, "Session", "success");
        })
        .catch((error) => {
          appendActivity(error.message, "Session", "warning");
        });
    }

    function submitHaulStatsCommand(rawInput, successMessage) {
      if (!accessToken) {
        appendActivity("Enter and save an access token to update haul stats.", "Haul", "warning");
        return;
      }
      if (clientRole !== "active_operator") {
        appendActivity("Connect to the backend before updating haul stats.", "Haul", "warning");
        return;
      }
      if (rawInput === "stop" && currentRoutine.routine_active) {
        appendActivity("Stop the active routine before stopping haul stats.", "Haul", "warning");
        return;
      }
      sendCommand("command.submit_input", {
        raw_input: rawInput,
        skip_delay: true
      })
        .then(() => {
          appendActivity(successMessage, "Haul", "success");
        })
        .catch((error) => {
          appendActivity(error.message, "Haul", "warning");
        });
    }

    document.getElementById("stop-after-run").addEventListener("click", () => {
      requestRoutineStop("after_run");
    });

    document.getElementById("stop-now").addEventListener("click", () => {
      requestRoutineStop("now");
    });

    document.getElementById("pause-haul").addEventListener("click", () => {
      requestHaulPauseCommand("pause", "Haul pause requested.");
    });

    document.getElementById("resume-haul").addEventListener("click", () => {
      requestHaulPauseCommand("resume", "Haul resume requested.");
    });

    document.getElementById("instant-toggle").addEventListener("click", requestInstantToggle);
    document.getElementById("night-toggle").addEventListener("click", toggleNightMode);
    loadNightMode();
    // "Muted now" follows the server clock.
    window.setInterval(loadNightMode, 60000);
    document.getElementById("clear-haul-stats").addEventListener("click", () => {
      submitHaulStatsCommand("new_session", "Clear haul stats requested.");
    });
    document.getElementById("stop-haul-stats").addEventListener("click", () => {
      submitHaulStatsCommand("stop", "Stop haul stats requested.");
    });

    document.getElementById("galaxy-settle").addEventListener("input", updateCommandPreview);
    document.getElementById("dock-timeout").addEventListener("input", updateCommandPreview);
    document.getElementById("save-token").addEventListener("click", saveAccessToken);
    document.getElementById("reconnect-websocket").addEventListener("click", reconnectNow);
    document.getElementById("connection-reconnect").addEventListener("click", reconnectNow);
    document.getElementById("connect-token-prompt").addEventListener("click", submitAccessTokenPrompt);
    document.getElementById("cancel-token-prompt").addEventListener("click", closeAccessTokenPrompt);
    document.getElementById("prompt-access-token").addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        submitAccessTokenPrompt();
      }
    });
    document.getElementById("access-token").addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        saveAccessToken();
      }
    });

    document.querySelectorAll("[data-history-window]").forEach((button) => {
      button.addEventListener("click", () => {
        historyWindow = button.dataset.historyWindow;
        try { window.localStorage.setItem(HISTORY_WINDOW_KEY, historyWindow); } catch (_) {}
        refreshHaulHistory();
      });
    });
    [["history-node", HISTORY_NODE_KEY], ["history-ship", HISTORY_SHIP_KEY]].forEach(([id, key]) => {
      document.getElementById(id).addEventListener("change", (event) => {
        if (id === "history-node") historyNode = event.target.value; else historyShip = event.target.value;
        try { window.localStorage.setItem(key, event.target.value); } catch (_) {}
        refreshHaulHistory();
      });
    });
    refreshHaulHistory();
    applyWebConfigLabels();
    applySearchDefaults();
    applyHaulDefaults();
    renderRows();
    renderSelected();
    renderActivityLog();
    connectWebsocket();

    const eddnStatus = window.EDCREddnStatus.create({ accessToken: () => accessToken });
    const refreshEddnStatus = () => eddnStatus.refresh().catch(() => {});
    refreshEddnStatus();
    window.setInterval(refreshEddnStatus, 10000);
