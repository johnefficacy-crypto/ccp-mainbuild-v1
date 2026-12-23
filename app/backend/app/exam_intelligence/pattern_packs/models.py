"""Pattern pack format v1 (PATTERN-DATA-1, D9).

Unknown keys are rejected everywhere. Every populated value of a phase
(``total_questions``, ``total_marks``, ``duration_mins``, ``negative_marking``)
and of a section (``question_count``, ``marks``, ``duration_mins``,
``negative_marking``) carries exactly one evidence entry whose ``field_path``
names it and whose ``claim_value`` is that value. The linter enforces that
coverage and the arithmetic; the model only fixes the shape.

``phase_slug`` names a phase that already exists on the cycle: a pack never
creates phases. ``subjects[0]`` of a section is its primary subject — it becomes
``exam_phase_sections.subject_id``; every listed subject becomes a row of
``exam_phase_section_subjects``.

Two optional section fields steer the commit (PATTERN-DATA-1-FIX1):

  ``marks_per_question_varies``  the section mixes questions of different marks
                                 (NABARD Phase II Paper II: 1- and 2-mark
                                 questions). Its per-question penalty is then not
                                 one number, so it is stored as NULL with the
                                 source kept in metadata; it is never averaged.
  ``replaces_section_label``     the label of the live section this one replaces.
                                 The commit updates that row in place (label,
                                 primary subject and every field) instead of
                                 inserting a second section beside it.

PATTERN-DATA-3 adds, all optional (packs without them read exactly as before):

  evidence ``kind``      ``pdf`` (the default: a quote on the pack's source
                         document's pages) or ``secondary_web``: a value the
                         official document does not state machine-readably,
                         taken from an authoritative web page (``url``,
                         ``retrieved_on``, ``publisher``, ``quote``). Recorded
                         internally only; never shown to aspirants. The linter
                         checks its shape, not the page.
  phase ``papers``       ``[{label, duration_mins}]``: a paper whose time is
                         stated for the paper, not per section (PAPER-TIME-1).
  section ``paper``      the label of the phase paper the section belongs to.

COV-WAVES-1-FIX1 adds evidence ``kind`` ``official_document`` (F3): a value an
official body states in a document other than the pack's notice, e.g. a UPSC
question paper's "contains 150 items". It carries ``url`` (on an official host),
``pdf_sha256`` of that document, ``page_start``/``page_end``, ``retrieved_on``,
``publisher`` and the ``quote``. A count read off a span of numbered items gives
``item_range`` ``[first, last]`` and quotes the first or last item. Like
secondary_web it is not on the staged PDF, so the server never checks it and the
review needs the operator's confirmation. The source rule (locked, F3):
secondary_web is never used for a new pack field.

COV-WAVES-1 (D5) adds, optional:

  cycle ``pattern_from_year``  the pattern is carried forward from an earlier
                         cycle's notice: ``cycle.year`` is the cycle the pack
                         writes to, ``pattern_from_year`` the year of the notice
                         it cites (the manifest's ``cycle_year``). The source
                         document is stored with the note "pattern from <year>
                         notice"; re-check the pack when the later notice lands.

PACK-SEL-1 (E1) adds, optional (a pack without them reads exactly as before):

  section ``selection_kind``  ``compulsory`` (the default: every candidate sits
                         it), ``elective`` (the candidate sits ONE section of
                         its ``elective_group``; a generated mock serves exactly
                         one, chosen at mock start) or ``qualifying`` (sat by
                         everyone, scored and shown separately, excluded from
                         the total score).
  section ``elective_group``  the choice an elective section belongs to (e.g.
                         ``branch``). Required on an elective section, refused
                         on any other. A phase has at most one group in v1.

Both are stored on ``exam_phase_sections`` (columns from migration 287, kinds
widened by 364). The commit writes them only for a section whose pack entry
names ``selection_kind``; a section that does not keeps its live value.
"""
from __future__ import annotations

from datetime import date
from typing import Annotated, Any, Literal, Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.exam_eligibility.packs.models import Manifest  # noqa: F401 — the same manifest format

PACK_VERSION = 1

NonBlank = Annotated[str, Field(min_length=1)]
Page = Annotated[int, Field(ge=1)]
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-fA-F]{64}$")]
Slug = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,127}$")]
AnswerMode = Literal["objective", "descriptive", "mixed"]
SelectionKind = Literal["compulsory", "elective", "qualifying"]
KIND_COMPULSORY = "compulsory"
KIND_ELECTIVE = "elective"
KIND_QUALIFYING = "qualifying"

#: ``negative_marking`` claim values: the fraction ("1/3"), the absolute marks
#: ("0.50") or the literal "none".
NONE_CLAIM = "none"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FractionMarking(_Strict):
    """A share of the marks of the question ("1/4th of the marks assigned")."""

    form: Literal["fraction"]
    value: Annotated[str, Field(pattern=r"^\d+/\d+$")]


class AbsoluteMarking(_Strict):
    """A fixed number of marks per wrong answer ("0.50 marks for each wrong answer")."""

    form: Literal["absolute"]
    value: Annotated[str, Field(pattern=r"^\d+(\.\d+)?$")]


class NoMarking(_Strict):
    form: Literal["none"]


NegativeMarking = Annotated[Union[FractionMarking, AbsoluteMarking, NoMarking], Field(discriminator="form")]


def marking_claim(marking: FractionMarking | AbsoluteMarking | NoMarking) -> str:
    """The ``claim_value`` an evidence entry gives for this marking."""
    return NONE_CLAIM if isinstance(marking, NoMarking) else marking.value


class PackCycle(_Strict):
    year: int
    cycle_name: NonBlank | None = None
    #: The year of the earlier notice whose pattern this pack carries forward
    #: to ``year`` (COV-WAVES-1 D5). Absent: the notice is for ``year`` itself.
    pattern_from_year: int | None = None

    @model_validator(mode="after")
    def _carried_from_earlier(self) -> "PackCycle":
        if self.pattern_from_year is not None and self.pattern_from_year >= self.year:
            raise ValueError("pattern_from_year must be earlier than year")
        return self

    @property
    def notice_year(self) -> int:
        """The cycle year of the notice the pack cites."""
        return self.pattern_from_year if self.pattern_from_year is not None else self.year

    def pattern_note(self) -> str | None:
        """'pattern from <year> notice' for a carried-forward pack, else None."""
        return None if self.pattern_from_year is None else f"pattern from {self.pattern_from_year} notice"


class PackSource(_Strict):
    pdf_sha256: Sha256
    document_kind: Literal["notification"]
    title: NonBlank
    manifest_path: NonBlank
    text_path: NonBlank


class SubjectRef(_Strict):
    """Exactly one of ``subject_id`` / ``subject_slug``."""

    subject_id: UUID | None = None
    subject_slug: Slug | None = None

    @model_validator(mode="after")
    def _exactly_one(self) -> "SubjectRef":
        if (self.subject_id is None) == (self.subject_slug is None):
            raise ValueError("give exactly one of subject_id / subject_slug")
        return self

    def key(self) -> str:
        return str(self.subject_id) if self.subject_id is not None else f"slug:{self.subject_slug}"


class PackPaper(_Strict):
    """A paper of a phase whose time is stated for the paper (PAPER-TIME-1):
    its sections share ``duration_mins``."""

    label: Annotated[str, Field(min_length=1, max_length=200)]
    duration_mins: Annotated[int, Field(ge=1)] | None = None


class PackSection(_Strict):
    section_label: Annotated[str, Field(min_length=1, max_length=200)]
    sort_order: Annotated[int, Field(ge=0)]
    answer_mode: AnswerMode
    question_count: Annotated[int, Field(ge=1)] | None = None
    marks: Annotated[float, Field(gt=0)] | None = None
    #: NULL when the notification gives only a paper- or phase-level time.
    duration_mins: Annotated[int, Field(ge=1)] | None = None
    negative_marking: NegativeMarking | None = None
    #: The section mixes questions of different marks: no single per-question
    #: penalty exists, so ``negative_marking`` is stored as NULL (never averaged).
    marks_per_question_varies: bool = False
    #: The live section (same phase and stream) this one replaces in place.
    replaces_section_label: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    #: The label of the phase paper (``PackPhase.papers``) this section belongs to.
    paper: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    #: PACK-SEL-1 (E1): who sits the section. Absent = compulsory.
    selection_kind: SelectionKind = KIND_COMPULSORY
    #: The choice an elective section belongs to; only on elective sections.
    elective_group: Slug | None = None
    subjects: Annotated[list[SubjectRef], Field(min_length=1)]

    @property
    def names_selection(self) -> bool:
        """The pack entry states ``selection_kind`` (so the commit writes it)."""
        return "selection_kind" in self.model_fields_set


class PackPhase(_Strict):
    phase_slug: NonBlank
    answer_mode: AnswerMode
    total_questions: Annotated[int, Field(ge=1)] | None = None
    total_marks: Annotated[float, Field(gt=0)] | None = None
    duration_mins: Annotated[int, Field(ge=1)] | None = None
    negative_marking: NegativeMarking | None = None
    #: Papers whose time is stated per paper (PAPER-TIME-1). Optional.
    papers: list[PackPaper] = Field(default_factory=list)
    sections: Annotated[list[PackSection], Field(min_length=1)]


EVIDENCE_PDF = "pdf"
EVIDENCE_SECONDARY_WEB = "secondary_web"
EVIDENCE_OFFICIAL_DOCUMENT = "official_document"


class PackEvidence(_Strict):
    #: ``phases.<i>.<field>``, ``phases.<i>.sections.<j>.<field>`` or
    #: ``phases.<i>.papers.<k>.duration_mins``.
    field_path: Annotated[str, Field(pattern=r"^phases\.\d+\.((sections|papers)\.\d+\.)?[a-z_]+$")]
    #: The value this entry proves: a number, or for negative_marking the
    #: fraction ("1/3"), the absolute marks ("0.50") or "none".
    claim_value: float | str
    #: ``pdf`` (default): the quote is on ``page_start``-``page_end`` of the
    #: pack's source text. ``secondary_web``: the quote is from ``url``
    #: (internal record only, never shown to aspirants).
    #: ``official_document``: the quote is on ``page_start``-``page_end`` of the
    #: official PDF at ``url`` (sha ``pdf_sha256``), not the pack's notice.
    kind: Literal["pdf", "secondary_web", "official_document"] = EVIDENCE_PDF
    page_start: Page | None = None
    page_end: Page | None = None
    url: NonBlank | None = None
    retrieved_on: date | None = None
    publisher: NonBlank | None = None
    #: official_document only: the sha256 of the document at ``url``.
    pdf_sha256: Sha256 | None = None
    #: official_document only: a count read off numbered items ``[first, last]``.
    item_range: Annotated[list[Annotated[int, Field(ge=1)]], Field(min_length=2, max_length=2)] | None = None
    quote: NonBlank

    @model_validator(mode="after")
    def _fields_of_kind(self) -> "PackEvidence":
        if self.kind != EVIDENCE_OFFICIAL_DOCUMENT and (self.pdf_sha256 is not None or self.item_range is not None):
            raise ValueError("pdf_sha256 / item_range belong to official_document evidence only")
        if self.kind == EVIDENCE_PDF:
            if self.page_start is None or self.page_end is None:
                raise ValueError("pdf evidence needs page_start and page_end")
            if self.url is not None or self.retrieved_on is not None or self.publisher is not None:
                raise ValueError("url / retrieved_on / publisher belong to secondary_web evidence only")
        elif self.kind == EVIDENCE_OFFICIAL_DOCUMENT:
            if None in (self.url, self.retrieved_on, self.publisher, self.pdf_sha256,
                        self.page_start, self.page_end):
                raise ValueError("official_document evidence needs url, pdf_sha256, page_start, page_end, "
                                 "retrieved_on and publisher")
            if self.item_range is not None and self.item_range[0] > self.item_range[1]:
                raise ValueError("item_range must be [first, last] with first <= last")
        else:
            if self.url is None or self.retrieved_on is None or self.publisher is None:
                raise ValueError("secondary_web evidence needs url, retrieved_on and publisher")
            if self.page_start is not None or self.page_end is not None:
                raise ValueError("secondary_web evidence has no pages")
        return self

    @property
    def is_secondary(self) -> bool:
        return self.kind == EVIDENCE_SECONDARY_WEB

    @property
    def is_official_document(self) -> bool:
        return self.kind == EVIDENCE_OFFICIAL_DOCUMENT

    @property
    def is_external(self) -> bool:
        """Not on the staged PDF: never checked by the server, confirmed at review."""
        return self.kind != EVIDENCE_PDF


class Pack(_Strict):
    pack_version: Literal[1]
    exam_slug: NonBlank
    cycle: PackCycle
    source: PackSource
    phases: Annotated[list[PackPhase], Field(min_length=1)]
    evidence: list[PackEvidence]


def pack_json_schema() -> dict[str, Any]:
    schema = Pack.model_json_schema()
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "pattern-pack.schema.json",
        "title": "Exam pattern pack v1",
        **{k: v for k, v in schema.items() if k != "title"},
    }
