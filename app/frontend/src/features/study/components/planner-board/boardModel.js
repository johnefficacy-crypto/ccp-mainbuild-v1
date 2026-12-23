/**
 * Pure board-state helpers for the drag-and-drop planner.
 *
 * Kept free of React so the move arithmetic — the part that has to be exactly
 * right, and the part a failed write has to undo — is testable on its own and
 * cannot drift between the pointer path and the keyboard path. Both call
 * `applyMove`; there is one implementation of "what the board looks like after
 * this move", not two.
 */

/** Deep-enough clone of the board so an optimistic update never mutates state. */
export function cloneBoard(board) {
  if (!board) return board;
  return {
    ...board,
    days: (board.days || []).map((d) => ({ ...d, tasks: [...(d.tasks || [])] })),
  };
}

export function findTask(board, taskId) {
  for (const day of board?.days || []) {
    const index = (day.tasks || []).findIndex((t) => t.id === taskId);
    if (index !== -1) return { day, index, task: day.tasks[index] };
  }
  return null;
}

/**
 * Move one card to `toDate` at `toIndex`, returning a new board.
 *
 * The moved card is marked `placed_by_user` immediately because that is what
 * the server does: arranging a card is the user claiming it from the planner.
 * Showing it any other way would mean the badge flickers from "Planner" to
 * "Yours" a round-trip later, which reads as a bug.
 */
export function applyMove(board, taskId, toDate, toIndex) {
  const next = cloneBoard(board);
  const found = findTask(next, taskId);
  if (!found) return next;

  const target = next.days.find((d) => d.date === toDate);
  if (!target) return next;

  found.day.tasks.splice(found.index, 1);
  const moved = {
    ...found.task,
    scheduled_date: toDate,
    source: "user",
    placed_by_user: true,
  };
  const index = Math.max(0, Math.min(toIndex ?? target.tasks.length, target.tasks.length));
  target.tasks.splice(index, 0, moved);
  return next;
}

/**
 * Does `next` arrange every day exactly as `board` does?
 *
 * Used to drop a move that changes nothing before it becomes a request. A
 * card released on the gap above itself and one released on the gap below
 * itself both land back where they started, so comparing the resulting
 * arrangement is the only check that catches both without special-casing
 * either.
 */
export function sameArrangement(board, next) {
  const left = board?.days || [];
  const right = next?.days || [];
  if (left.length !== right.length) return false;
  return left.every((day, i) => {
    const other = right[i];
    if (!other || day.date !== other.date) return false;
    const a = (day.tasks || []).map((t) => t.id);
    const b = (other.tasks || []).map((t) => t.id);
    return a.length === b.length && a.every((id, j) => id === b[j]);
  });
}

export function removeTask(board, taskId) {
  const next = cloneBoard(board);
  const found = findTask(next, taskId);
  if (found) found.day.tasks.splice(found.index, 1);
  return next;
}

export function insertCard(board, card, toDate, toIndex) {
  const next = cloneBoard(board);
  const target = next.days.find((d) => d.date === toDate);
  if (!target) return next;
  const index = Math.max(0, Math.min(toIndex ?? target.tasks.length, target.tasks.length));
  target.tasks.splice(index, 0, card);
  return next;
}

/**
 * Where a keyboard move lands after one arrow press.
 *
 * Up/Down walk positions inside the day; Left/Right walk days, entering the
 * neighbour at the same position (clamped). Returns null when the key is not a
 * move, so the caller can let the event through.
 */
export function nextKeyboardPlacement(board, { date, index }, key) {
  const days = board?.days || [];
  const dayIndex = days.findIndex((d) => d.date === date);
  if (dayIndex === -1) return null;
  const count = (days[dayIndex].tasks || []).length;

  if (key === "ArrowUp") return { date, index: Math.max(0, index - 1) };
  if (key === "ArrowDown") return { date, index: Math.min(count - 1, index + 1) };
  if (key === "ArrowLeft" || key === "ArrowRight") {
    const step = key === "ArrowLeft" ? -1 : 1;
    const nextDay = days[dayIndex + step];
    if (!nextDay) return null;
    const nextCount = (nextDay.tasks || []).length;
    return { date: nextDay.date, index: Math.min(index, nextCount) };
  }
  return null;
}

/** Plain-language position announcement for the live region. */
export function describePlacement(board, taskId) {
  const found = findTask(board, taskId);
  if (!found) return "";
  const total = found.day.tasks.length;
  return `${found.task.topic || found.task.title}, ${found.day.label}, position ${
    found.index + 1
  } of ${total}.`;
}

/**
 * SYL-1 (L5): the board as shown when Arrange is opened for one topic — every
 * day kept, each day's tasks narrowed to that topic. A view only: writes still
 * address the full board through `viewIndexToBoardIndex`.
 */
export function filterBoardByTopic(board, topicId) {
  if (!board || !topicId) return board;
  return {
    ...board,
    days: (board.days || []).map((d) => ({
      ...d,
      tasks: (d.tasks || []).filter((t) => t.topic_id === topicId),
    })),
  };
}

/** JOURNEY-1: the same narrowing by subject (the "My preparation" link). */
export function filterBoardBySubject(board, subjectId) {
  if (!board || !subjectId) return board;
  return {
    ...board,
    days: (board.days || []).map((d) => ({
      ...d,
      tasks: (d.tasks || []).filter((t) => t.subject_id === subjectId),
    })),
  };
}

/**
 * Translate a gap index in a filtered day into the same gap in the full day.
 *
 * The gap before the k-th visible card is the gap before that same card in the
 * full list; the gap after the last visible card is just after it (or the end
 * of the day when nothing is visible).
 */
export function viewIndexToBoardIndex(board, view, date, viewIndex) {
  const full = (board?.days || []).find((d) => d.date === date)?.tasks || [];
  const shown = (view?.days || []).find((d) => d.date === date)?.tasks || [];
  if (viewIndex == null) return viewIndex;
  if (viewIndex < shown.length) {
    const at = full.findIndex((t) => t.id === shown[viewIndex].id);
    return at === -1 ? full.length : at;
  }
  if (shown.length === 0) return full.length;
  const last = full.findIndex((t) => t.id === shown[shown.length - 1].id);
  return last === -1 ? full.length : last + 1;
}
