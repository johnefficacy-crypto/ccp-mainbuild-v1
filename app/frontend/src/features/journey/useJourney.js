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
