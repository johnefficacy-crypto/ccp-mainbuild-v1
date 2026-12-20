import { useEffect, useState } from "react";
import { api } from "../../../lib/api";

// GATE-1 data-layer read: what a learner can use today for one exam.
//   GET /api/study/exams/{slug}/availability
//     → { exam, planner_ready, has_pyqs, has_mocks, related_ready }
// With no slug it resolves the learner's primary exam first (the same
// /api/study/target-exam source the Plan page and roadmap hydrate from).
//
// status: "idle" (disabled) | "loading" | "ready" | "no_exam"
// A failed availability read is NOT an error state: the screen this feeds must
// never dead-end, so it resolves "ready" with nothing claimed
// (planner_ready: null = unknown).
export const EMPTY_AVAILABILITY = Object.freeze({
  planner_ready: null,
  has_pyqs: false,
  has_mocks: false,
  related_ready: [],
});

export function availabilityPath(slug) {
  return `/api/study/exams/${encodeURIComponent(slug)}/availability`;
}

function normalise(body) {
  return {
    planner_ready: typeof body?.planner_ready === "boolean" ? body.planner_ready : null,
    has_pyqs: body?.has_pyqs === true,
    has_mocks: body?.has_mocks === true,
    related_ready: (Array.isArray(body?.related_ready) ? body.related_ready : []).filter(
      (e) => e && e.id && e.name,
    ),
  };
}

export default function useExamAvailability(examSlug, { enabled = true, examName = "" } = {}) {
  const [state, setState] = useState({
    status: enabled ? "loading" : "idle",
    exam: null,
    availability: EMPTY_AVAILABILITY,
  });

  useEffect(() => {
    if (!enabled) {
      setState({ status: "idle", exam: null, availability: EMPTY_AVAILABILITY });
      return undefined;
    }
    let cancelled = false;
    setState({ status: "loading", exam: null, availability: EMPTY_AVAILABILITY });
    (async () => {
      let exam = examSlug ? { slug: examSlug, name: examName || "" } : null;
      if (!exam) {
        try {
          const target = await api.get("/api/study/target-exam");
          const selected = target?.selected_exam;
          if (selected?.slug) exam = { id: selected.id, slug: selected.slug, name: selected.name || "" };
        } catch {
          exam = null;
        }
      }
      if (cancelled) return;
      if (!exam) {
        setState({ status: "no_exam", exam: null, availability: EMPTY_AVAILABILITY });
        return;
      }
      try {
        const body = await api.get(availabilityPath(exam.slug));
        if (cancelled) return;
        setState({
          status: "ready",
          exam: { ...exam, ...(body?.exam || {}), name: body?.exam?.name || exam.name },
          availability: normalise(body),
        });
      } catch {
        if (!cancelled) setState({ status: "ready", exam, availability: EMPTY_AVAILABILITY });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [examSlug, examName, enabled]);

  return state;
}
