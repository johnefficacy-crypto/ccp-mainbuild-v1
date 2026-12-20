import React, { useState } from "react";
import usePublicPageHead from "../shared/seo/publicPageHead";
import { Link, useSearchParams } from "react-router-dom";
import { Compass } from "lucide-react";
import { LEGAL_EMAIL } from "../shared/config/env";
import { LISTING_TYPES, LISTING_TYPE_FILTER_LABELS, LISTING_TYPE_LABELS } from "../features/marketplace/directPay";
import Cta from "../shared/cta/Cta";

// CTA-1: the public page for people who want to list on Career Copilot
// (LIST-1, option A). Listings are admin-curated: "Apply to list" only opens
// an email to the operator. There is no form and nothing is stored here.

const WHO = [
  { title: "Note-makers", body: "You write clear notes or summaries for a government exam." },
  { title: "Mentors", body: "You teach a subject or coach aspirants through lectures or sessions." },
  { title: "Coaching institutes and course creators", body: "You run courses, test series or other study products." },
];

const HOW = [
  "We review your item and, if it fits, list it.",
  "Buyers pay you directly, through your own payment link or UPI ID.",
  "Career Copilot doesn't collect or hold the money. Access and refunds are between you and the buyer.",
  "There is no listing fee for now.",
  "You must own what you list, or be licensed to sell it.",
];

const TYPE_BLURB = {
  notes: "Your own notes, summaries or question banks for an exam.",
  mentor_lecture: "Lectures or sessions you teach, recorded or live.",
  product: "Courses, test series and other study products.",
};

export function applicationSubject(type) {
  return `Seller application — ${LISTING_TYPE_LABELS[type]}`;
}

export function applicationBody(type) {
  return [
    "Hello Career Copilot team,",
    "",
    `I would like to list on Career Copilot (${LISTING_TYPE_LABELS[type]}).`,
    "",
    "Name:",
    "Phone:",
    "What I sell:",
    "Price:",
    "Sample link:",
    "My payment link or UPI ID:",
    "",
  ].join("\n");
}

export function applicationHref(email, type) {
  const q = `subject=${encodeURIComponent(applicationSubject(type))}&body=${encodeURIComponent(applicationBody(type))}`;
  return `mailto:${email}?${q}`;
}

export default function Sell() {
  const [params] = useSearchParams();
  const preset = params.get("type");
  const [type, setType] = useState(LISTING_TYPES.includes(preset) ? preset : "notes");
  usePublicPageHead("/sell");

  return (
    <div className="min-h-screen linen-bg" data-testid="sell-page">
      <header className="border-b border-border bg-[#FBF6EF]/80 backdrop-blur">
        <div className="max-w-3xl mx-auto px-5 py-4 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2 shrink-0">
            <span className="h-8 w-8 rounded-full bg-clay-500 grid place-items-center">
              <Compass className="h-3.5 w-3.5 text-white" aria-hidden="true" />
            </span>
            <span className="font-heading font-semibold">Career Copilot</span>
          </Link>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-5 py-8 md:py-12 space-y-10 text-[15px] leading-relaxed">
        <section>
          <h1 className="font-heading text-3xl md:text-4xl font-semibold tracking-tight">Teach or sell on Career Copilot</h1>
          <p className="mt-3 text-muted-foreground">
            Aspirants come here to find their exams and prepare for them. If you make notes, teach, or run a course,
            you can list it next to their study plan.
          </p>
        </section>

        <section aria-labelledby="sell-who" className="space-y-3">
          <h2 id="sell-who" className="font-heading text-xl font-semibold">Who it is for</h2>
          <ul className="grid gap-3 sm:grid-cols-3">
            {WHO.map((w) => (
              <li key={w.title} className="rounded-xl border border-clay-200 bg-white/80 p-4">
                <div className="font-semibold">{w.title}</div>
                <p className="text-sm text-muted-foreground mt-1">{w.body}</p>
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="sell-how" className="space-y-3">
          <h2 id="sell-how" className="font-heading text-xl font-semibold">How it works</h2>
          <ol className="list-decimal pl-5 space-y-1.5" data-testid="sell-how">
            {HOW.map((h) => (
              <li key={h}>{h}</li>
            ))}
          </ol>
        </section>

        <section aria-labelledby="sell-apply" className="rounded-2xl border border-clay-200 bg-white p-6 space-y-4">
          <h2 id="sell-apply" className="font-heading text-xl font-semibold">What you can list</h2>
          <fieldset>
            <legend className="text-sm text-muted-foreground">Choose one to apply for:</legend>
            <div className="mt-3 grid gap-3 sm:grid-cols-3">
              {LISTING_TYPES.map((t) => (
                <label
                  key={t}
                  className={`cta rounded-xl border p-4 cursor-pointer flex gap-3 items-start ${
                    type === t ? "border-dusk-700 bg-[#F5EDE0]" : "border-clay-200 bg-white"
                  }`}
                  data-testid={`sell-type-${t}`}
                >
                  <input
                    type="radio"
                    name="listing-type"
                    value={t}
                    checked={type === t}
                    onChange={() => setType(t)}
                    className="mt-1"
                  />
                  <span>
                    <span className="font-semibold block">{LISTING_TYPE_FILTER_LABELS[t]}</span>
                    <span className="text-sm text-muted-foreground">{TYPE_BLURB[t]}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          {LEGAL_EMAIL ? (
            <div className="space-y-2">
              <Cta href={applicationHref(LEGAL_EMAIL, type)} testId="sell-apply">
                Apply to list
              </Cta>
              <p className="text-xs text-muted-foreground">
                Opens an email to {LEGAL_EMAIL} asking for your name, phone, what you sell, the price, a sample link and
                your payment link or UPI ID.
              </p>
            </div>
          ) : (
            <p className="font-semibold" role="status" data-testid="sell-closed">
              Applications open soon
            </p>
          )}
        </section>
      </main>

      <footer className="border-t border-border">
        <div className="max-w-3xl mx-auto px-5 py-6 text-xs text-muted-foreground flex flex-wrap gap-x-4 gap-y-2">
          <Link to="/terms" className="link-under">Terms</Link>
          <Link to="/privacy" className="link-under">Privacy</Link>
          <Link to="/contact" className="link-under">Contact</Link>
          <span>© 2026 Career Copilot. Made for aspirants in India.</span>
        </div>
      </footer>
    </div>
  );
}
