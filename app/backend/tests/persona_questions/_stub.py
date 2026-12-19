"""Tiny in-memory Supabase stub shared across persona_questions tests."""
from __future__ import annotations

import functools
import uuid
from typing import Any


class _Exec:
    def __init__(self, data, count=None):
        self.data = data
        #: Mirrors PostgREST's exact-count header. ``None`` unless the caller
        #: passed ``count="exact"`` to ``.select()``; then it is the number of
        #: rows matching the filters, before limit/range.
        self.count = count


class _NotProxy:
    """Proxy returned by ``_Query.not_`` to negate the next chained filter."""

    def __init__(self, query: "_Query"):
        self._query = query

    def in_(self, key, vals):
        self._query.filters.append((key, "not_in", list(vals)))
        return self._query

    def is_(self, key, val):
        self._query.filters.append((key, "not_is", val))
        return self._query


class _Query:
    def __init__(self, name, db):
        self.name = name
        self.db = db
        self.filters: list[tuple[str, str, Any]] = []
        self._order_key: str | None = None
        self._desc = False
        self._limit: int | None = None
        self._pending_insert: Any = None
        self._pending_update: dict[str, Any] | None = None
        self._pending_upsert: Any = None
        self._on_conflict: list[str] | None = None
        self._ignore_duplicates = False
        self._single = False  # q.maybe_single() collapses execute() to one row / None
        self._count: str | None = None  # select(count="exact") → _Exec.count
        self._range: tuple[int, int] | None = None  # inclusive .range() window
        self.not_: Any = _NotProxy(self)  # q.not_.in_(...) negates the next filter

    def select(self, *args, count=None, **kwargs):
        self._count = count
        self._embeds = self._parse_embeds(args[0] if args and isinstance(args[0], str) else "")
        return self

    @staticmethod
    def _parse_embeds(columns: str) -> list[tuple[str, str, bool]]:
        """Many-to-one PostgREST resource embeds in a select string —
        ``exam_cycles!inner(id, status)`` → ``[("exam_cycles", "exam_cycles", True)]``
        and ``q:mock_question_bank!inner(...)`` → ``[("q", "mock_question_bank", True)]``.
        The parent row is found through the ``<singular>_id`` column
        (``exam_cycles`` → ``exam_cycle_id``) and attached under the alias."""
        import re

        aggregates = {"count", "sum", "avg", "min", "max"}
        return [(m.group(1) or m.group(2), m.group(2), bool(m.group(3)))
                for m in re.finditer(r"(?:(\w+):)?(\w+)(!inner)?\s*\(", columns or "")
                if m.group(2) not in aggregates]

    def _with_embeds(self, rows):
        """Resolve declared embeds. Conservative: a row that already carries the
        embed (pre-shaped fixture) or lacks the foreign-key column is returned
        untouched, so existing fixtures keep their behaviour."""
        embeds = getattr(self, "_embeds", None)
        if not embeds:
            return rows
        out = []
        for row in rows:
            keep = True
            for alias, table, inner in embeds:
                fk_col = f"{table[:-1]}_id" if table.endswith("s") else f"{table}_id"
                if alias in row or fk_col not in row:
                    continue
                parent = next(
                    (r for r in self.db.get(table, []) if r.get("id") == row.get(fk_col)), None
                )
                if parent is not None:
                    prefix = f"{alias}."
                    probe = _Query(table, self.db)
                    probe.filters = [(k[len(prefix):], op, v)
                                     for k, op, v in self.filters if k.startswith(prefix)]
                    if not probe._matches(parent):
                        parent = None
                row = {**row, alias: dict(parent) if parent is not None else None}
                if inner and parent is None:
                    keep = False
            if keep:
                out.append(row)
        return out

    def eq(self, key, val):
        self.filters.append((key, "eq", val))
        return self

    def neq(self, key, val):
        self.filters.append((key, "neq", val))
        return self

    def ilike(self, key, pattern):
        self.filters.append((key, "ilike", pattern))
        return self

    def gte(self, key, val):
        self.filters.append((key, "gte", val))
        return self

    def gt(self, key, val):
        self.filters.append((key, "gt", val))
        return self

    def lte(self, key, val):
        self.filters.append((key, "lte", val))
        return self

    def lt(self, key, val):
        self.filters.append((key, "lt", val))
        return self

    def is_(self, key, val):
        self.filters.append((key, "is", val))
        return self

    def in_(self, key, vals):
        self.filters.append((key, "in", list(vals)))
        return self

    def contains(self, key, val):
        self.filters.append((key, "cs", val))
        return self

    @classmethod
    def _json_contains(cls, cell, val):
        """PostgreSQL jsonb ``@>`` semantics for dicts/lists/scalars."""
        if isinstance(val, dict):
            return isinstance(cell, dict) and all(
                k in cell and cls._json_contains(cell[k], v) for k, v in val.items()
            )
        if isinstance(val, list):
            return isinstance(cell, list) and all(
                any(cls._json_contains(c, v) for c in cell) for v in val
            )
        return cell == val

    def order(self, key, desc=False, **kwargs):
        self._order_key = key
        self._desc = desc
        return self

    def limit(self, n):
        self._limit = n
        return self

    def maybe_single(self):
        # PostgREST `.maybe_single()`: execute() yields a single row (or None)
        # instead of a list. `.single()` behaves the same for the stub's purposes.
        self._single = True
        self._limit = 1
        return self

    def single(self):
        return self.maybe_single()

    def or_(self, *args, **kwargs):
        # Faithfully model PostgREST `.or_("a.op.v,b.op.v")`: the row must
        # satisfy at least ONE listed condition, and the group is ANDed with the
        # other filters (and any other or_ groups). NULL handling matches
        # PostgREST — `col.neq.x` excludes NULL, `col.is.null` includes it — so
        # `.or_("col.is.null,col.neq.x")` keeps NULL rows and drops col==x.
        if args and isinstance(args[0], str):
            conds = [tuple(part.split(".", 2)) for part in self._split_or(args[0])]
            self.filters.append(("__or__", "or", conds))
        return self

    @staticmethod
    def _split_or(group: str) -> list[str]:
        """Split an or-group on its top-level commas: a ``col.in.(a,b)``
        condition keeps its list (commas inside parentheses or quotes)."""
        parts, buf, depth, quoted, escaped = [], [], 0, False, False
        for ch in group:
            if escaped:
                buf.append(ch)
                escaped = False
                continue
            if ch == "\\" and quoted:
                buf.append(ch)
                escaped = True
                continue
            if ch == '"':
                quoted = not quoted
            elif not quoted and ch == "(":
                depth += 1
            elif not quoted and ch == ")":
                depth -= 1
            elif not quoted and depth == 0 and ch == ",":
                parts.append("".join(buf))
                buf = []
                continue
            buf.append(ch)
        parts.append("".join(buf))
        return parts

    @staticmethod
    @functools.lru_cache(maxsize=256)
    def _in_values(raw: str) -> frozenset[str]:
        """The values of a PostgREST ``in.(...)`` list, double quotes undone."""
        inner = raw.strip()
        if inner.startswith("(") and inner.endswith(")"):
            inner = inner[1:-1]
        values, buf, quoted, escaped = [], [], False, False
        for ch in inner:
            if escaped:
                buf.append(ch)
                escaped = False
            elif ch == "\\" and quoted:
                escaped = True
            elif ch == '"':
                quoted = not quoted
            elif ch == "," and not quoted:
                values.append("".join(buf))
                buf = []
            else:
                buf.append(ch)
        values.append("".join(buf))
        return frozenset(v for v in values if v != "")

    def range(self, from_n, to_n, **kwargs):
        # Recorded, but only APPLIED for a read that also asked for
        # ``count="exact"`` (see execute). A caller doing real server-side
        # pagination asks for both and needs the window honoured, or the stub
        # hides truncation and duplication bugs. Everything else keeps the
        # historical "return all matching rows" convenience the rest of the
        # suite is written against.
        self._range = (from_n, to_n)
        return self

    def insert(self, payload):
        self._pending_insert = payload
        return self

    def update(self, patch):
        self._pending_update = patch
        return self

    def upsert(self, payload, on_conflict=None, **kwargs):
        self._pending_upsert = payload
        self._ignore_duplicates = bool(kwargs.get("ignore_duplicates"))
        if on_conflict:
            self._on_conflict = [c.strip() for c in on_conflict.split(",")]
        return self

    def delete(self):
        self._pending_update = "__delete__"  # marker
        return self

    @staticmethod
    def _coerce(raw):
        """Map PostgREST literal tokens to Python values."""
        if raw == "null":
            return None
        if raw == "true":
            return True
        if raw == "false":
            return False
        return raw

    def _or_cond_true(self, row, col, op, raw):
        """Evaluate a single `col.op.value` condition with PostgREST NULL rules."""
        cell = row.get(col)
        if op == "is":
            return cell is self._coerce(raw)
        if op == "eq":
            target = self._coerce(raw)
            if target is None or isinstance(target, bool):
                return cell is target
            return str(cell) == str(target)
        if op == "neq":
            target = self._coerce(raw)
            if cell is None:
                return False  # NULL <> x is NULL → excluded, like PostgREST
            if isinstance(target, bool):
                return cell is not target
            return str(cell) != str(target)
        if op in ("gt", "gte", "lt", "lte"):
            if cell is None:
                return False
            a, b = str(cell), str(raw)
            return {"gt": a > b, "gte": a >= b, "lt": a < b, "lte": a <= b}[op]
        if op == "in":
            return cell is not None and str(cell) in self._in_values(raw)
        if op in ("ilike", "like"):
            if cell is None:
                return False
            import re
            pattern = ".*".join(re.escape(p) for p in raw.split("%"))
            flags = re.IGNORECASE if op == "ilike" else 0
            return re.fullmatch(pattern, str(cell), flags) is not None
        return True  # unknown operator: do not exclude

    @staticmethod
    def _cell(row, key):
        """Resolve a filter key that may be a PostgREST JSON path
        (``col->k1->>k2``) against nested dict/JSONB columns, or a plain
        top-level column name."""
        if "->" not in key:
            return row.get(key)
        parts = key.replace("->>", "->").split("->")
        value: Any = row
        for part in parts:
            if not isinstance(value, dict):
                return None
            value = value.get(part)
        return value

    def _matches(self, row):
        for key, op, val in self.filters:
            if op == "or":
                if not any(self._or_cond_true(row, c, o, v) for c, o, v in val):
                    return False
                continue
            if (
                "." in key
                and "->" not in key
                and key not in row
                and key.split(".", 1)[0] in {a for a, _t, _i in getattr(self, "_embeds", None) or []}
                and isinstance(row.get(key.split(".", 1)[0]), dict) is False
            ):
                continue  # declared-embed filter (``alias.col``): applied in _with_embeds
            cell = self._cell(row, key)
            if op == "eq" and cell != val:
                return False
            if op == "neq" and (cell is None or cell == val):
                return False
            if op == "is" and cell is not (None if val is None else val):
                return False
            if op == "not_is" and cell is (None if val is None else val):
                return False
            if op == "gte" and not (cell is not None and cell >= val):
                return False
            if op == "gt" and not (cell is not None and cell > val):
                return False
            if op == "lte" and not (cell is not None and cell <= val):
                return False
            if op == "lt" and not (cell is not None and cell < val):
                return False
            if op == "ilike" and not self._or_cond_true(row, key, "ilike", val):
                return False
            if op == "in" and cell not in val:
                return False
            if op == "cs" and not self._json_contains(cell, val):
                return False
            if op == "not_in" and cell in val:
                return False
        return True

    def execute(self):
        rows_store = self.db.setdefault(self.name, [])

        if self._pending_insert is not None:
            payloads = (
                self._pending_insert
                if isinstance(self._pending_insert, list)
                else [self._pending_insert]
            )
            inserted = []
            for p in payloads:
                row = dict(p)
                row.setdefault("id", str(uuid.uuid4()))
                rows_store.append(row)
                inserted.append(row)
            return _Exec(inserted)

        if self._pending_upsert is not None:
            payloads = (
                self._pending_upsert
                if isinstance(self._pending_upsert, list)
                else [self._pending_upsert]
            )
            keys = self._on_conflict or ["id"]
            upserted = []
            for p in payloads:
                match = None
                for existing in rows_store:
                    if all(existing.get(k) == p.get(k) for k in keys):
                        match = existing
                        break
                if match is not None:
                    if not self._ignore_duplicates:
                        match.update(p)
                    upserted.append(match)
                else:
                    row = dict(p)
                    row.setdefault("id", str(uuid.uuid4()))
                    rows_store.append(row)
                    upserted.append(row)
            return _Exec(upserted)

        matching = [r for r in rows_store if self._matches(r)]
        if self._pending_update is not None:
            if self._pending_update == "__delete__":
                self.db[self.name] = [r for r in rows_store if r not in matching]
                return _Exec(matching)
            for r in matching:
                r.update(self._pending_update)
            return _Exec(matching)

        rows = self._with_embeds(list(matching))
        total = len(rows) if self._count == "exact" else None
        if self._order_key:
            rows.sort(
                key=lambda r: (r.get(self._order_key) if r.get(self._order_key) is not None else ""),
                reverse=self._desc,
            )
        if self._range is not None and self._count == "exact":
            f, t = self._range
            rows = rows[f : t + 1]
        elif self._limit is not None:
            rows = rows[: self._limit]
        if self._single:
            return _Exec(rows[0] if rows else None, count=total)
        return _Exec(rows, count=total)


class _RpcExec:
    def __init__(self, data):
        self.data = data


class _RpcCall:
    def __init__(self, value):
        self._value = value

    def execute(self):
        return _RpcExec(self._value)


_EXAM_INTEL_AGGREGATES = frozenset({
    "exam_intel_locked_coverage_count",
    "exam_intel_pyq_topic_counts",
    "exam_intel_learner_paper_rows",
    "exam_intel_difficulty_cells",
})


class SBStub:
    def __init__(self, db: dict[str, list[dict[str, Any]]] | None = None):
        self.db: dict[str, list[dict[str, Any]]] = db or {}

    def table(self, name: str):
        return _Query(name, self.db)

    def rpc(self, name: str, params: dict[str, Any] | None = None):
        params = params or {}
        if name in _EXAM_INTEL_AGGREGATES:
            return _RpcCall(self._exam_intel_aggregate(name, params.get("p_exam_id")))
        if name == "exam_intel_console_aggregate":
            return _RpcCall(self._exam_intel_console_aggregate(params.get("p_exam_ids") or []))
        # Emulate the atomic counter RPCs by performing the same UPDATE.
        if name == "community_inc_thread_reply_count":
            return _RpcCall(self._inc("community_threads", params.get("p_thread_id"), "reply_count", params.get("p_delta", 0), floor_at_zero=True))
        if name == "community_inc_thread_vote_count":
            return _RpcCall(self._inc("community_threads", params.get("p_thread_id"), "vote_count", params.get("p_delta", 0)))
        if name == "community_inc_reply_vote_count":
            return _RpcCall(self._inc("community_replies", params.get("p_reply_id"), "vote_count", params.get("p_delta", 0)))
        if name == "community_inc_resource_upvote_count":
            return _RpcCall(self._inc("community_resources", params.get("p_resource_id"), "upvote_count", params.get("p_delta", 0), floor_at_zero=True))
        if name == "community_inc_resource_report_count":
            return _RpcCall(self._inc("community_resources", params.get("p_resource_id"), "report_count", params.get("p_delta", 0), floor_at_zero=True))
        if name == "apply_mock_mastery_delta":
            return _RpcCall(self._apply_mock_mastery_delta(params))
        if name == "apply_mock_review_mastery_delta":
            return _RpcCall(self._apply_mock_review_mastery_delta(params))
        if name == "claim_mock_mastery_retry":
            return _RpcCall(self._claim_mock_mastery_retry(params))
        if name == "complete_mock_mastery_retry":
            return _RpcCall(self._complete_mock_mastery_retry(params))
        if name == "update_pyq_question_review_atomic":
            return _RpcCall(self._update_pyq_question_review_atomic(params))
        if name == "start_attempt_from_blueprint":
            return _RpcCall(self._start_attempt_from_blueprint(params))
        if name == "ensure_mock_correction_draft":
            return _RpcCall(self._ensure_mock_correction_draft(params))
        if name == "ensure_mock_correction_drafts":
            return _RpcCall(self._ensure_mock_correction_drafts(params))
        if name == "replace_manual_mock_correction_drafts":
            return _RpcCall(self._replace_manual_mock_correction_drafts(params))
        if name == "cms_review_competition_metric":
            return _RpcCall(self._cms_review_competition_metric(params))
        if name == "cms_reopen_competition_metric_for_edit":
            return _RpcCall(self._cms_reopen_competition_metric_for_edit(params))
        if name == "cms_review_candidate_count":
            return _RpcCall(self._cms_review_candidate_count(params))
        if name == "cms_reopen_candidate_count_for_edit":
            return _RpcCall(self._cms_reopen_candidate_count_for_edit(params))
        if name == "cms_review_content_card":
            return _RpcCall(self._cms_review_content_card(params))
        if name == "cms_activate_content_card":
            return _RpcCall(self._cms_set_content_card_active(params, True))
        if name == "cms_deactivate_content_card":
            return _RpcCall(self._cms_set_content_card_active(params, False))
        if name == "create_calc_gym_session":
            return _RpcCall(self._create_calc_gym_session(params))
        if name == "submit_calc_gym_session":
            return _RpcCall(self._submit_calc_gym_session(params))
        return _RpcCall(None)

    def _exam_intel_console_aggregate(self, exam_ids: list[str]) -> list[dict[str, Any]]:
        """Migration 331's console aggregate, emulated by the Python path it
        replaces (test_ei_perf_2_console_aggregate_integration proves the SQL
        returns the same on real Postgres)."""
        from app.exam_intelligence import work_queue  # noqa: PLC0415

        ids = sorted({i for i in exam_ids if i})
        agg = work_queue._aggregate_in_python(self, [{"id": i} for i in ids], include_details=False)
        return [{"exam_id": i, **agg[i]} for i in ids]

    def _exam_intel_aggregate(self, name: str, exam_id: Any) -> Any:
        """Migration 326's summary aggregates, emulated by the Python helpers
        they replace (test_ei_perf_1_aggregates_integration proves the SQL
        returns the same as these helpers on real Postgres)."""
        from app.exam_intelligence import coverage, pyq_papers  # noqa: PLC0415

        if name == "exam_intel_locked_coverage_count":
            return len(coverage.locked_topic_coverage_summary(self, exam_id) or [])
        if name == "exam_intel_pyq_topic_counts":
            return {"counts": coverage.verified_pyq_topic_counts(self, exam_id) or {}, "ambiguous": 0}
        if name == "exam_intel_learner_paper_rows":
            return [
                {**p, "exam_phase_id": p.get("phase_id"), "metadata": {}}
                for p in pyq_papers.verified_pyq_papers(self, exam_id)
            ]
        heat = pyq_papers.difficulty_heatmap(self, exam_id)
        cells = [
            {"subject_id": row["subject_id"], "subject_name": row.get("subject_name"),
             "subject_slug": row.get("subject_slug"), "observed_difficulty": bucket, "n": n,
             "first_chunk": 0, "first_question_id": f"{i:08d}"}
            for i, row in enumerate(heat["rows"])
            for bucket, n in row["counts"].items() if n
        ]
        return {"verified_question_count": heat["verified_question_count"], "cells": cells}


    @staticmethod
    def _norm_answer(value: Any) -> str:
        import re as _re
        return _re.sub(r"\s", "", str(value or "")).lower()

    def _create_calc_gym_session(self, params: dict[str, Any]) -> str:
        """Emulate create_calc_gym_session (migration 245): insert session + all
        frozen items in ONE transaction. Set ``sb._force_calc_gym_create_failure``
        to raise mid-build; because the emulation commits only at the very end,
        NOTHING is persisted (models the transactional rollback — no orphan)."""
        import uuid as _uuid
        from datetime import datetime, timedelta

        if not params.get("p_user_id"):
            raise RuntimeError("missing_user: p_user_id must not be NULL")

        sessions = self.db.setdefault("calc_gym_sessions", [])
        items_store = self.db.setdefault("calc_gym_session_items", [])

        now = datetime.fromisoformat(str(params["p_now"]).replace("Z", "+00:00"))
        dur = int(params["p_duration_sec"])
        sid = str(_uuid.uuid4())
        session_row = {
            "id": sid, "user_id": params.get("p_user_id"), "exam_id": params.get("p_exam_id"),
            "skill": params.get("p_skill"), "question_count": params.get("p_question_count"),
            "duration_sec": dur, "seed": params.get("p_seed"),
            "policy_version": params.get("p_policy_version"), "status": "in_progress",
            "started_at": now.isoformat(), "expires_at": (now + timedelta(seconds=dur)).isoformat(),
            "submitted_at": None, "score_correct": None, "score_total": None, "total_time_sec": None,
        }
        new_items = [
            {
                "id": str(_uuid.uuid4()), "session_id": sid,
                "item_index": it.get("item_index"), "prompt": it.get("prompt"),
                "expected_answer": it.get("expected_answer"),
                "operands": it.get("operands") or {},
                "user_answer": None, "is_correct": None, "time_spent_sec": 0, "answered_at": None,
            }
            for it in (params.get("p_items") or [])
        ]

        # Atomic rollback hook — raise BEFORE committing anything.
        if getattr(self, "_force_calc_gym_create_failure", False):
            raise RuntimeError("forced calc-gym create failure (atomicity test)")

        sessions.append(session_row)
        items_store.extend(new_items)
        return sid

    def _submit_calc_gym_session(self, params: dict[str, Any]) -> dict[str, Any]:
        """Emulate submit_calc_gym_session (migration 245): owner-scoped lock,
        state + deadline enforcement, timing clamp, frozen-answer scoring, and an
        all-or-nothing finalize. Set ``sb._force_calc_gym_submit_failure`` to
        raise after scoring but before any write, modelling the transactional
        rollback (session stays in_progress, items untouched)."""
        from datetime import datetime

        session_id = params.get("p_session_id")
        user_id = params.get("p_user_id")
        answers = params.get("p_answers") or {}
        if not user_id:
            raise RuntimeError("missing_user: p_user_id must not be NULL")

        sess = next(
            (r for r in self.db.get("calc_gym_sessions", [])
             if r.get("id") == session_id and r.get("user_id") == user_id),
            None,
        )
        if sess is None:
            raise RuntimeError(f"not_found: calc gym session {session_id} not found for user")
        if sess.get("status") == "submitted":
            return {
                "session_id": session_id, "status": "submitted",
                "score_correct": sess.get("score_correct"), "score_total": sess.get("score_total"),
                "total_time_sec": sess.get("total_time_sec"), "idempotent": True,
            }
        if sess.get("status") != "in_progress":
            raise RuntimeError(f"not_in_progress: session {session_id} has status {sess.get('status')}")

        now = datetime.fromisoformat(str(params["p_now"]).replace("Z", "+00:00"))
        expires = datetime.fromisoformat(str(sess["expires_at"]).replace("Z", "+00:00"))
        if now > expires:
            sess["status"] = "expired"
            raise RuntimeError(f"expired: session {session_id} is past its deadline")

        dur = int(sess.get("duration_sec") or 0)
        items = sorted(
            [r for r in self.db.get("calc_gym_session_items", []) if r.get("session_id") == session_id],
            key=lambda r: r.get("item_index") or 0,
        )
        correct = 0
        total = 0
        total_time = 0
        scored = []
        for it in items:
            total += 1
            ans = answers.get(str(it.get("item_index"))) or answers.get(it.get("item_index")) or {}
            user_answer = ans.get("user_answer") or None
            t = int(ans.get("time_spent_sec") or 0)
            t = max(0, min(t, dur))  # clamp: non-negative, bounded by session duration
            is_correct = user_answer is not None and \
                self._norm_answer(user_answer) == self._norm_answer(it.get("expected_answer"))
            if is_correct:
                correct += 1
            total_time += t
            scored.append((it, ans.get("user_answer"), is_correct, t))
        total_time = min(total_time, dur)

        # Atomic finalize hook — raise before any write is applied.
        if getattr(self, "_force_calc_gym_submit_failure", False):
            raise RuntimeError("forced calc-gym submit failure (atomicity test)")

        for it, raw_answer, is_correct, t in scored:
            it["user_answer"] = raw_answer
            it["is_correct"] = is_correct
            it["time_spent_sec"] = t
            it["answered_at"] = now.isoformat() if (raw_answer or "") != "" else None
        sess.update({
            "status": "submitted", "submitted_at": now.isoformat(),
            "score_correct": correct, "score_total": total, "total_time_sec": total_time,
        })
        return {
            "session_id": session_id, "status": "submitted",
            "score_correct": correct, "score_total": total, "total_time_sec": total_time,
            "idempotent": False,
        }

    def _claim_mock_mastery_retry(self, params: dict[str, Any]) -> list[dict[str, Any]]:
        import uuid as _uuid

        attempt_id = params.get("p_attempt_id")
        flag_state = params.get("p_flag_state")
        lease_until = params.get("p_lease_until")
        if flag_state not in {"shadow", "live"}:
            raise RuntimeError("mastery retry flag_state must be shadow or live")
        jobs = self.db.setdefault("mock_attempt_jobs", [])
        for job in jobs:
            if (
                job.get("job_kind") == "mastery_retry"
                and job.get("attempt_id") == attempt_id
                and job.get("status") in {"pending", "running"}
            ):
                return [{"id": job.get("id"), "claimed": False}]
        job = {
            "id": str(_uuid.uuid4()),
            "job_kind": "mastery_retry",
            "attempt_id": attempt_id,
            "mastery_flag_state": flag_state,
            "scheduled_for": lease_until,
            "attempts": 0,
            "status": "running",
            "last_error": None,
        }
        jobs.append(job)
        return [{"id": job["id"], "claimed": True}]

    def _complete_mock_mastery_retry(self, params: dict[str, Any]) -> None:
        job_id = params.get("p_job_id")
        for job in self.db.setdefault("mock_attempt_jobs", []):
            if job.get("id") == job_id and job.get("job_kind") == "mastery_retry":
                job.update({"status": "done", "last_error": None})
                return None
        return None

    def _start_attempt_from_blueprint(self, params: dict[str, Any]) -> list[dict[str, Any]]:
        """Emulate the atomic generated-attempt write RPC (migration 178).

        Mirrors the PL/pgSQL transaction: insert blueprint (status 'draft'),
        insert the owner-scoped attempt (template_id NULL, generated_blueprint_id
        set, in_progress), freeze the N response rows, flip blueprint -> 'started'
        — ALL OR NOTHING. Idempotent on (user, blueprint) via the in_progress
        unique index: a second call with the same blueprint id returns the
        existing attempt and never double-inserts responses.

        Atomicity is testable: set ``sb._force_response_freeze_failure = True`` to
        make the response-freeze step raise; because the emulation commits only at
        the very end, NOTHING is persisted (full rollback).
        """
        import uuid as _uuid
        from datetime import datetime, timezone

        p_user = params.get("p_user")
        p_exam = params.get("p_exam")
        p_exam_phase = params.get("p_exam_phase")
        p_blueprint = params.get("p_blueprint") or {}
        p_template_snapshot = params.get("p_template_snapshot") or {}
        p_response_rows = params.get("p_response_rows") or []
        p_expires_at = params.get("p_expires_at")
        now_iso = datetime.now(timezone.utc).isoformat()

        blueprints = self.db.setdefault("mock_generated_blueprints", [])
        attempts = self.db.setdefault("mock_attempts", [])
        responses = self.db.setdefault("mock_attempt_responses", [])

        bp_id = p_blueprint.get("id") or str(_uuid.uuid4())

        # Idempotency: an in_progress attempt already backs this blueprint.
        for a in attempts:
            if (
                a.get("user_id") == p_user
                and a.get("generated_blueprint_id") == bp_id
                and a.get("status") == "in_progress"
            ):
                for bp in blueprints:
                    if bp.get("id") == bp_id:
                        bp["status"] = "started"
                        bp.setdefault("started_at", now_iso)
                return [{"blueprint_id": bp_id, "attempt_id": a["id"]}]

        # Atomic rollback hook — raise BEFORE committing anything.
        if getattr(self, "_force_response_freeze_failure", False):
            raise RuntimeError("forced response-freeze failure (atomicity test)")

        # HARDENING (migration 179): a brand-new attempt must freeze >=1 response.
        # Mirrors the PL/pgSQL guard; raising here models the full rollback.
        if not p_response_rows:
            raise RuntimeError(
                "start_attempt_from_blueprint: refusing zero-response attempt"
            )

        # Build everything in locals; commit at the very end so a mid-build raise
        # leaves the store untouched (models the single-transaction rollback).
        existing_bp = next((bp for bp in blueprints if bp.get("id") == bp_id), None)
        new_bp = None
        if existing_bp is None:
            new_bp = {
                "id": bp_id,
                "user_id": p_user,
                "exam_id": p_exam,
                "exam_phase_id": p_exam_phase,
                "source": p_blueprint.get("source") or "exam_realistic",
                "status": "draft",
                "template_snapshot": p_blueprint.get("template_snapshot") or {},
                "section_snapshot": p_blueprint.get("section_snapshot") or [],
                "selector_snapshot": p_blueprint.get("selector_snapshot") or {},
                "question_ids": list(p_blueprint.get("question_ids") or []),
                "readiness_snapshot": p_blueprint.get("readiness_snapshot") or {},
                "expires_at": p_expires_at,
                "created_at": now_iso,
            }

        attempt_id = str(_uuid.uuid4())
        attempt_row = {
            "id": attempt_id,
            "user_id": p_user,
            "template_id": None,
            "generated_blueprint_id": bp_id,
            "template_snapshot": p_template_snapshot,
            "status": "in_progress",
            "started_at": now_iso,
            "expires_at": p_expires_at,
            "current_section_index": 0,
            "section_locks_enabled": bool(
                p_template_snapshot.get("section_locks_enabled", False)
            ),
            # MOCK-FIX-3 (migration 342) column defaults.
            "current_block_index": 0,
            "block_state": None,
        }
        new_responses = [
            {
                "id": str(_uuid.uuid4()),
                "attempt_id": attempt_id,
                "question_id": r.get("question_id"),
                "question_snapshot": r.get("question_snapshot") or {},
                "is_visited": False,
                "is_marked_for_review": False,
                "client_seq": 0,
            }
            for r in p_response_rows
        ]

        # Commit.
        target_bp = new_bp if new_bp is not None else existing_bp
        if new_bp is not None:
            blueprints.append(new_bp)
        attempts.append(attempt_row)
        responses.extend(new_responses)
        target_bp["status"] = "started"
        target_bp["started_at"] = now_iso

        return [{"blueprint_id": bp_id, "attempt_id": attempt_id}]

    # ── mock correction drafts (migration 182, re-keyed per user by 334) ─────
    #
    # CORR-1 / migration 334: one OPEN (drafted) correction per user × category
    # × topic. A conflicting draft is not inserted again: its source question
    # ids are unioned and this mock's evidence {mock_test_id, source_questions}
    # replaces/appends in metadata.evidence (last 10).

    @staticmethod
    def _corr_union(a: Any, b: Any) -> list:
        return sorted({*(a or []), *(b or [])})

    @staticmethod
    def _corr_append_evidence(metadata: Any, mock_test_id: Any, src_qs: Any) -> dict:
        meta = dict(metadata or {})
        ev = [e for e in (meta.get("evidence") or []) if str(e.get("mock_test_id")) != str(mock_test_id)]
        ev.append({"mock_test_id": mock_test_id, "source_questions": list(src_qs or []), "at": None})
        meta["evidence"] = ev[-10:]
        return meta

    def _corr_open_row(self, user_id: Any, category: Any, topic: Any) -> dict[str, Any] | None:
        for row in self.db.get("mock_correction_tasks", []):
            if (
                row.get("user_id") == user_id
                and row.get("category") == category
                and row.get("state") == "drafted"
                and (row.get("topic") or None) == topic
            ):
                return row
        return None

    def _corr_upsert(self, mock_test_id: Any, user_id: Any, d: dict[str, Any], *, manual: bool) -> None:
        cat = d.get("category")
        topic = d.get("topic") or None
        title = d.get("title") or ""
        src_qs = d.get("source_questions") or []
        row = self._corr_open_row(user_id, cat, topic)
        if row is None:
            self.db.setdefault("mock_correction_tasks", []).append({
                "id": str(uuid.uuid4()),
                "mock_test_id": mock_test_id,
                "user_id": user_id,
                "category": cat,
                "topic": topic,
                "title": title,
                "source_questions": list(src_qs),
                "state": "drafted",
                "study_task_id": None,
                "created_at": None,
                "applied_at": None,
                "metadata": self._corr_append_evidence({}, mock_test_id, src_qs),
                "updated_at": None,
            })
            return
        if manual and row.get("mock_test_id") == mock_test_id:
            row["title"] = title
            row["source_questions"] = list(src_qs)
        else:
            row["source_questions"] = self._corr_union(row.get("source_questions"), src_qs)
        row["metadata"] = self._corr_append_evidence(row.get("metadata"), mock_test_id, src_qs)

    def _corr_touched(self, mock_test_id: Any, user_id: Any) -> list[dict[str, Any]]:
        return [
            r for r in self.db.get("mock_correction_tasks", [])
            if r.get("user_id") == user_id
            and r.get("state") == "drafted"
            and (
                r.get("mock_test_id") == mock_test_id
                or any(str(e.get("mock_test_id")) == str(mock_test_id)
                       for e in ((r.get("metadata") or {}).get("evidence") or []))
            )
        ]

    def _corr_platform_mock_or_raise(self, mock_test_id: Any, user_id: Any) -> None:
        if not any(
            r.get("id") == mock_test_id
            and r.get("user_id") == user_id
            and r.get("source_type") == "platform_attempt"
            for r in self.db.get("mock_tests", [])
        ):
            raise RuntimeError("platform_attempt mock not found for user")

    def _ensure_mock_correction_draft(self, params: dict[str, Any]) -> dict[str, Any] | None:
        """Emulate ensure_mock_correction_draft (182 guard, 334 per-user merge)."""
        mock_test_id = params.get("p_mock_test_id")
        user_id = params.get("p_user_id")
        self._corr_platform_mock_or_raise(mock_test_id, user_id)
        d = {
            "category": params.get("p_category"),
            "topic": params.get("p_topic") or None,
            "title": params.get("p_title") or "",
            "source_questions": params.get("p_source_questions") or [],
        }
        self._corr_upsert(mock_test_id, user_id, d, manual=False)
        return self._corr_open_row(user_id, d["category"], d["topic"])

    def _ensure_mock_correction_drafts(self, params: dict[str, Any]) -> list[dict[str, Any]]:
        """Emulate ensure_mock_correction_drafts (182 guard, 334 per-user merge).
        Returns the open drafts this mock created or added evidence to."""
        mock_test_id = params.get("p_mock_test_id")
        user_id = params.get("p_user_id")
        self._corr_platform_mock_or_raise(mock_test_id, user_id)
        for d in params.get("p_drafts") or []:
            self._corr_upsert(mock_test_id, user_id, d, manual=False)
        return self._corr_touched(mock_test_id, user_id)

    def _replace_manual_mock_correction_drafts(self, params: dict[str, Any]) -> list[dict[str, Any]]:
        """Emulate replace_manual_mock_correction_drafts (182 + 334).

        Own open drafts keep replace semantics; a key whose open draft belongs to
        another mock gets this mock's evidence merged in. Obsolete keys: own
        drafts deleted, this mock's evidence stripped from others' drafts.
        Applied/dismissed rows are never touched.
        """
        mock_test_id = params.get("p_mock_test_id")
        user_id = params.get("p_user_id")
        drafts: list[dict[str, Any]] = params.get("p_drafts") or []

        mock_rows = [
            r for r in self.db.get("mock_tests", [])
            if r.get("id") == mock_test_id and r.get("user_id") == user_id
        ]
        if not mock_rows:
            raise RuntimeError("mock not found")
        mock = mock_rows[0]
        if mock.get("source_type") == "platform_attempt":
            raise RuntimeError("PLATFORM_ATTEMPT_MANUAL_CORRECTION_FORBIDDEN")

        self.db.setdefault("mock_correction_tasks", [])
        for d in drafts:
            self._corr_upsert(mock_test_id, user_id, d, manual=True)

        desired_keys = {(d.get("category"), d.get("topic") or None) for d in drafts}
        kept: list[dict[str, Any]] = []
        for r in self.db["mock_correction_tasks"]:
            obsolete = (
                r.get("user_id") == user_id
                and r.get("state") == "drafted"
                and (r.get("category"), r.get("topic") or None) not in desired_keys
            )
            if obsolete and r.get("mock_test_id") == mock_test_id:
                continue
            if obsolete and r.get("metadata"):
                ev = r["metadata"].get("evidence") or []
                r["metadata"]["evidence"] = [e for e in ev if str(e.get("mock_test_id")) != str(mock_test_id)]
            kept.append(r)
        self.db["mock_correction_tasks"] = kept

        mock["review_state"] = "correction_drafted" if drafts else "reviewed"
        return self._corr_touched(mock_test_id, user_id) if drafts else []

    def _update_pyq_question_review_atomic(self, params: dict[str, Any]) -> dict[str, Any] | None:
        """Emulate the atomic question-review cascade RPC (migration 151)."""
        question_id = params.get("p_question_id")
        status = params.get("p_reviewer_status")
        reviewed_by = params.get("p_reviewed_by")
        reviewed_at = params.get("p_reviewed_at")

        question = None
        for q in self.db.get("pyq_questions", []):
            if q.get("id") == question_id:
                q["reviewer_status"] = status
                q["reviewed_by"] = reviewed_by
                q["reviewed_at"] = reviewed_at
                question = q
                break

        if question is None:
            return None  # caller maps None → 404

        option_count = 0
        if status in ("verified", "rejected", "needs_correction"):
            for opt in self.db.get("pyq_options", []):
                if opt.get("question_id") == question_id:
                    opt["reviewer_status"] = status
                    opt["reviewed_by"] = reviewed_by
                    opt["reviewed_at"] = reviewed_at
                    option_count += 1

        return {"question": question, "cascaded_option_count": option_count}

    # Publication (aspirant visibility) happens at pending_review -> reviewed,
    # NOT at reviewed -> locked (reviewed and locked are both published
    # states per AGENTS.md "reviewed or locked feed the planner, locked
    # preferred"). Once published, the only correction path is
    # reopen-for-edit (clone-to-draft) — reviewed has no direct path to
    # rejected, which would otherwise silently remove published availability.
    _ECM_TRANSITIONS = {
        "draft": {"pending_review", "rejected"},
        "pending_review": {"reviewed", "rejected", "draft"},
        "reviewed": {"locked"},
        "locked": {"reviewed"},
        "rejected": {"draft"},
    }

    def _cms_review_competition_metric(self, params: dict[str, Any]) -> dict[str, Any]:
        """Emulate cms_review_competition_metric (migration 216): transition
        matrix + CAS + atomic current-published supersession on publish."""
        metric_id = params.get("p_metric_id")
        expected_status = params.get("p_expected_status")
        new_status = params.get("p_new_status")
        reviewer_notes = params.get("p_reviewer_notes")
        actor_id = params.get("p_actor_user_id")
        actor_email = params.get("p_actor_email")

        if not actor_id:
            raise RuntimeError("missing_actor_id: p_actor_user_id must not be NULL")
        if new_status not in ("draft", "pending_review", "reviewed", "locked", "rejected"):
            raise RuntimeError(f"invalid_target_status: {new_status} is not a recognised status")

        row = next((r for r in self.db.get("exam_competition_metrics", []) if r.get("id") == metric_id), None)
        if row is None:
            raise RuntimeError(f"not_found: metric {metric_id} does not exist")

        current_status = row.get("reviewer_status")
        if current_status != expected_status:
            raise RuntimeError(
                f"concurrent_modification: expected status={expected_status} but found {current_status}"
            )
        if new_status not in self._ECM_TRANSITIONS.get(current_status, set()):
            raise RuntimeError(f"transition_not_allowed: {current_status} -> {new_status} is not permitted")
        if current_status == "locked" and new_status == "reviewed" and not (reviewer_notes or "").strip():
            raise RuntimeError("invalid_reviewer_notes: reviewer_notes required when reopening a locked row")
        if current_status == "draft" and new_status == "pending_review" and row.get("source_basis") == "model_generated":
            raise RuntimeError(
                "model_generated_requires_evidence: attach primary evidence and change source_basis "
                "to official or reviewed_analysis before submitting a model_generated row for review"
            )

        row["reviewer_status"] = new_status
        row["reviewed_by"] = actor_id
        row["reviewed_at"] = "2026-07-03T00:00:00Z"
        if reviewer_notes is not None:
            row["reviewer_notes"] = reviewer_notes

        if new_status == "reviewed" and current_status == "pending_review":
            scope = (row.get("exam_id"), row.get("exam_cycle_id"), row.get("exam_phase_id"), row.get("metric_kind"))
            for other in self.db.get("exam_competition_metrics", []):
                other_scope = (
                    other.get("exam_id"), other.get("exam_cycle_id"),
                    other.get("exam_phase_id"), other.get("metric_kind"),
                )
                if other is not row and other.get("is_current_published") and other_scope == scope:
                    other["is_current_published"] = False
                    other["superseded_at"] = "2026-07-03T00:00:00Z"
            row["is_current_published"] = True
        # reviewed<->locked keeps whatever is_current_published it already
        # has; every other transition never had it set (draft/pending_review/
        # rejected rows are never current-published).

        import uuid as _uuid

        audit_id = str(_uuid.uuid4())
        self.db.setdefault("admin_audit_logs", []).append({
            "id": audit_id, "actor_id": actor_id, "actor_email": actor_email,
            "admin_user_id": actor_id, "action": "competition_metric_status_transition",
            "entity_type": "exam_competition_metric", "entity_id": metric_id,
            "old_value": {"status": expected_status}, "new_value": {"status": new_status},
            "notes": reviewer_notes,
        })
        return {
            "ok": True, "audit_id": audit_id, "metric_id": metric_id,
            "prev_status": expected_status, "new_status": new_status,
        }

    def _cms_reopen_competition_metric_for_edit(self, params: dict[str, Any]) -> dict[str, Any]:
        """Emulate cms_reopen_competition_metric_for_edit (migration 216):
        clone-to-draft, never mutates the published row in place."""
        import uuid as _uuid

        metric_id = params.get("p_metric_id")
        reviewer_notes = params.get("p_reviewer_notes")
        actor_id = params.get("p_actor_user_id")
        actor_email = params.get("p_actor_email")

        if not actor_id:
            raise RuntimeError("missing_actor_id: p_actor_user_id must not be NULL")
        if not (reviewer_notes or "").strip():
            raise RuntimeError("invalid_reviewer_notes: reviewer_notes required to reopen for edit")

        pub = next((r for r in self.db.get("exam_competition_metrics", []) if r.get("id") == metric_id), None)
        if pub is None:
            raise RuntimeError(f"not_found: metric {metric_id} does not exist")
        if pub.get("reviewer_status") not in ("reviewed", "locked"):
            raise RuntimeError("not_published: only a reviewed/locked row can be reopened for edit")

        new_row = dict(pub)
        new_row["id"] = str(_uuid.uuid4())
        new_row["reviewer_status"] = "draft"
        new_row["supersedes_id"] = pub["id"]
        new_row["version_no"] = (pub.get("version_no") or 1) + 1
        new_row["is_current_published"] = False
        new_row["superseded_at"] = None
        self.db.setdefault("exam_competition_metrics", []).append(new_row)
        self.db.setdefault("admin_audit_logs", []).append({
            "id": str(_uuid.uuid4()), "actor_id": actor_id, "actor_email": actor_email,
            "admin_user_id": actor_id, "action": "competition_metric_reopen_for_edit",
            "entity_type": "exam_competition_metric", "entity_id": metric_id,
            "old_value": {"published_id": pub["id"]}, "new_value": {"draft_id": new_row["id"]},
            "notes": reviewer_notes,
        })
        return new_row

    # Same transition matrix as competition metrics (migration 219 mirrors
    # 216's lifecycle RPC exactly).
    _ECC_TRANSITIONS = _ECM_TRANSITIONS

    def _cms_review_candidate_count(self, params: dict[str, Any]) -> dict[str, Any]:
        """Emulate cms_review_candidate_count (migration 219): transition
        matrix + CAS + evidence claim-value-match promotion gate + atomic
        current-published supersession on publish."""
        count_id = params.get("p_count_id")
        expected_status = params.get("p_expected_status")
        new_status = params.get("p_new_status")
        reviewer_notes = params.get("p_reviewer_notes")
        actor_id = params.get("p_actor_user_id")
        actor_email = params.get("p_actor_email")

        if not actor_id:
            raise RuntimeError("missing_actor_id: p_actor_user_id must not be NULL")
        if new_status not in ("draft", "pending_review", "reviewed", "locked", "rejected"):
            raise RuntimeError(f"invalid_target_status: {new_status} is not a recognised status")

        row = next((r for r in self.db.get("exam_candidate_counts", []) if r.get("id") == count_id), None)
        if row is None:
            raise RuntimeError(f"not_found: candidate count {count_id} does not exist")

        current_status = row.get("reviewer_status")
        if current_status != expected_status:
            raise RuntimeError(
                f"concurrent_modification: expected status={expected_status} but found {current_status}"
            )
        if new_status not in self._ECC_TRANSITIONS.get(current_status, set()):
            raise RuntimeError(f"transition_not_allowed: {current_status} -> {new_status} is not permitted")
        if current_status == "locked" and new_status == "reviewed" and not (reviewer_notes or "").strip():
            raise RuntimeError("invalid_reviewer_notes: reviewer_notes required when reopening a locked row")
        if current_status == "draft" and new_status == "pending_review" and row.get("source_basis") == "model_generated":
            raise RuntimeError(
                "model_generated_requires_evidence: attach primary evidence and change source_basis "
                "to official or reviewed_analysis before submitting a model_generated row for review"
            )

        if current_status == "pending_review" and new_status == "reviewed":
            cat_code = None
            if row.get("reservation_category_id"):
                cat = next(
                    (c for c in self.db.get("reservation_categories", []) if c.get("id") == row.get("reservation_category_id")),
                    None,
                )
                cat_code = cat.get("code") if cat else None
            qualifying = False
            for e in self.db.get("exam_candidate_count_evidence", []):
                if e.get("count_id") != count_id:
                    continue
                if e.get("evidence_role") != "primary" or e.get("evidence_kind") == "reviewed_analysis":
                    continue
                cv = e.get("claim_value") or {}
                # claim_value shape/type guard (§7): count_value must be a
                # real number, else the row is malformed and never qualifies
                # (mirrors the migration's jsonb_typeof guard before the cast).
                raw_cv = cv.get("count_value")
                if not isinstance(raw_cv, (int, float)) or isinstance(raw_cv, bool):
                    continue
                if raw_cv != row.get("count_value"):
                    continue
                if cv.get("count_type") != row.get("count_type"):
                    continue
                if cv.get("scope_kind") != row.get("scope_kind"):
                    continue
                if cv.get("exam_phase_id") != row.get("exam_phase_id"):
                    continue
                if cv.get("reservation_category_code") != cat_code:
                    continue
                # Source-trust (§7): a primary official count REQUIRES an
                # existing, active, verified, non-discovery, non-aggregator
                # source_registry row PLUS an evidence_url or document_asset_id.
                # source_id IS NULL is NOT trusted (checkpost P1-5).
                src_id = e.get("source_id")
                if not src_id:
                    continue
                src = next((s for s in self.db.get("source_registry", []) if s.get("id") == src_id), None)
                if not src or not src.get("is_active") or not src.get("is_verified") \
                        or src.get("discovery_only") or src.get("source_type") == "aggregator":
                    continue
                if not (e.get("evidence_url") or e.get("document_asset_id")):
                    continue
                qualifying = True
                break
            if not qualifying:
                raise RuntimeError("missing_or_stale_evidence: candidate count has no matching, source-trusted primary evidence")

        row["reviewer_status"] = new_status
        row["reviewed_by"] = actor_id
        row["reviewed_at"] = "2026-07-03T00:00:00Z"
        if reviewer_notes is not None:
            row["reviewer_notes"] = reviewer_notes

        if new_status == "reviewed" and current_status == "pending_review":
            scope = (
                row.get("exam_id"), row.get("exam_cycle_id"), row.get("scope_kind"),
                row.get("exam_phase_id"), row.get("count_type"), row.get("reservation_category_id"),
            )
            for other in self.db.get("exam_candidate_counts", []):
                other_scope = (
                    other.get("exam_id"), other.get("exam_cycle_id"), other.get("scope_kind"),
                    other.get("exam_phase_id"), other.get("count_type"), other.get("reservation_category_id"),
                )
                if other is not row and other.get("is_current_published") and other_scope == scope:
                    other["is_current_published"] = False
                    other["superseded_at"] = "2026-07-03T00:00:00Z"
            row["is_current_published"] = True

        import uuid as _uuid

        audit_id = str(_uuid.uuid4())
        self.db.setdefault("admin_audit_logs", []).append({
            "id": audit_id, "actor_id": actor_id, "actor_email": actor_email,
            "admin_user_id": actor_id, "action": "candidate_count_status_transition",
            "entity_type": "exam_candidate_count", "entity_id": count_id,
            "old_value": {"status": expected_status}, "new_value": {"status": new_status},
            "notes": reviewer_notes,
        })
        return {
            "ok": True, "audit_id": audit_id, "count_id": count_id,
            "prev_status": expected_status, "new_status": new_status,
        }

    def _cms_reopen_candidate_count_for_edit(self, params: dict[str, Any]) -> dict[str, Any]:
        """Emulate cms_reopen_candidate_count_for_edit (migration 219):
        clone-to-draft, never mutates the published row in place."""
        import uuid as _uuid

        count_id = params.get("p_count_id")
        reviewer_notes = params.get("p_reviewer_notes")
        actor_id = params.get("p_actor_user_id")
        actor_email = params.get("p_actor_email")

        if not actor_id:
            raise RuntimeError("missing_actor_id: p_actor_user_id must not be NULL")
        if not (reviewer_notes or "").strip():
            raise RuntimeError("invalid_reviewer_notes: reviewer_notes required to reopen for edit")

        pub = next((r for r in self.db.get("exam_candidate_counts", []) if r.get("id") == count_id), None)
        if pub is None:
            raise RuntimeError(f"not_found: candidate count {count_id} does not exist")
        if pub.get("reviewer_status") not in ("reviewed", "locked"):
            raise RuntimeError("not_published: only a reviewed/locked row can be reopened for edit")

        new_row = dict(pub)
        new_row["id"] = str(_uuid.uuid4())
        new_row["reviewer_status"] = "draft"
        new_row["supersedes_id"] = pub["id"]
        new_row["version_no"] = (pub.get("version_no") or 1) + 1
        new_row["is_current_published"] = False
        new_row["superseded_at"] = None
        self.db.setdefault("exam_candidate_counts", []).append(new_row)
        self.db.setdefault("admin_audit_logs", []).append({
            "id": str(_uuid.uuid4()), "actor_id": actor_id, "actor_email": actor_email,
            "admin_user_id": actor_id, "action": "candidate_count_reopen_for_edit",
            "entity_type": "exam_candidate_count", "entity_id": count_id,
            "old_value": {"published_id": pub["id"]}, "new_value": {"draft_id": new_row["id"]},
            "notes": reviewer_notes,
        })
        return new_row

    # Transition matrix mirrors cms_review_quant_heuristic (migration 243):
    # pending is intake; needs_correction routes back to the author; a verified
    # heuristic can be reopened for correction; a rejected one back to pending.
    _QH_TRANSITIONS = {
        "pending": {"verified", "rejected", "needs_correction"},
        "needs_correction": {"pending", "rejected"},
        "verified": {"needs_correction"},
        "rejected": {"pending"},
    }

    def _cms_review_content_card(self, params: dict[str, Any]) -> dict[str, Any]:
        """Emulate cms_review_content_card (migration 291, carrying 246's shape):
        actor required, mandatory 8–500 char reason, dual CAS on expected_status
        AND expected_updated_at (content-revision token), target-status validation,
        transition matrix, verified→needs_correction notes gate, and an audit row
        carrying the reason."""
        import uuid as _uuid

        heuristic_id = params.get("p_card_id")
        expected_status = params.get("p_expected_status")
        expected_updated_at = params.get("p_expected_updated_at")
        new_status = params.get("p_new_status")
        reviewer_notes = params.get("p_reviewer_notes")
        reason = params.get("p_reason")
        actor_id = params.get("p_actor_user_id")
        actor_email = params.get("p_actor_email")

        if not actor_id:
            raise RuntimeError("missing_actor_id: p_actor_user_id must not be NULL")
        if not (reason or "").strip() or not (8 <= len((reason or "").strip()) <= 500):
            raise RuntimeError("invalid_reason: p_reason must be 8–500 characters")
        if expected_updated_at is None:
            raise RuntimeError("concurrent_modification: p_expected_updated_at (CAS token) is required")
        if new_status not in ("pending", "verified", "rejected", "needs_correction"):
            raise RuntimeError(f"invalid_target_status: {new_status} is not a recognised status")

        row = next((r for r in self.db.get("content_cards", []) if r.get("id") == heuristic_id), None)
        if row is None:
            raise RuntimeError(f"not_found: content_card {heuristic_id} does not exist")

        current_status = row.get("reviewer_status")
        if current_status != expected_status:
            raise RuntimeError(
                f"concurrent_modification: expected status={expected_status} but found {current_status}"
            )
        if row.get("updated_at") != expected_updated_at:
            raise RuntimeError("concurrent_modification: card content changed since read")
        if new_status not in self._QH_TRANSITIONS.get(current_status, set()):
            raise RuntimeError(f"transition_not_allowed: {current_status} -> {new_status} is not permitted")
        if current_status == "verified" and new_status == "needs_correction" and not (reviewer_notes or "").strip():
            raise RuntimeError("invalid_reviewer_notes: reviewer_notes required when reopening a verified card")

        row["reviewer_status"] = new_status
        row["reviewed_by"] = actor_id
        row["reviewed_at"] = "2026-07-12T00:00:00Z"
        row["updated_at"] = "2026-07-12T00:00:01Z"  # bump so a re-CAS with the old token fails
        if reviewer_notes is not None:
            row["reviewer_notes"] = reviewer_notes

        audit_id = str(_uuid.uuid4())
        self.db.setdefault("admin_audit_logs", []).append({
            "id": audit_id, "actor_id": actor_id, "actor_email": actor_email,
            "admin_user_id": actor_id, "action": "content_card_status_transition",
            "entity_type": "content_card", "entity_id": heuristic_id,
            "old_value": {"status": expected_status},
            "new_value": {"status": new_status, "reviewer_notes": reviewer_notes, "reason": reason.strip()},
            "notes": reason.strip(),
        })
        return {
            "ok": True, "audit_id": audit_id, "card_id": heuristic_id,
            "content_type": row.get("content_type"),
            "prev_status": expected_status, "new_status": new_status,
        }

    def _cms_set_content_card_active(self, params: dict[str, Any], activate: bool) -> dict[str, Any]:
        """Emulate cms_activate_content_card / cms_deactivate_content_card
        (migration 291, mirroring 226's writing-prompt lifecycle).

        Activation is a PRECONDITION MACHINE, not a toggle: all blockers are
        collected without short-circuit and a blocked activation is a NORMAL
        result carrying ``eligible=False``. CAS failure and a missing actor stay
        HARD errors, exactly as in the RPC.
        """
        import uuid as _uuid

        card_id = params.get("p_card_id")
        expected_updated_at = params.get("p_expected_updated_at")
        reason = params.get("p_reason")
        actor_id = params.get("p_actor_user_id")
        actor_email = params.get("p_actor_email")

        if not actor_id:
            raise RuntimeError("missing_actor_id: p_actor_user_id must not be NULL")
        if expected_updated_at is None:
            raise RuntimeError("concurrent_modification: stale_card — p_expected_updated_at (CAS token) is required")

        row = next((r for r in self.db.get("content_cards", []) if r.get("id") == card_id), None)
        if row is None:
            raise RuntimeError(f"not_found: content_card {card_id} does not exist")
        if row.get("updated_at") != expected_updated_at:
            raise RuntimeError("concurrent_modification: stale_card — card changed since read")

        reason_ok = bool((reason or "").strip()) and 8 <= len((reason or "").strip()) <= 500
        if not activate:
            # Deactivation has no eligibility machine; a bad reason is a hard error.
            if not reason_ok:
                raise RuntimeError("invalid_reason: p_reason must be 8–500 characters")
        else:
            blockers = []
            if not reason_ok:
                blockers.append("reason_required")
            if row.get("reviewer_status") != "verified":
                blockers.append("card_not_verified")
            if row.get("is_active") is True:
                blockers.append("already_active")
            if blockers:
                return {
                    "ok": True, "eligible": False, "blockers": blockers,
                    "card_id": card_id, "content_type": row.get("content_type"),
                }

        row["is_active"] = activate
        row["updated_at"] = "2026-07-12T00:00:02Z"
        audit_id = str(_uuid.uuid4())
        self.db.setdefault("admin_audit_logs", []).append({
            "id": audit_id, "actor_id": actor_id, "actor_email": actor_email,
            "admin_user_id": actor_id,
            "action": "content_card_activated" if activate else "content_card_deactivated",
            "entity_type": "content_card", "entity_id": card_id,
            "old_value": {"is_active": not activate},
            "new_value": {"is_active": activate, "content_type": row.get("content_type"),
                          "reason": (reason or "").strip()},
            "notes": (reason or "").strip(),
        })
        result = {
            "ok": True, "audit_id": audit_id, "card_id": card_id,
            "content_type": row.get("content_type"), "is_active": activate,
        }
        if activate:
            result.update({"eligible": True, "blockers": []})
        return result

    def _apply_mock_mastery_delta(self, params: dict[str, Any]) -> dict[str, Any]:
        """Emulate the atomic, idempotent mastery-apply function (migration 145).

        Mirrors the PL/pgSQL: skip when an audit row already exists for
        (user, topic, attempt); otherwise read mastery (default 50), apply the
        [0,100] clamp, write mastery, and append the audit row.
        """
        import uuid as _uuid

        user_id = params.get("p_user_id")
        topic_id = params.get("p_topic_id")
        attempt_id = params.get("p_attempt_id")
        delta_db = float(params.get("p_delta_db") or 0)
        reason = params.get("p_reason") or "mock_submit"

        audit = self.db.setdefault("user_topic_mastery_audit", [])
        for r in audit:
            if r.get("user_id") == user_id and r.get("topic_id") == topic_id and r.get("attempt_id") == attempt_id:
                return {"applied": False, "reason": "already_applied"}

        mastery = self.db.setdefault("user_topic_mastery", [])
        row = None
        for r in mastery:
            if r.get("user_id") == user_id and r.get("topic_id") == topic_id and not r.get("exam_id") and not r.get("exam_phase_id"):
                row = r
                break
        current = float(row.get("mastery_score")) if row is not None and row.get("mastery_score") is not None else 50.0
        new_value = max(0.0, min(100.0, current + delta_db))
        if row is None:
            mastery.append({"id": str(_uuid.uuid4()), "user_id": user_id, "topic_id": topic_id, "mastery_score": new_value})
        else:
            row["mastery_score"] = new_value

        audit.append({
            "id": str(_uuid.uuid4()), "user_id": user_id, "topic_id": topic_id, "attempt_id": attempt_id,
            "before_mastery_db": current, "after_mastery_db": new_value, "delta_applied_db": delta_db, "reason": reason,
        })
        return {"applied": True, "before": current, "after": new_value, "delta": delta_db}

    def _apply_mock_review_mastery_delta(self, params: dict[str, Any]) -> dict[str, Any]:
        """Emulate apply_mock_review_mastery_delta (migration 339): the attempt
        RPC keyed on (user, topic, mock_test) instead of (user, topic, attempt)."""
        import uuid as _uuid

        user_id = params.get("p_user_id")
        topic_id = params.get("p_topic_id")
        mock_test_id = params.get("p_mock_test_id")
        delta_db = float(params.get("p_delta_db") or 0)
        reason = params.get("p_reason") or "mock_review"

        audit = self.db.setdefault("user_topic_mastery_audit", [])
        for r in audit:
            if r.get("user_id") == user_id and r.get("topic_id") == topic_id and r.get("mock_test_id") == mock_test_id:
                return {"applied": False, "reason": "already_applied"}

        mastery = self.db.setdefault("user_topic_mastery", [])
        row = None
        for r in mastery:
            if r.get("user_id") == user_id and r.get("topic_id") == topic_id and not r.get("exam_id") and not r.get("exam_phase_id"):
                row = r
                break
        current = float(row.get("mastery_score")) if row is not None and row.get("mastery_score") is not None else 50.0
        new_value = max(0.0, min(100.0, current + delta_db))
        if row is None:
            mastery.append({"id": str(_uuid.uuid4()), "user_id": user_id, "topic_id": topic_id, "mastery_score": new_value})
        else:
            row["mastery_score"] = new_value

        audit.append({
            "id": str(_uuid.uuid4()), "user_id": user_id, "topic_id": topic_id, "attempt_id": None,
            "mock_test_id": mock_test_id, "before_mastery_db": current, "after_mastery_db": new_value,
            "delta_applied_db": delta_db, "reason": reason,
        })
        return {"applied": True, "before": current, "after": new_value, "delta": delta_db}

    def _inc(self, table: str, row_id: Any, col: str, delta: int, floor_at_zero: bool = False) -> int | None:
        for r in self.db.get(table, []):
            if r.get("id") == row_id:
                new_val = (r.get(col) or 0) + (delta or 0)
                if floor_at_zero and new_val < 0:
                    new_val = 0
                r[col] = new_val
                return new_val
        return None
