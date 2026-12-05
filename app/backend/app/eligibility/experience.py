"""Typed work experience for eligibility (ELIG-1, decision D7).

``years_of`` counts COMPLETED years of matching experience up to a reckoning
date. Only records whose type / role level / organisation kind / employment
basis match the requirement count; ``excluded_types`` never count; with
``post_qualification`` only time after the qualifying result date counts.
Overlapping records are merged so the same months are never counted twice.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Iterable, Mapping

EXPERIENCE_TYPES: tuple[str, ...] = (
    "lending_credit", "risk_management", "treasury", "audit_compliance", "vc_pe_debt",
    "retail_lending_only", "legal_law_officer", "advocate_practice", "recovery",
    "contract_management", "translation_rajbhasha", "it_systems", "ai_ml", "web_app_dev",
    "rdbms_sql", "it_security", "it_infra_network", "research_teaching", "other",
)
ROLE_LEVELS: tuple[str, ...] = ("officer", "clerical", "other")
EMPLOYMENT_BASES: tuple[str, ...] = ("permanent", "direct_contract", "third_party", "self_employed")
ORGANISATION_KINDS: tuple[str, ...] = (
    "scb", "aifi", "rbi", "sebi", "psu_insurer", "nbfc", "fintech", "mfi", "cpse",
    "government", "court_tribunal", "private", "startup_dpiit", "other",
)

MISSING = "missing"

# ── Controlled vocabularies for ELIG-SCHEMA-2 (D16–D24). Each tuple mirrors a
#    migration-322 SQL function of the same name (``_elig_<name>()``);
#    tests/exam_eligibility/test_elig_schema_2_vocab.py keeps them equal. ──
SUBJECTS: tuple[str, ...] = (
    "physics", "chemistry", "mathematics", "biology", "botany", "zoology", "english",
    "hindi", "economics", "statistics", "commerce", "accountancy", "business_studies",
    "computer_science", "information_technology", "electronics", "geography",
    "history", "political_science", "sociology", "psychology", "agriculture",
    "home_science", "physical_education",
)
LANGUAGES: tuple[str, ...] = (
    "assamese", "bengali", "bodo", "dogri", "english", "gujarati", "hindi", "kannada",
    "kashmiri", "konkani", "maithili", "malayalam", "manipuri", "marathi", "nepali", "odia",
    "punjabi", "sanskrit", "santali", "sindhi", "tamil", "telugu", "urdu",
)
#: ISO 3166-2:IN subdivision codes → names.
STATE_NAMES: dict[str, str] = {
    "AN": "Andaman and Nicobar Islands", "AP": "Andhra Pradesh", "AR": "Arunachal Pradesh",
    "AS": "Assam", "BR": "Bihar", "CH": "Chandigarh", "CT": "Chhattisgarh",
    "DH": "Dadra and Nagar Haveli and Daman and Diu", "DL": "Delhi", "GA": "Goa",
    "GJ": "Gujarat", "HR": "Haryana", "HP": "Himachal Pradesh", "JK": "Jammu and Kashmir",
    "JH": "Jharkhand", "KA": "Karnataka", "KL": "Kerala", "LA": "Ladakh", "LD": "Lakshadweep",
    "MP": "Madhya Pradesh", "MH": "Maharashtra", "MN": "Manipur", "ML": "Meghalaya",
    "MZ": "Mizoram", "NL": "Nagaland", "OD": "Odisha", "PY": "Puducherry", "PB": "Punjab",
    "RJ": "Rajasthan", "SK": "Sikkim", "TN": "Tamil Nadu", "TG": "Telangana", "TR": "Tripura",
    "UP": "Uttar Pradesh", "UT": "Uttarakhand", "WB": "West Bengal",
}
STATE_CODES: tuple[str, ...] = tuple(STATE_NAMES)
#: RPwD Act 2016 categories (a–e) and the sub-codes used in notifications.
PWBD_CATEGORY_OF: dict[str, str] = {
    "B": "a", "LV": "a",
    "D": "b", "HH": "b",
    "OA": "c", "OL": "c", "OAL": "c", "BL": "c", "CP": "c", "LC": "c", "DW": "c", "AAV": "c",
    "ASD(M)": "d", "SLD": "d", "MI": "d",
    "MD": "e",
}
PWBD_CODES: tuple[str, ...] = ("a", "b", "c", "d", "e", *PWBD_CATEGORY_OF)
MARITAL_STATUSES: tuple[str, ...] = ("unmarried", "married", "widowed", "divorced", "separated")
NATIONALITY_STATUSES: tuple[str, ...] = (
    "indian_citizen", "nepal", "bhutan", "tibetan_refugee_pre_1962", "pio_migrated",
)
ESM_RELEASE_MODES: tuple[str, ...] = ("completed_term", "own_request", "medical", "invalidment", "other")
GENDERS: tuple[str, ...] = ("male", "female", "transgender")
LANGUAGE_LEVELS: tuple[str, ...] = ("class_10", "class_12", "graduation")
CENTRAL_CATEGORIES: tuple[str, ...] = ("sc", "st", "obc", "ews", "general")
#: A category code of any scheme (central or state), as migration 322's
#: ``_elig_is_category_code`` checks it.
CATEGORY_CODE_PATTERN = r"^[a-z][a-z0-9_]{0,23}$"


def _as_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _months_between(start: date, end_exclusive: date) -> int:
    if end_exclusive <= start:
        return 0
    months = (end_exclusive.year - start.year) * 12 + (end_exclusive.month - start.month)
    if end_exclusive.day < start.day:
        months -= 1
    return max(months, 0)


def _attr_match(record: Mapping[str, Any], key: str, allowed: Iterable[str] | None) -> bool | None:
    """True / False, or None when the record lacks the attribute."""
    if allowed is None:
        return True
    value = record.get(key)
    if value is None:
        return None
    return value in set(allowed)


def classify(record: Mapping[str, Any], requirement: Mapping[str, Any]) -> bool | None:
    """Does this record count toward ``requirement``? None = can't tell."""
    etype = record.get("experience_type")
    excluded = set(requirement.get("excluded_types") or [])
    if etype is not None and etype in excluded:
        return False
    checks = [
        _attr_match(record, "experience_type", requirement.get("experience_types") or []),
        _attr_match(record, "role_level", requirement.get("role_levels")),
        _attr_match(record, "organisation_kind", requirement.get("organisation_kinds")),
        _attr_match(record, "employment_basis", requirement.get("employment_bases")),
    ]
    if False in checks:
        return False
    if None in checks:
        return None
    return True


def years_of(
    records: Iterable[Mapping[str, Any]],
    requirement: Mapping[str, Any],
    qualification_date: date | None = None,
    *,
    reckoned_on: date | None = None,
    min_years: float | None = None,
) -> int | str:
    """Completed years of matching experience, or ``'missing'``.

    ``reckoned_on`` defaults to ``requirement['reckoned_on']``; with no
    resolvable reckoning date the answer is ``'missing'`` (never today).
    ``'missing'`` is also returned when ``post_qualification`` is set and
    ``qualification_date`` is unknown, or when a record that might count lacks
    the attribute or dates needed to decide (unless the definite count already
    reaches ``min_years``).
    """
    reckon = reckoned_on or _as_date(requirement.get("reckoned_on"))
    if reckon is None:
        return MISSING
    post_q = bool(requirement.get("post_qualification"))
    if post_q and qualification_date is None:
        return MISSING

    intervals: list[tuple[date, date]] = []
    undecidable = False
    for rec in records:
        verdict = classify(rec, requirement)
        if verdict is False:
            continue
        start = _as_date(rec.get("start_date"))
        if start is None:
            undecidable = True
            continue
        end = _as_date(rec.get("end_date"))
        end_excl = min(end, reckon) + timedelta(days=1) if end else reckon + timedelta(days=1)
        if post_q and qualification_date is not None:
            start = max(start, qualification_date)
        if end_excl <= start:
            continue
        if verdict is None:
            undecidable = True
            continue
        intervals.append((start, end_excl))

    intervals.sort()
    merged: list[tuple[date, date]] = []
    for s, e in intervals:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    years = sum(_months_between(s, e) for s, e in merged) // 12

    if undecidable:
        if min_years is not None and years >= min_years:
            return years
        return MISSING
    return years
