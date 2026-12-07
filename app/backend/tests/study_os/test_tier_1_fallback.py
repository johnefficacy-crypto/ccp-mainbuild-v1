"""TIER-1 — an officer exam's generated mock draws the officer tier first and
fills a short section from the foundation tier (one way: a foundation exam
never draws officer rows).

Pins: the fill is exactly the shortfall and never happens when the same tier
reaches the count; a source-mix policy holds over the combined selection;
fallback questions are flagged ``tier_fallback`` in the frozen snapshot;
readiness and the pattern-pack check report same_tier / other_tier / usable;
foundation exams, untiered rows and untiered exams read exactly as before.
"""
from __future__ import annotations

from app.exam_intelligence.diagnostics import assemble_mock_readiness_report, usable_pool
from app.exam_intelligence.pattern_packs.importer import _pool_split
from app.study_os.generated_mock_attempt import _build_attempt_payload, _load_questions
from app.study_os.mock_blueprint_selection import build_blueprint_with_selection
from tests.persona_questions._stub import SBStub
from tests.study_os.test_authored_body_agnostic_tier import CSAT, S_QA, SEBI, SSC, SSC_SLUG, T_QA, _authored, _opts

PHASE = "ph-tier1"
NEEDS = 20


def _rows(tier: str | None, n: int, prefix: str) -> list[dict]:
    out = []
    for i in range(n):
        r = _authored(f"{prefix}-{i:03d}", T_QA, S_QA, tier)
        r["reviewer_status"] = "published"
        out.append(r)
    return out


def _sb(exam: str, slug: str, bank: list[dict]) -> SBStub:
    return SBStub({
        "exams": [{"id": exam, "slug": slug}],
        "exam_phases": [{"id": PHASE, "exam_id": exam, "phase_name": "Tier 1", "phase_slug": "tier-1",
                         "phase_order": 1, "duration_mins": 60}],
        "exam_phase_sections": [{
            "id": "sec-qa", "exam_phase_id": PHASE, "subject_id": S_QA,
            "section_label": "Quantitative Aptitude", "question_count": NEEDS, "marks": 2 * NEEDS,
            "duration_mins": None, "negative_marking": "-0.50", "difficulty_level": "medium",
            "weightage_percent": 100.0, "sort_order": 0,
        }],
        "subjects": [{"id": S_QA, "slug": "quantitative-aptitude"}],
        "topics": [{"id": T_QA, "subject_id": S_QA, "metadata": {}}],
        "exam_topic_coverage": [{"id": "cov-qa", "exam_id": exam, "exam_phase_id": PHASE,
                                 "section_id": "sec-qa", "reviewer_status": "locked"}],
        "mock_question_bank": [dict(r) for r in bank],
        "mock_question_options": [o for r in bank for o in _opts(r["id"])],
        "mock_question_stimuli": [],
        "mock_question_sources": [],
    })


_ARGS = dict(selectable_statuses=["published"], verified_status="verified",
             min_per_section=NEEDS, min_locked_coverage=1)


def _build(sb: SBStub, exam: str) -> dict:
    return build_blueprint_with_selection(sb, exam_id=exam, exam_phase_id=PHASE, user_id="u", **_ARGS)


def _readiness_section(sb: SBStub, exam: str) -> dict:
    report = assemble_mock_readiness_report(sb, exam_id=exam, exam_phase_id=PHASE, **_ARGS)
    [section] = report["phases"][0]["readiness_verdict"]["sections"]
    return section


def _snapshots(sb: SBStub, payload: dict, exam: str) -> dict[str, dict]:
    questions = _load_questions(sb, payload["question_ids"])
    _, rows, _ = _build_attempt_payload(payload, questions, exam_id=exam, exam_phase_id=PHASE)
    return {r["question_id"]: r["question_snapshot"] for r in rows}


# ── selection ────────────────────────────────────────────────────────────────

def test_officer_exam_short_section_fills_exactly_the_shortfall_from_foundation():
    sb = _sb(SEBI, "sebi-grade-a", _rows("officer", 5, "o") + _rows("foundation", 600, "f"))
    payload = _build(sb, SEBI)
    ids = payload["question_ids"]
    assert payload["outcome"] == "ready"
    assert len(ids) == NEEDS
    assert sorted(i for i in ids if i.startswith("o-")) == [f"o-{i:03d}" for i in range(5)]
    fallback = [i for i in ids if i.startswith("f-")]
    assert len(fallback) == 15
    [sec] = payload["selector_snapshot"]["sections"]
    assert sec["eligible_pool_count"] == 5
    assert sec["other_tier_pool_count"] == 600
    assert sec["tier_fallback_ids"] == fallback
    assert sec["shortfall"] == 0 and "tier_fallback" in sec["relaxed_rungs"]

    snaps = _snapshots(sb, payload, SEBI)
    assert {q for q, s in snaps.items() if s.get("tier_fallback") is True} == set(fallback)
    assert not any("tier_fallback" in snaps[q] for q in ids if q.startswith("o-"))


def test_selection_is_deterministic():
    bank = _rows("officer", 5, "o") + _rows("foundation", 600, "f")
    assert _build(_sb(SEBI, "sebi-grade-a", bank), SEBI)["question_ids"] == \
        _build(_sb(SEBI, "sebi-grade-a", bank), SEBI)["question_ids"]


def test_officer_exam_never_uses_the_other_tier_when_its_own_tier_reaches_the_count():
    sb = _sb(SEBI, "sebi-grade-a", _rows("officer", 25, "o") + _rows("foundation", 600, "f"))
    payload = _build(sb, SEBI)
    assert len(payload["question_ids"]) == NEEDS
    assert all(i.startswith("o-") for i in payload["question_ids"])
    [sec] = payload["selector_snapshot"]["sections"]
    assert sec["tier_fallback_ids"] == []
    assert not any(r["rung"] == "tier_fallback" for r in sec["rungs"])
    assert not any("tier_fallback" in s for s in _snapshots(sb, payload, SEBI).values())


def test_untiered_rows_count_as_same_tier():
    sb = _sb(SEBI, "sebi-grade-a",
             _rows("officer", 5, "o") + _rows(None, 10, "u") + _rows("foundation", 600, "f"))
    payload = _build(sb, SEBI)
    [sec] = payload["selector_snapshot"]["sections"]
    assert sec["eligible_pool_count"] == 15
    assert len(sec["tier_fallback_ids"]) == 5


def _strip_tier_keys(payload: dict) -> dict:
    for sec in payload["selector_snapshot"]["sections"]:
        sec.pop("other_tier_pool_count", None)
        sec.pop("tier_fallback_ids", None)
    return payload


def test_foundation_exam_with_enough_foundation_rows_is_unchanged():
    foundation = _rows("foundation", 600, "f")
    alone = _build(_sb(SSC, SSC_SLUG, foundation), SSC)
    # 300, not 600: SBStub ignores .range(), so a read of >= 1000 rows never
    # ends _fetch_all's paging loop.
    with_officer = _build(_sb(SSC, SSC_SLUG, foundation + _rows("officer", 300, "o")), SSC)
    # the selector snapshot without the other tier carries no tier keys at all
    assert "tier_fallback_ids" not in alone["selector_snapshot"]["sections"][0]
    assert _strip_tier_keys(with_officer)["question_ids"] == alone["question_ids"]
    assert with_officer["selector_snapshot"] == alone["selector_snapshot"]
    assert with_officer["outcome"] == alone["outcome"] == "ready"


def test_foundation_exam_short_section_is_never_filled_from_the_officer_tier():
    sb = _sb(SSC, SSC_SLUG, _rows("foundation", 5, "f") + _rows("officer", 600, "o"))
    payload = _build(sb, SSC)
    assert sorted(payload["question_ids"]) == [f"f-{i:03d}" for i in range(5)]
    assert payload["outcome"] == "thin_bank"
    [sec] = payload["selector_snapshot"]["sections"]
    assert sec["shortfall"] == 15 and "tier_fallback_ids" not in sec
    section = _readiness_section(sb, SSC)
    assert section["verdict"] == "thin_bank" and section["base_pool"] == 5
    assert "other_tier" not in section


def _exam_owned(n: int, prefix: str, kind: str) -> list[dict]:
    rows = _rows(None, n, prefix)
    for r in rows:
        r.update(exam_id=SEBI, source_kind=kind)
    return rows


def _policy(sb: SBStub, **ratios) -> None:
    sb.db["mock_source_mix_policies"] = [
        {"id": f"pol-{kind}", "exam_id": SEBI, "exam_phase_id": None, "subject_id": None, "topic_id": None,
         "source_kind": kind, "target_ratio": 0.5, "minimum_ratio": lo, "maximum_ratio": hi,
         "fallback_policy": fb, "is_active": True}
        for kind, (lo, hi, fb) in ratios.items()
    ]


def test_a_source_mix_maximum_holds_over_the_combined_selection():
    # same tier: 5 officer authored + 5 exam-owned manual; fallback: 600 authored.
    bank = _rows("officer", 5, "o") + _exam_owned(5, "m", "manual") + _rows("foundation", 600, "f")
    sb = _sb(SEBI, "sebi-grade-a", bank)
    _policy(sb, authored=(0.0, 0.5, "relax_to_available"))
    payload = _build(sb, SEBI)
    ids = payload["question_ids"]
    authored = [i for i in ids if not i.startswith("m-")]
    # The cap is int(0.5 * 20) = 10 over the section's 20 seats: 5 officer + 5 fallback.
    assert len(authored) == NEEDS // 2 and len(ids) == 15
    [sec] = payload["selector_snapshot"]["sections"]
    assert sec["tier_fallback_ids"] == [i for i in ids if i.startswith("f-")]
    assert len(sec["tier_fallback_ids"]) == 5
    assert any(r["rung"] == "source_mix_max_constraint" for r in sec["rungs"])


def test_a_blocking_source_mix_minimum_is_judged_on_the_combined_selection():
    # Same tier alone is 8/13 manual (meets 0.5); with the 7 fallback rows the
    # section is 8/20 manual, so the blocking minimum blocks the section.
    bank = _rows("officer", 5, "o") + _exam_owned(8, "m", "manual") + _rows("foundation", 600, "f")
    sb = _sb(SEBI, "sebi-grade-a", bank)
    _policy(sb, manual=(0.5, 1.0, "block"))
    payload = _build(sb, SEBI)
    [sec] = payload["selector_snapshot"]["sections"]
    assert payload["question_ids"] == [] and sec["selected_count"] == 0
    [fallback] = [r for r in sec["rungs"] if r["rung"] == "tier_fallback"]
    assert fallback["status"] == "blocked_min_ratio_unmet"


def test_exam_without_a_tier_is_not_split():
    sb = _sb(CSAT, "upsc-csat", _rows("officer", 5, "o") + _rows("foundation", 600, "f"))
    payload = _build(sb, CSAT)
    [sec] = payload["selector_snapshot"]["sections"]
    assert sec["eligible_pool_count"] == 605
    assert "tier_fallback_ids" not in sec
    assert not any("tier_fallback" in s for s in _snapshots(sb, payload, CSAT).values())
    assert "same_tier" not in _readiness_section(sb, CSAT)


# ── readiness / pattern-pack check ───────────────────────────────────────────

def test_readiness_counts_the_fallback_up_to_the_count():
    sb = _sb(SEBI, "sebi-grade-a", _rows("officer", 5, "o") + _rows("foundation", 600, "f"))
    section = _readiness_section(sb, SEBI)
    assert section["verdict"] == "ready"
    assert (section["same_tier"], section["other_tier"], section["usable"]) == (5, 600, 20)
    assert section["base_pool"] == 20


def test_readiness_is_thin_when_both_tiers_together_are_short():
    sb = _sb(SEBI, "sebi-grade-a", _rows("officer", 5, "o") + _rows("foundation", 6, "f"))
    section = _readiness_section(sb, SEBI)
    assert section["verdict"] == "thin_bank"
    assert (section["same_tier"], section["other_tier"], section["usable"]) == (5, 6, 11)


def test_readiness_without_other_tier_rows_reads_as_before():
    sb = _sb(SSC, SSC_SLUG, _rows("foundation", 600, "f"))
    section = _readiness_section(sb, SSC)
    assert section["base_pool"] == 600
    assert not {"same_tier", "other_tier", "usable"} & set(section)


def test_usable_pool():
    assert usable_pool(5, 600, 20) == 20
    assert usable_pool(25, 600, 20) == 25  # same tier alone: never capped
    assert usable_pool(5, 6, 20) == 11
    assert usable_pool(600, 0, 20) == 600
    assert usable_pool(5, 600, None) == 5


def test_pack_check_pool_split():
    pool = [{"subject_id": "s", "other_tier": True}] * 600 + [{"subject_id": "s"}] * 5
    assert _pool_split(pool, {"s"}, 20, True, True) == {
        "live_pool_size": 20, "live_pool_same_tier": 5, "live_pool_other_tier": 600,
    }
    assert _pool_split(pool, {"s"}, 20, False, True) == {
        "live_pool_size": None, "live_pool_same_tier": None, "live_pool_other_tier": None,
    }
    # no other-tier rows in the exam's pool: the report shape is unchanged
    assert _pool_split([{"subject_id": "s"}] * 5, {"s"}, 20, True, False) == {"live_pool_size": 5}
