import React from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { actionLink } from "../../../../features/journey/journeyLinks";

// Up to three next steps, each a link to the screen that does it.
export default function NextActions({ actions }) {
  if (!actions?.available) {
    return (
      <p className="text-sm text-slate-600" data-testid="journey-actions-unavailable">
        {actions?.reason === "syllabus_coming_soon"
          ? "Next steps appear once this exam's syllabus is ready."
          : "Your next steps aren't available right now."}
      </p>
    );
  }
  const links = (actions.items || []).map(actionLink).filter(Boolean);
  if (!links.length) {
    return <p className="text-sm text-slate-700" data-testid="journey-actions-empty">You&apos;re up to date — keep following your plan.</p>;
  }
  return (
    <ol className="space-y-2" data-testid="journey-actions">
      {links.map((l, i) => (
        <li key={l.to + l.label}>
          <Link
            to={l.to}
            data-testid={`journey-action-${i}`}
            className="flex items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 hover:border-slate-400"
          >
            <span>{l.label}</span>
            <span aria-hidden="true">→</span>
          </Link>
        </li>
      ))}
    </ol>
  );
}

NextActions.propTypes = { actions: PropTypes.object };
