import React from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { notificationHref, sourceRef } from "./requirementsText";

/* The clause and page behind a number (C6). Opens the in-app notification
 * viewer at that page; plain text when the rule has no document on file. */
export default function SourceLink({ slug, source, quote = false }) {
  if (!source) return null;
  const ref = sourceRef(source);
  const href = notificationHref(slug, source);
  if (!ref && !href) return null;
  return (
    <span className="text-[11.5px] text-muted-foreground" data-testid="source-link">
      {quote && source.quote && <q className="block text-foreground/80 mb-0.5">{source.quote}</q>}
      {href ? (
        <Link to={href} className="link-under" aria-label={`Open the notification at ${ref || "this rule"}`}>
          {ref || "Open the notification"}
        </Link>
      ) : ref}
    </span>
  );
}

SourceLink.propTypes = {
  slug: PropTypes.string,
  source: PropTypes.shape({
    clause_ref: PropTypes.string, document_id: PropTypes.string, quote: PropTypes.string,
    page_start: PropTypes.number, page_end: PropTypes.number,
  }),
  quote: PropTypes.bool,
};
