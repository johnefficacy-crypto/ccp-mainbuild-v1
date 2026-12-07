import React, { useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { useNavigate } from "react-router-dom";
import { api } from "../../../lib/api";
import { Pill, SectionHeader, StudyCard } from "../../../shared/ui/studyos";

// MOCK-FIX-2 — learner entry to the three generated mocks of a tracked exam:
// full, short and topic practice. Readiness, sizes and times come from
// GET /api/study/mocks/generated/options; a start posts to
// /api/study/mocks/generated/start and opens the attempt.

const TOPIC_COUNTS = [10, 20, 30];
const MAX_TOPICS = 10;
const ACTIVE_ATTEMPT_MESSAGE =
  "You already have an active attempt for this mock. Please complete or abandon it first.";

// Reason codes → what the learner can understand. No internal state: no pool
// counts, coverage or review status — only that the mock is not available yet.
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

function reasonsFrom409(detail) {
  if (!detail || typeof detail !== "object") return [];
  const codes = [];
  (detail.sections || []).forEach((s) => codes.push(...(s.reasons || [])));
  (detail.section_reasons || []).forEach((s) => codes.push(...(s.reasons || [])));
  codes.push(...(detail.time_reasons || []));
  return codes.length ? codes : ["pattern_not_ready"];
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

function ModeCard({ title, blurb, option, starting, onStart, testId }) {
  const ready = Boolean(option?.ready);
  return (
    <StudyCard data-testid={testId}>
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-heading text-lg">{title}</h3>
        {ready ? <Pill tone="sage">Ready</Pill> : <Pill tone="outline">Not available</Pill>}
      </div>
      <p className="text-[13px] text-clay-700 mt-1">{blurb}</p>
      {option ? (
        <div className="mt-3 text-sm text-clay-900" data-testid={`${testId}-facts`}>
          {option.question_count} questions · {fmtMins(option.time_limit_mins)}
        </div>
      ) : null}
      {ready ? (
        <button
          type="button"
          className="btn btn-primary mt-4"
          onClick={onStart}
          disabled={starting}
          data-testid={`${testId}-start`}
        >
          {starting ? "Starting…" : `Start ${title.toLowerCase()}`}
        </button>
      ) : (
        <Reasons reasons={option?.reasons} testId={`${testId}-reasons`} />
      )}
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
    reasons: PropTypes.arrayOf(PropTypes.string),
  }),
  starting: PropTypes.bool,
  onStart: PropTypes.func.isRequired,
  testId: PropTypes.string.isRequired,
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
  const minsFor = (n) =>
    section.time_per_question_secs == null
      ? null
      : Math.ceil((section.time_per_question_secs * n) / 60 - 1e-9);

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
      topics: PropTypes.arrayOf(PropTypes.shape({ id: PropTypes.string, name: PropTypes.string })),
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
  const [starting, setStarting] = useState("");
  const [err, setErr] = useState("");
  const [startReasons, setStartReasons] = useState([]);

  useEffect(() => {
    let cancelled = false;
    api
      .get("/api/study/tracked-exams")
      .then((d) => {
        if (cancelled) return;
        const items = Array.isArray(d?.items) ? d.items : [];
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

  const phases = useMemo(() => options?.phases || [], [options]);
  const phase = useMemo(
    () => phases.find((p) => p.phase_id === phaseId) || phases[0] || null,
    [phases, phaseId],
  );

  async function start(mode, extra = {}) {
    if (!phase) return;
    setStarting(mode);
    setErr("");
    setStartReasons([]);
    try {
      const data = await api.post("/api/study/mocks/generated/start", {
        exam_id: examId,
        exam_phase_id: phase.phase_id,
        mode,
        ...extra,
      });
      navigate(`/app/study/mocks/attempts/${data.attempt_id}`);
    } catch (e) {
      const detail = e?.data?.detail ?? e?.detail;
      if (typeof detail === "string" && detail.toLowerCase().includes("active attempt")) {
        setErr(ACTIVE_ATTEMPT_MESSAGE);
      } else if (e?.status === 409 && detail && typeof detail === "object") {
        setErr("This mock can't start right now.");
        setStartReasons(reasonsFrom409(detail));
      } else {
        setErr("Could not start mock. Please try again.");
      }
    } finally {
      setStarting("");
    }
  }

  if (exams === null) return null;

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

  return (
    <section className="space-y-4" data-testid="generated-mock-launcher">
      <SectionHeader
        eyebrow="Mocks · start"
        title="Take a mock"
        sub="Built from the exam's own pattern: same sections, marking and pace."
        right={
          <div className="flex items-center gap-2 flex-wrap">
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
        <div className="grid md:grid-cols-3 gap-4" data-testid="generated-mock-modes">
          <ModeCard
            title="Full mock"
            blurb="The whole paper, every section, at the real length and time."
            option={phase.modes?.full}
            starting={starting === "full"}
            onStart={() => start("full")}
            testId="mock-mode-full"
          />
          <ModeCard
            title="Short mock"
            blurb="A quarter of the paper across every section, with time to match."
            option={phase.modes?.short}
            starting={starting === "short"}
            onStart={() => start("short")}
            testId="mock-mode-short"
          />
          {phase.topic_sections?.length ? (
            <TopicCard
              sections={phase.topic_sections}
              starting={starting === "topic"}
              onStart={(extra) => start("topic", extra)}
            />
          ) : null}
        </div>
      ) : options ? (
        <StudyCard>
          <p className="text-sm text-clay-700" data-testid="generated-mock-no-phase">
            No mocks are available for this exam yet.
          </p>
        </StudyCard>
      ) : null}
    </section>
  );
}
