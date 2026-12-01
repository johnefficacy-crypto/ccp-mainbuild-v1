import React, { useState } from "react";
import PropTypes from "prop-types";
import { ChevronDown, ChevronRight } from "lucide-react";
import { basisNote } from "./PyqSummaryCharts";

// Subject-first view of the PYQ Explorer: subject tabs, then the subject's
// topics (how many PYQs, what share of the subject, which years they appeared
// in), each expandable to its microtopics. Rows that can launch carry a
// Practice button; the launch mode comes from the API, never inferred here.

function sharePct(questions, subjectTotal) {
  if (!subjectTotal) return null;
  return Math.round((questions / subjectTotal) * 1000) / 10;
}

function countLine(questions, pct) {
  const count = `${questions.toLocaleString("en-IN")} PYQ${questions === 1 ? "" : "s"}`;
  return pct == null ? count : `${count} · ${pct}% of subject`;
}

export function appearsEveryYear(years, yearsAvailable) {
  return yearsAvailable.length >= 2 && years.length === yearsAvailable.length;
}

function YearsStrip({ years, yearsAvailable }) {
  if (yearsAvailable.length === 0) return null;
  const seen = new Set(years);
  const appeared = yearsAvailable.filter((y) => seen.has(y));
  return (
    <div
      className="flex items-center gap-[3px]"
      role="img"
      aria-label={appeared.length ? `Appeared in ${appeared.join(", ")}` : "No year recorded"}
      data-testid="pyq-years-strip"
    >
      {yearsAvailable.map((y) => (
        <span
          key={y}
          title={String(y)}
          data-year={y}
          data-filled={seen.has(y) ? "true" : "false"}
          className={`h-2.5 w-2.5 rounded-[2px] border ${
            seen.has(y) ? "bg-clay-700 border-clay-700" : "bg-transparent border-clay-200"
          }`}
        />
      ))}
    </div>
  );
}

YearsStrip.propTypes = {
  years: PropTypes.arrayOf(PropTypes.number).isRequired,
  yearsAvailable: PropTypes.arrayOf(PropTypes.number).isRequired,
};

function TopicLine({ row, pct, yearsAvailable, onPractice, practicing, practiceDisabled, indent, toggle }) {
  const years = row.years || [];
  return (
    <div
      className={`flex flex-wrap items-center gap-x-3 gap-y-1.5 py-2.5 ${indent ? "pl-7" : ""}`}
      data-testid={indent ? "pyq-microtopic-row" : "pyq-topic-row"}
      data-topic-id={row.topic_id}
    >
      <div className="flex items-start gap-1.5 min-w-0 flex-1 basis-56">
        {toggle || (indent ? null : <span className="w-4 shrink-0" />)}
        <div className="min-w-0">
          <div className={`truncate ${indent ? "text-sm" : "text-sm font-medium"}`} title={row.topic_name}>
            {row.topic_name}
          </div>
          <div className="font-mono text-[11px] text-muted-foreground">{countLine(row.questions, pct)}</div>
        </div>
      </div>
      <div className="flex items-center gap-2 shrink-0">
        <YearsStrip years={years} yearsAvailable={yearsAvailable} />
        {appearsEveryYear(years, yearsAvailable) ? (
          <span className="pill pill-sage text-[10px]" data-testid="pyq-every-year">
            Every year
          </span>
        ) : null}
      </div>
      <div className="w-20 shrink-0 text-right">
        {row.practice_enabled ? (
          <button
            type="button"
            className="btn btn-ghost text-xs disabled:opacity-40"
            onClick={() => onPractice(row)}
            disabled={practiceDisabled}
            data-testid="pyq-topic-practice-btn"
          >
            {practicing ? "Starting…" : "Practice"}
          </button>
        ) : null}
      </div>
    </div>
  );
}

const rowShape = PropTypes.shape({
  topic_id: PropTypes.string.isRequired,
  topic_name: PropTypes.string,
  questions: PropTypes.number.isRequired,
  years: PropTypes.arrayOf(PropTypes.number),
  practice_enabled: PropTypes.bool,
  practice_mode: PropTypes.string,
});

TopicLine.propTypes = {
  row: rowShape.isRequired,
  pct: PropTypes.number,
  yearsAvailable: PropTypes.arrayOf(PropTypes.number).isRequired,
  onPractice: PropTypes.func.isRequired,
  practicing: PropTypes.bool,
  practiceDisabled: PropTypes.bool,
  indent: PropTypes.bool,
  toggle: PropTypes.node,
};

function TopicRow({ topic, subjectTotal, yearsAvailable, onPractice, practicingId, practiceDisabled }) {
  const [open, setOpen] = useState(false);
  const micro = topic.microtopics || [];
  const toggle =
    micro.length > 0 ? (
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label={`${open ? "Hide" : "Show"} topics under ${topic.topic_name}`}
        className="mt-0.5 shrink-0 text-clay-600 hover:text-clay-900"
        data-testid="pyq-topic-expand"
      >
        {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
      </button>
    ) : null;
  return (
    <li className="border-b border-clay-100/80 last:border-0">
      <TopicLine
        row={topic}
        pct={topic.share_of_subject_pct ?? sharePct(topic.questions, subjectTotal)}
        yearsAvailable={yearsAvailable}
        onPractice={onPractice}
        practicing={practicingId === topic.topic_id}
        practiceDisabled={practiceDisabled}
        toggle={toggle}
      />
      {open && micro.length > 0 ? (
        <div className="pb-1.5">
          {micro.map((m) => (
            <TopicLine
              key={m.topic_id}
              row={m}
              pct={sharePct(m.questions, subjectTotal)}
              yearsAvailable={yearsAvailable}
              onPractice={onPractice}
              practicing={practicingId === m.topic_id}
              practiceDisabled={practiceDisabled}
              indent
            />
          ))}
        </div>
      ) : null}
    </li>
  );
}

TopicRow.propTypes = {
  topic: PropTypes.shape({
    topic_id: PropTypes.string.isRequired,
    topic_name: PropTypes.string,
    questions: PropTypes.number.isRequired,
    share_of_subject_pct: PropTypes.number,
    microtopics: PropTypes.arrayOf(rowShape),
  }).isRequired,
  subjectTotal: PropTypes.number,
  yearsAvailable: PropTypes.arrayOf(PropTypes.number).isRequired,
  onPractice: PropTypes.func.isRequired,
  practicingId: PropTypes.string,
  practiceDisabled: PropTypes.bool,
};

export default function PyqSubjectTopics({
  subjects,
  topics,
  yearsAvailable,
  totalQuestions,
  activeSubjectId,
  onSubjectChange,
  onPractice,
  practicingId,
  practiceDisabled,
}) {
  if (!subjects || subjects.length === 0) return null;
  const active = subjects.find((s) => s.subject_id === activeSubjectId) || subjects[0];
  const rows = (topics || []).filter((t) => t.subject_id === active.subject_id);
  const note = basisNote(
    subjects.reduce((s, r) => s + r.questions, 0),
    totalQuestions
  );

  return (
    <div className="soft-card rounded-2xl p-4" data-testid="pyq-subject-topics">
      <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Subjects">
        {subjects.map((s) => {
          const selected = s.subject_id === active.subject_id;
          return (
            <button
              key={s.subject_id}
              type="button"
              role="tab"
              aria-selected={selected}
              onClick={() => onSubjectChange(s.subject_id)}
              data-testid="pyq-subject-tab"
              className={`pill text-xs ${selected ? "pill-ink" : "pill-outline hover:bg-clay-50"}`}
            >
              {s.subject_name} <span className="font-mono opacity-80">{s.questions.toLocaleString("en-IN")}</span>
            </button>
          );
        })}
      </div>

      <ul className="mt-3" role="tabpanel" aria-label={`${active.subject_name} topics`}>
        {rows.map((t) => (
          <TopicRow
            key={t.topic_id}
            topic={t}
            subjectTotal={active.questions}
            yearsAvailable={yearsAvailable || []}
            onPractice={onPractice}
            practicingId={practicingId}
            practiceDisabled={practiceDisabled}
          />
        ))}
      </ul>

      {note ? (
        <div className="mt-3 text-[11px] text-muted-foreground" data-testid="pyq-subject-topics-basis">
          {note}
        </div>
      ) : null}
    </div>
  );
}

PyqSubjectTopics.propTypes = {
  subjects: PropTypes.arrayOf(
    PropTypes.shape({
      subject_id: PropTypes.string.isRequired,
      subject_name: PropTypes.string.isRequired,
      questions: PropTypes.number.isRequired,
    })
  ),
  topics: PropTypes.array,
  yearsAvailable: PropTypes.arrayOf(PropTypes.number),
  totalQuestions: PropTypes.number,
  activeSubjectId: PropTypes.string,
  onSubjectChange: PropTypes.func.isRequired,
  onPractice: PropTypes.func.isRequired,
  practicingId: PropTypes.string,
  practiceDisabled: PropTypes.bool,
};
