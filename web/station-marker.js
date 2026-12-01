(() => {
  // Keep in sync with SURFACE_TYPES in edcr/eddn/routes.py.
  const SURFACE_TYPES = new Set(["CraterOutpost", "CraterPort", "SurfaceStation", "OnFootSettlement"]);
  function surfaceMark(type, isSurface) {
    if (isSurface !== true && !SURFACE_TYPES.has(type)) return "";
    const escaped = String(type || "unknown").replace(/[&<>"']/g, (char) =>
      ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[char]);
    return `<span class="surface-mark" title="Surface station (${escaped})">🪐 </span>`;
  }
  window.EDCRStation = {surfaceMark};
})();
