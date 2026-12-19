"""PERF-SUBJ-1 — the PS-d fixture and a read-counting, latency-simulating client.

7,000 authored rows (40 per leaf across 175 leaves) plus 2,000 PYQ rows, each
with four options, behind a fake Supabase client that sleeps ``latency``
seconds on every read and records it. The client honours ``.range()`` on every
read (the shared stub only does with ``count="exact"``), so paginated reads
cost what they cost against PostgREST, trailing empty page included, and caps
every response at ``MAX_ROWS`` as ``db-max-rows`` does.
"""
from __future__ import annotations

import threading
import time
from typing import Any

from tests.persona_questions._stub import SBStub, _Query

EXAM = "e0000000-0000-0000-0000-00000000perf"
EXAM_SLUG = "sebi-grade-a"  # topic-exam key "sebi"
SUBJECTS = [f"s0000000-0000-0000-0000-{i:012d}" for i in range(5)]
LEAVES = [f"t0000000-0000-0000-0000-{i:012d}" for i in range(175)]
AUTHORED_PER_LEAF = 40
PYQ_ROWS = 2000
#: PostgREST ``db-max-rows`` (the Supabase default): no response is longer.
MAX_ROWS = 1000


def _opts(qid: str) -> list[dict]:
    return [
        {"id": f"{qid}-o{i}", "question_id": qid, "option_text": f"Option {i}",
         "option_index": i, "is_correct": i == 1, "display_order": i}
        for i in range(4)
    ]


def build_db() -> dict[str, list[dict]]:
    bank: list[dict] = []
    for li, leaf in enumerate(LEAVES):
        for k in range(AUTHORED_PER_LEAF):
            qid = f"a{li:03d}-{k:03d}"
            bank.append({
                "id": qid, "question_text": f"Authored {qid}", "question_type": "mcq",
                "reviewer_status": "verified", "correct_option_id": f"{qid}-o1",
                "exam_id": None, "subject_id": SUBJECTS[li % 5], "topic_id": leaf,
                "microtopic_id": None, "section_id": None, "pyq_question_id": None,
                "pyq_paper_id": None, "pyq_year": None, "source_kind": "authored",
                "valid_until": None, "numeric_answer": None,
                "metadata": {"rubric_level": "L2"},
            })
    stimuli: list[dict] = []
    for n in range(PYQ_ROWS):
        qid = f"p{n:05d}"
        leaf = LEAVES[n % len(LEAVES)]
        bank.append({
            "id": qid, "question_text": f"PYQ {qid}", "question_type": "mcq",
            "reviewer_status": "verified", "correct_option_id": f"{qid}-o1",
            "exam_id": EXAM, "subject_id": SUBJECTS[(n % len(LEAVES)) % 5], "topic_id": leaf,
            "microtopic_id": None, "section_id": None, "pyq_question_id": f"pq-{qid}",
            "pyq_paper_id": "paper-1", "pyq_year": 2015 + n % 10, "source_kind": "pyq",
            "valid_until": None, "numeric_answer": None, "metadata": {},
        })
        if n % 10 < 2:  # pairs of PYQs sharing a passage
            stimuli.append({
                "id": f"st-{qid}", "mock_question_id": qid, "pyq_stimulus_id": f"ps-{n // 10}",
                "display_order": 0, "stimulus_type": "passage", "content": "passage text",
            })
    return {
        "profiles": [{"id": "u-1", "target_exam": EXAM_SLUG}],
        "exams": [{"id": EXAM, "slug": EXAM_SLUG, "name": "SEBI Grade A",
                   "exam_type": "recruitment", "is_active": True}],
        "exam_topic_coverage": [
            {"id": f"cov-{i}", "exam_id": EXAM, "topic_id": leaf, "exam_priority_score": 50,
             "is_high_yield": False, "confidence_score": 0.8, "reviewer_status": "locked"}
            for i, leaf in enumerate(LEAVES)
        ],
        "topics": [
            {"id": leaf, "name": f"Leaf {i}", "slug": f"leaf-{i}", "subject_id": SUBJECTS[i % 5],
             "is_active": True, "metadata": {"exams": ["sebi"]}}
            for i, leaf in enumerate(LEAVES)
        ],
        "subjects": [
            {"id": s, "slug": f"subject-{i}", "name": f"Subject {i}", "subject_group": "general",
             "is_active": True}
            for i, s in enumerate(SUBJECTS)
        ],
        "user_topic_mastery": [],
        "mock_question_bank": bank,
        "mock_question_options": [o for q in bank for o in _opts(q["id"])],
        "mock_question_stimuli": stimuli,
        "pyq_mock_question_projections": [
            {"id": f"proj-{q['id']}", "mock_question_id": q["id"], "sync_status": "active"}
            for q in bank if q.get("pyq_question_id")
        ],
        "pyq_questions": [],
        "pyq_papers": [{"id": "paper-1", "source_type": "official"}],
    }


_INDEX_LOCK = threading.Lock()
_INDEXES: dict[tuple, dict] = {}
_INDEX_OWNERS: list[list[dict]] = []


class ReadLog:
    """Thread-safe read counter shared by every query of one client."""

    def __init__(self, latency: float) -> None:
        self.latency = latency
        self.lock = threading.Lock()
        self.reads: list[tuple[str, str]] = []  # (table, select)
        self.threads: list[str] = []  # the thread each read ran on, by index
        self.in_flight = 0
        self.max_in_flight = 0
        self.fail_tables: set[str] = set()

    def record(self, table: str, select: str) -> None:
        with self.lock:
            self.reads.append((table, select))
            self.threads.append(threading.current_thread().name)
            if self.fail_tables and table in self.fail_tables:
                raise RuntimeError(f"simulated read failure: {table}")
            self.in_flight += 1
            self.max_in_flight = max(self.max_in_flight, self.in_flight)
        try:
            if self.latency:
                time.sleep(self.latency)
        finally:
            with self.lock:
                self.in_flight -= 1

    def index(self, table: str, col: str, rows: list[dict]) -> dict[Any, list[tuple[int, dict]]]:
        """``value -> [(position, row)]`` for ``col``; built once per row list
        and shared by every client over the same corpus (an index the
        database already has, not work done per request)."""
        key = (table, col, id(rows), len(rows))
        with _INDEX_LOCK:
            built = _INDEXES.get(key)
            if built is None:
                built = {}
                for pos, r in enumerate(rows):
                    v = r.get(col)
                    try:
                        built.setdefault(v, []).append((pos, r))
                    except TypeError:
                        continue
                _INDEXES[key] = built
                _INDEX_OWNERS.append(rows)  # keeps id(rows) from being reused
            return built

    @property
    def count(self) -> int:
        with self.lock:
            return len(self.reads)

    def star_reads(self) -> list[tuple[str, str]]:
        with self.lock:
            return [r for r in self.reads if r[1].replace(" ", "") == "*"]


class _CountingQuery(_Query):
    def __init__(self, name, db, log: ReadLog):
        super().__init__(name, db)
        self._log = log
        self._select_cols = ""
        self._is_read = False

    def select(self, *args, count=None, **kwargs):
        self._select_cols = args[0] if args and isinstance(args[0], str) else "*"
        self._is_read = True
        return super().select(*args, count=count, **kwargs)

    def execute(self):
        is_read = self._is_read and self._pending_insert is None and self._pending_update is None \
            and self._pending_upsert is None
        if not is_read:
            return super().execute()
        self._log.record(self.name, self._select_cols)
        self._narrow_by_index()
        # Honour .range() like PostgREST does, whatever the count mode, and cap
        # every response at db-max-rows: an unpaged read past it is truncated.
        window = self._range
        self._range = None
        out = super().execute()
        if isinstance(out.data, list):
            if window is not None:
                out.data = out.data[window[0]: window[1] + 1]
            out.data = out.data[:MAX_ROWS]
        return out

    def _narrow_by_index(self) -> None:
        """Scan only the rows the most selective indexed filter can match (an
        ``in`` / ``eq`` filter, or an OR of ``in`` lists), as the database's
        indexes would, so the fake's own CPU time stays out of the timing."""
        rows = self.db.get(self.name) or []
        best: list[tuple[int, dict]] | None = None
        for col, op, vals in self.filters:
            hits: list[tuple[int, dict]] | None = None
            if op in ("in", "eq") and "->" not in col and "." not in col:
                index = self._log.index(self.name, col, rows)
                wanted = dict.fromkeys(vals) if op == "in" else [vals]
                hits = [h for v in wanted for h in _hits(index, v)]
            elif op == "or" and vals and all(len(c) == 3 and c[1] == "in" for c in vals):
                seen: dict[int, dict] = {}
                for c_col, _op, raw in vals:
                    index = self._log.index(self.name, c_col, rows)
                    for v in _Query._in_values(raw):
                        for pos, r in _hits(index, v):
                            seen[pos] = r
                hits = list(seen.items())
            if hits is not None and (best is None or len(hits) < len(best)):
                best = hits
        if best is not None:
            self.db = {**self.db, self.name: [r for _pos, r in sorted(best, key=lambda h: h[0])]}


def _hits(index: dict, value: Any) -> list[tuple[int, dict]]:
    try:
        return index.get(value, [])
    except TypeError:
        return []


class CountingSB(SBStub):
    def __init__(self, db: dict[str, list[dict]], *, latency: float = 0.0) -> None:
        super().__init__(db)
        self.log = ReadLog(latency)

    def table(self, name: str):
        return _CountingQuery(name, self.db, self.log)

    def rpc(self, name: str, params: dict[str, Any] | None = None):
        self.log.record(f"rpc:{name}", "")
        return super().rpc(name, params)
