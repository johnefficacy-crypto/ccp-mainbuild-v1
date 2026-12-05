-- 323_ei_vc_3_fix2_digest_search_path.sql
--
-- EI-VC-3-FIX2 — pgcrypto digest() reachable from SECURITY DEFINER callers.
--
-- On Supabase pgcrypto lives in schema `extensions`. Two BEFORE INSERT
-- triggers call digest() unqualified and carry no search_path of their own,
-- so they resolve digest() through the caller's search_path:
--
--   public._ecme_compute_evidence_key()  (216, on exam_competition_metric_evidence)
--   public._ecce_compute_evidence_key()  (219, on exam_candidate_count_evidence)
--
-- A PostgREST insert works (its roles have `extensions` on their path), but an
-- insert made inside a SECURITY DEFINER function pinned to search_path=public
-- does not: commit_competition_pack (321) inserts evidence rows and fails with
-- "function digest(text, unknown) does not exist". _ecce_ has no such caller
-- today; it is pinned too so the next definer-function caller cannot hit it.
--
-- Fix: pin each trigger function's own search_path. No body changes; the
-- digest stays byte-identical, so existing evidence_key values still match.
-- A schema missing from search_path is ignored, so this is safe on a database
-- where pgcrypto sits in public.

BEGIN;

alter function public._ecme_compute_evidence_key() set search_path = public, extensions;
alter function public._ecce_compute_evidence_key() set search_path = public, extensions;

COMMIT;
