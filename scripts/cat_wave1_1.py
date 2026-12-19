#!/usr/bin/env python3
"""CAT-WAVE1-1 — add the Wave 1 missing topics to the catalogue through the CMS API.

Operator script. Talks to the deployed backend's admin API only — no SQL, no
service key. Writes go through the endpoints the CMS screens use:

  subject  POST /api/admin/exam-intelligence-cms/subjects   (upserts on slug)
  topic    POST /api/admin/exam-intelligence-cms/topics     (upserts on subject_id, parent_topic_id, slug)

Neither upsert is trusted for de-duplication: a NULL parent_topic_id never
conflicts, and a slug upsert would overwrite. So the script reads the live
catalogue first and creates only what is absent. It never updates, re-parents
or deactivates a row.

Input: workbench/catalogs/cat_wave1_1_topics.json (the locked additions).

Resolution (STOP before any write when anything is missing or ambiguous):
  subject  by slug. A subject marked create_if_missing is planned for creation;
           any other miss STOPs.
  parent   by (subject, parent name case-insensitive, level='topic',
           parent_topic_id IS NULL). Exactly one row must match. Where the data
           file gives the parent's id, the match must be that id. A parent the
           file itself creates resolves to that planned create.
  exists   an item is skipped when its subject + parent already hold a row with
           the same name (case-insensitive) or the same slug.

Usage:

  python scripts/cat_wave1_1.py                          # dry run (default): prints the plan and its sha
  python scripts/cat_wave1_1.py --live --plan-sha <sha>  # creates; refuses unless the plan still has that sha
  python scripts/cat_wave1_1.py --data workbench/catalogs/cat_waves_1_topics.json   # CAT-WAVES-1 (same flow)

The ticket, the audit reason and the subjects a run may create come from the
data file's "ticket" (default CAT-WAVE1-1): a create_if_missing subject outside
LOCKED_NEW_SUBJECTS[ticket] STOPs. An item's optional "source" (official
syllabus citation) is written to the created row's metadata.source.

Runbook: docs/runbooks/cat-wave1-1-catalogue-additions.md
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TICKET = "CAT-WAVE1-1"
REASON = f"{TICKET}: Wave 1 catalogue addition (INV-COV-WAVE1-01)"
#: New subjects each ticket may create (create_if_missing). Anything else STOPs.
LOCKED_NEW_SUBJECTS: dict[str, frozenset[str]] = {
    "CAT-WAVE1-1": frozenset({"statistics"}),
    # CAT-WAVES-1 brief, L3 (2026-12-14).
    "CAT-WAVES-1": frozenset({
        "child-development-pedagogy", "environmental-studies", "teaching-research-aptitude",
        "mathematics-senior-secondary", "civil-engineering", "mechanical-engineering",
        "electrical-engineering", "basic-science-engineering", "uttar-pradesh-gs", "bihar-gs",
        "maharashtra-gs", "rajasthan-gs", "madhya-pradesh-gs",
    }),
}
DEFAULT_BASE = "https://ccp-api-demo.onrender.com"
DEFAULT_DATA = Path(__file__).resolve().parents[1] / "workbench" / "catalogs" / "cat_wave1_1_topics.json"
CMS = "/api/admin/exam-intelligence-cms"
LEVELS = ("topic", "microtopic", "concept")       # _TOPIC_LEVELS, admin_exam_intel_cms.py


class Stop(Exception):
    """A precondition failed: print the reason and exit without writing."""


# ── HTTP ──────────────────────────────────────────────────────────────────


class Api:
    def __init__(self, base: str, token: str, timeout: float = 60.0) -> None:
        self.base = base.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _call(self, method: str, path: str, params: dict | None = None, body: Any = None) -> Any:
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:500]
            raise RuntimeError(f"{method} {path} -> HTTP {exc.code}: {detail}") from None
        return json.loads(raw) if raw else None

    def get(self, path: str, params: dict | None = None) -> Any:
        return self._call("GET", path, params)

    def post(self, path: str, body: Any) -> Any:
        return self._call("POST", path, body=body)

    def wake(self, attempts: int = 10, delay: float = 15.0, log=print) -> None:
        """Render free instances sleep; poll /api/health until the backend answers."""
        for i in range(1, attempts + 1):
            try:
                if (self.get("/api/health") or {}).get("status") == "ok":
                    return
            except Exception as exc:  # noqa: BLE001 — cold start: connection errors and 502s are expected
                log(f"  · backend not ready ({i}/{attempts}): {str(exc)[:120]}")
            time.sleep(delay)
        raise Stop(f"backend at {self.base} did not answer /api/health after {attempts} attempts")

    def offset_pages(self, path: str, params: dict | None = None, limit: int = 200) -> list[dict]:
        """Every page, de-duplicated by id; STOP unless the distinct count matches the endpoint's total."""
        params = dict(params or {})
        by_id: dict[Any, dict] = {}
        total = None
        offset = 0
        while True:
            page = self.get(path, {**params, "limit": limit, "offset": offset}) or {}
            items = page.get("items") or []
            if total is None:
                total = page.get("total")
            for r in items:
                by_id.setdefault(r.get("id"), r)
            if len(items) < limit:
                break
            offset += limit
        if total is not None and len(by_id) != total:
            raise Stop(f"{path} {params}: read {len(by_id)} distinct rows but the endpoint reports {total} — re-run")
        return list(by_id.values())


# ── Data file ─────────────────────────────────────────────────────────────


def ticket_of(doc: dict) -> str:
    return doc.get("ticket") or TICKET


def reason_of(doc: dict) -> str:
    """The audit reason for every write; the Wave 1 file keeps its original text."""
    ticket = ticket_of(doc)
    return REASON if ticket == TICKET else (doc.get("reason") or f"{ticket}: catalogue addition")


def load_data(path: Path) -> dict:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    allowed = LOCKED_NEW_SUBJECTS.get(ticket_of(doc), frozenset())
    for subj in doc.get("subjects", []):
        if subj.get("create_if_missing") and subj["slug"] not in allowed:
            raise Stop(f"data file: subject {subj['slug']!r} is not a locked new subject of {ticket_of(doc)}")
    seen: set[tuple] = set()
    for it in doc["items"]:
        if it["level"] not in LEVELS:
            raise Stop(f"data file: {it['name']!r} has level {it['level']!r}, not one of {LEVELS}")
        if (it["parent"] is None) != (it["level"] == "topic"):
            raise Stop(f"data file: {it['name']!r} — a topic-level row has no parent and every other row has one")
        key = (it["subject"], (it["parent"] or {}).get("name", "").lower(), it["name"].lower())
        if key in seen:
            raise Stop(f"data file: {it['name']!r} appears twice under the same parent")
        seen.add(key)
    return doc


# ── Snapshot ──────────────────────────────────────────────────────────────


@dataclass
class Snapshot:
    subjects: dict[str, dict]                  # slug -> subject
    topics: dict[str, list[dict]]              # subject id -> topics of that subject


def load_snapshot(api: Api, doc: dict, log=print) -> Snapshot:
    log("· reading subjects")
    subjects = {s.get("slug"): s for s in api.offset_pages(f"{CMS}/subjects")}
    topics: dict[str, list[dict]] = {}
    for slug in sorted({it["subject"] for it in doc["items"]}):
        subj = subjects.get(slug)
        if subj:
            log(f"· reading topics of {slug}")
            topics[subj["id"]] = api.offset_pages(f"{CMS}/topics", {"subject_id": subj["id"]})
    return Snapshot(subjects, topics)


# ── Planning (pure) ───────────────────────────────────────────────────────


@dataclass
class Step:
    kind: str                                  # "subject" | "topic"
    action: str                                # "create" | "skip"
    subject_slug: str
    name: str
    slug: str
    level: str | None = None
    parent_name: str | None = None
    parent_ref: str | None = None              # live parent id, or "new:<slug>" for a parent created in this run
    existing_id: str | None = None
    item: dict | None = None

    def line(self) -> str:
        """Canonical text the plan sha is taken over."""
        return "|".join(str(x) for x in (
            self.kind, self.action, self.subject_slug, self.parent_ref or "-", self.level or "-",
            self.slug, self.name, self.existing_id or "-"))


@dataclass
class Plan:
    steps: list[Step]
    ticket: str = TICKET
    warnings: list[str] = field(default_factory=list)
    siblings: dict[str, list[str]] = field(default_factory=dict)     # parent label -> existing child names

    @property
    def sha(self) -> str:
        return hashlib.sha256("\n".join(s.line() for s in self.steps).encode()).hexdigest()

    def creates(self, kind: str | None = None, level: str | None = None) -> list[Step]:
        return [s for s in self.steps if s.action == "create"
                and (kind is None or s.kind == kind) and (level is None or s.level == level)]


def _norm(text: str | None) -> str:
    return " ".join((text or "").split()).casefold()


def _find_existing(children: list[dict], name: str, slug: str) -> dict | None:
    for t in children:
        if _norm(t.get("name")) == _norm(name) or (t.get("slug") or "") == slug:
            return t
    return None


def build_plan(doc: dict, snap: Snapshot) -> Plan:
    plan = Plan(steps=[], ticket=ticket_of(doc))
    create_ok = {s["slug"]: s for s in doc.get("subjects", []) if s.get("create_if_missing")}

    # 1. Subjects.
    subject_ids: dict[str, str | None] = {}                           # slug -> live id (None = planned)
    for slug in dict.fromkeys(it["subject"] for it in doc["items"]):
        subj = snap.subjects.get(slug)
        if subj:
            subject_ids[slug] = subj["id"]
            if slug in create_ok:
                plan.steps.append(Step("subject", "skip", slug, subj.get("name") or "", slug, existing_id=subj["id"]))
        elif slug in create_ok:
            subject_ids[slug] = None
            plan.steps.append(Step("subject", "create", slug, create_ok[slug]["name"], slug))
        else:
            raise Stop(f"subject {slug!r} does not resolve live")

    def topics_of(slug: str) -> list[dict]:
        sid = subject_ids[slug]
        return snap.topics.get(sid, []) if sid else []

    # 2. Topic-level rows (parent_topic_id IS NULL).
    planned_topic: dict[tuple[str, str], Step] = {}                   # (subject, name) -> step
    for it in (i for i in doc["items"] if i["level"] == "topic"):
        roots = [t for t in topics_of(it["subject"]) if not t.get("parent_topic_id")]
        hit = _find_existing(roots, it["name"], it["slug"])
        step = Step("topic", "skip" if hit else "create", it["subject"], it["name"], it["slug"], "topic",
                    existing_id=(hit or {}).get("id"), item=it)
        plan.steps.append(step)
        planned_topic[(it["subject"], _norm(it["name"]))] = step
        _warn_elsewhere(plan, topics_of(it["subject"]), it, hit, parent_id=None)

    # 3. Children, each under a resolved parent.
    for it in (i for i in doc["items"] if i["level"] != "topic"):
        parent = it["parent"]
        roots = [t for t in topics_of(it["subject"])
                 if not t.get("parent_topic_id") and _norm(t.get("name")) == _norm(parent["name"])]
        topic_level = [t for t in roots if t.get("level") == "topic"]
        own = planned_topic.get((it["subject"], _norm(parent["name"])))
        label = f"{it['subject']} › {parent['name']}"
        if own and own.action == "create":
            parent_ref = f"new:{own.slug}"
            children: list[dict] = []
        elif len(topic_level) == 1:
            p = topic_level[0]
            if parent.get("id") and p["id"] != parent["id"]:
                raise Stop(f"parent {label} resolves to {p['id']}, not the expected {parent['id']}")
            parent_ref = p["id"]
            children = [t for t in topics_of(it["subject"]) if t.get("parent_topic_id") == p["id"]]
        elif not topic_level:
            other = ", ".join(f"{t['id']} (level={t.get('level')})" for t in roots)
            raise Stop(f"parent {label} not found as a topic-level row"
                       + (f"; rows with that name but another level: {other}" if other else ""))
        else:
            raise Stop(f"parent {label} is ambiguous: {', '.join(t['id'] for t in topic_level)}")
        plan.siblings.setdefault(label, sorted(t.get("name") or "" for t in children))
        hit = _find_existing(children, it["name"], it["slug"])
        plan.steps.append(Step("topic", "skip" if hit else "create", it["subject"], it["name"], it["slug"],
                               it["level"], parent["name"], parent_ref, (hit or {}).get("id"), it))
        _warn_elsewhere(plan, topics_of(it["subject"]), it, hit,
                        parent_id=None if parent_ref.startswith("new:") else parent_ref)
    return plan


def _warn_elsewhere(plan: Plan, topics: list[dict], it: dict, hit: dict | None, parent_id: str | None) -> None:
    """Same name under a different parent of the same subject: not a skip, but worth a look."""
    if hit:
        return
    for t in topics:
        if _norm(t.get("name")) == _norm(it["name"]) and t.get("parent_topic_id") != parent_id:
            plan.warnings.append(f"{it['subject']}: {it['name']!r} also exists as {t['id']} "
                                 f"(parent {t.get('parent_topic_id')}) — created anyway under the locked parent")


# ── Output ────────────────────────────────────────────────────────────────


def print_plan(plan: Plan, out=print) -> None:
    out(f"\n{plan.ticket} plan")
    for s in plan.steps:
        where = f"under {s.parent_name} [{s.parent_ref}]" if s.parent_ref else ("(subject)" if s.kind == "subject" else "(topic-level)")
        state = f"skip (exists {s.existing_id})" if s.action == "skip" else "create"
        out(f"  {state:<34} {s.subject_slug:<32} {s.level or '':<10} {s.name}  {where}  slug={s.slug}")
    out("\n  Existing children of each live parent (check for near-duplicates the name match cannot see):")
    for label, names in plan.siblings.items():
        out(f"    {label}: {', '.join(names) if names else '(none)'}")
    for w in plan.warnings:
        out(f"  ! {w}")
    out(f"\n  to create: subjects {len(plan.creates('subject'))}, topic-level {len(plan.creates('topic', 'topic'))}, "
        f"microtopics {len(plan.creates('topic', 'microtopic'))}; skipped {sum(1 for s in plan.steps if s.action == 'skip')}")
    out(f"  plan sha: {plan.sha}")


# ── Apply ─────────────────────────────────────────────────────────────────


def _created_row(res: Any, what: str) -> dict:
    row = (res or {}).get("row") or {}
    if not row.get("id"):
        raise RuntimeError(f"create {what} returned no id: {res}")
    return row


def apply_plan(api: Api, doc: dict, plan: Plan, snap: Snapshot, log=print) -> dict[str, str]:
    """Creates in dependency order: subject → topic-level rows → children. Returns slug -> new id."""
    created: dict[str, str] = {}
    subject_ids = {slug: s["id"] for slug, s in snap.subjects.items()}
    for s in plan.creates("subject"):
        payload = {"slug": s.slug, "name": s.name, "is_active": True, "metadata": dict(doc.get("subject_metadata") or {})}
        row = _created_row(api.post(f"{CMS}/subjects", {"reason": reason_of(doc), "payload": payload}),
                           f"subject {s.slug}")
        subject_ids[s.slug] = row["id"]
        created[s.slug] = row["id"]
        log(f"  ✓ subject {s.name} ({row['id']})")
    meta = dict(doc.get("row_metadata") or {})
    ordered = plan.creates("topic", "topic") + [s for s in plan.creates("topic") if s.level != "topic"]
    for s in ordered:
        if s.parent_ref and s.parent_ref.startswith("new:"):
            parent_id = created.get(s.parent_ref[4:])
            if not parent_id:
                raise RuntimeError(f"parent {s.parent_ref} of {s.name!r} was not created in this run")
        else:
            parent_id = s.parent_ref
        row_meta = dict(meta, source=s.item["source"]) if (s.item or {}).get("source") else meta
        payload = {"subject_id": subject_ids[s.subject_slug], "parent_topic_id": parent_id, "slug": s.slug,
                   "name": s.name, "level": s.level, "is_active": True, "metadata": row_meta}
        row = _created_row(api.post(f"{CMS}/topics", {"reason": reason_of(doc), "payload": payload}),
                           f"topic {s.slug}")
        if row.get("parent_topic_id") != parent_id or row.get("name") != s.name:
            raise RuntimeError(f"create {s.slug} returned an unexpected row: {row}")
        created[s.slug] = row["id"]
        log(f"  ✓ {s.level} {s.name} ({row['id']})")
    return created


def verify(doc: dict, snap: Snapshot) -> list[str]:
    """Every item present exactly once (by name) under its parent and active."""
    problems = []
    for it in doc["items"]:
        subj = snap.subjects.get(it["subject"])
        if not subj:
            problems.append(f"subject {it['subject']} missing")
            continue
        topics = snap.topics.get(subj["id"], [])
        if it["parent"] is None:
            parent_ids = {None}
        else:
            parent_ids = {t["id"] for t in topics if not t.get("parent_topic_id")
                          and t.get("level") == "topic" and _norm(t.get("name")) == _norm(it["parent"]["name"])}
        hits = [t for t in topics if (t.get("parent_topic_id") or None) in parent_ids
                and _norm(t.get("name")) == _norm(it["name"])]
        if len(hits) != 1:
            problems.append(f"{it['subject']} › {(it['parent'] or {}).get('name', '(top)')} › {it['name']}: {len(hits)} rows")
        elif hits[0].get("is_active") is False:
            problems.append(f"{it['name']} ({hits[0]['id']}) is inactive")
    return problems


# ── Main ──────────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None, api: Api | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", action="store_true", help="create the planned rows (default: dry run)")
    ap.add_argument("--plan-sha", default=None, help="required with --live: the sha the reviewed dry run printed")
    ap.add_argument("--data", default=str(DEFAULT_DATA))
    ap.add_argument("--base", default=os.environ.get("CCP_API_BASE") or DEFAULT_BASE)
    ap.add_argument("--no-wake", action="store_true", help="skip the /api/health wake-up poll")
    args = ap.parse_args(argv)

    if args.live and not args.plan_sha:
        print("--live needs --plan-sha <sha> from a reviewed dry run.", file=sys.stderr)
        return 2
    if api is None:
        token = os.environ.get("CCP_ADMIN_JWT")
        if not token:
            print("CCP_ADMIN_JWT is not set — run Set-CcpToken first.", file=sys.stderr)
            return 2
        api = Api(args.base, token)
    try:
        doc = load_data(Path(args.data))
        if not args.no_wake:
            api.wake()
        snap = load_snapshot(api, doc)
        plan = build_plan(doc, snap)
        print_plan(plan)
        if args.live and plan.sha != args.plan_sha:
            raise Stop(f"plan sha {plan.sha} differs from the reviewed dry run's {args.plan_sha} — "
                       "the live catalogue changed; dry-run again and review")
    except Stop as exc:
        print(f"\nSTOP: {exc}", file=sys.stderr)
        return 3

    if not args.live:
        print(f"\nDry run — nothing written. To apply:  python scripts/cat_wave1_1.py --data {args.data} --live --plan-sha {plan.sha}")
        return 0

    print("\nCreating …")
    created = apply_plan(api, doc, plan, snap)
    after = load_snapshot(api, doc, log=lambda *_: None)
    problems = verify(doc, after)
    print(f"\nCreated {len(created)} row(s).")
    for p in problems:
        print(f"  ✗ {p}")
    print("Verify: every addition present once, active, under its parent." if not problems else "Verify FAILED.")
    return 0 if not problems else 4


if __name__ == "__main__":
    sys.exit(main())
