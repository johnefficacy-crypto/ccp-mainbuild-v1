"""Migration 312 — REG-FIX-1: registry data fix.

Same convention as the other `test_*_migration.py` files: CI has no live-DB
migration harness, so these assert against the migration SQL TEXT. The operator
proves the deployed result with `workbench/sql/REG-FIX-1_verify.sql`.

What is pinned:
  * S1–S6 are all present (org rename/create, repoint, deactivate, cycle
    downgrade, audit, self-check);
  * the D1 mapping and D2 slug list match the locked decisions exactly;
  * every UPDATE carries a WHERE;
  * the migration is data-only — no table/view/policy DDL, no row removal.
"""
from __future__ import annotations

import pathlib
import re

import pytest

_ROOT = pathlib.Path(__file__).resolve().parents[3]
MIGRATION_PATH = (
    _ROOT / "app" / "supabase" / "migrations" / "312_reg_fix_1_registry_data.sql"
)
MIGRATION = MIGRATION_PATH.read_text(encoding="utf-8")

#: Executable statements only, lower-cased, whitespace collapsed.
BODY = re.sub(
    r"\s+",
    " ",
    "\n".join(line.split("--", 1)[0] for line in MIGRATION.lower().splitlines()),
).strip()

#: BODY without the transaction-scoped temp-table clause, so "drop" can be
#: asserted absent as a statement.
BODY_NO_TEMP_CLAUSE = BODY.replace("on commit drop", "")

REPOINT_EXISTING = {
    "maharashtra-mpsc-rajyaseva-maharashtra-civil-services": "be687a2e-0de0-40c3-8554-60f50db56410",
    "national-nabard-grade-a": "a82b8ff2-adfe-4479-bfdc-a113f63fc8b0",
    "national-rbi-assistant": "37b56cb0-04dc-4eba-98cb-5a66450cefbc",
    "ibps-po": "7e4f20e4-7520-460e-8ecd-2e2059afbf3e",
    "national-ibps-clerk": "7e4f20e4-7520-460e-8ecd-2e2059afbf3e",
    "national-ibps-rrb-office-assistant": "7e4f20e4-7520-460e-8ecd-2e2059afbf3e",
    "national-ibps-rrb-officer-scale-i-ii-iii": "7e4f20e4-7520-460e-8ecd-2e2059afbf3e",
}

#: prefix -> (target org id, known-wrong org the rows may be moved from)
REPOINT_PREFIX = {
    "arunachal-pradesh-": ("96ca8e0f-8bd7-4854-ab33-79f5fa133dc2", "andhra pradesh public service commission"),
    "goa-": ("1a562d3c-d627-4745-9aa1-c3103833ff9c", "gujarat public service commission"),
    "kerala-": ("9063e339-fff1-4126-9268-c5024a2fbb9b", "karnataka public service commission"),
    "telangana-": ("644d79cb-af21-44da-85ec-765eaeddc433", "tripura public service commission"),
}

CREATE_ASSIGN = {
    "staff selection commission": [
        "national-ssc-combined-graduate-level-cgl",
        "national-ssc-combined-higher-secondary-level-chsl",
        "national-ssc-cpo-delhi-police-capf-sub-inspector",
        "national-ssc-gd-constable",
        "national-ssc-multi-tasking-staff-mts-havaldar",
    ],
    "railway recruitment boards": [
        "rrb-ntpc",
        "national-rrb-group-d-level-1",
        "national-rrb-je-alp-technician",
    ],
    "life insurance corporation of india": ["national-lic-aao-ado"],
    "state bank of india": ["sbi-po", "national-sbi-clerk-junior-associate"],
    "national testing agency": ["national-ugc-net", "national-csir-ugc-net"],
    "central board of secondary education": [
        "national-ctet-central-teacher-eligibility-test"
    ],
}

RENAMES = {
    "93c40cb4-363a-42f9-a35e-76c08d262c3c": ("upsc exam calendar", "union public service commission"),
    "7e4f20e4-7520-460e-8ecd-2e2059afbf3e": ("ibps tentative calendar", "institute of banking personnel selection"),
}

DEACTIVATE = [
    "delhi-ailet",
    "national-cat-common-admission-test",
    "national-clat-ug-pg",
    "national-cmat-common-management-admission-test",
    "national-cuet-postgraduate-cuet-pg",
    "national-cuet-undergraduate-cuet-ug",
    "national-iit-jam",
    "national-jee-advanced",
    "national-jee-main",
    "national-jest",
    "national-mat-management-aptitude-test",
    "national-neet-undergraduate-neet-ug",
    "national-nid-dat",
    "national-nift-entrance",
    "national-xat-xavier-aptitude-test",
    "national-gate-graduate-aptitude-test-in-engineering",
    "nabard-grade-a",
]

LEAVE_NULL = [
    "national-high-court-district-court-exams",
    "national-state-police-constable-si-exams",
    "national-state-teacher-eligibility-tests-tets",
    "national-state-teacher-recruitment-exams",
]

#: Every FK onto public.exam_cycles declared in app/supabase/migrations.
CYCLE_FK_TABLES = [
    "exam_phases",
    "exam_topic_coverage",
    "syllabus_documents",
    "syllabus_topic_mentions",
    "pyq_papers",
    "exam_topic_score_snapshots",
    "study_plans",
    "study_tasks",
    "mock_tests",
    "exam_competition_metrics",
    "exam_policy_updates",
    "exam_registry_actions",
    "writing_prompts",
    "exam_descriptive_requirements",
    "exam_document_evidence",
    "exam_document_evidence_roles",
    "exam_evidence_requirement_overrides",
    "exam_candidate_counts",
    "exam_cycle_streams",
]

PLACEHOLDER_PREDICATE = (
    "ec.reviewer_status = 'verified' and ec.notification_date is null "
    "and ec.application_start is null and ec.application_end is null "
    "and ec.exam_start is null and ec.source_url is null and not exists ( "
    "select 1 from _reg_fix_1_cycle_dependents d where d.cycle_id = ec.id )"
)


def _statements(keyword: str) -> list[str]:
    """Top-level-ish statements starting with `keyword`, split on ';'."""
    return [
        s.strip()
        for s in BODY.split(";")
        if re.match(rf"^{keyword}\b", s.strip())
    ]


def _section(start: str, end: str) -> str:
    low = MIGRATION.lower()
    i = low.index(start.lower())
    return re.sub(r"\s+", " ", low[i : low.index(end.lower(), i)])


# ── transaction shape ────────────────────────────────────────────────────────


def test_single_transaction():
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit;")
    assert BODY.count("begin;") == 1
    assert BODY.count("commit;") == 1


def test_header_carries_locked_org_mapping():
    head = MIGRATION.split("BEGIN;", 1)[0]
    for needle in (
        "arunachal-pradesh-* (6)  → 96ca8e0f-8bd7-4854-ab33-79f5fa133dc2",
        '"UPSC exam calendar"      → "Union Public Service Commission"',
        '"Central Board of Secondary Education" ← national-ctet-central-teacher-eligibility-test',
        "Leave NULL (multi-body umbrella rows)",
    ):
        assert needle in head


# ── S1 orgs ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("org_id", sorted(RENAMES))
def test_s1_rename_only_where_old_name(org_id):
    old, new = RENAMES[org_id]
    assert (
        f"update public.organizations set name = '{new}' "
        f"where id = '{org_id}' and name = '{old}'"
    ) in BODY


def test_s1_creates_six_orgs_only_when_absent():
    inserts = [s for s in _statements("insert") if s.startswith("insert into public.organizations")]
    assert len(inserts) == 1
    stmt = inserts[0]
    for name in CREATE_ASSIGN:
        assert f"('{name}')" in stmt
    assert stmt.split("values", 1)[1].count("('") == len(CREATE_ASSIGN)
    assert (
        "where (select applies from _reg_fix_1_ctx) and not exists "
        "( select 1 from public.organizations o where o.name = n.name )"
    ) in stmt


# ── S2 repoint ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("prefix", sorted(REPOINT_PREFIX))
def test_s2_prefix_groups(prefix):
    target, wrong = REPOINT_PREFIX[prefix]
    s2 = _section("── S2.", "── S3.")
    assert f"('{prefix}', '{target}'::uuid, '{wrong}')" in s2


@pytest.mark.parametrize("slug", sorted(REPOINT_EXISTING))
def test_s2_explicit_existing_org(slug):
    s2 = _section("── S2.", "── S3.")
    assert re.search(
        rf"\('{re.escape(slug)}',\s+'{REPOINT_EXISTING[slug]}', null\)", s2
    )


@pytest.mark.parametrize(
    "org,slug",
    [(org, slug) for org, slugs in CREATE_ASSIGN.items() for slug in slugs],
)
def test_s2_created_org_assignment(org, slug):
    s2 = _section("── S2.", "── S3.")
    assert re.search(rf"\('{re.escape(slug)}',\s+'{org}'\)", s2)


def test_s2_update_only_overwrites_null_or_known_wrong_org():
    updates = [s for s in _statements("update") if "conducting_organization_id = m.target_org_id" in s]
    assert len(updates) == 1
    stmt = updates[0]
    assert "where (select applies from _reg_fix_1_ctx) and e.slug = m.slug" in stmt
    assert (
        "and ( e.conducting_organization_id is null or e.conducting_organization_id in "
        "( select w.id from public.organizations w where w.name = m.wrong_org_name ) )"
    ) in stmt


@pytest.mark.parametrize("slug", LEAVE_NULL)
def test_umbrella_rows_never_referenced(slug):
    assert slug not in BODY


# ── S3 deactivate ────────────────────────────────────────────────────────────


def test_s3_deactivates_exactly_the_d2_slugs():
    updates = [s for s in _statements("update") if "set is_active = false" in s]
    assert len(updates) == 1
    stmt = updates[0]
    assert "where (select applies from _reg_fix_1_ctx) and is_active = true and slug in (" in stmt
    listed = re.findall(r"'([a-z0-9-]+)'", stmt.split("slug in (", 1)[1])
    assert sorted(listed) == sorted(DEACTIVATE)
    assert "management_mode" not in BODY


def test_rbi_test_exam_is_assert_only():
    assert "rbi-test-exam" not in _section("── S3.", "── S4.")
    assert "where slug = 'rbi-test-exam' and is_active" in BODY


# ── S4 downgrade ─────────────────────────────────────────────────────────────


def test_s4_downgrade_predicate():
    updates = [s for s in _statements("update") if "public.exam_cycles" in s]
    assert len(updates) == 1
    stmt = updates[0]
    assert "set reviewer_status = 'draft'" in stmt
    assert stmt.endswith(
        "where (select applies from _reg_fix_1_ctx) and " + PLACEHOLDER_PREDICATE
    )


@pytest.mark.parametrize("table", CYCLE_FK_TABLES)
def test_d3_dependents_cover_every_fk_table(table):
    assert f"['{table}', 'exam_cycle_id']" in BODY


def test_d3_dependents_are_to_regclass_guarded_and_catalog_swept():
    assert "if to_regclass('public.' || v_known[v_i][1]) is not null" in BODY
    assert "c.confrelid = 'public.exam_cycles'::regclass" in BODY


def test_fk_list_matches_migration_history():
    """Every FK onto exam_cycles that exists when REG-FIX-1 runs is in its list.

    Tables created by a later migration do not exist when 312 runs (and its
    catalog sweep covers whatever does), so only migrations up to it count.
    """
    found = set()
    mig_dir = MIGRATION_PATH.parent
    own_number = int(MIGRATION_PATH.name.split("_", 1)[0])
    for path in mig_dir.glob("*.sql"):
        prefix = path.name.split("_", 1)[0]
        if prefix.isdigit() and int(prefix) > own_number:
            continue
        lines = path.read_text(encoding="utf-8").lower().splitlines()
        for i, line in enumerate(lines):
            if not re.search(r"references\s+(public\.)?exam_cycles\b", line.split("--", 1)[0]):
                continue
            for j in range(i, -1, -1):
                m = re.search(
                    r"(?:create table(?: if not exists)?|alter table(?: if exists)?(?: only)?)"
                    r"\s+(?:public\.)?(\w+)",
                    lines[j],
                )
                if m:
                    found.add(m.group(1))
                    break
    assert found == set(CYCLE_FK_TABLES)


# ── S5 audit ─────────────────────────────────────────────────────────────────


def test_s5_audit_rows_for_exam_org_cycle():
    audits = [s for s in _statements("insert") if s.startswith("insert into public.admin_audit_logs")]
    assert len(audits) == 3
    joined = " ".join(audits)
    for entity in ("'exam'", "'organization'", "'exam_cycle'"):
        assert entity in joined
    for stmt in audits:
        assert "old_value, new_value, notes" in stmt
        assert "'reason', 'reg-fix-1'" in stmt
        assert "_snapshot" in stmt
    assert "exam_registry_actions (" not in BODY


# ── S6 self-check ────────────────────────────────────────────────────────────


def test_s6_self_check_assertions():
    s6 = _section("── S6.", "COMMIT;")
    assert "e.conducting_organization_id is distinct from m.target_org_id" in s6
    assert "name is distinct from 'union public service commission'" in s6
    assert "name is distinct from 'institute of banking personnel selection'" in s6
    for name in CREATE_ASSIGN:
        assert f"('{name}')" in s6
    for slug in DEACTIVATE + ["rbi-test-exam"]:
        assert f"'{slug}'" in s6
    assert PLACEHOLDER_PREDICATE in s6
    assert "join _reg_fix_1_cycle_snapshot s on s.cycle_id = ec.id" in s6
    assert "s.has_dependents" in s6
    assert s6.count("raise exception") >= 6
    assert "raise notice 'reg-fix-1 self-check: passed'" in s6


def test_no_op_on_a_database_without_the_production_registry():
    """e2e / local `supabase start` applies every migration to a fresh database."""
    assert "create temp table _reg_fix_1_ctx on commit drop as select count(*) = 2 as applies" in BODY
    assert "raise warning 'reg-fix-1: production registry anchors absent; skipping (no changes made)'; return;" in BODY
    assert "raise notice 'reg-fix-1 self-check: skipped (not the production registry)'; return;" in BODY
    # Every write to a real table is gated on the context flag.
    gated = [s for s in _statements("update") if "public.exam" in s]
    gated += [s for s in _statements("insert") if s.startswith("insert into public.organizations")]
    assert len(gated) == 4
    for stmt in gated:
        assert "(select applies from _reg_fix_1_ctx)" in stmt


def test_snapshot_taken_before_any_write():
    first_write = min(
        BODY.index("update public.organizations"),
        BODY.index("insert into public.organizations"),
        BODY.index("update public.exams"),
        BODY.index("update public.exam_cycles"),
    )
    for snap in (
        "_reg_fix_1_exam_snapshot",
        "_reg_fix_1_org_snapshot",
        "_reg_fix_1_cycle_snapshot",
    ):
        assert BODY.index(f"create temp table {snap}") < first_write


# ── data-only guarantees ─────────────────────────────────────────────────────


def test_every_update_has_a_where():
    updates = _statements("update")
    assert len(updates) == 5
    for stmt in updates:
        assert " where " in stmt, stmt
    # No UPDATE hides inside a DO block / dynamic SQL without being counted.
    assert len(re.findall(r"\bupdate\b", BODY)) == len(updates)


@pytest.mark.parametrize(
    "pattern",
    [
        r"\bcreate\s+(or\s+replace\s+)?(table|view|policy|materialized|function|trigger|index|unique)\b",
        r"\balter\s+(table|view|policy)\b",
        r"\bdrop\b",
        r"\bdelete\b",
        r"\btruncate\b",
        r"\bgrant\b",
        r"\brevoke\b",
        r"\bdisable\s+trigger\b",
        r"session_replication_role",
    ],
)
def test_no_ddl_and_no_row_removal(pattern):
    assert not re.search(pattern, BODY_NO_TEMP_CLAUSE)


def test_only_temp_tables_are_created_and_all_are_transaction_scoped():
    creates = re.findall(r"\bcreate\s+[a-z ]*?table\s+(\S+)", BODY)
    assert len(creates) == 6
    assert all(name.startswith("_reg_fix_1_") for name in creates)
    assert BODY.count("create temp table") == 6
    assert BODY.count("on commit drop") == 6


def test_no_slug_or_exam_name_edits():
    assert not re.search(r"set\s+slug\b", BODY)
    for stmt in _statements("update"):
        if stmt.startswith("update public.exams"):
            assert not re.search(r"\bname\s*=", stmt.split(" where ", 1)[0])
