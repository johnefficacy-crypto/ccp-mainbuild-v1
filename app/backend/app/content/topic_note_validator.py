"""Validate ccp.topic_note/v1 notes — the single implementation (NOTES-1, Q1).

Canonical home of the topic-note validator. The structural schema lives
beside this module at ``schemas/topic_note.v1.json`` (the only copy in the
repository) so it ships with the backend deploy. ``scripts/validate_topic_note.py``
at the repo root is a thin CLI over :func:`main`; the loader
(``scripts/load_topic_notes.py``) calls :func:`validate_note` directly.

Pure: no Supabase, no network.

Structural rules come from schemas/topic_note.v1.json.
Semantic rules (locked decisions N1, N2, N4-b, N4-c, N4-f) are enforced here:

  * section keys unique; remember keys unique; figure/svg keys unique (N1, N2)
  * remember.section_key resolves to a section (N2)
  * replaces[] never names a live key, and no key is replaced twice (N1)
  * --previous: every removed section key must be declared in replaces[] (N1 immutability)
  * word caps on gist / recall / confusion fields
  * note length: <700 words warn (thin), >4000 warn (split), >7000 error
  * est_minutes within 25% (or 2 min) of words/150; computed if absent
  * figures: as_of <= stale_by, revised_at >= as_of; stale_by in the past -> warn "re-check"
  * table rows match column count
  * svg_figure: strict element/attribute allowlist, viewBox required, no scripts/links/events
  * image (NOTES-IMG-1): ``asset`` is exactly ``notes/<card_code>/<key>.webp`` — a path in
    the private ``topic-note-media`` bucket, never a URL; its key shares the figure/svg
    key space. Whether the object exists is the loader's check, not this module's
  * --mcqs: metadata.source_note.{card_code, section_key} resolves (N4-c);
    mcq_angles.question_refs resolve to an MCQ external_id (warning)
  * provenance ai_drafted -> warning (never publishes)

Usage:
  python scripts/validate_topic_note.py NOTE_OR_DIR [...] [--previous OLD.json]
                                         [--mcqs MCQS.json] [--today YYYY-MM-DD] [--json]
Exit code 0 = no errors (warnings allowed), 1 = errors, 2 = usage / unreadable input.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from jsonschema import Draft202012Validator

SCHEMA_ID = "ccp.topic_note/v1"
SCHEMA_PATH = Path(__file__).resolve().parent / "schemas" / "topic_note.v1.json"

WORDS_PER_MINUTE = 150
THIN_WORDS = 700
SPLIT_WORDS = 4000
MAX_WORDS = 7000

WORD_CAPS = {
    "one_line": 35,
    "remember.prompt": 25,
    "remember.answer": 40,
    "confusion.definition": 25,
    "confusion.difference": 20,
}

SVG_NS = "{http://www.w3.org/2000/svg}"
SVG_TAGS = {
    "svg", "g", "path", "line", "polyline", "polygon", "rect", "circle", "ellipse",
    "text", "tspan", "title", "desc", "defs", "marker",
}
SVG_ATTRS = {
    "xmlns", "viewbox", "width", "height", "x", "y", "x1", "y1", "x2", "y2", "cx", "cy",
    "r", "rx", "ry", "d", "points", "fill", "stroke", "stroke-width", "stroke-dasharray",
    "stroke-linecap", "stroke-linejoin", "opacity", "fill-opacity", "stroke-opacity",
    "transform", "font-size", "font-weight", "text-anchor", "dominant-baseline", "dx", "dy",
    "id", "class", "marker-end", "marker-start", "markerwidth", "markerheight", "refx",
    "refy", "orient", "role", "aria-label", "preserveaspectratio",
}
# NOTES-IMG-1: raster images of a note live in one private bucket, written only
# by the service role. An ``image`` block names the full rendition; the
# thumbnail is its sibling. Limits are what ``prepare_media.py`` produces and
# what the loader re-checks against storage.
MEDIA_BUCKET = "topic-note-media"
IMAGE_FULL_MAX_BYTES = 300 * 1024
IMAGE_THUMB_MAX_BYTES = 60 * 1024
IMAGE_FULL_MAX_WIDTH = 1280
IMAGE_THUMB_MAX_WIDTH = 480


def image_asset_path(card_code: str, key: str) -> str:
    """Storage path of an image block's full rendition."""
    return f"notes/{card_code}/{key}.webp"


def image_thumb_path(asset: str) -> str:
    """Storage path of the thumbnail beside a full rendition."""
    return asset[: -len(".webp")] + ".thumb.webp"


WORD_RE = re.compile(r"[A-Za-z0-9₹%$]+(?:[.,'’\-][A-Za-z0-9]+)*")


@dataclass
class Report:
    path: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    info: dict[str, Any] = field(default_factory=dict)

    def err(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


def word_count(text: str) -> int:
    return len(WORD_RE.findall(text or ""))


def load_schema() -> dict:
    with SCHEMA_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


_VALIDATOR: Draft202012Validator | None = None


def _validator() -> Draft202012Validator:
    global _VALIDATOR
    if _VALIDATOR is None:
        schema = load_schema()
        Draft202012Validator.check_schema(schema)
        _VALIDATOR = Draft202012Validator(schema)
    return _VALIDATOR


def _iter_blocks(blocks: Iterable[dict]) -> Iterable[dict]:
    for block in blocks or []:
        yield block
        if block.get("type") == "subsection":
            yield from _iter_blocks(block.get("blocks", []))


def _block_texts(block: dict) -> Iterable[str]:
    t = block.get("type")
    if t == "paragraph":
        yield block.get("text", "")
    elif t == "bullets":
        for it in block.get("items", []):
            yield it.get("label", "")
            yield it.get("text", "")
    elif t == "key_terms":
        for it in block.get("items", []):
            yield it.get("term", "")
            yield it.get("definition", "")
    elif t == "table":
        yield block.get("caption", "")
        yield from block.get("columns", [])
        for row in block.get("rows", []):
            yield from row
    elif t == "formula":
        yield block.get("label", "")
        for w in block.get("where", []):
            yield w.get("symbol", "")
            yield w.get("meaning", "")
    elif t == "worked_example":
        yield block.get("prompt", "")
        yield from block.get("steps", [])
        yield block.get("answer", "")
    elif t == "mcq_angles":
        for it in block.get("items", []):
            yield it.get("angle", "")
    elif t == "confusion_pair":
        for side in ("a", "b"):
            yield block.get(side, {}).get("term", "")
            yield block.get(side, {}).get("definition", "")
        yield block.get("difference", "")
        yield block.get("test", "")
        yield block.get("common_error", "")
    elif t == "figures":
        for it in block.get("items", []):
            yield it.get("claim", "")
            yield it.get("value", "")
    elif t == "flow":
        yield block.get("caption", "")
        for s in block.get("steps", []):
            yield s.get("label", "")
            yield s.get("detail", "")
    elif t == "faq":
        for it in block.get("items", []):
            yield it.get("q", "")
            yield it.get("a", "")
    elif t in ("svg_figure", "image"):
        yield block.get("caption", "")
    elif t == "subsection":
        yield block.get("title", "")


def note_word_count(note: dict) -> int:
    total = word_count(note.get("one_line", ""))
    for r in note.get("remember", []):
        total += word_count(r.get("prompt", "")) + word_count(r.get("answer", ""))
    for s in note.get("sections", []):
        total += word_count(s.get("title", ""))
        for b in _iter_blocks(s.get("blocks", [])):
            total += sum(word_count(x) for x in _block_texts(b))
    return total


def _parse_date(value: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(value[:10])
    except (TypeError, ValueError):
        return None


def check_svg(svg: str, where: str, rep: Report) -> None:
    lowered = svg.lower()
    for bad in ("<script", "javascript:", "<foreignobject", "<image", "<!entity", "<!doctype"):
        if bad in lowered:
            rep.err(f"{where}: svg contains forbidden token {bad!r}")
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        rep.err(f"{where}: svg is not well-formed XML ({exc})")
        return
    if root.tag.replace(SVG_NS, "") != "svg":
        rep.err(f"{where}: svg root element must be <svg>")
    if not any(k.lower() == "viewbox" for k in root.attrib):
        rep.err(f"{where}: svg root needs a viewBox")
    for el in root.iter():
        tag = el.tag.replace(SVG_NS, "")
        if tag not in SVG_TAGS:
            rep.err(f"{where}: svg element <{tag}> not allowed")
        for attr, val in el.attrib.items():
            name = attr.split("}")[-1].lower()
            if name.startswith("on"):
                rep.err(f"{where}: svg event attribute {name!r} not allowed")
            elif name in ("href", "src", "style"):
                rep.err(f"{where}: svg attribute {name!r} not allowed")
            elif name not in SVG_ATTRS:
                rep.err(f"{where}: svg attribute {name!r} not allowed on <{tag}>")
            elif "url(" in val.lower() and not re.fullmatch(r"url\(#[A-Za-z][\w-]*\)", val.strip()):
                rep.err(f"{where}: svg attribute {name!r} may only reference local ids via url(#id)")


def validate_note(
    note: Any,
    path: str = "<note>",
    today: dt.date | None = None,
    previous: dict | None = None,
) -> Report:
    rep = Report(path=path)
    today = today or dt.date.today()

    if not isinstance(note, dict):
        rep.err("note must be a JSON object")
        return rep

    schema_errors = sorted(_validator().iter_errors(note), key=lambda e: list(e.absolute_path))
    for e in schema_errors:
        loc = "/".join(str(p) for p in e.absolute_path) or "<root>"
        rep.err(f"schema: {loc}: {e.message}")
    if schema_errors:
        return rep  # semantic checks assume structural validity

    # ---- keys (N1, N2) -------------------------------------------------
    section_keys: list[str] = [s["key"] for s in note["sections"]]
    dup = {k for k in section_keys if section_keys.count(k) > 1}
    for k in sorted(dup):
        rep.err(f"sections: duplicate section key {k!r}")
    section_set = set(section_keys)

    rem_keys = [r["key"] for r in note["remember"]]
    for k in sorted({k for k in rem_keys if rem_keys.count(k) > 1}):
        rep.err(f"remember: duplicate key {k!r}")
    for i, r in enumerate(note["remember"]):
        sk = r.get("section_key")
        if sk and sk not in section_set:
            rep.err(f"remember[{i}] ({r['key']}): section_key {sk!r} does not match any section")

    replaced: dict[str, str] = {}
    for s in note["sections"]:
        for old in s.get("replaces", []):
            if old in section_set:
                rep.err(f"sections[{s['key']}].replaces: {old!r} is still a live section key")
            if old in replaced:
                rep.err(f"sections[{s['key']}].replaces: {old!r} already replaced by {replaced[old]!r}")
            replaced[old] = s["key"]

    asset_keys: list[str] = []
    for s in note["sections"]:
        for b in _iter_blocks(s["blocks"]):
            if b["type"] == "figures":
                asset_keys.extend(f["key"] for f in b["items"])
            elif b["type"] in ("svg_figure", "image"):
                asset_keys.append(b["key"])
    for k in sorted({k for k in asset_keys if asset_keys.count(k) > 1}):
        rep.err(f"figures/svg/image: duplicate key {k!r}")

    # ---- immutability against previous version (N1) -------------------
    if previous is not None:
        if previous.get("card_code") != note["card_code"]:
            rep.err(
                f"--previous: card_code changed {previous.get('card_code')!r} -> {note['card_code']!r}"
            )
        old_keys = {s.get("key") for s in previous.get("sections", []) if isinstance(s, dict)}
        for k in sorted(old_keys - section_set):
            if k not in replaced:
                rep.err(
                    f"--previous: section key {k!r} was removed without a replaces[] declaration"
                )
        old_rem = {r.get("key") for r in previous.get("remember", []) if isinstance(r, dict)}
        removed_rem = sorted(old_rem - set(rem_keys))
        if removed_rem:
            rep.warn(
                f"--previous: remember keys removed {removed_rem}; scheduled recall items for them will be cancelled"
            )

    # ---- word caps -----------------------------------------------------
    def cap(label: str, text: str, where: str) -> None:
        n = word_count(text)
        if n > WORD_CAPS[label]:
            rep.err(f"{where}: {n} words exceeds cap {WORD_CAPS[label]}")

    cap("one_line", note["one_line"], "one_line")
    for i, r in enumerate(note["remember"]):
        cap("remember.prompt", r["prompt"], f"remember[{i}].prompt")
        cap("remember.answer", r["answer"], f"remember[{i}].answer")

    for s in note["sections"]:
        for b in _iter_blocks(s["blocks"]):
            where = f"sections[{s['key']}].{b['type']}"
            if b["type"] == "confusion_pair":
                cap("confusion.definition", b["a"]["definition"], f"{where}.a.definition")
                cap("confusion.definition", b["b"]["definition"], f"{where}.b.definition")
                cap("confusion.difference", b["difference"], f"{where}.difference")
            elif b["type"] == "table":
                width = len(b["columns"])
                for ri, row in enumerate(b["rows"]):
                    if len(row) != width:
                        rep.err(f"{where}.rows[{ri}]: {len(row)} cells, expected {width}")
            elif b["type"] == "figures":
                for f in b["items"]:
                    fw = f"{where}[{f['key']}]"
                    as_of = _parse_date(f["as_of"])
                    stale_by = _parse_date(f["stale_by"])
                    revised = _parse_date(f["revised_at"])
                    if not (as_of and stale_by and revised):
                        rep.err(f"{fw}: invalid date")
                        continue
                    if stale_by < as_of:
                        rep.err(f"{fw}: stale_by {stale_by} is before as_of {as_of}")
                    if revised < as_of:
                        rep.err(f"{fw}: revised_at {revised} is before as_of {as_of}")
                    if stale_by < today:
                        rep.warn(f"{fw}: stale since {stale_by}; shows 're-check' until revised")
            elif b["type"] == "svg_figure":
                check_svg(b["svg"], f"{where}[{b['key']}]", rep)
            elif b["type"] == "image":
                expected = image_asset_path(note["card_code"], b["key"])
                if b["asset"] != expected:
                    rep.err(f"{where}[{b['key']}]: asset must be {expected!r}, got {b['asset']!r}")

    # ---- length and est_minutes ---------------------------------------
    words = note_word_count(note)
    computed = max(1, math.ceil(words / WORDS_PER_MINUTE))
    rep.info["words"] = words
    rep.info["est_minutes_computed"] = computed
    if words > MAX_WORDS:
        rep.err(f"note is {words} words; max {MAX_WORDS}. Split it")
    elif words > SPLIT_WORDS:
        rep.warn(f"note is {words} words; consider splitting above {SPLIT_WORDS}")
    elif words < THIN_WORDS:
        rep.warn(f"note is {words} words; below {THIN_WORDS} is flagged as too thin")

    given = note.get("est_minutes")
    if given is None:
        rep.warn(f"est_minutes absent; computed {computed}")
    elif abs(given - computed) > max(2, round(computed * 0.25)):
        rep.err(f"est_minutes {given} is outside 25% of computed {computed}")

    if note["provenance"] == "ai_drafted":
        rep.warn("provenance ai_drafted: never publishes until reviewed")

    rep.info["card_code"] = note["card_code"]
    rep.info["image_assets"] = [b["asset"] for b in image_blocks(note)]
    rep.info["section_keys"] = section_keys
    rep.info["mcq_refs"] = sorted(
        {ref for s in note["sections"] for b in _iter_blocks(s["blocks"]) if b["type"] == "mcq_angles"
         for it in b["items"] for ref in it.get("question_refs", [])}
    )
    return rep


def image_blocks(note: dict) -> list[dict]:
    """Every ``image`` block of a note, in document order."""
    return [
        b for s in note.get("sections", []) for b in _iter_blocks(s.get("blocks", []))
        if b.get("type") == "image"
    ]


def validate_mcqs(mcqs: Any, notes: dict[str, dict], path: str = "<mcqs>") -> Report:
    """Check metadata.source_note on authored MCQs (N4-c)."""
    rep = Report(path=path)
    rows = mcqs.get("questions") if isinstance(mcqs, dict) else mcqs
    if not isinstance(rows, list):
        rep.err("mcqs file must be a list or an object with a 'questions' list")
        return rep
    seen: set[str] = set()
    for i, q in enumerate(rows):
        if not isinstance(q, dict):
            rep.err(f"questions[{i}]: not an object")
            continue
        ext = q.get("external_id")
        where = f"questions[{i}] ({ext or 'no external_id'})"
        if not ext:
            rep.err(f"{where}: external_id required")
        elif ext in seen:
            rep.err(f"{where}: duplicate external_id")
        else:
            seen.add(ext)
        sn = (q.get("metadata") or {}).get("source_note")
        if sn is None:
            rep.warn(f"{where}: no metadata.source_note; Fix view will fall back to topic match")
            continue
        if not isinstance(sn, dict) or set(sn) != {"card_code", "section_key"}:
            rep.err(f"{where}: metadata.source_note must be exactly {{card_code, section_key}}")
            continue
        note = notes.get(sn["card_code"])
        if note is None:
            rep.err(f"{where}: source_note.card_code {sn['card_code']!r} not among validated notes")
        elif sn["section_key"] not in {s["key"] for s in note["sections"]}:
            rep.err(f"{where}: section_key {sn['section_key']!r} not in note {sn['card_code']!r}")
    rep.info["external_ids"] = sorted(seen)
    return rep


def _collect(paths: list[str]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        pp = Path(p)
        if pp.is_dir():
            out.extend(sorted(pp.rglob("*.json")))
        else:
            out.append(pp)
    return out


def _load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="validate_topic_note.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("inputs", nargs="+", help="note files or directories (*.json)")
    ap.add_argument("--previous", help="previous version of a single note, for key immutability")
    ap.add_argument("--mcqs", help="authored MCQ file to check source_note links")
    ap.add_argument("--today", help="override today's date (YYYY-MM-DD) for staleness checks")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    today = dt.date.fromisoformat(args.today) if args.today else None
    files = _collect(args.inputs)
    if not files:
        print("no input files", file=sys.stderr)
        return 2
    if args.previous and len(files) != 1:
        print("--previous needs exactly one note input", file=sys.stderr)
        return 2

    previous = _load_json(Path(args.previous)) if args.previous else None
    reports: list[Report] = []
    notes: dict[str, dict] = {}
    for f in files:
        try:
            data = _load_json(f)
        except (OSError, json.JSONDecodeError) as exc:
            r = Report(path=str(f))
            r.err(f"unreadable JSON: {exc}")
            reports.append(r)
            continue
        if isinstance(data, dict) and data.get("schema") != SCHEMA_ID:
            continue  # not a topic note (e.g. subject / exam_lens / mcq files in the same folder)
        r = validate_note(data, str(f), today=today, previous=previous)
        reports.append(r)
        if r.ok:
            if data["card_code"] in notes:
                r.err(f"card_code {data['card_code']!r} duplicated across files")
            notes[data["card_code"]] = data

    if args.mcqs:
        mr = validate_mcqs(_load_json(Path(args.mcqs)), notes, args.mcqs)
        reports.append(mr)
        ext = set(mr.info.get("external_ids", []))
        for r in reports:
            for ref in r.info.get("mcq_refs", []):
                if ref not in ext:
                    r.warn(f"mcq_angles question_ref {ref!r} not found in {args.mcqs}")

    if not reports:
        print("no ccp.topic_note/v1 files found", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps([r.__dict__ for r in reports], indent=2, ensure_ascii=False))
    else:
        for r in reports:
            status = "OK" if r.ok else "FAIL"
            extra = f" words={r.info['words']} est={r.info['est_minutes_computed']}m" if "words" in r.info else ""
            print(f"[{status}] {r.path}{extra}")
            for e in r.errors:
                print(f"  ERROR   {e}")
            for w in r.warnings:
                print(f"  warning {w}")
        n_err = sum(len(r.errors) for r in reports)
        n_warn = sum(len(r.warnings) for r in reports)
        print(f"\n{len(reports)} file(s), {n_err} error(s), {n_warn} warning(s)")
    return 0 if all(r.ok for r in reports) else 1


# Public names for the loader (scripts/load_topic_notes.py), so it shares this
# module's input discovery and JSON reading rather than re-implementing them.
collect_inputs = _collect
load_json = _load_json
