/**
 * TrapInsightBlock — "Why this trap" under a checked verdict (TRAP-1).
 *
 * Renders the per-option trap insights a trap-drill check returns
 * (`result.trap_insights`: `[{ option_id, pattern_type, note }]`, keyed to the
 * frozen option ids the learner saw). The insights are frozen privately in the
 * attempt and arrive only with a check result, so nothing renders before one.
 * Any other check result carries no `trap_insights` and this renders nothing.
 */
import React from "react";
import PropTypes from "prop-types";

import { formatOptionLabel } from "../../../pages/study/mocks/optionLabels";

function byDisplayOrder(a, b) {
  const ad = a?.display_order;
  const bd = b?.display_order;
  if (ad == null && bd == null) return 0;
  if (ad == null) return 1;
  if (bd == null) return -1;
  return ad - bd;
}

export default function TrapInsightBlock({ insights, options, questionId }) {
  if (!Array.isArray(insights) || insights.length === 0) return null;
  const ordered = [...(options || [])].sort(byDisplayOrder);
  const labelFor = (id) => {
    const pos = ordered.findIndex((o) => o.id === id);
    return pos === -1 ? null : formatOptionLabel(ordered[pos], pos);
  };
  return (
    <section className="ps-trap-insights" aria-label="Why this trap" data-testid={`ps-trap-insights-${questionId}`}>
      <span className="ps-kicker">Why this trap</span>
      <ul>
        {insights.map((ins, i) => {
          const label = labelFor(ins.option_id);
          return (
            <li key={`${ins.option_id}-${ins.pattern_type}-${i}`}>
              {label && <strong>Option {label}: </strong>}
              {ins.note}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

TrapInsightBlock.propTypes = {
  insights: PropTypes.arrayOf(
    PropTypes.shape({
      option_id: PropTypes.string,
      pattern_type: PropTypes.string,
      note: PropTypes.string,
    })
  ),
  options: PropTypes.arrayOf(PropTypes.object),
  questionId: PropTypes.string.isRequired,
};
