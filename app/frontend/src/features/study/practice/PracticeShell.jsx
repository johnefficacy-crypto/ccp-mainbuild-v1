/**
 * PracticeShell — the shared player for objective practice attempts (IPL-3).
 *
 * Renders a `GET /api/study/mocks/attempts/:id` payload one unit at a time. A
 * unit is a set of adjacent questions sharing a frozen `stimulus_set_key`
 * (IPL-c), with its passage or table shown once beside the questions on wide
 * screens and above them on narrow ones, or a single question.
 *
 * Check (IPL-a, IPL-b): in `learn` and `practise`, an answered question gets
 * a Check button that calls `POST …/questions/:qid/check`. The answer is then
 * locked and the verdict, explanation and strategies show under it. `timed`
 * and attempts without a presentation mode (`topic_pyq`) have no Check.
 * Submit stays the end of every set; the tenant owns it (`footer`).
 *
 * The tenant renders each question's body (`renderQuestion`) and owns answer
 * state and saving. Before a check it flushes the question's save
 * (`beforeCheck`).
 *
 * Active time (TIME-1 parity, IPL-9): the shell measures each question's
 * cumulative active seconds with the mock shell's hook (`useActiveQuestionTime`).
 * The clock runs on the question the learner is working on (the unit's first
 * question until they touch or focus another), only while the tab is visible
 * and the question is not locked by a check; it is seeded from the server's
 * `time_spent_sec` on resume. The tenant reads it through `secondsSpent()` in
 * `renderQuestion` and the second argument of `beforeCheck`, and sends it as
 * `time_spent_sec` with each save (the server keeps the max).
 */
import React, { useCallback, useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";

import { api } from "../../../lib/api";
import useApiAction from "../../../lib/hooks/useApiAction";
import CheckBar from "./CheckBar";
import StimulusPanel from "./StimulusPanel";
import useActiveQuestionTime from "../../../pages/study/mocks/useActiveQuestionTime";
import { canCheck, groupQuestions, unitLabel } from "./practiceSets";
import "./practiceShell.css";

const ATTEMPTS = "/api/study/mocks/attempts";

const CHECK_ERRORS = {
  not_in_progress: "This set is closed. Submit it to see the review.",
  no_answer: "Answer this question first, then check it.",
  check_not_available: "Check isn’t available for this set.",
};

const STIMULUS_CAPTION = { passage: "Passage", caselet: "Caselet", table: "Table" };

function stimulusCaption(unit) {
  const type = (unit.stimuli || [])[0]?.stimulus_type;
  const word = STIMULUS_CAPTION[type] || "Reference";
  const n = unit.questions.length;
  if (n < 2) return word;
  const first = unit.start + 1;
  return `${word} · questions ${first}–${first + n - 1}`;
}

export default function PracticeShell({
  attempt,
  renderQuestion,
  isAnswered,
  beforeCheck,
  onChecked,
  meta,
  footer,
}) {
  const attemptId = attempt?.attempt_id || null;
  const questions = useMemo(() => attempt?.questions || [], [attempt]);
  const units = useMemo(() => groupQuestions(questions), [questions]);
  const presentationMode = attempt?.presentation_mode || null;
  const checkable = canCheck(presentationMode);
  const [unitIdx, setUnitIdx] = useState(0);
  const [checks, setChecks] = useState({}); // qid -> { status, result, error }
  const { run } = useApiAction();

  const unitNow = units[Math.min(unitIdx, Math.max(0, units.length - 1))] || null;
  const [timedQid, setTimedQid] = useState(null);
  // A new unit starts the clock on its first question.
  const unitLead = unitNow?.questions?.[0]?.question_id || null;
  useEffect(() => {
    setTimedQid(unitLead);
  }, [unitLead]);
  const timedLocked =
    !!checks[timedQid]?.result || (checkable && !!questions.find((q) => q.question_id === timedQid)?.checked);
  const tracker = useActiveQuestionTime({ questionId: timedQid, active: !!timedQid && !timedLocked });
  // Resume: continue from the seconds the server already holds.
  useEffect(() => {
    tracker.setCap(attempt?.duration_sec);
    questions.forEach((q) => tracker.seed(q.question_id, q.time_spent_sec));
  }, [tracker, attempt?.duration_sec, questions]);
  const secondsSpent = useCallback((qid) => tracker.seconds(qid), [tracker]);

  const setCheck = useCallback((qid, patch) => setChecks((c) => ({ ...c, [qid]: { ...c[qid], ...patch } })), []);
  const checkUrl = (qid) => `${ATTEMPTS}/${attemptId}/questions/${encodeURIComponent(qid)}/check`;

  // Resume: a question checked earlier is already locked; checking it again
  // returns the stored verdict and leaves checked_at unchanged (IPL-2). This is
  // a background read of that verdict, not a new mutation, so it is not routed
  // through useApiAction and a failure leaves the Check button in place.
  useEffect(() => {
    if (!attemptId || !checkable) return undefined;
    let alive = true;
    questions
      .filter((q) => q.checked)
      .forEach((q) => {
        api
          .post(`${ATTEMPTS}/${attemptId}/questions/${encodeURIComponent(q.question_id)}/check`)
          .then((result) => alive && setCheck(q.question_id, { status: "done", result, error: null }))
          .catch(() => {});
      });
    return () => {
      alive = false;
    };
  }, [attemptId, checkable, questions, setCheck]);

  const check = async (qid) => {
    setCheck(qid, { status: "checking", error: null });
    const saved = beforeCheck ? await beforeCheck(qid, secondsSpent(qid)) : true;
    if (!saved) {
      setCheck(qid, { status: "idle", error: "This answer didn’t save. Retry it, then check." });
      return;
    }
    const out = await run({
      action: () => api.post(checkUrl(qid)),
      onSuccess: (result) => {
        setCheck(qid, { status: "done", result, error: null });
        if (onChecked) onChecked(qid, result);
      },
      errorMessage: "Couldn’t check this answer.",
    });
    if (!out?.ok) {
      const code = out?.error?.code || out?.error?.detail?.code;
      setCheck(qid, { status: "idle", error: CHECK_ERRORS[code] || "Couldn’t check this answer. Try again." });
    }
  };

  const unit = unitNow;
  if (!unit) return null;
  const isSet = unit.questions.length > 1;
  const hasStimulus = (unit.stimuli || []).length > 0;

  return (
    <div className="ps-shell" data-testid="ps-shell" data-presentation={presentationMode || "none"}>
      <div className="ps-top">
        <span className="ps-kicker ps-num" data-testid="ps-counter">
          {unitLabel(unit, questions.length)}
        </span>
        {meta}
      </div>
      <div className="ps-progress" aria-hidden="true">
        <div style={{ width: `${((unit.start + unit.questions.length) / Math.max(1, questions.length)) * 100}%` }} />
      </div>

      <section
        className={`ps-unit${hasStimulus ? " ps-unit--stimulus" : ""}`}
        data-testid={isSet ? "ps-set" : "ps-single"}
        aria-label={unitLabel(unit, questions.length)}
      >
        {hasStimulus && <StimulusPanel stimuli={unit.stimuli} caption={stimulusCaption(unit)} />}
        <div className="ps-questions">
          {unit.questions.map((q, k) => {
            const c = checks[q.question_id];
            const locked = !!c?.result || (checkable && !!q.checked);
            return (
              <article
                key={q.question_id}
                className="ps-question"
                data-testid={`ps-question-${q.question_id}`}
                onPointerDownCapture={() => setTimedQid(q.question_id)}
                onFocusCapture={() => setTimedQid(q.question_id)}
              >
                {isSet && <div className="ps-kicker ps-num">Question {unit.start + k + 1}</div>}
                {renderQuestion(q, {
                  secondsSpent: () => secondsSpent(q.question_id),
                  locked,
                  verdict: c?.result ? { correct: c.result.correct_option_id, isCorrect: c.result.is_correct } : null,
                })}
                <CheckBar
                  question={q}
                  presentationMode={presentationMode}
                  answered={!!isAnswered(q)}
                  check={c}
                  onCheck={check}
                />
              </article>
            );
          })}
        </div>
      </section>

      <div className="ps-actions">
        <div className="ps-row">
          <button type="button" className="ps-btn" disabled={unitIdx === 0} onClick={() => setUnitIdx((i) => Math.max(0, i - 1))}>
            ← Previous
          </button>
          <button
            type="button"
            className="ps-btn"
            disabled={unitIdx >= units.length - 1}
            onClick={() => setUnitIdx((i) => Math.min(units.length - 1, i + 1))}
          >
            Next →
          </button>
        </div>
        {footer}
      </div>
    </div>
  );
}

PracticeShell.propTypes = {
  attempt: PropTypes.shape({
    attempt_id: PropTypes.string,
    presentation_mode: PropTypes.string,
    duration_sec: PropTypes.number,
    questions: PropTypes.arrayOf(
      PropTypes.shape({
        question_id: PropTypes.string.isRequired,
        stimulus_set_key: PropTypes.string,
        checked: PropTypes.bool,
        time_spent_sec: PropTypes.number,
        stimuli: PropTypes.arrayOf(PropTypes.object),
      }),
    ),
  }).isRequired,
  renderQuestion: PropTypes.func.isRequired,
  isAnswered: PropTypes.func.isRequired,
  beforeCheck: PropTypes.func,
  onChecked: PropTypes.func,
  meta: PropTypes.node,
  footer: PropTypes.node,
};
