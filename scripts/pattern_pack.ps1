<#
.SYNOPSIS
  PATTERN-DATA-1 - stage, check, commit and review an exam pattern pack.

.DESCRIPTION
  Wraps /api/admin/exam-intelligence/pattern-packs. Windows PowerShell 5.1 compatible.

  Environment:
    PATTERN_PACK_ADMIN_TOKEN  admin access token (Bearer). Required (not with -RenderFile).
    PATTERN_PACK_API_URL      backend base URL, e.g. https://api.example.com
                              (default http://localhost:8000).

  The token needs the exam_intelligence.review permission. It is read from the
  environment only and is never printed.

.EXAMPLE
  .\scripts\pattern_pack.ps1 stage  -Pack workbench\pattern\packs\ssc-cgl\2026-tier-i.json -Pdf C:\notices\ssc-cgl-2026.pdf
  .\scripts\pattern_pack.ps1 status -ImportId 5b0c...
  .\scripts\pattern_pack.ps1 commit -ImportId 5b0c...
  .\scripts\pattern_pack.ps1 review -ImportId 5b0c... -Reason 'Checked sections against the notification'
  .\scripts\pattern_pack.ps1 review -ImportId 5b0c... -Reason 'Checked the secondary counts too' -ConfirmSecondary
  .\scripts\pattern_pack.ps1 list
  .\scripts\pattern_pack.ps1 status -RenderFile saved-check.json
  .\scripts\pattern_pack.ps1 commit -RenderFile saved-refusal.json -RenderStatus 409

.NOTES
  stage sends the pack, the PDF, the manifest and source text the pack cites
  (source.manifest_path / source.text_path) and the server text the manifest
  names (server_text_path), all resolved from -RepoRoot. Nothing is written to
  disk; the PDF is never committed to the repository.

  status runs the check: it rebuilds the plan against the live sections,
  stores it and prints it with the first 12 characters of its sha256. Read it
  before commit:
    [insert] / [update] / [replace]  what each pack section does
    pool                             the generated-mock pool of the section's
                                     subjects; "5 + 600 fallback" when an
                                     officer section's own tier is short and
                                     foundation rows can fill it; SHORT when
                                     the usable pool (same tier, plus the
                                     fallback tier up to the count) is below
                                     the section's question count
    delete on commit                 live sections the pack does not list and
                                     that nothing references
    orphan_elective                  elective sections the pack does not list;
                                     never removed
    BLOCKS COMMIT                    every entry here refuses the commit, e.g. a
                                     referenced live section the pack does not
                                     list (name it in replaces_section_label)

  commit applies the stored plan. It exits non-zero on a refusal:
  plan_drift (run status again and re-read the plan), commit_blocked (resolve
  every BLOCKS COMMIT entry) or pool_unavailable (the live pool could not be
  read; nothing was changed).

  SECONDARY (not machine-verified) lists values a pack takes from a secondary
  web source (evidence kind secondary_web: url, publisher, retrieved_on,
  quote). They are never checked against the PDF and never shown to
  aspirants. review refuses such a pack (secondary_unconfirmed) unless you
  pass -ConfirmSecondary after checking each listed value yourself.

  -RenderFile prints a saved response body (JSON) exactly as the command would
  print the server's answer, without calling the server; -RenderStatus is the
  HTTP status to render it with (default 200).
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory = $true, Position = 0)]
  [ValidateSet('stage', 'status', 'commit', 'review', 'list')]
  [string]$Command,
  [string]$Pack,
  [string]$Pdf,
  [string]$ImportId,
  [string]$Reason,
  [switch]$ConfirmSecondary,
  [string]$RepoRoot,
  [string]$RenderFile,
  [int]$RenderStatus = 200
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
# Resolved here, not as the parameter default: Windows PowerShell 5.1 leaves
# $PSScriptRoot empty in param() defaults under 'powershell.exe -File'.
if ([string]::IsNullOrWhiteSpace($RepoRoot)) { $RepoRoot = Split-Path -Parent $PSScriptRoot }

function Require-File([string]$path, [string]$what) {
  if ([string]::IsNullOrWhiteSpace($path)) { Write-Error "$what is required."; exit 2 }
  if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Write-Error "$what not found: $path"; exit 2 }
  return (Resolve-Path -LiteralPath $path).Path
}

function Require-ImportId {
  if ([string]::IsNullOrWhiteSpace($ImportId)) { Write-Error '-ImportId is required.'; exit 2 }
}

function Add-FilePart($form, [string]$name, [string]$path, [string]$mediaType) {
  $part = New-Object System.Net.Http.ByteArrayContent(, [IO.File]::ReadAllBytes($path))
  $part.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::Parse($mediaType)
  $form.Add($part, $name, [IO.Path]::GetFileName($path))
}

function ConvertFrom-Body([string]$text) {
  $body = $text
  try { $body = $text | ConvertFrom-Json } catch { $body = $text }
  return $body
}

# Returns @{ Status = <int>; Body = <parsed JSON or raw text> }.
function Invoke-Pack([string]$method, [string]$url, $content) {
  $client = New-Object System.Net.Http.HttpClient
  $client.Timeout = [TimeSpan]::FromMinutes(5)
  try {
    $request = New-Object System.Net.Http.HttpRequestMessage((New-Object System.Net.Http.HttpMethod($method)), $url)
    $request.Headers.Authorization = New-Object System.Net.Http.Headers.AuthenticationHeaderValue('Bearer', $token)
    if ($null -ne $content) { $request.Content = $content }
    $response = $client.SendAsync($request).GetAwaiter().GetResult()
    $text = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
    return @{ Status = [int]$response.StatusCode; Body = (ConvertFrom-Body $text) }
  }
  finally {
    $client.Dispose()
  }
}

# UTF-8 JSON without a BOM (UTF8Encoding($false)).
function Json-Content($object) {
  $json = $object | ConvertTo-Json -Depth 5 -Compress
  return New-Object System.Net.Http.StringContent($json, (New-Object System.Text.UTF8Encoding($false)), 'application/json')
}

function Get-Prop($object, [string]$name) {
  if ($null -eq $object -or $object -is [string]) { return $null }
  $prop = $object.PSObject.Properties[$name]
  if ($null -eq $prop) { return $null }
  return $prop.Value
}

# The items of a JSON array property, never a $null item.
function Get-List($object, [string]$name) {
  return @(Get-Prop $object $name | Where-Object { $null -ne $_ })
}

function Get-Short([string]$sha) {
  if ([string]::IsNullOrWhiteSpace($sha)) { return '-' }
  if ($sha.Length -le 12) { return $sha }
  return $sha.Substring(0, 12)
}

function Write-Issues([string]$title, $items) {
  if ($null -eq $items) { return }
  $list = @($items | Where-Object { $null -ne $_ })
  if ($list.Count -eq 0) { return }
  Write-Host ''
  Write-Host ("{0} ({1})" -f $title, $list.Count)
  foreach ($item in $list) {
    Write-Host ("  [{0}] {1}: {2}" -f (Get-Prop $item 'code'), (Get-Prop $item 'path'), (Get-Prop $item 'message'))
  }
}

function Write-SectionList([string]$title, $items) {
  $list = @($items | Where-Object { $null -ne $_ })
  if ($list.Count -eq 0) { return }
  Write-Host ("    {0}:" -f $title)
  foreach ($s in $list) {
    Write-Host ("      {0}  {1}" -f (Get-Prop $s 'section_id'), (Get-Prop $s 'section_label'))
  }
}

# "<pool>", "<same> + <other> fallback", either with " SHORT (needs <count>)",
# or "-" (no objective pool). SHORT is judged on live_pool_size, the usable pool
# (same-tier rows plus fallback-tier rows up to the section's count, TIER-1).
# The fallback is shown only when the section's own tier is short of its count:
# otherwise no fallback row would be drawn.
function Format-Pool($section) {
  $pool = Get-Prop $section 'live_pool_size'
  if ($null -eq $pool) { return '-' }
  $same = Get-Prop $section 'live_pool_same_tier'
  $other = Get-Prop $section 'live_pool_other_tier'
  $count = Get-Prop $section 'question_count'
  $text = [string]$pool
  if ($null -ne $same -and $null -ne $other -and [int]$other -gt 0 -and
      ($null -eq $count -or [int]$same -lt [int]$count)) {
    $text = ("{0} + {1} fallback" -f $same, $other)
  }
  if ($null -ne $count -and [int]$pool -lt [int]$count) { return ("{0} SHORT (needs {1})" -f $text, $count) }
  return $text
}

function Format-Block($block) {
  $parts = @(("[{0}]" -f (Get-Prop $block 'code')))
  $label = Get-Prop $block 'section_label'
  if ($null -ne $label) { $parts += ("'{0}'" -f $label) }
  $sectionId = Get-Prop $block 'section_id'
  if ($null -ne $sectionId) { $parts += ("section_id {0}" -f $sectionId) }
  $refs = Get-Prop $block 'referenced_by'
  if ($null -ne $refs) { $parts += ('referenced by ' + (@($refs) -join ', ')) }
  $replaces = Get-Prop $block 'replaces_section_label'
  if ($null -ne $replaces) { $parts += ("replaces '{0}' ({1} live match(es))" -f $replaces, (Get-Prop $block 'matches')) }
  $claimed = Get-Prop $block 'claimed_by'
  if ($null -ne $claimed) { $parts += ("already claimed by '{0}'" -f $claimed) }
  return ($parts -join '  ')
}

# Every blocking entry of a phase, and every referenced orphan even if the
# report predates the blocking list.
function Get-Blocks($phase) {
  $blocks = @(Get-List $phase 'blocking')
  foreach ($o in (Get-List $phase 'orphan_referenced')) {
    $sid = Get-Prop $o 'section_id'
    $listed = @($blocks | Where-Object { (Get-Prop $_ 'code') -eq 'orphan_referenced' -and (Get-Prop $_ 'section_id') -eq $sid })
    if ($listed.Count -eq 0) {
      $blocks += [pscustomobject]@{
        code = 'orphan_referenced'; section_label = (Get-Prop $o 'section_label'); section_id = $sid
        referenced_by = (Get-Prop $o 'referenced_by')
      }
    }
  }
  return $blocks
}

function Write-Blocks([string]$indent, $blocks) {
  $list = @($blocks | Where-Object { $null -ne $_ })
  if ($list.Count -eq 0) { return }
  Write-Host ("{0}BLOCKS COMMIT ({1}):" -f $indent, $list.Count)
  foreach ($b in $list) { Write-Host ("{0}  {1}" -f $indent, (Format-Block $b)) }
}

function Count-Action($sections, [string]$action) {
  return @($sections | Where-Object { (Get-Prop $_ 'action') -eq $action }).Count
}

# Returns the number of blocking entries.
function Write-Plan($plan) {
  if ($null -eq $plan) { return 0 }
  $blocked = 0
  Write-Host ''
  Write-Host 'Plan (live resolution)'
  foreach ($phase in (Get-List $plan 'phases')) {
    $sections = @(Get-List $phase 'sections')
    $deletes = @(Get-List $phase 'sections_to_delete')
    $electives = @(Get-List $phase 'orphan_elective')
    $blocks = @(Get-Blocks $phase)
    $blocked += $blocks.Count
    Write-Host ''
    Write-Host ("  Phase {0}  ({1})  {2}" -f (Get-Prop $phase 'phase_slug'), (Get-Prop $phase 'phase_name'), (Get-Prop $phase 'exam_phase_id'))
    Write-Host ("    planned: {0} insert, {1} update, {2} replace   delete on commit: {3}   orphan_elective: {4}   blocks commit: {5}" -f (Count-Action $sections 'insert'), (Count-Action $sections 'update'), (Count-Action $sections 'replace'), $deletes.Count, $electives.Count, $blocks.Count)
    foreach ($s in $sections) {
      $names = @()
      foreach ($sub in (Get-List $s 'subjects')) {
        $n = Get-Prop $sub 'name'
        if ($null -eq $n) { $n = Get-Prop $sub 'slug' }
        if ((Get-Prop $sub 'primary') -eq $true) { $n = [string]$n + ' (primary)' }
        $names += $n
      }
      $label = [string](Get-Prop $s 'section_label')
      $replaces = Get-Prop $s 'replaces_section_label'
      if ($null -ne $replaces) { $label = "{0} (replaces '{1}')" -f $label, $replaces }
      # PACK-SEL-1: shown only for a section whose pack entry names selection_kind.
      $kind = Get-Prop $s 'selection_kind'
      if ($null -ne $kind) {
        $group = Get-Prop $s 'elective_group'
        if ($null -ne $group) { $kind = "{0}, group {1}" -f $kind, $group }
        $label = "{0} <{1}>" -f $label, $kind
      }
      $count = Get-Prop $s 'question_count'
      if ($null -eq $count) { $count = '-' }
      $penalty = Get-Prop $s 'negative_marking'
      if ($null -eq $penalty) { $penalty = '-' }
      if ((Get-Prop $s 'marks_per_question_varies') -eq $true) { $penalty = [string]$penalty + ' (marks vary)' }
      Write-Host ("    [{0}] {1}  questions: {2}  subjects: {3}  penalty: {4}  pool: {5}" -f (Get-Prop $s 'action'), $label, $count, ($names -join ', '), $penalty, (Format-Pool $s))
    }
    Write-SectionList 'delete on commit (unreferenced, absent from the pack)' $deletes
    Write-SectionList 'orphan_elective (elective, never removed)' $electives
    Write-Blocks '    ' $blocks
  }
  return $blocked
}

function Write-Commit($commit) {
  Write-Host ''
  Write-Host ("Commit  (plan {0})" -f (Get-Short (Get-Prop $commit 'plan_sha256')))
  foreach ($phase in (Get-List $commit 'phases')) {
    $sections = @(Get-List $phase 'sections')
    $deleted = @(Get-List $phase 'deleted')
    $electives = @(Get-List $phase 'orphan_elective')
    Write-Host ("  Phase {0}: inserted {1}, updated {2}, replaced {3}, deleted {4}, orphan_elective {5}" -f (Get-Prop $phase 'phase_slug'), (Count-Action $sections 'inserted'), (Count-Action $sections 'updated'), (Count-Action $sections 'replaced'), $deleted.Count, $electives.Count)
    foreach ($s in $sections) {
      $note = ''
      $was = Get-Prop $s 'replaced_label'
      if ($null -ne $was) { $note = "  (was '{0}')" -f $was }
      Write-Host ("    {0,-9} {1}  {2}{3}" -f (Get-Prop $s 'action'), (Get-Prop $s 'section_id'), (Get-Prop $s 'key'), $note)
    }
    Write-SectionList 'deleted' $deleted
    Write-SectionList 'orphan_elective (elective, never removed)' $electives
  }
}

function Write-Secondary($secondary) {
  if ($null -eq $secondary) { return }
  $entries = @(Get-List $secondary 'entries')
  if ($entries.Count -eq 0) { return }
  Write-Host ''
  Write-Host ("{0}: {1} value(s)" -f (Get-Prop $secondary 'label'), $entries.Count)
  foreach ($e in $entries) {
    Write-Host ("  {0} = {1}  ({2}, retrieved {3})" -f (Get-Prop $e 'field_path'), (Get-Prop $e 'claim_value'), (Get-Prop $e 'publisher'), (Get-Prop $e 'retrieved_on'))
    Write-Host ("    {0}" -f (Get-Prop $e 'url'))
    Write-Host ("    ""{0}""" -f (Get-Prop $e 'quote'))
  }
}

function Write-Refusal($detail) {
  if ($detail -is [string]) { Write-Host ("Refused: {0}" -f $detail); return }
  $code = Get-Prop $detail 'code'
  if ($null -eq $code) { $code = Get-Prop $detail 'error' }
  Write-Host ("Refused: {0}" -f $code)
  $message = Get-Prop $detail 'message'
  if ($null -ne $message) { Write-Host ("  {0}" -f $message) }
  $lint = Get-Prop $detail 'report'
  Write-Issues 'Lint errors' (Get-Prop $lint 'errors')
  Write-Issues 'Lint warnings' (Get-Prop $lint 'warnings')
  switch ([string]$code) {
    'commit_blocked' {
      foreach ($phase in (Get-List $detail 'blocking')) {
        Write-Host ''
        Write-Host ("  Phase {0}" -f (Get-Prop $phase 'phase_slug'))
        Write-Blocks '    ' (Get-List $phase 'blocking')
      }
      Write-Host ''
      Write-Host 'Next: resolve every BLOCKS COMMIT entry (a referenced live section must be named in the replaces_section_label of the pack section that supersedes it), stage the pack again and run status.'
    }
    'plan_drift' {
      Write-Host ''
      Write-Host 'Next: the live sections changed since the check. Run status again, read the new plan, then commit.'
    }
    'plan_missing' {
      Write-Host ''
      Write-Host 'Next: run status to build and store the plan, read it, then commit.'
    }
    'pool_unavailable' {
      Write-Host ''
      Write-Host 'Next: the live question pool could not be read, so no pool size was reported and nothing was changed. Run status again once the database is reachable.'
    }
    'secondary_unconfirmed' {
      Write-Secondary $detail
      Write-Host ''
      Write-Host 'Next: check every SECONDARY value above against its source, then review again with -ConfirmSecondary.'
    }
  }
  Write-Host ''
  Write-Host 'Server detail:'
  Write-Host ($detail | ConvertTo-Json -Depth 8)
}

function Write-Report($result) {
  $body = $result.Body
  Write-Host ("HTTP {0}" -f $result.Status)
  if ($body -is [string]) { Write-Host $body; return }

  # Errors arrive as { detail: <string | object> }.
  $detail = Get-Prop $body 'detail'
  if ($null -ne $detail) { Write-Refusal $detail; return }

  $items = Get-Prop $body 'items'
  if ($null -ne $items) {
    foreach ($i in @($items | Where-Object { $null -ne $_ })) {
      Write-Host ("{0}  {1,-20}  {2} {3}  {4}" -f (Get-Prop $i 'import_id'), (Get-Prop $i 'status'), (Get-Prop $i 'exam_slug'), (Get-Prop $i 'year'), (@(Get-Prop $i 'phases') -join ','))
    }
    return
  }

  $id = Get-Prop $body 'import_id'
  Write-Host ("Import:  {0}" -f $id)
  Write-Host ("Status:  {0}" -f (Get-Prop $body 'status'))
  $planSha = Get-Prop $body 'plan_sha256'
  if ($null -ne $planSha) { Write-Host ("Plan:    {0}" -f (Get-Short $planSha)) }
  if ((Get-Prop $body 'existing') -eq $true) { Write-Host 'This pack was already staged for this cycle; showing the existing import.' }

  $report = Get-Prop $body 'report'
  $lint = Get-Prop $report 'lint'
  Write-Issues 'Lint warnings' (Get-Prop $lint 'warnings')

  $commit = Get-Prop $body 'commit'
  if ($null -eq $commit) { $commit = Get-Prop $report 'commit' }
  $blocked = 0
  if ($null -eq $commit) { $blocked = Write-Plan (Get-Prop $report 'plan') }

  $evidence = Get-Prop $report 'evidence'
  if ($null -ne $evidence) {
    $failures = @(Get-List $evidence 'failures')
    Write-Host ''
    if ($failures.Count -eq 0) {
      Write-Host 'Evidence: every quote and its value were found on the cited page of the server-extracted PDF.'
    }
    else {
      Write-Host ("Evidence: {0} entr(y/ies) failed on the server-extracted pages" -f $failures.Count)
      foreach ($f in $failures) {
        Write-Host ("  {0}  {1}  pages {2}-{3}  {4}" -f (Get-Prop $f 'path'), (Get-Prop $f 'field_path'), (Get-Prop $f 'page_start'), (Get-Prop $f 'page_end'), (Get-Prop $f 'reason'))
      }
    }
  }

  Write-Secondary (Get-Prop $report 'secondary')

  if ($null -ne $commit) { Write-Commit $commit }

  $review = Get-Prop $body 'review'
  if ($null -ne $review) {
    Write-Host ''
    Write-Host ("Reviewed at {0}: {1}" -f (Get-Prop $review 'reviewed_at'), (Get-Prop $review 'reason'))
  }

  Write-Host ''
  switch ([string](Get-Prop $body 'status')) {
    'awaiting_extraction' { Write-Host "Next: the server is extracting the PDF. Run: pattern_pack.ps1 status -ImportId $id" }
    'ready' {
      if ($blocked -gt 0) { Write-Host 'Next: the plan has BLOCKS COMMIT entries; commit will be refused. Resolve each one, stage the pack again and run status.' }
      else { Write-Host "Next: read the plan above, then: pattern_pack.ps1 commit -ImportId $id" }
    }
    'failed'              { Write-Host 'Next: fix the pack (or the cited pages) and stage it again.' }
    'committed' {
      if ($null -ne (Get-Prop $report 'secondary')) { Write-Host "Next: check every SECONDARY value above, then: pattern_pack.ps1 review -ImportId $id -Reason '...' -ConfirmSecondary" }
      else { Write-Host "Next: pattern_pack.ps1 review -ImportId $id -Reason '...'" }
    }
  }
}

function Exit-With($result) {
  Write-Report $result
  if ($result.Status -ge 400) { exit 1 }
  exit 0
}

if (-not [string]::IsNullOrWhiteSpace($RenderFile)) {
  $renderPath = Require-File $RenderFile '-RenderFile'
  Exit-With @{ Status = $RenderStatus; Body = (ConvertFrom-Body ([IO.File]::ReadAllText($renderPath, [Text.Encoding]::UTF8))) }
}

[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Net.Http

$token = $env:PATTERN_PACK_ADMIN_TOKEN
if ([string]::IsNullOrWhiteSpace($token)) {
  Write-Error 'Set PATTERN_PACK_ADMIN_TOKEN to an admin access token first.'
  exit 2
}
$baseUrl = $env:PATTERN_PACK_API_URL
if ([string]::IsNullOrWhiteSpace($baseUrl)) { $baseUrl = 'http://localhost:8000' }
$root = $baseUrl.TrimEnd('/') + '/api/admin/exam-intelligence/pattern-packs'

switch ($Command) {
  'stage' {
    $packPath = Require-File $Pack '-Pack'
    $pdfPath = Require-File $Pdf '-Pdf'
    $packObject = [IO.File]::ReadAllText($packPath, [Text.Encoding]::UTF8) | ConvertFrom-Json
    $source = Get-Prop $packObject 'source'
    $manifestRel = Get-Prop $source 'manifest_path'
    $textRel = Get-Prop $source 'text_path'
    if ([string]::IsNullOrWhiteSpace($manifestRel) -or [string]::IsNullOrWhiteSpace($textRel)) {
      Write-Error 'The pack has no source.manifest_path / source.text_path.'
      exit 2
    }
    $manifestPath = Require-File (Join-Path $RepoRoot $manifestRel) 'Manifest cited by the pack'
    $textPath = Require-File (Join-Path $RepoRoot $textRel) 'Source text cited by the pack'
    $manifestObject = [IO.File]::ReadAllText($manifestPath, [Text.Encoding]::UTF8) | ConvertFrom-Json
    $serverRel = Get-Prop $manifestObject 'server_text_path'
    if ([string]::IsNullOrWhiteSpace($serverRel)) {
      Write-Error 'The manifest has no server_text_path (<name>.server.txt).'
      exit 2
    }
    $serverPath = Require-File (Join-Path $RepoRoot $serverRel) 'Server text named by the manifest'

    $form = New-Object System.Net.Http.MultipartFormDataContent
    Add-FilePart $form 'pack' $packPath 'application/json'
    Add-FilePart $form 'pdf' $pdfPath 'application/pdf'
    Add-FilePart $form 'manifest' $manifestPath 'application/json'
    Add-FilePart $form 'source_text' $textPath 'text/plain'
    Add-FilePart $form 'server_text' $serverPath 'text/plain'
    $result = Invoke-Pack 'POST' ($root + '/stage') $form
  }
  'status' {
    Require-ImportId
    $result = Invoke-Pack 'GET' ($root + '/' + $ImportId) $null
  }
  'list' {
    $result = Invoke-Pack 'GET' $root $null
  }
  'commit' {
    Require-ImportId
    $result = Invoke-Pack 'POST' ($root + '/' + $ImportId + '/commit') $null
  }
  'review' {
    Require-ImportId
    if ([string]::IsNullOrWhiteSpace($Reason) -or $Reason.Trim().Length -lt 8) {
      Write-Error '-Reason (8-500 characters) is required.'
      exit 2
    }
    $result = Invoke-Pack 'POST' ($root + '/' + $ImportId + '/review') (Json-Content @{ reason = $Reason.Trim(); confirm_secondary = [bool]$ConfirmSecondary })
  }
}

Exit-With $result
