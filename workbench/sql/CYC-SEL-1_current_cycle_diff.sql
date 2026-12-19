-- CYC-SEL-1 — current cycle per exam under the OLD vs the NEW select_current_cycle rule.
-- Read-only. Shows only exams where the two rules pick different cycles.
--
-- OLD (work_queue.select_current_cycle before CYC-SEL-1):
--   status (active 0, open 1, expected 2, other 3), then coalesce(year, 0) desc, then id.
-- NEW: a cycle with a year first (year is not null), then the OLD order.
--
-- Input = every exam_cycles row of the exam, as coverage_placement, generated_mock_attempt
-- and management_read_model pass them. (exam_intelligence.pattern passes verified cycles
-- only; add "and c.reviewer_status = 'verified'" to the ranked CTE for that view.)
-- Python compares ids as strings; id::text matches that order.

begin read only;

with ranked as (
  select
    c.id, c.exam_id, c.cycle_name, c.year, c.status,
    c.metadata->>'import_source' as import_source,
    (select count(*) from public.exam_phases p where p.exam_cycle_id = c.id) as phase_count,
    row_number() over (
      partition by c.exam_id
      order by case c.status when 'active' then 0 when 'open' then 1 when 'expected' then 2 else 3 end,
               coalesce(c.year, 0) desc,
               c.id::text
    ) as old_rank,
    row_number() over (
      partition by c.exam_id
      order by case when c.year is not null then 0 else 1 end,
               case c.status when 'active' then 0 when 'open' then 1 when 'expected' then 2 else 3 end,
               coalesce(c.year, 0) desc,
               c.id::text
    ) as new_rank
  from public.exam_cycles c
),
old_pick as (select * from ranked where old_rank = 1),
new_pick as (select * from ranked where new_rank = 1)
select
  e.slug                as exam_slug,
  o.id                  as old_cycle_id,
  o.cycle_name          as old_cycle_name,
  o.year                as old_year,
  o.status              as old_status,
  o.import_source       as old_import_source,
  o.phase_count         as old_phase_count,
  n.id                  as new_cycle_id,
  n.cycle_name          as new_cycle_name,
  n.year                as new_year,
  n.status              as new_status,
  n.phase_count         as new_phase_count
from old_pick o
join new_pick n on n.exam_id = o.exam_id
join public.exams e on e.id = o.exam_id
where o.id <> n.id
order by e.slug;

rollback;
