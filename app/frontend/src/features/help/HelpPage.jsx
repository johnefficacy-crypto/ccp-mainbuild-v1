import React, { useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { Link, useLocation } from "react-router-dom";
import { ChevronDown, Mail, MessageCircle, Search } from "lucide-react";
import { APP_VERSION, LEGAL_EMAIL, SUBSCRIPTIONS_ENABLED, SUPPORT_WHATSAPP } from "../../shared/config/env";
import useProPlans from "../../shared/billing/useProPlans";
import { LEGAL_PATHS } from "../legal/version";
import { FAQ_GROUPS, SUPPORT_REPLY_LINE, SUPPORT_TOPICS } from "./faqContent";
import { safeFrom, supportMailto, whatsappUrl } from "./supportLinks";
import useFaqSearch, { answerParagraphs, visibleGroups } from "./useFaqSearch";

function FaqItem({ item, ctx, open, onToggle }) {
  const panelId = `faq-panel-${item.id}`;
  const buttonId = `faq-button-${item.id}`;
  return (
    <div className="border-b border-border last:border-b-0" data-testid={`faq-item-${item.id}`}>
      <h3 className="m-0">
        <button
          type="button"
          id={buttonId}
          aria-expanded={open}
          aria-controls={panelId}
          onClick={onToggle}
          className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left text-sm font-medium hover:bg-clay-100/50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-clay-500"
          data-testid={`faq-question-${item.id}`}
        >
          <span>{item.q}</span>
          <ChevronDown className={`h-4 w-4 shrink-0 transition-transform ${open ? "rotate-180" : ""}`} aria-hidden="true" />
        </button>
      </h3>
      {open ? (
        <div id={panelId} role="region" aria-labelledby={buttonId} className="px-4 pb-4 text-sm text-muted-foreground space-y-2" data-testid={`faq-answer-${item.id}`}>
          {answerParagraphs(item, ctx).map((paragraph) => (
            <p key={paragraph}>{paragraph}</p>
          ))}
          {item.links.length > 0 ? (
            <p className="flex flex-wrap gap-x-4 gap-y-1">
              {item.links.map((link) => (
                <Link key={link.to} to={link.to} className="link-under text-foreground">
                  {link.label}
                </Link>
              ))}
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

FaqItem.propTypes = {
  item: PropTypes.shape({
    id: PropTypes.string.isRequired,
    q: PropTypes.string.isRequired,
    links: PropTypes.arrayOf(PropTypes.shape({ label: PropTypes.string, to: PropTypes.string })).isRequired,
  }).isRequired,
  ctx: PropTypes.shape({ prices: PropTypes.arrayOf(PropTypes.object) }).isRequired,
  open: PropTypes.bool.isRequired,
  onToggle: PropTypes.func.isRequired,
};

// SUPPORT-1: Help & support. One component for /app/help (signed in) and
// /help (public): the public page drops the links that need an account.
export default function HelpPage({ signedIn }) {
  const location = useLocation();
  const from = safeFrom(location.state?.from);
  const [query, setQuery] = useState("");
  const [topic, setTopic] = useState(SUPPORT_TOPICS[SUPPORT_TOPICS.length - 1]);
  const [openId, setOpenId] = useState(null);
  const { plans } = useProPlans(SUBSCRIPTIONS_ENABLED);

  const ctx = useMemo(() => ({ prices: plans }), [plans]);
  const groups = useMemo(
    () => visibleGroups(FAQ_GROUPS, { subscriptions: SUBSCRIPTIONS_ENABLED, signedIn }),
    [signedIn],
  );
  const shown = useFaqSearch(groups, query, ctx);
  const count = shown.reduce((n, group) => n + group.items.length, 0);

  // "/help#otp" opens on that group (the OTP screen links here).
  useEffect(() => {
    const id = location.hash.replace("#", "");
    if (!id) return;
    const group = groups.find((g) => g.id === id);
    if (!group) return;
    setOpenId(group.items[0].id);
    document.getElementById(`faq-group-${id}`)?.scrollIntoView?.({ block: "start" });
  }, [location.hash, groups]);

  const mailto = supportMailto({ email: LEGAL_EMAIL, topic, version: APP_VERSION, from });
  const whatsapp = whatsappUrl(SUPPORT_WHATSAPP);

  return (
    <div className="max-w-3xl mx-auto px-4 py-6 space-y-6" data-testid="help-page">
      <header>
        <h1 className="font-heading text-2xl font-semibold">Help &amp; support</h1>
        <p className="mt-1 text-sm text-muted-foreground">Answers to common problems, and how to reach us.</p>
      </header>

      <section aria-labelledby="help-faq-title" className="space-y-4">
        <h2 id="help-faq-title" className="font-heading text-lg font-semibold">
          Common questions
        </h2>
        <div className="relative">
          <label htmlFor="help-search" className="sr-only">
            Search the questions
          </label>
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" aria-hidden="true" />
          <input
            id="help-search"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search, for example “code not received”"
            className="w-full rounded-xl border border-border bg-white/80 py-2.5 pl-9 pr-3 text-sm outline-none focus:border-clay-400"
            data-testid="help-search"
          />
        </div>
        <p className="sr-only" role="status" data-testid="help-search-count">
          {query ? `${count} ${count === 1 ? "question" : "questions"} found` : ""}
        </p>
        {shown.length === 0 ? (
          <p className="text-sm text-muted-foreground" data-testid="help-no-results">
            No question matches that. Try other words, or write to us below.
          </p>
        ) : (
          shown.map((group) => (
            <div key={group.id} id={`faq-group-${group.id}`} data-testid={`faq-group-${group.id}`} className="scroll-mt-20">
              <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-widest text-clay-700">{group.title}</div>
              <div className="rounded-xl border border-border bg-white/50">
                {group.items.map((item) => (
                  <FaqItem
                    key={item.id}
                    item={item}
                    ctx={ctx}
                    open={openId === item.id}
                    onToggle={() => setOpenId((current) => (current === item.id ? null : item.id))}
                  />
                ))}
              </div>
            </div>
          ))
        )}
      </section>

      <section aria-labelledby="help-contact-title" className="rounded-xl border border-border bg-white/50 p-4 space-y-3" data-testid="help-contact">
        <h2 id="help-contact-title" className="font-heading text-lg font-semibold">
          Still stuck? Write to us
        </h2>
        <div>
          <label htmlFor="help-topic" className="block text-sm font-medium">
            What is it about?
          </label>
          <select
            id="help-topic"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            className="mt-1 w-full max-w-xs rounded-lg border border-border bg-white px-3 py-2 text-sm"
            data-testid="help-topic"
          >
            {SUPPORT_TOPICS.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-wrap gap-2">
          {mailto ? (
            <a href={mailto} className="btn btn-primary" data-testid="help-email">
              <Mail className="h-4 w-4" aria-hidden="true" /> Email support
            </a>
          ) : (
            <Link to={LEGAL_PATHS.contact} className="btn btn-primary" data-testid="help-contact-page">
              Contact details
            </Link>
          )}
          {whatsapp ? (
            <a href={whatsapp} target="_blank" rel="noopener noreferrer" className="btn btn-ghost" data-testid="help-whatsapp">
              <MessageCircle className="h-4 w-4" aria-hidden="true" /> WhatsApp us
            </a>
          ) : null}
        </div>
        <p className="text-sm text-muted-foreground" data-testid="help-reply-line">
          {SUPPORT_REPLY_LINE}
        </p>
        {mailto ? (
          <p className="text-xs text-muted-foreground">
            The email opens with the app version and the page you came from filled in, so we can find the problem
            faster. Nothing else about you is added.
          </p>
        ) : null}
      </section>
    </div>
  );
}

HelpPage.propTypes = { signedIn: PropTypes.bool };
HelpPage.defaultProps = { signedIn: true };
