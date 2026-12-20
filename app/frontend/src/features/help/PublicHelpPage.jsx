import React from "react";
import { Link } from "react-router-dom";
import LegalLinkRow from "../legal/LegalLinkRow";
import usePublicPageHead from "../../shared/seo/publicPageHead";
import HelpPage from "./HelpPage";

// SUPPORT-1: /help, for someone who is not signed in (often because they
// can't sign in). Same content, without the links that need an account.
export default function PublicHelpPage() {
  usePublicPageHead("/help");
  return (
    <div className="min-h-screen linen-bg" data-testid="public-help">
      <header className="border-b border-border bg-[#FBF6EF]/80 backdrop-blur">
        <div className="max-w-3xl mx-auto px-4 py-4 flex items-center justify-between gap-4">
          <Link to="/" className="font-heading font-semibold">
            Career Copilot
          </Link>
          <Link to="/login" className="link-under text-sm" data-testid="public-help-login">
            Sign in
          </Link>
        </div>
      </header>
      <main>
        <HelpPage signedIn={false} />
      </main>
      <footer className="max-w-3xl mx-auto">
        <LegalLinkRow testId="public-help-legal-row" />
      </footer>
    </div>
  );
}
