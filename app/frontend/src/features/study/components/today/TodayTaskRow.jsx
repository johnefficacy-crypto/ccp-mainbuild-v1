import React, { useState } from "react";
import PropTypes from "prop-types";
import { BookOpen, ChevronRight, Lightbulb, PenLine, RotateCcw, Shapes } from "lucide-react";
import { api } from "../../../../lib/api";
import { Eyebrow, Pill } from "../../../../shared/ui/studyos";
import { taskMinutes } from "./sittings";

const STATUS_TONE = {
  completed: "sage",
  in_progress: "ink",
  skipped: "dusk",
  missed: "rose",
  planned: "outline",
};

// Task type is said in words with an icon beside it — never by colour alone.
const TASK_TYPE = {
  concept_learning: { label: "Concept learning", Icon: Lightbulb },
  retrieval_practice: { label: "Retrieval practice", Icon: PenLine },
  revision: { label: "Revision", Icon: RotateCcw },
};

export function taskTypeLabel(taskType) {
  if (!taskType) return "";
  const known = TASK_TYPE[String(taskType).toLowerCase()];
  if (known) return known.label;
  const words = String(taskType).replace(/_/g, " ").trim();
  return words ? words.charAt(0).toUpperCase() + words.slice(1) : "";
}

const META_FONT = { fontFamily: '"IBM Plex Sans", ui-sans-serif, system-ui, sans-serif' };

const STATUS_ACTIONS = [
  { status: "in_progress", label: "In progress" },
  { status: "skipped", label: "Skip" },
  { status: "missed", label: "Mark missed" },
];

// TodayTaskRow — one block of today's plan. Line one is the topic; line two,
// quieter, is subject · task type · minutes. The planner's "why this task"
// sentence sits behind a disclosure, closed by default, and on open also
// fetches the full reasoning via `/api/study/task-reasoning/:task_id`. No
// client-side derivation of reasoning copy — the row only displays what the
// backend returns.
export default function TodayTaskRow({ task: t, onToggle, onSetStatus, showSubject = true }) {
  const [open, setOpen] = useState(false);
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");
  const status = t.status || "planned";
  const isDone = t.done || status === "completed";
  const oneLiner = t.why_this_task_summary || "";
  const topic = t.topic || t.title || t.subject || "";
  const subject = showSubject ? t.subject || "" : "";
  const typeLabel = taskTypeLabel(t.task_type);
  const TypeIcon = TASK_TYPE[String(t.task_type || "").toLowerCase()]?.Icon || Shapes;
  const minutes = taskMinutes(t);
  // The planner stamps every block "Today"; only a different label is news.
  const when = t.time && t.time !== "Today" ? t.time : "";
  const hasMeta = Boolean(subject || typeLabel || minutes || when);

  async function toggleExpand() {
    const next = !open;
    setOpen(next);
    if (next && !detail && !detailLoading) {
      setDetailLoading(true);
      setDetailError("");
      try {
        const d = await api.get(`/api/study/task-reasoning/${t.id}`);
        setDetail(d || null);
      } catch (e) {
        setDetailError("Couldn't load reasoning detail.");
        if (process.env.NODE_ENV !== "production") console.error(e);
      } finally {
        setDetailLoading(false);
      }
    }
  }

  const panelId = `task-reasoning-${t.id}`;
  return (
    <div className="task-row !grid-cols-[22px_1fr_auto]" data-testid={`task-row-${t.id}`}>
      <button
        onClick={onToggle}
        aria-label={isDone ? "Mark task incomplete" : "Mark task complete"}
        className="mt-1.5 outline-none"
      >
        <span
          className={`tick ${isDone ? "done" : ""} ${status === "skipped" ? "skip" : ""}`}
        />
      </button>
      <div className="min-w-0">
        <div
          className={`font-heading text-[17px] leading-snug ${
            isDone ? "line-through text-[#A68057]" : "text-clay-900"
          }`}
          data-testid={`task-topic-${t.id}`}
        >
          {topic}
        </div>
        {t.microtopic ? (
          <div
            className="text-[12.5px] text-clay-700 leading-snug mt-0.5"
            style={META_FONT}
            data-testid={`task-microtopic-${t.id}`}
          >
            {t.microtopic}
          </div>
        ) : null}
        {hasMeta ? (
          <div
            className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[12px] text-clay-700"
            style={META_FONT}
            data-testid={`task-meta-${t.id}`}
          >
            {subject ? (
              <span
                className="inline-flex items-center gap-1 whitespace-nowrap font-semibold text-clay-800"
                data-testid={`task-subject-${t.id}`}
              >
                <BookOpen className="h-3 w-3 shrink-0" aria-hidden="true" />
                {subject}
              </span>
            ) : null}
            {typeLabel ? (
              <span
                className="inline-flex items-center gap-1 whitespace-nowrap"
                data-testid={`task-type-${t.id}`}
              >
                <TypeIcon className="h-3 w-3 shrink-0" aria-hidden="true" />
                {typeLabel}
              </span>
            ) : null}
            {minutes ? (
              <span className="num-mono whitespace-nowrap" data-testid={`task-minutes-${t.id}`}>
                {minutes} min
              </span>
            ) : null}
            {when ? <span className="num-mono whitespace-nowrap">{when}</span> : null}
          </div>
        ) : null}
        <div className="mt-1.5 flex flex-wrap gap-1.5 items-center">
          {STATUS_ACTIONS.map((a) => (
            <button
              key={a.status}
              type="button"
              aria-pressed={status === a.status}
              disabled={status === a.status}
              className={`text-[11px] px-2.5 py-1 rounded-full border font-semibold transition ${
                status === a.status
                  ? "border-[#2E2218] bg-[#2E2218] text-[#F3EADB] cursor-default"
                  : "border-[#E7DECB] text-clay-700 hover:bg-clay-50"
              }`}
              onClick={() => onSetStatus(a.status)}
            >
              {a.label}
            </button>
          ))}
          {oneLiner ? (
            <button
              type="button"
              onClick={toggleExpand}
              aria-expanded={open}
              aria-controls={panelId}
              className="inline-flex items-center gap-1 min-h-[44px] px-2 text-[12px] text-clay-700 hover:text-clay-900"
              style={META_FONT}
              data-testid={`task-reasoning-toggle-${t.id}`}
            >
              <ChevronRight
                className={`h-3 w-3 transition-transform shrink-0 ${open ? "rotate-90" : ""}`}
                aria-hidden="true"
              />
              Why this task
            </button>
          ) : null}
        </div>
        {open ? (
          <div
            id={panelId}
            role="region"
            aria-label="Task reasoning detail"
            className="mt-1 rounded-xl border border-[#E7DECB] bg-[#FBF8F2] p-3 text-[12px] text-clay-800"
            data-testid={`task-reasoning-panel-${t.id}`}
          >
            <p className="leading-snug" data-testid={`task-reasoning-summary-${t.id}`}>
              {oneLiner}
            </p>
            <div className="mt-2">
              {detailLoading ? (
                <p className="text-clay-700">Loading reasoning…</p>
              ) : detailError ? (
                <p className="text-amber-700">{detailError}</p>
              ) : detail ? (
                <div className="space-y-3">
                  {detail.safe_user_copy && detail.safe_user_copy !== oneLiner ? (
                    <p className="text-clay-800">{detail.safe_user_copy}</p>
                  ) : null}
                  {Array.isArray(detail.reasoning_trace) && detail.reasoning_trace.length ? (
                    <div>
                      <Eyebrow>Reasoning trace</Eyebrow>
                      <ul className="mt-1 space-y-1">
                        {detail.reasoning_trace.map((row, i) => (
                          <li key={`${row.rule_key || "trace"}-${i}`} className="flex items-start gap-2">
                            <span className="num-mono text-[10px] uppercase tracking-[0.18em] text-clay-700 mt-0.5 shrink-0">
                              {row.layer || "—"}
                            </span>
                            <span className="text-clay-800">
                              {row.label}
                              {row.status ? (
                                <span className="ml-1 num-mono text-[10px] text-clay-700">
                                  · {row.status}
                                </span>
                              ) : null}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                  {Array.isArray(detail.evidence) && detail.evidence.length ? (
                    <div>
                      <Eyebrow>Evidence</Eyebrow>
                      <ul className="mt-1 space-y-1">
                        {detail.evidence.map((ev, i) => (
                          <li key={`${ev.label || ev.type || "ev"}-${i}`} className="flex items-center gap-2">
                            <span className="num-mono text-[10px] uppercase tracking-[0.18em] text-clay-700 shrink-0">
                              {ev.type || "—"}
                            </span>
                            <span className="text-clay-800">
                              {ev.label}
                              {ev.value !== undefined && ev.value !== null ? (
                                <span className="num-mono text-clay-700"> · {String(ev.value)}</span>
                              ) : null}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                </div>
              ) : (
                <p className="text-clay-700">No reasoning detail available.</p>
              )}
            </div>
          </div>
        ) : null}
      </div>
      <div className="pt-1.5">
        <Pill tone={STATUS_TONE[status] || "outline"}>{status.replace("_", " ")}</Pill>
      </div>
    </div>
  );
}

TodayTaskRow.propTypes = {
  task: PropTypes.shape({
    id: PropTypes.oneOfType([PropTypes.string, PropTypes.number]).isRequired,
    title: PropTypes.string,
    topic: PropTypes.string,
    microtopic: PropTypes.string,
    subject: PropTypes.string,
    task_type: PropTypes.string,
    status: PropTypes.string,
    done: PropTypes.bool,
    time: PropTypes.string,
    why_this_task_summary: PropTypes.string,
  }).isRequired,
  onToggle: PropTypes.func.isRequired,
  onSetStatus: PropTypes.func.isRequired,
  showSubject: PropTypes.bool,
};
