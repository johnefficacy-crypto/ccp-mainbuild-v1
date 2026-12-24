/**
 * SequenceAnswer — the parajumble answer control (PLAYER-1), ported
 * from the retired English drill page (EnglishDrills.jsx `SequenceAnswer`,
 * EWP-SW-2-FIX1/FIX2) onto the shared ReorderList (IPL-h).
 *
 * The learner arranges the reviewed segments and saves the ARRANGEMENT; the
 * server resolves it to an option (a PYQ option's own order, or for an
 * authored item any accepted order) and grades it at Check. Nothing here
 * matches an order to an option or derives an option id.
 *
 * Saving: "Use this order", or focus leaving the control with an unsaved
 * order. A PYQ order no choice names comes back 422 `order_not_in_choices`;
 * the tenant records it as `refusedOrder` and this shows the note. An
 * authored item is never told an order is "not a choice" (SW2F2-e).
 */
import React, { useMemo, useState } from "react";
import PropTypes from "prop-types";

import MathRenderer from "../../../../pages/study/mocks/components/questions/shared/MathRenderer";
import { formatOptionLabel } from "../../../../pages/study/mocks/optionLabels";
import ReorderList from "../ReorderList";
import { REFUSED_ORDER_NOTE, initialArrangement } from "./sequenceOrder";

const same = (a, b) => Array.isArray(a) && Array.isArray(b) && a.join("\u0001") === b.join("\u0001");

/** A sequence record the control can render; anything else answers as MCQ. */
export function usableSequence(q) {
  const seq = q?.sequence;
  if (!seq || !Array.isArray(seq.segments) || seq.segments.length < 2) return false;
  const labels = seq.segments.map((s) => s?.label);
  if (labels.some((l) => typeof l !== "string" || !l)) return false;
  if (new Set(labels).size !== labels.length) return false;
  return seq.kind === "authored" || (!!seq.option_orders && typeof seq.option_orders === "object");
}

function optionLabel(options, optionId) {
  const ordered = [...(options || [])].sort((a, b) => (a?.display_order ?? 0) - (b?.display_order ?? 0));
  const pos = ordered.findIndex((o) => o.id === optionId);
  return pos < 0 ? "" : formatOptionLabel(ordered[pos], pos);
}

export default function SequenceAnswer({ qid, sequence, options, selectedOptionId, arrangement, refusedOrder, onArrange, locked }) {
  const seq = sequence;
  const orders = seq.option_orders || {};
  const textByLabel = useMemo(() => Object.fromEntries(seq.segments.map((s) => [s.label, s.text])), [seq]);
  const [order, setOrder] = useState(
    () => arrangement || (selectedOptionId && orders[selectedOptionId]) || initialArrangement(seq),
  );

  const authored = seq.kind === "authored";
  const saved = arrangement || (selectedOptionId ? orders[selectedOptionId] : null);
  const note = !authored && same(refusedOrder, order) ? REFUSED_ORDER_NOTE.pyq : "";
  const chosenIsThis = same(saved, order) && (authored || !!selectedOptionId);
  // A PYQ save names its option; an authored save names none before Check.
  const chosenLabel =
    !authored && chosenIsThis && same(orders[selectedOptionId], order) ? optionLabel(options, selectedOptionId) : "";
  const dirty = !same(saved, order) && !same(refusedOrder, order);
  const commit = () => {
    if (!locked) onArrange(order);
  };

  return (
    <div
      className="ps-seq"
      data-testid={`ps-seq-${qid}`}
      onBlur={(e) => {
        if (dirty && !locked && !e.currentTarget.contains(e.relatedTarget)) commit();
      }}
    >
      {seq.lead && <MathRenderer text={seq.lead} />}
      <div className="ps-kicker">
        {seq.segments.length} parts · drag, tap two rows to swap, or press Space and use the arrow keys
      </div>
      <ReorderList
        order={order}
        onChange={(next) => setOrder(next)}
        disabled={!!locked}
        label="Arrange the sentences"
        testIdPrefix={`ps-pj-${qid}`}
        itemName={(label) => `Part ${label}`}
        describeItem={(label) => textByLabel[label]}
        renderItem={(label) => (
          <>
            <span className="ps-pj-badge">{label}</span>
            <span className="ps-pj-text">{textByLabel[label]}</span>
          </>
        )}
      />
      {seq.tail && <MathRenderer text={seq.tail} />}
      <div className="ps-row">
        <span className="ps-kicker">Your sequence</span>
        <span className="ps-pj-code" data-testid={`ps-pj-code-${qid}`}>
          {order.join(" ")}
        </span>
        {!locked && (
          <button type="button" className="ps-btn ps-btn--primary" onClick={commit} data-testid={`ps-pj-use-${qid}`}>
            Use this order
          </button>
        )}
        {chosenIsThis && (
          <span className="ps-kicker" data-testid={`ps-pj-chosen-${qid}`}>
            {chosenLabel ? `Answer saved · option ${chosenLabel}` : "Answer saved"}
          </span>
        )}
      </div>
      {note && (
        <p className="ps-note ps-note--bad" role="status" data-testid={`ps-pj-note-${qid}`}>
          {note}
        </p>
      )}
    </div>
  );
}

SequenceAnswer.propTypes = {
  qid: PropTypes.string.isRequired,
  sequence: PropTypes.shape({
    kind: PropTypes.string,
    lead: PropTypes.string,
    tail: PropTypes.string,
    segments: PropTypes.arrayOf(PropTypes.shape({ label: PropTypes.string, text: PropTypes.string })).isRequired,
    option_orders: PropTypes.object,
  }).isRequired,
  options: PropTypes.arrayOf(PropTypes.object),
  selectedOptionId: PropTypes.string,
  arrangement: PropTypes.arrayOf(PropTypes.string),
  refusedOrder: PropTypes.arrayOf(PropTypes.string),
  onArrange: PropTypes.func.isRequired,
  locked: PropTypes.bool,
};
