-- 318_ei_vc_2_stream_cutoffs.sql
-- EI-VC-2 — stream-dimensioned cutoffs & vacancies, horizontal categories.
--
-- Locked decisions (EI-VC-2): VC-D1 exam_competition_metrics is the only
-- aspirant-facing cutoff/vacancy store; VC-D2 nullable stream_id (NULL =
-- exam-wide); VC-D4 horizontal categories pwbd_1..pwbd_5 + esm; VC-D6
-- score_basis raw|normalised.
--
-- Sections:
--   A  stream_id + score_basis columns
--   B  stream-belongs-to-exam trigger
--   C  the six scope unique indexes, re-keyed with the stream
--   D  functions that match a competition-metric scope, re-created from their
--      latest definition (216) with the stream predicate added:
--        cms_review_competition_metric          (216:1018)
--        cms_reopen_competition_metric_for_edit (216:1244)
--      and _ecm_guard_published_update (216:820), which freezes the two new
--      content columns on published rows.
--   E  horizontal reservation categories
--
-- Beyond the stream predicate, two bodies carry one further change each,
-- both required for correctness once streams and horizontal codes exist:
--   * reopen-for-edit copies stream_id and score_basis into the draft clone
--     (otherwise a reopened stream row would land in the exam-wide scope),
--     and source_kind (149's column, omitted by 216's clone, which reset
--     every reopened revision to the 'manual' default);
--   * the review RPC's vacancy-sum rule sums vertical codes only (PwBD/ESM
--     counts overlap the vertical split and would otherwise trip
--     vacancy_sum_exceeds_total).
--
-- Additive and idempotent where Postgres allows; existing rows keep
-- stream_id NULL (exam-wide) and score_basis 'raw'.

-- ═════════════════════════════════════════════════════════════════════════
-- A. Columns
-- ═════════════════════════════════════════════════════════════════════════

alter table public.exam_competition_metrics
  add column if not exists stream_id uuid
    references public.exam_streams(id) on delete restrict,
  add column if not exists score_basis text not null default 'raw';

do $$
begin
  if not exists (
    select 1 from pg_constraint
    where conrelid = 'public.exam_competition_metrics'::regclass
      and conname = 'ecm_score_basis_value'
  ) then
    alter table public.exam_competition_metrics
      add constraint ecm_score_basis_value
        check (score_basis in ('raw', 'normalised'));
  end if;
end $$;

create index if not exists idx_ecm_stream
  on public.exam_competition_metrics (stream_id)
  where stream_id is not null;

comment on column public.exam_competition_metrics.stream_id is
  'EI-VC-2 VC-D2: exam_streams row this cutoff/vacancy belongs to (stream, discipline or SSC post group). NULL = exam-wide. Must belong to the same exam (trg_ecm_check_stream).';
comment on column public.exam_competition_metrics.score_basis is
  'EI-VC-2 VC-D6: raw | normalised — the basis of every marks value on this row.';
comment on column public.exam_competition_metrics.cutoff_by_category is
  'Shape (EI-VC-2 VC-D5): {"<reservation_categories.code>": {"marks": number>=0, "max_marks"?: number>0, "sections"?: {"<section label>": number>=0}, "qualifying_only"?: boolean}}. No other keys (enforced in the FastAPI write path).';

-- ═════════════════════════════════════════════════════════════════════════
-- B. stream_id must belong to the row's exam
-- ═════════════════════════════════════════════════════════════════════════

create or replace function public._ecm_check_stream() returns trigger
language plpgsql as $fn$
begin
  if new.stream_id is not null
     and not exists (
       select 1 from public.exam_streams s
       where s.id = new.stream_id and s.exam_id = new.exam_id
     ) then
    raise exception 'exam_competition_metrics: stream_id % does not belong to exam_id %',
      new.stream_id, new.exam_id using errcode = 'P0422';
  end if;
  return new;
end;
$fn$;

drop trigger if exists trg_ecm_check_stream on public.exam_competition_metrics;
create trigger trg_ecm_check_stream
  before insert or update on public.exam_competition_metrics
  for each row execute function public._ecm_check_stream();

-- ═════════════════════════════════════════════════════════════════════════
-- C. Scope unique indexes (216:679-705) re-keyed with the stream.
--    NULL stream (exam-wide) is one scope, via the zero-uuid coalesce.
-- ═════════════════════════════════════════════════════════════════════════

drop index if exists public.ecm_current_pub_cycle_summary_uq;
create unique index ecm_current_pub_cycle_summary_uq
  on public.exam_competition_metrics (exam_id, exam_cycle_id, coalesce(stream_id, '00000000-0000-0000-0000-000000000000'::uuid))
  where metric_kind = 'cycle_summary' and is_current_published;

drop index if exists public.ecm_current_pub_phase_cutoff_uq;
create unique index ecm_current_pub_phase_cutoff_uq
  on public.exam_competition_metrics (exam_id, exam_cycle_id, coalesce(stream_id, '00000000-0000-0000-0000-000000000000'::uuid), exam_phase_id)
  where metric_kind = 'phase_cutoff' and is_current_published;

drop index if exists public.ecm_working_cycle_summary_uq;
create unique index ecm_working_cycle_summary_uq
  on public.exam_competition_metrics (exam_id, exam_cycle_id, coalesce(stream_id, '00000000-0000-0000-0000-000000000000'::uuid))
  where metric_kind = 'cycle_summary'
    and reviewer_status in ('draft', 'pending_review') and superseded_at is null;

drop index if exists public.ecm_working_phase_cutoff_uq;
create unique index ecm_working_phase_cutoff_uq
  on public.exam_competition_metrics (exam_id, exam_cycle_id, coalesce(stream_id, '00000000-0000-0000-0000-000000000000'::uuid), exam_phase_id)
  where metric_kind = 'phase_cutoff'
    and reviewer_status in ('draft', 'pending_review') and superseded_at is null;

drop index if exists public.ecm_version_cycle_summary_uq;
create unique index ecm_version_cycle_summary_uq
  on public.exam_competition_metrics (exam_id, exam_cycle_id, coalesce(stream_id, '00000000-0000-0000-0000-000000000000'::uuid), version_no)
  where metric_kind = 'cycle_summary';

drop index if exists public.ecm_version_phase_cutoff_uq;
create unique index ecm_version_phase_cutoff_uq
  on public.exam_competition_metrics (exam_id, exam_cycle_id, coalesce(stream_id, '00000000-0000-0000-0000-000000000000'::uuid), exam_phase_id, version_no)
  where metric_kind = 'phase_cutoff';

-- ═════════════════════════════════════════════════════════════════════════
-- D. Functions re-created from 216 with the stream added
-- ═════════════════════════════════════════════════════════════════════════

create or replace function public._ecm_guard_published_update() returns trigger
language plpgsql as $fn$
begin
  if old.reviewer_status in ('reviewed', 'locked') then
    if coalesce(current_setting('app.competition_lifecycle_rpc', true), '') <> 'true' then
      if new.exam_id is distinct from old.exam_id
         or new.exam_cycle_id is distinct from old.exam_cycle_id
         or new.exam_phase_id is distinct from old.exam_phase_id
         or new.metric_kind is distinct from old.metric_kind
         or new.vacancy_total is distinct from old.vacancy_total
         or new.vacancy_by_category is distinct from old.vacancy_by_category
         or new.applicant_count is distinct from old.applicant_count
         or new.selection_ratio is distinct from old.selection_ratio
         or new.cutoff_trend is distinct from old.cutoff_trend
         or new.difficulty_trend is distinct from old.difficulty_trend
         or new.cutoff_by_category is distinct from old.cutoff_by_category
         or new.difficulty_assessment is distinct from old.difficulty_assessment
         or new.competition_pressure_score is distinct from old.competition_pressure_score
         or new.source_basis is distinct from old.source_basis
         or new.confidence_score is distinct from old.confidence_score
         or new.breakdown_complete is distinct from old.breakdown_complete
         or new.metadata is distinct from old.metadata
         or new.version_no is distinct from old.version_no
         or new.supersedes_id is distinct from old.supersedes_id
         or new.stream_id is distinct from old.stream_id
         or new.score_basis is distinct from old.score_basis
      then
        raise exception 'published_row_immutable: exam_competition_metrics % is reviewer_status=% (published); content columns are frozen. Use the lifecycle RPC (reopen-for-edit clones a new draft revision instead of mutating this row).',
          old.id, old.reviewer_status
          using errcode = 'P0409';
      end if;
    end if;
  end if;
  return new;
end;
$fn$;

create or replace function public.cms_review_competition_metric(
    p_metric_id       uuid,
    p_expected_status text,
    p_new_status      text,
    p_reviewer_notes  text,
    p_actor_user_id   uuid,
    p_actor_email     text
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    v_row      exam_competition_metrics%rowtype;
    v_audit_id uuid;
    v_cat      text;
    v_cat_val  jsonb;
    v_sum      numeric;
begin
    if p_actor_user_id is null then
        raise exception 'missing_actor_id: p_actor_user_id must not be NULL' using errcode = 'P0422';
    end if;

    if p_new_status not in ('draft', 'pending_review', 'reviewed', 'locked', 'rejected') then
        raise exception 'invalid_target_status: % is not a recognised status', p_new_status using errcode = 'P0422';
    end if;

    select * into v_row from public.exam_competition_metrics where id = p_metric_id for update;
    if not found then
        raise exception 'not_found: metric % does not exist', p_metric_id using errcode = 'P0404';
    end if;

    if v_row.reviewer_status is distinct from p_expected_status then
        raise exception 'concurrent_modification: expected status=% but found %. Re-fetch and retry.',
            p_expected_status, v_row.reviewer_status using errcode = 'P0409';
    end if;

    -- Publication happens on pending_review -> reviewed (below), so
    -- reviewed/locked are BOTH published states (matches AGENTS.md
    -- "reviewed or locked feed the planner, locked preferred"). reviewed
    -- therefore has no direct path to rejected — once published, the only
    -- correction path is reopen-for-edit (clone-to-draft), never an in-place
    -- reject that would silently remove published availability.
    if not (
           (v_row.reviewer_status = 'draft'          and p_new_status in ('pending_review', 'rejected'))
        or (v_row.reviewer_status = 'pending_review' and p_new_status in ('reviewed', 'rejected', 'draft'))
        or (v_row.reviewer_status = 'reviewed'        and p_new_status = 'locked')
        or (v_row.reviewer_status = 'locked'          and p_new_status = 'reviewed')
        or (v_row.reviewer_status = 'rejected'        and p_new_status = 'draft')
    ) then
        raise exception 'transition_not_allowed: % -> % is not a permitted transition', v_row.reviewer_status, p_new_status
            using errcode = 'P0422';
    end if;

    if v_row.reviewer_status = 'locked' and p_new_status = 'reviewed'
       and nullif(trim(coalesce(p_reviewer_notes, '')), '') is null
    then
        raise exception 'invalid_reviewer_notes: reviewer_notes required when reopening a locked row'
            using errcode = 'P0422';
    end if;

    -- OD-2: a model_generated row may remain draft only. Before it can even
    -- be SUBMITTED for review, a human must attach evidence and rebase
    -- source_basis away from model_generated — gated on the submit
    -- transition itself, not on the later publish step.
    if v_row.reviewer_status = 'draft' and p_new_status = 'pending_review'
       and v_row.source_basis = 'model_generated'
    then
        raise exception 'model_generated_requires_evidence: attach primary evidence and change source_basis to official or reviewed_analysis before submitting a model_generated row for review'
            using errcode = 'P0422';
    end if;

    -- Publication gate: pending_review -> reviewed is where this row becomes
    -- the scope's current-published row (aspirant-visible). Every populated
    -- high-risk claim must have qualifying PRIMARY evidence whose
    -- claim_value matches the CURRENT parent value (stale evidence from a
    -- prior edit does not qualify) and whose cited source (when source_id is
    -- set) is trusted: active, verified, not discovery-only, not an
    -- aggregator (aggregators are discovery-only surfaces, never final
    -- official proof). reviewed_analysis may support difficulty_assessment
    -- only — it is never accepted as the sole primary evidence for an
    -- official vacancy/cutoff/pressure fact. reviewed -> locked is purely a
    -- lifecycle upgrade on the already-published row and repeats none of
    -- this (it was already validated when the row became reviewed).
    if v_row.reviewer_status = 'pending_review' and p_new_status = 'reviewed' then
        if v_row.vacancy_total is not null and not exists (
          select 1 from public.exam_competition_metric_evidence e
          left join public.source_registry sr on sr.id = e.source_id
          where e.metric_id = v_row.id and e.claim_field = 'vacancy_total' and e.evidence_role = 'primary'
            and e.evidence_kind <> 'reviewed_analysis'
            and (e.claim_value ->> 'vacancy_total')::numeric = v_row.vacancy_total
            and (e.source_id is null or (sr.is_active and sr.is_verified and not sr.discovery_only and sr.source_type <> 'aggregator'))
        ) then
            raise exception 'missing_or_stale_evidence: vacancy_total has no matching, source-trusted primary evidence' using errcode = 'P0422';
        end if;

        for v_cat, v_cat_val in select * from jsonb_each(v_row.vacancy_by_category) loop
            if not exists (
              select 1 from public.exam_competition_metric_evidence e
              join public.reservation_categories rc on rc.id = e.reservation_category_id
              left join public.source_registry sr on sr.id = e.source_id
              where e.metric_id = v_row.id and e.claim_field = 'vacancy_by_category' and e.evidence_role = 'primary'
                and e.evidence_kind <> 'reviewed_analysis'
                and rc.code = v_cat
                and (e.claim_value ->> 'count')::numeric = (v_cat_val::text)::numeric
                and (e.source_id is null or (sr.is_active and sr.is_verified and not sr.discovery_only and sr.source_type <> 'aggregator'))
            ) then
                raise exception 'missing_or_stale_evidence: vacancy_by_category[%] has no matching, source-trusted primary evidence', v_cat
                    using errcode = 'P0422';
            end if;
        end loop;

        for v_cat, v_cat_val in select * from jsonb_each(v_row.cutoff_by_category) loop
            if not exists (
              select 1 from public.exam_competition_metric_evidence e
              join public.reservation_categories rc on rc.id = e.reservation_category_id
              left join public.source_registry sr on sr.id = e.source_id
              where e.metric_id = v_row.id and e.claim_field = 'cutoff_by_category' and e.evidence_role = 'primary'
                and e.evidence_kind <> 'reviewed_analysis'
                and rc.code = v_cat
                and (e.claim_value ->> 'marks')::numeric = (v_cat_val ->> 'marks')::numeric
                and (e.source_id is null or (sr.is_active and sr.is_verified and not sr.discovery_only and sr.source_type <> 'aggregator'))
            ) then
                raise exception 'missing_or_stale_evidence: cutoff_by_category[%] has no matching, source-trusted primary evidence', v_cat
                    using errcode = 'P0422';
            end if;
        end loop;

        -- Descriptive only: difficulty_assessment may rely on reviewed_analysis.
        if v_row.difficulty_assessment <> '{}'::jsonb and not exists (
          select 1 from public.exam_competition_metric_evidence e
          where e.metric_id = v_row.id and e.claim_field = 'difficulty_assessment' and e.evidence_role = 'primary'
        ) then
            raise exception 'missing_evidence: difficulty_assessment has no primary evidence' using errcode = 'P0422';
        end if;

        if v_row.competition_pressure_score is not null and not exists (
          select 1 from public.exam_competition_metric_evidence e
          left join public.source_registry sr on sr.id = e.source_id
          where e.metric_id = v_row.id and e.claim_field = 'competition_pressure_score' and e.evidence_role = 'primary'
            and e.evidence_kind <> 'reviewed_analysis'
            and (e.claim_value ->> 'competition_pressure_score')::numeric = v_row.competition_pressure_score
            and (e.source_id is null or (sr.is_active and sr.is_verified and not sr.discovery_only and sr.source_type <> 'aggregator'))
        ) then
            raise exception 'missing_or_stale_evidence: competition_pressure_score has no matching, source-trusted primary evidence' using errcode = 'P0422';
        end if;

        -- Vacancy sum rule (OD-4).
        if v_row.vacancy_total is not null and v_row.vacancy_by_category <> '{}'::jsonb then
            select coalesce(sum((j.value::text)::numeric), 0) into v_sum
            from jsonb_each(v_row.vacancy_by_category) j
            join public.reservation_categories rc
              on rc.code = j.key and rc.category_axis = 'vertical';
            if v_sum > v_row.vacancy_total then
                raise exception 'vacancy_sum_exceeds_total: category sum % exceeds vacancy_total %', v_sum, v_row.vacancy_total
                    using errcode = 'P0422';
            end if;
            if v_sum < v_row.vacancy_total and v_row.breakdown_complete then
                raise exception 'vacancy_sum_incomplete: breakdown_complete=true but category sum % < vacancy_total %', v_sum, v_row.vacancy_total
                    using errcode = 'P0422';
            end if;
        end if;
    end if;

    perform set_config('app.competition_lifecycle_rpc', 'true', true);

    if p_new_status = 'reviewed' and v_row.reviewer_status = 'pending_review' then
        -- Publication: supersede any existing current-published row for this
        -- scope, then mark this one current. This is now the ONLY place
        -- supersession/is_current_published assignment happens.
        update public.exam_competition_metrics
        set superseded_at = now(), is_current_published = false
        where exam_id = v_row.exam_id
          and exam_cycle_id is not distinct from v_row.exam_cycle_id
          and exam_phase_id is not distinct from v_row.exam_phase_id
          and stream_id is not distinct from v_row.stream_id
          and metric_kind = v_row.metric_kind
          and is_current_published = true
          and id <> v_row.id;

        update public.exam_competition_metrics
        set reviewer_status = p_new_status,
            reviewed_by = p_actor_user_id,
            reviewed_at = now(),
            reviewer_notes = coalesce(p_reviewer_notes, reviewer_notes),
            is_current_published = true,
            updated_at = now()
        where id = p_metric_id
        returning * into v_row;
    else
        -- reviewed->locked / locked->reviewed keep whatever is_current_published
        -- state the row already carries (both are published states); every
        -- other transition here (draft->pending_review, pending_review-
        -- >draft|rejected, rejected->draft) never had it set in the first
        -- place (enforced by ecm_current_published_state), so it is simply
        -- left untouched rather than reassigned.
        update public.exam_competition_metrics
        set reviewer_status = p_new_status,
            reviewed_by = p_actor_user_id,
            reviewed_at = now(),
            reviewer_notes = coalesce(p_reviewer_notes, reviewer_notes),
            updated_at = now()
        where id = p_metric_id
        returning * into v_row;
    end if;

    perform set_config('app.competition_lifecycle_rpc', 'false', true);

    insert into public.admin_audit_logs (
        actor_id, actor_email, admin_user_id, action, entity_type, entity_id,
        old_value, new_value, notes
    ) values (
        p_actor_user_id, p_actor_email, p_actor_user_id,
        'competition_metric_status_transition', 'exam_competition_metric', p_metric_id::text,
        jsonb_build_object('status', p_expected_status),
        jsonb_build_object('status', p_new_status),
        p_reviewer_notes
    ) returning id into v_audit_id;

    return jsonb_build_object(
        'ok', true, 'audit_id', v_audit_id, 'metric_id', p_metric_id,
        'prev_status', p_expected_status, 'new_status', p_new_status
    );
end;
$$;

create or replace function public.cms_reopen_competition_metric_for_edit(
    p_metric_id      uuid,
    p_reviewer_notes text,
    p_actor_user_id  uuid,
    p_actor_email    text
)
returns exam_competition_metrics
language plpgsql
security definer
set search_path = public
as $$
declare
    v_pub exam_competition_metrics%rowtype;
    v_new exam_competition_metrics%rowtype;
    v_next_version integer;
begin
    if p_actor_user_id is null then
        raise exception 'missing_actor_id: p_actor_user_id must not be NULL' using errcode = 'P0422';
    end if;
    if nullif(trim(coalesce(p_reviewer_notes, '')), '') is null then
        raise exception 'invalid_reviewer_notes: reviewer_notes required to reopen for edit' using errcode = 'P0422';
    end if;

    select * into v_pub from public.exam_competition_metrics where id = p_metric_id for update;
    if not found then
        raise exception 'not_found: metric % does not exist', p_metric_id using errcode = 'P0404';
    end if;
    if v_pub.reviewer_status not in ('reviewed', 'locked') then
        raise exception 'not_published: only a reviewed/locked row can be reopened for edit' using errcode = 'P0422';
    end if;

    select coalesce(max(version_no), 0) + 1 into v_next_version
    from public.exam_competition_metrics
    where exam_id = v_pub.exam_id
      and exam_cycle_id is not distinct from v_pub.exam_cycle_id
      and exam_phase_id is not distinct from v_pub.exam_phase_id
      and stream_id is not distinct from v_pub.stream_id
      and metric_kind = v_pub.metric_kind;

    insert into public.exam_competition_metrics (
        exam_id, exam_cycle_id, exam_phase_id, stream_id, score_basis, metric_kind,
        vacancy_total, vacancy_by_category, applicant_count, selection_ratio,
        cutoff_trend, difficulty_trend, cutoff_by_category, difficulty_assessment,
        competition_pressure_score, breakdown_complete,
        source_basis, source_kind, confidence_score, evidence_count, reviewer_status,
        version_no, supersedes_id, metadata
    ) values (
        v_pub.exam_id, v_pub.exam_cycle_id, v_pub.exam_phase_id, v_pub.stream_id, v_pub.score_basis, v_pub.metric_kind,
        v_pub.vacancy_total, v_pub.vacancy_by_category, v_pub.applicant_count, v_pub.selection_ratio,
        v_pub.cutoff_trend, v_pub.difficulty_trend, v_pub.cutoff_by_category, v_pub.difficulty_assessment,
        v_pub.competition_pressure_score, v_pub.breakdown_complete,
        v_pub.source_basis, v_pub.source_kind, v_pub.confidence_score, 0, 'draft',
        v_next_version, v_pub.id, v_pub.metadata || jsonb_build_object('reopen_notes', p_reviewer_notes)
    ) returning * into v_new;

    insert into public.admin_audit_logs (
        actor_id, actor_email, admin_user_id, action, entity_type, entity_id,
        old_value, new_value, notes
    ) values (
        p_actor_user_id, p_actor_email, p_actor_user_id,
        'competition_metric_reopen_for_edit', 'exam_competition_metric', p_metric_id::text,
        jsonb_build_object('published_id', v_pub.id),
        jsonb_build_object('draft_id', v_new.id),
        p_reviewer_notes
    );

    return v_new;
end;
$$;

-- create or replace keeps existing grants; restated to match 216:1313-1321.
revoke execute on function public.cms_review_competition_metric(uuid, text, text, text, uuid, text) from public;
revoke execute on function public.cms_review_competition_metric(uuid, text, text, text, uuid, text) from anon;
revoke execute on function public.cms_review_competition_metric(uuid, text, text, text, uuid, text) from authenticated;
grant  execute on function public.cms_review_competition_metric(uuid, text, text, text, uuid, text) to service_role;

revoke execute on function public.cms_reopen_competition_metric_for_edit(uuid, text, uuid, text) from public;
revoke execute on function public.cms_reopen_competition_metric_for_edit(uuid, text, uuid, text) from anon;
revoke execute on function public.cms_reopen_competition_metric_for_edit(uuid, text, uuid, text) from authenticated;
grant  execute on function public.cms_reopen_competition_metric_for_edit(uuid, text, uuid, text) to service_role;

-- ═════════════════════════════════════════════════════════════════════════
-- E. Horizontal reservation categories (VC-D4)
-- ═════════════════════════════════════════════════════════════════════════

insert into public.reservation_categories (code, label, category_axis, sort_order)
values
  ('pwbd_1', 'PwBD-1', 'horizontal', 60),
  ('pwbd_2', 'PwBD-2', 'horizontal', 70),
  ('pwbd_3', 'PwBD-3', 'horizontal', 80),
  ('pwbd_4', 'PwBD-4', 'horizontal', 90),
  ('pwbd_5', 'PwBD-5', 'horizontal', 100),
  ('esm',    'Ex-Servicemen', 'horizontal', 110)
on conflict (code) do nothing;

notify pgrst, 'reload schema';
