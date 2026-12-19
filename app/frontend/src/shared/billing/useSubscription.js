import { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api";
import { SUBSCRIPTIONS_ENABLED } from "../config/env";

// The caller's entitlement and quota usage (GET /api/subscriptions/me).
// With subscriptions off nothing is fetched and `data` stays null, so every
// quota hint that reads it renders nothing.
export default function useSubscription() {
  const [data, setData] = useState(null);
  const refresh = useCallback(() => {
    if (!SUBSCRIPTIONS_ENABLED) return Promise.resolve(null);
    // Background read: a hint that fails to load is simply not shown.
    return api
      .get("/api/subscriptions/me")
      .then((d) => {
        setData(d);
        return d;
      })
      .catch(() => null);
  }, []);
  useEffect(() => {
    refresh();
  }, [refresh]);
  return { data, refresh, isPro: data?.tier === "pro" };
}

// "1 of 2 full mocks left this month" — null when the tier has no limit.
export function quotaHint(usage, feature, noun, period) {
  const u = usage?.[feature];
  if (!u || u.limit == null) return null;
  return `${u.remaining} of ${u.limit} ${noun} left ${period}`;
}
