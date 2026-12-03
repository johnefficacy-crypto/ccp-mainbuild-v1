-- regression_315_elig_1.sql
--
-- Behavioural PostgreSQL regression for migration 315 (ELIG-1). Assumes every
-- migration up to and including 315 is applied. Runs in one rolled-back
-- transaction and seeds nothing permanently.
--
-- Proves:
--   1. Each new value_json validator accepts a good shape and rejects a bad one,
--      both as a function and through the table CHECK.
--   2. Cycle-wide rows (stream_id NULL): NULL-stream uniqueness, coexistence with
--      a stream row, and the constraint trigger requiring a real cycle.
--   3. age_relaxation rows are unique per (cycle, stream, kind, category, ...).
--   4. The verified-material-edit trigger on cycle rules.
--   5. review_exam_cycle_eligibility_rule refuses verify without a document,
--      without a page locator, by the rule's author, and on an unverified
--      cycle; then verifies once everything holds; cascade-demote follows the
--      syllabus document.
--   6. Baseline age_min / age_max cannot be verified (CHECK).
--   7. aspirant_education marks / grading / result CHECKs.
--
-- Usage:  psql "$DATABASE_URL" -f regression_315_elig_1.sql
-- Expected: PASS notices and a final "ALL RG315 CHECKS COMPLETE".

\set ON_ERROR_STOP on

create or replace function pg_temp._rg315_expect_fail(p_sql text, p_label text)
returns void language plpgsql as $$
begin
  execute p_sql;
  raise exception 'FAIL[%]: expected rejection but the statement succeeded', p_label;
exception
  when sqlstate 'P0422' then raise notice 'PASS[% (P0422: %)]', p_label, sqlerrm;
  when unique_violation then raise notice 'PASS[% (unique)]', p_label;
  when foreign_key_violation then raise notice 'PASS[% (fk)]', p_label;
  when check_violation then raise notice 'PASS[% (check)]', p_label;
end $$;

-- Expect a P0422 whose message contains p_needle.
create or replace function pg_temp._rg315_expect_msg(p_sql text, p_needle text, p_label text)
returns void language plpgsql as $$
begin
  execute p_sql;
  raise exception 'FAIL[%]: expected rejection but the statement succeeded', p_label;
exception
  when sqlstate 'P0422' then
    if position(p_needle in sqlerrm) = 0 then
      raise exception 'FAIL[%]: message "%" lacks "%"', p_label, sqlerrm, p_needle;
    end if;
    raise notice 'PASS[%]', p_label;
end $$;

create or replace function pg_temp._rg315_assert(p_ok boolean, p_label text)
returns void language plpgsql as $$
begin
  if p_ok is distinct from true then
    raise exception 'FAIL[%]', p_label;
  end if;
  raise notice 'PASS[%]', p_label;
end $$;

BEGIN;

-- ── Fixtures ────────────────────────────────────────────────────────────────
insert into auth.users (id, email) values
  ('31500000-0000-0000-0000-0000000000a1', 'rg315-author@example.invalid'),
  ('31500000-0000-0000-0000-0000000000a2', 'rg315-reviewer@example.invalid');
insert into public.profiles (id) values ('31500000-0000-0000-0000-0000000000a1')
  on conflict (id) do nothing;

insert into public.exam_families (id, slug, name)
  values ('31500000-0000-0000-0000-0000000000f1', 'rg315-fam', 'RG315 Family');
insert into public.exams (id, slug, name, exam_family_id) values
  ('31500000-0000-0000-0000-0000000000e1', 'rg315-exam', 'RG315 Exam', '31500000-0000-0000-0000-0000000000f1');
insert into public.exam_streams (id, exam_id, stream_key, name, metadata) values
  ('31500000-0000-0000-0000-0000000005a1', '31500000-0000-0000-0000-0000000000e1', 'general', 'General', '{}'),
  ('31500000-0000-0000-0000-0000000005b2', '31500000-0000-0000-0000-0000000000e1', 'post-a', 'Post A', '{"unit":"post"}');
-- c1 verified, c2 draft.
insert into public.exam_cycles (id, exam_id, cycle_name, status, reviewer_status, created_by) values
  ('31500000-0000-0000-0000-0000000000c1', '31500000-0000-0000-0000-0000000000e1', 'RG315-2025', 'open', 'verified',
   '31500000-0000-0000-0000-0000000000a1'),
  ('31500000-0000-0000-0000-0000000000c2', '31500000-0000-0000-0000-0000000000e1', 'RG315-2026', 'expected', 'draft',
   '31500000-0000-0000-0000-0000000000a1');
insert into public.exam_cycle_streams (exam_cycle_id, stream_id, availability) values
  ('31500000-0000-0000-0000-0000000000c1', '31500000-0000-0000-0000-0000000005a1', 'offered'),
  ('31500000-0000-0000-0000-0000000000c1', '31500000-0000-0000-0000-0000000005b2', 'offered');

insert into public.document_assets
  (id, scope, document_kind, original_filename, mime_type, storage_bucket, storage_path, content_hash, status,
   source_kind, metadata)
values ('31500000-0000-0000-0000-0000000000d1', 'admin_exam_intelligence', 'notification',
        'rg315.pdf', 'application/pdf', 'b', 'p/rg315.pdf', 'rg315-h1', 'processed', 'official_archive',
        jsonb_build_object('exam_id', '31500000-0000-0000-0000-0000000000e1'));
insert into public.document_pages (document_id, page_number, text_content, char_count, extraction_status) values
  ('31500000-0000-0000-0000-0000000000d1', 1, 'page one', 8, 'extracted'),
  ('31500000-0000-0000-0000-0000000000d1', 2, 'page two', 8, 'extracted');
insert into public.syllabus_documents (id, exam_id, document_type, trust_status, source_document_id) values
  ('31500000-0000-0000-0000-0000000000b1', '31500000-0000-0000-0000-0000000000e1', 'notification', 'verified',
   '31500000-0000-0000-0000-0000000000d1');

-- ── 1. Validators ───────────────────────────────────────────────────────────
select pg_temp._rg315_assert(
  public.is_valid_dob_window('{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01","age_as_on":"2025-09-01"}')
  and not public.is_valid_dob_window('{"born_on_or_after":"2004-09-02","born_on_or_before":"1995-09-01","age_as_on":"2025-09-01"}')
  and not public.is_valid_dob_window('{"born_on_or_after":"1995-02-30","born_on_or_before":"2004-09-01","age_as_on":"2025-09-01"}')
  and not public.is_valid_dob_window('{"born_on_or_after":"1995-09-02","age_as_on":"2025-09-01"}')
  -- age_as_on is required, a real YYYY-MM-DD date, and after born_on_or_before.
  and not public.is_valid_dob_window('{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01"}')
  and not public.is_valid_dob_window('{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01","age_as_on":null}')
  and not public.is_valid_dob_window('{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01","age_as_on":"01-09-2025"}')
  and not public.is_valid_dob_window('{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01","age_as_on":"2025-09-31"}')
  and not public.is_valid_dob_window('{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01","age_as_on":"2004-09-01"}')
  and public.is_valid_dob_window('{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01","age_as_on":"2004-09-02"}'),
  'dob_window validator');

select pg_temp._rg315_assert(
  public.is_valid_age_relaxation('{"kind":"category","years":3,"category":"obc","requires_reserved_posts":true,"cumulative_with_category":false,"method":"standard"}')
  and public.is_valid_age_relaxation('{"kind":"experience","years":3,"category":null,"requires_reserved_posts":false,"cumulative_with_category":false,"max_years":3,"ceiling_age":33,"experience_types":["lending_credit"],"method":"standard"}')
  and not public.is_valid_age_relaxation('{"kind":"category","years":3,"requires_reserved_posts":true,"cumulative_with_category":false,"method":"standard"}')
  and not public.is_valid_age_relaxation('{"kind":"category","years":0,"category":"sc","requires_reserved_posts":true,"cumulative_with_category":false,"method":"standard"}')
  and not public.is_valid_age_relaxation('{"kind":"pwbd","years":10,"category":"general","requires_reserved_posts":false,"cumulative_with_category":false,"method":"service_deduction"}')
  and not public.is_valid_age_relaxation('{"kind":"experience","years":3,"requires_reserved_posts":false,"cumulative_with_category":false,"experience_types":["juggling"],"method":"standard"}'),
  'age_relaxation validator');

select pg_temp._rg315_assert(
  public.is_valid_reserved_posts('{"ur":1,"ews":0,"obc":1,"sc":0,"st":0,"pwbd":0}')
  and not public.is_valid_reserved_posts('{"ur":1,"ews":0,"obc":1,"sc":0,"st":0}')
  and not public.is_valid_reserved_posts('{"ur":1,"ews":0,"obc":-1,"sc":0,"st":0,"pwbd":0}')
  and not public.is_valid_reserved_posts('{"ur":1.5,"ews":0,"obc":1,"sc":0,"st":0,"pwbd":0}'),
  'reserved_posts validator');

select pg_temp._rg315_assert(
  public.is_valid_marks_policy('{"basis":"aggregate_all_semesters","rounding":"truncate","university_formula_first":true,"cgpa_equivalence":{"scale":10,"points":[[6.75,60],[6.25,55]]}}')
  and public.is_valid_marks_policy('{"basis":"not_stated","rounding":"not_stated","university_formula_first":false,"cgpa_equivalence":null}')
  and not public.is_valid_marks_policy('{"basis":"aggregate_all_semesters","rounding":"round","university_formula_first":true,"cgpa_equivalence":null}')
  and not public.is_valid_marks_policy('{"basis":"aggregate_all_semesters","rounding":"truncate","university_formula_first":true,"cgpa_equivalence":{"scale":4,"points":[[2.7,60]]}}'),
  'marks_policy validator');

select pg_temp._rg315_assert(
  public.is_valid_qualification_as_on('{"date":"2025-09-01"}')
  and not public.is_valid_qualification_as_on('{"date":"01-09-2025"}'),
  'qualification_as_on validator');

select pg_temp._rg315_assert(
  public.is_valid_result_awaited_policy('{"allowed":true,"proof_by":"before_phase_3","proof_date":null,"exceptions":[]}')
  and public.is_valid_result_awaited_policy('{"allowed":false,"exceptions":[{"rule_type":"discipline","value_text":"MBA"}]}')
  and not public.is_valid_result_awaited_policy('{"allowed":true,"proof_by":"by_date","proof_date":null}')
  and not public.is_valid_result_awaited_policy('{"allowed":"yes"}'),
  'result_awaited_policy validator');

select pg_temp._rg315_assert(
  public.is_valid_experience_requirement('{"kind":"knockout","min_years":2,"experience_types":["lending_credit","risk_management"],"role_levels":["officer"],"organisation_kinds":["scb","aifi"],"employment_bases":null,"post_qualification":true,"reckoned_on":"2026-12-11","excluded_types":["retail_lending_only"],"waived_by":[{"rule_type":"certification","value_text":"ca"}],"alternatives":[{"kind":"knockout","min_years":3,"experience_types":["lending_credit"],"role_levels":["clerical"],"post_qualification":true,"reckoned_on":"2026-12-11"}]}')
  and not public.is_valid_experience_requirement('{"kind":"knockout","min_years":2,"experience_types":["lending_credit"],"post_qualification":true,"reckoned_on":"2026-12-11","alternatives":[{"kind":"knockout","min_years":3,"experience_types":["lending_credit"],"post_qualification":true,"reckoned_on":"2026-12-11","waived_by":[]}]}')
  and not public.is_valid_experience_requirement('{"kind":"preferred","min_years":2,"experience_types":["lending_credit"],"post_qualification":true,"reckoned_on":"2026-12-11"}'),
  'experience_requirement validator');

select pg_temp._rg315_assert(
  public.is_valid_application_limit('{"max_streams":2,"max_posts":null}')
  and not public.is_valid_application_limit('{"max_streams":0}')
  and not public.is_valid_application_limit('{"max_streams":2,"cap":1}'),
  'application_limit validator');

-- Table CHECKs: one good row per new rule_type (cycle-wide), one bad per type.
insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json)
values
  ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'dob_window',
   '{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01","age_as_on":"2025-09-01"}'),
  ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'reserved_posts',
   '{"ur":1,"ews":0,"obc":1,"sc":0,"st":0,"pwbd":0}'),
  ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'marks_policy',
   '{"basis":"aggregate_all_semesters","rounding":"truncate","university_formula_first":true,"cgpa_equivalence":null}'),
  ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'qualification_as_on', '{"date":"2025-09-01"}'),
  ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'result_awaited_policy', '{"allowed":false}'),
  ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'experience_requirement',
   '{"kind":"desirable","min_years":2,"experience_types":["advocate_practice"],"post_qualification":false,"reckoned_on":"2025-11-28"}'),
  ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'application_limit', '{"max_streams":2}');
do $$ begin raise notice 'PASS[good value_json accepted for every new rule_type]'; end $$;

select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','dob_window','{"born_on_or_after":"2004-09-02","born_on_or_before":"1995-09-01","age_as_on":"2025-09-01"}')$q$, 'bad dob_window');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','obc','dob_window','{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01","age_as_on":"2025-09-01"}')$q$, 'dob_window scope must be all');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','dob_window','{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01"}')$q$, 'dob_window without age_as_on');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','dob_window','{"born_on_or_after":"1995-09-02","born_on_or_before":"2004-09-01","age_as_on":"2004-09-01"}')$q$, 'dob_window age_as_on not after born_on_or_before');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','age_relaxation','{"kind":"category","years":3}')$q$, 'bad age_relaxation');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','obc','age_relaxation','{"kind":"category","years":3,"category":"obc","requires_reserved_posts":true,"cumulative_with_category":false,"method":"standard"}')$q$, 'age_relaxation scope must be all');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','reserved_posts','{"ur":1}')$q$, 'bad reserved_posts');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','marks_policy','{"basis":"x"}')$q$, 'bad marks_policy');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','qualification_as_on','{"date":"soon"}')$q$, 'bad qualification_as_on');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','result_awaited_policy',null)$q$, 'bad result_awaited_policy (null)');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','experience_requirement','{"kind":"knockout","min_years":2,"experience_types":[],"post_qualification":true,"reckoned_on":"2026-12-11"}')$q$, 'bad experience_requirement');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','application_limit','{"max_streams":-1}')$q$, 'bad application_limit');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1','31500000-0000-0000-0000-0000000005a1','all','bogus_type','{}')$q$, 'unknown rule_type');

-- ── 2. Cycle-wide rows ──────────────────────────────────────────────────────
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'dob_window', '{"born_on_or_after":"1996-09-02","born_on_or_before":"2004-09-01","age_as_on":"2025-09-01"}')$q$, 'duplicate cycle-wide row (NULL stream is not distinct)');
insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json)
values ('31500000-0000-0000-0000-0000000000c1', '31500000-0000-0000-0000-0000000005b2', 'all', 'dob_window',
        '{"born_on_or_after":"1998-08-02","born_on_or_before":"2007-08-01","age_as_on":"2025-08-01"}');
do $$ begin raise notice 'PASS[cycle-wide and stream row for the same rule_type coexist]'; end $$;
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000cf', null, 'all', 'qualification_as_on', '{"date":"2025-09-01"}')$q$, 'cycle-wide row needs a real cycle');
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_text) values ('31500000-0000-0000-0000-0000000000c2', '31500000-0000-0000-0000-0000000005a1', 'all', 'discipline', 'LLB')$q$, 'stream row still needs a real (cycle, stream) pair');

-- ── 3. age_relaxation uniqueness ────────────────────────────────────────────
insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json)
values
  ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'age_relaxation',
   '{"kind":"category","years":3,"category":"obc","requires_reserved_posts":true,"cumulative_with_category":false,"method":"standard"}'),
  ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'age_relaxation',
   '{"kind":"pwbd","years":13,"category":"obc","requires_reserved_posts":false,"cumulative_with_category":false,"method":"standard"}');
do $$ begin raise notice 'PASS[several age_relaxation rows per (cycle, stream)]'; end $$;
select pg_temp._rg315_expect_fail($q$insert into public.exam_cycle_stream_eligibility (exam_cycle_id, stream_id, scope, rule_type, value_json) values ('31500000-0000-0000-0000-0000000000c1', null, 'all', 'age_relaxation', '{"kind":"category","years":5,"category":"obc","requires_reserved_posts":true,"cumulative_with_category":false,"method":"standard"}')$q$, 'duplicate age_relaxation kind+category');

-- ── 4. Verified-material-edit trigger ───────────────────────────────────────
insert into public.exam_cycle_stream_eligibility
  (id, exam_cycle_id, stream_id, scope, rule_type, value_text, reviewer_status, explainer)
values ('31500000-0000-0000-0000-0000000007d9', '31500000-0000-0000-0000-0000000000c1',
        '31500000-0000-0000-0000-0000000005a1', 'all', 'certification', 'CA', 'verified', 'Hold CA.');
select pg_temp._rg315_expect_fail($q$update public.exam_cycle_stream_eligibility set value_text = 'CS' where id = '31500000-0000-0000-0000-0000000007d9'$q$, 'verified value edit blocked');
select pg_temp._rg315_expect_fail($q$update public.exam_cycle_stream_eligibility set explainer = 'Changed.' where id = '31500000-0000-0000-0000-0000000007d9'$q$, 'verified explainer edit blocked');
select pg_temp._rg315_expect_fail($q$update public.exam_cycle_stream_eligibility set clause_ref = 'cl 9' where id = '31500000-0000-0000-0000-0000000007d9'$q$, 'verified clause_ref edit blocked');
update public.exam_cycle_stream_eligibility
   set value_text = 'CS', reviewer_status = 'draft', verified_by = null, verified_at = null
 where id = '31500000-0000-0000-0000-0000000007d9';
do $$ begin raise notice 'PASS[demote + edit in one statement allowed]'; end $$;

-- ── 5. review_exam_cycle_eligibility_rule ───────────────────────────────────
insert into public.exam_cycle_stream_eligibility
  (id, exam_cycle_id, stream_id, scope, rule_type, value_json, created_by)
values ('31500000-0000-0000-0000-0000000007a1', '31500000-0000-0000-0000-0000000000c1',
        '31500000-0000-0000-0000-0000000005a1', 'all', 'result_awaited_policy', '{"allowed":true,"proof_by":"before_phase_3"}',
        '31500000-0000-0000-0000-0000000000a1');
-- Draft cycle rule on the unverified cycle c2 (needs its own cycle-wide slot).
insert into public.exam_cycle_stream_eligibility
  (id, exam_cycle_id, stream_id, scope, rule_type, value_json, created_by,
   source_document_id, source_page_start, source_page_end)
values ('31500000-0000-0000-0000-0000000007b2', '31500000-0000-0000-0000-0000000000c2', null, 'all',
        'qualification_as_on', '{"date":"2026-08-01"}', '31500000-0000-0000-0000-0000000000a1',
        '31500000-0000-0000-0000-0000000000d1', 1, 1);

select pg_temp._rg315_expect_msg($q$select public.review_exam_cycle_eligibility_rule('31500000-0000-0000-0000-0000000007a1','draft','verified','Checked against page one','31500000-0000-0000-0000-0000000000a2','rev@example.invalid')$q$,
  'source_document_id_missing', 'RPC refuses verify without document');
update public.exam_cycle_stream_eligibility
   set source_document_id = '31500000-0000-0000-0000-0000000000d1'
 where id = '31500000-0000-0000-0000-0000000007a1';
select pg_temp._rg315_expect_msg($q$select public.review_exam_cycle_eligibility_rule('31500000-0000-0000-0000-0000000007a1','draft','verified','Checked against page one','31500000-0000-0000-0000-0000000000a2','rev@example.invalid')$q$,
  'source_page_locator_missing', 'RPC refuses verify without page locator');
update public.exam_cycle_stream_eligibility
   set source_page_start = 1, source_page_end = 2
 where id = '31500000-0000-0000-0000-0000000007a1';
select pg_temp._rg315_expect_msg($q$select public.review_exam_cycle_eligibility_rule('31500000-0000-0000-0000-0000000007a1','draft','verified','Checked against page one','31500000-0000-0000-0000-0000000000a1','author@example.invalid')$q$,
  'reviewer_is_creator', 'RPC refuses verify by the same actor');
select pg_temp._rg315_expect_msg($q$select public.review_exam_cycle_eligibility_rule('31500000-0000-0000-0000-0000000007b2','draft','verified','Checked against page one','31500000-0000-0000-0000-0000000000a2','rev@example.invalid')$q$,
  'cycle_not_verified', 'RPC refuses verify on an unverified cycle');
select pg_temp._rg315_expect_msg($q$select public.review_exam_cycle_eligibility_rule('31500000-0000-0000-0000-0000000007a1','draft','verified','short','31500000-0000-0000-0000-0000000000a2','rev@example.invalid')$q$,
  'invalid_reason', 'RPC reason gate');

select pg_temp._rg315_assert(
  (public.review_exam_cycle_eligibility_rule('31500000-0000-0000-0000-0000000007a1','draft','verified',
     'Checked against pages one and two','31500000-0000-0000-0000-0000000000a2','rev@example.invalid')->>'ok')::boolean,
  'RPC verifies with document, locator, distinct reviewer and verified cycle');
select pg_temp._rg315_assert(
  (select reviewer_status = 'verified' and verified_by = '31500000-0000-0000-0000-0000000000a2'
     from public.exam_cycle_stream_eligibility where id = '31500000-0000-0000-0000-0000000007a1'),
  'verified stamps set');
select pg_temp._rg315_assert(
  exists (select 1 from public.admin_audit_logs
           where entity_id = '31500000-0000-0000-0000-0000000007a1'
             and action = 'eligibility_cycle_rule.review'),
  'review audit row written');

update public.syllabus_documents set trust_status = 'pending'
 where id = '31500000-0000-0000-0000-0000000000b1';
select pg_temp._rg315_assert(
  (select reviewer_status = 'draft' and verified_by is null
     from public.exam_cycle_stream_eligibility where id = '31500000-0000-0000-0000-0000000007a1'),
  'syllabus demotion cascade-demotes the verified cycle rule');
select pg_temp._rg315_assert(
  exists (select 1 from public.admin_audit_logs
           where entity_id = '31500000-0000-0000-0000-0000000007a1'
             and action = 'eligibility_cycle_rule.auto_demote'),
  'cascade audit row written');

select pg_temp._rg315_assert(
  not has_function_privilege('authenticated',
    'public.review_exam_cycle_eligibility_rule(text,text,text,text,text,text)', 'execute')
  and not has_function_privilege('anon',
    'public.review_exam_cycle_eligibility_rule(text,text,text,text,text,text)', 'execute')
  and has_function_privilege('service_role',
    'public.review_exam_cycle_eligibility_rule(text,text,text,text,text,text)', 'execute'),
  'RPC is service-role only');

-- ── 6. Baseline age cannot be verified ──────────────────────────────────────
select pg_temp._rg315_expect_fail($q$insert into public.exam_eligibility_rules (exam_id, scope, rule_type, value_num, reviewer_status) values ('31500000-0000-0000-0000-0000000000e1','all','age_max',30,'verified')$q$, 'verified baseline age_max rejected');
insert into public.exam_eligibility_rules (id, exam_id, scope, rule_type, value_num)
  values ('31500000-0000-0000-0000-0000000007c5', '31500000-0000-0000-0000-0000000000e1', 'all', 'age_min', 21);
select pg_temp._rg315_expect_fail($q$update public.exam_eligibility_rules set reviewer_status = 'verified' where id = '31500000-0000-0000-0000-0000000007c5'$q$, 'baseline age_min cannot be promoted');

-- ── 7. aspirant_education CHECKs ────────────────────────────────────────────
select pg_temp._rg315_expect_fail($q$insert into public.aspirant_education (user_id, level, grading_system, marks_obtained, marks_max) values ('31500000-0000-0000-0000-0000000000a1','graduation','marks',600,500)$q$, 'marks_obtained > marks_max');
select pg_temp._rg315_expect_fail($q$insert into public.aspirant_education (user_id, level, grading_system) values ('31500000-0000-0000-0000-0000000000a1','graduation','grades')$q$, 'unknown grading_system');
select pg_temp._rg315_expect_fail($q$insert into public.aspirant_education (user_id, level, result_status) values ('31500000-0000-0000-0000-0000000000a1','graduation','pending')$q$, 'unknown result_status');
insert into public.aspirant_education (user_id, level, grading_system, marks_obtained, marks_max)
  values ('31500000-0000-0000-0000-0000000000a1', 'graduation', 'marks', 29, 50);
select pg_temp._rg315_assert(
  (select result_status = 'declared' from public.aspirant_education
    where user_id = '31500000-0000-0000-0000-0000000000a1'),
  'result_status defaults to declared');
select pg_temp._rg315_assert(
  not exists (select 1 from public.aspirant_education where is_completed = false and result_status <> 'awaited'),
  'backfill: every is_completed=false row is awaited');
select pg_temp._rg315_assert(
  (select relrowsecurity from pg_class where oid = 'public.cgpa_conversion_formulas'::regclass)
  and not has_table_privilege('authenticated', 'public.cgpa_conversion_formulas', 'select')
  and not has_table_privilege('anon', 'public.cgpa_conversion_formulas', 'insert'),
  'cgpa_conversion_formulas: RLS on, no client access');

do $$ begin raise notice 'ALL RG315 CHECKS COMPLETE'; end $$;

ROLLBACK;
