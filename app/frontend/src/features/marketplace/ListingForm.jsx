/**
 * MARKET-ADMIN-1 — the one admin form that creates and edits a marketplace
 * listing: notes, a mentor lecture, a product (course or test series) or a
 * book sold elsewhere. Backed by POST / PUT /api/admin/marketplace/courses,
 * which re-validates everything here and audits the write.
 */
import React, { useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { api, getApiErrorMessage } from "../../lib/api";
import useExamOptions from "../../shared/hooks/useExamOptions";
import { isValidSellerUrl } from "./directPay";
import { SELLER_RIGHTS_CONFIRMATION } from "./SellerListingEditor";

export const LISTING_KINDS = [
  { id: "notes", label: "Notes", listing_type: "notes" },
  { id: "mentor_lecture", label: "Mentor lecture", listing_type: "mentor_lecture" },
  { id: "product", label: "Product (course or test series)", listing_type: "product" },
  { id: "book", label: "Book (sold on another site)", listing_type: "product" },
];

const EXTERNAL = "affiliate_external";
const LANGUAGES = ["Hindi", "English", "Hinglish", "Marathi", "Bengali", "Tamil", "Telugu"];
const HTTPS_RE = /^https:\/\/\S+$/;

export function isHttpsUrl(value) {
  return typeof value === "string" && value.length <= 2048 && HTTPS_RE.test(value);
}

export function kindOf(course) {
  if (!course) return "notes";
  if (course.delivery_model === EXTERNAL) return "book";
  return ["notes", "mentor_lecture", "product"].includes(course.listing_type) ? course.listing_type : "product";
}

function initial(course) {
  const c = course || {};
  return {
    kind: kindOf(course),
    title: c.title || "",
    short_description: c.short_description || "",
    description: c.description || "",
    exam_tags: Array.isArray(c.exam_tags) ? c.exam_tags : [],
    price: c.price_inr != null ? String(c.price_inr) : "",
    original_price: c.original_price_inr != null ? String(c.original_price_inr) : "",
    language: c.language || "Hindi",
    thumbnail_url: c.thumbnail_url || "",
    preview_url: c.preview_video_url || "",
    seller_name: c.seller_name || "",
    seller_url: c.seller_payment_url || "",
    instructor_id: c.instructor_id || "",
    external_url: c.external_product_url || "",
    is_affiliate: Boolean(c.is_affiliate),
    affiliate_disclosure: c.affiliate_disclosure || "",
    confirmed: false,
  };
}

/** Field → message for everything wrong with the form. Empty when it can be saved. */
export function validateListing(v) {
  const errors = {};
  const book = v.kind === "book";
  const price = v.price.trim() === "" ? 0 : Number(v.price);
  if (v.title.trim().length < 2) errors.title = "Give the listing a title.";
  if (!Number.isInteger(price) || price < 0) errors.price = "Price must be a whole number of rupees, 0 or more.";
  if (v.original_price.trim() !== "") {
    const original = Number(v.original_price);
    if (!Number.isInteger(original) || original < 0) errors.original_price = "Original price must be a whole number of rupees.";
    else if (!errors.price && original < price) errors.original_price = "Original price cannot be lower than the price.";
  }
  if (v.thumbnail_url.trim() && !isHttpsUrl(v.thumbnail_url.trim())) errors.thumbnail_url = "Thumbnail link must start with https://";
  if (v.preview_url.trim() && !isHttpsUrl(v.preview_url.trim())) errors.preview_url = "Preview link must start with https://";
  const sellerUrl = v.seller_url.trim();
  if (sellerUrl && !isValidSellerUrl(sellerUrl)) errors.seller_url = "Seller payment link must start with https:// or upi://pay?";
  if (book) {
    if (!isHttpsUrl(v.external_url.trim())) errors.external_url = "Add the book's link. It must start with https://";
    if (v.is_affiliate && !v.affiliate_disclosure.trim()) errors.affiliate_disclosure = "Say how we are paid for this link.";
  } else {
    if (!errors.price && price > 0) {
      if (!v.seller_name.trim()) errors.seller_name = "A paid listing needs the seller's name.";
      if (!sellerUrl) errors.seller_url = "A paid listing needs the seller's payment link or UPI link.";
    }
    if (v.seller_name.trim().length > 120) errors.seller_name = "Seller name must be 120 characters or fewer.";
    if (!v.confirmed) errors.confirmed = "Confirm the seller's rights before saving.";
  }
  if (book && (v.seller_name.trim() || sellerUrl) && !v.confirmed) errors.confirmed = "Confirm the seller's rights before saving.";
  return errors;
}

/** The request body for POST (create) or PUT (edit). */
export function listingPayload(v, { editing }) {
  const book = v.kind === "book";
  const kind = LISTING_KINDS.find((k) => k.id === v.kind) || LISTING_KINDS[0];
  const text = (s) => s.trim();
  const body = {
    title: text(v.title),
    listing_type: kind.listing_type,
    short_description: text(v.short_description),
    description: text(v.description),
    exam_tags: v.exam_tags,
    price_inr: v.price.trim() === "" ? 0 : Number(v.price),
    language: v.language,
    thumbnail_url: text(v.thumbnail_url),
    preview_video_url: text(v.preview_url),
    seller_name: text(v.seller_name),
    seller_payment_url: text(v.seller_url),
    seller_rights_confirmed: v.confirmed,
    instructor_id: v.instructor_id,
    delivery_model: book ? EXTERNAL : "platform_course",
    external_product_url: book ? text(v.external_url) : "",
    is_affiliate: book ? v.is_affiliate : false,
    affiliate_disclosure: book && v.is_affiliate ? text(v.affiliate_disclosure) : "",
  };
  if (v.original_price.trim() !== "") body.original_price_inr = Number(v.original_price);
  else if (editing) body.original_price_inr = 0; // 0 clears it
  if (editing) return body;
  // On create, leave out what is empty; the API fills the defaults.
  return Object.fromEntries(Object.entries(body).filter(([, value]) => value !== ""));
}

const input = "rounded-md border border-border bg-white px-2 py-1.5 text-sm";

function Field({ id, label, error, hint, children }) {
  return (
    <div className="grid gap-1">
      <label htmlFor={id} className="text-xs font-semibold">{label}</label>
      {children}
      {error ? <span id={`${id}-error`} role="alert" className="text-xs text-rose-700" data-testid={`${id}-error`}>{error}</span> : null}
      {!error && hint ? <span className="text-xs text-muted-foreground">{hint}</span> : null}
    </div>
  );
}

Field.propTypes = {
  id: PropTypes.string.isRequired,
  label: PropTypes.string.isRequired,
  error: PropTypes.string,
  hint: PropTypes.string,
  children: PropTypes.node.isRequired,
};

export default function ListingForm({ course, onSaved, onCancel }) {
  const editing = Boolean(course?.id);
  const [v, setV] = useState(() => initial(course));
  const [submitted, setSubmitted] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [providers, setProviders] = useState([]);
  const [examQuery, setExamQuery] = useState("");
  const exams = useExamOptions();

  useEffect(() => {
    let cancelled = false;
    api.get("/api/admin/marketplace/providers")
      .then((d) => { if (!cancelled) setProviders(Array.isArray(d?.items) ? d.items : []); })
      .catch(() => {});
    return () => { cancelled = true; };
  }, []);

  const set = (key) => (event) => {
    const value = event.target.type === "checkbox" ? event.target.checked : event.target.value;
    setV((prev) => ({ ...prev, [key]: value }));
  };
  const errors = useMemo(() => validateListing(v), [v]);
  const show = (key) => (submitted ? errors[key] : undefined);
  const book = v.kind === "book";
  const aria = (key) => ({ "aria-invalid": show(key) ? true : undefined, "aria-describedby": show(key) ? `lf-${key}-error` : undefined });

  const examNames = useMemo(() => Object.fromEntries(exams.map((e) => [e.value, e.name])), [exams]);
  const visibleExams = useMemo(() => {
    const q = examQuery.trim().toLowerCase();
    return exams.filter((e) => !q || e.name.toLowerCase().includes(q) || e.value.includes(q)).slice(0, 40);
  }, [exams, examQuery]);
  const toggleExam = (slug) => setV((prev) => ({
    ...prev,
    exam_tags: prev.exam_tags.includes(slug) ? prev.exam_tags.filter((t) => t !== slug) : [...prev.exam_tags, slug],
  }));

  const save = async (event) => {
    event.preventDefault();
    setSubmitted(true);
    if (Object.keys(errors).length || busy) return;
    setBusy(true);
    setError("");
    try {
      const body = listingPayload(v, { editing });
      const res = editing
        ? await api.put(`/api/admin/marketplace/courses/${course.id}`, body)
        : await api.post("/api/admin/marketplace/courses", body);
      onSaved(res?.course || { ...(course || {}), ...body });
    } catch (e) {
      setError(getApiErrorMessage(e) || "Could not save the listing");
    } finally {
      setBusy(false);
    }
  };

  const heading = editing ? "Edit listing" : "New listing";
  return (
    <form
      onSubmit={save}
      noValidate
      aria-labelledby="lf-heading"
      className="grid gap-4 rounded-xl border border-[#D9C7A7] bg-[#FBF8F2] p-4"
      data-testid="listing-form"
    >
      <div>
        <h2 id="lf-heading" className="font-heading text-xl font-semibold">{heading}</h2>
        <p className="text-xs text-muted-foreground">
          Saved as a draft. Learners see it only after you publish it. Buyers pay the seller directly; Career Copilot takes no payment.
        </p>
      </div>

      <div className="grid gap-3 md:grid-cols-2">
        <Field id="lf-kind" label="Type">
          <select id="lf-kind" value={v.kind} onChange={set("kind")} className={input} data-testid="lf-kind">
            {LISTING_KINDS.map((k) => <option key={k.id} value={k.id}>{k.label}</option>)}
          </select>
        </Field>
        <Field id="lf-language" label="Language">
          <select id="lf-language" value={v.language} onChange={set("language")} className={input} data-testid="lf-language">
            {[...new Set([v.language, ...LANGUAGES])].map((l) => <option key={l} value={l}>{l}</option>)}
          </select>
        </Field>
      </div>

      <Field id="lf-title" label="Title" error={show("title")}>
        <input id="lf-title" type="text" value={v.title} onChange={set("title")} maxLength={200} required className={input} data-testid="lf-title" {...aria("title")} />
      </Field>
      <Field id="lf-short" label="Short description" hint="One or two lines shown on the card.">
        <input id="lf-short" type="text" value={v.short_description} onChange={set("short_description")} maxLength={300} className={input} data-testid="lf-short" />
      </Field>
      <Field id="lf-description" label="Full description">
        <textarea id="lf-description" value={v.description} onChange={set("description")} rows={4} className={input} data-testid="lf-description" />
      </Field>

      <fieldset className="grid gap-2">
        <legend className="text-xs font-semibold">Exams this is for</legend>
        {v.exam_tags.length ? (
          <ul className="flex flex-wrap gap-1.5" data-testid="lf-exam-selected">
            {v.exam_tags.map((slug) => (
              <li key={slug}>
                <button type="button" onClick={() => toggleExam(slug)} className="rounded-full border border-[#D9C7A7] bg-white px-2 py-0.5 text-xs" aria-label={`Remove ${examNames[slug] || slug}`} data-testid={`lf-exam-chip-${slug}`}>
                  {examNames[slug] || slug} <span aria-hidden="true">×</span>
                </button>
              </li>
            ))}
          </ul>
        ) : <span className="text-xs text-muted-foreground">None selected.</span>}
        <label htmlFor="lf-exam-search" className="sr-only">Search exams</label>
        <input id="lf-exam-search" type="search" value={examQuery} onChange={(e) => setExamQuery(e.target.value)} placeholder="Search exams" className={input} data-testid="lf-exam-search" />
        <div className="max-h-36 overflow-auto rounded-md border border-border bg-white p-2 grid gap-1 sm:grid-cols-2" data-testid="lf-exam-list">
          {visibleExams.map((e) => (
            <label key={e.value} className="flex items-center gap-2 text-xs">
              <input type="checkbox" checked={v.exam_tags.includes(e.value)} onChange={() => toggleExam(e.value)} data-testid={`lf-exam-${e.value}`} />
              {e.name}
            </label>
          ))}
          {!visibleExams.length ? <span className="text-xs text-muted-foreground">No exam matches.</span> : null}
        </div>
      </fieldset>

      <div className="grid gap-3 md:grid-cols-2">
        <Field id="lf-price" label="Price (₹)" error={show("price")} hint="0 means free.">
          <input id="lf-price" type="number" min="0" step="1" inputMode="numeric" value={v.price} onChange={set("price")} className={input} data-testid="lf-price" {...aria("price")} />
        </Field>
        <Field id="lf-original_price" label="Original price (₹)" error={show("original_price")} hint="Optional. Shown struck through.">
          <input id="lf-original_price" type="number" min="0" step="1" inputMode="numeric" value={v.original_price} onChange={set("original_price")} className={input} data-testid="lf-original-price" {...aria("original_price")} />
        </Field>
        <Field id="lf-thumbnail_url" label="Thumbnail link" error={show("thumbnail_url")}>
          <input id="lf-thumbnail_url" type="url" value={v.thumbnail_url} onChange={set("thumbnail_url")} placeholder="https://…" className={input} data-testid="lf-thumbnail" {...aria("thumbnail_url")} />
        </Field>
        <Field id="lf-preview_url" label="Preview or sample link" error={show("preview_url")}>
          <input id="lf-preview_url" type="url" value={v.preview_url} onChange={set("preview_url")} placeholder="https://…" className={input} data-testid="lf-preview" {...aria("preview_url")} />
        </Field>
      </div>

      {book ? (
        <div className="grid gap-3 rounded-lg border border-border bg-white/70 p-3" data-testid="lf-book-fields">
          <Field id="lf-external_url" label="Where the book is sold" error={show("external_url")} hint="Learners are sent to this page to buy.">
            <input id="lf-external_url" type="url" value={v.external_url} onChange={set("external_url")} placeholder="https://…" className={input} data-testid="lf-external-url" {...aria("external_url")} />
          </Field>
          <label className="flex items-start gap-2 text-xs">
            <input type="checkbox" checked={v.is_affiliate} onChange={set("is_affiliate")} className="mt-0.5" data-testid="lf-affiliate" />
            <span>We earn a commission on this link (affiliate)</span>
          </label>
          {v.is_affiliate ? (
            <Field id="lf-affiliate_disclosure" label="Affiliate disclosure shown to learners" error={show("affiliate_disclosure")}>
              <input id="lf-affiliate_disclosure" type="text" value={v.affiliate_disclosure} onChange={set("affiliate_disclosure")} maxLength={300} className={input} data-testid="lf-disclosure" {...aria("affiliate_disclosure")} />
            </Field>
          ) : null}
        </div>
      ) : null}

      <div className="grid gap-3 md:grid-cols-2">
        <Field id="lf-seller_name" label="Seller name" error={show("seller_name")}>
          <input id="lf-seller_name" type="text" value={v.seller_name} onChange={set("seller_name")} maxLength={200} className={input} data-testid="lf-seller-name" {...aria("seller_name")} />
        </Field>
        <Field id="lf-seller_url" label="Seller payment link or UPI link" error={show("seller_url")} hint="The seller's own Razorpay, Instamojo or UPI link.">
          <input id="lf-seller_url" type="text" inputMode="url" value={v.seller_url} onChange={set("seller_url")} placeholder="https://… or upi://pay?pa=…" className={`${input} font-mono text-xs`} data-testid="lf-seller-url" {...aria("seller_url")} />
        </Field>
      </div>

      <Field id="lf-instructor" label="Instructor (optional)" hint="Pick from mentors and sellers. Add one in the Mentors & sellers tab.">
        <select id="lf-instructor" value={v.instructor_id} onChange={set("instructor_id")} className={input} data-testid="lf-instructor">
          <option value="">No instructor</option>
          {providers.map((p) => <option key={p.id} value={p.id}>{p.full_name || p.email || p.id}</option>)}
          {v.instructor_id && !providers.some((p) => p.id === v.instructor_id) ? <option value={v.instructor_id}>Current instructor</option> : null}
        </select>
      </Field>

      <div className="grid gap-1">
        <label className="flex items-start gap-2 text-xs">
          <input type="checkbox" checked={v.confirmed} onChange={set("confirmed")} required={!book} className="mt-0.5" data-testid="lf-confirm" {...aria("confirmed")} />
          <span>{SELLER_RIGHTS_CONFIRMATION}{book ? " (needed only if you name a seller)" : ""}</span>
        </label>
        {show("confirmed") ? <span id="lf-confirmed-error" role="alert" className="text-xs text-rose-700" data-testid="lf-confirmed-error">{errors.confirmed}</span> : null}
      </div>

      {error ? <div role="alert" className="text-xs text-rose-700" data-testid="lf-error">{error}</div> : null}
      <div className="flex gap-2">
        <button type="submit" className="btn btn-primary text-xs" disabled={busy} data-testid="lf-save">
          {busy ? "Saving…" : editing ? "Save changes" : "Save as draft"}
        </button>
        <button type="button" className="btn btn-ghost text-xs" onClick={onCancel} data-testid="lf-cancel">Cancel</button>
      </div>
    </form>
  );
}

ListingForm.propTypes = {
  course: PropTypes.shape({ id: PropTypes.string }),
  onSaved: PropTypes.func.isRequired,
  onCancel: PropTypes.func.isRequired,
};
