"""Pydantic mirrors of the ``value_json`` validators of migrations 315 and 322
(ELIG-1 L4, ELIG-SCHEMA-2 L2).

One model per cycle-only rule_type. Each mirrors the SQL ``is_valid_*``
function key for key, so the admin writer rejects a shape with a 422 and
exact field paths before the database CHECK would reject it with a 23514:

  * unknown keys are rejected (``_elig_only_keys``);
  * integers are JSON numbers with an integral value, never booleans
    (``_elig_is_int``);
  * dates are ``YYYY-MM-DD`` strings that are real dates (``_elig_is_iso_date``);
  * text is a non-blank string (``_elig_is_text``).

The database CHECK stays authoritative; this layer exists for clear errors.

Category codes (ELIG-SCHEMA-2 D20): a row is checked against the code pattern
here, as in SQL. Whether a code belongs to the cycle's ``category_scheme`` is
a cross-row check, :func:`scheme_errors`, run by the pack linter and the admin
writer.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    ValidationError,
    model_validator,
)

from app.eligibility.experience import (
    CATEGORY_CODE_PATTERN,
    CENTRAL_CATEGORIES,
    EMPLOYMENT_BASES,
    ESM_RELEASE_MODES,
    EXPERIENCE_TYPES,
    GENDERS,
    LANGUAGE_LEVELS,
    LANGUAGES,
    NATIONALITY_STATUSES,
    ORGANISATION_KINDS,
    PWBD_CODES,
    ROLE_LEVELS,
    STATE_CODES,
    SUBJECTS,
)

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _json_number(v: Any) -> Any:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError("must be a JSON number")
    return v


def _json_int(v: Any) -> Any:
    _json_number(v)
    if v != int(v):
        raise ValueError("must be a whole number")
    return int(v)


def _iso_date(v: Any) -> Any:
    if not isinstance(v, str) or not _ISO.match(v):
        raise ValueError("must be a YYYY-MM-DD date string")
    try:
        date.fromisoformat(v)
    except ValueError as exc:
        raise ValueError("must be a real calendar date") from exc
    return v


def _text(v: Any) -> Any:
    if not isinstance(v, str) or not v.strip():
        raise ValueError("must be a non-empty string")
    return v


_CODE = re.compile(CATEGORY_CODE_PATTERN)
_STREAM_KEY = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def _category_code(v: Any) -> Any:
    if not isinstance(v, str) or not _CODE.match(v):
        raise ValueError("must be a category code (lower case, e.g. obc, nt_b, open)")
    return v


def _stream_key(v: Any) -> Any:
    if not isinstance(v, str) or not _STREAM_KEY.match(v):
        raise ValueError("must be a stream key")
    return v


def _bounded(lo_exclusive: float, hi: float):
    def check(v: Any) -> Any:
        _json_number(v)
        if not lo_exclusive < v <= hi:
            raise ValueError(f"must be greater than {lo_exclusive:g} and at most {hi:g}")
        return v
    return check


JNum = Annotated[float, BeforeValidator(_json_number)]
JInt = Annotated[int, BeforeValidator(_json_int)]
IsoDate = Annotated[str, BeforeValidator(_iso_date)]
Text = Annotated[str, BeforeValidator(_text)]

ExperienceType = Literal[EXPERIENCE_TYPES]  # type: ignore[valid-type]
RoleLevel = Literal[ROLE_LEVELS]  # type: ignore[valid-type]
OrganisationKind = Literal[ORGANISATION_KINDS]  # type: ignore[valid-type]
EmploymentBasis = Literal[EMPLOYMENT_BASES]  # type: ignore[valid-type]
Category = Literal["sc", "st", "obc", "ews", "general"]
CategoryCode = Annotated[str, BeforeValidator(_category_code)]
StateCode = Literal[STATE_CODES]  # type: ignore[valid-type]
Subject = Literal[SUBJECTS]  # type: ignore[valid-type]
Language = Literal[LANGUAGES]  # type: ignore[valid-type]
Gender = Literal[GENDERS]  # type: ignore[valid-type]
NationalityStatus = Literal[NATIONALITY_STATUSES]  # type: ignore[valid-type]
PwbdCode = Literal[PWBD_CODES]  # type: ignore[valid-type]
ReleaseMode = Literal[ESM_RELEASE_MODES]  # type: ignore[valid-type]
LanguageLevel = Literal[LANGUAGE_LEVELS]  # type: ignore[valid-type]
StreamKey = Annotated[str, BeforeValidator(_stream_key)]
Stage = Literal["PST", "PET", "medical"]


def _nonempty(item):
    return Annotated[list[item], Field(min_length=1)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DobWindow(_Strict):
    """``age_as_on`` is the notification's age cut-off date ("age as on ...").

    It is what an age-relaxation ceiling is measured on, and is separate from
    ``qualification_as_on``, which may be a different date or absent.
    """

    born_on_or_after: IsoDate
    born_on_or_before: IsoDate
    age_as_on: IsoDate

    @model_validator(mode="after")
    def _ordered(self):
        if self.born_on_or_after > self.born_on_or_before:
            raise ValueError("born_on_or_after must be on or before born_on_or_before")
        if self.born_on_or_before >= self.age_as_on:
            raise ValueError("age_as_on must be after born_on_or_before")
        return self


class AgeRelaxation(_Strict):
    kind: Literal["category", "pwbd", "ex_serviceman", "experience", "qualification", "gender", "other"]
    years: Annotated[JInt, Field(ge=1)]
    #: A central code, or a state scheme's (D20); checked against the cycle's
    #: scheme by :func:`scheme_errors`.
    category: CategoryCode | None = None
    requires_reserved_posts: StrictBool
    cumulative_with_category: StrictBool
    max_years: Annotated[JInt, Field(ge=1)] | None = None
    ceiling_age: Annotated[JInt, Field(ge=1)] | None = None
    experience_types: Annotated[list[ExperienceType], Field(min_length=1)] | None = None
    qualification: Text | None = None
    label: Text | None = None
    method: Literal["standard", "service_deduction"]
    #: D19: applies only to aspirants domiciled in this state.
    region: StateCode | None = None
    #: D24: ex-servicemen detail.
    min_service_years: Annotated[JInt, Field(ge=1)] | None = None
    release_modes: _nonempty(ReleaseMode) | None = None
    #: ELIG-FIX-3: applies only to an aspirant of one of these genders
    #: (``profiles.gender``); gender not entered → ``conditional``. Required
    #: for kind ``gender``; on kind ``other`` it narrows who the unchecked
    #: relaxation can reach.
    genders: _nonempty(Gender) | None = None

    @model_validator(mode="after")
    def _kind_fields(self):
        if self.kind == "category" and self.category is None:
            raise ValueError("kind 'category' requires category")
        if self.kind == "experience" and self.experience_types is None:
            raise ValueError("kind 'experience' requires experience_types")
        if self.kind == "qualification" and self.qualification is None:
            raise ValueError("kind 'qualification' requires qualification")
        if self.kind == "gender" and self.genders is None:
            raise ValueError("kind 'gender' requires genders")
        if self.method == "service_deduction" and self.kind != "ex_serviceman":
            raise ValueError("method 'service_deduction' is only valid for kind 'ex_serviceman'")
        if self.kind != "ex_serviceman" and (self.min_service_years is not None
                                             or self.release_modes is not None):
            raise ValueError("min_service_years and release_modes are only valid for kind 'ex_serviceman'")
        return self


CENTRAL_RESERVED_KEYS = ("ur", "ews", "obc", "sc", "st", "pwbd")


def reserved_posts_errors(data: Any) -> list[dict[str, str]]:
    """Field-path errors for a reserved_posts object (migration 322's
    ``is_valid_reserved_posts``)."""
    if not isinstance(data, dict):
        return [{"path": "value_json", "message": "reserved_posts requires a JSON object"}]
    out: list[dict[str, str]] = []
    region = data.get("region")
    if region is not None and region not in STATE_CODES:
        out.append({"path": "value_json.region", "message": "must be a state code (e.g. MH, BR)"})
    keys = [k for k in data if k != "region"]
    if not keys:
        out.append({"path": "value_json", "message": "at least one category count is required"})
    for k in keys:
        path = f"value_json.{k}"
        if not isinstance(k, str) or not _CODE.match(k):
            out.append({"path": path, "message": "not a category code (lower case, e.g. obc, nt_b, open)"})
            continue
        try:
            n = _json_int(data[k])
        except ValueError as exc:
            out.append({"path": path, "message": str(exc)})
            continue
        if n < 0:
            out.append({"path": path, "message": "Input should be greater than or equal to 0"})
    if keys and all(k in CENTRAL_RESERVED_KEYS for k in keys):
        for k in CENTRAL_RESERVED_KEYS:
            if k not in data:
                out.append({"path": f"value_json.{k}", "message": "Field required"})
    return out


class ReservedPosts(BaseModel):
    """Posts per category (D19/D20). With central keys only, all six are
    required (migration 315). Any other category code makes it a state
    scheme's row: every key a category code with a whole number ≥ 0.
    ``region`` (a state code) marks a per-state row."""

    model_config = ConfigDict(extra="allow")

    region: StateCode | None = None

    @model_validator(mode="before")
    @classmethod
    def _counts(cls, data: Any) -> Any:
        errors = reserved_posts_errors(data)
        if errors:
            raise ValueError("; ".join(f"{e['path']}: {e['message']}" for e in errors))
        return data

    def counts(self) -> dict[str, int]:
        return {k: int(v) for k, v in (self.model_extra or {}).items()}


def _equivalence_point(v: Any) -> Any:
    if not isinstance(v, (list, tuple)) or len(v) != 2:
        raise ValueError("each point must be [cgpa, percentage]")
    cgpa, pct = (_json_number(x) for x in v)
    if not 0 < cgpa <= 10:
        raise ValueError("cgpa must be in (0, 10]")
    if not 0 < pct <= 100:
        raise ValueError("percentage must be in (0, 100]")
    return [cgpa, pct]


class CgpaEquivalence(_Strict):
    scale: JNum
    points: Annotated[list[Annotated[list[float], BeforeValidator(_equivalence_point)]],
                      Field(min_length=1)]

    @model_validator(mode="after")
    def _ten_point(self):
        if self.scale != 10:
            raise ValueError("scale must be 10")
        return self


class MarksPolicy(_Strict):
    basis: Literal["aggregate_all_semesters", "not_stated"]
    rounding: Literal["truncate", "not_stated"]
    university_formula_first: StrictBool
    cgpa_equivalence: CgpaEquivalence | None = None
    #: D29: a CGPA on another scale is converted to 10 (cgpa × 10 / scale,
    #: truncated to two decimals) before the equivalence points are read.
    normalise_to_10: StrictBool | None = None


class QualificationAsOn(_Strict):
    date: IsoDate


class Waiver(_Strict):
    rule_type: Literal["discipline", "certification"]
    value_text: Text


class ResultAwaitedPolicy(_Strict):
    allowed: StrictBool
    proof_by: Literal["before_phase_3", "before_joining", "with_mains_application", "by_date"] | None = None
    proof_date: IsoDate | None = None
    exceptions: list[Waiver] | None = None

    @model_validator(mode="after")
    def _dated(self):
        if self.proof_by == "by_date" and self.proof_date is None:
            raise ValueError("proof_by 'by_date' requires proof_date")
        return self


class ExperienceAlternative(_Strict):
    kind: Literal["knockout", "desirable"]
    min_years: Annotated[JNum, Field(ge=0)]
    experience_types: Annotated[list[ExperienceType], Field(min_length=1)]
    role_levels: Annotated[list[RoleLevel], Field(min_length=1)] | None = None
    organisation_kinds: Annotated[list[OrganisationKind], Field(min_length=1)] | None = None
    employment_bases: Annotated[list[EmploymentBasis], Field(min_length=1)] | None = None
    post_qualification: StrictBool
    reckoned_on: IsoDate
    excluded_types: list[ExperienceType] | None = None


class ExperienceRequirement(ExperienceAlternative):
    waived_by: list[Waiver] | None = None
    alternatives: list[ExperienceAlternative] | None = None


class ApplicationLimit(_Strict):
    max_streams: Annotated[JInt, Field(ge=1)] | None = None
    max_posts: Annotated[JInt, Field(ge=1)] | None = None
    #: D25: "apply for only one of" these streams. Never a knockout.
    exclusive_groups: _nonempty(Annotated[list[StreamKey], Field(min_length=2)]) | None = None


# ── ELIG-SCHEMA-2 rule types (migration 322) ────────────────────────────────

class MaritalStatus(_Strict):
    """D16. Unmarried only by default; ``accepts`` widens it."""

    required: Literal["unmarried"]
    applies_to_genders: _nonempty(Gender) | None = None
    until: Literal["training_completion", "appointment"] | None = None
    accepts: _nonempty(Literal["widowed", "divorced", "separated"]) | None = None


class SubjectRequirement(_Strict):
    """D17. Subjects studied at a level."""

    level: Literal["class_12", "graduation"]
    all_of: list[Subject]
    any_of: _nonempty(Subject) | None = None
    min_percentage_in_subjects: Annotated[float, BeforeValidator(_bounded(0, 100))] | None = None

    @model_validator(mode="after")
    def _something(self):
        if not self.all_of and self.any_of is None:
            raise ValueError("all_of or any_of must name a subject")
        return self


_Cm = Annotated[float, BeforeValidator(_bounded(0, 200))]


class PhysicalRow(_Strict):
    gender: Gender
    categories: _nonempty(CategoryCode) | None = None
    regions: _nonempty(StateCode) | None = None
    min_height_cm: Annotated[float, BeforeValidator(_bounded(0, 250))]
    min_chest_cm: _Cm | None = None
    chest_expansion_cm: _Cm | None = None
    min_weight_kg: Annotated[float, BeforeValidator(_bounded(0, 300))] | None = None


class PhysicalStandard(_Strict):
    """D18. Measured at a stage; never decides eligibility on its own."""

    stage: Stage
    rows: _nonempty(PhysicalRow)
    relaxations_text: Text | None = None


class MedicalCategory(_Strict):
    code: Text
    label: Text
    vision_text: Text | None = None


class MedicalStandard(_Strict):
    """D18. Informational only."""

    stage: Stage
    categories: _nonempty(MedicalCategory)


class Domicile(_Strict):
    """D19."""

    mode: Literal["required", "vacancy_by_domicile"]
    states: _nonempty(StateCode) | None = None
    proof: Literal["domicile_certificate", "self_declared"] | None = None

    @model_validator(mode="after")
    def _states(self):
        if self.mode == "required" and self.states is None:
            raise ValueError("mode 'required' needs states")
        return self


class CategoryScheme(_Strict):
    """D20. One per cycle, cycle-wide."""

    scheme: Literal["central", "state"]
    state_code: StateCode | None = None
    categories: _nonempty(CategoryCode)
    non_domicile_category: Literal["general", "open"]

    @model_validator(mode="after")
    def _scheme(self):
        if self.scheme == "state" and self.state_code is None:
            raise ValueError("scheme 'state' needs state_code")
        if self.scheme == "central":
            if self.state_code is not None:
                raise ValueError("scheme 'central' has no state_code")
            extra = [c for c in self.categories if c not in CENTRAL_CATEGORIES]
            if extra:
                raise ValueError("central categories are sc, st, obc, ews, general "
                                 f"(not {', '.join(extra)})")
        return self


class LanguageRequirement(_Strict):
    """D21."""

    language: Language
    mode: Literal["read_write_speak", "studied_as_subject"]
    level: LanguageLevel | None = None


class NationalitySet(_Strict):
    """D22."""

    allowed: _nonempty(NationalityStatus)


class PwbdSuitability(_Strict):
    """D23. RPwD Act categories a–e or sub-codes."""

    suitable: _nonempty(PwbdCode)


class AgeRelaxationPolicy(_Strict):
    """D26. On a stream: no cycle-wide age relaxation applies to it."""

    none: Literal[True]
    clause: Text | None = None

    @model_validator(mode="before")
    @classmethod
    def _strict_true(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("none") is not True:
            raise ValueError("none must be true")
        return data


MODELS: dict[str, type[BaseModel]] = {
    "dob_window": DobWindow,
    "age_relaxation": AgeRelaxation,
    "reserved_posts": ReservedPosts,
    "marks_policy": MarksPolicy,
    "qualification_as_on": QualificationAsOn,
    "result_awaited_policy": ResultAwaitedPolicy,
    "experience_requirement": ExperienceRequirement,
    "application_limit": ApplicationLimit,
    # migration 322
    "marital_status": MaritalStatus,
    "subject_requirement": SubjectRequirement,
    "physical_standard": PhysicalStandard,
    "medical_standard": MedicalStandard,
    "domicile": Domicile,
    "category_scheme": CategoryScheme,
    "language_requirement": LanguageRequirement,
    "nationality_set": NationalitySet,
    "pwbd_suitability": PwbdSuitability,
    "age_relaxation_policy": AgeRelaxationPolicy,
}

#: Migration 322's rule types.
SCHEMA_2_RULE_TYPES = frozenset({
    "marital_status", "subject_requirement", "physical_standard", "medical_standard", "domicile",
    "category_scheme", "language_requirement", "nationality_set", "pwbd_suitability",
    "age_relaxation_policy",
})

#: rule_types whose rows must be scope 'all' (the CHECKs of 315 and 322).
SCOPE_ALL_ONLY = frozenset({"dob_window", "age_relaxation"}) | SCHEMA_2_RULE_TYPES
#: Cycle-wide only (stream_id NULL) / per stream only (stream_id set).
CYCLE_WIDE_ONLY = frozenset({"category_scheme"})
STREAM_ONLY = frozenset({"age_relaxation_policy"})

#: Default when a cycle has no category_scheme row: today's central behaviour.
CENTRAL_SCHEME: dict[str, Any] = {
    "scheme": "central", "state_code": None, "categories": list(CENTRAL_CATEGORIES),
    "non_domicile_category": "general",
}


def rule_discriminator(rule_type: Any, value_json: Any) -> str:
    """Migration 322's ``_elig_rule_discriminator``: what tells two rows of one
    rule_type apart on the same (cycle, stream, scope)."""
    if not isinstance(value_json, dict):
        return ""
    key = {"reserved_posts": "region", "physical_standard": "stage", "medical_standard": "stage",
           "language_requirement": "language", "subject_requirement": "level"}.get(rule_type)
    value = value_json.get(key) if key else None
    return "" if value is None else str(value)


def scope_errors(rule_type: str, scope: Any, *, cycle_wide: bool) -> list[dict[str, str]]:
    """The scope / stream placement the CHECKs of 315 and 322 require."""
    out = []
    if rule_type in SCOPE_ALL_ONLY and scope != "all":
        out.append({"path": "scope", "message": f"{rule_type} rows must have scope 'all'"})
    if rule_type in CYCLE_WIDE_ONLY and not cycle_wide:
        out.append({"path": "stream_id", "message": f"{rule_type} is cycle-wide: one per cycle, no stream"})
    if rule_type in STREAM_ONLY and cycle_wide:
        out.append({"path": "stream_id", "message": f"{rule_type} applies to one stream: set the stream"})
    return out


def scheme_errors(rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Category codes checked against the cycle's ``category_scheme`` (D20).

    ``rules`` are one cycle's rows (``rule_type``, ``value_json`` and an
    optional ``index`` echoed back). Returns ``[{"index", "path", "message"}]``.
    Central scheme (the default): age_relaxation categories are sc / st / obc /
    ews / general and reserved_posts keys are ur / ews / obc / sc / st / pwbd.
    State scheme: both use the scheme's categories (plus pwbd for posts).
    """
    schemes = [r for r in rules if r.get("rule_type") == "category_scheme"]
    out: list[dict[str, Any]] = []
    for extra in schemes[1:]:
        out.append({"index": extra.get("index"), "path": "rule_type",
                    "message": "a cycle has one category_scheme"})
    scheme = (schemes[0].get("value_json") if schemes else None) or CENTRAL_SCHEME
    central = scheme.get("scheme") != "state"
    cats = set(scheme.get("categories") or [])
    name = "the central scheme" if central else f"the {scheme.get('state_code')} state scheme"
    for r in rules:
        v = r.get("value_json") if isinstance(r.get("value_json"), dict) else {}
        rt = r.get("rule_type")
        if rt == "age_relaxation" and v.get("category") is not None and v["category"] not in cats:
            out.append({"index": r.get("index"), "path": "value_json.category",
                        "message": f"'{v['category']}' is not a category of {name}"})
        elif rt == "reserved_posts":
            keys = {k for k in v if k != "region"}
            allowed = set(CENTRAL_RESERVED_KEYS) if central else cats | {"pwbd"}
            for k in sorted(keys - allowed):
                out.append({"index": r.get("index"), "path": f"value_json.{k}",
                            "message": f"'{k}' is not a reserved-post key of {name}"})
            if central and keys != set(CENTRAL_RESERVED_KEYS):
                for k in sorted(set(CENTRAL_RESERVED_KEYS) - keys):
                    out.append({"index": r.get("index"), "path": f"value_json.{k}",
                                "message": f"{name} needs '{k}'"})
        elif rt == "physical_standard":
            for i, row in enumerate(v.get("rows") or []):
                for c in row.get("categories") or []:
                    if c not in cats:
                        out.append({"index": r.get("index"), "path": f"value_json.rows.{i}.categories",
                                    "message": f"'{c}' is not a category of {name}"})
    return out


def value_json_errors(rule_type: str, value_json: Any) -> list[dict[str, str]]:
    """``[{"path", "message"}]`` for an invalid ``value_json``; ``[]`` when valid.

    Paths are rooted at ``value_json`` (``value_json.cgpa_equivalence.points.0``).
    """
    model = MODELS.get(rule_type)
    if model is None:
        return []
    if not isinstance(value_json, dict):
        return [{"path": "value_json", "message": f"{rule_type} requires a JSON object"}]
    if rule_type == "reserved_posts":
        return reserved_posts_errors(value_json)
    try:
        model.model_validate(value_json)
    except ValidationError as exc:
        out = []
        for err in exc.errors(include_url=False):
            # Drop pydantic's internal validator labels from the path.
            loc = [str(p) for p in err.get("loc", ())]
            loc = [p for p in loc if not p.startswith(("function-", "literal["))]
            msg = err.get("msg", "invalid")
            if msg.startswith("Value error, "):
                msg = msg[len("Value error, "):]
            out.append({"path": ".".join(["value_json", *loc]), "message": msg})
        return out
    return []
