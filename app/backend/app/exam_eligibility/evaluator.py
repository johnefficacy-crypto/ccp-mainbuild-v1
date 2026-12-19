"""Exam-level baseline eligibility evaluator.

Reads the verified rows from ``exam_eligibility_rules`` and a small slice
of the user's profile and decides one of four outcomes per exam:

  * ``eligible``     — every applicable rule passes on the data we have.
  * ``conditional``  — every rule we *could* check passes, but at least
                       one applicable rule needs a field we don't have yet.
  * ``not_eligible`` — at least one is_knockout rule fails on data we have.
  * ``unknown``      — no rule is checkable yet (no profile data overlaps
                       with any applicable rule).

The four states map to the product decision discussed in the spec: only
``eligible`` and ``conditional`` are shown to users at onboarding; the
others either drop trust (``not_eligible``) or carry no signal yet
(``unknown``).

This module never writes data, never decides verdicts at the recruitment
level, and never raises into a request — its caller wraps any DB error.
"""
from __future__ import annotations

import logging
import re
from datetime import date
from typing import Any, Iterable

from cachetools import TTLCache

from app.eligibility import marks as marks_mod
from app.exam_eligibility import schema2

logger = logging.getLogger("career_copilot.exam_eligibility.evaluator")


# Verified rules change rarely (admin-mutable, but only on approval). A
# 10-minute in-process cache cuts the dashboard fan-out cost without
# making stale data outlive a reviewer's edit by more than the TTL.
# Admin writers in ``app/api/admin_exam_eligibility.py`` must call
# :func:`invalidate_eligibility_rules_cache` after they mutate the
# table.
_RULES_CACHE: TTLCache = TTLCache(maxsize=128, ttl=600)
# ELIG-UI-2: notified cycles (for the "a newer notification is out" notice),
# same TTL and invalidation as the rules. A verified rule of the new cycle is
# still seen at once — the cycle-rule read stays fresh.
_NOTIFIED_CYCLES_CACHE: TTLCache = TTLCache(maxsize=128, ttl=600)


def invalidate_eligibility_rules_cache() -> None:
    """Drop the verified-rules cache. Call after admin writes."""
    _RULES_CACHE.clear()
    _NOTIFIED_CYCLES_CACHE.clear()


# Ordered enum used by the ``education_min_level`` rule. A user with the
# value at index N satisfies any rule asking for level at index ≤ N.
_EDUCATION_LEVEL_ORDER: tuple[str, ...] = (
    "10th",
    "12th",
    "diploma",
    "graduation",
    "post_graduation",
    "phd",
)


def _education_rank(level: str | None) -> int | None:
    if not level:
        return None
    try:
        return _EDUCATION_LEVEL_ORDER.index(level.lower().strip())
    except ValueError:
        return None


def _age_in_years(dob: str | None, reference: date | None = None) -> int | None:
    if not dob:
        return None
    try:
        born = date.fromisoformat(str(dob)[:10])
    except ValueError:
        return None
    ref = reference or date.today()
    years = ref.year - born.year - ((ref.month, ref.day) < (born.month, born.day))
    return years


def _as_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _resolve_cutoff_date(rule: dict[str, Any], cycle: dict[str, Any] | None) -> date | None:
    """The official date age is measured on for a cycle-scoped age rule.

    * ``fixed_date``         → the rule's own ``cutoff_date`` (self-contained and
                               authoritative; no cycle source needed).
    * ``cycle_notification`` → the authoritative cycle's ``notification_date``.

    Returns ``None`` when the basis is absent/unrecognised, a ``fixed_date`` rule
    carries no date, or a ``cycle_notification`` rule has no authoritative cycle
    (the caller passes only migration-261 ``verified``, current ``exam_cycles`` it
    vouches for). A ``None`` here tells the evaluator to leave the age rule
    unevaluated so the cycle verdict preserves ``unknown`` rather than measuring
    against ``date.today()``.
    """
    basis = _normalize_text(rule.get("cutoff_date_basis"))
    if basis == "fixed_date":
        return _as_date(rule.get("cutoff_date"))
    if basis == "cycle_notification":
        if not cycle:
            return None
        return _as_date(cycle.get("notification_date"))
    return None


def _normalize_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    return text or None


def _user_scopes(profile: dict[str, Any]) -> list[str]:
    """Scopes that potentially apply to this user, most-specific first.

    For category-driven rules, the most specific scope wins. PWD overrides
    category (matches the typical product policy of "PWD relaxation is
    more lenient than category relaxation").
    """
    scopes: list[str] = []
    pwbd = _normalize_text(profile.get("pwbd_status"))
    is_pwd = pwbd not in (None, "", "none", "no", "false")
    if is_pwd:
        scopes.append("pwd")
    cat = _normalize_text(profile.get("category"))
    if cat == "obc" and schema2.is_obc_creamy_layer(profile):
        # ELIG-TEST-1 F1: the OBC creamy layer is not entitled to OBC rows.
        cat = "general"
    if cat in {"general", "obc", "sc", "st", "ews"}:
        scopes.append(cat)
    if profile.get("ex_serviceman"):
        scopes.append("ex_serviceman")
    gender = _normalize_text(profile.get("gender"))
    if gender in {"female", "woman", "women"}:
        scopes.append("women")
    # ELIG-FIX-3: third gender candidates' own rows (e.g. a relaxed minimum mark).
    if schema2.gender(profile) == "transgender":
        scopes.append("transgender")
    # ``all`` is always a fallback.
    scopes.append("all")
    return scopes


def _pick_rule(
    rules: list[dict[str, Any]], rule_type: str, user_scopes: Iterable[str]
) -> dict[str, Any] | None:
    """Return the rule whose scope best matches the user, or None.

    Walks ``user_scopes`` in most-specific-first order; the first rule
    found wins. Falls through to ``all`` as the implicit baseline if
    nothing more specific was set up.
    """
    by_scope = {r.get("scope"): r for r in rules if r.get("rule_type") == rule_type}
    for scope in user_scopes:
        if scope in by_scope:
            return by_scope[scope]
    return None


def attempts_limit(
    rules: list[dict[str, Any]], user_scopes: Iterable[str]
) -> dict[str, Any]:
    """The attempts limit for one aspirant: ``{rows, unlimited, limit}``.

    The MOST LENIENT ``attempts_max`` row among the user's scopes wins;
    ``value_text='unlimited'`` beats any number (ELIG-1 design lock).
    ``limit`` is ``None`` when unlimited or when no row carries a number.
    Shared by the verdict and the personal-requirements read (ELIG-UI-1), so
    the number shown is the number judged.
    """
    scopes = list(user_scopes)
    rows = [r for r in rules if r.get("rule_type") == "attempts_max" and r.get("scope") in scopes]
    if any(_normalize_text(r.get("value_text")) == "unlimited" for r in rows):
        return {"rows": rows, "unlimited": True, "limit": None}
    limits = []
    for r in rows:
        try:
            limits.append(int(r["value_num"]))
        except (KeyError, TypeError, ValueError):
            continue
    return {"rows": rows, "unlimited": False, "limit": max(limits) if limits else None}


def _rules_for_stream(
    rules: list[dict[str, Any]], stream_id: str | None
) -> list[dict[str, Any]]:
    """Merge common (stream_id NULL) rules with one stream's rules.

    A stream-specific rule OVERRIDES the common rule for the same
    (rule_type, scope). ``stream_id=None`` returns only the common rules
    (the exam-wide baseline, unchanged behaviour).
    """
    common = [r for r in rules if r.get("stream_id") is None]
    if stream_id is None:
        return common
    stream_rules = [r for r in rules if r.get("stream_id") == stream_id]
    if not stream_rules:
        return common
    override = {(r.get("rule_type"), r.get("scope")) for r in stream_rules}
    merged = [r for r in common if (r.get("rule_type"), r.get("scope")) not in override]
    merged.extend(stream_rules)
    return merged


# ── Atomic requirement evaluation (used by the new rule_types and by the
#    qualification_combination clauses). Each returns a tri-state so the
#    four-state contract (eligible/conditional/not_eligible/unknown) holds:
#      'pass'    — the requirement is satisfied on data we have.
#      'fail'    — the requirement is contradicted on data we have.
#      'missing' — we lack the field needed to decide.

def _tokens(values: Iterable[Any]) -> set[str]:
    out: set[str] = set()
    for v in values:
        t = _normalize_text(v)
        if t:
            out.add(t)
    return out


# Alias sets for short discipline acronyms so boundary matching still resolves
# "IT" ↔ "information technology" without the substring false-positives the
# checkpost flagged (required "it" must NOT match "statistics").
_DISCIPLINE_ALIASES: dict[str, set[str]] = {
    "it": {"it", "information technology"},
    "cs": {"cs", "computer science"},
    "ca": {"ca", "chartered accountant", "chartered accountancy"},
    "cma": {"cma", "cost accountant", "cost and management accountant"},
    "llb": {"llb", "ll.b", "law", "bachelor of law", "bachelor of laws"},
    "law": {"law", "llb", "ll.b", "bachelor of law", "bachelor of laws"},
    "cfa": {"cfa", "chartered financial analyst"},
    "eng": {"engineering", "b.e", "b.tech", "be", "btech"},
}


_CERT_ALIASES: dict[str, set[str]] = {
    "ca": {"ca", "chartered accountant", "chartered accountancy"},
    "cma": {"cma", "cost accountant", "cost and management accountant"},
    "cs": {"cs", "company secretary"},
    "cfa": {"cfa", "chartered financial analyst"},
    "frm": {"frm", "financial risk manager"},
}


def _boundary_match(needle: str, field: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])", field) is not None


def _alias_expanded_match(required: str, field: str, amap: dict[str, set[str]]) -> bool:
    """Boundary-aware, alias-expanded match. `required` and `field` are
    already normalized (lowercase, stripped) — no substring false positives."""
    for alias in amap.get(required, {required}):
        if _boundary_match(alias, field):
            return True
    # Symmetric: the field may itself be an acronym whose alias set holds req.
    return required in amap.get(field, set())


def _discipline_matches(required: str, field: str) -> bool:
    return _alias_expanded_match(required, field, _DISCIPLINE_ALIASES)


def _eval_discipline(required: str | None, profile: dict[str, Any]) -> str:
    req = _normalize_text(required)
    if not req:
        return "pass"  # mis-seeded rule — don't punish the user
    disciplines = profile.get("disciplines")
    if disciplines is None:
        return "missing"
    fields = [d for d in (_normalize_text(x) for x in disciplines) if d]
    if not fields:
        return "missing"
    return "pass" if any(_discipline_matches(req, f) for f in fields) else "fail"


def _highest_record(records: list[dict[str, Any]]) -> dict[str, Any] | None:
    best: tuple[int, dict[str, Any]] | None = None
    for rec in records:
        rank = _education_rank(rec.get("level"))
        rank = -1 if rank is None else rank
        if best is None or rank > best[0]:
            best = (rank, rec)
    return best[1] if best else None


def _min_percentage_check(required: Any, profile: dict[str, Any]) -> dict[str, Any]:
    """ELIG-1 (D1–D3, design lock): a standalone ``min_percentage`` is checked
    against the HIGHEST-level record only, through app.eligibility.marks.
    Inside a qualification_combination the record under test is ``_record``.
    A profile with no per-record data falls back to its single
    ``best_percentage`` as a self-reported value."""
    policy = profile.get("_marks_policy")
    record = profile.get("_record")
    if record is None:
        records = profile.get("education_records")
        if records:
            record = _highest_record(records)
        elif profile.get("best_percentage") is not None:
            record = {"grading_system": "percentage", "percentage": profile.get("best_percentage")}
    if record is None:
        return {"result": "missing", "explanation": "Add your marks to check the minimum percentage."}
    return marks_mod.meets_min_percentage(record, required, policy)


def _eval_min_percentage(required: Any, profile: dict[str, Any]) -> str:
    if required is None:
        return "pass"
    return _min_percentage_check(required, profile)["result"]


def _eval_certification(required: str | None, profile: dict[str, Any]) -> str:
    req = _normalize_text(required)
    if not req:
        return "pass"
    certs = profile.get("certifications")
    if certs is None:
        return "missing"
    have = [c for c in (_normalize_text(x) for x in certs) if c]
    if not have:
        return "fail"
    # Boundary-aware (checkpost P0): required "CA" must NOT match
    # "First Aid Certification" via substring.
    return "pass" if any(_alias_expanded_match(req, c, _CERT_ALIASES) for c in have) else "fail"


def _eval_atomic(rule_type: str, value_num: Any, value_text: Any, profile: dict[str, Any]) -> str:
    if rule_type == "discipline":
        return _eval_discipline(value_text, profile)
    if rule_type == "min_percentage":
        return _eval_min_percentage(value_num, profile)
    if rule_type == "certification":
        return _eval_certification(value_text, profile)
    if rule_type == "experience_min_years":
        # Cycle-only fact (baseline forbids it). No experience on file ⇒ missing
        # (conditional), never a silent pass — a knockout must not fail open.
        if value_num is None:
            return "pass"
        have = profile.get("experience_years")
        if have is None:
            return "missing"
        try:
            return "pass" if float(have) >= float(value_num) else "fail"
        except (TypeError, ValueError):
            return "missing"
    if rule_type == "education_min_level":
        req_rank = _education_rank(_normalize_text(value_text))
        user_rank = _education_rank(profile.get("education_level"))
        if req_rank is None:
            return "pass"
        if user_rank is None:
            return "missing"
        return "pass" if user_rank >= req_rank else "fail"
    if rule_type == "nationality":
        req = _normalize_text(value_text)
        have = _normalize_text(profile.get("nationality"))
        if not req:
            return "pass"
        if not have:
            return "missing"
        return "pass" if have == req else "fail"
    # Unknown atomic type inside a combination — treat as unsatisfiable so a
    # mis-authored clause fails closed rather than silently passing.
    return "fail"


def _duration_check(node: dict[str, Any], view: dict[str, Any], result: str) -> str:
    """ELIG-SCHEMA-2 D27: a leaf's ``min_duration_years`` against the record's
    ``duration_years``. Applies only where the rule sets it; a record with no
    duration on file is ``missing``."""
    need = node.get("min_duration_years")
    if need is None or result != "pass":
        return result
    have = (view.get("_record") or {}).get("duration_years")
    if have is None:
        return "missing"
    try:
        return "pass" if float(have) >= float(need) else "fail"
    except (TypeError, ValueError):
        return "missing"


def _eval_qc_tree(node: Any, view: dict[str, Any]) -> str:
    """Tri-state evaluation of a {op, clauses} tree against ONE profile view.

    ELIG-SCHEMA-2 D28: an AND node with ``cross_record: true`` lets each clause
    pick its own education record (each clause is evaluated over every
    record); without it the whole tree is judged on one record, as before.
    """
    if not isinstance(node, dict):
        return "fail"
    op = node.get("op")
    if op == "and" and node.get("cross_record") is True and "_profile" in view:
        results = [_eval_qualification_combination(c, view["_profile"])
                   for c in node.get("clauses") or []]
        if not results or "fail" in results:
            return "fail"
        return "missing" if "missing" in results else "pass"
    if op in ("and", "or"):
        results = [_eval_qc_tree(c, view) for c in node.get("clauses") or []]
        if not results:
            return "fail"
        if op == "and":
            if "fail" in results:
                return "fail"
            if "missing" in results:
                return "missing"
            return "pass"
        # or
        if "pass" in results:
            return "pass"
        if "missing" in results:
            return "missing"
        return "fail"
    result = _eval_atomic(node.get("rule_type"), node.get("value_num"), node.get("value_text"), view)
    return _duration_check(node, view, result)


def _eval_qualification_combination(node: Any, profile: dict[str, Any]) -> str:
    """Record-correlated evaluation. Discipline / min_percentage / education
    clauses that appear together in a combination must be satisfied by the SAME
    education record — so "LLB AND 60%" needs one qualification that is BOTH,
    not an LLB at 50% plus an unrelated degree at 75% (checkpost P0).

    Evaluated existentially over the user's education records: a record-scoped
    view (disciplines/percentage/level from that record) is combined with the
    global profile (nationality, certifications). Passes if any record passes;
    missing if none pass but some are undecidable; else fails.
    """
    records = profile.get("education_records")
    if not records:
        # No per-record data — evaluate once with whatever the profile has, so a
        # record-bound clause resolves to 'missing' rather than a false verdict.
        return _eval_qc_tree(node, profile)
    outcomes: list[str] = []
    for rec in records:
        view = {
            **profile,
            "disciplines": rec.get("disciplines"),
            "best_percentage": rec.get("percentage"),
            "education_level": rec.get("level"),
            "_record": rec,
            "_profile": profile,
        }
        outcomes.append(_eval_qc_tree(node, view))
    if "pass" in outcomes:
        return "pass"
    if "missing" in outcomes:
        return "missing"
    return "fail"


def evaluate_exam_for_user(
    rules: list[dict[str, Any]],
    profile: dict[str, Any],
    *,
    reference_date: date | None = None,
    cutoff_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Decide one exam against one user profile. Pure function.

    ``rules`` is the list of verified rows for one exam. ``profile`` is the
    slimmed-down dict ``summarize_user_eligibility`` builds — we never
    touch the DB here.

    ``cutoff_context`` switches the age branches into cutoff-aware
    (cycle-scoped) mode. When it is ``None`` (the baseline path) age is measured
    against ``reference_date`` — or ``date.today()`` — exactly as before. When it
    is a dict, each age rule is measured on the official cut-off date resolved
    from its ``cutoff_date_basis`` / ``cutoff_date`` (and the authoritative
    ``cutoff_context['cycle']`` for a ``cycle_notification`` basis); an age rule
    whose cut-off cannot be resolved is left unevaluated so the verdict preserves
    ``unknown`` rather than guessing against today.
    """
    if not rules:
        return {
            "status": "unknown",
            "reasons": [],
            "missing_fields": [],
        }

    scopes = _user_scopes(profile)
    dob = profile.get("date_of_birth") or profile.get("dob")
    cutoff_cycle = cutoff_context.get("cycle") if cutoff_context is not None else None
    user_education_rank = _education_rank(profile.get("education_level"))
    user_nationality = _normalize_text(profile.get("nationality"))
    user_gender = _normalize_text(profile.get("gender"))
    user_attempts_used = profile.get("attempts_used")

    def _age_for_rule(rule: dict[str, Any]) -> tuple[int | None, bool]:
        """``(age, checkable)`` for one age rule. In cutoff mode a rule whose
        official cut-off date can't be resolved is NOT checkable — its age
        verdict stays ``unknown`` instead of silently measuring against today."""
        if cutoff_context is None:
            return _age_in_years(dob, reference_date), True
        ref = _resolve_cutoff_date(rule, cutoff_cycle)
        if ref is None:
            return None, False
        return _age_in_years(dob, ref), True

    reasons: list[str] = []
    missing: list[str] = []
    any_rule_checked = False

    explanations: list[str] = []

    # ELIG-1 design lock: age is cycle-only. On the baseline path (no
    # cutoff_context) age_min / age_max rows are ignored completely; the cycle
    # path keeps its cutoff-aware legacy handling.
    age_rules = rules if cutoff_context is not None else []

    # ── age_min ──
    rule = _pick_rule(age_rules, "age_min", scopes)
    if rule:
        user_age, checkable = _age_for_rule(rule)
        if checkable:
            if user_age is None:
                missing.append("date_of_birth")
            else:
                any_rule_checked = True
                if user_age < int(rule["value_num"]):
                    reasons.append(
                        f"Age must be at least {int(rule['value_num'])} (you are {user_age})."
                    )
                    return _decision("not_eligible", reasons, missing)

    # ── age_max ──
    rule = _pick_rule(age_rules, "age_max", scopes)
    if rule:
        user_age, checkable = _age_for_rule(rule)
        if checkable:
            if user_age is None:
                missing.append("date_of_birth")
            else:
                any_rule_checked = True
                if user_age > int(rule["value_num"]):
                    reasons.append(
                        f"Age must be at most {int(rule['value_num'])} for scope "
                        f"{rule.get('scope')} (you are {user_age})."
                    )
                    return _decision("not_eligible", reasons, missing)

    # ── education_min_level ──
    rule = _pick_rule(rules, "education_min_level", scopes)
    if rule:
        required = (rule.get("value_text") or "").lower().strip()
        required_rank = _education_rank(required)
        if user_education_rank is None:
            missing.append("education_level")
        elif required_rank is None:
            # Mis-seeded rule — ignore rather than punish the user.
            pass
        else:
            any_rule_checked = True
            if user_education_rank < required_rank:
                reasons.append(
                    f"Requires at least {required.replace('_', ' ')} education."
                )
                return _decision("not_eligible", reasons, missing)

    # ── nationality ──
    rule = _pick_rule(rules, "nationality", scopes)
    if rule:
        required = (rule.get("value_text") or "").lower().strip()
        if not user_nationality:
            missing.append("nationality")
        elif required:
            any_rule_checked = True
            if user_nationality != required:
                reasons.append(
                    f"Open to {required.title()} nationals only."
                )
                return _decision("not_eligible", reasons, missing)

    # ── gender ──
    rule = _pick_rule(rules, "gender", scopes)
    if rule:
        required = (rule.get("value_text") or "").lower().strip()
        if not user_gender:
            missing.append("gender")
        elif required:
            any_rule_checked = True
            if user_gender != required:
                reasons.append(f"Restricted to {required} candidates.")
                return _decision("not_eligible", reasons, missing)

    # ── attempts_max — the MOST LENIENT row among the user's scopes wins;
    #    value_text='unlimited' beats any number (ELIG-1 design lock). ──
    attempts = attempts_limit(rules, scopes)
    if attempts["rows"] and user_attempts_used is not None:
        any_rule_checked = True
        if attempts["unlimited"]:
            explanations.append("Attempts: no limit applies to you.")
        elif attempts["limit"] is not None:
            limit = attempts["limit"]
            if int(user_attempts_used) >= limit:
                reasons.append(
                    f"Already used {user_attempts_used} of {limit} attempts."
                )
                return _decision("not_eligible", reasons, missing, explanations)
            explanations.append(
                f"Attempts: {user_attempts_used} used of the {limit} allowed to you."
            )

    # ── discipline / min_percentage / certification (stream-stable facts) ──
    for rule_type, field, fail_msg in (
        ("discipline", "disciplines", "Requires a matching academic discipline"),
        ("min_percentage", "education_percentage", "Marks below the required minimum"),
        ("certification", "certifications", "Requires a specific certification"),
        # Cycle-only fact — never present on baseline rows (DB CHECK forbids it),
        # so this branch is a no-op for the baseline path.
        ("experience_min_years", "experience_years", "Requires more work experience"),
    ):
        rule = _pick_rule(rules, rule_type, scopes)
        if not rule:
            continue
        if rule_type == "min_percentage" and rule.get("value_num") is not None:
            check = _min_percentage_check(rule.get("value_num"), profile)
            res = check["result"]
            if check.get("explanation"):
                explanations.append(check["explanation"])
            if res == "missing" and check.get("needs") == marks_mod.NEEDS_CONVERSION_CERT:
                field = "university_conversion_certificate"
        else:
            res = _eval_atomic(rule_type, rule.get("value_num"), rule.get("value_text"), profile)
        if res == "missing":
            missing.append(field)
        elif res == "fail" and rule.get("is_knockout", True):
            detail = rule.get("value_text") or rule.get("value_num")
            if rule_type == "min_percentage" and explanations:
                reasons.append(explanations[-1])
            else:
                reasons.append(f"{fail_msg} ({detail}).")
            return _decision("not_eligible", reasons, missing, explanations)
        elif res == "pass":
            any_rule_checked = True

    # ── stream_availability — fail closed: only offered/expected pass; a
    #    not_offered OR any unknown/typo'd value knocks the stream out. ──
    rule = _pick_rule(rules, "stream_availability", scopes)
    if rule:
        any_rule_checked = True
        avail = _normalize_text(rule.get("value_text"))
        if avail not in ("offered", "expected") and rule.get("is_knockout", True):
            reasons.append("This stream is not offered.")
            return _decision("not_eligible", reasons, missing)

    # ── qualification_combination (structured AND/OR of the atomics) ──
    rule = _pick_rule(rules, "qualification_combination", scopes)
    if rule:
        res = _eval_qualification_combination(rule.get("value_json"), profile)
        if res == "missing":
            missing.append("qualification_details")
        elif res == "fail" and rule.get("is_knockout", True):
            reasons.append("Does not meet the required qualification combination.")
            return _decision("not_eligible", reasons, missing)
        elif res == "pass":
            any_rule_checked = True

    # All known checks passed.
    if missing:
        return _decision("conditional", reasons, missing, explanations)
    if not any_rule_checked:
        return _decision("unknown", reasons, missing, explanations)
    return _decision("eligible", reasons, missing, explanations)


def _decision(
    status: str, reasons: list[str], missing: list[str], explanations: list[str] | None = None
) -> dict[str, Any]:
    return {
        "status": status,
        "reasons": reasons,
        "missing_fields": sorted(set(missing)),
        "explanations": list(explanations or []),
    }


def evaluate_cycle_eligibility(
    cycle_rules: list[dict[str, Any]],
    profile: dict[str, Any],
    *,
    cycle: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Cutoff-aware, cycle-scoped verdict for one (cycle, stream) rule set.

    Kept separate from the baseline verdict (Lane R §4): age is measured on the
    official cut-off date each rule declares, not ``date.today()``. A rule with a
    ``fixed_date`` basis carries its own authoritative date; a
    ``cycle_notification`` basis needs an authoritative ``cycle``. When neither is
    available the age rule is left unevaluated and the verdict preserves
    ``unknown`` (never a today-based guess). Same four-state contract as the
    baseline evaluator.
    """
    if not cycle_rules:
        return {"status": "unknown", "reasons": [], "missing_fields": []}
    return evaluate_exam_for_user(cycle_rules, profile, cutoff_context={"cycle": cycle})


# Best-of fold for an exam's cycle-stream verdicts: a cycle is worth surfacing if
# ANY stream is open to the user. ``unknown`` outranks ``not_eligible`` — an
# undecidable stream (e.g. a cut-off we couldn't resolve) must not be buried
# under a decisive "no" on a different stream.
_CYCLE_STATUS_PRECEDENCE: tuple[str, ...] = (
    "eligible",
    "conditional",
    "unknown",
    "not_eligible",
)


def _aggregate_cycle_status(stream_verdicts: list[dict[str, Any]]) -> str:
    statuses = {s.get("status") for s in stream_verdicts}
    for status in _CYCLE_STATUS_PRECEDENCE:
        if status in statuses:
            return status
    return "unknown"


# ── DB-aware wrapper ─────────────────────────────────────────────────────


def _safe(call, default=None):
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("exam_eligibility supabase call failed: %s", exc)
        return default


def _load_user_profile(supabase: Any, user_id: str) -> dict[str, Any]:
    """Project the minimum profile fields the evaluator needs."""
    prof_rows = _safe(
        lambda: (
            supabase.table("profiles")
            .select(
                "id, date_of_birth, dob, category, pwbd_status, nationality, "
                "gender, ex_serviceman, govt_employee, domicile_state, marital_status, "
                "nationality_status"
            )
            .eq("id", user_id)
            .limit(1)
            .execute()
            .data
        ),
        default=[],
    ) or []
    profile: dict[str, Any] = dict(prof_rows[0]) if prof_rows else {}

    # Every education record, each kept CORRELATED (level + discipline + marks
    # + result status). ELIG-1: records carry the full marks / CGPA / formula
    # fields for app.eligibility.marks, and results-awaited records are kept
    # (flagged) for the cycle layer's result-awaited policy. The baseline view
    # (``education_records`` / ``education_level`` / ``disciplines``) uses
    # declared records only, as before.
    edu_rows = _safe(
        lambda: (
            supabase.table("aspirant_education")
            .select(
                "level, degree, stream, percentage, cgpa, cgpa_basis, cgpa_formula_id, "
                "grading_system, marks_obtained, marks_max, university_name, result_status, "
                "result_expected_date, result_declared_date, is_completed, subjects, duration_years"
            )
            .eq("user_id", user_id)
            .limit(20)
            .execute()
            .data
        ),
        default=[],
    ) or []
    formula_ids = sorted({str(r["cgpa_formula_id"]) for r in edu_rows if r.get("cgpa_formula_id")})
    formulas: dict[str, dict[str, Any]] = {}
    if formula_ids:
        for f in _safe(
            lambda: (
                supabase.table("cgpa_conversion_formulas")
                .select("id, scale_max, multiplier, offset, reviewer_status")
                .in_("id", formula_ids)
                .eq("reviewer_status", "verified")
                .execute()
                .data
            ),
            default=[],
        ) or []:
            formulas[str(f["id"])] = f

    best_rank = -1
    best_level = None
    disciplines: list[str] = []
    best_percentage: float | None = None
    records: list[dict[str, Any]] = []
    all_records: list[dict[str, Any]] = []
    for row in edu_rows:
        awaited = row.get("result_status") == "awaited" or (
            row.get("result_status") is None and row.get("is_completed") is False
        )
        rec_disc = [
            row[key] for key in ("degree", "stream")
            if isinstance(row.get(key), str) and row[key].strip()
        ]
        rec_pct: float | None = None
        if row.get("percentage") is not None:
            try:
                rec_pct = float(row["percentage"])
            except (TypeError, ValueError):
                rec_pct = None
        rec = {
            **row,
            "disciplines": rec_disc,
            "percentage": rec_pct,
            "level": row.get("level"),
            "awaited": awaited,
            "cgpa_formula": formulas.get(str(row.get("cgpa_formula_id"))),
        }
        all_records.append(rec)
        if awaited:
            continue
        rank = _education_rank(row.get("level"))
        if rank is not None and rank > best_rank:
            best_rank = rank
            best_level = row.get("level")
        disciplines.extend(rec_disc)
        if rec_pct is not None:
            best_percentage = max(best_percentage or float("-inf"), rec_pct)
        records.append(rec)
    if best_level:
        profile["education_level"] = best_level
    # Keyed presence (empty list, not absent) so the evaluator distinguishes
    # "no discipline on file → missing" from "has discipline that doesn't match".
    if edu_rows:
        profile["disciplines"] = disciplines
        profile["education_records"] = records
        profile["all_education_records"] = all_records
    if best_percentage is not None:
        profile["best_percentage"] = best_percentage

    exp_rows = _safe(
        lambda: (
            supabase.table("aspirant_experience")
            .select(
                "experience_type, role_level, employment_basis, organisation_kind, "
                "start_date, end_date, years_experience"
            )
            .eq("user_id", user_id)
            .limit(50)
            .execute()
            .data
        ),
        default=None,
    )
    if exp_rows is not None:
        profile["experience_records"] = exp_rows

    cert_rows = _safe(
        lambda: (
            supabase.table("aspirant_certifications")
            .select("certification_name, is_active")
            .eq("user_id", user_id)
            .limit(50)
            .execute()
            .data
        ),
        default=None,
    )
    if cert_rows is not None:
        profile["certifications"] = [
            c.get("certification_name")
            for c in cert_rows
            if c.get("is_active") is not False and c.get("certification_name")
        ]

    _load_schema_2_fields(supabase, user_id, profile)
    return profile


def _one_row(supabase: Any, table: str, columns: str, user_id: str) -> dict[str, Any] | None:
    rows = _safe(
        lambda: supabase.table(table).select(columns).eq("user_id", user_id).limit(1).execute().data,
        default=None,
    )
    return dict(rows[0]) if rows else None


def _load_schema_2_fields(supabase: Any, user_id: str, profile: dict[str, Any]) -> None:
    """ELIG-SCHEMA-2 profile fields, one query per table, each safe on a
    missing row or table (the key is then absent, which reads as "not
    entered"): state category, PwBD type and ex-servicemen detail
    (aspirant_reservations); state of residence (aspirant_location); body
    measurements (aspirant_physical); languages (aspirant_languages)."""
    from concurrent.futures import ThreadPoolExecutor

    def _langs() -> Any:
        return _safe(
            lambda: (
                supabase.table("aspirant_languages")
                .select("language, can_read, can_write, can_speak, studied_at_level")
                .eq("user_id", user_id)
                .limit(50)
                .execute()
                .data
            ),
            default=None,
        )

    # Independent reads: run together so they add one round trip, not four.
    with ThreadPoolExecutor(max_workers=4) as pool:
        f_res = pool.submit(_one_row, supabase, "aspirant_reservations",
                            "sub_category, pwd_type, state_category, pwbd_disability_type, "
                            "esm_service_years, esm_release_mode", user_id)
        f_loc = pool.submit(_one_row, supabase, "aspirant_location", "state, domicile_certificate", user_id)
        f_phys = pool.submit(_one_row, supabase, "aspirant_physical",
                             "height_cm, chest_cm, chest_expanded_cm, weight_kg", user_id)
        f_langs = pool.submit(_langs)
        res, loc, phys, langs = f_res.result(), f_loc.result(), f_phys.result(), f_langs.result()
    if res:
        # Migration 323: the D20 state category and the D23 disability type
        # have their own columns; sub_category / pwd_type keep the OBC
        # sub-category and the PwBD status.
        for key in ("sub_category", "pwd_type", "state_category", "pwbd_disability_type",
                    "esm_service_years", "esm_release_mode"):
            if res.get(key) is not None:
                profile[key] = res[key]
    if loc:
        if loc.get("state"):
            profile["location_state"] = loc["state"]
        if loc.get("domicile_certificate") is not None:
            profile["domicile_certificate"] = loc["domicile_certificate"]
    if phys:
        profile["physical"] = {k: phys.get(k) for k in ("height_cm", "chest_cm", "chest_expanded_cm",
                                                        "weight_kg")}
    if langs:
        profile["languages"] = [dict(r) for r in langs]


# Exams are queried in bounded batches so a single unordered `.limit(...)` can
# never silently drop verified rules/streams once the fan-out (up to 500 exams ×
# common+stream rules) crosses a global cap (checkpost P0). Batch size keeps each
# query's row count well under the per-batch limit.
_EXAM_BATCH = 50
_PER_BATCH_LIMIT = 10000


def _chunks(items: list[str], size: int) -> list[list[str]]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def _load_rules_by_exam(
    supabase: Any, exam_ids: list[str]
) -> dict[str, list[dict[str, Any]]]:
    if not exam_ids:
        return {}
    cache_key = tuple(sorted(exam_ids))
    cached = _RULES_CACHE.get(cache_key)
    if cached is not None:
        # Return a shallow copy so callers can't mutate the cache.
        return {k: list(v) for k, v in cached.items()}
    rows: list[dict[str, Any]] = []
    for batch in _chunks(exam_ids, _EXAM_BATCH):
        rows.extend(
            _safe(
                lambda b=batch: (
                    supabase.table("exam_eligibility_rules")
                    .select(
                        "exam_id, stream_id, scope, rule_type, value_num, value_text, value_json, "
                        "is_knockout, source_url, reviewer_status"
                    )
                    .in_("exam_id", b)
                    .eq("reviewer_status", "verified")
                    .limit(_PER_BATCH_LIMIT)
                    .execute()
                    .data
                ),
                default=[],
            )
            or []
        )
    out: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        # Both common (stream_id NULL) and stream-scoped rows are loaded. The
        # exam-WIDE verdict uses only common rules (via _rules_for_stream(.,None));
        # stream-scoped rows drive the per-stream breakdown. A stream rule is
        # never applied exam-wide — see summarize_user_eligibility.
        out.setdefault(r["exam_id"], []).append(r)
    _RULES_CACHE[cache_key] = {k: list(v) for k, v in out.items()}
    return out


def _load_streams_by_exam(
    supabase: Any, exam_ids: list[str]
) -> dict[str, list[dict[str, Any]]]:
    if not exam_ids:
        return {}
    rows: list[dict[str, Any]] = []
    for batch in _chunks(exam_ids, _EXAM_BATCH):
        rows.extend(
            _safe(
                lambda b=batch: (
                    supabase.table("exam_streams")
                    .select("id, exam_id, stream_key, name, is_active, metadata")
                    .in_("exam_id", b)
                    .limit(_PER_BATCH_LIMIT)
                    .execute()
                    .data
                ),
                default=[],
            )
            or []
        )
    out: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        if r.get("is_active") is False:
            continue
        out.setdefault(r["exam_id"], []).append(r)
    return out


from app.exam_eligibility.cycle_selection import (  # noqa: E402
    CURRENT_CYCLE_STATUSES as _CURRENT_CYCLE_STATUSES,
    GOVERNING_CYCLE_STATUSES,
    basis_cycle as _basis_cycle,
    basis_for_status,
    compare_rules,
    pending_newer_cycle,
    previous_cycle,
    rule_label,
    select_governing_cycle,
)

_CYCLE_EMBED = (
    "exam_cycles!inner(id, exam_id, cycle_name, year, status, notification_date, "
    "source_url, reviewed_at, reviewer_status)"
)


def _load_cycle_rules(
    supabase: Any,
) -> tuple[
    dict[str, list[dict[str, Any]]],
    dict[str, list[dict[str, Any]]],
    dict[str, dict[str, Any]],
]:
    """Verified cycle-scoped eligibility rows AND their trust-gated cycles in
    ONE read: ``(by_stream_id, cycle_wide_by_cycle_id, cycles_by_id)``.

    ``exam_cycle_stream_eligibility`` (migrations 248/315) holds stream rows
    and, since 315, cycle-wide rows (``stream_id`` NULL — the rules of
    stream-less exams such as UPSC CSE). The owning ``exam_cycles`` row is
    embedded (``!inner``) with the trust gate (migration 261) applied as
    embedded filters, so the cycle metadata and the cycle → exam link arrive
    with the rules — no separate ``exam_cycles`` round trip:

      * ``reviewer_status='verified'`` on the rule AND on the cycle;
      * the cycle's ``status`` in ``GOVERNING_CYCLE_STATUSES`` — operational
        (expected / open / active) or ``completed``.

    ELIG-2: ``completed`` cycles ride along in the SAME read so that an exam
    with no current verified cycle can fall back to its latest notification
    (:func:`_governing_plan`), and so the previous cycle's rules are at hand
    for the changed-rule flags. ``cancelled`` / ``closed`` are never read.

    The gate is re-checked here (defence in depth), so a rule whose cycle is
    unverified, cancelled, closed or absent never reaches a verdict. Read FRESH
    on every summary (never cached): demoting a cycle takes effect immediately.
    """
    rows = _safe(
        lambda: (
            supabase.table("exam_cycle_stream_eligibility")
            .select(
                "exam_cycle_id, stream_id, scope, rule_type, value_num, value_text, "
                "value_json, cutoff_date_basis, cutoff_date, is_knockout, reviewer_status, "
                "source_url, verified_at, " + _CYCLE_EMBED
            )
            .eq("reviewer_status", "verified")
            .eq("exam_cycles.reviewer_status", "verified")
            .in_("exam_cycles.status", list(GOVERNING_CYCLE_STATUSES))
            .limit(_PER_BATCH_LIMIT)
            .execute()
            .data
        ),
        default=[],
    ) or []
    by_stream: dict[str, list[dict[str, Any]]] = {}
    wide: dict[str, list[dict[str, Any]]] = {}
    cycles_by_id: dict[str, dict[str, Any]] = {}
    for raw in rows:
        r = dict(raw)
        cycle = r.pop("exam_cycles", None)
        if (
            r.get("reviewer_status") != "verified"
            or not isinstance(cycle, dict)
            or cycle.get("reviewer_status") != "verified"
            or cycle.get("status") not in GOVERNING_CYCLE_STATUSES
            or cycle.get("id") != r.get("exam_cycle_id")
        ):
            continue
        cycles_by_id[cycle["id"]] = cycle
        if r.get("stream_id") is None:
            wide.setdefault(r["exam_cycle_id"], []).append(r)
        else:
            by_stream.setdefault(r["stream_id"], []).append(r)
    return by_stream, wide, cycles_by_id


def _load_notified_cycles(supabase: Any, exam_ids: list[Any]) -> dict[Any, list[dict[str, Any]]]:
    """ELIG-UI-2: every verified expected / open / active cycle of the given
    exams, by exam — including cycles with no verified rules yet, which the
    cycle-rule read cannot see. Only names, dates and URLs are used (to say
    that a newer notification is out); never a rule."""
    if not exam_ids:
        return {}
    cache_key = tuple(sorted(str(e) for e in exam_ids))
    cached = _NOTIFIED_CYCLES_CACHE.get(cache_key)
    if cached is not None:
        return {k: [dict(r) for r in v] for k, v in cached.items()}
    rows: list[dict[str, Any]] = []
    for batch in _chunks(list(cache_key), _EXAM_BATCH):
        rows.extend(_safe(
            lambda b=batch: (
                supabase.table("exam_cycles")
                .select("id, exam_id, cycle_name, year, status, notification_date, source_url, reviewer_status")
                .in_("exam_id", b)
                .eq("reviewer_status", "verified")
                .in_("status", list(_CURRENT_CYCLE_STATUSES))
                .limit(_PER_BATCH_LIMIT)
                .execute()
                .data
            ),
            default=[],
        ) or [])
    out: dict[Any, list[dict[str, Any]]] = {}
    for r in rows:
        if r.get("reviewer_status") == "verified" and r.get("status") in _CURRENT_CYCLE_STATUSES:
            out.setdefault(r.get("exam_id"), []).append(dict(r))
    _NOTIFIED_CYCLES_CACHE[cache_key] = {k: [dict(r) for r in v] for k, v in out.items()}
    return out


def pending_cycle_reason(pending: dict[str, Any], governing: dict[str, Any] | None) -> str:
    name = pending.get("cycle_name") or "A newer"
    based = (governing or {}).get("cycle_name") or "previous"
    return (f"{name} notification is out — we're checking it. Until then, this answer is "
            f"based on the {based} notification.")


def _stream_unit(streams: list[dict[str, Any]]) -> str:
    """'post' when the exam's streams are posts (SSC CGL, D8), else 'stream'."""
    for st in streams:
        meta = st.get("metadata") if isinstance(st.get("metadata"), dict) else {}
        if meta.get("unit") == "post":
            return "post"
    return "stream"


def _unique_or_none(values: Any) -> Any:
    """The single distinct value in ``values`` (an iterable), or ``None`` when it
    is empty or the values disagree. Used to lift per-rule/per-stream provenance
    to a cycle-level field only when unanimous — never a lossy first-wins pick."""
    distinct = {v for v in values}
    return next(iter(distinct)) if len(distinct) == 1 else None


# A cycle is "current" only in an operational lifecycle state
# (``_CURRENT_CYCLE_STATUSES`` — the planner / exam_target_window operational
# set, migration 210). ELIG-2 (ELIG-D12 A'): when an exam has NO current
# verified cycle, its latest verified ``completed`` cycle governs instead, and
# every verdict says so (``basis='latest_notification'``). Cancelled / closed
# cycles never govern.


def _governing_plan(
    cycles_by_id: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[Any, dict[str, Any]]]:
    """``(live_cycles_by_id, plan_by_exam)`` from the cycles one read returned.

    Per exam, ``plan = {"cycle", "basis", "previous"}``
    (:func:`cycle_selection.select_governing_cycle`). ``live`` keeps, per exam,
    every current verified cycle when one governs (the band shows them all, as
    before) or only the governing completed cycle under the fallback. The
    previous cycle is never live — it only feeds the changed-rule flags.
    """
    by_exam: dict[Any, list[dict[str, Any]]] = {}
    for row in cycles_by_id.values():
        by_exam.setdefault(row.get("exam_id"), []).append(row)
    live: dict[str, dict[str, Any]] = {}
    plan: dict[Any, dict[str, Any]] = {}
    for exam_id, rows in by_exam.items():
        cycle, basis = select_governing_cycle(rows)
        if cycle is None:
            continue
        plan[exam_id] = {"cycle": cycle, "basis": basis, "previous": previous_cycle(rows, cycle)}
        for row in rows:
            if row["id"] == cycle["id"] or (
                basis == "current_notification" and row.get("status") in _CURRENT_CYCLE_STATUSES
            ):
                live[row["id"]] = row
    return live, plan


def _changed_since_previous(
    current_rules: list[dict[str, Any]],
    previous_rules: list[dict[str, Any]],
    previous: dict[str, Any] | None,
) -> str | None:
    """One line naming the rules that differ from the previous verified cycle."""
    if previous is None:
        return None
    diff = compare_rules(current_rules, previous_rules)
    by_identity = {}
    from app.exam_eligibility.cycle_selection import rule_identity

    for r in current_rules:
        by_identity[rule_identity(r)] = r
    labels = [rule_label(by_identity[k]) for k in diff["changed"]]
    labels += [f"{rule_label(r)} (removed)" for r in diff["removed"]]
    labels = sorted(dict.fromkeys(labels))
    if not labels:
        return None
    return f"Changed since {previous.get('cycle_name') or 'the previous notification'}: " + ", ".join(labels)


def _cycle_band_for_exam(
    streams: list[dict[str, Any]],
    cycle_rules_by_stream: dict[str, list[dict[str, Any]]],
    cycles_by_id: dict[str, dict[str, Any]],
    profile: dict[str, Any],
    *,
    exam_id: str | None = None,
    cycle_wide_by_cycle: dict[str, list[dict[str, Any]]] | None = None,
    baseline_rules: list[dict[str, Any]] | None = None,
    previous: dict[str, Any] | None = None,
    governing_id: Any = None,
) -> dict[str, Any] | None:
    """The cutoff-aware, cycle-scoped provenance band for one exam, or ``None``
    when it carries no VERIFIED cycle signal — mirrors how exams with no baseline
    rules are omitted from the buckets, and keeps the band strictly separate from
    the baseline verdict (baseline is never substituted for a cycle).

    Trust gate (migration 261): a cycle rule is only surfaced when its
    authoritative ``exam_cycles`` row is ``reviewer_status='verified'`` (present in
    ``cycles_by_id``); an unverified/absent cycle is dropped entirely. Because the
    cycle is now vouched for, ``cycle_notification`` age rules resolve on the
    cycle's ``notification_date`` (``fixed_date`` cut-offs already self-resolve).

    Provenance is carried PER STREAM (``exam_cycle_stream_eligibility`` owns
    ``source_url`` / ``verified_at`` / ``cutoff_date`` per rule) and only lifted to
    a cycle-level field when every displayed stream AGREES — otherwise the
    cycle-level field is ``None`` (a single displayed value would misattribute one
    stream's provenance to the whole cycle). ``notification_date`` and
    ``cycle_status`` come from the ``exam_cycles`` row and are labelled as cycle
    metadata, distinct from the eligibility-rule provenance above.

    Shape (per verified current cycle, streams nested)::

        {
          "status": "<aggregate across every cycle's streams>",
          "cycles": [
            {"cycle_id", "cycle_name", "year", "cycle_status", "notification_date",
             "cutoff_date", "source_url", "verified_at", "status",
             "streams": [{"stream_id","stream_key","name","status","reasons",
                          "missing_fields","cutoff_date","source_url","verified_at"}]},
            ...
          ]
        }

    ELIG-1: a cycle's rules are its cycle-wide rows (``stream_id`` NULL) merged
    with each stream's rows (stream overrides), and each stream is judged by
    :func:`cycle_semantics.evaluate_cycle_stream` — DOB window + relaxations,
    result-awaited policy, typed experience, with the stream's baseline
    qualification rules evaluated under the cycle's marks policy. Each stream
    adds ``explanations`` and ``advantages``.
    """
    from app.exam_eligibility import cycle_semantics

    wide = cycle_wide_by_cycle or {}
    # cycle_id -> [(stream, that stream's own cycle rules), ...] in stream order
    per_cycle: dict[Any, list[tuple[dict[str, Any], list[dict[str, Any]]]]] = {}
    for st in streams:
        st_rules = cycle_rules_by_stream.get(st["id"], [])
        by_cycle: dict[Any, list[dict[str, Any]]] = {}
        for r in st_rules:
            by_cycle.setdefault(r.get("exam_cycle_id"), []).append(r)
        for cycle_id, crules in by_cycle.items():
            per_cycle.setdefault(cycle_id, []).append((st, crules))
    for cycle_id in wide if streams else ():
        # Stream-less exams are judged at exam level (``cycle_evaluation``).
        row = cycles_by_id.get(cycle_id)
        if row is None or row.get("exam_id") != exam_id:
            continue
        targets = streams
        present = {st["id"] for st, _ in per_cycle.get(cycle_id, [])}
        for st in targets:
            if st["id"] not in present:
                per_cycle.setdefault(cycle_id, []).append((st, []))
        order = {st["id"]: i for i, st in enumerate(targets)}
        per_cycle[cycle_id].sort(key=lambda pair: order.get(pair[0]["id"], len(order)))

    cycle_entries: list[dict[str, Any]] = []
    all_stream_verdicts: list[dict[str, Any]] = []
    for cycle_id, stream_rulesets in per_cycle.items():
        cycle_row = cycles_by_id.get(cycle_id)
        if cycle_row is None:
            # Trust gate: unverified / non-current / absent cycle → never a
            # current-cycle verdict.
            continue
        stream_verdicts: list[dict[str, Any]] = []
        basis = basis_for_status(cycle_row.get("status"))
        for st, own_rules in stream_rulesets:
            crules = cycle_semantics.merge_cycle_rules(wide.get(cycle_id, []), own_rules)
            verdict = cycle_semantics.evaluate_cycle_stream(
                crules,
                profile,
                cycle=cycle_row,
                baseline_rules=_rules_for_stream(baseline_rules or [], st["id"]),
                basis=basis,
                stream_name=st.get("name"),
                stream_scoped=True,
            )
            explanations = list(verdict.get("explanations", []))
            if previous is not None and cycle_id == governing_id:
                # Uses rows the batched read already returned — no extra query.
                prev_id = previous.get("id")
                changed = _changed_since_previous(
                    crules,
                    cycle_semantics.merge_cycle_rules(
                        wide.get(prev_id, []),
                        [r for r in cycle_rules_by_stream.get(st["id"], [])
                         if r.get("exam_cycle_id") == prev_id],
                    ),
                    previous,
                )
                if changed:
                    explanations.append(changed)
            # Per-stream resolved cut-off (the date age was actually measured on)
            # + per-stream rule provenance — unanimous across THIS stream's rules
            # or None, so a divergent rule never lends its source to the stream.
            st_cutoff = _unique_or_none(
                d.isoformat()
                for d in (_resolve_cutoff_date(r, cycle_row) for r in crules)
                if d is not None
            )
            stream_verdicts.append(
                {
                    "stream_id": st["id"],
                    "stream_key": st.get("stream_key"),
                    "name": st.get("name"),
                    "status": verdict["status"],
                    "reasons": verdict["reasons"],
                    "missing_fields": verdict["missing_fields"],
                    "explanations": explanations,
                    "advantages": verdict.get("advantages", []),
                    "basis": basis,
                    "basis_cycle": _basis_cycle(cycle_row),
                    "eligible_until": verdict.get("eligible_until"),
                    "eligible_from": verdict.get("eligible_from"),
                    "cutoff_date": st_cutoff,
                    "source_url": _unique_or_none(
                        r.get("source_url") for r in crules if r.get("source_url")
                    ),
                    "verified_at": _unique_or_none(
                        r.get("verified_at") for r in crules if r.get("verified_at")
                    ),
                    # ELIG-SCHEMA-2 D18: present only when a published
                    # standard is not met.
                    **({"warnings": verdict["warnings"]} if verdict.get("warnings") else {}),
                }
            )
        all_stream_verdicts.extend(stream_verdicts)
        # Cycle-level provenance is emitted ONLY when every displayed stream
        # agrees (else None) — never a lossy first-wins pick.
        cycle_entries.append(
            {
                "cycle_id": cycle_id,
                "cycle_name": cycle_row.get("cycle_name"),
                "year": cycle_row.get("year"),
                "cycle_status": cycle_row.get("status"),
                "notification_date": cycle_row.get("notification_date"),
                "cutoff_date": _unique_or_none(
                    s["cutoff_date"] for s in stream_verdicts if s["cutoff_date"]
                ),
                "source_url": _unique_or_none(
                    s["source_url"] for s in stream_verdicts if s["source_url"]
                ),
                "verified_at": _unique_or_none(
                    s["verified_at"] for s in stream_verdicts if s["verified_at"]
                ),
                "status": _aggregate_cycle_status(stream_verdicts),
                "basis": basis,
                "streams": stream_verdicts,
            }
        )
    if not cycle_entries:
        return None
    # Most recent notification first (None last), then by id for a stable order.
    cycle_entries.sort(
        key=lambda c: (c["notification_date"] or "", str(c["cycle_id"])), reverse=True
    )
    return {
        "status": _aggregate_cycle_status(all_stream_verdicts),
        "cycles": cycle_entries,
    }


def _cycle_evaluation_for_exam(
    exam_id: Any,
    cycle_wide_by_cycle: dict[str, list[dict[str, Any]]],
    cycles_by_id: dict[str, dict[str, Any]],
    profile: dict[str, Any],
    baseline_rules: list[dict[str, Any]],
    previous: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Exam-level cycle evaluation for a STREAM-LESS exam (UPSC CSE, NABARD):
    the cycle-wide rules (``stream_id`` NULL) of its verified current cycle,
    judged once. The most recent notification wins when several are current.
    ``None`` when the exam has no verified current cycle-wide rules.
    ``{status, reasons, missing_fields, explanations, advantages}``."""
    from app.exam_eligibility import cycle_semantics

    candidates = [
        cycles_by_id[cid]
        for cid in cycle_wide_by_cycle
        if cid in cycles_by_id and cycles_by_id[cid].get("exam_id") == exam_id
    ]
    if not candidates:
        return None
    cycle, basis = select_governing_cycle(candidates)
    if cycle is None:
        return None
    verdict = cycle_semantics.evaluate_cycle_stream(
        cycle_wide_by_cycle[cycle["id"]],
        profile,
        cycle=cycle,
        baseline_rules=_rules_for_stream(baseline_rules, None),
        basis=basis,
    )
    explanations = list(verdict.get("explanations", []))
    if previous is not None:
        changed = _changed_since_previous(
            cycle_wide_by_cycle[cycle["id"]], cycle_wide_by_cycle.get(previous.get("id"), []), previous
        )
        if changed:
            explanations.append(changed)
    return {
        "status": verdict["status"],
        "reasons": verdict["reasons"],
        "missing_fields": verdict["missing_fields"],
        "explanations": explanations,
        "advantages": verdict.get("advantages", []),
        "basis": basis,
        "basis_cycle": _basis_cycle(cycle),
        "eligible_until": verdict.get("eligible_until"),
        "eligible_from": verdict.get("eligible_from"),
        **({"warnings": verdict["warnings"]} if verdict.get("warnings") else {}),
    }


def _fold_exam_status(baseline: dict[str, Any] | None, cycle_eval: dict[str, Any]) -> dict[str, Any]:
    """Fold a stream-less exam's cycle evaluation into its overall verdict.

    Both are requirements on the SAME candidature, so they combine as a
    stream verdict's components do (``cycle_semantics._STATUS_ORDER``:
    not_eligible > unknown > conditional > eligible). A baseline that checked
    nothing (``unknown`` with no reasons and no missing fields — e.g. only
    ignored age rows) carries no signal and does not mask the cycle verdict.
    """
    from app.exam_eligibility.cycle_semantics import _STATUS_ORDER

    parts = [cycle_eval]
    if baseline is not None and not (
        baseline["status"] == "unknown"
        and not baseline.get("reasons")
        and not baseline.get("missing_fields")
    ):
        parts.append(baseline)
    status = next(s for s in _STATUS_ORDER if any(p["status"] == s for p in parts))
    reasons: list[str] = []
    missing: list[str] = []
    explanations: list[str] = []
    for p in parts:
        if p["status"] == status:
            reasons.extend(r for r in p.get("reasons") or [] if r not in reasons)
        missing.extend(m for m in p.get("missing_fields") or [] if m not in missing)
        explanations.extend(e for e in p.get("explanations") or [] if e not in explanations)
    return {
        "status": status,
        "reasons": reasons,
        "missing_fields": missing if status in ("conditional", "unknown") else [],
        "explanations": explanations,
    }


def summarize_user_eligibility(supabase: Any, user_id: str) -> dict[str, Any]:
    """Return the four-bucket summary for the dashboard / onboarding card.

    Output shape::

        {
            "eligible":      [{exam_id, slug, name, reasons, missing_fields,
                               explanations, streams, cycle, cycle_evaluation,
                               stream_unit, eligible_stream_count,
                               total_stream_count}, ...],
            "conditional":   [...],
            "not_eligible":  [...],
            "unknown":       [...],
            "evaluated_at":  "<iso>",
            "rule_count":    int,
            "coverage":      {"verified_exam_count": int}
        }

    ELIG-1: ``cycle_evaluation`` is the exam-level verdict of a STREAM-LESS
    exam's verified current cycle-wide rules ({status, reasons,
    missing_fields, explanations, advantages}; ``None`` for exams with
    streams, whose cycle rules are judged per stream inside ``cycle``). It is
    folded into the exam's bucket (:func:`_fold_exam_status`).

    Each item's baseline verdict places it in a bucket; ``streams`` is the
    additive per-stream *baseline* breakdown, and ``cycle`` is the additive
    cutoff-aware *cycle* provenance band (``None`` when the exam has no verified
    cycle rules) — the two provenance bands the Compass renders (Lane R §4).

    Only ``eligible`` and ``conditional`` are intended for the user-facing
    onboarding/dashboard surfaces (PR-D3). ``not_eligible`` and ``unknown``
    are included so the admin tool / debug surfaces can audit coverage.
    """
    # Route through the cached lookup so the dashboard fan-out shares
    # one read of the exams table per TTL window. The lookup superset
    # includes the columns this caller needs (id, slug, name,
    # exam_family_id, is_active).
    from app.exam_intelligence.lookup import list_active_exams

    exam_rows = list_active_exams(supabase, limit=500)

    exam_ids = [e["id"] for e in exam_rows]
    # The three exam-scoped reads are independent, so they run concurrently:
    # the cycle read (rules + embedded trust-gated cycles, one round trip) adds
    # no step to the summary's critical path.
    if exam_ids:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=4) as pool:
            f_rules = pool.submit(_load_rules_by_exam, supabase, exam_ids)
            f_streams = pool.submit(_load_streams_by_exam, supabase, exam_ids)
            f_cycles = pool.submit(_load_cycle_rules, supabase)
            f_notified = pool.submit(_load_notified_cycles, supabase, exam_ids)
            rules_by_exam = f_rules.result()
            streams_by_exam = f_streams.result()
            cycle_rules_by_stream, cycle_wide_by_cycle, cycles_by_id = f_cycles.result()
            notified_by_exam = f_notified.result()
    else:
        rules_by_exam, streams_by_exam = {}, {}
        cycle_rules_by_stream, cycle_wide_by_cycle, cycles_by_id = {}, {}, {}
        notified_by_exam = {}
    profile = _load_user_profile(supabase, user_id)
    # ELIG-2: which cycle governs each exam (current, else latest completed).
    live_cycles, plan_by_exam = _governing_plan(cycles_by_id)

    buckets: dict[str, list[dict[str, Any]]] = {
        "eligible": [],
        "conditional": [],
        "not_eligible": [],
        "unknown": [],
    }
    rule_count = 0
    verified_exam_count = 0
    for exam in exam_rows:
        rules = rules_by_exam.get(exam["id"], [])
        rule_count += len(rules)
        exam_streams = streams_by_exam.get(exam["id"], [])
        # Additive cycle provenance band (Lane R §4): cutoff-aware, cycle-scoped
        # verdicts kept SEPARATE from the baseline verdict. ``None`` when the
        # exam carries no verified cycle rules.
        plan = plan_by_exam.get(exam["id"]) or {}
        cycle_band = _cycle_band_for_exam(
            exam_streams,
            cycle_rules_by_stream,
            live_cycles,
            profile,
            exam_id=exam["id"],
            cycle_wide_by_cycle=cycle_wide_by_cycle,
            baseline_rules=rules,
            previous=plan.get("previous"),
            governing_id=(plan.get("cycle") or {}).get("id"),
        )
        # Stream-less exam (UPSC CSE, NABARD): its cycle-wide rules are judged
        # once, at exam level. Never a pseudo-stream.
        cycle_evaluation = (
            None
            if exam_streams
            else _cycle_evaluation_for_exam(
                exam["id"], cycle_wide_by_cycle, live_cycles, profile, rules,
                previous=plan.get("previous"),
            )
        )
        # Exams with no verified rules (baseline or current-cycle) are omitted
        # from ``unknown`` — they carry no signal to admins yet either.
        if not rules and cycle_band is None and cycle_evaluation is None:
            continue
        verified_exam_count += 1
        if cycle_evaluation is not None:
            baseline = (
                evaluate_exam_for_user(_rules_for_stream(rules, None), profile) if rules else None
            )
            result = _fold_exam_status(baseline, cycle_evaluation)
        elif rules:
            # Exam-WIDE verdict uses only common (stream_id NULL) rules —
            # unchanged bucket semantics for exams with baseline rules.
            common_rules = _rules_for_stream(rules, None)
            result = evaluate_exam_for_user(common_rules, profile)
        else:
            # ELIG-1: an exam verified only at cycle level is bucketed by its
            # current-cycle verdict.
            result = {"status": cycle_band["status"], "reasons": [], "missing_fields": [],
                      "explanations": []}

        # Additive per-stream breakdown: each stream evaluated against common +
        # its own stream-specific rules (stream rules override). Streams with no
        # stream-specific rule simply mirror the common verdict.
        streams_out: list[dict[str, Any]] = []
        for st in exam_streams if rules else []:
            from app.exam_eligibility import cycle_semantics  # local: cycle_semantics imports this module

            st_rules = _rules_for_stream(rules, st["id"])
            st_result = cycle_semantics.require_qualification(
                evaluate_exam_for_user(st_rules, profile), st_rules)
            streams_out.append(
                {
                    "stream_id": st["id"],
                    "stream_key": st.get("stream_key"),
                    "name": st.get("name"),
                    "status": st_result["status"],
                    "reasons": st_result["reasons"],
                    "missing_fields": st_result["missing_fields"],
                    "explanations": st_result.get("explanations", []),
                    "advantages": [],
                    "basis": None,
                    "basis_cycle": None,
                }
            )

        # "Eligible for N of M posts/streams": the current verified cycle when
        # there is one, else the baseline per-stream breakdown.
        # The item's basis is the governing cycle's — but only when that cycle
        # actually produced a verdict here (band or exam-level evaluation).
        governed = cycle_band is not None or cycle_evaluation is not None
        governs_basis = plan.get("basis") if governed else None
        governs_cycle = _basis_cycle(plan.get("cycle")) if governed else None
        counted = (
            [st for st in cycle_band["cycles"][0]["streams"] if st.get("stream_id")]
            if cycle_band
            else streams_out
        )
        # ELIG-UI-2 (B4): a newer notification is out and none of its rules is
        # verified — the answer is from the previous one, so it is never a
        # confirmed "eligible". Every cycle in ``cycles_by_id`` has verified rules.
        pending = (
            pending_newer_cycle(notified_by_exam.get(exam["id"], []), plan.get("cycle"), cycles_by_id)
            if governed else None
        )
        pending_view = None
        if pending is not None:
            from app.exam_eligibility.public_rules import pending_cycle_view

            pending_view = pending_cycle_view(pending)
            note = pending_cycle_reason(pending_view, plan.get("cycle"))
            if result["status"] == "eligible":
                result = {**result, "status": "conditional", "reasons": [note, *result["reasons"]]}
            else:
                result = {**result, "explanations": [*result.get("explanations", []), note]}
        buckets[result["status"]].append(
            {
                "exam_id": exam["id"],
                "slug": exam.get("slug"),
                "name": exam.get("name"),
                "reasons": result["reasons"],
                "missing_fields": result["missing_fields"],
                "explanations": result.get("explanations", []),
                "streams": streams_out,
                "cycle": cycle_band,
                "cycle_evaluation": cycle_evaluation,
                "basis": governs_basis,
                "basis_cycle": governs_cycle,
                "pending_cycle": pending_view,
                "stream_unit": _stream_unit(exam_streams),
                "eligible_stream_count": sum(1 for st in counted if st["status"] == "eligible"),
                "total_stream_count": len(counted),
            }
        )

    from datetime import datetime, timezone
    return {
        **buckets,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "rule_count": rule_count,
        "coverage": {"verified_exam_count": verified_exam_count},
    }
