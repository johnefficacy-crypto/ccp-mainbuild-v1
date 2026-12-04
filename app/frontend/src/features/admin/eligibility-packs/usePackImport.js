import { useCallback, useEffect, useState } from "react";
import { api } from "../../../lib/api";
import useApiAction from "../../../lib/hooks/useApiAction";

const BASE = "/api/admin/exam-eligibility/packs";

/**
 * Data layer for one eligibility pack import: the import itself plus its two
 * mutations (verify the pack, reject one rule). Components never call the API
 * directly.
 */
export default function usePackImport(importId) {
  const [data, setData] = useState(null);
  const [status, setStatus] = useState("loading");
  const { run, busy } = useApiAction();

  const refresh = useCallback(async () => {
    try {
      setData(await api.get(`${BASE}/${importId}`));
      setStatus("live");
    } catch {
      setStatus("error");
    }
  }, [importId]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const verify = useCallback(
    ({ reason, mode }) =>
      run({
        action: () => api.post(`${BASE}/${importId}/review`, { status: "verified", reason, mode }),
        onSuccess: refresh,
      }),
    [importId, refresh, run],
  );

  const rejectRule = useCallback(
    (ruleId, reason) =>
      run({
        action: () => api.post(`${BASE}/${importId}/rules/${ruleId}/reject`, { reason }),
        onSuccess: refresh,
        successMessage: "Rule rejected.",
      }),
    [importId, refresh, run],
  );

  return { data, status, busy, refresh, verify, rejectRule };
}
