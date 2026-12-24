/**
 * PRACTICE-1 data layer for the Practice page (/app/study/practice).
 *
 *   tabs      GET  /api/study/subjects                      (useApiCollection, in the page)
 *   tree      GET  /api/study/subjects/:id/topics           topic → microtopic structure
 *   ready     GET  /api/study/subjects/:id/practice/topics  practicable + bands + mastery,
 *                                                           up to 3 suggested (no counts)
 *   start     POST /api/study/subjects/:id/practice/start   interactive_practice with
 *                                                           presentation_mode, question_count,
 *                                                           band, scope (topic | subject |
 *                                                           topics + topic_ids | daily_mix)
 *   tools     the same POST for the subject's other server-launch modes
 *             (Sentence practice, Calculation Gym, weekly current affairs)
 *
 * Components never call `api` for these; they use the hooks below.
 */
import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "../../../lib/api";
import useApiAction from "../../../lib/hooks/useApiAction";

export const MODES = Object.freeze([
  { value: "learn", label: "Learn" },
  { value: "practise", label: "Practise" },
  { value: "timed", label: "Timed" },
]);
export const COUNTS = Object.freeze([10, 20, 40]);
export const BANDS = Object.freeze([
  { value: "foundation", label: "Foundation" },
  { value: "officer", label: "Officer" },
  { value: "stretch", label: "Stretch" },
]);
export const MIXED = "mixed";
export const DEFAULTS = Object.freeze({ mode: "practise", count: 20, band: MIXED });
export const SECTION_DEFAULTS = Object.freeze({ ...DEFAULTS, mode: "timed" });

export const NO_SET_COPY = "No questions are ready for this choice yet. Try another difficulty or size.";

// Launch modes the setup sheet owns; the tools row never shows them.
const SHEET_MODES = new Set(["interactive_practice", "topic_pyq", "timed_practice"]);
// Removed surfaces that must never render even if an older server sends them.
const RETIRED_MODES = new Set(["mock_section"]);

const startUrl = (subjectId) => `/api/study/subjects/${encodeURIComponent(subjectId)}/practice/start`;

/** One tab per subject, in server order; a subject listed under two papers shows once. */
export function subjectTabs(items) {
  const seen = new Set();
  const tabs = [];
  for (const item of items || []) {
    const id = item.subject_id;
    if (!id || seen.has(id)) continue;
    seen.add(id);
    tabs.push(item);
  }
  return tabs;
}

/** The subject's modes that belong in the tools row (not the sheet's, not retired). */
export function toolModes(subject) {
  const practice = subject?.practice || {};
  const modes = practice.available && Array.isArray(practice.modes) ? practice.modes : [];
  return modes.filter((m) => !SHEET_MODES.has(m.type) && !RETIRED_MODES.has(m.type));
}

/**
 * The POST body for a sheet start. Mixed sends no band; whole-section sends no
 * topic; a multi-topic set (ENG-HUB-1: an English group or alias row) sends
 * its topic ids instead of one topic.
 */
export function startBody({ topicId, topicIds, scope, mode, count, band }) {
  const body = {
    mode: "interactive_practice",
    topic_id: scope === "topic" ? topicId : null,
    scope,
    presentation_mode: mode,
    question_count: count,
    band: band === MIXED ? null : band,
  };
  if (scope === "topics") body.topic_ids = [...(topicIds || [])];
  return body;
}

/** ENG-HUB-1 (E4): the English Daily mix. The server owns size, recipe and mode. */
export const DAILY_MIX_BODY = Object.freeze({ mode: "interactive_practice", scope: "daily_mix" });

/**
 * Tree + readiness for one subject tab. Both reads run together and are
 * re-read only when the subject changes. `status`: loading | ready | error.
 */
export function usePracticeTopics(subjectId) {
  const [state, setState] = useState({ status: "loading", tree: [], ready: null });
  const reqRef = useRef(0);

  const load = useCallback(async () => {
    if (!subjectId) return;
    const req = ++reqRef.current;
    setState({ status: "loading", tree: [], ready: null });
    const id = encodeURIComponent(subjectId);
    try {
      const [tree, ready] = await Promise.all([
        api.get(`/api/study/subjects/${id}/topics`),
        api.get(`/api/study/subjects/${id}/practice/topics`),
      ]);
      if (req !== reqRef.current) return;
      setState({
        status: "ready",
        tree: Array.isArray(tree?.topics) ? tree.topics : [],
        ready: ready || null,
      });
    } catch {
      if (req === reqRef.current) setState({ status: "error", tree: [], ready: null });
    }
  }, [subjectId]);

  useEffect(() => {
    load();
  }, [load]);

  return { ...state, refresh: load };
}

/**
 * Start a practice set or a tool through useApiAction. An expected empty-pool
 * 409 resolves `{ noSet: true }` (a calm note, not a toast); anything else
 * toasts. Resolves the server response otherwise.
 */
export function usePracticeStart(subjectId) {
  const { run, busy } = useApiAction();

  const post = useCallback(
    async (body) => {
      const out = await run({
        action: async () => {
          try {
            return await api.post(startUrl(subjectId), body);
          } catch (e) {
            if (e?.status === 409 && e?.code !== "ca_integrity_conflict") return { noSet: true };
            throw e;
          }
        },
        errorMessage: "Couldn't start practice. Please try again.",
      });
      return out.ok ? out.data || {} : { failed: true };
    },
    [run, subjectId],
  );

  return { post, busy };
}
