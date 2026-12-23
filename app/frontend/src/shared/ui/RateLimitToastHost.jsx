import { useEffect } from "react";
import { onRateLimited, rateLimitMessage } from "../../lib/rateLimit";
import { useToast } from "./ToastProvider";

// RATE-1: shows the one toast for a 429 `rate_limited` from any API call.
export default function RateLimitToastHost() {
  const { showToast } = useToast();
  useEffect(() => onRateLimited((detail) => showToast({ type: "info", message: rateLimitMessage(detail) })), [showToast]);
  return null;
}
