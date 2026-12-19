import { useCallback, useState } from "react";
import { api } from "../../../lib/api";

// NOTES-3-FIX data-layer mutation for the topic page's "Practice this topic".
// One start per practice kind, each through the endpoint its own launcher
// already uses:
//   topic_mock → POST /api/study/mocks/generated/start (GeneratedMockLauncher)
//   pyq_topic  → POST /api/study/mocks/practice/start  (PyqExplorerSection)
// `none` never starts anything. Resolves { ok, attemptId } — never navigates.
export const START_PATHS = Object.freeze({
  topic_mock: "/api/study/mocks/generated/start",
  pyq_topic: "/api/study/mocks/practice/start",
});

export function practiceBody(practice) {
  if (practice?.kind === "topic_mock") return practice.start || null;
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
