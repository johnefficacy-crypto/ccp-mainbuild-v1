"""In-memory stand-in for ``commit_competition_pack`` (migration 321, as
re-created by 328 to copy the EI-VC-5 status keys into metadata).

``CompPackSB`` extends the eligibility ``PackSB`` (storage + document upload
ports) with a Python port of the commit function — only the behaviour the
importer route tests exercise. The SQL itself, its atomicity and the real
review gate, are proved by ``test_ei_vc_3_migration_integration.py``.
``cms_review_competition_metric`` is the base stub's port (216).
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from tests.exam_eligibility._pack_stub import PackSB
from tests.persona_questions._stub import _RpcCall

_STATUS_KEYS = ("vacancy_basis", "cutoffs_status", "cutoffs_status_note", "cutoffs_not_published_phases")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class CompPackSB(PackSB):
    def rpc(self, name, params=None):
        params = dict(params or {})
        if name == "commit_competition_pack":
            self.rpc_calls.append((name, params))
            return _RpcCall(self._commit_comp(params))
        if name == "cms_review_competition_metric":
            self.rpc_calls.append((name, params))
        return super().rpc(name, params)

    def _commit_comp(self, p: dict) -> dict:
        if not p.get("p_reason") or len(p["p_reason"].strip()) < 8:
            raise RuntimeError("invalid_reason: reason must be 8-500 characters")
        imp = self._one("competition_pack_imports", p["p_import_id"])
        if imp is None:
            raise RuntimeError("not_found: competition pack import")
        if imp.get("status") != "ready":
            raise RuntimeError(f"import_not_ready: status is {imp.get('status')}")
        asset = self._one("document_assets", imp["document_id"])
        plan = p["p_plan"]
        kind = imp["pack"]["source"]["document_kind"]
        ev_kind = "official_result" if kind in ("cutoff_notice", "final_result", "marks_notice") \
            else "official_notification"

        # Validate everything before writing (the SQL function rolls back instead).
        streams = self.db.setdefault("exam_streams", [])
        mapping: dict[str, str] = {}
        create, created, reused = [], [], []
        for s in plan.get("streams_create") or []:
            hit = next((x for x in streams if str(x["exam_id"]) == str(imp["exam_id"])
                        and x["stream_key"] == s["stream_key"]), None)
            if hit is not None:
                mapping[s["id"]] = str(hit["id"])
                reused.append(str(hit["id"]))
            else:
                create.append(s)
                created.append(s["id"])
        metrics = self.db.setdefault("exam_competition_metrics", [])
        occupied = []
        for m in plan["metrics"]:
            sid = mapping.get(m["stream_id"], m["stream_id"])
            mk = "phase_cutoff" if m["exam_phase_id"] else "cycle_summary"
            if any(str(r["exam_id"]) == str(imp["exam_id"]) and str(r["exam_cycle_id"]) == str(imp["exam_cycle_id"])
                   and r.get("exam_phase_id") == m["exam_phase_id"] and r.get("stream_id") == sid
                   and r.get("metric_kind") == mk
                   and (r.get("reviewer_status") in ("draft", "pending_review") or r.get("is_current_published"))
                   for r in metrics):
                occupied.append({"key": m["key"], "metric_kind": mk})
        if occupied:
            raise RuntimeError("scope_occupied: " + json.dumps(occupied))
        codes = {r["code"]: r["id"] for r in self.db.get("reservation_categories", []) if r.get("is_active")}
        for m in plan["metrics"]:
            for ev in m["evidence"]:
                if ev["claim_field"] != "vacancy_total" and ev["category_code"] not in codes:
                    raise RuntimeError(f"unknown_category: {ev['category_code']}")

        for s in create:
            streams.append({"id": s["id"], "exam_id": imp["exam_id"], "stream_key": s["stream_key"],
                            "name": s["name"], "is_active": True,
                            "metadata": {"provenance": "competition_pack", "pack_import_id": str(imp["id"])}})
        out, count = [], 0
        evidence = self.db.setdefault("exam_competition_metric_evidence", [])
        for m in plan["metrics"]:
            sid = mapping.get(m["stream_id"], m["stream_id"])
            mk = "phase_cutoff" if m["exam_phase_id"] else "cycle_summary"
            row = {
                "id": str(uuid.uuid4()), "exam_id": imp["exam_id"], "exam_cycle_id": imp["exam_cycle_id"],
                "exam_phase_id": m["exam_phase_id"], "stream_id": sid, "metric_kind": mk,
                "score_basis": m.get("score_basis") or "raw", "vacancy_total": m.get("vacancy_total"),
                "vacancy_by_category": m.get("vacancy_by_category") or {},
                "breakdown_complete": bool(m.get("breakdown_complete")),
                "cutoff_by_category": m.get("cutoff_by_category") or {},
                "source_basis": "official", "source_kind": "bulk_import", "source_document_id": asset["id"],
                "source_page": min((e["page_start"] for e in m["evidence"]), default=None),
                "reviewer_status": "draft",
                "version_no": 1, "is_current_published": False, "pack_import_id": str(imp["id"]),
                # 328: the pack keys plus each EI-VC-5 status key the plan carries (nulls dropped).
                "metadata": {"pack_import_id": str(imp["id"]), "pack_key": m["key"],
                             **{k: m[k] for k in _STATUS_KEYS if m.get(k) is not None}},
            }
            metrics.append(row)
            for ev in m["evidence"]:
                field = {"vacancy_total": "vacancy_total", "vacancy_by_category": "count",
                         "cutoff_by_category": "marks"}[ev["claim_field"]]
                evidence.append({
                    "id": str(uuid.uuid4()), "metric_id": row["id"], "claim_field": ev["claim_field"],
                    "reservation_category_id": codes.get(ev["category_code"]) if ev["category_code"] else None,
                    "evidence_kind": ev_kind, "evidence_role": "primary", "document_asset_id": asset["id"],
                    "source_page": ev["page_start"], "source_excerpt": ev["quote"],
                    "source_label": imp["pack"]["source"]["title"], "claim_value": {field: ev["claim_value"]},
                    "created_by": p["p_actor_id"]})
                count += 1
            out.append({"key": m["key"], "id": row["id"], "metric_kind": mk,
                        "exam_phase_id": m["exam_phase_id"], "stream_id": sid})
        commit = {"metrics": out, "evidence_count": count, "evidence_kind": ev_kind,
                  "created_stream_ids": created, "reused_stream_ids": reused,
                  "committed_by": p["p_actor_id"], "reason": p["p_reason"]}
        imp.update(status="committed", committed_at=_now(), report={**(imp.get("report") or {}), "commit": commit})
        self._audit(p, "competition_pack.commit", "competition_pack_import", str(imp["id"]), commit)
        return {"ok": True, "import_id": str(imp["id"]), "commit": commit}
