/**
 * LIST-1 — "Pay the seller directly" listings.
 *
 * Career Copilot never collects money for a third party: a priced note,
 * mentor lecture or marketplace product that an admin gave a seller payment
 * link shows that link instead of MONEY-1's "Coming soon" while
 * PAYMENTS_ENABLED is off. With payments on, nothing here renders a button.
 */
import React, { useState } from "react";
import PropTypes from "prop-types";
import { api } from "../../lib/api";
import { PAYMENTS_ENABLED } from "../../shared/config/env";

export const DIRECT_PAY_DISCLOSURE =
  "Payment goes directly to the seller. Career Copilot does not collect or hold this payment and cannot refund it. Contact the seller for access and refunds.";

export const LISTING_TYPES = ["notes", "mentor_lecture", "product"];

export const LISTING_TYPE_LABELS = {
  notes: "Notes",
  mentor_lecture: "Mentor lecture",
  product: "Marketplace product",
};

// Plural labels for the Marketplace filter chips.
export const LISTING_TYPE_FILTER_LABELS = {
  notes: "Notes",
  mentor_lecture: "Mentor lectures",
  product: "Marketplace products",
};

// Same rule as the courses_seller_payment_url_check constraint (migration 352)
// and app/payments/direct_pay.py SELLER_URL_RE.
const SELLER_URL_RE = /^(https:\/\/\S+|upi:\/\/pay\?\S+)$/;
const SELLER_URL_MAX = 2048;

export function isValidSellerUrl(url) {
  return typeof url === "string" && url.length <= SELLER_URL_MAX && SELLER_URL_RE.test(url);
}

/** True when this item should show the seller's own payment link. */
export function isDirectPay(item, paymentsEnabled = PAYMENTS_ENABLED) {
  if (paymentsEnabled || !item) return false;
  const price = Number(item.price ?? item.price_inr ?? 0);
  return price > 0 && isValidSellerUrl(item.seller_payment_url);
}

export function isUpiUrl(url) {
  return typeof url === "string" && url.startsWith("upi://");
}

/** The payee VPA (``pa=``) of a ``upi://pay?…`` link, or "". */
export function upiIdFrom(url) {
  if (!isUpiUrl(url)) return "";
  const query = url.slice(url.indexOf("?") + 1);
  try {
    return new URLSearchParams(query).get("pa") || "";
  } catch {
    return "";
  }
}

export function isMobileDevice() {
  if (typeof navigator === "undefined") return false;
  if (navigator.userAgentData && typeof navigator.userAgentData.mobile === "boolean") {
    return navigator.userAgentData.mobile;
  }
  return /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent || "");
}

// The outbound call is recorded before the tab opens, but the browser only
// lets a click open a tab for a short while, so we never wait longer than this.
const OUTBOUND_WAIT_MS = 900;

async function recordOutbound(listingId, fallbackUrl) {
  const call = api
    .post(`/api/marketplace/listings/courses/${encodeURIComponent(listingId)}/outbound`, {})
    .then((res) => (isValidSellerUrl(res?.url) ? res.url : fallbackUrl))
    .catch(() => fallbackUrl);
  const timeout = new Promise((resolve) => setTimeout(() => resolve(fallbackUrl), OUTBOUND_WAIT_MS));
  return Promise.race([call, timeout]);
}

export function ListingTypeBadge({ type, className = "" }) {
  const label = LISTING_TYPE_LABELS[type];
  if (!label) return null;
  return (
    <span
      className={`inline-flex items-center rounded-full border border-[#D9C7A7] bg-[#FBF8F2] px-2 py-0.5 text-[10.5px] font-semibold text-clay-800 ${className}`}
      data-testid={`listing-type-${type}`}
    >
      {label}
    </span>
  );
}

ListingTypeBadge.propTypes = {
  type: PropTypes.string,
  className: PropTypes.string,
};

/**
 * "Pay seller directly ↗" with the disclosure and "Sold by …" underneath.
 * https links open in a new tab (noopener, noreferrer). A upi:// link opens
 * in the same tab on a phone; on a desktop the UPI ID is shown instead.
 */
export function DirectPayButton({ listingId, sellerName, sellerPaymentUrl, compact = false, testId = "direct-pay-btn", isMobile = isMobileDevice }) {
  const [busy, setBusy] = useState(false);
  const [upiShown, setUpiShown] = useState(false);
  const upi = isUpiUrl(sellerPaymentUrl);
  const upiId = upiIdFrom(sellerPaymentUrl);
  const hintId = `${testId}-disclosure`;

  const onClick = async (event) => {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    try {
      const url = await recordOutbound(listingId, sellerPaymentUrl);
      if (upi) {
        if (isMobile()) window.location.href = url;
        else setUpiShown(true);
      } else {
        window.open(url, "_blank", "noopener,noreferrer");
      }
    } finally {
      setBusy(false);
    }
  };

  const buttonClass = compact
    ? "inline-flex items-center justify-center rounded-md bg-field-ink px-2.5 py-1 text-[11.5px] font-semibold text-white hover:opacity-90"
    : "btn btn-primary w-full mt-4 inline-flex justify-center";

  return (
    <div className={compact ? "w-full" : ""} data-testid={`${testId}-block`}>
      <a
        href={sellerPaymentUrl}
        target={upi ? undefined : "_blank"}
        rel="noopener noreferrer"
        onClick={onClick}
        aria-describedby={hintId}
        aria-busy={busy || undefined}
        className={buttonClass}
        data-testid={testId}
      >
        Pay seller directly <span aria-hidden="true">↗</span>
      </a>
      {upi && upiShown ? (
        <div className="mt-2 rounded-md border border-[#D9C7A7] bg-[#FBF8F2] px-3 py-2 text-xs" data-testid={`${testId}-upi`}>
          Pay with any UPI app to{" "}
          <span className="font-mono font-semibold select-all" data-testid={`${testId}-upi-id`}>{upiId}</span>
        </div>
      ) : null}
      {sellerName ? (
        <div className="mt-2 text-xs font-medium" data-testid={`${testId}-sold-by`}>
          Sold by {sellerName}
        </div>
      ) : null}
      <p id={hintId} className="mt-1 text-[11px] leading-snug text-muted-foreground" data-testid={`${testId}-disclosure`}>
        {DIRECT_PAY_DISCLOSURE}
      </p>
    </div>
  );
}

DirectPayButton.propTypes = {
  listingId: PropTypes.string.isRequired,
  sellerName: PropTypes.string,
  sellerPaymentUrl: PropTypes.string.isRequired,
  compact: PropTypes.bool,
  testId: PropTypes.string,
  isMobile: PropTypes.func,
};
