/**
 * Mistakes — the mistake book (REV-LOOP-1): /app/study/mistakes.
 *
 * Source of truth: GET /api/mistakes (useMistakeBook) — every wrong answer
 * from a mock or practice attempt lands here automatically, next to anything
 * the learner logged by hand. Filters: source and status. Each row links to
 * its topic page, whose "Practice this topic" starts interactive practice.
 *
 * Secondary "Patterns" section: the mock analytics from
 * GET /api/study/reports/mistakes, shown only when it has data.
 */
import React, { useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { api } from "../../lib/api";
import useMistakeBook from "../../features/study/mistakes/useMistakeBook";
import { topicHref } from "../../features/study/topic-note/paths";
import { ErrorTypeDonut } from "./components/reports";

export const EMPTY_COPY = "No mistakes yet — they'll appear here automatically after your next mock";
export const EMPTY_FILTERED_COPY = "No mistakes match these filters.";
export const LOAD_ERROR_COPY = "Couldn't load your mistakes. Try again.";
export const SAVE_ERROR_COPY = "Couldn't save that change. Try again.";

export const SOURCE_FILTERS = [
  { value: "", label: "All sources" },
  { value: "mock", label: "Mock" },
  { value: "practice", label: "Practice" },
  { value: "manual", label: "Added by me" },
];
export const STATUS_FILTERS = [
  { value: "", label: "All" },
  { value: "open", label: "Open" },
  { value: "reviewing", label: "Reviewing" },
  { value: "mastered", label: "Mastered" },
];
const SOURCE_LABELS = { mock: "Mock", practice: "Practice", manual: "Added by me", pyq: "PYQ" };
const STATUS_LABELS = { open: "Open", reviewing: "Reviewing", mastered: "Mastered", archived: "Archived" };
export const ROOT_CAUSES = [
  { value: "unknown", label: "Not sure yet" },
  { value: "concept", label: "Didn't know the concept" },
  { value: "application", label: "Couldn't apply it" },
  { value: "silly", label: "Silly slip" },
  { value: "misread", label: "Misread the question" },
  { value: "time_pressure", label: "Ran out of time" },
];

function FilterGroup({ label, options, value, onChange, testId }) {
  return (
    <div role="group" aria-label={label} className="flex flex-wrap items-center gap-2" data-testid={testId}>
      <span className="text-sm text-slate-600">{label}</span>
      {options.map((o) => (
        <button
          key={o.value || "all"}
          type="button"
          aria-pressed={value === o.value}
          data-testid={`${testId}-${o.value || "all"}`}
          onClick={() => onChange(o.value)}
          className={`rounded-full border px-3 py-1 text-sm ${
            value === o.value ? "border-slate-900 bg-slate-900 text-white" : "border-slate-300 bg-white text-slate-700"
          }`}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
FilterGroup.propTypes = {
  label: PropTypes.string.isRequired,
  options: PropTypes.arrayOf(PropTypes.shape({ value: PropTypes.string, label: PropTypes.string })).isRequired,
  value: PropTypes.string.isRequired,
  onChange: PropTypes.func.isRequired,
  testId: PropTypes.string.isRequired,
};

function MistakeRow({ mistake, onUpdate }) {
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  const mastered = mistake.status === "mastered";

  async function save(patch) {
    setSaving(true);
    setFailed(false);
    const ok = await onUpdate(mistake.id, patch);
    setSaving(false);
    if (!ok) setFailed(true);
  }

  return (
    <li className="rounded-lg border border-slate-200 bg-white p-4" data-testid="mistake-row" data-source={mistake.source_kind}>
      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
        <span className="rounded bg-slate-100 px-2 py-0.5" data-testid="mistake-source">
          {SOURCE_LABELS[mistake.source_kind] || "Added by me"}
        </span>
        <span data-testid="mistake-status">{STATUS_LABELS[mistake.status] || "Open"}</span>
        {mistake.seen_count > 1 ? <span>Missed {mistake.seen_count} times</span> : null}
      </div>
      <p className="mt-2 whitespace-pre-line text-slate-900">{mistake.question_text}</p>
      <dl className="mt-2 grid gap-1 text-sm sm:grid-cols-2">
        {mistake.my_answer ? (
          <div>
            <dt className="text-slate-500">Your answer</dt>
            <dd className="text-rose-700">{mistake.my_answer}</dd>
          </div>
        ) : null}
        {mistake.correct_answer ? (
          <div>
            <dt className="text-slate-500">Correct answer</dt>
            <dd className="text-emerald-700">{mistake.correct_answer}</dd>
          </div>
        ) : null}
      </dl>
      <div className="mt-3 flex flex-wrap items-center gap-3 text-sm">
        <label className="flex items-center gap-2">
          <span className="text-slate-600">Why I missed it</span>
          <select
            className="rounded border border-slate-300 px-2 py-1"
            value={mistake.root_cause || "unknown"}
            disabled={saving}
            data-testid="mistake-root-cause"
            onChange={(e) => save({ root_cause: e.target.value })}
          >
            {ROOT_CAUSES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          className="rounded border border-slate-300 px-3 py-1"
          disabled={saving}
          data-testid="mistake-toggle-mastered"
          onClick={() => save({ status: mastered ? "open" : "mastered" })}
        >
          {mastered ? "Reopen" : "Mark mastered"}
        </button>
        {mistake.topic_id ? (
          <Link
            to={`${topicHref(mistake.topic_id)}`}
            className="font-medium text-blue-700 underline"
            data-testid="mistake-practice-link"
          >
            Practice this topic
          </Link>
        ) : null}
      </div>
      {failed ? (
        <p role="alert" className="mt-2 text-sm text-rose-700">
          {SAVE_ERROR_COPY}
        </p>
      ) : null}
    </li>
  );
}
MistakeRow.propTypes = {
  mistake: PropTypes.shape({
    id: PropTypes.string.isRequired,
    question_text: PropTypes.string,
    my_answer: PropTypes.string,
    correct_answer: PropTypes.string,
    source_kind: PropTypes.string,
    status: PropTypes.string,
    root_cause: PropTypes.string,
    topic_id: PropTypes.string,
    seen_count: PropTypes.number,
  }).isRequired,
  onUpdate: PropTypes.func.isRequired,
};

/** Secondary section: error-type split from mock analytics. Hidden when empty. */
function Patterns() {
  const [data, setData] = useState([]);
  useEffect(() => {
    let live = true;
    api
      .get("/api/study/reports/mistakes?days=90")
      .then((d) => {
        if (live) setData(Array.isArray(d) ? d : d?.items || []);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);
  const donut = useMemo(
    () => data.filter((x) => x?.count > 0).map((x) => ({ label: x.error_type, value: x.count })),
    [data],
  );
  if (!donut.length) return null;
  return (
    <section aria-labelledby="mistake-patterns-heading" className="space-y-2" data-testid="mistake-patterns">
      <h2 id="mistake-patterns-heading" className="font-heading text-xl">
        Patterns
      </h2>
      <ErrorTypeDonut data={donut} />
    </section>
  );
}

export default function Mistakes() {
  const [source, setSource] = useState("");
  const [status, setStatus] = useState("");
  const { items, loading, error, reload, update } = useMistakeBook({ source, status });
  const filtered = Boolean(source || status);

  return (
    <section className="space-y-6" data-testid="mistakes-page">
      <header className="space-y-1">
        <h1 className="font-heading text-3xl">Mistakes</h1>
        <p className="text-sm text-slate-600">
          Every question you get wrong in a mock or practice is saved here and queued for revision.
        </p>
      </header>

      <div className="space-y-2">
        <FilterGroup label="Source" options={SOURCE_FILTERS} value={source} onChange={setSource} testId="mistake-filter-source" />
        <FilterGroup label="Status" options={STATUS_FILTERS} value={status} onChange={setStatus} testId="mistake-filter-status" />
      </div>

      <div aria-live="polite" aria-busy={loading}>
        {loading ? (
          <p className="text-sm text-slate-600" data-testid="mistakes-loading">
            Loading your mistakes…
          </p>
        ) : error ? (
          <div role="alert" className="space-y-2" data-testid="mistakes-error">
            <p className="text-sm text-rose-700">{LOAD_ERROR_COPY}</p>
            <button type="button" className="rounded border border-slate-300 px-3 py-1 text-sm" onClick={reload}>
              Retry
            </button>
          </div>
        ) : items.length === 0 ? (
          <p className="rounded-lg border border-dashed border-slate-300 p-6 text-center text-slate-600" data-testid="mistakes-empty">
            {filtered ? EMPTY_FILTERED_COPY : EMPTY_COPY}
          </p>
        ) : (
          <ul className="space-y-3" data-testid="mistake-list">
            {items.map((m) => (
              <MistakeRow key={m.id} mistake={m} onUpdate={update} />
            ))}
          </ul>
        )}
      </div>

      <Patterns />
    </section>
  );
}
