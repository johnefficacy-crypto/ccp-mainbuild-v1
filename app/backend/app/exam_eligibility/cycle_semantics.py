"""Cycle-layer eligibility semantics (ELIG-1, decisions D4–D8).

One verdict per (verified current cycle, stream) built from:

  * the cycle's rules: cycle-wide rows (``stream_id`` NULL) merged with the
    stream's rows — a stream row overrides the cycle-wide row of the same
    scope + rule_type (``age_relaxation``: same kind / category /
    qualification / label);
  * the baseline qualification rules of that stream (education level,
    discipline, %, certification, combination), evaluated under the cycle's
    ``marks_policy`` and ``result_awaited_policy``. A cycle rule of the same
    scope + rule_type overrides the baseline one.

Age is the notification's DOB window plus stacked relaxations (D5/D6); the
result policy decides whether results-awaited records count (D4); typed
experience is a knockout, a waivable knockout or desirable-only (D7).

Two cut-off dates, never interchangeable:

  * ``dob_window.age_as_on`` — the age cut-off. Everything in the age check
    that needs a date (a relaxation's ceiling age, experience counted towards
    an experience relaxation) is measured on it.
  * ``qualification_as_on.date`` — the date the qualification must be held and
    its result declared by. It is used for nothing else.

Four-state contract: ``eligible`` / ``conditional`` / ``not_eligible`` /
``unknown``. A date the cycle does not publish makes the dependent check
``unknown``; nothing is ever measured against today.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Iterable, Mapping

from app.eligibility import experience as exp_mod
from app.eligibility.marks import fmt, to_decimal
from app.exam_eligibility import schema2
from app.exam_eligibility.value_json import SCHEMA_2_RULE_TYPES, rule_discriminator

SEMANTIC_RULE_TYPES = frozenset({
    "dob_window", "age_relaxation", "reserved_posts", "marks_policy", "qualification_as_on",
    "result_awaited_policy", "experience_requirement", "application_limit",
}) | SCHEMA_2_RULE_TYPES
QUALIFICATION_RULE_TYPES = frozenset({
    "education_min_level", "discipline", "min_percentage", "certification",
    "qualification_combination",
})

QUALIFICATION_NOT_CHECKED = (
    "This post's qualification isn't checked by Career Copilot yet — see the notification."
)


def require_qualification(result: Mapping[str, Any], rules: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """ELIG-FIX-2: fail closed on a stream with no qualification rule.

    ``rules`` are the rules that apply to the stream after the cycle-wide /
    common (stream_id NULL) fallback. When none is an education or
    qualification rule, the stream can never be ``eligible`` (nor
    ``conditional``): its qualification is simply not checked, so the verdict
    is ``unknown``. A known failure (``not_eligible``) stands.
    """
    out = dict(result)
    if out.get("status") not in ("eligible", "conditional"):
        return out
    if any(r.get("rule_type") in QUALIFICATION_RULE_TYPES for r in rules):
        return out
    out.update(status="unknown", reasons=[QUALIFICATION_NOT_CHECKED], missing_fields=[])
    return out

_STATUS_ORDER = ("not_eligible", "unknown", "conditional", "eligible")
_CATEGORY_LABEL = {"sc": "SC", "st": "ST", "obc": "OBC", "ews": "EWS", "general": "General"}
_PROOF_TEXT = {
    "before_phase_3": "before Phase III",
    "before_joining": "before joining",
    "with_mains_application": "with the Mains application",
}


# ── small helpers ───────────────────────────────────────────────────────────

def _as_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _d(value: date) -> str:
    return value.strftime("%d %b %Y")


def _minus_years(value: date, years: int) -> date:
    try:
        return value.replace(year=value.year - years)
    except ValueError:  # 29 Feb in a non-leap target year
        return value.replace(year=value.year - years, day=28)


def _norm(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    return text or None


def user_category(profile: Mapping[str, Any]) -> str | None:
    """The category the rules are applied for. An OBC creamy-layer aspirant
    is General: no OBC relaxation, marks, attempts or posts (ELIG-TEST-1 F1)."""
    # ELIG-SCHEMA-2 D20: under a state category scheme the category was
    # resolved once per cycle (schema2.resolve_scheme); None = not known.
    if "_scheme_category" in profile:
        return profile["_scheme_category"]
    cat = claimed_category(profile)
    if cat == "obc" and schema2.is_obc_creamy_layer(profile):
        return "general"
    return cat


def claimed_category(profile: Mapping[str, Any]) -> str | None:
    """The category on the profile, as the aspirant entered it."""
    cat = _norm(profile.get("category"))
    if cat is None:
        return None
    cat = cat.replace("_", "-")
    if cat.startswith("obc"):
        return "obc"
    if cat in ("gen", "ur", "unreserved", "general"):
        return "general"
    return cat if cat in ("sc", "st", "ews") else None


def is_pwbd(profile: Mapping[str, Any]) -> bool:
    return _norm(profile.get("pwbd_status")) not in (None, "", "none", "no", "false")


def _value(rule: Mapping[str, Any] | None) -> dict[str, Any]:
    v = (rule or {}).get("value_json")
    return v if isinstance(v, dict) else {}


def _relaxation_key(rule: Mapping[str, Any]) -> tuple:
    v = _value(rule)
    key: tuple = (v.get("kind"), v.get("category"), v.get("qualification"), v.get("label"))
    # Migration 322: a regional relaxation is its own rule.
    return key + (v["region"],) if v.get("region") is not None else key


def merge_cycle_rules(
    cycle_wide: Iterable[Mapping[str, Any]], stream_rules: Iterable[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """Cycle-wide rows merged with one stream's rows (stream overrides).

    ELIG-SCHEMA-2: rows of one type that differ by their discriminator (a
    reserved_posts region, a standard's stage, a language, a subject level)
    are separate rules; a stream's ``age_relaxation_policy {none: true}``
    drops every cycle-wide age relaxation for that stream (D26).
    """
    def key(r: Mapping[str, Any]) -> tuple:
        if r.get("rule_type") == "age_relaxation":
            return ("age_relaxation",) + _relaxation_key(r)
        disc = rule_discriminator(r.get("rule_type"), r.get("value_json"))
        return (r.get("rule_type"), r.get("scope"), disc) if disc else (r.get("rule_type"), r.get("scope"))

    stream_rules = [dict(r) for r in stream_rules]
    override = {key(r) for r in stream_rules}
    no_relaxation = any(r.get("rule_type") == "age_relaxation_policy" and _value(r).get("none") is True
                        for r in stream_rules)
    merged = [dict(r) for r in cycle_wide if key(r) not in override
              and not (no_relaxation and r.get("rule_type") == "age_relaxation")]
    merged.extend(stream_rules)
    return merged


def _one(rules: list[dict[str, Any]], rule_type: str) -> dict[str, Any] | None:
    found = [r for r in rules if r.get("rule_type") == rule_type]
    return found[0] if found else None


def _component(status: str | None, reasons=None, missing=None, explanations=None) -> dict[str, Any]:
    return {"status": status, "reasons": list(reasons or []), "missing_fields": list(missing or []),
            "explanations": list(explanations or [])}


# ── age: DOB window + relaxations ───────────────────────────────────────────

def _reserved_for(reserved: Mapping[str, Any] | None, key: str) -> int | None:
    if reserved is None:
        return None
    try:
        return int(reserved.get(key) or 0)
    except (TypeError, ValueError):
        return 0


def _holds_qualification(profile: Mapping[str, Any], wanted: str | None) -> bool | None:
    want = _norm(wanted)
    if not want:
        return None
    records = profile.get("education_records")
    if records is None and profile.get("certifications") is None:
        return None
    haystack: list[str] = []
    for rec in records or []:
        haystack.extend(str(x) for x in (rec.get("disciplines") or []))
        if rec.get("level"):
            haystack.append(str(rec["level"]))
    haystack.extend(str(c) for c in (profile.get("certifications") or []))
    return any(want == _norm(h) or want in (_norm(h) or "").split() for h in haystack)


def _plus_years(value: date, years: int) -> date:
    """``value`` + ``years``. A 29 Feb date of birth has its anniversary on
    28 Feb in a non-leap year (ELIG-2 L2)."""
    try:
        return value.replace(year=value.year + years)
    except ValueError:
        return value.replace(year=value.year + years, day=28)


def _whole_years(later: date, earlier: date) -> int | None:
    """N when ``earlier`` is exactly ``later`` minus N calendar years, else None."""
    n = later.year - earlier.year
    return n if n >= 0 and _minus_years(later, n) == earlier else None


def _posts(n: int, label: str) -> str:
    return f"{n} {label} post" + ("" if n == 1 else "s")


def _relaxation(
    rules: list[dict[str, Any]],
    profile: Mapping[str, Any],
    *,
    after: date,
    age_as_on: date | None,
    window_text: str,
    reservation: str = "actual",
    cycle_name: str | None = None,
    stream_name: str | None = None,
) -> dict[str, Any]:
    """The age relaxation this aspirant gets under the cycle's rules.

    ``reservation`` decides how a relaxation with ``requires_reserved_posts``
    is treated:

      * ``actual`` — against this cycle's ``reserved_posts`` (a current
        notification: the vacancy table is a fact);
      * ``none`` / ``all`` — never / always granted. Under the
        latest-notification fallback the last cycle's vacancy table is not a
        verdict input, so the age check is run both ways and ``facts`` records
        what the last cycle had.
    """
    cat = user_category(profile)
    pwbd = is_pwbd(profile)
    esm = bool(profile.get("ex_serviceman"))
    # ELIG-SCHEMA-2 D19: the aspirant's own state's vacancy row when the
    # cycle publishes them per state.
    reserved_rule, reserved_needs_domicile = schema2.reserved_row(rules, profile)
    reserved = _value(reserved_rule) or None
    relaxations = [_value(r) for r in rules if r.get("rule_type") == "age_relaxation"]
    relaxations, regional_needs_domicile = schema2.regional_relaxations(relaxations, profile)
    # ELIG-UI-1: the same decisions, itemised for display. ``items`` never feeds
    # the verdict; each entry names the rule row it came from.
    origin = {id(_value(r)): r for r in rules if r.get("rule_type") == "age_relaxation"}
    items: list[dict[str, Any]] = []

    def item(row: Mapping[str, Any], label: str, applied: bool | None, reason: str,
             years: int | None = None) -> None:
        items.append({"rule": origin.get(id(row)), "kind": row.get("kind"), "label": label,
                      "years": years, "applied": applied, "reason": reason})

    # ELIG-FIX-3: relaxations the profile cannot settle. They never feed the
    # firm total; :func:`evaluate_age` turns a fail they would rescue into
    # ``conditional`` (``pending`` entries name the condition).
    pending: list[dict[str, Any]] = []

    def pend(row: Mapping[str, Any], label: str, field: str | None, reason: str) -> None:
        clause = (origin.get(id(row)) or {}).get("clause_ref")
        pending.append({"label": label, "years": int(row.get("years") or 0),
                        "cumulative": bool(row.get("cumulative_with_category")),
                        "field": field, "clause": clause})
        item(row, label, None, reason)

    # ELIG-FIX-3: a relaxation with ``genders`` is for those genders only,
    # read from ``profiles.gender``. Kind ``gender`` is applied on a match;
    # kind ``other`` keeps its unchecked condition and stays pending.
    gender_now = schema2.gender(profile)
    keyed: list[dict[str, Any]] = []
    for row in relaxations:
        genders = row.get("genders")
        if not genders:
            keyed.append(row)
            continue
        label = str(row.get("label") or row.get("kind"))
        who = schema2.genders_text(genders)
        if gender_now is None:
            pend(row, label, "gender", f"The {label} relaxation is for {who}: add your gender.")
        elif gender_now in genders:
            keyed.append(row)
        else:
            item(row, label, False, f"The {label} relaxation is for {who} only.")
    relaxations = keyed

    notes: list[str] = [window_text]
    unresolved: list[str] = []
    missing: list[str] = ["domicile_state"] if regional_needs_domicile else []
    conditional_notes: list[str] = []
    facts: list[str] = []
    where = stream_name or "this exam"

    def reservation_ok(row: Mapping[str, Any], key: str, label: str) -> bool | None:
        if not row.get("requires_reserved_posts"):
            return True
        n = _reserved_for(reserved, key)
        if reservation == "none":
            return False
        if reservation == "all":
            if n is not None:
                fact = f"In {cycle_name or 'the last notification'}, {where} had {_posts(n, label)}."
                if fact not in facts:
                    facts.append(fact)
            elif "" not in facts:
                facts.append("")
            return True
        if n is None and reserved_needs_domicile:
            missing.append("domicile_state")
            item(row, label, None, f"This cycle's reserved posts are per state: add your domicile state "
                                   f"to confirm the {label} relaxation.")
            return None
        if n is None:
            unresolved.append(f"The vacancy table for {label} posts isn't published, so the "
                              f"{label} relaxation can't be confirmed.")
            item(row, label, None, unresolved[-1])
            return None
        if n > 0:
            return True
        notes.append(f"{label} age relaxation not applied: no posts are reserved for {label} "
                     "in this stream.")
        item(row, label, False, f"No {label} posts in {where}, so the General limit applies.")
        return False

    r_cat = 0
    category_rows = [r for r in relaxations if r.get("kind") == "category"]
    if cat is None and category_rows:
        missing.extend(profile.get("_scheme_missing") or ["category"])
    if cat == "general" and "_scheme_category" not in profile and schema2.is_obc_creamy_layer(profile):
        # ELIG-TEST-1 F1: say why the OBC row is not used.
        obc_row = next((r for r in category_rows if r.get("category") == "obc"), None)
        if obc_row is not None:
            notes.append("OBC age relaxation not applied: it is for the OBC non-creamy layer; "
                         "your profile says creamy layer, so the General limit applies.")
            item(obc_row, "OBC", False, "OBC (creamy layer): the General limit applies.")
    cat_row = next((r for r in category_rows if r.get("category") == cat), None)
    if cat_row is not None:
        label = _CATEGORY_LABEL.get(cat) or schema2.category_label(cat)
        if reservation_ok(cat_row, cat, label):
            r_cat = int(cat_row.get("years") or 0)
            notes.append(f"{label} age relaxation of {r_cat} years applied.")
            item(cat_row, label, True, notes[-1], r_cat)

    r_base = r_cat
    suitability = schema2.pwbd_suitability(rules, profile) if pwbd else None
    if suitability is not None and any(r.get("kind") == "pwbd" for r in relaxations):
        # ELIG-SCHEMA-2 D23: only the disabilities identified as suitable.
        result, text = suitability
        if result == "missing":
            missing.append("pwd_type")
        elif result == "fail":
            notes.append(text)
        if result != "pass":
            pw_row = next((r for r in relaxations if r.get("kind") == "pwbd"), None)
            item(pw_row, "PwBD", None if result == "missing" else False, text)
            pwbd = False
    if pwbd:
        pw_rows = [r for r in relaxations if r.get("kind") == "pwbd"]
        pw_row = next((r for r in pw_rows if r.get("category") == cat), None) or next(
            (r for r in pw_rows if r.get("category") is None), None)
        if pw_row is None and pw_rows and cat is None:
            missing.append("category")
        if pw_row is not None and reservation_ok(pw_row, "pwbd", "PwBD"):
            pw_years = int(pw_row.get("years") or 0)
            r_base = max(r_cat, pw_years)
            notes.append(f"PwBD age relaxation of {pw_years} years (total, already including any "
                         f"category relaxation); relaxation used: {r_base} years.")
            item(pw_row, "PwBD", True, notes[-1], pw_years)

    total = r_base
    if esm:
        esm_rows = [r for r in relaxations if r.get("kind") == "ex_serviceman"]
        esm_row = next((r for r in esm_rows if r.get("category") == cat), None) or next(
            (r for r in esm_rows if r.get("category") is None), None)
        detail = schema2.esm_detail(esm_row, profile) if esm_row is not None else None
        if detail is not None and detail[0] != "pass":
            # ELIG-SCHEMA-2 D24: service length / mode of release.
            if detail[0] == "missing":
                missing.append("esm_service_details")
            else:
                notes.append(detail[1])
            item(esm_row, "Ex-servicemen", None if detail[0] == "missing" else False, detail[1])
            esm_row = None
        if esm_row is not None:
            if esm_row.get("method") == "service_deduction":
                conditional_notes.append(
                    "Ex-servicemen relaxation is worked out by deducting your military service "
                    f"from your age and allowing {esm_row.get('years')} years; check it against "
                    "your discharge certificate.")
                item(esm_row, "Ex-servicemen", None, conditional_notes[-1])
            elif reservation_ok(esm_row, cat or "ur", "ex-servicemen"):
                years = int(esm_row.get("years") or 0)
                total = total + years if esm_row.get("cumulative_with_category") else max(total, years)
                notes.append(
                    f"Ex-servicemen relaxation of {years} years "
                    + ("added to the category relaxation." if esm_row.get("cumulative_with_category")
                       else "(not cumulative; the larger relaxation is used)."))
                item(esm_row, "Ex-servicemen", True, notes[-1], years)

    ceiling_bounds: list[date] = []
    ceilings: list[int] = []
    for row in relaxations:
        kind = row.get("kind")
        if kind not in ("experience", "qualification", "gender", "other"):
            continue
        label = row.get("label") or row.get("qualification") or kind
        if kind == "experience":
            if age_as_on is None:
                unresolved.append("This cycle's age cut-off date isn't published, so the experience "
                                  "relaxation can't be worked out.")
                continue
            yrs = exp_mod.years_of(
                profile.get("experience_records") or [],
                {"experience_types": row.get("experience_types") or []},
                reckoned_on=age_as_on,
            )
            if yrs == exp_mod.MISSING:
                missing.append("experience_details")
                continue
            cap = row.get("max_years")
            add = min(int(yrs), int(cap)) if cap is not None else int(yrs)
            if add <= 0:
                continue
            capped = f", capped at {cap}" if cap is not None and int(yrs) > int(cap) else ""
            text = f"Experience relaxation: {yrs} completed years{capped}, so {add} years."
        elif kind == "qualification":
            held = _holds_qualification(profile, row.get("qualification"))
            if not held:
                continue
            add = int(row.get("years") or 0)
            text = f"{label} relaxation of {add} years applied."
        elif kind == "gender":
            # ELIG-FIX-3: keyed on gender alone, and the aspirant's gender
            # matched above. An ``other`` row with ``genders`` still needs a
            # fact the profile can't show (widowhood), so it stays pending.
            add = int(row.get("years") or 0)
            text = f"{label} relaxation of {add} years applied."
        else:
            notes.append(f"A further relaxation ({label}) may apply; it isn't checked here.")
            pend(row, str(label), None, notes[-1])
            continue
        if row.get("requires_reserved_posts") and not reservation_ok(row, cat or "ur", str(label)):
            continue
        ceiling = row.get("ceiling_age")
        if ceiling is not None:
            if age_as_on is None:
                unresolved.append("This cycle's age cut-off date isn't published, so the age ceiling "
                                  "can't be applied.")
                continue
            ceiling_bounds.append(_minus_years(age_as_on, int(ceiling)) + timedelta(days=1))
            ceilings.append(int(ceiling))
            text += (f" Overall ceiling: must not have attained {ceiling}, with age counted as on "
                     f"{_d(age_as_on)}.")
        total = total + add if row.get("cumulative_with_category") else max(total, add)
        notes.append(text)
        item(row, str(label), True, text, add)

    lower = _minus_years(after, total)
    if ceiling_bounds:
        lower = max(lower, max(ceiling_bounds))
    # ELIG-FIX-3: the bound with each pending relaxation alone, and with all.
    def bound(years: int) -> date:
        b = _minus_years(after, years)
        return max(b, max(ceiling_bounds)) if ceiling_bounds else b

    # A pending row stacks on the category (and PwBD) relaxation only, as
    # ``cumulative_with_category`` says, never on ex-servicemen or another
    # relaxation: an unchecked fact must not be over-granted (CAPF caps all
    # Government-service relaxation at 5 years).
    hoped = total
    for p in pending:
        alone = max(total, r_base + p["years"] if p["cumulative"] else p["years"])
        p["lower"] = bound(alone)
        hoped = max(hoped, alone)
    pending_lower = bound(hoped) if pending and hoped > total else None
    return {"total": total, "lower": lower, "notes": notes, "unresolved": unresolved,
            "missing": missing, "conditional_notes": conditional_notes, "facts": facts,
            "ceilings": ceilings, "items": items, "pending": pending,
            "pending_lower": pending_lower}


def _pending_reasons(pending: list[Mapping[str, Any]]) -> list[str]:
    """ELIG-FIX-3: one basis line per relaxation the verdict depends on."""
    out = []
    for p in pending:
        where = f" ({p['clause']})" if p.get("clause") else ""
        if p.get("field") == "gender":
            tail = "add your gender to confirm it."
        else:
            tail = "your profile can't show this, so check it yourself."
        out.append(f"Within the age limit only with the {p['label']} relaxation "
                   f"(+{p['years']} years){where}: {tail}")
    return out


def _age_dates(
    dob: date, after: date, before: date, age_as_on: date | None, relax: Mapping[str, Any],
    *, cycle_name: str | None,
) -> tuple[str | None, str | None, list[str]]:
    """``(eligible_until, eligible_from, explanations)`` (ELIG-2 L2).

    ``eligible_until`` is the last age cut-off date on which this aspirant is
    still inside the upper age bound of these rules; ``eligible_from`` — only
    for an aspirant who is too young today — the first cut-off date on which
    the lower bound is met. Neither is a forecast: the next notification's
    cut-off date is not known, and nothing is measured against today.

    Whole-year rule: when the relaxed ``born_on_or_after`` is the cut-off minus
    N years plus a day, the aspirant stays in until the day before turning N
    (``DOB + N years − 1 day``). Otherwise the window is shifted by the days
    between the date of birth and the bound. A 29 Feb birthday falls on 28 Feb
    in a non-leap year.
    """
    if age_as_on is None:
        return None, None, []
    lower: date = relax["lower"]
    total: int = relax["total"]
    rules_of = f"Under the {cycle_name} rules" if cycle_name else "Under these rules"
    tail = " The next notification's cut-off date is not known."
    out: list[str] = []
    until: date | None = None
    if dob >= lower:
        n = _whole_years(age_as_on, lower - timedelta(days=1))
        until = (_plus_years(dob, n) - timedelta(days=1)) if n is not None \
            else age_as_on + (dob - lower)
        for ceiling in relax.get("ceilings") or []:
            until = min(until, _plus_years(dob, ceiling) - timedelta(days=1))
        base = _whole_years(age_as_on, after - timedelta(days=1))
        bits = []
        if base is not None:
            bits.append(f"upper limit {base}")
            if total:
                bits.append(f"+{total} years relaxation")
            if relax.get("ceilings"):
                bits.append(f"ceiling {min(relax['ceilings'])}")
        limits = f" ({', '.join(bits)})" if bits else ""
        text = (f"{rules_of}{limits}, you stay within the age limit for any notification whose "
                f"age cut-off is on or before {_d(until)}.")
        if relax.get("facts"):
            text += " This counts a relaxation that applies only if posts are reserved."
        out.append(text + tail)
    start: date | None = None
    if dob > before:
        m = _whole_years(age_as_on, before)
        start = _plus_years(dob, m) if m is not None else age_as_on + (dob - before)
        limits = f" (lower limit {m})" if m is not None else ""
        out.append(f"{rules_of}{limits}, you reach the minimum age for any notification whose "
                   f"age cut-off is on or after {_d(start)}." + tail)
    return (until.isoformat() if until else None, start.isoformat() if start else None, out)


def evaluate_age(
    rules: list[dict[str, Any]],
    profile: Mapping[str, Any],
    *,
    basis: str | None = None,
    cycle: Mapping[str, Any] | None = None,
    stream_name: str | None = None,
) -> dict[str, Any] | None:
    """The age component, plus ``eligible_until`` / ``eligible_from``.

    Under ``basis='latest_notification'`` (the governing cycle is a completed
    one) a relaxation that needs reserved posts is not a verdict input: an
    aspirant who is inside the age limit only with such a relaxation — whether
    the last cycle reserved posts or not — is ``conditional``, with the last
    cycle's count as the reason.
    """
    window_rule = _one(rules, "dob_window")
    if window_rule is None:
        return None
    win = _value(window_rule)
    after, before = _as_date(win.get("born_on_or_after")), _as_date(win.get("born_on_or_before"))
    if after is None or before is None:
        return _age_component("unknown", ["This cycle's age window could not be read."])
    # The age cut-off. A validated dob_window always carries it; when it is
    # missing, whatever depends on it is 'unknown' — never qualification_as_on,
    # never today.
    age_as_on = _as_date(win.get("age_as_on"))
    window_text = f"The notification's age window (General/EWS) is born {_d(after)} to {_d(before)}"
    window_text += f", with age counted as on {_d(age_as_on)}." if age_as_on else "."
    dob = _as_date(profile.get("date_of_birth") or profile.get("dob"))
    if dob is None:
        return _age_component("conditional", [], ["date_of_birth"], [window_text])

    fallback = basis == "latest_notification"
    cycle_name = (cycle or {}).get("cycle_name")

    def relax(mode: str) -> dict[str, Any]:
        return _relaxation(rules, profile, after=after, age_as_on=age_as_on,
                           window_text=window_text, reservation=mode,
                           cycle_name=cycle_name, stream_name=stream_name)

    def dated(component: dict[str, Any], r: Mapping[str, Any]) -> dict[str, Any]:
        until, start, lines = _age_dates(dob, after, before, age_as_on, r, cycle_name=cycle_name)
        component["eligible_until"], component["eligible_from"] = until, start
        component["explanations"].extend(lines)
        return component

    if dob > before:
        return dated(_age_component(
            "not_eligible",
            [f"Age: you must be born on or before {_d(before)} (you were born {_d(dob)})."],
            [], [window_text],
        ), relax("all" if fallback else "actual"))
    if dob >= after:
        return dated(
            _age_component("eligible", [], [], [window_text + " Your date of birth is inside it."]),
            relax("all" if fallback else "actual"))

    # Older than the unrelaxed window: work out the relaxation.
    def judge(r: Mapping[str, Any]) -> dict[str, Any]:
        total, lower, notes = r["total"], r["lower"], r["notes"]
        if dob >= lower:
            return _age_component("eligible", [], [], notes + [
                f"With {total} years of relaxation you must be born on or after {_d(lower)}; "
                f"you were born {_d(dob)}."])
        if r["unresolved"]:
            return _age_component("unknown", r["unresolved"], r["missing"], notes)
        if r["missing"]:
            return _age_component("conditional", [], r["missing"], notes)
        if r["conditional_notes"]:
            return _age_component("conditional", r["conditional_notes"], [], notes)
        if r.get("pending_lower") is not None and dob >= r["pending_lower"]:
            # ELIG-FIX-3: never not_eligible when an unverifiable relaxation
            # would pass; never eligible on one either.
            # Name the relaxations that reach this date of birth on their own;
            # only when none does alone, all of them.
            needed = [p for p in r["pending"] if dob >= p["lower"]] or r["pending"]
            fields = sorted({p["field"] for p in needed if p.get("field")})
            return _age_component("conditional", _pending_reasons(needed), fields, notes)
        refused = [n for n in notes if "not applied" in n]
        return _age_component(
            "not_eligible",
            [f"Age: with {total} years of relaxation you must be born on or after {_d(lower)} "
             f"(you were born {_d(dob)})."] + refused,
            [], notes,
        )

    if not fallback:
        r = relax("actual")
        return dated(judge(r), r)

    firm = relax("none")
    firm_verdict = judge(firm)
    hoped = relax("all")
    if firm_verdict["status"] == "eligible":
        return dated(firm_verdict, hoped)
    hoped_verdict = judge(hoped)
    if hoped_verdict["status"] == "eligible" and hoped["facts"]:
        seen = " ".join(f for f in hoped["facts"] if f)
        reason = "Depends on the next notification's reserved posts." + (f" {seen}" if seen else "")
        return dated(_age_component("conditional", [reason], [], hoped_verdict["explanations"]), hoped)
    return dated(hoped_verdict, hoped)


def age_requirement(
    rules: list[dict[str, Any]],
    profile: Mapping[str, Any],
    *,
    basis: str | None = None,
    cycle: Mapping[str, Any] | None = None,
    stream_name: str | None = None,
) -> dict[str, Any] | None:
    """The age rule as it applies to this aspirant, for display (ELIG-UI-1).

    Built from the SAME pieces :func:`evaluate_age` judges with — the
    ``dob_window`` row and :func:`_relaxation` — so the cut-off date shown is
    the one the verdict used. No date of birth is needed. ``None`` when the
    cycle has no age window.

    ``relaxation`` is the firm one: against this cycle's reserved posts for a
    current notification, and with no reserved-post relaxation under the
    latest-notification fallback. ``if_posts_reserved`` (fallback only) is the
    same calculation with those relaxations granted.
    """
    window_rule = _one(rules, "dob_window")
    if window_rule is None:
        return None
    win = _value(window_rule)
    after, before = _as_date(win.get("born_on_or_after")), _as_date(win.get("born_on_or_before"))
    if after is None or before is None:
        return {"window_rule": window_rule, "born_on_or_after": None, "born_on_or_before": None,
                "age_as_on": None, "relaxation": None, "if_posts_reserved": None,
                "component": evaluate_age(rules, profile, basis=basis, cycle=cycle,
                                          stream_name=stream_name)}
    age_as_on = _as_date(win.get("age_as_on"))
    cycle_name = (cycle or {}).get("cycle_name")
    fallback = basis == "latest_notification"

    def relax(mode: str) -> dict[str, Any]:
        return _relaxation(rules, profile, after=after, age_as_on=age_as_on, window_text="",
                           reservation=mode, cycle_name=cycle_name, stream_name=stream_name)

    return {
        "window_rule": window_rule,
        "born_on_or_after": after,
        "born_on_or_before": before,
        "age_as_on": age_as_on,
        "upper_age": _whole_years(age_as_on, after - timedelta(days=1)) if age_as_on else None,
        "relaxation": relax("none" if fallback else "actual"),
        "if_posts_reserved": relax("all") if fallback else None,
        "component": evaluate_age(rules, profile, basis=basis, cycle=cycle, stream_name=stream_name),
    }


def _age_component(status: str, reasons=None, missing=None, explanations=None) -> dict[str, Any]:
    out = _component(status, reasons, missing, explanations)
    out["eligible_until"] = None
    out["eligible_from"] = None
    return out


# ── experience requirements ─────────────────────────────────────────────────

def _waiver_matches(waivers: Iterable[Mapping[str, Any]] | None, profile: Mapping[str, Any]) -> str | None:
    from app.exam_eligibility import evaluator as ev  # local: evaluator imports this module

    for w in waivers or []:
        rt, text = w.get("rule_type"), w.get("value_text")
        res = ev._eval_atomic(rt, None, text, profile)  # noqa: SLF001
        if res == "pass":
            return str(text)
    return None


def _qualification_date(profile: Mapping[str, Any]) -> date | None:
    """Result date of the earliest declared degree-level record (graduation or
    above) — the qualification "post-qualification" experience is counted from."""
    from app.exam_eligibility import evaluator as ev

    dates = [
        _as_date(r.get("result_declared_date"))
        for r in profile.get("education_records") or []
        if (ev._education_rank(r.get("level")) or -1) >= ev._education_rank("graduation")  # noqa: SLF001
    ]
    dates = [d for d in dates if d is not None]
    return min(dates) if dates else None


def _types_text(req: Mapping[str, Any]) -> str:
    return ", ".join(str(t).replace("_", " ") for t in req.get("experience_types") or [])


def evaluate_experience(
    rules: list[dict[str, Any]], profile: Mapping[str, Any]
) -> tuple[dict[str, Any] | None, list[str]]:
    reqs = [_value(r) for r in rules if r.get("rule_type") == "experience_requirement"]
    if not reqs:
        return None, []
    records = profile.get("experience_records") or []
    qdate = _qualification_date(profile)
    advantages: list[str] = []
    component: dict[str, Any] | None = None

    for req in reqs:
        need = to_decimal(req.get("min_years")) or 0
        yrs = exp_mod.years_of(records, req, qdate, min_years=float(need))
        met = yrs != exp_mod.MISSING and yrs >= need
        if req.get("kind") == "desirable":
            if met:
                advantages.append(f"You have {yrs} years of {_types_text(req)} experience, which the "
                                  "notification lists as desirable.")
            continue
        # knockout
        waived = _waiver_matches(req.get("waived_by"), profile)
        if waived:
            component = _component("eligible", [], [], [
                f"The {fmt(need) if need % 1 else int(need)}-year experience requirement is waived "
                f"because you hold {waived}."])
            continue
        if met:
            component = _component("eligible", [], [], [
                f"You have {yrs} completed years of matching experience; {need} are required."])
            continue
        alt_states = []
        for alt in req.get("alternatives") or []:
            a_need = to_decimal(alt.get("min_years")) or 0
            a_yrs = exp_mod.years_of(records, alt, qdate, min_years=float(a_need))
            alt_states.append("missing" if a_yrs == exp_mod.MISSING else ("met" if a_yrs >= a_need else "short"))
        if "met" in alt_states:
            component = _component("eligible", [], [], [
                "You meet an alternative experience requirement in the notification."])
            continue
        if yrs == exp_mod.MISSING or "missing" in alt_states:
            component = _component("conditional", [], ["experience_details"], [
                f"Add the type, level, organisation and dates of your experience to check the "
                f"{need}-year {_types_text(req)} requirement."])
            continue
        excluded = set(req.get("excluded_types") or [])
        had_excluded = any(r.get("experience_type") in excluded for r in records)
        reasons = [f"Requires {need} years of {_types_text(req)} experience; you have {yrs} "
                   "matching completed years."]
        if had_excluded:
            reasons.append("Experience only in "
                           + ", ".join(t.replace("_", " ") for t in sorted(excluded))
                           + " does not count.")
        return _component("not_eligible", reasons), advantages
    return component, advantages


# ── result-awaited policy ───────────────────────────────────────────────────

def _proof_text(policy: Mapping[str, Any]) -> str:
    proof_by = policy.get("proof_by")
    if proof_by == "by_date":
        d = _as_date(policy.get("proof_date"))
        return f"by {_d(d)}" if d else "by the date in the notification"
    return _PROOF_TEXT.get(proof_by, "as the notification requires")


def _exception_matches(policy: Mapping[str, Any], record: Mapping[str, Any], profile: Mapping[str, Any]) -> bool:
    from app.exam_eligibility import evaluator as ev

    for exc in policy.get("exceptions") or []:
        view = {**profile, "disciplines": record.get("disciplines")}
        if ev._eval_atomic(exc.get("rule_type"), None, exc.get("value_text"), view) == "pass":  # noqa: SLF001
            return True
    return False


def _with_records(profile: Mapping[str, Any], records: list[dict[str, Any]], marks_policy) -> dict[str, Any]:
    from app.exam_eligibility import evaluator as ev

    out = dict(profile)
    out["_marks_policy"] = marks_policy
    out["education_records"] = records
    best = None
    disciplines: list[str] = []
    for rec in records:
        disciplines.extend(rec.get("disciplines") or [])
        rank = ev._education_rank(rec.get("level"))  # noqa: SLF001
        if rank is not None and (best is None or rank > best[0]):
            best = (rank, rec.get("level"))
    if records or "disciplines" in profile:
        out["disciplines"] = disciplines
    if best:
        out["education_level"] = best[1]
    else:
        out.pop("education_level", None)
    return out


def _better(status: str) -> bool:
    return status in ("eligible", "conditional")


# ── the per-stream verdict ──────────────────────────────────────────────────

def split_rules(
    cycle_rules: list[dict[str, Any]], baseline_rules: list[dict[str, Any]] | None
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """``(semantic, legacy)``: the cycle's typed rules, and the atomic rules the
    baseline evaluator judges — the cycle's own plus the baseline qualification
    rows it does not override."""
    semantic = [r for r in cycle_rules if r.get("rule_type") in SEMANTIC_RULE_TYPES]
    legacy = [r for r in cycle_rules if r.get("rule_type") not in SEMANTIC_RULE_TYPES]
    overridden = {(r.get("rule_type"), r.get("scope")) for r in legacy}
    legacy += [
        dict(r) for r in baseline_rules or []
        if r.get("rule_type") in QUALIFICATION_RULE_TYPES
        and (r.get("rule_type"), r.get("scope")) not in overridden
    ]
    return semantic, legacy


def split_records(
    profile: Mapping[str, Any], as_on: date | None
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """``(declared, awaited, late, undated)`` education records.

    With a qualification cut-off, a declared record counts only when its
    result date is on or before it: a later date is ``late``; no date is
    ``undated`` (it may or may not be in time, so it can only give 'unknown').
    """
    all_records = list(profile.get("all_education_records") or profile.get("education_records") or [])
    declared, awaited, late, undated = [], [], [], []
    for rec in all_records:
        declared_on = _as_date(rec.get("result_declared_date"))
        if rec.get("awaited"):
            awaited.append(rec)
        elif as_on and declared_on is None:
            undated.append(rec)
        elif as_on and declared_on > as_on:
            late.append(rec)
        else:
            declared.append(rec)
    return declared, awaited, late, undated


def evaluate_cycle_stream(
    cycle_rules: list[dict[str, Any]],
    profile: Mapping[str, Any],
    *,
    cycle: Mapping[str, Any] | None,
    baseline_rules: list[dict[str, Any]] | None = None,
    basis: str | None = None,
    stream_name: str | None = None,
    stream_scoped: bool = False,
) -> dict[str, Any]:
    """``{status, reasons, missing_fields, explanations, advantages,
    eligible_until, eligible_from}``.

    ``stream_scoped`` marks a per-stream verdict: a stream with no
    qualification rule is then never eligible (:func:`require_qualification`).

    ``basis`` is the governing cycle's basis (``cycle_selection``); only
    ``'latest_notification'`` changes anything — see :func:`evaluate_age`.
    """
    from app.exam_eligibility import evaluator as ev

    semantic, legacy = split_rules(cycle_rules, baseline_rules)
    # ELIG-SCHEMA-2 D20: the category scheme, resolved once for this cycle,
    # before age relaxation and reserved posts.
    scheme = schema2.resolve_scheme(semantic, profile)
    scheme_profile = schema2.with_scheme(profile, scheme)

    marks_policy = _value(_one(semantic, "marks_policy")) or None
    as_on = _as_date(_value(_one(semantic, "qualification_as_on")).get("date"))
    policy_rule = _one(semantic, "result_awaited_policy")
    policy = _value(policy_rule) if policy_rule else None

    declared, awaited, late, undated = split_records(profile, as_on)

    components: list[dict[str, Any]] = []
    explanations: list[str] = []

    def run(records: list[dict[str, Any]]) -> dict[str, Any]:
        res = ev.evaluate_exam_for_user(legacy, _with_records(profile, records, marks_policy),
                                        cutoff_context={"cycle": cycle})
        res.setdefault("explanations", [])
        return res

    if legacy:
        res = run(declared)
        has_qual = any(r.get("rule_type") in QUALIFICATION_RULE_TYPES for r in legacy)
        # Only records declared in time could satisfy the rule here. When they
        # leave it unmet (or there are none), the other records decide.
        no_timely_record_satisfies = res["status"] == "not_eligible" or not declared
        awaited_accepted = False
        if has_qual and not res["status"] == "eligible" and (awaited or late or undated):
            if awaited and policy is None:
                if _better(run(declared + awaited)["status"]):
                    res = _component("unknown", [
                        "Your qualifying result is awaited and this cycle's result-awaited "
                        "policy isn't published yet."], res["missing_fields"], res["explanations"])
            elif awaited:
                allowed = [a for a in awaited
                           if policy.get("allowed") or _exception_matches(policy, a, profile)]
                if allowed and _better((res2 := run(declared + allowed))["status"]):
                    res = _component(
                        "conditional",
                        [f"Your qualifying result is awaited: the notification allows this, but you "
                         f"must submit proof of passing {_proof_text(policy)}."],
                        res2["missing_fields"], res2.get("explanations"))
                    awaited_accepted = True
                elif not allowed and _better(run(declared + awaited)["status"]):
                    when = f" on {_d(as_on)}" if as_on else ""
                    res = _component(
                        "not_eligible",
                        [f"The notification does not accept results-awaited candidates: the "
                         f"qualification must be held{when}."],
                        [], res.get("explanations"))
            if no_timely_record_satisfies and not awaited_accepted:
                if undated and _better(run(declared + undated)["status"]):
                    # It may have been declared in time: ask, never assume.
                    res = _component(
                        "unknown",
                        [f"Add the date your result was declared: the qualification must be held "
                         f"by {_d(as_on)}."],
                        ["result_declared_date"], res.get("explanations"))
                elif late and _better(run(declared + late)["status"]):
                    first = min(_as_date(r.get("result_declared_date")) for r in late)
                    res = _component(
                        "not_eligible",
                        [f"Your result was declared on {_d(first)}, after the {_d(as_on)} "
                         "qualification cut-off."], [], res.get("explanations"))
                elif undated and late and _better(run(declared + undated + late)["status"]):
                    res = _component(
                        "unknown",
                        [f"Add the date your result was declared: the qualification must be held "
                         f"by {_d(as_on)}."],
                        ["result_declared_date"], res.get("explanations"))
        components.append(res)

    age = evaluate_age(semantic, scheme_profile, basis=basis, cycle=cycle, stream_name=stream_name)
    dates = {"eligible_until": (age or {}).get("eligible_until"),
             "eligible_from": (age or {}).get("eligible_from")}
    if age is not None:
        components.append(age)

    exp_component, advantages = evaluate_experience(semantic, profile)
    if exp_component is not None:
        components.append(exp_component)

    limit = _value(_one(semantic, "application_limit"))
    if limit.get("max_streams"):
        explanations.append(f"You may apply for at most {limit['max_streams']} streams.")
    if limit.get("max_posts"):
        explanations.append(f"You may apply for at most {limit['max_posts']} post(s).")

    extra = schema2.evaluate(semantic, profile, scheme=scheme, stream_name=stream_name)
    components.extend(extra["components"])
    explanations.extend(extra["explanations"])
    warns = {"warnings": extra["warnings"]} if extra["warnings"] else {}

    statuses = [c["status"] for c in components if c.get("status")]
    if not statuses:
        return {"status": "unknown", "reasons": [], "missing_fields": [],
                "explanations": explanations, "advantages": advantages, **dates, **warns}
    final = next(s for s in _STATUS_ORDER if s in statuses)
    reasons: list[str] = []
    missing: set[str] = set()
    for c in components:
        explanations.extend(c.get("explanations") or [])
        missing.update(c.get("missing_fields") or [])
        if c["status"] == final or (final == "conditional" and c["status"] == "conditional"):
            reasons.extend(c.get("reasons") or [])
    out = {
        "status": final,
        "reasons": reasons,
        "missing_fields": sorted(missing) if final in ("conditional", "unknown") else [],
        "explanations": explanations,
        "advantages": advantages,
        **dates,
        **warns,
    }
    return require_qualification(out, legacy) if stream_scoped else out
