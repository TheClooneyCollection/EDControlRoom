// Shared EDDN status and opt-in control. These reads belong to the serving hub, not the picked ship.
(() => {
  function create({ accessToken }) {
    const banner = document.getElementById("eddn-banner");
    const message = document.getElementById("eddn-message");
    const button = document.getElementById("eddn-enable");
    const errorText = document.getElementById("eddn-error");
    const database = document.getElementById("eddn-database");
    let databasePending = false;
    let pending = false;
    let revision = 0;

    function requestUrl(path) {
      const url = new URL(path, window.location.origin);
      const token = accessToken();
      if (token) url.searchParams.set((window.EDCR_WEB_CONFIG || {}).authQueryParameterName || "access_token", token);
      return url;
    }

    async function checkResponse(response) {
      if (!response.ok) {
        const status = await response.json().catch(() => ({}));
        throw new Error(status?.message || status?.detail || `HTTP ${response.status}`);
      }
      return response;
    }

    async function request(path, method) {
      const response = await checkResponse(await fetch(requestUrl(path), { method }));
      const status = await response.json();
      return status;
    }

    function render(status) {
      if (database) database.hidden = status.database_io !== true;
      banner.hidden = Boolean(status.listener);
      const hasData = Number(status.store?.markets || 0) > 0;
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
    if (database) {
      const exportButton = document.getElementById("eddn-export");
      const services = document.getElementById("eddn-export-services");
      const importButton = document.getElementById("eddn-import");
      const fileInput = document.getElementById("eddn-import-file");
      const confirmation = document.getElementById("eddn-import-confirm");
      const fileName = document.getElementById("eddn-import-name");
      const mergeButton = document.getElementById("eddn-import-merge");
      const cancelButton = document.getElementById("eddn-import-cancel");
      const result = document.getElementById("eddn-database-result");
      const databaseError = document.getElementById("eddn-database-error");
      let selectedFile = null;
      let stopTimer = () => {};

      const megabytes = bytes => (bytes / 1048576).toFixed(1);

      function startTimer(label) {
        stopTimer();
        const started = Date.now();
        const tick = () => {
          const seconds = Math.floor((Date.now() - started) / 1000);
          result.textContent = `${label} ${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
        };
        tick();
        const id = setInterval(tick, 1000);
        stopTimer = () => { clearInterval(id); stopTimer = () => {}; };
      }

      async function readDownload(response) {
        const total = Number(response.headers.get("Content-Length")) || 0;
        const reader = response.body.getReader();
        const chunks = [];
        let received = 0;
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          chunks.push(value);
          received += value.length;
          result.textContent = `Downloading ${megabytes(received)}${total ? ` / ${megabytes(total)}` : ""} MB`;
        }
        return new Blob(chunks, { type: "application/gzip" });
      }

      function upload(url, file) {
        return new Promise((resolve, reject) => {
          const xhr = new XMLHttpRequest();
          xhr.open("POST", url.toString());
          xhr.setRequestHeader("Content-Type", "application/gzip");
          xhr.upload.onprogress = (event) => {
            if (!event.lengthComputable) return;
            const percent = Math.floor(event.loaded / event.total * 100);
            result.textContent = `Uploading ${percent}% (${megabytes(event.loaded)} / ${megabytes(event.total)} MB)`;
          };
          xhr.upload.onload = () => startTimer("Merging...");
          xhr.onerror = () => reject(new Error("network error"));
          xhr.onabort = () => reject(new Error("upload aborted"));
          xhr.onload = () => {
            let body = {};
            try { body = JSON.parse(xhr.responseText); } catch (error) { /* plain text error */ }
            if (xhr.status < 200 || xhr.status >= 300) {
              reject(new Error(body?.message || body?.detail || `HTTP ${xhr.status}`));
            } else {
              resolve(body);
            }
          };
          result.textContent = "Uploading 0%";
          xhr.send(file);
        });
      }

      function busy(operation) {
        databasePending = Boolean(operation);
        for (const control of [exportButton, services, importButton, fileInput, mergeButton, cancelButton]) {
          control.disabled = databasePending;
        }
        exportButton.textContent = operation === "export" ? "Exporting…" : "Export";
        importButton.textContent = operation === "import" ? "Importing…" : "Import";
      }

      function clearMessage() {
        result.textContent = "";
        databaseError.textContent = "";
        databaseError.hidden = true;
      }

      function showError(operation, error) {
        databaseError.textContent = `Could not ${operation}: ${error.message}`;
        databaseError.hidden = false;
      }

      exportButton.addEventListener("click", async () => {
        if (databasePending || database.hidden) return;
        busy("export");
        clearMessage();
        try {
          startTimer("Preparing file...");
          const response = await checkResponse(await fetch(
            requestUrl(`/api/eddn-export?services=${services.checked ? "1" : "0"}`), { method: "GET" }));
          stopTimer();
          const blob = await readDownload(response);
          const disposition = response.headers.get("Content-Disposition") || "";
          const filename = /filename="?([^";]+)"?/i.exec(disposition);
          const url = URL.createObjectURL(blob);
          const link = document.createElement("a");
          link.href = url;
          link.download = filename ? filename[1] : "markets.sqlite3.gz";
          document.body.appendChild(link);
          link.click();
          link.remove();
          setTimeout(() => URL.revokeObjectURL(url), 0);
          result.textContent = `Exported ${link.download}`;
        } catch (error) {
          result.textContent = "";
          showError("export market database", error);
        } finally {
          stopTimer();
          busy("");
        }
      });

      importButton.addEventListener("click", () => {
        if (databasePending || database.hidden) return;
        fileInput.click();
      });
      fileInput.addEventListener("change", () => {
        if (databasePending || database.hidden) return;
        selectedFile = fileInput.files[0] || null;
        fileInput.value = "";
        confirmation.hidden = !selectedFile;
        fileName.textContent = selectedFile ? selectedFile.name : "";
        clearMessage();
      });
      cancelButton.addEventListener("click", () => {
        if (databasePending) return;
        selectedFile = null;
        confirmation.hidden = true;
      });
      mergeButton.addEventListener("click", async () => {
        if (databasePending || database.hidden || !selectedFile) return;
        busy("import");
        clearMessage();
        try {
          const summary = await upload(requestUrl("/api/eddn-import"), selectedFile);
          const counts = summary.imported;
          result.textContent = `Imported ${counts.markets} markets, ${counts.prices} prices, ${counts.systems} systems, ${counts.stations} stations, ${counts.carriers} carriers, ${counts.services} station services. Skipped too old: ${summary.skipped_old}. Backup: ${summary.backup}. Duration: ${summary.duration_s.toFixed(1)} s.`;
          selectedFile = null;
          confirmation.hidden = true;
        } catch (error) {
          result.textContent = "";
          showError("import market database", error);
          return;
        } finally {
          stopTimer();
          busy("");
        }
        try {
          await refresh();
        } catch (error) {
          showError("refresh EDDN status after import", error);
        }
      });
    }
    return { refresh };
  }
  window.EDCREddnStatus = { create };
})();
