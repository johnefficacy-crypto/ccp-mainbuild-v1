import { useCallback, useState } from "react";
import { api } from "../../../lib/api";

// GATE-1 data-layer mutation: make an exam the learner's primary exam through
// the existing switch flow — PUT /api/study/target-exam, the same call and the
// same two confirmations the Plan page's exam drawer uses:
//   409 ACTIVE_PLAN_EXISTS  → confirm, retry with confirm_archive=true
//   402 tracked_exams       → confirm, retry with replace=true
// A switch the server rolled back (409 plan_regeneration_failed) or any other
// failure resolves { ok: false } with a sentence for the learner; nothing is
// claimed to have changed.
export const SWITCH_FAILED_COPY = "Couldn't switch your exam just now. Your exam is unchanged.";

function errorCode(e) {
  return e?.code || e?.data?.code || e?.detail?.code;
}

async function putTarget(examId, { confirm = false, replace = false } = {}) {
  const params = [confirm ? "confirm_archive=true" : "", replace ? "replace=true" : ""].filter(Boolean);
  const suffix = params.length ? `?${params.join("&")}` : "";
  try {
    return await api.put(`/api/study/target-exam${suffix}`, { exam_id: examId }, { skipUpgradePrompt: true });
  } catch (e) {
    if (e?.status === 409 && errorCode(e) === "plan_regeneration_failed") throw e;
    if (e?.status === 409 && !confirm) {
      if (window.confirm("Replace current plan for the selected exam?")) {
        return putTarget(examId, { confirm: true, replace });
      }
      return null;
    }
    if (e?.status === 402 && e?.detail?.feature === "tracked_exams" && !replace) {
      const limit = Number(e.detail.limit || 1);
      const ok = window.confirm(
        limit > 1
          ? `Pro plans for up to ${limit} exams. Switch to this exam and drop your oldest one?`
          : "The free plan covers one exam. Switch your plan to this exam instead? Pro plans for up to 3 exams.",
      );
      if (ok) return putTarget(examId, { confirm, replace: true });
      return null;
    }
    throw e;
  }
}

export default function useSwitchPrimaryExam() {
  const [switchingId, setSwitchingId] = useState(null);
  const [error, setError] = useState("");

  const switchTo = useCallback(async (examId) => {
    if (!examId) return { ok: false };
    setSwitchingId(examId);
    setError("");
    try {
      const resp = await putTarget(examId);
      if (resp === null) return { ok: false, cancelled: true };
      return { ok: true, data: resp };
    } catch {
      setError(SWITCH_FAILED_COPY);
      return { ok: false };
    } finally {
      setSwitchingId(null);
    }
  }, []);

  return { switchTo, switchingId, error };
}
