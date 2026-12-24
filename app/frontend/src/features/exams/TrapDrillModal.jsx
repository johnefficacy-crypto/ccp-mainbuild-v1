import React, { useCallback, useEffect, useRef, useState } from "react";
import PropTypes from "prop-types";
import { Loader2, ShieldCheck, X } from "lucide-react";

import { api } from "../../lib/api";
import useApiAction from "../../lib/hooks/useApiAction";
import useAnswerSync, { SYNC } from "../../pages/study/mocks/useAnswerSync";
import MathRenderer from "../../pages/study/mocks/components/questions/shared/MathRenderer";
import QuestionStem from "../../pages/study/mocks/components/questions/shared/QuestionStem";
import { formatOptionLabel } from "../../pages/study/mocks/optionLabels";
import PracticeShell from "../study/practice/PracticeShell";
import { tolerateAnswerLocked } from "../study/practice/practiceSets";

const ATTEMPTS = "/api/study/mocks/attempts";

/**
 * Trap-awareness drill (TRAP-1).
 *
 * The drill is a server-graded practice attempt: opening the modal posts
 * `/trap-drill/start` (the drill's own selection, frozen as an
 * `interactive_practice` attempt in `practise`), then plays it in the shared
 * PracticeShell. Each answer is checked on the server's check route; the
 * verdict, explanation and "Why this trap" insights come back with the check.
 * Nothing here knows the answer key or reports a result.
 */
function byDisplayOrder(a, b) {
  const ad = a?.display_order;
  const bd = b?.display_order;
  if (ad == null && bd == null) return 0;
  if (ad == null) return 1;
  if (bd == null) return -1;
  return ad - bd;
}

function Options({ q, selected, locked, verdict, onChoose }) {
  const ordered = [...(q.options || [])].sort(byDisplayOrder);
  return (
    <div className="space-y-2" role="radiogroup" aria-label="Options">
      {ordered.map((o, pos) => {
        let tone = "border-clay-200 hover:bg-clay-50";
        if (verdict && o.id === verdict.correct) tone = "border-emerald-500 bg-emerald-50";
        else if (verdict && o.id === selected) tone = "border-rose-500 bg-rose-50";
        else if (o.id === selected) tone = "border-sage-500 bg-sage-50";
        return (
          <button
            key={o.id}
            type="button"
            role="radio"
            aria-checked={o.id === selected}
            disabled={locked}
            onClick={() => onChoose(o.id)}
            className={`w-full text-left rounded-xl border px-3 py-2 text-sm flex gap-2 ${tone}`}
            data-testid={`trap-drill-option-${o.id}`}
          >
            <span className="font-semibold shrink-0">{formatOptionLabel(o, pos)}</span>
            <MathRenderer text={o.option_text} className="qtext-option" />
          </button>
        );
      })}
    </div>
  );
}

Options.propTypes = {
  q: PropTypes.shape({ options: PropTypes.arrayOf(PropTypes.object) }).isRequired,
  selected: PropTypes.string,
  locked: PropTypes.bool,
  verdict: PropTypes.shape({ correct: PropTypes.string }),
  onChoose: PropTypes.func.isRequired,
};

export default function TrapDrillModal({
  open,
  onClose,
  examSlug,
  topicId,
  size = 5,
  initialSeed = null,
  onSeedChange,
}) {
  const [phase, setPhase] = useState("idle"); // idle | loading | answering | done | empty | error
  const [attempt, setAttempt] = useState(null);
  const [answers, setAnswers] = useState({});
  const [checkedIds, setCheckedIds] = useState(() => new Set());
  const [message, setMessage] = useState("");
  const { run, busy } = useApiAction();
  const closeBtnRef = useRef(null);
  const attemptId = attempt?.attempt_id || null;

  // A save landing after its question was checked is refused 409
  // answer_locked; the server already holds the checked answer.
  const postAnswer = useCallback(
    (payload) => tolerateAnswerLocked((p) => api.post(`${ATTEMPTS}/${attemptId}/answer`, p, { autosave: true }))(payload),
    [attemptId]
  );
  const sync = useAnswerSync({ postAnswer, debounceMs: 300 });

  const startDrill = useCallback(
    async (seed) => {
      setMessage("");
      setPhase("loading");
      const out = await run({
        action: async () => {
          let started;
          try {
            started = await api.post(`/api/exam-intelligence/exams/${examSlug}/trap-drill/start`, {
              topic_id: topicId || null,
              size,
              seed: seed ?? null,
            });
          } catch (e) {
            if (e?.status === 409) return { empty: true };
            throw e;
          }
          const a = await api.get(`${ATTEMPTS}/${started.attempt_id}`);
          return { started, attempt: a };
        },
        errorMessage: "Couldn’t start the drill. Please try again.",
      });
      if (!out?.ok) {
        setPhase("error");
        return;
      }
      const { empty, started, attempt: a } = out.data || {};
      if (empty) {
        setPhase("empty");
        return;
      }
      if (started?.drill_seed && onSeedChange) onSeedChange(started.drill_seed);
      const restored = {};
      (a?.questions || []).forEach((q) => {
        if (q.selected_option_id) restored[q.question_id] = q.selected_option_id;
      });
      setAnswers(restored);
      setCheckedIds(new Set((a?.questions || []).filter((q) => q.checked).map((q) => q.question_id)));
      setAttempt(a);
      setPhase(a?.status && a.status !== "in_progress" ? "done" : "answering");
    },
    [run, examSlug, topicId, size, onSeedChange]
  );

  // Start on open, reset on close.
  useEffect(() => {
    if (open) startDrill(initialSeed);
    else {
      setAttempt(null);
      setAnswers({});
      setCheckedIds(new Set());
      setPhase("idle");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  useEffect(() => {
    if (open && closeBtnRef.current) closeBtnRef.current.focus();
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => {
      if (e.key === "Escape") onClose?.();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const choose = (qid, optionId, seconds) => {
    if (checkedIds.has(qid)) return; // locked by Check
    setAnswers((s) => ({ ...s, [qid]: optionId }));
    sync.queueSave(qid, {
      question_id: qid,
      selected_option_id: optionId,
      is_marked_for_review: false,
      time_spent_sec: Math.max(0, Number(seconds) || 0),
    });
  };

  // The server grades what it holds, so this question's save must land first.
  const beforeCheck = async (qid, seconds) => {
    if (answers[qid] != null && !checkedIds.has(qid)) {
      sync.queueSave(qid, {
        question_id: qid,
        selected_option_id: answers[qid],
        is_marked_for_review: false,
        time_spent_sec: Math.max(0, Number(seconds) || 0),
      });
    }
    const { failedIds } = await sync.flushAll();
    return !failedIds.includes(qid);
  };

  const finish = async () => {
    setMessage("");
    const { failedIds, answeredCount } = await sync.flushAll();
    if (failedIds.length) {
      setMessage(`${failedIds.length} answer(s) didn’t save. Retry before finishing.`);
      return;
    }
    const out = await run({
      action: () => api.post(`${ATTEMPTS}/${attemptId}/submit`, { claimed_answered_count: answeredCount || null }),
      errorMessage: "Couldn’t finish the drill. Your answers are saved — try again.",
    });
    if (out?.ok) setPhase("done");
  };

  if (!open) return null;

  const qs = attempt?.questions || [];
  const answered = qs.filter((q) => answers[q.question_id] != null).length;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-clay-900/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="trap-drill-title"
      data-testid="trap-drill-modal"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose?.();
      }}
    >
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <header className="flex items-start justify-between gap-3 px-5 py-4 border-b border-clay-100">
          <div className="min-w-0">
            <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
              Trap-awareness drill
            </div>
            <h2 id="trap-drill-title" className="font-heading text-xl font-semibold mt-0.5">
              {phase === "done" ? "Drill complete" : "Spot the trap"}
            </h2>
          </div>
          <div className="flex items-center gap-2">
            <span
              className="pill pill-sage inline-flex items-center gap-1 text-[11px]"
              title="Drill questions come only from verified past papers"
            >
              <ShieldCheck className="h-3 w-3" aria-hidden="true" />
              Verified-only
            </span>
            <button
              ref={closeBtnRef}
              type="button"
              onClick={onClose}
              aria-label="Close drill"
              className="rounded-full p-1 hover:bg-clay-100 focus:outline-none focus:ring-2 focus:ring-sage-300"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </header>

        <div className="px-5 py-5">
          {(phase === "idle" || phase === "loading") && (
            <div className="flex items-center gap-2 text-sm text-muted-foreground" data-testid="trap-drill-loading">
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              Building your drill…
            </div>
          )}
          {phase === "empty" && (
            <p className="text-sm text-muted-foreground" data-testid="trap-drill-empty">
              No verified past-paper questions are ready for a drill on this exam yet.
            </p>
          )}
          {phase === "error" && (
            <div className="space-y-3" data-testid="trap-drill-error">
              <p className="text-sm text-rose-700" role="alert">
                Couldn’t start the drill. Please try again.
              </p>
              <button type="button" className="btn btn-primary" onClick={() => startDrill(null)}>
                Try again
              </button>
            </div>
          )}
          {phase === "answering" && (
            <div data-testid="trap-drill-shell">
              <PracticeShell
                attempt={attempt}
                isAnswered={(q) => answers[q.question_id] != null}
                beforeCheck={beforeCheck}
                onChecked={(qid) => setCheckedIds((s) => new Set(s).add(qid))}
                meta={
                  <span className="text-xs text-muted-foreground" data-testid="trap-drill-progress">
                    {answered} of {qs.length} answered
                    {sync.pendingCount ? " · saving…" : ""}
                  </span>
                }
                renderQuestion={(q, { locked, verdict, secondsSpent }) => (
                  <>
                    <div className="mb-3" data-testid="trap-drill-stem">
                      <QuestionStem text={q.question_text} />
                    </div>
                    <Options
                      q={q}
                      selected={answers[q.question_id]}
                      locked={locked}
                      verdict={verdict}
                      onChoose={(opt) => choose(q.question_id, opt, secondsSpent())}
                    />
                    {sync.syncStates[q.question_id]?.state === SYNC.FAILED && (
                      <p className="text-xs text-rose-700 mt-2" role="alert">
                        This answer didn’t save.{" "}
                        <button type="button" className="underline" onClick={() => sync.retryNow(q.question_id)}>
                          Retry
                        </button>
                      </p>
                    )}
                  </>
                )}
                footer={
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={finish}
                    disabled={busy}
                    data-testid="trap-drill-finish"
                  >
                    {busy ? "Finishing…" : `Finish drill (${answered}/${qs.length})`}
                  </button>
                }
              />
              {message && (
                <p className="text-sm text-rose-700 mt-2" role="alert">
                  {message}
                </p>
              )}
            </div>
          )}
          {phase === "done" && (
            <div className="space-y-3" data-testid="trap-drill-done">
              <p className="text-sm">Drill finished. Your answers are saved.</p>
              <div className="flex flex-wrap gap-2">
                {attemptId && (
                  <a className="btn btn-secondary" href={`/app/study/mocks/attempts/${attemptId}/review`}>
                    Review answers
                  </a>
                )}
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => startDrill(null)}
                  data-testid="trap-drill-restart"
                >
                  Run another drill
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

TrapDrillModal.propTypes = {
  open: PropTypes.bool,
  onClose: PropTypes.func,
  examSlug: PropTypes.string.isRequired,
  topicId: PropTypes.string,
  size: PropTypes.number,
  initialSeed: PropTypes.number,
  onSeedChange: PropTypes.func,
};
