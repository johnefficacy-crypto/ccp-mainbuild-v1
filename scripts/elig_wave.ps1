<#
.SYNOPSIS
  Run the operator steps for a whole wave of exams from one CSV.

  source : for every row whose PDF is in -PdfDir, run elig_source.ps1 (layout text, server text, manifest).
  stage  : for every row whose pack exists on disk, stage it, wait until extraction and the evidence check
           finish, commit it, and print the review link. Rows whose import is already committed are skipped.
           Add -Supersede only when re-importing packs whose rules are already verified.

.EXAMPLE
  .\scripts\elig_wave.ps1 source -Wave workbench\eligibility\waves\wave2.csv
  .\scripts\elig_wave.ps1 stage  -Wave workbench\eligibility\waves\wave2.csv
  .\scripts\elig_wave.ps1 stage  -Wave workbench\eligibility\waves\wave2.csv -Only national-ibps-clerk
#>
param(
  [Parameter(Mandatory, Position = 0)][ValidateSet("source", "stage")][string]$Step,
  [Parameter(Mandatory)][string]$Wave,
  [string]$PdfDir = "D:\GovtExamAgent\Resources\Notifications",
  [string]$Only,
  [switch]$Supersede,
  [int]$TimeoutMinutes = 15
)
$ErrorActionPreference = "Stop"
$repo = (git rev-parse --show-toplevel).Trim()
$rows = Import-Csv -LiteralPath $Wave | Sort-Object { [int]$_.order }
if ($Only) { $rows = $rows | Where-Object { $_.exam_slug -eq $Only } }
$results = @()

function Get-ImportId([string]$text) {
  $m = [regex]::Match($text, 'Import:\s+([0-9a-f-]{36})')
  if ($m.Success) { return $m.Groups[1].Value } else { return $null }
}

foreach ($r in $rows) {
  $pdf = Join-Path $PdfDir $r.pdf_filename
  $label = "$($r.exam_slug) $($r.year)"

  if ($Step -eq "source") {
    if ($r.official_url -match '[<>]') { $results += [pscustomobject]@{ exam = $label; result = "SKIPPED: official_url not filled in"; review = "" }; continue }
    if (-not (Test-Path -LiteralPath $pdf)) { $results += [pscustomobject]@{ exam = $label; result = "SKIPPED: PDF not found ($($r.pdf_filename))"; review = "" }; continue }
    try {
      $out = & (Join-Path $repo "scripts\elig_source.ps1") -Exam $r.exam_slug -Year ([int]$r.year) -Pdf $pdf -Url $r.official_url 6>&1 | Out-String
      $status = if ($out -match 'OK - wrote') { "OK" } else { "CHECK: " + (($out -split "`n" | Select-String 'WARNING|exam=') -join ' ') }
    } catch { $status = "FAILED: $($_.Exception.Message)" }
    $results += [pscustomobject]@{ exam = $label; result = $status; review = "" }
    continue
  }

  # stage
  $pack = Join-Path $repo "workbench\eligibility\packs\$($r.exam_slug)\$($r.year).json"
  if (-not (Test-Path -LiteralPath $pack)) { $results += [pscustomobject]@{ exam = $label; result = "SKIPPED: no pack on disk (merge its PR, then git pull)"; review = "" }; continue }
  if (-not (Test-Path -LiteralPath $pdf)) { $results += [pscustomobject]@{ exam = $label; result = "SKIPPED: PDF not found ($($r.pdf_filename))"; review = "" }; continue }
  try {
    $out = & (Join-Path $repo "scripts\elig_pack.ps1") stage -Pack $pack -Pdf $pdf 6>&1 | Out-String
    $id = Get-ImportId $out
    if (-not $id) { throw "stage returned no import id: $($out.Trim())" }
    $deadline = (Get-Date).AddMinutes($TimeoutMinutes)
    do {
      $s = & (Join-Path $repo "scripts\elig_pack.ps1") status -ImportId $id 6>&1 | Out-String
      if ($s -match 'Status:\s+(ready|failed|committed)') { break }
      $prog = ($s -split "`n" | Select-String 'Extraction:') -join ' '
      Write-Host "  $label  $prog"
      Start-Sleep -Seconds 20
    } until ((Get-Date) -gt $deadline)
    if ($s -match 'Status:\s+committed') { $results += [pscustomobject]@{ exam = $label; result = "already committed"; review = "/admin/eligibility/packs/$id" }; continue }
    if ($s -notmatch 'Status:\s+ready') { $results += [pscustomobject]@{ exam = $label; result = "NOT READY: " + (($s -split "`n" | Select-String 'Status:|Extraction|Evidence|quote') -join ' '); review = $id }; continue }
    if ($Supersede) { $c = & (Join-Path $repo "scripts\elig_pack.ps1") commit -ImportId $id -Supersede 6>&1 | Out-String } else { $c = & (Join-Path $repo "scripts\elig_pack.ps1") commit -ImportId $id 6>&1 | Out-String }
    if ($c -match 'Status:\s+committed') {
      $n = [regex]::Match($c, 'rules written as drafts:\s+(\d+)').Groups[1].Value
      $results += [pscustomobject]@{ exam = $label; result = "committed ($n rules) - VERIFY NOW"; review = "/admin/eligibility/packs/$id" }
    } else {
      $results += [pscustomobject]@{ exam = $label; result = "COMMIT REFUSED: " + (($c -split "`n" | Select-String 'Status:|Refused|Verified rules|in the way') -join ' '); review = $id }
    }
  } catch { $results += [pscustomobject]@{ exam = $label; result = "FAILED: $($_.Exception.Message)"; review = "" } }
}
""
$results | Format-Table -AutoSize -Wrap
