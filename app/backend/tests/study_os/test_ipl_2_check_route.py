"""IPL-2 — practice check route, answer lock, ``assisted`` column.

Covers (IPL-b, IPL-a, IPL-g):
  * check on an MCQ, a numeric and a sequence question returns that question's
    verdict and review fields only (sequence carries ``correct_order``), and
    the payload names no other question;
  * every refusal: 404 (foreign attempt / question not in it), 409 (submitted /
    expired), 403 (timed presentation, topic_pyq, a plain mock), 422 (nothing
    saved);
  * the lock: a save after check is refused 409 ``answer_locked`` with the
    stored answer unchanged; an idempotent replay still returns
    ``already_recorded``; a check landing between save's read and its update
    makes the conditional update refuse;
  * a repeat check returns the same payload with ``checked_at`` unchanged;
  * ``get_attempt`` adds ``checked`` and still withholds every key;
  * ``get_review`` is unchanged for an attempt with no checks;
  * submit after a check scores the locked answer; ``attempt_evidence`` output
    is unchanged by a check.
"""
from __future__ import annotations

import copy
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import mock_engine as mock_engine_api
from app.core.auth import get_current_user
from app.study_os import attempt_evidence
from app.study_os import mock_engine as svc
from app.study_os import pyq_practice
from tests.persona_questions._stub import SBStub
from tests.study_os.test_authored_pool_scope import SEBI, SUBJ_COST, T_COST, _authored, _db

MCQ, INT, SEQ = "q-mcq", "q-int", "q-seq"
SEQ_ORDER = ["B", "A", "D", "C"]


def _mcq(qid: str) -> dict:
    return {
        "id": qid, "exam_family": "TEST", "question_text": f"Pick for {qid}",
        "question_type": "mcq", "difficulty": "easy", "marks": 1.0, "negative_marks": 0.25,
        "correct_option_id": f"{qid}-o1", "explanation": f"Because {qid}.",
        "reviewer_status": "published",
    }


def _options(qid: str) -> list[dict]:
    return [
        {"id": f"{qid}-o{i}", "question_id": qid, "option_text": f"Opt {i}",
         "option_index": i, "is_correct": i == 1, "display_order": i}
        for i in (1, 2, 3, 4)
    ]


def _seed(*, runtime_mode="interactive_practice", presentation_mode="practise") -> tuple[SBStub, str]:
    """A started attempt over MCQ, integer and sequence questions, with the
    interactive markers frozen into its template snapshot."""
    integer = {
        "id": INT, "exam_family": "TEST", "question_text": "6 x 7?", "question_type": "integer",
        "difficulty": "easy", "marks": 1.0, "negative_marks": 0.25, "correct_option_id": None,
        "explanation": "42.", "reviewer_status": "published",
        "numeric_answer": {"value": 42, "tolerance": 0},
    }
    template = {
        "id": "tmpl-ipl2", "slug": "ipl2", "name": "IPL-2", "exam_family": "TEST",
        "total_questions": 3, "duration_sec": 600, "negative_marking": True,
        "marks_per_correct": 1.0, "marks_per_wrong": 0.25,
        "config": {"question_ids": [MCQ, INT, SEQ]}, "status": "active",
    }
    sb = SBStub({
        "mock_templates": [template],
        "mock_question_bank": [_mcq(MCQ), integer, _mcq(SEQ)],
        "mock_question_options": _options(MCQ) + _options(SEQ),
        "mock_attempts": [], "mock_attempt_responses": [], "mock_tests": [],
    })
    attempt_id = svc.start_attempt(sb, "user-1", "ipl2")["attempt_id"]
    attempt = _attempt_row(sb, attempt_id)
    if runtime_mode is not None:
        attempt["template_snapshot"]["runtime_mode"] = runtime_mode
    if presentation_mode is not None:
        attempt["template_snapshot"]["presentation_mode"] = presentation_mode
    # Freeze a sequence (parajumble) record on the SEQ question's snapshot.
    seq = _row(sb, attempt_id, SEQ)
    seq["question_snapshot"]["sequence"] = {
        "lead": "Arrange.", "tail": "",
        "segments": [{"label": lb, "text": f"S {lb}."} for lb in "ABCD"],
        "option_orders": {f"{SEQ}-o1": SEQ_ORDER, f"{SEQ}-o2": list("ABCD")},
        "correct_order": SEQ_ORDER,
    }
    return sb, attempt_id


def _attempt_row(sb, attempt_id):
    return next(a for a in sb.db["mock_attempts"] if a["id"] == attempt_id)


def _row(sb, attempt_id, qid):
    return next(
        r for r in sb.db["mock_attempt_responses"]
        if r["attempt_id"] == attempt_id and r["question_id"] == qid
    )


def _save(sb, attempt_id, qid, option=None, seq=1, numeric=None):
    return svc.save_answer(
        sb, "user-1", attempt_id, qid, option, False, seq, 10, numeric_answer=numeric,
    )


def _client(sb, user_id="user-1"):
    app = FastAPI()
    app.include_router(mock_engine_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": user_id, "sub": user_id}
    mock_engine_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    return TestClient(app)


@pytest.fixture(autouse=True)
def _restore_admin(monkeypatch):
    monkeypatch.setattr(mock_engine_api, "get_supabase_admin", mock_engine_api.get_supabase_admin)


def _check_url(attempt_id, qid):
    return f"/api/study/mocks/attempts/{attempt_id}/questions/{qid}/check"


def _answer_url(attempt_id):
    return f"/api/study/mocks/attempts/{attempt_id}/answer"


# ── migration-free shape: the payload ────────────────────────────────────────

def test_check_mcq_returns_verdict_and_review_fields_for_this_question_only():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2")
    out = svc.check_answer(sb, "user-1", aid, MCQ)
    assert out["question_id"] == MCQ and out["checked"] is True
    assert out["is_correct"] is False
    assert out["correct_option_id"] == f"{MCQ}-o1"
    assert out["selected_option_id"] == f"{MCQ}-o2"
    assert out["explanation"] == f"Because {MCQ}."
    assert out["checked_at"]
    assert out["correct_order"] is None
    assert "error_type" not in out
    blob = json.dumps(out)
    assert INT not in blob and SEQ not in blob


def test_check_numeric_returns_spec_and_verdict():
    sb, aid = _seed()
    _save(sb, aid, INT, numeric=42)
    out = svc.check_answer(sb, "user-1", aid, INT)
    assert out["is_correct"] is True
    assert out["numeric_answer_spec"] == {"value": 42, "tolerance": 0}
    assert MCQ not in json.dumps(out) and SEQ not in json.dumps(out)


def test_check_sequence_returns_correct_order():
    sb, aid = _seed()
    _save(sb, aid, SEQ, f"{SEQ}-o1")
    out = svc.check_answer(sb, "user-1", aid, SEQ)
    assert out["is_correct"] is True
    assert out["correct_order"] == SEQ_ORDER
    blob = json.dumps(out)
    assert f'"{MCQ}' not in blob and INT not in blob


@pytest.mark.parametrize("pm", ["learn", "practise"])
def test_check_allowed_in_both_untimed_presentations(pm):
    sb, aid = _seed(presentation_mode=pm)
    _save(sb, aid, MCQ, f"{MCQ}-o1")
    assert svc.check_answer(sb, "user-1", aid, MCQ)["is_correct"] is True


def test_check_writes_no_score():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o1")
    before = copy.deepcopy(_row(sb, aid, MCQ))
    svc.check_answer(sb, "user-1", aid, MCQ)
    after = _row(sb, aid, MCQ)
    assert after["checked_at"]
    assert {k: v for k, v in after.items() if k != "checked_at"} == {
        k: v for k, v in before.items() if k != "checked_at"
    }
    assert _attempt_row(sb, aid)["status"] == "in_progress"


# ── refusals ─────────────────────────────────────────────────────────────────

def test_check_foreign_attempt_404():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o1")
    with pytest.raises(LookupError):
        svc.check_answer(sb, "user-2", aid, MCQ)
    assert _client(sb, "user-2").post(_check_url(aid, MCQ)).status_code == 404


def test_check_question_not_in_attempt_404():
    sb, aid = _seed()
    resp = _client(sb).post(_check_url(aid, "q-other"))
    assert resp.status_code == 404
    assert resp.json()["detail"] != "Not Found"  # the route answered, not the router


def test_check_after_submit_409():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o1")
    svc.submit_attempt(sb, "user-1", aid)
    resp = _client(sb).post(_check_url(aid, MCQ))
    assert resp.status_code == 409
    assert resp.json()["detail"] == {"code": "not_in_progress"}


def test_check_expired_409():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o1")
    past = (datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat()
    _attempt_row(sb, aid)["expires_at"] = past
    resp = _client(sb).post(_check_url(aid, MCQ))
    assert resp.status_code == 409
    assert resp.json()["detail"] == {"code": "not_in_progress"}
    assert not _row(sb, aid, MCQ).get("checked_at")


@pytest.mark.parametrize(
    "runtime_mode,presentation_mode",
    [
        ("interactive_practice", "timed"),  # timed presentation
        (None, None),                        # topic_pyq / timed_practice / plain mock
        ("topic_pyq", None),
        ("interactive_practice", None),
        ("interactive_practice", "exam"),
    ],
)
def test_check_not_available_403(runtime_mode, presentation_mode):
    sb, aid = _seed(runtime_mode=runtime_mode, presentation_mode=presentation_mode)
    _save(sb, aid, MCQ, f"{MCQ}-o2")
    resp = _client(sb).post(_check_url(aid, MCQ))
    assert resp.status_code == 403
    assert resp.json()["detail"] == {"code": "check_not_available"}
    assert not _row(sb, aid, MCQ).get("checked_at")


def test_check_without_answer_422_and_reveals_nothing():
    sb, aid = _seed()
    resp = _client(sb).post(_check_url(aid, MCQ))
    assert resp.status_code == 422
    assert resp.json()["detail"] == {"code": "no_answer"}
    assert f"{MCQ}-o1" not in resp.text
    assert not _row(sb, aid, MCQ).get("checked_at")


def test_check_after_answer_cleared_422():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)
    _save(sb, aid, MCQ, None, seq=2)
    with pytest.raises(svc.CheckNotAllowedError) as exc:
        svc.check_answer(sb, "user-1", aid, MCQ)
    assert (exc.value.code, exc.value.status) == ("no_answer", 422)


# ── the lock ─────────────────────────────────────────────────────────────────

def test_save_after_check_is_refused_and_answer_unchanged():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)
    svc.check_answer(sb, "user-1", aid, MCQ)
    with pytest.raises(svc.AnswerLockedError):
        _save(sb, aid, MCQ, f"{MCQ}-o1", seq=2)
    assert _row(sb, aid, MCQ)["selected_option_id"] == f"{MCQ}-o2"

    resp = _client(sb).post(
        _answer_url(aid),
        json={"question_id": MCQ, "selected_option_id": f"{MCQ}-o1",
              "client_seq": 3, "time_spent_sec": 12},
    )
    assert resp.status_code == 409
    assert resp.json()["detail"] == {"code": "answer_locked"}
    assert _row(sb, aid, MCQ)["selected_option_id"] == f"{MCQ}-o2"


def test_idempotent_replay_after_check_still_already_recorded():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)
    svc.check_answer(sb, "user-1", aid, MCQ)
    assert _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)["status"] == "already_recorded"


def test_lock_holds_when_check_lands_between_save_read_and_update():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)
    real_table = sb.table
    state = {"fired": False}

    class _Racing:
        """Sets checked_at right after save's guard read returns."""

        def __init__(self, q):
            self._q = q

        def __getattr__(self, name):
            attr = getattr(self._q, name)
            if name != "execute":
                if callable(attr):
                    return lambda *a, **k: _Racing(attr(*a, **k))
                return attr

            def _execute():
                res = attr()
                if not state["fired"] and self._q._pending_update is None:
                    state["fired"] = True
                    _row(sb, aid, MCQ)["checked_at"] = "2026-12-16T00:00:00+00:00"
                return res
            return _execute

    def _table(name):
        q = real_table(name)
        return _Racing(q) if name == "mock_attempt_responses" else q

    sb.table = _table  # type: ignore[method-assign]
    with pytest.raises(svc.AnswerLockedError):
        _save(sb, aid, MCQ, f"{MCQ}-o1", seq=2)
    sb.table = real_table  # type: ignore[method-assign]
    assert state["fired"]
    assert _row(sb, aid, MCQ)["selected_option_id"] == f"{MCQ}-o2"


def test_save_on_other_question_unaffected_by_a_check():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)
    svc.check_answer(sb, "user-1", aid, MCQ)
    assert _save(sb, aid, SEQ, f"{SEQ}-o2", seq=2)["ok"] is True
    assert _row(sb, aid, SEQ)["selected_option_id"] == f"{SEQ}-o2"


def test_repeat_check_returns_same_payload_and_keeps_checked_at():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2")
    first = svc.check_answer(sb, "user-1", aid, MCQ)
    stamp = _row(sb, aid, MCQ)["checked_at"]
    second = svc.check_answer(sb, "user-1", aid, MCQ)
    assert second == first
    assert _row(sb, aid, MCQ)["checked_at"] == stamp
    resp = _client(sb).post(_check_url(aid, MCQ))
    assert resp.status_code == 200
    assert resp.json() == json.loads(json.dumps(first))


# ── get_attempt / get_review ─────────────────────────────────────────────────

def test_get_attempt_checked_flag_and_keys_still_withheld():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)
    _save(sb, aid, SEQ, f"{SEQ}-o1", seq=2)
    svc.check_answer(sb, "user-1", aid, MCQ)
    out = svc.get_attempt(sb, "user-1", aid)
    flags = {q["question_id"]: q["checked"] for q in out["questions"]}
    assert flags == {MCQ: True, INT: False, SEQ: False}
    blob = json.dumps(out)
    assert "correct_option_id" not in blob
    assert "correct_order" not in blob
    assert "numeric_answer_spec" not in blob
    assert '"tolerance"' not in blob
    assert "checked_at" not in blob


def _strip(result):
    return json.dumps(result, sort_keys=False, default=str)


def test_get_review_unchanged_for_attempt_without_checks():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)
    _save(sb, aid, INT, numeric=41, seq=2)
    _save(sb, aid, SEQ, f"{SEQ}-o1", seq=3)
    svc.submit_attempt(sb, "user-1", aid)
    review = svc.get_review(sb, "user-1", aid)
    # The response rows hold the two new columns' defaults exactly as a
    # migrated DB would; review output must not mention either.
    for r in sb.db["mock_attempt_responses"]:
        r.setdefault("checked_at", None)
        r.setdefault("assisted", False)
    assert _strip(svc.get_review(sb, "user-1", aid)) == _strip(review)
    blob = _strip(review)
    assert "checked_at" not in blob and "assisted" not in blob
    q = next(x for x in review["questions"] if x["question_id"] == MCQ)
    assert list(q) == [
        "question_id", "attempt_order", "question_snapshot", "selected_option_id",
        "numeric_answer", "is_correct", "error_type", "explanation", "common_trap",
        "solution_strategies", "pyq_explanation", "time_spent_sec",
    ]


def test_check_payload_shares_review_fields_with_get_review():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2")
    checked = svc.check_answer(sb, "user-1", aid, MCQ)
    svc.submit_attempt(sb, "user-1", aid)
    rq = next(x for x in svc.get_review(sb, "user-1", aid)["questions"] if x["question_id"] == MCQ)
    for key in ("question_snapshot", "selected_option_id", "numeric_answer", "is_correct",
                "explanation", "common_trap", "solution_strategies", "pyq_explanation"):
        assert checked[key] == rq[key], key


# ── submit / evidence ────────────────────────────────────────────────────────

def test_submit_after_check_scores_the_locked_answer():
    sb, aid = _seed()
    _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)
    _save(sb, aid, SEQ, f"{SEQ}-o1", seq=2)
    svc.check_answer(sb, "user-1", aid, MCQ)
    with pytest.raises(svc.AnswerLockedError):
        _save(sb, aid, MCQ, f"{MCQ}-o1", seq=3)
    svc.submit_attempt(sb, "user-1", aid)
    result = svc.get_result(sb, "user-1", aid)
    assert result["total_correct"] == 1
    assert result["total_wrong"] == 1
    per_q = {q["question_id"]: q["is_correct"] for q in result["per_question"]}
    assert per_q[MCQ] is False and per_q[SEQ] is True


def test_attempt_evidence_unchanged_by_a_check():
    def _run(do_check):
        sb, aid = _seed()
        _save(sb, aid, MCQ, f"{MCQ}-o2", seq=1)
        _save(sb, aid, SEQ, f"{SEQ}-o1", seq=2)
        if do_check:
            svc.check_answer(sb, "user-1", aid, MCQ)
        svc.submit_attempt(sb, "user-1", aid)
        ev = attempt_evidence.load_mock_attempt_evidence(sb, aid)
        return ev.model_dump() if hasattr(ev, "model_dump") else ev.__dict__

    plain, checked = _run(False), _run(True)
    # Attempt ids differ between runs; everything else must match.
    plain.pop("attempt_id", None)
    checked.pop("attempt_id", None)
    assert _strip(plain) == _strip(checked)


# ── end to end over a real interactive launch ────────────────────────────────

def _launch_interactive(presentation_mode):
    bank = [_authored("a-1", T_COST, SUBJ_COST), _authored("a-2", T_COST, SUBJ_COST)]
    sb = _db(bank)
    sb.db.setdefault("mock_question_options", [])
    sb.db["mock_question_options"] += [
        {"id": f"opt-{q}-{i}", "question_id": q, "option_text": f"O{i}",
         "option_index": i, "is_correct": i == 1, "display_order": i}
        for q in ("a-1", "a-2") for i in (1, 2, 3, 4)
    ]
    res = pyq_practice.start_pyq_practice(
        sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI,
        presentation_mode=presentation_mode,
    )
    assert res["outcome"] == "ready"
    return sb, res["attempt_id"]


def test_launched_interactive_practise_attempt_checks():
    sb, aid = _launch_interactive("practise")
    svc.save_answer(sb, "u1", aid, "a-1", "opt-a-1-1", False, 1, 5)
    out = svc.check_answer(sb, "u1", aid, "a-1")
    assert out["is_correct"] is True
    assert out["correct_option_id"] == "opt-a-1-1"
    # The attempt id is a random UUID, which can itself contain "a-2".
    assert "a-2" not in json.dumps(out).replace(aid, "")


def test_launched_interactive_timed_attempt_refuses_check():
    sb, aid = _launch_interactive("timed")
    svc.save_answer(sb, "u1", aid, "a-1", "opt-a-1-1", False, 1, 5)
    with pytest.raises(svc.CheckNotAllowedError) as exc:
        svc.check_answer(sb, "u1", aid, "a-1")
    assert (exc.value.code, exc.value.status) == ("check_not_available", 403)
