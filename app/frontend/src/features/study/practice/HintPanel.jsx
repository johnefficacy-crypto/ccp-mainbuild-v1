/**
 * HintPanel — a question's reviewed hint ladder in learn / practise (IPL-6).
 *
 * Renders nothing for `timed`, any attempt without a checkable presentation
 * mode, or a question whose `hints_available` is not true. The ladder text is
 * never on the attempt payload: each hint is fetched one at a time from the
 * hint route, which records it server-side. Revealed hints show stacked as
 * "Hint n of N".
 *
 * Practise only, before the first hint of an unchecked question, one line says
 * that a hint takes the question out of progress (IPL-f: the server marks the
 * response assisted and mastery skips it). Learn attempts never count, and a
 * hint after a check changes nothing, so neither shows the line.
 */
import React from "react";
import PropTypes from "prop-types";

import MathRenderer from "../../../pages/study/mocks/components/questions/shared/MathRenderer";
import { canCheck } from "./practiceSets";

export const HINT_WARNING = "Using a hint means this question won’t count toward your progress.";

export default function HintPanel({ question, presentationMode, checked, hint, onHint }) {
  if (!canCheck(presentationMode) || question.hints_available !== true) return null;
  const qid = question.question_id;
  const shown = hint?.shown || [];
  const remaining = hint?.remaining;
  const total = remaining == null ? null : shown.length + remaining;
  const busy = hint?.status === "loading";
  const more = remaining == null || remaining > 0;
  const warn = presentationMode === "practise" && !checked && shown.length === 0;

  return (
    <div className="ps-hints" data-testid={`ps-hints-${qid}`}>
      {shown.length > 0 && (
        <ol className="ps-hint-list" aria-label="Hints">
          {shown.map((h, i) => (
            <li key={i} className="ps-hint-item" data-testid={`ps-hint-${qid}-${i + 1}`}>
              <span className="ps-kicker">{total ? `Hint ${i + 1} of ${total}` : `Hint ${i + 1}`}</span>
              <div className="ps-hint-text">
                <MathRenderer text={h.text} />
              </div>
            </li>
          ))}
        </ol>
      )}
      {more && (
        <div className="ps-checkbar">
          <button
            type="button"
            className="ps-btn"
            data-testid={`ps-hint-btn-${qid}`}
            onClick={() => onHint(qid)}
            disabled={busy}
          >
            {busy ? "Loading hint…" : shown.length ? "Next hint" : "Show a hint"}
          </button>
          {warn && (
            <span className="ps-hint" data-testid={`ps-hint-warning-${qid}`}>
              {HINT_WARNING}
            </span>
          )}
        </div>
      )}
      {hint?.error && (
        <p className="ps-note ps-note--bad" role="alert" data-testid={`ps-hint-error-${qid}`}>
          {hint.error}
        </p>
      )}
    </div>
  );
}

HintPanel.propTypes = {
  question: PropTypes.shape({
    question_id: PropTypes.string.isRequired,
    hints_available: PropTypes.bool,
  }).isRequired,
  presentationMode: PropTypes.string,
  checked: PropTypes.bool,
  hint: PropTypes.shape({
    status: PropTypes.string,
    shown: PropTypes.arrayOf(PropTypes.shape({ text: PropTypes.string, cost: PropTypes.number })),
    remaining: PropTypes.number,
    error: PropTypes.string,
  }),
  onHint: PropTypes.func.isRequired,
};
