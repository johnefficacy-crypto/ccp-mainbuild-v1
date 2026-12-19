import React from "react";
import { Link } from "react-router-dom";
import LegalLayout, { Bullets, ContactEmail, Section } from "../../features/legal/LegalLayout";
import {
  LEGAL_PATHS,
  REFUND_MAX_MOCKS_STARTED,
  REFUND_PROCESSING,
  REFUND_WINDOW_DAYS,
  legalIdentity,
} from "../../features/legal/legalContent";

export default function RefundPolicy() {
  const id = legalIdentity();
  return (
    <LegalLayout title="Refund & Cancellation Policy" testId="legal-refund">
      <Section id="refunds" title="1. Pro refunds">
        <p data-testid="refund-rule">
          You get a <strong>full refund</strong> if you ask within <strong>{REFUND_WINDOW_DAYS} days of payment</strong>{" "}
          and you have started <strong>fewer than {REFUND_MAX_MOCKS_STARTED} mocks</strong> since that payment. After
          that, the payment is not refundable.
        </p>
      </Section>

      <Section id="how" title="2. How to ask for a refund">
        <p>
          Email <ContactEmail identity={id} /> with:
        </p>
        <Bullets
          items={[
            "the phone number you sign in with, and",
            "the Razorpay payment id from your payment receipt (it starts with “pay_”).",
          ]}
        />
        <p>
          Once approved, the refund goes back to your original payment method, usually within {REFUND_PROCESSING}.
          Your bank or UPI app may take a little longer to show it.
        </p>
      </Section>

      <Section id="cancel" title="3. Cancelling">
        <p>
          Pro does not renew automatically, so there is nothing to cancel: we never charge you again unless you buy
          again. Your access simply ends at the end of the period you paid for.
        </p>
      </Section>

      <Section id="other" title="4. Marketplace and mentor sessions">
        <p>Paid marketplace courses and paid mentor sessions are not currently offered, so no payment is taken for them.</p>
      </Section>

      <Section id="contact" title="5. Questions">
        <p>
          See the <Link to={LEGAL_PATHS.contact} className="link-under">Contact page</Link> or the{" "}
          <Link to={LEGAL_PATHS.terms} className="link-under">Terms of Service</Link>.
        </p>
      </Section>
    </LegalLayout>
  );
}
