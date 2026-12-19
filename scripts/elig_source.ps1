<#
.SYNOPSIS
  ELIG source step for one notification PDF: writes the layout text, the server-parity text and the
  manifest under workbench/eligibility/sources/<exam>/<year>.*  (ELIG-SRC-1 + ELIG-SRC-2 in one go).
  -OutDir / -Name (optional) write elsewhere, e.g. a pattern source that is not a notification:
  -OutDir workbench/pattern/sources/<exam> -Name <doc-stem>  ->  <OutDir>/<Name>.txt, .server.txt, .manifest.json.
  Omitted, they default to workbench/eligibility/sources/<exam> and <year> (unchanged behaviour).

.EXAMPLE
  .\scripts\elig_source.ps1 -Exam upsc-cse -Year 2027 `
      -Pdf "D:\GovtExamAgent\Resources\Notifications\upsc-cse-2027.pdf" `
      -Url "https://upsc.gov.in/.../Notice-CSP-2027-Engl.pdf"

  Requirements: pdftotext/pdfinfo on PATH (winget install oschwartz10612.Poppler). Python on PATH; the
  script creates a private venv with pypdf==6.13.3 (the backend's version) on first use.
  The PDF itself is never written into the repo (ELIG-D14).
#>
param(
  [Parameter(Mandatory)][string]$Exam,
  [Parameter(Mandatory)][int]$Year,
  [Parameter(Mandatory)][string]$Pdf,
  [Parameter(Mandatory)][string]$Url,
  [string]$OutDir = "",
  [string]$Name = ""
)
$ErrorActionPreference = "Stop"
$PypdfVersion = "6.13.3"

if (-not (Test-Path -LiteralPath $Pdf)) { throw "PDF not found: $Pdf" }
$head = [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($Pdf)[0..4])
if ($head -ne "%PDF-") { throw "Not a PDF (starts with '$head'). Download it again from the official site." }
if ($Url -match '[<>]' -or $Url -notmatch '^https?://') { throw "Url must be the official https link to this PDF." }
foreach ($tool in "pdftotext", "pdfinfo", "python") {
  if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "$tool is not on PATH." }
}

# 1. private venv with the server's pypdf version
$venv = Join-Path $env:LOCALAPPDATA "ccp-pypdf-$PypdfVersion"
$py = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $py)) {
  "Creating pypdf $PypdfVersion venv (one time) ..."
  python -m venv $venv
  & $py -m pip install -q "pypdf==$PypdfVersion"
}

# 2. output paths (repo-relative, forward slashes in the manifest)
$repo = (git rev-parse --show-toplevel).Trim()
$relDir = if ($OutDir) { ($OutDir -replace '\\', '/').TrimEnd('/') } else { "workbench/eligibility/sources/$Exam" }
if ($relDir -match '^(/|[A-Za-z]:)' -or $relDir -match '(^|/)\.\.(/|$)') { throw "OutDir must be a relative path inside the repo." }
if (-not $Name) { $Name = "$Year" }
if ($Name -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]*$') { throw "Name must be a plain file stem." }
$dir = Join-Path $repo $relDir
New-Item -ItemType Directory -Force $dir | Out-Null
$layout = Join-Path $dir "$Name.txt"
$server = Join-Path $dir "$Name.server.txt"
$manifest = Join-Path $dir "$Name.manifest.json"

# 3. layout text (reading aid)
pdftotext -layout -enc UTF-8 "$Pdf" "$layout"
if (-not (Test-Path -LiteralPath $layout)) { throw "pdftotext produced nothing." }

# 4. server-parity text + manifest (python, so bytes and JSON are exact; UTF-8 without BOM, LF)
$pages = [int]((pdfinfo "$Pdf" | Select-String '^Pages:\s+(\d+)').Matches[0].Groups[1].Value)
$code = @'
import sys, json, hashlib, pathlib, datetime
from pypdf import PdfReader
pdf, server, manifest, exam, year, url, page_count, rel_dir, ver, name = sys.argv[1:11]
raw = pathlib.Path(pdf).read_bytes()
texts = []
for p in PdfReader(pdf).pages:
    try:
        t = p.extract_text() or ""
    except Exception:
        t = ""
    texts.append(t.strip())
pathlib.Path(server).write_text("".join(t + "\f" for t in texts), encoding="utf-8", newline="\n")
m = {
  "exam_slug": exam, "cycle_year": int(year), "official_url": url,
  "pdf_filename": pathlib.Path(pdf).name, "pdf_sha256": hashlib.sha256(raw).hexdigest(),
  "page_count": int(page_count), "extracted_with": "pdftotext -layout -enc UTF-8",
  "downloaded_on": datetime.date.today().isoformat(),
  "server_text_path": f"{rel_dir}/{name}.server.txt",
  "server_extracted_with": f"pypdf=={ver} page.extract_text(), stripped (backend text_extract parity)",
}
pathlib.Path(manifest).write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
empty = sum(1 for t in texts if not t)
chars = sum(len(t) for t in texts)
print(f"{len(texts)}|{empty}|{chars}|{m['pdf_sha256']}")
'@
$tmp = Join-Path $env:TEMP "elig_source_extract.py"
Set-Content -Encoding ASCII -LiteralPath $tmp -Value $code
$out = (& $py -I $tmp "$Pdf" "$server" "$manifest" $Exam $Year $Url $pages $relDir $PypdfVersion $Name).Trim()
$serverPages, $empty, $chars, $sha = $out.Split("|")

# 5. checks
$layoutFf = ((Get-Content -LiteralPath $layout -Raw -Encoding UTF8).ToCharArray() | Where-Object { $_ -eq [char]12 }).Count
$perPage = [int]([int]$chars / [math]::Max([int]$serverPages, 1))
""
"exam=$Exam year=$Year pages(pdfinfo)=$pages server_pages=$serverPages layout_pages=$layoutFf empty_pages=$empty chars/page=$perPage"
"sha256=$sha"
$ok = $true
if ([int]$serverPages -ne $pages -or $layoutFf -ne $pages) { Write-Warning "Page counts disagree - do not commit; tell Claude."; $ok = $false }
if ($perPage -lt 300 -or [int]$empty -gt [math]::Floor($pages / 2)) { Write-Warning "Text is nearly empty (scanned PDF?) - do not commit; tell Claude."; $ok = $false }
if ($ok) { "OK - wrote $relDir/$Name.txt, $Name.server.txt, $Name.manifest.json" }
