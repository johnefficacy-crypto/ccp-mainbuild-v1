import React from "react";
import PropTypes from "prop-types";
import { fmtNum } from "../../../../features/on-track/verdictStyle";

// CUT-1: "Your score vs. the last published cutoff" on a full mock's result.
// Rendered only when the result payload carries `cutoff_compare` (a full mock
// whose exam phase has a published cutoff); otherwise nothing — never a guess.
function categoryText(cutoff) {
  if (!cutoff.category_fallback) return cutoff.category_label;
  return cutoff.fallback_reason === "no_category"
    ? `${cutoff.category_label} — add your category in your profile`
    : `${cutoff.category_label} — your category's cutoff isn't published`;
}

export default function CutoffCompareCard({ compare }) {
  if (!compare || !compare.cutoff) return null;
  const { cutoff } = compare;
  const gap = Number(compare.gap_marks) || 0;
  const above = gap > 0;
  const at = gap === 0;
  const tone = at
    ? "border-amber-300 bg-amber-50 text-amber-900"
    : above
      ? "border-emerald-300 bg-emerald-50 text-emerald-900"
      : "border-rose-300 bg-rose-50 text-rose-900";
  const verdict = at
    ? "You are right at the last cutoff"
    : `You are ${fmtNum(Math.abs(gap))} marks ${above ? "above" : "below"}`;
  return (
    <article
      className={`rounded-xl border p-4 text-sm ${tone}`}
      data-testid="cutoff-compare"
      data-direction={at ? "at" : above ? "above" : "below"}
    >
      <p>
        <span>
          Your score: <strong>{fmtNum(compare.score)} / {fmtNum(compare.max_marks)}</strong>
        </span>
        <span aria-hidden="true"> · </span>
        <span>
          Last cutoff ({cutoff.year}, {categoryText(cutoff)}): <strong>{fmtNum(cutoff.marks)}</strong>
          {cutoff.scaled ? (
            <span data-testid="cutoff-compare-scaled">
              {" "}(scaled to this mock's marks from {fmtNum(cutoff.original_marks)} / {fmtNum(cutoff.original_max_marks)})
            </span>
          ) : null}
        </span>
        <span aria-hidden="true"> · </span>
        <strong data-testid="cutoff-compare-verdict">
          <span aria-hidden="true">{at ? "≈ " : above ? "▲ " : "▼ "}</span>
          {verdict}
        </strong>
      </p>
      <p className="mt-1 text-xs opacity-80">{compare.note}</p>
    </article>
  );
}

CutoffCompareCard.propTypes = {
  compare: PropTypes.shape({
    score: PropTypes.number,
    max_marks: PropTypes.number,
    gap_marks: PropTypes.number,
    note: PropTypes.string,
    cutoff: PropTypes.shape({
      year: PropTypes.number,
      marks: PropTypes.number,
      max_marks: PropTypes.number,
      category_label: PropTypes.string,
      category_fallback: PropTypes.bool,
      fallback_reason: PropTypes.string,
      scaled: PropTypes.bool,
      original_marks: PropTypes.number,
      original_max_marks: PropTypes.number,
    }),
  }),
};
