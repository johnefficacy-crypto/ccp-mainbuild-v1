"""Server evidence check for a competition pack (EI-DATA-3-FIX1).

Shared by the importer (``refresh``) and the offline check, so that the
offline check never imports the importer: only the admin route may
(``test_PIN_only_the_admin_route_imports_the_importer``). The importer
re-exports ``check_evidence`` under the same name.
"""
from __future__ import annotations

from typing import Any

from app.exam_intelligence.competition_packs.linter import quote_issues
from app.exam_intelligence.competition_packs.models import Pack


def _metric_key(metric) -> str:
    return ":".join([metric.kind, metric.phase_slug or "-", metric.stream_key or "-"])


def check_evidence(pack: Pack, pages: dict[int, str]) -> list[dict[str, Any]]:
    """Evidence entries whose quote (with its number) is not on their cited
    page(s) of the server's pages, or whose pages were not extracted."""
    failures: list[dict[str, Any]] = []
    for i, metric in enumerate(pack.metrics):
        for j, ev in enumerate(metric.evidence):
            where = {"metric": _metric_key(metric), "path": f"metrics.{i}.evidence.{j}",
                     "claim_field": ev.claim_field, "category_code": ev.category_code,
                     "page_start": ev.page_start, "page_end": ev.page_end}
            missing = [n for n in range(ev.page_start, ev.page_end + 1) if n not in pages]
            if missing:
                failures.append({**where, "reason": "page_not_extracted", "pages": missing})
                continue
            for issue in quote_issues(ev, pages, None):
                failures.append({**where, "reason": issue["code"], "message": issue["message"]})
    return failures
