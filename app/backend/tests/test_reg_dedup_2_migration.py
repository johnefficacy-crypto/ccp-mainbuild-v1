"""Migration 366 — REG-DEDUP-2: hide two duplicate exam rows and four umbrella rows.

Same shape as `test_reg_dedup_1_migration.py`: these assert against the SQL TEXT.
`test_reg_dedup_2_migration_integration.py` applies it to a real Postgres.

What is pinned:
  * the only write to a real table is `UPDATE public.exams SET is_active =
    false` plus the audit insert — no DELETE, no DDL, no slug / name /
    management_mode edit, no data moved;
  * the exact rows, and that a canonical slug is never hidden;
  * the combined RRB row and the separate rows are not touched (D2);
  * every guard that can skip a row;
  * the census and verify files are read-only, one statement per block, and the
    census previews the same rows and decisions.
"""
from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[3]
MIGRATION_PATH = (
    _ROOT / "app" / "supabase" / "migrations"
    / "366_reg_dedup_2_hide_duplicate_and_umbrella_exams.sql"
)
CENSUS_PATH = _ROOT / "workbench" / "sql" / "REG-DEDUP-2_census.sql"
VERIFY_PATH = _ROOT / "workbench" / "sql" / "REG-DEDUP-2_verify.sql"
AUDIT_PATH = _ROOT / "docs" / "audits" / "REG-DEDUP-2.md"


def _body(text: str) -> str:
    """Executable statements only, lower-cased, whitespace collapsed."""
    return re.sub(
        r"\s+", " ",
        "\n".join(line.split("--", 1)[0] for line in text.lower().splitlines()),
    ).strip()


BODY = _body(MIGRATION_PATH.read_text(encoding="utf-8"))
CENSUS = _body(CENSUS_PATH.read_text(encoding="utf-8"))
VERIFY = _body(VERIFY_PATH.read_text(encoding="utf-8"))

#: hide slug -> canonical slug ("" = umbrella row, none)
ROWS = {
    "bihar-integrated-combined-competitive-examination":
        "bihar-bpsc-combined-competitive-examination-cce",
    "rajasthan-rajasthan-state-and-subordinate-services":
        "rajasthan-rpsc-rajasthan-administrative-service-ras",
    "national-state-police-constable-si-exams": "",
    "national-state-teacher-eligibility-tests-tets": "",
    "national-state-teacher-recruitment-exams": "",
    "national-high-court-district-court-exams": "",
}

RRB_ROWS = (
    "national-rrb-je-alp-technician",
    "national-rrb-junior-engineer-je",
    "national-rrb-assistant-loco-pilot-alp",
    "national-rrb-technician",
)

DECISIONS = (
    "skip: row absent",
    "no-op: already hidden",
    "skip: umbrella row is used by a learner",
    "skip: umbrella row holds published content",
    "skip: canonical row is not active",
    "skip: different conducting organizations",
    "skip: hide row holds more user data",
    "skip: hide row holds more registry content",
)


def _rows_in(text: str) -> dict[str, str]:
    return dict(re.findall(r"\('([a-z0-9-]+)',\s*(?:'([a-z0-9-]+)'|null(?:::text)?)\)", text))


def test_transactional_and_numbered_366():
    assert MIGRATION_PATH.name.startswith("366_")
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit;")
    assert BODY.count("begin;") == 1 and BODY.count("commit;") == 1


def test_exact_rows():
    spec = BODY.split("insert into _reg_dedup_2_rows (hide_slug, keep_slug) values", 1)[1]
    assert _rows_in(spec.split(";", 1)[0]) == ROWS


def test_a_canonical_slug_is_never_hidden():
    assert not set(ROWS) & set(ROWS.values())
    assert "a canonical slug is also listed for hiding" in BODY


def test_rrb_rows_are_not_touched():
    for slug in RRB_ROWS:
        assert slug not in BODY


def test_only_write_to_exams_is_the_hide_update():
    assert re.findall(r"update (public\.[a-z_]+)[^;]*;", BODY) == ["public.exams"]
    stmt = re.search(r"update public\.exams e[^;]*;", BODY).group(0)
    assert stmt.startswith("update public.exams e set is_active = false from _reg_dedup_2_rows p")
    assert "p.decision = 'hide'" in stmt
    assert "e.id = p.hide_id" in stmt
    assert "and e.is_active" in stmt
    assert set(re.findall(r"update ([a-z0-9_.]+)", BODY)) == {"public.exams", "_reg_dedup_2_rows"}


def test_no_row_removal_no_ddl_no_identity_edit():
    for pattern in (r"\bdelete\b", r"\btruncate\b", r"\bdrop (table|column|index|constraint)\b",
                    r"\balter\b", r"\bcreate (unique )?index\b", r"\bset slug\b", r"\bset name\b",
                    r"\bmanagement_mode *="):
        assert not re.search(pattern, BODY), pattern
    creates = re.findall(r"create ([a-z ]*?)table (\S+)", BODY)
    assert creates and all(kind.strip() == "temp" for kind, _ in creates)
    assert BODY.count("on commit drop") == len(creates)
    inserts = set(re.findall(r"insert into ([a-z0-9_.]+)", BODY))
    assert inserts == {"_reg_dedup_2_rows", "public.admin_audit_logs"}


def test_every_skip_guard_is_present_and_warned():
    for decision in DECISIONS:
        assert decision in BODY, decision
    assert BODY.count("raise warning") == 2


def test_audit_rows_only_for_exams_this_run_hid():
    audit = re.search(r"insert into public\.admin_audit_logs[^;]*;", BODY).group(0)
    assert "'registry.reg_dedup_2.exam_retire'" in audit
    assert "'reg-dedup-2'" in audit
    assert "where s.is_active and not e.is_active" in audit


def test_self_check_pins_the_untouched_columns():
    assert ("(e.slug, e.name, e.management_mode, e.conducting_organization_id) is distinct from "
            "(s.slug, s.name, s.management_mode, s.conducting_organization_id)") in BODY
    assert "reg-dedup-2 self-check: exam row count changed" in BODY


def test_census_and_verify_are_read_only_one_statement_per_block():
    for text, path in ((CENSUS, CENSUS_PATH), (VERIFY, VERIFY_PATH)):
        for pattern in (r"\binsert\b", r"\bupdate\b", r"\bdelete\b", r"\btruncate\b", r"\balter\b",
                        r"\bdrop\b", r"\bcreate\b", r"\bset \b"):
            assert not re.search(pattern, text), pattern
        statements = [s.strip() for s in text.split(";") if s.strip()]
        assert all(s.startswith(("select", "with")) for s in statements)
        blocks = re.findall(r"^-- ── Block \d+", path.read_text(encoding="utf-8"), re.M)
        assert len(blocks) == len(statements)


def test_census_previews_the_same_rows_and_decisions():
    preview = CENSUS.split("with pairs(hide_slug, keep_slug) as (values", 1)[1].split("refs as (", 1)[0]
    assert _rows_in(preview) == ROWS
    for decision in DECISIONS:
        assert decision in CENSUS, decision
    for slug in RRB_ROWS:
        assert slug in CENSUS and slug in VERIFY


def test_audit_names_every_slug():
    audit = AUDIT_PATH.read_text(encoding="utf-8")
    for slug in (*ROWS, *filter(None, ROWS.values()), *RRB_ROWS):
        assert f"`{slug}`" in audit, slug
