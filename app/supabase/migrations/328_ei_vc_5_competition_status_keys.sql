-- 328_ei_vc_5_competition_status_keys.sql
--
-- EI-VC-5 — advertised vacancies and "cutoffs not published" (VC-D29, VC-D30).
--
-- A competition pack's cycle_summary metric may carry four status keys:
--   vacancy_basis                 final | advertised (absent + vacancy_total = final)
--   cutoffs_status                not_published
--   cutoffs_status_note           where it was searched (<= 300 characters)
--   cutoffs_not_published_phases  phase slugs, when only some phases are unpublished
-- The importer puts each, when present, on the plan's metric item; commit
-- copies them into exam_competition_metrics.metadata. They are claims about the
-- document, not values: they need no evidence row, and the review gate
-- (cms_review_competition_metric, 319) is unchanged — it already publishes a
-- cycle_summary whose vacancy_total is NULL and whose maps are empty.
--
-- commit_competition_pack is re-created from its latest definition (321; 323
-- only pinned two trigger functions' search_path). The body is byte-identical
-- but for the metadata expression of the metric insert, which now appends the
-- four keys (nulls stripped, so absent keys are not written). search_path and
-- grants are unchanged; the grants are restated as in 321.

BEGIN;

create or replace function public.commit_competition_pack(
    p_import_id   text,
    p_plan        jsonb,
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
    v_imp        competition_pack_imports%rowtype;
    v_asset_id   uuid;
    v_item       jsonb;
    v_ev         jsonb;
    v_reason     text;
    v_kind       text;
    v_ev_kind    text;
    v_label      text;
    v_stream_id  uuid;
    v_phase_id   uuid;
    v_metric_id  uuid;
    v_cat_id     uuid;
    v_claim      jsonb;
    v_page       integer;
    v_map        jsonb  := '{}'::jsonb;
    v_created    uuid[] := array[]::uuid[];
    v_reused     uuid[] := array[]::uuid[];
    v_occupied   jsonb  := '[]'::jsonb;
    v_metrics    jsonb  := '[]'::jsonb;
    v_ev_count   integer := 0;
    v_commit     jsonb;
begin
    if p_reason is null or length(trim(p_reason)) < 8 or length(trim(p_reason)) > 500 then
        raise exception 'invalid_reason: reason must be 8-500 characters' using errcode = 'P0422';
    end if;
    v_reason := trim(p_reason);
    if p_actor_id is null then
        raise exception 'actor_missing: a commit needs its author' using errcode = 'P0422';
    end if;

    select * into v_imp from public.competition_pack_imports
    where id = p_import_id::uuid for update;
    if not found then
        raise exception 'not_found: competition pack import % does not exist', p_import_id using errcode = 'P0404';
    end if;
    if v_imp.status <> 'ready' then
        raise exception 'import_not_ready: status is %', v_imp.status using errcode = 'P0409';
    end if;
    select id into v_asset_id from public.document_assets where id = v_imp.document_id;
    if v_asset_id is null then
        raise exception 'import_not_ready: the import has no registered document' using errcode = 'P0409';
    end if;

    -- The official-document evidence kind (216 CHECK): results-type notices are
    -- official_result; notifications and vacancy notices official_notification.
    v_ev_kind := case v_imp.pack->'source'->>'document_kind'
                   when 'cutoff_notice' then 'official_result'
                   when 'final_result'  then 'official_result'
                   when 'marks_notice'  then 'official_result'
                   else 'official_notification' end;
    v_label := v_imp.pack->'source'->>'title';

    -- 1. Streams: reuse an existing stream_key, otherwise create it active —
    --    a cutoff stream comes from the official document.
    for v_item in select * from jsonb_array_elements(coalesce(p_plan->'streams_create', '[]'::jsonb)) loop
        select id into v_stream_id from public.exam_streams
        where exam_id = v_imp.exam_id and stream_key = v_item->>'stream_key';
        if v_stream_id is null then
            insert into public.exam_streams (id, exam_id, stream_key, name, is_active, metadata)
            values ((v_item->>'id')::uuid, v_imp.exam_id, v_item->>'stream_key', v_item->>'name', true,
                    jsonb_build_object('provenance', 'competition_pack', 'pack_import_id', v_imp.id::text))
            returning id into v_stream_id;
            v_created := v_created || v_stream_id;
        else
            v_reused := v_reused || v_stream_id;
        end if;
        v_map := v_map || jsonb_build_object(v_item->>'id', v_stream_id::text);
        v_stream_id := null;
    end loop;

    -- 2. No supersede in v1: every target scope must be free of working
    --    (draft / pending_review) and current-published rows.
    for v_item in select * from jsonb_array_elements(coalesce(p_plan->'metrics', '[]'::jsonb)) loop
        v_stream_id := coalesce(v_map->>(v_item->>'stream_id'), v_item->>'stream_id')::uuid;
        v_phase_id := (v_item->>'exam_phase_id')::uuid;
        v_kind := case when v_phase_id is null then 'cycle_summary' else 'phase_cutoff' end;
        if exists (
            select 1 from public.exam_competition_metrics m
            where m.exam_id = v_imp.exam_id
              and m.exam_cycle_id = v_imp.exam_cycle_id
              and m.exam_phase_id is not distinct from v_phase_id
              and m.stream_id is not distinct from v_stream_id
              and m.metric_kind = v_kind
              and (m.reviewer_status in ('draft', 'pending_review') or m.is_current_published)
        ) then
            v_occupied := v_occupied || jsonb_build_object(
                'key', v_item->>'key', 'metric_kind', v_kind,
                'exam_phase_id', v_phase_id, 'stream_id', v_stream_id);
        end if;
    end loop;
    if jsonb_array_length(v_occupied) > 0 then
        raise exception 'scope_occupied: %', v_occupied::text using errcode = 'P0409';
    end if;

    -- 3. Metric rows (draft, v1) and their primary evidence.
    for v_item in select * from jsonb_array_elements(coalesce(p_plan->'metrics', '[]'::jsonb)) loop
        v_stream_id := coalesce(v_map->>(v_item->>'stream_id'), v_item->>'stream_id')::uuid;
        v_phase_id := (v_item->>'exam_phase_id')::uuid;
        v_kind := case when v_phase_id is null then 'cycle_summary' else 'phase_cutoff' end;
        select min((e->>'page_start')::integer) into v_page
        from jsonb_array_elements(v_item->'evidence') e;

        insert into public.exam_competition_metrics (
            exam_id, exam_cycle_id, exam_phase_id, stream_id, metric_kind, score_basis,
            vacancy_total, vacancy_by_category, breakdown_complete, cutoff_by_category,
            source_basis, source_kind, source_document_id, source_page,
            reviewer_status, version_no, pack_import_id, metadata
        ) values (
            v_imp.exam_id, v_imp.exam_cycle_id, v_phase_id, v_stream_id, v_kind,
            coalesce(v_item->>'score_basis', 'raw'),
            (v_item->>'vacancy_total')::integer,
            coalesce(case when jsonb_typeof(v_item->'vacancy_by_category') = 'object'
                          then v_item->'vacancy_by_category' end, '{}'::jsonb),
            coalesce((v_item->>'breakdown_complete')::boolean, false),
            coalesce(case when jsonb_typeof(v_item->'cutoff_by_category') = 'object'
                          then v_item->'cutoff_by_category' end, '{}'::jsonb),
            'official', 'bulk_import', v_asset_id, v_page,
            'draft', 1, v_imp.id,
            jsonb_build_object('pack_import_id', v_imp.id::text, 'pack_key', v_item->>'key')
              || jsonb_strip_nulls(jsonb_build_object(
                   'vacancy_basis',                v_item->'vacancy_basis',
                   'cutoffs_status',               v_item->'cutoffs_status',
                   'cutoffs_status_note',          v_item->'cutoffs_status_note',
                   'cutoffs_not_published_phases', v_item->'cutoffs_not_published_phases'))
        ) returning id into v_metric_id;

        for v_ev in select * from jsonb_array_elements(v_item->'evidence') loop
            v_cat_id := null;
            if v_ev->>'claim_field' <> 'vacancy_total' then
                select id into v_cat_id from public.reservation_categories
                where code = v_ev->>'category_code' and is_active;
                if v_cat_id is null then
                    raise exception 'unknown_category: % is not an active reservation category', v_ev->>'category_code'
                        using errcode = 'P0422';
                end if;
            end if;
            -- Exactly the keys cms_review_competition_metric reads.
            v_claim := case v_ev->>'claim_field'
                         when 'vacancy_total'       then jsonb_build_object('vacancy_total', v_ev->'claim_value')
                         when 'vacancy_by_category' then jsonb_build_object('count', v_ev->'claim_value')
                         when 'cutoff_by_category'  then jsonb_build_object('marks', v_ev->'claim_value')
                       end;
            if v_claim is null then
                raise exception 'invalid_plan: claim_field % is not packable', v_ev->>'claim_field'
                    using errcode = 'P0422';
            end if;
            insert into public.exam_competition_metric_evidence (
                metric_id, claim_field, reservation_category_id, evidence_kind, evidence_role,
                document_asset_id, source_label, source_page, source_excerpt, claim_value,
                created_by, metadata
            ) values (
                v_metric_id, v_ev->>'claim_field', v_cat_id, v_ev_kind, 'primary',
                v_asset_id, v_label, (v_ev->>'page_start')::integer, v_ev->>'quote', v_claim,
                p_actor_id::uuid,
                jsonb_build_object('pack_import_id', v_imp.id::text, 'pack_key', v_item->>'key',
                                   'page_end', (v_ev->>'page_end')::integer)
            );
            v_ev_count := v_ev_count + 1;
        end loop;

        v_metrics := v_metrics || jsonb_build_object(
            'key', v_item->>'key', 'id', v_metric_id, 'metric_kind', v_kind,
            'exam_phase_id', v_phase_id, 'stream_id', v_stream_id);
    end loop;

    v_commit := jsonb_build_object(
        'metrics',            v_metrics,
        'evidence_count',     v_ev_count,
        'evidence_kind',      v_ev_kind,
        'created_stream_ids', to_jsonb(v_created),
        'reused_stream_ids',  to_jsonb(v_reused),
        'committed_by',       p_actor_id,
        'reason',             v_reason);

    update public.competition_pack_imports
       set status = 'committed', committed_at = now(), updated_at = now(),
           report = report || jsonb_build_object('commit', v_commit)
     where id = v_imp.id;

    insert into public.admin_audit_logs (
        actor_id, actor_email, action, entity_type, entity_id, new_value, notes)
    values (p_actor_id::uuid, p_actor_email, 'competition_pack.commit',
            'competition_pack_import', v_imp.id::text, v_commit, 'admin_exam_intelligence');

    return jsonb_build_object('ok', true, 'import_id', v_imp.id, 'commit', v_commit);
end;
$$;

-- create or replace keeps existing grants; restated to match 321.
revoke execute on function public.commit_competition_pack(text, jsonb, text, text, text) from public;
revoke execute on function public.commit_competition_pack(text, jsonb, text, text, text) from anon;
revoke execute on function public.commit_competition_pack(text, jsonb, text, text, text) from authenticated;
grant  execute on function public.commit_competition_pack(text, jsonb, text, text, text) to service_role;

notify pgrst, 'reload schema';

COMMIT;
