<#
.SYNOPSIS
  EI-VC-3 - stage, check, commit and review a competition pack (cutoffs / vacancies).

.DESCRIPTION
  Wraps /api/admin/exam-intelligence/competition-packs. Windows PowerShell 5.1 compatible.

  Environment:
    COMP_PACK_ADMIN_TOKEN  admin access token (Bearer). Required.
    COMP_PACK_API_URL      backend base URL, e.g. https://api.example.com
                           (default http://localhost:8000).

  The token needs the exam_intelligence.review permission. It is read from the
  environment only and is never printed.

.EXAMPLE
  .\scripts\comp_pack.ps1 stage -Pack workbench\competition\packs\ssc-cgl\2024-cutoffs.json -Pdf C:\notices\ssc-cgl-2024-cutoff.pdf
  .\scripts\comp_pack.ps1 status -ImportId 5b0c...
  .\scripts\comp_pack.ps1 commit -ImportId 5b0c...
  .\scripts\comp_pack.ps1 review -ImportId 5b0c... -Mode submit  -Reason 'Checked against the cutoff notice'
  .\scripts\comp_pack.ps1 review -ImportId 5b0c... -Mode publish -Reason 'Checked against the cutoff notice'

.NOTES
  stage sends the pack, the PDF, the manifest and source text the pack cites
  (source.manifest_path / source.text_path) and the server text the manifest
  names (server_text_path), all resolved from -RepoRoot. Nothing is written to
  disk; the PDF is never committed to the repository.
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory = $true, Position = 0)]
  [ValidateSet('stage', 'status', 'commit', 'review')]
  [string]$Command,
  [string]$Pack,
  [string]$Pdf,
  [string]$ImportId,
  [ValidateSet('submit', 'publish')]
  [string]$Mode,
  [string]$Reason,
  [string]$RepoRoot = (Split-Path -Parent $PSScriptRoot)
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Net.Http

$token = $env:COMP_PACK_ADMIN_TOKEN
if ([string]::IsNullOrWhiteSpace($token)) {
  Write-Error 'Set COMP_PACK_ADMIN_TOKEN to an admin access token first.'
  exit 2
}
$baseUrl = $env:COMP_PACK_API_URL
if ([string]::IsNullOrWhiteSpace($baseUrl)) { $baseUrl = 'http://localhost:8000' }
$root = $baseUrl.TrimEnd('/') + '/api/admin/exam-intelligence/competition-packs'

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
    $scopes = Get-Prop $detail 'scopes'
    if ($null -ne $scopes) {
      Write-Host ''
      Write-Host 'Scopes already holding a working or published metric (packs do not supersede):'
      foreach ($scope in @($scopes)) { Write-Host ('  ' + ($scope | ConvertTo-Json -Depth 4 -Compress)) }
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
  $lint = Get-Prop $report 'lint'
  Write-Issues 'Lint warnings' (Get-Prop $lint 'warnings')
  if ($null -ne $lint) {
    Write-Host ''
    Write-Host 'Note: category labels inside quotes are not machine-checked; only the number is.'
  }

  $plan = Get-Prop $report 'plan'
  if ($null -ne $plan) {
    Write-Host ''
    Write-Host 'Plan'
    foreach ($p in $plan.PSObject.Properties) {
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
      Write-Host 'Evidence: every quote and its number were found on the cited page of the server-extracted PDF.'
    }
    else {
      Write-Host ("Evidence: {0} entr(y/ies) failed on the server-extracted pages" -f $failures.Count)
      foreach ($f in $failures) {
        Write-Host ("  {0}  {1}  pages {2}-{3}  {4}" -f (Get-Prop $f 'metric'), (Get-Prop $f 'path'), (Get-Prop $f 'page_start'), (Get-Prop $f 'page_end'), (Get-Prop $f 'reason'))
      }
    }
  }

  $commit = Get-Prop $report 'commit'
  if ($null -ne $commit) {
    Write-Host ''
    Write-Host 'Commit'
    Write-Host ("  metrics written as drafts: {0}" -f @(Get-Prop $commit 'metrics').Count)
    Write-Host ("  evidence rows:             {0}" -f (Get-Prop $commit 'evidence_count'))
    Write-Host ("  evidence kind:             {0}" -f (Get-Prop $commit 'evidence_kind'))
    Write-Host ("  streams created / reused:  {0} / {1}" -f @(Get-Prop $commit 'created_stream_ids').Count, @(Get-Prop $commit 'reused_stream_ids').Count)
  }

  $review = Get-Prop $body 'review'
  if ($null -ne $review) {
    Write-Host ''
    Write-Host ("Review ({0}): {1}" -f (Get-Prop $review 'mode'), $(if ((Get-Prop $review 'ok') -eq $true) { 'ok' } else { 'STOPPED' }))
    foreach ($s in @(Get-Prop $review 'steps')) {
      if ($null -eq $s) { continue }
      $outcome = Get-Prop $s 'result'
      if ((Get-Prop $s 'ok') -ne $true) { $outcome = 'REFUSED: ' + (Get-Prop $s 'error') }
      Write-Host ("  {0}  {1}  {2}" -f (Get-Prop $s 'key'), (Get-Prop $s 'metric_id'), $outcome)
    }
  }

  Write-Host ''
  switch ([string](Get-Prop $body 'status')) {
    'awaiting_extraction' { Write-Host "Next: the server is extracting the PDF. Run: comp_pack.ps1 status -ImportId $id" }
    'ready'               { Write-Host "Next: comp_pack.ps1 commit -ImportId $id" }
    'failed'              { Write-Host 'Next: fix the pack (or the cited pages) and stage it again.' }
    'committed'           {
      if ($null -eq $review) { Write-Host "Next: comp_pack.ps1 review -ImportId $id -Mode submit -Reason '...'" }
      elseif ((Get-Prop $review 'mode') -eq 'submit' -and (Get-Prop $review 'ok') -eq $true) {
        Write-Host "Next: comp_pack.ps1 review -ImportId $id -Mode publish -Reason '...'"
      }
    }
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
  'commit' {
    Require-ImportId
    $result = Invoke-Pack 'POST' ($root + '/' + $ImportId + '/commit') $null
  }
  'review' {
    Require-ImportId
    if ([string]::IsNullOrWhiteSpace($Mode)) { Write-Error '-Mode submit|publish is required.'; exit 2 }
    if ([string]::IsNullOrWhiteSpace($Reason) -or $Reason.Trim().Length -lt 8) {
      Write-Error '-Reason (8-500 characters) is required.'
      exit 2
    }
    $result = Invoke-Pack 'POST' ($root + '/' + $ImportId + '/review') (Json-Content @{ mode = $Mode; reason = $Reason.Trim() })
  }
}

Write-Report $result
if ($result.Status -ge 400) { exit 1 }
exit 0
