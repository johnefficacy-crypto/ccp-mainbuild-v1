"""Migration 364 — REG-DEDUP-1: retire the non-canonical row of each duplicate
exam identity.

Same convention as `test_reg_add_2_migration.py`: CI has no live-DB migration
harness, so these assert against the migration SQL TEXT and the census file.
The operator proves the deployed result with
`workbench/sql/REG-DEDUP-1_census.sql`.

What is pinned:
  * the only write to a real table is `UPDATE public.exams SET is_active =
    false` plus the audit insert — no DELETE, no DDL, no slug / name /
    management_mode edit, no data moved;
  * the exact (retire → keep) pairs, and that a canonical slug is never retired;
  * the combined RRB row and the wave-5 split rows are not touched;
  * every guard that can skip a pair, and that the update is limited to pairs
    decided `retire` whose row is still active (idempotent);
  * the census is read-only and previews the same pairs and the same decisions.
"""
from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[3]
MIGRATION_PATH = (
    _ROOT / "app" / "supabase" / "migrations"
    / "364_reg_dedup_1_retire_duplicate_exam_identities.sql"
)
CENSUS_PATH = _ROOT / "workbench" / "sql" / "REG-DEDUP-1_census.sql"
AUDIT_PATH = _ROOT / "docs" / "audits" / "REG-DEDUP-1.md"


def _body(text: str) -> str:
    """Executable statements only, lower-cased, whitespace collapsed."""
    return re.sub(
        r"\s+", " ",
        "\n".join(line.split("--", 1)[0] for line in text.lower().splitlines()),
    ).strip()


BODY = _body(MIGRATION_PATH.read_text(encoding="utf-8"))
CENSUS = _body(CENSUS_PATH.read_text(encoding="utf-8"))

#: retire slug -> canonical slug
PAIRS = {
    "gujarat-gas-gcs-class-i-ii-combined-competitive-exam": "gujarat-gpsc-class-1-2",
    "gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams":
        "gujarat-gpsc-dyso-deputy-mamlatdar",
    "maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination":
        "maharashtra-mpsc-rajyaseva-maharashtra-civil-services",
    "maharashtra-state-services-main-examination":
        "maharashtra-mpsc-rajyaseva-maharashtra-civil-services",
    "uttar-pradesh-combined-state-upper-subordinate-services-pcs": "uttar-pradesh-uppsc-pcs",
    "rajasthan-ras-rts-combined-competitive-exam":
        "rajasthan-rpsc-rajasthan-administrative-service-ras",
    "madhya-pradesh-state-service-examination": "madhya-pradesh-mppsc-state-service-exam",
}

RRB_ROWS = (
    "national-rrb-je-alp-technician",
    "national-rrb-junior-engineer-je",
    "national-rrb-assistant-loco-pilot-alp",
    "national-rrb-technician",
)

DECISIONS = (
    "skip: row absent",
    "no-op: already retired",
    "skip: canonical row is not active",
    "skip: different conducting organizations",
    "skip: retire row holds more user data",
    "skip: retire row holds more registry content",
)


def _pairs_in(text: str) -> dict[str, str]:
    return dict(re.findall(r"\('([a-z0-9-]+)',\s*'([a-z0-9-]+)'\)", text))


def test_transactional_and_numbered_364():
    assert MIGRATION_PATH.name.startswith("364_")
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit;")
    assert BODY.count("begin;") == 1 and BODY.count("commit;") == 1


def test_exact_pairs():
    spec = BODY.split("insert into _reg_dedup_1_pairs (retire_slug, keep_slug) values", 1)[1]
    spec = spec.split(";", 1)[0]
    assert _pairs_in(spec) == PAIRS


def test_a_canonical_slug_is_never_retired():
    assert not set(PAIRS) & set(PAIRS.values())
    assert "a canonical slug is also listed for retirement" in BODY


def test_rrb_rows_are_not_touched():
    for slug in RRB_ROWS:
        assert slug not in BODY


def test_only_write_to_exams_is_the_retire_update():
    updates = re.findall(r"update (public\.[a-z_]+)[^;]*;", BODY)
    assert updates == ["public.exams"]
    stmt = re.search(r"update public\.exams e[^;]*;", BODY).group(0)
    assert stmt.startswith("update public.exams e set is_active = false from _reg_dedup_1_pairs p")
    assert "p.decision = 'retire'" in stmt
    assert "e.id = p.retire_id" in stmt
    assert "and e.is_active" in stmt
    # The only other updates are on the transaction-scoped decision table.
    others = re.findall(r"update ([a-z0-9_.]+)", BODY)
    assert set(others) == {"public.exams", "_reg_dedup_1_pairs"}


def test_no_row_removal_no_ddl_no_identity_edit():
    for pattern in (r"\bdelete\b", r"\btruncate\b", r"\bdrop (table|column|index|constraint)\b",
                    r"\balter\b", r"\bcreate (unique )?index\b", r"\bset slug\b", r"\bset name\b",
                    r"\bmanagement_mode *="):
        assert not re.search(pattern, BODY), pattern
    creates = re.findall(r"create ([a-z ]*?)table (\S+)", BODY)
    assert creates and all(kind.strip() == "temp" for kind, _ in creates)
    assert BODY.count("on commit drop") == len(creates)
    inserts = set(re.findall(r"insert into ([a-z0-9_.]+)", BODY))
    assert inserts == {"_reg_dedup_1_pairs", "public.admin_audit_logs"}


def test_every_skip_guard_is_present():
    for decision in DECISIONS:
        assert decision in BODY, decision
    # A skipped pair is reported, never forced.
    assert "left untouched, operator decision needed" in BODY


def test_user_data_outranks_registry_content():
    assert "when v_ru > v_ku then 'skip: retire row holds more user data'" in BODY
    assert ("when v_ru = v_ku and v_rc > v_kc then "
            "'skip: retire row holds more registry content'") in BODY


def test_references_are_catalog_swept_and_include_the_fk_less_user_targets():
    assert "c.confrelid = 'public.exams'::regclass" in BODY
    assert "u.attname = 'user_id'" in BODY
    assert "to_regclass('public.user_exam_goals')" in BODY
    assert "from public.profiles where target_exam in ($1, $2)" in BODY


def test_audit_rows_only_for_exams_this_run_retired():
    audit = re.search(r"insert into public\.admin_audit_logs[^;]*;", BODY).group(0)
    assert "'registry.reg_dedup_1.exam_retire'" in audit
    assert "'reg-dedup-1'" in audit
    assert "'canonical_slug', p.keep_slug" in audit
    assert "where s.is_active and not e.is_active" in audit


def test_self_check_pins_the_untouched_columns():
    assert ("(e.slug, e.name, e.management_mode, e.conducting_organization_id) is distinct from "
            "(s.slug, s.name, s.management_mode, s.conducting_organization_id)") in BODY
    assert "reg-dedup-1 self-check: exam row count changed" in BODY


def test_census_is_read_only():
    assert CENSUS.startswith("begin transaction read only;")
    assert CENSUS.endswith("rollback;")
    for pattern in (r"\binsert\b", r"\bupdate\b", r"\bdelete\b", r"\btruncate\b", r"\balter\b",
                    r"\bdrop\b", r"\bcreate\b", r"\bset \b"):
        assert not re.search(pattern, CENSUS), pattern


def test_census_previews_the_same_pairs_and_decisions():
    preview = CENSUS.split("with pairs(retire_slug, keep_slug) as (values", 1)[1].split("refs as (", 1)[0]
    assert _pairs_in(preview) == PAIRS
    for decision in DECISIONS:
        assert decision in CENSUS, decision
    for slug in RRB_ROWS:
        assert slug in CENSUS


def test_audit_names_every_slug():
    audit = AUDIT_PATH.read_text(encoding="utf-8")
    for slug in (*PAIRS, *PAIRS.values(), *RRB_ROWS):
        assert f"`{slug}`" in audit, slug
