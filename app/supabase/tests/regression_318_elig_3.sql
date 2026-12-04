-- regression_318_elig_3.sql
--
-- Behavioural PostgreSQL regression for migration 318 (ELIG-3). Assumes every
-- migration up to and including 318 is applied. Runs in one rolled-back
-- transaction and seeds nothing permanently.
--
-- Proves:
--   1. commit_eligibility_pack refuses an import that is not ready, then applies
--      a ready one: syllabus document pending, missing stream created inactive,
--      streams linked, every rule a draft authored by the caller with its
--      evidence stamp, import committed, audit row written.
--   2. two_person (the default, and the six-argument call) still rejects
--      self-review on all four review functions.
--   3. single_operator: needs a 20-character reason and a known mode; rejects a
--      rule without evidence_verified_at, a rule whose import is not committed,
--      and a document / cycle no committed import covers; accepts the committed
--      import's document, cycle and rules for the SAME actor; the audit row
--      carries the review mode.
--   4. Evidence fields are material: a verified rule cannot change its quote
--      and stay verified; demoting it in the same statement is allowed and
--      clears evidence_verified_at, after which single_operator is refused and
--      a second reviewer (two_person) still verifies.
--   5. Supersede: verified rules block a commit without supersede; with it, a
--      rule with the same key is replaced in place (old row in the audit log)
--      and a verified rule the pack drops is archived.
--   6. eligibility_pack_imports has RLS on and no anon / authenticated access;
--      the new functions are service-role only.
--
-- Usage:  psql "$DATABASE_URL" -f regression_318_elig_3.sql
-- Expected: PASS notices and a final "ALL RG318 CHECKS COMPLETE".

\set ON_ERROR_STOP on

-- Expect SQLSTATE p_state with p_needle in the message.
create or replace function pg_temp._rg318_expect(p_sql text, p_state text, p_needle text, p_label text)
returns void language plpgsql as $$
begin
  begin
    execute p_sql;
  exception when others then
    if sqlstate <> p_state or position(p_needle in sqlerrm) = 0 then
      raise exception 'FAIL[%]: got % "%", wanted % containing "%"', p_label, sqlstate, sqlerrm, p_state, p_needle;
    end if;
    raise notice 'PASS[%]', p_label;
    return;
  end;
  raise exception 'FAIL[%]: expected rejection but the statement succeeded', p_label;
end $$;

create or replace function pg_temp._rg318_assert(p_ok boolean, p_label text)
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
  ('31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid'),
  ('31800000-0000-0000-0000-0000000000a2', 'rg318-second@example.invalid');
insert into public.profiles (id) values ('31800000-0000-0000-0000-0000000000a1')
  on conflict (id) do nothing;

insert into public.exam_families (id, slug, name)
  values ('31800000-0000-0000-0000-0000000000f1', 'rg318-fam', 'RG318 Family');
insert into public.exams (id, slug, name, exam_family_id) values
  ('31800000-0000-0000-0000-0000000000e1', 'rg318-exam', 'RG318 Exam', '31800000-0000-0000-0000-0000000000f1');
insert into public.exam_streams (id, exam_id, stream_key, name, metadata) values
  ('31800000-0000-0000-0000-0000000005a1', '31800000-0000-0000-0000-0000000000e1', 'general', 'General', '{}');
-- c1: the pack's cycle (draft). c2: a cycle no import covers (reviewed).
insert into public.exam_cycles (id, exam_id, cycle_name, status, reviewer_status, created_by) values
  ('31800000-0000-0000-0000-0000000000c1', '31800000-0000-0000-0000-0000000000e1', 'RG318-2026', 'open', 'draft',
   '31800000-0000-0000-0000-0000000000a1'),
  ('31800000-0000-0000-0000-0000000000c2', '31800000-0000-0000-0000-0000000000e1', 'RG318-2025', 'completed', 'reviewed',
   '31800000-0000-0000-0000-0000000000a1');

-- d1: the pack's PDF. d2: a document no import registered.
insert into public.document_assets
  (id, scope, document_kind, original_filename, mime_type, storage_bucket, storage_path, content_hash, status,
   source_kind, uploaded_by, metadata)
values
  ('31800000-0000-0000-0000-0000000000d1', 'admin_exam_intelligence', 'notification',
   'rg318.pdf', 'application/pdf', 'b', 'p/rg318.pdf', 'rg318-h1', 'processed', 'official_archive',
   '31800000-0000-0000-0000-0000000000a1',
   jsonb_build_object('exam_id', '31800000-0000-0000-0000-0000000000e1',
                      'exam_cycle_id', '31800000-0000-0000-0000-0000000000c1')),
  ('31800000-0000-0000-0000-0000000000d2', 'admin_exam_intelligence', 'notification',
   'rg318-other.pdf', 'application/pdf', 'b', 'p/rg318-other.pdf', 'rg318-h2', 'processed', 'official_archive',
   '31800000-0000-0000-0000-0000000000a1',
   jsonb_build_object('exam_id', '31800000-0000-0000-0000-0000000000e1'));
insert into public.document_pages (document_id, page_number, text_content, char_count, extraction_status) values
  ('31800000-0000-0000-0000-0000000000d1', 1, 'page one', 8, 'extracted'),
  ('31800000-0000-0000-0000-0000000000d1', 2, 'page two', 8, 'extracted'),
  ('31800000-0000-0000-0000-0000000000d2', 1, 'page one', 8, 'extracted');
insert into public.syllabus_documents (id, exam_id, document_type, trust_status, source_document_id) values
  ('31800000-0000-0000-0000-0000000000b2', '31800000-0000-0000-0000-0000000000e1', 'notification', 'pending',
   '31800000-0000-0000-0000-0000000000d2');

-- i0: failed import. i1: ready. i2: ready (a later pack for the same cycle).
insert into public.eligibility_pack_imports
  (id, exam_id, exam_cycle_id, pack_sha256, pdf_sha256, document_id, status, pack, created_by)
values
  ('31800000-0000-0000-0000-000000000100', '31800000-0000-0000-0000-0000000000e1',
   '31800000-0000-0000-0000-0000000000c1', repeat('0', 64), repeat('f', 64),
   '31800000-0000-0000-0000-0000000000d1', 'failed', '{}', '31800000-0000-0000-0000-0000000000a1'),
  ('31800000-0000-0000-0000-000000000101', '31800000-0000-0000-0000-0000000000e1',
   '31800000-0000-0000-0000-0000000000c1', repeat('1', 64), repeat('f', 64),
   '31800000-0000-0000-0000-0000000000d1', 'ready', '{}', '31800000-0000-0000-0000-0000000000a1'),
  ('31800000-0000-0000-0000-000000000102', '31800000-0000-0000-0000-0000000000e1',
   '31800000-0000-0000-0000-0000000000c1', repeat('2', 64), repeat('f', 64),
   '31800000-0000-0000-0000-0000000000d1', 'ready', '{}', '31800000-0000-0000-0000-0000000000a1');

create temporary table rg318_plan (name text primary key, plan jsonb) on commit drop;
insert into rg318_plan values ('first', $j${
  "syllabus_document": {"document_type": "notification", "title": "RG318 notification"},
  "streams_create": [{"id": "31800000-0000-0000-0000-0000000005b2", "stream_key": "depr", "name": "DEPR", "unit": "stream"}],
  "cycle_streams": [
    {"stream_id": "31800000-0000-0000-0000-0000000005a1", "availability": "offered", "vacancy_count": 40},
    {"stream_id": "31800000-0000-0000-0000-0000000005b2", "availability": "offered", "vacancy_count": null}],
  "archive": [],
  "rules": [
    {"key": "dob-window", "layer": "cycle", "replace_id": null, "stream_id": null, "scope": "all",
     "rule_type": "dob_window", "value_num": null, "value_text": null,
     "value_json": {"born_on_or_after": "1996-04-02", "born_on_or_before": "2005-04-01", "age_as_on": "2026-04-01"},
     "is_knockout": true, "page_start": 1, "page_end": 1, "evidence_quote": "born not earlier than 2nd April 1996",
     "clause_ref": "3(I)", "explainer": "Born 2 Apr 1996 - 1 Apr 2005.", "worked_example": null},
    {"key": "posts-depr", "layer": "cycle", "replace_id": null, "stream_id": "31800000-0000-0000-0000-0000000005b2",
     "scope": "all", "rule_type": "reserved_posts", "value_num": null, "value_text": null,
     "value_json": {"ur": 4, "ews": 1, "obc": 1, "sc": 3, "st": 1, "pwbd": 0},
     "is_knockout": true, "page_start": 2, "page_end": 2, "evidence_quote": "DEPR 4 1 1 3 1 10",
     "clause_ref": "4", "explainer": "DEPR posts.", "worked_example": null},
    {"key": "general-min-education", "layer": "baseline", "replace_id": null,
     "stream_id": "31800000-0000-0000-0000-0000000005a1", "scope": "all", "rule_type": "education_min_level",
     "value_num": null, "value_text": "graduate", "value_json": null,
     "is_knockout": true, "page_start": 1, "page_end": 2, "evidence_quote": "Graduation in any discipline",
     "clause_ref": "3(II)", "explainer": "A graduation.", "worked_example": null}]
}$j$);

-- ── 1. commit_eligibility_pack ──────────────────────────────────────────────
select pg_temp._rg318_expect(
  $$select public.commit_eligibility_pack('31800000-0000-0000-0000-000000000100',
      (select plan from rg318_plan where name = 'first'), false, 'rg318 commit of a failed import',
      '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid')$$,
  'P0409', 'import_not_ready', 'commit refuses an import that is not ready');

select public.commit_eligibility_pack('31800000-0000-0000-0000-000000000101',
  (select plan from rg318_plan where name = 'first'), false, 'rg318 first pack commit',
  '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid');

select pg_temp._rg318_assert(
  (select status = 'committed' and committed_at is not null
          and jsonb_array_length(report->'commit'->'rules') = 3
     from public.eligibility_pack_imports where id = '31800000-0000-0000-0000-000000000101'),
  'import is committed and reports its three rules');
select pg_temp._rg318_assert(
  (select count(*) = 2 and bool_and(reviewer_status = 'draft'
          and created_by = '31800000-0000-0000-0000-0000000000a1'
          and pack_import_id = '31800000-0000-0000-0000-000000000101'
          and evidence_verified_at is not null and evidence_quote is not null
          and source_document_id = '31800000-0000-0000-0000-0000000000d1')
     from public.exam_cycle_stream_eligibility where exam_cycle_id = '31800000-0000-0000-0000-0000000000c1')
  and (select count(*) = 1 and bool_and(reviewer_status = 'draft'
          and created_by = '31800000-0000-0000-0000-0000000000a1'
          and evidence_verified_at is not null and value_json is null)
     from public.exam_eligibility_rules where pack_import_id = '31800000-0000-0000-0000-000000000101'),
  'rules land as drafts authored by the caller with an evidence stamp');
select pg_temp._rg318_assert(
  (select is_active = false and metadata->>'provenance' = 'draft' and metadata->>'unit' = 'stream'
     from public.exam_streams where id = '31800000-0000-0000-0000-0000000005b2')
  and (select count(*) = 2 from public.exam_cycle_streams
        where exam_cycle_id = '31800000-0000-0000-0000-0000000000c1'),
  'missing stream is created inactive and both streams are linked');
select pg_temp._rg318_assert(
  (select count(*) = 1 and bool_and(trust_status = 'pending' and document_type = 'notification'
          and exam_cycle_id = '31800000-0000-0000-0000-0000000000c1')
     from public.syllabus_documents where source_document_id = '31800000-0000-0000-0000-0000000000d1'),
  'the document is linked as a pending syllabus document');
select pg_temp._rg318_assert(
  exists (select 1 from public.admin_audit_logs where action = 'eligibility_pack.commit'
           and entity_id = '31800000-0000-0000-0000-000000000101'),
  'commit is audited');

create temporary table rg318_ids on commit drop as
select
  (select id::text from public.syllabus_documents
    where source_document_id = '31800000-0000-0000-0000-0000000000d1') as syl,
  (select id::text from public.exam_cycle_stream_eligibility
    where exam_cycle_id = '31800000-0000-0000-0000-0000000000c1' and rule_type = 'dob_window') as dob,
  (select id::text from public.exam_cycle_stream_eligibility
    where exam_cycle_id = '31800000-0000-0000-0000-0000000000c1' and rule_type = 'reserved_posts') as posts,
  (select id::text from public.exam_eligibility_rules
    where pack_import_id = '31800000-0000-0000-0000-000000000101') as base;

-- ── 2. two_person still rejects self-review ─────────────────────────────────
select pg_temp._rg318_expect(format(
  $$select public.review_syllabus_document(%L, 'pending', 'verified', 'rg318 self review of document',
      '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid')$$, (select syl from rg318_ids)),
  'P0422', 'reviewer_is_uploader', 'two_person: uploader cannot verify the document (six-argument call)');

select public.review_exam_cycle('31800000-0000-0000-0000-0000000000c1', 'draft', 'reviewed',
  'rg318 cycle to reviewed', '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid');
select pg_temp._rg318_expect(
  $$select public.review_exam_cycle('31800000-0000-0000-0000-0000000000c1', 'reviewed', 'verified',
      'rg318 self review of cycle', '31800000-0000-0000-0000-0000000000a1',
      'rg318-operator@example.invalid', 'two_person')$$,
  'P0422', 'reviewer_is_creator', 'two_person: creator cannot verify the cycle');
select pg_temp._rg318_expect(format(
  $$select public.review_exam_cycle_eligibility_rule(%L, 'draft', 'verified', 'rg318 self review of rule',
      '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid')$$, (select dob from rg318_ids)),
  'P0422', 'reviewer_is_creator', 'two_person: author cannot verify the cycle rule');
select pg_temp._rg318_expect(format(
  $$select public.review_exam_eligibility_rule(%L, 'draft', 'verified', 'rg318 self review of rule',
      '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid', 'two_person')$$,
  (select base from rg318_ids)),
  'P0422', 'reviewer_is_creator', 'two_person: author cannot verify the baseline rule');

-- ── 3. single_operator ──────────────────────────────────────────────────────
select pg_temp._rg318_expect(format(
  $$select public.review_syllabus_document(%L, 'pending', 'verified', 'too short reason',
      '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid', 'single_operator')$$,
  (select syl from rg318_ids)),
  'P0422', 'invalid_reason', 'single_operator needs a 20-character reason');
select pg_temp._rg318_expect(format(
  $$select public.review_syllabus_document(%L, 'pending', 'verified', 'rg318 a long enough reason here',
      '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid', 'solo')$$,
  (select syl from rg318_ids)),
  'P0422', 'invalid_review_mode', 'an unknown review mode is rejected');

-- A document and a cycle no committed import covers.
select pg_temp._rg318_expect(
  $$select public.review_syllabus_document('31800000-0000-0000-0000-0000000000b2', 'pending', 'verified',
      'rg318 single operator on a foreign document', '31800000-0000-0000-0000-0000000000a1',
      'rg318-operator@example.invalid', 'single_operator')$$,
  'P0422', 'single_operator_no_committed_pack_import', 'single_operator: document outside any committed import');
select pg_temp._rg318_expect(
  $$select public.review_exam_cycle('31800000-0000-0000-0000-0000000000c2', 'reviewed', 'verified',
      'rg318 single operator on a foreign cycle', '31800000-0000-0000-0000-0000000000a1',
      'rg318-operator@example.invalid', 'single_operator')$$,
  'P0422', 'single_operator_not_allowed', 'single_operator: cycle outside any committed import');

-- Hand-written rules: no evidence stamp; then a stamp from an import that is not committed.
insert into public.exam_cycle_stream_eligibility
  (id, exam_cycle_id, stream_id, scope, rule_type, value_num, created_by, reviewer_status,
   source_document_id, source_page_start, source_page_end)
values ('31800000-0000-0000-0000-000000000701', '31800000-0000-0000-0000-0000000000c1', null, 'general',
        'attempts_max', 6, '31800000-0000-0000-0000-0000000000a1', 'draft',
        '31800000-0000-0000-0000-0000000000d1', 1, 1);
select pg_temp._rg318_expect(
  $$select public.review_exam_cycle_eligibility_rule('31800000-0000-0000-0000-000000000701', 'draft', 'verified',
      'rg318 single operator without evidence', '31800000-0000-0000-0000-0000000000a1',
      'rg318-operator@example.invalid', 'single_operator')$$,
  'P0422', 'no machine-verified pack evidence', 'single_operator rejects a rule without evidence_verified_at');
update public.exam_cycle_stream_eligibility
   set evidence_quote = 'six attempts', evidence_verified_at = now(),
       pack_import_id = '31800000-0000-0000-0000-000000000100'
 where id = '31800000-0000-0000-0000-000000000701';
select pg_temp._rg318_expect(
  $$select public.review_exam_cycle_eligibility_rule('31800000-0000-0000-0000-000000000701', 'draft', 'verified',
      'rg318 single operator on a failed import', '31800000-0000-0000-0000-0000000000a1',
      'rg318-operator@example.invalid', 'single_operator')$$,
  'P0422', 'pack import is not committed', 'single_operator rejects a rule whose import is not committed');
delete from public.exam_cycle_stream_eligibility where id = '31800000-0000-0000-0000-000000000701';

-- The committed import: one operator verifies document -> cycle -> rules.
select public.review_syllabus_document((select syl from rg318_ids), 'pending', 'verified',
  'rg318 single operator verifies the document', '31800000-0000-0000-0000-0000000000a1',
  'rg318-operator@example.invalid', 'single_operator');
select public.review_exam_cycle('31800000-0000-0000-0000-0000000000c1', 'reviewed', 'verified',
  'rg318 single operator verifies the cycle', '31800000-0000-0000-0000-0000000000a1',
  'rg318-operator@example.invalid', 'single_operator');
select public.review_exam_cycle_eligibility_rule((select dob from rg318_ids), 'draft', 'verified',
  'rg318 single operator verifies the dob window', '31800000-0000-0000-0000-0000000000a1',
  'rg318-operator@example.invalid', 'single_operator');
select public.review_exam_cycle_eligibility_rule((select posts from rg318_ids), 'draft', 'verified',
  'rg318 single operator verifies the posts', '31800000-0000-0000-0000-0000000000a1',
  'rg318-operator@example.invalid', 'single_operator');
select public.review_exam_eligibility_rule((select base from rg318_ids), 'draft', 'verified',
  'rg318 single operator verifies the baseline', '31800000-0000-0000-0000-0000000000a1',
  'rg318-operator@example.invalid', 'single_operator');

select pg_temp._rg318_assert(
  (select trust_status = 'verified' from public.syllabus_documents where id::text = (select syl from rg318_ids))
  and (select reviewer_status = 'verified' from public.exam_cycles where id = '31800000-0000-0000-0000-0000000000c1')
  and (select count(*) = 2 from public.exam_cycle_stream_eligibility
        where exam_cycle_id = '31800000-0000-0000-0000-0000000000c1' and reviewer_status = 'verified'
          and verified_by = '31800000-0000-0000-0000-0000000000a1')
  and (select reviewer_status = 'verified' from public.exam_eligibility_rules where id::text = (select base from rg318_ids)),
  'single_operator verifies the committed import end to end as one actor');
select pg_temp._rg318_assert(
  (select count(*) = 5 from public.admin_audit_logs
    where new_value->>'review_mode' = 'single_operator' and new_value->>'to_status' = 'verified'
      and actor_id = '31800000-0000-0000-0000-0000000000a1')
  and (select count(*) >= 1 from public.admin_audit_logs
        where action = 'exam_intel.cms.cycle.review' and new_value->>'review_mode' = 'two_person'),
  'audit rows carry the review mode');

-- ── 4. Evidence fields are material ─────────────────────────────────────────
select pg_temp._rg318_expect(format(
  $$update public.exam_cycle_stream_eligibility set evidence_quote = 'another quote' where id = %L$$,
  (select posts from rg318_ids)),
  'P0422', 'cannot mutate material fields', 'a verified cycle rule cannot change its evidence quote');
select pg_temp._rg318_expect(format(
  $$update public.exam_eligibility_rules set evidence_verified_at = now() + interval '1 hour' where id = %L$$,
  (select base from rg318_ids)),
  'P0422', 'cannot mutate material fields', 'a verified baseline rule cannot change its evidence stamp');

update public.exam_cycle_stream_eligibility
   set evidence_quote = 'another quote', reviewer_status = 'draft', verified_by = null, verified_at = null
 where id::text = (select posts from rg318_ids);
select pg_temp._rg318_assert(
  (select reviewer_status = 'draft' and evidence_verified_at is null and evidence_quote = 'another quote'
     from public.exam_cycle_stream_eligibility where id::text = (select posts from rg318_ids)),
  'an evidence edit demotes the rule and clears its evidence stamp');
select pg_temp._rg318_expect(format(
  $$select public.review_exam_cycle_eligibility_rule(%L, 'draft', 'verified',
      'rg318 single operator after an evidence edit', '31800000-0000-0000-0000-0000000000a1',
      'rg318-operator@example.invalid', 'single_operator')$$, (select posts from rg318_ids)),
  'P0422', 'no machine-verified pack evidence', 'single_operator is refused once the evidence stamp is gone');
select public.review_exam_cycle_eligibility_rule((select posts from rg318_ids), 'draft', 'verified',
  'rg318 second reviewer verifies', '31800000-0000-0000-0000-0000000000a2', 'rg318-second@example.invalid');
select pg_temp._rg318_assert(
  (select reviewer_status = 'verified' and verified_by = '31800000-0000-0000-0000-0000000000a2'
     from public.exam_cycle_stream_eligibility where id::text = (select posts from rg318_ids)),
  'a second reviewer still verifies under two_person');

-- ── 5. Supersede ────────────────────────────────────────────────────────────
insert into rg318_plan
select 'second', jsonb_build_object(
  'syllabus_document', jsonb_build_object('document_type', 'notification', 'title', 'RG318 notification'),
  'streams_create', '[]'::jsonb,
  'cycle_streams', '[]'::jsonb,
  'archive', jsonb_build_array(jsonb_build_object('layer', 'cycle', 'id', (select posts from rg318_ids))),
  'rules', jsonb_build_array(
    jsonb_build_object('key', 'dob-window', 'layer', 'cycle', 'replace_id', (select dob from rg318_ids),
      'stream_id', null, 'scope', 'all', 'rule_type', 'dob_window', 'value_num', null, 'value_text', null,
      'value_json', '{"born_on_or_after": "1996-05-02", "born_on_or_before": "2005-05-01", "age_as_on": "2026-05-01"}'::jsonb,
      'is_knockout', true, 'page_start', 1, 'page_end', 1, 'evidence_quote', 'born not earlier than 2nd May 1996',
      'clause_ref', '3(I)', 'explainer', 'Born 2 May 1996 - 1 May 2005.', 'worked_example', null),
    jsonb_build_object('key', 'general-min-education', 'layer', 'baseline', 'replace_id', (select base from rg318_ids),
      'stream_id', '31800000-0000-0000-0000-0000000005a1', 'scope', 'all', 'rule_type', 'education_min_level',
      'value_num', null, 'value_text', 'post_graduate', 'value_json', null,
      'is_knockout', true, 'page_start', 2, 'page_end', 2, 'evidence_quote', 'Post-Graduation in any discipline',
      'clause_ref', '3(II)', 'explainer', 'A post-graduation.', 'worked_example', null)));

select pg_temp._rg318_expect(
  $$select public.commit_eligibility_pack('31800000-0000-0000-0000-000000000102',
      (select plan from rg318_plan where name = 'second'), false, 'rg318 second pack, no supersede',
      '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid')$$,
  'P0409', 'verified_rules_exist', 'verified rules block a commit without supersede');
select pg_temp._rg318_assert(
  (select status = 'ready' from public.eligibility_pack_imports where id = '31800000-0000-0000-0000-000000000102')
  and (select count(*) = 2 from public.exam_cycle_stream_eligibility
        where exam_cycle_id = '31800000-0000-0000-0000-0000000000c1' and reviewer_status = 'verified'),
  'the refused commit changed nothing');

select public.commit_eligibility_pack('31800000-0000-0000-0000-000000000102',
  (select plan from rg318_plan where name = 'second'), true, 'rg318 second pack supersedes',
  '31800000-0000-0000-0000-0000000000a1', 'rg318-operator@example.invalid');

select pg_temp._rg318_assert(
  (select reviewer_status = 'draft' and value_json->>'age_as_on' = '2026-05-01'
          and pack_import_id = '31800000-0000-0000-0000-000000000102'
          and evidence_verified_at is not null and verified_by is null
     from public.exam_cycle_stream_eligibility where id::text = (select dob from rg318_ids))
  and (select reviewer_status = 'archived'
     from public.exam_cycle_stream_eligibility where id::text = (select posts from rg318_ids))
  and (select reviewer_status = 'draft' and value_text = 'post_graduate'
          and pack_import_id = '31800000-0000-0000-0000-000000000102'
     from public.exam_eligibility_rules where id::text = (select base from rg318_ids)),
  'supersede replaces same-key rules in place as drafts and archives the dropped rule');
select pg_temp._rg318_assert(
  (select count(*) = 2 and bool_and(old_value->>'reviewer_status' = 'verified')
     from public.admin_audit_logs where action = 'eligibility_pack.replace_rule')
  and (select old_value->'value_json'->>'age_as_on' = '2026-04-01' from public.admin_audit_logs
        where action = 'eligibility_pack.replace_rule' and entity_id = (select dob from rg318_ids))
  and exists (select 1 from public.admin_audit_logs
        where action = 'eligibility_cycle_rule.review' and entity_id = (select posts from rg318_ids)
          and new_value->>'to_status' = 'archived')
  and (select jsonb_array_length(report->'commit'->'superseded') = 3
         from public.eligibility_pack_imports where id = '31800000-0000-0000-0000-000000000102'),
  'superseded rules are audited with the row they replaced');

-- ── 6. Access ───────────────────────────────────────────────────────────────
select pg_temp._rg318_assert(
  (select relrowsecurity from pg_class where oid = 'public.eligibility_pack_imports'::regclass)
  and not has_table_privilege('anon', 'public.eligibility_pack_imports', 'select')
  and not has_table_privilege('authenticated', 'public.eligibility_pack_imports', 'select, insert, update, delete')
  and has_table_privilege('service_role', 'public.eligibility_pack_imports', 'select'),
  'eligibility_pack_imports: RLS on, service-role only');
select pg_temp._rg318_assert(
  not has_function_privilege('anon', 'public.commit_eligibility_pack(text, jsonb, boolean, text, text, text)', 'execute')
  and not has_function_privilege('authenticated', 'public.review_exam_cycle(text, text, text, text, text, text, text)', 'execute')
  and not has_function_privilege('authenticated', 'public.review_syllabus_document(text, text, text, text, text, text, text)', 'execute')
  and not has_function_privilege('authenticated', 'public.review_exam_eligibility_rule(text, text, text, text, text, text, text)', 'execute')
  and not has_function_privilege('authenticated', 'public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text, text)', 'execute')
  and has_function_privilege('service_role', 'public.review_exam_cycle(text, text, text, text, text, text, text)', 'execute')
  and (select count(*) = 4 from pg_proc p join pg_namespace n on n.oid = p.pronamespace
        where n.nspname = 'public' and p.proname in ('review_syllabus_document', 'review_exam_eligibility_rule',
              'review_exam_cycle', 'review_exam_cycle_eligibility_rule')),
  'functions are service-role only and each review function has exactly one signature');

do $$ begin raise notice 'ALL RG318 CHECKS COMPLETE'; end $$;

ROLLBACK;
