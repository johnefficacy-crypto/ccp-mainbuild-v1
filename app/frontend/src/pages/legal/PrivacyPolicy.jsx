import React from "react";
import { Link } from "react-router-dom";
import LegalLayout, { Bullets, ContactEmail, Section } from "../../features/legal/LegalLayout";
import {
  DATA_WE_COLLECT,
  LEGAL_PATHS,
  PRIVACY_WHAT_CHANGED,
  PROCESSORS,
  RESPONSE_DAYS,
  RETENTION_ITEMS,
  RIGHTS_SELF_SERVICE,
  YOUR_DATA_PATH,
  TRADING_NAME,
  legalIdentity,
} from "../../features/legal/legalContent";

export default function PrivacyPolicy() {
  const id = legalIdentity();
  return (
    <LegalLayout title="Privacy Policy" testId="legal-privacy">
      <p className="text-sm rounded-lg border border-border bg-[#FBF6EF] px-4 py-3" data-testid="privacy-what-changed">
        <strong className="font-semibold">What changed:</strong> {PRIVACY_WHAT_CHANGED}
      </p>
      <Section id="who" title="1. Who we are">
        <p>
          {TRADING_NAME} is run by <strong data-testid="legal-name">{id.name}</strong>, an individual based in{" "}
          <span data-testid="legal-city">{id.city}</span>, India, trading as “{TRADING_NAME}”. We decide why and how
          your personal data is processed, so under India’s Digital Personal Data Protection Act, 2023 (DPDP Act) we
          are the Data Fiduciary. Contact: <ContactEmail identity={id} />.
        </p>
      </Section>

      <Section id="collect" title="2. What we collect and why">
        <p>We collect only what the service needs. For each item, this is what we use it for:</p>
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse" data-testid="privacy-data-table">
            <thead>
              <tr className="text-left border-b border-border">
                <th scope="col" className="py-2 pr-4 font-semibold">Data</th>
                <th scope="col" className="py-2 font-semibold">Used for</th>
              </tr>
            </thead>
            <tbody>
              {DATA_WE_COLLECT.map((row) => (
                <tr key={row.what} className="border-b border-border/60 align-top">
                  <td className="py-2 pr-4">{row.what}</td>
                  <td className="py-2">{row.why}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section id="sensitive" title="3. Sensitive details">
        <p>
          Date of birth, gender, category, PwBD status, ex-serviceman status, domicile, education and marks, work
          experience and exam attempts are used <strong>only to evaluate your eligibility</strong> for exams and
          posts. We do not use them for advertising, we do not sell them, and we do not show them to other learners.
        </p>
      </Section>

      <Section id="processors" title="4. Who processes your data for us">
        <p>
          We use these service providers (Data Processors). Each receives only what it needs for the purpose listed.
          We do not sell your data to anyone.
        </p>
        <ul className="space-y-2" data-testid="privacy-processors">
          {PROCESSORS.map((p) => (
            <li key={p.key} data-testid={`processor-${p.key}`}>
              <strong>{p.name}</strong> — {p.purpose}. <span className="text-muted-foreground">Location: {p.country}.</span>
            </li>
          ))}
        </ul>
        <p>Some providers store data outside India. We transfer data only to countries not restricted under the DPDP Act.</p>
      </Section>

      <Section id="retention" title="5. How long we keep it">
        <Bullets items={RETENTION_ITEMS} />
      </Section>

      <Section id="rights" title="6. Your rights">
        <p>Under the DPDP Act you can ask us to:</p>
        <Bullets
          items={[
            "give you a summary of the personal data we hold about you and how we use it (access);",
            "correct or complete inaccurate data (correction) — most profile fields you can also edit yourself in the app;",
            "erase your data (erasure), subject to the payment-record rule above;",
            "nominate someone to exercise these rights if you die or become unable to (nomination);",
            "resolve a complaint (grievance).",
          ]}
        />
        <p>{RIGHTS_SELF_SERVICE.intro}</p>
        <Bullets items={RIGHTS_SELF_SERVICE.items} />
        <p>
          <Link to={YOUR_DATA_PATH} className="link-under" data-testid="privacy-your-data-link">
            {RIGHTS_SELF_SERVICE.linkLabel}
          </Link>
        </p>
        <p>
          {RIGHTS_SELF_SERVICE.otherRequests} <ContactEmail identity={id} /> from the email on your account, or
          include the phone number you sign in with. We respond within {RESPONSE_DAYS} days. If you are not satisfied
          with our answer, you can complain to the Data Protection Board of India. Our Grievance Officer is listed on
          the <Link to={LEGAL_PATHS.contact} className="link-under">Contact page</Link>.
        </p>
      </Section>

      <Section id="children" title="7. Children">
        <p>
          You must be 18 or older to create an account yourself. If you are under 18, a parent or legal guardian
          must give verifiable consent before you use {TRADING_NAME}. We do not track or target advertising at
          children. If we learn that an account belongs to a child without that consent, we will suspend it and
          delete its data.
        </p>
      </Section>

      <Section id="cookies" title="8. Cookies and local storage">
        <p>
          We use your browser’s local storage only to keep you signed in and to remember in-progress steps (for
          example, an unfinished sign-up). We do not use advertising or tracking cookies.
        </p>
      </Section>

      <Section id="security" title="9. Security">
        <p>
          Data travels over HTTPS. Access to your records is restricted to your own account, and administrators
          access them only to run, support and secure the service.
        </p>
      </Section>

      <Section id="changes" title="10. Changes to this policy">
        <p>
          When we change this policy we update the date at the top. If a change affects how we use your data, we
          will ask you to accept the new version in the app before you continue.
        </p>
      </Section>
    </LegalLayout>
  );
}
