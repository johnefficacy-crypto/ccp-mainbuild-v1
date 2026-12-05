-- 321_ei_vc_3_competition_packs.sql
--
-- EI-VC-3 — competition packs (decisions VC-D11..VC-D14).
--
-- Additive, one transaction:
--   A. competition_pack_imports — one row per staged pack, mirroring
--      eligibility_pack_imports (318 §B). RLS on, service-role only.
--   B. exam_competition_metrics.pack_import_id — the import a row came from.
--   C. commit_competition_pack() — applies a ready import in one transaction:
--      missing streams, draft metric rows, one primary evidence row per
--      populated value. Rows reach reviewed only through
--      cms_review_competition_metric (319), whose evidence gate reads exactly
--      the claim_value shapes written here. That function does not compare the
--      reviewer with the creator, so a single operator may submit and publish
--      (VC-D14) with no change to it.
--
-- No supersede path in v1: a target scope that already holds a working or
-- published row refuses the whole commit.

BEGIN;

-- ── A. competition_pack_imports ─────────────────────────────────────────────
create table if not exists public.competition_pack_imports (
  id            uuid primary key default gen_random_uuid(),
  exam_id       uuid not null references public.exams(id) on delete cascade,
  exam_cycle_id uuid not null references public.exam_cycles(id) on delete cascade,
  pack_sha256   text not null check (pack_sha256 ~ '^[0-9a-f]{64}$'),
  pdf_sha256    text not null check (pdf_sha256 ~ '^[0-9a-f]{64}$'),
  document_id   uuid references public.document_assets(id) on delete restrict,
  status        text not null default 'staged'
    check (status in ('staged','awaiting_extraction','ready','committed','failed','superseded')),
  pack          jsonb not null,
  report        jsonb not null default '{}'::jsonb,
  created_by    uuid references auth.users(id) on delete set null,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now(),
  committed_at  timestamptz
);

-- One pack per (exam, cycle, source PDF): re-staging the same pack finds the
-- live import; a different pack for the same PDF supersedes the uncommitted one.
create unique index if not exists competition_pack_imports_live_uidx
  on public.competition_pack_imports(exam_cycle_id, pack_sha256)
  where status in ('staged','awaiting_extraction','ready','committed');
create index if not exists idx_competition_pack_imports_cycle_pdf
  on public.competition_pack_imports(exam_cycle_id, pdf_sha256);
create index if not exists idx_competition_pack_imports_document
  on public.competition_pack_imports(document_id) where document_id is not null;

alter table public.competition_pack_imports enable row level security;
revoke all on table public.competition_pack_imports from anon, authenticated;
grant all on table public.competition_pack_imports to service_role;

-- ── B. Provenance column ────────────────────────────────────────────────────
alter table public.exam_competition_metrics
  add column if not exists pack_import_id uuid
    references public.competition_pack_imports(id) on delete set null;
create index if not exists idx_ecm_pack_import
  on public.exam_competition_metrics(pack_import_id) where pack_import_id is not null;

comment on column public.exam_competition_metrics.pack_import_id is
  'EI-VC-3: the competition_pack_imports row this metric was committed from (NULL for CMS rows).';

-- ── C. commit_competition_pack ──────────────────────────────────────────────
-- p_plan (built by the importer from the linted pack and the live rows):
--   streams_create [{id, stream_key, name}]
--   metrics        [{key, exam_phase_id, stream_id, score_basis, vacancy_total,
--                    vacancy_by_category, breakdown_complete, cutoff_by_category,
--                    evidence: [{claim_field, category_code, claim_value,
--                                page_start, page_end, quote}]}]
--
-- A planned stream whose stream_key now exists for the exam is reused (its id
-- replaces the planned one); a stream is never duplicated. metric_kind is
-- derived from exam_phase_id, as the CMS create contract does.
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

revoke execute on function public.commit_competition_pack(text, jsonb, text, text, text) from public;
revoke execute on function public.commit_competition_pack(text, jsonb, text, text, text) from anon;
revoke execute on function public.commit_competition_pack(text, jsonb, text, text, text) from authenticated;
grant  execute on function public.commit_competition_pack(text, jsonb, text, text, text) to service_role;

notify pgrst, 'reload schema';

COMMIT;
