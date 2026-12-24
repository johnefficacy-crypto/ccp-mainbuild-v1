import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import QuestionStem from "./components/questions/shared/QuestionStem";
import QuestionStimuli from "./components/questions/shared/QuestionStimuli";
import MathRenderer from "./components/questions/shared/MathRenderer";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../../../lib/api";
import useAnswerSync from "./useAnswerSync";
import AnswerSyncIndicator from "./AnswerSyncIndicator";
import { blockOfQuestion } from "./timingBlocks";
import { createActiveTimeTracker } from "./activeTimeTracker";
import {
  AntiCheatProvider,
  QuestionPalette,
  SectionLockGuard,
  SectionTimer,
  SubmitConfirmDialog,
} from "./components/shell";

export default function TcsIonAttemptShell() {
  const { attemptId } = useParams();
  const navigate = useNavigate();
  const [attempt, setAttempt] = useState(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [failedModalOpen, setFailedModalOpen] = useState(false);
  const [violationCount, setViolationCount] = useState(0);
  const [responses, setResponses] = useState({});
  // MOCK-FIX-3 locked timing blocks — always restored from the server.
  const [blockRemaining, setBlockRemaining] = useState(null);
  const [blockTick, setBlockTick] = useState(0);
  const [advanceOpen, setAdvanceOpen] = useState(false);
  const [transitioning, setTransitioning] = useState(false);
  const [blockNotice, setBlockNotice] = useState(null);
  const refreshingRef = useRef(false);
  const onBlockClosedRef = useRef(null);

  const postAnswer = useCallback(
    (payload) => api.post(`/api/study/mocks/attempts/${attemptId}/answer`, payload, { autosave: true }),
    [attemptId],
  );
  const onBlockClosed = useCallback((detail) => onBlockClosedRef.current?.(detail), []);
  const answerSync = useAnswerSync({ postAnswer, onBlockClosed });
  // TIME-1: cumulative active seconds per question (see activeTimeTracker).
  const timeTrackerRef = useRef(null);
  if (!timeTrackerRef.current) timeTrackerRef.current = createActiveTimeTracker();

  useEffect(() => {
    (async () => {
      const data = await api.get(`/api/study/mocks/attempts/${attemptId}`);
      setAttempt(data);
      setCurrentIdx(Math.max(0, Number(data.current_question_index || 0)));
      if (data.blocks_locked) {
        setBlockRemaining(data.current_block_remaining_sec ?? null);
        setBlockTick((t) => t + 1);
        const first = (data.questions || []).findIndex(
          (qq) => blockOfQuestion(data.blocks, qq) === data.current_block_index,
        );
        if (first >= 0) setCurrentIdx(first);
      }
      const initial = {};
      for (const qq of data.questions || []) {
        initial[qq.question_id] = { selected_option_id: qq.selected_option_id || null };
      }
      setResponses(initial);
      const tracker = timeTrackerRef.current;
      tracker.setCap(data.duration_sec);
      let maxSeq = 0;
      for (const qq of data.questions || []) {
        tracker.seed(qq.question_id, qq.time_spent_sec);
        maxSeq = Math.max(maxSeq, Number(qq.client_seq) || 0);
      }
      answerSync.seedSeq?.(maxSeq);
    })();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attemptId]);

  // Run the clock for the current question only while the tab is visible.
  useEffect(() => {
    const tracker = timeTrackerRef.current;
    const cq = attempt?.questions?.[currentIdx];
    const qid = cq?.question_id || null;
    tracker.focus(qid);
    const readOnly = Boolean(attempt?.blocks_locked)
      && blockOfQuestion(attempt.blocks, cq) !== attempt.current_block_index;
    if (qid && document.visibilityState !== "hidden" && !transitioning && !readOnly) tracker.resume();
    else tracker.pause();
  }, [attempt, currentIdx, transitioning]);

  // MOCK-FIX-3: re-read after a block transition and move to the open block.
  const refreshBlocks = useCallback(async (reason) => {
    if (refreshingRef.current) return;
    refreshingRef.current = true;
    setTransitioning(true);
    try {
      const data = await api.get(`/api/study/mocks/attempts/${attemptId}`);
      if (data.status === "submitted") {
        navigate(`/app/study/mocks/attempts/${attemptId}/result`, { replace: true });
        return;
      }
      setAttempt(data);
      setBlockRemaining(data.current_block_remaining_sec ?? null);
      setBlockTick((t) => t + 1);
      const qs = data.questions || [];
      setResponses((prev) => {
        const next = { ...prev };
        for (const qq of qs) {
          if (blockOfQuestion(data.blocks, qq) !== data.current_block_index) {
            next[qq.question_id] = { selected_option_id: qq.selected_option_id || null };
          }
        }
        return next;
      });
      const first = qs.findIndex((qq) => blockOfQuestion(data.blocks, qq) === data.current_block_index);
      if (first >= 0) setCurrentIdx(first);
      const to = (data.blocks || []).find((b) => b.block_index === data.current_block_index);
      if (reason) {
        setBlockNotice(reason === "expired"
          ? `Time's up. You're now on ${to?.label || "the next part"}.`
          : `That part has closed. You're now on ${to?.label || "the next part"}. Your saved answers are kept.`);
      }
    } finally {
      refreshingRef.current = false;
      setTransitioning(false);
    }
  }, [attemptId, navigate]);
  onBlockClosedRef.current = () => refreshBlocks("closed");

  // The open block's own clock.
  useEffect(() => {
    if (!attempt?.blocks_locked) return undefined;
    const id = setInterval(() => setBlockRemaining((p) => (p === null ? null : Math.max(0, p - 1))), 1000);
    return () => clearInterval(id);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attempt?.blocks_locked, blockTick]);
  const expiryFiredRef = useRef(-1);
  useEffect(() => {
    if (!attempt?.blocks_locked || blockRemaining !== 0 || expiryFiredRef.current === blockTick) return;
    expiryFiredRef.current = blockTick;
    (async () => {
      const blocks = attempt.blocks || [];
      const cb = attempt.current_block_index;
      const qids = (attempt.questions || [])
        .filter((qq) => blockOfQuestion(blocks, qq) === cb)
        .map((qq) => qq.question_id);
      await answerSync.flushMany?.(qids);
      // After the last block the server auto-submits; the re-read routes to the result.
      await refreshBlocks("expired");
    })();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [blockRemaining, attempt?.blocks_locked]);

  useEffect(() => {
    const onVisibility = () => {
      if (document.visibilityState === "hidden") timeTrackerRef.current.pause();
      else timeTrackerRef.current.resume();
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => document.removeEventListener("visibilitychange", onVisibility);
  }, []);

  // Warn (don't block) on leave while answers are still un-synced.
  useEffect(() => {
    if (!answerSync.hasUnsynced) return undefined;
    const handler = (e) => {
      e.preventDefault();
      e.returnValue = "";
      return "";
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [answerSync.hasUnsynced]);

  useEffect(() => {
    if (answerSync.failedCount === 0) setFailedModalOpen(false);
  }, [answerSync.failedCount]);

  const config = attempt?.template_config || {};
  const sections = attempt?.sections || [];
  const currentSection = sections[attempt?.current_section_index || 0] || null;
  const q = (attempt?.questions || [])[currentIdx] || null;

  const paletteItems = useMemo(() => (attempt?.questions || []).map((qq, i) => ({
    id: qq.question_id,
    label: String(i + 1),
    status: (responses[qq.question_id]?.selected_option_id) ? "answered" : "not_visited",
    onClick: () => setCurrentIdx(i),
  })), [attempt, responses]);

  const selectOption = useCallback((questionId, optionId) => {
    if (attempt?.blocks_locked) {
      const qq = (attempt.questions || []).find((x) => x.question_id === questionId);
      if (blockOfQuestion(attempt.blocks, qq) !== attempt.current_block_index) return;
    }
    setResponses((prev) => ({ ...prev, [questionId]: { ...prev[questionId], selected_option_id: optionId } }));
    answerSync.queueSave(questionId, {
      question_id: questionId,
      selected_option_id: optionId,
      is_marked_for_review: false,
      time_spent_sec: timeTrackerRef.current.seconds(questionId),
    });
  }, [answerSync, attempt]);

  const antiCheatPolicy = () => {
    const policy = config.anti_cheat_policy || "warn";
    const next = violationCount + 1;
    setViolationCount(next);
    if (policy === "strict" && next >= Number(config.anti_cheat_threshold || 3)) {
      api.post(`/api/study/mocks/attempts/${attemptId}/submit`, { reason: "anti_cheat_threshold" }).then(() => {
        navigate(`/app/study/mocks/attempts/${attemptId}/result`, { replace: true });
      });
    }
  };

  if (!attempt) return <div>Loading…</div>;

  const { pendingCount, failedCount } = answerSync;
  const submitDisabled = pendingCount > 0;
  const submitTooltip = pendingCount > 0
    ? `Waiting for ${pendingCount} answer${pendingCount === 1 ? "" : "s"} to save`
    : undefined;
  const onSubmitClick = () => {
    if (failedCount > 0) {
      setFailedModalOpen(true);
      return;
    }
    setConfirmOpen(true);
  };
  const resp = responses[q?.question_id] || {};
  const blocksLocked = Boolean(attempt.blocks_locked);
  const blocks = attempt.blocks || [];
  const curBlock = blocks.find((b) => b.block_index === attempt.current_block_index) || null;
  const nextBlock = blocks.find((b) => b.block_index === Number(attempt.current_block_index) + 1) || null;
  const qReadOnly = blocksLocked && blockOfQuestion(blocks, q) !== attempt.current_block_index;
  const confirmAdvance = async () => {
    setAdvanceOpen(false);
    const cb = attempt.current_block_index;
    setTransitioning(true);
    try {
      const qids = (attempt.questions || [])
        .filter((qq) => blockOfQuestion(blocks, qq) === cb)
        .map((qq) => qq.question_id);
      await answerSync.flushMany?.(qids);
      await api.post(`/api/study/mocks/attempts/${attemptId}/blocks/advance`, { block_index: cb });
    } catch (e) {
      console.warn("[TcsShell] advance failed; re-reading state:", e);
    } finally {
      setTransitioning(false);
    }
    await refreshBlocks(null);
  };

  return (
    <AntiCheatProvider enforceFullscreen={Boolean(config.tcs_ion_fullscreen)} blockCopy blockPaste onViolation={antiCheatPolicy}>
      <SectionLockGuard locked={config.allow_switching === false}>
        {blocksLocked ? (
          <div data-testid="tcs-block-timer" aria-label={`Time left in ${curBlock?.label || "this part"}`}>
            {curBlock?.label} · {blockRemaining == null ? "--" : `${Math.floor(blockRemaining / 60)}:${String(blockRemaining % 60).padStart(2, "0")}`}
          </div>
        ) : (
          <SectionTimer expiresAt={currentSection?.expires_at} onExpire={() => api.post(`/api/study/mocks/attempts/${attemptId}/enter-section`, {})} />
        )}
        {blockNotice ? <div role="status" data-testid="tcs-block-notice">{blockNotice}</div> : null}
        <QuestionPalette items={paletteItems} />
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
          <div data-testid="tcs-question" style={{ flex: 1, minWidth: 0 }}>
            {q ? (
              <>
                <QuestionStimuli stimuli={q.stimuli} />
                <QuestionStem text={q.question_text} images={q.images} afterStimulus={(q.stimuli || []).length > 0} />
              </>
            ) : (
              "No question"
            )}
          </div>
          <AnswerSyncIndicator
            entry={answerSync.syncStates[q?.question_id]}
            onRetry={() => q && answerSync.retryNow(q.question_id)}
          />
        </div>
        <div>
          {(q?.options || []).map((opt, optIdx) => (
            <button
              key={opt.id}
              type="button"
              data-testid={`tcs-option-${optIdx}`}
              data-sync={answerSync.syncStates[q?.question_id]?.state || "none"}
              aria-pressed={resp.selected_option_id === opt.id}
              disabled={qReadOnly}
              onClick={() => selectOption(q.question_id, opt.id)}
            >
              <MathRenderer text={opt.option_text || ""} inline className="qtext-option" />
            </button>
          ))}
        </div>
        {blocksLocked && nextBlock ? (
          <button data-testid="tcs-next-block" disabled={transitioning} onClick={() => setAdvanceOpen(true)}>
            Next {nextBlock.kind === "paper" ? "paper" : "section"}
          </button>
        ) : null}
        {advanceOpen && nextBlock ? (
          <div role="dialog" aria-modal="true" data-testid="tcs-advance-dialog">
            <p>Move to {nextBlock.label}? Unused time is lost.</p>
            <button data-testid="tcs-advance-cancel" onClick={() => setAdvanceOpen(false)}>Stay</button>
            <button data-testid="tcs-advance-confirm" onClick={confirmAdvance}>Move on</button>
          </div>
        ) : null}
        <button data-testid="tcs-submit" onClick={onSubmitClick} disabled={submitDisabled} title={submitTooltip}>
          Submit
        </button>
        {failedModalOpen && (
          <div role="dialog" aria-modal="true" data-testid="tcs-failed-modal">
            <p>
              {failedCount} answer{failedCount === 1 ? "" : "s"} failed to save. Retry or remove before submitting.
            </p>
            <button data-testid="tcs-failed-modal-close" onClick={() => setFailedModalOpen(false)}>Back</button>
            <button data-testid="tcs-failed-modal-retry" onClick={() => answerSync.retryAllFailed()}>Retry all</button>
          </div>
        )}
        <SubmitConfirmDialog
          open={confirmOpen}
          summary={{ total: (attempt.questions || []).length }}
          onCancel={() => setConfirmOpen(false)}
          onConfirm={async () => {
            const { syncStates } = answerSync;
            const answeredCount = Object.entries(syncStates).filter(
              ([qid, e]) => e?.state === "saved" && responses[qid]?.selected_option_id != null
            ).length;
            try {
              await api.post(`/api/study/mocks/attempts/${attemptId}/submit`, {
                claimed_answered_count: answeredCount || null,
              });
              navigate(`/app/study/mocks/attempts/${attemptId}/result`, { replace: true });
            } catch (e) {
              if (e?.status === 409) {
                alert("Some answers didn't save. Refreshing to show current state.");
                window.location.reload();
                return;
              }
              throw e;
            }
          }}
        />
      </SectionLockGuard>
    </AntiCheatProvider>
  );
}
