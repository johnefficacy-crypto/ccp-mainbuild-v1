"""What one exam asks of ONE aspirant (ELIG-UI-1 L1).

``GET /api/exam-intelligence/exams/{slug}/eligibility/requirements`` answers,
for the signed-in aspirant and the governing verified cycle: the age window
and the relaxations that do and do not apply, each qualification path with the
percentage required of this aspirant, the attempts limit, the reserved posts,
which profile fields are still needed, and the verdict.

Correctness rules:

  * **One source of truth.** Nothing here decides a threshold, a relaxation, a
    cut-off date or a reservation outcome. Every value is read from the
    functions the verdict itself uses: :func:`cycle_semantics.age_requirement`
    (the ``dob_window`` row and ``_relaxation``), :func:`evaluator._pick_rule`
    and :func:`evaluator._user_scopes` (which row applies to this aspirant),
    :func:`evaluator.attempts_limit`, the evaluator's own qualification-tree
    evaluation, and :mod:`app.eligibility.marks`. The rows are the ones
    :func:`public_rules.load_verified` reads for the public rules route.
  * **Never assume.** A profile field that changes the answer and is missing is
    listed in ``missing_inputs``; ``cases`` then carries the requirement for
    every category, and ``verdict.status`` is never ``eligible``.
  * **Every number has its clause.** Each value carries a ``source`` block
    (clause reference, document id, pages, the quoted words).
"""
from __future__ import annotations

from itertools import product
from typing import Any, Mapping

from app.eligibility import marks as marks_mod
from app.exam_eligibility import cycle_semantics as cs
from app.exam_eligibility import evaluator as ev
from app.exam_eligibility import public_rules
from app.exam_eligibility.cycle_selection import basis_cycle

CATEGORIES: tuple[str, ...] = ("general", "ews", "obc", "sc", "st")
_LABEL = {"general": "General", "ews": "EWS", "obc": "OBC", "sc": "SC", "st": "ST",
          "pwd": "PwBD", "all": "General", "transgender": "Third gender"}
#: An evaluator scope → its key in a ``reserved_posts`` row.
_RESERVED_KEY = {"general": "ur", "ews": "ews", "obc": "obc", "sc": "sc", "st": "st", "pwd": "pwbd"}
_GROUP_SCOPES = ("pwd", "sc", "st", "obc", "ews")
_PATH_ATOMS = ("education_min_level", "min_percentage", "discipline", "certification")
_MAX_PATHS = 12

_PROMPT = {
    "date_of_birth": "Add your date of birth to check the age limit.",
    "category": "Add your category to see your limit.",
    "pwbd_status": "Say whether you are a person with a benchmark disability to see your limit.",
    "education": "Add your qualification to check the education requirement.",
    "education_level": "Add your qualification to check the education requirement.",
    "education_percentage": "Add your marks to check the required percentage.",
    "disciplines": "Add your degree subject to check the discipline requirement.",
    "qualification_details": "Add your degree, subject and marks to check the qualification requirement.",
    "certifications": "Add your professional certification.",
    "university_conversion_certificate": "Get your university's CGPA conversion certificate.",
    "result_declared_date": "Add the date your result was declared.",
    "experience_details": "Add the type, level, organisation and dates of your experience.",
    "nationality": "Add your nationality.",
    "gender": "Add your gender.",
    # ELIG-SCHEMA-2 (migration 322).
    "marital_status": "Add your marital status.",
    "subjects": "Add the subjects you studied.",
    "subject_marks": "Check your subject-wise marks on your marksheet.",
    "domicile_state": "Add your state of domicile.",
    "state_category": "Add your state reservation category.",
    "languages": "Add the languages you read, write and speak.",
    "nationality_status": "Add your nationality status.",
    "pwd_type": "Add your type of disability.",
    "esm_service_details": "Add your years of service and how you were released.",
}


def _iso(value: Any) -> str | None:
    return value.isoformat() if value is not None else None


def _pct(value: Any) -> str | None:
    return marks_mod.fmt(marks_mod.to_decimal(value))


class _Ctx:
    """One exam's verified rows plus the helpers every section shares."""

    def __init__(self, data: Mapping[str, Any]):
        self.data = data
        self.cycle = data["cycle"]
        self.basis = data["basis"]
        self.streams: list[dict[str, Any]] = data["streams"]
        self.cycle_rules: list[dict[str, Any]] = data["cycle_rules"]
        self.baseline: list[dict[str, Any]] = data["baseline"]
        self.titles = data["titles"]
        self.cycle_url = (self.cycle or {}).get("source_url")

    def source(self, rule: Mapping[str, Any] | None) -> dict[str, Any] | None:
        if not rule:
            return None
        block = public_rules.source_block(dict(rule), self.titles, self.cycle_url)
        block["clause_ref"] = rule.get("clause_ref")
        block["rule_id"] = rule.get("id")
        return block

    def rules_for(self, stream: Mapping[str, Any] | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """``(cycle_rules, baseline_rules)`` for one stream, merged exactly as
        the summary does (stream rows override cycle-wide / common rows)."""
        wide = [r for r in self.cycle_rules if r.get("stream_id") is None]
        if stream is None:
            return [dict(r) for r in wide], ev._rules_for_stream(self.baseline, None)  # noqa: SLF001
        own = [r for r in self.cycle_rules if r.get("stream_id") == stream["id"]]
        return cs.merge_cycle_rules(wide, own), ev._rules_for_stream(self.baseline, stream["id"])  # noqa: SLF001

    def judge(self, stream: Mapping[str, Any] | None, profile: Mapping[str, Any]) -> dict[str, Any]:
        """The evaluator's verdict for one stream (or the stream-less exam) —
        the same calls ``summarize_user_eligibility`` makes."""
        crules, baseline = self.rules_for(stream)
        profile = dict(profile)
        if crules:
            verdict = cs.evaluate_cycle_stream(
                crules, profile, cycle=self.cycle, baseline_rules=baseline, basis=self.basis,
                stream_name=stream.get("name") if stream else None,
                stream_scoped=stream is not None,
            )
            if stream is None:
                base = ev.evaluate_exam_for_user(baseline, profile) if self.baseline else None
                verdict = {**verdict, **ev._fold_exam_status(base, verdict)}  # noqa: SLF001
            return verdict
        if baseline:
            res = ev.evaluate_exam_for_user(baseline, profile)
            if stream is not None:
                res = cs.require_qualification(res, baseline)
            return {"advantages": [], "eligible_until": None, "eligible_from": None, **res}
        return {"status": "unknown", "reasons": [], "missing_fields": [], "explanations": [],
                "advantages": [], "eligible_until": None, "eligible_from": None}


# ── age ─────────────────────────────────────────────────────────────────────

def _relaxation_view(ctx: _Ctx, relax: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if relax is None:
        return None

    def rows(flag: bool | None) -> list[dict[str, Any]]:
        return [
            {"label": i["label"], "kind": i["kind"], "years": i["years"], "reason": i["reason"],
             "source": ctx.source(i["rule"])}
            for i in relax["items"] if i["applied"] is flag
        ]

    return {
        "relaxation_years": relax["total"],
        "born_on_or_after": _iso(relax["lower"]),
        "ceilings": list(relax["ceilings"]),
        "applied": rows(True),
        "not_applied": rows(False),
        "to_check": rows(None),
    }


def _age(ctx: _Ctx, semantic: list[dict[str, Any]], profile: Mapping[str, Any],
         stream: Mapping[str, Any] | None) -> dict[str, Any] | None:
    # ELIG-FIX-4: the category of the cycle's own scheme (D20), as the verdict.
    _, profile = cs.schema2.scheme_view(semantic, profile)
    req = cs.age_requirement(semantic, profile, basis=ctx.basis, cycle=ctx.cycle,
                             stream_name=stream.get("name") if stream else None)
    if req is None:
        return None
    component = req.get("component") or {}
    out = {
        "window": {
            "born_on_or_after": _iso(req["born_on_or_after"]),
            "born_on_or_before": _iso(req["born_on_or_before"]),
            "age_as_on": _iso(req["age_as_on"]),
            "upper_age": req.get("upper_age"),
            "source": ctx.source(req["window_rule"]),
        },
        "born_on_or_before": _iso(req["born_on_or_before"]),
        "status": component.get("status"),
        "reasons": list(component.get("reasons") or []),
        "eligible_until": component.get("eligible_until"),
        "eligible_from": component.get("eligible_from"),
        "if_posts_reserved": None,
    }
    out.update(_relaxation_view(ctx, req["relaxation"]) or {
        "relaxation_years": None, "born_on_or_after": None, "ceilings": [],
        "applied": [], "not_applied": [], "to_check": [],
    })
    hoped = _relaxation_view(ctx, req.get("if_posts_reserved"))
    if hoped is not None and hoped["born_on_or_after"] != out["born_on_or_after"]:
        out["if_posts_reserved"] = hoped
    return out


# ── qualification paths ─────────────────────────────────────────────────────

def _atom(node: Mapping[str, Any]) -> dict[str, Any]:
    return {"rule_type": node.get("rule_type"), "value_num": node.get("value_num"),
            "value_text": node.get("value_text")}


def _conjunctions(node: Any) -> list[list[dict[str, Any]]] | None:
    """A ``{op, clauses}`` tree as alternatives, each a list of requirements.

    An OR of atoms of one kind (ten accepted disciplines) stays ONE requirement
    (``any_of``) rather than ten paths. ``None`` when the tree is too wide to
    lay out; the rule's own explainer is shown instead.
    """
    if not isinstance(node, dict):
        return None
    op = node.get("op")
    if op not in ("and", "or"):
        return [[_atom(node)]]
    clauses = node.get("clauses") or []
    if not clauses:
        return None
    if op == "or":
        kinds = {c.get("rule_type") for c in clauses if isinstance(c, dict) and c.get("op") is None}
        if len(kinds) == 1 and all(isinstance(c, dict) and c.get("op") is None for c in clauses) \
                and next(iter(kinds)) in ("discipline", "certification"):
            return [[{"rule_type": next(iter(kinds)), "any_of": [_atom(c) for c in clauses]}]]
        out: list[list[dict[str, Any]]] = []
        for c in clauses:
            sub = _conjunctions(c)
            if sub is None:
                return None
            out.extend(sub)
        return out if len(out) <= _MAX_PATHS else None
    parts = []
    for c in clauses:
        sub = _conjunctions(c)
        if sub is None:
            return None
        parts.append(sub)
    combos = [sum(choice, []) for choice in product(*parts)]
    return combos if len(combos) <= _MAX_PATHS else None


def _node(atom: Mapping[str, Any]) -> dict[str, Any]:
    if "any_of" in atom:
        return {"op": "or", "clauses": [dict(a) for a in atom["any_of"]]}
    return dict(atom)


def _and(results: list[str]) -> str:
    if "fail" in results:
        return "fail"
    if "missing" in results:
        return "missing"
    return "pass"


def _texts(atoms: list[dict[str, Any]], rule_type: str) -> list[str]:
    out: list[str] = []
    for a in atoms:
        if a.get("rule_type") != rule_type:
            continue
        for leaf in a.get("any_of") or [a]:
            if leaf.get("value_text"):
                out.append(str(leaf["value_text"]))
    return out


def _marks_check(required: Any, others: list[dict[str, Any]], records: list[dict[str, Any]],
                 view: Mapping[str, Any], marks_policy: Any, correlated: bool) -> dict[str, Any] | None:
    """How the aspirant's own record meets ``required`` — the same
    :func:`marks.meets_min_percentage` call the verdict makes."""
    if required is None:
        return None
    if not correlated:
        check = ev._min_percentage_check(required, dict(view))  # noqa: SLF001
        return marks_mod.as_json(check) if "source" in check else None
    order = {"pass": 0, "missing": 1, "fail": 2}
    best: tuple[int, dict[str, Any], dict[str, Any]] | None = None
    for rec in records:
        rec_view = {**view, "disciplines": rec.get("disciplines"),
                    "best_percentage": rec.get("percentage"),
                    "education_level": rec.get("level"), "_record": rec}
        if others and ev._eval_qc_tree(  # noqa: SLF001
                {"op": "and", "clauses": [_node(a) for a in others]}, rec_view) != "pass":
            continue
        check = marks_mod.meets_min_percentage(rec, required, marks_policy)
        rank = order.get(check["result"], 3)
        if best is None or rank < best[0]:
            best = (rank, check, rec)
    if best is None:
        return None
    out = marks_mod.as_json(best[1])
    out["record"] = {"level": best[2].get("level"), "degree": best[2].get("degree"),
                     "university_name": best[2].get("university_name")}
    return out


def _cgpa_basis(check: Mapping[str, Any] | None) -> str | None:
    if not check:
        return None
    if check.get("source") == marks_mod.SOURCE_FORMULA:
        return "university_formula"
    if check.get("method") == "cgpa_equivalence":
        return "notification_equivalence"
    if check.get("needs") == marks_mod.NEEDS_CONVERSION_CERT:
        return "conversion_certificate"
    return None


def _path_key(atoms: list[dict[str, Any]]) -> tuple:
    return (tuple(_texts(atoms, "education_min_level")), tuple(sorted(_texts(atoms, "discipline"))),
            tuple(sorted(_texts(atoms, "certification"))))


def _required(atoms: list[dict[str, Any]]) -> Any:
    return next((a.get("value_num") for a in atoms
                 if a.get("rule_type") == "min_percentage" and a.get("value_num") is not None), None)


def _reserved_notes(ctx: _Ctx, stream: Mapping[str, Any] | None, crules: list[dict[str, Any]],
                    rule_type: str, scopes: list[str], what: str) -> list[dict[str, Any]]:
    """Why a group's own row is absent or stricter here (C3): the stream has no
    posts reserved for that group, and another stream of the same cycle — one
    that does — carries a different row for it. Both facts are verified rows."""
    if stream is None:
        return []
    reserved_rule = cs._one(crules, "reserved_posts")  # noqa: SLF001
    reserved = cs._value(reserved_rule) or None  # noqa: SLF001
    if reserved is None:
        return []
    notes: list[dict[str, Any]] = []
    for group in _GROUP_SCOPES:
        if group not in scopes:
            continue
        if cs._reserved_for(reserved, _RESERVED_KEY[group]) != 0:  # noqa: SLF001
            continue
        here = next((r for r in crules if r.get("rule_type") == rule_type and r.get("scope") == group
                     and r.get("stream_id") == stream["id"]), None)
        elsewhere = [r for r in ctx.cycle_rules
                     if r.get("rule_type") == rule_type and r.get("scope") == group
                     and r.get("stream_id") not in (None, stream["id"])]
        differs = any(here is None or not _same_value(here, r) for r in elsewhere)
        if not differs:
            continue
        label = _LABEL[group]
        notes.append({
            "group": group,
            "reason": f"No {label} posts in {stream.get('name') or 'this stream'}, so the {what} "
                      f"for {label} candidates does not apply here.",
            "source": ctx.source(reserved_rule),
        })
    return notes


def _same_value(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    from app.exam_eligibility.cycle_selection import same_value

    return same_value(a, b)


def _education(ctx: _Ctx, crules: list[dict[str, Any]], semantic: list[dict[str, Any]],
               legacy: list[dict[str, Any]], profile: Mapping[str, Any],
               stream: Mapping[str, Any] | None) -> dict[str, Any]:
    scopes = ev._user_scopes(dict(profile))  # noqa: SLF001
    policy_rule = cs._one(semantic, "marks_policy")  # noqa: SLF001
    marks_policy = cs._value(policy_rule) or None  # noqa: SLF001
    as_on_rule = cs._one(semantic, "qualification_as_on")  # noqa: SLF001
    as_on = cs._as_date(cs._value(as_on_rule).get("date"))  # noqa: SLF001
    awaited_rule = cs._one(semantic, "result_awaited_policy")  # noqa: SLF001
    declared, awaited, _late, _undated = cs.split_records(profile, as_on)
    view = cs._with_records(profile, declared, marks_policy)  # noqa: SLF001

    combo = ev._pick_rule(legacy, "qualification_combination", scopes)  # noqa: SLF001
    general_combo = ev._pick_rule(legacy, "qualification_combination", ["all"])  # noqa: SLF001
    standalone = [(t, ev._pick_rule(legacy, t, scopes)) for t in _PATH_ATOMS]  # noqa: SLF001
    standalone = [(t, r) for t, r in standalone if r is not None]
    base_atoms = [{"rule_type": t, "value_num": r.get("value_num"), "value_text": r.get("value_text")}
                  for t, r in standalone]

    alternatives = _conjunctions(combo.get("value_json")) if combo else [[]]
    general_alts = (_conjunctions(general_combo.get("value_json")) or []) \
        if general_combo and general_combo is not combo else []
    general_by_key = {_path_key(a): _required(a) for a in general_alts}

    paths: list[dict[str, Any]] = []
    complex_rule = combo is not None and alternatives is None
    for index, alt in enumerate(alternatives or []):
        atoms = base_atoms + alt
        if not atoms:
            continue
        results = [ev._eval_atomic(a["rule_type"], a.get("value_num"), a.get("value_text"), dict(view))  # noqa: SLF001
                   for a in base_atoms if a["rule_type"] != "min_percentage"]
        results += [ev._eval_min_percentage(a.get("value_num"), dict(view))  # noqa: SLF001
                    for a in base_atoms if a["rule_type"] == "min_percentage"]
        if alt:
            results.append(ev._eval_qualification_combination(  # noqa: SLF001
                {"op": "and", "clauses": [_node(a) for a in alt]}, dict(view)))
        in_combo = _required(alt)
        required = in_combo if in_combo is not None else _required(base_atoms)
        pct_rule = combo if in_combo is not None else next(
            (r for t, r in standalone if t == "min_percentage"), None)
        check = _marks_check(
            required, [a for a in alt if a.get("rule_type") != "min_percentage"],
            view.get("education_records") or [], view, marks_policy, correlated=in_combo is not None)
        unrelaxed = general_by_key.get(_path_key(alt)) if alt else None
        threshold = marks_mod._equivalence_threshold(  # noqa: SLF001
            marks_policy, marks_mod.to_decimal(required)) if required is not None else None
        levels = _texts(atoms, "education_min_level")
        paths.append({
            "key": f"path-{index + 1}",
            "level": levels[-1] if levels else None,
            "disciplines": _texts(atoms, "discipline"),
            "certifications": _texts(atoms, "certification"),
            "required_pct": _pct(required),
            "unrelaxed_pct": _pct(unrelaxed) if unrelaxed is not None and _pct(unrelaxed) != _pct(required) else None,
            "equivalent_cgpa": format(threshold.normalize(), "f") if threshold is not None else None,
            "applies_to": _LABEL.get((pct_rule or combo or {}).get("scope")) if (pct_rule or combo) else None,
            "scope": (pct_rule or combo or {}).get("scope"),
            "result": _and(results) if view.get("education_records") else None,
            "check": check,
            "cgpa_basis": _cgpa_basis(check),
            "source": ctx.source(pct_rule or combo or (standalone[0][1] if standalone else None)),
        })

    awaited_value = cs._value(awaited_rule) if awaited_rule else None  # noqa: SLF001
    return {
        "paths": paths,
        # ELIG-FIX-2: false when no education/qualification rule applies to
        # this stream after the common fallback — the verdict is then unknown.
        "qualification_checked": any(r.get("rule_type") in cs.QUALIFICATION_RULE_TYPES for r in legacy),
        "any_path_passes": any(p["result"] == "pass" for p in paths) if paths else None,
        "complex": complex_rule,
        "explainer": (combo or {}).get("explainer") if complex_rule else None,
        "rule_source": ctx.source(combo),
        "not_applied": _reserved_notes(ctx, stream, crules, "qualification_combination", scopes,
                                       "lower requirement"),
        "marks_policy": {"value": marks_policy, "source": ctx.source(policy_rule)} if policy_rule else None,
        "qualification_as_on": {"date": _iso(as_on), "source": ctx.source(as_on_rule)} if as_on_rule else None,
        "result_awaited": {
            "allowed": bool(awaited_value.get("allowed")),
            "proof": cs._proof_text(awaited_value) if awaited_value.get("allowed") else None,  # noqa: SLF001
            "has_exceptions": bool(awaited_value.get("exceptions")),
            "your_result_is_awaited": bool(awaited),
            "source": ctx.source(awaited_rule),
        } if awaited_value is not None else None,
    }


# ── attempts and posts ──────────────────────────────────────────────────────

def _attempt_rules(crules: list[dict[str, Any]], legacy: list[dict[str, Any]],
                   baseline: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = [r for r in legacy if r.get("rule_type") == "attempts_max"]
    return rows or [r for r in baseline if r.get("rule_type") == "attempts_max"]


def _attempts(ctx: _Ctx, crules: list[dict[str, Any]], legacy: list[dict[str, Any]],
              baseline: list[dict[str, Any]], profile: Mapping[str, Any],
              stream: Mapping[str, Any] | None) -> dict[str, Any] | None:
    rows = _attempt_rules(crules, legacy, baseline)
    if not rows:
        return None
    scopes = ev._user_scopes(dict(profile))  # noqa: SLF001
    limit = ev.attempts_limit(rows, scopes)
    lenient = None
    if limit["unlimited"]:
        lenient = next(r for r in limit["rows"]
                       if ev._normalize_text(r.get("value_text")) == "unlimited")  # noqa: SLF001
    elif limit["limit"] is not None:
        lenient = next((r for r in limit["rows"]
                        if _int(r.get("value_num")) == limit["limit"]), None)
    return {
        "known": bool(limit["rows"]) and (limit["unlimited"] or limit["limit"] is not None),
        "unlimited": limit["unlimited"],
        "limit": limit["limit"],
        "applies_to": _LABEL.get((lenient or {}).get("scope")) if lenient else None,
        "source": ctx.source(lenient),
        "not_applied": _reserved_notes(ctx, stream, crules, "attempts_max", scopes,
                                       "exemption from the attempts limit"),
    }


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _posts(ctx: _Ctx, semantic: list[dict[str, Any]], profile: Mapping[str, Any]) -> dict[str, Any] | None:
    # ELIG-SCHEMA-2 D19: the aspirant's own state's row when posts are per state.
    rule, _ = cs.schema2.reserved_row(semantic, profile)
    if rule is None:
        return None
    reserved = cs._value(rule)  # noqa: SLF001
    scheme, view = cs.schema2.scheme_view(semantic, profile)
    cat = cs.user_category(view)
    if scheme["override"]:
        # ELIG-FIX-5: under a state category scheme (D20) the row is keyed by the
        # scheme's own categories; the unreserved one is listed first.
        codes = sorted(cs._value(scheme["rule"]).get("categories") or [],  # noqa: SLF001
                       key=lambda c: c not in ("general", "open"))
        keyed = [(c, c, cs.schema2.category_label(c)) for c in codes if c in reserved]
        add_field = None if cat else next(iter(scheme["missing"]), "state_category")
    else:
        keyed = [(_RESERVED_KEY[c], c, "General (UR)" if c == "general" else _LABEL[c]) for c in CATEGORIES]
        add_field = None if cat else "category"
    counts = {k: cs._reserved_for(reserved, k) for k in [*(k for k, _, _ in keyed), "pwbd"]}  # noqa: SLF001
    mine = next((k for k, c, _ in keyed if c == cat), None)
    return {
        "reserved": counts,
        # The table's rows, in order. ``yours`` marks the aspirant's own.
        "rows": [{"key": k, "label": label, "count": counts[k], "yours": k == mine} for k, _, label in keyed],
        "total": sum(counts[k] or 0 for k, _, _ in keyed),
        "your_category": {"category": cat, "label": cs.schema2.category_label(cat),
                          "count": counts[mine] if mine else None} if cat else None,
        # The profile field that would show the aspirant's row.
        "add_field": add_field,
        "pwbd_count": counts["pwbd"] if cs.is_pwbd(profile) else None,
        "source": ctx.source(rule),
    }


# ── assembly ────────────────────────────────────────────────────────────────

def _sections(ctx: _Ctx, stream: Mapping[str, Any] | None, profile: Mapping[str, Any]) -> dict[str, Any]:
    crules, baseline = ctx.rules_for(stream)
    if crules:
        semantic, legacy = cs.split_rules(crules, baseline)
    else:
        semantic, legacy = [], list(baseline)
    return {
        "age": _age(ctx, semantic, profile, stream),
        "education": _education(ctx, crules, semantic, legacy, profile, stream),
        "attempts": _attempts(ctx, crules, legacy, baseline, profile, stream),
        "posts": _posts(ctx, semantic, profile),
    }


def _category_matters(ctx: _Ctx, stream: Mapping[str, Any] | None) -> tuple[bool, bool]:
    """``(category, pwbd)``: does any rule of this stream turn on them?"""
    crules, baseline = ctx.rules_for(stream)
    rules = crules + baseline
    relax = [cs._value(r) for r in rules if r.get("rule_type") == "age_relaxation"]  # noqa: SLF001
    scopes = {r.get("scope") for r in rules}
    category = bool(scopes & set(CATEGORIES)) or any(
        v.get("kind") == "category" or v.get("category") for v in relax)
    pwbd = "pwd" in scopes or any(v.get("kind") == "pwbd" for v in relax)
    return category, pwbd


def _missing_inputs(ctx: _Ctx, stream: Mapping[str, Any] | None, profile: Mapping[str, Any],
                    sections: Mapping[str, Any], verdict: Mapping[str, Any]) -> tuple[list[dict[str, Any]], bool]:
    """``(missing_inputs, blocking)``. ``blocking`` is true when a field that
    can change the answer is absent from the profile itself."""
    fields: list[str] = []
    category_matters, pwbd_matters = _category_matters(ctx, stream)
    if sections["age"] is not None and not (profile.get("date_of_birth") or profile.get("dob")):
        fields.append("date_of_birth")
    # ELIG-FIX-4: under a state category scheme (D20) the category comes from
    # the aspirant's domicile and state category, so those are asked for.
    crules, baseline = ctx.rules_for(stream)
    scheme = cs.schema2.resolve_scheme(cs.split_rules(crules, baseline)[0], profile)
    category_fields = scheme["missing"] if scheme["override"] else (
        ["category"] if cs.user_category(profile) is None else [])
    if category_matters:
        fields.extend(category_fields)
    if pwbd_matters and profile.get("pwbd_status") is None:
        fields.append("pwbd_status")
    if sections["education"]["paths"] and not (
            profile.get("all_education_records") or profile.get("education_records")):
        fields.append("education")
    # A missing category alone never downgrades the evaluator's own verdict:
    # the evaluator judged on the unrelaxed limits, and a category can only add
    # relaxations. The page says so instead ("Your category may add
    # relaxations").
    blocking = any(f not in category_fields for f in fields)
    edu = sections["education"]
    needs_certificate = not edu["any_path_passes"] and any(
        p["cgpa_basis"] == "conversion_certificate" for p in edu["paths"])
    if needs_certificate and verdict.get("status") != "not_eligible":
        # C5: no verified university formula and no equivalence point.
        fields.append("university_conversion_certificate")
    for f in verdict.get("missing_fields") or []:
        if needs_certificate and f in ("qualification_details", "education_percentage"):
            continue
        if f not in fields and not (f in ("education_level", "qualification_details", "disciplines",
                                          "education_percentage") and "education" in fields):
            fields.append(f)
    return [{"field": f, "prompt": _PROMPT.get(f, f"Add your {f.replace('_', ' ')}.")} for f in fields], blocking


def _case(sections: Mapping[str, Any], category: str, pwbd: bool) -> dict[str, Any]:
    age, edu, att, posts = sections["age"], sections["education"], sections["attempts"], sections["posts"]
    return {
        "category": category,
        "label": _LABEL[category] + (" · PwBD" if pwbd else ""),
        "pwbd": pwbd,
        "age": {k: age[k] for k in ("relaxation_years", "born_on_or_after", "born_on_or_before",
                                    "applied", "not_applied", "to_check", "if_posts_reserved")} if age else None,
        "education": {
            "paths": [{k: p[k] for k in ("key", "level", "disciplines", "certifications", "required_pct",
                                         "unrelaxed_pct", "equivalent_cgpa", "applies_to", "source")}
                      for p in edu["paths"]],
            "not_applied": edu["not_applied"],
        },
        "attempts": {k: att[k] for k in ("known", "unlimited", "limit", "source", "not_applied")} if att else None,
        "posts_for_category": (posts["your_category"] or {}).get("count") if posts else None,
    }


def _inputs(profile: Mapping[str, Any]) -> dict[str, Any]:
    """The aspirant's own profile values the page prefills (never a default)."""
    records = profile.get("all_education_records") or profile.get("education_records") or []
    return {
        "date_of_birth": profile.get("date_of_birth") or profile.get("dob"),
        "category": cs.claimed_category(profile),
        "pwbd": cs.is_pwbd(profile) if profile.get("pwbd_status") is not None else None,
        "ex_serviceman": profile.get("ex_serviceman"),
        "education": [
            {
                "level": r.get("level"), "degree": r.get("degree"), "stream": r.get("stream"),
                "grading_system": r.get("grading_system"),
                "marks_obtained": r.get("marks_obtained"), "marks_max": r.get("marks_max"),
                "cgpa": r.get("cgpa"), "cgpa_basis": r.get("cgpa_basis"),
                "percentage": r.get("percentage"),
                "university_name": r.get("university_name"),
                "result_status": r.get("result_status"),
                "result_declared_date": r.get("result_declared_date"),
                "awaited": bool(r.get("awaited")),
                "cgpa_formula": r.get("cgpa_formula"),
            }
            for r in records
        ],
    }


def build_requirements(data: Mapping[str, Any], profile: Mapping[str, Any],
                       stream_key: str | None = None) -> dict[str, Any]:
    """The payload for one exam's verified rows (``load_verified``) and one
    evaluator profile (``_load_user_profile``). Pure: no database access."""
    ctx = _Ctx(data)
    exam = data["exam"]
    has_rules = bool(ctx.cycle_rules or ctx.baseline)
    stream_verdicts = [
        {"stream_key": s.get("stream_key"), "name": s.get("name"),
         "status": ctx.judge(s, profile)["status"]}
        for s in ctx.streams
    ] if has_rules else []

    stream: dict[str, Any] | None = None
    selected_by = None
    if ctx.streams:
        stream = next((s for s in ctx.streams if stream_key and s.get("stream_key") == stream_key), None)
        selected_by = "request" if stream is not None else "default"
        if stream is None:
            # No stream asked for: open on the one the verdict favours.
            order = {"eligible": 0, "conditional": 1, "unknown": 2, "not_eligible": 3}
            ranked = sorted(range(len(ctx.streams)),
                            key=lambda i: (order.get(stream_verdicts[i]["status"], 4) if stream_verdicts else 0, i))
            stream = ctx.streams[ranked[0]]

    out: dict[str, Any] = {
        "exam_id": exam["id"], "slug": exam.get("slug"), "exam_name": exam.get("name"),
        "verified_only": True, "has_verified_rules": has_rules,
        "basis": ctx.basis, "basis_cycle": basis_cycle(ctx.cycle),
        "pending_cycle": data.get("pending_cycle"),
        "stream": {"stream_key": stream.get("stream_key"), "name": stream.get("name"),
                   "selected_by": selected_by} if stream else None,
        "stream_unit": "post" if any(((s.get("metadata") or {}).get("unit") == "post") for s in ctx.streams) else "stream",
        "streams": stream_verdicts,
        "unknown_stream": bool(stream_key) and selected_by != "request",
    }
    if not has_rules:
        return {**out, "verdict": None, "age": None, "education": None, "attempts": None,
                "posts": None, "missing_inputs": [], "cases": [], "inputs": _inputs(profile)}

    sections = _sections(ctx, stream, profile)
    verdict = ctx.judge(stream, profile)
    missing_inputs, blocking = _missing_inputs(ctx, stream, profile, sections, verdict)
    # C2: a missing input is never "eligible". The evaluator's own status is
    # kept alongside; nothing else about the verdict is altered.
    status = "conditional" if verdict["status"] == "eligible" and blocking else verdict["status"]
    cases = [
        _case(_sections(ctx, stream, {**profile, "category": c, "sub_category": None,
                                      # Read only under a state category scheme (D20).
                                      "state_category": c,
                                      "pwbd_status": "yes" if p else "none"}), c, p)
        for c in CATEGORIES for p in (False, True)
    ]
    return {
        **out,
        "verdict": {
            "status": status,
            "evaluator_status": verdict["status"],
            "reasons": list(verdict.get("reasons") or []),
            "missing_fields": list(verdict.get("missing_fields") or []),
            "explanations": list(verdict.get("explanations") or []),
            "advantages": list(verdict.get("advantages") or []),
            "eligible_until": verdict.get("eligible_until"),
            "eligible_from": verdict.get("eligible_from"),
            **({"warnings": list(verdict["warnings"])} if verdict.get("warnings") else {}),
        },
        **sections,
        "missing_inputs": missing_inputs,
        "cases": cases,
        "inputs": _inputs(profile),
    }


def personal_requirements(sb: Any, slug: str, user_id: str, stream_key: str | None = None) -> dict[str, Any] | None:
    """``None`` when the exam does not exist (or is retired)."""
    data = public_rules.load_verified(sb, slug)
    if data is None:
        return None
    profile = ev._load_user_profile(sb, user_id)  # noqa: SLF001
    return build_requirements(data, profile, stream_key)
