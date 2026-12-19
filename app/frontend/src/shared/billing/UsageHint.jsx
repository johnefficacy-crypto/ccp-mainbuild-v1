import React from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";

// CTA-1: "1 of 2 free full mocks used this month" — from the server's usage
// counters (GET /api/subscriptions/me → usage). null when there is nothing
// to say: subscriptions off (no usage), a Pro or trial learner, a feature
// with no limit, or nothing used yet.
export function usageText(usage, feature, noun, period, isPro = false) {
  if (isPro) return null;
  const u = usage?.[feature];
  if (!u || u.limit == null) return null;
  const used = Number(u.used || 0);
  if (!(used > 0)) return null;
  return `${used} of ${u.limit} free ${noun} used ${period}`;
}

export default function UsageHint({ text, cta, testId, className = "" }) {
  if (!text) return null;
  return (
    <span className={className} data-testid={testId}>
      {text} ·{" "}
      <Link to="/app/pricing" className="cta-link link-under" data-testid={testId ? `${testId}-cta` : undefined}>
        {cta}
      </Link>
    </span>
  );
}

UsageHint.propTypes = {
  text: PropTypes.string,
  cta: PropTypes.string.isRequired,
  testId: PropTypes.string,
  className: PropTypes.string,
};
