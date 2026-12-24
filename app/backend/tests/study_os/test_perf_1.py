"""PERF-1: query budgets, cache rules, response stability, Server-Timing, CORS."""
from __future__ import annotations

import importlib.util
import threading
import time
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core import request_timing
from app.study_os import learner_cache
from tests.study_os import _perf1_snapshot as snapshot
from tests.study_os import _perf_subj_fixture as fixture
from tests.study_os import test_syl1_roadmap as syl


# ─── learner_cache ───────────────────────────────────────────────────────────


def test_user_cache_serves_and_drops_on_invalidate():
    sb, calls = object(), []

    def load():
        calls.append(1)
        return len(calls), True

    assert [learner_cache.user_value("u", "k", sb, load) for _ in range(2)] == [1, 1]
    learner_cache.invalidate_user("other")
    assert learner_cache.user_value("u", "k", sb, load) == 1
    learner_cache.invalidate_user("u")
    assert learner_cache.user_value("u", "k", sb, load) == 2


def test_unhealthy_load_and_exception_are_not_cached():
    sb, calls = object(), []

    def degraded():
        calls.append(1)
        return "partial", False

    learner_cache.exam_value("e", "k", sb, degraded)
    learner_cache.exam_value("e", "k", sb, degraded)
    assert len(calls) == 2

    def boom():
        raise RuntimeError("read failed")

    with pytest.raises(RuntimeError):
        learner_cache.exam_value("e", "x", sb, boom)
    assert learner_cache.exam_value("e", "x", sb, lambda: ("ok", True)) == "ok"


def test_a_write_during_a_load_is_never_hidden_by_it():
    """The load read before the write; storing it would hide the write for 60 s."""
    sb = object()

    def load():
        learner_cache.invalidate_user("u")  # the write lands mid-load
        return "stale", True

    assert learner_cache.user_value("u", "k", sb, load) == "stale"
    assert learner_cache.user_value("u", "k", sb, lambda: ("fresh", True)) == "fresh"


def test_concurrent_misses_share_one_load():
    sb, calls, out = object(), [], []

    def load():
        calls.append(1)
        time.sleep(0.05)
        return "v", True

    threads = [
        threading.Thread(target=lambda: out.append(learner_cache.user_value("u", "k", sb, load)))
        for _ in range(6)
    ]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert out == ["v"] * 6 and len(calls) == 1


def test_run_reads_keeps_order_and_raises_the_first_failure():
    assert learner_cache.run_reads(lambda: 1, lambda: 2, lambda: 3) == [1, 2, 3]

    def fail(msg):
        raise ValueError(msg)

    with pytest.raises(ValueError, match="first"):
        learner_cache.run_reads(lambda: 0, lambda: fail("first"), lambda: fail("second"))


# ─── Server-Timing ───────────────────────────────────────────────────────────


def _timed_app() -> TestClient:
    app = FastAPI()
    app.add_middleware(request_timing.ServerTimingMiddleware)

    def _reads():
        def read():
            with request_timing.TimedCall():
                time.sleep(0.02)

        learner_cache.run_reads(read, read, read)
        return {}

    app.add_api_route("/api/study/journey", _reads)
    app.add_api_route("/api/other", _reads)
    return TestClient(app)


def test_server_timing_counts_calls_made_in_worker_threads(monkeypatch):
    monkeypatch.delenv("SERVER_TIMING", raising=False)
    header = _timed_app().get("/api/study/journey").headers["server-timing"]
    probe = _probe_module().parse_server_timing(header)
    assert probe["db_count"] == 3
    # Overlapping calls are not summed: db time never exceeds the total.
    assert 15 < probe["db_ms"] <= probe["total_ms"]


def test_server_timing_only_on_listed_paths_and_can_be_turned_off(monkeypatch):
    client = _timed_app()
    assert "server-timing" not in client.get("/api/other").headers
    monkeypatch.setenv("SERVER_TIMING", "0")
    assert "server-timing" not in client.get("/api/study/journey").headers


def test_the_supabase_client_counts_its_calls():
    from app.db.supabase_client import _TimedClient

    stats = request_timing.DbStats()
    token = request_timing._stats.set(stats)
    try:
        with _TimedClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=[]))) as c:
            c.get("http://db/rest/v1/topics")
            c.post("http://db/rest/v1/rpc/x")
    finally:
        request_timing._stats.reset(token)
    assert stats.count == 2


def test_cors_preflight_is_cached_for_two_hours():
    import server

    cors = next(m for m in server.app.user_middleware if m.cls.__name__ == "CORSMiddleware")
    assert cors.kwargs["max_age"] == 7200


# ─── perf_probe.py ───────────────────────────────────────────────────────────


def _probe_module():
    import sys

    path = Path(__file__).resolve().parents[4] / "scripts" / "ops" / "perf_probe.py"
    spec = importlib.util.spec_from_file_location("perf_probe", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["perf_probe"] = module
    spec.loader.exec_module(module)
    return module


def test_probe_is_read_only_and_never_prints_the_token():
    probe, sent, lines = _probe_module(), [], []

    def answer(request):
        sent.append(request.method)
        body = {
            "/api/study/subjects": {"items": [{"subject_id": "s1"}]},
            "/api/study/subjects/s1/topics": {"exam_id": "e1", "topics": [{"topic_id": "t1"}]},
        }.get(request.url.path, {})
        return httpx.Response(200, json=body, headers={"Server-Timing": 'db;dur=5;desc="2 queries", total;dur=9'})

    client = probe.Client("https://api.test", "SECRET-TOKEN", transport=httpx.MockTransport(answer))
    assert probe.run(client, runs=1, exam_id=None, allow_start=False, out=lines.append) == 0
    text = "\n".join(lines)
    assert set(sent) == {"GET"}
    assert "roadmap" in text and "topic note" in text and "practice start: skipped" in text
    assert "SECRET-TOKEN" not in text
    with pytest.raises(PermissionError):
        client.call("POST", "/api/study/subjects/s1/practice/start", {})
    with pytest.raises(ValueError):
        probe.Client("http://api.test", "SECRET-TOKEN")


# ─── responses and query budgets ─────────────────────────────────────────────


def test_responses_are_byte_identical_to_before_perf_1():
    """Key order included. The file was recorded from the pre-PERF-1 code."""
    assert snapshot.dump(snapshot.record()) == snapshot.GOLDEN.read_text(encoding="utf-8")


def test_a_warm_cache_answers_the_same():
    sb = syl.SBStub(snapshot.seed())
    client = syl._client(sb)
    for url in snapshot.REQUESTS.values():
        first, second = client.get(url).json(), client.get(url).json()
        first.pop("generated_at", None), second.pop("generated_at", None)
        assert first == second


def _counted(url: str) -> tuple[fixture.CountingSB, int, int]:
    """``(client, cold reads, warm reads)`` for one learner GET."""
    sb = fixture.CountingSB(snapshot.seed())
    client = syl._client(sb)
    assert client.get(url).status_code == 200
    cold = sb.log.count
    assert client.get(url).status_code == 200
    return sb, cold, sb.log.count - cold


@pytest.mark.parametrize(
    ("name", "cold_max", "warm_max"),
    [("roadmap", 19, 2), ("note_micro", 32, 4), ("subjects", 21, 9), ("subject_topics", 14, 4)],
)
def test_query_budget(name, cold_max, warm_max):
    """Budgets on a small exam: nothing may read once per topic, and a repeat
    within the cache window reads only what must be live."""
    _sb, cold, warm = _counted(snapshot.REQUESTS[name])
    assert cold <= cold_max and warm <= warm_max, (cold, warm)


def test_self_mark_shows_on_the_next_roadmap_read():
    """Invalidation, not expiry: the write drops the cached evidence."""
    sb = syl.SBStub(snapshot.seed())
    client = syl._client(sb)
    url = snapshot.REQUESTS["roadmap"]
    marked = lambda: syl._nodes(client.get(url).json())[syl.C]["self_marked"]  # noqa: E731
    assert marked() is False
    assert client.put(f"/api/study/roadmap/topics/{syl.C}/self-mark").status_code < 300
    assert marked() is True
    assert client.delete(f"/api/study/roadmap/topics/{syl.C}/self-mark").status_code < 300
    assert marked() is False


def test_mastery_write_drops_the_learners_evidence(monkeypatch):
    from decimal import Decimal
    from types import SimpleNamespace

    from app.study_os.mastery_writer import MasteryWriter

    dropped: list[str] = []
    monkeypatch.setattr(learner_cache, "invalidate_user", dropped.append)

    class _Rpc:
        def rpc(self, *_a, **_k):
            return SimpleNamespace(execute=lambda: SimpleNamespace(data=[{"applied": True}]))

    delta = SimpleNamespace(user_id="u-1", topic_id="t", capped_delta=Decimal("0.05"))
    writer = MasteryWriter(_Rpc(), "live")
    writer._apply_mastery("a1", [delta])
    writer._apply_review_mastery("m1", [delta])
    assert dropped == ["u-1", "u-1"]


def test_failed_evidence_read_is_a_503_and_is_not_cached():
    sb = fixture.CountingSB(snapshot.seed())
    client = syl._client(sb)
    url = snapshot.REQUESTS["roadmap"]
    sb.log.fail_tables = {"user_topic_mastery"}
    assert client.get(url).status_code == 503
    sb.log.fail_tables = set()
    assert client.get(url).status_code == 200


def test_admin_coverage_write_drops_the_exam_structure():
    from app.study_os.mission_control import invalidate_per_exam_intelligence

    sb = syl.SBStub(snapshot.seed())
    client = syl._client(sb)
    url = snapshot.REQUESTS["roadmap"]
    assert syl.M2 in syl._nodes(client.get(url).json())
    next(c for c in sb.db["exam_topic_coverage"] if c["topic_id"] == syl.M2)["reviewer_status"] = "reviewed"
    invalidate_per_exam_intelligence()
    assert syl.M2 not in syl._nodes(client.get(url).json())
