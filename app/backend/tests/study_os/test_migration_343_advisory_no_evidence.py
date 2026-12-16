"""Static contract for migration 343 (EWP-SW-1 / SW-a: advisory never evidence).

Each replaced function must equal its previous definition except for the
SW-a edits below (whitespace-normalised). Anything else — a dropped clause, a
changed lease, a new side effect — fails this test.
"""
from __future__ import annotations

import re
from pathlib import Path

_MIG = Path(__file__).parents[3] / "supabase/migrations"
_NEW = next(_MIG.glob("343_*.sql")).read_text()


def _fn(sql: str, name: str) -> str:
    m = re.search(
        rf"CREATE OR REPLACE FUNCTION public\.{name}\(.*?\n\$\$;", sql, re.S)
    assert m, f"{name} not found"
    return m.group(0)


def _norm(s: str) -> str:
    return " ".join(s.split())


def _apply(prev: str, edits: list[tuple[str, str]]) -> str:
    out = _norm(prev)
    for old, new in edits:
        old_n, new_n = _norm(old), _norm(new)
        assert out.count(old_n) == 1, old
        out = out.replace(old_n, new_n)
    return out


def _prev(prefix: str) -> str:
    return next(_MIG.glob(f"{prefix}_*.sql")).read_text()


def test_only_343_redefines_these_functions_after_their_source():
    for name, src in (("ewp_claim_mastery_outbox", 222),
                      ("ewp_complete_mastery_outbox_batch", 209),
                      ("ewp_claim_evaluation_job", 222)):
        later = [p.name for p in _MIG.glob("*.sql")
                 if p.name[:3].isdigit() and src < int(p.name[:3]) < 343
                 and f"FUNCTION public.{name}(" in p.read_text()]
        assert later == [], f"{name} redefined after {src}: {later}"


def test_claim_mastery_outbox_differs_only_by_the_sw_a_filters():
    expected = _apply(_fn(_prev("222"), "ewp_claim_mastery_outbox"), [
        ("WHERE r.resolving_evaluation_id = v_eval.id AND r.outcome = 'resolved';",
         "JOIN public.writing_issue_events ri ON ri.id = r.issue_event_id "
         "WHERE r.resolving_evaluation_id = v_eval.id AND r.outcome = 'resolved' "
         "AND ri.severity <> 'advisory';"),
        ("'issue_type', ie.issue_type,",
         "'issue_type', ie.issue_type, 'severity', ie.severity,"),
        ("AND r.outcome = 'resolved' AND ie.affects_current_state = TRUE",
         "AND r.outcome = 'resolved' AND ie.severity <> 'advisory' "
         "AND ie.affects_current_state = TRUE"),
    ])
    assert _norm(_fn(_NEW, "ewp_claim_mastery_outbox")) == expected


def test_batch_completion_differs_only_by_the_sw_a_filters():
    expected = _apply(_fn(_prev("209"), "ewp_complete_mastery_outbox_batch"), [
        ("WHERE r.resolving_evaluation_id = v_row.evaluation_id AND r.outcome = 'resolved';",
         "JOIN public.writing_issue_events ri ON ri.id = r.issue_event_id "
         "WHERE r.resolving_evaluation_id = v_row.evaluation_id AND r.outcome = 'resolved' "
         "AND ri.severity <> 'advisory';"),
        ("AND r.outcome = 'resolved' AND ie.affects_current_state = TRUE",
         "AND r.outcome = 'resolved' AND ie.severity <> 'advisory' "
         "AND ie.affects_current_state = TRUE"),
    ])
    assert _norm(_fn(_NEW, "ewp_complete_mastery_outbox_batch")) == expected


def test_claim_evaluation_job_differs_only_by_prior_issue_severity():
    expected = _apply(_fn(_prev("222"), "ewp_claim_evaluation_job"), [
        ("'lineage_id', a.lineage_id, 'quoted_text', a.quoted_text))",
         "'lineage_id', a.lineage_id, 'quoted_text', a.quoted_text, "
         "'severity', (SELECT pi.severity FROM public.writing_issue_events pi "
         "WHERE pi.id = a.issue_event_id)))"),
    ])
    assert _norm(_fn(_NEW, "ewp_claim_evaluation_job")) == expected


def test_grants_reissued_and_schema_reloaded():
    n = _norm(_NEW)
    for sig in ("ewp_claim_evaluation_job(int, text[])",
                "ewp_claim_mastery_outbox(int)",
                "ewp_complete_mastery_outbox_batch(uuid,uuid,jsonb)"):
        assert f"REVOKE ALL ON FUNCTION public.{sig} FROM PUBLIC, anon, authenticated;" in n
        assert f"GRANT EXECUTE ON FUNCTION public.{sig} TO service_role;" in n
    assert n.rstrip().endswith("SELECT pg_notify('pgrst', 'reload schema');")


def test_no_other_ddl_or_data_change():
    code = "\n".join(l for l in _NEW.splitlines() if not l.lstrip().startswith("--"))
    assert len(re.findall(r"CREATE OR REPLACE FUNCTION", code)) == 3
    # Function bodies are pinned by the diff tests above; everything outside them
    # may only be REVOKE / GRANT / the schema reload.
    outside = re.sub(r"CREATE OR REPLACE FUNCTION.*?\n\$\$;", "", code, flags=re.S)
    statements = [s.strip() for s in outside.split(";") if s.strip()]
    assert statements and all(
        s.startswith(("REVOKE ALL ON FUNCTION", "GRANT EXECUTE ON FUNCTION",
                      "SELECT pg_notify('pgrst', 'reload schema')"))
        for s in statements), statements
