/**
 * ReorderList — the shared reorder primitive (IPL-h).
 *
 * Built from the English drills' parajumble list plus the planner board's
 * keyboard pattern. No dependency, no animation library:
 *   - mouse: native HTML5 drag and drop;
 *   - touch: tap one row, then another, to swap them (HTML5 drag does not
 *     fire from touch);
 *   - keyboard: Space or Enter picks a row up, the arrow keys move it, Space
 *     or Enter drops it, Escape puts it back; arrows without a grab move focus;
 *   - every change is announced through an `aria-live` region.
 *
 * Controlled: `order` is an array of item ids and `onChange` receives the next
 * array. A tenant validates its own record and falls back to MCQ when the
 * record is invalid; this component only reorders.
 */
import React, { useCallback, useEffect, useRef, useState } from "react";
import PropTypes from "prop-types";

import { moveItem, swapItems } from "./practiceSets";

const PREV = new Set(["ArrowUp", "ArrowLeft"]);
const NEXT = new Set(["ArrowDown", "ArrowRight"]);

export default function ReorderList({
  order,
  onChange,
  renderItem,
  itemName,
  describeItem,
  disabled = false,
  label = "Reorder",
  testIdPrefix = "ps-reorder",
}) {
  const [sel, setSel] = useState(null); // tap-swap selection (position)
  const [drag, setDrag] = useState({ from: null, over: null });
  const [grab, setGrab] = useState(null); // { id, origin: order at pick-up }
  const [announcement, setAnnouncement] = useState("");
  const rows = useRef({});
  const focusAfter = useRef(null);
  const n = order.length;
  const name = (id) => (itemName ? itemName(id) : String(id));

  // React moves keyed nodes on reorder, which can drop focus: put it back on
  // the row that moved.
  useEffect(() => {
    const id = focusAfter.current;
    focusAfter.current = null;
    if (id != null && rows.current[id]) rows.current[id].focus();
  }, [order]);

  useEffect(() => {
    if (disabled) {
      setSel(null);
      setGrab(null);
    }
  }, [disabled]);

  const commit = useCallback(
    (next, focusId, message) => {
      focusAfter.current = focusId;
      onChange(next);
      setAnnouncement(message);
    },
    [onChange],
  );

  const onTap = (pos) => {
    if (disabled) return;
    if (grab) {
      setGrab(null);
      return;
    }
    const id = order[pos];
    if (sel == null) {
      setSel(pos);
      setAnnouncement(`${name(id)} selected. Choose another part to swap with it.`);
    } else if (sel === pos) {
      setSel(null);
      setAnnouncement("Selection cleared.");
    } else {
      const other = order[sel];
      setSel(null);
      commit(swapItems(order, sel, pos), id, `Swapped ${name(other)} and ${name(id)}.`);
    }
  };

  const onKeyDown = (e, pos) => {
    if (disabled) return;
    const id = order[pos];
    if (e.key === " " || e.key === "Enter") {
      e.preventDefault();
      setSel(null);
      if (!grab) {
        setGrab({ id, origin: order });
        setAnnouncement(
          `${name(id)} picked up, position ${pos + 1} of ${n}. Arrow keys to move, Space to drop, Escape to cancel.`,
        );
      } else {
        setGrab(null);
        setAnnouncement(`${name(grab.id)} dropped at position ${order.indexOf(grab.id) + 1} of ${n}.`);
      }
      return;
    }
    if (e.key === "Escape" && grab) {
      e.preventDefault();
      const origin = grab.origin;
      setGrab(null);
      commit(origin, grab.id, "Move cancelled.");
      return;
    }
    const step = PREV.has(e.key) ? -1 : NEXT.has(e.key) ? 1 : 0;
    if (!step) return;
    e.preventDefault();
    const to = pos + step;
    if (to < 0 || to >= n) return;
    if (grab && grab.id === id) {
      commit(moveItem(order, pos, to), id, `${name(id)}, position ${to + 1} of ${n}.`);
    } else if (!grab) {
      const target = rows.current[order[to]];
      if (target) target.focus();
    }
  };

  const onDrop = (e, pos) => {
    e.preventDefault();
    const from = drag.from;
    setDrag({ from: null, over: null });
    if (disabled || from == null || from === pos) return;
    const id = order[from];
    commit(moveItem(order, from, pos), id, `Moved ${name(id)} to position ${pos + 1} of ${n}.`);
  };

  return (
    <div className="ps-reorder">
      <ol className="ps-reorder-list" aria-label={label} data-testid={`${testIdPrefix}-list`}>
        {order.map((id, pos) => {
          const state =
            grab?.id === id
              ? "grabbed"
              : sel === pos
                ? "selected"
                : drag.over === pos && drag.from !== pos
                  ? "over"
                  : drag.from === pos
                    ? "dragging"
                    : undefined;
          const description = describeItem ? `: ${describeItem(id)}` : "";
          return (
            <li key={id} className="ps-reorder-item">
              <div
                ref={(el) => {
                  rows.current[id] = el;
                }}
                role="button"
                tabIndex={disabled ? -1 : 0}
                draggable={!disabled}
                aria-disabled={disabled || undefined}
                aria-pressed={sel === pos || grab?.id === id}
                aria-label={`${name(id)}, position ${pos + 1} of ${n}${description}`}
                data-testid={`${testIdPrefix}-row-${pos}`}
                data-state={state}
                className="ps-reorder-row"
                onDragStart={(e) => {
                  if (disabled) return;
                  try {
                    e.dataTransfer.effectAllowed = "move";
                    e.dataTransfer.setData("text/plain", String(pos));
                  } catch (_) {
                    /* some browsers reject setData */
                  }
                  setDrag({ from: pos, over: null });
                }}
                onDragOver={(e) => {
                  e.preventDefault();
                  if (drag.over !== pos) setDrag((d) => ({ ...d, over: pos }));
                }}
                onDrop={(e) => onDrop(e, pos)}
                onDragEnd={() => setDrag({ from: null, over: null })}
                onClick={() => onTap(pos)}
                onKeyDown={(e) => onKeyDown(e, pos)}
              >
                <span className="ps-reorder-pos" aria-hidden="true">
                  {pos + 1}
                </span>
                <span className="ps-reorder-body">{renderItem(id)}</span>
                {!disabled && (
                  <span className="ps-reorder-grip" aria-hidden="true">
                    ⋮⋮
                  </span>
                )}
              </div>
            </li>
          );
        })}
      </ol>
      <p className="ps-sr-only" aria-live="polite" data-testid={`${testIdPrefix}-live`}>
        {announcement}
      </p>
    </div>
  );
}

ReorderList.propTypes = {
  order: PropTypes.arrayOf(PropTypes.string).isRequired,
  onChange: PropTypes.func.isRequired,
  renderItem: PropTypes.func.isRequired,
  itemName: PropTypes.func,
  describeItem: PropTypes.func,
  disabled: PropTypes.bool,
  label: PropTypes.string,
  testIdPrefix: PropTypes.string,
};
