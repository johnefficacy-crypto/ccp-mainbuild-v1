/**
 * Pure helpers for the shared practice shell (IPL-3). No React, no network.
 *
 *   - set grouping (IPL-c): a set is a run of questions sharing the frozen
 *     `stimulus_set_key`; its stimulus renders once.
 *   - Check availability (IPL-a): only `learn` and `practise` attempts.
 *   - answer lock (IPL-b): a 409 `answer_locked` on a late save is success.
 *   - reorder moves (IPL-h), shared by the reorder primitive and its tenants.
 */

/** Presentation modes whose attempts offer per-question Check (IPL-a). */
export const CHECKABLE_MODES = Object.freeze(["learn", "practise"]);

export function canCheck(presentationMode) {
  return CHECKABLE_MODES.includes(presentationMode);
}

/**
 * Group an attempt's questions into units, in attempt order. A unit is a run
 * of adjacent questions sharing a non-null `stimulus_set_key`, or a single
 * question. The unit's stimuli are its first question's (every member holds
 * the same frozen copy). `start` is the 0-based index of its first question.
 */
export function groupQuestions(questions) {
  const units = [];
  (questions || []).forEach((q, i) => {
    const key = q?.stimulus_set_key || null;
    const last = units[units.length - 1];
    if (key && last && last.key === key) {
      last.questions.push(q);
      return;
    }
    units.push({ key, start: i, questions: [q], stimuli: q?.stimuli || [] });
  });
  return units;
}

/** "Question 3 of 12" or "Questions 3–5 of 12". */
export function unitLabel(unit, total) {
  if (!unit) return "";
  const first = unit.start + 1;
  const n = unit.questions.length;
  return n > 1 ? `Questions ${first}–${first + n - 1} of ${total}` : `Question ${first} of ${total}`;
}

/** The unit holding question index `i` (0-based), or 0. */
export function unitIndexOf(units, i) {
  const k = units.findIndex((u) => i >= u.start && i < u.start + u.questions.length);
  return k === -1 ? 0 : k;
}

/** IPL-b: a save refused because the answer was already checked. */
export function isAnswerLocked(e) {
  return e?.status === 409 && (e?.code === "answer_locked" || e?.detail?.code === "answer_locked");
}

/**
 * Wrap an answer-save function so a 409 `answer_locked` resolves instead of
 * failing. The answer was locked by Check, so the server already holds the
 * answer that was graded; a delayed sync save arriving afterwards is not an
 * error to show the learner.
 */
export function tolerateAnswerLocked(postAnswer) {
  return async (payload) => {
    try {
      return await postAnswer(payload);
    } catch (e) {
      if (isAnswerLocked(e)) return { ok: true, locked: true };
      throw e;
    }
  };
}

export function moveItem(arr, from, to) {
  if (from == null || to == null || from === to) return arr;
  const next = arr.slice();
  const [x] = next.splice(from, 1);
  next.splice(to, 0, x);
  return next;
}

export function swapItems(arr, a, b) {
  const next = arr.slice();
  [next[a], next[b]] = [next[b], next[a]];
  return next;
}
