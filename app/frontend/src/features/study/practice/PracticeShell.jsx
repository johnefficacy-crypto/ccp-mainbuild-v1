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
 *
 * Interaction primitives (IPL-5, IPL-d): when a question carries a usable
 * `interaction` (`resolveInteraction`), the shell builds its answer control —
 * TokenSelect, TextEntry or EliminationPanel — and hands it to the tenant as
 * `primitive` in `renderQuestion`; the tenant renders it in place of its MCQ
 * options. `evidence_pin` keeps the MCQ and turns on pinning in the
 * StimulusPanel. A missing, unknown or unusable record gives `primitive: null`
 * and the plain MCQ. Primitives read the tenant's answer through `answerFor`
 * and save through `onAnswer(qid, { selected_option_id } | { text_answer },
 * seconds)`; without both the shell builds none. A question carrying a
 * usable `sequence` (parajumble, PLAYER-1) gets SequenceAnswer: it
 * reads `arrangement` / `refusedOrder` from `answerFor` and saves
 * `onAnswer(qid, { arrangement }, seconds)`; the server resolves the order. The reviewed half
 * (`interaction_reveal`) comes only from a check result, so nothing keyed is
 * in any prop before a check. Rule-outs and pins are telemetry
 * (`mock_attempt_events`, IPL-g): never saved as answers, never scored.
 */
import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";
import PropTypes from "prop-types";

import { api } from "../../../lib/api";
import useApiAction from "../../../lib/hooks/useApiAction";
import CheckBar from "./CheckBar";
import HintPanel from "./HintPanel";
import { SET_BOARDS, resolveTool } from "./boards/boardKinds";
import StimulusPanel from "./StimulusPanel";
import useActiveQuestionTime from "../../../pages/study/mocks/useActiveQuestionTime";
import { canCheck, groupQuestions, unitLabel } from "./practiceSets";
import EliminationPanel from "./primitives/EliminationPanel";
import TextEntry from "./primitives/TextEntry";
import TokenSelect from "./primitives/TokenSelect";
import SequenceAnswer, { usableSequence } from "./primitives/SequenceAnswer";
import { KINDS, MAX_PINS, postPracticeEvent, resolveInteraction, revealFor } from "./primitives/interaction";
import "./practiceShell.css";

// IPL-8: boards load only when a question carries a usable board record.
const BoardPanel = lazy(() => import("./boards/BoardPanel"));

const ATTEMPTS = "/api/study/mocks/attempts";

const BOARD_ERRORS = {
  not_in_progress: "This set is closed. Submit it to see the review.",
  board_check_not_available: "Board checks aren’t available for this set.",
  invalid_board: "This board couldn’t be read. Clear a seat or cell and try again.",
};

const CHECK_ERRORS = {
  not_in_progress: "This set is closed. Submit it to see the review.",
  no_answer: "Answer this question first, then check it.",
  check_not_available: "Check isn’t available for this set.",
};

const HINT_ERRORS = {
  not_in_progress: "This set is closed. Submit it to see the review.",
  hints_not_available: "Hints aren’t available for this set.",
  no_hints: "No hints for this question.",
};

/** Hints already revealed on this attempt, from the attempt payload (resume). */
function initialHints(questions) {
  const out = {};
  questions.forEach((q) => {
    if (Array.isArray(q.hints) && q.hints.length) {
      out[q.question_id] = { status: "idle", shown: q.hints, remaining: q.hints_remaining ?? 0, error: null };
    }
  });
  return out;
}

const STIMULUS_CAPTION = {
  passage: "Passage", caselet: "Caselet", table: "Table",
  image: "Image", chart: "Chart", diagram: "Diagram",
};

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
  answerFor,
  onAnswer,
}) {
  const attemptId = attempt?.attempt_id || null;
  const questions = useMemo(() => attempt?.questions || [], [attempt]);
  const units = useMemo(() => groupQuestions(questions), [questions]);
  const presentationMode = attempt?.presentation_mode || null;
  const checkable = canCheck(presentationMode);
  const [unitIdx, setUnitIdx] = useState(0);
  const [checks, setChecks] = useState({}); // qid -> { status, result, error }
  const { run } = useApiAction();
  const [hints, setHints] = useState(() => initialHints(questions)); // qid -> { status, shown, remaining, error }
  // A reloaded attempt payload seeds hints not yet in local state.
  useEffect(() => setHints((h) => ({ ...initialHints(questions), ...h })), [questions]);
  const [ruledOut, setRuledOut] = useState({}); // qid -> { optionId: reason_code }
  const [pins, setPins] = useState({}); // qid -> [{ start, end }]
  const resolved = useMemo(() => {
    const out = {};
    questions.forEach((q) => {
      out[q.question_id] = resolveInteraction(q);
    });
    return out;
  }, [questions]);

  // IPL-8: the board / reasoning tool each question carries (null: plain MCQ).
  const tools = useMemo(() => {
    const out = {};
    if (!checkable) return out;
    questions.forEach((q) => {
      const t = resolveTool(q);
      if (t) out[q.question_id] = t;
    });
    return out;
  }, [questions, checkable]);
  const [boardChecks, setBoardChecks] = useState({}); // qid -> { status, result, error, done }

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

  // IPL-6: the next hint of a question's ladder. The server records it (and,
  // before a check, marks the answer assisted); a reload resumes from there.
  const setHint = useCallback((qid, patch) => setHints((h) => ({ ...h, [qid]: { ...h[qid], ...patch } })), []);
  const nextHint = async (qid) => {
    setHint(qid, { status: "loading", error: null });
    const out = await run({
      action: () => api.post(`${ATTEMPTS}/${attemptId}/questions/${encodeURIComponent(qid)}/hint`),
      onSuccess: (res) => setHint(qid, { status: "idle", shown: res.hints || [], remaining: res.remaining ?? 0, error: null }),
      errorMessage: "Couldn’t load a hint.",
    });
    if (!out?.ok) {
      const code = out?.error?.code || out?.error?.detail?.code;
      if (code === "hints_exhausted") setHint(qid, { status: "idle", remaining: 0, error: null });
      else setHint(qid, { status: "idle", error: HINT_ERRORS[code] || "Couldn’t load a hint. Try again." });
    }
  };

  // IPL-8: a set's board solution is revealed only once every question of the
  // set is checked. The lead's verdict was fetched before that, so read it
  // again (a repeat check changes nothing) once the last one is checked.
  const boardRefetched = useRef(new Set());
  useEffect(() => {
    if (!attemptId || !checkable) return;
    units.forEach((u) => {
      const lead = u.questions.find((q) => SET_BOARDS.has(tools[q.question_id]?.kind));
      if (!lead) return;
      const qid = lead.question_id;
      const r = checks[qid]?.result;
      if (!r || r.interaction_reveal || boardRefetched.current.has(qid)) return;
      if (!u.questions.every((q) => checks[q.question_id]?.result || q.checked)) return;
      boardRefetched.current.add(qid);
      api
        .post(checkUrl(qid))
        .then((result) => setCheck(qid, { status: "done", result, error: null }))
        .catch(() => {});
    });
  }, [attemptId, checkable, units, tools, checks, setCheck]); // eslint-disable-line react-hooks/exhaustive-deps

  // IPL-8 "Check my board": the server answers complete-and-correct or not.
  const setBoardCheck = useCallback(
    (qid, patch) => setBoardChecks((b) => ({ ...b, [qid]: { ...b[qid], ...patch } })),
    [],
  );
  const boardCheck = async (qid, board) => {
    setBoardCheck(qid, { status: "checking", error: null });
    const out = await run({
      action: () => api.post(`${ATTEMPTS}/${attemptId}/questions/${encodeURIComponent(qid)}/board-check`, { board }),
      onSuccess: (res) => setBoardCheck(qid, { status: "idle", result: res?.complete_and_correct === true, done: true }),
      errorMessage: "Couldn’t check this board.",
    });
    if (!out?.ok) {
      const code = out?.error?.code || out?.error?.detail?.code;
      setBoardCheck(qid, { status: "idle", error: BOARD_ERRORS[code] || "Couldn’t check this board. Try again." });
    }
  };

  const ruleOut = (qid, optionId, reason) => {
    setRuledOut((m) => ({ ...m, [qid]: { ...(m[qid] || {}), [optionId]: reason } }));
    postPracticeEvent(attemptId, "elimination_reason", { question_id: qid, option_id: optionId, reason_code: reason });
  };
  const restore = (qid, optionId) =>
    setRuledOut((m) => {
      const next = { ...(m[qid] || {}) };
      delete next[optionId];
      return { ...m, [qid]: next };
    });
  const addPin = (qid, span) => {
    if ((pins[qid] || []).length >= MAX_PINS) return;
    setPins((m) => ({ ...m, [qid]: [...(m[qid] || []), span].sort((a, b) => a.start - b.start) }));
    postPracticeEvent(attemptId, "evidence_pinned", { question_id: qid, start: span.start, end: span.end });
  };
  const removePin = (qid, i) => setPins((m) => ({ ...m, [qid]: (m[qid] || []).filter((_, k) => k !== i) }));

  const primitiveFor = (q, locked, result) => {
    // PLAYER-1: a parajumble with a usable sequence record is answered
    // by arranging it; the tenant saves the arrangement and the server
    // resolves it (EWP-SW-2-FIX1). No usable record: the plain MCQ.
    if (answerFor && onAnswer && usableSequence(q)) {
      const qid = q.question_id;
      const ans = answerFor(q) || {};
      return (
        <SequenceAnswer
          qid={qid}
          sequence={q.sequence}
          options={q.options || []}
          selectedOptionId={ans.selectedOptionId || null}
          arrangement={ans.arrangement || null}
          refusedOrder={ans.refusedOrder || null}
          onArrange={(order) => !locked && onAnswer(qid, { arrangement: order }, secondsSpent(qid))}
          locked={locked}
        />
      );
    }
    const r = resolved[q.question_id];
    if (!r || !answerFor || !onAnswer || r.kind === KINDS.PIN) return null;
    const qid = q.question_id;
    const ans = answerFor(q) || {};
    const reveal = revealFor(result, r.kind);
    const choose = (optionId) => !locked && onAnswer(qid, { selected_option_id: optionId }, secondsSpent(qid));
    if (r.kind === KINDS.TOKEN) {
      return (
        <TokenSelect
          qid={qid}
          tokens={r.interaction.tokens}
          map={r.map}
          selected={ans.selectedOptionId || null}
          onChoose={choose}
          locked={locked}
          reveal={reveal}
        />
      );
    }
    if (r.kind === KINDS.TEXT) {
      return (
        <TextEntry
          qid={qid}
          maxLen={r.interaction.max_len}
          value={ans.textAnswer || ""}
          onChange={(text) => !locked && onAnswer(qid, { text_answer: text }, secondsSpent(qid))}
          locked={locked}
          reveal={reveal}
          isCorrect={result?.is_correct === true}
        />
      );
    }
    return (
      <EliminationPanel
        qid={qid}
        options={q.options || []}
        vocabulary={r.interaction.vocabulary}
        selected={ans.selectedOptionId || null}
        onChoose={choose}
        ruledOut={ruledOut[qid] || {}}
        onRuleOut={(optionId, reason) => ruleOut(qid, optionId, reason)}
        onRestore={(optionId) => restore(qid, optionId)}
        locked={locked}
        reveal={reveal}
        correctOptionId={reveal ? result?.correct_option_id || null : null}
      />
    );
  };

  const unit = unitNow;
  if (!unit) return null;
  const isSet = unit.questions.length > 1;
  const hasStimulus = (unit.stimuli || []).length > 0;
  const isLocked = (q) => !!checks[q.question_id]?.result || (checkable && !!q.checked);

  // Evidence pinning: the question being worked on if it pins, else the
  // unit's first question that does.
  const pinQs = unit.questions.filter((q) => resolved[q.question_id]?.kind === KINDS.PIN);
  const pinQ = pinQs.find((q) => q.question_id === timedQid) || pinQs[0] || null;
  const pinCfg = pinQ
    ? {
        qid: pinQ.question_id,
        stimulusId: String(resolved[pinQ.question_id].interaction.stimulus_id),
        label: isSet ? `Evidence for question ${unit.start + unit.questions.indexOf(pinQ) + 1}` : "Your evidence",
        pins: pins[pinQ.question_id] || [],
        onPin: (span) => addPin(pinQ.question_id, span),
        onRemove: (i) => removePin(pinQ.question_id, i),
        locked: isLocked(pinQ),
        reveal: revealFor(checks[pinQ.question_id]?.result, KINDS.PIN),
      }
    : null;

  // IPL-8: a seating / grid board belongs to the set and draws once, beside
  // the stimulus, from the first question that carries it.
  const boardQ = unit.questions.find((q) => SET_BOARDS.has(tools[q.question_id]?.kind)) || null;
  const boardTool = boardQ ? tools[boardQ.question_id] : null;
  const setOpen = unit.questions.some((q) => !isLocked(q));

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
        {hasStimulus && <StimulusPanel stimuli={unit.stimuli} caption={stimulusCaption(unit)} pin={pinCfg} attemptId={attemptId || undefined} />}
        {boardTool && (
          <Suspense fallback={null}>
            <BoardPanel
              tool={boardTool}
              qid={boardQ.question_id}
              revealed={revealFor(checks[boardQ.question_id]?.result, boardTool.kind)}
              presentationMode={presentationMode}
              setOpen={setOpen}
              boardCheck={boardChecks[boardQ.question_id]}
              onBoardCheck={boardCheck}
            />
          </Suspense>
        )}
        <div className="ps-questions">
          {unit.questions.map((q, k) => {
            const c = checks[q.question_id];
            const locked = isLocked(q);
            return (
              <article
                key={q.question_id}
                className="ps-question"
                data-testid={`ps-question-${q.question_id}`}
                onPointerDownCapture={() => setTimedQid(q.question_id)}
                onFocusCapture={() => setTimedQid(q.question_id)}
              >
                {isSet && <div className="ps-kicker ps-num">Question {unit.start + k + 1}</div>}
                {!isSet && hasStimulus && <div className="ps-kicker">Question</div>}
                {renderQuestion(q, {
                  secondsSpent: () => secondsSpent(q.question_id),
                  locked,
                  verdict: c?.result ? { correct: c.result.correct_option_id, isCorrect: c.result.is_correct } : null,
                  primitive: primitiveFor(q, locked, c?.result),
                })}
                {tools[q.question_id] && !SET_BOARDS.has(tools[q.question_id].kind) && (
                  <Suspense fallback={null}>
                    <BoardPanel
                      tool={tools[q.question_id]}
                      qid={q.question_id}
                      revealed={revealFor(c?.result, tools[q.question_id].kind)}
                      disabled={locked}
                      presentationMode={presentationMode}
                    />
                  </Suspense>
                )}
                <HintPanel
                  question={q}
                  presentationMode={presentationMode}
                  checked={!!c?.result || !!q.checked}
                  hint={hints[q.question_id]}
                  onHint={nextHint}
                />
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
        hints_available: PropTypes.bool,
        hints: PropTypes.arrayOf(PropTypes.object),
        hints_remaining: PropTypes.number,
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
  answerFor: PropTypes.func,
  onAnswer: PropTypes.func,
};
