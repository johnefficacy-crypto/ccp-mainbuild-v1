-- 363_pack_sel_1_selection_kind.sql
--
-- PACK-SEL-1 — elective and qualifying sections in pattern packs and mocks.
--
-- exam_phase_sections already carries selection_kind / elective_group
-- (migration 287, OPT-CHOICE-01). No column is added. This migration:
--
--   A. widens the selection_kind check to ('compulsory', 'elective',
--      'qualifying'). Existing rows are untouched: every one is 'compulsory'
--      or 'elective' already.
--   B. restates the pair check as "an elective section has a group" (287 wrote
--      it as "compulsory, or has a group", which would demand a group of a
--      qualifying section).
--   C. replaces commit_pattern_pack (333) so a plan section that names
--      selection_kind writes selection_kind / elective_group to the section,
--      and marks a pack elective with metadata.elective_choice = 'per_mock':
--      the aspirant picks it at mock start (E2), so Study OS scope keeps every
--      section of the group on the roadmap (E6) instead of hiding it behind a
--      user_exam_electives choice. A plan section without selection_kind
--      (every pack before PACK-SEL-1) writes exactly what 333 wrote and leaves
--      the live selection_kind / elective_group / elective_choice alone. Every
--      other line of the function is 333's, unchanged. Same signature,
--      security definer, pinned search_path and grants.
--
-- Idempotent. Apply BEFORE the PACK-SEL-1 code is deployed.

BEGIN;

-- ─── A. Three kinds ────────────────────────────────────────────────────────
alter table public.exam_phase_sections
    drop constraint if exists exam_phase_sections_selection_kind_check;
alter table public.exam_phase_sections
    add constraint exam_phase_sections_selection_kind_check
    check (selection_kind in ('compulsory', 'elective', 'qualifying'));

-- ─── B. An elective section names its group ───────────────────────────────
alter table public.exam_phase_sections
    drop constraint if exists exam_phase_sections_elective_group_check;
alter table public.exam_phase_sections
    add constraint exam_phase_sections_elective_group_check
    check (selection_kind <> 'elective' or elective_group is not null);

comment on column public.exam_phase_sections.selection_kind is
  'compulsory = every candidate sits it; elective = the candidate sits one '
  'section of its elective_group; qualifying = sat by everyone, scored '
  'separately, outside the total. Scope filtering keys on THIS, never on a '
  'subject slug or name.';

-- ─── C. commit_pattern_pack writes the selection fields ───────────────────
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
                    negative_marking, sort_order, stream_id, selection_kind, elective_group, metadata)
                values (
                    v_phase_id, v_primary, v_sec->>'section_label',
                    (v_sec->>'question_count')::integer, (v_sec->>'marks')::numeric,
                    (v_sec->>'duration_mins')::integer, v_sec->>'negative_marking',
                    coalesce((v_sec->>'sort_order')::integer, 0), v_phase_stream,
                    coalesce(v_sec->>'selection_kind', 'compulsory'), v_sec->>'elective_group',
                    jsonb_strip_nulls(jsonb_build_object(
                        'answer_mode', v_sec->>'answer_mode',
                        'negative_marking_source', v_sec->'negative_marking_source',
                        'marks_per_question_varies',
                            case when (v_sec->>'marks_per_question_varies')::boolean then true end,
                        'paper_label', v_sec->>'paper_label',
                        'paper_duration_mins', (v_sec->>'paper_duration_mins')::integer,
                        'elective_choice',
                            case when v_sec->>'selection_kind' = 'elective' then 'per_mock' end,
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
                       -- PACK-SEL-1: only a plan section that names selection_kind
                       -- writes it; any other keeps the live values.
                       selection_kind   = coalesce(v_sec->>'selection_kind', selection_kind),
                       elective_group   = case when v_sec ? 'selection_kind'
                                               then v_sec->>'elective_group' else elective_group end,
                       metadata = (coalesce(metadata, '{}'::jsonb)
                                   - 'negative_marking_source' - 'marks_per_question_varies'
                                   - 'paper_label' - 'paper_duration_mins'
                                   - (case when v_sec ? 'selection_kind' then 'elective_choice' else '' end))
                                  || jsonb_strip_nulls(jsonb_build_object(
                                      'answer_mode', v_sec->>'answer_mode',
                                      'negative_marking_source', v_sec->'negative_marking_source',
                                      'marks_per_question_varies',
                                          case when (v_sec->>'marks_per_question_varies')::boolean then true end,
                                      'paper_label', v_sec->>'paper_label',
                                      'paper_duration_mins', (v_sec->>'paper_duration_mins')::integer,
                                      'elective_choice',
                                          case when v_sec->>'selection_kind' = 'elective' then 'per_mock' end,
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
