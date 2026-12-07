"""Competition pack format v1 (EI-VC-3, VC-D11).

Unknown keys are rejected everywhere. Every populated value of a metric row
(``vacancy_total``, each ``vacancy_by_category`` key, each ``cutoff_by_category``
key) carries exactly one evidence entry whose ``claim_value`` is that value — a
count for vacancies, the ``marks`` of the cutoff object for cutoffs. The linter
enforces that coverage; the model only fixes the shape.

EI-VC-5 (VC-D29, VC-D30): a ``cycle_summary`` may also carry the status keys
(``STATUS_KEYS``) that commit copies into the row's ``metadata``:
``vacancy_basis`` (``final`` | ``advertised``) and ``cutoffs_status``
(``not_published``, with ``cutoffs_status_note`` and optionally the
``cutoffs_not_published_phases`` it is limited to). They are claims about the
document, not values: they need no evidence entry, and a ``cycle_summary``
that carries only ``cutoffs_status`` has no values and no evidence.
"""
from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.exam_eligibility.packs.models import Manifest  # noqa: F401 — the same manifest format

PACK_VERSION = 1

StreamKey = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")]
NonBlank = Annotated[str, Field(min_length=1)]
Page = Annotated[int, Field(ge=1)]
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-fA-F]{64}$")]

DOCUMENT_KINDS = ("cutoff_notice", "final_result", "marks_notice", "vacancy_notice", "notification")
CLAIM_FIELDS = ("vacancy_total", "vacancy_by_category", "cutoff_by_category")
#: EI-VC-5: copied into ``exam_competition_metrics.metadata`` by commit (328).
STATUS_KEYS = ("vacancy_basis", "cutoffs_status", "cutoffs_status_note", "cutoffs_not_published_phases")
CUTOFFS_STATUS_NOTE_MAX = 300


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PackCycle(_Strict):
    year: int
    cycle_name: NonBlank | None = None


class PackSource(_Strict):
    pdf_sha256: Sha256
    document_kind: Literal["cutoff_notice", "final_result", "marks_notice", "vacancy_notice", "notification"]
    title: NonBlank
    manifest_path: NonBlank
    text_path: NonBlank


class PackStream(_Strict):
    stream_key: StreamKey
    name: Annotated[str, Field(min_length=1, max_length=200)]


class PackEvidence(_Strict):
    claim_field: Literal["vacancy_total", "vacancy_by_category", "cutoff_by_category"]
    category_code: NonBlank | None = None
    #: The value this entry proves: vacancy_total, a category's vacancy count,
    #: or a category's cutoff ``marks``.
    claim_value: float
    page_start: Page
    page_end: Page
    quote: NonBlank

    @model_validator(mode="after")
    def _category_matches_field(self) -> "PackEvidence":
        if self.claim_field == "vacancy_total" and self.category_code is not None:
            raise ValueError("vacancy_total evidence must not name a category_code")
        if self.claim_field != "vacancy_total" and self.category_code is None:
            raise ValueError(f"{self.claim_field} evidence needs a category_code")
        return self


class PackMetric(_Strict):
    kind: Literal["cycle_summary", "phase_cutoff"]
    phase_slug: NonBlank | None = None
    stream_key: StreamKey | None = None
    score_basis: Literal["raw", "normalised"] = "raw"
    vacancy_total: Annotated[int, Field(ge=0)] | None = None
    vacancy_by_category: dict[str, Any] | None = None
    breakdown_complete: bool | None = None
    cutoff_by_category: dict[str, Any] | None = None
    # EI-VC-5 status keys — cycle_summary only, no evidence.
    vacancy_basis: Literal["final", "advertised"] | None = None
    cutoffs_status: Literal["not_published"] | None = None
    cutoffs_status_note: Annotated[str, Field(min_length=1, max_length=CUTOFFS_STATUS_NOTE_MAX)] | None = None
    cutoffs_not_published_phases: Annotated[list[NonBlank], Field(min_length=1)] | None = None
    #: One entry per populated value (the linter checks coverage). Empty only
    #: for a cycle_summary that records nothing but ``cutoffs_status``.
    evidence: list[PackEvidence] = Field(default_factory=list)

    @model_validator(mode="after")
    def _phase_iff_cutoff(self) -> "PackMetric":
        if self.kind == "phase_cutoff" and not self.phase_slug:
            raise ValueError("a phase_cutoff metric needs phase_slug")
        if self.kind == "cycle_summary" and self.phase_slug is not None:
            raise ValueError("a cycle_summary metric must not name phase_slug")
        return self

    @model_validator(mode="after")
    def _status_keys(self) -> "PackMetric":
        present = [k for k in STATUS_KEYS if getattr(self, k) is not None]
        if self.kind == "phase_cutoff" and present:
            raise ValueError(f"{', '.join(present)}: only a cycle_summary metric may carry status keys")
        if self.cutoffs_status is not None and not (self.cutoffs_status_note or "").strip():
            raise ValueError("cutoffs_status needs cutoffs_status_note (where it was searched)")
        if self.cutoffs_status is None and (self.cutoffs_status_note is not None
                                            or self.cutoffs_not_published_phases is not None):
            raise ValueError("cutoffs_status_note and cutoffs_not_published_phases need cutoffs_status")
        phases = self.cutoffs_not_published_phases or []
        if len(set(phases)) != len(phases):
            raise ValueError("cutoffs_not_published_phases lists a phase twice")
        if self.vacancy_basis is not None and self.vacancy_total is None and not self.vacancy_by_category:
            raise ValueError("vacancy_basis describes vacancies; the metric carries none")
        has_value = (self.vacancy_total is not None or bool(self.vacancy_by_category)
                     or bool(self.cutoff_by_category))
        if not has_value and self.cutoffs_status is None:
            raise ValueError("a metric needs at least one value (or, for a cycle_summary, cutoffs_status)")
        return self


class Pack(_Strict):
    pack_version: Literal[1]
    exam_slug: NonBlank
    cycle: PackCycle
    source: PackSource
    streams: list[PackStream]
    metrics: Annotated[list[PackMetric], Field(min_length=1)]


def pack_json_schema() -> dict[str, Any]:
    schema = Pack.model_json_schema()
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "competition-pack.schema.json",
        "title": "Competition pack v1",
        **{k: v for k, v in schema.items() if k != "title"},
    }
