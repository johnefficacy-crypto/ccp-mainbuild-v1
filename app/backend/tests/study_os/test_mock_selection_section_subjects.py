"""PATTERN-DATA-1-FIX1 F8: the selector and the readiness depth read the
section → subject mapping (``exam_phase_section_subjects``).

Pins:
  * a section with no mapping rows reads EXACTLY as before the mapping existed
    (golden snapshot of the selector payload and the readiness report, taken
    from the pre-mapping code on the CGL fixture);
  * a two-subject section draws from both subjects, and its eligible pool still
    equals its readiness base pool (selection ≡ readiness);
  * a failed mapping read raises — it never narrows a section to its primary.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.core.errors import DatabaseError
from app.exam_intelligence.diagnostics import assemble_mock_readiness_report, section_subject_ids
from app.study_os.mock_blueprint_selection import build_blueprint_with_selection
from tests.study_os.test_mock_blueprint_selection import (
    EXAM,
    PHASE,
    _THRESHOLDS,
    _by_section,
    _cgl_sb,
    _mcq,
    _stocked_bank,
)

SNAPSHOT = Path(__file__).resolve().parents[1] / "fixtures" / "mock_selection" / "cgl_unmapped_snapshot.json"


def _readiness(sb) -> dict:
    report = assemble_mock_readiness_report(sb, exam_id=EXAM, exam_phase_id=PHASE, **_THRESHOLDS)
    report.pop("generated_at", None)
    return report


def _blueprint(sb) -> dict:
    return build_blueprint_with_selection(sb, exam_id=EXAM, exam_phase_id=PHASE, user_id="u", **_THRESHOLDS)


# MOCK-FIX-1 added these keys (answer mode + resolved marking). They are purely
# additive: the golden snapshot pins everything else byte-for-byte.
_MOCK_FIX_1_KEYS = {
    "answer_mode", "marks_per_question_varies", "marks_per_correct", "marks_per_wrong",
    "marking_reasons", "excluded_descriptive_sections", "section_reasons",
    "negative_marking", "phase_total_marks", "phase_total_questions",
    "phase_negative_marking", "authored_sections_missing_structure",
    # MOCK-SIZE-1, also purely additive on the readiness report: the per-topic
    # depth and the fixed topic / subject test readiness.
    "base_node_depth", "fixed_tests",
    # MOCK-SIZE-1-FIX1 (X3), additive the same way: the per-topic band split.
    "base_node_band_depth",
}


def _strip_mock_fix_1(value, *, inside_structure=False):
    if isinstance(value, dict):
        return {
            k: _strip_mock_fix_1(v, inside_structure=inside_structure or k == "section_structure")
            for k, v in value.items()
            # negative_marking was already on the envelope; strip it only where
            # MOCK-FIX-1 added it (the diagnostics section_structure).
            if not (k in _MOCK_FIX_1_KEYS and (k != "negative_marking" or inside_structure))
        }
    if isinstance(value, list):
        return [_strip_mock_fix_1(v, inside_structure=inside_structure) for v in value]
    return value


def _canonical(value) -> object:
    return _strip_mock_fix_1(json.loads(json.dumps(value, sort_keys=True, default=str)))


def test_unmapped_sections_read_exactly_as_before_the_mapping():
    expected = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    actual = {
        "blueprint_stocked": _blueprint(_cgl_sb(bank=_stocked_bank(35), question_count=25)),
        "blueprint_thin": _blueprint(_cgl_sb(bank=_stocked_bank(10), question_count=25)),
        "readiness_stocked": _readiness(_cgl_sb(bank=_stocked_bank(35), question_count=25)),
        "readiness_thin": _readiness(_cgl_sb(bank=_stocked_bank(10), question_count=25)),
    }
    assert _canonical(actual) == expected
    assert expected["blueprint_stocked"]["outcome"] == "ready"
    # The stripped MOCK-FIX-1 keys are pinned here instead of in the golden file.
    stocked = actual["blueprint_stocked"]
    for sec in stocked["section_snapshot"]:
        assert (sec["answer_mode"], sec["marks_per_question_varies"]) == (None, False)
        assert (sec["marks_per_correct"], sec["marks_per_wrong"], sec["marking_reasons"]) == (2.0, 0.5, [])
    assert stocked["section_reasons"] == []
    env = stocked["structural_envelope"]
    assert env["excluded_descriptive_sections"] == []
    assert env["authored_sections_missing_structure"] == env["sections_missing_structure"] == 0
    for vs in stocked["readiness_snapshot"]["verdict"]["sections"]:
        assert (vs["marks_per_correct"], vs["marks_per_wrong"]) == (2.0, 0.5)
    thin_reasons = {r["section_id"]: r["reasons"] for r in actual["blueprint_thin"]["section_reasons"]}
    assert thin_reasons and all("thin_mcq_pool" in r for r in thin_reasons.values())
    assert expected["blueprint_thin"]["outcome"] == "thin_bank"


def _two_subject_sb():
    # sec-quant draws from quant AND reasoning; quant alone (10) cannot fill 25.
    bank = [_mcq(i, "subj-quant") for i in range(10)]
    bank += [_mcq(100 + i, "subj-reason") for i in range(30)]
    bank += [_mcq(200 + i, "subj-eng") for i in range(35)]
    sb = _cgl_sb(bank=bank, question_count=25)
    sb.db["exam_phase_section_subjects"] = [
        {"section_id": "sec-quant", "subject_id": "subj-reason", "is_primary": False},
        {"section_id": "sec-quant", "subject_id": "subj-quant", "is_primary": True},
    ]
    return sb


def _chosen(payload, section_id) -> list[str]:
    """The section's ids: ``question_ids`` is filled section by section."""
    offset = 0
    for sec in payload["selector_snapshot"]["sections"]:
        if sec["section_id"] == section_id:
            return payload["question_ids"][offset:offset + sec["selected_count"]]
        offset += sec["selected_count"]
    raise AssertionError(section_id)


def test_a_two_subject_section_draws_from_both_subjects():
    sb = _two_subject_sb()
    payload = _blueprint(sb)
    quant = _by_section(payload)["sec-quant"]
    assert quant["eligible_pool_count"] == 40
    assert quant["selected_count"] == 25 and quant["shortfall"] == 0
    subject_of = {row["id"]: row["subject_id"] for row in sb.db["mock_question_bank"]}
    assert {subject_of[q] for q in _chosen(payload, "sec-quant")} == {"subj-quant", "subj-reason"}
    # An unmapped section keeps its own subject only.
    assert _by_section(payload)["sec-eng"]["eligible_pool_count"] == 35
    assert {subject_of[q] for q in _chosen(payload, "sec-eng")} == {"subj-eng"}


def test_a_mapped_section_pool_equals_its_readiness_base_pool():
    sb = _two_subject_sb()
    payload = _blueprint(sb)
    verdict = {s["section_id"]: s for s in _readiness(sb)["phases"][0]["readiness_verdict"]["sections"]}
    for section_id, sec in _by_section(payload).items():
        assert sec["eligible_pool_count"] == verdict[section_id]["base_pool"]
    assert verdict["sec-quant"]["base_pool"] == 40


def test_section_subject_ids_lists_the_primary_first_and_falls_back_to_the_section_subject():
    sb = _two_subject_sb()
    out = section_subject_ids(sb, [{"section_id": "sec-quant", "subject_id": "subj-quant"},
                                   {"section_id": "sec-eng", "subject_id": "subj-eng"}])
    assert out == {"sec-quant": ["subj-quant", "subj-reason"], "sec-eng": ["subj-eng"]}


class _MappingDown:
    """The CGL stub with the mapping table unreadable."""

    def __init__(self, sb):
        self._sb = sb

    def table(self, name):
        if name == "exam_phase_section_subjects":
            raise RuntimeError("relation exam_phase_section_subjects is unavailable")
        return self._sb.table(name)

    def rpc(self, *args, **kwargs):
        return self._sb.rpc(*args, **kwargs)


def test_a_failed_mapping_read_raises_in_the_selector_and_in_readiness():
    sb = _MappingDown(_cgl_sb(bank=_stocked_bank(35), question_count=25))
    with pytest.raises(DatabaseError):
        _blueprint(sb)
    with pytest.raises(DatabaseError):
        _readiness(sb)
