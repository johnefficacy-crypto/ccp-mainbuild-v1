import React, { useState } from "react";
import PropTypes from "prop-types";
import { ChevronRight } from "lucide-react";

import ExamTimeline from "./exam-timeline/ExamTimeline";
import { deriveStages, describeCycle, localTodayIso } from "./exam-timeline/timelineModel";

/**
 * How long is left, in one line — and the whole cycle behind one click.
 *
 * The plan page used to open with a full-width cycle console: a planned-vs-
 * actual curve, a progress rail, phase bands, per-subject bars, and a metric
 * strip reading "planned 62% · actual 0% · plan v9 · planner_v1". All of it
 * sat above the only thing an aspirant opens this page for, which is today's
 * work. The dates still matter — they are just not what you need on every
 * visit. So: one line, and the rest expands in place.
 *
 * Nothing is fetched here. The line and the shared ExamTimeline (CYC-UX-1)
 * come from the same `/api/study/plan/timeline` payload the page already
 * loads, so opening the detail costs no request.
 */
function titleCase(value) {
  const s = String(value || "").replace(/[_-]+/g, " ").trim();
  return s ? s[0].toUpperCase() + s.slice(1) : "";
}

export default function CycleCountdown({ timeline }) {
  const [open, setOpen] = useState(false);

  const exam = timeline?.exam_context || {};
  const days = exam.days_remaining;
  const today = localTodayIso();
  const stages = deriveStages(timeline, today);
  const tbaHeadline = (() => {
    if (days != null || !stages.length) return null;
    const { headline: h } = describeCycle(timeline, stages, today);
    return h.endsWith("dates to be announced") ? h : null;
  })();

  // No date to count to, no line. A countdown that says "—" is worse than no
  // countdown: it puts a question at the top of the page and answers nothing.
  // The one exception (U7): every dated stage is done but a stage has no date
  // yet — then the line says so ("Interview dates to be announced").
  if (days == null && !tbaHeadline) return null;

  const phase = titleCase(exam.phase) || exam.exam_name || "Your exam";
  const dayWord = Math.abs(days) === 1 ? "day" : "days";
  const headline = tbaHeadline
    ? tbaHeadline
    : days > 0
      ? `${phase} · ${days} ${dayWord}`
      : days === 0
        ? `${phase} · today`
        : `${phase} · done`;

  return (
    <div data-testid="cycle-countdown">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        data-testid="cycle-countdown-toggle"
        className="group flex w-full items-baseline gap-2 rounded-lg px-1 py-1 text-left hover:bg-[#F3EADB] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218]"
      >
        <span className="font-heading text-[15px] leading-tight text-[#2E2218]">
          {headline}
        </span>
        <span className="text-[11.5px] text-clay-700">
          {open ? "Hide the dates" : "See the dates"}
        </span>
        <ChevronRight
          aria-hidden="true"
          className={`h-3.5 w-3.5 shrink-0 self-center text-clay-700 transition-transform ${
            open ? "rotate-90" : ""
          }`}
        />
      </button>

      {open && (
        <div data-testid="cycle-countdown-detail" className="mt-3">
          <ExamTimeline
            timeline={timeline}
            examName={exam.exam_name}
            cycleName={timeline?.cycle_name || exam.cycle}
          />
        </div>
      )}
    </div>
  );
}

CycleCountdown.propTypes = {
  timeline: PropTypes.shape({
    exam_context: PropTypes.shape({
      phase: PropTypes.string,
      exam_name: PropTypes.string,
      days_remaining: PropTypes.number,
    }),
    phases: PropTypes.array,
    phase_bands: PropTypes.array,
  }),
};
