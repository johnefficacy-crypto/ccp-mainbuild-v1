import { useEffect, useState } from "react";
import { api } from "../../lib/api";

// GATE-1: the one label every exam picker puts on an exam whose syllabus is
// not planner-ready yet. Such exams stay in the list.
export const SYLLABUS_SOON_LABEL = "Syllabus coming soon";

export function examOptionLabel(name, plannerReady) {
  return plannerReady === false ? `${name} · ${SYLLABUS_SOON_LABEL}` : name;
}

/**
 * Returns active exam options for use in a <select>.
 * Each item: { value: slug, label, name, plannerReady }
 * `label` carries "· Syllabus coming soon" for an exam known to be not
 * planner-ready (GET /api/study/exams). Readiness is a best-effort overlay:
 * when it cannot be read — or the coverage read behind it failed — no exam is
 * labelled, rather than labelling every exam not ready.
 * Falls back to [] on error so the field still renders (just empty).
 */
export default function useExamOptions() {
  const [items, setItems] = useState([]);
  const [readiness, setReadiness] = useState(null); // slug → planner_ready
  useEffect(() => {
    let cancelled = false;
    api.get("/api/exams?limit=100").then((res) => {
      if (!cancelled) setItems(res?.items || []);
    }).catch(() => {});
    api.get("/api/study/exams").then((res) => {
      if (cancelled || res?.coverage_read_failed) return;
      const map = {};
      (Array.isArray(res?.items) ? res.items : []).forEach((e) => {
        if (e?.slug && typeof e.planner_ready === "boolean") map[e.slug] = e.planner_ready;
      });
      setReadiness(map);
    }).catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);
  return items.map((e) => {
    const plannerReady = readiness && e.slug in readiness ? readiness[e.slug] : null;
    return {
      value: e.slug,
      label: examOptionLabel(e.name, plannerReady),
      name: e.name,
      plannerReady,
    };
  });
}
