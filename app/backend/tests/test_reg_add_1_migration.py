"""Migration 329 — REG-ADD-1: add missing national exam identities.

Same convention as the other `test_*_migration.py` files: CI has no live-DB
migration harness, so these assert against the migration SQL TEXT (plus the
CYC-DATA-4 CSV it exists for). The operator proves the deployed result with
`workbench/sql/REG-ADD-1_verify.sql`.

What is pinned:
  * the migration is additive — no UPDATE, DELETE, TRUNCATE or DDL on a real
    table; existing slugs / names are skipped, never overwritten;
  * the exact three slugs, names and conducting organizations;
  * the exam-level phase templates (exam_cycle_id NULL), added only to exams the
    migration itself created;
  * every phase_name used for a new exam in CYC-DATA-4_cycles.csv is one of
    that exam's templates (the cycle importer never creates a phase from a
    typed name);
  * rows for existing exams that carry no known phase are cycle-only, and the
    held file targets only those existing exams.
"""
from __future__ import annotations

import csv
import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[3]
MIGRATION_PATH = (
    _ROOT / "app" / "supabase" / "migrations" / "329_reg_add_1_national_exam_identities.sql"
)
MIGRATION = MIGRATION_PATH.read_text(encoding="utf-8")
CYCLES_CSV = _ROOT / "workbench" / "cycles" / "CYC-DATA-4_cycles.csv"
HELD_CSV = _ROOT / "workbench" / "cycles" / "CYC-DATA-4_held_existing_exam_phases.csv"

#: Executable statements only, lower-cased, whitespace collapsed.
BODY = re.sub(
    r"\s+",
    " ",
    "\n".join(line.split("--", 1)[0] for line in MIGRATION.lower().splitlines()),
).strip()

NEW_EXAMS = {
    "national-ibps-specialist-officer-so": (
        "IBPS Specialist Officer (SO)", "Institute of Banking Personnel Selection"),
    "national-ssc-junior-engineer-je": (
        "SSC Junior Engineer (JE)", "Staff Selection Commission"),
    "national-ssc-stenographer-grade-c-d": (
        "SSC Stenographer Grade C & D", "Staff Selection Commission"),
}

TEMPLATES = {
    "national-ibps-specialist-officer-so": ["Prelims", "Mains", "Interview"],
    "national-ssc-junior-engineer-je": ["Paper I", "Paper II"],
    "national-ssc-stenographer-grade-c-d": ["CBT", "Skill Test"],
}

#: Existing exams this batch reuses. Phase names known from CYC-DATA-1/2.
EXISTING_KNOWN_PHASES = {
    "national-upsc-national-defence-academy-naval-academy-nda-na": {"Written Exam"},
    "national-upsc-combined-defence-services-cds": {"Written Exam"},
}
#: Existing exams whose production phase names are not recorded in the repo.
EXISTING_UNKNOWN_PHASES = {"sbi-po", "ibps-po"}


def _rows(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def test_transactional_and_numbered_after_328():
    assert MIGRATION_PATH.name.startswith("329_")
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit;")


def test_additive_only():
    assert not re.search(r"\bupdate\s+public\.", BODY)
    assert not re.search(r"\bdelete\s+from\b", BODY)
    assert "truncate" not in BODY
    assert not re.search(r"\b(alter|drop)\s+(table|index|policy|view|function|trigger)\b", BODY)
    # Only transaction-scoped temp tables are created.
    for stmt in re.findall(r"create\s+(?:temp\s+)?table\s+\S+[^;]*;", BODY):
        assert stmt.startswith("create temp table _reg_add_1_"), stmt
        assert "on commit drop" in stmt, stmt


def test_exact_exam_set_names_and_orgs():
    slugs = set(re.findall(r"\('((?:national|sbi|ibps)[a-z0-9-]*)',\s*'", MIGRATION))
    assert set(NEW_EXAMS) <= slugs
    for slug, (name, org) in NEW_EXAMS.items():
        block = re.search(rf"\('{re.escape(slug)}',\s*'([^']+)',\s*'([^']+)'", MIGRATION)
        assert block, slug
        assert block.group(1) == name
        assert block.group(2) == org
    # No other exam is inserted.
    spec = MIGRATION.split("INSERT INTO _reg_add_1_exam_spec", 1)[1].split(";", 1)[0]
    assert set(re.findall(r"\('(national-[a-z0-9-]+)',", spec)) == set(NEW_EXAMS)


def test_existing_slugs_and_names_are_skipped_not_overwritten():
    exam_insert = BODY.split("insert into public.exams", 1)[1].split(";", 1)[0]
    assert "not exists (select 1 from public.exams e where e.slug = s.slug)" in exam_insert
    assert "not exists (select 1 from public.exams e where lower(e.name) = lower(s.name))" in exam_insert
    assert "on conflict (slug) do nothing" in exam_insert
    assert "do update" not in BODY


def test_orgs_created_only_when_absent():
    org_insert = BODY.split("insert into public.organizations", 1)[1].split(";", 1)[0]
    assert "where not exists (select 1 from public.organizations o where o.name = n.name)" in org_insert
    assert "ambiguous conducting organization name" in BODY


def test_phase_templates_are_exam_level_and_only_on_new_exams():
    phase_insert = BODY.split("insert into public.exam_phases", 1)[1].split(";", 1)[0]
    assert "select e.id, null," in phase_insert
    assert "where e.metadata->>'created_by' = 'reg-add-1'" in phase_insert
    # 242 replaced 030's template index with a stream-aware one, so no
    # ON CONFLICT target: idempotency comes from a NOT EXISTS guard.
    assert "on conflict" not in phase_insert
    assert ("and not exists (select 1 from public.exam_phases x where x.exam_id = e.id "
            "and x.exam_cycle_id is null and x.stream_id is null "
            "and x.phase_slug = s.phase_slug)") in phase_insert
    for slug, names in TEMPLATES.items():
        found = re.findall(rf"\('{re.escape(slug)}',\s*'([^']+)',\s*'([a-z0-9-]+)',\s*(\d+)", MIGRATION)
        assert [n for n, _, _ in found] == names, slug
        assert [int(o) for _, _, o in found] == list(range(1, len(names) + 1)), slug


def test_audit_rows_only_for_rows_this_run_created():
    for tmp in ("_reg_add_1_new_orgs", "_reg_add_1_new_exams", "_reg_add_1_new_phases"):
        assert f"join {tmp}" in BODY or f"from {tmp}" in BODY
    assert BODY.count("insert into public.admin_audit_logs") == 3


def test_csv_new_exam_phase_names_match_templates():
    for row in _rows(CYCLES_CSV):
        slug, phase = row["exam_slug"], row["phase_name"]
        if slug in TEMPLATES:
            assert phase in TEMPLATES[slug], (slug, phase)


def test_csv_targets_only_new_or_reused_exams():
    allowed = set(NEW_EXAMS) | set(EXISTING_KNOWN_PHASES) | EXISTING_UNKNOWN_PHASES
    for row in _rows(CYCLES_CSV):
        assert row["exam_slug"] in allowed, row["exam_slug"]
        if row["exam_slug"] in EXISTING_KNOWN_PHASES:
            assert row["phase_name"] in EXISTING_KNOWN_PHASES[row["exam_slug"]]
        if row["exam_slug"] in EXISTING_UNKNOWN_PHASES:
            assert not (row["phase_name"] or row["phase_start"] or row["phase_end"]), row


def test_held_file_only_holds_unknown_phase_exams():
    held = _rows(HELD_CSV)
    assert held
    assert {r["exam_slug"] for r in held} == EXISTING_UNKNOWN_PHASES
    main_cycles = {(r["exam_slug"], r["cycle_name"]) for r in _rows(CYCLES_CSV)}
    assert {(r["exam_slug"], r["cycle_name"]) for r in held} <= main_cycles


def test_csv_sources_are_official():
    official = ("https://ssc.gov.in/", "https://www.ibps.in/", "https://sbi.bank.in/",
                "https://www.upsc.gov.in/")
    for row in _rows(CYCLES_CSV) + _rows(HELD_CSV):
        assert row["source_url"].startswith(official), row["source_url"]
        assert "NON-OFFICIAL" not in row["source_note"]
        assert len(row["source_note"]) <= 500
