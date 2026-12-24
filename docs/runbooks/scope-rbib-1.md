# Runbook: RBI Grade B GA draws the banking and Financial Awareness pool (SCOPE-RBIB-1)

Two gates kept these questions out of Phase I General Awareness: the exam had no topic key (code, opened by this PR)
and the section maps only `general-awareness` (data, steps 2-4). Plan file: `workbench/phases/rbib_ga_sections.json`.

1. **Merge and let Render deploy** `ccp-api-demo`. The endpoint in step 3 does not exist before that.
2. **Find the section id** (Supabase SQL editor, read-only):

   ```sql
   select s.id as section_id, s.section_label, sub.slug, m.is_primary
   from public.exam_phase_sections s
   join public.exam_phases p on p.id = s.exam_phase_id
   join public.exam_phase_section_subjects m on m.section_id = s.id
   join public.subjects sub on sub.id = m.subject_id
   where p.exam_cycle_id = '0e74fc02-06b0-48fe-9810-47f9dd813fb9' and p.phase_slug = 'phase-i'
   order by s.sort_order, s.id, m.is_primary desc, sub.slug;
   ```

   Expected: one General Awareness section, with the single row `general-awareness`, `is_primary` true.
   STOP on anything else (no such section, two of them, or any section already mapping `banking`,
   `financial-awareness` or `computer-knowledge`).
3. **Dry run, then apply** (PowerShell; `exam_intelligence.cms` permission):

   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken
   $id = '<section_id>'
   $uri = "$env:CCP_API_BASE/api/admin/exam-intelligence-cms/exam-phase-sections/$id/subjects"
   $h = @{Authorization = "Bearer $env:CCP_ADMIN_JWT"}
   $b = @{reason = 'SCOPE-RBIB-1: GA draws banking and FA'; payload = @{subject_slugs = @('banking','financial-awareness'); dry_run = $true}}
   Invoke-RestMethod -Method Post -Uri $uri -Headers $h -ContentType 'application/json' -Body ($b | ConvertTo-Json -Depth 5)
   ```

   Expected: `dry_run` true, `to_add` `banking, financial-awareness`, and `section` naming General Awareness. Then:

   ```powershell
   $b.payload.dry_run = $false
   Invoke-RestMethod -Method Post -Uri $uri -Headers $h -ContentType 'application/json' -Body ($b | ConvertTo-Json -Depth 5)
   ```

   A re-run adds nothing.
4. **Check:** run the step 2 query again. General Awareness has three rows (`general-awareness` primary; `banking` and
   `financial-awareness` not primary); every other section is unchanged.
5. **Census:** expect the General Awareness subject test's usable count above 0.

   ```powershell
   python scripts\mock_ready_census.py --fixed-tests --exam rbi-grade-b
   ```

## Later: the RBI Grade B pack

A pack commit replaces a section's whole subject list. The future `rbi-grade-b` Phase I pack must list `banking` and
`financial-awareness` as secondary subjects of General Awareness, or this change is undone.

## Rollback

Revert the PR: without the topic key the section draws none of these questions, whatever it maps. To remove the
mapping rows only (operator SQL; the endpoint never removes):

```sql
delete from public.exam_phase_section_subjects m using public.subjects sub
where m.section_id = '<section_id>' and sub.id = m.subject_id
  and sub.slug in ('banking', 'financial-awareness') and not m.is_primary;
```
