import React from "react";
import PropTypes from "prop-types";
import { formatDay, formatMonth, isEstimate, rangeText } from "../../../../features/journey/journeyLinks";

function examDay(timeline) {
  if (!timeline.exam_date) return "Date not announced";
  if (isEstimate(timeline)) return `Around ${formatMonth(timeline.exam_date)} (estimated)`;
  const day = formatDay(timeline.exam_date);
  return timeline.date_source === "learner" ? `${day} (your target)` : day;
}

function stops(timeline) {
  const out = [];
  if (timeline.start) out.push({ key: "start", name: "Started", when: formatDay(timeline.start) });
  const phases = timeline.phases || [];
  if (phases.length) {
    phases.forEach((p) =>
      out.push({
        key: `phase-${p.name}`,
        name: p.name,
        when: rangeText(p.start, p.end, isEstimate(timeline)),
        here: !!p.current,
      }),
    );
  } else {
    out.push({ key: "today", name: "Today", when: formatDay(timeline.today), here: true });
  }
  out.push({
    key: "exam",
    name: "Exam day",
    when: examDay(timeline),
  });
  return out;
}

// Question 2: where am I in the journey? A vertical list on a phone, a row
// from 640px up — the same markup, so nothing is hidden from either.
export default function JourneyTimeline({ timeline }) {
  if (!timeline?.available) {
    return (
      <p className="text-sm text-slate-600" data-testid="journey-timeline-unavailable">
        {timeline?.reason === "syllabus_coming_soon"
          ? "Your timeline appears once this exam's syllabus is ready."
          : "Your timeline isn't available right now."}
      </p>
    );
  }
  const m = timeline.milestones || {};
  return (
    <div className="space-y-3" data-testid="journey-timeline">
      <ol className="flex flex-col gap-2 sm:flex-row sm:gap-0" data-testid="journey-timeline-stops">
        {stops(timeline).map((s) => (
          <li
            key={s.key}
            data-testid={`journey-stop-${s.key}`}
            aria-current={s.here ? "step" : undefined}
            className={`flex-1 border-l-4 pl-3 sm:border-l-0 sm:border-t-4 sm:pl-0 sm:pt-2 sm:pr-3 ${
              s.here ? "border-clay-700" : "border-slate-300"
            }`}
          >
            <span className="block text-sm font-semibold text-slate-900">{s.name}</span>
            <span className="block text-xs text-slate-600">{s.when}</span>
            {s.here ? (
              <span className="mt-1 inline-block rounded-full bg-clay-700 px-2 py-0.5 text-[11px] font-semibold text-white" data-testid="journey-you-are-here">
                You are here
              </span>
            ) : null}
          </li>
        ))}
      </ol>
      {isEstimate(timeline) && (timeline.phases || []).length ? (
        <p className="text-xs text-slate-600" data-testid="journey-phases-estimated">
          Phases are estimated from past years&apos; exam dates.
        </p>
      ) : null}
      <dl className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-slate-700" data-testid="journey-milestones">
        <div className="flex gap-1.5">
          <dt>Mocks taken:</dt>
          <dd className="font-semibold" data-testid="journey-mocks-taken">{m.mocks_taken ?? 0}</dd>
        </div>
        <div className="flex gap-1.5">
          <dt>Revision rounds completed:</dt>
          <dd className="font-semibold" data-testid="journey-rounds-done">{m.revision_rounds_completed ?? 0}</dd>
        </div>
      </dl>
    </div>
  );
}

JourneyTimeline.propTypes = { timeline: PropTypes.object };
