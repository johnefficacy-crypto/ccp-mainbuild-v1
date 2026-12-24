import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../../lib/api";

export const UNREAD_COUNT_KEY = ["notifications-unread-count"];
export const UNREAD_COUNT_INTERVAL_MS = 60 * 1000;

// PERF-1: the bell's count. Fetched on app load, when the window regains focus
// and every 60 s while the tab is visible; notification actions invalidate it
// (useNotifications). Never on a route change. The query key keeps one request
// in flight however many of these fire together.
export default function useUnreadCount(userId) {
  const { data, isError, refetch } = useQuery({
    // Per user, so a new sign-in never shows the last user's count.
    queryKey: [...UNREAD_COUNT_KEY, userId ?? null],
    queryFn: async () => Number((await api.get("/api/notifications/me/unread-count"))?.count || 0),
    retry: false,
    // A remount inside the interval reuses the last count.
    staleTime: UNREAD_COUNT_INTERVAL_MS,
    refetchInterval: UNREAD_COUNT_INTERVAL_MS,
    refetchIntervalInBackground: false,
    // Tab switches; the listener below adds window focus without a tab switch.
    refetchOnWindowFocus: "always",
  });

  useEffect(() => {
    const onFocus = () => refetch({ cancelRefetch: false });
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refetch]);

  return isError ? 0 : data || 0;
}
