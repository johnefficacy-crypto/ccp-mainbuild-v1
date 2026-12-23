import React, { useEffect, useState } from "react";
import { Plus, Trophy } from "lucide-react";
import { api } from "../../lib/api";
import {
  Eyebrow,
  Pill,
  StatusDot,
  StudyCard,
  SectionHeader,
} from "../../shared/ui/studyos";
import useApiAction from "../../lib/hooks/useApiAction";
import { validateMockForm } from "./mocks/validateMockForm";
import OptionInsightsCard from "../../features/exams/OptionInsightsCard";
import TrapDrillLauncher from "../../features/exams/TrapDrillLauncher";
import GeneratedMockLauncher from "./mocks/GeneratedMockLauncher";

// ── Helpers ──────────────────────────────────────────────────────────────
const ERROR_ROWS = [
  { k: "concept", label: "Concept gap", color: "#7A3925" },
  { k: "calc", label: "Calculation error", color: "#6F5A22" },
  { k: "time", label: "Time pressure", color: "#524864" },
  { k: "misread", label: "Misread question", color: "#6C5038" },
  { k: "guess", label: "Guesswork", color: "#A68057" },
];

const CORRECTION_LABEL = {
  concept_gap: { label: "Concept gap", tone: "rose" },
  memory_gap: { label: "Memory gap", tone: "amber" },
  careless: { label: "Careless", tone: "clay" },
  speed_issue: { label: "Speed issue", tone: "dusk" },
  option_trap: { label: "Option trap", tone: "outline" },
};

const STATE_PILL = {
  scheduled: { tone: "outline", label: "scheduled" },
  unreviewed: { tone: "amber", label: "unreviewed" },
  reviewed: { tone: "sage", label: "reviewed" },
  correction_drafted: { tone: "sage", label: "corrected" },
};

// Where an attempt came from, in the learner's words (MOCKS-UX-1 D2).
const SOURCE_PILL = {
  platform_attempt: { tone: "sage", label: "Taken here" },
  manual_log: { tone: "outline", label: "Logged by you" },
};

// An id is never a label. Anything carrying a UUID is dropped, not shown.
const UUID_RE = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
export function safeLabel(value) {
  if (typeof value !== "string") return null;
  const text = value.trim();
  return text && !UUID_RE.test(text) ? text : null;
}

const DAY_FORMAT = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  timeZone: "Asia/Kolkata",
});
// "12 Dec", or null when the mock carries no usable date.
export function formatDay(iso) {
  const d = iso ? new Date(iso) : null;
  return d && !Number.isNaN(d.getTime()) ? DAY_FORMAT.format(d) : null;
}

function signed(n) {
  return `${n > 0 ? "+" : ""}${n}%`;
}

// A topic the learner typed is shown as theirs, at most this many characters.
const OWN_TOPIC_MAX = 60;
export function ownTopicText(value) {
  const chars = Array.from(safeLabel(value) || "");
  if (!chars.length) return null;
  return chars.length > OWN_TOPIC_MAX
    ? `${chars.slice(0, OWN_TOPIC_MAX - 1).join("").trimEnd()}…`
    : chars.join("");
}

// The stat row's two kinds, never mixed: score over full mocks, or accuracy
// over part-paper tests when there is no full mock.
const STAT_COPY = {
  full: { title: "Full mocks", noun: "mock", average: "Average", best: "Best" },
  practice: {
    title: "Topic & subject tests",
    noun: "test",
    average: "Average accuracy",
    best: "Best accuracy",
  },
};

function mocksEyebrow(summary) {
  const { noun } = STAT_COPY[summary.kind] || STAT_COPY.full;
  const count = `${summary.count} ${noun}${summary.count === 1 ? "" : "s"}`;
  const exam = safeLabel(summary.exam_name);
  return exam ? `${exam} · ${count}` : count;
}

// Fallback list used only if both `/api/recruitments` and the exam
// intelligence catalogue are unavailable. Kept short and deliberately
// unmarked as canonical — production-active slugs come from the network.
const EXAM_SLUG_FALLBACK = [
  "ssc-cgl-2026",
  "ibps-po-xv",
  "rbi-grade-b-2026",
  "upsc-cse-2026",
  "sbi-clerk-2026",
];

// ── Mocks page ───────────────────────────────────────────────────────────
export default function Mocks() {
  const [items, setItems] = useState([]);
  const [trend, setTrend] = useState([]);
  // The stat row, computed by the server for the target exam: its full mocks,
  // or its topic and short tests when there are none. Null with neither.
  const [summary, setSummary] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [loadingAnalysis, setLoadingAnalysis] = useState(false);
  const [open, setOpen] = useState(false);
  const [examSlugs, setExamSlugs] = useState(EXAM_SLUG_FALLBACK);
  // The aspirant's target EXAM (exam-master slug), which the trap drill and the
  // distractor insights are scoped to. Distinct from `examSlugs` above, which
  // are recruitment slugs for the log-a-mock form and never identify an exam.
  const [targetExamSlug, setTargetExamSlug] = useState(null);
  const [form, setForm] = useState({
    name: "",
    exam_slug: "",
    score: "",
    max_score: 200,
    duration_min: 60,
    attempted: "",
    correct: "",
    weak: "",
    error_concept: "",
    error_calc: "",
    error_time: "",
    error_misread: "",
    error_guess: "",
  });
  const [err, setErr] = useState("");
  const [formError, setFormError] = useState("");
  const { run: runMockAction } = useApiAction();

  async function loadList() {
    try {
      const d = await api.get("/api/study/mocks");
      const list = Array.isArray(d?.items) ? d.items : [];
      setItems(list);
      setTrend(Array.isArray(d?.trend) ? d.trend : []);
      setSummary(d?.stats?.count ? d.stats : null);
      setSelectedId((prev) => prev ?? (list[0]?.id ?? null));
    } catch (e) {
      setErr("Could not load mocks.");
      if (process.env.NODE_ENV !== "production") console.error(e);
    }
  }

  async function loadAnalysis(id) {
    if (!id) return;
    setLoadingAnalysis(true);
    try {
      const d = await api.get(`/api/study/mocks/${id}/analysis`);
      setAnalysis(d);
    } catch (e) {
      setAnalysis(null);
      if (process.env.NODE_ENV !== "production") console.error(e);
    } finally {
      setLoadingAnalysis(false);
    }
  }

  useEffect(() => {
    loadList();
  }, []);

  // Load the live recruitment catalogue for the exam dropdown so the list
  // does not rot when admins add or close cycles. Best-effort: failure
  // silently keeps the static fallback so new mocks can still be logged.
  useEffect(() => {
    let cancelled = false;
    api
      .get("/api/recruitments")
      .then((d) => {
        if (cancelled) return;
        const slugs = (Array.isArray(d?.items) ? d.items : [])
          .map((r) => r?.slug)
          .filter((s) => typeof s === "string" && s.length > 0);
        if (slugs.length) {
          setExamSlugs(Array.from(new Set(slugs)));
          // Pre-fill the form's exam_slug to the user's top match (first row)
          // — much more accurate than the hardcoded SSC CGL default.
          setForm((prev) => (prev.exam_slug ? prev : { ...prev, exam_slug: slugs[0] }));
        } else {
          setForm((prev) =>
            prev.exam_slug ? prev : { ...prev, exam_slug: EXAM_SLUG_FALLBACK[0] },
          );
        }
      })
      .catch(() => {
        setForm((prev) =>
          prev.exam_slug ? prev : { ...prev, exam_slug: EXAM_SLUG_FALLBACK[0] },
        );
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Same source the Study plan and Answer writing surfaces hydrate from. No
  // target exam, or a failed read, simply leaves the trap-practice block out.
  useEffect(() => {
    let cancelled = false;
    api
      .get("/api/study/target-exam")
      .then((d) => {
        if (!cancelled) setTargetExamSlug(d?.selected_exam?.slug || null);
      })
      .catch(() => {
        if (!cancelled) setTargetExamSlug(null);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (selectedId) loadAnalysis(selectedId);
    else setAnalysis(null);
  }, [selectedId]);

  async function submit(e) {
    e.preventDefault();
    const validation = validateMockForm(form);
    if (!validation.ok) {
      setFormError(validation.message);
      return;
    }
    setFormError("");
    const errorPatterns = {};
    ["concept", "calc", "time", "misread", "guess"].forEach((k) => {
      const v = Number(form[`error_${k}`]);
      if (!Number.isNaN(v) && v > 0) errorPatterns[k] = v;
    });
    try {
      await api.post("/api/study/mocks", {
        name: form.name,
        exam_slug: form.exam_slug,
        score: Number(form.score),
        max_score: Number(form.max_score),
        duration_min: Number(form.duration_min),
        attempted: Number(form.attempted),
        correct: Number(form.correct),
        weak_topics: form.weak
          ? form.weak.split(",").map((s) => s.trim()).filter(Boolean)
          : [],
        error_patterns: errorPatterns,
      });
      setOpen(false);
      setForm({
        ...form,
        name: "",
        score: "",
        attempted: "",
        correct: "",
        weak: "",
        error_concept: "",
        error_calc: "",
        error_time: "",
        error_misread: "",
        error_guess: "",
      });
      loadList();
    } catch (ex) {
      setErr("Could not log mock.");
      if (process.env.NODE_ENV !== "production") console.error(ex);
    }
  }

  async function changeReviewState(state) {
    if (!selectedId) return;
    await runMockAction({
      action: () =>
        api.patch(`/api/study/mocks/${selectedId}/review-state`, { state }),
      onSuccess: (updated) => {
        setItems((prev) =>
          prev.map((m) =>
            m.id === selectedId ? { ...m, review_state: updated.review_state } : m,
          ),
        );
        setAnalysis((a) => (a ? { ...a, review_state: updated.review_state } : a));
      },
      errorMessage: "Couldn't update review state — try again.",
    });
  }

  async function draftCorrections() {
    if (!selectedId) return;
    await runMockAction({
      action: () => api.post(`/api/study/mocks/${selectedId}/correction-tasks`),
      onSuccess: (out) => {
        setAnalysis((a) =>
          a
            ? {
                ...a,
                correction_tasks: Array.isArray(out?.items) ? out.items : [],
                review_state: "correction_drafted",
              }
            : a,
        );
        setItems((prev) =>
          prev.map((m) =>
            m.id === selectedId ? { ...m, review_state: "correction_drafted" } : m,
          ),
        );
      },
      successMessage: "Correction tasks drafted.",
      errorMessage: "Couldn't draft correction tasks — try again.",
    });
  }

  async function applyCorrection(correctionId) {
    await runMockAction({
      action: () =>
        api.post(`/api/study/mocks/correction-tasks/${correctionId}/apply`),
      onSuccess: (updated) => {
        setAnalysis((a) =>
          a
            ? {
                ...a,
                correction_tasks: (a.correction_tasks || []).map((c) =>
                  c.id === correctionId ? mergeCorrection(c, updated) : c,
                ),
              }
            : a,
        );
      },
      errorMessage: "Couldn't add correction to plan — try again.",
    });
  }

  async function dismissCorrection(correctionId) {
    await runMockAction({
      action: () =>
        api.post(`/api/study/mocks/correction-tasks/${correctionId}/dismiss`),
      onSuccess: (updated) => {
        setAnalysis((a) =>
          a
            ? {
                ...a,
                correction_tasks: (a.correction_tasks || []).map((c) =>
                  c.id === correctionId ? mergeCorrection(c, updated) : c,
                ),
              }
            : a,
        );
      },
      errorMessage: "Couldn't dismiss correction — try again.",
    });
  }

  const statCopy = STAT_COPY[summary?.kind] || STAT_COPY.full;

  return (
    <div className="space-y-6" data-testid="mocks-page">
      <header className="flex items-end justify-between gap-6 flex-wrap">
        <div>
          <Eyebrow>Mocks · analysis</Eyebrow>
          <h1 className="font-heading text-[36px] leading-[1.05] mt-2">
            Turn every mock into a correction plan.
          </h1>
          <p className="text-[14px] text-clay-700 mt-2 max-w-[64ch]">
            A mock is just data until you review it. We surface subject breakdowns, error
            patterns, weak topics, and draft correction tasks you can push into today's plan.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <StatusDot state="live" label="Live" />
          <button onClick={() => setOpen(true)} className="btn btn-primary" data-testid="add-mock-btn">
            <Plus className="h-4 w-4" /> Log a mock
          </button>
        </div>
      </header>

      {err ? (
        <div className="rounded-xl bg-clay-50 text-clay-800 text-xs px-3 py-2">{err}</div>
      ) : null}

      <GeneratedMockLauncher />

      {summary ? (
        <section data-testid="mock-stats" aria-label={statCopy.title}>
          <Eyebrow>{mocksEyebrow(summary)}</Eyebrow>
          <h2 className="font-heading text-[18px] mt-1">{statCopy.title}</h2>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3 mt-2">
            <Stat label={statCopy.average} value={`${summary.average}%`} />
            <Stat label={statCopy.best} value={`${summary.best}%`} />
            {summary.change_since_first != null ? (
              <Stat label="Change since first" value={signed(summary.change_since_first)} />
            ) : null}
          </div>
        </section>
      ) : null}

      {/* Trap practice for the target exam. The drill runs across all topics —
          this page has no topic context — and the distractor card renders only
          when insights exist, so there is never an empty frame here. */}
      {targetExamSlug ? (
        <div className="space-y-4" data-testid="mocks-trap-practice">
          <TrapDrillLauncher examSlug={targetExamSlug} />
          <OptionInsightsCard examSlug={targetExamSlug} hideWhenEmpty />
        </div>
      ) : null}

      {items.length === 0 ? (
        <StudyCard>
          <div className="text-center py-10">
            <Trophy className="h-6 w-6 text-clay-500 mx-auto" aria-hidden="true" />
            <div className="mt-3 font-heading text-lg">No mocks yet</div>
            <div className="text-sm text-clay-700">
              Once you log a few, the trend chart and analysis will live here.
            </div>
          </div>
        </StudyCard>
      ) : (
        <div className="grid lg:grid-cols-[320px_1fr] gap-6 items-start">
          <MockList items={items} activeId={selectedId} onPick={setSelectedId} />
          <div className="space-y-6">
            {loadingAnalysis ? (
              <StudyCard>
                <div className="h-32 bg-clay-50 rounded animate-pulse" />
              </StudyCard>
            ) : analysis ? (
              <>
                <MockAnalysis
                  bundle={analysis}
                  onChangeReviewState={changeReviewState}
                  onDraftCorrections={draftCorrections}
                />
                {analysis.review_state === "unreviewed" && (analysis.mock?.percentage ?? 0) > 0 ? (
                  <ReviewNudge />
                ) : null}
                <CorrectionTasks
                  items={analysis.correction_tasks || []}
                  onApply={applyCorrection}
                  onDismiss={dismissCorrection}
                />
              </>
            ) : (
              <StudyCard>
                <p className="text-sm text-clay-700">
                  Select a mock from the log to see its analysis.
                </p>
              </StudyCard>
            )}
            {summary ? <MockScoreTrend points={trend} summary={summary} /> : null}
          </div>
        </div>
      )}

      {open && (
        <LogMockModal
          form={form}
          setForm={setForm}
          onClose={() => {
            setOpen(false);
            setFormError("");
          }}
          onSubmit={submit}
          formError={formError}
          examSlugs={examSlugs}
        />
      )}
    </div>
  );
}

// ── Mock log sidebar ─────────────────────────────────────────────────────
function MockList({ items, activeId, onPick }) {
  return (
    <StudyCard padded={false}>
      <div className="px-5 pt-5 pb-3">
        <h2 className="font-heading text-[18px]">Your mocks</h2>
      </div>
      <div className="hairline mx-5" />
      <ul className="px-3 py-3">
        {items.map((m) => {
          const active = m.id === activeId;
          const state = STATE_PILL[m.review_state] || STATE_PILL.unreviewed;
          const source = SOURCE_PILL[m.source_type];
          const day = formatDay(m.attempted_at);
          const exam = safeLabel(m.exam_name);
          return (
            <li key={m.id}>
              <button
                type="button"
                onClick={() => onPick(m.id)}
                aria-pressed={active}
                className={`w-full text-left rounded-xl px-3.5 py-3 mb-1 transition ${
                  active ? "bg-[#FFFDF9] text-[#2E2218] border border-[#D9C7A7]" : "hover:bg-clay-50"
                }`}
                data-testid={`mock-row-${m.id}`}
              >
                <div className="flex items-baseline justify-between gap-2">
                  <span className="font-heading text-[15px] text-clay-900">{m.name}</span>
                  <span className="num-mono text-[11.5px] text-clay-700 shrink-0">
                    {m.score ?? "—"}/{m.max_score || "—"}
                  </span>
                </div>
                {day || exam ? (
                  <div className="mt-1 text-[11.5px] text-clay-700" data-testid={`mock-row-meta-${m.id}`}>
                    {[day, exam].filter(Boolean).join(" · ")}
                  </div>
                ) : null}
                <div className="flex items-center gap-1 mt-1.5 flex-wrap">
                  {source ? <Pill tone={source.tone}>{source.label}</Pill> : null}
                  <Pill tone={state.tone}>{state.label}</Pill>
                </div>
              </button>
            </li>
          );
        })}
      </ul>
    </StudyCard>
  );
}

// ── Analysis main card ───────────────────────────────────────────────────
function ReviewControl({ reviewState, onChangeReviewState }) {
  return (
    <>
      <button
        type="button"
        onClick={() => onChangeReviewState("reviewed")}
        className="px-3.5 py-1.5 rounded-full border border-[#E7DECB] text-clay-700 font-semibold text-[12px]"
      >
        Mark reviewed
      </button>
      {reviewState !== "unreviewed" ? (
        <button
          type="button"
          onClick={() => onChangeReviewState("unreviewed")}
          className="px-3.5 py-1.5 rounded-full border border-[#E7DECB] text-clay-700 font-semibold text-[12px]"
        >
          Reset to unreviewed
        </button>
      ) : null}
    </>
  );
}

// MOCKS-UX-1 D4: a panel with no data does not render. No empty chart, no
// zero-filled bar; with nothing at all, one line and the review control.
function MockAnalysis({ bundle, onChangeReviewState, onDraftCorrections }) {
  const m = bundle.mock || {};
  const subjectRows = (bundle.subject_breakdown || []).filter(
    (r) => Number(r.total_questions || 0) > 0,
  );
  const errors = bundle.error_patterns || {};
  const errorRows = ERROR_ROWS.filter((r) => Number(errors[r.k] || 0) > 0);
  const totalErrors = Object.values(errors).reduce((a, b) => a + Number(b || 0), 0);
  const weakTopics = (Array.isArray(m.weak_topics) ? m.weak_topics : [])
    .map(safeLabel)
    .filter(Boolean);
  const reviewState = bundle.review_state || "unreviewed";
  const isSelfReported = m.trust_level === "self_reported" || m.source_type === "manual_log";
  const hasSubjects = subjectRows.length > 0;
  const hasErrors = errorRows.length > 0;
  const hasBreakdown = hasSubjects || hasErrors || weakTopics.length > 0;
  const day = formatDay(m.attempted_at);

  const header = (
    <SectionHeader
      eyebrow={day ? `Mock · ${day}` : "Mock"}
      title={`${m.name} · ${m.score ?? "—"}/${m.max_score ?? "—"}`}
      sub={
        !hasBreakdown
          ? undefined
          : isSelfReported
            ? "Subject breakdown and error patterns are based on the values you entered."
            : "Subject breakdown and error patterns are derived from your platform-scored attempt."
      }
      right={
        <Pill tone={STATE_PILL[reviewState]?.tone || "amber"}>
          {STATE_PILL[reviewState]?.label || reviewState}
        </Pill>
      }
    />
  );

  if (!hasBreakdown) {
    return (
      <StudyCard data-testid="mock-analysis">
        {header}
        <div
          className="flex items-center justify-between gap-3 flex-wrap"
          data-testid="mock-analysis-empty"
        >
          <p className="text-[13px] text-clay-700">
            No breakdown for this mock yet. Mark it reviewed and tag your errors to build one.
          </p>
          <div className="flex gap-2 flex-wrap items-center">
            <ReviewControl reviewState={reviewState} onChangeReviewState={onChangeReviewState} />
          </div>
        </div>
      </StudyCard>
    );
  }

  return (
    <StudyCard data-testid="mock-analysis">
      {header}
      {isSelfReported && (
        <div
          className="mb-4 rounded-lg border border-[#D9C7A7] bg-[#FBF6EE] px-3.5 py-2.5 text-[12.5px] text-clay-700"
          data-testid="self-reported-banner"
        >
          <strong className="font-semibold text-clay-900">Self-reported mock.</strong>{" "}
          Analytics are based on the score you entered. Mastery updates from this mock
          carry reduced weight compared to platform-scored attempts.
        </div>
      )}

      {hasSubjects || hasErrors ? (
        <div className={hasSubjects && hasErrors ? "grid md:grid-cols-[1fr_240px] gap-6" : ""}>
          {hasSubjects ? (
            <div data-testid="mock-analysis-subjects">
              <Eyebrow>Subject breakdown</Eyebrow>
              <ul className="mt-2 space-y-2">
                {subjectRows.map((r, i) => {
                  const total = Number(r.total_questions || 0);
                  const correct = Number(r.correct_answers || 0);
                  const accuracy = correct / total;
                  const weak = accuracy < 0.6;
                  return (
                    <li
                      key={`${r.subject}-${i}`}
                      className="grid grid-cols-[100px_1fr_60px_70px] gap-3 items-center text-[12.5px]"
                    >
                      <span>{r.subject}</span>
                      <div className="h-[6px] bg-[#EFE2C9] rounded-full overflow-hidden">
                        <div
                          className="h-full"
                          style={{
                            width: `${Math.round(accuracy * 100)}%`,
                            background: accuracy >= 0.6 ? "#54794E" : "#A68057",
                          }}
                        />
                      </div>
                      <span className="num-mono text-[11.5px] text-clay-700 text-right">
                        {correct}/{total}
                      </span>
                      <Pill tone={weak ? "rose" : "sage"}>{weak ? "weak" : "ok"}</Pill>
                    </li>
                  );
                })}
              </ul>
            </div>
          ) : null}

          {hasErrors ? (
            <div data-testid="mock-analysis-errors">
              <Eyebrow>
                {isSelfReported ? "Self-reported error patterns" : "Error patterns"}
              </Eyebrow>
              <ErrorPatternPanel
                rows={errorRows}
                errors={errors}
                total={totalErrors}
                isSelfReported={isSelfReported}
              />
            </div>
          ) : null}
        </div>
      ) : null}

      {weakTopics.length ? (
        <div
          className={hasSubjects || hasErrors ? "rule mt-5 pt-3" : ""}
          data-testid="mock-analysis-weak-topics"
        >
          <Eyebrow>Weak topics surfaced</Eyebrow>
          <div className="mt-2 flex flex-wrap gap-2">
            {weakTopics.map((w, i) => (
              <Pill key={`${w}-${i}`} tone="rose">
                {w}
              </Pill>
            ))}
          </div>
        </div>
      ) : null}

      <div className="rule mt-4 pt-3 flex gap-2 flex-wrap items-center">
        <button
          type="button"
          onClick={onDraftCorrections}
          className="px-3.5 py-1.5 rounded-full bg-[#2E2218] text-[#F3EADB] font-semibold text-[12px]"
        >
          Draft correction tasks
        </button>
        <ReviewControl reviewState={reviewState} onChangeReviewState={onChangeReviewState} />
      </div>
    </StudyCard>
  );
}

function ErrorPatternPanel({ rows, errors, total, isSelfReported }) {
  return (
    <div className="mt-2 space-y-1.5">
      {rows.map((r) => {
        const v = Number(errors[r.k] || 0);
        return (
          <div
            key={r.k}
            className="grid grid-cols-[1fr_30px] items-center text-[12px]"
          >
            <span className="flex items-center gap-1.5">
              <span
                className="w-2.5 h-2.5 rounded-sm shrink-0"
                style={{ background: r.color }}
                aria-hidden="true"
              />
              <span>{r.label}</span>
            </span>
            <span className="num-mono text-right">{v}</span>
          </div>
        );
      })}
      <div className="rule mt-1 pt-1.5 text-[10.5px] text-clay-700">
        {isSelfReported
          ? `${total} counts entered by you · user-entered, not system-inferred`
          : `${total} wrong answers tagged · pattern weighted in next plan`}
      </div>
    </div>
  );
}

// ── Review nudge ─────────────────────────────────────────────────────────
function ReviewNudge() {
  return (
    <StudyCard className="!bg-[#2E2218] !border-[#2E2218]">
      <div className="flex items-start gap-4">
        <div className="w-10 h-10 rounded-full bg-[#4E3A29] border border-[#6C5038] grid place-items-center shrink-0">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M12 8v5l3 2" stroke="#F3EADB" strokeWidth="1.8" strokeLinecap="round" />
            <circle cx="12" cy="12" r="9" stroke="#F3EADB" strokeWidth="1.6" />
          </svg>
        </div>
        <div className="flex-1">
          <Eyebrow dark>Unreviewed mock</Eyebrow>
          <h3 className="font-heading text-[20px] text-[#F3EADB] mt-1.5 leading-snug">
            Review before the next mock.
          </h3>
          <p className="text-[12.5px] text-[#D6BC93] mt-1.5 max-w-[64ch]">
            This mock is logged but not reviewed. Drafting correction tasks now lets the planner
            absorb the gaps before your next attempt. This is a nudge, not a verdict.
          </p>
        </div>
      </div>
    </StudyCard>
  );
}

// ── Correction tasks list ────────────────────────────────────────────────
// Apply and dismiss answer with the bare row; the name the analysis bundle
// resolved for it stays with the task.
function mergeCorrection(prev, updated) {
  return { ...prev, ...updated, topic_name: updated?.topic_name ?? prev.topic_name };
}

function CorrectionTasks({ items, onApply, onDismiss }) {
  if (!items || !items.length) return null;
  return (
    <StudyCard>
      <SectionHeader
        eyebrow="Proposed correction tasks"
        title="From this mock → your study plan"
        sub="Push any task into today; dismiss the ones that don't fit."
        right={<StatusDot state="live" label="" />}
      />
      <ul className="space-y-2">
        {items.map((c) => {
          const meta = CORRECTION_LABEL[c.category] || { label: c.category, tone: "outline" };
          const applied = c.state === "applied";
          const dismissed = c.state === "dismissed";
          // MOCKS-UX-1 D5: the server's resolved name, or no topic line at all.
          // A self-logged mock's topic is the learner's text and is labelled so.
          const own = c.topic_is_own_label ? ownTopicText(c.topic_name) : null;
          const topic = c.topic_is_own_label
            ? own && `Your topic: ${own}`
            : safeLabel(c.topic_name);
          return (
            <li
              key={c.id}
              className="grid md:grid-cols-[1fr_140px_180px] gap-3 items-center px-3.5 py-2.5 rounded-xl border border-[#EFE2C9] bg-[#FBF6EF]/70"
            >
              <div>
                <div className="text-[13px]">{c.title}</div>
                {topic ? (
                  <div className="text-[11.5px] text-clay-700 mt-1" data-testid={`correction-topic-${c.id}`}>
                    {topic}
                  </div>
                ) : null}
              </div>
              <Pill tone={meta.tone}>{meta.label}</Pill>
              <div className="flex gap-1.5 justify-end flex-wrap">
                {applied ? (
                  <Pill tone="sage">Added to plan</Pill>
                ) : dismissed ? (
                  <Pill tone="outline">Dismissed</Pill>
                ) : (
                  <>
                    <button
                      type="button"
                      onClick={() => onApply(c.id)}
                      className="text-[11px] px-2.5 py-1 rounded-full bg-[#2E2218] text-[#F3EADB] font-semibold"
                    >
                      Add to plan
                    </button>
                    <button
                      type="button"
                      onClick={() => onDismiss(c.id)}
                      className="text-[11px] px-2.5 py-1 rounded-full border border-[#E7DECB] text-clay-700 font-semibold"
                    >
                      Dismiss
                    </button>
                  </>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </StudyCard>
  );
}

// ── Score trend SVG ──────────────────────────────────────────────────────
function MockScoreTrend({ points, summary }) {
  const data = Array.isArray(points) ? points : [];
  const max = 100; // percentage scale
  if (!data.length) return null;
  const xStep = data.length > 1 ? 540 / (data.length - 1) : 540;
  const xy = (i, v) => [40 + i * xStep, 140 - (v / max) * 120];
  const polyline = data
    .filter((p) => p.percentage != null)
    .map((p, i) => xy(i, p.percentage).join(","))
    .join(" ");
  return (
    <StudyCard data-testid="mock-score-trend">
      <SectionHeader eyebrow={mocksEyebrow(summary)} title="Score trend" />
      <svg
        viewBox="0 0 600 160"
        className="w-full h-[160px]"
        role="img"
        aria-label="Mock score percentage trend"
      >
        <line x1="40" y1="20" x2="40" y2="140" stroke="#E7DECB" />
        <line x1="40" y1="140" x2="580" y2="140" stroke="#E7DECB" />
        {[0, 25, 50, 75, 100].map((y) => (
          <g key={y}>
            <line
              x1="40"
              y1={140 - (y / max) * 120}
              x2="580"
              y2={140 - (y / max) * 120}
              stroke="#EFE7D4"
              strokeDasharray="2 4"
            />
            <text
              x="32"
              y={140 - (y / max) * 120}
              textAnchor="end"
              dominantBaseline="central"
              fontFamily="'JetBrains Mono', monospace"
              fontSize="10"
              fill="#6C5038"
            >
              {y}%
            </text>
          </g>
        ))}
        {polyline ? (
          <polyline points={polyline} fill="none" stroke="#54794E" strokeWidth="2" />
        ) : null}
        {data.map((p, i) => {
          if (p.percentage == null) return null;
          const fullName = p.name || `Mock ${i + 1}`;
          const shortName =
            fullName.length > 8 ? `${fullName.slice(0, 7)}…` : fullName;
          return (
            <g key={p.id || i}>
              {/* SVG <title> exposes the full name to hover + assistive
                  tech, so truncation to 8 chars no longer hides the
                  identity of the mock. */}
              <title>{`${fullName} · ${Math.round(p.percentage)}%`}</title>
              <circle cx={xy(i, p.percentage)[0]} cy={xy(i, p.percentage)[1]} r="4" fill="#54794E" />
              <text
                x={xy(i, p.percentage)[0]}
                y={xy(i, p.percentage)[1] - 10}
                textAnchor="middle"
                fontFamily="'JetBrains Mono', monospace"
                fontSize="10"
                fill="#2E2218"
              >
                {Math.round(p.percentage)}
              </text>
              <text
                x={xy(i, p.percentage)[0]}
                y={155}
                textAnchor="middle"
                fontFamily="'JetBrains Mono', monospace"
                fontSize="10"
                fill="#6C5038"
              >
                {shortName}
              </text>
            </g>
          );
        })}
      </svg>
    </StudyCard>
  );
}

// ── Stat card ────────────────────────────────────────────────────────────
function Stat({ label, value, foot }) {
  return (
    <div className="soft-card grain relative overflow-hidden rounded-[14px] px-4 py-3.5">
      <Eyebrow>{label}</Eyebrow>
      <div className="font-heading text-[24px] mt-1.5 leading-none">{value}</div>
      {foot ? <div className="text-[11px] text-clay-700 mt-2">{foot}</div> : null}
    </div>
  );
}

// ── Log mock modal ───────────────────────────────────────────────────────
function LogMockModal({ form, setForm, onClose, onSubmit, formError, examSlugs }) {
  const maxScoreNum = Number(form.max_score);
  const attemptedNum = Number(form.attempted);
  const slugOptions =
    Array.isArray(examSlugs) && examSlugs.length ? examSlugs : EXAM_SLUG_FALLBACK;
  const dialogRef = React.useRef(null);
  const firstFieldRef = React.useRef(null);
  const onCloseRef = React.useRef(onClose);

  React.useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  // Escape-to-close, autofocus on first field, and a basic focus trap that
  // keeps Tab cycling within the dialog. Closes the "keyboard users are
  // trapped inside" gap the audit flagged.
  React.useEffect(() => {
    firstFieldRef.current?.focus();
    function onKey(e) {
      if (e.key === "Escape") {
        e.stopPropagation();
        onCloseRef.current?.();
        return;
      }
      if (e.key !== "Tab") return;
      const root = dialogRef.current;
      if (!root) return;
      const focusables = root.querySelectorAll(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
      );
      if (focusables.length === 0) return;
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center bg-black/30 p-4"
      onClick={onClose}
      role="presentation"
    >
      <form
        ref={dialogRef}
        onSubmit={onSubmit}
        className="w-full max-w-lg soft-card rounded-2xl p-6 space-y-4"
        data-testid="mock-form"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-labelledby="log-mock-heading"
      >
        <h2 id="log-mock-heading" className="font-heading text-xl">Log mock</h2>
        <div className="grid md:grid-cols-2 gap-3">
          <F label="Name">
            <input
              ref={firstFieldRef}
              required
              className="input"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </F>
          <F label="Exam">
            <select
              className="input"
              value={form.exam_slug}
              onChange={(e) => setForm({ ...form, exam_slug: e.target.value })}
            >
              {slugOptions.map((x) => (
                <option key={x} value={x}>
                  {x}
                </option>
              ))}
            </select>
          </F>
          <F label="Max score">
            <input required type="number" min="1" step="1" className="input" value={form.max_score} onChange={(e) => setForm({ ...form, max_score: e.target.value })} />
          </F>
          <F label="Score">
            <input
              required
              type="number"
              min="0"
              max={Number.isFinite(maxScoreNum) && maxScoreNum > 0 ? maxScoreNum : undefined}
              step="0.01"
              className="input"
              value={form.score}
              onChange={(e) => setForm({ ...form, score: e.target.value })}
            />
          </F>
          <F label="Duration (min)">
            <input required type="number" min="1" className="input" value={form.duration_min} onChange={(e) => setForm({ ...form, duration_min: e.target.value })} />
          </F>
          <F label="Questions attempted">
            <input required type="number" min="0" className="input" value={form.attempted} onChange={(e) => setForm({ ...form, attempted: e.target.value })} />
          </F>
          <F label="Questions correct">
            <input
              required
              type="number"
              min="0"
              max={Number.isFinite(attemptedNum) && attemptedNum > 0 ? attemptedNum : undefined}
              className="input"
              value={form.correct}
              onChange={(e) => setForm({ ...form, correct: e.target.value })}
            />
          </F>
          <F label="Weak topics (comma-sep)">
            <input className="input" value={form.weak} onChange={(e) => setForm({ ...form, weak: e.target.value })} />
          </F>
        </div>

        <div>
          <Eyebrow className="mb-2">Error patterns (optional counts)</Eyebrow>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
            {[
              ["error_concept", "concept"],
              ["error_calc", "calc"],
              ["error_time", "time"],
              ["error_misread", "misread"],
              ["error_guess", "guess"],
            ].map(([k, label]) => (
              <label key={k} className="block">
                <div className="text-[10px] text-clay-700 mb-1 capitalize">{label}</div>
                <input
                  type="number"
                  min="0"
                  className="input"
                  value={form[k]}
                  onChange={(e) => setForm({ ...form, [k]: e.target.value })}
                />
              </label>
            ))}
          </div>
        </div>

        {formError ? (
          <div
            className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-[12px] text-rose-700"
            role="alert"
            data-testid="mock-form-error"
          >
            {formError}
          </div>
        ) : null}
        <div className="flex justify-end gap-2 pt-2">
          <button type="button" className="btn btn-ghost" onClick={onClose}>
            Cancel
          </button>
          <button className="btn btn-primary" data-testid="mock-save">
            Save
          </button>
        </div>
        <style>{`.input { width:100%; padding: 0.55rem 0.9rem; border-radius: 0.75rem; background: rgba(255,255,255,0.85); border: 1px solid hsl(var(--border)); font-size: 14px; }`}</style>
      </form>
    </div>
  );
}

function F({ label, children }) {
  return (
    <label className="block">
      <Eyebrow className="mb-1">{label}</Eyebrow>
      {children}
    </label>
  );
}
