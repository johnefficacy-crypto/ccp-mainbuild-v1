/**
 * Display helpers for the eligibility pack review screen (ELIG-3). The server
 * decides whether a quote is on a page; this only finds it again to highlight.
 */
const DASH = "[-\\u2010-\\u2015\\u2212]";
const SINGLE = "['\\u2018\\u2019\\u201a\\u201b\\u2032`\\u00b4]";
const DOUBLE = "[\"\\u201c\\u201d\\u201e\\u201f\\u2033\\u00ab\\u00bb]";

function tokenPattern(token) {
  return Array.from(token)
    .map((ch) => {
      if (/[-‐-―−]/.test(ch)) return DASH;
      if (/['‘’‚‛′`´]/.test(ch)) return SINGLE;
      if (/["“”„‟″«»]/.test(ch)) return DOUBLE;
      return ch.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    })
    .join("");
}

/**
 * Split `pageText` into `[{ text, hit }]` with the evidence quote marked.
 * Matching ignores case, whitespace runs and dash / quote variants. When the
 * quote cannot be located (it may run across a page break) nothing is marked.
 */
export function evidenceSegments(pageText, quote) {
  const text = String(pageText || "");
  const tokens = String(quote || "").trim().split(/\s+/).filter(Boolean);
  if (!text || tokens.length === 0) return [{ text, hit: false }];
  let match = null;
  try {
    match = new RegExp(tokens.map(tokenPattern).join("\\s+"), "i").exec(text);
  } catch {
    match = null;
  }
  if (!match) return [{ text, hit: false }];
  return [
    { text: text.slice(0, match.index), hit: false },
    { text: match[0], hit: true },
    { text: text.slice(match.index + match[0].length), hit: false },
  ].filter((s) => s.text.length > 0);
}

export const IMPORT_STATUS = {
  staged: { label: "Staged", tone: "pill-dusk" },
  awaiting_extraction: { label: "Awaiting extraction", tone: "pill-amber" },
  ready: { label: "Ready to commit", tone: "pill-sage" },
  committed: { label: "Committed", tone: "pill-sage" },
  failed: { label: "Failed", tone: "pill-clay" },
  superseded: { label: "Superseded", tone: "pill-dusk" },
};

export const REVIEW_MODE_LABEL = {
  single_operator: "single operator",
  two_person: "two-person",
};

export const SINGLE_OPERATOR_BANNER =
  "Verified by one operator; evidence quotes machine-checked on the cited pages.";

export function pagesLabel(start, end) {
  return end && end !== start ? `pp. ${start}–${end}` : `p. ${start}`;
}

/** Minimum reason length the review functions accept for a mode. */
export function minReasonLength(mode) {
  return mode === "single_operator" ? 20 : 8;
}
