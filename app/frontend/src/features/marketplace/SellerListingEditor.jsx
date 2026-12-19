/**
 * LIST-1 — admin editor for a course's "pay the seller directly" listing.
 * Admin-curated only: the backend (PUT /api/admin/marketplace/courses/{id})
 * re-validates every field, requires the rights confirmation and audits it.
 */
import React, { useState } from "react";
import PropTypes from "prop-types";
import { api, getApiErrorMessage } from "../../lib/api";
import { LISTING_TYPES, LISTING_TYPE_LABELS, isValidSellerUrl } from "./directPay";

export const SELLER_RIGHTS_CONFIRMATION = "Seller confirmed they own or are licensed to sell this content";
const URL_RULE = "Seller payment link must start with https:// or upi://pay?";

export default function SellerListingEditor({ course, onSaved, onCancel }) {
  const [listingType, setListingType] = useState(course.listing_type || "");
  const [sellerName, setSellerName] = useState(course.seller_name || "");
  const [sellerUrl, setSellerUrl] = useState(course.seller_payment_url || "");
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const id = course.id;
  const url = sellerUrl.trim();
  const name = sellerName.trim();
  const urlInvalid = url !== "" && !isValidSellerUrl(url);
  const nameInvalid = name.length > 120;
  const needsConfirmation = url !== "" || name !== "";
  const canSave = !busy && !urlInvalid && !nameInvalid && (!needsConfirmation || confirmed);

  const save = async (event) => {
    event.preventDefault();
    if (!canSave) return;
    setBusy(true);
    setError("");
    try {
      const res = await api.put(`/api/admin/marketplace/courses/${id}`, {
        listing_type: listingType,
        seller_name: name,
        seller_payment_url: url,
        seller_rights_confirmed: confirmed,
      });
      onSaved(res?.course || { ...course, listing_type: listingType || null, seller_name: name || null, seller_payment_url: url || null });
    } catch (e) {
      setError(getApiErrorMessage(e) || "Could not save the seller listing");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={save} className="mt-3 grid gap-3 rounded-lg border border-border bg-[#FBF8F2] p-3 text-sm" data-testid={`seller-editor-${id}`} noValidate>
      <label className="grid gap-1">
        <span className="text-xs font-semibold">Listing type</span>
        <select
          value={listingType}
          onChange={(e) => setListingType(e.target.value)}
          className="rounded-md border border-border bg-white px-2 py-1.5"
          data-testid={`seller-type-${id}`}
        >
          <option value="">Not set</option>
          {LISTING_TYPES.map((t) => (
            <option key={t} value={t}>{LISTING_TYPE_LABELS[t]}</option>
          ))}
        </select>
      </label>
      <label className="grid gap-1">
        <span className="text-xs font-semibold">Seller name</span>
        <input
          type="text"
          value={sellerName}
          onChange={(e) => setSellerName(e.target.value)}
          maxLength={200}
          aria-invalid={nameInvalid || undefined}
          className="rounded-md border border-border bg-white px-2 py-1.5"
          data-testid={`seller-name-${id}`}
        />
        {nameInvalid ? <span className="text-xs text-rose-700">Seller name must be 120 characters or fewer.</span> : null}
      </label>
      <label className="grid gap-1">
        <span className="text-xs font-semibold">Seller payment link</span>
        <input
          type="text"
          inputMode="url"
          value={sellerUrl}
          onChange={(e) => setSellerUrl(e.target.value)}
          placeholder="https://… or upi://pay?pa=…"
          aria-invalid={urlInvalid || undefined}
          aria-describedby={`seller-url-hint-${id}`}
          className="rounded-md border border-border bg-white px-2 py-1.5 font-mono text-xs"
          data-testid={`seller-url-${id}`}
        />
        <span id={`seller-url-hint-${id}`} className={`text-xs ${urlInvalid ? "text-rose-700" : "text-muted-foreground"}`} data-testid={`seller-url-hint-${id}`}>
          {urlInvalid ? URL_RULE : "The seller's own Razorpay, Instamojo or UPI link. Leave empty to remove it."}
        </span>
      </label>
      <label className="flex items-start gap-2">
        <input
          type="checkbox"
          checked={confirmed}
          onChange={(e) => setConfirmed(e.target.checked)}
          required={needsConfirmation}
          className="mt-0.5"
          data-testid={`seller-confirm-${id}`}
        />
        <span className="text-xs">{SELLER_RIGHTS_CONFIRMATION}</span>
      </label>
      {error ? <div role="alert" className="text-xs text-rose-700" data-testid={`seller-error-${id}`}>{error}</div> : null}
      <div className="flex gap-2">
        <button type="submit" className="btn btn-primary text-xs" disabled={!canSave} data-testid={`seller-save-${id}`}>
          {busy ? "Saving…" : "Save seller listing"}
        </button>
        <button type="button" className="btn btn-ghost text-xs" onClick={onCancel} data-testid={`seller-cancel-${id}`}>
          Cancel
        </button>
      </div>
    </form>
  );
}

SellerListingEditor.propTypes = {
  course: PropTypes.shape({
    id: PropTypes.string.isRequired,
    listing_type: PropTypes.string,
    seller_name: PropTypes.string,
    seller_payment_url: PropTypes.string,
  }).isRequired,
  onSaved: PropTypes.func.isRequired,
  onCancel: PropTypes.func.isRequired,
};
