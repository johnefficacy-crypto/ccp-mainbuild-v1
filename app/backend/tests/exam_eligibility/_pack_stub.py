"""In-memory stand-in for the ELIG-3 database functions (migration 318).

``PackSB`` adds storage and Python ports of ``commit_eligibility_pack`` and the
four ``review_*`` functions — only the gates the importer tests exercise. The
SQL itself is proved by ``app/supabase/tests/regression_318_elig_3.sql``.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from tests._extraction_rpc_stub import EXTRACTION_RPCS, extraction_rpc
from tests.persona_questions._stub import SBStub, _RpcCall


class _Storage:
    def __init__(self):
        self.objects: dict[str, bytes] = {}

    def from_(self, _bucket):
        return self

    def upload(self, path, data, _options=None):
        self.objects[path] = bytes(data)
        return {"path": path}

    def download(self, path):
        return self.objects[path]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


_REVIEW = {
    "review_syllabus_document": ("syllabus_documents", "p_document_id", "trust_status"),
    "review_exam_cycle": ("exam_cycles", "p_cycle_id", "reviewer_status"),
    "review_exam_cycle_eligibility_rule": ("exam_cycle_stream_eligibility", "p_rule_id", "reviewer_status"),
    "review_exam_eligibility_rule": ("exam_eligibility_rules", "p_rule_id", "reviewer_status"),
}


class PackSB(SBStub):
    def __init__(self, db):
        super().__init__(db)
        self.storage = _Storage()
        self.rpc_calls: list[tuple[str, dict]] = []

    # ── helpers ─────────────────────────────────────────────────────────────
    def _one(self, table: str, row_id: Any) -> dict | None:
        return next((r for r in self.db.setdefault(table, []) if str(r.get("id")) == str(row_id)), None)

    def _committed_import(self, **match) -> bool:
        return any(i.get("status") == "committed" and all(str(i.get(k)) == str(v) for k, v in match.items())
                   for i in self.db.get("eligibility_pack_imports", []))

    def _audit(self, p: dict, action: str, entity: str, entity_id: str, new_value: dict, old_value=None):
        self.db.setdefault("admin_audit_logs", []).append({
            "id": str(uuid.uuid4()), "actor_id": p.get("p_actor_id"), "actor_email": p.get("p_actor_email"),
            "action": action, "entity_type": entity, "entity_id": entity_id,
            "old_value": old_value, "new_value": new_value})

    # ── rpc ─────────────────────────────────────────────────────────────────
    def rpc(self, name, params=None):
        params = dict(params or {})
        if name in _REVIEW:
            self.rpc_calls.append((name, params))
            return _RpcCall(self._review(name, params))
        if name == "commit_eligibility_pack":
            self.rpc_calls.append((name, params))
            return _RpcCall(self._commit(params))
        if name in EXTRACTION_RPCS:
            self.rpc_calls.append((name, params))
            return _RpcCall(extraction_rpc(self.db, name, params))
        return super().rpc(name, params)

    def _review(self, name: str, p: dict) -> dict:
        table, id_param, column = _REVIEW[name]
        mode = p.get("p_review_mode", "two_person")
        reason = (p.get("p_reason") or "").strip()
        if len(reason) < 8:
            raise RuntimeError("invalid_reason: reason must be 8-500 characters")
        if mode not in ("two_person", "single_operator"):
            raise RuntimeError("invalid_review_mode")
        if mode == "single_operator" and len(reason) < 20:
            raise RuntimeError("invalid_reason: single_operator review needs a reason of at least 20 characters")
        row = self._one(table, p[id_param])
        if row is None:
            raise RuntimeError("not_found")
        if row.get(column) != p["p_expected_status"]:
            raise RuntimeError("concurrent_modification")
        actor, target = p.get("p_actor_id"), p["p_target_status"]
        if target == "verified":
            if table == "syllabus_documents":
                asset = self._one("document_assets", row.get("source_document_id")) or {}
                blocking = []
                if asset.get("status") != "processed":
                    blocking.append("source_document_id_not_processed")
                if mode == "single_operator":
                    if not self._committed_import(document_id=asset.get("id"), exam_id=row.get("exam_id")):
                        blocking.append("single_operator_no_committed_pack_import")
                elif asset.get("uploaded_by") == actor:
                    blocking.append("reviewer_is_uploader")
                if blocking:
                    raise RuntimeError("provenance_incomplete: blocking_fields=" + ",".join(blocking))
            elif table == "exam_cycles":
                if mode == "single_operator":
                    if not self._committed_import(exam_cycle_id=row["id"]):
                        raise RuntimeError("single_operator_not_allowed: no committed pack import covers this cycle")
                elif row.get("created_by") == actor:
                    raise RuntimeError("reviewer_is_creator: the cycle author cannot verify their own cycle")
            else:
                if mode == "single_operator":
                    if not row.get("evidence_verified_at") or not row.get("pack_import_id"):
                        raise RuntimeError("single_operator_not_allowed: the rule has no machine-verified pack evidence")
                    if not self._committed_import(id=row["pack_import_id"]):
                        raise RuntimeError("single_operator_not_allowed: the rule's pack import is not committed")
                elif row.get("created_by") == actor:
                    raise RuntimeError("reviewer_is_creator: the rule author cannot verify their own rule")
                if table == "exam_cycle_stream_eligibility":
                    cycle = self._one("exam_cycles", row.get("exam_cycle_id")) or {}
                    if cycle.get("reviewer_status") != "verified":
                        raise RuntimeError("provenance_incomplete: blocking_fields=cycle_not_verified")
                docs = [d for d in self.db.get("syllabus_documents", [])
                        if str(d.get("source_document_id")) == str(row.get("source_document_id"))
                        and d.get("trust_status") == "verified"]
                if not docs:
                    raise RuntimeError("provenance_incomplete: blocking_fields=no_verified_syllabus_document")
        self._audit(p, f"{name}.audit", table, str(row["id"]), {
            "from_status": p["p_expected_status"], "to_status": target, "reason": reason, "review_mode": mode})
        row[column] = target
        if table != "syllabus_documents" and table != "exam_cycles":
            row["verified_by"] = actor if target == "verified" else None
        return {"ok": True, "audit_id": "audit", "row": dict(row)}

    def _commit(self, p: dict) -> dict:
        imp = self._one("eligibility_pack_imports", p["p_import_id"])
        if imp is None:
            raise RuntimeError("not_found: pack import")
        if imp.get("status") != "ready":
            raise RuntimeError(f"import_not_ready: status is {imp.get('status')}")
        plan, supersede = p["p_plan"], bool(p.get("p_supersede"))
        asset = self._one("document_assets", imp["document_id"])
        tables = {"cycle": "exam_cycle_stream_eligibility", "baseline": "exam_eligibility_rules"}
        review = {"cycle": "review_exam_cycle_eligibility_rule", "baseline": "review_exam_eligibility_rule"}
        # Refuse before writing anything (the SQL function rolls back instead).
        touched = [(a["layer"], a["id"]) for a in plan["archive"]] + [
            (r["layer"], r["replace_id"]) for r in plan["rules"] if r.get("replace_id")]
        if not supersede and any((self._one(tables[layer], rid) or {}).get("reviewer_status") == "verified"
                                 for layer, rid in touched):
            raise RuntimeError("verified_rules_exist: verified rules would be superseded")

        syl = next((d for d in self.db.setdefault("syllabus_documents", [])
                    if str(d.get("source_document_id")) == str(asset["id"])), None)
        if syl is None:
            syl = {"id": str(uuid.uuid4()), "exam_id": imp["exam_id"], "exam_cycle_id": imp["exam_cycle_id"],
                   "document_type": plan["syllabus_document"]["document_type"],
                   "title": plan["syllabus_document"]["title"], "source_document_id": asset["id"],
                   "storage_path": asset.get("storage_path"), "content_hash": asset.get("content_hash"),
                   "trust_status": "pending"}
            self.db["syllabus_documents"].append(syl)
        for s in plan["streams_create"]:
            self.db.setdefault("exam_streams", []).append({
                "id": s["id"], "exam_id": imp["exam_id"], "stream_key": s["stream_key"], "name": s["name"],
                "is_active": False,
                "metadata": {"provenance": "draft", "unit": s["unit"], "pack_import_id": str(imp["id"])}})
        links = self.db.setdefault("exam_cycle_streams", [])
        for link in plan["cycle_streams"]:
            row = next((x for x in links if str(x["exam_cycle_id"]) == str(imp["exam_cycle_id"])
                        and str(x["stream_id"]) == link["stream_id"]), None)
            if row is None:
                links.append({"id": str(uuid.uuid4()), "exam_cycle_id": imp["exam_cycle_id"], **link})
            else:
                row.update(availability=link["availability"], vacancy_count=link["vacancy_count"])
        superseded = []
        actor = {"p_actor_id": p["p_actor_id"], "p_actor_email": p["p_actor_email"], "p_reason": p["p_reason"]}
        for a in plan["archive"]:
            row = self._one(tables[a["layer"]], a["id"])
            if row and row.get("reviewer_status") == "verified":
                self._review(review[a["layer"]], {**actor, "p_rule_id": a["id"],
                                                 "p_expected_status": "verified", "p_target_status": "archived"})
                superseded.append({"layer": a["layer"], "id": a["id"], "action": "archived"})
        rules = []
        for r in plan["rules"]:
            fields = {
                "stream_id": r["stream_id"], "scope": r["scope"], "rule_type": r["rule_type"],
                "value_num": r["value_num"], "value_text": r["value_text"], "value_json": r["value_json"],
                "is_knockout": r["is_knockout"], "source_document_id": asset["id"],
                "source_page_start": r["page_start"], "source_page_end": r["page_end"],
                "explainer": r["explainer"], "clause_ref": r["clause_ref"],
                "worked_example": r["worked_example"], "created_by": p["p_actor_id"],
                "reviewer_status": "draft", "verified_by": None, "pack_import_id": str(imp["id"]),
                "evidence_quote": r["evidence_quote"], "evidence_verified_at": _now()}
            table = tables[r["layer"]]
            if r.get("replace_id"):
                row = self._one(table, r["replace_id"])
                if row is None:
                    raise RuntimeError("stale_plan: rule is gone")
                was = row.get("reviewer_status")
                self._audit(p, "eligibility_pack.replace_rule", table, r["replace_id"],
                            {"pack_import_id": str(imp["id"]), "key": r["key"], "from_status": was},
                            old_value=dict(row))
                row.update(fields)
                if was == "verified":
                    superseded.append({"layer": r["layer"], "id": r["replace_id"], "action": "replaced"})
            else:
                parent = ({"exam_cycle_id": imp["exam_cycle_id"]} if r["layer"] == "cycle"
                          else {"exam_id": imp["exam_id"]})
                row = {"id": str(uuid.uuid4()), **parent, **fields}
                self.db.setdefault(table, []).append(row)
            rules.append({"key": r["key"], "layer": r["layer"], "id": row["id"]})
        commit = {"syllabus_document_id": syl["id"],
                  "created_stream_ids": [s["id"] for s in plan["streams_create"]],
                  "rules": rules, "superseded": superseded, "supersede": supersede,
                  "committed_by": p["p_actor_id"], "reason": p["p_reason"]}
        imp["status"] = "committed"
        imp["committed_at"] = _now()
        imp["report"] = {**(imp.get("report") or {}), "commit": commit}
        self._audit(p, "eligibility_pack.commit", "eligibility_pack_import", str(imp["id"]), commit)
        return {"ok": True, "import_id": imp["id"], "commit": commit}
