// Shared EDDN status and opt-in control. These reads belong to the serving hub, not the picked ship.
(() => {
  function create({ accessToken }) {
    const banner = document.getElementById("eddn-banner");
    const message = document.getElementById("eddn-message");
    const button = document.getElementById("eddn-enable");
    const errorText = document.getElementById("eddn-error");
    let pending = false;
    let revision = 0;

    async function request(path, method) {
      const url = new URL(path, window.location.origin);
      const token = accessToken();
      if (token) url.searchParams.set((window.EDCR_WEB_CONFIG || {}).authQueryParameterName || "access_token", token);
      const response = await fetch(url, { method });
      const status = await response.json();
      if (!response.ok) throw new Error(status.message || status.detail || `HTTP ${response.status}`);
      return status;
    }

    function render(status) {
      banner.hidden = Boolean(status.listener);
      const hasData = Number(status.store?.markets || 0) > 0 ||
        Boolean(status.snapshot && status.snapshot.mode !== "off");
      const location = status.hub ? ` on hub ${status.hub}` : "";
      message.textContent = `EDDN is off${location}. ` + (hasData
        ? "Snapshot only, no live updates. "
        : "Searching needs EDDN; no market data is available. ") +
        (status.hub ? "Enable it on the hub." : "Enable EDDN to receive live market updates.");
      banner.dataset.state = hasData ? "snapshot" : "empty";
      button.hidden = Boolean(status.hub) || Boolean(status.listener);
      window.dispatchEvent(new CustomEvent("edcr:eddn-status", { detail: status }));
    }

    async function refresh() {
      if (pending) return;
      const current = ++revision;
      try {
        const status = await request("/api/eddn-status", "GET");
        if (current === revision) render(status);
      } catch (error) {
        if (current === revision) {
          banner.hidden = false;
          button.hidden = true;
          message.textContent = `EDDN status unavailable: ${error.message}`;
        }
        throw error;
      }
    }

    button.addEventListener("click", async () => {
      if (pending || button.hidden) return;
      pending = true;
      ++revision;
      button.disabled = true;
      button.textContent = "Enabling EDDN…";
      errorText.textContent = "";
      try {
        render(await request("/api/eddn", "POST"));
      } catch (error) {
        banner.hidden = false;
        errorText.textContent = `Could not enable EDDN: ${error.message}`;
      } finally {
        pending = false;
        button.disabled = false;
        button.textContent = "Enable EDDN";
      }
    });
    return { refresh };
  }
  window.EDCREddnStatus = { create };
})();
