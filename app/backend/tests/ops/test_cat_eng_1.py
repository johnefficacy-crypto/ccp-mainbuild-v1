"""CAT-ENG-1 — the approved English microtopics, through the CAT-WAVE1-1 operator script.

Data only: ``workbench/catalogs/cat_eng_1_topics.json`` is run with
``scripts/cat_wave1_1.py --data``. The script itself is unchanged, so these
tests pin the data file (the locked 36 rows, their parents, slugs, metadata) and
run it end to end against the same kind of in-memory CMS API as
``test_cat_wave1_1.py``.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import itertools
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_SCRIPT = _ROOT / "scripts" / "cat_wave1_1.py"
# Own module name: test_cat_wave1_1.py registers "cat_wave1_1" for itself.
_spec = importlib.util.spec_from_file_location("cat_wave1_1_for_cat_eng_1", _SCRIPT)
cw = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = cw
_spec.loader.exec_module(cw)

DATA = _ROOT / "workbench" / "catalogs" / "cat_eng_1_topics.json"

GRAMMAR = "c4b8ebe3-3173-4864-9e04-16ab99470c6e"
VOCABULARY = "66666666-6666-6666-6666-666666666666"

# The locked additions of the CAT-ENG-1 brief, after preflight P3 (nothing dropped).
LOCKED = {
    "Grammar": [
        "Kinds of nouns",
        "Gender of nouns",
        "Possessive case",
        "Reflexive and emphatic pronouns",
        "Relative pronouns",
        "Quantifiers (few, little, much, many, some, any)",
        "Demonstratives and distributives",
        "Degrees of comparison",
        "Order and position of adjectives",
        "Transitive and intransitive verbs and principal parts",
        "Modals and auxiliaries",
        "Infinitives",
        "Gerunds and gerund versus infinitive",
        "Conditionals",
        "Subjunctive and wishes",
        "Adjective versus adverb confusion",
        "Inversion after negative adverbials",
        "Coordinating and subordinating conjunctions",
        "Noun, adjective and adverb clauses",
        "Synthesis of sentences",
        "Question tags",
    ],
    "Error Spotting": ["Unidiomatic expressions and Indianisms"],
    "Vocabulary": [
        "Latin and Greek roots",
        "Prefixes",
        "Suffixes and word class",
        "Word families",
        "Words for personality and behaviour",
        "Words for speech and writing style",
        "Words for professions and specialists",
        "Words for actions, attitudes and emotions",
        "Economy, governance and policy vocabulary",
        "Foreign words and phrases in English",
    ],
    "Idioms and Phrases": ["Proverbs"],
    "Sentence Improvement": ["Odd sentence out", "Sentence insertion"],
    "Reading Comprehension": ["Paragraph summary"],
}
PARENT_IDS = {"Grammar": GRAMMAR, "Vocabulary": VOCABULARY}
# Not part of CAT-ENG-1: the legacy duplicates whose merge is CAT-ENG-2.
LEGACY = ("prepositions", "articles", "tense", "subject-verb agreement", "pronoun reference", "modifiers",
          "redundancy")

SUBJECT_ID = "s-en"
# Live English parents (brief, 2026-12-16). Ids are real where the brief gives them.
LIVE_PARENTS = [
    ("t-cloze", "Cloze Test"),
    ("t-error", "Error Spotting"),
    ("t-fill", "Fill in the Blanks"),
    ("t-idioms", "Idioms and Phrases"),
    ("t-rc", "Reading Comprehension"),
    ("t-si", "Sentence Improvement"),
    (VOCABULARY, "Vocabulary"),
    ("t-comm", "Workplace and Interpersonal Communication"),
    (GRAMMAR, "Grammar"),
]


class FakeApi:
    """The CMS endpoints the script uses, in memory; records every write."""

    def __init__(self):
        self.subjects = [{"id": SUBJECT_ID, "slug": "english-language", "name": "English Language"}]
        self.topics = [{"id": i, "subject_id": SUBJECT_ID, "parent_topic_id": None, "name": n,
                        "slug": n.lower().replace(" ", "-"), "level": "topic", "is_active": True}
                       for i, n in LIVE_PARENTS]
        self.topics.append({"id": "m-spelling", "subject_id": SUBJECT_ID, "parent_topic_id": GRAMMAR,
                            "name": "Spelling", "slug": "spelling", "level": "microtopic", "is_active": True})
        self.writes: list[dict] = []
        self.reasons: list[str] = []
        self._ids = (f"new-{i}" for i in itertools.count())

    def wake(self, **_):
        return None

    def get(self, path, params=None):
        params = params or {}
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
        assert path.endswith("/topics"), f"CAT-ENG-1 creates topics only, not {path}"
        payload = body["payload"]
        assert any(t["id"] == payload["parent_topic_id"] for t in self.topics), "parent must exist first"
        row = {**payload, "id": next(self._ids)}
        self.topics.append(row)
        self.writes.append(row)
        self.reasons.append(body["reason"])
        return {"ok": True, "row": row}


def _doc():
    return cw.load_data(DATA)


def _plan(api):
    doc = _doc()
    return doc, cw.build_plan(doc, cw.load_snapshot(api, doc, log=lambda *_: None))


def _run(api, *args):
    return cw.main(["--no-wake", "--data", str(DATA), *args], api=api)


# ── the data file ─────────────────────────────────────────────────────────


def test_data_file_loads_through_the_script_validator():
    doc = _doc()
    assert doc["ticket"] == "CAT-ENG-1"
    assert cw.ticket_of(doc) == "CAT-ENG-1" and cw.reason_of(doc).startswith("CAT-ENG-1: ")
    assert any("CAT-ENG-1" in n and "claude/english-topic-taxonomy.md" in n for n in doc["notes"])


def test_exactly_the_locked_rows_each_on_its_locked_parent():
    items = _doc()["items"]
    assert len(items) == sum(len(v) for v in LOCKED.values()) == 36
    by_parent: dict[str, list[str]] = {}
    for it in items:
        assert it["subject"] == "english-language"
        by_parent.setdefault(it["parent"]["name"], []).append(it["name"])
        assert it["parent"].get("id") == PARENT_IDS.get(it["parent"]["name"])
    assert by_parent == LOCKED
    assert {p: len(n) for p, n in by_parent.items()} == {
        "Grammar": 21, "Error Spotting": 1, "Vocabulary": 10, "Idioms and Phrases": 1,
        "Sentence Improvement": 2, "Reading Comprehension": 1}


def test_slugs_unique_and_follow_the_convention():
    items = _doc()["items"]
    slugs = [it["slug"] for it in items]
    assert len(set(slugs)) == len(slugs)
    for it in items:
        # make_slug(name, "eng"), workbench/corpus/qre/reglib.py.
        kebab = re.sub(r"[^a-z0-9]+", "-", it["name"].lower()).strip("-")
        assert it["slug"] == f"eng-{kebab}-{hashlib.md5(it['name'].encode('utf-8')).hexdigest()[:8]}"
        assert re.fullmatch(r"eng-[a-z0-9]+(?:-[a-z0-9]+)*-[0-9a-f]{8}", it["slug"])


def test_no_record_carries_metadata_exams():
    doc = _doc()
    assert "exams" not in doc["row_metadata"] and "exams" not in doc["subject_metadata"]
    assert doc["row_metadata"] == {"tier": "taxonomy", "ticket": "CAT-ENG-1"}
    for it in doc["items"]:
        assert "exams" not in it and "exams" not in (it.get("metadata") or {})


def test_no_topic_level_row_no_new_subject_and_no_legacy_duplicate():
    doc = _doc()
    assert all(it["level"] == "microtopic" and it["parent"] for it in doc["items"])
    assert not [s for s in doc.get("subjects", []) if s.get("create_if_missing")]
    names = {it["name"].casefold() for it in doc["items"]}
    assert not names & set(LEGACY)


def test_no_slug_collides_with_the_repo_english_list():
    tsv = (_ROOT / "workbench" / "corpus" / "qre" / "lists" / "english-language.tsv").read_text(encoding="utf-8")
    rows = [line.split("\t") for line in tsv.splitlines()[1:] if line]
    existing_slugs = {r[0] for r in rows}
    existing_names = Counter((r[3].casefold(), r[2].casefold()) for r in rows)
    for it in _doc()["items"]:
        assert it["slug"] not in existing_slugs
        assert (it["parent"]["name"].casefold(), it["name"].casefold()) not in existing_names


# ── through the script ────────────────────────────────────────────────────


def test_plan_creates_36_microtopics_under_the_live_parents():
    _, plan = _plan(FakeApi())
    assert plan.ticket == "CAT-ENG-1"
    assert plan.creates("subject") == [] and plan.creates("topic", "topic") == []
    creates = plan.creates("topic", "microtopic")
    assert len(creates) == 36 and all(s.action == "create" for s in plan.steps)
    ids = {n: i for i, n in LIVE_PARENTS}
    assert all(s.parent_ref == ids[s.parent_name] for s in creates)
    assert plan.siblings["english-language › Grammar"] == ["Spelling"]


def test_parent_miss_and_grammar_id_mismatch_stop():
    api = FakeApi()
    api.topics = [t for t in api.topics if t["name"] != "Idioms and Phrases"]
    with pytest.raises(cw.Stop, match="Idioms and Phrases"):
        _plan(api)
    assert _run(api) == 3 and api.writes == []
    api = FakeApi()
    next(t for t in api.topics if t["name"] == "Grammar")["id"] = "some-other-id"
    with pytest.raises(cw.Stop, match="not the expected"):
        _plan(api)


def test_existing_name_under_the_same_parent_is_skipped():
    api = FakeApi()
    api.topics.append({"id": "x-prov", "subject_id": SUBJECT_ID, "parent_topic_id": "t-idioms",
                       "name": "PROVERBS", "slug": "proverbs", "level": "microtopic", "is_active": True})
    _, plan = _plan(api)
    step = next(s for s in plan.steps if s.name == "Proverbs")
    assert step.action == "skip" and step.existing_id == "x-prov"
    assert len(plan.creates()) == 35


def test_dry_run_writes_nothing_and_live_writes_the_locked_rows():
    api = FakeApi()
    assert _run(api) == 0 and api.writes == []
    _, plan = _plan(api)
    assert _run(api, "--live") == 2 and api.writes == []
    assert _run(api, "--live", "--plan-sha", plan.sha) == 0
    assert len(api.writes) == 36
    ids = {n: i for i, n in LIVE_PARENTS}
    written = {(r["parent_topic_id"], r["name"]) for r in api.writes}
    assert written == {(ids[p], n) for p, names in LOCKED.items() for n in names}
    for r in api.writes:
        assert r["subject_id"] == SUBJECT_ID and r["level"] == "microtopic" and r["is_active"] is True
        assert r["metadata"] == {"tier": "taxonomy", "ticket": "CAT-ENG-1"}
    assert set(api.reasons) == {cw.reason_of(_doc())}
    # A re-run plans nothing.
    _, again = _plan(api)
    assert again.creates() == [] and _run(api) == 0 and len(api.writes) == 36
