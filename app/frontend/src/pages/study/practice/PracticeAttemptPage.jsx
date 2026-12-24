/**
 * PracticeAttemptPage — the host that plays an interactive practice attempt
 * in the shared PracticeShell (PLAYER-1).
 *
 * Route: /app/study/mocks/attempts/:attemptId, chosen by AttemptShellRouter
 * when the attempt payload carries a `presentation_mode` (learn · practise ·
 * timed), which only an `interactive_practice` attempt has.
 * Every set the Practice page starts lands here: topic, group, alias
 * (parajumbles) and Daily mix. It takes over the tenant role the retired
 * English drill page held: answer state, saving (useAnswerSync), the
 * question body and Submit. PracticeShell owns units, Check, hints, boards
 * and the answer primitives.
 *
 * Parajumbles (EWP-SW-2-FIX1/FIX2): a sequence answer is the ARRANGEMENT,
 * posted to `/answer`; the server resolves it to an option (PYQ) or keeps it
 * for Check (authored). A PYQ order no option names is refused 422
 * `order_not_in_choices` and shown as a note; nothing is matched here.
 * A save landing after its question was checked is refused 409
 * `answer_locked`: the server holds the checked answer, so that is success.
 *
 * Submit flushes every save, then posts `/submit` and opens the result page,
 * exactly as the mock shell does.
 */
import React, { useCallback, useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { Link, useNavigate, useParams } from "react-router-dom";

import { api } from "../../../lib/api";
import useApiAction from "../../../lib/hooks/useApiAction";
import PracticeShell from "../../../features/study/practice/PracticeShell";
import { canCheck, tolerateAnswerLocked } from "../../../features/study/practice/practiceSets";
import { isOrderNotInChoices } from "../../../features/study/practice/primitives/sequenceOrder";
import useAnswerSync, { SYNC } from "../mocks/useAnswerSync";
import QuestionStem from "../mocks/components/questions/shared/QuestionStem";
import MathRenderer from "../mocks/components/questions/shared/MathRenderer";
import { formatOptionLabel } from "../mocks/optionLabels";
import { getAttemptReturnContext } from "../mocks/attemptReturnContext";

const ATTEMPTS = "/api/study/mocks/attempts";

const seconds = (s) => Math.max(0, Number(s) || 0);

function byDisplayOrder(a, b) {
  return (a?.display_order ?? 0) - (b?.display_order ?? 0);
}

function Options({ q, selected, locked, verdict, onChoose }) {
  const ordered = [...(q.options || [])].sort(byDisplayOrder);
  return (
    <div className="space-y-2" role="radiogroup" aria-label="Options" data-testid={`pa-options-${q.question_id}`}>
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
            disabled={!!locked}
            onClick={() => onChoose(o.id)}
            className={`flex min-h-[44px] w-full gap-2 rounded-xl border px-3 py-2 text-left text-sm ${tone}`}
            data-testid={`pa-option-${o.id}`}
          >
            <span className="shrink-0 font-semibold">{formatOptionLabel(o, pos)}</span>
            <MathRenderer text={o.option_text || ""} className="qtext-option" />
          </button>
        );
      })}
    </div>
  );
}

Options.propTypes = {
  q: PropTypes.shape({ question_id: PropTypes.string, options: PropTypes.arrayOf(PropTypes.object) }).isRequired,
  selected: PropTypes.string,
  locked: PropTypes.bool,
  verdict: PropTypes.shape({ correct: PropTypes.string }),
  onChoose: PropTypes.func.isRequired,
};

function restoreFrom(questions, key, keep) {
  const out = {};
  (questions || []).forEach((q) => {
    if (keep(q[key])) out[q.question_id] = q[key];
  });
  return out;
}

export default function PracticeAttemptPage({ initialAttempt = null }) {
  const { attemptId } = useParams();
  const navigate = useNavigate();
  const resultRoute = `/app/study/mocks/attempts/${attemptId}/result`;
  // Set only by `seed`, together with the restored answers, so the first
  // render of a question already has its saved answer (resume).
  const [attempt, setAttempt] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [answers, setAnswers] = useState({});
  const [texts, setTexts] = useState({});
  // EWP-SW-2-FIX1/FIX2: each question's last saved arrangement, and the last
  // one the server said no choice names (PYQ only).
  const [arrangements, setArrangements] = useState({});
  const [refused, setRefused] = useState({});
  const [checkedIds, setCheckedIds] = useState(() => new Set());
  const [message, setMessage] = useState("");
  const { run, busy } = useApiAction();
  const returnCtx = useMemo(() => getAttemptReturnContext(attemptId), [attemptId]);

  const seed = useCallback((a) => {
    const qs = a?.questions || [];
    setAnswers(restoreFrom(qs, "selected_option_id", Boolean));
    setTexts(restoreFrom(qs, "text_answer", (v) => typeof v === "string" && !!v));
    setArrangements(restoreFrom(qs, "arrangement", Array.isArray));
    setRefused({});
    setCheckedIds(new Set(qs.filter((q) => q.checked).map((q) => q.question_id)));
    setAttempt(a);
  }, []);

  useEffect(() => {
    let alive = true;
    const apply = (a) => {
      if (!alive) return;
      if (a?.status && a.status !== "in_progress") {
        navigate(resultRoute, { replace: true });
        return;
      }
      seed(a);
    };
    if (initialAttempt) apply(initialAttempt);
    else
      api
        .get(`${ATTEMPTS}/${attemptId}`)
        .then(apply)
        .catch(() => alive && setLoadError(true));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attemptId]);

  const postAnswer = useCallback(
    async (payload) => {
      const post = tolerateAnswerLocked((p) => api.post(`${ATTEMPTS}/${attemptId}/answer`, p, { autosave: true }));
      if (!Array.isArray(payload.arrangement)) return post(payload);
      const qid = payload.question_id;
      try {
        const res = await post(payload);
        if (res?.locked) return res;
        // A PYQ save names the option its order matched; an authored save
        // never does (SW2F2-a) and is answered by its arrangement alone.
        if (res?.selected_option_id) setAnswers((a) => ({ ...a, [qid]: res.selected_option_id }));
        setArrangements((m) => ({ ...m, [qid]: payload.arrangement }));
        setRefused((m) => ({ ...m, [qid]: null }));
        return res;
      } catch (e) {
        // 422 order_not_in_choices: nothing was written; the learner fixes it
        // by rearranging. Not a failed save to retry.
        if (isOrderNotInChoices(e)) {
          setRefused((m) => ({ ...m, [qid]: payload.arrangement }));
          return { ok: false, refused: true };
        }
        throw e;
      }
    },
    [attemptId],
  );
  const sync = useAnswerSync({ postAnswer, debounceMs: 300 });

  const save = (qid, patch, secs) =>
    sync.queueSave(qid, { question_id: qid, ...patch, is_marked_for_review: false, time_spent_sec: seconds(secs) });

  const choose = (qid, optionId, secs) => {
    if (checkedIds.has(qid)) return; // locked by Check (IPL-b)
    setAnswers((a) => ({ ...a, [qid]: optionId }));
    save(qid, { selected_option_id: optionId }, secs);
  };
  const type = (qid, text, secs) => {
    if (checkedIds.has(qid)) return;
    setTexts((t) => ({ ...t, [qid]: text }));
    save(qid, { text_answer: text }, secs);
  };
  // The arrangement itself is saved; the server maps it (or refuses it).
  const arrange = (qid, order, secs) => {
    if (checkedIds.has(qid)) return;
    save(qid, { arrangement: order }, secs);
  };

  const onAnswer = (qid, patch, secs) => {
    if ("arrangement" in patch) return arrange(qid, patch.arrangement, secs);
    if ("text_answer" in patch) return type(qid, patch.text_answer, secs);
    return choose(qid, patch.selected_option_id, secs);
  };

  // Before a Check the server must hold this question's latest answer.
  const beforeCheck = async (qid, secs) => {
    if (!checkedIds.has(qid)) {
      if (texts[qid]) save(qid, { text_answer: texts[qid] }, secs);
      else if (arrangements[qid]) save(qid, { arrangement: arrangements[qid] }, secs);
      else if (answers[qid] != null) save(qid, { selected_option_id: answers[qid] }, secs);
    }
    const { failedIds } = await sync.flushAll();
    return !failedIds.includes(qid);
  };

  const onChecked = (qid) => setCheckedIds((s) => new Set(s).add(qid));

  const submit = async () => {
    setMessage("");
    const { failedIds, answeredCount } = await sync.flushAll();
    if (failedIds.length) {
      setMessage(`${failedIds.length} answer(s) didn’t save. Retry before finishing.`);
      return;
    }
    const out = await run({
      action: () => api.post(`${ATTEMPTS}/${attemptId}/submit`, { claimed_answered_count: answeredCount || null }),
      errorMessage: "Couldn’t finish this set. Your answers are saved — try again.",
    });
    if (out?.ok) navigate(resultRoute, { replace: true });
  };

  if (loadError) {
    return (
      <div className="mx-auto max-w-3xl p-4" data-testid="practice-attempt-error">
        <p className="text-sm">This set couldn’t be loaded. Refresh to try again.</p>
      </div>
    );
  }
  if (!attempt) return <div className="p-4">Loading…</div>;

  const qs = attempt.questions || [];
  const isAnswered = (q) =>
    answers[q.question_id] != null || !!(texts[q.question_id] || "").trim() || !!arrangements[q.question_id];
  const answered = qs.filter(isAnswered).length;
  const checking = canCheck(attempt.presentation_mode);

  return (
    <div className="mx-auto max-w-5xl p-4" data-testid="practice-attempt">
      {returnCtx && (
        <Link to={returnCtx.return_to} className="mb-3 inline-block text-sm underline" data-testid="attempt-back-source">
          ← {returnCtx.source_label}
        </Link>
      )}
      <PracticeShell
        attempt={attempt}
        isAnswered={isAnswered}
        answerFor={(q) => ({
          selectedOptionId: answers[q.question_id] || null,
          textAnswer: texts[q.question_id] || "",
          arrangement: arrangements[q.question_id] || null,
          refusedOrder: refused[q.question_id] || null,
        })}
        onAnswer={onAnswer}
        beforeCheck={beforeCheck}
        onChecked={onChecked}
        meta={
          <span className="ps-kicker ps-num" data-testid="practice-attempt-sync">
            {answered} answered
            {sync.pendingCount ? " · saving…" : ""}
            {sync.failedCount ? ` · ${sync.failedCount} not saved` : ""}
          </span>
        }
        renderQuestion={(q, { locked, verdict, secondsSpent, primitive }) => (
          <>
            {!primitive || !q.sequence ? (
              <div className="mb-3" data-testid={`pa-stem-${q.question_id}`}>
                <QuestionStem text={q.question_text} topic={q.topic_name} />
              </div>
            ) : null}
            {primitive || (
              <Options
                q={q}
                selected={answers[q.question_id] || null}
                locked={locked}
                verdict={verdict}
                onChoose={(opt) => choose(q.question_id, opt, secondsSpent())}
              />
            )}
            {sync.syncStates[q.question_id]?.state === SYNC.FAILED && (
              <p className="ps-note ps-note--bad" data-testid="pa-save-failed">
                This answer didn’t save.{" "}
                <button type="button" className="ps-btn ps-btn--sm" onClick={() => sync.retryNow(q.question_id)}>
                  Retry
                </button>
              </p>
            )}
          </>
        )}
        footer={
          <button type="button" className="ps-btn ps-btn--primary" onClick={submit} disabled={busy} data-testid="practice-attempt-submit">
            {busy ? "Submitting…" : `${checking ? "Finish set" : "Submit set"} (${answered}/${qs.length})`}
          </button>
        }
      />
      {message && (
        <p className="ps-note ps-note--bad mt-3" role="alert" data-testid="practice-attempt-message">
          {message}
        </p>
      )}
    </div>
  );
}

PracticeAttemptPage.propTypes = {
  initialAttempt: PropTypes.object,
};
