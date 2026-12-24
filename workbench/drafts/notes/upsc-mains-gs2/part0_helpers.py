import pathlib
"""UPSC Mains GS2 notes: shared helpers (no notes here).

N(...) turns compact pipe- and colon-delimited text into the fixed Mains sections of guide 9.2.
REG collects what REVIEW.md needs (overlaps, contested units, figures)."""
import json
from notes_lib import *

SUBJECT = "upsc-cse-mains-gs2"
TOPICS = ["Indian Constitution", "Union and State Executive, Legislature and Judiciary",
          "Governance, Government Policies and Development Processes",
          "Social Justice: Welfare, Health, Education and Poverty", "International Relations"]
TAG = dict(zip(["con", "inst", "gov", "sj", "ir"], TOPICS))
ID = {(r["topic_name"], r["microtopic_name"]): unit_id(r) for r in units(SUBJECT, topics=TOPICS)}
NOTES_DIR = REPO / "workbench" / "drafts" / "notes"
REG = {"overlap": [], "contested": [], "figs": [], "defect": []}
CONST = "Constitution of India"
STALE = "2027-06-01"


RECHECKED = set((pathlib.Path(__file__).resolve().parent / 'verified-2026-12-25.txt').read_text().split())


def _lines(s):
    return [ln.strip() for ln in s.strip().split("\n") if ln.strip()]


def _rows(s, n):
    out = []
    for ln in _lines(s):
        cells = [c.strip() for c in ln.split(" | ")]
        assert len(cells) == n, f"expected {n} cells: {ln}"
        out.append(cells)
    return out


def _bul(s):
    items = []
    for ln in _lines(s):
        assert ": " in ln, f"bullet needs 'Label: text': {ln}"
        label, text = ln.split(": ", 1)
        items.append((label, text))
    return B(*items)


def _pre_title(code):
    for d in ("upsc-prelims-polity", "upsc-prelims-sci-ir", "upsc-prelims-economy", "upsc-prelims-history", "upsc-prelims-geo-env"):
        f = NOTES_DIR / d / "notes" / f"{code}.json"
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8"))["title"]
    raise KeyError(code)


def flow(key, boxes, alt, caption, loop=None):
    """A row of up to five boxes joined by arrows. boxes: (label, sub). loop: text for a dashed feedback arrow."""
    n, w, gap = len(boxes), 112, 16
    width = 20 + n * w + (n - 1) * gap
    h = 120 if loop else 84
    p = [f'<svg viewBox="0 0 {width} {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{alt}">'
         '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#555"/></marker></defs>']
    for i, (lab, sub) in enumerate(boxes):
        x = 10 + i * (w + gap)
        p.append(f'<rect x="{x}" y="20" width="{w}" height="46" rx="6" fill="#eef3f8" stroke="#555"/>')
        p.append(f'<text x="{x + w // 2}" y="40" font-size="12" text-anchor="middle">{lab}</text>')
        if sub:
            p.append(f'<text x="{x + w // 2}" y="56" font-size="10" text-anchor="middle" fill="#555">{sub}</text>')
        if i < n - 1:
            p.append(f'<line x1="{x + w}" y1="43" x2="{x + w + gap - 2}" y2="43" stroke="#555" marker-end="url(#a)"/>')
    if loop:
        x1, x0 = 10 + (n - 1) * (w + gap) + w // 2, 10 + w // 2
        p.append(f'<path d="M{x1},68 L{x1},96 L{x0},96 L{x0},70" fill="none" stroke="#555" stroke-dasharray="4 3" marker-end="url(#a)"/>')
        p.append(f'<text x="{width // 2}" y="112" font-size="10" text-anchor="middle" fill="#555">{loop}</text>')
    p.append("</svg>")
    return SVG(key, "".join(p), alt, caption)


def stack(key, layers, alt, caption):
    """Up to six stacked layers, top to bottom. layers: (label, sub)."""
    p = [f'<svg viewBox="0 0 420 {20 + 44 * len(layers)}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{alt}">']
    for i, (lab, sub) in enumerate(layers):
        y = 10 + i * 44
        p.append(f'<rect x="10" y="{y}" width="400" height="36" rx="5" fill="#eef3f8" stroke="#555"/>')
        p.append(f'<text x="24" y="{y + 23}" font-size="12">{lab}</text>')
        if sub:
            p.append(f'<text x="398" y="{y + 23}" font-size="10" text-anchor="end" fill="#555">{sub}</text>')
    p.append("</svg>")
    return SVG(key, "".join(p), alt, caption)


def N(tag, slug, unit, title, one_line, src, R, CORE, DIM, VAL, ISS, WF, Q, STEPS, THESIS, ASK,
      FIGS=None, PRE=None, ANGLE=None, CONTESTED=None, SVGB=None, SVG_IN="dimensions", DIMCOLS=None, VALCOLS=None, CP_=None, DEFECT=None):
    code = f"gs2-{tag}-{slug}"
    assert len(code) <= 60, code
    core_lines = _lines(CORE)
    core = []
    if core_lines[0].startswith("¶ "):
        core.append(P(core_lines[0][2:]))
        core_lines = core_lines[1:]
    if PRE:
        codes = PRE if isinstance(PRE, list) else [PRE]
        names = " and ".join(f"'{_pre_title(c)}'" for c in codes)
        core_lines.append(f"Prelims link: Provisions and lists are in the Prelims note{'s' if len(codes) > 1 else ''} {names}; this sheet is for answer writing.")
        for c in codes:
            REG["overlap"].append((code, c, ANGLE or "Issues, debates and answer structure; the Prelims note holds provisions and lists."))
    core.append(_bul("\n".join(core_lines)))
    dims = [T(DIMCOLS or ["Dimension", "Point", "Support"], _rows(DIM, len(DIMCOLS or [1, 2, 3])))]
    vals = [T(VALCOLS or ["Item", "Year", "Use it for"], _rows(VAL, 3))]
    if FIGS:
        items = []
        for k, claim, value, as_of, stale, inst in _rows(FIGS, 6):
            assert len(value) <= 120, f"{code} fig {k}: value {len(value)} chars"
            d = fig(k, claim, value, as_of=as_of, stale_by=stale, inst=inst)
            if code in RECHECKED:
                d['revised_at'] = '2026-12-25T10:00:00+05:30'  # web re-check of the held notes
            items.append(d)
            REG["figs"].append((code, ("**(P)** " if k.startswith("p-") else "") + claim, value, as_of, stale, inst))
        vals.append(FIG(*items))
    if SVGB:
        (dims if SVG_IN == "dimensions" else vals if SVG_IN == "value-adds" else core).append(SVGB)
    if CP_:
        dims.append(CP(*CP_))
    if CONTESTED:
        REG["contested"].append((code, CONTESTED))
    if DEFECT:
        REG["defect"].append((code, DEFECT))
    asks = _lines(ASK)
    assert len(asks) == 5, f"{code}: {len(asks)} framings"
    secs = [S("core", "Core", *core), S("dimensions", "Dimensions", *dims), S("value-adds", "Value-adds for answers", *vals),
            S("issues", "Issues and challenges", _bul(ISS)), S("way-forward", "Measures and way forward", _bul(WF)),
            S("answer", "Answer skeleton", WE(Q, _lines(STEPS), THESIS)), S("how-asked", "How it is asked", MCQ(*asks))]
    return note(code, title, ID[(TAG[tag], unit)], one_line, src, [tuple(r) for r in _rows(R, 4)], secs)


def build():
    return []
