/**
 * useActiveQuestionTime — TIME-1 active seconds as a hook (IPL-9).
 *
 * Wraps `createActiveTimeTracker` with the two effects the mock shell used to
 * own inline, so the mock shell and the practice shell measure the same way:
 *
 * 1. Point the clock at `questionId` (the previous question stops accruing) and
 *    run it only while `active` and the tab is visible; otherwise pause.
 * 2. Tab hidden → pause; visible again → resume on the same question when
 *    `resumeOnVisible()` allows it.
 *
 * Semantics are the tracker's: cumulative whole seconds per question, paused on
 * question switch, tab hidden and whenever `active` is false; there is no idle
 * timer. The caller seeds resumed seconds (`tracker.seed`) and reads
 * `tracker.seconds(qid)` when it saves.
 *
 * Options:
 * - `tracker`: an existing tracker to drive (the mock shell keeps its own ref,
 *   seeded on load). Omitted, the hook creates one for the component's life.
 * - `syncDeps`: extra values whose change re-applies rule 1, so a caller can keep
 *   the exact re-run points it had before the extraction.
 * - `resumeOnVisible`: predicate read when the tab becomes visible. Default:
 *   the latest `active`.
 */
import { useEffect, useRef } from "react";

import { createActiveTimeTracker } from "./activeTimeTracker";

export default function useActiveQuestionTime({
  questionId = null,
  active = false,
  tracker: external = null,
  syncDeps = [],
  resumeOnVisible = null,
} = {}) {
  const ownRef = useRef(null);
  if (!external && !ownRef.current) ownRef.current = createActiveTimeTracker();
  const tracker = external || ownRef.current;

  const trackerRef = useRef(tracker);
  trackerRef.current = tracker;
  const activeRef = useRef(active);
  activeRef.current = active;
  const resumeRef = useRef(resumeOnVisible);
  resumeRef.current = resumeOnVisible;

  useEffect(() => {
    const t = trackerRef.current;
    const qid = questionId || null;
    t.focus(qid);
    const visible = typeof document === "undefined" || document.visibilityState !== "hidden";
    if (qid && visible && active) t.resume();
    else t.pause();
    // syncDeps are spread on purpose: callers keep their own re-run points.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [questionId, active, ...syncDeps]);

  useEffect(() => {
    if (typeof document === "undefined") return undefined;
    const onVisibility = () => {
      const t = trackerRef.current;
      if (document.visibilityState === "hidden") t.pause();
      else if (resumeRef.current ? resumeRef.current() : activeRef.current) t.resume();
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => document.removeEventListener("visibilitychange", onVisibility);
  }, []);

  return tracker;
}
