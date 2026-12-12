/**
 * NOTES-3 — sanitiser for authored `svg_figure` blocks in topic notes.
 *
 * Its own DOMPurify instance and its own allowlist, mirroring the server-side
 * validator (app/backend/app/content/topic_note_validator.py SVG_TAGS /
 * SVG_ATTRS). It is deliberately separate from the question-text markdown /
 * KaTeX purifier in pages/study/mocks/components/questions/shared/markdown.js:
 * that allowlist is not widened, and this one shares no hooks with it.
 *
 * Dropped: every element outside SVG_TAGS (with its content), every attribute
 * outside SVG_ATTRS — so no event handlers, href / xlink:href, src or style —
 * and any `url(...)` value that is not a local `url(#id)` reference.
 */
import DOMPurify from "dompurify";

export const SVG_TAGS = Object.freeze([
  "svg", "g", "path", "line", "polyline", "polygon", "rect", "circle", "ellipse",
  "text", "tspan", "title", "desc", "defs", "marker",
]);

// The validator's list (lower-case) plus the camelCase spellings SVG uses.
export const SVG_ATTRS = Object.freeze([
  "xmlns", "viewbox", "viewBox", "width", "height", "x", "y", "x1", "y1", "x2", "y2",
  "cx", "cy", "r", "rx", "ry", "d", "points", "fill", "stroke", "stroke-width",
  "stroke-dasharray", "stroke-linecap", "stroke-linejoin", "opacity", "fill-opacity",
  "stroke-opacity", "transform", "font-size", "font-weight", "text-anchor",
  "dominant-baseline", "dx", "dy", "id", "class", "marker-end", "marker-start",
  "markerwidth", "markerWidth", "markerheight", "markerHeight", "refx", "refX",
  "refy", "refY", "orient", "role", "aria-label", "preserveaspectratio",
  "preserveAspectRatio",
]);

const LOCAL_URL = /^url\(#[A-Za-z][\w-]*\)$/;

let purifier = null;
function getPurifier() {
  if (purifier) return purifier;
  purifier = DOMPurify(typeof window !== "undefined" ? window : undefined);
  purifier.addHook("uponSanitizeAttribute", (_node, data) => {
    const value = String(data.attrValue || "");
    if (/url\(/i.test(value) && !LOCAL_URL.test(value.trim())) data.keepAttr = false;
  });
  return purifier;
}

/** Sanitised SVG markup, or "" when nothing safe is left. */
export function sanitizeSvg(svg) {
  if (typeof svg !== "string" || !svg.trim()) return "";
  const clean = getPurifier().sanitize(svg, {
    ALLOWED_TAGS: [...SVG_TAGS],
    ALLOWED_ATTR: [...SVG_ATTRS],
    ALLOW_DATA_ATTR: false,
    ALLOW_ARIA_ATTR: false,
    KEEP_CONTENT: false,
    FORBID_TAGS: ["style", "script", "foreignObject", "image", "use", "a"],
    FORBID_ATTR: ["style", "href", "xlink:href", "src"],
  });
  return /^\s*<svg[\s>]/i.test(clean) ? clean : "";
}
