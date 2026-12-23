"""Golden snapshot of every verdict the seven core packs give today
(ELIG-SCHEMA-2): each report profile, both an open and a completed governing
cycle, through the summary, the requirements view (every stream) and the
public rules route (each as SHA-256 of their canonical JSON).
``tests/fixtures/elig_schema_2_golden.json`` was captured
before ELIG-SCHEMA-2 changed the engine; ``test_elig_schema_2_golden.py``
recomputes it and requires byte-identical output.

Regenerate only on purpose: ``python -m tests.exam_eligibility._golden_snapshot``.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any
from unittest import mock

from app.exam_eligibility import public_rules
from app.exam_eligibility.evaluator import invalidate_eligibility_rules_cache, summarize_user_eligibility
from tests.exam_eligibility._pack_golden import CORE_PACKS, GOLDEN
from tests.exam_eligibility._pack_harness import USER, load_pack, pack_db, requirements_for
from tests.persona_questions._stub import SBStub

SNAPSHOT = Path(__file__).resolve().parents[1] / "fixtures" / "elig_schema_2_golden.json"
#: Pinned so "today" never moves a verdict between capture and replay.
TODAY = date(2026, 12, 5)


def _canonical(value: Any) -> Any:
    return json.loads(json.dumps(value, sort_keys=True, default=str))


def _digest(value: Any) -> str:
    """SHA-256 of the canonical JSON: the full payloads are ~100 kB each."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _requirements(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """The requirements view without the two display fields ELIG-FIX-5 added to
    ``posts`` after the capture; every captured field is still compared."""
    out = requirements_for(*args, **kwargs)
    for added in ("rows", "add_field"):
        if out["posts"]:
            del out["posts"][added]
    return out


def compute() -> dict[str, Any]:
    out: dict[str, Any] = {}
    with mock.patch("app.exam_eligibility.evaluator.date") as fake_date:
        fake_date.today.return_value = TODAY
        fake_date.side_effect = lambda *a, **k: date(*a, **k)
        fake_date.fromisoformat = date.fromisoformat
        for pack_id in sorted(CORE_PACKS):
            pack = load_pack(pack_id)
            keys = [s["stream_key"] for s in pack["streams"]] or [None]
            for n in sorted(GOLDEN[pack_id]):
                who = GOLDEN[pack_id][n]["who"]
                for status in ("open", "completed"):
                    invalidate_eligibility_rules_cache()
                    db = {**pack_db(pack, cycle_status=status),
                          **{k: v for k, v in who.items() if not k.startswith("_")}}
                    summary = summarize_user_eligibility(SBStub(db), USER)
                    summary.pop("evaluated_at", None)
                    reqs = {str(k): _digest(_requirements(pack, who, k, cycle_status=status))
                            for k in keys}
                    out[f"{pack_id}#{n}@{status}"] = {"summary": _digest(summary), "requirements": reqs}
            for status in ("open", "completed"):
                invalidate_eligibility_rules_cache()
                rules = public_rules.public_eligibility_rules(
                    SBStub(pack_db(pack, cycle_status=status)), pack["exam_slug"])
                out[f"{pack_id}#public@{status}"] = _digest(rules)
    invalidate_eligibility_rules_cache()
    return out


if __name__ == "__main__":
    SNAPSHOT.write_text(json.dumps(compute(), sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print("wrote", SNAPSHOT)
