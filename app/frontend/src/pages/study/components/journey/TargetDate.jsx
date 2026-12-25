import React, { useState } from "react";
import PropTypes from "prop-types";
import { useTargetDate } from "../../../../features/journey/useJourney";
import { estimateText, formatDay } from "../../../../features/journey/journeyLinks";

const MAX_YEARS = 3;

function shifted(iso, { days = 0, years = 0 }) {
  const [y, m, d] = iso.split("-").map(Number);
  // Day 0 of the next month is this month's last day, so 29 Feb stays in February.
  const day = Math.min(d, new Date(Date.UTC(y + years, m, 0)).getUTCDate());
  return new Date(Date.UTC(y + years, m - 1, day + days)).toISOString().slice(0, 10);
}

function dateText({ exam_date: day, date_source: source }) {
  if (!day) return "Date not announced";
  if (source === "estimate") return estimateText(day);
  return source === "learner" ? `Your target date: ${formatDay(day)}` : `Exam date: ${formatDay(day)}`;
}

const BUTTON = "rounded border border-slate-300 px-2 py-1 text-sm font-semibold text-slate-800 disabled:opacity-60";

// JOURNEY-2: which date the page is working to, and the learner's own date.
// An official date always wins, so there is nothing to set once one is out.
export default function TargetDate({ examId, target, today, onSaved = () => {} }) {
  const { busy, error, save, clear } = useTargetDate(examId, onSaved);
  const [open, setOpen] = useState(false);
  const [day, setDay] = useState("");
  const official = target.date_source === "official";
  const own = target.learner_date;

  const submit = async (e) => {
    e.preventDefault();
    if (day && (await save(day))) setOpen(false);
  };

  return (
    <div className="space-y-2" data-testid="journey-target">
      <p className="text-sm text-slate-700" data-testid="journey-target-text">{dateText(target)}</p>
      {official && own ? (
        <p className="rounded-lg border border-sky-300 bg-sky-50 px-3 py-2 text-sm text-sky-900" role="status" data-testid="journey-target-replaced">
          Official date announced: {formatDay(target.exam_date)} — your target was replaced.{" "}
          <button type="button" className="font-semibold underline" onClick={clear} disabled={busy} data-testid="journey-target-dismiss">
            Remove my target
          </button>
        </p>
      ) : null}
      {!official && !open ? (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className={BUTTON}
            onClick={() => { setDay(own || ""); setOpen(true); }}
            data-testid="journey-target-open"
          >
            {own ? "Change my target date" : "Set my target date"}
          </button>
          {own ? (
            <button type="button" className={BUTTON} onClick={clear} disabled={busy} data-testid="journey-target-clear">
              Clear
            </button>
          ) : null}
        </div>
      ) : null}
      {!official && open ? (
        <form className="flex flex-wrap items-end gap-2" onSubmit={submit} data-testid="journey-target-form">
          <label className="text-sm text-slate-700">
            <span className="block text-xs">My target date</span>
            <input
              type="date"
              required
              className="rounded border border-slate-300 px-2 py-1 text-sm"
              min={shifted(today, { days: 1 })}
              max={shifted(today, { years: MAX_YEARS })}
              value={day}
              onChange={(e) => setDay(e.target.value)}
              data-testid="journey-target-input"
            />
          </label>
          <button type="submit" className={BUTTON} disabled={busy || !day} data-testid="journey-target-save">
            {busy ? "Saving…" : "Save"}
          </button>
          <button type="button" className={BUTTON} onClick={() => setOpen(false)} disabled={busy}>Cancel</button>
        </form>
      ) : null}
      {error ? <p className="text-sm text-rose-800" role="alert" data-testid="journey-target-error">{error}</p> : null}
    </div>
  );
}

TargetDate.propTypes = {
  examId: PropTypes.string.isRequired,
  target: PropTypes.shape({
    exam_date: PropTypes.string,
    date_source: PropTypes.oneOf(["official", "learner", "estimate"]),
    learner_date: PropTypes.string,
  }).isRequired,
  today: PropTypes.string.isRequired,
  onSaved: PropTypes.func,
};
