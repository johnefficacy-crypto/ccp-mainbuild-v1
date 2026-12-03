"""Pydantic mirrors of migration 315's ``value_json`` validators (ELIG-1 L4).

One model per cycle-only rule_type. Each mirrors the SQL ``is_valid_*``
function key for key, so the admin writer rejects a shape with a 422 and
exact field paths before the database CHECK would reject it with a 23514:

  * unknown keys are rejected (``_elig_only_keys``);
  * integers are JSON numbers with an integral value, never booleans
    (``_elig_is_int``);
  * dates are ``YYYY-MM-DD`` strings that are real dates (``_elig_is_iso_date``);
  * text is a non-blank string (``_elig_is_text``).

The database CHECK stays authoritative; this layer exists for clear errors.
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

from app.eligibility.experience import EMPLOYMENT_BASES, EXPERIENCE_TYPES, ORGANISATION_KINDS, ROLE_LEVELS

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


JNum = Annotated[float, BeforeValidator(_json_number)]
JInt = Annotated[int, BeforeValidator(_json_int)]
IsoDate = Annotated[str, BeforeValidator(_iso_date)]
Text = Annotated[str, BeforeValidator(_text)]

ExperienceType = Literal[EXPERIENCE_TYPES]  # type: ignore[valid-type]
RoleLevel = Literal[ROLE_LEVELS]  # type: ignore[valid-type]
OrganisationKind = Literal[ORGANISATION_KINDS]  # type: ignore[valid-type]
EmploymentBasis = Literal[EMPLOYMENT_BASES]  # type: ignore[valid-type]
Category = Literal["sc", "st", "obc", "ews", "general"]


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
    kind: Literal["category", "pwbd", "ex_serviceman", "experience", "qualification", "other"]
    years: Annotated[JInt, Field(ge=1)]
    category: Category | None = None
    requires_reserved_posts: StrictBool
    cumulative_with_category: StrictBool
    max_years: Annotated[JInt, Field(ge=1)] | None = None
    ceiling_age: Annotated[JInt, Field(ge=1)] | None = None
    experience_types: Annotated[list[ExperienceType], Field(min_length=1)] | None = None
    qualification: Text | None = None
    label: Text | None = None
    method: Literal["standard", "service_deduction"]

    @model_validator(mode="after")
    def _kind_fields(self):
        if self.kind == "category" and self.category is None:
            raise ValueError("kind 'category' requires category")
        if self.kind == "experience" and self.experience_types is None:
            raise ValueError("kind 'experience' requires experience_types")
        if self.kind == "qualification" and self.qualification is None:
            raise ValueError("kind 'qualification' requires qualification")
        if self.method == "service_deduction" and self.kind != "ex_serviceman":
            raise ValueError("method 'service_deduction' is only valid for kind 'ex_serviceman'")
        return self


class ReservedPosts(_Strict):
    ur: Annotated[JInt, Field(ge=0)]
    ews: Annotated[JInt, Field(ge=0)]
    obc: Annotated[JInt, Field(ge=0)]
    sc: Annotated[JInt, Field(ge=0)]
    st: Annotated[JInt, Field(ge=0)]
    pwbd: Annotated[JInt, Field(ge=0)]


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


MODELS: dict[str, type[BaseModel]] = {
    "dob_window": DobWindow,
    "age_relaxation": AgeRelaxation,
    "reserved_posts": ReservedPosts,
    "marks_policy": MarksPolicy,
    "qualification_as_on": QualificationAsOn,
    "result_awaited_policy": ResultAwaitedPolicy,
    "experience_requirement": ExperienceRequirement,
    "application_limit": ApplicationLimit,
}

#: rule_types whose rows must be scope 'all' (315's CHECKs).
SCOPE_ALL_ONLY = frozenset({"dob_window", "age_relaxation"})


def value_json_errors(rule_type: str, value_json: Any) -> list[dict[str, str]]:
    """``[{"path", "message"}]`` for an invalid ``value_json``; ``[]`` when valid.

    Paths are rooted at ``value_json`` (``value_json.cgpa_equivalence.points.0``).
    """
    model = MODELS.get(rule_type)
    if model is None:
        return []
    if not isinstance(value_json, dict):
        return [{"path": "value_json", "message": f"{rule_type} requires a JSON object"}]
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
