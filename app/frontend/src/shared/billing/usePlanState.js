import { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api";
import { SUBSCRIPTIONS_ENABLED } from "../config/env";
import useTrial from "./useTrial";

// CTA-1: the one answer to "what plan is this learner on?" that every
// call-to-action reads, so the sidebar, Today, Pricing and the usage lines
// can never disagree. Built only from what the server says:
//   GET /api/subscriptions/me     → tier, is_trial, period_end, usage
//   GET /api/subscriptions/trial  → may the trial still be started
export const PLAN_STATES = Object.freeze({
  FLAG_OFF: "flag_off",
  FREE_TRIAL_ELIGIBLE: "free_trial_eligible",
  FREE_TRIAL_USED: "free_trial_used",
  TRIAL: "trial",
  PRO: "pro",
});

export function planStateFrom({ enabled, subscription, trialEligible }) {
  if (!enabled || subscription?.enabled === false) return PLAN_STATES.FLAG_OFF;
  if (subscription?.tier === "pro") return subscription.is_trial ? PLAN_STATES.TRIAL : PLAN_STATES.PRO;
  return trialEligible ? PLAN_STATES.FREE_TRIAL_ELIGIBLE : PLAN_STATES.FREE_TRIAL_USED;
}

const DAY_MS = 24 * 60 * 60 * 1000;

// Whole days until `periodEnd`, rounded up; 0 once it has passed.
export function daysLeft(periodEnd, now = Date.now()) {
  const end = new Date(periodEnd).getTime();
  if (!periodEnd || Number.isNaN(end)) return null;
  return Math.max(0, Math.ceil((end - now) / DAY_MS));
}

// Where a newly bought period would end: renewals start at max(now, end).
export function extendedEnd(periodEnd, days, now = Date.now()) {
  const end = periodEnd ? new Date(periodEnd).getTime() : NaN;
  const start = Number.isNaN(end) ? now : Math.max(now, end);
  return new Date(start + days * DAY_MS).toISOString();
}

// A trial started or a payment verified on one surface refreshes the others.
export const PLAN_CHANGED_EVENT = "cc:plan-changed";
export function announcePlanChange() {
  try {
    window.dispatchEvent(new Event(PLAN_CHANGED_EVENT));
  } catch {
    // no window (server render) — nothing to tell
  }
}

// `enabled=false` (a guest) reads nothing; `ready` stays false until both
// reads have answered, so no surface flashes the wrong state first.
export default function usePlanState({ enabled = true } = {}) {
  const active = SUBSCRIPTIONS_ENABLED && enabled;
  const [subscription, setSubscription] = useState(null);
  const [loaded, setLoaded] = useState(false);
  const trial = useTrial({ enabled: active, onStarted: announcePlanChange });
  const refreshTrial = trial.refresh;

  const refresh = useCallback(() => {
    if (!active) return Promise.resolve(null);
    // Background read: on failure no plan CTA is shown (ready stays false).
    return api
      .get("/api/subscriptions/me")
      .then((d) => {
        setSubscription(d || null);
        return d;
      })
      .catch(() => null)
      .finally(() => setLoaded(true));
  }, [active]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  useEffect(() => {
    if (!active) return undefined;
    const onChange = () => {
      refresh();
      refreshTrial();
    };
    window.addEventListener(PLAN_CHANGED_EVENT, onChange);
    return () => window.removeEventListener(PLAN_CHANGED_EVENT, onChange);
  }, [active, refresh, refreshTrial]);

  if (!SUBSCRIPTIONS_ENABLED) {
    return { state: PLAN_STATES.FLAG_OFF, ready: true, subscription: null, usage: null, periodEnd: null, daysLeft: null, isPro: false, trial, refresh };
  }
  const state = active ? planStateFrom({ enabled: true, subscription, trialEligible: trial.eligible }) : null;
  const ready = active && loaded && Boolean(subscription) && trial.loaded;
  const periodEnd = subscription?.period_end || null;
  return {
    state,
    ready,
    subscription,
    usage: subscription?.usage || null,
    periodEnd,
    daysLeft: daysLeft(periodEnd),
    isPro: state === PLAN_STATES.TRIAL || state === PLAN_STATES.PRO,
    trial,
    refresh,
  };
}
