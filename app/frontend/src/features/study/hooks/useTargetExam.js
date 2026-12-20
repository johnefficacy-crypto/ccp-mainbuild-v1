import { useEffect, useState } from "react";
import { api } from "../../../lib/api";

// PYQ-NAV-1: the learner's target exam from GET /api/study/target-exam (the
// source the Study plan, Mocks and Answer writing surfaces already read).
// Resolves { exam, ready }: `exam` is {id, slug, name} only when the exam has
// a slug; no target, or a failed read, is `null`, never an error — callers
// simply leave their target-exam affordance out.
export default function useTargetExam() {
  const [state, setState] = useState({ exam: null, ready: false });

  useEffect(() => {
    let cancelled = false;
    Promise.resolve()
      .then(() => api.get("/api/study/target-exam"))
      .then((d) => {
        const ex = d?.selected_exam;
        const exam = ex && typeof ex.slug === "string" && ex.slug
          ? { id: ex.id || null, slug: ex.slug, name: ex.name || ex.slug }
          : null;
        if (!cancelled) setState({ exam, ready: true });
      })
      .catch(() => {
        if (!cancelled) setState({ exam: null, ready: true });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return state;
}

/** Exam-intelligence page for an exam, optionally deep-linked to a section. */
export function examIntelligenceHref(slug, { section, subjectId } = {}) {
  const base = `/app/exam-intelligence/exams/${encodeURIComponent(slug)}`;
  const query = subjectId ? `?subject=${encodeURIComponent(subjectId)}` : "";
  return `${base}${query}${section ? `#${section}` : ""}`;
}
