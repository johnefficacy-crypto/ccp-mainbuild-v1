<#
.SYNOPSIS
  ELIG-3 L5 - stage, check and commit an eligibility rule pack.

.DESCRIPTION
  Wraps /api/admin/exam-eligibility/packs. Windows PowerShell 5.1 compatible.

  Environment:
    ELIG_PACK_ADMIN_TOKEN  admin access token (Bearer). Required.
    ELIG_PACK_API_URL      backend base URL, e.g. https://api.example.com
                           (default http://localhost:8000).

  The token needs the exam_eligibility.manage permission. It is read from the
  environment only and is never printed.

.EXAMPLE
  .\scripts\elig_pack.ps1 stage -Pack workbench\eligibility\packs\rbi-grade-b-2026.json -Pdf C:\notifications\rbi-2026.pdf
  .\scripts\elig_pack.ps1 status -ImportId 5b0c...
  .\scripts\elig_pack.ps1 retry -ImportId 5b0c...
  .\scripts\elig_pack.ps1 commit -ImportId 5b0c... [-Supersede]

.NOTES
  stage sends the pack, the PDF, the manifest and source text the pack cites
  (source.manifest_path / source.text_path) and the server text the manifest
  names (server_text_path), all resolved from -RepoRoot, so
  the server does not need the workbench folder on disk.
  status runs one more step of the server's text extraction while it is not
  finished (each step is at most 30 s) and prints "Extraction: <stored>/<total>
  pages"; run it again until the import is ready. retry re-queues a failed or
  stalled extraction (it resumes from the first page not yet stored).
  Verification is done in the review screen: /admin/eligibility/packs/<import id>.
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory = $true, Position = 0)]
  [ValidateSet('stage', 'status', 'retry', 'commit')]
  [string]$Command,
  [string]$Pack,
  [string]$Pdf,
  [string]$ImportId,
  [switch]$Supersede,
  [string]$RepoRoot = (Split-Path -Parent $PSScriptRoot)
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Net.Http

$token = $env:ELIG_PACK_ADMIN_TOKEN
if ([string]::IsNullOrWhiteSpace($token)) {
  Write-Error 'Set ELIG_PACK_ADMIN_TOKEN to an admin access token first.'
  exit 2
}
$baseUrl = $env:ELIG_PACK_API_URL
if ([string]::IsNullOrWhiteSpace($baseUrl)) { $baseUrl = 'http://localhost:8000' }
$root = $baseUrl.TrimEnd('/') + '/api/admin/exam-eligibility/packs'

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
    $body = $text
    try { $body = $text | ConvertFrom-Json } catch { $body = $text }
    return @{ Status = [int]$response.StatusCode; Body = $body }
  }
  finally {
    $client.Dispose()
  }
}

function Json-Content($object) {
  $json = $object | ConvertTo-Json -Depth 5 -Compress
  return New-Object System.Net.Http.StringContent($json, [Text.Encoding]::UTF8, 'application/json')
}

function Get-Prop($object, [string]$name) {
  if ($null -eq $object -or $object -is [string]) { return $null }
  $prop = $object.PSObject.Properties[$name]
  if ($null -eq $prop) { return $null }
  return $prop.Value
}

function Write-Issues([string]$title, $items) {
  if ($null -eq $items) { return }
  $list = @($items)
  if ($list.Count -eq 0) { return }
  Write-Host ''
  Write-Host ("{0} ({1})" -f $title, $list.Count)
  foreach ($item in $list) {
    Write-Host ("  [{0}] {1}: {2}" -f (Get-Prop $item 'code'), (Get-Prop $item 'path'), (Get-Prop $item 'message'))
  }
}

function Write-Report($result) {
  $body = $result.Body
  Write-Host ("HTTP {0}" -f $result.Status)
  if ($body -is [string]) { Write-Host $body; return }

  # Errors arrive as { detail: <string | object> }.
  $detail = Get-Prop $body 'detail'
  if ($null -ne $detail) {
    if ($detail -is [string]) { Write-Host ("Refused: {0}" -f $detail); return }
    $code = Get-Prop $detail 'code'
    if ($null -eq $code) { $code = Get-Prop $detail 'error' }
    Write-Host ("Refused: {0}" -f $code)
    $lint = Get-Prop $detail 'report'
    Write-Issues 'Lint errors' (Get-Prop $lint 'errors')
    Write-Issues 'Lint warnings' (Get-Prop $lint 'warnings')
    $rules = Get-Prop $detail 'rules'
    if ($null -ne $rules) {
      Write-Host ''
      Write-Host 'Verified rules in the way (re-run commit with -Supersede to replace them):'
      foreach ($rule in @($rules)) { Write-Host ('  ' + ($rule | ConvertTo-Json -Depth 4 -Compress)) }
    }
    Write-Host ''
    Write-Host ($detail | ConvertTo-Json -Depth 8)
    return
  }

  $id = Get-Prop $body 'import_id'
  Write-Host ("Import:  {0}" -f $id)
  Write-Host ("Status:  {0}" -f (Get-Prop $body 'status'))
  if ((Get-Prop $body 'existing') -eq $true) { Write-Host 'This pack was already staged for this cycle; showing the existing import.' }

  $report = Get-Prop $body 'report'
  $extraction = Get-Prop $report 'extraction'
  $progress = Get-Prop $extraction 'progress'
  if ($null -ne $progress) {
    Write-Host ("Extraction: {0}/{1} pages" -f (Get-Prop $progress 'pages_stored'), (Get-Prop $progress 'page_count'))
  }
  $job = Get-Prop $extraction 'job'
  $extractionError = $null
  if ((Get-Prop $job 'status') -eq 'failed') {
    $extractionError = ("{0}: {1}" -f (Get-Prop $job 'error_code'), (Get-Prop $job 'error_message'))
  }
  $extractionFailed = $false
  foreach ($failure in @(Get-Prop $report 'failures')) {
    if ($null -ne $failure -and (Get-Prop $failure 'reason') -eq 'extraction_failed') {
      $extractionFailed = $true
      $extractionError = ("{0}: {1}" -f (Get-Prop $failure 'error_code'), (Get-Prop $failure 'error_message'))
    }
  }
  if ($null -ne $extractionError) { Write-Host ("Extraction error: {0}" -f $extractionError) }

  $lint = Get-Prop $report 'lint'
  Write-Issues 'Lint warnings' (Get-Prop $lint 'warnings')

  $plan = Get-Prop $report 'plan'
  $summary = Get-Prop $plan 'summary'
  if ($null -ne $summary) {
    Write-Host ''
    Write-Host 'Plan'
    foreach ($p in $summary.PSObject.Properties) {
      $value = $p.Value
      if ($null -ne $value -and -not ($value -is [string]) -and -not ($value -is [ValueType])) {
        $value = $value | ConvertTo-Json -Depth 4 -Compress
      }
      Write-Host ("  {0}: {1}" -f $p.Name, $value)
    }
  }

  $evidence = Get-Prop $report 'evidence'
  if ($null -ne $evidence) {
    $failures = @(Get-Prop $evidence 'failures')
    Write-Host ''
    if ($failures.Count -eq 0 -or $null -eq $failures[0]) {
      Write-Host 'Evidence: every quote was found on its cited page of the server-extracted PDF.'
    }
    else {
      Write-Host ("Evidence: {0} quote(s) not found on the server-extracted pages" -f $failures.Count)
      foreach ($f in $failures) {
        Write-Host ("  {0}  pages {1}-{2}  {3}" -f (Get-Prop $f 'key'), (Get-Prop $f 'page_start'), (Get-Prop $f 'page_end'), (Get-Prop $f 'reason'))
      }
    }
  }

  $commit = Get-Prop $report 'commit'
  if ($null -ne $commit) {
    Write-Host ''
    Write-Host 'Commit'
    Write-Host ("  rules written as drafts: {0}" -f @(Get-Prop $commit 'rules').Count)
    Write-Host ("  syllabus document:       {0}" -f (Get-Prop $commit 'syllabus_document_id'))
  }

  Write-Host ''
  switch ([string](Get-Prop $body 'status')) {
    'awaiting_extraction' {
      if ($null -ne $extractionError) { Write-Host "Next: the extraction stopped. Run: elig_pack.ps1 retry -ImportId $id" }
      else { Write-Host "Next: the server is extracting the PDF. Run: elig_pack.ps1 status -ImportId $id" }
    }
    'ready'               { Write-Host "Next: elig_pack.ps1 commit -ImportId $id" }
    'failed'              {
      if ($extractionFailed) { Write-Host "Next: the server could not extract the PDF. Run: elig_pack.ps1 retry -ImportId $id" }
      else { Write-Host 'Next: fix the pack (or the cited pages) and stage it again.' }
    }
    'committed'           { Write-Host "Next: review and verify at /admin/eligibility/packs/$id" }
  }
}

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
      Write-Error 'The manifest has no server_text_path (<year>.server.txt).'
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
  'retry' {
    Require-ImportId
    $result = Invoke-Pack 'POST' ($root + '/' + $ImportId + '/retry-extraction') $null
  }
  'commit' {
    Require-ImportId
    $result = Invoke-Pack 'POST' ($root + '/' + $ImportId + '/commit') (Json-Content @{ supersede = [bool]$Supersede })
  }
}

Write-Report $result
if ($result.Status -ge 400) { exit 1 }
exit 0
