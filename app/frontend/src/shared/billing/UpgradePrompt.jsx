import React, { useEffect, useRef, useState } from "react";
import PropTypes from "prop-types";
import { Link, useLocation } from "react-router-dom";
import { formatResetsAt, onPlanLimit, planLimitCopy } from "../../lib/planLimit";
import useTrial, { TRIAL_CTA, TRIAL_NOTE } from "./useTrial";
import useProPlans from "./useProPlans";
import { lowestMonthlyPrice } from "./yearlySavings";
import { eventSlug, track } from "../../lib/track";

// PLAN-GATE-1: what a learner sees when the free plan runs out — what ran
// out, when it comes back, and the way to Pro. `inline` renders a card in the
// page; otherwise it is a dialog.
//
// PRO-OFFER-1: a learner who can still take the free trial is offered that
// first. Starting it closes the prompt and shows a toast; the refused action
// is not retried.
//
// CTA-1: the Pro button says what it costs ("Get Pro — from ₹250/month"),
// from the live plans; "See Pro plans" when the trial comes first or the
// prices could not be read.
export default function UpgradePrompt({ detail, inline = false, onClose }) {
  const closeRef = useRef(null);
  const trial = useTrial({ onStarted: onClose });
  // CTA-1: the same label as the sidebar — "Get Pro — from ₹250/month".
  const { plans } = useProPlans();
  const from = lowestMonthlyPrice(plans);
  const { title, body } = planLimitCopy(detail);
  const resets = formatResetsAt(detail?.resets_at);

  useEffect(() => {
    if (inline) return undefined;
    closeRef.current?.focus();
    const onKey = (e) => {
      if (e.key === "Escape") onClose?.();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [inline, onClose]);

  const content = (
    <>
      <div className="text-[11px] uppercase tracking-[0.22em] text-clay-700 font-semibold">Free plan</div>
      <h2 id="upgrade-prompt-title" className="font-heading text-xl font-semibold mt-1">
        {title}
      </h2>
      <p className="text-sm text-muted-foreground mt-2">{body}</p>
      {resets ? (
        <p className="text-sm mt-2" data-testid="upgrade-prompt-resets">
          {resets}
        </p>
      ) : null}
      <div className="mt-4 flex flex-wrap gap-2">
        {trial.eligible ? (
          <button
            type="button"
            className="cta btn btn-primary"
            disabled={trial.busy}
            onClick={trial.start}
            data-testid="upgrade-prompt-trial"
          >
            {TRIAL_CTA}
          </button>
        ) : null}
        <Link
          to="/app/pricing"
          className={trial.eligible ? "cta btn btn-ghost" : "cta btn btn-primary"}
          data-testid="upgrade-prompt-cta"
          onClick={onClose}
        >
          {trial.eligible || !from ? "See Pro plans" : `Get Pro — from ${from}/month`}
        </Link>
        {!inline ? (
          <button type="button" ref={closeRef} className="cta btn btn-ghost" onClick={onClose} data-testid="upgrade-prompt-close">
            Not now
          </button>
        ) : null}
      </div>
      {trial.eligible ? (
        <p className="text-xs text-muted-foreground mt-2" data-testid="upgrade-prompt-trial-note">
          {TRIAL_NOTE}
        </p>
      ) : null}
    </>
  );

  if (inline) {
    return (
      <section
        className="rounded-xl border border-clay-200 bg-clay-50/60 p-5"
        aria-labelledby="upgrade-prompt-title"
        data-testid="upgrade-prompt-inline"
      >
        {content}
      </section>
    );
  }
  return (
    <div className="fixed inset-0 z-50 grid place-items-center p-4" data-testid="upgrade-prompt">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} aria-hidden="true" />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="upgrade-prompt-title"
        className="relative z-10 w-full max-w-md rounded-2xl bg-white border border-clay-200 shadow-lg p-6"
      >
        {content}
      </div>
    </div>
  );
}

UpgradePrompt.propTypes = {
  detail: PropTypes.shape({
    feature: PropTypes.string,
    limit: PropTypes.number,
    used: PropTypes.number,
    resets_at: PropTypes.string,
  }),
  inline: PropTypes.bool,
  onClose: PropTypes.func,
};

// Mounted once in the app shell. Opens the dialog for any refused action the
// api client reports; refused reads are left to the page (see api.js).
export function UpgradePromptHost() {
  const [detail, setDetail] = useState(null);
  const { pathname } = useLocation();
  useEffect(() => onPlanLimit((d) => {
    if (d?.passive) return;
    track("upgrade_prompt_shown", { reason: eventSlug(d?.feature) });
    setDetail(d);
  }), []);
  useEffect(() => { setDetail(null); }, [pathname]);
  if (!detail) return null;
  return <UpgradePrompt detail={detail} onClose={() => setDetail(null)} />;
}
