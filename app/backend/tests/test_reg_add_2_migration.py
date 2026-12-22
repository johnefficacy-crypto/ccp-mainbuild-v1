"""Migration 358 — REG-ADD-2: add the wave-5 exam identities.

Same convention as `test_reg_add_1_migration.py`: CI has no live-DB migration
harness, so these assert against the migration SQL TEXT (plus the CYC-DATA-5
CSVs it exists for). The operator proves the deployed result with
`workbench/sql/REG-ADD-2_verify.sql`.

What is pinned:
  * the migration is additive — no UPDATE, DELETE, TRUNCATE or DDL on a real
    table; existing slugs / names are skipped, never overwritten;
  * the exact ten slugs, names and conducting organizations, and that the two
    reused exams and the combined RRB row are not inserted;
  * the Gujarat exams record their state on the organization and in metadata;
  * the exam-level phase templates (exam_cycle_id NULL), added only to exams
    the migration itself created, with a phase_kind from the 210 vocabulary;
  * CYC-DATA-5 carries one cycle per wave5.csv row, named and dated exactly as
    wave5.csv has them, each phase_name one of that exam's templates, each
    source_url the wave5 official_url and on the importer's official-domain
    allowlist for the exam's conducting organization;
  * the importer's own parser accepts every row.
"""
from __future__ import annotations

import csv
import pathlib
import re
from urllib.parse import urlsplit

from app.exam_intelligence import cycle_bulk_import
from app.exam_intelligence.official_domains import domains_for_organization, host_allowed

_ROOT = pathlib.Path(__file__).resolve().parents[3]
MIGRATION_PATH = (
    _ROOT / "app" / "supabase" / "migrations" / "358_reg_add_2_wave_5_exam_identities.sql"
)
MIGRATION = MIGRATION_PATH.read_text(encoding="utf-8")
WAVE_CSV = _ROOT / "workbench" / "eligibility" / "waves" / "wave5.csv"
CYCLES_CSV = _ROOT / "workbench" / "cycles" / "CYC-DATA-5_cycles.csv"
HELD_CSV = _ROOT / "workbench" / "cycles" / "CYC-DATA-5_held_existing_exams.csv"

#: Executable statements only, lower-cased, whitespace collapsed.
BODY = re.sub(
    r"\s+",
    " ",
    "\n".join(line.split("--", 1)[0] for line in MIGRATION.lower().splitlines()),
).strip()

RRB = "Railway Recruitment Boards"
GPSC = "Gujarat Public Service Commission"
SEB = "State Examination Board, Gujarat"

NEW_EXAMS = {
    "national-rrb-ntpc-undergraduate": ("RRB NTPC (Under Graduate)", RRB),
    "national-rrb-assistant-loco-pilot-alp": ("RRB Assistant Loco Pilot (ALP)", RRB),
    "national-rrb-technician": ("RRB Technician", RRB),
    "national-rrb-junior-engineer-je": ("RRB Junior Engineer (JE)", RRB),
    "national-kvs-nvs-teachers": ("KVS & NVS Teacher Recruitment", "Kendriya Vidyalaya Sangathan"),
    "gujarat-civil-judge": ("Gujarat Civil Judge", "High Court of Gujarat"),
    "gujarat-gpsc-class-1-2": (
        "GPSC Gujarat Administrative Service Class 1 & Gujarat Civil Services Class 1-2", GPSC),
    "gujarat-gpsc-dyso-deputy-mamlatdar": (
        "GPSC Deputy Section Officer / Deputy Mamlatdar", GPSC),
    "gujarat-tat-secondary": ("Gujarat TAT (Secondary)", SEB),
    "gujarat-tat-higher-secondary": ("Gujarat TAT (Higher Secondary)", SEB),
}

TEMPLATES = {
    "national-rrb-ntpc-undergraduate": [
        "CBT 1", "CBT 2", "Typing Skill Test", "Document Verification", "Medical Examination"],
    "national-rrb-assistant-loco-pilot-alp": [
        "CBT 1", "CBT 2", "CBAT", "Document Verification", "Medical Examination"],
    "national-rrb-technician": ["CBT", "Document Verification", "Medical Examination"],
    "national-rrb-junior-engineer-je": [
        "CBT 1", "CBT 2", "Document Verification", "Medical Examination"],
    "national-kvs-nvs-teachers": ["Tier 1", "Tier 2", "Interview", "Skill Test"],
    "gujarat-civil-judge": ["Preliminary Examination", "Main Written Examination", "Viva-voce"],
    "gujarat-gpsc-class-1-2": ["Prelims", "Mains", "Interview"],
    "gujarat-gpsc-dyso-deputy-mamlatdar": ["Prelims", "Mains"],
    "gujarat-tat-secondary": ["Prelims", "Mains"],
    "gujarat-tat-higher-secondary": ["Prelims", "Mains"],
}

#: Existing exams this wave reuses. rrb-ntpc's production phase names are not
#: recorded in the repo; the Group D 2025 cycle already exists (CYC-DATA-1).
REUSED_CYCLE_ONLY = {"rrb-ntpc"}
REUSED_HELD = {"rrb-ntpc", "national-rrb-group-d-level-1"}
NEVER_INSERTED = REUSED_HELD | {"national-rrb-je-alp-technician"}

ORG_OF = {slug: org for slug, (_, org) in NEW_EXAMS.items()} | {
    "rrb-ntpc": RRB, "national-rrb-group-d-level-1": RRB}

#: migration 210's CHECK on exam_phases.phase_kind.
PHASE_KINDS = {
    "objective_written", "descriptive_written", "mixed_written", "interview",
    "physical_test", "medical", "document_verification", "other",
}


def _rows(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def _spec() -> str:
    return MIGRATION.split("INSERT INTO _reg_add_2_exam_spec", 1)[1].split(";", 1)[0]


def test_transactional_and_numbered_358():
    assert MIGRATION_PATH.name == "358_reg_add_2_wave_5_exam_identities.sql"
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit;")


def test_additive_only():
    assert not re.search(r"\bupdate\s+public\.", BODY)
    assert not re.search(r"\bdelete\s+from\b", BODY)
    assert "truncate" not in BODY
    assert not re.search(r"\b(alter|drop)\s+(table|index|policy|view|function|trigger)\b", BODY)
    # Only transaction-scoped temp tables are created.
    for stmt in re.findall(r"create\s+(?:temp\s+)?table\s+\S+[^;]*;", BODY):
        assert stmt.startswith("create temp table _reg_add_2_"), stmt
        assert "on commit drop" in stmt, stmt


def test_exact_exam_set_names_and_orgs():
    spec = _spec()
    for slug, (name, org) in NEW_EXAMS.items():
        block = re.search(rf"\('{re.escape(slug)}',\s*'([^']+)',\s*'([^']+)'", spec)
        assert block, slug
        assert block.group(1) == name
        assert block.group(2) == org
    # No other exam is inserted.
    assert set(re.findall(r"\('([a-z0-9-]+)',\s*\n", spec)) == set(NEW_EXAMS)
    for slug in NEVER_INSERTED:
        assert f"('{slug}'," not in spec, slug


def test_reused_and_combined_rows_are_never_written():
    # They may be named in comments; no executable statement mentions them.
    for slug in NEVER_INSERTED:
        assert f"'{slug}'" not in BODY, slug


def test_existing_slugs_and_names_are_skipped_not_overwritten():
    exam_insert = BODY.split("insert into public.exams", 1)[1].split(";", 1)[0]
    assert "not exists (select 1 from public.exams e where e.slug = s.slug)" in exam_insert
    assert "not exists (select 1 from public.exams e where lower(e.name) = lower(s.name))" in exam_insert
    assert "on conflict (slug) do nothing" in exam_insert
    assert "do update" not in BODY
    assert "reg-add-2: skipped (already present, left untouched)" in BODY


def test_orgs_created_only_when_absent_and_duplicates_refused():
    org_insert = BODY.split("insert into public.organizations", 1)[1].split(";", 1)[0]
    assert "where not exists (select 1 from public.organizations o where o.name = n.name)" in org_insert
    assert "ambiguous conducting organization name" in BODY
    guard = MIGRATION.split("-- ── G.", 1)[1].split("-- ── S1.", 1)[0]
    for org in set(ORG_OF.values()):
        assert f"'{org}'" in guard, org
        assert f"('{org}'," in MIGRATION.split("-- ── S1.", 1)[1].split("-- ── S2.", 1)[0], org


def test_gujarat_exams_record_state_on_org_and_in_metadata():
    orgs = MIGRATION.split("-- ── S1.", 1)[1].split("-- ── S2.", 1)[0]
    state_of = {name: state for name, state in re.findall(
        r"\('([^']+)',\s*(?:NULL(?:::text)?|'[a-z_]+'),\s*(NULL(?:::text)?|'[^']+')\)", orgs)}
    spec = _spec()
    for slug, (_, org) in NEW_EXAMS.items():
        block = spec.split(f"('{slug}',", 1)[1].split("\n  ('", 1)[0]
        if slug.startswith("gujarat-"):
            assert state_of[org] == "'Gujarat'", org
            assert "'level', 'state', 'state', 'Gujarat'" in block, slug
        else:
            assert state_of[org].startswith("NULL"), org
            assert "'level', 'national'" in block, slug
        assert "'created_by', 'REG-ADD-2'" in block, slug


def test_kvs_nvs_records_both_bodies():
    block = _spec().split("('national-kvs-nvs-teachers',", 1)[1].split("\n  ('", 1)[0]
    assert "'joint_organizations'" in block
    assert "'Kendriya Vidyalaya Sangathan'" in block
    assert "'Navodaya Vidyalaya Samiti'" in block


def test_phase_templates_are_exam_level_and_only_on_new_exams():
    phase_insert = BODY.split("insert into public.exam_phases", 1)[1].split(";", 1)[0]
    assert "select e.id, null," in phase_insert
    assert "where e.metadata->>'created_by' = 'reg-add-2'" in phase_insert
    # 242 replaced 030's template index with a stream-aware one, so no
    # ON CONFLICT target: idempotency comes from a NOT EXISTS guard.
    assert "on conflict" not in phase_insert
    assert ("and not exists (select 1 from public.exam_phases x where x.exam_id = e.id "
            "and x.exam_cycle_id is null and x.stream_id is null "
            "and x.phase_slug = s.phase_slug)") in phase_insert
    templates = MIGRATION.split("-- ── S3.", 1)[1].split("-- ── S4.", 1)[0]
    seen = set(re.findall(r"\('([a-z0-9-]+)',\s*'[^']+',\s*'[a-z0-9-]+',\s*\d+,", templates))
    assert seen == set(TEMPLATES)
    for slug, names in TEMPLATES.items():
        found = re.findall(
            rf"\('{re.escape(slug)}',\s*'([^']+)',\s*'([a-z0-9-]+)',\s*(\d+),\s*'(online|offline)',\s*'([a-z_]+)'\)",
            templates)
        assert [f[0] for f in found] == names, slug
        assert [int(f[2]) for f in found] == list(range(1, len(names) + 1)), slug
        assert len({f[1] for f in found}) == len(names), slug
        assert {f[4] for f in found} <= PHASE_KINDS, slug


def test_self_check_counts_match_templates():
    check = MIGRATION.split("-- ── V.", 1)[1]
    counted = {slug: int(n) for slug, n in re.findall(r"WHEN '([a-z0-9-]+)'\s+THEN (\d+)", check)}
    default = int(re.search(r"ELSE (\d+) END", check).group(1))
    for slug, names in TEMPLATES.items():
        assert counted.get(slug, default) == len(names), slug


def test_audit_rows_only_for_rows_this_run_created():
    for tmp in ("_reg_add_2_new_orgs", "_reg_add_2_new_exams", "_reg_add_2_new_phases"):
        assert f"join {tmp}" in BODY or f"from {tmp}" in BODY
    assert BODY.count("insert into public.admin_audit_logs") == 3
    assert BODY.count("'migration:358_reg_add_2_wave_5_exam_identities'") == 3


def test_csvs_carry_one_cycle_per_wave5_row_exactly_as_named():
    wave = {r["exam_slug"]: r for r in _rows(WAVE_CSV)}
    assert set(wave) == set(NEW_EXAMS) | REUSED_HELD
    main = _rows(CYCLES_CSV)
    held = _rows(HELD_CSV)
    cycles = {(r["exam_slug"], r["cycle_name"], r["year"]) for r in main + held}
    assert cycles == {(s, w["cycle_name"], w["year"]) for s, w in wave.items()}
    # The Group D 2025 cycle already exists; it is not in the import file.
    assert {r["exam_slug"] for r in main} == set(NEW_EXAMS) | REUSED_CYCLE_ONLY
    assert {r["exam_slug"] for r in held} == REUSED_HELD
    for row in main + held:
        assert row["source_url"] == wave[row["exam_slug"]]["official_url"], row["exam_slug"]
        assert row["planner_activation_enabled"] == "false"
        assert row["cycle_id"] == "" and row["session"] == ""


def test_csv_one_notification_date_and_status_per_cycle():
    for path in (CYCLES_CSV, HELD_CSV):
        seen: dict[str, tuple[str, str]] = {}
        for row in _rows(path):
            key = (row["status"], row["notification_date"])
            assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["notification_date"]), row
            assert seen.setdefault(row["exam_slug"], key) == key, row["exam_slug"]


def test_csv_phase_names_match_templates():
    for row in _rows(CYCLES_CSV):
        slug, phase = row["exam_slug"], row["phase_name"]
        if slug in TEMPLATES:
            assert phase in TEMPLATES[slug], (slug, phase)
        else:
            assert slug in REUSED_CYCLE_ONLY
            assert not (phase or row["phase_start"] or row["phase_end"]), row


def test_csv_sources_are_official_for_the_conducting_body():
    for row in _rows(CYCLES_CSV) + _rows(HELD_CSV):
        domains = domains_for_organization(ORG_OF[row["exam_slug"]])
        assert domains, ORG_OF[row["exam_slug"]]
        assert host_allowed(urlsplit(row["source_url"]).hostname, domains), row["source_url"]
        assert "NON-OFFICIAL" not in row["source_note"]
        assert len(row["source_note"]) <= 500


def test_held_rows_say_why():
    for row in _rows(HELD_CSV):
        assert row["source_note"].startswith("HELD: "), row["exam_slug"]


def test_importer_parser_accepts_every_row():
    for path in (CYCLES_CSV, HELD_CSV):
        rows = cycle_bulk_import.parse_csv(path.read_bytes())
        assert rows
        for line, raw in rows:
            _, errors = cycle_bulk_import._parse_row(raw, max_year=cycle_bulk_import.year_max())
            assert errors == [], (path.name, line, errors)
