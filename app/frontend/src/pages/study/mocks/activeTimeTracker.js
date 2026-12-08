/**
 * TIME-1 — per-question active time.
 *
 * Active seconds on a question = the sum of the intervals during which that
 * question was the current one AND the clock was running. The clock pauses on
 * question switch (the old question stops accruing), when the tab is hidden,
 * and on submit; it accumulates across revisits. Milliseconds are summed and
 * only converted to whole seconds when read, so short intervals are not each
 * rounded away. Reads are capped at the attempt's time limit (0 = no cap).
 *
 * Pure and clock-injectable so it can be unit-tested without React.
 */
export function createActiveTimeTracker({ now = () => Date.now(), capSec = 0 } = {}) {
  const ms = {}; // questionId -> accumulated active ms
  let current = null; // question currently on screen
  let startedAt = null; // start of the running interval, null while paused
  let cap = Number(capSec) > 0 ? Number(capSec) : 0;

  function commit() {
    if (current != null && startedAt != null) {
      const t = now();
      ms[current] = (ms[current] || 0) + Math.max(0, t - startedAt);
      startedAt = t;
    }
  }

  return {
    /** Seed a question's already-recorded seconds (e.g. restored on resume). */
    seed(qid, sec) {
      if (!qid) return;
      const v = Math.max(0, Number(sec) || 0) * 1000;
      if (v > (ms[qid] || 0)) ms[qid] = v;
    },
    setCap(sec) {
      cap = Number(sec) > 0 ? Number(sec) : 0;
    },
    /** Make `qid` the current question; the previous one stops accruing. */
    focus(qid) {
      if (qid === current) return;
      const running = startedAt != null;
      commit();
      current = qid || null;
      startedAt = running && current != null ? now() : null;
    },
    /** Start/continue the clock for the current question. */
    resume() {
      if (startedAt == null && current != null) startedAt = now();
    },
    /** Stop the clock (tab hidden, submit). Accrued time is kept. */
    pause() {
      commit();
      startedAt = null;
    },
    isRunning() {
      return startedAt != null;
    },
    /** Cumulative active whole seconds on `qid`, including the running interval. */
    seconds(qid) {
      if (!qid) return 0;
      let total = ms[qid] || 0;
      if (qid === current && startedAt != null) total += Math.max(0, now() - startedAt);
      const sec = Math.floor(total / 1000);
      return cap > 0 ? Math.min(sec, cap) : sec;
    },
  };
}

export default createActiveTimeTracker;
