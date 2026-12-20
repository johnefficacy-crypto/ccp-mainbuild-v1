"""Behavioural test for migration 343 (EWP-SW-1 / SW-a) on a real Postgres.

Applies 205 → 207 → 209 → 214 → 222 → 236 → 343 to a DEDICATED disposable
database and drives submit → claim → complete → rewrite → outbox claim → batch
completion, proving that resolving an ADVISORY issue produces no mastery
evidence while a resolved should_fix/must_fix issue still does, and that the
claim and the server-derived batch expectation agree (no payload mismatch).

Runs in CI (the backend job provides Postgres + EWP_PG_DSN); skips otherwise.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIG = Path(__file__).parents[3] / "supabase/migrations"
_PRIVATE_DB = "ewp_it_sw1_343"

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)]

_A = "00000000-0000-0000-0000-0000000000aa"
_PROMPT = "00000000-0000-0000-0000-0000000000d1"


def _swap_dbname(dsn: str, name: str) -> str:
    """Same server/creds as dsn, targeting database `name`. CI's `EWP_PG_DSN`
    points at one shared `ewp_it` used by every test module in the backend
    job; this module applies migration 214 (drops writing_prompts.exam_id
    permanently) which would otherwise contaminate sibling modules that assume
    the pre-214 shape. Run this module's whole chain in its own disposable DB."""
    if dsn.startswith("postgresql://") or dsn.startswith("postgres://"):
        scheme, rest = dsn.split("://", 1)
        head, _, tail = rest.partition("/")
        qs = tail.split("?", 1)
        suffix = f"?{qs[1]}" if len(qs) > 1 else ""
        return f"{scheme}://{head}/{name}{suffix}"
    if re.search(r"\bdbname=", dsn):
        return re.sub(r"dbname=\S+", f"dbname={name}", dsn)
    return f"{dsn} dbname={name}"

_BOOTSTRAP = r"""
DO $$ BEGIN CREATE ROLE authenticated LOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE service_role LOGIN BYPASSRLS; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE anon LOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
GRANT USAGE ON SCHEMA public TO authenticated, service_role, anon;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE OR REPLACE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $fn$
  SELECT NULLIF(current_setting('ewp.uid', true), '')::uuid $fn$;
CREATE TABLE IF NOT EXISTS public.profiles (id uuid PRIMARY KEY DEFAULT gen_random_uuid());
CREATE TABLE IF NOT EXISTS public.exams (id uuid PRIMARY KEY DEFAULT gen_random_uuid());
CREATE TABLE IF NOT EXISTS public.exam_families (id uuid PRIMARY KEY DEFAULT gen_random_uuid());
CREATE TABLE IF NOT EXISTS public.exam_cycles (id uuid PRIMARY KEY DEFAULT gen_random_uuid());
CREATE TABLE IF NOT EXISTS public.exam_phases (id uuid PRIMARY KEY DEFAULT gen_random_uuid());
CREATE TABLE IF NOT EXISTS public.document_assets (id uuid PRIMARY KEY DEFAULT gen_random_uuid());
CREATE TABLE IF NOT EXISTS public.study_tasks (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL, task_type text, exam_id uuid REFERENCES public.exams(id), exam_phase_id uuid REFERENCES public.exam_phases(id));
CREATE TABLE IF NOT EXISTS public.subjects (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), slug text NOT NULL UNIQUE, name text NOT NULL, subject_group text, default_difficulty_level text, description text, is_active boolean NOT NULL DEFAULT true, metadata jsonb NOT NULL DEFAULT '{}'::jsonb, created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS public.topics (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), subject_id uuid NOT NULL REFERENCES public.subjects(id) ON DELETE CASCADE, parent_topic_id uuid REFERENCES public.topics(id) ON DELETE CASCADE, slug text NOT NULL, name text NOT NULL, level text NOT NULL DEFAULT 'topic' CHECK (level IN ('topic','microtopic','concept')), default_difficulty_level text, description text, is_active boolean NOT NULL DEFAULT true, metadata jsonb NOT NULL DEFAULT '{}'::jsonb, created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(), UNIQUE(subject_id, parent_topic_id, slug));
"""

_FIXTURES = f"""
INSERT INTO profiles(id) VALUES ('{_A}') ON CONFLICT DO NOTHING;
INSERT INTO writing_prompts(id,subject_id,topic_id,microtopic_id,exercise_type,prompt_text,difficulty_level,reviewer_status,is_active,required_sentence_count)
  SELECT '{_PROMPT}',
    (SELECT id FROM subjects WHERE slug='english-language'),(SELECT id FROM topics WHERE slug='grammar'),
    (SELECT id FROM topics WHERE level='microtopic' LIMIT 1),'sentence_construction',
    'Write a sentence.',1,'verified',false,1
  WHERE NOT EXISTS (SELECT 1 FROM writing_prompts WHERE id='{_PROMPT}');
"""


def _psql(sql: str, *, expect_ok: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run([_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-c", sql],
                          capture_output=True, text=True)
    if expect_ok:
        assert proc.returncode == 0, f"unexpected failure:\n{proc.stderr}"
    else:
        assert proc.returncode != 0, f"expected failure but succeeded:\n{proc.stdout}"
    return proc


def _psql_file(path: Path) -> None:
    proc = subprocess.run([_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-f", str(path)],
                          capture_output=True, text=True)
    assert proc.returncode == 0, f"failed applying {path.name}:\n{proc.stderr}"


def _scalar(sql: str) -> str:
    proc = subprocess.run([_PSQL, _DSN, "-t", "-A", "-X", "-c", sql], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def _json(sql: str) -> dict:
    return json.loads(_scalar(sql))


def _mig(prefix: str) -> Path:
    return next(_MIG.glob(f"{prefix}_*.sql"))


@pytest.fixture(scope="module", autouse=True)
def _apply():
    global _DSN
    maint = _swap_dbname(_DSN, "postgres")
    subprocess.run(
        [_PSQL, maint, "-v", "ON_ERROR_STOP=1", "-X", "-q",
         "-c", f"DROP DATABASE IF EXISTS {_PRIVATE_DB};",
         "-c", f"CREATE DATABASE {_PRIVATE_DB};"],
        check=True, capture_output=True, text=True,
    )
    _DSN = _swap_dbname(_DSN, _PRIVATE_DB)
    _psql(_BOOTSTRAP)
    for prefix in ("205", "207", "209", "214", "222", "236", "343"):
        _psql_file(_mig(prefix))
    _psql_file(_mig("343"))  # idempotent re-apply
    _psql(_FIXTURES)
    yield


def _evidence_key(*, evaluation_id: str, microtopic_id: str | None, tier: str,
                  projection: str | None = None) -> str:
    def q(v):
        return "NULL" if v is None else f"'{v}'"
    return _scalar(
        "SELECT ewp_private.ewp_compute_evidence_key("
        f"'assert','{_A}','{evaluation_id}',{q(projection)},{q(microtopic_id)},"
        f"'{tier}','sentence_drill',NULL)")


def _issue(issue_type: str, quoted: str, severity: str) -> dict:
    return {
        "issue_type": issue_type, "span_start_utf16": 0, "span_end_utf16": len(quoted),
        "quoted_text": quoted, "original_text": None, "suggested_text": None,
        "explanation": "x", "severity": severity, "predecessor_issue_event_id": None,
    }


def _drain_pending() -> None:
    for _ in range(50):
        raw = _scalar("SELECT ewp_claim_evaluation_job(900, ARRAY['language_evaluation'])")
        if not raw:
            break
        c = json.loads(raw)
        _scalar(
            f"SELECT ewp_complete_language_evaluation('{c['job_id']}','{c['claim_token']}',"
            f"'v','[]'::jsonb,'{{}}'::jsonb,NULL,false,'off',NULL)")
    for _ in range(50):
        raw = _scalar("SELECT ewp_claim_mastery_outbox(900)")
        if not raw:
            break
        o = json.loads(raw)
        _scalar(f"SELECT ewp_complete_mastery_outbox('{o['id']}','{o['claim_token']}',NULL,NULL)")


def _new_session(answer: str, ch: str) -> str:
    _drain_pending()
    sid = _scalar(
        f"SELECT (ewp_create_writing_session('{_A}','{_PROMPT}',NULL,'learning',1,'immediate',"
        f"NULL,1,(SELECT id FROM topics WHERE level='microtopic' LIMIT 1),"
        "'{\"schema_version\":1}'::jsonb))->>'id'")
    _scalar(
        f"SELECT ewp_submit_writing_unit('{_A}','{sid}',1,'{answer}',3,3,'{ch}',1,'{{}}'::jsonb,'det-v1')")
    return sid


def _rewrite(sid: str, answer: str, ch: str, version: int) -> None:
    _scalar(
        f"SELECT ewp_submit_writing_unit('{_A}','{sid}',1,'{answer}',3,3,'{ch}',{version},"
        "'{}'::jsonb,'det-v1')")


def _evaluate(issues: list[dict], tier: str) -> dict:
    """Claim the pending job and complete it under the shadow flag. ``tier`` is the
    unit tier the worker would derive (it only shapes the outbox idempotency key)."""
    claim = _json("SELECT ewp_claim_evaluation_job(900, ARRAY['language_evaluation'])")
    key = _evidence_key(evaluation_id=claim["evaluation_id"],
                        microtopic_id=claim.get("microtopic_id"), tier=tier)
    _json(
        f"SELECT ewp_complete_language_evaluation('{claim['job_id']}','{claim['claim_token']}',"
        f"'lang-mock-v3','{json.dumps(issues)}'::jsonb,'{{}}'::jsonb,NULL,false,'shadow','{key}')")
    return claim


def _pairs(oc: dict) -> list[dict]:
    """The batch the real worker would send for this claim (mirrors evidence_deriver)."""
    def pair(tier, projection, micro, key):
        ev = {
            "user_id": oc["user_id"], "exam_id": oc.get("exam_id"), "topic_id": oc["topic_id"],
            "microtopic_id": micro, "source_type": "sentence_drill",
            "source_entity_id": oc["source_entity_id"], "evaluation_id": oc["evaluation_id"],
            "issue_projection_id": projection, "evidence_tier": tier, "score": None,
            "confidence": None, "evidence_op": "assert", "evidence_key": key,
        }
        sh = {k: ev[k] for k in ev if k != "evidence_op"}
        sh["delta_json"] = {}
        return {"evidence": ev, "shadow": sh}

    out = []
    if oc["overall_status"] in ("completed", "terminal_partial") and not oc["has_unresolved_must_fix"]:
        tier = "correction" if oc["resolved_issue_count"] > 0 else "production"
        out.append(pair(tier, None, oc.get("microtopic_id"), oc["idempotency_key"]))
    for p in oc["issue_projections"]:
        key = _evidence_key(evaluation_id=oc["evaluation_id"], microtopic_id=p.get("microtopic_id"),
                            tier="correction", projection=p["issue_projection_id"])
        out.append(pair("correction", p["issue_projection_id"], p.get("microtopic_id"), key))
    return out


def _batch(oc: dict) -> dict:
    pairs = _pairs(oc)
    payload = f"'{json.dumps(pairs)}'::jsonb" if pairs else "NULL"
    return _json(
        f"SELECT ewp_complete_mastery_outbox_batch('{oc['id']}','{oc['claim_token']}',{payload})")


def _evidence_for_issue(eval_id: str, issue_type: str) -> str:
    return _scalar(
        "SELECT count(*) FROM user_topic_mastery_evidence e "
        "JOIN writing_issue_projections p ON p.id = e.issue_projection_id "
        "JOIN writing_issue_events i ON i.id = p.issue_event_id "
        f"WHERE i.evaluation_id = '{eval_id}' AND i.issue_type = '{issue_type}'")


def test_claim_job_exposes_prior_issue_severity():
    sid = _new_session("severity probe text", "a1" + "0" * 62)
    _evaluate([_issue("article", "an apple", "must_fix"),
               _issue("word_choice", "a lot of", "advisory")], "production")
    _drain_pending()
    _rewrite(sid, "severity probe v2", "a2" + "0" * 62, 2)
    claim = _json("SELECT ewp_claim_evaluation_job(900, ARRAY['language_evaluation'])")
    sev = {p["issue_type"]: p["severity"] for p in claim["active_prior_issues"]}
    assert sev == {"article": "must_fix", "word_choice": "advisory"}


def test_resolved_advisory_issue_earns_no_evidence_but_must_fix_does():
    sid = _new_session("mixed resolve text", "b1" + "0" * 62)
    v1 = _evaluate([_issue("article", "an apple", "must_fix"),
                    _issue("word_choice", "a lot of", "advisory")], "production")
    # advisory issues are still stored and projected (SW-a keeps them visible).
    assert _scalar(
        "SELECT count(*) FROM writing_issue_projections p JOIN writing_issue_events i "
        f"ON i.id = p.issue_event_id WHERE i.evaluation_id = '{v1['evaluation_id']}'") == "2"
    oc1 = _json("SELECT ewp_claim_mastery_outbox(900)")
    assert _batch(oc1)["rows"] == 0  # v1 must_fix → nothing
    _rewrite(sid, "mixed resolve v2 clean", "b2" + "0" * 62, 2)
    _evaluate([], "correction")  # both v1 issues resolved; one non-advisory
    # both lineages are resolved in the event log …
    assert _scalar(
        "SELECT count(*) FROM writing_issue_resolution_events r JOIN writing_issue_events i "
        f"ON i.id = r.issue_event_id WHERE i.evaluation_id = '{v1['evaluation_id']}' "
        "AND r.outcome = 'resolved'") == "2"
    oc = _json("SELECT ewp_claim_mastery_outbox(900)")
    # … but only the must_fix resolution counts toward evidence.
    assert oc["resolved_issue_count"] == 1
    assert [(p["issue_type"], p["severity"]) for p in oc["issue_projections"]] == [
        ("article", "must_fix")]
    out = _batch(oc)  # server-derived expectation agrees with the claim
    assert out["status"] == "done" and out["rows"] == 2
    assert _evidence_for_issue(v1["evaluation_id"], "article") == "1"
    assert _evidence_for_issue(v1["evaluation_id"], "word_choice") == "0"


def test_style_only_resolution_yields_no_projection_evidence_and_no_mismatch():
    # v1: must_fix + advisory. v2 fixes ONLY the advisory issue; the must_fix
    # persists. Pre-343 the batch expected a correction row for the advisory
    # projection; now the expected set is empty and a NULL payload is accepted.
    sid = _new_session("style only text", "c1" + "0" * 62)
    v1 = _evaluate([_issue("article", "an apple", "must_fix"),
                    _issue("redundancy", "in order to", "advisory")], "production")
    _batch(_json("SELECT ewp_claim_mastery_outbox(900)"))
    _rewrite(sid, "style only v2", "c2" + "0" * 62, 2)
    v1_article = _scalar(
        f"SELECT id FROM writing_issue_events WHERE evaluation_id = '{v1['evaluation_id']}' "
        "AND issue_type = 'article'")
    persisting = dict(_issue("article", "an apple", "must_fix"),
                      predecessor_issue_event_id=v1_article)
    _evaluate([persisting], "production")
    oc = _json("SELECT ewp_claim_mastery_outbox(900)")
    assert oc["resolved_issue_count"] == 0 and oc["issue_projections"] == []
    out = _batch(oc)
    assert out["rows"] == 0
    assert _evidence_for_issue(v1["evaluation_id"], "redundancy") == "0"


def test_batch_rejects_a_forged_advisory_correction_row():
    # A worker that ignored SW-a and sent a row for the advisory projection is
    # rejected by the server-derived expected set.
    sid = _new_session("forged advisory text", "d1" + "0" * 62)
    v1 = _evaluate([_issue("article", "an apple", "must_fix"),
                    _issue("word_choice", "lots of", "advisory")], "production")
    _batch(_json("SELECT ewp_claim_mastery_outbox(900)"))
    _rewrite(sid, "forged advisory v2", "d2" + "0" * 62, 2)
    _evaluate([], "correction")
    oc = _json("SELECT ewp_claim_mastery_outbox(900)")
    adv_proj = _scalar(
        "SELECT p.id FROM writing_issue_projections p JOIN writing_issue_events i "
        f"ON i.id = p.issue_event_id WHERE i.evaluation_id = '{v1['evaluation_id']}' "
        "AND i.issue_type = 'word_choice'")
    micro = _scalar(f"SELECT COALESCE(microtopic_id::text,'') FROM writing_issue_events i "
                    f"JOIN writing_issue_projections p ON p.issue_event_id = i.id WHERE p.id = '{adv_proj}'") or None
    forged = dict(oc, issue_projections=oc["issue_projections"] + [
        {"issue_projection_id": adv_proj, "microtopic_id": micro, "evidence_tier": "correction"}])
    pairs = _pairs(forged)
    p = _psql(
        f"SELECT ewp_complete_mastery_outbox_batch('{oc['id']}','{oc['claim_token']}',"
        f"'{json.dumps(pairs)}'::jsonb)", expect_ok=False)
    assert "ewp_outbox_payload_mismatch" in p.stderr
