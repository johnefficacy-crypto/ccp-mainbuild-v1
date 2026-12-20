import React from "react";
import { useLocation } from "react-router-dom";
import Cta from "../cta/Cta";
import { formatPlanDate } from "./planCatalog";
import usePlanState, { PLAN_STATES } from "./usePlanState";
import useProPlans from "./useProPlans";
import { lowestMonthlyPrice } from "./yearlySavings";

export function daysLeftLabel(n) {
  return n === 1 ? "1 day left" : `${n} days left`;
}

// CTA-1: the learner sidebar's plan card. Copy and button follow the plan
// state; nothing renders until the state is known, and nothing at all with
// subscriptions off (DashShell does not mount it then). On the Pricing page
// it steps aside: the page's own buttons are the one primary action there.
export default function SidebarPlanCard() {
  const { pathname } = useLocation();
  const plan = usePlanState();
  const { plans } = useProPlans(plan.ready && plan.state === PLAN_STATES.FREE_TRIAL_USED);
  if (pathname.startsWith("/app/pricing")) return null;
  if (!plan.ready || plan.state === PLAN_STATES.FLAG_OFF) return null;

  if (plan.state === PLAN_STATES.PRO) {
    return (
      <div className="text-xs text-clay-800" data-testid="sidebar-plan-pro">
        <span className="font-semibold">Pro</span> · until {formatPlanDate(plan.periodEnd)}
      </div>
    );
  }

  const shell = (eyebrow, line, cta, note = null) => (
    <div className="rounded-xl bg-clay-100/70 border border-clay-200 p-4" data-testid={`sidebar-plan-${plan.state}`}>
      <div className="text-[10px] uppercase tracking-[0.22em] text-clay-700">{eyebrow}</div>
      <div className="font-heading font-semibold mt-1 text-clay-800">{line}</div>
      {cta}
      {note ? <div className="text-[11px] text-clay-700 mt-2">{note}</div> : null}
    </div>
  );
  const buttonClass = "mt-3 w-full text-xs";

  if (plan.state === PLAN_STATES.FREE_TRIAL_ELIGIBLE) {
    return shell(
      "Pro",
      "Unlimited mocks and practice",
      <Cta onClick={plan.trial.start} disabled={plan.trial.busy} className={buttonClass} testId="sidebar-upgrade">
        Try Pro free for 1 month
      </Cta>,
      "No payment needed.",
    );
  }
  if (plan.state === PLAN_STATES.TRIAL) {
    return shell(
      "Pro trial",
      <span data-testid="sidebar-trial-days">Pro trial · {daysLeftLabel(plan.daysLeft ?? 0)}</span>,
      <Cta to="/app/pricing" className={buttonClass} testId="sidebar-upgrade">
        Keep Pro
      </Cta>,
    );
  }
  const from = lowestMonthlyPrice(plans);
  return shell(
    "Pro",
    "Unlimited mocks and practice",
    <Cta to="/app/pricing" className={buttonClass} testId="sidebar-upgrade">
      {from ? `Get Pro — from ${from}/month` : "Get Pro"}
    </Cta>,
  );
}
