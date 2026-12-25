import { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api";

// JOURNEY-1: GET /api/study/journey[?exam=<slug>] — the one read behind
// "My preparation". Read-only; every number is computed server-side.
export function journeyPath(slug) {
  return slug ? `/api/study/journey?exam=${encodeURIComponent(slug)}` : "/api/study/journey";
}

export default function useJourney(slug) {
  const [state, setState] = useState({ status: "loading", data: null });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let live = true;
    // Keep the page on screen while another exam loads.
    setState((s) => ({ status: s.data ? "refreshing" : "loading", data: s.data }));
    api
      .get(journeyPath(slug))
      .then((data) => live && setState({ status: data && data.exams ? "data" : "error", data: data || null }))
      .catch(() => live && setState({ status: "error", data: null }));
    return () => {
      live = false;
    };
  }, [slug, attempt]);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...state, retry };
}

// JOURNEY-2: the learner's own target date for one exam. ``onSaved`` re-reads
// the page, so the server decides which date it then uses.
export function useTargetDate(examId, onSaved) {
  const [state, setState] = useState({ busy: false, error: null });
  const run = useCallback(
    async (call) => {
      setState({ busy: true, error: null });
      try {
        await call(`/api/study/journey/${encodeURIComponent(examId)}/target-date`);
        setState({ busy: false, error: null });
        onSaved();
        return true;
      } catch (e) {
        setState({ busy: false, error: e?.detail?.message || "That didn't save. Try again." });
        return false;
      }
    },
    [examId, onSaved],
  );
  const save = useCallback((day) => run((url) => api.put(url, { target_date: day })), [run]);
  const clear = useCallback(() => run((url) => api.delete(url)), [run]);
  return { ...state, save, clear };
}
