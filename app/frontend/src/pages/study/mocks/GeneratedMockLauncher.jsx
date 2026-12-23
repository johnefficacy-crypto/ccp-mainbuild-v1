import React, { useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../../../lib/api";
import { Pill, SectionHeader, StudyCard } from "../../../shared/ui/studyos";
import useGeneratedMockStart from "./useGeneratedMockStart";
import useSubscription from "../../../shared/billing/useSubscription";
import UsageHint, { usageText } from "../../../shared/billing/UsageHint";

// MOCK-FIX-2 — learner entry to the generated mocks of a tracked exam: full,
// short, adaptive (ADAPT-1: the short shell with a per-aspirant topic mix) and
// the two fixed tests (MOCK-SIZE-1): a subject test (one whole section, 25
// questions) and a topic test (one topic, 10 questions). Readiness, sizes,
// times and the last scores come from GET /api/study/mocks/generated/options;
// a start posts to /api/study/mocks/generated/start and opens the attempt.

const WHOLE_SUBJECT = "";
const NEEDS_REASONS = ["needs_10", "needs_25"];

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
  needs_10: "Not enough questions on this topic for a topic test yet.",
  needs_25: "Not enough questions in this subject for a subject test yet.",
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

function scoreDate(iso) {
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? ""
    : d.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

// M7: the aspirant's last three results for the chosen subject or topic.
function RecentScores({ scores }) {
  if (!scores?.length) return null;
  return (
    <div className="mt-3" data-testid="fixed-test-scores">
      <div className="text-[12px] text-clay-700">
        {scores.length === 1 ? "Your last score" : `Your last ${scores.length} scores`}
      </div>
      <ul className="mt-1 flex flex-wrap gap-2 text-[13px] text-clay-900">
        {scores.map((sc) => (
          <li key={sc.attempt_id} className="rounded-lg bg-clay-50 px-2 py-1">
            <span className="font-medium">
              {sc.score_pct == null ? "—" : `${Math.round(sc.score_pct)}%`}
            </span>
            {scoreDate(sc.submitted_at) ? ` · ${scoreDate(sc.submitted_at)}` : ""}
          </li>
        ))}
      </ul>
    </div>
  );
}
const scoreShape = PropTypes.shape({
  attempt_id: PropTypes.string,
  score_pct: PropTypes.number,
  submitted_at: PropTypes.string,
});
RecentScores.propTypes = { scores: PropTypes.arrayOf(scoreShape) };

// A subject belongs in the fixed-test card when some test in it can start, or
// when it is only short of questions: MOCK-SIZE-1 M5 says how many there are and
// points to practice. A subject blocked for any other reason (marking, timing)
// is not a choice (MOCKS-UX-1 D1).
function isFixedTestChoice(section) {
  if (section?.ready) return true;
  const reasons = section?.subject_test?.reasons || [];
  return (
    !section?.reasons?.length &&
    reasons.length > 0 &&
    reasons.every((r) => NEEDS_REASONS.includes(r))
  );
}

function firstReadyId(sections) {
  return (sections.find((s) => s.ready) || sections[0])?.section_id || "";
}

// MOCK-SIZE-1: one subject, then "whole subject" (25 questions) or one topic
// (10 questions). The length is fixed; a test that cannot reach it is not
// offered and the card says how many questions there are. The card opens on a
// subject that has a test to start.
function FixedTestCard({ sections, starting, onStart }) {
  const [sectionId, setSectionId] = useState(() => firstReadyId(sections));
  const [topicId, setTopicId] = useState(WHOLE_SUBJECT);
  const section = sections.find((s) => s.section_id === sectionId) || sections[0];

  useEffect(() => {
    setSectionId(firstReadyId(sections));
  }, [sections]);
  useEffect(() => {
    setTopicId(WHOLE_SUBJECT);
  }, [section]);

  if (!section) return null;
  const topics = section.topics || [];
  const topic = topics.find((t) => t.id === topicId) || null;
  const test = topic || section.subject_test;
  if (!test) return null;
  const name = topic ? "Topic test" : "Subject test";
  const ready = Boolean(test.ready);

  return (
    <StudyCard data-testid="mock-mode-topic">
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-heading text-lg">Subject and topic tests</h3>
        {ready ? <Pill tone="sage">Ready</Pill> : <Pill tone="outline">Not available</Pill>}
      </div>
      <p className="text-[13px] text-clay-700 mt-1">
        A fixed-length test at the exam&apos;s pace, with a set mix of easy, medium and hard
        questions. New questions every time.
      </p>
      <label className="block mt-3 text-[12px] text-clay-700" htmlFor="fixed-test-section">
        Subject
      </label>
      <select
        id="fixed-test-section"
        className="input mt-1 w-full"
        value={section.section_id}
        onChange={(e) => setSectionId(e.target.value)}
        data-testid="fixed-test-section"
      >
        {sections.map((s) => (
          <option key={s.section_id} value={s.section_id}>
            {s.label}
          </option>
        ))}
      </select>
      <label className="block mt-3 text-[12px] text-clay-700" htmlFor="fixed-test-pick">
        Test
      </label>
      <select
        id="fixed-test-pick"
        className="input mt-1 w-full"
        value={topic ? topic.id : WHOLE_SUBJECT}
        onChange={(e) => setTopicId(e.target.value)}
        data-testid="fixed-test-pick"
      >
        <option value={WHOLE_SUBJECT}>
          Whole subject · {section.subject_test?.question_count ?? 25} questions
        </option>
        {topics.map((t) => (
          <option key={t.id} value={t.id}>
            {t.name} · {t.question_count} questions
          </option>
        ))}
      </select>
      <div className="mt-3 text-sm text-clay-900" data-testid="mock-mode-topic-facts">
        {name} · {test.question_count} questions · {fmtMins(test.time_limit_mins)}
      </div>
      {ready ? (
        <button
          type="button"
          className="btn btn-primary mt-4"
          onClick={() =>
            onStart(
              topic
                ? { section_id: section.section_id, test_kind: "topic_10", topic_id: topic.id }
                : { section_id: section.section_id, test_kind: "subject_25" },
            )
          }
          disabled={starting}
          data-testid="mock-mode-topic-start"
        >
          {starting ? "Starting…" : `Start ${name.toLowerCase()}`}
        </button>
      ) : (
        <p className="mt-3 text-[13px] text-clay-700" data-testid="fixed-test-needs">
          Needs {test.question_count} questions — {test.available ?? 0} available.{" "}
          <Link
            className="underline"
            to={topic ? `/app/study/topics/${topic.id}` : "/app/study/subjects"}
            data-testid="fixed-test-practice-link"
          >
            {topic ? "Practise this topic instead" : "Practise by topic instead"}
          </Link>
        </p>
      )}
      <RecentScores scores={test.recent_scores} />
    </StudyCard>
  );
}
const fixedTestShape = {
  kind: PropTypes.string,
  question_count: PropTypes.number,
  time_limit_mins: PropTypes.number,
  available: PropTypes.number,
  ready: PropTypes.bool,
  reasons: PropTypes.arrayOf(PropTypes.string),
  recent_scores: PropTypes.arrayOf(scoreShape),
};
FixedTestCard.propTypes = {
  sections: PropTypes.arrayOf(
    PropTypes.shape({
      section_id: PropTypes.string.isRequired,
      label: PropTypes.string,
      subject_test: PropTypes.shape(fixedTestShape),
      topics: PropTypes.arrayOf(
        PropTypes.shape({ id: PropTypes.string, name: PropTypes.string, ...fixedTestShape }),
      ),
    }),
  ).isRequired,
  starting: PropTypes.bool,
  onStart: PropTypes.func.isRequired,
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
  // PACK-SEL-1 (E2): the section of the paper's choice group this mock serves.
  const [electiveId, setElectiveId] = useState("");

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
  // choice, and the fixed-test card needs a subject with a test to start.
  const phases = useMemo(
    () =>
      (options?.phases || [])
        .map((p) => {
          const sections = p.topic_sections || [];
          return {
            ...p,
            topic_sections: sections.some((s) => s?.ready) ? sections.filter(isFixedTestChoice) : [],
          };
        })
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

  // The picker lists only the sections a mock is ready for (server-decided);
  // it opens on the one the aspirant last used for this exam.
  const electives = useMemo(() => phase?.elective?.sections || [], [phase]);
  useEffect(() => {
    setElectiveId(phase?.elective?.default_section_id || "");
  }, [phase]);
  const elective =
    electives.find((s) => s.section_id === electiveId) ||
    electives.find((s) => s.section_id === phase?.elective?.default_section_id) ||
    electives[0] ||
    null;
  const modes = elective?.modes || phase?.modes;

  async function start(mode, extra = {}) {
    if (!phase) return;
    setErr("");
    setStartReasons([]);
    const choice = elective && mode !== "topic" ? { elective_section_id: elective.section_id } : {};
    const out = await startMock({ exam_id: examId, exam_phase_id: phase.phase_id, mode, ...choice, ...extra });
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
          Track an exam in your study plan to take full and short mocks and subject and topic tests for it.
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

      {!loadingOptions && elective ? (
        <div className="flex items-center gap-2 flex-wrap" data-testid="generated-mock-elective">
          <label className="text-[13px] text-clay-700" htmlFor="generated-mock-elective-select">
            Your section for this paper
          </label>
          <select
            id="generated-mock-elective-select"
            className="input"
            value={elective.section_id}
            onChange={(e) => {
              setElectiveId(e.target.value);
              setErr("");
              setStartReasons([]);
            }}
            data-testid="generated-mock-elective-select"
          >
            {electives.map((s) => (
              <option key={s.section_id} value={s.section_id}>
                {s.label}
              </option>
            ))}
          </select>
          <span className="text-[13px] text-clay-700">
            Full, short and adaptive mocks include this section only.
          </span>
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
            option={modes?.full}
            starting={starting === "full"}
            onStart={() => start("full")}
            testId="mock-mode-full"
            quota={mockUsage("mock_full", "full mocks")}
          />
          <ModeCard
            title="Short mock"
            blurb="A quarter of the paper across every section, with time to match."
            option={modes?.short}
            starting={starting === "short"}
            onStart={() => start("short")}
            testId="mock-mode-short"
            quota={mockUsage("mock_short", "short mocks")}
          />
          {modes?.adaptive ? (
            <ModeCard
              title="Adaptive mock"
              blurb="A short mock built around you: weak topics, topics due for revision and a few new ones."
              option={modes.adaptive}
              starting={starting === "adaptive"}
              onStart={() => start("adaptive")}
              testId="mock-mode-adaptive"
              pro={Boolean(subscription) && !isPro}
            />
          ) : null}
          {phase.topic_sections?.length ? (
            <FixedTestCard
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
