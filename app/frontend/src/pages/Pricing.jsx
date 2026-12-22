import React, { useCallback, useEffect, useState } from "react";
import HelpLink from "../features/help/HelpLink";
import { Link } from "react-router-dom";
import PropTypes from "prop-types";
import { CheckCircle2, Loader2, ShieldCheck } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../lib/authContext";
import useApiAction from "../lib/hooks/useApiAction";
import { LEGAL_NAME } from "../shared/config/env";
import { FREE_FEATURES, PRO_FEATURES, formatPlanDate, rupees } from "../shared/billing/planCatalog";
import useProPlans from "../shared/billing/useProPlans";
import { TRIAL_CTA, TRIAL_NOTE } from "../shared/billing/useTrial";
import { yearlySavingsFromPlans } from "../shared/billing/yearlySavings";
import usePlanState, { PLAN_STATES, announcePlanChange, extendedEnd } from "../shared/billing/usePlanState";
import { signupHref } from "../shared/cta/returnPath";
import { REFUND_MAX_MOCKS_STARTED, REFUND_WINDOW_DAYS } from "../features/legal/legalContent";

const RZP_SCRIPT = "https://checkout.razorpay.com/v1/checkout.js";

function loadRazorpay() {
  return new Promise((resolve) => {
    if (typeof window === "undefined") return resolve(false);
    if (window.Razorpay) return resolve(true);
    const s = document.createElement("script");
    s.src = RZP_SCRIPT;
    s.onload = () => resolve(true);
    s.onerror = () => resolve(false);
    document.body.appendChild(s);
  });
}

function paymentMessageFromError(err, fallback) {
  const detail = String(err?.message || err?.detail || "").toLowerCase();
  if (err?.status === 503) return "Payments are not available right now.";
  if (detail.includes("network") || detail.includes("failed to fetch")) return "We couldn't reach payments right now. Please try again.";
  if (detail.includes("signature")) return "We couldn't confirm the payment. If money was debited, write to us and we will sort it out.";
  return fallback || "Something went wrong with payment. Please try again.";
}

export const formatDate = formatPlanDate;

// CTA-1: what each buy button says, by plan state. The price is the live one.
export function buyLabel(plan, state) {
  if (state === PLAN_STATES.PRO) return `Extend Pro by ${plan.ctaTerm} — ${plan.price}`;
  if (state === PLAN_STATES.TRIAL) return `Keep Pro after your trial — ${plan.price}`;
  return `Get Pro for ${plan.ctaTerm} — ${plan.price}`;
}

export const PRO_FACTS = `One-time payment · no auto-renewal · ${REFUND_WINDOW_DAYS}-day refund if you've started fewer than ${REFUND_MAX_MOCKS_STARTED} mocks`;
export const PAYMENT_FAILED = "Payment didn't go through — nothing was charged.";
const PRICING_PATH = "/app/pricing";

function FeatureList({ items }) {
  return (
    <ul className="space-y-2 text-sm">
      {items.map((f) => (
        <li key={f} className="flex items-start gap-2">
          <CheckCircle2 className="h-4 w-4 mt-0.5 text-sage-600 shrink-0" aria-hidden="true" />
          <span>{f}</span>
        </li>
      ))}
    </ul>
  );
}
FeatureList.propTypes = { items: PropTypes.arrayOf(PropTypes.string).isRequired };

const PAID_STATUSES = new Set(["captured", "refunded"]);

// Opens the printable receipt. The endpoint needs the bearer token, so the
// page is fetched through the api client and shown from a blob.
async function openReceipt(paymentId) {
  const html = await api.get(`/api/payments/${paymentId}/receipt`);
  const url = URL.createObjectURL(new Blob([html], { type: "text/html" }));
  const opened = window.open(url, "_blank", "noopener");
  if (!opened) window.location.assign(url);
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

function MyPlan({ subscription, payments, onRenew }) {
  const { run, busy } = useApiAction();
  const isPro = subscription?.tier === "pro";
  const onTrial = isPro && Boolean(subscription?.is_trial);
  const receipts = (payments || []).filter((p) => PAID_STATUSES.has(p.status) && p.receipt_no);
  return (
    <section className="rounded-2xl border border-clay-200 bg-white p-6 space-y-4" data-testid="my-plan" aria-labelledby="my-plan-heading">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="my-plan-heading" className="font-heading text-xl font-semibold">My plan</h2>
          <p className="mt-1 text-sm flex items-center gap-2" data-testid="my-plan-tier">
            {isPro ? <ShieldCheck className="h-4 w-4 text-sage-700" aria-hidden="true" /> : null}
            {isPro ? (
              <span>
                <span className="font-semibold">{onTrial ? "Pro (trial)" : "Pro"}</span> until{" "}
                <span data-testid="my-plan-expiry">{formatDate(subscription.period_end)}</span>
              </span>
            ) : (
              <span><span className="font-semibold">Free</span></span>
            )}
          </p>
          {isPro ? (
            <p className="text-xs text-muted-foreground mt-1">
              {onTrial
                ? "Your free trial ends by itself and nothing is charged. If you buy a plan now, it starts when the trial ends."
                : "Pro does not renew by itself. Renewing early adds to the days you have left."}
            </p>
          ) : null}
        </div>
        {isPro ? (
          <button type="button" className="cta btn btn-ghost" onClick={onRenew} data-testid="my-plan-renew">
            {onTrial ? "Keep Pro" : "Extend Pro"}
          </button>
        ) : null}
      </div>

      {receipts.length > 0 ? (
        <div>
          <h3 className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">Payments</h3>
          <ul className="mt-2 divide-y divide-clay-100" data-testid="my-plan-payments">
            {receipts.map((p) => (
              <li key={p.id} className="py-2 flex flex-wrap items-center justify-between gap-2 text-sm">
                <span>
                  {formatDate(p.created_at)} · {rupees(p.amount_inr)}
                  {p.status === "refunded" ? " · refunded" : ""}
                  <span className="text-muted-foreground"> · {p.receipt_no}</span>
                </span>
                <button
                  type="button"
                  className="link-under text-sm"
                  disabled={busy}
                  data-testid={`receipt-${p.id}`}
                  onClick={() =>
                    run({ action: () => openReceipt(p.id), errorMessage: "Could not open the receipt." })
                  }
                >
                  Download receipt
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}
MyPlan.propTypes = {
  subscription: PropTypes.shape({ tier: PropTypes.string, period_end: PropTypes.string, is_trial: PropTypes.bool }),
  payments: PropTypes.arrayOf(PropTypes.object),
  onRenew: PropTypes.func.isRequired,
};

export default function Pricing() {
  const { user } = useAuth();
  const { plans, status: plansStatus } = useProPlans();
  const plan = usePlanState({ enabled: Boolean(user) });
  const subscription = plan.subscription;
  const [payments, setPayments] = useState([]);
  const [busyId, setBusyId] = useState(null);
  const [msg, setMsg] = useState(null);
  // CTA-1: the plan whose checkout failed or was closed, for "Try again".
  const [failedPlan, setFailedPlan] = useState(null);

  const loadPayments = useCallback(async () => {
    if (!user) return;
    // Background read: the plan cards work without it.
    const p = await api.get("/api/payments/me").catch(() => null);
    setPayments(p?.payments || []);
  }, [user]);

  useEffect(() => {
    loadPayments();
  }, [loadPayments]);

  const state = plan.state;
  const onTrial = state === PLAN_STATES.TRIAL;
  const trialEligible = state === PLAN_STATES.FREE_TRIAL_ELIGIBLE;
  const savings = yearlySavingsFromPlans(plans);

  async function buy(item) {
    setBusyId(item.id);
    setMsg(null);
    setFailedPlan(null);
    try {
      const ok = await loadRazorpay();
      if (!ok) throw new Error("network");
      const { order, key_id } = await api.post("/api/payments/order", { plan_id: item.id });
      const rzp = new window.Razorpay({
        key: key_id,
        amount: order.amount,
        currency: order.currency,
        order_id: order.id,
        name: "Career Copilot",
        description: `Pro · ${item.term}`,
        prefill: { name: user?.name || "", email: user?.email || "" },
        theme: { color: "#2C2A4A" },
        handler: async (resp) => {
          try {
            const v = await api.post("/api/payments/verify", {
              razorpay_order_id: resp.razorpay_order_id,
              razorpay_payment_id: resp.razorpay_payment_id,
              razorpay_signature: resp.razorpay_signature,
            });
            setMsg(`Payment received. Pro is active until ${formatDate(v.period_end)}.`);
            announcePlanChange();
            await loadPayments();
          } catch (e) {
            setMsg(paymentMessageFromError(e, "We couldn't confirm the payment."));
          } finally {
            setBusyId(null);
          }
        },
        modal: {
          ondismiss: () => {
            setFailedPlan(item);
            setBusyId(null);
          },
        },
      });
      rzp.on("payment.failed", () => {
        setFailedPlan(item);
        setBusyId(null);
      });
      rzp.open();
    } catch (e) {
      setMsg(paymentMessageFromError(e, "Could not start checkout. Please try again."));
      setBusyId(null);
    }
  }

  function scrollToPlans() {
    document.getElementById("pro-plans")?.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  // One primary per view: the trial while it can be taken, else the yearly plan.
  function buyClass(item) {
    const primary = !trialEligible && item.code === "pro_annual";
    return `cta btn ${primary ? "btn-primary" : "btn-ghost"} mt-auto`;
  }

  return (
    <div className="space-y-8" data-testid="pricing-page">
      <header>
        <h1 className="font-heading text-4xl font-semibold tracking-tight">Free and Pro</h1>
        <p className="text-muted-foreground mt-2 max-w-2xl">
          Everything you need to find your exams and start preparing is free. Pro removes the daily and
          monthly limits.
        </p>
      </header>

      {user ? <MyPlan subscription={subscription} payments={payments} onRenew={scrollToPlans} /> : null}

      {msg ? (
        <div className="rounded-xl border border-clay-200 bg-[#F5EDE0] px-4 py-3 text-sm" role="status" data-testid="pricing-message">
          {msg}
        </div>
      ) : null}

      {failedPlan ? (
        <div
          className="rounded-xl border border-clay-200 bg-[#F5EDE0] px-4 py-3 text-sm flex flex-wrap items-center justify-between gap-3"
          role="alert"
          data-testid="pricing-payment-failed"
        >
          <span>
            {PAYMENT_FAILED}{" "}
            <HelpLink hash="pro" testId="pricing-payment-help">
              Get help
            </HelpLink>
          </span>
          <button
            type="button"
            className="cta btn btn-ghost"
            disabled={busyId !== null}
            onClick={() => buy(failedPlan)}
            data-testid="pricing-retry"
          >
            Try again
          </button>
        </div>
      ) : null}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <article className="rounded-2xl border border-clay-200 bg-white p-6 flex flex-col gap-4" data-testid="pricing-card-free">
          <div>
            <h2 className="font-heading text-2xl font-semibold">Free</h2>
            <div className="mt-2 font-heading text-4xl font-semibold">₹0</div>
          </div>
          <FeatureList items={FREE_FEATURES} />
        </article>

        <article className="rounded-2xl border border-dusk-700 bg-white p-6 flex flex-col gap-4 shadow-md" data-testid="pricing-card-pro" id="pro-plans">
          <div>
            <h2 className="font-heading text-2xl font-semibold">Pro</h2>
            {plansStatus === "loading" ? (
              <div className="mt-2 text-muted-foreground text-sm" data-testid="pricing-loading">Loading prices…</div>
            ) : null}
            {plansStatus === "error" ? (
              <div className="mt-2 text-sm" role="alert" data-testid="pricing-error">
                Prices could not be loaded. Please refresh the page.
              </div>
            ) : null}
            {plansStatus === "live" && plans.length === 0 ? (
              <div className="mt-2 text-sm text-muted-foreground" data-testid="pricing-empty">
                Pro is not on sale yet.
              </div>
            ) : null}
          </div>
          <FeatureList items={PRO_FEATURES} />
          {trialEligible ? (
            <div className="rounded-xl border border-dusk-700 bg-[#F5EDE0] p-4 flex flex-col gap-2" data-testid="pricing-trial">
              <button
                type="button"
                className="cta btn btn-primary"
                disabled={plan.trial.busy || busyId !== null}
                onClick={plan.trial.start}
                data-testid="pricing-trial-start"
              >
                {TRIAL_CTA}
              </button>
              <p className="text-sm text-muted-foreground">{TRIAL_NOTE}</p>
            </div>
          ) : null}
          {onTrial ? (
            <div className="rounded-xl border border-clay-200 bg-[#F5EDE0] p-4 flex flex-wrap items-center justify-between gap-2" data-testid="pricing-trial-active">
              <span className="text-sm font-semibold">Pro trial · ends {formatDate(plan.periodEnd)}</span>
              <span className="text-sm text-muted-foreground">A plan bought now starts when the trial ends.</span>
            </div>
          ) : null}
          {plans.length > 0 ? (
            <div className="mt-auto grid gap-3 sm:grid-cols-2" id="pro-plan-list">
              {plans.map((item) => (
                <div key={item.code} className="rounded-xl border border-clay-200 p-4 flex flex-col gap-2" data-testid={`pricing-plan-${item.code}`}>
                  {item.code === "pro_annual" ? (
                    <span className="self-start rounded-full bg-dusk-700 text-white text-[11px] font-semibold px-2 py-0.5" data-testid="pricing-best-value">
                      Best value
                    </span>
                  ) : null}
                  <div className="flex flex-wrap items-baseline gap-1.5">
                    {item.code === "pro_annual" && savings ? (
                      <s className="text-sm text-muted-foreground" data-testid="pricing-yearly-full">
                        <span className="sr-only">12 months at the monthly price: </span>
                        {savings.fullPrice}
                      </s>
                    ) : null}
                    <span className="font-heading text-3xl font-semibold">{item.price}</span>
                    <span className="text-sm text-muted-foreground">for {item.term}</span>
                  </div>
                  {item.code === "pro_annual" && savings ? (
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      <span className="rounded-full bg-sage-100 text-sage-700 font-semibold px-2 py-0.5" data-testid="pricing-yearly-badge">
                        {savings.badge}
                      </span>
                      <span className="text-muted-foreground" data-testid="pricing-yearly-per-month">{savings.perMonth}</span>
                    </div>
                  ) : null}
                  {user ? (
                    <button
                      type="button"
                      className={buyClass(item)}
                      disabled={busyId !== null}
                      onClick={() => buy(item)}
                      data-testid={`pricing-buy-${item.code}`}
                    >
                      {busyId === item.id ? (
                        <><Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> Opening…</>
                      ) : (
                        buyLabel(item, state)
                      )}
                    </button>
                  ) : (
                    <Link to={signupHref(PRICING_PATH)} className={buyClass(item)} data-testid={`pricing-buy-${item.code}`}>
                      {buyLabel(item, null)}
                    </Link>
                  )}
                  {user && state === PLAN_STATES.PRO && plan.periodEnd ? (
                    <p className="text-xs text-muted-foreground" data-testid={`pricing-extends-${item.code}`}>
                      Pro until {formatDate(extendedEnd(plan.periodEnd, item.days))} after this
                    </p>
                  ) : null}
                </div>
              ))}
              <p className="sm:col-span-2 text-xs text-muted-foreground" data-testid="pricing-facts">
                {PRO_FACTS} ·{" "}
                <Link to="/refund-policy" className="link-under" data-testid="pricing-refund-link">
                  Refund policy
                </Link>
              </p>
            </div>
          ) : null}
        </article>
      </div>

      <p className="text-xs text-muted-foreground max-w-2xl">
        One-time payment through Razorpay (UPI, cards, netbanking). Pro does not renew by itself.
        {LEGAL_NAME ? ` Sold by ${LEGAL_NAME}.` : ""} No GST is charged: the seller is not registered under GST.
      </p>
    </div>
  );
}
