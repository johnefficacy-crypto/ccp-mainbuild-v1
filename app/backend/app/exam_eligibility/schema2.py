"""ELIG-SCHEMA-2 evaluation: the cycle rule types of migration 322 (D16–D29).

Called from :func:`cycle_semantics.evaluate_cycle_stream`. A cycle with none of
these rule types gets nothing from this module, so its verdict is unchanged.

Every branch names its clause (D10): an explanation ends with the rule's
``clause_ref`` in brackets when the rule has one.

Status rules (docs/architecture/eligibility-notification-semantics.md):

  * marital_status, subject_requirement, domicile (mode ``required``),
    language_requirement, nationality_set — tri-state: a missing profile
    field is ``conditional``, never ``eligible``.
  * physical_standard / medical_standard — never change the verdict. Below a
    published standard adds a blocking *warning*; no measurements add an
    advisory explanation only.
  * domicile (mode ``vacancy_by_domicile``), application_limit
    ``exclusive_groups``, age_relaxation_policy — explanations only.
  * category_scheme, pwbd_suitability and the ex-servicemen detail act on the
    age relaxation (see :mod:`cycle_semantics`).
"""
from __future__ import annotations

import re
from typing import Any, Iterable, Mapping

from app.eligibility.experience import (
    LANGUAGE_LEVELS,
    PWBD_CATEGORY_OF,
    STATE_NAMES,
)
from app.exam_eligibility.value_json import CENTRAL_SCHEME

# ── small helpers ───────────────────────────────────────────────────────────


def _value(rule: Mapping[str, Any] | None) -> dict[str, Any]:
    v = (rule or {}).get("value_json")
    return v if isinstance(v, dict) else {}


def _rows(rules: Iterable[Mapping[str, Any]], rule_type: str) -> list[Mapping[str, Any]]:
    return [r for r in rules if r.get("rule_type") == rule_type]


def _norm(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    return text or None


#: ``aspirant_reservations.sub_category`` values for the OBC creamy layer.
_CREAMY_LAYER = frozenset({"creamy_layer", "creamy-layer", "creamy layer", "creamy"})


def is_obc_creamy_layer(profile: Mapping[str, Any]) -> bool:
    """An OBC aspirant in the creamy layer (``sub_category``, the OBC
    sub-category since migration 324). Such an aspirant is not entitled to
    OBC reservation and is evaluated as General (ELIG-TEST-1 F1)."""
    cat = _norm(profile.get("category"))
    return bool(cat and cat.startswith("obc")) and _norm(profile.get("sub_category")) in _CREAMY_LAYER


def cite(rule: Mapping[str, Any] | None) -> str:
    clause = (rule or {}).get("clause_ref")
    return f" ({clause})" if clause else ""


def _component(status: str, reasons=None, missing=None, explanations=None) -> dict[str, Any]:
    return {"status": status, "reasons": list(reasons or []), "missing_fields": list(missing or []),
            "explanations": list(explanations or [])}


def _join(items: list[str], last: str = "and") -> str:
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + f" {last} " + items[-1]


# ── states ──────────────────────────────────────────────────────────────────

_STATE_ALIASES = {
    "orissa": "OD", "pondicherry": "PY", "nct of delhi": "DL", "new delhi": "DL",
    "uttaranchal": "UT", "jammu & kashmir": "JK", "andaman & nicobar islands": "AN",
    "dadra and nagar haveli": "DH", "daman and diu": "DH", "chattisgarh": "CT",
    "telengana": "TG",
}
_STATE_BY_NAME = {name.lower(): code for code, name in STATE_NAMES.items()}


def state_code(value: Any) -> str | None:
    """An ISO 3166-2:IN code from a code or a state name (case-insensitive)."""
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    if not text:
        return None
    if text.upper() in STATE_NAMES:
        return text.upper()
    low = text.lower()
    return _STATE_BY_NAME.get(low) or _STATE_ALIASES.get(low)


def state_name(code: str | None) -> str:
    return STATE_NAMES.get(code or "", code or "")


def aspirant_state(profile: Mapping[str, Any]) -> str | None:
    """D19: ``profiles.domicile_state``, falling back to ``aspirant_location.state``."""
    return state_code(profile.get("domicile_state")) or state_code(profile.get("location_state"))


# ── gender ──────────────────────────────────────────────────────────────────

_GENDER = {"male": "male", "m": "male", "man": "male", "men": "male",
           "female": "female", "f": "female", "woman": "female", "women": "female",
           "transgender": "transgender", "third_gender": "transgender", "trans": "transgender"}
_GENDER_PLURAL = {"male": "men", "female": "women", "transgender": "transgender persons"}


def gender(profile: Mapping[str, Any]) -> str | None:
    return _GENDER.get(_norm(profile.get("gender")) or "")


def genders_text(genders: Iterable[str]) -> str:
    """"women", "women and transgender persons" (ELIG-FIX-3)."""
    return _join([_GENDER_PLURAL.get(g, g) for g in genders], "and")


# ── categories (D20) ────────────────────────────────────────────────────────

CATEGORY_LABEL = {
    "sc": "SC", "st": "ST", "obc": "OBC", "ews": "EWS", "general": "General", "open": "Open",
    "vj_a": "VJ(A)", "nt_b": "NT(B)", "nt_c": "NT(C)", "nt_d": "NT(D)", "sbc": "SBC", "sebc": "SEBC",
}


def category_label(code: str | None) -> str:
    if not code:
        return ""
    return CATEGORY_LABEL.get(code, code.replace("_", " ").upper())


def resolve_scheme(rules: list[dict[str, Any]], profile: Mapping[str, Any]) -> dict[str, Any]:
    """The cycle's category scheme and this aspirant's category under it,
    resolved once per cycle before age relaxation and reserved posts.

    ``override`` is False for the central scheme (the default, today's
    behaviour): the profile's category is used unchanged.
    """
    rows = _rows(rules, "category_scheme")
    rule = rows[0] if rows else None
    v = _value(rule) or CENTRAL_SCHEME
    out: dict[str, Any] = {"rule": rule, "scheme": v.get("scheme", "central"), "override": False,
                           "category": None, "missing": [], "explanations": []}
    if out["scheme"] != "state":
        return out
    state = v.get("state_code")
    name = state_name(state)
    cats = list(v.get("categories") or [])
    home = aspirant_state(profile)
    out["override"] = True
    if home is None:
        out["missing"] = ["domicile_state"]
        out["explanations"].append(
            f"This exam uses the {name} category scheme: your category here depends on whether you are "
            f"domiciled in {name}. Add your domicile state{cite(rule)}.")
        return out
    if home != state:
        nd = v.get("non_domicile_category") or "general"
        out["category"] = nd
        out["explanations"].append(
            f"You are not domiciled in {name}, so you are treated as {category_label(nd)} for age "
            f"relaxation and reserved posts{cite(rule)}.")
        return out
    # Migration 323: aspirant_reservations.state_category, never the OBC
    # sub-category (sub_category), so an OBC-NCL aspirant keeps both.
    sub = _norm(profile.get("state_category"))
    if sub in cats:
        out["category"] = sub
        out["explanations"].append(
            f"{name} category: {category_label(sub)}, as the {name} category scheme applies to you"
            f"{cite(rule)}.")
    else:
        out["missing"] = ["state_category"]
        out["explanations"].append(
            f"Add your {name} category ({', '.join(category_label(c) for c in cats)}) to apply "
            f"its age relaxation and reserved posts{cite(rule)}.")
    return out


def with_scheme(profile: Mapping[str, Any], scheme: Mapping[str, Any]) -> Mapping[str, Any]:
    """The profile the age check reads: unchanged under the central scheme."""
    if not scheme.get("override"):
        return profile
    return {**profile, "_scheme_category": scheme.get("category"),
            "_scheme_missing": list(scheme.get("missing") or []) or ["category"]}


def scheme_view(rules: list[dict[str, Any]],
                profile: Mapping[str, Any]) -> tuple[dict[str, Any], Mapping[str, Any]]:
    """``(scheme, profile)`` for the age rules of one cycle (D20). The verdict
    and the requirements page both call this, so the category a relaxation is
    judged on cannot differ between them (ELIG-FIX-4)."""
    scheme = resolve_scheme(rules, profile)
    return scheme, with_scheme(profile, scheme)


# ── reserved posts by region (D19) ──────────────────────────────────────────

def reserved_row(rules: list[dict[str, Any]], profile: Mapping[str, Any]) -> tuple[dict[str, Any] | None, bool]:
    """``(row, domicile_missing)``: the reserved_posts row for this aspirant —
    their state's row when the cycle publishes per-state rows, else the
    region-less row. ``domicile_missing`` when only per-state rows exist and
    the aspirant's state is not known."""
    rows = _rows(rules, "reserved_posts")
    if not rows:
        return None, False
    plain = [r for r in rows if _value(r).get("region") is None]
    regional = [r for r in rows if _value(r).get("region") is not None]
    if not regional:
        return dict(plain[0]), False
    home = aspirant_state(profile)
    mine = next((r for r in regional if _value(r).get("region") == home), None) if home else None
    if mine is not None:
        return dict(mine), False
    if plain:
        return dict(plain[0]), False
    return None, home is None


def regional_relaxations(relaxations: list[dict[str, Any]], profile: Mapping[str, Any]) -> tuple[list[dict[str, Any]], bool]:
    """``(applicable, domicile_missing)``: age relaxations without a region,
    plus those for the aspirant's state (listed first)."""
    if not any(r.get("region") for r in relaxations):
        return relaxations, False
    home = aspirant_state(profile)
    mine = [r for r in relaxations if r.get("region") and r.get("region") == home]
    rest = [r for r in relaxations if not r.get("region")]
    missing = home is None and any(r.get("region") for r in relaxations)
    return mine + rest, missing


# ── PwBD suitability (D23) ──────────────────────────────────────────────────

_PWBD_WORDS = {
    "blind": "B", "blindness": "B", "low vision": "LV", "lv": "LV", "deaf": "D", "hard of hearing": "HH",
    "hh": "HH", "one arm": "OA", "one leg": "OL", "one arm and one leg": "OAL", "both legs": "BL",
    "cerebral palsy": "CP", "leprosy cured": "LC", "dwarfism": "DW", "acid attack victim": "AAV",
    "autism": "ASD(M)", "asd": "ASD(M)", "asd(m)": "ASD(M)", "specific learning disability": "SLD",
    "sld": "SLD", "mental illness": "MI", "mi": "MI", "multiple disabilities": "MD", "md": "MD",
    "locomotor": "c", "locomotor disability": "c", "visual": "a", "hearing": "b",
}


def pwbd_code(value: Any) -> str | None:
    """``aspirant_reservations.pwbd_disability_type`` (or a legacy ``pwd_type``) normalised to an RPwD Act sub-code
    (B, LV, D, HH, OA, …) or a category letter (a–e)."""
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    if raw in PWBD_CATEGORY_OF:
        return raw
    if raw.upper() in PWBD_CATEGORY_OF and len(raw) > 1:
        return raw.upper()
    low = raw.lower()
    if low in ("a", "b", "c", "d", "e"):
        return low
    if low.startswith("category ") and low[-1:] in "abcde":
        return low[-1]
    return _PWBD_WORDS.get(low)


def pwbd_suitability(rules: list[dict[str, Any]], profile: Mapping[str, Any]) -> tuple[str, str] | None:
    """``None`` without a pwbd_suitability rule; else ``(result, text)`` with
    result ``pass`` / ``fail`` / ``missing`` for this PwBD aspirant."""
    rows = _rows(rules, "pwbd_suitability")
    if not rows:
        return None
    rule = rows[0]
    suitable = list(_value(rule).get("suitable") or [])
    listed = ", ".join(suitable)
    # Migration 323: aspirant_reservations.pwbd_disability_type; a legacy PwBD
    # status word in pwd_type ("visual") still reads as its category letter.
    code = pwbd_code(profile.get("pwbd_disability_type")) or pwbd_code(profile.get("pwd_type"))
    if code is None:
        return "missing", (f"Add your disability type: this post is identified as suitable only for "
                           f"{listed}{cite(rule)}.")
    category = PWBD_CATEGORY_OF.get(code, code)
    if code in suitable or category in suitable:
        return "pass", f"Your disability ({code}) is among those identified as suitable ({listed}){cite(rule)}."
    if code == category and any(PWBD_CATEGORY_OF.get(s) == code for s in suitable):
        # Only the category letter is on file; the post lists sub-codes of it.
        return "missing", (f"Add your exact disability (sub-category): this post is suitable for "
                           f"{listed}{cite(rule)}.")
    return "fail", (f"PwBD age relaxation not applied: your disability ({code}) is not among those "
                    f"identified as suitable for this post ({listed}){cite(rule)}.")


# ── ex-servicemen detail (D24) ──────────────────────────────────────────────

_RELEASE_TEXT = {"completed_term": "on completing the term of engagement", "own_request": "at own request",
                 "medical": "on medical grounds", "invalidment": "on invalidment", "other": "otherwise"}


def esm_detail(row: Mapping[str, Any], profile: Mapping[str, Any]) -> tuple[str, str] | None:
    """``None`` when the relaxation sets no service detail; else
    ``(result, text)`` — ``missing`` (relaxation conditional, not granted),
    ``fail`` (not applied) or ``pass``."""
    need = row.get("min_service_years")
    modes = row.get("release_modes")
    if need is None and not modes:
        return None
    years, mode = profile.get("esm_service_years"), _norm(profile.get("esm_release_mode"))
    asks = []
    if need is not None and years is None:
        asks.append("years of service")
    if modes and mode is None:
        asks.append("mode of release")
    if asks:
        return "missing", (f"Ex-servicemen relaxation needs your {' and '.join(asks)} to be checked"
                           + (f" (at least {need} years" if need is not None else " (")
                           + (", released " + _join([_RELEASE_TEXT.get(m, m) for m in modes], "or")
                              if modes else "") + ").")
    try:
        short = need is not None and float(years) < float(need)
    except (TypeError, ValueError):
        short = False
    if short:
        return "fail", (f"Ex-servicemen age relaxation not applied: it needs at least {need} years of "
                        f"service (you have {years}).")
    if modes and mode not in modes:
        return "fail", ("Ex-servicemen age relaxation not applied: it is only for those released "
                        + _join([_RELEASE_TEXT.get(m, m) for m in modes], "or")
                        + f" (you were released {_RELEASE_TEXT.get(mode, mode)}).")
    return "pass", "Your service length and mode of release meet the ex-servicemen conditions."


# ── plain-language text (shared with the public explainer) ──────────────────

_UNTIL = {"training_completion": "until training is completed", "appointment": "until appointment"}
_LEVEL = {"class_10": "Class 10", "class_12": "Class 12", "graduation": "graduation"}


def _subject(s: str) -> str:
    return s.replace("_", " ").title().replace(" And ", " and ")


def marital_text(v: Mapping[str, Any]) -> str:
    genders = v.get("applies_to_genders")
    who = _join([_GENDER_PLURAL.get(g, g) for g in genders or []], "and") if genders else "candidates"
    accepted = ["unmarried", *(v.get("accepts") or [])]
    text = f"{_join([a.title() if i == 0 else a for i, a in enumerate(accepted)], 'or')} {who} only"
    if v.get("until"):
        text += ", " + _UNTIL.get(v["until"], v["until"])
    return text


def subject_text(v: Mapping[str, Any]) -> str:
    level = _LEVEL.get(v.get("level"), v.get("level") or "")
    parts = []
    if v.get("all_of"):
        parts.append(_join([_subject(s) for s in v["all_of"]], "and"))
    if v.get("any_of"):
        parts.append(("one of " if len(v["any_of"]) > 1 else "") + _join([_subject(s) for s in v["any_of"]], "or"))
    text = " plus ".join(parts) + f" in {level}"
    if v.get("min_percentage_in_subjects") is not None:
        text += f", with at least {v['min_percentage_in_subjects']:g}% in these subjects"
    return text


def _cm(x: Any) -> str:
    return f"{float(x):g}"


def physical_row_text(row: Mapping[str, Any], stage: str | None) -> str:
    who = [_GENDER_PLURAL.get(row.get("gender"), row.get("gender") or "")]
    if row.get("categories"):
        who.append(_join([category_label(c) for c in row["categories"]], "or"))
    if row.get("regions"):
        who.append(_join([state_name(r) for r in row["regions"]], "or"))
    bits = [f"Height measured at {stage or 'PST'}: {_cm(row['min_height_cm'])} cm"]
    if row.get("min_chest_cm") is not None:
        chest = f"chest {_cm(row['min_chest_cm'])} cm"
        if row.get("chest_expansion_cm") is not None:
            chest += f" (+{_cm(row['chest_expansion_cm'])} cm expanded)"
        bits.append(chest)
    if row.get("min_weight_kg") is not None:
        bits.append(f"weight {_cm(row['min_weight_kg'])} kg")
    return ", ".join(bits) + f" ({', '.join(w for w in who if w)})"


def domicile_text(v: Mapping[str, Any], scheme: Mapping[str, Any] | None = None) -> str:
    names = _join([state_name(s) for s in v.get("states") or []], "or")
    if v.get("mode") == "required":
        text = f"Only {names}-domiciled candidates can apply"
    else:
        text = "Vacancies are allotted by state of domicile: you compete for your own state's vacancies"
    if v.get("proof") == "domicile_certificate":
        text += " (domicile certificate required)"
    return text


def scheme_text(v: Mapping[str, Any]) -> str:
    if v.get("scheme") != "state":
        return "Central reservation categories: " + ", ".join(category_label(c) for c in v.get("categories") or [])
    name = state_name(v.get("state_code"))
    return (f"Only {name}-domiciled candidates can claim reserved posts and category age relaxation "
            f"({', '.join(category_label(c) for c in v.get('categories') or [])}); others are treated as "
            f"{category_label(v.get('non_domicile_category'))}")


_LANGUAGE_MODE = {"read_write_speak": "read, write and speak", "studied_as_subject": "have studied"}


def language_text(v: Mapping[str, Any]) -> str:
    lang = str(v.get("language") or "").title()
    if v.get("mode") == "studied_as_subject":
        level = _LEVEL.get(v.get("level"), "school")
        return f"{lang} studied as a subject up to at least {level}"
    return f"Must read, write and speak {lang}"


_NATIONALITY = {"indian_citizen": "citizens of India", "nepal": "subjects of Nepal", "bhutan": "subjects of Bhutan",
                "tibetan_refugee_pre_1962": "Tibetan refugees who came before 1 January 1962",
                "pio_migrated": "persons of Indian origin who migrated from the listed countries"}


def nationality_text(v: Mapping[str, Any]) -> str:
    return "Open to " + _join([_NATIONALITY.get(a, a) for a in v.get("allowed") or []], "or")


def plain_text(rule: Mapping[str, Any]) -> str | None:
    """One plain-language line for a migration-322 rule; ``None`` for others."""
    rt, v = rule.get("rule_type"), _value(rule)
    if rt == "marital_status":
        return marital_text(v)
    if rt == "subject_requirement":
        return subject_text(v)
    if rt == "physical_standard":
        return "; ".join(physical_row_text(r, v.get("stage")) for r in v.get("rows") or [])
    if rt == "medical_standard":
        return (f"Medical standard at the {'medical examination' if v.get('stage') == 'medical' else v.get('stage')}: "
                + "; ".join(c.get("label") + (f" ({c['vision_text']})" if c.get("vision_text") else "")
                            for c in v.get("categories") or []))
    if rt == "domicile":
        return domicile_text(v)
    if rt == "category_scheme":
        return scheme_text(v)
    if rt == "language_requirement":
        return language_text(v)
    if rt == "nationality_set":
        return nationality_text(v)
    if rt == "pwbd_suitability":
        return "Identified as suitable for persons with benchmark disabilities: " + ", ".join(v.get("suitable") or [])
    if rt == "age_relaxation_policy":
        return "No age relaxation applies to this stream"
    if rt == "application_limit" and v.get("exclusive_groups"):
        # D25. Only a limit with exclusive groups gets a line here; the others
        # keep their existing wording.
        return "; ".join("Apply for only one of: " + ", ".join(_stream_label(k) for k in group)
                         for group in v["exclusive_groups"])
    return None


_QC_LEVEL = {"10th": "Class 10", "12th": "Class 12", "diploma": "the diploma", "graduation": "the degree",
             "post_graduation": "the postgraduate degree", "phd": "the PhD"}


def qualification_notes(rule: Mapping[str, Any]) -> list[str]:
    """D27 / D28 display lines for a ``qualification_combination`` tree: the
    minimum course duration of a leaf and a cross-record AND. Display only;
    the evaluator decides."""
    if rule.get("rule_type") != "qualification_combination":
        return []
    notes: list[str] = []

    def walk(node: Any) -> None:
        if not isinstance(node, Mapping):
            return
        need = node.get("min_duration_years")
        if need is not None:
            what = (_QC_LEVEL.get(node.get("value_text"), "the qualification")
                    if node.get("rule_type") == "education_min_level" else "the qualification")
            notes.append(f"The course for {what} must last at least {float(need):g} years")
        if node.get("op") == "and" and node.get("cross_record") is True:
            notes.append("Each part may come from a different qualification you hold")
        for child in node.get("clauses") or []:
            walk(child)

    walk(_value(rule))
    return list(dict.fromkeys(notes))


# ── evaluation ──────────────────────────────────────────────────────────────

def _marital(rule: Mapping[str, Any], profile: Mapping[str, Any]) -> dict[str, Any] | None:
    v = _value(rule)
    text = marital_text(v) + cite(rule)
    genders = v.get("applies_to_genders")
    if genders:
        g = gender(profile)
        if g is None:
            return _component("conditional", [f"Requires: {text}."], ["gender", "marital_status"], [
                f"Add your gender and marital status: {text}."])
        if g not in genders:
            return None
    status = _norm(profile.get("marital_status"))
    accepted = {"unmarried", *(v.get("accepts") or [])}
    if status is None:
        return _component("conditional", [f"Requires: {text}."], ["marital_status"], [
            f"Add your marital status: {text}."])
    if status in accepted:
        return _component("eligible", [], [], [f"Marital status: {status}. {text}."])
    if rule.get("is_knockout", True):
        return _component("not_eligible", [f"{text}. You are {status}."], [], [f"{text}."])
    return _component("eligible", [], [], [f"{text}. You are {status}."])


_LEVEL_ALIASES = {
    "class_12": {"12th", "class_12", "class 12", "xii", "hsc", "intermediate", "senior_secondary"},
    "graduation": {"graduation", "graduate", "ug", "bachelor", "bachelors"},
}


def _subjects(rule: Mapping[str, Any], profile: Mapping[str, Any]) -> dict[str, Any]:
    v = _value(rule)
    text = subject_text(v)
    where = _LEVEL.get(v.get("level"), v.get("level"))
    aliases = _LEVEL_ALIASES.get(v.get("level"), {v.get("level")})
    records = [r for r in profile.get("education_records") or [] if _norm(r.get("level")) in aliases]
    known = [r for r in records if r.get("subjects") is not None]
    if not known:
        return _component("conditional", [f"Add your {where} subjects: requires {text}{cite(rule)}."],
                          ["subjects"], [f"Requires {text}{cite(rule)}."])
    all_of, any_of = set(v.get("all_of") or []), set(v.get("any_of") or [])

    def meets(rec: Mapping[str, Any]) -> bool:
        have = {str(s).lower() for s in rec.get("subjects") or []}
        return all_of <= have and (not any_of or bool(any_of & have))

    if any(meets(r) for r in known):
        if v.get("min_percentage_in_subjects") is not None:
            return _component(
                "conditional",
                [f"Needs at least {v['min_percentage_in_subjects']:g}% in these {where} subjects; "
                 f"subject-wise marks aren't recorded, so check your marksheet{cite(rule)}."],
                ["subject_marks"], [f"You studied the required subjects: {text}{cite(rule)}."])
        return _component("eligible", [], [], [f"You studied the required subjects: {text}{cite(rule)}."])
    if len(known) < len(records):
        return _component("conditional", [f"Add your {where} subjects: requires {text}{cite(rule)}."],
                          ["subjects"], [f"Requires {text}{cite(rule)}."])
    if rule.get("is_knockout", True):
        return _component("not_eligible", [f"Requires {text}{cite(rule)}."], [], [])
    return _component("eligible", [], [], [f"Desirable: {text}{cite(rule)}."])


def _physical(rule: Mapping[str, Any], profile: Mapping[str, Any], category: str | None,
              explanations: list[str], warnings: list[dict[str, Any]]) -> None:
    v = _value(rule)
    stage = v.get("stage")
    g, home = gender(profile), aspirant_state(profile)
    rows = [r for r in v.get("rows") or []
            if (g is None or r.get("gender") == g)
            and (not r.get("categories") or category is None or category in r["categories"])
            and (not r.get("regions") or home is None or home in r["regions"])]
    if g is not None and rows:
        # Most specific row first (region, then category), then the most lenient.
        rows.sort(key=lambda r: (not (r.get("regions") and home in r["regions"]),
                                 not (r.get("categories") and category in r["categories"]),
                                 float(r.get("min_height_cm") or 0)))
        rows = rows[:1]
    if not rows:
        return
    measured = profile.get("physical") or {}
    if g is None or not any(measured.get(k) is not None for k in ("height_cm", "chest_cm", "weight_kg")):
        for row in rows:
            explanations.append(physical_row_text(row, stage) + cite(rule) + ".")
        if v.get("relaxations_text"):
            explanations.append(f"Relaxations: {v['relaxations_text']}")
        return
    row = rows[0]
    below: list[str] = []
    checks = (("height_cm", "min_height_cm", "height"), ("chest_cm", "min_chest_cm", "chest"),
              ("weight_kg", "min_weight_kg", "weight"))
    for have_key, need_key, label in checks:
        have, need = measured.get(have_key), row.get(need_key)
        if have is not None and need is not None and float(have) < float(need):
            below.append(f"{need_key} {_cm(need)}, yours {_cm(have)}")
    if (row.get("chest_expansion_cm") is not None and measured.get("chest_cm") is not None
            and measured.get("chest_expanded_cm") is not None):
        expansion = float(measured["chest_expanded_cm"]) - float(measured["chest_cm"])
        if expansion < float(row["chest_expansion_cm"]):
            below.append(f"chest_expansion_cm {_cm(row['chest_expansion_cm'])}, yours {_cm(expansion)}")
    if below:
        warnings.append({
            "rule_type": "physical_standard", "blocking": True, "clause_ref": rule.get("clause_ref"),
            "text": f"Below the published physical standard ({'; '.join(below)}){cite(rule)}.",
        })
        if v.get("relaxations_text"):
            explanations.append(f"Relaxations: {v['relaxations_text']}")
    else:
        explanations.append(f"Your measurements meet the published standard. {physical_row_text(row, stage)}"
                            f"{cite(rule)}.")


def _domicile(rule: Mapping[str, Any], profile: Mapping[str, Any], rules: list[dict[str, Any]],
              explanations: list[str]) -> dict[str, Any] | None:
    v = _value(rule)
    home = aspirant_state(profile)
    proof = (" Keep your domicile certificate ready." if v.get("proof") == "domicile_certificate" else "")
    if v.get("mode") == "required":
        states = list(v.get("states") or [])
        names = _join([state_name(s) for s in states], "or")
        if home is None:
            return _component("conditional", [f"Requires domicile of {names}{cite(rule)}."], ["domicile_state"],
                              [f"Add your domicile state: only {names}-domiciled candidates can apply{cite(rule)}."])
        if home in states:
            return _component("eligible", [], [], [f"You are domiciled in {state_name(home)}, as required"
                                                   f"{cite(rule)}.{proof}"])
        if rule.get("is_knockout", True):
            return _component("not_eligible", [f"Only candidates domiciled in {names} can apply; you are "
                                               f"domiciled in {state_name(home)}{cite(rule)}."], [], [])
        return None
    # vacancy_by_domicile: never a knockout.
    if home is None:
        explanations.append("Vacancies are allotted by state of domicile: add your domicile state to see which "
                            f"state's vacancies you compete for{cite(rule)}.")
        return None
    text = f"You compete for {state_name(home)} vacancies"
    row = next((r for r in _rows(rules, "reserved_posts") if _value(r).get("region") == home), None)
    if row is not None:
        n = sum(int(x) for k, x in _value(row).items() if k not in ("region", "pwbd")
                and isinstance(x, (int, float)) and not isinstance(x, bool))
        text += f": {n} post" + ("" if n == 1 else "s")
    elif v.get("states") and home not in v["states"]:
        text += f" (this notification lists no {state_name(home)} vacancies)"
    explanations.append(text + cite(rule) + "." + proof)
    return None


_LEVEL_RANK = {lvl: i for i, lvl in enumerate(LANGUAGE_LEVELS)}


def _language(rule: Mapping[str, Any], profile: Mapping[str, Any]) -> dict[str, Any]:
    v = _value(rule)
    text = language_text(v) + cite(rule)
    lang = v.get("language")
    rows = profile.get("languages")
    row = next((r for r in rows or [] if _norm(r.get("language")) == lang), None)
    if row is None:
        return _component("conditional", [f"Requires: {text}."], ["languages"],
                          [f"Add the languages you know: {text}."])
    if v.get("mode") == "studied_as_subject":
        level = row.get("studied_at_level")
        need = v.get("level")
        if level is None:
            return _component("conditional", [f"Requires: {text}."], ["languages"],
                              [f"Add the level up to which you studied {lang.title()}: {text}."])
        if need is None or _LEVEL_RANK.get(level, -1) >= _LEVEL_RANK.get(need, 0):
            return _component("eligible", [], [], [f"You studied {lang.title()} up to "
                                                   f"{_LEVEL.get(level, level)}. {text}."])
        status = "not_eligible" if rule.get("is_knockout", True) else "eligible"
        return _component(status, [f"{text}. You studied it up to {_LEVEL.get(level, level)}."]
                          if status == "not_eligible" else [], [], [f"{text}."])
    flags = [row.get("can_read"), row.get("can_write"), row.get("can_speak")]
    if all(f is True for f in flags):
        return _component("eligible", [], [], [f"You read, write and speak {lang.title()}. {text}."])
    if any(f is False for f in flags):
        status = "not_eligible" if rule.get("is_knockout", True) else "eligible"
        return _component(status, [f"{text}."] if status == "not_eligible" else [], [], [f"{text}."])
    return _component("conditional", [f"Requires: {text}."], ["languages"],
                      [f"Say whether you read, write and speak {lang.title()}: {text}."])


_INDIAN = {"indian", "india", "indian_citizen", "indian citizen", "citizen of india"}


def nationality_status(profile: Mapping[str, Any]) -> str | None:
    """``profiles.nationality_status``; a legacy ``nationality`` of "Indian"
    reads as ``indian_citizen``."""
    status = _norm(profile.get("nationality_status"))
    if status:
        return status
    return "indian_citizen" if _norm(profile.get("nationality")) in _INDIAN else None


def _nationality(rule: Mapping[str, Any], profile: Mapping[str, Any]) -> dict[str, Any]:
    v = _value(rule)
    allowed = list(v.get("allowed") or [])
    text = nationality_text(v) + cite(rule)
    status = nationality_status(profile)
    if status is None:
        return _component("conditional", [f"{text}."], ["nationality_status"], [f"Add your nationality: {text}."])
    if status in allowed:
        lines = [f"Nationality: {_NATIONALITY.get(status, status)} may apply{cite(rule)}."]
        if status != "indian_citizen":
            lines.append("You will need a certificate of eligibility issued by the Government of India.")
        return _component("eligible", [], [], lines)
    if rule.get("is_knockout", True):
        return _component("not_eligible", [f"{text}."], [], [])
    return _component("eligible", [], [], [f"{text}."])


def _stream_label(key: str) -> str:
    return key.upper() if len(key) <= 5 else key.replace("_", " ").replace("-", " ").title()


def evaluate(rules: list[dict[str, Any]], profile: Mapping[str, Any], *, scheme: Mapping[str, Any],
             stream_name: str | None = None) -> dict[str, Any]:
    """``{components, explanations, warnings}`` for the migration-322 rule
    types (and the D25 exclusive groups) of one stream's merged cycle rules."""
    components: list[dict[str, Any]] = []
    explanations: list[str] = list(scheme.get("explanations") or [])
    warnings: list[dict[str, Any]] = []
    category = scheme.get("category") if scheme.get("override") else None
    if category is None and not scheme.get("override"):
        from app.exam_eligibility.cycle_semantics import user_category

        category = user_category(profile)

    for rule in _rows(rules, "nationality_set"):
        components.append(_nationality(rule, profile))
    for rule in _rows(rules, "domicile"):
        c = _domicile(rule, profile, rules, explanations)
        if c is not None:
            components.append(c)
    for rule in _rows(rules, "marital_status"):
        c = _marital(rule, profile)
        if c is not None:
            components.append(c)
    for rule in _rows(rules, "subject_requirement"):
        components.append(_subjects(rule, profile))
    for rule in _rows(rules, "language_requirement"):
        components.append(_language(rule, profile))
    for rule in _rows(rules, "physical_standard"):
        _physical(rule, profile, category, explanations, warnings)
    for rule in _rows(rules, "medical_standard"):
        explanations.append(plain_text(rule) + cite(rule) + ".")
    for rule in _rows(rules, "pwbd_suitability"):
        from app.exam_eligibility.cycle_semantics import is_pwbd

        if is_pwbd(profile):
            explanations.append(f"{plain_text(rule)}{cite(rule)}.")
    for rule in _rows(rules, "age_relaxation_policy"):
        where = stream_name or "this stream"
        explanations.append(f"No age relaxation applies to {where}{cite(rule)}.")
    for rule in _rows(rules, "application_limit"):
        for group in _value(rule).get("exclusive_groups") or []:
            explanations.append("Apply for only one of: " + ", ".join(_stream_label(k) for k in group)
                                + f"{cite(rule)}.")
    return {"components": components, "explanations": explanations, "warnings": warnings}
