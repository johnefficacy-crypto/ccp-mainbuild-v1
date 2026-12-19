-- 351_list_1_direct_pay.sql
-- LIST-1 — "Pay the seller directly" listings.
--
-- Career Copilot is run by an unregistered individual and never collects money
-- for third parties (Option A, locked 2026-12-19). A paid note, mentor lecture
-- or marketplace product instead shows the seller's own payment link; the
-- buyer pays the seller directly and the seller delivers access.
--
-- All three listing types live in public.courses (preflight P1):
--   * marketplace products and mentor lectures are already courses rows, and
--     nothing on the table tells them apart (mentor sessions are every
--     published course, app/backend/app/api/community_runtime.py:812);
--   * paid notes have no table: public.community_resources is the free,
--     contributed library with no price column (migration 088). The smallest
--     change is one more listing_type value on courses, not a new system.
--
-- Adds to public.courses (nullable, no default, no backfill):
--   listing_type        text  — 'notes' | 'mentor_lecture' | 'product'
--   seller_name         text  — shown to learners as "Sold by <name>"
--   seller_payment_url  text  — https://… or upi://pay?… only
--
-- Learners cannot write these columns. courses carries the RLS policy
-- "Instructor manages own courses" (migration 013), FOR ALL with
-- auth.uid() = instructor_id, so any signed-in user can INSERT or UPDATE a
-- row naming themselves as instructor through PostgREST. The BEFORE INSERT OR
-- UPDATE trigger tg_courses_protect_seller_columns therefore keeps the three
-- columns NULL on a non-service_role INSERT and pins them to OLD on a
-- non-service_role UPDATE, using the same service_role detection as
-- migration 195 and LEGAL-1-FIX1 (auth.role() OR the request.jwt.claims role).
-- It never raises, so other columns in the same statement still land. Admins
-- set the columns through FastAPI on the service role.
--
-- Adds public.listing_outbound_clicks: one row per "Pay seller directly"
-- click, for later seller reporting and fee decisions. No IP address, no user
-- agent. RLS on, no client policy: only the service role (FastAPI) reads or
-- writes it.
--
-- Idempotent: ADD COLUMN IF NOT EXISTS, DROP CONSTRAINT IF EXISTS before each
-- ADD CONSTRAINT, CREATE OR REPLACE FUNCTION, DROP TRIGGER IF EXISTS,
-- CREATE TABLE IF NOT EXISTS. Guarded on to_regclass() so a database without
-- public.courses is a correct no-op for the courses part.

BEGIN;

DO $$
BEGIN
  IF to_regclass('public.courses') IS NOT NULL THEN
    ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS listing_type text;
    ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS seller_name text;
    ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS seller_payment_url text;

    ALTER TABLE public.courses DROP CONSTRAINT IF EXISTS courses_listing_type_check;
    ALTER TABLE public.courses ADD CONSTRAINT courses_listing_type_check
      CHECK (listing_type IS NULL OR listing_type IN ('notes', 'mentor_lecture', 'product'));

    -- https://<non-space> or upi://pay?<non-space>; nothing else (no http://,
    -- no javascript:, no data:). Same rule as app/payments/direct_pay.py.
    ALTER TABLE public.courses DROP CONSTRAINT IF EXISTS courses_seller_payment_url_check;
    ALTER TABLE public.courses ADD CONSTRAINT courses_seller_payment_url_check
      CHECK (
        seller_payment_url IS NULL
        OR (
          char_length(seller_payment_url) <= 2048
          AND seller_payment_url ~ '^(https://[^[:space:]]+|upi://pay\?[^[:space:]]+)$'
        )
      );

    ALTER TABLE public.courses DROP CONSTRAINT IF EXISTS courses_seller_name_check;
    ALTER TABLE public.courses ADD CONSTRAINT courses_seller_name_check
      CHECK (seller_name IS NULL OR char_length(seller_name) BETWEEN 1 AND 120);

    COMMENT ON COLUMN public.courses.listing_type IS
      'LIST-1: notes | mentor_lecture | product. Set by admins through FastAPI only.';
    COMMENT ON COLUMN public.courses.seller_name IS
      'LIST-1: seller shown to learners as "Sold by". Set by admins through FastAPI only.';
    COMMENT ON COLUMN public.courses.seller_payment_url IS
      'LIST-1: seller''s own payment link (https:// or upi://pay?). Career Copilot never collects this payment. Set by admins through FastAPI only.';

    EXECUTE $ddl$
      CREATE OR REPLACE FUNCTION public.fn_courses_protect_seller_columns()
      RETURNS trigger
      LANGUAGE plpgsql
      SECURITY DEFINER
      SET search_path = public
      AS $fn$
      BEGIN
        -- service_role (the FastAPI backend) is trusted and may set these.
        -- Same detection as migration 195: auth.role() OR the raw JWT claim.
        IF coalesce(auth.role(), '') = 'service_role'
           OR coalesce(
                (current_setting('request.jwt.claims', true))::jsonb ->> 'role',
                ''
              ) = 'service_role' THEN
          RETURN NEW;
        END IF;
        -- Anyone else: a new row starts without seller data, and an update
        -- keeps the OLD values. Other columns in the statement still land.
        IF TG_OP = 'INSERT' THEN
          NEW.listing_type := NULL;
          NEW.seller_name := NULL;
          NEW.seller_payment_url := NULL;
        ELSE
          NEW.listing_type := OLD.listing_type;
          NEW.seller_name := OLD.seller_name;
          NEW.seller_payment_url := OLD.seller_payment_url;
        END IF;
        RETURN NEW;
      END
      $fn$
    $ddl$;

    COMMENT ON FUNCTION public.fn_courses_protect_seller_columns() IS
      'LIST-1 (migration 351): keeps courses.listing_type / seller_name / seller_payment_url out of reach of any non-service_role INSERT or UPDATE (NULL on insert, OLD on update). Does not raise.';

    DROP TRIGGER IF EXISTS tg_courses_protect_seller_columns ON public.courses;
    CREATE TRIGGER tg_courses_protect_seller_columns
      BEFORE INSERT OR UPDATE ON public.courses
      FOR EACH ROW EXECUTE FUNCTION public.fn_courses_protect_seller_columns();
  END IF;
END
$$;

CREATE TABLE IF NOT EXISTS public.listing_outbound_clicks (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_table text NOT NULL CHECK (listing_table IN ('courses')),
  listing_id    uuid NOT NULL,
  user_id       uuid NULL,
  clicked_at    timestamptz NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.listing_outbound_clicks IS
  'LIST-1: one row per "Pay seller directly" click (listing + optional user + time). No IP, no user agent. Written and read by FastAPI on the service role only.';

CREATE INDEX IF NOT EXISTS idx_listing_outbound_clicks_listing
  ON public.listing_outbound_clicks (listing_table, listing_id, clicked_at DESC);

-- A deleted account's clicks stay countable but lose the link to the person.
DO $$
BEGIN
  IF to_regclass('auth.users') IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM pg_constraint
     WHERE conname = 'listing_outbound_clicks_user_id_fkey'
       AND conrelid = 'public.listing_outbound_clicks'::regclass
  ) THEN
    ALTER TABLE public.listing_outbound_clicks
      ADD CONSTRAINT listing_outbound_clicks_user_id_fkey
      FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE SET NULL;
  END IF;
END
$$;

ALTER TABLE public.listing_outbound_clicks ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS listing_outbound_clicks_service_role_all ON public.listing_outbound_clicks;
CREATE POLICY listing_outbound_clicks_service_role_all ON public.listing_outbound_clicks
  FOR ALL TO service_role USING (true) WITH CHECK (true);

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    REVOKE ALL ON public.listing_outbound_clicks FROM anon;
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    REVOKE ALL ON public.listing_outbound_clicks FROM authenticated;
  END IF;
END
$$;

-- Self-check: raises (and rolls everything back) on any miss.
DO $$
BEGIN
  IF to_regclass('public.courses') IS NOT NULL THEN
    IF (
      SELECT count(*) FROM information_schema.columns
       WHERE table_schema = 'public' AND table_name = 'courses'
         AND column_name IN ('listing_type', 'seller_name', 'seller_payment_url')
    ) <> 3 THEN
      RAISE EXCEPTION 'LIST-1: courses seller columns missing after migration 351';
    END IF;
    IF NOT EXISTS (
      SELECT 1 FROM pg_trigger
       WHERE tgrelid = to_regclass('public.courses')
         AND tgname = 'tg_courses_protect_seller_columns'
         AND NOT tgisinternal
    ) THEN
      RAISE EXCEPTION 'LIST-1: tg_courses_protect_seller_columns missing after migration 351';
    END IF;
  END IF;
  IF NOT (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.listing_outbound_clicks'::regclass) THEN
    RAISE EXCEPTION 'LIST-1: RLS is off on listing_outbound_clicks';
  END IF;
  IF EXISTS (
    SELECT 1 FROM pg_policies
     WHERE schemaname = 'public' AND tablename = 'listing_outbound_clicks'
       AND NOT ('service_role' = ANY (roles))
  ) THEN
    RAISE EXCEPTION 'LIST-1: listing_outbound_clicks has a non-service_role policy';
  END IF;
END
$$;

COMMIT;
