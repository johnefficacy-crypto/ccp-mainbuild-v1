import React, { useState } from "react";
import { X } from "lucide-react";
import Cta from "../cta/Cta";
import { formatPlanDate } from "./planCatalog";
import usePlanState, { PLAN_STATES } from "./usePlanState";

// CTA-1: on Today, when a trial or a paid Pro period ends within 3 days.
// "Dismiss" hides it for 24 hours on this device. Storage can be missing or
// throw (private mode); the banner then simply shows again next visit.
export const DISMISS_KEY = "cc.proEndingBanner.dismissedAt";
const DAY_MS = 24 * 60 * 60 * 1000;
const WINDOW_MS = 3 * DAY_MS;

function dismissedRecently(now) {
  try {
    const at = Number(window.localStorage.getItem(DISMISS_KEY));
    return Number.isFinite(at) && at > 0 && now - at < DAY_MS;
  } catch {
    return false;
  }
}

export function endsSoon(periodEnd, now = Date.now()) {
  const end = new Date(periodEnd).getTime();
  if (!periodEnd || Number.isNaN(end)) return false;
  return end > now && end - now <= WINDOW_MS;
}

export default function ProEndingBanner() {
  const plan = usePlanState();
  const [hidden, setHidden] = useState(() => dismissedRecently(Date.now()));
  if (hidden || !plan.ready) return null;
  if (plan.state !== PLAN_STATES.TRIAL && plan.state !== PLAN_STATES.PRO) return null;
  if (!endsSoon(plan.periodEnd)) return null;

  function dismiss() {
    try {
      window.localStorage.setItem(DISMISS_KEY, String(Date.now()));
    } catch {
      // storage unavailable: hide for this visit only
    }
    setHidden(true);
  }

  const what = plan.state === PLAN_STATES.TRIAL ? "trial" : "plan";
  return (
    <section
      className="rounded-2xl border border-clay-200 bg-[#F5EDE0] px-5 py-4 flex flex-wrap items-center justify-between gap-3"
      aria-label="Pro ending soon"
      data-testid="pro-ending-banner"
    >
      <p className="text-sm font-semibold text-clay-900" data-testid="pro-ending-text">
        Your Pro {what} ends on {formatPlanDate(plan.periodEnd)}
      </p>
      <div className="flex items-center gap-2">
        <Cta to="/app/pricing" variant="secondary" testId="pro-ending-keep">Keep Pro</Cta>
        <button
          type="button"
          className="cta h-11 w-11 grid place-items-center rounded-lg border border-clay-200 bg-white/70"
          onClick={dismiss}
          aria-label="Dismiss for 24 hours"
          data-testid="pro-ending-dismiss"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>
    </section>
  );
}
