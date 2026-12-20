import { useCallback, useState } from "react";
import { api } from "../../../lib/api";

// Data-layer mutation for the topic page's "Practice this topic"
// (NOTES-3-FIX, TOPIC-ROUTE-1). The page offers interactive topic practice only:
//   pyq_topic → POST /api/study/mocks/practice/start (PyqExplorerSection's launcher)
// `none` never starts anything. A generated topic mock starts from the Mocks
// page, never from here. Resolves { ok, attemptId } — never navigates.
export const START_PATHS = Object.freeze({
  pyq_topic: "/api/study/mocks/practice/start",
});

export function practiceBody(practice) {
  if (practice?.kind === "pyq_topic") return practice.launch || null;
  return null;
}

export default function useTopicPracticeStart() {
  const [starting, setStarting] = useState(false);

  const start = useCallback(async (practice) => {
    const path = START_PATHS[practice?.kind];
    const body = practiceBody(practice);
    if (!path || !body) return { ok: false };
    setStarting(true);
    try {
      const data = await api.post(path, body);
      return data?.attempt_id ? { ok: true, attemptId: data.attempt_id } : { ok: false };
    } catch {
      return { ok: false };
    } finally {
      setStarting(false);
    }
  }, []);

  return { start, starting };
}
