import { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api";
import useApiAction from "../../lib/hooks/useApiAction";
import { useToast } from "../ui/ToastProvider";
import { SUBSCRIPTIONS_ENABLED } from "../config/env";
import { formatPlanDate } from "./planCatalog";

export const TRIAL_CTA = "Start 1-month free trial";
export const TRIAL_NOTE = "No payment needed. Ends on its own after 30 days.";

// PRO-OFFER-1: may this learner start the free Pro trial, and the action that
// starts it. The server decides both (GET /api/subscriptions/trial and
// POST /api/subscriptions/trial/start); with subscriptions off nothing is
// fetched and `eligible` stays false. `enabled=false` skips the read (guests).
export default function useTrial({ enabled = true, onStarted } = {}) {
  const [eligible, setEligible] = useState(false);
  // CTA-1: true once the eligibility read has answered (or failed), so a
  // caller can wait instead of flashing the "trial used" state first.
  const [loaded, setLoaded] = useState(false);
  const { run, busy } = useApiAction();
  const toast = useToast();
  const active = SUBSCRIPTIONS_ENABLED && enabled;

  const refresh = useCallback(() => {
    if (!active) return Promise.resolve(null);
    // Background read: when it fails the trial is simply not offered.
    return api
      .get("/api/subscriptions/trial")
      .then((d) => setEligible(Boolean(d?.eligible)))
      .catch(() => setEligible(false))
      .finally(() => setLoaded(true));
  }, [active]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const start = useCallback(
    () =>
      run({
        action: () => api.post("/api/subscriptions/trial/start"),
        errorMessage: "We couldn't start your free trial. Please try again.",
        onSuccess: (res) => {
          setEligible(false);
          toast.success?.(`Pro trial started — ends ${formatPlanDate(res?.period_end)}`);
          onStarted?.(res);
        },
      }),
    [run, onStarted, toast],
  );

  return { eligible: active && eligible, loaded: active && loaded, start, busy, refresh };
}
