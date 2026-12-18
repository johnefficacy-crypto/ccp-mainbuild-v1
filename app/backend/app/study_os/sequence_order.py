"""Signed sequence answers for ordering PYQs (parajumbles, Logical Order).

The corpus stores a parajumble as a 4-option MCQ: ``pyq_options`` carries the
correct OPTION ("B A D C"), never the correct ORDER as data. A drag-to-reorder
drill therefore has nothing to grade against unless the order is written down
and reviewed. ``scripts/backfill_sequence_order.py`` derives it offline, puts
every derivation on a review worksheet, and on ``--apply --confirm`` writes the
reviewed record to ``pyq_questions.metadata.correct_order``.

This module is the runtime side of that contract and deliberately does NO
parsing of question text or option text. It only accepts a record that:

  * is ``verified`` and carries a ``digest`` that matches its own content
    (a hand-edited or half-written record is refused, not trusted),
  * names segment labels, a correct order and a per-option order that are all
    permutations of the same label set, with no two options naming one order,
  * agrees with the answer key actually frozen into the attempt: the bank's
    correct option must be the record's ``correct_pyq_option_id`` and its order
    must equal ``order``.

Anything else yields ``None`` and the question renders as a plain MCQ — the
learner never sees an order marked right that the answer key does not back.

Authored records (EWP-SW-2, SW2-c). An authored bank row (no
``pyq_question_id``) may carry the same kind of record in its OWN
``mock_question_bank.metadata.correct_order``. It differs from a PYQ record
only in what it is bound to: the corpus id (``metadata.corpus_id``) instead of
the PYQ id, per-option orders keyed by ``option_index`` (``"0"``..``"3"``)
instead of PYQ option ids, and ``correct_option_index`` instead of
``correct_pyq_option_id``. :func:`authored_sequence_digest` binds all of them.
At freeze the frozen MCQ key must name the same ``option_index``, or the item
renders as a plain MCQ: the MCQ key always wins. The corpus builder calls
:func:`build_authored_record`, so the digest has one implementation here too.
PYQ records, their digest and their frozen block are unchanged.

Stdlib only: the backfill script loads this file by path so the digest is
computed by exactly one implementation on both sides.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

METADATA_KEY = "correct_order"
RECORD_VERSION = 1
MIN_SEGMENTS = 2


def _canonical(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sequence_digest(
    *,
    pyq_question_id: str,
    order: list[str],
    segments: list[dict],
    lead: str,
    tail: str,
    option_orders: dict[str, list[str]],
    correct_pyq_option_id: str,
) -> str:
    """Digest binding a reviewed order to the question, its segments and its key."""
    body = {
        "pyq_question_id": str(pyq_question_id),
        "order": list(order),
        "segments": [{"label": s["label"], "text": s["text"]} for s in segments],
        "lead": lead or "",
        "tail": tail or "",
        "option_orders": {str(k): list(v) for k, v in option_orders.items()},
        "correct_pyq_option_id": str(correct_pyq_option_id),
    }
    return "sha256:" + hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def record_digest(record: dict, pyq_question_id: str) -> str:
    return sequence_digest(
        pyq_question_id=pyq_question_id,
        order=record.get("order") or [],
        segments=record.get("segments") or [],
        lead=record.get("lead") or "",
        tail=record.get("tail") or "",
        option_orders=record.get("option_orders") or {},
        correct_pyq_option_id=record.get("correct_pyq_option_id") or "",
    )


def _is_permutation(seq: Any, labels: list[str]) -> bool:
    return isinstance(seq, list) and len(seq) == len(labels) and sorted(seq) == sorted(labels)


def _shape_ok(record: dict, correct_key: str | None) -> bool:
    """The checks shared by PYQ and authored records: verified, version,
    segments, a correct order and per-option orders over one label set, no two
    options naming one order, and the correct option's order equal to
    ``order``. ``correct_key`` is the record's correct option key as a string."""
    if record.get("version") != RECORD_VERSION or record.get("verified") is not True:
        return False
    segments = record.get("segments")
    order = record.get("order")
    option_orders = record.get("option_orders")
    if not isinstance(segments, list) or len(segments) < MIN_SEGMENTS:
        return False
    if not all(isinstance(s, dict) and isinstance(s.get("label"), str) and isinstance(s.get("text"), str)
               and s["label"] and s["text"].strip() for s in segments):
        return False
    labels = [s["label"] for s in segments]
    if len(set(labels)) != len(labels):
        return False
    if not _is_permutation(order, labels):
        return False
    if not isinstance(option_orders, dict) or not option_orders or not correct_key:
        return False
    if not all(_is_permutation(v, labels) for v in option_orders.values()):
        return False
    # Two options naming the same order would make a learner's arrangement
    # ambiguous to submit — refuse rather than guess which one they meant.
    if len({tuple(v) for v in option_orders.values()}) != len(option_orders):
        return False
    return option_orders.get(correct_key) == order


def validate_record(record: Any, pyq_question_id: str | None) -> bool:
    """True only for a complete, verified, self-consistent, untampered record."""
    if not isinstance(record, dict) or not pyq_question_id:
        return False
    correct_pyq = record.get("correct_pyq_option_id")
    if not _shape_ok(record, str(correct_pyq) if correct_pyq else None):
        return False
    return record.get("digest") == record_digest(record, str(pyq_question_id))


def freeze_sequence(
    record: Any,
    *,
    pyq_question_id: str | None,
    options: list[dict],
    correct_option_id: str | None,
) -> dict | None:
    """Sequence block frozen into ``question_snapshot`` — or None (plain MCQ).

    ``options`` are the BANK options being frozen (each carries the projected
    ``pyq_option_id``, migration 307). Per-option orders are re-keyed from pyq
    option ids to bank option ids so the attempt API never needs pyq lineage to
    submit an arrangement as the matching option.
    """
    if not validate_record(record, pyq_question_id):
        return None
    option_orders = record["option_orders"]
    by_bank_id: dict[str, list[str]] = {}
    for o in options or []:
        pyq_opt = o.get("pyq_option_id")
        if not pyq_opt or str(pyq_opt) not in option_orders:
            # An option the reviewed record never saw (re-keyed, re-projected,
            # or pre-307 without lineage): the mapping is no longer the one a
            # human signed, so drop to MCQ.
            return None
        by_bank_id[str(o["id"])] = list(option_orders[str(pyq_opt)])
    if len(by_bank_id) != len(option_orders):
        return None
    correct = next((o for o in options if str(o.get("id")) == str(correct_option_id)), None)
    if correct is None or str(correct.get("pyq_option_id")) != str(record["correct_pyq_option_id"]):
        # The answer key moved after review. The key wins; the order is stale.
        return None
    return {
        "lead": record.get("lead") or "",
        "tail": record.get("tail") or "",
        "segments": [{"label": s["label"], "text": s["text"]} for s in record["segments"]],
        "option_orders": by_bank_id,
        "correct_order": list(record["order"]),
    }


# ── authored records (EWP-SW-2, SW2-c) ─────────────────────────────────────────

def authored_sequence_digest(
    *,
    corpus_id: str,
    order: list[str],
    segments: list[dict],
    lead: str,
    tail: str,
    option_orders: dict[str, list[str]],
    correct_option_index: int,
    accepted_orders: list[list[str]],
) -> str:
    """Digest binding an authored order to its corpus id, segments, per-option
    orders (keyed by ``option_index``), correct ``option_index`` and every
    accepted order (EWP-SW-2-FIX1, SW2F-a). A separate
    body (``kind: authored``) from :func:`sequence_digest`, so a PYQ digest can
    never validate an authored record or the reverse."""
    body = {
        "kind": "authored",
        "corpus_id": str(corpus_id),
        "order": list(order),
        "segments": [{"label": s["label"], "text": s["text"]} for s in segments],
        "lead": lead or "",
        "tail": tail or "",
        "option_orders": {str(k): list(v) for k, v in option_orders.items()},
        "correct_option_index": int(correct_option_index),
        "accepted_orders": [list(o) for o in accepted_orders],
    }
    return "sha256:" + hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def _option_index(value: Any) -> int | None:
    """``value`` as a non-negative int option index, or None (bools refused)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def authored_record_digest(record: dict, corpus_id: str) -> str:
    return authored_sequence_digest(
        corpus_id=corpus_id,
        order=record.get("order") or [],
        segments=record.get("segments") or [],
        lead=record.get("lead") or "",
        tail=record.get("tail") or "",
        option_orders=record.get("option_orders") or {},
        correct_option_index=_option_index(record.get("correct_option_index")) or 0,
        accepted_orders=record.get("accepted_orders") if isinstance(record.get("accepted_orders"), list) else [],
    )


def build_authored_record(
    *,
    corpus_id: str,
    segments: list[dict],
    order: list[str],
    option_orders: dict[str, list[str]],
    correct_option_index: int,
    accepted_orders: list[list[str]],
    lead: str = "",
    tail: str = "",
) -> dict:
    """A complete, digest-signed authored record — what the corpus builder
    writes to ``metadata.correct_order``. Raises ``ValueError`` when the record
    would not validate, so a builder can never write one the runtime refuses."""
    record = {
        "version": RECORD_VERSION,
        "verified": True,
        "lead": lead or "",
        "tail": tail or "",
        "segments": [{"label": s["label"], "text": s["text"]} for s in segments],
        "order": list(order),
        "option_orders": {str(k): list(v) for k, v in option_orders.items()},
        "correct_option_index": correct_option_index,
        "accepted_orders": [list(o) for o in accepted_orders],
    }
    record["digest"] = authored_record_digest(record, corpus_id)
    if not validate_authored_record(record, corpus_id):
        raise ValueError(f"{corpus_id}: authored sequence record does not validate")
    return record


def validate_authored_record(record: Any, corpus_id: str | None) -> bool:
    """True only for a complete, verified, self-consistent, untampered authored
    record whose per-option keys are option indices ``"0"``..``"n-1"``."""
    if not isinstance(record, dict) or not corpus_id:
        return False
    correct = _option_index(record.get("correct_option_index"))
    option_orders = record.get("option_orders")
    if correct is None or not isinstance(option_orders, dict):
        return False
    if set(option_orders) != {str(i) for i in range(len(option_orders))}:
        return False
    if not _shape_ok(record, str(correct)):
        return False
    if not _accepted_orders_ok(record, str(correct)):
        return False
    return record.get("digest") == authored_record_digest(record, str(corpus_id))


def _accepted_orders_ok(record: dict, correct_key: str) -> bool:
    """SW2F-a/d: ``accepted_orders`` is a non-empty list of distinct label
    permutations that includes ``order``, and no option other than the keyed
    one names an accepted order — an option may never be a second correct
    answer."""
    accepted = record.get("accepted_orders")
    if not isinstance(accepted, list) or not accepted:
        return False
    labels = [s["label"] for s in record["segments"]]
    if not all(_is_permutation(o, labels) for o in accepted):
        return False
    keys = {tuple(o) for o in accepted}
    if len(keys) != len(accepted) or tuple(record["order"]) not in keys:
        return False
    return all(
        k == correct_key or tuple(o) not in keys
        for k, o in record["option_orders"].items()
    )


def authored_record_of(row: Any) -> tuple[Any, str | None]:
    """``(metadata.correct_order, metadata.corpus_id)`` of an authored bank row,
    or ``(None, None)`` for a PYQ row or a row without a record."""
    if not isinstance(row, dict) or row.get("pyq_question_id"):
        return None, None
    meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
    record = meta.get(METADATA_KEY)
    if record is None:
        return None, None
    corpus_id = meta.get("corpus_id")
    return record, (str(corpus_id) if corpus_id else None)


def freeze_authored_sequence(
    record: Any,
    *,
    corpus_id: str | None,
    options: list[dict],
    correct_option_id: str | None,
) -> dict | None:
    """Sequence block for an authored row — or None (plain MCQ).

    Per-option orders are re-keyed from ``option_index`` to the frozen bank
    option ids, so the attempt API submits an arrangement as the matching
    option exactly as for a PYQ. The frozen correct option must carry the
    record's ``correct_option_index``; otherwise the key moved and wins."""
    if not validate_authored_record(record, corpus_id):
        return None
    option_orders = record["option_orders"]
    by_bank_id: dict[str, list[str]] = {}
    for o in options or []:
        idx = _option_index(o.get("option_index"))
        if idx is None or str(idx) not in option_orders:
            return None
        by_bank_id[str(o["id"])] = list(option_orders[str(idx)])
    if len(by_bank_id) != len(option_orders):
        return None
    correct = next((o for o in options if str(o.get("id")) == str(correct_option_id)), None)
    if correct is None or _option_index(correct.get("option_index")) != record["correct_option_index"]:
        return None
    return {
        "lead": record.get("lead") or "",
        "tail": record.get("tail") or "",
        "segments": [{"label": s["label"], "text": s["text"]} for s in record["segments"]],
        "option_orders": by_bank_id,
        "correct_order": list(record["order"]),
        # EWP-SW-2-FIX1: every order that grades as the keyed option. Private:
        # an accepted order that no option names maps to the key, so it is
        # used only by the server (resolve_arrangement) and revealed after a
        # check, never in the public view.
        "kind": "authored",
        "accepted_orders": [list(o) for o in record["accepted_orders"]],
    }


def is_valid_arrangement(frozen: Any, arrangement: Any) -> bool:
    """True when ``arrangement`` is a permutation of the frozen segment labels
    (each label once, nothing else). EWP-SW-2-FIX2 (SW2F2-b): an authored
    item saves any such arrangement, right or wrong, without resolving it."""
    if not isinstance(frozen, dict) or not isinstance(arrangement, list):
        return False
    if not all(isinstance(x, str) for x in arrangement):
        return False
    labels = [s.get("label") for s in frozen.get("segments") or [] if isinstance(s, dict)]
    return bool(labels) and _is_permutation(arrangement, labels) and len(set(arrangement)) == len(labels)


def resolve_arrangement(frozen: Any, arrangement: Any) -> str | None:
    """The bank option id a submitted arrangement answers, or None.

    SW2F-b: an exact match with an option's order is that option; otherwise
    an arrangement among the frozen ``accepted_orders`` is the keyed option
    (the option whose order is ``correct_order``). A PYQ block carries no
    ``accepted_orders``, so it resolves by exact option match only — the same
    answer the client-side match gave. Anything that is not a permutation of
    the segment labels resolves to None."""
    if not isinstance(frozen, dict) or not isinstance(arrangement, list):
        return None
    if not all(isinstance(x, str) for x in arrangement):
        return None
    labels = [s.get("label") for s in frozen.get("segments") or [] if isinstance(s, dict)]
    if not labels or not _is_permutation(arrangement, labels):
        return None
    option_orders = frozen.get("option_orders") or {}
    target = list(arrangement)
    for option_id, order in option_orders.items():
        if list(order or []) == target:
            return str(option_id)
    accepted = frozen.get("accepted_orders")
    if not isinstance(accepted, list) or target not in [list(o) for o in accepted]:
        return None
    correct = list(frozen.get("correct_order") or [])
    return next((str(oid) for oid, order in option_orders.items() if list(order or []) == correct), None)


def public_sequence(frozen: Any) -> dict | None:
    """The pre-submit view: segments and per-option orders, never the answer.

    Per-option orders restate option text the learner already sees, so they
    reveal nothing; ``correct_order`` stays in the snapshot until review.
    """
    if not isinstance(frozen, dict) or not frozen.get("segments"):
        return None
    out = {
        "lead": frozen.get("lead") or "",
        "tail": frozen.get("tail") or "",
        "segments": frozen.get("segments") or [],
        "option_orders": frozen.get("option_orders") or {},
    }
    # EWP-SW-2-FIX1: which wording a refused arrangement gets. Only an
    # authored block carries it, so a PYQ public view is unchanged; never
    # ``accepted_orders`` or ``correct_order``.
    if frozen.get("kind") == "authored":
        out["kind"] = "authored"
    return out
