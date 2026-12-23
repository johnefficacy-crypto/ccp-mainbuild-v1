import React, { useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { useNavigate } from "react-router-dom";
import { api } from "../../../lib/api";
import { Pill, SectionHeader, StudyCard } from "../../../shared/ui/studyos";
import useGeneratedMockStart from "./useGeneratedMockStart";
import useSubscription from "../../../shared/billing/useSubscription";
import UsageHint, { usageText } from "../../../shared/billing/UsageHint";

// MOCK-FIX-2 — learner entry to the generated mocks of a tracked exam: full,
// short, adaptive (ADAPT-1: the short shell with a per-aspirant topic mix) and
// topic practice. Readiness, sizes and times come from
// GET /api/study/mocks/generated/options; a start posts to
// /api/study/mocks/generated/start and opens the attempt.

const TOPIC_COUNTS = [10, 20, 30];
const MAX_TOPICS = 10;

// Reason codes → what the learner can understand, for a start that the server
// refuses. No internal state: no pool counts, coverage or review status.
// MOCKS-UX-1 D1: an option that is not ready is not a card — it is not rendered
// at all — so these words appear on the start-error path only.
const REASON_WORDS = {
  pool_below_target: "Not enough practice questions for this mock yet.",
  thin_mcq_pool: "Not enough practice questions for this mock yet.",
  selection_below_question_count: "Not enough practice questions for this mock yet.",
  duration_missing: "The exam's timing for this paper isn't available yet.",
  marks_missing: "The marking scheme for this paper isn't available yet.",
  negative_marking_missing: "The marking scheme for this paper isn't available yet.",
  negative_marking_invalid: "The marking scheme for this paper isn't available yet.",
  marks_per_question_varies: "Marks vary by question in this paper, so it can't be mocked yet.",
  mixed_section_unsupported: "This paper mixes written and objective answers, so it can't be mocked here.",
  adaptive_cold_start: "Answer more questions on this exam first (a Short mock is a good start).",
  adaptive_no_eligible_section: "Not enough questions per topic for this exam yet.",
  // INV-MOCK-READY-01 D1: a section with no locked coverage has nothing a mock
  // can be built from yet; a phase of written papers only is never mocked here.
  no_locked_coverage: "Not enough practice questions for this mock yet.",
  no_objective_sections: "This paper has only written answers, so it can't be mocked here.",
};
const FALLBACK_WORDS = "This paper's pattern isn't ready for a mock yet.";

export function reasonWords(reasons) {
  const out = [];
  (reasons || []).forEach((code) => {
    const words = REASON_WORDS[code] || FALLBACK_WORDS;
    if (!out.includes(words)) out.push(words);
  });
  return out;
}

function fmtMins(mins) {
  if (mins == null) return "—";
  if (mins < 60) return `${mins} min`;
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}

function Reasons({ reasons, testId }) {
  return (
    <ul className="mt-3 space-y-1 text-[13px] text-clay-700" data-testid={testId}>
      {reasonWords(reasons).map((r) => (
        <li key={r}>{r}</li>
      ))}
    </ul>
  );
}
Reasons.propTypes = {
  reasons: PropTypes.arrayOf(PropTypes.string),
  testId: PropTypes.string,
};

function ModeCard({ title, blurb, option, starting, onStart, testId, pro = false, quota = null }) {
  if (!option?.ready) return null;
  return (
    <StudyCard data-testid={testId}>
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-heading text-lg">{title}</h3>
        <div className="flex items-center gap-1.5">
          {pro ? <span data-testid={`${testId}-pro`}><Pill tone="ink">Pro</Pill></span> : null}
          <Pill tone="sage">Ready</Pill>
        </div>
      </div>
      <p className="text-[13px] text-clay-700 mt-1">{blurb}</p>
      {quota ? (
        <p className="text-[13px] text-clay-700 mt-1" data-testid={`${testId}-quota`}>{quota}</p>
      ) : null}
      <div className="mt-3 text-sm text-clay-900" data-testid={`${testId}-facts`}>
        {option.question_count} questions · {fmtMins(option.time_limit_mins)}
      </div>
      <button
        type="button"
        className="btn btn-primary mt-4"
        onClick={onStart}
        disabled={starting}
        data-testid={`${testId}-start`}
      >
        {starting ? "Starting…" : `Start ${title.toLowerCase()}`}
      </button>
    </StudyCard>
  );
}
ModeCard.propTypes = {
  title: PropTypes.string.isRequired,
  blurb: PropTypes.string.isRequired,
  option: PropTypes.shape({
    ready: PropTypes.bool,
    question_count: PropTypes.number,
    time_limit_mins: PropTypes.number,
  }),
  starting: PropTypes.bool,
  onStart: PropTypes.func.isRequired,
  testId: PropTypes.string.isRequired,
  pro: PropTypes.bool,
  quota: PropTypes.node,
};

function TopicCard({ sections, starting, onStart }) {
  const [sectionId, setSectionId] = useState(sections[0]?.section_id || "");
  const [topicIds, setTopicIds] = useState([]);
  const [count, setCount] = useState(TOPIC_COUNTS[0]);
  const section = sections.find((s) => s.section_id === sectionId) || sections[0];

  useEffect(() => {
    setSectionId(sections[0]?.section_id || "");
  }, [sections]);
  useEffect(() => {
    setTopicIds([]);
    const counts = section?.question_counts || [];
    setCount(counts.length ? counts[0] : TOPIC_COUNTS[0]);
  }, [section]);

  if (!section) return null;
  const counts = section.question_counts || [];
  const ready = Boolean(section.ready);
  const toggleTopic = (id) =>
    setTopicIds((prev) =>
      prev.includes(id) ? prev.filter((t) => t !== id) : prev.length < MAX_TOPICS ? [...prev, id] : prev,
    );
  // The server's exact limit for each size; never recomputed here.
  const minsFor = (n) => section.time_limit_mins_by_count?.[String(n)] ?? null;

  return (
    <StudyCard data-testid="mock-mode-topic">
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-heading text-lg">Topic practice mock</h3>
        {ready ? <Pill tone="sage">Ready</Pill> : <Pill tone="outline">Not available</Pill>}
      </div>
      <p className="text-[13px] text-clay-700 mt-1">
        One section, timed at the exam's pace. Narrow it to a few topics if you like.
      </p>
      <label className="block mt-3 text-[12px] text-clay-700" htmlFor="topic-mock-section">
        Section
      </label>
      <select
        id="topic-mock-section"
        className="input mt-1 w-full"
        value={section.section_id}
        onChange={(e) => setSectionId(e.target.value)}
        data-testid="topic-mock-section"
      >
        {sections.map((s) => (
          <option key={s.section_id} value={s.section_id}>
            {s.label}
          </option>
        ))}
      </select>
      {ready ? (
        <>
          {section.topics?.length ? (
            <fieldset className="mt-3">
              <legend className="text-[12px] text-clay-700">
                Topics (optional, up to {MAX_TOPICS})
              </legend>
              <div className="mt-1 flex flex-wrap gap-2">
                {section.topics.map((t) => (
                  <label key={t.id} className="inline-flex items-center gap-1 text-[13px]">
                    <input
                      type="checkbox"
                      checked={topicIds.includes(t.id)}
                      onChange={() => toggleTopic(t.id)}
                      disabled={!topicIds.includes(t.id) && topicIds.length >= MAX_TOPICS}
                    />
                    {t.name}
                  </label>
                ))}
              </div>
            </fieldset>
          ) : null}
          <fieldset className="mt-3">
            <legend className="text-[12px] text-clay-700">Questions</legend>
            <div className="mt-1 flex gap-3" role="radiogroup">
              {TOPIC_COUNTS.map((n) => (
                <label key={n} className="inline-flex items-center gap-1 text-[13px]">
                  <input
                    type="radio"
                    name="topic-mock-count"
                    value={n}
                    checked={count === n}
                    onChange={() => setCount(n)}
                    disabled={!counts.includes(n)}
                  />
                  {n}
                </label>
              ))}
            </div>
          </fieldset>
          <div className="mt-3 text-sm text-clay-900" data-testid="mock-mode-topic-facts">
            {count} questions · {fmtMins(minsFor(count))}
          </div>
          <button
            type="button"
            className="btn btn-primary mt-4"
            onClick={() => onStart({ section_id: section.section_id, topic_ids: topicIds, question_count: count })}
            disabled={starting}
            data-testid="mock-mode-topic-start"
          >
            {starting ? "Starting…" : "Start topic practice mock"}
          </button>
        </>
      ) : (
        <Reasons reasons={section.reasons} testId="mock-mode-topic-reasons" />
      )}
    </StudyCard>
  );
}
TopicCard.propTypes = {
  sections: PropTypes.arrayOf(
    PropTypes.shape({
      section_id: PropTypes.string.isRequired,
      label: PropTypes.string,
      ready: PropTypes.bool,
      reasons: PropTypes.arrayOf(PropTypes.string),
      question_counts: PropTypes.arrayOf(PropTypes.number),
      time_per_question_secs: PropTypes.number,
      time_limit_mins_by_count: PropTypes.objectOf(PropTypes.number),
      topics: PropTypes.arrayOf(PropTypes.shape({ id: PropTypes.string, name: PropTypes.string })),
    }),
  ).isRequired,
  starting: PropTypes.bool,
  onStart: PropTypes.func.isRequired,
  pro: PropTypes.bool,
  quota: PropTypes.node,
};

export default function GeneratedMockLauncher() {
  const navigate = useNavigate();
  const [exams, setExams] = useState(null);
  const [examId, setExamId] = useState("");
  const [options, setOptions] = useState(null);
  const [phaseId, setPhaseId] = useState("");
  const [loadingOptions, setLoadingOptions] = useState(false);
  const { start: startMock, starting } = useGeneratedMockStart();
  // PLAN-GATE-1: null while subscriptions are off, so no hint or badge renders.
  const { data: subscription, isPro } = useSubscription();
  const usage = subscription?.usage;
  // CTA-1: "1 of 2 free full mocks used this month · Get Pro for unlimited",
  // from the server's counters; nothing at 0 used or for Pro.
  const mockUsage = (feature, noun) => {
    const text = usageText(usage, feature, noun, "this month", isPro);
    return text ? <UsageHint text={text} cta="Get Pro for unlimited" /> : null;
  };
  const [err, setErr] = useState("");
  const [startReasons, setStartReasons] = useState([]);

  useEffect(() => {
    let cancelled = false;
    api
      .get("/api/study/tracked-exams")
      .then((d) => {
        if (cancelled) return;
        // Retire ≠ Archive: a retired exam is hidden from aspirants.
        const items = (Array.isArray(d?.items) ? d.items : []).filter((x) => x?.is_active !== false);
        setExams(items);
        setExamId((prev) => prev || items[0]?.id || "");
      })
      .catch(() => {
        if (!cancelled) setExams([]);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!examId) return undefined;
    let cancelled = false;
    setLoadingOptions(true);
    setOptions(null);
    setErr("");
    setStartReasons([]);
    api
      .get(`/api/study/mocks/generated/options?exam_id=${encodeURIComponent(examId)}`)
      .then((d) => {
        if (cancelled) return;
        setOptions(d);
        setPhaseId(d?.phases?.[0]?.phase_id || "");
      })
      .catch(() => {
        if (!cancelled) setErr("Couldn't load mocks for this exam — try again.");
      })
      .finally(() => {
        if (!cancelled) setLoadingOptions(false);
      });
    return () => {
      cancelled = true;
    };
  }, [examId]);

  // D1: only what can start is offered — a stage with nothing ready is not a
  // choice, and a section that is not ready is not in the topic card.
  const phases = useMemo(
    () =>
      (options?.phases || [])
        .map((p) => ({ ...p, topic_sections: (p.topic_sections || []).filter((s) => s?.ready) }))
        .filter(
          (p) =>
            Object.values(p.modes || {}).some((m) => m?.ready) || p.topic_sections.length > 0,
        ),
    [options],
  );
  const phase = useMemo(
    () => phases.find((p) => p.phase_id === phaseId) || phases[0] || null,
    [phases, phaseId],
  );

  async function start(mode, extra = {}) {
    if (!phase) return;
    setErr("");
    setStartReasons([]);
    const out = await startMock({ exam_id: examId, exam_phase_id: phase.phase_id, mode, ...extra });
    if (out.ok) {
      navigate(`/app/study/mocks/attempts/${out.data.attempt_id}`);
      return;
    }
    setErr(out.error.message);
    setStartReasons(out.error.reasons);
  }

  if (exams === null) return null;

  const examSelect = (
    <>
      <label className="sr-only" htmlFor="generated-mock-exam">
        Exam
      </label>
      <select
        id="generated-mock-exam"
        className="input"
        value={examId}
        onChange={(e) => setExamId(e.target.value)}
        data-testid="generated-mock-exam"
      >
        {exams.map((x) => (
          <option key={x.id} value={x.id}>
            {x.name}
          </option>
        ))}
      </select>
    </>
  );

  if (!exams.length) {
    return (
      <StudyCard data-testid="generated-mock-launcher">
        <SectionHeader eyebrow="Mocks · start" title="Take a mock" />
        <p className="text-sm text-clay-700" data-testid="generated-mock-no-exam">
          Track an exam in your study plan to take full, short and topic mocks for it.
        </p>
      </StudyCard>
    );
  }

  // D1: nothing can start for this exam, so the launcher is one line. No
  // reasons, no list of what is missing, no disabled cards. The exam picker
  // stays when there is another exam to pick, since that one may have mocks.
  if (options && !loadingOptions && !phase && !err) {
    const examName = exams.find((x) => x.id === examId)?.name;
    return (
      <section
        className="flex items-center justify-between gap-3 flex-wrap"
        data-testid="generated-mock-launcher"
      >
        <p className="text-sm text-clay-700" data-testid="generated-mock-unavailable">
          {examName
            ? `Full mocks for ${examName} aren't available yet.`
            : "Full mocks for this exam aren't available yet."}
        </p>
        {exams.length > 1 ? examSelect : null}
      </section>
    );
  }

  return (
    <section className="space-y-4" data-testid="generated-mock-launcher">
      <SectionHeader
        eyebrow="Mocks · start"
        title="Take a mock"
        sub="Built from the exam's own pattern: same sections, marking and pace."
        right={
          <div className="flex items-center gap-2 flex-wrap">
            {examSelect}
            {phases.length > 1 ? (
              <>
                <label className="sr-only" htmlFor="generated-mock-phase">
                  Stage
                </label>
                <select
                  id="generated-mock-phase"
                  className="input"
                  value={phase?.phase_id || ""}
                  onChange={(e) => {
                    setPhaseId(e.target.value);
                    setErr("");
                    setStartReasons([]);
                  }}
                  data-testid="generated-mock-phase"
                >
                  {phases.map((p) => (
                    <option key={p.phase_id} value={p.phase_id}>
                      {p.phase_name}
                    </option>
                  ))}
                </select>
              </>
            ) : null}
          </div>
        }
      />

      {err ? (
        <div className="rounded-xl bg-clay-50 text-clay-800 text-xs px-3 py-2" role="alert" data-testid="generated-mock-error">
          {err}
          {startReasons.length ? <Reasons reasons={startReasons} testId="generated-mock-start-reasons" /> : null}
        </div>
      ) : null}

      {loadingOptions ? (
        <StudyCard>
          <div className="h-24 bg-clay-50 rounded animate-pulse" data-testid="generated-mock-loading" />
        </StudyCard>
      ) : phase ? (
        <div className="grid md:grid-cols-2 xl:grid-cols-4 gap-4" data-testid="generated-mock-modes">
          <ModeCard
            title="Full mock"
            blurb="The whole paper, every section, at the real length and time."
            option={phase.modes?.full}
            starting={starting === "full"}
            onStart={() => start("full")}
            testId="mock-mode-full"
            quota={mockUsage("mock_full", "full mocks")}
          />
          <ModeCard
            title="Short mock"
            blurb="A quarter of the paper across every section, with time to match."
            option={phase.modes?.short}
            starting={starting === "short"}
            onStart={() => start("short")}
            testId="mock-mode-short"
            quota={mockUsage("mock_short", "short mocks")}
          />
          {phase.modes?.adaptive ? (
            <ModeCard
              title="Adaptive mock"
              blurb="A short mock built around you: weak topics, topics due for revision and a few new ones."
              option={phase.modes.adaptive}
              starting={starting === "adaptive"}
              onStart={() => start("adaptive")}
              testId="mock-mode-adaptive"
              pro={Boolean(subscription) && !isPro}
            />
          ) : null}
          {phase.topic_sections?.length ? (
            <TopicCard
              sections={phase.topic_sections}
              starting={starting === "topic"}
              onStart={(extra) => start("topic", extra)}
            />
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
