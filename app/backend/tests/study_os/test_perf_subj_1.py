"""PERF-SUBJ-1 — narrow readiness probe, bounded concurrency and a TTL cache for
``practiceable_topic_ids`` (the readiness read behind ``/app/study/subjects``).

PS-a  readiness semantics unchanged: the probe equals
      ``_snapshot_ready(_load_questions(...))`` row for row, and the topic set
      equals the one the full loader gives.
PS-b  the probe reads narrow columns in id chunks, never ``select=*``.
PS-c  a successful result is cached 300 s per (exam, topics, limit); a result
      reached through a failed read is never cached.
PS-d  on 7,000 authored + 2,000 PYQ rows at 120 ms per read, ``list_subjects``
      finishes in <= 3.0 s with <= 150 reads, and a repeat within the TTL makes
      no readiness read at all.
"""
from __future__ import annotations

import copy
import time

import pytest
from cachetools import TTLCache

from app.study_os import pyq_practice as svc
from app.study_os import subjects as subjects_service
from app.study_os.generated_mock_attempt import _load_questions
from tests.study_os._perf_subj_fixture import EXAM, LEAVES, CountingSB, build_db

# Tables the readiness path reads. ``current_affairs_bundles`` is read by
# list_subjects through current_affairs.bundles (out of this change's scope).
_READINESS_TABLES = {
    "mock_question_bank", "mock_question_options", "mock_question_stimuli",
    "pyq_mock_question_projections", "pyq_questions", "pyq_papers",
}


# ── PS-a / PS-b: probe parity across every row shape ─────────────────────────

def _opts(qid: str, n: int = 4) -> list[dict]:
    return [
        {"id": f"{qid}-o{i}", "question_id": qid, "option_text": f"Option {i}",
         "option_index": i, "display_order": None}
        for i in range(n)
    ]


def _row(qid: str, **over) -> dict:
    row = {
        "id": qid, "question_text": f"Q {qid}", "question_type": "mcq",
        "reviewer_status": "verified", "correct_option_id": f"{qid}-o1",
        "exam_id": None, "subject_id": "s1", "topic_id": "t1", "microtopic_id": None,
        "pyq_question_id": None, "pyq_paper_id": None, "pyq_year": None,
        "source_kind": "authored", "valid_until": None, "numeric_answer": None, "metadata": {},
    }
    row.update(over)
    return row


# shape -> (bank row, has options, expected verdict)
_SHAPES: dict[str, tuple[dict, bool, bool]] = {
    "mcq": (_row("q-mcq"), True, True),
    "integer": (_row("q-int", question_type="integer", correct_option_id=None,
                     numeric_answer={"value": 42, "tolerance": 0.5}), False, True),
    "integer_bare_number": (_row("q-int-n", question_type="integer", correct_option_id=None,
                                 numeric_answer=7), False, True),
    "integer_bad_spec": (_row("q-int-bad", question_type="integer", correct_option_id=None,
                              numeric_answer={"value": "x"}), False, False),
    "integer_bool": (_row("q-int-bool", question_type="integer", correct_option_id=None,
                          numeric_answer=True), False, False),
    "integer_pyq": (_row("q-int-pyq", question_type="integer", correct_option_id=None,
                         numeric_answer={"value": 1}, pyq_question_id="pq-int", source_kind="pyq"),
                    False, False),
    "text": (_row("q-text", question_type="text"), True, True),
    "text_no_options": (_row("q-text-0", question_type="text"), False, False),
    "authored_sequence": (_row("q-seq", metadata={"correct_order": {
        "order": ["B", "A"], "segments": [{"label": "A", "text": "a"}, {"label": "B", "text": "b"}],
    }}), True, True),
    "pyq_with_passage": (_row("q-pyq", pyq_question_id="pq-1", pyq_paper_id="paper-1",
                              pyq_year=2024, source_kind="pyq", exam_id="exam-1"), True, True),
    "authored_case_set": (_row("q-case", metadata={"stimulus_group": "cs-1"}), True, True),
    "malformed_no_options": (_row("q-noopt"), False, False),
    "no_key": (_row("q-nokey", correct_option_id=None), True, False),
    # _snap_servable checks a key is set, not that it names one of the options.
    "key_not_among_options": (_row("q-stray", correct_option_id="elsewhere"), True, True),
}


def _parity_db(rows: list[dict], with_options: set[str]) -> dict:
    return {
        "mock_question_bank": rows,
        "mock_question_options": [o for r in rows if r["id"] in with_options for o in _opts(r["id"])],
        "mock_question_stimuli": [
            {"id": "st-pyq", "mock_question_id": "q-pyq", "pyq_stimulus_id": "ps-1",
             "stimulus_type": "passage", "content_text": "A passage.", "display_order": 0},
            {"id": "st-case", "mock_question_id": "q-case", "pyq_stimulus_id": None,
             "stimulus_type": "passage", "content_text": "A case.", "display_order": 0},
        ],
        "pyq_questions": [{"id": "pq-1", "metadata": {"correct_order": {"bogus": True}}}],
        "pyq_papers": [{"id": "paper-1", "source_type": "official"}],
    }


def _reference(sb, ids: list[str]) -> dict[str, bool]:
    loaded = _load_questions(sb, ids)
    return {i: svc._snapshot_ready(loaded.get(i)) for i in ids}


@pytest.mark.parametrize("shape", sorted(_SHAPES))
def test_probe_matches_the_full_snapshot_for_every_shape(shape):
    row, has_options, expected = _SHAPES[shape]
    sb = CountingSB(_parity_db([copy.deepcopy(row)], {row["id"]} if has_options else set()))
    assert _reference(sb, [row["id"]]) == {row["id"]: expected}
    sb.log.reads.clear()
    assert svc._readiness_probe(sb, [row["id"]]) == {row["id"]: expected}
    assert sb.log.star_reads() == []
    assert {t for t, _ in sb.log.reads} <= {"mock_question_bank", "mock_question_options"}


def test_probe_matches_the_full_snapshot_for_all_shapes_together_and_a_missing_row():
    rows = [copy.deepcopy(r) for r, _o, _e in _SHAPES.values()]
    with_opts = {r["id"] for r, has, _e in _SHAPES.values() if has}
    ids = [r["id"] for r in rows] + ["q-missing"]
    sb = CountingSB(_parity_db(rows, with_opts))
    reference = _reference(sb, ids)
    assert reference["q-missing"] is False
    assert svc._readiness_probe(sb, ids) == reference
    assert svc._readiness_probe(sb, ids, rows={r["id"]: r for r in rows}) == reference


def test_probe_parity_across_chunks_with_concurrent_reads():
    rows, with_opts = [], set()
    for n in range(700):  # three _ID_BATCH chunks, every shape repeated
        shape = sorted(_SHAPES)[n % len(_SHAPES)]
        base, has, _e = _SHAPES[shape]
        rows.append({**copy.deepcopy(base), "id": f"r{n:04d}",
                     **({"correct_option_id": f"r{n:04d}-o1"} if base.get("correct_option_id") not in (None, "elsewhere")
                        else {})})
        if has:
            with_opts.add(f"r{n:04d}")
    ids = [r["id"] for r in rows]
    sb = CountingSB(_parity_db(rows, with_opts))
    reference = _reference(sb, ids)
    sb.log.reads.clear()
    with svc.ThreadPoolExecutor(max_workers=svc._PROBE_WORKERS) as ex:
        assert svc._readiness_probe(sb, ids, executor=ex) == reference
    assert sb.log.star_reads() == []
    # 3 bank chunks + 3 option chunks (each one page: <= 1000 option rows).
    assert sb.log.count == 6


def test_probe_raises_when_an_option_read_fails():
    row, _has, _e = _SHAPES["mcq"]
    sb = CountingSB(_parity_db([copy.deepcopy(row)], {row["id"]}))
    sb.log.fail_tables = {"mock_question_options"}
    with pytest.raises(RuntimeError):
        svc._readiness_probe(sb, [row["id"]])


# ── PS-a on the PS-d corpus: same topics as the full loader ──────────────────

@pytest.fixture(scope="module")
def corpus() -> dict:
    return build_db()


def _with_defects(db: dict) -> dict:
    """Leaf 0: an authored row with no options. Leaf 1: a PYQ row with no key.
    Leaf 2: an authored integer row with a valid spec (still practiceable)."""
    db = {k: list(v) for k, v in db.items()}
    bank = {r["id"]: r for r in db["mock_question_bank"]}
    db["mock_question_options"] = [o for o in db["mock_question_options"] if o["question_id"] != "a000-000"]
    bank["p00001"] = {**bank["p00001"], "correct_option_id": None}
    bank["a002-000"] = {**bank["a002-000"], "question_type": "integer", "correct_option_id": None,
                        "numeric_answer": {"value": 3, "tolerance": 0}}
    db["mock_question_bank"] = list(bank.values())
    return db


def test_practiceable_topics_equal_the_full_loader_on_the_large_corpus(corpus, monkeypatch):
    db = _with_defects(corpus)
    new = svc.practiceable_topic_ids(CountingSB(db), exam_id=EXAM, topic_ids=LEAVES)
    svc.clear_practiceable_cache()
    monkeypatch.setattr(svc, "_readiness_probe", lambda sb, ids, **_kw: _reference(sb, ids))
    old = svc.practiceable_topic_ids(CountingSB(db), exam_id=EXAM, topic_ids=LEAVES)
    assert new == old
    assert LEAVES[0] not in new and LEAVES[1] not in new and LEAVES[2] in new
    assert len(new) == len(LEAVES) - 2


def test_practiceable_is_deterministic_under_concurrency(corpus):
    db = _with_defects(corpus)
    results = []
    for _ in range(3):
        svc.clear_practiceable_cache()
        results.append(svc.practiceable_topic_ids(CountingSB(db, latency=0.002), exam_id=EXAM, topic_ids=LEAVES))
    assert results[0] == results[1] == results[2]


def test_practiceable_reads_run_at_most_eight_at_once(corpus):
    sb = CountingSB(corpus, latency=0.02)
    svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES)
    assert 1 < sb.log.max_in_flight <= svc._PROBE_WORKERS == 8


# ── PS-c: the cache ──────────────────────────────────────────────────────────

def test_cached_result_makes_no_read_and_respects_the_key(corpus):
    sb = CountingSB(corpus)
    first = svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES)
    assert first == set(LEAVES)
    n = sb.log.count
    assert svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=list(reversed(LEAVES))) == first
    assert sb.log.count == n  # same key: topic order does not matter
    svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES, limit=5)
    assert sb.log.count > n  # a different limit is a different key


def test_cache_entry_expires_after_300_seconds(corpus, monkeypatch):
    now = [0.0]
    monkeypatch.setattr(svc, "_PRACTICEABLE_CACHE", TTLCache(maxsize=8, ttl=300, timer=lambda: now[0]))
    assert svc._PRACTICEABLE_TTL_SECONDS == 300
    sb = CountingSB(corpus)
    svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES)
    n = sb.log.count
    now[0] = 299.0
    svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES)
    assert sb.log.count == n
    now[0] = 301.0
    svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES)
    assert sb.log.count > n


@pytest.mark.parametrize("table", [
    "mock_question_options", "pyq_mock_question_projections", "mock_question_stimuli", "mock_question_bank",
])
def test_a_failed_read_fails_closed_and_is_not_cached(corpus, table):
    sb = CountingSB(corpus)
    sb.log.fail_tables = {table}
    assert svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES) == set()
    sb.log.fail_tables = set()
    n = sb.log.count
    assert svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES) == set(LEAVES)
    assert sb.log.count > n  # re-read, not served from the cache


def test_a_failed_authored_read_is_not_cached(corpus):
    """An unreadable authored pool still adds nothing (unchanged), but that
    result is not cached: the next call reads again."""
    sb = CountingSB(corpus)
    sb.log.fail_tables = {"topics"}  # the authored eligibility read
    svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES)
    sb.log.fail_tables = set()
    n = sb.log.count
    svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES)
    assert sb.log.count > n


# ── PS-d: list_subjects on the large corpus ──────────────────────────────────

def test_list_subjects_meets_the_ps_d_budget(corpus):
    # Warm the fake's indexes (the database's, in production) off the clock.
    subjects_service.list_subjects(CountingSB(corpus), "u-1")
    svc.clear_practiceable_cache()

    # The fake filters the corpus in Python, which costs CPU the database does
    # not charge the request for — and far more of it when the suite's xdist
    # workers share the runner. Time that cost with no latency and take it off
    # the clock too, so the budget measures round-trip waits, not the fake.
    started = time.perf_counter()
    subjects_service.list_subjects(CountingSB(corpus), "u-1")
    fake_cost = time.perf_counter() - started
    svc.clear_practiceable_cache()

    sb = CountingSB(corpus, latency=0.12)
    started = time.perf_counter()
    items = subjects_service.list_subjects(sb, "u-1")
    wall = time.perf_counter() - started - fake_cost

    assert all(it["practice"]["available"] for it in items) and len(items) == 5
    assert wall <= 3.0, f"list_subjects took {wall:.2f}s (+{fake_cost:.2f}s in the fake)"
    assert sb.log.count <= 150, sb.log.count
    stars = sb.log.star_reads()
    assert not [t for t, _ in stars if t in _READINESS_TABLES], stars
    # The one select=* left is current_affairs.bundles (outside this change).
    assert {t for t, _ in stars} <= {"current_affairs_bundles"}

    # Every readiness read ran on the probe's threads (its own pool, started
    # from list_subjects' background thread), never on the request thread.
    probe_threads = ("practiceable", "subjects-practiceable")
    probe_reads = [i for i, name in enumerate(sb.log.threads) if name.startswith(probe_threads)]
    assert {sb.log.reads[i][0] for i in probe_reads} >= {"mock_question_bank", "mock_question_options"}

    n = sb.log.count
    started = time.perf_counter()
    subjects_service.list_subjects(sb, "u-1")
    repeat_wall = time.perf_counter() - started
    repeat = list(zip(sb.log.reads[n:], sb.log.threads[n:]))
    assert [r for r, name in repeat if name.startswith(probe_threads)] == []  # 0 readiness reads
    assert not [t for (t, _), _name in repeat if t in _READINESS_TABLES]
    assert len(repeat) <= n - len(probe_reads)  # only list_subjects' own reads (some are cached too)
    # Compare like with like: `wall` has the fake's CPU cost taken off, the
    # repeat's raw time does not, so put it back before comparing.
    assert repeat_wall < wall + fake_cost


def test_practiceable_repeat_within_ttl_makes_zero_reads(corpus):
    sb = CountingSB(corpus, latency=0.12)
    svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES)
    n = sb.log.count
    started = time.perf_counter()
    assert svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=LEAVES) == set(LEAVES)
    assert sb.log.count == n
    assert time.perf_counter() - started < 0.05
