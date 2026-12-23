// ROADMAP-01 — "Syllabus roadmap" section on the Progress tab.
//
// Reads GET /api/study/progress/roadmap for the user's primary exam (the same
// /api/study/target-exam source the Plan page hydrates from) and renders
// subject → macro topic → children (any depth) with a state per row.
//
// SYL-1: the tree is recursive; every node carries a studied chip, a
// "Self-marked" badge and a toggle (PUT/DELETE
// /api/study/roadmap/topics/{id}/self-mark via useApiAction). Each subject and
// the exam show "Covered" and "Mastered" percentages. The Schedule link opens
// Arrange filtered to that topic. NOTES-3: a Study link opens the topic page.
//
// Every threshold shown in the legend comes from the response; nothing here
// hard-codes 50 / 75 / 2 / 14. States are text + icon, never colour alone.
import React, { useCallback, useEffect, useState } from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { api } from "../../../../lib/api";
import useApiAction from "../../../../lib/hooks/useApiAction";
import { topicHref } from "../../../../features/study/topic-note/paths";
import ExamNotReady from "../../../../features/study/components/ExamNotReady";

const PLAN_PATH = "/app/study/plan";

function roadmapPath(examId) {
  return `/api/study/progress/roadmap?exam_id=${encodeURIComponent(examId)}`;
}

/** JOURNEY-1: `?subject=<group_key>` opens the roadmap on one subject. */
function subjectFromLocation() {
  if (typeof window === "undefined") return null;
  return new URLSearchParams(window.location.search).get("subject") || null;
}

/** The payload narrowed to one group; unchanged when the key matches none. */
export function onlySubject(data, groupKey) {
  const subjects = Array.isArray(data?.subjects) ? data.subjects : [];
  const match = groupKey ? subjects.filter((s) => (s.group_key || s.subject_id) === groupKey) : [];
  return match.length ? { ...data, subjects: match } : null;
}

/** Arrange tab on the plan page, filtered to one topic (SYL-1 L5). */
export function arrangeHref(topicId) {
  return `${PLAN_PATH}?tab=arrange&topic_id=${encodeURIComponent(topicId)}`;
}

const STATE_META = {
  mastered: { label: "Mastered", icon: "✓", cls: "border-emerald-300 bg-emerald-50 text-emerald-800" },
  studied: { label: "Studied", icon: "◐", cls: "border-sky-300 bg-sky-50 text-sky-800" },
  not_started: { label: "Not started", icon: "○", cls: "border-neutral-300 bg-white text-neutral-600" },
};

export function StateChip({ state }) {
  const meta = STATE_META[state] || STATE_META.not_started;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${meta.cls}`}
      data-testid="roadmap-state-chip"
      data-state={state}
    >
      <span aria-hidden="true">{meta.icon}</span>
      {meta.label}
    </span>
  );
}
StateChip.propTypes = { state: PropTypes.string };

export function FlagBadge({ children, testId }) {
  return (
    <span
      className="inline-flex items-center rounded border border-amber-300 bg-amber-50 px-1.5 py-0.5 text-xs font-medium text-amber-900"
      data-testid={testId}
    >
      {children}
    </span>
  );
}
FlagBadge.propTypes = { children: PropTypes.node, testId: PropTypes.string };

// Inline SVG sparkline — no chart library. Renders nothing without history.
export function Sparkline({ points, width = 72, height = 20 }) {
  const values = (points || []).map((p) => Number(p?.score)).filter((v) => Number.isFinite(v));
  if (values.length === 0) return null;
  const step = values.length > 1 ? width / (values.length - 1) : 0;
  const y = (v) => height - (Math.max(0, Math.min(100, v)) / 100) * height;
  const d = values.map((v, i) => `${i === 0 ? "M" : "L"}${(i * step).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      className="shrink-0 max-[359px]:hidden"
      role="img"
      aria-label={`Score history, ${values.length} point${values.length === 1 ? "" : "s"}`}
      data-testid="roadmap-sparkline"
    >
      <path d={d} fill="none" stroke="currentColor" strokeWidth="1.5" className="text-neutral-500" />
      {values.length === 1 && <circle cx={0} cy={y(values[0])} r="2" className="fill-neutral-500" />}
    </svg>
  );
}
Sparkline.propTypes = { points: PropTypes.array, width: PropTypes.number, height: PropTypes.number };

export function Legend({ thresholds }) {
  if (!thresholds) return null;
  const { weak_below: weak, mastered_at: mastered, min_attempts: minAttempts, revise_after_days: days } = thresholds;
  return (
    <p className="text-xs text-neutral-600" data-testid="roadmap-legend">
      <span className="font-medium">Mastered</span>: score {mastered}+ after {minAttempts}+ attempts ·{" "}
      <span className="font-medium">Weak</span>: below {weak} after {minAttempts}+ attempts ·{" "}
      <span className="font-medium">Revise</span>: mastered, not practised for more than {days} days
    </p>
  );
}
Legend.propTypes = { thresholds: PropTypes.object };

// SYL-UX-1: one metadata helper for every row type. Keeps only the fields that
// are present, so the line never has a leading, trailing or doubled separator.
export const META_SEPARATOR = " · ";

/** The fields worth showing: drops null / undefined / false / "" entries. */
export function presentMetaFields(fields) {
  return (fields || []).filter(
    (f) => f && f.content !== null && f.content !== undefined && f.content !== false && f.content !== "",
  );
}

/** Plain-text join of the present fields (used for tests and labels). */
export function joinMeta(fields) {
  return presentMetaFields(fields)
    .map((f) => f.content)
    .join(META_SEPARATOR);
}

function MetaLine({ fields }) {
  const present = presentMetaFields(fields);
  if (present.length === 0) return null;
  return (
    <span className="text-xs text-neutral-600" data-testid="roadmap-row-meta">
      {present.map((f, i) => (
        <React.Fragment key={f.key}>
          {i > 0 && <span aria-hidden="true">{META_SEPARATOR}</span>}
          <span data-testid={f.testId}>{f.content}</span>
        </React.Fragment>
      ))}
    </span>
  );
}
MetaLine.propTypes = { fields: PropTypes.array };

/** Trailing fields of a macro row, in display order. */
export function macroMetaFields(macro) {
  const attempts = Number(macro.attempts);
  return [
    {
      key: "score",
      testId: "roadmap-score",
      content: macro.score == null ? null : `Score ${Math.round(macro.score)}`,
    },
    {
      key: "attempts",
      content:
        macro.attempts == null || !Number.isFinite(attempts)
          ? null
          : `${attempts} attempt${attempts === 1 ? "" : "s"}`,
    },
  ];
}

/** Trailing fields of a node row (any depth below a macro). */
export function nodeMetaFields(node) {
  const done = node.completed_tasks || 0;
  return [{ key: "tasks", content: `${done} task${done === 1 ? "" : "s"} done` }];
}

// SYL-UX-1: every row in a subject group shares this column template, so the
// state chip, name, metadata and actions line up whatever the depth. Below lg
// the name and metadata stack beside the chip column, and the actions take a
// full-width row underneath; the chip column and the action slots keep their
// fixed widths, so chips and buttons still line up from row to row.
const ROW_GRID =
  "grid grid-cols-[6.5rem_minmax(0,1fr)] gap-x-3 gap-y-1 lg:grid-cols-[7.5rem_minmax(0,1fr)_15rem_14.5rem] lg:items-center";
const CELL_STATE = "col-start-1 row-start-1 row-span-2 flex flex-wrap content-start items-start gap-1 lg:row-span-1 lg:content-center";
const CELL_NAME = "col-start-2 row-start-1 min-w-0 break-words";
const CELL_META = "col-start-2 row-start-2 flex min-w-0 flex-wrap items-center gap-2 lg:col-start-3 lg:row-start-1";
const CELL_ACTIONS =
  "col-span-2 col-start-1 row-start-3 grid grid-cols-[6.5rem_3rem_4rem] items-center gap-x-2 lg:col-span-1 lg:col-start-4 lg:row-start-1";

/** Indent for a row's depth, applied inside the name column only. */
function indentStyle(depth) {
  return depth > 0 ? { paddingLeft: `${depth}rem` } : undefined;
}

function ScheduleLink({ topicId, name }) {
  return (
    <Link
      to={arrangeHref(topicId)}
      className="text-xs font-medium text-sky-700 underline-offset-2 hover:underline"
      aria-label={`Schedule ${name || "this topic"} on your plan`}
      data-testid="roadmap-schedule-link"
    >
      Schedule
    </Link>
  );
}
ScheduleLink.propTypes = { topicId: PropTypes.string.isRequired, name: PropTypes.string };

/** NOTES-3: the topic page, whether or not a note exists yet. */
function StudyLink({ topicId, name }) {
  return (
    <Link
      to={topicHref(topicId)}
      className="text-xs font-medium text-sky-700 underline-offset-2 hover:underline"
      aria-label={`Study ${name || "this topic"}`}
      data-testid="roadmap-study-link"
    >
      Study
    </Link>
  );
}
StudyLink.propTypes = { topicId: PropTypes.string.isRequired, name: PropTypes.string };

function SelfMarkedBadge({ node }) {
  if (!node.self_marked) return null;
  return (
    <span
      className="inline-flex items-center rounded border border-sky-300 bg-white px-1.5 py-0.5 text-xs font-medium text-sky-800"
      data-testid="roadmap-self-marked-badge"
    >
      Self-marked
    </span>
  );
}
SelfMarkedBadge.propTypes = { node: PropTypes.object.isRequired };

function SelfMarkControl({ node, onToggle, busy }) {
  const marked = Boolean(node.self_marked);
  return (
    <button
      type="button"
      className="w-full rounded border border-neutral-300 px-1.5 py-0.5 text-center text-xs text-neutral-800 disabled:opacity-60"
      aria-pressed={marked}
      aria-label={`${marked ? "Unmark" : "Mark"} ${node.name || "this topic"} as studied`}
      onClick={() => onToggle(node)}
      disabled={busy}
      data-testid="roadmap-self-mark-toggle"
    >
      {marked ? "Unmark" : "Mark studied"}
    </button>
  );
}
SelfMarkControl.propTypes = {
  node: PropTypes.object.isRequired,
  onToggle: PropTypes.func.isRequired,
  busy: PropTypes.bool,
};

function ChildList({ parent, nodes, onToggle, busy, depth }) {
  return (
    <ul className="mt-1" aria-label={`${parent.name} subtopics`}>
      {nodes.map((n) => (
        <TopicNode key={n.topic_id} node={n} onToggle={onToggle} busy={busy} depth={depth} />
      ))}
    </ul>
  );
}
ChildList.propTypes = {
  parent: PropTypes.object.isRequired,
  nodes: PropTypes.array.isRequired,
  onToggle: PropTypes.func.isRequired,
  busy: PropTypes.bool,
  depth: PropTypes.number.isRequired,
};

// A node below a macro, at any depth: studied state only — no score or flags.
function TopicNode({ node, onToggle, busy, depth }) {
  const [open, setOpen] = useState(false);
  const children = node.children || [];
  return (
    <li className="py-1.5" data-testid="roadmap-node-row" data-level={node.level || ""}>
      <div className={ROW_GRID}>
        <div className={CELL_STATE}>
          <StateChip state={node.state} />
          <SelfMarkedBadge node={node} />
        </div>
        <div className={`${CELL_NAME} text-sm text-neutral-800`} style={indentStyle(depth)}>
          {children.length > 0 ? (
            <button
              type="button"
              className="text-left"
              aria-expanded={open}
              onClick={() => setOpen((v) => !v)}
            >
              <span aria-hidden="true">{open ? "▾ " : "▸ "}</span>
              {node.name}
            </button>
          ) : (
            node.name
          )}
          {node.is_high_yield && (
            <span className="ml-2 text-xs font-medium text-violet-700" data-testid="roadmap-high-yield">
              <span aria-hidden="true">★ </span>High-yield
            </span>
          )}
        </div>
        <div className={CELL_META}>
          <MetaLine fields={nodeMetaFields(node)} />
        </div>
        <div className={CELL_ACTIONS}>
          <SelfMarkControl node={node} onToggle={onToggle} busy={busy} />
          <StudyLink topicId={node.topic_id} name={node.name} />
          <ScheduleLink topicId={node.topic_id} name={node.name} />
        </div>
      </div>
      {open && children.length > 0 && (
        <ChildList parent={node} nodes={children} onToggle={onToggle} busy={busy} depth={depth + 1} />
      )}
    </li>
  );
}
TopicNode.propTypes = {
  node: PropTypes.object.isRequired,
  onToggle: PropTypes.func.isRequired,
  busy: PropTypes.bool,
  depth: PropTypes.number.isRequired,
};

function MacroRow({ macro, onToggle, busy }) {
  const [open, setOpen] = useState(false);
  const children = macro.children || [];
  return (
    <li className="border-t border-neutral-100 py-2" data-testid="roadmap-macro-row">
      <div className={ROW_GRID}>
        <div className={CELL_STATE}>
          <StateChip state={macro.state} />
          {macro.weak && <FlagBadge testId="roadmap-weak-badge">Weak</FlagBadge>}
          {macro.revise && <FlagBadge testId="roadmap-revise-badge">Revise</FlagBadge>}
          <SelfMarkedBadge node={macro} />
        </div>
        <div className={CELL_NAME}>
          {children.length > 0 ? (
            <button
              type="button"
              className="text-left text-sm font-medium text-neutral-900"
              aria-expanded={open}
              onClick={() => setOpen((v) => !v)}
            >
              <span aria-hidden="true">{open ? "▾ " : "▸ "}</span>
              {macro.name}
            </button>
          ) : (
            <span className="text-sm font-medium text-neutral-900">{macro.name}</span>
          )}
        </div>
        <div className={CELL_META}>
          <MetaLine fields={macroMetaFields(macro)} />
          <Sparkline points={macro.history} />
        </div>
        <div className={CELL_ACTIONS}>
          <SelfMarkControl node={macro} onToggle={onToggle} busy={busy} />
          <StudyLink topicId={macro.topic_id} name={macro.name} />
          <ScheduleLink topicId={macro.topic_id} name={macro.name} />
        </div>
      </div>
      {open && children.length > 0 && (
        <ChildList parent={macro} nodes={children} onToggle={onToggle} busy={busy} depth={1} />
      )}
    </li>
  );
}
MacroRow.propTypes = {
  macro: PropTypes.object.isRequired,
  onToggle: PropTypes.func.isRequired,
  busy: PropTypes.bool,
};

function pct(value) {
  const n = Number(value);
  return Number.isFinite(n) ? `${Math.round(n)}%` : "0%";
}

function Percentages({ rollup, testId }) {
  return (
    <span className="text-xs font-medium text-neutral-800" data-testid={testId}>
      Covered {pct(rollup?.pct_covered)} · Mastered {pct(rollup?.pct_mastered)}
    </span>
  );
}
Percentages.propTypes = { rollup: PropTypes.object, testId: PropTypes.string };

function SubjectBlock({ subject, onToggle, busy }) {
  const [open, setOpen] = useState(false);
  const r = subject.rollup || {};
  return (
    <div className="rounded-lg border border-neutral-200 bg-white" data-testid="roadmap-subject">
      <button
        type="button"
        className="flex w-full flex-col gap-1 px-3 py-2 text-left sm:flex-row sm:items-center sm:justify-between"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        <span className="font-medium text-neutral-900">
          <span aria-hidden="true">{open ? "▾ " : "▸ "}</span>
          {subject.name}
        </span>
        <span className="flex flex-col gap-0.5 sm:items-end">
          <Percentages rollup={r} testId="roadmap-subject-percentages" />
          <span className="text-xs text-neutral-600">
            {r.studied || 0} studied · {r.not_started || 0} not started
            {r.weak_count ? ` · ${r.weak_count} weak` : ""}
            {r.revise_count ? ` · ${r.revise_count} to revise` : ""}
          </span>
        </span>
      </button>
      {open &&
        (Array.isArray(subject.subject_groups) && subject.subject_groups.length > 0 ? (
          <div className="space-y-2 px-3 pb-2">
            {subject.subject_groups.map((sg) => (
              <section key={sg.subject_id} data-testid="roadmap-subject-group">
                <h4 className="flex flex-col gap-0.5 pt-1 text-sm font-medium text-neutral-800 sm:flex-row sm:items-center sm:justify-between">
                  <span>{sg.name}</span>
                  <Percentages rollup={sg.rollup} testId="roadmap-subject-group-percentages" />
                </h4>
                <ul>
                  {(sg.macros || []).map((m) => (
                    <MacroRow key={m.topic_id} macro={m} onToggle={onToggle} busy={busy} />
                  ))}
                </ul>
              </section>
            ))}
          </div>
        ) : (
          <ul className="px-3 pb-2">
            {(subject.macros || []).map((m) => (
              <MacroRow key={m.topic_id} macro={m} onToggle={onToggle} busy={busy} />
            ))}
          </ul>
        ))}
    </div>
  );
}
SubjectBlock.propTypes = {
  subject: PropTypes.object.isRequired,
  onToggle: PropTypes.func.isRequired,
  busy: PropTypes.bool,
};

function nodeHasEvidence(node) {
  return (
    node.state !== "not_started" ||
    Boolean(node.studied) ||
    (node.children || []).some(nodeHasEvidence)
  );
}

function hasAnyEvidence(subjects) {
  return subjects.some((s) => (s.macros || []).some(nodeHasEvidence));
}

/** The payload with one node's self-mark flipped (optimistic view only). */
export function withSelfMark(data, topicId, marked) {
  const patch = (node) => {
    let next = node;
    if (node.topic_id === topicId) {
      const sources = (node.studied_sources || []).filter((s) => s !== "self");
      if (marked) sources.push("self");
      next = {
        ...node,
        self_marked: marked,
        studied_sources: sources,
        studied: sources.length > 0,
        state:
          marked && node.state === "not_started"
            ? "studied"
            : !marked && node.state === "studied" && sources.length === 0 && !node.attempts
              ? "not_started"
              : node.state,
      };
    }
    const children = next.children || [];
    return children.length ? { ...next, children: children.map(patch) } : next;
  };
  return {
    ...data,
    subjects: (data?.subjects || []).map((s) => ({
      ...s,
      macros: (s.macros || []).map(patch),
      ...(Array.isArray(s.subject_groups)
        ? {
            subject_groups: s.subject_groups.map((sg) => ({
              ...sg,
              macros: (sg.macros || []).map(patch),
            })),
          }
        : {}),
    })),
  };
}

// Presentational: renders a loaded roadmap payload.
export function SyllabusRoadmapView({ data, onToggleSelfMark, busy }) {
  const subjects = Array.isArray(data?.subjects) ? data.subjects : [];
  const onToggle = onToggleSelfMark || (() => {});
  return (
    <div className="space-y-3">
      <Legend thresholds={data?.thresholds} />
      {data?.rollup && <Percentages rollup={data.rollup} testId="roadmap-exam-percentages" />}
      {!hasAnyEvidence(subjects) && (
        <p className="text-sm text-neutral-700" data-testid="roadmap-empty">
          Nothing practised yet — practice, mocks, completed plan tasks and your own ticks fill
          this in as you go.
        </p>
      )}
      {subjects.map((s) => (
        <SubjectBlock
          key={s.group_key || s.subject_id}
          subject={s}
          onToggle={onToggle}
          busy={busy}
        />
      ))}
    </div>
  );
}
SyllabusRoadmapView.propTypes = {
  data: PropTypes.object,
  onToggleSelfMark: PropTypes.func,
  busy: PropTypes.bool,
};

// Container: primary exam → roadmap, with loading / 409 / error / retry states.
export default function SyllabusRoadmap() {
  const [status, setStatus] = useState("loading"); // loading | ready | no_exam | not_ready | error
  const [data, setData] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const [examId, setExamId] = useState(null);
  const [exam, setExam] = useState(null);
  const [subjectKey, setSubjectKey] = useState(subjectFromLocation);
  const { run, busy } = useApiAction();

  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  // Self-mark: optimistic flip, then a quiet refetch so state and the Covered
  // percentages come from the backend's derivation, not a client guess.
  const toggleSelfMark = useCallback(
    async (node) => {
      if (!data) return;
      const previous = data;
      const marked = !node.self_marked;
      const path = `/api/study/roadmap/topics/${encodeURIComponent(node.topic_id)}/self-mark`;
      const result = await run({
        optimistic: () => setData(withSelfMark(previous, node.topic_id, marked)),
        action: () => (marked ? api.put(path, {}) : api.del(path)),
        rollback: () => setData(previous),
        errorMessage: "Couldn't update that topic — nothing was changed.",
      });
      if (result.ok && examId) {
        try {
          setData(await api.get(roadmapPath(examId)));
        } catch {
          // The optimistic view stands; the next load reconciles.
        }
      }
    },
    [data, examId, run],
  );

  useEffect(() => {
    let cancelled = false;
    setStatus("loading");
    (async () => {
      try {
        const target = await api.get("/api/study/target-exam");
        const id = target?.selected_exam?.id;
        if (!id) {
          if (!cancelled) setStatus("no_exam");
          return;
        }
        if (!cancelled) setExam(target.selected_exam);
        const body = await api.get(roadmapPath(id));
        if (cancelled) return;
        setExamId(id);
        setData(body);
        setStatus("ready");
      } catch (e) {
        if (cancelled) return;
        setStatus(e?.status === 409 ? "not_ready" : "error");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  const narrowed = onlySubject(data, subjectKey);

  return (
    <section className="space-y-3" aria-labelledby="roadmap-heading" data-testid="syllabus-roadmap">
      <h3 id="roadmap-heading" className="font-heading text-lg font-semibold">
        Syllabus roadmap
      </h3>
      {status === "loading" && (
        <p role="status" className="text-sm text-neutral-600">
          Loading your roadmap…
        </p>
      )}
      {status === "no_exam" && (
        <p className="text-sm text-neutral-700" data-testid="roadmap-no-exam">
          Choose your exam on the <Link to={PLAN_PATH} className="underline">Plan page</Link> to see your roadmap.
        </p>
      )}
      {status === "not_ready" && (
        <div data-testid="roadmap-not-ready">
          <ExamNotReady examSlug={exam?.slug} examName={exam?.name} compact />
        </div>
      )}
      {status === "error" && (
        <div className="flex flex-wrap items-center gap-3" role="alert" data-testid="roadmap-error">
          <p className="text-sm text-neutral-700">Your roadmap didn&apos;t load.</p>
          <button
            type="button"
            className="rounded border px-2 py-1 text-sm"
            onClick={retry}
            data-testid="roadmap-retry"
          >
            Try again
          </button>
        </div>
      )}
      {status === "ready" && narrowed && (
        <div className="flex flex-wrap items-center gap-3" data-testid="roadmap-subject-filter">
          <p className="text-sm text-neutral-700">Showing one subject.</p>
          <button type="button" className="text-sm underline" onClick={() => setSubjectKey(null)}>
            Show the whole syllabus
          </button>
        </div>
      )}
      {status === "ready" && (
        <SyllabusRoadmapView data={narrowed || data} onToggleSelfMark={toggleSelfMark} busy={busy} />
      )}
    </section>
  );
}
