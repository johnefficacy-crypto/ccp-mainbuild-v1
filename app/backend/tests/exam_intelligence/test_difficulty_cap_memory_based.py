"""EI-DIFFCAP-1 — memory-based PYQ papers cap at ``observed_difficulty='medium'``.

Rule (locked 2026-09-05): a question on a ``pyq_papers`` row with
``source_type='memory_based'`` may not be ``hard``. Judging a recollected
question "hard" measures the recollection, not the question.

The guard is write-time only and lives in
``app/exam_intelligence/difficulty_cap.py``. These tests pin every write path
that can put the two facts together:

* question create / patch                     -> 422
* generic CMS bulk import (entity pyq-questions) -> 422, nothing written
* PYQ bulk-import commit                      -> 422, nothing written, token unclaimed
* paper patch / set-provenance to memory_based with a hard question -> 409

All rejections carry ``detail.code == "difficulty_cap_memory_based"``.
"""
from __future__ import annotations

import csv
import io

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_intel_cms as cms_api
from app.core.auth import get_current_user
from app.exam_intelligence import difficulty_cap as cap
from tests.exam_intelligence.test_cms_taxonomy import TaxSBStub

_BASE = "/api/admin/exam-intelligence-cms"
_CODE = "difficulty_cap_memory_based"

# Real-shaped ids: the generic bulk import only evaluates rows whose
# pyq_paper_id parses as a UUID (a malformed id is left to per-row FK validation).
_MEM = "11111111-aaaa-4aaa-8aaa-000000000001"   # memory_based paper
_OFF = "11111111-aaaa-4aaa-8aaa-000000000002"   # official paper
_PEND = "11111111-aaaa-4aaa-8aaa-000000000003"  # pending, source_type unknown


def _client(sb: TaxSBStub) -> TestClient:
    app = FastAPI()
    app.include_router(cms_api.router, prefix="/api")
    cms_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[cms_api._flag_enabled] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "admin-1", "role": "super_admin", "permissions": [cms_api.PERM_CMS],
    }
    return TestClient(app, raise_server_exceptions=False)


def _seed(questions: list[dict] | None = None) -> dict:
    return {
        "pyq_papers": [
            {"id": _MEM, "exam_id": "e1", "year": 2024, "source_type": "memory_based",
             "source_url": "https://example.test/mem", "trust_status": "pending"},
            {"id": _OFF, "exam_id": "e1", "year": 2024, "source_type": "official",
             "source_url": "https://example.test/off", "trust_status": "pending"},
            {"id": _PEND, "exam_id": "e1", "year": 2023, "source_type": "unknown",
             "source_url": "https://example.test/pend", "trust_status": "pending"},
        ],
        "pyq_questions": list(questions or []),
        "pyq_options": [],
        "admin_audit_logs": [],
    }


def _q(qid: str, paper_id: str, difficulty: str | None, **extra) -> dict:
    return {
        "id": qid, "pyq_paper_id": paper_id, "question_text": f"Question {qid}?",
        "question_type": "mcq", "observed_difficulty": difficulty,
        "reviewer_status": "pending", **extra,
    }


def _create(paper_id: str, **overrides) -> dict:
    payload = {"pyq_paper_id": paper_id, "question_text": "Consider the following.", "question_type": "mcq"}
    payload.update(overrides)
    return {"reason": "difficulty cap test", "payload": payload}


def _patch(**payload) -> dict:
    return {"reason": "difficulty cap test", "payload": payload}


def _assert_cap_422(r) -> dict:
    assert r.status_code == 422, r.text
    detail = r.json()["detail"]
    assert detail["code"] == _CODE
    assert "memory-based" in detail["message"]
    assert detail["offending"], detail
    return detail


# ── The predicate ────────────────────────────────────────────────────────────


class TestPredicate:
    @pytest.mark.parametrize("difficulty", ["hard", "HARD", " Hard ", "hard\n"])
    def test_hard_on_memory_based_violates(self, difficulty):
        assert cap.violates_difficulty_cap("memory_based", difficulty)

    @pytest.mark.parametrize("difficulty", ["easy", "medium", None, "", "  "])
    def test_other_values_on_memory_based_pass(self, difficulty):
        assert not cap.violates_difficulty_cap("memory_based", difficulty)

    @pytest.mark.parametrize("source_type", ["official", "coaching", "community", "aggregator", "unknown", None])
    def test_hard_on_other_source_types_passes(self, source_type):
        assert not cap.violates_difficulty_cap(source_type, "hard")

    def test_count_hard_is_case_and_whitespace_insensitive(self):
        sb = TaxSBStub(_seed([
            _q("q1", _OFF, "hard"), _q("q2", _OFF, " Hard "), _q("q3", _OFF, "medium"),
            _q("q4", _OFF, None), _q("q5", _MEM, "hard"),
        ]))
        assert cap.count_hard_questions(sb, _OFF) == 2


# ── Question create ──────────────────────────────────────────────────────────


class TestQuestionCreate:
    def test_hard_on_memory_based_rejected(self):
        sb = TaxSBStub(_seed())
        r = _client(sb).post(f"{_BASE}/pyq-questions", json=_create(_MEM, observed_difficulty="hard"))
        detail = _assert_cap_422(r)
        assert detail["offending"][0]["pyq_paper_id"] == _MEM
        assert sb.db["pyq_questions"] == []
        assert sb.db["admin_audit_logs"] == []

    def test_hard_on_official_created(self):
        sb = TaxSBStub(_seed())
        r = _client(sb).post(f"{_BASE}/pyq-questions", json=_create(_OFF, observed_difficulty="hard"))
        assert r.status_code == 200, r.text
        assert [q["observed_difficulty"] for q in sb.db["pyq_questions"]] == ["hard"]

    @pytest.mark.parametrize("difficulty", ["easy", "medium", None])
    def test_non_hard_on_memory_based_created(self, difficulty):
        sb = TaxSBStub(_seed())
        r = _client(sb).post(f"{_BASE}/pyq-questions", json=_create(_MEM, observed_difficulty=difficulty))
        assert r.status_code == 200, r.text
        assert len(sb.db["pyq_questions"]) == 1

    def test_no_difficulty_on_memory_based_created(self):
        sb = TaxSBStub(_seed())
        r = _client(sb).post(f"{_BASE}/pyq-questions", json=_create(_MEM))
        assert r.status_code == 200, r.text


# ── Question patch ───────────────────────────────────────────────────────────


class TestQuestionPatch:
    def test_patch_to_hard_on_memory_based_rejected(self):
        sb = TaxSBStub(_seed([_q("q1", _MEM, "medium")]))
        r = _client(sb).patch(f"{_BASE}/pyq-questions/q1", json=_patch(observed_difficulty="hard"))
        detail = _assert_cap_422(r)
        assert detail["offending"][0]["question_id"] == "q1"
        assert sb.db["pyq_questions"][0]["observed_difficulty"] == "medium"

    def test_patch_without_difficulty_on_memory_based_passes(self):
        sb = TaxSBStub(_seed([_q("q1", _MEM, "medium")]))
        r = _client(sb).patch(f"{_BASE}/pyq-questions/q1", json=_patch(question_text="Reworded stem?"))
        assert r.status_code == 200, r.text
        assert sb.db["pyq_questions"][0]["question_text"] == "Reworded stem?"

    def test_unrelated_patch_on_legacy_hard_row_is_not_blocked(self):
        """A row that already breaches the cap (pre EI-DATA-12) can still have
        its text fixed; only a patch that sets difficulty or moves the paper is
        evaluated."""
        sb = TaxSBStub(_seed([_q("q1", _MEM, "hard")]))
        r = _client(sb).patch(f"{_BASE}/pyq-questions/q1", json=_patch(question_text="Typo fixed?"))
        assert r.status_code == 200, r.text

    def test_patch_legacy_hard_row_down_to_medium_passes(self):
        sb = TaxSBStub(_seed([_q("q1", _MEM, "hard")]))
        r = _client(sb).patch(f"{_BASE}/pyq-questions/q1", json=_patch(observed_difficulty="medium"))
        assert r.status_code == 200, r.text
        assert sb.db["pyq_questions"][0]["observed_difficulty"] == "medium"

    def test_patch_to_null_on_memory_based_passes(self):
        sb = TaxSBStub(_seed([_q("q1", _MEM, "hard")]))
        r = _client(sb).patch(f"{_BASE}/pyq-questions/q1", json=_patch(observed_difficulty=None))
        assert r.status_code == 200, r.text

    def test_patch_to_hard_on_official_passes(self):
        sb = TaxSBStub(_seed([_q("q1", _OFF, "medium")]))
        r = _client(sb).patch(f"{_BASE}/pyq-questions/q1", json=_patch(observed_difficulty="hard"))
        assert r.status_code == 200, r.text
        assert sb.db["pyq_questions"][0]["observed_difficulty"] == "hard"

    def test_moving_hard_question_onto_memory_based_paper_rejected(self):
        sb = TaxSBStub(_seed([_q("q1", _OFF, "hard")]))
        r = _client(sb).patch(f"{_BASE}/pyq-questions/q1", json=_patch(pyq_paper_id=_MEM))
        detail = _assert_cap_422(r)
        assert detail["offending"][0]["pyq_paper_id"] == _MEM
        assert sb.db["pyq_questions"][0]["pyq_paper_id"] == _OFF

    def test_move_and_set_hard_resolves_the_new_paper(self):
        """The paper is resolved from the NEW pyq_paper_id when the patch moves
        the question: memory_based -> official with hard is allowed."""
        sb = TaxSBStub(_seed([_q("q1", _MEM, "medium")]))
        r = _client(sb).patch(
            f"{_BASE}/pyq-questions/q1", json=_patch(pyq_paper_id=_OFF, observed_difficulty="hard"),
        )
        assert r.status_code == 200, r.text


# ── Generic CMS bulk import (entity pyq-questions) ───────────────────────────


def _bulk(rows: list[dict]) -> dict:
    return {"reason": "difficulty cap bulk test", "entity": "pyq-questions", "rows": rows}


class TestGenericBulkImport:
    def test_one_hard_row_on_memory_based_rejects_whole_batch(self):
        sb = TaxSBStub(_seed())
        rows = [
            {"pyq_paper_id": _MEM, "question_text": "Row zero?", "observed_difficulty": "medium"},
            {"pyq_paper_id": _MEM, "question_text": "Row one?", "observed_difficulty": "hard"},
            {"pyq_paper_id": _OFF, "question_text": "Row two?", "observed_difficulty": "hard"},
        ]
        r = _client(sb).post(f"{_BASE}/bulk-import", json=_bulk(rows))
        detail = _assert_cap_422(r)
        assert [o["index"] for o in detail["offending"]] == [1]
        assert sb.db["pyq_questions"] == []

    def test_hard_rows_on_official_only_import(self):
        sb = TaxSBStub(_seed())
        rows = [{"pyq_paper_id": _OFF, "question_text": "Row zero?", "observed_difficulty": "hard"}]
        r = _client(sb).post(f"{_BASE}/bulk-import", json=_bulk(rows))
        assert r.status_code == 200, r.text
        assert len(sb.db["pyq_questions"]) == 1


# ── PYQ bulk-import (preflight -> commit) ────────────────────────────────────


def _csv(rows: list[dict]) -> bytes:
    cols = ["question_number", "question_text", "option_a", "option_b", "option_c",
            "option_d", "correct_option", "question_type", "observed_difficulty"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in cols})
    return buf.getvalue().encode("utf-8")


def _row(n: int, difficulty: str = "medium") -> dict:
    return {
        "question_number": n, "question_text": f"What is distinct question number {n} about?",
        "option_a": "Alpha", "option_b": "Beta", "option_c": "Gamma", "option_d": "Delta",
        "correct_option": "A", "question_type": "mcq", "observed_difficulty": difficulty,
    }


def _preflight(client: TestClient, paper_id: str, rows: list[dict]) -> str:
    r = client.post(
        f"{_BASE}/pyq-papers/{paper_id}/bulk-import/preflight",
        content=_csv(rows), headers={"content-type": "text/csv"},
    )
    assert r.status_code == 200, r.text
    return r.json()["import_token"]


def _commit(client: TestClient, paper_id: str, token: str, *, override_errors: bool = False):
    return client.post(
        f"{_BASE}/pyq-papers/{paper_id}/bulk-import/commit",
        json={"import_token": token, "override_errors": override_errors, "reason": "difficulty cap commit"},
    )


class TestPyqBulkImportCommit:
    def test_one_hard_row_on_memory_based_writes_nothing(self):
        sb = TaxSBStub(_seed())
        client = _client(sb)
        token = _preflight(client, _MEM, [_row(1), _row(2, "hard"), _row(3)])
        r = _commit(client, _MEM, token)
        detail = _assert_cap_422(r)
        assert [o["row"] for o in detail["offending"]] == [2]
        assert detail["offending"][0]["question_number"] == 2
        # Zero rows written — not the two clean ones either.
        assert sb.db["pyq_questions"] == []
        assert sb.db["pyq_options"] == []
        # The one-shot token was not burned by a call that wrote nothing.
        token_row = next(t for t in sb.db["pyq_import_tokens"] if t["token"] == token)
        assert token_row.get("consumed_at") is None

    def test_override_errors_does_not_bypass_the_cap(self):
        sb = TaxSBStub(_seed())
        client = _client(sb)
        token = _preflight(client, _MEM, [_row(1, "hard")])
        r = _commit(client, _MEM, token, override_errors=True)
        _assert_cap_422(r)
        assert sb.db["pyq_questions"] == []

    def test_clean_batch_on_memory_based_commits(self):
        sb = TaxSBStub(_seed())
        client = _client(sb)
        token = _preflight(client, _MEM, [_row(1, "easy"), _row(2, "medium")])
        r = _commit(client, _MEM, token)
        assert r.status_code == 200, r.text
        assert r.json()["committed"] == 2

    def test_hard_rows_on_official_commit(self):
        sb = TaxSBStub(_seed())
        client = _client(sb)
        token = _preflight(client, _OFF, [_row(1, "hard"), _row(2)])
        r = _commit(client, _OFF, token)
        assert r.status_code == 200, r.text
        assert r.json()["committed"] == 2
        assert sorted(q["observed_difficulty"] for q in sb.db["pyq_questions"]) == ["hard", "medium"]


# ── Paper becoming memory_based ──────────────────────────────────────────────


def _assert_cap_409(r, count: int) -> None:
    assert r.status_code == 409, r.text
    detail = r.json()["detail"]
    assert detail["code"] == _CODE
    assert detail["hard_question_count"] == count
    assert detail["message"]


class TestPaperBecomesMemoryBased:
    def test_patch_to_memory_based_with_hard_question_rejected(self):
        sb = TaxSBStub(_seed([_q("q1", _PEND, "hard"), _q("q2", _PEND, " HARD "), _q("q3", _PEND, "easy")]))
        r = _client(sb).patch(f"{_BASE}/pyq-papers/{_PEND}", json=_patch(source_type="memory_based"))
        _assert_cap_409(r, 2)
        paper = next(p for p in sb.db["pyq_papers"] if p["id"] == _PEND)
        assert paper["source_type"] == "unknown"

    def test_patch_to_memory_based_without_hard_question_passes(self):
        sb = TaxSBStub(_seed([_q("q1", _PEND, "medium"), _q("q2", _PEND, None)]))
        r = _client(sb).patch(f"{_BASE}/pyq-papers/{_PEND}", json=_patch(source_type="memory_based"))
        assert r.status_code == 200, r.text
        paper = next(p for p in sb.db["pyq_papers"] if p["id"] == _PEND)
        assert paper["source_type"] == "memory_based"

    def test_patch_to_official_with_hard_question_passes(self):
        sb = TaxSBStub(_seed([_q("q1", _PEND, "hard")]))
        r = _client(sb).patch(f"{_BASE}/pyq-papers/{_PEND}", json=_patch(source_type="official"))
        assert r.status_code == 200, r.text

    def test_unrelated_patch_on_legacy_memory_based_paper_is_not_blocked(self):
        """A memory-based paper that already holds a hard question (pre
        EI-DATA-12) can still have other fields corrected."""
        sb = TaxSBStub(_seed([_q("q1", _MEM, "hard")]))
        r = _client(sb).patch(f"{_BASE}/pyq-papers/{_MEM}", json=_patch(paper_code="SEBI-GA-2024-P1"))
        assert r.status_code == 200, r.text

    def test_set_provenance_to_memory_based_with_hard_question_rejected(self):
        sb = TaxSBStub(_seed([_q("q1", _PEND, "hard")]))
        r = _client(sb).post(
            f"{_BASE}/pyq-papers/{_PEND}/set-provenance", json=_patch(source_type="memory_based"),
        )
        _assert_cap_409(r, 1)
        paper = next(p for p in sb.db["pyq_papers"] if p["id"] == _PEND)
        assert paper["source_type"] == "unknown"
