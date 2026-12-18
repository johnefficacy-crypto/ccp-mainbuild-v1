/**
 * Pure helpers for the English drills: exam scoping of the declared module
 * map, account-sourced module stats, arrangement → option matching, and the
 * device-local resume pointer. No React, no network.
 */
import { MODULES } from "./drillModules";

/**
 * Narrow every module to the topics locked for the learner's current exam.
 *
 * `items` is GET /api/study/topics?subject_id=… — the caller's SCOPED locked
 * coverage, each row with `verified_pyq_count` (verified PYQs tagged to it for
 * this exam), `authored_count` (authored rows the topic launch would serve for
 * this exam and tier, CAT-ENG-3) and `mastery_score` (account-level, written
 * back on submit). A topic is practiceable when the two counts sum above 0.
 */
export function scopeModules(items) {
  const byId = new Map((items || []).map((it) => [String(it.topic_id), it]));
  return MODULES.map((m) => {
    const locked = [];
    const notLocked = [];
    m.topics.forEach((t) => {
      const row = byId.get(t.id);
      if (!row) notLocked.push(t);
      else
        locked.push({
          ...t,
          // CE3-b/c: one number. Practiceable questions are verified PYQs plus
          // the authored rows the topic launch would serve; the learner never
          // sees which is which.
          verified: (Number(row.verified_pyq_count) || 0) + (Number(row.authored_count) || 0),
          mastery: row.mastery_score == null ? null : Number(row.mastery_score),
        });
    });
    const practiceable = locked.filter((t) => t.verified > 0);
    const masteries = locked.map((t) => t.mastery).filter((x) => x != null);
    return {
      module: m,
      locked,
      notLocked,
      practiceable,
      verified: practiceable.reduce((n, t) => n + t.verified, 0),
      mastery: masteries.length ? Math.round(masteries.reduce((a, b) => a + b, 0) / masteries.length) : null,
    };
  });
}

/** Lowest-mastery module that has a mastery reading below 60, or null. */
export function weakestModule(scoped) {
  return (
    scoped
      .filter((s) => s.mastery != null && s.mastery < 60 && s.practiceable.length)
      .sort((a, b) => a.mastery - b.mastery)[0] || null
  );
}

/** Printed segment order — the arrangement a learner starts from. */
export function initialArrangement(sequence) {
  return (sequence?.segments || []).map((s) => s.label);
}

/**
 * EWP-SW-2-FIX1 (SW2F-b, SW2F-e): an arrangement is resolved to an option by
 * the server, never here — a workshop item accepts correct orders that no
 * option names, and those map to the key. The server refuses an arrangement
 * no choice names with 422 `order_not_in_choices`; the note depends on the
 * item's source (`sequence.kind`).
 */
export const REFUSED_ORDER_NOTE = Object.freeze({
  authored: "That arrangement isn’t one of the listed choices. Rearrange and try again.",
  pyq: "That order isn’t one of the answer choices on the paper. Rearrange and try again.",
});

export function isOrderNotInChoices(e) {
  return e?.status === 422 && e?.detail?.code === "order_not_in_choices";
}


// ── device-local resume pointer ────────────────────────────────────────────
// Only the attempt id lives on the device. Answers, grading and mastery are on
// the account (mock_attempt_responses + submit write-back); after a reload or
// on another device the server copy is what renders.
const KEY = (topicId) => `ccp-english-drills:attempt:${topicId}`;

export function loadAttemptPointer(topicId) {
  try {
    return window.localStorage.getItem(KEY(topicId));
  } catch (e) {
    return null;
  }
}

export function saveAttemptPointer(topicId, attemptId) {
  try {
    window.localStorage.setItem(KEY(topicId), attemptId);
  } catch (e) {
    /* storage blocked — resume falls back to starting a new set */
  }
}

export function clearAttemptPointer(topicId) {
  try {
    window.localStorage.removeItem(KEY(topicId));
  } catch (e) {
    /* ignore */
  }
}

// ── device-local presentation mode (IPL-a) ─────────────────────────────────
// Learn | Practise, remembered per device and sent as `presentation_mode` at
// launch. `timed` is not offered here yet: it has no countdown (IPL-1).
export const DRILL_PRESENTATION_MODES = Object.freeze(["learn", "practise"]);
const MODE_KEY = "ccp-english-drills:presentation-mode";

export function loadPresentationMode() {
  try {
    const v = window.localStorage.getItem(MODE_KEY);
    return DRILL_PRESENTATION_MODES.includes(v) ? v : "practise";
  } catch (e) {
    return "practise";
  }
}

export function savePresentationMode(mode) {
  if (!DRILL_PRESENTATION_MODES.includes(mode)) return;
  try {
    window.localStorage.setItem(MODE_KEY, mode);
  } catch (e) {
    /* storage blocked — the choice lasts for this page only */
  }
}
