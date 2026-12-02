export function formatCredits(value) {
  const amount = Number(value || 0);
  return `${amount.toLocaleString()} CR`;
}

export function formatCompactCredits(value) {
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

export function roleLabel(role) {
  return String(role || "observer").replace(/_/g, " ");
}

export function serverVersionLabel(version, commit) {
  if (!version) {
    return "-";
  }
  return commit ? `${version} (${commit})` : version;
}

export function numberLabel(value) {
  return value == null ? "?" : Number(value).toLocaleString(undefined, { maximumFractionDigits: 1 });
}

export function ageLabel(seconds) {
  if (seconds == null) return "unknown";
  if (seconds < 3600) return `${Math.floor(seconds / 60)} min`;
  if (seconds < 172800) return `${Math.floor(seconds / 3600)} h`;
  return `${Math.floor(seconds / 86400)} d`;
}
