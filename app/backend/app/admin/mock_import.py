"""Admin mock question bulk import — CSV/JSON parse, fingerprint dedup, idempotent commit.

Flow:
    1. POST /questions/import/dry-run   — multipart upload → returns import_token + per-row preview
    2. POST /questions/import/commit    — body: {import_token} → idempotent, 0 new rows on re-commit

Import token is a short-lived in-memory store keyed by sha256 of the uploaded file.
Production deployments with multiple workers should replace this with a Supabase table;
the interface is the same.

CSV schema (header row required):
    question_text, option_1, option_2, option_3, option_4,
    correct_option (1-based index),
    difficulty (easy|medium|hard),
    is_conceptual (true/false),
    is_factual (true/false),
    is_current (true/false),
    is_current_based (true/false),
    valid_until (ISO-8601 datetime, optional),
    explanation,
    language,
    exam_id,
    subject_id,
    topic_id,
    source_kind (pyq|official_syllabus|standard_source|current_event|authored),
    source_trust (verified|provisional|unverified),
    source_url,
    external_id   <- used for idempotency key; dedup on (exam_id, source_kind, external_id)

  Optional authored-content columns (REG-CORPUS-02):
    rubric_level (L1|L2|L3|L4)          -> mock_question_bank.metadata.rubric_level
    stimulus_group                      -> metadata.stimulus_group (case-set key)
    common_trap                         -> mock_question_bank.common_trap
    stimulus_type (passage|table), stimulus_text
                                        -> one mock_question_stimuli row owned by this row
    solution_steps (JSON array, or one step per line), formula_used, common_traps
    (JSON array or single string), option_1_rationale .. option_6_rationale
                                        -> a pending pyq_question_explanations row
                                           keyed by mock_question_id

  JSON rows only (REG-CORPUS-03):
    metadata (object)                   -> merged into mock_question_bank.metadata;
                                           rubric_level / stimulus_group above
                                           still win and are still validated

JSON schema: list of objects with same field names. A JSON row may instead give
``stimuli`` as a list of {stimulus_type, content_text} and
``structured_explanation`` as {solution_steps, formula_used, common_traps,
option_rationales: {option_index: text}}.

source_kind is written onto the bank row itself (default 'authored') as well as
the mock_question_sources row, so an imported row is identifiable as authored
without a join (REG-CORPUS-01 gap 1).

Mapping validation:
    If the uploaded file contains subject_id or topic_id columns/keys, dry-run treats
    it as a mapped import. Every parsed row must then carry both ids, both ids must
    resolve, and topic_id must belong to subject_id. Invalid rows are reported as
    missing_mapping and are not committed.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
import math
from datetime import datetime, timezone
from typing import Any

from app.admin import authored_content as authored
from app.admin.mock_questions import _write_log
from app.common.pagination import in_chunks

logger = logging.getLogger("career_copilot.admin.mock_import")

# In-process token store (keyed by content hash → parsed rows).
# Replace with Supabase row for multi-worker deployments.
_IMPORT_STORE: dict[str, dict] = {}
_IMPORT_TTL_SEC = 3600  # 1 hour


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clean(value: Any) -> str | None:
    text = str(value or "").strip()
    return text or None


# ── Parse ──────────────────────────────────────────────────────────────────────

_REQUIRED_COLS = {"question_text", "correct_option"}
_OPTION_COLS = ["option_1", "option_2", "option_3", "option_4", "option_5", "option_6"]


def _row_has_mapping_keys(row: dict) -> bool:
    """Whether a raw CSV/JSON row opts into canary-safe mapped import mode."""
    return "subject_id" in row or "topic_id" in row


def _parse_bool(row: dict, key: str) -> bool:
    v = str(row.get(key) or "false").strip().lower()
    return v in ("true", "1", "yes")


def _parse_valid_until(row: dict, errors: list[str]) -> str | None:
    valid_until = _clean(row.get("valid_until"))
    if not valid_until:
        return None
    try:
        datetime.fromisoformat(valid_until.replace("Z", "+00:00"))
    except ValueError:
        errors.append("valid_until must be ISO-8601 datetime")
    return valid_until


def _parse_row(row: dict, row_num: int) -> tuple[dict | None, list[str]]:
    """Parse one CSV/JSON row into a canonical question dict. Returns (parsed, errors)."""
    errors: list[str] = []

    q_text = (row.get("question_text") or "").strip()
    if not q_text:
        errors.append("question_text is required")

    options_raw: list[str] = []
    for col in _OPTION_COLS:
        val = (row.get(col) or "").strip()
        if val:
            options_raw.append(val)

    question_type = _parse_question_type(row, errors)
    numeric_answer: dict | None = None
    correct_idx = 0
    if question_type == "integer":
        # IMP-NUM-1: a type-in row carries its key in numeric_answer and has
        # no options and no correct_option.
        if options_raw:
            errors.append(f"integer question must have no options; found {len(options_raw)}")
        if str(row.get("correct_option") or "").strip():
            errors.append("integer question must not carry correct_option")
        numeric_answer = _parse_numeric_answer(row.get("numeric_answer"), errors)
    else:
        if len(options_raw) < 2:
            errors.append(f"at least 2 options required; found {len(options_raw)}")

        correct_raw = str(row.get("correct_option") or "").strip()
        try:
            correct_idx = int(correct_raw) - 1  # 1-based → 0-based
            if not (0 <= correct_idx < len(options_raw)):
                errors.append(f"correct_option {correct_raw!r} out of range")
                correct_idx = 0
        except ValueError:
            errors.append(f"correct_option must be a number; got {correct_raw!r}")
            correct_idx = 0

    difficulty = (row.get("difficulty") or "medium").lower().strip()
    if difficulty not in ("easy", "medium", "hard"):
        errors.append(f"difficulty must be easy|medium|hard; got {difficulty!r}")
        difficulty = "medium"

    source_kind = (row.get("source_kind") or "authored").strip()
    valid_kinds = {"pyq", "official_syllabus", "standard_source", "current_event", "authored"}
    if source_kind not in valid_kinds:
        source_kind = "authored"

    source_trust = (row.get("source_trust") or "unverified").strip()
    if source_trust not in ("verified", "provisional", "unverified"):
        source_trust = "unverified"

    valid_until = _parse_valid_until(row, errors)

    authored_fields = _parse_authored_fields(row, len(options_raw), errors)
    if authored_fields and not errors:
        # IPL-4: an interaction record must agree with THIS row's key and stimuli.
        try:
            authored.check_interaction(
                authored_fields["metadata"],
                options=[{"option_text": t} for t in options_raw],
                correct_index=correct_idx if numeric_answer is None else None,
                stimuli=authored_fields.get("stimuli"),
            )
        except ValueError as exc:
            errors.append(str(exc))

    if errors:
        return None, errors

    options = [
        {"option_text": text, "is_correct": (i == correct_idx), "option_index": i}
        for i, text in enumerate(options_raw)
    ]
    correct_opt_text = options_raw[correct_idx] if options_raw else ""

    # Pre-compute fingerprint (without DB ids, so use text representation)
    if numeric_answer is not None:
        # IMP-NUM-1: the canonical numeric key stands where an MCQ row has its
        # options + correct index. MCQ fingerprints are unchanged.
        fp_raw = (
            " ".join(q_text.lower().split())
            + "|numeric:" + _canonical_number(numeric_answer["value"])
        )
    else:
        sorted_opts = sorted(options_raw)
        sorted_correct_idx = sorted_opts.index(options_raw[correct_idx]) if options_raw else 0
        fp_raw = (
            " ".join(q_text.lower().split())
            + "|" + "|".join(sorted_opts)
            + "|" + str(sorted_correct_idx)
        )
    # A case-set row's identity includes its stimulus (REG-CORPUS-04); rows
    # without stimuli keep their existing fingerprint.
    fp_raw += authored.stimulus_fingerprint_suffix(authored_fields.get("stimuli"))
    fingerprint = hashlib.sha256(fp_raw.encode("utf-8")).hexdigest()

    return {
        "question_text": q_text,
        "difficulty": difficulty,
        "question_type": question_type,
        "is_conceptual": _parse_bool(row, "is_conceptual"),
        "is_factual": _parse_bool(row, "is_factual"),
        "is_current": _parse_bool(row, "is_current"),
        "is_current_based": _parse_bool(row, "is_current_based"),
        "valid_until": valid_until,
        "explanation": (row.get("explanation") or "").strip() or None,
        "language": (row.get("language") or "en").strip(),
        "exam_id": _clean(row.get("exam_id")),
        "subject_id": _clean(row.get("subject_id")),
        "topic_id": _clean(row.get("topic_id")),
        "source_kind": source_kind,
        "source_trust": source_trust,
        "source_url": _clean(row.get("source_url")),
        "external_id": _clean(row.get("external_id")),
        "options": options,
        "correct_option_text": correct_opt_text,
        "fingerprint": fingerprint,
        "_row_num": row_num,
        **({"numeric_answer": numeric_answer} if numeric_answer is not None else {}),
        **authored_fields,
    }, []


#: question_type values the authored import accepts (IMP-NUM-1). A blank cell
#: means MCQ, as before; anything else is a row error.
_IMPORT_QUESTION_TYPES = ("mcq", "integer")


def _parse_question_type(row: dict, errors: list[str]) -> str:
    raw = row.get("question_type")
    qtype = "mcq" if raw in (None, "") else str(raw).strip().lower()
    if qtype not in _IMPORT_QUESTION_TYPES:
        errors.append(f"question_type must be mcq|integer; got {raw!r}")
        return "mcq"
    return qtype


def _finite_number(value: Any, name: str) -> float:
    """A finite float from a JSON number or a numeric CSV cell; raises ValueError."""
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{name} must be a finite number; got {value!r}")
    if isinstance(value, str):
        value = value.strip()
        if not value:
            raise ValueError(f"{name} must be a finite number; got ''")
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a finite number; got {value!r}") from None
    if not math.isfinite(num):
        raise ValueError(f"{name} must be a finite number; got {value!r}")
    return num


def _parse_numeric_answer(value: Any, errors: list[str]) -> dict | None:
    """``{"value", "tolerance"}`` (migration 250 shape) from an object, a bare
    number, or a CSV cell holding either. Tolerance is absolute, default 0."""
    if isinstance(value, str) and value.strip().startswith("{"):
        try:
            value = json.loads(value)
        except ValueError:
            errors.append("numeric_answer is not valid JSON")
            return None
    if value in (None, ""):
        errors.append("integer question requires numeric_answer")
        return None
    try:
        if isinstance(value, dict):
            if "value" not in value:
                raise ValueError("numeric_answer.value is required")
            num = _finite_number(value.get("value"), "numeric_answer.value")
            tol_raw = value.get("tolerance")
            tol = 0.0 if tol_raw in (None, "") else _finite_number(tol_raw, "numeric_answer.tolerance")
        else:
            num = _finite_number(value, "numeric_answer")
            tol = 0.0
    except ValueError as exc:
        errors.append(str(exc))
        return None
    if tol < 0:
        errors.append(f"numeric_answer.tolerance must be >= 0; got {tol!r}")
        return None
    return {"value": num + 0.0, "tolerance": tol + 0.0}  # + 0.0 folds -0.0 to 0.0


def _canonical_number(num: float) -> str:
    """One spelling per value: 2, 2.0 and "2" all fingerprint as ``2.0``."""
    return repr(float(num) + 0.0)


def _json_list(value: Any) -> Any:
    """A CSV cell may carry a JSON array; a multi-line cell is one item per line."""
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("["):
            try:
                return json.loads(text)
            except ValueError:
                return [text]
        if "\n" in text:
            return [line for line in text.splitlines() if line.strip()]
    return value


def _parse_authored_fields(row: dict, option_count: int, errors: list[str]) -> dict:
    """REG-CORPUS-02 optional columns → metadata / common_trap / stimuli /
    structured_explanation. Appends to ``errors``; returns {} on any error."""
    try:
        base = row.get("metadata")
        if base not in (None, "") and not isinstance(base, dict):
            raise ValueError("metadata must be an object")
        base = base or {}
        # The typed keys are validated whichever way they arrive.
        metadata = authored.normalise_metadata(
            row.get("rubric_level") or base.get("rubric_level"),
            row.get("stimulus_group") or base.get("stimulus_group"),
            base=base,
        )

        stimuli_in = row.get("stimuli")
        if stimuli_in in (None, "") and _clean(row.get("stimulus_text")):
            stimuli_in = [{
                "stimulus_type": _clean(row.get("stimulus_type")) or "passage",
                "content_text": row.get("stimulus_text"),
            }]
        stimuli = authored.normalise_stimuli(stimuli_in)

        structured_in = row.get("structured_explanation")
        if structured_in in (None, ""):
            structured_in = {
                "solution_steps": _json_list(row.get("solution_steps")),
                "formula_used": _json_list(row.get("formula_used")),
                "common_traps": _json_list(row.get("common_traps")),
                "option_rationales": {
                    str(i): row.get(f"option_{i + 1}_rationale")
                    for i in range(option_count)
                    if _clean(row.get(f"option_{i + 1}_rationale"))
                },
            }
        structured = authored.normalise_structured_explanation(structured_in, option_count)
    except ValueError as exc:
        errors.append(str(exc))
        return {}
    return {
        "metadata": metadata,
        "common_trap": _clean(row.get("common_trap")),
        "stimuli": stimuli,
        "structured_explanation": structured,
    }


def parse_file(content: bytes, content_type: str) -> list[dict]:
    """Parse CSV or JSON file bytes into raw row dicts."""
    if content_type and "json" in content_type:
        raw = json.loads(content.decode("utf-8"))
        if isinstance(raw, list):
            return raw
        raise ValueError("JSON import must be a list of objects")

    # CSV
    text = content.decode("utf-8-sig")  # handle BOM
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        raise ValueError("CSV file is empty")
    missing = _REQUIRED_COLS - set(rows[0].keys())
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")
    return rows


def _fetch_id_map(supabase: Any, table: str, ids: set[str], select_cols: str) -> dict[str, dict]:
    if not ids:
        return {}
    try:
        rows = (
            in_chunks(sorted(ids), lambda batch: (
                supabase.table(table)
                .select(select_cols)
                .in_("id", batch)
                .execute()
                .data
            ))
        ) or []
        return {r["id"]: r for r in rows if r.get("id")}
    except Exception as exc:  # noqa: BLE001
        logger.warning("%s mapping validation query failed: %s", table, exc)
        return {}


# ── Dry-run ────────────────────────────────────────────────────────────────────

def dry_run(
    supabase: Any,
    actor: dict,
    content: bytes,
    content_type: str,
    exam_id_override: str | None = None,
) -> dict:
    """Parse file and return per-row preview without writing anything.

    Returns:
        {import_token, total, ok_count, error_count, duplicate_count,
         missing_mapping_count, rows: [...]}
    Each row: {row_num, status: ok|duplicate|parse_error|missing_mapping, preview, issues}
    """
    try:
        raw_rows = parse_file(content, content_type)
    except Exception as exc:
        raise ValueError(f"file parse failed: {exc}") from exc

    mapping_mode = any(_row_has_mapping_keys(r) for r in raw_rows)

    # Collect all fingerprints in one query for dedup check
    parsed_rows: list[dict] = []
    all_fps: list[str] = []

    preview_results: list[dict] = []
    for row_num, raw in enumerate(raw_rows, start=2):  # 1-indexed, row 1 = header
        parsed, errors = _parse_row(raw, row_num)
        if errors:
            preview_results.append({
                "row_num": row_num,
                "status": "parse_error",
                "preview": None,
                "issues": errors,
            })
        else:
            if exam_id_override:
                parsed["exam_id"] = exam_id_override
            parsed_rows.append(parsed)
            all_fps.append(parsed["fingerprint"])
            preview_results.append({
                "row_num": row_num,
                "status": "ok",  # tentative; updated below
                "preview": {
                    "question_text": parsed["question_text"],
                    "difficulty": parsed["difficulty"],
                    "options_count": len(parsed["options"]),
                    "fingerprint": parsed["fingerprint"],
                    "external_id": parsed["external_id"],
                    "exam_id": parsed.get("exam_id"),
                    "subject_id": parsed.get("subject_id"),
                    "topic_id": parsed.get("topic_id"),
                    "is_current_based": parsed.get("is_current_based"),
                    "valid_until": parsed.get("valid_until"),
                    "source_kind": parsed.get("source_kind"),
                    "rubric_level": (parsed.get("metadata") or {}).get("rubric_level"),
                    "stimulus_group": (parsed.get("metadata") or {}).get("stimulus_group"),
                    "stimuli_count": len(parsed.get("stimuli") or []),
                    "has_structured_explanation": bool(parsed.get("structured_explanation")),
                },
                "issues": [],
            })

    # Batch fingerprint dedup check
    existing_fps: set[str] = set()
    if all_fps:
        try:
            rows = (
                in_chunks(all_fps, lambda batch: (
                    supabase.table("mock_question_bank")
                    .select("question_fingerprint")
                    .in_("question_fingerprint", batch)
                    .execute()
                    .data
                ))
            ) or []
            existing_fps = {r["question_fingerprint"] for r in rows}
        except Exception as exc:  # noqa: BLE001
            logger.warning("fingerprint dedup query failed: %s", exc)

    # Check external_id dedup (idempotency key)
    external_ids = [p["external_id"] for p in parsed_rows if p.get("external_id")]
    existing_ext_ids: set[str] = set()
    if external_ids:
        try:
            # We store external_id in sources table; check there
            rows = in_chunks([f"ext_id:{eid}" for eid in external_ids], lambda batch: (
                supabase.table("mock_question_sources")
                .select("evidence_text")
                .eq("source_kind", "authored")
                .in_("evidence_text", batch)
                .execute()
                .data
            ))
            existing_ext_ids = {
                r["evidence_text"].replace("ext_id:", "")
                for r in rows
                if r.get("evidence_text", "").startswith("ext_id:")
            }
        except Exception as exc:  # noqa: BLE001
            logger.warning("external_id dedup query failed: %s", exc)

    subject_rows: dict[str, dict] = {}
    topic_rows: dict[str, dict] = {}
    if mapping_mode:
        subject_ids = {p["subject_id"] for p in parsed_rows if p.get("subject_id")}
        topic_ids = {p["topic_id"] for p in parsed_rows if p.get("topic_id")}
        subject_rows = _fetch_id_map(supabase, "subjects", subject_ids, "id")
        topic_rows = _fetch_id_map(supabase, "topics", topic_ids, "id, subject_id")

    # Update statuses
    ok_count = dup_count = err_count = missing_mapping_count = 0
    parsed_idx = 0
    for result in preview_results:
        if result["status"] == "parse_error":
            err_count += 1
            continue
        p = parsed_rows[parsed_idx]
        parsed_idx += 1

        mapping_issues: list[str] = []
        if mapping_mode:
            subject_id = p.get("subject_id")
            topic_id = p.get("topic_id")
            if not subject_id:
                mapping_issues.append("subject_id is required for mapped import")
            elif subject_id not in subject_rows:
                mapping_issues.append(f"subject_id {subject_id!r} does not resolve")
            if not topic_id:
                mapping_issues.append("topic_id is required for mapped import")
            elif topic_id not in topic_rows:
                mapping_issues.append(f"topic_id {topic_id!r} does not resolve")
            elif subject_id and topic_rows[topic_id].get("subject_id") != subject_id:
                mapping_issues.append("topic_id belongs to a different subject_id")

        if mapping_issues:
            result["status"] = "missing_mapping"
            result["issues"] = mapping_issues
            p["_import_status"] = "missing_mapping"
            p["_import_issues"] = mapping_issues
            missing_mapping_count += 1
            continue

        is_dup_fp = p["fingerprint"] in existing_fps
        is_dup_ext = p.get("external_id") and p["external_id"] in existing_ext_ids
        if is_dup_fp or is_dup_ext:
            result["status"] = "duplicate"
            result["issues"] = [
                "fingerprint already exists" if is_dup_fp else "external_id already imported"
            ]
            p["_import_status"] = "duplicate"
            p["_import_issues"] = result["issues"]
            dup_count += 1
        else:
            p["_import_status"] = "ok"
            p["_import_issues"] = []
            ok_count += 1

    # Generate import token
    content_hash = hashlib.sha256(content).hexdigest()
    import_token = content_hash[:32]
    _IMPORT_STORE[import_token] = {
        "parsed_rows": parsed_rows,
        "actor_id": actor.get("id"),
        "created_at": datetime.now(timezone.utc).timestamp(),
        "exam_id_override": exam_id_override,
        "mapping_mode": mapping_mode,
    }

    return {
        "import_token": import_token,
        "total": len(raw_rows),
        "ok_count": ok_count,
        "duplicate_count": dup_count,
        "missing_mapping_count": missing_mapping_count,
        "error_count": err_count,
        "rows": preview_results,
    }


# ── Commit ─────────────────────────────────────────────────────────────────────

def commit_import(supabase: Any, actor: dict, import_token: str) -> dict:
    """Commit a previously dry-run import. Idempotent: duplicate/invalid rows are skipped.

    Returns {created, skipped, failed, question_ids}
    """
    store = _IMPORT_STORE.get(import_token)
    if not store:
        raise LookupError(f"import_token {import_token!r} not found or expired")

    # Basic TTL check
    age = datetime.now(timezone.utc).timestamp() - store["created_at"]
    if age > _IMPORT_TTL_SEC:
        del _IMPORT_STORE[import_token]
        raise LookupError("import_token expired")

    actor_id = actor.get("id")
    parsed_rows: list[dict] = store["parsed_rows"]
    exam_id_override: str | None = store.get("exam_id_override")

    created: list[str] = []
    skipped: list[dict | str] = []
    failed: list[dict] = []

    for p in parsed_rows:
        if p.get("_import_status", "ok") != "ok":
            skipped.append({
                "row_num": p.get("_row_num"),
                "status": p.get("_import_status"),
                "issues": p.get("_import_issues", []),
            })
            continue

        fp = p["fingerprint"]
        ext_id = p.get("external_id")
        exam_id = p.get("exam_id") or exam_id_override

        # Idempotency: check fingerprint
        try:
            existing = (
                supabase.table("mock_question_bank")
                .select("id")
                .eq("question_fingerprint", fp)
                .limit(1)
                .execute()
                .data
            ) or []
            if existing:
                skipped.append(existing[0]["id"])
                continue
        except Exception as exc:  # noqa: BLE001
            logger.warning("fingerprint check failed for row %s: %s", p["_row_num"], exc)

        try:
            q_row = {
                "question_text": p["question_text"],
                "question_type": p["question_type"],
                "difficulty": p["difficulty"],
                "is_conceptual": p["is_conceptual"],
                "is_factual": p["is_factual"],
                "is_current": p["is_current"],
                "is_current_based": p["is_current_based"],
                "valid_until": p["valid_until"],
                "explanation": p["explanation"],
                "language": p["language"],
                "exam_id": exam_id,
                "subject_id": p.get("subject_id"),
                "topic_id": p.get("topic_id"),
                # REG-CORPUS-01 gap 1: provenance on the bank row itself, not only
                # on mock_question_sources.
                "source_kind": p.get("source_kind") or "authored",
                "reviewer_status": "draft",
                "created_by": actor_id,
                "question_fingerprint": fp,
                "created_at": _now_iso(),
                "updated_at": _now_iso(),
            }
            if p.get("metadata"):
                q_row["metadata"] = p["metadata"]
            if p.get("common_trap"):
                q_row["common_trap"] = p["common_trap"]
            if p.get("numeric_answer") is not None:
                q_row["numeric_answer"] = p["numeric_answer"]
            result = supabase.table("mock_question_bank").insert(q_row).execute()
            rows = result.data or []
            if not rows:
                failed.append({"row_num": p["_row_num"], "error": "insert returned no row"})
                continue
            question_id = rows[0]["id"]

            opts: list[dict] = []
            if p["options"]:  # an integer row has none (IMP-NUM-1)
                # Insert options
                opt_rows = [
                    {
                        "question_id": question_id,
                        "option_text": o["option_text"],
                        "option_index": o["option_index"],
                        "is_correct": o["is_correct"],
                    }
                    for o in p["options"]
                ]
                supabase.table("mock_question_options").insert(opt_rows).execute()

                # Set correct_option_id
                opts = (
                    supabase.table("mock_question_options")
                    .select("id, option_index, is_correct")
                    .eq("question_id", question_id)
                    .execute()
                    .data
                ) or []
                correct_opt = next((o for o in opts if o.get("is_correct")), None)
                if correct_opt:
                    supabase.table("mock_question_bank").update({
                        "correct_option_id": correct_opt["id"]
                    }).eq("id", question_id).execute()

            # Source row with external_id encoded for idempotency
            source_row = {
                "question_id": question_id,
                "source_kind": p["source_kind"],
                "source_trust": p["source_trust"],
                "source_url": p["source_url"],
                "evidence_text": f"ext_id:{ext_id}" if ext_id else None,
            }
            supabase.table("mock_question_sources").insert(source_row).execute()

            # REG-CORPUS-02: this row's own stimulus copies (a case set = N rows
            # sharing metadata.stimulus_group, each with its own copy) and its
            # pending structured explanation.
            authored.write_stimuli(supabase, question_id, p.get("stimuli") or [],
                                   language=p.get("language"))
            authored.write_structured_explanation(
                supabase, question_id, p.get("structured_explanation"), opts
            )

            _write_log(supabase, question_id=question_id, actor_id=actor_id,
                       action="import", to_status="draft",
                       diff={"external_id": {"to": ext_id}, "fingerprint": {"to": fp}})

            created.append(question_id)

        except Exception as exc:  # noqa: BLE001
            logger.error("import row %s failed: %s", p["_row_num"], exc)
            failed.append({"row_num": p["_row_num"], "error": str(exc)})

    # Invalidate token after successful commit
    if not failed:
        _IMPORT_STORE.pop(import_token, None)

    return {
        "created": len(created),
        "skipped": len(skipped),
        "failed": len(failed),
        "question_ids": created,
        "failed_rows": failed,
    }
