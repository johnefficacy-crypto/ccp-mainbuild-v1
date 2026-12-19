-- INV-SELL-01 census — third-party selling: what exists today.
-- SELECT-only. Idempotent. No BEGIN/COMMIT. Run one block at a time in the
-- Supabase SQL editor; a block that errors (table/column absent) does not
-- affect the others — note the error text as the result for that block.

-- ── Block 1: courses by delivery model, status, paid vs free ────────────────
select
  delivery_model,
  status,
  (price_inr > 0)                               as is_paid,
  coalesce(is_affiliate, false)                 as is_affiliate,
  count(*)                                      as courses,
  count(*) filter (where instructor_id is null) as without_instructor,
  min(price_inr)                                as min_price_inr,
  max(price_inr)                                as max_price_inr
from public.courses
group by 1, 2, 3, 4
order by 1, 2, 3, 4;

-- ── Block 2: commission_pct and refund window actually stored ──────────────
select commission_pct, refund_window_days, count(*) as courses
from public.courses
group by 1, 2
order by 1, 2;

-- ── Block 3: providers / instructors / mentors (seller identity today) ─────
select
  count(*) filter (where is_instructor)                as instructors,
  count(*) filter (where is_mentor)                    as mentors,
  count(*) filter (where is_instructor and is_mentor)  as both_flags,
  count(*) filter (
    where is_instructor
      and exists (select 1 from public.courses c
                  where c.instructor_id = p.id and c.status = 'published')
  )                                                    as instructors_with_published_course,
  count(*) filter (
    where is_instructor
      and exists (select 1 from public.courses c
                  where c.instructor_id = p.id and c.status = 'published' and c.price_inr > 0)
  )                                                    as instructors_with_paid_published_course
from public.profiles p;

-- ── Block 4: mentor verification, KYC and payout-hold rows ─────────────────
select status, kyc_status, payout_hold,
       count(*)                                          as mentors,
       count(*) filter (where kyc_artifact_id is not null) as with_kyc_artifact
from public.mentor_verification
group by 1, 2, 3
order by 1, 2, 3;

-- ── Block 5: mentor_bookings by status and payment status ──────────────────
select
  status,
  payment_status,
  (mentor_id is not null)        as has_mentor_profile,
  (mentor_slug is not null)      as is_sample_catalogue_mentor,
  count(*)                       as bookings,
  coalesce(sum(price_inr), 0)    as price_inr_total,
  count(*) filter (where payment_id is not null) as with_payment_id,
  min(created_at)                as first_at,
  max(created_at)                as last_at
from public.mentor_bookings
group by 1, 2, 3, 4
order by 1, 2, 3, 4;

-- ── Block 6: marketplace orders by status ──────────────────────────────────
select
  status,
  (amount_inr > 0)             as is_paid_order,
  count(*)                     as orders,
  coalesce(sum(amount_inr), 0) as amount_inr_total,
  count(distinct user_id)      as buyers,
  count(distinct course_id)    as courses,
  min(created_at)              as first_at,
  max(created_at)              as last_at
from public.marketplace_orders
group by 1, 2
order by 1, 2;

-- ── Block 7: refunds by status ─────────────────────────────────────────────
select
  status,
  count(*)                                              as refunds,
  coalesce(sum(amount_inr), 0)                          as amount_inr_total,
  count(*) filter (where razorpay_refund_id is not null) as with_razorpay_refund_id,
  min(created_at)                                       as first_at,
  max(created_at)                                       as last_at
from public.marketplace_refunds
group by 1
order by 1;

-- ── Block 8: enrolments by status, paid vs free ────────────────────────────
select
  status,
  (amount_paid_inr > 0)             as is_paid,
  count(*)                          as enrollments,
  coalesce(sum(amount_paid_inr), 0) as amount_paid_inr_total
from public.enrollments
group by 1, 2
order by 1, 2;

-- ── Block 9: LIST-1 columns — do they exist, and on which tables? ──────────
select table_name, column_name, data_type
from information_schema.columns
where table_schema = 'public'
  and column_name in ('seller_payment_url', 'seller_name', 'listing_type')
order by table_name, column_name;

-- ── Block 10: LIST-1 listings with a seller link (courses) ─────────────────
-- Uses to_jsonb so the block runs whether or not the columns exist.
select
  coalesce(to_jsonb(c) ->> 'listing_type', '(no column / null)') as listing_type,
  c.status,
  count(*)                                                        as listings,
  count(*) filter (where nullif(to_jsonb(c) ->> 'seller_payment_url', '') is not null) as with_seller_payment_url,
  count(*) filter (where nullif(to_jsonb(c) ->> 'seller_name', '') is not null)        as with_seller_name
from public.courses c
group by 1, 2
order by 1, 2;

-- ── Block 11: LIST-1 listings with a seller link (community resources) ─────
select
  coalesce(to_jsonb(r) ->> 'listing_type', '(no column / null)') as listing_type,
  r.status,
  count(*)                                                        as listings,
  count(*) filter (where nullif(to_jsonb(r) ->> 'seller_payment_url', '') is not null) as with_seller_payment_url,
  count(*) filter (where nullif(to_jsonb(r) ->> 'seller_name', '') is not null)        as with_seller_name
from public.community_resources r
group by 1, 2
order by 1, 2;

-- ── Block 12: community resources by type and status ───────────────────────
select
  resource_type,
  status,
  source_trust,
  count(*)                       as resources,
  count(distinct contributed_by) as contributors
from public.community_resources
group by 1, 2, 3
order by 1, 2, 3;

-- ── Block 13: marketplace hosted assets and files (notes_pdf etc.) ─────────
select
  a.asset_type,
  a.status,
  a.copyright_risk_status,
  count(distinct a.id) as assets,
  count(f.id)          as files,
  count(distinct a.id) filter (where a.ownership_attestation_signed_at is not null) as assets_with_attestation
from public.marketplace_assets a
left join public.marketplace_asset_files f on f.asset_id = a.id
group by 1, 2, 3
order by 1, 2, 3;

-- ── Block 14: payout rows (table exists, expected empty) ───────────────────
select
  status,
  count(*)                     as payouts,
  coalesce(sum(amount_inr), 0) as amount_inr_total,
  count(*) filter (where razorpay_payout_id is not null) as with_razorpay_payout_id
from public.instructor_payouts
group by 1
order by 1;

-- ── Block 15: affiliate partners ───────────────────────────────────────────
select status, count(*) as partners
from public.affiliate_partners
group by 1
order by 1;

-- ── Block 16: lessons whose content is a raw storage URL (leak surface) ────
select
  l.type,
  count(*)                                             as lessons,
  count(*) filter (where l.content_url is not null)    as with_content_url,
  count(*) filter (
    where l.content_url ilike '%/storage/v1/object/%'
       or l.content_url ilike '%supabase.co/storage/%'
  )                                                    as with_supabase_storage_url,
  count(*) filter (where l.is_free_preview)            as free_preview
from public.lessons l
group by 1
order by 1;

-- ── Block 17: any other table whose name suggests payouts/sellers/invoices ─
select table_name
from information_schema.tables
where table_schema = 'public'
  and table_name ~* '(payout|seller|commission|invoice|transfer|linked_account|settlement|tcs|tds|kyc)'
order by table_name;
