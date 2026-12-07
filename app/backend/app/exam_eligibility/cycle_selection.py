"""Which notification governs an exam's verdicts (ELIG-2, decision ELIG-D12 A').

One shared choice for the evaluator and the public rules route:

  * a VERIFIED cycle in an operational state (expected / open / active) governs
    — the most recent ``notification_date`` first. Basis ``current_notification``;
  * otherwise the most recent VERIFIED ``completed`` cycle governs. Basis
    ``latest_notification``: the verdict is what the last notification said, not
    a promise about the next one;
  * otherwise nothing governs.

``cancelled`` and ``closed`` cycles never govern. Nothing here projects a date
forward: a fallback verdict is still measured on the completed cycle's own
dates.

The same module compares the governing cycle's verified rules with the previous
verified cycle's (changed-rule flags).
"""
from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any, Iterable, Mapping
from zoneinfo import ZoneInfo

from app.exam_eligibility.value_json import rule_discriminator

CURRENT_CYCLE_STATUSES: tuple[str, ...] = ("expected", "open", "active")
FALLBACK_CYCLE_STATUS = "completed"
#: Every status a governing (or previous, for the changed-rule flags) cycle may have.
GOVERNING_CYCLE_STATUSES: tuple[str, ...] = CURRENT_CYCLE_STATUSES + (FALLBACK_CYCLE_STATUS,)

BASIS_CURRENT = "current_notification"
BASIS_LATEST = "latest_notification"


def cycle_order_key(cycle: Mapping[str, Any]) -> tuple[str, str]:
    """Most recent notification wins; ties break on id (stable)."""
    return (str(cycle.get("notification_date") or ""), str(cycle.get("id")))


def basis_for_status(status: Any) -> str | None:
    if status in CURRENT_CYCLE_STATUSES:
        return BASIS_CURRENT
    if status == FALLBACK_CYCLE_STATUS:
        return BASIS_LATEST
    return None


def select_governing_cycle(
    cycles: Iterable[Mapping[str, Any]],
) -> tuple[dict[str, Any] | None, str | None]:
    """``(cycle, basis)`` for one exam's VERIFIED cycles; ``(None, None)`` when
    none can govern. Rows that are not verified are ignored (defence in depth);
    a row with no ``reviewer_status`` is NOT verified."""
    verified = [dict(c) for c in cycles if c.get("reviewer_status") == "verified"]
    current = [c for c in verified if c.get("status") in CURRENT_CYCLE_STATUSES]
    if current:
        return max(current, key=cycle_order_key), BASIS_CURRENT
    completed = [c for c in verified if c.get("status") == FALLBACK_CYCLE_STATUS]
    if completed:
        return max(completed, key=cycle_order_key), BASIS_LATEST
    return None, None


def previous_cycle(
    cycles: Iterable[Mapping[str, Any]], governing: Mapping[str, Any] | None
) -> dict[str, Any] | None:
    """The verified cycle notified just before ``governing`` (same exam), or
    ``None``. Only cycles that could themselves govern are compared."""
    if governing is None:
        return None
    pivot = cycle_order_key(governing)
    older = [
        dict(c) for c in cycles
        if c.get("reviewer_status") == "verified"
        and c.get("status") in GOVERNING_CYCLE_STATUSES
        and str(c.get("id")) != str(governing.get("id"))
        and cycle_order_key(c) < pivot
    ]
    return max(older, key=cycle_order_key) if older else None


# ── pending newer cycle (ELIG-UI-2) ─────────────────────────────────────────

_IST = ZoneInfo("Asia/Kolkata")


def today_ist() -> date:
    return datetime.now(_IST).date()


def _day(value: Any) -> str:
    return str(value or "")[:10]


def _is_newer(cycle: Mapping[str, Any], than: Mapping[str, Any]) -> bool:
    """Later notification date; the later year when either date is missing."""
    a, b = _day(cycle.get("notification_date")), _day(than.get("notification_date"))
    if a and b:
        return a > b
    try:
        return int(cycle.get("year")) > int(than.get("year"))
    except (TypeError, ValueError):
        return False


def pending_newer_cycle(
    cycles: Iterable[Mapping[str, Any]],
    governing: Mapping[str, Any] | None,
    cycle_ids_with_rules: Iterable[Any],
    *,
    today: date | None = None,
    require_verified_cycle: bool = True,
) -> dict[str, Any] | None:
    """The newest notified cycle of the same exam that is newer than
    ``governing`` and has no verified eligibility rules yet, or ``None``.

    A cycle counts when its status is expected / open / active, its
    ``notification_date`` is on or before ``today`` (Asia/Kolkata) — a
    calendar-only cycle with a future date never counts — it is newer than the
    governing cycle, and none of its eligibility rules is verified. Learner
    payloads pass only verified cycle rows (``require_verified_cycle``): the
    cycle's name, date and URL are shown, never any of its rules.
    """
    if governing is None:
        return None
    cutoff = (today or today_ist()).isoformat()
    with_rules = {str(c) for c in cycle_ids_with_rules}
    found = [
        dict(c) for c in cycles
        if c.get("status") in CURRENT_CYCLE_STATUSES
        and (not require_verified_cycle or c.get("reviewer_status") == "verified")
        and str(c.get("id")) != str(governing.get("id"))
        and str(c.get("id")) not in with_rules
        and _day(c.get("notification_date"))
        and _day(c.get("notification_date")) <= cutoff
        and _is_newer(c, governing)
    ]
    return max(found, key=cycle_order_key) if found else None


def basis_cycle(cycle: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if cycle is None:
        return None
    return {
        "id": cycle.get("id"),
        "cycle_name": cycle.get("cycle_name"),
        "year": cycle.get("year"),
        "notification_date": cycle.get("notification_date"),
    }


# ── changed-rule flags ──────────────────────────────────────────────────────

_CATEGORY = {"sc": "SC", "st": "ST", "obc": "OBC", "ews": "EWS", "general": "General"}
_RELAXATION_KIND = {
    "pwbd": "PwBD", "ex_serviceman": "ex-servicemen", "experience": "experience",
    "qualification": "qualification", "gender": "gender", "other": "other",
}
_RULE_LABEL = {
    "dob_window": "age window",
    "reserved_posts": "reserved posts",
    "marks_policy": "marks policy",
    "qualification_as_on": "qualification cut-off date",
    "result_awaited_policy": "result-awaited policy",
    "experience_requirement": "experience requirement",
    "application_limit": "application limit",
    "education_min_level": "minimum qualification",
    "min_percentage": "minimum marks",
    "discipline": "discipline",
    "certification": "certification",
    "qualification_combination": "qualification",
    "age_min": "minimum age",
    "age_max": "maximum age",
    "attempts_max": "number of attempts",
    "experience_min_years": "minimum experience",
    "nationality": "nationality",
}


def rule_identity(rule: Mapping[str, Any]) -> tuple:
    """What makes two rules "the same rule" across cycles: stream (or
    cycle-wide), scope, rule_type and — for an age relaxation — its kind,
    category, qualification and label."""
    stream = str(rule["stream_id"]) if rule.get("stream_id") else None
    key: tuple = (stream, rule.get("scope"), rule.get("rule_type"))
    v = rule.get("value_json") if isinstance(rule.get("value_json"), dict) else {}
    if rule.get("rule_type") == "age_relaxation":
        key += (v.get("kind"), v.get("category"), v.get("qualification"), v.get("label"))
        if v.get("region") is not None:  # migration 322
            key += (v["region"],)
        return key
    # Migration 322: per-region posts, per-stage standards, per-language and
    # per-level requirements are separate rules.
    disc = rule_discriminator(rule.get("rule_type"), v)
    return key + (disc,) if disc else key


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def _num(value: Any) -> Any:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return value


def rule_value(rule: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "value_num": rule.get("value_num"),
        "value_text": rule.get("value_text"),
        "value_json": rule.get("value_json"),
    }


def same_value(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    return (
        _num(a.get("value_num")) == _num(b.get("value_num"))
        and (a.get("value_text") or None) == (b.get("value_text") or None)
        and _canonical(a.get("value_json")) == _canonical(b.get("value_json"))
    )


def rule_label(rule: Mapping[str, Any]) -> str:
    rule_type = rule.get("rule_type")
    if rule_type == "age_relaxation":
        v = rule.get("value_json") if isinstance(rule.get("value_json"), dict) else {}
        who = v.get("label") or v.get("qualification")
        if not who:
            parts = [_CATEGORY.get(v.get("category"), ""), _RELAXATION_KIND.get(v.get("kind"), "")]
            who = " ".join(p for p in parts if p)
        return f"age relaxation ({who})" if who else "age relaxation"
    label = _RULE_LABEL.get(rule_type, str(rule_type or "rule").replace("_", " "))
    scope = rule.get("scope")
    return f"{label} ({str(scope).upper()})" if scope and scope != "all" else label


def compare_rules(
    current: Iterable[Mapping[str, Any]], previous: Iterable[Mapping[str, Any]]
) -> dict[str, Any]:
    """Diff two cycles' verified rules.

    ``{"changed": {identity: previous_rule}, "removed": [previous_rule, ...]}``
    — ``changed`` holds every CURRENT rule whose value differs from the previous
    cycle's rule of the same identity, or that the previous cycle did not have
    (``previous_rule`` is then ``None``); ``removed`` holds previous rules the
    current cycle no longer carries.
    """
    prev = {rule_identity(r): r for r in previous}
    changed: dict[tuple, Mapping[str, Any] | None] = {}
    seen: set[tuple] = set()
    for rule in current:
        key = rule_identity(rule)
        seen.add(key)
        old = prev.get(key)
        if old is None:
            changed[key] = None
        elif not same_value(rule, old):
            changed[key] = old
    removed = [r for k, r in prev.items() if k not in seen]
    return {"changed": changed, "removed": removed}
