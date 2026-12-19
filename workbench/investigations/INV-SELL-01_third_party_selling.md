# INV-SELL-01 — Third-party selling with in-app checkout (option B): current state and plan

Read-only investigation. Base: local `origin/main` at `ce6951e` (MONEY-1, PR 1428). No fetch was done (task rule: no network), so anything merged after `ce6951e` is not reflected.
Every finding is marked **VERIFIED** (read at the cited `path:line`) or **INFERRED**. Paths are relative to `app/` unless they start with `workbench/`.
Every tax statement below is a requirement to design for, **to confirm with CA**; none is a legal or tax conclusion.

## Summary (10 lines)

1. Only one of the three sellable types has a working paid flow: marketplace **courses** (order → Razorpay → verify/webhook → enrolment → admin-approved refund). It is behind `PAYMENTS_ENABLED`, which is off.
2. **Notes for sale do not exist as a product.** There are three unrelated things: private `personal_notes`, link-only `community_resources` of type `notes`, and an admin-only `marketplace_assets` shell (`notes_pdf`) with no buyer delivery.
3. **Mentor lectures have two half-flows.** The DB-backed one books a *course row* as a "session" and stops at `pending_payment` with no payment step; the paid one runs against a hard-coded sample `MENTORS` list. Neither has scheduling, a meeting link, attendance or a refund.
4. **The platform is the only payee everywhere.** One Razorpay account, one key pair, checkout name "Career Copilot", no transfer, no split, no linked account.
5. Seller-side scaffolding exists but is dead: `courses.commission_pct` (default 20) is stored and never read; `instructor_payouts` has no reader or writer; `mentor_verification.payout_hold` is a flag nothing consults.
6. A seller is a `profiles` row flagged `is_instructor` (courses) or `is_mentor` (mentor capability) — set by admins only. There is no seller entity, no PAN/GSTIN/bank data, no KYC document store (`kyc_artifact_id` is a free-text field).
7. **LIST-1 fields (`seller_payment_url`, `seller_name`, `listing_type`) are NOT FOUND** at `ce6951e`, and `SUBSCRIPTIONS_ENABLED` is not in `gate.py` there (it is on the unmerged PLAN-GATE-1 branch). Two items of the "known code" list need this correction.
8. Refunds today are full-amount, admin-approved, course-only; there is no partial refund, no chargeback/dispute handling, and the marketplace webhook ignores refund events.
9. Option B needs roughly 14 build items (gap table below); 9 of them are blocked until business + GST registration, 5 can be built now behind the flag.
10. Recommended shape: Razorpay Route split at order time with transfers placed on hold, a single `sale` ledger across the three types, admin-curated sellers first, recorded/async products before live sessions, and per-listing switch from LIST-1 link to in-app checkout.

**STOP gates:** none hit. P0 clean, HEAD = `origin/main` = `ce6951e`. P1: payouts *are* mentioned in migrations (see Q3), but nothing uses them.

---

## P1 — tables and migrations touching money

| Table / column | Migration | Used by code? |
|---|---|---|
| `courses.price_inr`, `original_price_inr`, `commission_pct`, `instructor_id`, `status` | `supabase/migrations/013_marketplace_runtime_schema.sql:9-27` | price yes; `commission_pct` written by admin form only |
| `enrollments` (`amount_paid_inr`, `razorpay_order_id`, `razorpay_payment_id`, status active/completed/refunded) | `013:65-75`, `013:196-201` | yes |
| `instructor_payouts` (`amount_inr`, status pending/processing/paid/failed, `period_start/end`, `razorpay_payout_id`) | `013:87-96`, `013:216-221`, RLS `013:476-483` | **no reader or writer** |
| `marketplace_orders`, `marketplace_refunds`, `courses.refund_window_days`, `is_affiliate`, `affiliate_disclosure` | `107_marketplace_orders.sql:4-60` | yes |
| `affiliate_partners`, `courses.delivery_model`, `affiliate_partner_id`, `external_product_url` | `112_marketplace_delivery_split.sql:15-58` | admin validation only |
| `marketplace_assets`, `marketplace_asset_files`, `marketplace_infringing_hashes` | `115_marketplace_assets_schema.sql:28-130` | admin shell only |
| `mentor_bookings` (+ `price_inr`, `payment_id`, `payment_status`, `razorpay_order_id`) | `019_accountability_telemetry_schema.sql:70`, `099_mentor_bookings_commercial.sql`, `195_security_rls_hardening.sql:424-430` | yes |
| `mentor_verification` (`status`, `kyc_status`, `kyc_artifact_id`, `payout_hold`, `payout_hold_reason`) | `105_community_governance.sql:53-66` | admin only |
| `community_resources`, votes, reports | `088_community_resources_runtime.sql:5-48`, `156_resource_extension.sql:20-34` | yes (no price) |
| `profiles.is_instructor`, `profiles.is_mentor` | `011_verified_domain_gap_p1.sql:81`, `134_rbac_unification.sql:50` | yes |

Searches: `grep -l -i -E "order|payout|commission|refund|settle|instructor|provider|linked_account|transfer|route"` over `supabase/migrations/*.sql` (146 files match, mostly noise on `order`/`provider`); narrowed with `payout|commission|linked_account|razorpay_transfer|settle` → only 011, 013, 105, 115 are real hits. **NOT FOUND in any migration:** `linked_account`, Route `transfer`, `tcs`, `tds`, `gstin`, `invoice`, bank/IFSC/PAN columns, a seller/payee table.

---

## Q1 — Inventory

### Marketplace products (courses)
- **Tables** — VERIFIED: `courses`, `course_sections`, `lessons`, `enrollments`, `lesson_progress`, `marketplace_orders`, `marketplace_refunds` (`supabase/migrations/013…:9-96`, `107…:4-48`).
- **Create path** — VERIFIED admin only: `POST /api/admin/marketplace/courses` (`backend/app/api/admin_marketplace.py:192-214`), publish `:260`, archive `:270`. RLS allows an instructor to manage their own course rows (`013:338-342`) but there is no instructor-facing API or UI — INFERRED from the route list of `marketplace.py` and `admin_marketplace.py`.
- **Price fields** — VERIFIED: `price_inr`, `original_price_inr` (`013:15-16`); whole INR, no tax component.
- **Order / payment rows** — VERIFIED: `marketplace_orders` (status created/paid/failed/refunded/cancelled, `razorpay_order_id`, `razorpay_payment_id`, `107:4-19`); one open order per user+course (`107:21-23`).
- **Access** — VERIFIED: `enrollments.status='active'` (`backend/app/api/marketplace.py:362-387`); lesson read requires it unless `is_free_preview` (`marketplace.py:860-869`).
- **Refund path** — VERIFIED: learner request inside `refund_window_days` (`marketplace.py:694-771`) → admin approve calls Razorpay full refund and flips order + enrolment (`admin_marketplace.py:321-411`) or deny (`:414-438`).
- **Seller / payee field** — VERIFIED: `courses.instructor_id → profiles` (`013:10`, `013:110-111`), shown as "provider" by name only (`marketplace.py:51-58`). `commission_pct` exists (`013:26`) and is only a form field (`admin_marketplace.py:147`, `:169`).

### Mentor lectures
- **Tables** — VERIFIED: `mentor_bookings` (`019:70`, widened by `099`), `mentor_verification` (`105:53`). There is **no mentor session/offer table**.
- **Create path** — VERIFIED: a DB "mentor session" is a *published course row* re-presented (`backend/app/api/community_runtime.py:808-840`), so it is admin-created. The legacy flow reads a hard-coded list `MENTORS` (`backend/app/api/placeholders.py:29`, imported at `accountability.py:29`).
- **Price fields** — VERIFIED: `courses.price_inr` for the DB flow (`community_runtime.py:832`); `price_per_hour` × rounded hours from the sample list for the legacy flow (`accountability.py:74-80`); stored on the booking as `mentor_bookings.price_inr` (`099`).
- **Order / payment rows** — VERIFIED: no order table. Legacy flow creates a Razorpay order (`accountability.py:102-136`) and stores `payment_id`, `razorpay_order_id`, `payment_status='captured'`, `status='awaiting_mentor'` on the booking after server-side order fetch (`accountability.py:139-238`). DB flow inserts `pending_payment` and returns — there is no step that ever takes the payment (`community_runtime.py:853-880`).
- **Access** — VERIFIED: the booking row itself; no link, slot table or attendance.
- **Refund path** — VERIFIED: none. Cancel only sets `status='cancelled'` (`accountability.py:259-291`, `community_runtime.py:892-900`); a captured payment is not refunded.
- **Seller / payee field** — VERIFIED: `mentor_bookings.mentor_id → profiles` (nullable) or `mentor_slug` for sample mentors (`099`). Sample mentors have no profile, so no payee at all.

### Notes
- **Tables** — VERIFIED, three unrelated stores:
  - `personal_notes` — private, owner-only, no price (`supabase/migrations/090_personal_notes.sql:5-30`, `backend/app/api/notes.py:84-195`).
  - `community_resources` with `resource_type='notes'` — a **link** (`source_url`), not a file; learner-contributed, moderated (`088:5-27`, `community_runtime.py:1132-1166`).
  - `marketplace_assets` with `asset_type='notes_pdf'` attached to a course — admin-only review shell (`115:28-60`, `admin_marketplace.py:695-1008`).
  - Also `library` (personal uploads with signed URLs, owner-only) — `backend/app/api/library.py:228-460`; not sellable.
- **Create path** — VERIFIED: learner for `community_resources` (`community_runtime.py:1132`); admin for `marketplace_assets` (`admin_marketplace.py:724`).
- **Price fields** — NOT FOUND on `community_resources` or `marketplace_assets`. An asset inherits the price of its parent course (INFERRED from `marketplace_assets.course_id`, `115:30`).
- **Order / payment rows** — none of their own.
- **Access** — VERIFIED: `community_resources` approved rows are public links (`088:70`); `marketplace_asset_files` has **no buyer read path** ("no buyer access, no signed URLs", `115:20-22`; only `admin_marketplace.py` references these tables).
- **Refund path** — none.
- **Seller field** — VERIFIED: `community_resources.contributed_by` (`088:15`); assets have none beyond the course's `instructor_id`.

---

## Q2 — Money flow today (paid course, flag on)

```
Learner (ResourceDetail.jsx)                Backend                                   Razorpay (ONE platform account)
────────────────────────────                ───────                                   ───────────────────────────────
click Buy ───────────────────────────────▶  POST /api/marketplace/resources/{id}/order
                                            marketplace.py:406  price>0 → require_payments_enabled (:414)
                                            razorpay_client.create_order(price)  ───▶ order (notes: user_id, course_id, kind)
                                            insert marketplace_orders 'created' (:493)        [HOOK A: add Route transfers here]
◀── key_id, razorpay_order_id ──────────────  _order_response (:521)
Razorpay Checkout, name "Career Copilot"
(frontend/src/pages/ResourceDetail.jsx:64-69) ─────────────────────────────────────▶ payment captured to platform balance
POST …/verify (sig) ─────────────────────▶  marketplace.py:601 verify_signature
                                            _settle_paid_order (:548)                         [HOOK B: write sale ledger,
   (or) webhook payment.captured ────────▶  marketplace.py:635 → same settle                  commission, seller share,
                                            order 'paid' → enrollments 'active' (:362)         invoice, hold-until date]
                                            audit marketplace.order.paid (:588)
watch lessons ───────────────────────────▶  get_lesson (:860) needs active enrolment
request refund (≤ refund_window_days) ───▶  marketplace.py:694 → marketplace_refunds 'requested'
Admin approve ───────────────────────────▶  admin_marketplace.py:321
                                            razorpay_client.refund(payment, FULL amount) ───▶ refund from platform balance
                                            refund 'processed', order 'refunded',             [HOOK C: reverse transfer,
                                            enrolment 'refunded' (:378-389)                    credit note, ledger reversal]
                                            (no step)                                         [HOOK D: release held transfer
                                                                                               after window; payout statement]
```

Places that assume the platform is the seller (all VERIFIED):
- One key pair and one client for everything (`backend/app/payments/razorpay_client.py:1-7`, `:27`); `create_order` takes only amount/receipt/notes (`:43`) — no `transfers`, no `account`.
- Order notes carry `user_id`, `course_id`, `kind` and nothing about the seller (`marketplace.py:481-485`).
- Checkout shows the merchant as "Career Copilot" (`frontend/src/pages/ResourceDetail.jsx:69`).
- `_settle_paid_order` writes only order + enrolment + audit (`marketplace.py:548-598`); `commission_pct` is never read anywhere in `backend/app` (grep).
- `enrollments.amount_paid_inr` is the gross amount; no net/commission/tax split (`marketplace.py:373-380`).
- Admin KPIs report `gmv_inr` as a plain sum of paid orders (`admin_marketplace.py:489-516`).
- Refund is always the full order amount from the platform account (`admin_marketplace.py:335`, `razorpay_client.py:82-90`); no partial refund, no reversal.
- The marketplace webhook handles only `payment.captured` / `payment.failed` (`marketplace.py:670-673`): a refund or dispute raised in the Razorpay dashboard never reaches `marketplace_orders`. The subscription webhook does map refund events (`backend/app/api/payments.py:528-529`).
- Two webhook endpoints share one Razorpay account and silently ignore each other's orders (`marketplace.py:663-666`, `payments.py:492`).
- `refund-request` is not behind `require_payments_enabled` (`marketplace.py:694-695`) — harmless while no paid orders exist, but note it.

---

## Q3 — Sellers

- **Identity today** — VERIFIED: a `profiles` row.
  - `is_instructor` (`011:81`) is what the catalogue treats as a provider (`marketplace.py:176-204`, `admin_marketplace.py:450-476`). Set by admin via `PUT /api/admin/marketplace/providers/{id}` (`admin_marketplace.py:465`).
  - `is_mentor` (`134:50`) is the mentor capability surfaced as `capabilities.mentor` (`backend/app/api/auth.py:87-93`); mentor is explicitly not a role (`backend/app/core/auth.py:41`). Client writes to it are pinned by trigger (`195:105`).
  - The two flags are independent. `GET /community/mentors` lists `is_instructor` profiles, not `is_mentor` ones (`community_runtime.py:777-783`) — INFERRED mismatch.
  - There is **no providers table**; "provider" is a display name (`marketplace.py:53`). `affiliate_partners` (`112:15`) is for outbound affiliate links, not sellers.
- **KYC / bank data** — VERIFIED: only `mentor_verification.kyc_status` (unverified/submitted/verified/failed) and a free-text `kyc_artifact_id` (`105:56-59`), set by admin (`admin_community_governance.py:673-717`). **NOT FOUND:** PAN, GSTIN, bank account, IFSC, UPI, address, legal name, linked-account id (grep over migrations for `bank|ifsc|pan_|gstin|upi|linked_account`). Nothing covers course instructors at all.
- **Payout-hold** — VERIFIED: written by `POST /api/admin/mentors/{user_id}/payout-hold` (`admin_community_governance.py:760-791`), read only by the admin list/detail (`:584-606`) and the admin UI (`frontend/src/pages/admin/Mentors.jsx:89`, `:169`). No payment or payout code reads it, because no payout code exists.
- **Payout records** — VERIFIED: `instructor_payouts` exists (`013:87-96`) with RLS, zero references in `backend/app` or `frontend/src`. `GET /community/mentor-earnings` returns `"payouts": []` and requires `role in {mentor, admin, super_admin}` (`community_runtime.py:903-918`); since mentor is not a role, a mentor cannot reach it — INFERRED.
- **LIST-1 fields** — **NOT FOUND** at `ce6951e`: `grep -rn "seller_payment_url\|listing_type\|seller_name"` over `app/` (py, sql, js, jsx) returns nothing, and `git log --all --grep=LIST-1` finds no commit. Their relation to `instructor_id` / `contributed_by` cannot be stated from this checkout; census block 9 probes the live schema for them.

---

## Q4 — Delivery per type

### Notes
- File storage — VERIFIED: `marketplace_asset_files` stores `(storage_bucket, storage_path, sha256, mime)` as metadata only; nothing reads a bucket (`115:86-100`, `admin_marketplace.py:521-527`, `:947`).
- Access control — VERIFIED: table is service-role only (`115:184-185`); no buyer endpoint.
- Signed URLs — NOT FOUND for marketplace. The pattern exists elsewhere and can be copied: `backend/app/api/library.py:448`, `backend/app/api/exam_intelligence.py:1094`, `backend/app/study_os/stimulus_media.py:241`.
- Watermark / leak control — VERIFIED as intent only: `protection_policy` default `{allow_download:false, allow_print:false, watermark_required:true, max_downloads:3, max_views_per_day:50}` (`115:46-47`), `file_role='watermark'` (`115:90`), `marketplace_infringing_hashes` blocklist (`115:122`). No code enforces any of it; `suspended` / `dmca_removed` are unreachable (`115:20-22`).
- **Gaps:** seller upload, buyer viewer, per-buyer watermark, view/download counters, signed short-TTL URLs, takedown cascade, price on a standalone note.

### Mentor lectures
- Live — VERIFIED: `slot` is free text ("ISO datetime or human label until structured scheduling lands", `accountability.py:91`); list returns `"at": None`, `"duration": "60m"`, `"capacity": 50` as constants (`community_runtime.py:828-830`). **NOT FOUND:** availability, time-zone handling, meeting link, reminders, attendance, no-show handling (statuses `no_show`/`completed` exist in the check constraint, `099`, with no writer).
- Recorded — would reuse course lessons (below). No mentor upload path.
- **Gaps:** offer table, slot/availability, join link, completion confirmation (needed to release payout), reschedule/cancel policy with refund.

### Products (course player)
- VERIFIED: lesson types `video|pdf|text|quiz` (`013:191`); the player renders `lessons.content_url` directly in a `<video src>` or as an external link (`frontend/src/pages/CoursePlayer.jsx:134-142`); the API returns the raw `content_url` to any enrolled user (`marketplace.py:893`).
- VERIFIED: a view lists lessons pointing at Supabase Storage URLs (`112:104-116`) — i.e. the known risk that a raw URL is shareable.
- **Gaps:** hosted video with signed/tokenised playback, no raw URL in the response, asset↔lesson link, completion certificates not needed.

---

## Q5 — Gap table for option B

| # | Gap | What must be built | Effort | Blocked by registration |
|---|---|---|---|---|
| G1 | Seller entity and onboarding | `sellers` table (one per payee, links profile; type individual/business), legal name, address, PAN, GSTIN (optional), bank, consent to seller terms; replaces `is_instructor`/`is_mentor` as the payee key | M | N (schema) / Y (collecting live KYC) |
| G2 | Seller KYC | Document capture or Razorpay-hosted onboarding, status machine, admin review; reuse `mentor_verification` shape | M | Y |
| G3 | Route linked accounts | Create/track linked account per seller, activation status webhook, store `account_id` | M | Y (Route needs an activated business account) |
| G4 | Split at order | `create_order` with `transfers[]` (on hold), or transfer-after-capture; per-sale ledger row | M | Y |
| G5 | Commission config | Per type default + per seller/listing override, optional fixed fee, effective-dated; stop using dead `courses.commission_pct` or make it the override | S | N |
| G6 | Sale ledger | One `sales` table across course / note / mentor session: gross, commission, tax fields, seller net, hold-until, state | M | N |
| G7 | Payout hold and release | Scheduler job releasing held transfers after refund window + delivery confirmation; honours admin `payout_hold` | M | Y (live) / N (logic + tests) |
| G8 | Refunds, chargebacks, reversal | Partial refunds, transfer reversal, negative seller balance handling, dispute webhooks (`payment.dispute.*`), refund events on the marketplace webhook | L | Y |
| G9 | Mentor session product | Offer table, slots, booking↔payment, join link, completion, no-show, cancellation refund; retire sample `MENTORS` | L | N (free/LIST-1 mode) / Y (paid) |
| G10 | Notes product | Seller upload, moderation with copyright attestation, buyer viewer, watermark, signed URLs, limits, takedown | L | N (free/LIST-1 mode) / Y (paid) |
| G11 | GST invoices | Numbered tax invoice per sale and credit note per refund; commission invoice to seller; model-dependent (**to confirm with CA**) | M | Y |
| G12 | TCS and 194-O records | Per-sale tax-collected/deducted fields, monthly seller-wise report export, certificates (**to confirm with CA**: applicability, rates, thresholds, whether unregistered sellers may sell at all) | M | Y |
| G13 | Seller dashboard and statements | Sales, held/released/paid, refunds, downloadable statement; fix `mentor-earnings` role check | M | N (read model) |
| G14 | Admin reconciliation | Razorpay settlements/transfers vs ledger, mismatch queue, GMV → net revenue KPIs | M | Y |
| G15 | Disputes and moderation | Copyright complaints on notes (DMCA cascade already modelled in statuses), buyer disputes, seller suspension freezing payouts | M | N |
| G16 | LIST-1 → checkout switch | Per-listing `checkout_mode` (`external_link` / `in_app`), gated on seller KYC + linked account active + global flag | S | N (code) / Y (turning on) |
| G17 | Unify the two mentor flows and the two webhooks | One booking owner; one webhook router that dispatches by order kind | S | N |

---

## Q6 — Decision candidates for John

Each: options, **recommendation**, blast radius. Tax-dependent ones are flagged **CA**.

- **SELL-a — Payment model.** (1) Route split at order creation, transfers on hold; (2) collect in platform account, transfer after the hold; (3) collect then manual bank payouts. **Recommend (1)**: the seller share is earmarked at capture, reversal is a first-class API, and reconciliation is per payment. Blast radius: `razorpay_client.py`, order creation for all three types, new ledger, webhook. **CA**: whether split settlement changes who is the supplier.
- **SELL-b — Commission.** (1) one flat % for everything; (2) % per type with per-listing override; (3) % plus a fixed fee per sale. **Recommend (2)**, with an optional fixed platform fee only for mentor sessions (e.g. the ₹99-per-session idea) expressed as config, not code. Blast radius: commission table, ledger math, seller statement, pricing display.
- **SELL-c — Payout hold days.** (1) hold = refund window (7 days default, `107`); (2) refund window + 3 days buffer; (3) fixed 14 days. **Recommend (2)**; for mentor sessions count from session completion, not payment. Blast radius: release job, seller terms, statements.
- **SELL-d — Who issues the invoice. CA.** (1) seller is supplier: platform issues invoice on the seller's behalf + its own commission invoice to the seller; (2) platform is supplier (reseller): platform invoices the buyer, seller invoices the platform; (3) receipts only until volume justifies it. **Recommend (1) as the design default**, because it matches the e-commerce-operator framing in the brief — confirm with CA before SELL-9. Blast radius: invoice numbering, templates, TCS/194-O reporting, seller onboarding fields (GSTIN).
- **SELL-e — Refund owner per type.** (1) platform decides all refunds; (2) platform decides courses/notes, mentor decides sessions within policy; (3) seller decides, platform arbitrates. **Recommend (1) for launch** (already how courses work), with fixed rules: notes non-refundable after first view unless defective; sessions fully refundable until N hours before the slot and on mentor no-show. Blast radius: refund API per type, admin queue, seller balance going negative.
- **SELL-f — Seller onboarding.** (1) admin-curated invite only; (2) self-service application + admin approval; (3) open self-service. **Recommend (1) → (2)**: curated for the first sellers, then an application form. Blast radius: seller UI, moderation load, KYC volume.
- **SELL-g — Notes delivery and leak control.** (1) in-app viewer only, per-buyer watermark, no download; (2) watermarked PDF download with a download cap; (3) plain download. **Recommend (1)** — it is what `protection_policy`'s default already describes (`115:46-47`). Blast radius: viewer, storage bucket policy, signed URL service.
- **SELL-h — Mentor lectures: live or recorded first.** (1) recorded (reuse course lessons); (2) live 1:1 with an external meeting link pasted by the mentor; (3) live with integrated video. **Recommend (2) after (1)**: recorded needs almost nothing new; live with a pasted link avoids a video vendor. Blast radius: offer/slot tables, reminders, completion confirmation.
- **SELL-i — Migration from LIST-1.** (1) per-listing switch chosen by admin once the seller is KYC-complete; (2) big-bang switch by type; (3) keep both forever. **Recommend (1)**, with the external link removed from a listing the moment in-app checkout is on (no dual payment paths). Blast radius: listing model, listing card/detail UI, seller comms.
- **SELL-j — One sale ledger or per-type tables.** (1) single `sales` + `sale_transfers` across types; (2) extend `marketplace_orders` and add per-type tables. **Recommend (1)**; keep `marketplace_orders` as the course order and reference it. Blast radius: all settle paths, reports.
- **SELL-k — Seller eligibility. CA.** (1) GST-registered sellers only; (2) allow unregistered individuals under a threshold; (3) individuals only. **No recommendation until CA answers** — it decides whether student note-sellers are possible at all.
- **SELL-l — Dead scaffolding.** (1) reuse `instructor_payouts` / `commission_pct` / `mentor_verification`; (2) supersede with new seller-keyed tables and leave the old ones untouched. **Recommend (2)**, generalising `mentor_verification` into seller verification. Blast radius: new migrations only (landed ones are immutable).

---

## Q7 — Proposed PR sequence

Agent PRs (one concern each). "Reg" = needs business/GST registration before it can be **turned on**; all are built behind a new `SELLER_CHECKOUT_ENABLED` flag.

| Tag | Concern | Reg needed |
|---|---|---|
| SELL-1 | Seller entity + verification (generalise `mentor_verification`), admin screens, no payments | No |
| SELL-2 | Commission config (per type, override, fixed fee) + pure calculation module with tests | No |
| SELL-3 | Sale ledger (`sales`, `sale_transfers`), written from `_settle_paid_order` in shadow mode (platform keeps 100%) | No |
| SELL-4 | Webhook unification: one router by order kind; marketplace handles refund + dispute events | No |
| SELL-5 | Mentor session product: offers, slots, booking, join link, completion; retire sample `MENTORS`; free + LIST-1 link mode | No |
| SELL-6 | Notes product: seller upload, attestation, moderation, in-app watermarked viewer, signed URLs; free + LIST-1 link mode | No |
| SELL-7 | Course delivery hardening: no raw `content_url`, tokenised playback | No |
| SELL-8 | Route integration: linked-account create/sync, order with held transfers, transfer state in ledger | Yes |
| SELL-9 | Hold/release job + refund with transfer reversal + partial refunds + chargeback handling | Yes |
| SELL-10 | GST invoices and credit notes; commission invoice to seller (**CA**) | Yes |
| SELL-11 | TCS / 194-O per-sale fields and monthly exports (**CA**) | Yes |
| SELL-12 | Seller dashboard and statements | No (read model) |
| SELL-13 | Admin reconciliation and net-revenue KPIs | Yes |
| SELL-14 | Per-listing `checkout_mode` switch from LIST-1 link to in-app | Yes (to enable) |

Operator steps:

| Tag | Step | When |
|---|---|---|
| OPS-SELL-1 | Run `workbench/sql/INV-SELL-01_census.sql`; return results | Now |
| OPS-SELL-2 | Business + GST registration; CA answers on SELL-d, SELL-k, TCS, 194-O | Before SELL-8 |
| OPS-SELL-3 | Razorpay: business KYC, enable Route, webhook secret + events for transfers/refunds/disputes | Before SELL-8 |
| OPS-SELL-4 | Seller terms, refund policy per type, copyright/takedown policy (with LEGAL-1) | Before SELL-5/6 go public |
| OPS-SELL-5 | Apply migrations per PR; set `SELLER_CHECKOUT_ENABLED` and Route keys | Per PR |
| OPS-SELL-6 | Onboard first curated sellers; create linked accounts; pilot one listing per type | After SELL-9 |
| OPS-SELL-7 | Monthly: reconciliation sign-off, TCS/194-O filings from exports (**CA**) | After go-live |

---

## Corrections to the "known code" list

- `app/payments/gate.py` has `PAYMENTS_ENABLED` only at `ce6951e` (`backend/app/payments/gate.py:21-32`). `SUBSCRIPTIONS_ENABLED` is on the unmerged PLAN-GATE-1 branch (PR 1431).
- LIST-1 columns: NOT FOUND (see Q3).
- `marketplace.py` also owns the marketplace webhook (`:635`) and a mentor catalogue read (`:239-336`).
- `community_runtime.py` mentor "sessions" are course rows; the booking never reaches payment (`:853-880`).
- `admin_marketplace.py` also owns orders, refund approve/deny and KPIs (`:283-516`).
