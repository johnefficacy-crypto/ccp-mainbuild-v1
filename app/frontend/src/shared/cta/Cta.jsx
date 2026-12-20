import React from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";

// CTA-1: one call-to-action, always a real <a> or <button>.
//   to      → in-app <Link>
//   href    → plain <a> (mailto:, external)
//   neither → <button type="button">
// `variant` picks the weight: one "primary" per view, the rest "secondary"
// or "link". The `cta` class keeps every CTA at least 44px tall on phones
// (index.css); focus rings come from the global :focus-visible rule.
// `surface` picks the button set: the app's (index.css) or the public
// pages' (landing.css, scoped to .cc-landing).
const VARIANT_CLASS = {
  app: { primary: "btn btn-primary", secondary: "btn btn-ghost", link: "cta-link link-under" },
  landing: { primary: "btn btn-primary", secondary: "btn btn-secondary", link: "cta-link link-under" },
};

export default function Cta({ to, href, onClick, variant = "primary", surface = "app", className = "", testId, children, disabled = false, ...rest }) {
  const set = VARIANT_CLASS[surface] || VARIANT_CLASS.app;
  const cls = ["cta", set[variant] || set.primary, className].filter(Boolean).join(" ");
  if (to) {
    return (
      <Link to={to} className={cls} data-testid={testId} onClick={onClick} {...rest}>
        {children}
      </Link>
    );
  }
  if (href) {
    return (
      <a href={href} className={cls} data-testid={testId} onClick={onClick} {...rest}>
        {children}
      </a>
    );
  }
  return (
    <button type="button" className={cls} data-testid={testId} onClick={onClick} disabled={disabled} {...rest}>
      {children}
    </button>
  );
}

Cta.propTypes = {
  to: PropTypes.string,
  href: PropTypes.string,
  onClick: PropTypes.func,
  variant: PropTypes.oneOf(["primary", "secondary", "link"]),
  surface: PropTypes.oneOf(["app", "landing"]),
  className: PropTypes.string,
  testId: PropTypes.string,
  disabled: PropTypes.bool,
  children: PropTypes.node.isRequired,
};
