import React from "react";
import PropTypes from "prop-types";
import { Link, NavLink, useLocation } from "react-router-dom";
import { Compass } from "lucide-react";
import useDocumentHead from "../../shared/seo/useDocumentHead";
import { publicPage } from "../../shared/seo/publicPageHead";
import { LEGAL_LAST_UPDATED, LEGAL_LINKS, LEGAL_VERSION } from "./version";

// Public, logged-out layout for the four legal pages. Same tokens as the auth
// pages (linen background, clay brand mark, heading font); single column,
// phone-first.
export default function LegalLayout({ title, testId, children }) {
  // SEO-1: the description comes from the public route list; the title prop
  // stays the fallback so the layout still names the page on any other route.
  const page = publicPage(useLocation().pathname);
  useDocumentHead({ title: page?.title || title, description: page?.description });

  return (
    <div className="min-h-screen linen-bg" data-testid={testId}>
      <header className="border-b border-border bg-[#FBF6EF]/80 backdrop-blur">
        <div className="max-w-3xl mx-auto px-5 py-4 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2 shrink-0">
            <span className="h-8 w-8 rounded-full bg-clay-500 grid place-items-center">
              <Compass className="h-3.5 w-3.5 text-white" aria-hidden="true" />
            </span>
            <span className="font-heading font-semibold">Career Copilot</span>
          </Link>
        </div>
        <nav aria-label="Legal documents" className="max-w-3xl mx-auto px-5 pb-3 flex flex-wrap gap-x-4 gap-y-1 text-sm">
          {LEGAL_LINKS.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              className={({ isActive }) =>
                isActive ? "font-semibold text-foreground" : "text-muted-foreground link-under"
              }
            >
              {l.label}
            </NavLink>
          ))}
        </nav>
      </header>

      <main className="max-w-3xl mx-auto px-5 py-8 md:py-12">
        <h1 className="font-heading text-3xl md:text-4xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-2 text-sm text-muted-foreground" data-testid="legal-last-updated">
          Last updated: {LEGAL_LAST_UPDATED} · <span className="whitespace-nowrap">Version {LEGAL_VERSION}</span>
        </p>
        <div className="legal-body mt-8 space-y-8 text-[15px] leading-relaxed text-foreground/90">{children}</div>
      </main>

      <footer className="border-t border-border">
        <div className="max-w-3xl mx-auto px-5 py-6 text-xs text-muted-foreground">
          © 2026 Career Copilot. Made for aspirants in India.
        </div>
      </footer>
    </div>
  );
}

LegalLayout.propTypes = {
  title: PropTypes.string.isRequired,
  testId: PropTypes.string,
  children: PropTypes.node.isRequired,
};

export function Section({ id, title, children }) {
  return (
    <section id={id} aria-labelledby={id ? `${id}-h` : undefined} className="space-y-3">
      <h2 id={id ? `${id}-h` : undefined} className="font-heading text-xl font-semibold">
        {title}
      </h2>
      {children}
    </section>
  );
}

Section.propTypes = {
  id: PropTypes.string,
  title: PropTypes.string.isRequired,
  children: PropTypes.node.isRequired,
};

export function Bullets({ items }) {
  return (
    <ul className="list-disc pl-5 space-y-1.5">
      {items.map((it, i) => (
        <li key={i}>{it}</li>
      ))}
    </ul>
  );
}

Bullets.propTypes = { items: PropTypes.arrayOf(PropTypes.node).isRequired };

// The contact email as a mailto link when set, else the placeholder text.
export function ContactEmail({ identity }) {
  if (!identity.emailIsSet) return <span data-testid="legal-email">{identity.email}</span>;
  return (
    <a href={`mailto:${identity.email}`} className="link-under font-medium" data-testid="legal-email">
      {identity.email}
    </a>
  );
}

ContactEmail.propTypes = {
  identity: PropTypes.shape({ email: PropTypes.string, emailIsSet: PropTypes.bool }).isRequired,
};
