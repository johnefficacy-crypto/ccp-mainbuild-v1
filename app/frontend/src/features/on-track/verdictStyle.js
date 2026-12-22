// CUT-1: one visual language for the four on-track verdicts. Colour is never
// the only signal — every verdict always renders its text label and a shape.
export const VERDICT_STYLES = {
  on_track: {
    label: "On track",
    badge: "bg-emerald-50 text-emerald-800 border-emerald-300",
    dot: "bg-emerald-600",
    symbol: "✓",
  },
  close: {
    label: "Close",
    badge: "bg-amber-50 text-amber-900 border-amber-300",
    dot: "bg-amber-500",
    symbol: "≈",
  },
  behind: {
    label: "Behind",
    badge: "bg-rose-50 text-rose-800 border-rose-300",
    dot: "bg-rose-600",
    symbol: "!",
  },
  not_enough_data: {
    label: "Not enough data",
    badge: "bg-clay-50 text-clay-800 border-clay-300",
    dot: "bg-clay-500",
    symbol: "?",
  },
};

export function verdictStyle(status) {
  return VERDICT_STYLES[status] || VERDICT_STYLES.not_enough_data;
}

// The backend's next step opens with "<Label>: …"; the card already shows the
// label in its badge, so strip it there to avoid saying it twice.
export function stripLabel(text, label) {
  if (typeof text !== "string") return "";
  const prefix = `${label}: `;
  return text.startsWith(prefix) ? text.slice(prefix.length).replace(/^./, (c) => c.toUpperCase()) : text;
}

// "Behind: about 8 points below the last cutoff with 64 days left — take …"
// → "Behind: about 8 points below the last cutoff with 64 days left".
export function headline(text) {
  if (typeof text !== "string") return "";
  const cut = text.indexOf(" — ");
  return (cut >= 0 ? text.slice(0, cut) : text).replace(/\.$/, "");
}

export function fmtNum(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return Number.isInteger(n) ? String(n) : String(Math.round(n * 100) / 100);
}
