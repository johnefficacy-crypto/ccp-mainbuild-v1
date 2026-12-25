import React from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import VerdictBadge from "../../../../features/on-track/VerdictBadge";
import { PRICING_PATH, estimateText, formatDay, isEstimate, pct } from "../../../../features/journey/journeyLinks";

function daysLine(card) {
  if (!card.exam_date) return "Date not announced";
  if (isEstimate(card)) return estimateText(card.exam_date);
  const n = card.days_left;
  const left = n === 0 ? "today" : `${n} day${n === 1 ? "" : "s"} left`;
  const day = formatDay(card.exam_date);
  return `${card.date_source === "learner" ? `Your target: ${day}` : day} · ${left}`;
}

// One card per tracked exam, primary first. Scrolls sideways on a phone.
export default function ExamStrip({ exams, focusSlug, onFocus, addExamTile = false }) {
  return (
    <ul
      className="flex gap-3 overflow-x-auto pb-1 snap-x snap-mandatory"
      aria-label="Your exams"
      data-testid="journey-strip"
    >
      {exams.map((card) => {
        const focused = card.slug === focusSlug;
        return (
          <li key={card.exam_id} className="snap-start shrink-0 w-[260px] sm:w-[280px]">
            <button
              type="button"
              onClick={() => onFocus(card.slug)}
              aria-pressed={focused}
              data-testid={`journey-card-${card.slug}`}
              className={`h-full w-full rounded-xl border bg-white p-4 text-left ${
                focused ? "border-clay-700 ring-2 ring-clay-300" : "border-slate-200 hover:border-slate-400"
              }`}
            >
              <span className="flex items-start justify-between gap-2">
                <span className="text-sm font-semibold text-slate-900">{card.name}</span>
                {card.is_primary ? (
                  <span
                    className="rounded-full border border-slate-300 px-2 py-0.5 text-[11px] font-semibold text-slate-700"
                    data-testid="journey-card-primary"
                  >
                    Primary
                  </span>
                ) : null}
              </span>
              <span className="mt-1 block text-xs text-slate-600" data-testid={`journey-card-date-${card.slug}`}>
                {daysLine(card)}
              </span>
              {card.planner_ready ? (
                <span className="mt-3 flex gap-4 text-xs text-slate-700">
                  <span>
                    <span className="block text-base font-semibold text-slate-900">{pct(card.pct_covered)}</span>
                    covered
                  </span>
                  <span>
                    <span className="block text-base font-semibold text-slate-900">{pct(card.pct_mastered)}</span>
                    mastered
                  </span>
                </span>
              ) : (
                <span className="mt-3 block text-xs text-slate-700" data-testid={`journey-card-soon-${card.slug}`}>
                  Syllabus coming soon
                </span>
              )}
              {card.verdict ? (
                <span className="mt-3 block">
                  <VerdictBadge status={card.verdict.status} testId={`journey-card-verdict-${card.slug}`} />
                </span>
              ) : null}
            </button>
          </li>
        );
      })}
      {addExamTile ? (
        <li className="snap-start shrink-0 w-[220px]">
          <Link
            to={PRICING_PATH}
            data-testid="journey-add-exam"
            className="flex h-full min-h-[120px] items-center justify-center rounded-xl border border-dashed border-slate-400 bg-white p-4 text-center text-sm font-semibold text-slate-800 hover:border-slate-600"
          >
            Add another exam (Pro)
          </Link>
        </li>
      ) : null}
    </ul>
  );
}

ExamStrip.propTypes = {
  exams: PropTypes.arrayOf(PropTypes.object).isRequired,
  focusSlug: PropTypes.string,
  onFocus: PropTypes.func.isRequired,
  addExamTile: PropTypes.bool,
};
