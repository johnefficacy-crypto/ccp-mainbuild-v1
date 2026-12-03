"""Migration 317 — PHASE-FIX-1: exam phase templates.

Same convention as the other `test_*_migration.py` files: CI has no live-DB
migration harness, so these assert against the migration SQL TEXT. The operator
proves the deployed result with `workbench/sql/PHASE-FIX-1_verify.sql`.

What is pinned:
  * the locked names / slugs / orders of P1–P4 and P6;
  * G1 — dependents come from pg_constraint, with no hard-coded FK list;
  * G2 — every created phase carries a phase_kind the migration-210 CHECK allows;
  * G3 — one audit insert per create / change / removal, driven by a snapshot
    diff (so a re-run writes nothing);
  * G4 — the self-check assertions are present;
  * G5 — single transaction; every UPDATE / DELETE carries a WHERE; no DDL
    beyond transaction-scoped temp tables.
"""

from __future__ import annotations

import pathlib
import re

import pytest

_ROOT = pathlib.Path(__file__).resolve().parents[3]
MIGRATIONS = _ROOT / "app" / "supabase" / "migrations"
MIGRATION_PATH = MIGRATIONS / "317_phase_fix_1_phase_templates.sql"
MIGRATION = MIGRATION_PATH.read_text(encoding="utf-8")

#: Executable statements only, lower-cased, whitespace collapsed.
BODY = re.sub(
    r"\s+",
    " ",
    "\n".join(line.split("--", 1)[0] for line in MIGRATION.lower().splitlines()),
).strip()

BODY_NO_TEMP_CLAUSE = BODY.replace("on commit drop", "")

CTET = "national-ctet-central-teacher-eligibility-test"
RRB = "national-rrb-je-alp-technician"
CGL = "national-ssc-combined-graduate-level-cgl"
MTS = "national-ssc-multi-tasking-staff-mts-havaldar"
IFSCA = "ifsca-grade-a"
UGC = "national-ugc-net"
SEBI = "sebi-grade-a"
PFRDA = "pfrda-grade-a"

#: (exam, old slug, old name, new name, new slug, new order | "null")
RENAMES = [
    (CTET, "paper-i-and", "paper i and", "exam", "exam", "1"),
    (RRB, "cbt-stages", "cbt stages", "cbt 1", "cbt-1", "1"),
    (UGC, "cbt-paper-i-paper-ii", "cbt paper i + paper ii", "cbt", "cbt", "null"),
]

#: (exam, name, slug, order | "null", phase_kind)
ADDS = [
    (RRB, "cbt 2", "cbt-2", "2", "objective_written"),
    (RRB, "cbt", "cbt", "1", "objective_written"),
    (CGL, "tier iii", "tier-iii", "3", "descriptive_written"),
    (MTS, "paper i", "paper-i", "5", "objective_written"),
    (MTS, "paper ii", "paper-ii", "6", "descriptive_written"),
    (IFSCA, "coding test", "coding-test", "3", "other"),
    (SEBI, "interview", "interview", "null", "interview"),
    (PFRDA, "interview", "interview", "null", "interview"),
]

#: (exam, label, new order)
REORDERS = [
    (RRB, "aptitude", "3"),
    (RRB, "skill", "4"),
    (RRB, "document verification", "5"),
    (RRB, "medical", "6"),
    (CGL, "document verification", "4"),
]

INTERVIEW_PREDICATE = "(p.phase_kind = 'interview' or p.phase_name ilike '%interview%')"


def _statements(keyword: str) -> list[str]:
    """Top-level-ish statements starting with `keyword`, split on ';'."""
    return [s.strip() for s in BODY.split(";") if re.match(rf"^{keyword}\b", s.strip())]


def _section(start: str, end: str) -> str:
    low = MIGRATION.lower()
    i = low.index(start.lower())
    return re.sub(r"\s+", " ", low[i : low.index(end.lower(), i)])


def _phase_kind_check_values() -> set[str]:
    sql = (MIGRATIONS / "210_exam_phase_kind_and_cycle_planner_exposure.sql").read_text(
        encoding="utf-8"
    )
    block = sql.split("phase_kind in (", 1)[1].split(")", 1)[0]
    return set(re.findall(r"'([a-z_]+)'", block))


# ── G5 transaction shape / data-only ─────────────────────────────────────────


def test_single_transaction():
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit;")
    assert BODY.count("begin;") == 1
    assert BODY.count("commit;") == 1


def test_data_only_no_ddl_beyond_temp_tables():
    for stmt in _statements("create"):
        assert stmt.startswith("create temp table _phase_fix_1_"), stmt
    for forbidden in (
        "alter table",
        "drop table",
        "create policy",
        "create index",
        "create or replace",
        "truncate",
    ):
        assert forbidden not in BODY_NO_TEMP_CLAUSE
    assert " drop " not in BODY_NO_TEMP_CLAUSE


def test_every_update_and_delete_is_scoped():
    updates = _statements("update")
    deletes = _statements("delete")
    assert len(updates) == 4
    assert len(deletes) == 1
    for stmt in updates + deletes:
        assert " where " in stmt
        assert "p.exam_id = x.exam_id" in stmt
    # Exam-level rename + re-order stay on templates; the G6 rename is
    # cycle-bound only; the retire pair (delete + cancel) covers both levels.
    assert sum("p.exam_cycle_id is null" in s for s in updates) == 2
    assert sum("p.exam_cycle_id is not null" in s for s in updates) == 1
    assert "exam_cycle_id is" not in deletes[0]


def test_scope_is_the_eight_exam_slugs_and_never_rbi():
    ctx = _section("── C.", "-- Renames (exam-level)")
    listed = set(re.findall(r"'([a-z0-9-]+)'", ctx.split("where e.slug in (", 1)[1]))
    assert listed == {CTET, RRB, CGL, MTS, IFSCA, UGC, SEBI, PFRDA}
    assert "'rbi-grade-b'" not in BODY


def test_no_hard_coded_ids():
    assert not re.search(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", BODY
    )


# ── P1 / P2 / P4 renames ─────────────────────────────────────────────────────


@pytest.mark.parametrize("exam,old_slug,old_name,new_name,new_slug,new_order", RENAMES)
def test_rename_rows(exam, old_slug, old_name, new_name, new_slug, new_order):
    assert (
        f"('{exam}', '{old_slug}', '{old_name}', '{new_name}', '{new_slug}', {new_order})"
    ) in BODY


def test_rename_table_holds_exactly_the_locked_renames():
    stmt = next(s for s in _statements("insert") if "_phase_fix_1_renames" in s)
    assert stmt.split("values", 1)[1].count("('") == len(RENAMES)


def test_rename_matches_by_exam_and_slug_and_keeps_id():
    s1 = _section("── S1.", "── S1b.")
    assert "set phase_name = t.new_name, phase_slug = t.new_slug" in s1
    assert "phase_order = coalesce(t.new_order, p.phase_order)" in s1
    assert "and p.phase_slug = t.old_slug" in s1
    assert "insert" not in s1 and "delete" not in s1


def test_guard_refuses_name_mismatch_and_taken_target_slug():
    g = _section("── G.", "── S1.")
    assert "lower(btrim(p.phase_name)) <> lower(t.old_name)" in g
    assert "phase name does not match the export" in g
    assert "rename target slug already taken" in g


# ── P1 retire: delete only with zero dependents ──────────────────────────────


def test_retire_target_is_or_paper_ii_only():
    stmt = next(s for s in _statements("insert") if "_phase_fix_1_retires" in s)
    assert f"('{CTET}', 'or-paper-ii', 'or paper ii')" in stmt
    assert stmt.split("values", 1)[1].count("('") == 1


def test_delete_requires_zero_dependents():
    stmt = _statements("delete")[0]
    assert stmt.startswith(
        "delete from public.exam_phases p using _phase_fix_1_retires r"
    )
    assert "and p.phase_slug = r.old_slug" in stmt
    assert (
        "and not exists ( select 1 from _phase_fix_1_dependents d where d.phase_id = p.id )"
    ) in stmt


def test_referenced_retire_target_is_cancelled_instead():
    stmt = next(s for s in _statements("update") if "set status = 'cancelled'" in s)
    assert "from _phase_fix_1_retires r" in stmt
    assert "and p.status <> 'cancelled'" in stmt
    assert (
        "and exists ( select 1 from _phase_fix_1_dependents d where d.phase_id = p.id )"
    ) in stmt
    assert "it is cancelled instead of deleted" in BODY


# ── G1 generic FK discovery ──────────────────────────────────────────────────


def test_g1_dependents_discovered_from_catalog():
    p = _section("-- G1:", "── G.")
    assert "from pg_constraint c" in p
    assert "c.contype = 'f'" in p
    assert "c.confrelid = 'public.exam_phases'::regclass" in p
    assert "fa.attname = 'id'" in p
    assert "execute format(" in p
    assert "references exam_phases by a key other than id" in p


def test_g1_no_hard_coded_fk_table_list():
    """Tables that reference exam_phases in the migration history must NOT be
    named in the migration — the list is discovered at runtime."""
    referencing = set()
    for path in MIGRATIONS.glob("*.sql"):
        if path == MIGRATION_PATH:
            continue
        lines = path.read_text(encoding="utf-8").lower().splitlines()
        for i, line in enumerate(lines):
            if not re.search(
                r"references\s+(public\.)?exam_phases\b", line.split("--", 1)[0]
            ):
                continue
            for j in range(i, -1, -1):
                m = re.search(
                    r"(?:create table(?: if not exists)?|alter table(?: if exists)?(?: only)?)"
                    r"\s+(?:public\.)?(\w+)",
                    lines[j],
                )
                if m:
                    referencing.add(m.group(1))
                    break
    assert len(referencing) >= 10  # sanity: the history really has many
    for table in referencing - {"exam_phases"}:
        assert not re.search(rf"\b{table}\b", BODY), table


# ── P2 / P3 re-orders ────────────────────────────────────────────────────────


@pytest.mark.parametrize("exam,label,new_order", REORDERS)
def test_reorder_rows(exam, label, new_order):
    assert re.search(rf"\('{exam}', '{label}', '[^']+', {new_order}\)", BODY)


def test_reorder_table_is_exact_and_mts_is_untouched():
    stmt = next(s for s in _statements("insert") if "_phase_fix_1_reorders" in s)
    assert stmt.split("values", 1)[1].count("('n") + stmt.split("values", 1)[1].count(
        "('i"
    ) == len(REORDERS)
    assert MTS not in stmt


def test_reorder_update_is_idempotent_and_unambiguous():
    s3 = _section("── S3.", "── S4.")
    assert "and p.phase_order is distinct from o.new_order" in s3
    assert "and p.status <> 'cancelled'" in s3
    assert "ambiguous re-order target" in BODY


# ── P2 / P3 / P6 exam-level adds, G2 phase_kind ──────────────────────────────


@pytest.mark.parametrize("exam,name,slug,order,kind", ADDS)
def test_add_rows(exam, name, slug, order, kind):
    assert f"('{exam}', '{name}', '{slug}', {order}, '{kind}')" in BODY


def test_add_table_holds_exactly_the_locked_adds():
    stmt = next(s for s in _statements("insert") if "into _phase_fix_1_adds" in s)
    assert stmt.split("values", 1)[1].count("('") == len(ADDS)


def test_g2_phase_kinds_are_in_the_check_list():
    allowed = _phase_kind_check_values()
    assert {"objective_written", "descriptive_written", "interview", "other"} <= allowed
    for *_rest, kind in ADDS:
        assert kind in allowed


def test_adds_are_exam_level_idempotent_and_leave_structure_null():
    s4 = _section("── S4.", "── S5.")
    assert (
        "(exam_id, exam_cycle_id, phase_name, phase_slug, phase_order, phase_kind, status, metadata)"
    ) in s4
    assert "x.exam_id, null, a.phase_name, a.phase_slug" in s4
    assert "and p.phase_slug = a.phase_slug" in s4  # not-exists on the slug
    assert (
        "replace(lower(p.phase_name), ' ', '') = replace(lower(a.phase_name), ' ', '')"
        in s4
    )
    assert "jsonb_build_object('added_by', 'phase-fix-1')" in s4
    for col in (
        "mode",
        "duration_mins",
        "total_questions",
        "total_marks",
        "negative_marking",
    ):
        assert col not in BODY


# ── P6 cycle-bound undated interviews ────────────────────────────────────────


def test_p6_cycle_interviews():
    s5 = _section("── S5.", "── S6.")
    assert "where x.slug in ('sebi-grade-a', 'pfrda-grade-a')" in s5
    assert "and c.status <> 'cancelled'" in s5
    assert (
        f"and not exists ( select 1 from public.exam_phases p where p.exam_cycle_id = c.id and p.status <> 'cancelled' and {INTERVIEW_PREDICATE})"
        in s5
    )
    assert "'interview', 'expected', null, null," in s5
    assert (
        "jsonb_build_object('dates', 'not_announced', 'added_by', 'phase-fix-1')"
    ) in s5
    assert (
        "(select coalesce(max(p.phase_order), 0) + 1 from public.exam_phases p where p.exam_cycle_id = c.id)"
        in s5
    )


def test_p6_slug_follows_existing_cycle_pattern():
    s5 = _section("── S5.", "── S6.")
    assert "q.phase_slug ~ ('^' || x.slug || '-.+-[0-9]{4}$')" in s5
    assert "then x.slug || '-interview-' || c.year" in s5
    assert "else 'interview'" in s5


def test_p6_never_writes_exam_cycles():
    assert "update public.exam_cycles" not in BODY
    assert "insert into public.exam_cycles" not in BODY
    assert "delete from public.exam_cycles" not in BODY


# ── G3 audit + idempotence ───────────────────────────────────────────────────


def test_g3_audit_rows_create_update_delete():
    audits = [
        s
        for s in _statements("insert")
        if s.startswith("insert into public.admin_audit_logs")
    ]
    skip_audits = [s for s in audits if "phase_rename_skipped" in s]
    audits = [s for s in audits if "phase_rename_skipped" not in s]
    assert len(audits) == 3 and len(skip_audits) == 1
    joined = " ".join(audits)
    for action in ("phase_create", "phase_update", "phase_cancel", "phase_delete"):
        assert f"'registry.phase_fix_1.{action}'" in joined
    for stmt in audits:
        assert (
            "(actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)"
        ) in stmt
        assert "'migration:317_phase_fix_1_phase_templates'" in stmt
        assert "'exam_phase'" in stmt
        assert "'reason', 'phase-fix-1'" in stmt
        assert stmt.rstrip().count("'phase-fix-1'") >= 2  # reason + notes
        assert "_phase_fix_1_phase_snapshot" in stmt


# ── G6 cycle-bound phases follow the template ────────────────────────────────


def test_g6_cycle_bound_rename_is_rename_only():
    s1b = _section("── S1b.", "── S2.")
    assert s1b.count("update public.exam_phases p") == 1
    assert (
        "set phase_name = t.new_name, phase_slug = t.new_slug, updated_at = now()"
        in s1b
    )
    assert "phase_order =" not in s1b  # the cycle keeps its own order
    assert "p.exam_cycle_id is not null" in s1b
    assert "and p.phase_slug = t.old_slug" in s1b
    assert "from _phase_fix_1_renames t" in s1b  # same rename table as P1/P2/P4
    assert "insert" not in s1b and "delete" not in s1b


def test_g6_collision_is_skipped_with_warning_not_raised():
    p = _section("── P.", "── G.")
    assert "create temp table _phase_fix_1_rename_skips on commit drop" in p
    assert "q.exam_cycle_id = p.exam_cycle_id and q.phase_slug = t.new_slug" in p
    g = _section("── G.", "── S1.")
    assert "raise warning 'phase-fix-1: %/% on cycle % (phase %) not renamed" in g
    s1b = _section("── S1b.", "── S2.")
    assert "select 1 from _phase_fix_1_rename_skips k where k.phase_id = p.id" in s1b


def test_g6_skip_gets_one_guarded_audit_row():
    s6 = _section("── S6.", "── S7.")
    stmt = next(
        s
        for s in s6.split(";")
        if "'registry.phase_fix_1.phase_rename_skipped'" in s and "insert into" in s
    )
    assert "from _phase_fix_1_rename_skips k" in stmt
    assert "'skipped', true" in stmt and "'wanted_phase_slug', k.new_slug" in stmt
    assert "where not exists ( select 1 from public.admin_audit_logs a" in stmt
    assert "a.entity_id = k.phase_id::text" in stmt


def test_g6_cycle_bound_or_paper_ii_follows_the_dependent_rule():
    s2 = _section("── S2.", "── S3.")
    assert "exam_cycle_id" not in s2  # exam-level and cycle-bound alike
    assert s2.count("and p.phase_slug = r.old_slug") == 2
    p = _section("-- g1:", "-- g6:")
    assert "p.exam_cycle_id is null" not in p  # dependents counted for every target


def test_g6_self_check_no_old_slug_left():
    s7 = _section("── S7.", "commit;")
    assert "phase still on an old slug" in s7
    assert "from _phase_fix_1_rename_skips k where k.phase_id = p.id" in s7
    assert "p.status = 'cancelled'" in s7


def test_g6_verify_query_8_is_pass_fail():
    verify = (_ROOT / "workbench" / "sql" / "PHASE-FIX-1_verify.sql").read_text(
        encoding="utf-8"
    )
    q8 = verify.lower().split("── query 8", 1)[1]
    assert "'g6_no_old_slugs' as check_name" in q8
    assert "as pass" in q8 and "as detail" in q8
    assert "registry.phase_fix_1.phase_rename_skipped" in q8
    for slug in ("paper-i-and", "or-paper-ii", "cbt-stages", "cbt-paper-i-paper-ii"):
        assert f"'{slug}'" in q8


def test_g3_audit_is_a_snapshot_diff_so_reruns_write_nothing():
    s6 = _section("── S6.", "── S7.")
    assert (
        "where not exists (select 1 from _phase_fix_1_phase_snapshot s where s.id = p.id)"
        in s6
    )
    for col in ("phase_name", "phase_slug", "phase_order", "phase_kind", "status"):
        assert re.search(rf"p\.{col}\s+is distinct from s\.{col}", s6)
    assert (
        "where not exists (select 1 from public.exam_phases p where p.id = s.id)" in s6
    )
    # the snapshot is taken before any write
    assert BODY.index("create temp table _phase_fix_1_phase_snapshot") < BODY.index(
        "update public.exam_phases"
    )


# ── G4 self-check ────────────────────────────────────────────────────────────


def test_g4_self_check_assertions():
    s7 = _section("── S7.", "COMMIT;")
    for name in (
        "'paper i and'",
        "'or paper ii'",
        "'cbt stages'",
        "'cbt paper i + paper ii'",
    ):
        assert name in s7
    assert "broken phase name still active" in s7
    assert "rename not applied" in s7
    assert "added phase missing or duplicated" in s7
    assert "where g.cnt <> 1" in s7
    assert "cycle without exactly one interview phase" in s7
    assert "c.exam_start is distinct from s.exam_start" in s7
    assert "c.exam_end is distinct from s.exam_end" in s7
    assert "removed outside the retire rule" in s7
    assert s7.count("raise exception") >= 7


def test_g5_no_op_without_the_exams():
    assert "none of the exams in scope exist; skipping (no changes made)" in BODY
    assert "self-check: skipped (no exam in scope exists)" in BODY
    assert "absent; skipped" in BODY


# ── verify SQL ───────────────────────────────────────────────────────────────


def test_verify_sql_is_read_only_and_covers_every_decision():
    verify = (_ROOT / "workbench" / "sql" / "PHASE-FIX-1_verify.sql").read_text(
        encoding="utf-8"
    )
    code = "\n".join(line.split("--", 1)[0] for line in verify.lower().splitlines())
    for forbidden in ("insert ", "update ", "delete ", "alter ", "drop ", "create "):
        assert forbidden not in code
    for check in (
        "p1_ctet",
        "p2_rrb",
        "p3_added_phases",
        "p4_ugc_net",
        "p6_interviews",
        "audit_rows",
    ):
        assert f"'{check}" in code
    assert code.count("as check_name") >= 6
