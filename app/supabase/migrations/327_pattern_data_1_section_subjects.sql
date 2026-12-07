-- 327_pattern_data_1_section_subjects.sql
--
-- PATTERN-DATA-1 — exam pattern packs + section subject mapping (D9, D10).
--
-- Additive, one transaction:
--   A. exam_phase_section_subjects — the subjects a section draws from. The
--      section's own subject_id stays its PRIMARY subject; this table adds the
--      others (e.g. SSC CGL Tier-II Paper-I Section-I: Mathematical Abilities +
--      Reasoning). RLS on; authenticated read like exam_phase_sections (035);
--      no client writes. Backfilled with one primary row per existing section,
--      and kept in step with exam_phase_sections.subject_id by a trigger so a
--      section written by any other path still has exactly one primary row.
--   B. pattern_pack_imports — one row per staged pack, mirroring the
--      competition-pack import table (321 §A), plus the 'reviewed' status and the
--      stored plan (plan, plan_sha256) the evidence check built.
--   C. commit_pattern_pack() — applies a ready import's STORED plan in one
--      transaction: phase pattern fields, sections upserted by (exam_phase_id,
--      primary subject_id, section_label) within the phase's stream — or, for a
--      section naming replaces_section_label, the live row with that label
--      updated in place — mapping rows replaced, one audit row.
--
-- Section deletion rule (CRITICAL): the pack is authoritative for the phases
-- it lists, but a section is NEVER deleted while anything references it.
-- exam_topic_coverage.section_id cascades on delete (030), so deleting a
-- referenced section would silently drop coverage; pyq_questions, pyq_stimuli
-- (223) and mock_question_bank (229) null out. A section absent from the pack
-- that any of those reference would be left beside the pack's own section — a
-- duplicate the selector and readiness would both count — so it BLOCKS the
-- commit ('orphan_referenced_blocks_commit', whole transaction rolled back);
-- the pack must name it in replaces_section_label instead. An elective section
-- (287, selection_kind='elective') is left in place and reported
-- 'orphan_elective': packs do not model optional papers. Only an unreferenced
-- compulsory section absent from the pack is deleted, and only when the stored
-- plan listed it for deletion.
--
-- The plan is built by the importer (so the negative-marking normalisation
-- lives in one place, app/exam_intelligence/pattern_packs/normalise.py) and
-- STORED on the import by the evidence check, which shows it to the operator.
-- The commit rebuilds it from the stored pack and the live rows and refuses
-- with 'plan_drift' when its sha256 differs from the stored one; the RPC reads
-- the stored plan (never a caller-supplied one), re-validates every phase and
-- subject against the import's exam and cycle, and refuses with 'plan_drift'
-- when a section resolves to a live row other than the one the plan names.

BEGIN;

-- ── A. exam_phase_section_subjects ──────────────────────────────────────────
create table if not exists public.exam_phase_section_subjects (
  section_id  uuid not null references public.exam_phase_sections(id) on delete cascade,
  subject_id  uuid not null references public.subjects(id) on delete restrict,
  is_primary  boolean not null default false,
  created_at  timestamptz not null default now(),
  primary key (section_id, subject_id)
);

-- At most one primary subject per section.
create unique index if not exists exam_phase_section_subjects_one_primary_uidx
  on public.exam_phase_section_subjects(section_id) where is_primary;
create index if not exists idx_exam_phase_section_subjects_subject
  on public.exam_phase_section_subjects(subject_id);

alter table public.exam_phase_section_subjects enable row level security;
revoke all on table public.exam_phase_section_subjects from anon, authenticated;
grant select on table public.exam_phase_section_subjects to authenticated;
grant all on table public.exam_phase_section_subjects to service_role;

drop policy if exists exam_phase_section_subjects_read_authenticated on public.exam_phase_section_subjects;
create policy exam_phase_section_subjects_read_authenticated on public.exam_phase_section_subjects
  for select to authenticated using (true);

comment on table public.exam_phase_section_subjects is
  'PATTERN-DATA-1: subjects a section draws from; is_primary mirrors exam_phase_sections.subject_id. '
  'Written by commit_pattern_pack and the primary-sync trigger only.';

-- Backfill: one primary row per existing section.
insert into public.exam_phase_section_subjects (section_id, subject_id, is_primary)
select s.id, s.subject_id, true
from public.exam_phase_sections s
on conflict (section_id, subject_id) do update set is_primary = true;

-- Keep the primary row in step with exam_phase_sections.subject_id for sections
-- written by any path (CMS, bulk import). SECURITY DEFINER: the clients that
-- may write sections cannot write this table.
create or replace function public._exam_phase_section_subjects_sync_primary()
returns trigger
language plpgsql
security definer
set search_path = public
as $fn$
begin
  if tg_op = 'UPDATE' then
    if new.subject_id is not distinct from old.subject_id then
      return new;
    end if;
    delete from public.exam_phase_section_subjects
     where section_id = new.id and is_primary;
  end if;
  insert into public.exam_phase_section_subjects (section_id, subject_id, is_primary)
  values (new.id, new.subject_id, true)
  on conflict (section_id, subject_id) do update set is_primary = true;
  return new;
end;
$fn$;

revoke execute on function public._exam_phase_section_subjects_sync_primary() from public, anon, authenticated;

drop trigger if exists trg_exam_phase_section_subjects_sync_primary on public.exam_phase_sections;
create trigger trg_exam_phase_section_subjects_sync_primary
  after insert or update of subject_id on public.exam_phase_sections
  for each row execute function public._exam_phase_section_subjects_sync_primary();

-- ── B. pattern_pack_imports ─────────────────────────────────────────────────
create table if not exists public.pattern_pack_imports (
  id            uuid primary key default gen_random_uuid(),
  exam_id       uuid not null references public.exams(id) on delete cascade,
  exam_cycle_id uuid not null references public.exam_cycles(id) on delete cascade,
  pack_sha256   text not null check (pack_sha256 ~ '^[0-9a-f]{64}$'),
  pdf_sha256    text not null check (pdf_sha256 ~ '^[0-9a-f]{64}$'),
  document_id   uuid references public.document_assets(id) on delete restrict,
  status        text not null default 'staged'
    check (status in ('staged','awaiting_extraction','ready','committed','reviewed','failed','superseded')),
  pack          jsonb not null,
  report        jsonb not null default '{}'::jsonb,
  plan          jsonb,
  plan_sha256   text check (plan_sha256 is null or plan_sha256 ~ '^[0-9a-f]{64}$'),
  created_by    uuid references auth.users(id) on delete set null,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now(),
  committed_at  timestamptz,
  reviewed_at   timestamptz
);

-- The stored plan (set by the evidence check; read by commit_pattern_pack).
alter table public.pattern_pack_imports add column if not exists plan jsonb;
alter table public.pattern_pack_imports add column if not exists plan_sha256 text
  check (plan_sha256 is null or plan_sha256 ~ '^[0-9a-f]{64}$');

-- One live import per (cycle, pack bytes): re-staging the same pack finds it.
create unique index if not exists pattern_pack_imports_live_uidx
  on public.pattern_pack_imports(exam_cycle_id, pack_sha256)
  where status in ('staged','awaiting_extraction','ready','committed','reviewed');
create index if not exists idx_pattern_pack_imports_cycle_pdf
  on public.pattern_pack_imports(exam_cycle_id, pdf_sha256);
create index if not exists idx_pattern_pack_imports_document
  on public.pattern_pack_imports(document_id) where document_id is not null;

alter table public.pattern_pack_imports enable row level security;
revoke all on table public.pattern_pack_imports from anon, authenticated;
grant all on table public.pattern_pack_imports to service_role;

-- ── C. commit_pattern_pack ──────────────────────────────────────────────────
-- pattern_pack_imports.plan (built and stored by the importer's evidence check):
--   phases [{phase_slug, exam_phase_id, answer_mode, total_questions, total_marks,
--            duration_mins, negative_marking, negative_marking_source,
--            delete_section_ids: [uuid, ...],
--            sections: [{key, section_id, section_label, replaces_section_label,
--                        sort_order, answer_mode, question_count, marks,
--                        duration_mins, negative_marking, negative_marking_source,
--                        marks_per_question_varies,
--                        primary_subject_id, subject_ids: [uuid, ...]}]}]
--
-- Phase fields: a null plan value keeps the live value. Section fields: the
-- pack is authoritative (null clears). negative_marking is already the signed
-- per-question string ("-0.6667", "-0.5000", "0"), or null for a section whose
-- marks per question vary (metadata.marks_per_question_varies = true).
drop function if exists public.commit_pattern_pack(text, jsonb, text, text, text);

create or replace function public.commit_pattern_pack(
    p_import_id   text,
    p_reason      text,
    p_actor_id    text,
    p_actor_email text
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    v_imp          pattern_pack_imports%rowtype;
    v_plan         jsonb;
    v_phase        jsonb;
    v_sec          jsonb;
    v_subject      text;
    v_reason       text;
    v_phase_id     uuid;
    v_phase_stream uuid;
    v_primary      uuid;
    v_section_id   uuid;
    v_replaces     text;
    v_matches      integer;
    v_action       text;
    v_keep         uuid[];
    v_row          record;
    v_refs         text[];
    v_to_delete    uuid[];
    v_phase_out    jsonb;
    v_sections     jsonb;
    v_deleted      jsonb;
    v_orph_ref     jsonb;
    v_orph_elec    jsonb;
    v_phases_out   jsonb := '[]'::jsonb;
    v_commit       jsonb;
begin
    if p_reason is null or length(trim(p_reason)) < 8 or length(trim(p_reason)) > 500 then
        raise exception 'invalid_reason: reason must be 8-500 characters' using errcode = 'P0422';
    end if;
    v_reason := trim(p_reason);
    if p_actor_id is null then
        raise exception 'actor_missing: a commit needs its author' using errcode = 'P0422';
    end if;

    select * into v_imp from public.pattern_pack_imports
    where id = p_import_id::uuid for update;
    if not found then
        raise exception 'not_found: pattern pack import % does not exist', p_import_id using errcode = 'P0404';
    end if;
    if v_imp.status <> 'ready' then
        raise exception 'import_not_ready: status is %', v_imp.status using errcode = 'P0409';
    end if;
    v_plan := v_imp.plan;
    if v_plan is null or v_imp.plan_sha256 is null then
        raise exception 'plan_missing: run the evidence check to build and store the plan'
            using errcode = 'P0409';
    end if;
    if jsonb_typeof(v_plan->'phases') is distinct from 'array'
       or jsonb_array_length(v_plan->'phases') = 0 then
        raise exception 'invalid_plan: no phases' using errcode = 'P0422';
    end if;

    for v_phase in select * from jsonb_array_elements(v_plan->'phases') loop
        -- 1. The phase must already exist on the import's exam cycle.
        v_phase_id := null;
        select id, stream_id into v_phase_id, v_phase_stream
        from public.exam_phases
        where id = (v_phase->>'exam_phase_id')::uuid
          and exam_id = v_imp.exam_id and exam_cycle_id = v_imp.exam_cycle_id
        for update;
        if v_phase_id is null then
            raise exception 'phase_not_in_cycle: % (%) is not a phase of cycle %',
                v_phase->>'phase_slug', v_phase->>'exam_phase_id', v_imp.exam_cycle_id
                using errcode = 'P0409';
        end if;

        update public.exam_phases
           set total_questions  = coalesce((v_phase->>'total_questions')::integer, total_questions),
               total_marks      = coalesce((v_phase->>'total_marks')::numeric, total_marks),
               duration_mins    = coalesce((v_phase->>'duration_mins')::integer, duration_mins),
               negative_marking = coalesce(v_phase->>'negative_marking', negative_marking),
               metadata = coalesce(metadata, '{}'::jsonb) || jsonb_strip_nulls(jsonb_build_object(
                   'answer_mode', v_phase->>'answer_mode',
                   'negative_marking_source', v_phase->'negative_marking_source',
                   'pattern_pack_import_id', v_imp.id::text)),
               updated_at = now()
         where id = v_phase_id;

        -- 2. Sections: the live row named by replaces_section_label, else the one
        --    matching (phase, primary subject, label), in the phase's stream.
        v_keep := array[]::uuid[];
        v_sections := '[]'::jsonb;
        for v_sec in select * from jsonb_array_elements(coalesce(v_phase->'sections', '[]'::jsonb)) loop
            v_primary := (v_sec->>'primary_subject_id')::uuid;
            if jsonb_typeof(v_sec->'subject_ids') is distinct from 'array'
               or v_sec->'subject_ids'->>0 is distinct from v_primary::text then
                raise exception 'invalid_plan: section % must list its primary subject first', v_sec->>'key'
                    using errcode = 'P0422';
            end if;
            for v_subject in select * from jsonb_array_elements_text(v_sec->'subject_ids') loop
                if not exists (select 1 from public.subjects where id = v_subject::uuid) then
                    raise exception 'subject_not_found: % (section %)', v_subject, v_sec->>'key'
                        using errcode = 'P0409';
                end if;
            end loop;

            v_section_id := null;
            v_replaces := nullif(v_sec->>'replaces_section_label', '');
            if v_replaces is not null then
                select count(*) into v_matches from public.exam_phase_sections
                where exam_phase_id = v_phase_id and section_label = v_replaces
                  and stream_id is not distinct from v_phase_stream;
                if v_matches = 0 then
                    raise exception 'replace_target_missing: section % replaces "%", which phase % does not have',
                        v_sec->>'key', v_replaces, v_phase->>'phase_slug' using errcode = 'P0409';
                elsif v_matches > 1 then
                    raise exception 'replace_target_ambiguous: % live sections of phase % are labelled "%"',
                        v_matches, v_phase->>'phase_slug', v_replaces using errcode = 'P0409';
                end if;
                select id into v_section_id from public.exam_phase_sections
                where exam_phase_id = v_phase_id and section_label = v_replaces
                  and stream_id is not distinct from v_phase_stream
                for update;
            else
                select id into v_section_id from public.exam_phase_sections
                where exam_phase_id = v_phase_id and subject_id = v_primary
                  and section_label = v_sec->>'section_label'
                  and stream_id is not distinct from v_phase_stream
                for update;
            end if;

            -- The plan the operator saw named this row (or none): anything else
            -- means the live sections changed after the check.
            if (v_sec->>'section_id') is distinct from v_section_id::text then
                raise exception 'plan_drift: section % resolves to % but the stored plan says %',
                    v_sec->>'key', coalesce(v_section_id::text, 'a new row'),
                    coalesce(v_sec->>'section_id', 'a new row') using errcode = 'P0409';
            end if;
            if v_section_id = any(v_keep) then
                raise exception 'replace_target_taken: section % resolves to a live section another section of the pack already claims',
                    v_sec->>'key' using errcode = 'P0409';
            end if;

            if v_section_id is null then
                insert into public.exam_phase_sections (
                    exam_phase_id, subject_id, section_label, question_count, marks, duration_mins,
                    negative_marking, sort_order, stream_id, metadata)
                values (
                    v_phase_id, v_primary, v_sec->>'section_label',
                    (v_sec->>'question_count')::integer, (v_sec->>'marks')::numeric,
                    (v_sec->>'duration_mins')::integer, v_sec->>'negative_marking',
                    coalesce((v_sec->>'sort_order')::integer, 0), v_phase_stream,
                    jsonb_strip_nulls(jsonb_build_object(
                        'answer_mode', v_sec->>'answer_mode',
                        'negative_marking_source', v_sec->'negative_marking_source',
                        'marks_per_question_varies',
                            case when (v_sec->>'marks_per_question_varies')::boolean then true end,
                        'pattern_pack_import_id', v_imp.id::text)))
                returning id into v_section_id;
                v_action := 'inserted';
            else
                -- In place: label and primary subject too (a replaced section
                -- keeps its id, so its coverage and question references stay).
                update public.exam_phase_sections
                   set section_label    = v_sec->>'section_label',
                       subject_id       = v_primary,
                       question_count   = (v_sec->>'question_count')::integer,
                       marks            = (v_sec->>'marks')::numeric,
                       duration_mins    = (v_sec->>'duration_mins')::integer,
                       negative_marking = v_sec->>'negative_marking',
                       sort_order       = coalesce((v_sec->>'sort_order')::integer, sort_order),
                       metadata = (coalesce(metadata, '{}'::jsonb)
                                   - 'negative_marking_source' - 'marks_per_question_varies')
                                  || jsonb_strip_nulls(jsonb_build_object(
                                      'answer_mode', v_sec->>'answer_mode',
                                      'negative_marking_source', v_sec->'negative_marking_source',
                                      'marks_per_question_varies',
                                          case when (v_sec->>'marks_per_question_varies')::boolean then true end,
                                      'pattern_pack_import_id', v_imp.id::text)),
                       updated_at = now()
                 where id = v_section_id;
                v_action := case when v_replaces is not null then 'replaced' else 'updated' end;
            end if;
            v_sections := v_sections || jsonb_strip_nulls(jsonb_build_object(
                'key', v_sec->>'key', 'section_id', v_section_id, 'action', v_action,
                'replaced_label', v_replaces));

            -- 3. Mapping rows: replaced wholesale, primary first.
            delete from public.exam_phase_section_subjects where section_id = v_section_id;
            insert into public.exam_phase_section_subjects (section_id, subject_id, is_primary)
            select v_section_id, s::uuid, s::uuid = v_primary
            from jsonb_array_elements_text(v_sec->'subject_ids') as s;

            v_keep := v_keep || v_section_id;
        end loop;

        -- 4. Sections of this phase (same stream) absent from the pack. Classify
        --    every one first: a referenced one blocks the whole commit before
        --    anything is deleted.
        v_deleted := '[]'::jsonb;
        v_orph_ref := '[]'::jsonb;
        v_orph_elec := '[]'::jsonb;
        v_to_delete := array[]::uuid[];
        for v_row in
            select s.id, s.section_label, s.subject_id, s.selection_kind
            from public.exam_phase_sections s
            where s.exam_phase_id = v_phase_id
              and s.stream_id is not distinct from v_phase_stream
              and not (s.id = any(v_keep))
            order by s.sort_order, s.section_label
            for update
        loop
            v_refs := array[]::text[];
            if exists (select 1 from public.exam_topic_coverage where section_id = v_row.id) then
                v_refs := v_refs || 'exam_topic_coverage'::text;
            end if;
            if exists (select 1 from public.pyq_questions where section_id = v_row.id) then
                v_refs := v_refs || 'pyq_questions'::text;
            end if;
            if exists (select 1 from public.pyq_stimuli where section_id = v_row.id) then
                v_refs := v_refs || 'pyq_stimuli'::text;
            end if;
            if exists (select 1 from public.mock_question_bank where section_id = v_row.id) then
                v_refs := v_refs || 'mock_question_bank'::text;
            end if;

            if cardinality(v_refs) > 0 then
                v_orph_ref := v_orph_ref || jsonb_build_object(
                    'section_id', v_row.id, 'section_label', v_row.section_label,
                    'subject_id', v_row.subject_id, 'referenced_by', to_jsonb(v_refs));
            elsif v_row.selection_kind = 'elective' then
                v_orph_elec := v_orph_elec || jsonb_build_object(
                    'section_id', v_row.id, 'section_label', v_row.section_label,
                    'subject_id', v_row.subject_id);
            else
                if not (coalesce(v_phase->'delete_section_ids', '[]'::jsonb) ? v_row.id::text) then
                    raise exception 'plan_drift: section % (%) of phase % would be deleted but the stored plan does not list it',
                        v_row.id, v_row.section_label, v_phase->>'phase_slug' using errcode = 'P0409';
                end if;
                v_to_delete := v_to_delete || v_row.id;
                v_deleted := v_deleted || jsonb_build_object(
                    'section_id', v_row.id, 'section_label', v_row.section_label,
                    'subject_id', v_row.subject_id);
            end if;
        end loop;

        if jsonb_array_length(v_orph_ref) > 0 then
            raise exception 'orphan_referenced_blocks_commit: phase % would keep referenced sections the pack does not list (name them in replaces_section_label): %',
                v_phase->>'phase_slug', v_orph_ref::text using errcode = 'P0409';
        end if;
        if cardinality(v_to_delete) > 0 then
            delete from public.exam_phase_sections where id = any(v_to_delete);
        end if;

        v_phase_out := jsonb_build_object(
            'phase_slug', v_phase->>'phase_slug', 'exam_phase_id', v_phase_id,
            'sections', v_sections, 'deleted', v_deleted, 'orphan_elective', v_orph_elec);
        v_phases_out := v_phases_out || v_phase_out;
    end loop;

    v_commit := jsonb_build_object(
        'phases',       v_phases_out,
        'plan_sha256',  v_imp.plan_sha256,
        'committed_at', now(),
        'committed_by', p_actor_id,
        'reason',       v_reason);

    update public.pattern_pack_imports
       set status = 'committed', committed_at = now(), updated_at = now(),
           report = report || jsonb_build_object('commit', v_commit)
     where id = v_imp.id;

    insert into public.admin_audit_logs (
        actor_id, actor_email, action, entity_type, entity_id, new_value, notes)
    values (p_actor_id::uuid, p_actor_email, 'pattern_pack.commit',
            'pattern_pack_import', v_imp.id::text, v_commit, 'admin_exam_intelligence');

    return jsonb_build_object('ok', true, 'import_id', v_imp.id, 'commit', v_commit);
end;
$$;

revoke execute on function public.commit_pattern_pack(text, text, text, text) from public;
revoke execute on function public.commit_pattern_pack(text, text, text, text) from anon;
revoke execute on function public.commit_pattern_pack(text, text, text, text) from authenticated;
grant  execute on function public.commit_pattern_pack(text, text, text, text) to service_role;

notify pgrst, 'reload schema';

COMMIT;
