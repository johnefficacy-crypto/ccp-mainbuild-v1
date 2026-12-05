/* Find a quoted clause among a page's text items (ELIG-UI-1 L2).
 *
 * Extracted PDF text breaks words and spacing differently from the quote
 * ("ex -servicemen"), so both sides are compared with whitespace and case
 * removed. Returns the indexes of the items the quote runs through, or [] —
 * highlighting is best effort and never blocks the page jump. */
function squash(text) {
  return String(text || "").replace(/\s+/g, "").toLowerCase();
}

export function matchQuote(items, quote) {
  const needle = squash(quote);
  if (!needle || !Array.isArray(items) || items.length === 0) return [];
  let haystack = "";
  const spans = [];
  items.forEach((item, index) => {
    const piece = squash(item && item.str);
    if (!piece) return;
    spans.push({ index, start: haystack.length, end: haystack.length + piece.length });
    haystack += piece;
  });
  const at = haystack.indexOf(needle);
  if (at === -1) return [];
  const end = at + needle.length;
  return spans.filter((s) => s.end > at && s.start < end).map((s) => s.index);
}

/** Viewport rectangles for the matched items. */
export function highlightRects(items, indexes, viewport, util) {
  return indexes.map((i) => {
    const item = items[i];
    const tx = util.transform(viewport.transform, item.transform);
    const height = Math.hypot(tx[2], tx[3]) || (item.height || 0) * viewport.scale;
    const width = (item.width || 0) * viewport.scale;
    return { left: tx[4], top: tx[5] - height, width, height: height * 1.15 };
  }).filter((r) => r.width > 0 && r.height > 0);
}
