import { useCallback } from "react";
import { api } from "../../../lib/api";
import useApiCollection from "../../../lib/hooks/useApiCollection";
import useApiAction from "../../../lib/hooks/useApiAction";

// CORR-1: the open correction drafts a platform attempt created or added
// evidence to, plus the two existing mutations ("Add to plan" → apply,
// "Dismiss" → dismiss). Components never call api.post directly.
export default function useAttemptCorrections(attemptId) {
  const { items, status, setItems } = useApiCollection(
    `/api/study/mocks/attempts/${attemptId}/correction-tasks`,
  );
  const { run, busy } = useApiAction();

  const apply = useCallback(
    (id) => {
      const previous = items;
      return run({
        action: () => api.post(`/api/study/mocks/correction-tasks/${id}/apply`),
        optimistic: () =>
          setItems((cur) => cur.map((c) => (c.id === id ? { ...c, state: "applied" } : c))),
        rollback: () => setItems(previous),
        errorMessage: "Could not add this correction to your plan.",
      });
    },
    [items, run, setItems],
  );

  const dismiss = useCallback(
    (id) => {
      const previous = items;
      return run({
        action: () => api.post(`/api/study/mocks/correction-tasks/${id}/dismiss`),
        optimistic: () => setItems((cur) => cur.filter((c) => c.id !== id)),
        rollback: () => setItems(previous),
        errorMessage: "Could not dismiss this correction.",
      });
    },
    [items, run, setItems],
  );

  return { items, status, busy, apply, dismiss };
}

const CATEGORY_REASON = {
  concept_gap: "concept gap",
  memory_gap: "memory gap",
  careless: "careless slips",
  speed_issue: "ran out of time",
  option_trap: "option traps",
};

// "3 wrong in Percentages: concept gap" / "4 unanswered in Percentages: ran out of time".
export function correctionWhy({ category, topic_name: topic, question_count: count }) {
  const reason = CATEGORY_REASON[category] || "needs correction";
  const where = topic ? ` in ${topic}` : "";
  if (!count) return `Recurring ${reason}${where}`;
  const noun = category === "speed_issue" ? "unanswered" : "wrong";
  return `${count} ${noun}${where}: ${reason}`;
}
