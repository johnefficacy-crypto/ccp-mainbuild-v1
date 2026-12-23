"""In-memory stand-in for ``commit_pattern_pack`` (migration 327).

``PatternPackSB`` extends the eligibility ``PackSB`` (storage + document upload
ports) with a Python port of the commit function: only the behaviour the
importer route tests exercise: the stored plan (``plan_missing``), the plan
binding (``plan_drift``), replace-by-label and the orphan block, rolled back
as one transaction. The SQL itself (the deletion rule, the mapping rows, the
backfill) is proved by
``test_pattern_data_1_migration_integration.py``.
"""
from __future__ import annotations

import copy
import uuid
from datetime import datetime, timezone

from tests.exam_eligibility._pack_stub import PackSB
from tests.persona_questions._stub import _RpcCall

REFERENCES = ("exam_topic_coverage", "pyq_questions", "pyq_stimuli", "mock_question_bank")
_WRITTEN = ("exam_phases", "exam_phase_sections", "exam_phase_section_subjects", "pattern_pack_imports",
            "admin_audit_logs")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class PatternPackSB(PackSB):
    def rpc(self, name, params=None):
        params = dict(params or {})
        if name == "commit_pattern_pack":
            self.rpc_calls.append((name, params))
            # One transaction: any refusal leaves every table as it was.
            saved = {t: copy.deepcopy(self.db.get(t, [])) for t in _WRITTEN}
            try:
                return _RpcCall(self._commit_pattern(params))
            except Exception:
                for t, rows in saved.items():
                    self.db[t] = rows
                raise
        return super().rpc(name, params)

    def _commit_pattern(self, p: dict) -> dict:
        if set(p) != {"p_import_id", "p_reason", "p_actor_id", "p_actor_email"}:
            raise RuntimeError(f"function commit_pattern_pack({', '.join(sorted(p))}) does not exist")
        if not p.get("p_reason") or len(p["p_reason"].strip()) < 8:
            raise RuntimeError("invalid_reason: reason must be 8-500 characters")
        imp = self._one("pattern_pack_imports", p["p_import_id"])
        if imp is None:
            raise RuntimeError("not_found: pattern pack import")
        if imp.get("status") != "ready":
            raise RuntimeError(f"import_not_ready: status is {imp.get('status')}")
        plan = imp.get("plan")
        if not plan or not imp.get("plan_sha256"):
            raise RuntimeError("plan_missing: run the evidence check to build and store the plan")
        sections = self.db.setdefault("exam_phase_sections", [])
        mapping = self.db.setdefault("exam_phase_section_subjects", [])
        out = []
        for ph in plan["phases"]:
            phase = self._one("exam_phases", ph["exam_phase_id"])
            if phase is None or str(phase["exam_cycle_id"]) != str(imp["exam_cycle_id"]):
                raise RuntimeError(f"phase_not_in_cycle: {ph['phase_slug']}")
            for field in ("total_questions", "total_marks", "duration_mins", "negative_marking"):
                if ph.get(field) is not None:
                    phase[field] = ph[field]
            stream = phase.get("stream_id")
            in_phase = [s for s in sections if str(s["exam_phase_id"]) == str(phase["id"])
                        and s.get("stream_id") == stream]
            keep, written = [], []
            for sec in ph["sections"]:
                replaces = sec.get("replaces_section_label")
                if replaces:
                    targets = [s for s in in_phase if s["section_label"] == replaces]
                    if not targets:
                        raise RuntimeError(f"replace_target_missing: section {sec['key']} replaces {replaces!r}")
                    if len(targets) > 1:
                        raise RuntimeError(f"replace_target_ambiguous: {len(targets)} sections are {replaces!r}")
                    row = targets[0]
                else:
                    row = next((s for s in in_phase if str(s["subject_id"]) == sec["primary_subject_id"]
                                and s["section_label"] == sec["section_label"]), None)
                if (row["id"] if row else None) != sec.get("section_id"):
                    raise RuntimeError(f"plan_drift: section {sec['key']} resolves to "
                                       f"{row['id'] if row else 'a new row'}")
                if row is not None and row["id"] in keep:
                    raise RuntimeError(f"replace_target_taken: section {sec['key']}")
                fields = {k: sec[k] for k in ("question_count", "marks", "duration_mins", "negative_marking",
                                              "sort_order")}
                meta = {"answer_mode": sec["answer_mode"], "pattern_pack_import_id": str(imp["id"])}
                if sec.get("negative_marking_source") is not None:
                    meta["negative_marking_source"] = sec["negative_marking_source"]
                if sec.get("marks_per_question_varies"):
                    meta["marks_per_question_varies"] = True
                # PACK-SEL-1 (migration 363): only a plan section that names
                # selection_kind writes it; a pack elective is chosen per mock.
                names_kind = "selection_kind" in sec
                if sec.get("selection_kind") == "elective":
                    meta["elective_choice"] = "per_mock"
                if row is None:
                    row = {"id": str(uuid.uuid4()), "exam_phase_id": phase["id"],
                           "subject_id": sec["primary_subject_id"], "section_label": sec["section_label"],
                           "stream_id": stream, "selection_kind": sec.get("selection_kind") or "compulsory",
                           "elective_group": sec.get("elective_group"), **fields, "metadata": meta}
                    sections.append(row)
                    in_phase.append(row)
                    action = "inserted"
                else:
                    row.update(fields, section_label=sec["section_label"], subject_id=sec["primary_subject_id"])
                    if names_kind:
                        row.update(selection_kind=sec["selection_kind"], elective_group=sec.get("elective_group"))
                    dropped = ("negative_marking_source", "marks_per_question_varies",
                               *(("elective_choice",) if names_kind else ()))
                    row["metadata"] = {**{k: v for k, v in (row.get("metadata") or {}).items()
                                          if k not in dropped},
                                       **meta}
                    action = "replaced" if replaces else "updated"
                mapping[:] = [m for m in mapping if m["section_id"] != row["id"]]
                mapping.extend({"section_id": row["id"], "subject_id": s, "is_primary": s == sec["primary_subject_id"]}
                               for s in sec["subject_ids"])
                keep.append(row["id"])
                entry = {"key": sec["key"], "section_id": row["id"], "action": action}
                if replaces:
                    entry["replaced_label"] = replaces
                written.append(entry)
            to_delete, deleted, orph_ref, orph_elec = [], [], [], []
            for s in [s for s in in_phase if s["id"] not in keep]:
                refs = [t for t in REFERENCES if any(r.get("section_id") == s["id"] for r in self.db.get(t, []))]
                entry = {"section_id": s["id"], "section_label": s["section_label"], "subject_id": s["subject_id"]}
                if refs:
                    orph_ref.append({**entry, "referenced_by": refs})
                elif s.get("selection_kind") == "elective":
                    orph_elec.append(entry)
                else:
                    if s["id"] not in (ph.get("delete_section_ids") or []):
                        raise RuntimeError(f"plan_drift: section {s['id']} would be deleted but the stored plan "
                                           "does not list it")
                    to_delete.append(s)
                    deleted.append(entry)
            if orph_ref:
                raise RuntimeError(f"orphan_referenced_blocks_commit: phase {ph['phase_slug']}: {orph_ref}")
            for s in to_delete:
                sections.remove(s)
                mapping[:] = [m for m in mapping if m["section_id"] != s["id"]]
            out.append({"phase_slug": ph["phase_slug"], "exam_phase_id": phase["id"], "sections": written,
                        "deleted": deleted, "orphan_elective": orph_elec})
        commit = {"phases": out, "plan_sha256": imp["plan_sha256"], "committed_by": p["p_actor_id"],
                  "reason": p["p_reason"]}
        imp["status"] = "committed"
        imp["committed_at"] = _now()
        imp["report"] = {**(imp.get("report") or {}), "commit": commit}
        self._audit(p, "pattern_pack.commit", "pattern_pack_import", str(imp["id"]), commit)
        return {"ok": True, "import_id": imp["id"], "commit": commit}
