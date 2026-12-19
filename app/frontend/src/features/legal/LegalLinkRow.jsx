import React from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { LEGAL_LINKS } from "./version";

// Small muted row of the four legal links for the learner shell.
export default function LegalLinkRow({ onNavigate, testId = "legal-link-row" }) {
  return (
    <nav aria-label="Legal" data-testid={testId} className="flex flex-wrap gap-x-3 gap-y-1 px-4 py-3 text-[11px] text-muted-foreground">
      {LEGAL_LINKS.map((l) => (
        <Link key={l.to} to={l.to} onClick={onNavigate} className="hover:text-foreground hover:underline">
          {l.label}
        </Link>
      ))}
    </nav>
  );
}

LegalLinkRow.propTypes = { onNavigate: PropTypes.func, testId: PropTypes.string };
