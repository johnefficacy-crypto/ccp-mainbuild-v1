"""EWP-SW-3 — learner-text entry + Compress deterministic check.

Pins:
  C1  compress_check band edges are inclusive; outside the band → one advisory
      ``word_limit`` finding; hard limit wins over the band.
  C2  no source / empty answer / malformed band → safe defaults, no crash.
  C3  the evaluator emits Compress issues only for precis_practice /
      summary_writing with a source; sentence types are unchanged.
  L1  POST /learner-text/launch resolves ONLY a verified+active+globally
      targeted ``metadata.source='learner_text'`` prompt and creates the session
      through the single birth path with no study task (no exam context).
  L2  no such prompt → 409 no_learner_text_prompt, no session created.
  L3  a learner-text prompt is never picked by the planner launch, the subject
      launch, or planner-task generation.
  A1  learner text in a sentence_construction unit gets the style pass; every
      style issue is advisory; routing and evidence match a clean text (SW-a).
"""
from __future__ import annotations

import pytest

pytest.importorskip("fastapi")

from app.api import writing_practice as wp  # noqa: E402
from app.study_os.writing_practice import deterministic as det  # noqa: E402
from app.study_os.writing_practice import evaluation_worker  # noqa: E402
from app.study_os.writing_practice import language_evaluator as lang  # noqa: E402
from app.study_os.writing_practice import learner_text  # noqa: E402
from app.study_os.writing_practice import planner_tasks  # noqa: E402
from app.study_os.writing_practice import subject_launch  # noqa: E402
from tests.study_os import test_writing_evaluation_worker as wk  # noqa: E402
from tests.study_os import test_writing_launch_endpoint as le  # noqa: E402

_LT = "00000000-0000-0000-0000-0000000000b0"  # learner-text prompt (sorts first)
_LT_META = {"source": "learner_text", "external_key": "ewp-sw-3:learner-text:sentence_construction"}


def _words(n: int) -> str:
    return " ".join(["word"] * n)


# --------------------------------------------------------------------------- #
# C1/C2 compress_check                                                         #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("answer_words, expect", [
    (30, None),        # 0.30 exactly: low edge, inclusive
    (40, None),        # 0.40 exactly: high edge, inclusive
    (35, None),
    (29, det.EXPLAIN_TOO_SHORT),
    (41, det.EXPLAIN_TOO_LONG),
])
def test_compress_band_edges(answer_words, expect):
    res = det.compress_check(_words(100), _words(answer_words))
    assert res.band == det.DEFAULT_COMPRESSION_BAND
    assert res.ratio == answer_words / 100
    if expect is None:
        assert res.findings == ()
    else:
        (f,) = res.findings
        assert (f.issue_type, f.severity, f.explanation) == ("word_limit", "advisory", expect)


def test_compress_hard_limit_wins_and_band_is_per_prompt():
    # 35/100 is inside the default band, but over a hard limit of 30.
    (f,) = det.compress_check(_words(100), _words(35), limit=30).findings
    assert f.explanation == det.EXPLAIN_OVER_LIMIT
    # A per-prompt band moves the edges.
    assert det.compress_check(_words(100), _words(50), band=(0.45, 0.55)).findings == ()
    (g,) = det.compress_check(_words(100), _words(35), band=(0.45, 0.55)).findings
    assert g.explanation == det.EXPLAIN_TOO_SHORT


def test_compress_span_quotes_trimmed_answer():
    text = "  " + _words(60) + "\n"
    (f,) = det.compress_check(_words(100), text).findings
    assert text[f.start:f.end] == f.quoted_text == text.strip()


@pytest.mark.parametrize("band", [None, (0.5, 0.2), (0, 0.4), ("x", 1), (0.3,), (0.3, 1.5)])
def test_compress_malformed_band_falls_back(band):
    assert det.normalise_band(band) == det.DEFAULT_COMPRESSION_BAND


def test_compress_no_source_or_empty_answer_is_silent():
    assert det.compress_check(None, _words(10)).findings == ()
    assert det.compress_check("", _words(10)).findings == ()
    assert det.compress_check(_words(100), "   ").findings == ()
    assert det.compress_check(_words(100), "   ").ratio is None


# --------------------------------------------------------------------------- #
# C3 evaluator wiring                                                          #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("etype", ["precis_practice", "summary_writing"])
def test_evaluator_emits_compress_issue_for_precis_types(etype):
    answer = "The " + _words(60) + "."
    result = lang.evaluate_language(answer, exercise_type=etype, source_text=_words(100))
    wl = [i for i in result.issues if i.issue_type == "word_limit"]
    assert len(wl) == 1 and wl[0].severity == "advisory"
    assert wl[0].quoted_text == answer
    assert result.needs_human_review is False
    assert result.evaluator_version == "lang-mock-v4"


def test_evaluator_compress_respects_word_limit_kwarg():
    answer = "The " + _words(34) + "."
    out = lang.evaluate_language(
        answer, exercise_type="precis_practice", source_text=_words(100), word_limit=20)
    assert [i.explanation for i in out.issues if i.issue_type == "word_limit"] == [det.EXPLAIN_OVER_LIMIT]


@pytest.mark.parametrize("etype", ["sentence_construction", "paragraph_writing"])
def test_evaluator_no_compress_for_other_types(etype):
    out = lang.evaluate_language(
        "The " + _words(60) + ".", exercise_type=etype, source_text=_words(100))
    assert not [i for i in out.issues if i.issue_type == "word_limit"]


def test_worker_passes_compress_params(monkeypatch):
    captured = {}

    def _spy(answer_text, **kwargs):
        captured.update(kwargs)
        return lang.LanguageResult(issues=[])

    monkeypatch.setattr(evaluation_worker.lang, "evaluate_language", _spy)
    sb = wk.FakeSupabase({
        "ewp_claim_evaluation_job": wk._claim(exercise_type="precis_practice", max_words=50),
        "ewp_complete_language_evaluation": {"ok": True},
    })
    evaluation_worker.run_worker_pass(sb)
    assert captured["word_limit"] == 50
    assert captured["compression_band"] is None  # default band applies


# --------------------------------------------------------------------------- #
# L1/L2 learner-text launch                                                    #
# --------------------------------------------------------------------------- #
def _lt_prompt(pid=_LT, **over):
    row = le._prompt(pid)
    row["metadata"] = dict(_LT_META)
    row["min_words"], row["max_words"] = 15, 80
    row.update(over)
    return row


def _launch(fs, monkeypatch, exercise_type="sentence_construction"):
    le._patch(monkeypatch, fs)
    return wp.launch_learner_text(
        wp.LearnerTextLaunchRequest(exercise_type=exercise_type), user={"id": le._USER})


def test_learner_text_launch_creates_session_on_global_prompt(monkeypatch):
    fs = le._build(
        prompts=[le._prompt(le._P_LOW), _lt_prompt()],
        targets=[le._target(le._P_LOW, is_global=True), le._target(_LT, is_global=True)],
        created_session={"id": "sess-lt", "status": "active"},
    )
    out = _launch(fs, monkeypatch)
    assert out == {"session_id": "sess-lt", "practice_route": "/app/study/practice/english/sess-lt"}
    (create,) = [c for c in fs.rpc_calls if c[0] == "ewp_create_writing_session"]
    assert create[1]["p_prompt"] == _LT  # the plain prompt is never chosen
    assert create[1]["p_study_task"] is None
    assert create[1]["p_mode"] == "learning"
    assert create[1]["p_unit_count"] == 1


@pytest.mark.parametrize("case", ["none", "pending", "inactive", "scoped_target", "paragraph_type"])
def test_learner_text_launch_409_when_not_launchable(monkeypatch, case):
    prompts, targets, etype = [_lt_prompt()], [le._target(_LT, is_global=True)], "sentence_construction"
    if case == "none":
        prompts = [le._prompt(le._P_LOW)]
        targets = [le._target(le._P_LOW, is_global=True)]
    elif case == "pending":
        prompts = [_lt_prompt(reviewer_status="pending")]
    elif case == "inactive":
        prompts = [_lt_prompt(is_active=False)]
    elif case == "scoped_target":
        targets = [le._target(_LT, exam=le._EXAM)]  # no exam context → denied
    elif case == "paragraph_type":
        prompts = [_lt_prompt(exercise_type="paragraph_writing")]
        etype = "paragraph_writing"
    fs = le._build(prompts=prompts, targets=targets)
    with pytest.raises(wp.HTTPException) as exc:
        _launch(fs, monkeypatch, exercise_type=etype)
    assert exc.value.status_code == 409
    assert exc.value.detail == "no_learner_text_prompt"
    assert not [c for c in fs.rpc_calls if c[0] == "ewp_create_writing_session"]


def test_learner_text_launch_request_never_carries_text():
    assert set(wp.LearnerTextLaunchRequest.model_fields) == {"exercise_type"}


# --------------------------------------------------------------------------- #
# L3 exclusion from planner / subject / task generation                        #
# --------------------------------------------------------------------------- #
def test_planner_launch_never_picks_learner_text_prompt(monkeypatch):
    fs = le._build(
        prompts=[_lt_prompt(), le._prompt(le._P_HIGH)],
        targets=[le._target(_LT, is_global=True), le._target(le._P_HIGH)],
        created_session={"id": "sess-plan", "status": "active"},
    )
    le._patch(monkeypatch, fs)
    wp.launch_writing(le._TASK, user={"id": le._USER})
    (create,) = [c for c in fs.rpc_calls if c[0] == "ewp_create_writing_session"]
    assert create[1]["p_prompt"] == le._P_HIGH


def test_planner_launch_409_when_only_learner_text_exists(monkeypatch):
    fs = le._build(prompts=[_lt_prompt()], targets=[le._target(_LT, is_global=True)])
    le._patch(monkeypatch, fs)
    with pytest.raises(wp.HTTPException) as exc:
        wp.launch_writing(le._TASK, user={"id": le._USER})
    assert exc.value.detail == "no_eligible_prompt"


def test_subject_launch_and_availability_exclude_learner_text():
    fs = le._build(prompts=[_lt_prompt()], targets=[le._target(_LT, is_global=True)])
    assert subject_launch.resolve_launch_prompt_id(
        fs, subject_id=le._SUBJECT, topic_id=None, exam_id=le._EXAM, exam_phase_id=None) is None
    assert subject_launch.available_writing_subject_ids(fs, [le._SUBJECT], exam_id=le._EXAM) == set()


def test_planner_task_generation_excludes_learner_text(monkeypatch):
    # The shared fake has no .limit(); the planner read calls it.
    monkeypatch.setattr(le._Query, "limit", lambda self, _n: self, raising=False)
    fs = le._build(prompts=[_lt_prompt()], targets=[le._target(_LT, is_global=True)])
    assert planner_tasks.resolve_writing_eligible_topic_ids(
        fs, exam_id=le._EXAM, exam_phase_id=None) == set()
    # Control: the same prompt without the learner-text marker IS eligible.
    plain = le._build(prompts=[le._prompt(_LT)], targets=[le._target(_LT, is_global=True)])
    assert planner_tasks.resolve_writing_eligible_topic_ids(
        plain, exam_id=le._EXAM, exam_phase_id=None) == {le._TOPIC}


def test_is_learner_text():
    assert learner_text.is_learner_text({"metadata": {"source": "learner_text"}})
    assert not learner_text.is_learner_text({"metadata": {"source": "import"}})
    assert not learner_text.is_learner_text({"metadata": None})
    assert not learner_text.is_learner_text(None)


# --------------------------------------------------------------------------- #
# A1 style pass on learner text: advisory, routing + evidence unchanged (SW-a) #
# --------------------------------------------------------------------------- #
def test_learner_text_style_issues_advisory_and_no_extra_evidence(monkeypatch):
    clean_text = "Our town needs a library because students lack quiet places to read and revise."
    styled_text = ("In order to grow, our town needs a library because a lot of "
                   "students lack quiet places to read.")
    clean = wk._complete_params(monkeypatch, wk._claim(answer_text=clean_text))
    styled = wk._complete_params(monkeypatch, wk._claim(answer_text=styled_text))
    assert clean["p_issues"] == []
    assert styled["p_issues"]
    assert {i["severity"] for i in styled["p_issues"]} == {"advisory"}
    assert styled["p_needs_human_review"] is False
    # Advisory issues lift no tier and add no evidence: the unit's evidence key
    # is the same as for the clean text (SW-a, migration 343).
    assert styled["p_mastery_idempotency_key"] == clean["p_mastery_idempotency_key"]
