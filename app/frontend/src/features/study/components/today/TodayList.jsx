import React, { useState } from "react";
import PropTypes from "prop-types";
import { BookOpen } from "lucide-react";
import TodayTaskRow from "./TodayTaskRow";
import {
  formatMinutes,
  groupBySubject,
  readTodayView,
  splitIntoSittings,
  writeTodayView,
} from "./sittings";

const META_FONT = { fontFamily: '"IBM Plex Sans", ui-sans-serif, system-ui, sans-serif' };

// TodayList — today's blocks as one ordered sequence, broken into at most
// three labelled sittings. "Group by subject" is a view toggle only: off by
// default, remembered per viewer, and it never changes the underlying order.
export default function TodayList({ tasks, onToggle, onSetStatus }) {
  const [view, setView] = useState(readTodayView);
  const list = Array.isArray(tasks) ? tasks : [];
  if (!list.length) return null;

  const grouped = view === "subject";
  const groups = grouped ? groupBySubject(list) : splitIntoSittings(list);
  // One sitting needs no heading — the day's header already says its size.
  const showHeadings = grouped || groups.length > 1;
  const canToggle = list.length > 1;

  function flip() {
    const next = grouped ? "sequence" : "subject";
    setView(next);
    writeTodayView(next);
  }

  return (
    <div data-testid="today-list" data-view={grouped ? "subject" : "sequence"}>
      {canToggle ? (
        <div className="flex justify-end pt-1">
          <button
            type="button"
            aria-pressed={grouped}
            onClick={flip}
            className="inline-flex items-center min-h-[44px] px-2 text-[12px] font-semibold text-clay-700 underline underline-offset-2 hover:text-clay-900"
            style={META_FONT}
            data-testid="today-view-toggle"
          >
            {grouped ? "Show as sequence" : "Group by subject"}
          </button>
        </div>
      ) : null}
      {groups.map((g) => {
        const headingId = `today-group-${g.key}`;
        const minutes = formatMinutes(g.minutes);
        return (
          <section
            key={g.key}
            aria-labelledby={showHeadings ? headingId : undefined}
            className={showHeadings ? "mt-3 first:mt-0" : undefined}
            data-testid={`today-group-${g.key}`}
          >
            {showHeadings ? (
              <h3
                id={headingId}
                className="flex flex-wrap items-baseline gap-x-2 pb-1 border-b border-[#E7DECB] text-[12px] text-clay-700"
                style={META_FONT}
              >
                <span className="inline-flex items-center gap-1 font-semibold uppercase tracking-[0.12em] text-clay-800">
                  {grouped ? <BookOpen className="h-3 w-3 shrink-0 self-center" aria-hidden="true" /> : null}
                  {g.label}
                </span>
                <span>
                  {g.count} {g.count === 1 ? "block" : "blocks"}
                </span>
                {minutes ? <span className="num-mono">{minutes}</span> : null}
              </h3>
            ) : null}
            <div>
              {g.tasks.map((t) => (
                <TodayTaskRow
                  key={t.id}
                  task={t}
                  showSubject={!grouped}
                  onToggle={() => onToggle(t)}
                  onSetStatus={(status) => onSetStatus(t, status)}
                />
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}

TodayList.propTypes = {
  tasks: PropTypes.arrayOf(PropTypes.object),
  onToggle: PropTypes.func.isRequired,
  onSetStatus: PropTypes.func.isRequired,
};
