"""COV-CSAT-1-FIX2 — CMS list reads page deterministically.

Each list orders on a column that is not unique (created_at, phase_order,
exam_priority_score, name, sort_order). PostgreSQL returns tied rows in no
fixed order, so offset pages could overlap and skip rows between requests.
Every list now ends its ORDER BY with ``id``.

The fake below returns tied rows in a fresh random order on every request and
honours the ORDER BY keys it is given. Without the ``id`` tie-breaker, pages
read in two passes differ and overlap; with it, they are identical and
partition the table.
"""
from __future__ import annotations

import random
import uuid
from typing import Any

import pytest
from app.admin import mock_questions
from app.api import admin_exam_intel_cms as cms

N_ROWS = 23     # with limit 5: five pages, the last one short
LIMIT = 5


class _Res:
    def __init__(self, data, count):
        self.data, self.count = data, count


class _Query:
    def __init__(self, rows: list[dict], rng: random.Random):
        self._rows, self._rng = rows, rng
        self._orders: list[tuple[str, bool]] = []
        self._filters: list = []
        self._range: tuple[int, int] | None = None

    def select(self, *_a, **_k):
        return self

    def order(self, col: str, desc: bool = False, **_k):
        self._orders.append((col, desc))
        return self

    def eq(self, col, val):
        self._filters.append(lambda r: r.get(col) == val)
        return self

    def ilike(self, col, pat):
        needle = pat.strip("%").lower()
        self._filters.append(lambda r: needle in str(r.get(col) or "").lower())
        return self

    def range(self, a: int, b: int):
        self._range = (a, b)
        return self

    def execute(self):
        rows = [dict(r) for r in self._rows if all(f(r) for f in self._filters)]
        self._rng.shuffle(rows)                      # ties come back in any order
        for col, desc in reversed(self._orders):     # stable multi-key sort
            rows.sort(key=lambda r: r.get(col), reverse=desc)
        count = len(rows)
        if self._range:
            a, b = self._range
            rows = rows[a:b + 1]
        return _Res(rows, count)


class _Supabase:
    def __init__(self, tables: dict[str, list[dict]], seed: int = 7):
        self._tables, self._rng = tables, random.Random(seed)

    def table(self, name: str):
        return _Query(self._tables[name], self._rng)


def _rows(**tied: Any) -> list[dict]:
    """N_ROWS rows sharing every sort key, distinct only by id."""
    return [{"id": str(uuid.UUID(int=i + 1)), **tied} for i in range(N_ROWS)]


TIED = "2026-12-01T00:00:00+00:00"
EXAM = "5466e62f-0000-0000-0000-000000000001"

CMS_CASES = {
    "exams": ("exams", {"created_at": TIED, "name": "UPSC", "slug": "upsc"},
              lambda limit, offset: cms.list_exams(None, None, None, None, None, None, None, limit, offset, {}, None)),
    "exam-phases": ("exam_phases", {"exam_id": EXAM, "phase_order": 1},
                    lambda limit, offset: cms.list_phases(EXAM, None, limit, offset, {}, None)),
    "exam-phase-sections": ("exam_phase_sections", {"exam_phase_id": "ph", "sort_order": 0},
                            lambda limit, offset: cms.list_exam_phase_sections("ph", None, None, limit, offset, {}, None)),
    "exam-topic-coverage": ("exam_topic_coverage", {"exam_id": EXAM, "exam_priority_score": 0, "reviewer_status": "locked"},
                            lambda limit, offset: cms.list_exam_topic_coverage(EXAM, None, limit, offset, {}, None)),
    "topics": ("topics", {"name": "Same name", "subject_id": "s"},
               lambda limit, offset: cms.list_topics(None, None, None, None, None, limit, offset, {}, None)),
    "subjects": ("subjects", {"name": "Same name"},
                 lambda limit, offset: cms.list_subjects(None, None, None, limit, offset, {}, None)),
}


def _read_all(call) -> list[list[str]]:
    pages, offset = [], 0
    while True:
        page = call(LIMIT, offset)
        ids = [r["id"] for r in page["items"]]
        pages.append(ids)
        assert page["total"] == N_ROWS
        if len(ids) < LIMIT:
            return pages
        offset += LIMIT


def _assert_stable(read) -> None:
    first, second = read(), read()
    assert len(first) >= 3
    assert first == second, "the same page must hold the same rows on every request"
    flat = [i for p in first for i in p]
    assert len(flat) == len(set(flat)) == N_ROWS, "pages must not overlap and must cover every row"
    assert flat == sorted(flat), "ties resolve by id ascending"


@pytest.mark.parametrize("endpoint", sorted(CMS_CASES))
def test_cms_list_pages_are_identical_and_non_overlapping(endpoint, monkeypatch):
    table, tied, call = CMS_CASES[endpoint]
    sb = _Supabase({table: _rows(**tied)})
    monkeypatch.setattr(cms, "get_supabase_admin", lambda: sb)
    _assert_stable(lambda: _read_all(call))


def test_mock_question_list_pages_are_identical_and_non_overlapping():
    sb = _Supabase({"mock_question_bank": _rows(created_at=TIED, exam_id=EXAM)})
    actor = {"id": "admin", "role": "super_admin", "permissions": []}

    def read():
        pages, page = [], 1
        while True:
            res = mock_questions.list_questions(sb, actor, exam_id=EXAM, page=page, page_size=LIMIT)
            ids = [r["id"] for r in res["items"]]
            pages.append(ids)
            if len(ids) < LIMIT:
                return pages
            page += 1

    _assert_stable(read)


def test_fake_reproduces_drift_without_the_tie_breaker():
    """Guard on the fake itself: ordering only on a tied column does drift."""
    sb = _Supabase({"t": _rows(name="x")})

    def read():
        return [[r["id"] for r in sb.table("t").select("*").order("name").range(o, o + LIMIT - 1).execute().data]
                for o in range(0, N_ROWS, LIMIT)]

    flat = [i for p in read() for i in p]
    assert len(set(flat)) < N_ROWS or read() != read()
