import React from "react";
import LegalLayout, { ContactEmail, Section } from "../../features/legal/LegalLayout";
import { RESPONSE_DAYS, TRADING_NAME, legalIdentity } from "../../features/legal/legalContent";

export default function Contact() {
  const id = legalIdentity();
  return (
    <LegalLayout title="Contact & Grievance Officer" testId="legal-contact">
      <Section id="grievance" title="Grievance Officer">
        <p>Grievance Officer under the IT Rules, 2021 and DPDP Act, 2023.</p>
        <dl className="grid grid-cols-[auto,1fr] gap-x-6 gap-y-2" data-testid="contact-details">
          <dt className="text-muted-foreground">Name</dt>
          <dd data-testid="legal-name">{id.name}</dd>
          <dt className="text-muted-foreground">Email</dt>
          <dd>
            <ContactEmail identity={id} />
          </dd>
          <dt className="text-muted-foreground">City</dt>
          <dd data-testid="legal-city">{id.city}, India</dd>
        </dl>
        <p>
          Write to the Grievance Officer about how we handle your personal data, content on {TRADING_NAME}, or any
          complaint about the service. We acknowledge complaints promptly and resolve them within {RESPONSE_DAYS} days.
        </p>
      </Section>

      <Section id="support" title="Support">
        <p>
          For anything else — sign-in trouble, payments, refunds, or feedback — email <ContactEmail identity={id} />.
          Include the phone number you sign in with so we can find your account.
        </p>
      </Section>
    </LegalLayout>
  );
}
