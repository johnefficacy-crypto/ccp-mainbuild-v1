import { useCallback, useState } from "react";
import { api } from "../../../lib/api";

// MOCK-FIX-2 data-layer hook: the one mutation the mock launcher performs —
// POST /api/study/mocks/generated/start — plus the classification of its
// failures into what the learner sees. Components never call api.post for it.

export const ACTIVE_ATTEMPT_MESSAGE =
  "You already have an active attempt for this mock. Please complete or abandon it first.";

function reasonsFrom409(detail) {
  const codes = [];
  (detail.sections || []).forEach((s) => codes.push(...(s.reasons || [])));
  (detail.section_reasons || []).forEach((s) => codes.push(...(s.reasons || [])));
  codes.push(...(detail.time_reasons || []));
  codes.push(...(detail.reasons || []));
  return codes.length ? codes : ["pattern_not_ready"];
}

export function classifyStartError(e) {
  const detail = e?.data?.detail ?? e?.detail;
  if (typeof detail === "string" && detail.toLowerCase().includes("active attempt")) {
    return { message: ACTIVE_ATTEMPT_MESSAGE, reasons: [] };
  }
  if (e?.status === 402 && detail && typeof detail === "object" && detail.code === "plan_limit") {
    // PLAN-GATE-1: the upgrade prompt explains; the card repeats it in a line.
    return { message: e.message, reasons: [] };
  }
  if (e?.status === 409 && detail && typeof detail === "object" && detail.message) {
    // ADAPT-1: an adaptive start refused with a plain server message.
    return { message: detail.message, reasons: [] };
  }
  if (e?.status === 409 && detail && typeof detail === "object") {
    return { message: "This mock can't start right now.", reasons: reasonsFrom409(detail) };
  }
  return { message: "Could not start mock. Please try again.", reasons: [] };
}

export default function useGeneratedMockStart() {
  const [starting, setStarting] = useState("");

  const start = useCallback(async (body) => {
    setStarting(body.mode);
    try {
      const data = await api.post("/api/study/mocks/generated/start", body);
      return { ok: true, data };
    } catch (e) {
      return { ok: false, error: classifyStartError(e) };
    } finally {
      setStarting("");
    }
  }, []);

  return { start, starting };
}
