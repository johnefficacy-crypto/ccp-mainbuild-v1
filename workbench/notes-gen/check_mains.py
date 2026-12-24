"""Depth and visual checks for UPSC Mains notes (AUTHORING-GUIDE 9.2, 9.3, 9.8).

    python workbench/notes-gen/check_mains.py workbench/drafts/notes/<folder>

Reads <folder>/notes/*.json and <folder>/visuals.csv (optional). Exit code 1 on any error.
"""
import csv, json, pathlib, re, sys

REQUIRED = ["core", "dimensions", "value-adds", "issues", "way-forward", "answer", "how-asked"]
MAX_SVG_CHARS, MAX_SVG_LABELS, MAX_PARA_WORDS = 15000, 12, 60
WORDS_MIN, WORDS_MAX = 700, 1000
GEO_TOPICS = ("Geography (World Physical Geography)", "Physical Geography of India, Human Geography, and Economic Geography")


def leaves(blocks):
    for b in blocks:
        if b.get("type") == "subsection":
            yield from leaves(b.get("blocks", []))
        else:
            yield b


def texts(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            if k not in ("svg", "key", "type", "section_key", "source_url", "as_of", "revised_at", "stale_by",
                         "asset", "credit", "licence", "kind"):
                yield from texts(v)
    elif isinstance(o, list):
        for v in o:
            yield from texts(v)


def rows(blocks, kind):
    n = 0
    for b in blocks:
        if b["type"] == kind:
            n += len(b.get("rows") or b.get("items") or b.get("steps") or [])
    return n


def check(note, requests):
    errs, code = [], note["card_code"]
    gs4 = note["subject"].endswith("gs4")
    case = gs4 and "case stud" in (note["topic_ref"].get("microtopic_name", "") + note["topic_ref"]["topic_name"]).lower()
    sec = {s["key"]: list(leaves(s["blocks"])) for s in note["sections"]}
    allb = [b for bl in sec.values() for b in bl]

    if not 6 <= len(note["remember"]) <= 8:
        errs.append(f"remember has {len(note['remember'])} items; need 6-8")
    if "how-asked" not in sec or rows(sec.get("how-asked", []), "mcq_angles") != 5:
        errs.append("how-asked needs one mcq_angles block with exactly 5 framings")
    we = [b for b in allb if b["type"] == "worked_example"]
    if len(we) != 1:
        errs.append(f"{len(we)} worked_example blocks; need exactly 1 (the answer skeleton or the case)")
    elif len(we[0]["steps"]) < (4 if gs4 else 5):
        errs.append("answer skeleton too thin: intro, 3-4 body heads, conclusion (case study: stakeholders, issues, options, course)")

    if gs4:
        if not case and not any(b["type"] == "key_terms" for b in allb):
            errs.append("GS4 theory note needs a key_terms block of definitions")
    else:
        missing = [k for k in REQUIRED if k not in sec]
        if missing:
            errs.append("missing sections: " + ", ".join(missing))
        if rows(sec.get("dimensions", []), "table") < 5:
            errs.append("dimensions: table with at least 5 rows")
        if rows(sec.get("value-adds", []), "table") < 8:
            errs.append("value-adds: table with at least 8 rows")
        if rows(sec.get("issues", []), "bullets") < 5:
            errs.append("issues: at least 5 bullets")
        if rows(sec.get("way-forward", []), "bullets") < 5:
            errs.append("way-forward: at least 5 bullets")

    for b in allb:
        if b["type"] == "paragraph" and len(b["text"].split()) > MAX_PARA_WORDS:
            errs.append(f"paragraph over {MAX_PARA_WORDS} words: \"{b['text'][:50]}...\"")
    words = sum(len(t.split()) for t in texts([note["one_line"], note["remember"], note["sections"]]))
    if not WORDS_MIN <= words <= WORDS_MAX:
        errs.append(f"{words} words; keep to {WORDS_MIN}-{WORDS_MAX}")

    svgs = [b for b in allb if b["type"] == "svg_figure"]
    allowed = 3 if note["topic_ref"]["topic_name"] in GEO_TOPICS else 2
    images = [b for b in allb if b["type"] == "image"]
    # A request that has been fulfilled is an image block; it is counted once.
    open_requests = max(0, requests - len(images))
    if len(svgs) + len(images) + open_requests > allowed:
        errs.append(f"{len(svgs)} drawn + {len(images)} image + {open_requests} requested visuals; allowance is {allowed}")
    first = note["sections"][0]["blocks"][0] if note["sections"][0]["blocks"] else {}
    if first.get("type") in ("svg_figure", "image"):
        errs.append("a visual must not open the note")
    for b in svgs:
        if len(b["svg"]) > MAX_SVG_CHARS:
            errs.append(f"svg {b['key']}: {len(b['svg'])} chars; limit {MAX_SVG_CHARS}")
        if len(re.findall(r"<text\b", b["svg"])) > MAX_SVG_LABELS:
            errs.append(f"svg {b['key']}: more than {MAX_SVG_LABELS} labels")
        if not b.get("caption"):
            errs.append(f"svg {b['key']}: caption required (what to notice)")
        if not re.search(r"viewBox=", b["svg"]):
            errs.append(f"svg {b['key']}: viewBox required so it scales")
    return [f"{code}: {e}" for e in errs]


def main(folder):
    folder = pathlib.Path(folder)
    req = {}
    vis = folder / "visuals.csv"
    if vis.exists():
        for r in csv.DictReader(open(vis, encoding="utf-8")):
            req[r["card_code"]] = req.get(r["card_code"], 0) + 1
            if r["kind"] not in ("photo", "map") or not r["shows"] or not r["caption"] or not r["suggested_source"]:
                print(f"visuals.csv: incomplete row for {r['card_code']}")
                return 1
    files = sorted((folder / "notes").glob("*.json"))
    errs = []
    for f in files:
        errs += check(json.loads(f.read_text(encoding="utf-8")), req.get(f.stem, 0))
    for e in errs:
        print(e)
    print(f"{len(files)} note(s), {len(errs)} depth/visual error(s), {sum(req.values())} visual request(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
