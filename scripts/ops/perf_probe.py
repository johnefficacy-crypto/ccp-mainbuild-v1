#!/usr/bin/env python3
"""PERF-1: time the slow learner reads against a deployed API.

Usage (from the repo root)::

    CCP_TEST_LEARNER_TOKEN=... python scripts/ops/perf_probe.py \\
        --api https://ccp-api-demo.onrender.com

Each endpoint is called ``--runs`` times. The first call usually meets cold
caches, the later ones warm; both are printed, with the ``Server-Timing``
numbers (database calls, database ms, total server ms) and the time to first
byte seen from here.

Safety rules, enforced in :class:`Client`:

* read-only: only GET is sent. ``POST .../practice/start`` creates an attempt,
  so it is skipped unless ``--allow-start`` is given;
* the token comes from ``CCP_TEST_LEARNER_TOKEN`` only, is sent only to
  ``--api``, and is never printed. No response body is printed either.

Dependencies: the standard library and ``httpx``.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

TOKEN_ENV = "CCP_TEST_LEARNER_TOKEN"
DEFAULT_API = "http://localhost:8000"

#: Server ms targets from the PERF-1 task; endpoints without one are informational.
TARGET_MS = {
    "roadmap": 600, "topic note": 200, "practice start": 800,
    "subjects": 800, "subject topics": 800, "practice topics": 800,
}


@dataclass
class Sample:
    status: int
    wait_ms: float
    db_count: int | None = None
    db_ms: float | None = None
    total_ms: float | None = None


def parse_server_timing(header: str | None) -> dict[str, float | int | None]:
    """``db;dur=212.4;desc="9 queries", total;dur=238.0`` as numbers."""
    out: dict[str, float | int | None] = {"db_count": None, "db_ms": None, "total_ms": None}
    for part in (header or "").split(","):
        name = part.split(";")[0].strip()
        dur = re.search(r"dur=([\d.]+)", part)
        if name in ("db", "total") and dur:
            out[f"{name}_ms"] = float(dur.group(1))
        count = re.search(r'desc="(\d+) quer', part)
        if name == "db" and count:
            out["db_count"] = int(count.group(1))
    return out


class Client:
    def __init__(self, api: str, token: str, *, allow_start: bool = False, transport=None) -> None:
        url = urlparse(api)
        if url.scheme != "https" and url.hostname not in ("localhost", "127.0.0.1"):
            raise ValueError("--api must be https (or localhost): the token is sent to it")
        self._allow_start = allow_start
        self._http = httpx.Client(
            base_url=api.rstrip("/"), timeout=60, transport=transport,
            headers={"Authorization": f"Bearer {token}", "Accept-Encoding": "gzip"},
        )

    def call(self, method: str, path: str, body: dict | None = None) -> tuple[Sample, object]:
        if method != "GET" and not (self._allow_start and path.endswith("/practice/start")):
            raise PermissionError(f"refusing {method}: the probe is read-only")
        started = time.perf_counter()
        with self._http.stream(method, path, json=body) as res:
            wait = (time.perf_counter() - started) * 1000
            res.read()
            sample = Sample(res.status_code, wait, **parse_server_timing(res.headers.get("server-timing")))
            try:
                return sample, res.json()
            except ValueError:
                return sample, None


def _first(rows: object, key: str) -> str | None:
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and row.get(key):
            return str(row[key])
    return None


def _rows(payload: object, *names: str) -> object:
    if isinstance(payload, dict):
        return next((payload[n] for n in names if isinstance(payload.get(n), list)), [])
    return payload


def _fmt(value: float | int | None) -> str:
    return "-" if value is None else f"{value:.0f}"


def run(client: Client, *, runs: int, exam_id: str | None, allow_start: bool, out=print) -> int:
    """Probe every endpoint; the number of endpoints over target or failing."""
    out(f"{'endpoint':<16} {'status':>6} {'queries':>8} {'db ms':>7} {'server ms':>10} {'wait ms':>8}  target")
    bad = 0

    def probe(name: str, method: str, path: str, body: dict | None = None) -> object:
        nonlocal bad
        payload, last = None, None
        for i in range(runs):
            sample, payload = client.call(method, path, body)
            last = sample
            target = TARGET_MS.get(name)
            out(
                f"{name if i == 0 else '':<16} {sample.status:>6} {_fmt(sample.db_count):>8} "
                f"{_fmt(sample.db_ms):>7} {_fmt(sample.total_ms):>10} {_fmt(sample.wait_ms):>8}  "
                f"{f'<{target}' if target and i == 0 else ''}".rstrip()
            )
        server = last.total_ms if last.total_ms is not None else last.wait_ms
        if last.status >= 400 or (TARGET_MS.get(name) and server > TARGET_MS[name]):
            bad += 1
        return payload

    probe("unread count", "GET", "/api/notifications/me/unread-count")
    subjects = _rows(probe("subjects", "GET", "/api/study/subjects"), "items", "subjects")
    subject_id = _first(subjects, "subject_id")
    topic_id = None
    if subject_id:
        tree = probe("subject topics", "GET", f"/api/study/subjects/{subject_id}/topics")
        probe("practice topics", "GET", f"/api/study/subjects/{subject_id}/practice/topics")
        topic_id = _first(_rows(tree, "topics"), "topic_id")
        exam_id = exam_id or (tree.get("exam_id") if isinstance(tree, dict) else None)
    if exam_id:
        probe("roadmap", "GET", f"/api/study/progress/roadmap?exam_id={exam_id}")
    if topic_id:
        probe("topic note", "GET", f"/api/study/topics/{topic_id}/note")
    probe("journey", "GET", "/api/study/journey")
    if allow_start and subject_id and topic_id:
        probe("practice start", "POST", f"/api/study/subjects/{subject_id}/practice/start",
              {"mode": "topic_pyq", "topic_id": topic_id})
    else:
        out("practice start: skipped (it creates an attempt; pass --allow-start to time it)")
    if not (subject_id and exam_id and topic_id):
        out("some endpoints were skipped: this learner has no target exam with subjects")
    return bad


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Time the slow learner reads (read-only).")
    parser.add_argument("--api", default=DEFAULT_API)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--exam-id", help="roadmap exam; default: the learner's target exam")
    parser.add_argument("--allow-start", action="store_true",
                        help="also time practice start, which CREATES attempts for the test learner")
    args = parser.parse_args(argv)
    token = os.environ.get(TOKEN_ENV, "").strip()
    if not token:
        print(f"{TOKEN_ENV} is not set", file=sys.stderr)
        return 2
    try:
        client = Client(args.api, token, allow_start=args.allow_start)
        bad = run(client, runs=max(1, args.runs), exam_id=args.exam_id, allow_start=args.allow_start)
    except (httpx.HTTPError, ValueError) as exc:
        # The exception's type only: its text could carry request details.
        print(f"probe failed: {type(exc).__name__}", file=sys.stderr)
        return 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
