import React, { useCallback, useEffect, useMemo, useState } from "react";
import QuestionStem from "../../pages/study/mocks/components/questions/shared/QuestionStem";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ChevronDown, ChevronUp, Search } from "lucide-react";
import { api, getApiErrorMessage } from "../../lib/api";
import useApiAction from "../../lib/hooks/useApiAction";
import { setAttemptReturnContext } from "../../pages/study/mocks/attemptReturnContext";
import PyqSubjectTopics from "./PyqSubjectTopics";

// Topic practice launches with the launcher's maximum set size, so a topic
// with more than the default 100 questions is not silently cut short.
const TOPIC_PRACTICE_LIMIT = 200;

function FilterSelect({ label, value, onChange, options }) {
  return (
    <label className="flex flex-col gap-1 min-w-0">
      <span className="text-[10px] uppercase tracking-widest text-muted-foreground font-semibold">{label}</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-lg border border-clay-200 bg-white px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-clay-400"
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
}

function QuestionCard({ q, onPractice, practicing, practiceDisabled }) {
  const [expanded, setExpanded] = useState(false);
  // `topics` arrives as {id, name} pairs, so a name can never be shown against
  // the wrong topic. Keep only complete pairs.
  const topicPills = useMemo(
    () => (q.topics || []).filter((t) => t?.id && t?.name),
    [q.topics]
  );
  return (
    <div className="rounded-xl border border-clay-100 bg-white p-4 space-y-2" data-testid="pyq-question-card">
      <div className="flex items-start justify-between gap-2">
        {/* Learner chips: Year · Phase · Subject · Topic(s) · Difficulty · Q number.
            Topic (specific syllabus micro-topic) uses pill-amber so it reads
            distinctly from the broad-paper Subject pill (pill-sage).
            Shift/Source/Official are intentionally NOT shown to learners. */}
        <div className="flex items-center gap-2 flex-wrap">
          {q.paper_year ? <span className="pill pill-clay text-[11px]">{q.paper_year}</span> : null}
          {q.phase_name ? <span className="pill pill-dusk text-[11px]">{q.phase_name}</span> : null}
          {q.subject_name ? <span className="pill pill-sage text-[11px]">{q.subject_name}</span> : null}
          {topicPills.map((tp, i) => (
            <span key={`${tp.id}-${i}`} className="pill pill-amber text-[11px]" data-testid="pyq-topic-pill">
              {tp.name}
            </span>
          ))}
          {["easy", "medium", "hard"].includes(q.difficulty) ? (
            <span className="pill pill-dusk text-[11px] capitalize">{q.difficulty}</span>
          ) : null}
          {q.question_number != null ? (
            <span className="text-[11px] text-muted-foreground">Q{q.question_number}</span>
          ) : null}
        </div>
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="shrink-0 text-clay-600 hover:text-clay-900"
          aria-label={expanded ? "Collapse" : "Expand"}
        >
          {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>
      </div>

      {q.question_text ? (
        <QuestionStem text={q.question_text} topic={topicPills[0]?.name} subject={q.subject_name} className="qstem--flush" />
      ) : (
        <p className="text-sm leading-relaxed">—</p>
      )}

      {q.paper_id ? (
        <div className="pt-0.5">
          <button
            type="button"
            onClick={() => onPractice(q.paper_id)}
            disabled={practiceDisabled}
            className="btn btn-ghost text-xs disabled:opacity-40"
            data-testid="pyq-practice-paper-btn"
            title="Start a practice attempt over this paper's verified questions"
          >
            {practicing ? "Starting…" : "Practice this paper"}
          </button>
        </div>
      ) : null}

      {expanded && (
        <div className="mt-2 space-y-1.5">
          {(q.options || []).length > 0 && (
            <ul className="space-y-1">
              {q.options.map((opt) => (
                <li
                  key={opt.id}
                  className={`flex items-start gap-2 text-sm rounded-lg px-3 py-1.5 ${
                    opt.is_correct
                      ? "bg-sage-50 border border-sage-200 text-sage-900"
                      : "bg-clay-50/60 border border-clay-100"
                  }`}
                >
                  <span className="font-semibold shrink-0">{opt.label}.</span>
                  <span>{opt.text}</span>
                  {opt.is_correct && (
                    <span className="ml-auto shrink-0 text-[10px] uppercase tracking-wide text-sage-700 font-semibold">
                      Correct
                    </span>
                  )}
                </li>
              ))}
            </ul>
          )}
          {q.explanation ? (
            <div className="rounded-lg bg-clay-50 border border-clay-100 px-3 py-2 text-xs text-muted-foreground">
              <span className="font-semibold text-clay-800">Explanation: </span>
              {q.explanation}
            </div>
          ) : null}
        </div>
      )}
    </div>
  );
}

const RECALL_DISCLOSURE =
  "These questions are reconstructed from candidates' recollections. Wording and answer keys may differ from the actual paper.";

function ChipGroup({ label, value, onChange, options, testId }) {
  if (options.length === 0) return null;
  return (
    <div className="flex flex-col gap-1 min-w-0" data-testid={testId}>
      <span className="text-[10px] uppercase tracking-widest text-muted-foreground font-semibold">{label}</span>
      <div className="flex flex-wrap gap-1.5" role="group" aria-label={label}>
        {options.map((o) => {
          const selected = value === o.value;
          return (
            <button
              key={o.value}
              type="button"
              aria-pressed={selected}
              onClick={() => onChange(selected ? "" : o.value)}
              className={`pill text-xs ${selected ? "pill-ink" : "pill-outline hover:bg-clay-50"}`}
            >
              {o.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export default function PyqExplorerSection({ examSlug, examName }) {
  const navigate = useNavigate();
  const { run, busy } = useApiAction();

  // Overview, subject tabs and topic rows all come from one summary read.
  const [summary, setSummary] = useState(null);

  // PYQ-NAV-1 (N3): deep links seed the initial state only, and nothing is
  // written back to the URL. `?subject=<subject_id>` preselects that tab when
  // it is in `by_subject` (an unknown id falls back to the first subject via
  // activeSubjectId below, silently); `?browse=1` opens Browse questions.
  const [searchParams] = useSearchParams();

  // The active subject tab scopes both the topic list and Browse.
  const [subject, setSubject] = useState(() => searchParams.get("subject") || ""); // subject_id
  const [year, setYear] = useState("");
  const [phase, setPhase] = useState(""); // phase_key
  const [topic, setTopic] = useState(""); // topic_id

  const [browseOpen, setBrowseOpen] = useState(() => searchParams.get("browse") === "1");
  const [page, setPage] = useState(1);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [practicingId, setPracticingId] = useState(null);
  const [practiceError, setPracticeError] = useState("");

  useEffect(() => {
    if (!examSlug) return undefined;
    let cancelled = false;
    api
      .get(`/api/exam-intelligence/exams/${examSlug}/pyq-summary`)
      .then((d) => !cancelled && setSummary(d))
      .catch(() => !cancelled && setSummary(null));
    return () => {
      cancelled = true;
    };
  }, [examSlug]);

  const subjects = useMemo(
    () => (summary?.by_subject || []).filter((r) => r.subject_id && r.subject_name),
    [summary]
  );
  const activeSubjectId = subjects.some((s) => s.subject_id === subject)
    ? subject
    : subjects[0]?.subject_id || "";

  const buildUrl = useCallback(() => {
    const p = new URLSearchParams();
    p.set("page", page);
    p.set("page_size", 20);
    if (year) p.set("year", year);
    if (phase) p.set("phase_key", phase);
    if (activeSubjectId) p.set("subject_id", activeSubjectId);
    if (topic) p.set("topic_id", topic);
    return `/api/exam-intelligence/exams/${examSlug}/pyqs?${p.toString()}`;
  }, [examSlug, page, year, phase, activeSubjectId, topic]);

  // Browse list fetches only when the (collapsed-by-default) section is open.
  useEffect(() => {
    if (!examSlug || !browseOpen) return undefined;
    let cancelled = false;
    setLoading(true);
    setError("");
    api
      .get(buildUrl())
      .then((d) => !cancelled && setData(d))
      .catch((e) => {
        if (cancelled) return;
        setError(e?.message || "Failed to load PYQs.");
        setData(null);
      })
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [buildUrl, examSlug, browseOpen]);

  useEffect(() => {
    setPage(1);
  }, [year, phase, activeSubjectId, topic]);

  const changeSubject = useCallback((id) => {
    setSubject(id);
    setTopic(""); // a topic belongs to one subject
  }, []);

  const examId = summary?.exam_id || data?.exam_id || null;

  // One launcher for every entry point. `mode` comes from the caller — for a
  // topic row it is the API's `practice_mode`, never inferred here.
  const startPractice = useCallback(
    async ({ mode, targetId, limit, noun }) => {
      if (!targetId || busy) return;
      setPracticingId(targetId);
      setPracticeError("");
      await run({
        action: async () => {
          try {
            return await api.post("/api/study/mocks/practice/start", {
              mode,
              target_id: targetId,
              ...(examId ? { exam_id: examId } : {}),
              ...(limit ? { limit } : {}),
            });
          } catch (e) {
            // 409 = no pool for this selection, with zero writes. The backend
            // says WHY in {detail, code}; surface its text.
            if (e?.status === 409) {
              return { emptyPool: true, emptyPoolMessage: getApiErrorMessage(e) };
            }
            throw e;
          }
        },
        onSuccess: (out) => {
          if (out?.emptyPool) {
            setPracticeError(
              out.emptyPoolMessage || `This ${noun} isn't available for practice yet.`
            );
            return;
          }
          if (out?.attempt_id) {
            setAttemptReturnContext(out.attempt_id, {
              return_to: `/app/exam-intelligence/exams/${examSlug}#pyq-explorer`,
              source_label: `Back to ${examName || "exam"} PYQs`,
            });
            navigate(`/app/study/mocks/attempts/${out.attempt_id}`);
            return;
          }
          setPracticeError(`This ${noun} isn't available for practice yet.`);
        },
        errorMessage: "Couldn't start practice. Please try again.",
      });
      setPracticingId(null);
    },
    [run, busy, navigate, examId, examSlug, examName]
  );

  const startPaperPractice = useCallback(
    (paperId) => startPractice({ mode: "paper", targetId: paperId, noun: "paper" }),
    [startPractice]
  );
  const startTopicPractice = useCallback(
    (row) =>
      startPractice({
        mode: row.practice_mode || "topic",
        targetId: row.topic_id,
        limit: TOPIC_PRACTICE_LIMIT,
        noun: "topic",
      }),
    [startPractice]
  );

  const yearOptions = useMemo(
    () => (summary?.years_available || []).map((y) => ({ value: String(y), label: String(y) })),
    [summary]
  );
  const phaseOptions = useMemo(
    () =>
      (summary?.by_phase || [])
        .filter((r) => r.phase_key && r.phase_name)
        .map((r) => ({ value: r.phase_key, label: r.phase_name })),
    [summary]
  );
  // Topic options come straight from the summary's topic tree for the active
  // subject — no paging through the question feed to discover them.
  const topicSelectOptions = useMemo(() => {
    const out = [{ value: "", label: "Any topic" }];
    (summary?.by_topic || [])
      .filter((t) => t.subject_id === activeSubjectId && t.topic_name)
      .forEach((t) => {
        out.push({ value: t.topic_id, label: t.topic_name });
        (t.microtopics || [])
          .filter((m) => m.topic_name)
          .forEach((m) => out.push({ value: m.topic_id, label: `— ${m.topic_name}` }));
      });
    return out;
  }, [summary, activeSubjectId]);

  if (!examSlug) return null;

  const items = data?.items || [];
  const total = data?.total ?? 0;
  const totalPages = Math.ceil(total / 20) || 1;
  const hasFilters = year || phase || topic;
  const activeSubjectName = subjects.find((s) => s.subject_id === activeSubjectId)?.subject_name;
  const showDisclosure = Boolean(summary?.recall_basis) && summary.recall_basis !== "official";

  return (
    <div className="space-y-6" data-testid="pyq-explorer">
      {/* No stats block here: the PYQ counts by year, phase and subject were
          removed (EI-UX-1 D6). Only the recall disclosure survives, because it
          qualifies the practice entry points below. */}
      {showDisclosure ? (
        <p className="text-xs text-muted-foreground" data-testid="pyq-recall-disclosure">
          {RECALL_DISCLOSURE}
        </p>
      ) : null}

      {practiceError ? (
        <div
          className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-sm text-amber-800"
          data-testid="pyq-practice-error"
          role="status"
        >
          {practiceError}
        </div>
      ) : null}

      {/* ── B. By subject → topics (primary) ─────────────────────────────── */}
      {subjects.length > 0 ? (
        <div>
          <div className="font-heading text-lg font-semibold mb-3">By subject</div>
          <PyqSubjectTopics
            subjects={subjects}
            topics={summary?.by_topic}
            yearsAvailable={summary?.years_available}
            activeSubjectId={activeSubjectId}
            onSubjectChange={changeSubject}
            onPractice={startTopicPractice}
            practicingId={busy ? practicingId : null}
            practiceDisabled={busy}
          />
        </div>
      ) : null}

      {/* ── C. Browse questions (secondary, collapsible) ─────────────────── */}
      <div>
        <button
          type="button"
          onClick={() => setBrowseOpen((v) => !v)}
          data-testid="pyq-browse-toggle"
          aria-expanded={browseOpen}
          className="w-full flex items-center justify-between soft-card rounded-2xl px-4 py-3"
        >
          <span className="font-heading text-lg font-semibold">
            Browse questions{activeSubjectName ? ` · ${activeSubjectName}` : ""}
          </span>
          {browseOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        {browseOpen && (
          <div className="mt-3 space-y-4" data-testid="pyq-browse">
            <div className="soft-card rounded-2xl p-4 flex flex-wrap gap-x-5 gap-y-3 items-end">
              <ChipGroup label="Year" value={year} onChange={setYear} options={yearOptions} testId="pyq-year-chips" />
              <ChipGroup label="Phase" value={phase} onChange={setPhase} options={phaseOptions} testId="pyq-phase-chips" />
              {topicSelectOptions.length > 1 ? (
                <FilterSelect label="Topic" value={topic} onChange={setTopic} options={topicSelectOptions} />
              ) : null}
              {hasFilters && (
                <button
                  type="button"
                  onClick={() => {
                    setYear("");
                    setPhase("");
                    setTopic("");
                  }}
                  className="btn btn-ghost text-xs self-end"
                >
                  Clear filters
                </button>
              )}
              <div className="ml-auto self-end text-xs text-muted-foreground">
                {loading ? "Loading…" : `${total.toLocaleString()} question${total !== 1 ? "s" : ""}`}
              </div>
            </div>

            {error ? (
              <div className="rounded-xl border border-destructive/30 p-4 text-sm text-destructive">{error}</div>
            ) : loading ? (
              <div className="space-y-3">
                {Array.from({ length: 5 }).map((_, i) => (
                  <div key={i} className="rounded-xl border border-clay-100 bg-clay-50/60 h-20 animate-pulse" />
                ))}
              </div>
            ) : items.length === 0 ? (
              <div
                className="rounded-2xl border border-dashed border-clay-200 bg-clay-50/50 p-8 text-center"
                data-testid="pyq-explorer-empty"
              >
                <Search className="h-5 w-5 mx-auto text-clay-500" />
                <div className="mt-2 font-heading text-base font-semibold">No questions found</div>
                <p className="mt-1 text-xs text-muted-foreground">Try removing some filters.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {items.map((q) => (
                  <QuestionCard
                    key={q.id}
                    q={q}
                    onPractice={startPaperPractice}
                    practicing={busy && practicingId === q.paper_id}
                    practiceDisabled={busy}
                  />
                ))}
              </div>
            )}

            {totalPages > 1 && !loading && !error && (
              <div className="flex items-center justify-between gap-3 pt-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                  className="btn btn-ghost text-sm disabled:opacity-40"
                >
                  ← Previous
                </button>
                <span className="text-xs text-muted-foreground">
                  Page {page} of {totalPages}
                </span>
                <button
                  type="button"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                  className="btn btn-ghost text-sm disabled:opacity-40"
                >
                  Next →
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
