/**
 * EvidencePin — pin the passage text that answers the question (IPL-5, P2).
 *
 * Renders one stimulus as plain text so a selection maps straight onto
 * `content_text` offsets (UTF-16 code units, the unit JavaScript strings and
 * the IPL-4 validator both count in). Select text, then "Pin selection": up to
 * three pins, each removable. Each pin is telemetry only (`onPin` → an
 * `evidence_pinned` event); pins are never scored. After a check the reviewed
 * spans (`reveal.spans`) are highlighted alongside the learner's pins; where
 * they overlap both marks show.
 */
import React, { useMemo, useRef, useState } from "react";
import PropTypes from "prop-types";

import { MAX_PINS } from "./interaction";

/** Offset of (node, offset) inside `root`, counted over its text. */
function textOffset(root, node, offset) {
  const range = document.createRange();
  range.setStart(root, 0);
  range.setEnd(node, offset);
  return range.toString().length;
}

/** The current selection as {start, end} inside `root`, or null. */
export function selectionWithin(root) {
  const sel = typeof window !== "undefined" && window.getSelection ? window.getSelection() : null;
  if (!root || !sel || sel.rangeCount === 0 || sel.isCollapsed) return null;
  const r = sel.getRangeAt(0);
  if (!root.contains(r.startContainer) || !root.contains(r.endContainer)) return null;
  let start = textOffset(root, r.startContainer, r.startOffset);
  let end = textOffset(root, r.endContainer, r.endOffset);
  if (start > end) [start, end] = [end, start];
  const text = root.textContent || "";
  while (start < end && /\s/.test(text[start])) start += 1; // trim edge whitespace
  while (end > start && /\s/.test(text[end - 1])) end -= 1;
  return start < end ? { start, end } : null;
}

/** Split `text` at every pin/span edge; each piece knows what covers it. */
function segments(text, pins, spans) {
  const cuts = new Set([0, text.length]);
  [...pins, ...spans].forEach((s) => {
    cuts.add(Math.max(0, Math.min(text.length, s.start)));
    cuts.add(Math.max(0, Math.min(text.length, s.end)));
  });
  const edges = [...cuts].sort((a, b) => a - b);
  const out = [];
  for (let i = 0; i < edges.length - 1; i += 1) {
    const a = edges[i];
    const b = edges[i + 1];
    if (a === b) continue;
    const pinned = pins.some((p) => p.start < b && p.end > a);
    const reviewed = spans.some((s) => s.start < b && s.end > a);
    out.push({ a, b, pinned, reviewed });
  }
  return out;
}

export default function EvidencePin({ qid, label, text, pins, onPin, onRemove, locked, reveal }) {
  const root = useRef(null);
  const [note, setNote] = useState("");
  const spans = useMemo(
    () => (reveal && Array.isArray(reveal.spans) ? reveal.spans.filter((s) => Number.isInteger(s?.start) && Number.isInteger(s?.end)) : []),
    [reveal],
  );
  const pieces = useMemo(() => segments(text, pins, spans), [text, pins, spans]);
  const full = pins.length >= MAX_PINS;

  const pin = () => {
    const s = selectionWithin(root.current);
    if (!s) {
      setNote("Select some passage text first.");
      return;
    }
    if (pins.some((p) => p.start === s.start && p.end === s.end)) {
      setNote("That text is already pinned.");
      return;
    }
    setNote("");
    onPin(s);
    window.getSelection()?.removeAllRanges();
  };

  return (
    <div className="ps-pin" data-testid={`ps-pin-${qid}`}>
      <div className="ps-pin-text" ref={root} data-testid={`ps-pin-text-${qid}`}>
        {pieces.map((p) => {
          const piece = text.slice(p.a, p.b);
          if (!p.pinned && !p.reviewed) return <React.Fragment key={p.a}>{piece}</React.Fragment>;
          const cls = `ps-pin-mark${p.pinned ? " ps-pin-mark--mine" : ""}${p.reviewed ? " ps-pin-mark--reviewed" : ""}`;
          return (
            <mark key={p.a} className={cls} data-pinned={p.pinned || undefined} data-reviewed={p.reviewed || undefined}>
              {piece}
            </mark>
          );
        })}
      </div>
      <div className="ps-pin-bar">
        <span className="ps-kicker">{label}</span>
        {!locked && (
          <button
            type="button"
            className="ps-btn ps-btn--sm"
            data-testid={`ps-pin-add-${qid}`}
            onMouseDown={(e) => e.preventDefault() /* keep the selection */}
            onClick={pin}
            disabled={full}
          >
            Pin selection
          </button>
        )}
        <span className="ps-hint ps-num" data-testid={`ps-pin-count-${qid}`}>
          {pins.length}/{MAX_PINS} pinned
        </span>
      </div>
      {!locked && full && <p className="ps-hint">Three pins is the limit. Remove one to pin something else.</p>}
      {note && (
        <p className="ps-hint" role="status">
          {note}
        </p>
      )}
      {pins.length > 0 && (
        <ul className="ps-pin-list" aria-label="Your pins">
          {pins.map((p, i) => (
            <li key={`${p.start}-${p.end}`} data-testid={`ps-pin-item-${qid}-${i}`}>
              <q>{text.slice(p.start, p.end)}</q>
              {!locked && (
                <button type="button" className="ps-link" aria-label={`Remove pin ${i + 1}`} onClick={() => onRemove(i)}>
                  Remove
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
      {spans.length > 0 && (
        <p className="ps-hint" data-testid={`ps-pin-reveal-${qid}`}>
          <mark className="ps-pin-mark ps-pin-mark--reviewed">Underlined</mark> text is the evidence the answer rests on
          {pins.length ? "; your pins are shaded." : "."}
        </p>
      )}
    </div>
  );
}

EvidencePin.propTypes = {
  qid: PropTypes.string.isRequired,
  label: PropTypes.string.isRequired,
  text: PropTypes.string.isRequired,
  pins: PropTypes.arrayOf(PropTypes.shape({ start: PropTypes.number, end: PropTypes.number })).isRequired,
  onPin: PropTypes.func.isRequired,
  onRemove: PropTypes.func.isRequired,
  locked: PropTypes.bool,
  reveal: PropTypes.shape({ spans: PropTypes.arrayOf(PropTypes.object) }),
};
