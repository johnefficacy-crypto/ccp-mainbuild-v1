"""In-memory stand-in for ``commit_pattern_pack`` (migration 327).

``PatternPackSB`` extends the eligibility ``PackSB`` (storage + document upload
ports) with a Python port of the commit function: only the behaviour the
importer route tests exercise. The SQL itself (the deletion rule, the mapping
rows, the backfill) is proved by
``test_pattern_data_1_migration_integration.py``.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from tests.exam_eligibility._pack_stub import PackSB
from tests.persona_questions._stub import _RpcCall

REFERENCES = ("exam_topic_coverage", "pyq_questions", "pyq_stimuli", "mock_question_bank")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class PatternPackSB(PackSB):
    def rpc(self, name, params=None):
        params = dict(params or {})
        if name == "commit_pattern_pack":
            self.rpc_calls.append((name, params))
            return _RpcCall(self._commit_pattern(params))
        return super().rpc(name, params)

    def _commit_pattern(self, p: dict) -> dict:
        if not p.get("p_reason") or len(p["p_reason"].strip()) < 8:
            raise RuntimeError("invalid_reason: reason must be 8-500 characters")
        imp = self._one("pattern_pack_imports", p["p_import_id"])
        if imp is None:
            raise RuntimeError("not_found: pattern pack import")
        if imp.get("status") != "ready":
            raise RuntimeError(f"import_not_ready: status is {imp.get('status')}")
        sections = self.db.setdefault("exam_phase_sections", [])
        mapping = self.db.setdefault("exam_phase_section_subjects", [])
        out = []
        for ph in p["p_plan"]["phases"]:
            phase = self._one("exam_phases", ph["exam_phase_id"])
            if phase is None or str(phase["exam_cycle_id"]) != str(imp["exam_cycle_id"]):
                raise RuntimeError(f"phase_not_in_cycle: {ph['phase_slug']}")
            for field in ("total_questions", "total_marks", "duration_mins", "negative_marking"):
                if ph.get(field) is not None:
                    phase[field] = ph[field]
            stream = phase.get("stream_id")
            keep, written = [], []
            for sec in ph["sections"]:
                row = next((s for s in sections if str(s["exam_phase_id"]) == str(phase["id"])
                            and str(s["subject_id"]) == sec["primary_subject_id"]
                            and s["section_label"] == sec["section_label"]
                            and s.get("stream_id") == stream), None)
                fields = {k: sec[k] for k in ("question_count", "marks", "duration_mins", "negative_marking",
                                              "sort_order")}
                meta = {"answer_mode": sec["answer_mode"], "pattern_pack_import_id": str(imp["id"])}
                if sec.get("negative_marking_source") is not None:
                    meta["negative_marking_source"] = sec["negative_marking_source"]
                if row is None:
                    row = {"id": str(uuid.uuid4()), "exam_phase_id": phase["id"],
                           "subject_id": sec["primary_subject_id"], "section_label": sec["section_label"],
                           "stream_id": stream, "selection_kind": "compulsory", **fields, "metadata": meta}
                    sections.append(row)
                    action = "inserted"
                else:
                    row.update(fields)
                    row["metadata"] = {**{k: v for k, v in (row.get("metadata") or {}).items()
                                          if k != "negative_marking_source"}, **meta}
                    action = "updated"
                mapping[:] = [m for m in mapping if m["section_id"] != row["id"]]
                mapping.extend({"section_id": row["id"], "subject_id": s, "is_primary": s == sec["primary_subject_id"]}
                               for s in sec["subject_ids"])
                keep.append(row["id"])
                written.append({"key": sec["key"], "section_id": row["id"], "action": action})
            deleted, orph_ref, orph_elec = [], [], []
            for s in [s for s in sections if str(s["exam_phase_id"]) == str(phase["id"])
                      and s.get("stream_id") == stream and s["id"] not in keep]:
                refs = [t for t in REFERENCES if any(r.get("section_id") == s["id"] for r in self.db.get(t, []))]
                entry = {"section_id": s["id"], "section_label": s["section_label"], "subject_id": s["subject_id"]}
                if refs:
                    orph_ref.append({**entry, "referenced_by": refs})
                elif s.get("selection_kind") == "elective":
                    orph_elec.append(entry)
                else:
                    sections.remove(s)
                    mapping[:] = [m for m in mapping if m["section_id"] != s["id"]]
                    deleted.append(entry)
            out.append({"phase_slug": ph["phase_slug"], "exam_phase_id": phase["id"], "sections": written,
                        "deleted": deleted, "orphan_referenced": orph_ref, "orphan_elective": orph_elec})
        commit = {"phases": out, "committed_by": p["p_actor_id"], "reason": p["p_reason"]}
        imp["status"] = "committed"
        imp["committed_at"] = _now()
        imp["report"] = {**(imp.get("report") or {}), "commit": commit}
        self._audit(p, "pattern_pack.commit", "pattern_pack_import", str(imp["id"]), commit)
        return {"ok": True, "import_id": imp["id"], "commit": commit}
