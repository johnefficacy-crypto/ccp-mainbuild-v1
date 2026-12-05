-- Migration 323: ELIG-UI-AUDIT-FIX-1 — stop sharing aspirant_reservations columns.
--
-- Migration 322 let two columns carry two meanings each:
--   * sub_category: the central OBC sub-category (ncl / creamy_layer) AND, under
--     a state scheme (D20), the state reservation category (vj_a, nt_b, sebc …).
--     An OBC-NCL aspirant domiciled in a state-scheme state could keep only one.
--   * pwd_type: the PwBD status the profile form writes (none / orthopedic …)
--     AND the RPwD Act disability type (D23: a–e, B, LV, OL …).
--
-- This migration gives each second meaning its own column:
--   S1  add state_category and pwbd_disability_type, each CHECKed against the
--       ELIG-SCHEMA-2 vocabularies (category code pattern / _elig_pwbd_codes()).
--   S2  backfill them ONLY where the stored value is a state-category code /
--       a disability code, and restore sub_category / pwd_type for those rows:
--       sub_category -> NULL (a state category is never an OBC sub-category);
--       pwd_type -> the profile's own PwBD status when it has a non-code one,
--       else 'other' for a PwBD row, else NULL.
--   S3  column comments.
--   S4  self-check; raises (and rolls back) on any miss.
--
-- No policy or grant changes (SEC-FIX-1): FastAPI reads and writes these
-- columns on the service role; no client policy is added for them.

BEGIN;

-- ── S1. Columns ─────────────────────────────────────────────────────────────
alter table public.aspirant_reservations
  add column if not exists state_category text,
  add column if not exists pwbd_disability_type text;

alter table public.aspirant_reservations
  add constraint aspirant_reservations_state_category_check
    check (state_category is null
           or (state_category ~ '^[a-z][a-z0-9_]{0,23}$'
               and state_category not in ('ncl', 'creamy_layer'))),
  add constraint aspirant_reservations_pwbd_disability_type_check
    check (pwbd_disability_type is null
           or pwbd_disability_type = any(public._elig_pwbd_codes()));

-- ── S2. Backfill and restore ────────────────────────────────────────────────
update public.aspirant_reservations
   set state_category = sub_category,
       sub_category   = null
 where state_category is null
   and sub_category is not null
   and sub_category not in ('ncl', 'creamy_layer')
   and sub_category ~ '^[a-z][a-z0-9_]{0,23}$';

update public.aspirant_reservations r
   set pwbd_disability_type = r.pwd_type,
       pwd_type = case
         when p.pwbd_status is not null and btrim(p.pwbd_status) <> ''
              and not (p.pwbd_status = any(public._elig_pwbd_codes()))
           then p.pwbd_status
         when coalesce(r.is_pwd, false) then 'other'
         else null
       end
  from public.profiles p
 where p.id = r.user_id
   and r.pwbd_disability_type is null
   and r.pwd_type = any(public._elig_pwbd_codes());

-- A row whose profile is missing keeps the same treatment without the status.
update public.aspirant_reservations
   set pwbd_disability_type = pwd_type,
       pwd_type = case when coalesce(is_pwd, false) then 'other' else null end
 where pwbd_disability_type is null
   and pwd_type = any(public._elig_pwbd_codes());

-- ── S3. Comments ────────────────────────────────────────────────────────────
comment on column public.aspirant_reservations.sub_category is
  'Central OBC sub-category only: ncl / creamy_layer (ELIG-UI-1). The state reservation '
  'category lives in state_category (migration 323).';
comment on column public.aspirant_reservations.pwd_type is
  'PwBD status as chosen on the profile (none / orthopedic / visual / …). The RPwD Act '
  'disability type lives in pwbd_disability_type (migration 323).';
comment on column public.aspirant_reservations.state_category is
  'ELIG-SCHEMA-2 D20. The aspirant''s category under a state reservation scheme '
  '(vj_a, nt_b, sebc, open …). Read only when the cycle''s category_scheme is that state''s.';
comment on column public.aspirant_reservations.pwbd_disability_type is
  'ELIG-SCHEMA-2 D23. RPwD Act disability category (a–e) or sub-code (B, LV, D, HH, OA, OL, '
  'OAL, BL, CP, LC, DW, AAV, ASD(M), SLD, MI, MD).';

-- ── S4. Self-check ──────────────────────────────────────────────────────────
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM public.aspirant_reservations
              WHERE sub_category IS NOT NULL AND sub_category NOT IN ('ncl', 'creamy_layer')
                AND sub_category ~ '^[a-z][a-z0-9_]{0,23}$') THEN
    RAISE EXCEPTION 'migration 323: a state category is still stored in sub_category';
  END IF;
  IF EXISTS (SELECT 1 FROM public.aspirant_reservations
              WHERE pwd_type = any(public._elig_pwbd_codes())) THEN
    RAISE EXCEPTION 'migration 323: a disability code is still stored in pwd_type';
  END IF;
END $$;

COMMIT;
