"""Pack format v1 (ELIG-3 L1).

``docs/architecture/eligibility-pack.schema.json`` is generated from ``Pack``
(``python -m app.exam_eligibility.packs.lint --write-schema``); a test keeps the
two in step. Unknown keys are rejected everywhere.
"""
from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.exam_eligibility.value_json import IsoDate

PACK_VERSION = 1

StreamKey = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")]
NonBlank = Annotated[str, Field(min_length=1)]
Page = Annotated[int, Field(ge=1)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PackCycle(_Strict):
    year: int
    cycle_name: NonBlank
    expected_notification_date: IsoDate


class PackSource(_Strict):
    manifest_path: NonBlank
    text_path: NonBlank
    title: NonBlank
    document_kind: Literal["notification", "corrigendum"]


class CreateIfMissing(_Strict):
    name: Annotated[str, Field(min_length=1, max_length=200)]
    unit: Literal["stream", "post"]


class PackStream(_Strict):
    stream_key: StreamKey
    availability: Literal["offered", "not_offered", "expected"]
    vacancy_count: Annotated[int, Field(ge=0)] | None = None
    create_if_missing: CreateIfMissing | None = None


class PackRule(_Strict):
    key: NonBlank
    layer: Literal["cycle", "baseline"]
    stream_key: StreamKey | None = None
    scope: str
    rule_type: str
    value_num: float | None = None
    value_text: str | None = None
    value_json: dict[str, Any] | None = None
    is_knockout: bool
    page_start: Page
    page_end: Page
    evidence_quote: str
    clause_ref: NonBlank
    explainer: NonBlank
    worked_example: str | None = None


class NotModelled(_Strict):
    clause_ref: NonBlank
    page: Page
    summary: NonBlank
    reason: str


class Authoring(_Strict):
    authored_by: NonBlank
    authored_at: IsoDate


class Pack(_Strict):
    pack_version: Literal[1]
    exam_slug: NonBlank
    cycle: PackCycle
    source: PackSource
    streams: list[PackStream]
    rules: Annotated[list[PackRule], Field(min_length=1)]
    not_modelled: list[NotModelled]
    authoring: Authoring


class Manifest(BaseModel):
    """``<year>.manifest.json`` (ELIG-D14). Extra keys are tolerated."""

    exam_slug: NonBlank
    cycle_year: int
    official_url: str | None = None
    pdf_filename: str | None = None
    pdf_sha256: Annotated[str, Field(pattern=r"^[0-9a-fA-F]{64}$")]
    page_count: Annotated[int, Field(ge=1)]
    extracted_with: str | None = None
    downloaded_on: str | None = None
    #: ``<year>.server.txt`` — the page text as the server extracts it (pypdf).
    #: Evidence quotes are checked against this file, never the layout text.
    server_text_path: str | None = None
    server_extracted_with: str | None = None


def pack_json_schema() -> dict[str, Any]:
    schema = Pack.model_json_schema()
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "eligibility-pack.schema.json",
        "title": "Eligibility rule pack v1",
        **{k: v for k, v in schema.items() if k != "title"},
    }
