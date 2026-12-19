"""CAT-WAVE1-1 operator script — planning and apply against an in-memory CMS API.

The fake serves the endpoints the script uses: GET /api/health, the paged
subjects/topics lists (with subject_id filtering and a ``total``), and the two
POST creates. It records every write so a test can assert order and absence.
"""
from __future__ import annotations

import copy
import importlib.util
import itertools
import json
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_SCRIPT = _ROOT / "scripts" / "cat_wave1_1.py"
_spec = importlib.util.spec_from_file_location("cat_wave1_1", _SCRIPT)
cw = importlib.util.module_from_spec(_spec)
sys.modules["cat_wave1_1"] = cw
_spec.loader.exec_module(cw)

DATA = _ROOT / "workbench" / "catalogs" / "cat_wave1_1_topics.json"

SUBJ = {"general-intelligence-reasoning": "s-gir", "general-knowledge": "s-gk",
        "english-language": "s-en", "quantitative-aptitude": "s-qa"}
# The census state of 2026-12-12: the locked parents, plus live-only rows the
# brief says must not be recreated.
PARENTS = [
    ("175f9260-6e16-46da-90c9-dde69f08009f", "s-gir", "Non-verbal Reasoning"),
    ("424cc8f1-b96f-4fef-b2db-76128e34c7d0", "s-gk", "General Science"),
    ("05d91fb6-221d-4e09-8477-c3d0f8a50138", "s-gk", "History"),
    ("e8948b78-aa3e-434b-9959-32c047b42be9", "s-gk", "Indian Polity and Constitution"),
    ("66666666-6666-6666-6666-666666666666", "s-en", "Vocabulary"),
    ("67cf777c-c7b2-2f03-13c6-44a679ea490b", "s-en", "Letter and Report Writing"),
    ("1cdce1ef-e454-4354-b62c-c3c8a7a44fb8", "s-qa", "Ratio and Proportion"),
    ("t-grammar", "s-en", "Grammar"),
    ("t-essay", "s-en", "Essay Writing"),
]


class FakeApi:
    def __init__(self, subjects=None, topics=None):
        self.subjects = subjects if subjects is not None else [{"id": v, "slug": k, "name": k} for k, v in SUBJ.items()]
        self.topics = topics if topics is not None else _census_topics()
        self.writes: list[tuple[str, dict]] = []
        self._ids = (f"new-{i}" for i in itertools.count())

    def wake(self, **_):
        return None

    def get(self, path, params=None):
        params = params or {}
        if path == "/api/health":
            return {"status": "ok"}
        if path.endswith("/subjects"):
            rows = self.subjects
        elif path.endswith("/topics"):
            rows = [t for t in self.topics if not params.get("subject_id") or t["subject_id"] == params["subject_id"]]
        else:
            raise AssertionError(f"unexpected GET {path}")
        off, lim = params.get("offset", 0), params.get("limit", 50)
        return {"items": copy.deepcopy(rows[off:off + lim]), "total": len(rows)}

    def offset_pages(self, path, params=None, limit=200):
        return cw.Api.offset_pages(self, path, params, limit)

    def post(self, path, body):
        payload = body["payload"]
        assert len(body["reason"]) >= 8
        row = {**payload, "id": next(self._ids)}
        if path.endswith("/subjects"):
            self.subjects.append(row)
            self.writes.append(("subject", row))
        elif path.endswith("/topics"):
            assert any(s["id"] == payload["subject_id"] for s in self.subjects), "subject must exist first"
            if payload.get("parent_topic_id"):
                assert any(t["id"] == payload["parent_topic_id"] for t in self.topics), "parent must exist first"
            self.topics.append(row)
            self.writes.append((payload["level"], row))
        else:
            raise AssertionError(f"unexpected POST {path}")
        return {"ok": True, "row": row}


def _census_topics():
    rows = [{"id": i, "subject_id": s, "parent_topic_id": None, "name": n, "slug": n.lower().replace(" ", "-"),
             "level": "topic", "is_active": True} for i, s, n in PARENTS]
    rows.append({"id": "m-spelling", "subject_id": "s-en", "parent_topic_id": "t-grammar", "name": "Spelling",
                 "slug": "spelling", "level": "microtopic", "is_active": True})
    return rows


def _plan(api):
    doc = cw.load_data(DATA)
    return doc, cw.build_plan(doc, cw.load_snapshot(api, doc, log=lambda *_: None))


def _run(api, *args):
    return cw.main(["--no-wake", *args], api=api)


# ── the census plan ───────────────────────────────────────────────────────


def test_census_plan_counts():
    _, plan = _plan(FakeApi())
    assert len(plan.creates("subject")) == 1
    statistics = [s for s in plan.creates("topic", "topic") if s.subject_slug == "statistics"]
    others = [s for s in plan.creates("topic", "topic") if s.subject_slug != "statistics"]
    assert len(statistics) == 12
    assert sorted(s.name for s in others) == ["Clerical Aptitude", "Situation Analysis"]
    assert len(plan.creates("topic", "microtopic")) == 21
    assert all(s.action == "create" for s in plan.steps)


def test_data_file_carries_no_exams_key_and_no_excluded_names():
    doc = json.loads(DATA.read_text(encoding="utf-8"))
    assert "exams" not in doc["row_metadata"] and "exams" not in doc["subject_metadata"]
    names = {i["name"].casefold() for i in doc["items"]}
    for excluded in ("spelling", "essay writing", "précis writing", "letter and report writing",
                     "paragraph writing", "comprehension and summary", "non-verbal reasoning", "hindi language",
                     "figural series", "pattern completion", "mirror and water images", "paper folding and punched hole"):
        assert excluded not in names


# ── skips, stops ──────────────────────────────────────────────────────────


def test_existing_topic_skipped_by_name_case_insensitive():
    api = FakeApi()
    api.topics.append({"id": "x-fig", "subject_id": "s-gir", "parent_topic_id": PARENTS[0][0],
                       "name": "FIGURAL  Analogy", "slug": "something-else", "level": "microtopic"})
    api.topics.append({"id": "x-cler", "subject_id": "s-gir", "parent_topic_id": None,
                       "name": "clerical aptitude", "slug": "clerical", "level": "topic"})
    _, plan = _plan(api)
    by_name = {s.name: s for s in plan.steps}
    assert by_name["Figural analogy"].action == "skip" and by_name["Figural analogy"].existing_id == "x-fig"
    assert by_name["Clerical Aptitude"].action == "skip"
    # Children of an existing Clerical Aptitude hang off the live id, not a planned create.
    assert by_name["Indexing"].parent_ref == "x-cler"


def test_existing_topic_skipped_by_slug():
    api = FakeApi()
    doc = cw.load_data(DATA)
    homonyms = next(i for i in doc["items"] if i["name"] == "Homonyms")
    api.topics.append({"id": "x-hom", "subject_id": "s-en", "parent_topic_id": PARENTS[4][0],
                       "name": "Homonyms and homophones", "slug": homonyms["slug"], "level": "microtopic"})
    _, plan = _plan(api)
    assert next(s for s in plan.steps if s.name == "Homonyms").action == "skip"


def test_existing_subject_skipped_and_its_topics_checked():
    api = FakeApi()
    api.subjects.append({"id": "s-stat", "slug": "statistics", "name": "Statistics"})
    api.topics.append({"id": "x-anova", "subject_id": "s-stat", "parent_topic_id": None,
                       "name": "Analysis of Variance", "slug": "anova", "level": "topic"})
    _, plan = _plan(api)
    assert plan.creates("subject") == []
    assert next(s for s in plan.steps if s.name == "Analysis of Variance").action == "skip"
    assert len([s for s in plan.creates("topic", "topic") if s.subject_slug == "statistics"]) == 11


def test_parent_miss_stops():
    api = FakeApi()
    api.topics = [t for t in api.topics if t["name"] != "General Science"]
    with pytest.raises(cw.Stop, match="General Science"):
        _plan(api)
    assert _run(api) == 3 and api.writes == []


def test_parent_id_mismatch_stops():
    api = FakeApi()
    next(t for t in api.topics if t["name"] == "History")["id"] = "some-other-id"
    with pytest.raises(cw.Stop, match="not the expected"):
        _plan(api)


def test_parent_with_wrong_level_or_ambiguous_stops():
    api = FakeApi()
    next(t for t in api.topics if t["name"] == "Vocabulary")["level"] = "microtopic"
    with pytest.raises(cw.Stop, match="another level"):
        _plan(api)
    api = FakeApi()
    api.topics.append({"id": "dup", "subject_id": "s-qa", "parent_topic_id": None,
                       "name": "Ratio and Proportion", "slug": "rp2", "level": "topic"})
    with pytest.raises(cw.Stop, match="ambiguous"):
        _plan(api)


def test_subject_miss_stops():
    api = FakeApi()
    api.subjects = [s for s in api.subjects if s["slug"] != "general-knowledge"]
    with pytest.raises(cw.Stop, match="general-knowledge"):
        _plan(api)


# ── dry run, live, sha ────────────────────────────────────────────────────


def test_dry_run_writes_nothing(capsys):
    api = FakeApi()
    assert _run(api) == 0
    assert api.writes == []
    assert "plan sha:" in capsys.readouterr().out


def test_live_without_sha_refused():
    api = FakeApi()
    assert _run(api, "--live") == 2 and api.writes == []


def test_plan_sha_mismatch_refuses_live():
    api = FakeApi()
    _, plan = _plan(api)
    sha = plan.sha
    # The live catalogue changes between the reviewed dry run and --live.
    api.topics.append({"id": "x-ix", "subject_id": "s-gir", "parent_topic_id": None,
                       "name": "Clerical Aptitude", "slug": "ca", "level": "topic"})
    assert _run(api, "--live", "--plan-sha", sha) == 3
    assert api.writes == []


def test_live_order_subject_then_topics_then_microtopics():
    api = FakeApi()
    _, plan = _plan(api)
    assert _run(api, "--live", "--plan-sha", plan.sha) == 0
    kinds = [k for k, _ in api.writes]
    assert kinds[0] == "subject"
    first_micro = kinds.index("microtopic")
    assert all(k == "topic" for k in kinds[1:first_micro]) and all(k == "microtopic" for k in kinds[first_micro:])
    assert kinds.count("topic") == 14 and kinds.count("microtopic") == 21
    rows = [r for _, r in api.writes]
    clerical = next(r for r in rows if r["name"] == "Clerical Aptitude")
    assert all(r["parent_topic_id"] == clerical["id"] for r in rows
               if r["name"] in {"Word building", "Indexing", "Address matching"})
    stat_id = rows[0]["id"]
    assert all(r["subject_id"] == stat_id and r["parent_topic_id"] is None
               for r in rows if r.get("level") == "topic" and r["name"] in {"Index Numbers", "Sampling Theory"})
    assert all("exams" not in (r.get("metadata") or {}) for r in rows)


def test_rerun_after_live_plans_only_skips():
    api = FakeApi()
    _, plan = _plan(api)
    _run(api, "--live", "--plan-sha", plan.sha)
    n = len(api.writes)
    _, again = _plan(api)
    assert again.creates() == [] and _run(api) == 0 and len(api.writes) == n


# ── CAT-WAVES-1: --data generalisation ────────────────────────────────────

WAVES = _ROOT / "workbench" / "catalogs" / "cat_waves_1_topics.json"


class _ReasonApi(FakeApi):
    def __init__(self):
        super().__init__()
        self.reasons: list[str] = []

    def post(self, path, body):
        self.reasons.append(body["reason"])
        return super().post(path, body)


def test_default_data_keeps_wave1_reason_and_metadata():
    api = _ReasonApi()
    _, plan = _plan(api)
    assert plan.ticket == "CAT-WAVE1-1"
    assert _run(api, "--live", "--plan-sha", plan.sha) == 0
    assert set(api.reasons) == {cw.REASON}
    assert all(r.get("metadata") == {"tier": "official", "ticket": "CAT-WAVE1-1"}
               for k, r in api.writes if k != "subject")


def test_new_subject_outside_the_locked_list_stops(tmp_path):
    doc = json.loads(DATA.read_text(encoding="utf-8"))
    doc["subjects"].append({"slug": "hindi-language", "name": "Hindi", "create_if_missing": True})
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(cw.Stop, match="not a locked new subject"):
        cw.load_data(path)
    doc = json.loads(WAVES.read_text(encoding="utf-8"))
    doc["subjects"].append({"slug": "statistics", "name": "Statistics", "create_if_missing": True})
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(cw.Stop, match="not a locked new subject"):
        cw.load_data(path)


def _waves_api():
    doc = cw.load_data(WAVES)
    existing = {s["slug"] for s in doc["subjects"] if not s.get("create_if_missing")}
    subjects = [{"id": f"s-{slug}", "slug": slug, "name": slug} for slug in sorted(existing)]
    return doc, FakeApi(subjects=subjects, topics=[])


def test_waves_data_file_new_subjects_are_l3_and_every_item_cites_a_source():
    doc = cw.load_data(WAVES)
    assert doc["ticket"] == "CAT-WAVES-1"
    new = {s["slug"] for s in doc["subjects"] if s.get("create_if_missing")}
    assert new <= cw.LOCKED_NEW_SUBJECTS["CAT-WAVES-1"]
    assert all(it.get("source") for it in doc["items"])
    assert "exams" not in doc["row_metadata"] and "exams" not in doc["subject_metadata"]


def test_waves_live_writes_reason_and_source_metadata():
    doc, api = _waves_api()
    plan = cw.build_plan(doc, cw.load_snapshot(api, doc, log=lambda *_: None))
    assert cw.main(["--no-wake", "--data", str(WAVES), "--live", "--plan-sha", plan.sha], api=api) == 0
    rows = [r for k, r in api.writes if k != "subject"]
    assert len(rows) == len(doc["items"])
    assert all(r["metadata"]["ticket"] == "CAT-WAVES-1" and r["metadata"]["source"] for r in rows)
    again = cw.build_plan(doc, cw.load_snapshot(api, doc, log=lambda *_: None))
    assert again.creates() == []
