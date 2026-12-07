"""ELIG-TEST-1 F1 — an OBC creamy-layer aspirant is evaluated as General.

``aspirant_reservations.sub_category = 'creamy_layer'`` (the OBC sub-category
since migration 324) now reaches the category the rules are applied for:
no OBC age relaxation, marks, attempts or posts. The profile still shows the
category the aspirant entered, and the per-category ``cases`` still show the
OBC (non-creamy) requirement.
"""
from __future__ import annotations

import pytest

from app.exam_eligibility import cycle_semantics as cs
from app.exam_eligibility import evaluator as ev
from tests.exam_eligibility._pack_harness import ed, load_pack, person, requirements_for

GRAD = "graduation"
RBI = "rbi-grade-b/2026"


@pytest.mark.parametrize("category,sub,expected", [
    ("obc", "creamy_layer", "general"),
    ("OBC", "Creamy_Layer", "general"),
    ("obc", "ncl", "obc"),
    ("obc", None, "obc"),
    ("general", "creamy_layer", "general"),
    ("sc", "creamy_layer", "sc"),
])
def test_user_category_and_scopes(category, sub, expected):
    profile = {"category": category, "sub_category": sub}
    assert cs.user_category(profile) == expected
    assert cs.claimed_category(profile) == ("obc" if category.lower() == "obc" else category)
    scopes = ev._user_scopes(profile)  # noqa: SLF001
    assert expected in scopes
    if expected == "general":
        assert "obc" not in scopes


def test_state_scheme_category_is_untouched():
    profile = {"category": "obc", "sub_category": "creamy_layer", "_scheme_category": "sebc"}
    assert cs.user_category(profile) == "sebc"


def _creamy(dob: str, *, pwbd: bool = False, sub: str = "creamy_layer"):
    return person("obc", dob, ed(GRAD, "B.Com", pct=65), pwbd=pwbd,
                  reservations={"sub_category": sub, **({"pwbd_disability_type": "HH"} if pwbd else {})},
                  attempts=0)


def test_rbi_creamy_layer_gets_the_general_age_limit_and_attempts():
    pack = load_pack(RBI)
    # Born 1990: past 30 + 5, so the unchecked retrenched-employee relaxation
    # cannot make it conditional (ELIG-FIX-3).
    out = requirements_for(pack, _creamy("1990-01-01"), "general")
    age = out["age"]
    assert age["relaxation_years"] == 0
    assert age["born_on_or_after"] == age["window"]["born_on_or_after"] == "1996-04-02"
    refused = [a for a in age["not_applied"] if a["label"] == "OBC"]
    assert refused and "creamy layer" in refused[0]["reason"]
    assert out["verdict"]["status"] == "not_eligible"
    assert any("creamy layer" in r for r in out["verdict"]["reasons"])
    # RBI: OBC is exempt from the attempts limit; the creamy layer is not.
    assert out["attempts"]["unlimited"] is False and out["attempts"]["limit"] == 6
    # The profile shows what was entered; the OBC case shows the OBC requirement.
    assert out["inputs"]["category"] == "obc"
    obc_case = next(c for c in out["cases"] if c["category"] == "obc" and not c["pwbd"])
    assert obc_case["age"]["relaxation_years"] == 3


def test_rbi_ncl_keeps_the_obc_relaxation():
    out = requirements_for(load_pack(RBI), _creamy("1994-01-01", sub="ncl"), "general")
    assert out["age"]["relaxation_years"] == 3
    assert out["verdict"]["status"] == "eligible"


def test_creamy_layer_pwbd_gets_the_general_pwbd_total():
    out = requirements_for(load_pack("upsc-cse/2026"), _creamy("1990-01-01", pwbd=True))
    assert out["age"]["relaxation_years"] == 10
