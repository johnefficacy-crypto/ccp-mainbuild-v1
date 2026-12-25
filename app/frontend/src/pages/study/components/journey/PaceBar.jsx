import React from "react";
import PropTypes from "prop-types";
import { formatDay, isEstimate, pct } from "../../../../features/journey/journeyLinks";

const TONE = {
  ahead: "bg-emerald-50 text-emerald-800 border-emerald-300",
  on_pace: "bg-sky-50 text-sky-900 border-sky-300",
  behind: "bg-rose-50 text-rose-800 border-rose-300",
};

export function projectionText(projection) {
  if (!projection) return "";
  if (projection.status === "done") return "You have covered the whole syllabus.";
  if (projection.status === "too_slow") {
    if (!projection.after_exam) return "At this pace the syllabus takes more than 2 years.";
    return `At this pace you won't finish before the exam — about ${projection.needed_per_week} topic${
      projection.needed_per_week === 1 ? "" : "s"
    }/week needed.`;
  }
  if (projection.status !== "projected") return "Not enough data yet to project a finish date.";
  return `At your last 4 weeks' pace you finish the syllabus on ${formatDay(projection.finish_date)}.`;
}

function Bar({ label, value, tone, testId }) {
  const width = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div>
      <div className="flex justify-between text-xs text-slate-700">
        <span>{label}</span>
        <span className="font-semibold" data-testid={testId}>{pct(value)}</span>
      </div>
      <div
        className="mt-1 h-2.5 rounded-full bg-slate-200"
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(width)}
      >
        <div className={`h-2.5 rounded-full ${tone}`} style={{ width: `${width}%` }} />
      </div>
    </div>
  );
}
Bar.propTypes = { label: PropTypes.string, value: PropTypes.number, tone: PropTypes.string, testId: PropTypes.string };

// Question 1: will I finish the syllabus before the exam?
export default function PaceBar({ pace }) {
  if (!pace?.available) {
    return (
      <p className="text-sm text-slate-600" data-testid="journey-pace-unavailable">
        {pace?.reason === "syllabus_coming_soon"
          ? "Pace appears once this exam's syllabus is ready."
          : "Your pace isn't available right now."}
      </p>
    );
  }
  const late = pace.projection?.status === "too_slow";
  const estimated = isEstimate(pace);
  return (
    <div className="space-y-3" data-testid="journey-pace">
      {pace.status ? (
        <span
          className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${TONE[pace.status] || TONE.on_pace}`}
          data-testid="journey-pace-label"
        >
          {pace.label}{estimated ? " (estimated)" : ""}
        </span>
      ) : (
        <p className="text-xs text-slate-600" data-testid="journey-pace-no-date">
          Pace against time appears once you have a target date and have started.
        </p>
      )}
      <Bar label="Syllabus covered" value={pace.pct_covered} tone="bg-emerald-600" testId="journey-pace-covered" />
      {pace.pct_time != null ? (
        <Bar label={estimated ? "Time used (estimated)" : "Time used"} value={pace.pct_time} tone="bg-slate-500" testId="journey-pace-time" />
      ) : null}
      <p className={`text-sm ${late ? "font-semibold text-rose-800" : "text-slate-700"}`} data-testid="journey-projection">
        {projectionText(pace.projection)}
      </p>
    </div>
  );
}

PaceBar.propTypes = { pace: PropTypes.object };
