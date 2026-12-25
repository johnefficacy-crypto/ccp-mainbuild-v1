export function formatPct(value) {
  return `${Math.round(Number(value) || 0)}%`;
}

export function formatTimeSeconds(seconds) {
  const s = Number(seconds) || 0;
  const m = Math.floor(s / 60);
  const r = Math.floor(s % 60);
  return `${m}m ${r}s`;
}

// 0 means the attempt has no recorded time, not that it took no time.
export function formatTimeUsed(seconds) {
  return Number(seconds) > 0 ? formatTimeSeconds(seconds) : '—';
}
