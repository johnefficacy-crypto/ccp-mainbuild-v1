"""MEDIA-1 — image, chart and diagram stimuli in mocks, practice and review.

Covers (MD-a to MD-e):
  * freeze: a verified media stimulus with a whole-image asset freezes a
    ``stimulus_media`` reference; pending/rejected stimuli, archived or
    out-of-scope assets, missing alt text, non-image files and region locators
    freeze nothing; a failed read never fails the launch; template mocks and
    practice launches both freeze;
  * serve: no learner payload carries an asset id, a storage path or the
    private key; ``media.ref`` resolves only inside its own attempt;
  * route: the owner gets a URL with TTL <= 600; another user, an unknown ref
    and a stimulus un-verified after the freeze get 404; storage errors 502.
"""
from __future__ import annotations

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import mock_engine as mock_engine_api
from app.core.auth import get_current_user
from app.study_os import mock_engine as svc
from app.study_os import pyq_practice
from app.study_os import interaction_meta as im
from app.study_os import stimulus_media
from tests.persona_questions._stub import SBStub
from tests.study_os.test_authored_pool_scope import SEBI, SUBJ_COST, T_COST, _db, _pyq
from tests.study_os.test_mock_engine import _make_template

ASSET_ID = "a55e7000-0000-0000-0000-000000000001"
PYQ_STIM = "57100000-0000-0000-0000-000000000001"
STIM_REF = "mstim-chart-1"
BUCKET, PATH = "exam-intel-private", "media/charts/secret-chart.png"
ALT = "Bar chart of exports by year, 2019 to 2023."
SLUG = "media-1"


def _pyq_stimulus(**over) -> dict:
    return {
        "id": PYQ_STIM, "stimulus_type": "chart", "reviewer_status": "verified",
        "document_asset_id": ASSET_ID, "asset_locator": {}, "alt_text": ALT, **over,
    }


def _asset(**over) -> dict:
    return {
        "id": ASSET_ID, "scope": "admin_exam_intelligence", "status": "uploaded",
        "document_kind": "image", "mime_type": "image/png",
        "storage_bucket": BUCKET, "storage_path": PATH, **over,
    }


class _Storage:
    def __init__(self, result=None, error: Exception | None = None):
        self.result = {"signedURL": "https://storage.test/signed?token=t"} if result is None else result
        self.error = error
        self.calls: list[tuple] = []

    def from_(self, bucket):
        self._bucket = bucket
        return self

    def create_signed_url(self, path, ttl):
        self.calls.append((self._bucket, path, ttl))
        if self.error:
            raise self.error
        return self.result


def _seed(*, stimulus: dict | None = None, asset: dict | None = None) -> tuple[SBStub, str]:
    """A template whose first question is a projected PYQ under a chart
    stimulus. Returns (sb, mock question id)."""
    template, questions = _make_template(SLUG)
    q = questions[0]
    q.update(pyq_question_id="pyqq-1", pyq_paper_id="pyqp-1", pyq_year=2024)
    sb = SBStub({
        "mock_templates": [template],
        "mock_question_bank": questions,
        "mock_question_options": [o for row in questions for o in row["options"]],
        "mock_question_stimuli": [{
            "id": STIM_REF, "mock_question_id": q["id"], "pyq_stimulus_id": PYQ_STIM,
            "stimulus_type": "chart", "content_text": None, "language": "en", "display_order": 1,
        }],
        "pyq_mock_question_projections": [{"mock_question_id": q["id"], "sync_status": "active"}],
        "pyq_stimuli": [stimulus or _pyq_stimulus()],
        "document_assets": [asset or _asset()],
        "mock_attempts": [], "mock_attempt_responses": [], "mock_tests": [],
    })
    sb.storage = _Storage()
    return sb, q["id"]


def _frozen_stimulus(sb: SBStub, attempt_id: str, qid: str) -> dict:
    row = next(
        r for r in sb.db["mock_attempt_responses"]
        if r["attempt_id"] == attempt_id and r["question_id"] == qid
    )
    return row["question_snapshot"]["stimuli"][0]


def _start(sb: SBStub, user_id: str = "user-1") -> str:
    return svc.start_attempt(sb, user_id, SLUG)["attempt_id"]


def _client(sb, user_id="user-1"):
    app = FastAPI()
    app.include_router(mock_engine_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": user_id, "sub": user_id}
    mock_engine_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    return TestClient(app)


@pytest.fixture(autouse=True)
def _restore_admin_client():
    original = mock_engine_api.get_supabase_admin
    yield
    mock_engine_api.get_supabase_admin = original


def _media_url(attempt_id: str, ref: str = STIM_REF) -> str:
    return f"/api/study/mocks/attempts/{attempt_id}/stimuli/{ref}/media"


# ── freeze ───────────────────────────────────────────────────────────────────

def test_verified_image_stimulus_freezes_a_reference_not_a_url():
    sb, qid = _seed()
    frozen = _frozen_stimulus(sb, _start(sb), qid)
    assert frozen["stimulus_media"] == {
        "asset_id": ASSET_ID, "locator": {}, "alt_text": ALT, "kind": "chart",
    }
    assert "http" not in json.dumps(frozen)


@pytest.mark.parametrize(
    "stimulus, asset",
    [
        (_pyq_stimulus(reviewer_status="pending"), None),
        (_pyq_stimulus(reviewer_status="rejected"), None),
        (_pyq_stimulus(reviewer_status="needs_correction"), None),
        (_pyq_stimulus(alt_text=None), None),
        (_pyq_stimulus(alt_text="   "), None),
        (_pyq_stimulus(document_asset_id=None), None),
        (_pyq_stimulus(stimulus_type="passage"), None),
        # P1: a locator names a page/region inside a larger asset; not cropped here.
        (_pyq_stimulus(asset_locator={"page_number": 3, "bbox": [0, 0, 1, 1]}), None),
        (None, _asset(status="archived")),
        (None, _asset(status="failed")),
        (None, _asset(scope="personal_library")),
        (None, _asset(document_kind="pyq_paper")),
        (None, _asset(mime_type="application/pdf")),
        (None, _asset(mime_type="image/svg+xml")),
        (None, _asset(storage_path="")),
    ],
)
def test_anything_short_of_the_gate_freezes_nothing(stimulus, asset):
    sb, qid = _seed(stimulus=stimulus, asset=asset)
    attempt_id = _start(sb)
    frozen = _frozen_stimulus(sb, attempt_id, qid)
    assert "stimulus_media" not in frozen
    served = next(q for q in svc.get_attempt(sb, "user-1", attempt_id)["questions"] if q["question_id"] == qid)
    assert "media" not in served["stimuli"][0]
    assert _client(sb).get(_media_url(attempt_id)).status_code == 404


def test_missing_asset_row_freezes_nothing():
    sb, qid = _seed()
    sb.db["document_assets"].clear()
    assert "stimulus_media" not in _frozen_stimulus(sb, _start(sb), qid)


@pytest.mark.parametrize("table", ["pyq_stimuli", "document_assets"])
def test_failed_media_read_never_fails_the_launch(table):
    sb, qid = _seed()
    real = sb.table

    def _table(name):
        if name == table:
            raise RuntimeError("boom")
        return real(name)

    sb.table = _table
    attempt_id = _start(sb)
    sb.table = real
    frozen = _frozen_stimulus(sb, attempt_id, qid)
    assert "stimulus_media" not in frozen
    assert frozen["stimulus_type"] == "chart"


def test_text_stimulus_snapshot_is_unchanged_and_reads_nothing():
    sb, qid = _seed()
    sb.db["mock_question_stimuli"][0].update(stimulus_type="passage", content_text="Read this.")
    real = sb.table

    def _table(name):
        assert name not in ("pyq_stimuli", "document_assets"), "text stimuli need no media read"
        return real(name)

    sb.table = _table
    frozen = _frozen_stimulus(sb, _start(sb), qid)
    assert set(frozen) == {"id", "pyq_stimulus_id", "stimulus_type", "content_text", "language", "display_order"}


def test_practice_launch_freezes_media():
    """The shared loader serves practice, paper replay and generated mocks."""
    row = _pyq("p-1", SEBI, "c0510000-0000-0000-0000-0000000000f0", 2024)
    row.update(subject_id=SUBJ_COST, microtopic_id=T_COST)
    sb = _db([row], stimuli=[{
        "id": STIM_REF, "mock_question_id": "p-1", "pyq_stimulus_id": PYQ_STIM,
        "stimulus_type": "diagram", "content_text": None, "language": "en", "display_order": 1,
    }])
    sb.db["pyq_stimuli"] = [_pyq_stimulus(stimulus_type="diagram")]
    sb.db["document_assets"] = [_asset(mime_type="image/webp")]
    res = pyq_practice.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI)
    assert res["outcome"] == "ready"
    frozen = _frozen_stimulus(sb, res["attempt_id"], "p-1")
    assert frozen["stimulus_media"]["kind"] == "diagram"
    served = svc.get_attempt(sb, "u1", res["attempt_id"])["questions"][0]["stimuli"][0]
    assert served["media"] == {"ref": STIM_REF, "alt_text": ALT, "kind": "diagram"}


# ── serve ────────────────────────────────────────────────────────────────────

def _assert_public(payload) -> None:
    text = json.dumps(payload, default=str)
    for secret in (ASSET_ID, PATH, BUCKET, "stimulus_media", "asset_id", "storage_path"):
        assert secret not in text, f"{secret!r} leaked"


def test_no_learner_payload_carries_an_asset_id_or_storage_path():
    sb, qid = _seed()
    started = svc.start_attempt(sb, "user-1", SLUG)
    attempt_id = started["attempt_id"]
    _assert_public(started)

    state = svc.get_attempt(sb, "user-1", attempt_id)
    _assert_public(state)
    served = next(q for q in state["questions"] if q["question_id"] == qid)["stimuli"][0]
    assert served["media"] == {"ref": STIM_REF, "alt_text": ALT, "kind": "chart"}
    assert served["stimulus_type"] == "chart"

    first_option = next(q for q in state["questions"] if q["question_id"] == qid)["options"][0]["id"]
    svc.save_answer(sb, "user-1", attempt_id, qid, first_option, False, 1, 5)
    attempt = next(a for a in sb.db["mock_attempts"] if a["id"] == attempt_id)
    attempt["template_snapshot"].update(runtime_mode="interactive_practice", presentation_mode="practise")
    checked = svc.check_answer(sb, "user-1", attempt_id, qid)
    _assert_public(checked)
    assert checked["question_snapshot"]["stimuli"][0]["media"]["ref"] == STIM_REF

    svc.submit_attempt(sb, "user-1", attempt_id)
    result = svc.get_result(sb, "user-1", attempt_id)
    _assert_public(result)
    review = svc.get_review(sb, "user-1", attempt_id)
    _assert_public(review)
    reviewed = next(q for q in review["questions"] if q["question_id"] == qid)
    assert reviewed["question_snapshot"]["stimuli"][0]["media"] == {
        "ref": STIM_REF, "alt_text": ALT, "kind": "chart",
    }
    # The stored snapshot keeps its reference; only the view drops it.
    assert _frozen_stimulus(sb, attempt_id, qid)["stimulus_media"]["asset_id"] == ASSET_ID


def test_public_view_leaves_plain_stimuli_as_they_were():
    plain = [{"id": "s1", "stimulus_type": "passage", "content_text": "P", "display_order": 1}]
    assert stimulus_media.public_stimuli(plain) == plain
    snap = {"question_text": "Q", "stimuli": plain}
    assert stimulus_media.public_snapshot(snap) == snap
    assert stimulus_media.public_snapshot({"question_text": "Q"}) == {"question_text": "Q"}


def test_malformed_frozen_reference_is_not_served():
    for bad in ({"asset_id": ASSET_ID, "alt_text": "", "kind": "chart"},
                {"asset_id": None, "alt_text": ALT, "kind": "chart"},
                {"asset_id": ASSET_ID, "alt_text": ALT, "kind": "passage"}, "x"):
        view = stimulus_media.public_stimuli([{"id": "s1", "stimulus_type": "chart", "stimulus_media": bad}])
        assert view == [{"id": "s1", "stimulus_type": "chart"}]


# ── route ────────────────────────────────────────────────────────────────────

def test_owner_gets_a_short_lived_signed_url():
    sb, _qid = _seed()
    attempt_id = _start(sb)
    resp = _client(sb).get(_media_url(attempt_id))
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == {"url", "expires_in", "alt_text"}
    assert body["url"] == "https://storage.test/signed?token=t"
    assert 0 < body["expires_in"] <= 600
    assert body["alt_text"] == ALT
    assert sb.storage.calls == [(BUCKET, PATH, body["expires_in"])]


def test_ttl_is_capped_at_ten_minutes():
    sb, _qid = _seed()
    attempt_id = _start(sb)
    out = svc.get_stimulus_media(sb, "user-1", attempt_id, STIM_REF, ttl_seconds=86400)
    assert out["expires_in"] == 600


def test_another_user_gets_404():
    sb, _qid = _seed()
    attempt_id = _start(sb)
    resp = _client(sb, user_id="user-2").get(_media_url(attempt_id))
    assert resp.status_code == 404
    assert sb.storage.calls == []


def test_unknown_ref_and_raw_asset_id_get_404():
    sb, _qid = _seed()
    attempt_id = _start(sb)
    client = _client(sb)
    for ref in ("nope", ASSET_ID, PYQ_STIM):
        assert client.get(_media_url(attempt_id, ref)).status_code == 404
    assert sb.storage.calls == []


def test_ref_is_attempt_local():
    """A ref frozen into one attempt does not resolve through another."""
    sb, _qid = _seed()
    mine = _start(sb)
    for row in sb.db["mock_attempt_responses"]:
        for s in row["question_snapshot"].get("stimuli") or []:
            s["id"] = "ref-of-attempt-one"
    other = _start(sb, "user-2")
    assert _client(sb).get(_media_url(mine, "ref-of-attempt-one")).status_code == 200
    assert _client(sb).get(_media_url(mine, STIM_REF)).status_code == 404
    assert _client(sb, "user-2").get(_media_url(other, "ref-of-attempt-one")).status_code == 404
    assert _client(sb, "user-2").get(_media_url(other, STIM_REF)).status_code == 200


@pytest.mark.parametrize(
    "table, change",
    [
        ("pyq_stimuli", {"reviewer_status": "needs_correction"}),
        ("pyq_stimuli", {"alt_text": None}),
        ("pyq_stimuli", {"document_asset_id": "a55e7000-0000-0000-0000-000000000002"}),
        ("document_assets", {"status": "archived"}),
        ("document_assets", {"scope": "marketplace"}),
    ],
)
def test_source_changed_since_the_freeze_gets_404(table, change):
    sb, _qid = _seed()
    attempt_id = _start(sb)
    if table == "pyq_stimuli" and "document_asset_id" in change:
        sb.db["document_assets"].append(_asset(id=change["document_asset_id"]))
    sb.db[table][0].update(change)
    assert _client(sb).get(_media_url(attempt_id)).status_code == 404
    assert sb.storage.calls == []


def test_storage_error_gives_502():
    sb, _qid = _seed()
    attempt_id = _start(sb)
    sb.storage = _Storage(error=RuntimeError("storage down"))
    resp = _client(sb).get(_media_url(attempt_id))
    assert resp.status_code == 502
    assert PATH not in resp.text
    sb.storage = _Storage(result={})
    assert _client(sb).get(_media_url(attempt_id)).status_code == 502


def test_unreadable_recheck_gives_503():
    sb, _qid = _seed()
    attempt_id = _start(sb)
    real = sb.table

    def _table(name):
        if name == "pyq_stimuli":
            raise RuntimeError("db down")
        return real(name)

    sb.table = _table
    assert _client(sb).get(_media_url(attempt_id)).status_code == 503
    assert sb.storage.calls == []


def test_trap_drill_check_keeps_media_public_and_insights_a_sibling():
    """TRAP-1 freezes private trap_insights next to MEDIA-1's private media
    reference: the check payload carries both views and neither private key."""
    sb, qid = _seed()
    attempt_id = _start(sb)
    attempt = next(a for a in sb.db["mock_attempts"] if a["id"] == attempt_id)
    attempt["template_snapshot"].update(
        runtime_mode="interactive_practice", presentation_mode="practise", trap_drill=True,
    )
    row = next(
        r for r in sb.db["mock_attempt_responses"]
        if r["attempt_id"] == attempt_id and r["question_id"] == qid
    )
    option_id = row["question_snapshot"]["options"][0]["id"]
    insights = [{"option_id": option_id, "trap_type": "partial_truth", "insight": "Half right."}]
    row["question_snapshot"]["trap_insights"] = insights
    svc.save_answer(sb, "user-1", attempt_id, qid, option_id, False, 1, 5)

    checked = svc.check_answer(sb, "user-1", attempt_id, qid)

    _assert_public(checked)
    assert "trap_insights" not in checked["question_snapshot"]
    assert checked["trap_insights"] == insights
    assert checked["question_snapshot"]["stimuli"][0]["media"]["ref"] == STIM_REF
    assert "trap_insights" not in json.dumps(svc.get_attempt(sb, "user-1", attempt_id))


# ── evidence pins never target media (IPL-5 × MEDIA-1) ───────────────────────

_CAPTION = "Exports rose every year from 2019 to 2023."


def test_pin_refused_types_match_the_media_types():
    assert im.PIN_REFUSED_STIMULUS_TYPES == stimulus_media.MEDIA_STIMULUS_TYPES


@pytest.mark.parametrize("stimulus_type", sorted(stimulus_media.MEDIA_STIMULUS_TYPES))
def test_evidence_pin_on_a_media_stimulus_is_refused(stimulus_type):
    q = {"options": [], "stimuli": [
        {"id": "st-1", "pyq_stimulus_id": "pst-1", "stimulus_type": stimulus_type,
         "content_text": _CAPTION, "display_order": 1},
    ]}
    pin = {"kind": "evidence_pin", "stimulus_id": "0", "spans": [{"start": 0, "end": 7}]}
    assert im.validate(pin) is True                # well-shaped
    assert im.validate(pin, q) is False            # but not on media
    assert im.freeze(pin, q) is None
    assert "does not agree" in im.cross_check_error(pin, q)


@pytest.mark.parametrize("stimulus_type", ["passage", "caselet", "table", None])
def test_evidence_pin_on_a_text_stimulus_is_unchanged(stimulus_type):
    q = {"options": [], "stimuli": [
        {"id": "st-1", "pyq_stimulus_id": "pst-1", "stimulus_type": stimulus_type,
         "content_text": _CAPTION, "display_order": 1},
    ]}
    pin = {"kind": "evidence_pin", "stimulus_id": "0", "spans": [{"start": 0, "end": 7}]}
    assert im.freeze(pin, q) == {"kind": "evidence_pin", "stimulus_id": "st-1",
                                 "spans": [{"start": 0, "end": 7}]}


def _pin_launch(stimulus_type: str) -> tuple[SBStub, str, str]:
    """Interactive practice over one projected PYQ whose evidence_pin record
    names its only stimulus. Returns (sb, attempt id, question id)."""
    row = _pyq("p-pin", SEBI, "c0510000-0000-0000-0000-0000000000f0", 2024)
    row.update(subject_id=SUBJ_COST, microtopic_id=T_COST, metadata={
        "interaction": {"kind": "evidence_pin", "stimulus_id": "0", "spans": [{"start": 0, "end": 7}]},
    })
    sb = _db([row], stimuli=[{
        "id": STIM_REF, "mock_question_id": "p-pin", "pyq_stimulus_id": PYQ_STIM,
        "stimulus_type": stimulus_type, "content_text": _CAPTION, "language": "en", "display_order": 1,
    }])
    sb.db["pyq_stimuli"] = [_pyq_stimulus(stimulus_type=stimulus_type)]
    sb.db["document_assets"] = [_asset()]
    res = pyq_practice.start_pyq_practice(
        sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI, presentation_mode="practise",
    )
    assert res["outcome"] == "ready", res
    return sb, res["attempt_id"], "p-pin"


def test_media_pin_is_not_frozen_and_the_media_is_served():
    sb, aid, qid = _pin_launch("chart")
    snap = next(r["question_snapshot"] for r in sb.db["mock_attempt_responses"]
                if r["attempt_id"] == aid and r["question_id"] == qid)
    assert "interaction" not in snap
    assert snap["stimuli"][0]["stimulus_media"]["kind"] == "chart"

    served = next(q for q in svc.get_attempt(sb, "u1", aid)["questions"] if q["question_id"] == qid)
    assert "interaction" not in served
    assert served["stimuli"][0]["media"] == {"ref": STIM_REF, "alt_text": ALT, "kind": "chart"}
    _assert_public(served)


def test_text_passage_pin_still_freezes_in_the_same_launch_path():
    sb, aid, qid = _pin_launch("passage")
    served = next(q for q in svc.get_attempt(sb, "u1", aid)["questions"] if q["question_id"] == qid)
    assert served["interaction"] == {"kind": "evidence_pin", "stimulus_id": STIM_REF}
    assert "media" not in served["stimuli"][0]
