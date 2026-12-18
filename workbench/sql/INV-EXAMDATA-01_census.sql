-- INV-EXAMDATA-01 census — vacancy / cutoff / exam-date inventory, per exam.
-- WRITTEN, NOT RUN. Read-only: SELECT / WITH only. No DDL, no DML, no
-- transaction control. Each numbered block is ONE statement and runs on its
-- own in the Supabase SQL editor. Report: docs/investigations/INV-EXAMDATA-01.md
--
-- Definitions used by every block (each block repeats them so it can run alone):
--   real exam      : public.exams whose id does not start 22222222- / 33333333- (test fixtures).
--   vacancy row    : exam_competition_metrics with vacancy_total IS NOT NULL
--                    OR vacancy_by_category <> '{}'  (cols: 055:14-15).
--   cutoff row     : exam_competition_metrics with cutoff_by_category <> '{}'  (216:113)
--                    OR legacy cutoff_trend <> '{}'  (055:20, deprecated in place, 216:142).
--   learner-visible metric (the gate the learner read path applies, not RLS —
--                    the readers use the service-role client):
--                    reviewer_status IN ('reviewed','locked')
--                    AND (metric_kind IS NULL OR is_current_published)
--                    (app/backend/app/exam_intelligence/competition.py:46,135,204-218).
--   learner-visible cycle : exam_cycles.reviewer_status = 'verified' (261:96-101).
--   exam date      : exam_cycles.notification_date / application_start / application_end /
--                    exam_start / exam_end (030:38-42); exam_phases.phase_start / phase_end (165:10-12).
--   eligibility-live (proxy, INFERRED): exam has >=1 exam_eligibility_rules row with
--                    reviewer_status = 'verified' (110:55-56). Compare with the wave CSVs.
--
-- Column uncertainty: every column below is taken from the migrations cited.
-- exam_cycles.reviewer_status exists only from 261; exam_phases has NO
-- reviewer_status column (no migration adds one).

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.0 Sanity: fixture rows that the census excludes (expect a small count).
-- ─────────────────────────────────────────────────────────────────────────
select count(*) filter (where id::text like '22222222-%') as fixture_22222222,
       count(*) filter (where id::text like '33333333-%') as fixture_33333333,
       count(*) filter (where id::text not like '22222222-%' and id::text not like '33333333-%') as real_exams
from public.exams;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.1 Headline counts (one row).
-- ─────────────────────────────────────────────────────────────────────────
with ex as (
  select id from public.exams
  where id::text not like '22222222-%' and id::text not like '33333333-%'
),
m as (
  select m.exam_id,
         (m.vacancy_total is not null or m.vacancy_by_category <> '{}'::jsonb) as is_vac,
         (m.cutoff_by_category <> '{}'::jsonb or m.cutoff_trend <> '{}'::jsonb) as is_cut,
         (m.reviewer_status in ('reviewed','locked')
          and (m.metric_kind is null or m.is_current_published)) as visible
  from public.exam_competition_metrics m
  join ex on ex.id = m.exam_id
)
select
  (select count(*) from ex)                                                          as real_exams,
  (select count(distinct exam_id) from m where is_vac)                               as exams_with_vacancy_row,
  (select count(distinct exam_id) from m where is_vac and visible)                   as exams_with_visible_vacancy,
  (select count(distinct exam_id) from m where is_cut)                               as exams_with_cutoff_row,
  (select count(distinct exam_id) from m where is_cut and visible)                   as exams_with_visible_cutoff,
  (select count(distinct c.exam_id) from public.exam_cycles c join ex on ex.id = c.exam_id
     where c.notification_date is not null)                                          as exams_with_cycle_notification_date,
  (select count(distinct c.exam_id) from public.exam_cycles c join ex on ex.id = c.exam_id
     where c.notification_date is not null and c.reviewer_status = 'verified')       as exams_with_verified_cycle_notification_date,
  (select count(distinct p.exam_id) from public.exam_phases p join ex on ex.id = p.exam_id
     where p.phase_start is not null)                                                as exams_with_phase_exam_date,
  (select count(distinct p.exam_id) from public.exam_phases p join ex on ex.id = p.exam_id
     join public.exam_cycles c on c.id = p.exam_cycle_id
     where p.phase_start is not null and c.reviewer_status = 'verified')             as exams_with_phase_date_on_verified_cycle,
  (select count(distinct p.exam_id) from public.exam_phases p join ex on ex.id = p.exam_id
     where coalesce(p.phase_end, p.phase_start) >= current_date)                     as exams_with_upcoming_phase_date,
  (select count(distinct c.exam_id) from public.exam_cycles c join ex on ex.id = c.exam_id
     where coalesce(c.exam_end, c.exam_start) >= current_date)                       as exams_with_upcoming_cycle_exam_start;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.2 Per-exam matrix (one row per real exam, by family then name).
-- ─────────────────────────────────────────────────────────────────────────
with ex as (
  select e.id, e.slug, e.name, e.is_active, e.management_mode,
         f.slug as family_slug, o.short_name as org_short, o.name as org_name
  from public.exams e
  left join public.exam_families f on f.id = e.exam_family_id
  left join public.organizations o on o.id = e.conducting_organization_id
  where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
),
cy as (
  select c.exam_id,
         count(*)                                                as cycles_total,
         count(*) filter (where c.reviewer_status = 'verified')  as cycles_verified,
         count(*) filter (where c.notification_date is not null) as cycles_with_notification_date,
         count(*) filter (where c.application_start is not null or c.application_end is not null) as cycles_with_application_window,
         count(*) filter (where c.exam_start is not null)        as cycles_with_exam_start
  from public.exam_cycles c group by c.exam_id
),
latest as (
  select distinct on (c.exam_id) c.exam_id, c.year as latest_year, c.cycle_name as latest_cycle_name,
         c.status as latest_status, c.reviewer_status as latest_reviewer_status
  from public.exam_cycles c
  order by c.exam_id, c.year desc nulls last, c.notification_date desc nulls last, c.created_at desc
),
ph as (
  select p.exam_id,
         count(*)                                           as phases_total,
         count(*) filter (where p.phase_start is not null)  as phases_with_date,
         min(p.phase_start) filter (where coalesce(p.phase_end, p.phase_start) >= current_date) as next_phase_date
  from public.exam_phases p group by p.exam_id
),
m as (
  select m.exam_id, c.year,
         (m.vacancy_total is not null or m.vacancy_by_category <> '{}'::jsonb) as is_vac,
         (m.cutoff_by_category <> '{}'::jsonb or m.cutoff_trend <> '{}'::jsonb) as is_cut,
         (m.reviewer_status in ('reviewed','locked')
          and (m.metric_kind is null or m.is_current_published)) as visible
  from public.exam_competition_metrics m
  left join public.exam_cycles c on c.id = m.exam_cycle_id
),
ma as (
  select exam_id,
         count(*) filter (where is_vac and visible)       as vac_visible,
         count(*) filter (where is_vac and not visible)   as vac_not_visible,
         min(year) filter (where is_vac)                  as vac_year_min,
         max(year) filter (where is_vac)                  as vac_year_max,
         count(distinct year) filter (where is_vac)       as vac_years,
         count(distinct year) filter (where is_vac and visible) as vac_years_visible,
         count(*) filter (where is_cut and visible)       as cut_visible,
         count(*) filter (where is_cut and not visible)   as cut_not_visible,
         min(year) filter (where is_cut)                  as cut_year_min,
         max(year) filter (where is_cut)                  as cut_year_max,
         count(distinct year) filter (where is_cut)       as cut_years,
         count(distinct year) filter (where is_cut and visible) as cut_years_visible
  from m group by exam_id
),
el as (
  select distinct exam_id from public.exam_eligibility_rules where reviewer_status = 'verified'
)
select ex.slug, ex.family_slug, coalesce(ex.org_short, ex.org_name) as organisation,
       ex.is_active, ex.management_mode,
       coalesce(cy.cycles_total, 0) as cycles_total, coalesce(cy.cycles_verified, 0) as cycles_verified,
       latest.latest_year, latest.latest_cycle_name, latest.latest_status, latest.latest_reviewer_status,
       coalesce(cy.cycles_with_notification_date, 0) as cycles_with_notif_date,
       coalesce(cy.cycles_with_application_window, 0) as cycles_with_app_window,
       coalesce(cy.cycles_with_exam_start, 0) as cycles_with_exam_start,
       coalesce(ph.phases_total, 0) as phases_total, coalesce(ph.phases_with_date, 0) as phases_with_date,
       ph.next_phase_date,
       coalesce(ma.vac_visible, 0) as vac_visible, coalesce(ma.vac_not_visible, 0) as vac_not_visible,
       ma.vac_year_min, ma.vac_year_max, coalesce(ma.vac_years, 0) as vac_years,
       coalesce(ma.cut_visible, 0) as cut_visible, coalesce(ma.cut_not_visible, 0) as cut_not_visible,
       ma.cut_year_min, ma.cut_year_max, coalesce(ma.cut_years, 0) as cut_years,
       (el.exam_id is not null) as eligibility_live_proxy
from ex
left join cy     on cy.exam_id = ex.id
left join latest on latest.exam_id = ex.id
left join ph     on ph.exam_id = ex.id
left join ma     on ma.exam_id = ex.id
left join el     on el.exam_id = ex.id
order by ex.family_slug nulls last, ex.name;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.3 Coverage depth vs the VC goal of 10 cycles (exams with any metric or
-- an eligibility-live proxy only). Gap counts distinct cycle years.
-- ─────────────────────────────────────────────────────────────────────────
with ex as (
  select e.id, e.slug from public.exams e
  where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
),
m as (
  select m.exam_id, c.year,
         (m.vacancy_total is not null or m.vacancy_by_category <> '{}'::jsonb) as is_vac,
         (m.cutoff_by_category <> '{}'::jsonb or m.cutoff_trend <> '{}'::jsonb) as is_cut,
         (m.reviewer_status in ('reviewed','locked')
          and (m.metric_kind is null or m.is_current_published)) as visible
  from public.exam_competition_metrics m
  left join public.exam_cycles c on c.id = m.exam_cycle_id
),
agg as (
  select exam_id,
         count(distinct year) filter (where is_vac)             as vac_years_any,
         count(distinct year) filter (where is_vac and visible) as vac_years_visible,
         count(distinct year) filter (where is_cut)             as cut_years_any,
         count(distinct year) filter (where is_cut and visible) as cut_years_visible
  from m group by exam_id
)
select ex.slug,
       coalesce(agg.vac_years_any, 0) as vac_years_any,
       coalesce(agg.vac_years_visible, 0) as vac_years_visible,
       greatest(10 - coalesce(agg.vac_years_visible, 0), 0) as vac_gap_to_10,
       coalesce(agg.cut_years_any, 0) as cut_years_any,
       coalesce(agg.cut_years_visible, 0) as cut_years_visible,
       greatest(10 - coalesce(agg.cut_years_visible, 0), 0) as cut_gap_to_10
from ex
left join agg on agg.exam_id = ex.id
where agg.exam_id is not null
   or exists (select 1 from public.exam_eligibility_rules r
              where r.exam_id = ex.id and r.reviewer_status = 'verified')
order by vac_gap_to_10 + cut_gap_to_10, ex.slug;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.4 Cutoff breakdown: exam × cycle year × phase × stream × category,
-- visible vs not visible. cutoff_by_category only (legacy cutoff_trend has
-- no category contract; it is counted in Q4.1/Q4.2 only).
-- ─────────────────────────────────────────────────────────────────────────
select e.slug, c.year, p.phase_slug, s.stream_key, m.score_basis, k.category,
       count(*) filter (where m.reviewer_status in ('reviewed','locked')
                          and (m.metric_kind is null or m.is_current_published)) as visible_rows,
       count(*) filter (where not (m.reviewer_status in ('reviewed','locked')
                          and (m.metric_kind is null or m.is_current_published))) as not_visible_rows,
       string_agg(distinct m.reviewer_status, ',') as statuses
from public.exam_competition_metrics m
join public.exams e on e.id = m.exam_id
left join public.exam_cycles c on c.id = m.exam_cycle_id
left join public.exam_phases p on p.id = m.exam_phase_id
left join public.exam_streams s on s.id = m.stream_id
cross join lateral jsonb_object_keys(m.cutoff_by_category) as k(category)
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
  and jsonb_typeof(m.cutoff_by_category) = 'object'
group by 1, 2, 3, 4, 5, 6
order by 1, 2 desc nulls last, 3, 4, 6;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.5a Integrity: phases whose end is before their start.
-- ─────────────────────────────────────────────────────────────────────────
select e.slug, c.year, p.phase_slug, p.phase_start, p.phase_end, p.status
from public.exam_phases p
join public.exams e on e.id = p.exam_id
left join public.exam_cycles c on c.id = p.exam_cycle_id
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
  and p.phase_end < p.phase_start
order by 1, 2, 3;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.5b Integrity: phases dated entirely in the past but still status 'expected'.
-- ─────────────────────────────────────────────────────────────────────────
select e.slug, c.year, c.status as cycle_status, p.phase_slug, p.phase_start, p.phase_end, p.status
from public.exam_phases p
join public.exams e on e.id = p.exam_id
left join public.exam_cycles c on c.id = p.exam_cycle_id
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
  and p.status = 'expected'
  and coalesce(p.phase_end, p.phase_start) < current_date
order by 1, 2, 4;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.5c Integrity: cycles still expected/open/active whose dated phases and
-- cycle exam dates are all in the past (needs at least one date to judge).
-- ─────────────────────────────────────────────────────────────────────────
select e.slug, c.year, c.cycle_name, c.status, c.reviewer_status, c.exam_start, c.exam_end,
       max(coalesce(p.phase_end, p.phase_start)) as last_phase_date
from public.exam_cycles c
join public.exams e on e.id = c.exam_id
left join public.exam_phases p on p.exam_cycle_id = c.id
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
  and c.status in ('expected', 'open', 'active')
group by e.slug, c.id, c.year, c.cycle_name, c.status, c.reviewer_status, c.exam_start, c.exam_end
having greatest(max(coalesce(p.phase_end, p.phase_start)), coalesce(c.exam_end, c.exam_start)) < current_date
order by 1, 2;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.5d Integrity: metric rows whose cycle or phase belongs to another exam
-- (FK drift; triggers trg_ecm_check_scope 216 should make this empty).
-- ─────────────────────────────────────────────────────────────────────────
select m.id, e.slug as metric_exam, m.exam_cycle_id, c.exam_id as cycle_exam_id,
       m.exam_phase_id, p.exam_id as phase_exam_id, p.exam_cycle_id as phase_cycle_id
from public.exam_competition_metrics m
join public.exams e on e.id = m.exam_id
left join public.exam_cycles c on c.id = m.exam_cycle_id
left join public.exam_phases p on p.id = m.exam_phase_id
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
  and ((c.id is not null and c.exam_id <> m.exam_id)
    or (p.id is not null and p.exam_id <> m.exam_id)
    or (p.id is not null and p.exam_cycle_id is not null and m.exam_cycle_id is not null
        and p.exam_cycle_id <> m.exam_cycle_id)
    or m.exam_cycle_id is null);

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.5e Integrity: metric rows with no source — no source_document_id
-- (149:290-300) and no evidence row (exam_competition_metric_evidence, 216).
-- ─────────────────────────────────────────────────────────────────────────
select e.slug, c.year, m.metric_kind, m.reviewer_status, m.is_current_published,
       m.source_basis, m.source_kind, count(*) as rows
from public.exam_competition_metrics m
join public.exams e on e.id = m.exam_id
left join public.exam_cycles c on c.id = m.exam_cycle_id
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
  and m.source_document_id is null
  and not exists (select 1 from public.exam_competition_metric_evidence ev where ev.metric_id = m.id)
group by 1, 2, 3, 4, 5, 6, 7
order by 1, 2;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.5f Integrity: duplicate metric rows on the same natural key
-- (exam, cycle, stream, phase, metric_kind) among learner-visible rows.
-- Unique indexes 319:96-104 cover is_current_published only; legacy
-- metric_kind IS NULL rows are not covered and can duplicate.
-- ─────────────────────────────────────────────────────────────────────────
select e.slug, c.year, m.metric_kind, m.stream_id, m.exam_phase_id,
       count(*) as visible_rows, array_agg(m.id order by m.created_at) as ids
from public.exam_competition_metrics m
join public.exams e on e.id = m.exam_id
left join public.exam_cycles c on c.id = m.exam_cycle_id
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
  and m.reviewer_status in ('reviewed','locked')
  and (m.metric_kind is null or m.is_current_published)
group by e.slug, c.year, m.exam_cycle_id, m.metric_kind, m.stream_id, m.exam_phase_id
having count(*) > 1
order by 1, 2;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.5g Integrity: cycle has a cutoff but no vacancy, or a vacancy but no
-- cutoff (any status). One row per (exam, cycle) that is one-sided.
-- ─────────────────────────────────────────────────────────────────────────
select e.slug, c.year, c.cycle_name,
       bool_or(m.vacancy_total is not null or m.vacancy_by_category <> '{}'::jsonb) as has_vacancy,
       bool_or(m.cutoff_by_category <> '{}'::jsonb or m.cutoff_trend <> '{}'::jsonb) as has_cutoff,
       string_agg(distinct m.metadata ->> 'cutoffs_status', ',') as cutoffs_status_keys
from public.exam_competition_metrics m
join public.exams e on e.id = m.exam_id
join public.exam_cycles c on c.id = m.exam_cycle_id
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
group by e.slug, c.id, c.year, c.cycle_name
having bool_or(m.vacancy_total is not null or m.vacancy_by_category <> '{}'::jsonb)
    <> bool_or(m.cutoff_by_category <> '{}'::jsonb or m.cutoff_trend <> '{}'::jsonb)
order by 1, 2;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.6 Staleness: real active exams whose latest cycle is completed/closed/
-- cancelled and which have no expected/open/active cycle (no next date known).
-- ─────────────────────────────────────────────────────────────────────────
with latest as (
  select distinct on (c.exam_id) c.exam_id, c.year, c.cycle_name, c.status, c.reviewer_status, c.exam_start
  from public.exam_cycles c
  order by c.exam_id, c.year desc nulls last, c.notification_date desc nulls last, c.created_at desc
)
select e.slug, e.management_mode, l.year as latest_year, l.cycle_name, l.status, l.reviewer_status, l.exam_start
from public.exams e
join latest l on l.exam_id = e.id
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
  and e.is_active
  and l.status in ('completed', 'closed', 'cancelled')
  and not exists (select 1 from public.exam_cycles c2
                  where c2.exam_id = e.id and c2.status in ('expected', 'open', 'active'))
order by e.management_mode nulls last, e.slug;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.7a Second vacancy store: exam_cycle_streams.vacancy_count (242:71,
-- written by commit_eligibility_pack 318:1191-1196). Per exam, with cycle
-- trust status. Not read by any learner competition surface (see report Q1).
-- ─────────────────────────────────────────────────────────────────────────
select e.slug, c.year, c.reviewer_status as cycle_reviewer_status,
       count(*) as stream_rows,
       count(*) filter (where cs.vacancy_count is not null) as rows_with_vacancy,
       sum(cs.vacancy_count) as vacancy_sum
from public.exam_cycle_streams cs
join public.exam_cycles c on c.id = cs.exam_cycle_id
join public.exams e on e.id = c.exam_id
where e.id::text not like '22222222-%' and e.id::text not like '33333333-%'
group by 1, 2, 3
having count(*) filter (where cs.vacancy_count is not null) > 0
order by 1, 2;

-- ─────────────────────────────────────────────────────────────────────────
-- Q4.7b Second vacancy/date store: public.recruitments (002:35; exam_id
-- added 049:80). Learner gate is publish_status = 'published' (194:31-35).
-- ─────────────────────────────────────────────────────────────────────────
select coalesce(e.slug, '(no exam_id)') as exam_slug, r.publish_status,
       count(*) as recruitments,
       count(*) filter (where r.total_vacancies is not null) as with_total_vacancies,
       count(*) filter (where r.notification_date is not null) as with_notification_date,
       count(*) filter (where r.apply_end_date is not null) as with_apply_end_date,
       count(*) filter (where r.apply_end_date >= current_date) as apply_open_or_future
from public.recruitments r
left join public.exams e on e.id = r.exam_id
where r.exam_id is null
   or (r.exam_id::text not like '22222222-%' and r.exam_id::text not like '33333333-%')
group by 1, 2
order by 1, 2;
