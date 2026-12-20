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

