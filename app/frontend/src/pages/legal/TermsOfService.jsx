import React from "react";
import { Link } from "react-router-dom";
import LegalLayout, { Bullets, ContactEmail, Section } from "../../features/legal/LegalLayout";
import { FREE_TRIAL_TERMS, LEGAL_PATHS, PRO_PLANS, TRADING_NAME, legalIdentity } from "../../features/legal/legalContent";

export default function TermsOfService() {
  const id = legalIdentity();
  return (
    <LegalLayout title="Terms of Service" testId="legal-terms">
      <Section id="parties" title="1. Who you are agreeing with">
        <p>
          These terms are an agreement between you and <strong data-testid="legal-name">{id.name}</strong>, an
          individual based in <span data-testid="legal-city">{id.city}</span>, India, trading as “{TRADING_NAME}”
          (“we”, “us”). Contact: <ContactEmail identity={id} />. By creating an account or using {TRADING_NAME} you
          accept these terms and our <Link to={LEGAL_PATHS.privacy} className="link-under">Privacy Policy</Link>.
        </p>
      </Section>

      <Section id="service" title="2. The service">
        <p>
          {TRADING_NAME} helps aspirants for Indian government jobs find recruitments they are eligible for, track
          deadlines, plan their study, practise with mocks and previous-year questions, and learn with a community.
        </p>
      </Section>

      <Section id="not-official" title="3. We are not a government body">
        <p data-testid="terms-not-affiliated">
          {TRADING_NAME} is <strong>not affiliated with any government body, recruiting agency or exam conducting
          authority</strong> (such as UPSC, SSC, IBPS, RBI or any State Public Service Commission). Eligibility
          results, exam dates, syllabi and other exam data are guidance only. <strong>Always verify against the
          official notification</strong> before you apply or pay any application fee. We are not responsible for an
          application you make or miss based on information shown here.
        </p>
      </Section>

      <Section id="account" title="4. Your account">
        <Bullets
          items={[
            "One account per person. Do not share it or let anyone else use it.",
            "Give accurate information — eligibility results are only as correct as the details you enter.",
            "You must be 18 or older, or have your parent’s or guardian’s consent.",
            "Keep your phone and sign-in methods secure; you are responsible for activity on your account.",
          ]}
        />
      </Section>

      <Section id="community" title="5. Community rules">
        <p>Be respectful and post only what you have the right to share. Do not post:</p>
        <Bullets
          items={[
            "abuse, harassment, hate speech or threats;",
            "leaked or copyrighted exam papers or paid material you do not own;",
            "rumours presented as official news, spam, or advertising;",
            "anyone’s personal data without their consent.",
          ]}
        />
        <p>
          We moderate the community and may remove content or suspend accounts that break these rules. To report
          content that infringes your copyright, use our{" "}
          <Link to="/copyright" className="link-under">copyright form</Link> or the{" "}
          <Link to="/dmca" className="link-under">DMCA page</Link>.
        </p>
      </Section>

      <Section id="pro" title="6. Pro subscription">
        <ul className="list-disc pl-5 space-y-1.5" data-testid="terms-pro-prices">
          {PRO_PLANS.map((p) => (
            <li key={p.days}>
              <strong>{p.price}</strong> for {p.label} of Pro access.
            </li>
          ))}
        </ul>
        <Bullets
          items={[
            "Each purchase is a one-time payment through Razorpay. There is no auto-renewal: we never charge you again unless you buy again.",
            "The period starts when your payment succeeds. If you buy while a Pro period is still running, the new period starts when the current one ends.",
            "No GST is charged as the seller is not registered under GST. The price shown is the full price you pay.",
            "Pro unlocks the paid study features described on the Pricing page at the time you buy. Eligibility checks, deadline tracking and the community stay free.",
          ]}
        />
        <div data-testid="terms-free-trial">
          <h3 className="font-semibold mt-4">Free trial</h3>
          <Bullets items={FREE_TRIAL_TERMS} />
        </div>
        <p>
          Refunds follow our <Link to={LEGAL_PATHS.refund} className="link-under">Refund &amp; Cancellation Policy</Link>.
        </p>
      </Section>

      <Section id="ip" title="7. Our content">
        <p>
          Questions, explanations, study plans and software on {TRADING_NAME} belong to us or our licensors. You may
          use them for your own preparation; do not copy, resell or republish them.
        </p>
      </Section>

      <Section id="liability" title="8. Limits on liability">
        <p>
          We provide the service “as is” and work to keep it accurate and available, but we do not guarantee that it
          is error-free or that you will clear any exam. To the extent the law allows, our total liability to you for
          any claim is limited to the amount you paid us in the 12 months before the claim, and we are not liable for
          indirect losses such as a missed application or exam.
        </p>
      </Section>

      <Section id="termination" title="9. Ending your account">
        <p>
          You can stop using {TRADING_NAME} at any time and ask us to delete your account (see the Privacy Policy).
          We may suspend or close an account that breaks these terms or the law.
        </p>
      </Section>

      <Section id="law" title="10. Governing law">
        <p>
          These terms are governed by the laws of India. Courts at <span data-testid="legal-city-courts">{id.city}</span>{" "}
          have exclusive jurisdiction over any dispute.
        </p>
      </Section>

      <Section id="changes" title="11. Changes">
        <p>
          We update the date at the top when these terms change. If a change is significant, we ask you to accept the
          new version in the app before you continue.
        </p>
      </Section>
    </LegalLayout>
  );
}
