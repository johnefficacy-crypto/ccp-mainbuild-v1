import { useCallback, useEffect, useState } from "react";
import { api } from "../../../lib/api";
import { topicNoteApiPath } from "./paths";

// NOTES-3 data-layer read: GET /api/study/topics/{id}/note (Learn view only).
// status: "loading" | "ready" | "not_found" (404: not on the user's plan)
// | "not_ready" (409: the exam's syllabus is not planner-ready, GATE-1) | "error".
export default function useTopicNote(topicId) {
  const [state, setState] = useState({ status: "loading", data: null });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    if (!topicId) return undefined;
    let cancelled = false;
    setState({ status: "loading", data: null });
    api
      .get(topicNoteApiPath(topicId))
      .then((data) => {
        if (!cancelled) setState({ status: "ready", data });
      })
      .catch((e) => {
        if (cancelled) return;
        const status =
          e?.status === 409 ? "not_ready" : e?.status === 404 ? "not_found" : "error";
        setState({ status, data: null });
      });
    return () => {
      cancelled = true;
    };
  }, [topicId, nonce]);

  const retry = useCallback(() => setNonce((n) => n + 1), []);
  return { ...state, retry };
}
