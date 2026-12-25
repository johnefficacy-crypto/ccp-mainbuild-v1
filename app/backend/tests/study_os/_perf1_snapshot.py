"""PERF-1: the seed and requests behind ``perf1_responses.json``.

The JSON was recorded from the code BEFORE PERF-1 (commit 0cc3732) by running
this module there: ``python -m tests.study_os._perf1_snapshot``. Re-record it
only for an intended change to one of these responses.
"""
from __future__ import annotations

import json
from pathlib import Path

from tests.persona_questions._stub import SBStub
from tests.study_os import test_syl1_roadmap as syl

GOLDEN = Path(__file__).with_name("perf1_responses.json")
SUBJECT = "sub-gs"
OLD = "2020-01-0{}T00:00:00+00:00"  # far past, so no state depends on today

REQUESTS = {
    "roadmap": f"/api/study/progress/roadmap?exam_id={syl.EXAM}",
    "note_macro": f"/api/study/topics/{syl.M}/note",
    "note_micro": f"/api/study/topics/{syl.MI}/note",
    "note_out_of_plan": f"/api/study/topics/{syl.OUT}/note",
    "subjects": "/api/study/subjects",
    "subject_topics": f"/api/study/subjects/{SUBJECT}/topics",
}


def seed() -> dict:
    pyq, pyq_answers = syl._attempt("a1", syl.BP_PYQ_TOPIC, [(syl.MI, "o1"), (syl.M2, None)])
    mock, mock_answers = syl._attempt("a2", syl.BP_MOCK, [(syl.C, "o2")])
    other, other_answers = syl._attempt("a3", syl.BP_MOCK, [(syl.M2, "o1")], user="u-2")
    data = syl._with_attempts(
        (pyq, pyq_answers), (mock, mock_answers), (other, other_answers),
        user_topic_mastery=[
            {"id": "m1", "user_id": "u-1", "topic_id": syl.MI, "exam_id": syl.EXAM,
             "mastery_score": 82, "updated_at": OLD.format(3)},
            {"id": "m2", "user_id": "u-1", "topic_id": syl.M2, "exam_id": None,
             "mastery_score": 35, "updated_at": OLD.format(4)},
            {"id": "m3", "user_id": "u-2", "topic_id": syl.M, "exam_id": syl.EXAM,
             "mastery_score": 99, "updated_at": OLD.format(4)},
        ],
        user_topic_mastery_audit=[
            {"id": f"au{i}", "user_id": "u-1", "topic_id": syl.MI, "attempt_id": f"x{i}",
             "after_mastery_db": 60 + 8 * i, "at": OLD.format(i + 1)}
            for i in range(3)
        ],
        user_topic_self_marks=[
            {"user_id": "u-1", "topic_id": syl.M2, "marked_at": OLD.format(5)},
            {"user_id": "u-1", "topic_id": syl.OTHER, "marked_at": OLD.format(5)},
        ],
        study_tasks=[
            {"id": "t1", "user_id": "u-1", "topic_id": syl.M, "subject_id": SUBJECT,
             "status": "completed", "completed_at": OLD.format(2)},
            {"id": "t2", "user_id": "u-1", "topic_id": syl.C, "subject_id": "another",
             "status": "completed", "completed_at": OLD.format(2)},
            {"id": "t3", "user_id": "u-1", "topic_id": syl.C, "subject_id": SUBJECT,
             "status": "planned", "completed_at": None},
        ],
        mock_tests=[{"id": "lm1", "user_id": "u-1", "source_type": "manual_log"}],
        mock_topic_breakdowns=[
            {"id": "b1", "mock_test_id": "lm1", "topic_id": syl.M2, "correct_answers": 1,
             "wrong_answers": 2},
            {"id": "b2", "mock_test_id": "lm1", "topic_id": syl.C, "correct_answers": 0,
             "wrong_answers": 0},
        ],
        pyq_papers=[{"id": "p1", "exam_id": syl.EXAM, "trust_status": "verified"}],
        pyq_questions=[
            {"id": f"q{i}", "pyq_paper_id": "p1", "reviewer_status": "verified"} for i in range(4)
        ],
        pyq_question_topic_tags=[
            {"id": f"g{i}", "question_id": f"q{i}", "topic_id": tid, "tag_role": "primary",
             "reviewer_status": "verified"}
            for i, tid in enumerate([syl.MI, syl.MI, syl.M2])
        ] + [
            {"id": "g8", "question_id": "q3", "topic_id": syl.M, "tag_role": "secondary",
             "reviewer_status": "verified"},
        ],
    )
    for table in ("mock_question_bank", "mock_question_options", "mock_question_stimuli",
                  "content_cards", "weekly_reviews", "user_topic_error_patterns"):
        data.setdefault(table, [])
    return data


def record() -> dict[str, dict]:
    client = syl._client(SBStub(seed()))
    out = {}
    for name, url in REQUESTS.items():
        res = client.get(url)
        body = res.json()
        if isinstance(body, dict):
            body.pop("generated_at", None)
        out[name] = {"status": res.status_code, "body": body}
    return out


def dump(responses: dict) -> str:
    return json.dumps(responses, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    GOLDEN.write_text(dump(record()), encoding="utf-8")
