import React, { useEffect, useMemo, useRef, useState } from "react";
import PropTypes from "prop-types";
import { Star, X } from "lucide-react";

import {
  FlagBadge,
  Legend,
  StateChip,
} from "../../../../pages/study/components/roadmap/SyllabusRoadmap";
import {
  FILTERS,
  applyFilters,
  filterCounts,
  groupItems,
  rankItems,
  subjectKey,
} from "./pickerModel";
import useDialogFocus from "./useDialogFocus";

/** Rows and controls: IBM Plex Sans. Topic names are Fraunces, numbers mono. */
export const PLEX = { fontFamily: '"IBM Plex Sans", Inter, system-ui, sans-serif' };

export const EMPTY_NO_COVERAGE =
  "Your exam's syllabus isn't ready to plan from yet, so there are no topics to add.";
export const EMPTY_NO_MATCH = "No topics match these filters.";

/**
 * PLAN-PICK-1 — the topic picker for Arrange week.
 *
 * A dialog over the board, not a route: the week stays where it was. Type to
 * filter, arrow keys to move, Enter to place the highlighted topic on the day
 * shown in the header, Escape to close. Focus goes back to whatever opened it.
 *
 * Every row is the same topic the roadmap shows, labelled the same way: the
 * state chip and the Weak / Revise badges are the roadmap's own components,
 * fed the roadmap's own values. The order is the planner's priority. Nothing
 * on this screen decides anything about a topic.
 *
 * The picker cannot be opened without an active plan — the board's
 * PLAN-GUARD-1 switch disables every opener — so there is no "no plan" state
 * to draw here, and no second guard to keep in step with the first.
 */
export default function TopicPicker({
  items,
  days,
  initialDay,
  thresholds,
  error,
  loading,
  busy,
  onPlace,
  onClose,
}) {
  const panelRef = useRef(null);
  const inputRef = useRef(null);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(() => new Set());
  const [day, setDay] = useState(initialDay || days[0]?.date || "");
  const [cursor, setCursor] = useState(0);
  const [lockedSubject, setLockedSubject] = useState(null);

  useDialogFocus(panelRef);
  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const searched = useMemo(() => rankItems(items, query), [items, query]);

  // "This subject" means the subject of the highlighted row. Once the chip is
  // on, that subject is held, so narrowing the list cannot change its meaning.
  const unlocked = useMemo(
    () => applyFilters(searched, [...active].filter((k) => k !== "this_subject"), null),
    [searched, active],
  );
  const hoverSubject = useMemo(() => {
    const { rows } = groupItems(unlocked);
    const row = rows[Math.min(cursor, rows.length - 1)] || rows[0];
    return row ? { id: subjectKey(row), name: row.subject || "" } : null;
  }, [unlocked, cursor]);
  const subject = active.has("this_subject") ? lockedSubject : hoverSubject;

  const counts = useMemo(() => filterCounts(searched, subject?.id), [searched, subject]);
  const visible = useMemo(
    () => applyFilters(searched, active, subject?.id),
    [searched, active, subject],
  );
  const { groups, rows } = useMemo(() => groupItems(visible), [visible]);
  const index = rows.length === 0 ? -1 : Math.min(cursor, rows.length - 1);
  const focused = index >= 0 ? rows[index] : null;
  const dayLabel = (days.find((d) => d.date === day) || {}).label || "";

  useEffect(() => {
    if (!focused) return;
    const node = panelRef.current?.querySelector(`[data-topic-id="${focused.topic_id}"]`);
    if (node && typeof node.scrollIntoView === "function") {
      node.scrollIntoView({ block: "nearest" });
    }
  }, [focused]);

  function toggle(key) {
    setCursor(0);
    setActive((prev) => {
      const next = new Set(prev);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
        if (key === "this_subject") setLockedSubject(hoverSubject);
      }
      return next;
    });
  }

  function place(item) {
    if (!item || item.scheduled_date || busy || !day) return;
    onPlace(item, day);
  }

  function onKeyDown(event) {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      onClose();
      return;
    }
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      if (rows.length === 0) return;
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      setCursor((Math.max(index, 0) + step + rows.length) % rows.length);
      return;
    }
    // Enter places only from the search field or a row — a chip, the day
    // select and the close button keep their own Enter.
    if (event.key === "Enter" && event.target === inputRef.current) {
      event.preventDefault();
      place(focused);
    }
  }

  const empty = !loading && !error && rows.length === 0;
  const activeId = focused ? `picker-row-${focused.topic_id}` : undefined;

  return (
    <div
      className="fixed inset-0 z-50 flex items-stretch justify-center bg-[#2E2218]/40 sm:items-center sm:p-6"
      data-testid="topic-picker-backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions */}
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="topic-picker-title"
        data-testid="topic-picker"
        onKeyDown={onKeyDown}
        style={PLEX}
        className="flex h-full w-full flex-col bg-[#FBF6EF] sm:h-auto sm:max-h-[86vh] sm:max-w-2xl sm:rounded-2xl sm:border sm:border-[#E7DECB] sm:shadow-xl"
      >
        <header className="flex items-start gap-3 border-b border-[#E7DECB] px-4 pb-3 pt-4">
          <div className="min-w-0 flex-1">
            <h2 id="topic-picker-title" className="font-heading text-[19px] leading-tight text-[#2E2218]">
              Add a topic
            </h2>
            <div className="mt-1.5 flex flex-wrap items-center gap-2 text-[12.5px] text-clay-700">
              <label htmlFor="topic-picker-day">Place on</label>
              <select
                id="topic-picker-day"
                value={day}
                onChange={(e) => setDay(e.target.value)}
                className="rounded border border-[#E7DECB] bg-white px-1.5 py-1 text-[12.5px] text-[#2E2218] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218]"
              >
                {days.map((d) => (
                  <option key={d.date} value={d.date}>
                    {d.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close topic picker"
            className="rounded p-1.5 text-clay-700 hover:bg-[#F3EADB] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218]"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </header>

        <div className="border-b border-[#E7DECB] px-4 py-3">
          <label htmlFor="topic-picker-search" className="sr-only">
            Search topics and subjects
          </label>
          <input
            id="topic-picker-search"
            ref={inputRef}
            type="search"
            role="combobox"
            aria-expanded="true"
            aria-controls="topic-picker-list"
            aria-activedescendant={activeId}
            autoComplete="off"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setCursor(0);
            }}
            placeholder="Search topics and subjects"
            className="w-full rounded-lg border border-[#E7DECB] bg-white px-3 py-2 text-[14px] text-[#2E2218] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218]"
          />
          <div role="group" aria-label="Filters" className="mt-2.5 flex flex-wrap gap-1.5">
            {FILTERS.map(({ key, label }) => {
              const on = active.has(key);
              const count = counts[key] || 0;
              return (
                <button
                  key={key}
                  type="button"
                  data-testid={`picker-filter-${key}`}
                  aria-pressed={on}
                  // A chip with nothing behind it is switched off, not hidden —
                  // unless it is on, when it must stay reachable to turn off.
                  disabled={count === 0 && !on}
                  onClick={() => toggle(key)}
                  className={
                    "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[12px] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218] disabled:cursor-not-allowed disabled:opacity-45 " +
                    (on
                      ? "border-[#2E2218] bg-[#2E2218] text-white"
                      : "border-[#E7DECB] bg-white text-[#2E2218] hover:bg-[#F3EADB]")
                  }
                >
                  <span aria-hidden="true">{on ? "✓" : ""}</span>
                  {label}
                  <span className="num-mono text-[11px]">{count}</span>
                </button>
              );
            })}
          </div>
          {active.has("this_subject") && subject?.name ? (
            <p className="mt-1.5 text-[11.5px] text-clay-700" data-testid="picker-subject-lock">
              Showing {subject.name} only.
            </p>
          ) : null}
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3" id="topic-picker-list" role="listbox" aria-label="Topics">
          {loading && (
            <p role="status" className="text-[13px] text-clay-700">
              Loading topics…
            </p>
          )}
          {error && (
            <p role="status" className="text-[13px] text-rose-700">
              {error}
            </p>
          )}
          {empty && (
            <p role="status" data-testid="picker-empty" className="text-[13px] text-clay-700">
              {(items || []).length === 0 ? EMPTY_NO_COVERAGE : EMPTY_NO_MATCH}
            </p>
          )}

          {!loading &&
            !error &&
            groups.map((group) => (
              <section key={group.id} data-testid="picker-subject" className="mb-4 last:mb-0">
                <h3 className="text-[11px] font-semibold uppercase tracking-wide text-clay-700">
                  {group.name}
                </h3>
                {group.macros.map((macro) => (
                  <div key={macro.id || "direct"} data-testid="picker-macro">
                    {macro.name && !macro.head ? (
                      <p className="mt-2 text-[12px] text-clay-700">{macro.name}</p>
                    ) : null}
                    <ul className={macro.id ? "mt-1 border-l border-[#E7DECB]" : "mt-1"}>
                      {macro.rows.map((item) => (
                        <Row
                          key={item.topic_id}
                          item={item}
                          indent={Boolean(macro.id) && item !== macro.head}
                          focused={focused === item}
                          days={days}
                          dayLabel={dayLabel}
                          busy={busy}
                          onFocus={() => setCursor(rows.indexOf(item))}
                          onPlace={() => place(item)}
                        />
                      ))}
                    </ul>
                  </div>
                ))}
              </section>
            ))}
        </div>

        <footer className="border-t border-[#E7DECB] px-4 py-2.5">
          <p className="text-[11.5px] text-clay-700">
            Type to filter · ↑ ↓ to move · Enter to place on {dayLabel || "the chosen day"} · Esc to
            close
          </p>
          <Legend thresholds={thresholds} />
        </footer>
      </div>
    </div>
  );
}

function Row({ item, indent, focused, days, dayLabel, busy, onFocus, onPlace }) {
  const scheduled = Boolean(item.scheduled_date);
  const onDay = scheduled
    ? (days.find((d) => d.date === item.scheduled_date) || {}).label
    : null;
  return (
    <li
      id={`picker-row-${item.topic_id}`}
      role="option"
      aria-selected={focused}
      aria-disabled={scheduled || undefined}
      data-testid="picker-row"
      data-topic-id={item.topic_id}
      data-focused={focused ? "true" : "false"}
      onMouseMove={onFocus}
      className={
        "flex flex-col gap-1.5 rounded-lg px-2.5 py-2 sm:flex-row sm:items-center sm:gap-3 " +
        (indent ? "ml-2 " : "") +
        (focused ? "bg-[#F3EADB] ring-1 ring-[#2E2218] " : "") +
        (scheduled ? "opacity-60" : "")
      }
    >
      <div className="min-w-0 flex-1">
        {/* Wraps rather than truncates: the name is the last thing to give way. */}
        <p className="font-heading text-[15px] leading-snug text-[#2E2218]">{item.topic}</p>
        <div className="mt-1 flex flex-wrap items-center gap-1.5">
          {item.state ? <StateChip state={item.state} /> : null}
          {item.weak ? <FlagBadge testId="picker-weak-badge">Weak</FlagBadge> : null}
          {item.revise ? <FlagBadge testId="picker-revise-badge">Revise</FlagBadge> : null}
          {item.is_high_yield ? (
            <span
              data-testid="picker-high-yield"
              className="inline-flex items-center gap-1 text-xs font-medium text-violet-700"
            >
              <Star size={11} aria-hidden="true" />
              High-yield
            </span>
          ) : null}
          {scheduled ? (
            <span data-testid="picker-scheduled" className="text-[11.5px] text-clay-700">
              {onDay ? `On your board — ${onDay}` : "On your board this week"}
            </span>
          ) : null}
        </div>
      </div>
      {item.estimated_minutes ? (
        <span
          data-testid="picker-minutes"
          className="num-mono hidden shrink-0 text-[12px] text-clay-700 sm:inline"
        >
          {item.estimated_minutes} min
        </span>
      ) : null}
      {!scheduled && (
        <button
          type="button"
          tabIndex={-1}
          disabled={busy}
          onClick={onPlace}
          aria-label={`Add ${item.topic} to ${dayLabel}`}
          className="shrink-0 self-start rounded border border-[#2E2218] px-2.5 py-1 text-[12px] font-semibold text-[#2E2218] hover:bg-white disabled:opacity-50 sm:self-center"
        >
          Add
        </button>
      )}
    </li>
  );
}

const itemShape = PropTypes.shape({
  topic_id: PropTypes.string.isRequired,
  topic: PropTypes.string,
  subject: PropTypes.string,
  subject_id: PropTypes.string,
  parent_topic_id: PropTypes.string,
  parent_topic: PropTypes.string,
  comparable_priority: PropTypes.number,
  is_high_yield: PropTypes.bool,
  estimated_minutes: PropTypes.number,
  scheduled_date: PropTypes.string,
  state: PropTypes.string,
  weak: PropTypes.bool,
  revise: PropTypes.bool,
});
const dayShape = PropTypes.shape({ date: PropTypes.string, label: PropTypes.string });

Row.propTypes = {
  item: itemShape.isRequired,
  indent: PropTypes.bool,
  focused: PropTypes.bool,
  days: PropTypes.arrayOf(dayShape).isRequired,
  dayLabel: PropTypes.string,
  busy: PropTypes.bool,
  onFocus: PropTypes.func.isRequired,
  onPlace: PropTypes.func.isRequired,
};

TopicPicker.propTypes = {
  /** Candidates already joined with the roadmap's labels (`withLabels`). */
  items: PropTypes.arrayOf(itemShape).isRequired,
  days: PropTypes.arrayOf(dayShape).isRequired,
  initialDay: PropTypes.string,
  /** The roadmap payload's own `thresholds`; rendered by the roadmap's Legend. */
  thresholds: PropTypes.object,
  error: PropTypes.string,
  loading: PropTypes.bool,
  busy: PropTypes.bool,
  onPlace: PropTypes.func.isRequired,
  onClose: PropTypes.func.isRequired,
};
