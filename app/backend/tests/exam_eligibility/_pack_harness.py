"""Load an eligibility pack into the evaluator test harness (ELIG-UI-1).

A pack under ``workbench/eligibility/packs`` becomes the rows the importer
would write, all ``verified``, in the in-memory Supabase stub. Aspirant rows go
through the real ``_load_user_profile``. Test data only: nothing is seeded into
a database, and the packs are read, never changed.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.exam_eligibility import evaluator as ev
from app.exam_eligibility import public_rules, requirements
from tests.persona_questions._stub import SBStub

REPO = Path(__file__).resolve().parents[4]
PACKS = REPO / "workbench" / "eligibility" / "packs"
USER = "00000000-0000-0000-0000-0000000000a1"
DOC = "d0000000-0000-0000-0000-0000000000d1"
EXAM = "e0000000-0000-0000-0000-0000000000e1"
CYCLE = "c0000000-0000-0000-0000-0000000000c1"


def pack_ids() -> list[str]:
    return sorted(f"{p.parent.name}/{p.stem}" for p in PACKS.glob("*/*.json"))


def load_pack(pack_id: str) -> dict[str, Any]:
    return json.loads((PACKS / f"{pack_id}.json").read_text(encoding="utf-8"))


def stream_id(key: str) -> str:
    return f"stream-{key}"


def pack_db(pack: dict[str, Any], *, cycle_status: str = "open") -> dict[str, list[dict[str, Any]]]:
    """The stub tables for one pack, as if imported and verified."""
    streams = []
    for s in pack["streams"]:
        made = s.get("create_if_missing") or {}
        streams.append({
            "id": stream_id(s["stream_key"]), "exam_id": EXAM, "stream_key": s["stream_key"],
            "name": made.get("name") or s["stream_key"].upper(), "is_active": True,
            "metadata": {"unit": made.get("unit") or "stream"},
        })
    cycle = {
        "id": CYCLE, "exam_id": EXAM, "cycle_name": pack["cycle"]["cycle_name"],
        "year": pack["cycle"]["year"], "status": cycle_status,
        "notification_date": pack["cycle"].get("expected_notification_date"),
        "reviewer_status": "verified", "source_url": None,
    }
    cycle_rows, baseline_rows = [], []
    for r in pack["rules"]:
        row = {
            "id": r["key"], "stream_id": stream_id(r["stream_key"]) if r.get("stream_key") else None,
            "scope": r["scope"], "rule_type": r["rule_type"], "value_num": r.get("value_num"),
            "value_text": r.get("value_text"), "value_json": r.get("value_json"),
            "is_knockout": r.get("is_knockout", True), "reviewer_status": "verified",
            "source_url": None, "source_document_id": DOC,
            "source_page_start": r.get("page_start"), "source_page_end": r.get("page_end"),
            "evidence_quote": r.get("evidence_quote"), "clause_ref": r.get("clause_ref"),
            "explainer": r.get("explainer"), "worked_example": r.get("worked_example"),
        }
        if r["layer"] == "cycle":
            cycle_rows.append({**row, "exam_cycle_id": CYCLE, "cutoff_date_basis": None, "cutoff_date": None})
        else:
            baseline_rows.append({**row, "exam_id": EXAM})
    return {
        "exams": [{"id": EXAM, "slug": pack["exam_slug"], "name": pack["cycle"]["cycle_name"], "is_active": True}],
        "exam_streams": streams,
        "exam_cycles": [cycle],
        "exam_cycle_stream_eligibility": cycle_rows,
        "exam_eligibility_rules": baseline_rows,
        "document_assets": [{"id": DOC, "title": pack["source"]["title"]}],
    }


def ed(level: str, degree: str, subject: str | None = None, *, pct: Any = None, cgpa: Any = None,
       scale: Any = 10, declared: str | None = "2020-06-30", awaited: bool = False,
       university: str | None = None, marks: tuple[Any, Any] | None = None,
       subjects: list[str] | None = None, duration: Any = None) -> dict[str, Any]:
    """One ``aspirant_education`` row."""
    row = {
        "user_id": USER, "level": level, "degree": degree, "stream": subject,
        "percentage": None, "cgpa": None, "cgpa_basis": None, "cgpa_formula_id": None,
        "grading_system": None, "marks_obtained": None, "marks_max": None,
        "university_name": university, "result_status": "awaited" if awaited else "declared",
        "result_expected_date": None, "result_declared_date": None if awaited else declared,
        "is_completed": not awaited,
    }
    if subjects is not None:
        row["subjects"] = subjects
    if duration is not None:
        row["duration_years"] = duration
    if marks is not None:
        row.update(grading_system="marks", marks_obtained=marks[0], marks_max=marks[1])
    elif cgpa is not None:
        row.update(grading_system="cgpa", cgpa=cgpa, cgpa_basis=scale)
    elif pct is not None:
        row.update(grading_system="percentage", percentage=pct)
    return row


def person(category: str | None, dob: str | None, *education: dict[str, Any], pwbd: bool | None = False,
           esm: bool = False, attempts: int | None = None, experience: tuple[dict[str, Any], ...] = (),
           certifications: tuple[str, ...] = (), profile: dict[str, Any] | None = None,
           reservations: dict[str, Any] | None = None, languages: tuple[dict[str, Any], ...] = (),
           physical: dict[str, Any] | None = None) -> dict[str, Any]:
    """The aspirant's rows. ``attempts`` is not a profile column: it is set on
    the evaluator profile after loading (see ``evaluator_profile``).
    ELIG-PACK-REFRESH: ``profile`` overrides ``profiles`` columns (nationality,
    nationality_status, gender, marital_status, domicile_state, …);
    ``reservations`` is the ``aspirant_reservations`` row (pwd_type,
    sub_category, esm_service_years, esm_release_mode); ``languages`` and
    ``physical`` are the D21 / D18 rows."""
    extra: dict[str, Any] = {}
    if reservations is not None:
        extra["aspirant_reservations"] = [{"user_id": USER, "category": category, **reservations}]
    if languages:
        extra["aspirant_languages"] = [{"user_id": USER, **lang} for lang in languages]
    if physical is not None:
        extra["aspirant_physical"] = [{"user_id": USER, **physical}]
    return {**extra,
        "profiles": [{
            "id": USER, "date_of_birth": dob, "dob": None, "category": category,
            "pwbd_status": None if pwbd is None else ("yes" if pwbd else "none"),
            "nationality": "indian", "gender": None, "ex_serviceman": esm, "govt_employee": False,
            **(profile or {}),
        }],
        "aspirant_education": list(education),
        "aspirant_experience": [{"user_id": USER, **e} for e in experience],
        "aspirant_certifications": [{"user_id": USER, "certification_name": c, "is_active": True}
                                    for c in certifications],
        "_attempts": attempts,
    }


def evaluator_profile(sb: SBStub, who: dict[str, Any]) -> dict[str, Any]:
    profile = ev._load_user_profile(sb, USER)  # noqa: SLF001
    if who.get("_attempts") is not None:
        profile["attempts_used"] = who["_attempts"]
    return profile


def requirements_for(pack: dict[str, Any], who: dict[str, Any], stream_key: str | None = None,
                     *, cycle_status: str = "open") -> dict[str, Any]:
    db = {**pack_db(pack, cycle_status=cycle_status),
          **{k: v for k, v in who.items() if not k.startswith("_")}}
    sb = SBStub(db)
    data = public_rules.load_verified(sb, pack["exam_slug"])
    assert data is not None
    return requirements.build_requirements(data, evaluator_profile(sb, who), stream_key)


_ROW = re.compile(r"^\|\s*(\d+)\s*\|(.+?)\|\s*([^|]+?)\s*\|\s*`(\w+)`\s*\|(.*)\|\s*$")


def report_profiles(pack_id: str) -> list[dict[str, Any]]:
    """The "Test profiles" table of a pack's report: ``{n, profile, stream, expected, why}``."""
    text = (PACKS / f"{pack_id}.report.md").read_text(encoding="utf-8")
    section = text.split("## Test profiles", 1)[1].split("\n## ", 1)[0]
    out = []
    for line in section.splitlines():
        m = _ROW.match(line.strip())
        if m:
            out.append({"n": int(m.group(1)), "profile": m.group(2).strip(), "stream": m.group(3).strip(),
                        "expected": m.group(4), "why": m.group(5).strip()})
    return out
