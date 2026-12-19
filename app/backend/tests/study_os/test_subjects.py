"""Subjects (progress) service + API tests."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import subjects as subjects_service
from app.study_os.subject_runtime_policy import CURRENT_AFFAIRS_VIRTUAL_SUBJECT_ID
from tests.persona_questions._stub import SBStub


def _client(sb: SBStub):
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1"}
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    return TestClient(app)


def _seed():
    return {
        "profiles": [{"id": "u-1", "target_exam": "ssc-cgl"}],
        "exams": [
            {"id": "exam-1", "slug": "ssc-cgl", "name": "SSC CGL",
             "exam_type": "recruitment", "is_active": True}
        ],
        "exam_topic_coverage": [
            {"id": "cov-1", "exam_id": "exam-1", "topic_id": "t1",
             "exam_priority_score": 90, "is_high_yield": True,
             "confidence_score": 0.9, "reviewer_status": "locked"},
            {"id": "cov-2", "exam_id": "exam-1", "topic_id": "t2",
             "exam_priority_score": 80, "is_high_yield": False,
             "confidence_score": 0.7, "reviewer_status": "locked"},
            {"id": "cov-3", "exam_id": "exam-1", "topic_id": "t3",
             "exam_priority_score": 70, "is_high_yield": False,
             "confidence_score": 0.6, "reviewer_status": "locked"},
            # draft — must be invisible.
            {"id": "cov-4", "exam_id": "exam-1", "topic_id": "t4",
             "exam_priority_score": 99, "is_high_yield": True,
             "confidence_score": 0.4, "reviewer_status": "draft"},
        ],
        "topics": [
            {"id": "t1", "name": "Percentage", "slug": "percentage", "subject_id": "s1", "is_active": True},
            {"id": "t2", "name": "Profit & Loss", "slug": "profit-loss", "subject_id": "s1", "is_active": True},
            {"id": "t3", "name": "Vocabulary", "slug": "vocab", "subject_id": "s2", "is_active": True},
            {"id": "t4", "name": "Draft", "slug": "draft", "subject_id": "s1", "is_active": True},
        ],
        "subjects": [
            {"id": "s1", "slug": "quant", "name": "Quant", "subject_group": "math", "is_active": True},
            {"id": "s2", "slug": "english", "name": "English", "subject_group": "lang", "is_active": True},
        ],
        "user_topic_mastery": [
            {"user_id": "u-1", "topic_id": "t1", "exam_id": "exam-1", "mastery_score": 80},
            {"user_id": "u-1", "topic_id": "t2", "exam_id": "exam-1", "mastery_score": 40},
            {"user_id": "u-1", "topic_id": "t3", "exam_id": "exam-1", "mastery_score": 30},
        ],
    }


def test_subjects_returns_averaged_mastery_grouped_by_subject():
    sb = SBStub(_seed())
    items = subjects_service.list_subjects(sb, "u-1")
    # Two subjects appear (Quant and English); the draft-only subject
    # would too if it had any locked coverage rows.
    names = [it["subject"] for it in items]
    assert "Quant" in names
    assert "English" in names

    quant = next(it for it in items if it["subject"] == "Quant")
    # Two locked Quant topics with mastery 80 + 40 → avg 60.
    assert quant["progress"] == 60
    # t2 has mastery < 50 → weak; t1 is not → weak_count = 1.
    assert quant["weak_count"] == 1
    assert quant["locked_topics"] == 2


def test_subjects_skips_draft_and_rejected_coverage():
    sb = SBStub(_seed())
    items = subjects_service.list_subjects(sb, "u-1")
    quant = next(it for it in items if it["subject"] == "Quant")
    # t4 is draft → should not contribute to locked_topics.
    assert quant["locked_topics"] == 2


def test_subjects_empty_when_no_target_exam():
    sb = SBStub({"profiles": [{"id": "u-1", "target_exam": None}]})
    assert subjects_service.list_subjects(sb, "u-1") == []


def test_api_returns_items_envelope():
    sb = SBStub(_seed())
    body = _client(sb).get("/api/study/subjects").json()
    assert "items" in body and "count" in body
    assert body["count"] == len(body["items"])
    assert any(it["subject"] == "English" for it in body["items"])


def test_subjects_orders_weak_first_then_alpha():
    sb = SBStub(_seed())
    items = subjects_service.list_subjects(sb, "u-1")
    # English has 1 weak (t3 mastery 30) and Quant has 1 weak (t2 mastery
    # 40). Tie on weak_count → English sorts before Quant alphabetically.
    assert items[0]["subject"] in {"English", "Quant"}
    if items[0]["subject"] == items[1]["subject"]:
        return
    # When weak_count is equal, fall back to alphabetical order.
    assert items[0]["subject"] < items[1]["subject"]


def _seed_with_practice():
    """Base seed + a launchable English writing prompt (subject s2) and an
    actively-projected topic PYQ (topic t1, subject s1)."""
    db = _seed()
    db["writing_prompts"] = [
        {"id": "wp-1", "subject_id": "s2", "topic_id": None,
         "exercise_type": "sentence_construction", "reviewer_status": "verified",
         "is_active": True},
    ]
    db["writing_prompt_targets"] = [
        {"prompt_id": "wp-1", "is_global": True, "exam_family_id": None,
         "exam_id": None, "exam_phase_id": None, "applicability_status": "active"},
    ]
    # A launch-ready MCQ: options + a correct_option_id, so the freeze-readiness
    # probe (matching start_pyq_practice) surfaces it.
    db["mock_question_bank"] = [
        {"id": "mqb-1", "topic_id": "t1", "exam_id": "exam-1",
         "reviewer_status": "verified", "pyq_question_id": "pyq-1", "valid_until": None,
         "question_text": "2 + 2 = ?", "question_type": "mcq",
         "correct_option_id": "o1", "pyq_year": 2023},
    ]
    db["mock_question_options"] = [
        {"id": "o1", "question_id": "mqb-1", "option_text": "4", "option_index": 0},
        {"id": "o2", "question_id": "mqb-1", "option_text": "5", "option_index": 1},
    ]
    db["pyq_mock_question_projections"] = [
        {"id": "proj-1", "mock_question_id": "mqb-1", "sync_status": "active"},
    ]
    return db


def _seed_practice_unready_pyq():
    """`_seed_with_practice` + a verified, actively-projected row on t2 that has
    NO options and no correct answer — the launch would abort on it, so it must
    NOT surface as practiceable."""
    db = _seed_with_practice()
    db["mock_question_bank"].append(
        {"id": "mqb-2", "topic_id": "t2", "exam_id": "exam-1",
         "reviewer_status": "verified", "pyq_question_id": "pyq-2", "valid_until": None,
         "question_text": "?", "question_type": "mcq",
         "correct_option_id": None, "pyq_year": 2022},
    )
    db["pyq_mock_question_projections"].append(
        {"id": "proj-2", "mock_question_id": "mqb-2", "sync_status": "active"},
    )
    return db


def test_practiceable_topic_excludes_unready_snapshot():
    # A verified + actively-projected + unexpired row that is NOT snapshot-ready
    # (no options / no correct_option_id) must not be advertised as practiceable —
    # otherwise the launch button would 500 instead of showing the calm empty copy.
    from app.study_os.pyq_practice import practiceable_topic_ids

    sb = SBStub(_seed_practice_unready_pyq())
    ready = practiceable_topic_ids(sb, exam_id="exam-1", topic_ids=["t1", "t2"])
    assert "t1" in ready       # options + correct_option_id present
    assert "t2" not in ready   # projected + verified but snapshot not launch-ready


def test_subjects_each_item_carries_practice_object():
    # Every card exposes a practice object. With no launchable PYQ/topic content,
    # non-Quant subjects stay closed, but Quant always surfaces the
    # inventory-independent Calculation Gym rapid-fire mode.
    sb = SBStub(_seed())
    items = subjects_service.list_subjects(sb, "u-1")
    assert items
    for it in items:
        practice = it["practice"]
        assert set(practice) == {"available", "modes"}
        if it["subject"] == "Quant":
            modes = {m["type"]: m for m in practice["modes"]}
            assert practice["available"] is True
            assert modes["calculation_gym"]["launch_mode"] == "calculation_gym"
            assert modes["calculation_gym"]["route_type"] == "server_launch"
            assert modes["calculation_gym"]["target_topic_id"] is None
        else:
            assert practice == {"available": False, "modes": []}


# ── GQR-G5: bundle-driven GA current-affairs card ──────────────────────────
def _seed_with_ca_bundle():
    """Base seed + a servable published+verified GLOBAL weekly current-affairs bundle."""
    db = _seed()
    db["current_affairs_bundles"] = [
        {
            "id": "cab-1", "cadence": "weekly", "status": "published",
            "reviewer_status": "verified", "exam_id": None, "exam_family_id": None,
            "period_start": "2099-01-01", "period_end": "2099-01-07",
            "publish_at": "2000-01-01T00:00:00Z", "available_until": "2099-12-31T00:00:00Z",
        }
    ]
    return db


def test_subjects_omits_ca_card_without_servable_weekly_bundle():
    # GA is bundle-driven — with no servable weekly bundle the virtual card must NOT
    # appear (no dead launch), and no fake locked GA topic is needed to prove it.
    sb = SBStub(_seed())
    items = subjects_service.list_subjects(sb, "u-1")
    assert all(it["subject_id"] != CURRENT_AFFAIRS_VIRTUAL_SUBJECT_ID for it in items)


def test_subjects_appends_ca_card_when_weekly_bundle_servable():
    # When the exam has a servable weekly bundle, a governed GA current-affairs card
    # surfaces via the reserved virtual subject id — no topic coverage required.
    sb = SBStub(_seed_with_ca_bundle())
    items = subjects_service.list_subjects(sb, "u-1")
    ca = next((it for it in items if it["subject_id"] == CURRENT_AFFAIRS_VIRTUAL_SUBJECT_ID), None)
    assert ca is not None, [it["subject_id"] for it in items]
    assert ca["practice"]["available"] is True
    modes = {m["type"]: m for m in ca["practice"]["modes"]}
    assert modes["weekly_current_affairs"]["route_type"] == "server_launch"
    assert modes["weekly_current_affairs"]["launch_mode"] == "weekly_current_affairs"
    assert modes["weekly_current_affairs"]["target_topic_id"] is None
    # No PYQ/topic mode leaks onto the GA card.
    assert "topic_pyq" not in modes


def test_resolve_subject_family_resolves_virtual_ca_id_without_coverage():
    # The launch gate resolves the reserved id to GA (known=True) even though it has no
    # locked coverage — the bundle resolution in the handler is the real authority.
    sb = SBStub(_seed())
    family, known = subjects_service.resolve_subject_family(
        sb, "u-1", "exam-1", CURRENT_AFFAIRS_VIRTUAL_SUBJECT_ID
    )
    assert (family, known) == ("general_awareness", True)


def test_subjects_server_launch_modes_appear_when_content_launchable():
    sb = SBStub(_seed_with_practice())
    items = subjects_service.list_subjects(sb, "u-1")
    english = next(it for it in items if it["subject"] == "English")
    quant = next(it for it in items if it["subject"] == "Quant")

    # English (s2) has a launchable writing prompt → english_writing (server) + error_lab (client).
    assert english["practice"]["available"] is True
    eng_modes = {m["type"]: m for m in english["practice"]["modes"]}
    assert eng_modes["english_writing"]["route_type"] == "server_launch"
    assert eng_modes["english_writing"]["launch_mode"] == "english_writing"
    assert eng_modes["error_lab"]["route_type"] == "client_route"
    assert eng_modes["error_lab"]["label"] == "Improvement Lab"
    assert eng_modes["error_lab"]["route"] == "/app/study/improvement-lab"

    # Quant (s1) has an actively-projected PYQ on t1 → "Practice" (interactive_practice,
    # server; TOPIC-ROUTE-1) + mock_section (client).
    assert quant["practice"]["available"] is True
    q_modes = {m["type"]: m for m in quant["practice"]["modes"]}
    assert q_modes["interactive_practice"]["route_type"] == "server_launch"
    assert q_modes["interactive_practice"]["launch_mode"] == "interactive_practice"
    assert q_modes["interactive_practice"]["target_topic_id"] == "t1"
    assert q_modes["mock_section"]["route"] == "/app/study/mocks"
