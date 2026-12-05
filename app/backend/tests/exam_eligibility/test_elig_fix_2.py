"""ELIG-FIX-2: the evaluator fails closed on a stream with no qualification rule.

A stream for which no education/qualification rule applies — after the
cycle-wide / common (stream_id NULL) fallback — can never be eligible: the
verdict is ``unknown`` with a fixed reason, in the evaluator, the eligibility
summary and the requirements endpoint alike. No pack changes.
"""
from __future__ import annotations

import pytest

from app.exam_eligibility import cycle_semantics as cs
from app.exam_eligibility import public_rules, requirements
from app.exam_eligibility.evaluator import invalidate_eligibility_rules_cache, summarize_user_eligibility
from tests.exam_eligibility._pack_golden import GOLDEN
from tests.exam_eligibility._pack_harness import USER, load_pack, pack_db, pack_ids, requirements_for
from tests.persona_questions._stub import SBStub

REASON = "This post's qualification isn't checked by Career Copilot yet — see the notification."
PFRDA = "pfrda-grade-a/2026"
SSC = "national-ssc-combined-graduate-level-cgl/2026"


def _summary_stream(pack_id, who, stream_key):
    pack = load_pack(pack_id)
    sb = SBStub({**pack_db(pack), **{k: v for k, v in who.items() if not k.startswith("_")}})
    invalidate_eligibility_rules_cache()
    out = summarize_user_eligibility(sb, USER)
    invalidate_eligibility_rules_cache()
    item = next(x for b in ("eligible", "conditional", "not_eligible", "unknown")
                for x in out[b] if x["slug"] == pack["exam_slug"])
    return next(s for s in item["cycle"]["cycles"][0]["streams"] if s["stream_key"] == stream_key)


def _ctx(pack_id):
    pack = load_pack(pack_id)
    return requirements._Ctx(public_rules.load_verified(SBStub(pack_db(pack)), pack["exam_slug"]))  # noqa: SLF001


def _has_qualification(ctx, stream):
    crules, baseline = ctx.rules_for(stream)
    _semantic, legacy = cs.split_rules(crules, baseline) if crules else ([], baseline)
    return any(r.get("rule_type") in cs.QUALIFICATION_RULE_TYPES for r in legacy)


def test_require_qualification_unit():
    rules = [{"rule_type": "dob_window"}, {"rule_type": "reserved_posts"}]
    for status in ("eligible", "conditional"):
        out = cs.require_qualification({"status": status, "reasons": ["x"], "missing_fields": ["y"]}, rules)
        assert out == {"status": "unknown", "reasons": [REASON], "missing_fields": []}
    # A known failure and an existing unknown stand.
    for status in ("not_eligible", "unknown"):
        assert cs.require_qualification({"status": status, "reasons": ["x"]}, rules)["status"] == status
    # Any education/qualification rule leaves the verdict alone.
    for rt in sorted(cs.QUALIFICATION_RULE_TYPES):
        assert cs.require_qualification({"status": "eligible"}, rules + [{"rule_type": rt}])["status"] == "eligible"


def test_pfrda_actuarial_golden_7_is_unknown_everywhere():
    entry = GOLDEN[PFRDA][7]
    assert entry["stream"] == "actuarial" and entry["expected"] == "unknown"
    out = requirements_for(load_pack(PFRDA), entry["who"], "actuarial")
    assert out["verdict"]["evaluator_status"] == out["verdict"]["status"] == "unknown"
    assert out["verdict"]["reasons"] == [REASON]
    assert out["education"]["qualification_checked"] is False
    st = _summary_stream(PFRDA, entry["who"], "actuarial")
    assert st["status"] == "unknown" and st["reasons"] == [REASON]


def test_ssc_cgl_posts_inherit_the_cycle_wide_qualification():
    ctx = _ctx(SSC)
    assert ctx.streams
    for stream in ctx.streams:
        assert _has_qualification(ctx, stream), stream["stream_key"]
    for n, entry in GOLDEN[SSC].items():
        out = requirements_for(load_pack(SSC), entry["who"], entry["stream"])
        assert REASON not in out["verdict"]["reasons"], n
        assert out["education"]["qualification_checked"] is True


@pytest.mark.parametrize("pack_id", pack_ids())
def test_no_stream_without_a_qualification_rule_is_ever_eligible(pack_id):
    ctx = _ctx(pack_id)
    for n, entry in GOLDEN[pack_id].items():
        stream = next((s for s in ctx.streams if s["stream_key"] == entry["stream"]), None)
        if stream is None:
            continue  # stream-less exams are unchanged
        out = requirements_for(load_pack(pack_id), entry["who"], entry["stream"])
        if not _has_qualification(ctx, stream):
            assert out["verdict"]["status"] not in ("eligible", "conditional"), (pack_id, n)
        else:
            assert REASON not in out["verdict"]["reasons"], (pack_id, n)
