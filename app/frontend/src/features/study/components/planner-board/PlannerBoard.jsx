import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import PropTypes from "prop-types";
import { api } from "../../../../lib/api";
import useApiAction from "../../../../lib/hooks/useApiAction";
import DayColumn from "./DayColumn";
import TopicPicker from "./TopicPicker";
import TopicCardSheet from "./TopicCardSheet";
import { withLabels } from "./pickerModel";
import RegeneratePreview from "./RegeneratePreview";
import {
  applyMove,
  describePlacement,
  filterBoardBySubject,
  filterBoardByTopic,
  findTask,
  insertCard,
  nextKeyboardPlacement,
  removeTask,
  sameArrangement,
  viewIndexToBoardIndex,
} from "./boardModel";

/**
 * The drag-and-drop planner: seven day columns, a topic picker to add to
 * them, and a sheet that opens a placed topic's notes and practice.
 *
 * Every action writes immediately — there is no save button. Each write is
 * optimistic with an explicit rollback, so a failed request puts the card back
 * where it was AND says so; the board never drifts from the server while
 * looking like it succeeded.
 *
 * Keyboard parity is not an afterthought. Native HTML5 drag-and-drop is
 * pointer-only, so every move is also reachable as a command: focus a card's
 * move handle, press Enter or Space to pick it up, arrow keys to choose a day
 * and a position, Enter to drop, Escape to cancel. The pointer path and the
 * keyboard path both end in the same `commitMove`.
 *
 * SYL-1 (L5): `topicId` narrows the visible task list to one topic (opened
 * from the roadmap's Schedule link). Indices shown are in that filtered view;
 * every write translates them back to the full board first.
 *
 * PLAN-GUARD-1: with no active plan every board write answers 409
 * `no_active_plan`. `noPlanMessage` (from the Plan page's `plan_state`) — or a
 * board that came back with no plan of its own — switches every way to add a
 * topic and every drop target off and says why in words, so the board never
 * offers a drag it cannot accept.
 *
 * PLAN-PICK-1: the palette is now a picker (`TopicPicker`) opened from a day,
 * and a placed card opens `TopicCardSheet`. Both are overlays on this board —
 * neither is a route, so the week is never lost. The picker inherits the guard
 * above by construction: its only openers are the buttons the guard disables,
 * and `commitAdd` is still the single path to POST /plan/board/tasks.
 */
export const NO_PLAN_FALLBACK_MESSAGE = "No active plan yet.";

export default function PlannerBoard({ topicId = null, subjectId = null, onClearTopic, noPlanMessage = "" }) {
  const [board, setBoard] = useState(null);
  const [candidates, setCandidates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [paletteError, setPaletteError] = useState("");
  const [announcement, setAnnouncement] = useState("");
  // The roadmap payload the picker's labels are copied from (PLAN-PICK-1).
  const [roadmap, setRoadmap] = useState(null);
  const roadmapExamRef = useRef(null);
  const [pickerDay, setPickerDay] = useState(null); // a date while the picker is open
  const [sheetTaskId, setSheetTaskId] = useState(null);

  // Keyboard grab state: which card is picked up, and where it currently sits.
  const [grabbedId, setGrabbedId] = useState(null);
  const [grabbedPlacement, setGrabbedPlacement] = useState(null);
  const grabOriginRef = useRef(null);

  const [draft, setDraft] = useState(null);
  const [draftLoading, setDraftLoading] = useState(false);
  const [draftError, setDraftError] = useState("");
  const [applying, setApplying] = useState(false);

  const { run, busy } = useApiAction();

  // `plan_id: null` is the board's own "no active plan" answer; `undefined`
  // (an older payload) is not treated as one.
  const noPlan = Boolean(noPlanMessage) || board?.plan_id === null;
  const noPlanText = noPlanMessage || NO_PLAN_FALLBACK_MESSAGE;

  const filtered = !!(topicId || subjectId);
  const view = useMemo(
    () => filterBoardBySubject(filterBoardByTopic(board, topicId), subjectId),
    [board, topicId, subjectId],
  );
  const toBoardIndex = useCallback(
    (date, index) => (filtered ? viewIndexToBoardIndex(board, view, date, index) : index),
    [board, view, filtered],
  );

  const loadBoard = useCallback(async () => {
    const data = await api.get("/api/study/plan/board");
    setBoard(data);
    return data;
  }, []);

  const loadCandidates = useCallback(async () => {
    try {
      const data = await api.get("/api/study/plan/candidates");
      setCandidates(Array.isArray(data?.items) ? data.items : []);
      setPaletteError("");
      // State chips and Weak / Revise come from the syllabus roadmap's own
      // read — the same payload the Progress tab renders — so the two cannot
      // disagree. Read once per exam, not on every candidates refresh: moving
      // a card does not change what has been studied. Non-blocking: without
      // it the picker still lists and places topics, just without chips.
      const examId = data?.exam_id;
      if (examId && roadmapExamRef.current !== examId) {
        roadmapExamRef.current = examId;
        api
          .get(`/api/study/progress/roadmap?exam_id=${encodeURIComponent(examId)}`)
          .then((payload) => setRoadmap(payload || null))
          .catch(() => {
            roadmapExamRef.current = null;
            setRoadmap(null);
          });
      }
    } catch {
      setCandidates([]);
      setPaletteError("Topics are unavailable right now. Your board still works.");
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    loadBoard()
      .then(() => {
        if (!cancelled) setError("");
      })
      .catch(() => {
        if (!cancelled) setError("Your board is unavailable right now. Try again shortly.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    loadCandidates();
    return () => {
      cancelled = true;
    };
  }, [loadBoard, loadCandidates]);

  /** One move, whatever started it. Optimistic, with a real rollback. */
  const commitMove = useCallback(
    async (taskId, toDate, toIndex) => {
      const previous = board;
      const optimistic = applyMove(board, taskId, toDate, toIndex);
      // A card released where it already sits is not a move. Writing it would
      // also claim it from the planner — "Planner · may change" would silently
      // become "Yours · stays put" for a drag the user abandoned.
      if (sameArrangement(board, optimistic)) return { ok: true, unchanged: true };
      const result = await run({
        optimistic: () => setBoard(optimistic),
        action: () =>
          api.patch(`/api/study/plan/board/tasks/${taskId}/placement`, {
            scheduled_date: toDate,
            position: toIndex,
          }),
        rollback: () => setBoard(previous),
        errorMessage: "Couldn't move that block — it's back where it was.",
      });
      if (result.ok) {
        setAnnouncement(describePlacement(optimistic, taskId));
        loadCandidates();
      } else {
        setAnnouncement("Move failed. The block is back where it was.");
      }
      return result;
    },
    [board, run, loadCandidates],
  );

  const commitRemove = useCallback(
    async (task) => {
      const previous = board;
      const result = await run({
        optimistic: () => setBoard(removeTask(board, task.id)),
        action: () => api.del(`/api/study/plan/board/tasks/${task.id}`),
        rollback: () => setBoard(previous),
        successMessage: "Block removed.",
        errorMessage: "Couldn't remove that block — it's still there.",
      });
      if (result.ok) loadCandidates();
      return result;
    },
    [board, run, loadCandidates],
  );

  const commitAdd = useCallback(
    async (item, toDate, toIndex) => {
      // Belt and braces: the controls are disabled, and this is the only path
      // to POST /plan/board/tasks.
      if (noPlan) return { ok: false, blocked: true };
      const previous = board;
      const placeholder = {
        id: `pending-${item.topic_id}`,
        title: item.topic,
        topic: item.topic,
        topic_id: item.topic_id,
        subject: item.subject,
        task_type: "concept",
        status: "planned",
        scheduled_date: toDate,
        priority_score: item.exam_priority_score,
        source: "user",
        placed_by_user: true,
      };
      const result = await run({
        optimistic: () => setBoard(insertCard(board, placeholder, toDate, toIndex)),
        action: () =>
          api.post("/api/study/plan/board/tasks", {
            topic_id: item.topic_id,
            scheduled_date: toDate,
            position: toIndex,
          }),
        rollback: () => setBoard(previous),
        successMessage: "Added to your plan.",
        errorMessage: "Couldn't add that topic — nothing was changed.",
      });
      if (result.ok) {
        await loadBoard().catch(() => {});
        loadCandidates();
        setAnnouncement(`${item.topic} added.`);
      }
      return result;
    },
    [board, run, loadBoard, loadCandidates, noPlan],
  );

  /** Pointer drop of a board card, by id. */
  const handleDropAt = useCallback(
    (payload, toDate, toIndex) => {
      if (noPlan) return;
      commitMove(payload, toDate, toBoardIndex(toDate, toIndex));
    },
    [commitMove, toBoardIndex, noPlan],
  );

  const pickerItems = useMemo(() => withLabels(candidates, roadmap), [candidates, roadmap]);
  const sheetTask = useMemo(
    () => (sheetTaskId ? (findTask(board, sheetTaskId) || {}).task || null : null),
    [board, sheetTaskId],
  );

  const toggleGrab = useCallback(
    (task) => {
      if (grabbedId === task.id) {
        const placement = grabbedPlacement;
        setGrabbedId(null);
        setGrabbedPlacement(null);
        const origin = grabOriginRef.current;
        if (
          placement &&
          origin &&
          (placement.date !== origin.date || placement.index !== origin.index)
        ) {
          commitMove(task.id, placement.date, toBoardIndex(placement.date, placement.index));
        } else {
          setAnnouncement("Move cancelled.");
        }
        return;
      }
      const found = findTask(view, task.id);
      if (!found) return;
      const placement = { date: found.day.date, index: found.index };
      grabOriginRef.current = placement;
      setGrabbedId(task.id);
      setGrabbedPlacement(placement);
      setAnnouncement(
        `${task.topic || task.title} picked up. Arrow keys to move, Enter to drop, Escape to cancel.`,
      );
    },
    [view, grabbedId, grabbedPlacement, commitMove, toBoardIndex],
  );

  const handleCardKeyDown = useCallback(
    (event) => {
      if (!grabbedId) return;
      if (event.key === "Escape") {
        event.preventDefault();
        setGrabbedId(null);
        setGrabbedPlacement(null);
        setAnnouncement("Move cancelled.");
        return;
      }
      const next = nextKeyboardPlacement(view, grabbedPlacement, event.key);
      if (!next) return;
      event.preventDefault();
      setGrabbedPlacement(next);
      const day = (view?.days || []).find((d) => d.date === next.date);
      setAnnouncement(`${day ? day.label : next.date}, position ${next.index + 1}.`);
    },
    [view, grabbedId, grabbedPlacement],
  );

  async function previewRegeneration() {
    setDraftLoading(true);
    setDraftError("");
    try {
      const data = await api.get("/api/study/plan/draft");
      setDraft(data);
      if (data?.generated === false) {
        setDraftError("A new plan can't be built right now.");
      }
    } catch {
      setDraftError("Couldn't check what would change. Try again shortly.");
    } finally {
      setDraftLoading(false);
    }
  }

  async function applyRegeneration() {
    setApplying(true);
    const result = await run({
      action: () => api.post("/api/study/plan/apply", {}),
      successMessage: "Today rebuilt.",
      errorMessage: "Couldn't rebuild today — nothing was changed.",
    });
    setApplying(false);
    if (result.ok) {
      setDraft(null);
      await loadBoard().catch(() => {});
      loadCandidates();
    }
  }

  if (loading) {
    return (
      <p role="status" className="py-8 text-sm text-clay-700">
        Loading your board…
      </p>
    );
  }

  if (error) {
    return (
      <div className="py-8">
        <p role="status" className="text-sm text-rose-700">
          {error}
        </p>
      </div>
    );
  }

  const days = view?.days || [];
  const today = board?.today;
  const todayColumn = (board?.days || []).find((d) => d.date === today);
  const protectedCount = (todayColumn?.tasks || []).filter((t) => t.placed_by_user)
    .length;

  return (
    <div className="mt-6 flex flex-col gap-6">
      <p aria-live="polite" className="sr-only">
        {announcement}
      </p>

      {filtered && (
        <div
          className="flex flex-wrap items-center gap-3 rounded-xl border border-sky-200 bg-sky-50 px-4 py-2"
          data-testid="board-topic-filter"
        >
          <p className="text-[12.5px] text-[#2E2218]">
            {topicId ? "Showing blocks for one topic." : "Showing blocks for one subject."}
          </p>
          {onClearTopic && (
            <button
              type="button"
              className="text-[12.5px] font-medium text-sky-800 underline-offset-2 hover:underline"
              onClick={onClearTopic}
            >
              Show all blocks
            </button>
          )}
        </div>
      )}

      {noPlan && (
        <p
          role="status"
          data-testid="board-no-plan"
          className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-[13px] font-medium text-amber-900"
        >
          {noPlanText} Generate a plan to arrange topics here.
        </p>
      )}

      <div className="rounded-xl border border-[#E7DECB] bg-[#FBF6EF] px-4 py-3">
        <p className="text-[12.5px] leading-relaxed text-[#2E2218]">
          Blocks marked <strong>Yours · stays put</strong> are ones you arranged.
          The planner leaves them alone. Blocks marked{" "}
          <strong>Planner · may change</strong> can be replaced when today is
          rebuilt. Moving a block makes it yours.
        </p>
        <p className="mt-1.5 text-[11.5px] text-clay-700">
          To move a block without a mouse: focus its move handle, press Enter to
          pick it up, arrow keys to choose a day and position, Enter to drop,
          Escape to cancel.
        </p>
      </div>

      <RegeneratePreview
        draft={draft}
        protectedCount={protectedCount}
        loading={draftLoading}
        error={draftError}
        onPreview={previewRegeneration}
        onApply={applyRegeneration}
        applying={applying}
      />

      {/* `minmax(0,1fr)`, not `1fr`: a bare fr track has `min-width: auto`, so it
          refuses to shrink below its content's intrinsic width. The scroller
          below holds seven `min-w-[210px]` columns (~1500px), so the track grew
          to fit them, `overflow-x-auto` never engaged, and the page scrolled
          sideways instead of the week. `min-w-0` on the child is the same rule
          one level down, for the flex item. (PLAN-PICK-1 removed the palette
          column; the picker is an overlay, so the week has the full width.) */}
      <div className="grid gap-6 grid-cols-[minmax(0,1fr)]">
        <div className="flex min-w-0 gap-3 overflow-x-auto pb-2">
          {days.map((day) => (
            <DayColumn
              key={day.date}
              day={day}
              isToday={day.date === today}
              grabbedId={grabbedId}
              grabbedPlacement={grabbedPlacement}
              onGrabToggle={toggleGrab}
              onCardKeyDown={handleCardKeyDown}
              onRemove={commitRemove}
              onOpen={(task) => setSheetTaskId(task.id)}
              onAddTopic={(d) => {
                if (!noPlan) setPickerDay(d.date);
              }}
              canAdd={!noPlan}
              onDropAt={noPlan ? undefined : handleDropAt}
              busy={busy || noPlan}
              // A filtered day shows a subset, so its count is not the day's load.
              maxTasks={filtered ? undefined : board?.max_tasks_per_day ?? undefined}
            />
          ))}
        </div>
      </div>

      {pickerDay && !noPlan && (
        <TopicPicker
          items={pickerItems}
          days={days}
          initialDay={pickerDay}
          thresholds={roadmap?.thresholds}
          error={paletteError}
          busy={busy}
          onPlace={(item, date) => {
            setPickerDay(null);
            commitAdd(item, date, undefined);
          }}
          onClose={() => setPickerDay(null)}
        />
      )}

      {sheetTask && sheetTask.topic_id && (
        <TopicCardSheet
          key={sheetTask.id}
          task={sheetTask}
          days={board?.days || []}
          busy={busy}
          onMove={(task, date) => {
            setSheetTaskId(null);
            commitMove(task.id, date, undefined);
          }}
          onRemove={(task) => {
            setSheetTaskId(null);
            commitRemove(task);
          }}
          onClose={() => setSheetTaskId(null)}
        />
      )}
    </div>
  );
}

PlannerBoard.propTypes = {
  topicId: PropTypes.string,
  subjectId: PropTypes.string,
  onClearTopic: PropTypes.func,
  /** Non-empty when the user has no active plan; disables every board write. */
  noPlanMessage: PropTypes.string,
};
