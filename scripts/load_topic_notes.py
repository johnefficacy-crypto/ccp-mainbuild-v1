#!/usr/bin/env python3
r"""Load ccp.topic_note/v1 notes into content_cards (NOTES-1). Dry run by default.

Each note becomes one ``content_cards`` row with ``content_type='topic_note'``,
``card_subtype='note'``, ``body_schema='ccp.topic_note/v1'`` and the note
itself in ``body`` (migration 340, decision N4-b).

PHASES
------
1. Validate every note with ``app.content.topic_note_validator.validate_note``
   (the single implementation, decision Q1). Any error in any file -> exit 1
   with NO database access at all. Non-``ccp.topic_note/v1`` JSON files are
   skipped, as the validator CLI does.
2. Resolve topics (reads only):
     subject     note.subject = subjects.slug (case-insensitive)
     topic       topic_ref.topic_id must exist under that subject; otherwise
                 topic_ref.topic_name matched case-insensitively and trimmed
                 among the subject's macro topics (parent_topic_id IS NULL)
     microtopic  topic_ref.microtopic_id / microtopic_name: a child of that
                 topic (parent_topic_id = topic)
     sections    each sections[].topic_ref resolves the same way under the
                 card's topic
   Zero matches or more than one is an error. Resolved ids are written into a
   COPY of the body that is stored; source files are never modified.
   Media (NOTES-IMG-1, reads only): every ``image`` block's ``asset`` and its
   thumbnail must already exist in the private ``topic-note-media`` bucket as
   WebP within the size limits. A missing or oversized object, or a failed
   storage read, blocks the row, so a note never loads pointing at a missing
   image. Upload the renditions first (``workbench/notes-gen/prepare_media.py``
   writes them; the upload is an operator step).
3. Plan one row per note: insert / update / unchanged / blocked (with reason).
   An update is refused when the existing card
     * belongs to another content_type,
     * is active (is_active = true),
     * has reviewer_status outside (pending, needs_correction), or
     * would remove a section key without replaces[] (validate_note against the
       stored body, decision N1).
4. ``--live`` only, and only when no row is blocked: one write per note.
   An update whose body renames section keys (a section declares
   ``replaces: [old]`` for a key the stored body has) goes through the
   service-role RPC ``cms_rekey_topic_note`` (migration 341, NOTES-2), which
   rewrites the card's links from each old key to its new key and writes the
   body in ONE transaction (decision N1). Every other write is a plain guarded
   insert/update.

WHAT IT NEVER DOES (decision D7)
--------------------------------
Activate or review a card. An insert is always ``is_active=false`` and
``reviewer_status='pending'`` (the DB default for is_active is TRUE, so it is
set explicitly). Publishing = reviewed to verified, then an explicit
``cms_activate_content_card`` call from Content Studio. The loader never calls
``cms_review_content_card`` / ``cms_activate_content_card`` and never writes
``content_card_links`` itself: the only link change is the N1 rekey inside
``cms_rekey_topic_note``, which never creates, verifies or rejects a link.

    export NEXT_PUBLIC_SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=...
    python scripts/load_topic_notes.py notes/                 # dry run (reads only)
    python scripts/load_topic_notes.py notes/ --json          # + plan report
    python scripts/load_topic_notes.py notes/ --live          # write

Exit code 0 = plan clean (and written with --live), 1 = validation errors or a
blocked row, 2 = usage / environment error.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))

from app.content import topic_note_validator as vtn  # noqa: E402  (pure, no network)

CARDS = "content_cards"
CONTENT_TYPE = "topic_note"
CARD_SUBTYPE = "note"
BODY_SCHEMA = vtn.SCHEMA_ID
UPDATABLE_STATUSES = ("pending", "needs_correction")
REKEY_RPC = "cms_rekey_topic_note"
REPORT_DIR = ROOT / "workbench" / "reports"


class LoadError(Exception):
    """Operator-facing failure: bad arguments, missing credentials."""


@dataclass
class PlanRow:
    card_code: str
    action: str = "blocked"  # insert | update | unchanged | blocked
    reasons: list[str] = field(default_factory=list)
    subject: str | None = None
    topic: str | None = None
    microtopic: str | None = None
    words: int | None = None
    est_minutes: int | None = None
    path: str = ""
    card_id: str | None = None
    # N1 renames applied with this update: {old_key: new_key}.
    renames: dict[str, str] = field(default_factory=dict)
    # Write payload; not part of the printed plan.
    _write: dict[str, Any] | None = field(default=None, repr=False)

    def block(self, reason: str) -> None:
        self.action = "blocked"
        self.reasons.append(reason)

    def public(self) -> dict[str, Any]:
        d = asdict(self)
        d.pop("_write", None)
        return d


# ── phase 1: validate ───────────────────────────────────────────────────────
def validate_inputs(
    inputs: list[str], today: dt.date | None = None
) -> tuple[list[tuple[str, dict, vtn.Report]], list[vtn.Report]]:
    """Return ``(notes, failed_reports)``. Pure: touches no database."""
    files = vtn.collect_inputs(inputs)
    notes: list[tuple[str, dict, vtn.Report]] = []
    failed: list[vtn.Report] = []
    seen: dict[str, str] = {}
    for f in files:
        try:
            data = vtn.load_json(f)
        except (OSError, json.JSONDecodeError) as exc:
            r = vtn.Report(path=str(f))
            r.err(f"unreadable JSON: {exc}")
            failed.append(r)
            continue
        if isinstance(data, dict) and data.get("schema") != vtn.SCHEMA_ID:
            continue  # not a topic note
        rep = vtn.validate_note(data, str(f), today=today)
        if rep.ok and data["card_code"] in seen:
            rep.err(f"card_code {data['card_code']!r} duplicated across files (also {seen[data['card_code']]})")
        if not rep.ok:
            failed.append(rep)
            continue
        seen[data["card_code"]] = str(f)
        notes.append((str(f), data, rep))
    return notes, failed


# ── phase 2: resolve (reads only) ───────────────────────────────────────────
def _norm(text: Any) -> str:
    return " ".join(str(text or "").split()).casefold()


def _rows(res: Any) -> list[dict]:
    return [r for r in (getattr(res, "data", None) or []) if isinstance(r, dict)]


class _Topics:
    """Per-run read cache over subjects/topics. Reads only."""

    def __init__(self, sb: Any) -> None:
        self.sb = sb
        self._subjects: dict[str, list[dict]] = {}
        self._by_subject: dict[str, list[dict]] = {}
        self._by_id: dict[str, dict | None] = {}

    def subjects(self, slug: str) -> list[dict]:
        key = _norm(slug)
        if key not in self._subjects:
            rows = _rows(self.sb.table("subjects").select("id,slug,name").execute())
            for r in rows:
                self._subjects.setdefault(_norm(r.get("slug")), []).append(r)
            self._subjects.setdefault(key, [])
        return self._subjects[key]

    def topics_of(self, subject_id: str) -> list[dict]:
        if subject_id not in self._by_subject:
            rows = _rows(
                self.sb.table("topics")
                .select("id,subject_id,parent_topic_id,name,level")
                .eq("subject_id", subject_id)
                .execute()
            )
            self._by_subject[subject_id] = rows
            for r in rows:
                self._by_id[str(r.get("id"))] = r
        return self._by_subject[subject_id]

    def by_id(self, topic_id: str) -> dict | None:
        if topic_id not in self._by_id:
            rows = _rows(
                self.sb.table("topics")
                .select("id,subject_id,parent_topic_id,name,level")
                .eq("id", topic_id)
                .limit(1)
                .execute()
            )
            self._by_id[topic_id] = rows[0] if rows else None
        return self._by_id[topic_id]


def _one(matches: list[dict], what: str, label: str) -> tuple[dict | None, str | None]:
    if not matches:
        return None, f"{what} {label!r} not found"
    if len(matches) > 1:
        ids = ", ".join(sorted(str(m.get("id")) for m in matches))
        return None, f"{what} {label!r} is ambiguous ({len(matches)} matches: {ids})"
    return matches[0], None


def _resolve_micro(
    cache: _Topics, subject_id: str, topic: dict, mid: str | None, mname: str | None, where: str
) -> tuple[dict | None, str | None]:
    if mid:
        row = cache.by_id(mid)
        if row is None:
            return None, f"{where}microtopic_id {mid} not found"
        if str(row.get("parent_topic_id")) != str(topic["id"]):
            return None, f"{where}microtopic_id {mid} is not a child of topic {topic['name']!r}"
        return row, None
    children = [
        r for r in cache.topics_of(subject_id)
        if str(r.get("parent_topic_id")) == str(topic["id"]) and _norm(r.get("name")) == _norm(mname)
    ]
    return _one(children, f"{where}microtopic", mname or "")


def resolve(cache: _Topics, note: dict, row: PlanRow) -> dict | None:
    """Resolve the note's scope; return the body copy to store, or None (row blocked)."""
    body = copy.deepcopy(note)
    subjects = cache.subjects(note["subject"])
    subject, err = _one(subjects, "subject", note["subject"])
    if err:
        row.block(err)
        return None
    row.subject = subject.get("slug")
    sid = str(subject["id"])
    ref = note["topic_ref"]

    if ref.get("topic_id"):
        topic = cache.by_id(ref["topic_id"])
        if topic is None:
            row.block(f"topic_id {ref['topic_id']} not found")
            return None
        if str(topic.get("subject_id")) != sid:
            row.block(f"topic_id {ref['topic_id']} does not belong to subject {note['subject']!r}")
            return None
    else:
        macro = [
            r for r in cache.topics_of(sid)
            if r.get("parent_topic_id") is None and _norm(r.get("name")) == _norm(ref["topic_name"])
        ]
        topic, err = _one(macro, "topic", ref["topic_name"])
        if err:
            row.block(err)
            return None
    row.topic = topic.get("name")
    body["topic_ref"]["topic_id"] = str(topic["id"])

    micro = None
    if ref.get("microtopic_id") or ref.get("microtopic_name"):
        micro, err = _resolve_micro(
            cache, sid, topic, ref.get("microtopic_id"), ref.get("microtopic_name"), ""
        )
        if err:
            row.block(err)
            return None
        row.microtopic = micro.get("name")
        body["topic_ref"]["microtopic_id"] = str(micro["id"])

    ok = True
    for i, sec in enumerate(note["sections"]):
        sref = sec.get("topic_ref")
        if not sref:
            continue
        where = f"sections[{sec['key']}]."
        if sref.get("topic_id") and str(sref["topic_id"]) != str(topic["id"]):
            row.block(f"{where}topic_id {sref['topic_id']} is not the card's topic")
            ok = False
            continue
        if sref.get("microtopic_id") or sref.get("microtopic_name"):
            smicro, err = _resolve_micro(
                cache, sid, topic, sref.get("microtopic_id"), sref.get("microtopic_name"), where
            )
            if err:
                row.block(err)
                ok = False
                continue
            body["sections"][i]["topic_ref"]["microtopic_id"] = str(smicro["id"])
    if not ok:
        return None

    row._write = {
        "topic_id": str(topic["id"]),
        "microtopic_id": str(micro["id"]) if micro else None,
    }
    return body


# ── phase 2b: media (reads only) ────────────────────────────────────────────
class _Media:
    """Per-run read cache over the note-media bucket listing. Reads only."""

    def __init__(self, sb: Any) -> None:
        self.sb = sb
        self._folders: dict[str, dict[str, dict] | None] = {}

    def folder(self, path: str) -> dict[str, dict] | None:
        """``{object name: row}`` for one folder; ``None`` when it cannot be read."""
        if path not in self._folders:
            try:
                rows = self.sb.storage.from_(vtn.MEDIA_BUCKET).list(path, {"limit": 1000})
                self._folders[path] = {
                    str(r.get("name")): r for r in (rows or []) if isinstance(r, dict) and r.get("name")
                }
            except Exception:  # noqa: BLE001 - reported as a blocked row
                self._folders[path] = None
        return self._folders[path]


def _object_size(row: dict) -> int | None:
    meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
    try:
        return int(meta.get("size"))
    except (TypeError, ValueError):
        return None


def check_media(media: _Media, note: dict, row: PlanRow) -> None:
    """Block ``row`` unless both renditions of every image block are in storage."""
    for block in vtn.image_blocks(note):
        asset = block["asset"]
        for path, limit in (
            (asset, vtn.IMAGE_FULL_MAX_BYTES),
            (vtn.image_thumb_path(asset), vtn.IMAGE_THUMB_MAX_BYTES),
        ):
            folder, _, name = path.rpartition("/")
            listing = media.folder(folder)
            if listing is None:
                row.block(f"image {block['key']!r}: storage could not be read for {path}")
                continue
            obj = listing.get(name)
            if obj is None:
                row.block(f"image {block['key']!r}: {path} not found in bucket {vtn.MEDIA_BUCKET!r}")
                continue
            size = _object_size(obj)
            if size is not None and size > limit:
                row.block(f"image {block['key']!r}: {path} is {size} bytes; limit {limit}")


# ── phase 3: plan ───────────────────────────────────────────────────────────
def build_plan(
    sb: Any, notes: list[tuple[str, dict, vtn.Report]], today: dt.date | None = None
) -> list[PlanRow]:
    cache = _Topics(sb)
    media = _Media(sb)
    codes = [n["card_code"] for _p, n, _r in notes]
    existing: dict[str, dict] = {}
    if codes:
        for r in _rows(
            sb.table(CARDS)
            .select("id,card_code,content_type,reviewer_status,is_active,name,topic_id,microtopic_id,body,body_schema")
            .in_("card_code", codes)
            .execute()
        ):
            existing[r["card_code"]] = r

    plan: list[PlanRow] = []
    for path, note, rep in notes:
        row = PlanRow(
            card_code=note["card_code"],
            path=path,
            words=rep.info.get("words"),
            est_minutes=note.get("est_minutes") or rep.info.get("est_minutes_computed"),
        )
        plan.append(row)
        body = resolve(cache, note, row)
        check_media(media, note, row)

        # Stored body is re-validated so a resolved id can never smuggle in an
        # invalid envelope.
        if body is not None:
            stored_rep = vtn.validate_note(body, path, today=today)
            if not stored_rep.ok:
                row.block("resolved body fails validation: " + "; ".join(stored_rep.errors))
                body = None

        current = existing.get(note["card_code"])
        if current is not None:
            row.card_id = current.get("id")
            if current.get("content_type") != CONTENT_TYPE:
                row.block(
                    f"card_code already belongs to content_type {current.get('content_type')!r}"
                )
            else:
                if current.get("is_active"):
                    row.block("existing card is active; deactivate it before updating")
                if current.get("reviewer_status") not in UPDATABLE_STATUSES:
                    row.block(
                        f"existing card reviewer_status is {current.get('reviewer_status')!r}; "
                        f"only {', '.join(UPDATABLE_STATUSES)} may be updated"
                    )
                prev = current.get("body") if isinstance(current.get("body"), dict) else {}
                prev_rep = vtn.validate_note(note, path, today=today, previous=prev)
                for e in prev_rep.errors:
                    if e.startswith("--previous:"):
                        row.block(e.replace("--previous:", "against stored body:", 1))

        if row.reasons or body is None:
            row.action = "blocked"
            row._write = None
            continue

        fields = {
            "name": note["title"],
            "topic_id": row._write["topic_id"],
            "microtopic_id": row._write["microtopic_id"],
            "body": body,
            "body_schema": BODY_SCHEMA,
        }
        if current is None:
            row.action = "insert"
            row._write = {
                "card_code": note["card_code"],
                "content_type": CONTENT_TYPE,
                "card_subtype": CARD_SUBTYPE,
                **fields,
                "reviewer_status": "pending",
                "is_active": False,  # D7: the DB default is TRUE; never rely on it.
            }
        elif all(current.get(k) == v for k, v in fields.items()):
            row.action = "unchanged"
            row._write = None
        else:
            row.action = "update"
            row._write = fields
            prev_keys = {
                s.get("key") for s in (current.get("body") or {}).get("sections", []) if isinstance(s, dict)
            } if isinstance(current.get("body"), dict) else set()
            row.renames = {
                old: sec["key"]
                for sec in note["sections"]
                for old in sec.get("replaces", [])
                if old in prev_keys
            }
    return plan


# ── phase 4: write ──────────────────────────────────────────────────────────
def write_plan(sb: Any, plan: list[PlanRow]) -> list[str]:
    """Apply a clean plan. Returns error strings (empty on success)."""
    if any(r.action == "blocked" for r in plan):
        raise LoadError("refusing to write: the plan has blocked rows")
    errors: list[str] = []
    for r in plan:
        if r.action == "insert":
            res = sb.table(CARDS).insert(r._write).execute()
            got = _rows(res)
            if not got:
                errors.append(f"{r.card_code}: insert returned no row")
            else:
                r.card_id = got[0].get("id")
        elif r.action == "update" and r.renames:
            # N1: links are rekeyed and the body written in one transaction. The
            # RPC re-checks the same guards under the row lock.
            try:
                sb.rpc(REKEY_RPC, {
                    "p_card_id": r.card_id,
                    "p_name": r._write["name"],
                    "p_topic_id": r._write["topic_id"],
                    "p_microtopic_id": r._write["microtopic_id"],
                    "p_body": r._write["body"],
                    "p_renames": r.renames,
                }).execute()
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{r.card_code}: {REKEY_RPC} failed: {exc}")
        elif r.action == "update":
            # Guarded update: the row must still be an inactive, updatable
            # topic_note when the write lands.
            res = (
                sb.table(CARDS)
                .update(r._write)
                .eq("id", r.card_id)
                .eq("content_type", CONTENT_TYPE)
                .eq("is_active", False)
                .in_("reviewer_status", list(UPDATABLE_STATUSES))
                .execute()
            )
            if not _rows(res):
                errors.append(f"{r.card_code}: update matched no row (card changed since plan)")
    return errors


# ── reporting ───────────────────────────────────────────────────────────────
def format_plan(plan: list[PlanRow]) -> str:
    cols = ("card_code", "action", "subject", "topic", "microtopic", "words", "est_minutes")
    rows = [[str(getattr(r, c) if getattr(r, c) is not None else "-") for c in cols] for r in plan]
    widths = [max(len(c), *(len(x[i]) for x in rows)) if rows else len(c) for i, c in enumerate(cols)]
    line = lambda vals: "  ".join(v.ljust(w) for v, w in zip(vals, widths))  # noqa: E731
    out = [line(cols), line(["-" * w for w in widths])]
    for r, vals in zip(plan, rows):
        out.append(line(vals))
        for reason in r.reasons:
            out.append(f"    blocked: {reason}")
    return "\n".join(out)


def write_report(plan: list[PlanRow], live: bool, now: dt.datetime | None = None) -> Path:
    now = now or dt.datetime.now(dt.timezone.utc)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORT_DIR / f"load_topic_notes_{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    path.write_text(
        json.dumps(
            {"generated_at": now.isoformat(), "live": live, "plan": [r.public() for r in plan]},
            indent=2, ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


# ── entry point ─────────────────────────────────────────────────────────────
def _admin_client() -> Any:
    try:
        from app.db.supabase_client import get_supabase_admin

        return get_supabase_admin()
    except Exception as exc:  # noqa: BLE001
        raise LoadError(
            f"no Supabase admin client: {exc}\n"
            "set NEXT_PUBLIC_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY"
        ) from exc


def run(args: argparse.Namespace, supabase: Any = None) -> int:
    today = dt.date.fromisoformat(args.today) if args.today else None
    live = bool(args.live)
    print(f"=== load_topic_notes — {'LIVE' if live else 'DRY RUN'} ===")

    notes, failed = validate_inputs(args.inputs, today=today)
    if failed:
        for r in failed:
            print(f"[FAIL] {r.path}")
            for e in r.errors:
                print(f"  ERROR   {e}")
        print(f"\n{len(failed)} file(s) failed validation. Nothing was read from or written to the database.")
        return 1
    if not notes:
        print("no ccp.topic_note/v1 files found", file=sys.stderr)
        return 2

    sb = supabase if supabase is not None else _admin_client()
    plan = build_plan(sb, notes, today=today)
    print(format_plan(plan))
    if args.json:
        print(f"\nplan report: {write_report(plan, live)}")

    blocked = [r for r in plan if r.action == "blocked"]
    if blocked:
        print(f"\n{len(blocked)} blocked row(s). Nothing was written.")
        return 1
    if not live:
        print("\nDRY RUN — nothing was written. Re-run with --live to write.")
        return 0

    errors = write_plan(sb, plan)
    for e in errors:
        print(f"  ERROR   {e}")
    counts = {a: sum(1 for r in plan if r.action == a) for a in ("insert", "update", "unchanged")}
    print(f"\nLIVE — inserted {counts['insert']}, updated {counts['update']}, unchanged {counts['unchanged']}."
          " Cards are inactive and pending review; activation is a separate Content Studio step.")
    return 1 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Load ccp.topic_note/v1 notes into content_cards. Dry run by default.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("inputs", nargs="+", help="note files or directories (*.json)")
    p.add_argument("--live", action="store_true", help="write (default: dry run, reads only)")
    p.add_argument("--json", action="store_true",
                   help="also write the plan to workbench/reports/load_topic_notes_<UTC>.json")
    p.add_argument("--today", help="override today's date (YYYY-MM-DD) for staleness checks")
    return p


def main(argv: list[str] | None = None, supabase: Any = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args, supabase=supabase)
    except LoadError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
