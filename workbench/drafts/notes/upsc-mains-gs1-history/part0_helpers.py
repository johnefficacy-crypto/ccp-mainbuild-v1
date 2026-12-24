"""Shared helpers for the UPSC Mains GS1 history notes (no notes of its own)."""
import json, pathlib
from notes_lib import *

HERE = pathlib.Path(__file__).resolve().parent
TOPICS = ['Ancient India (Pre-history to Post-Mauryan)', 'Medieval India', 'Modern Indian History',
          'Revolt of 1857 and Freedom Struggle', 'Post-Independence Consolidation', 'World History']
UNITS = {unit_id(r)[:8]: r for r in units('upsc-cse-mains-gs1', topics=TOPICS)}
PRE = {}
for _f in (HERE.parent / 'upsc-prelims-history' / 'notes').glob('*.json'):
    _d = json.loads(_f.read_text(encoding='utf-8')); PRE[_d['card_code']] = _d['title']

# Sources (guide 9.9)
N6 = "NCERT Class VI, Our Pasts I"
N7 = "NCERT Class VII, Our Pasts II"
N8 = "NCERT Class VIII, Our Pasts III"
N9 = "NCERT Class IX, India and the Contemporary World I"
N10 = "NCERT Class X, India and the Contemporary World II"
N11W = "NCERT Class XI, Themes in World History"
N11ART = "NCERT Class XI, An Introduction to Indian Art"
N12A = "NCERT Class XII, Themes in Indian History Part I"
N12B = "NCERT Class XII, Themes in Indian History Part II"
N12C = "NCERT Class XII, Themes in Indian History Part III"
N12P = "NCERT Class XII, Politics in India since Independence"
N12W = "NCERT Class XII, Contemporary World Politics"
N11E = "NCERT Class XI, Indian Economic Development"
ASI = "Archaeological Survey of India"


def _split(s, n=None):
    parts = [p.strip() for p in s.split(' | ')]
    assert n is None or len(parts) == n, (n, s)
    return parts


def _bul(items):
    out = []
    for i in items:
        lab, txt = i.split(': ', 1)
        out.append((lab, txt))
    return B(*out)


def M(code, title, uid, one_line, refs, rem, core, dims, va, issues, wf, q, steps, thesis, asked, pre=None, x=None,
      dcols="Phase | Development | Fact to cite", vcols="Item | Year | Use it for"):
    """One Mains revision sheet in the fixed 9.2 shape. Rows and bullets are ' | ' and ': ' delimited strings."""
    r = UNITS[uid]
    x = x or {}
    para, bullets = core
    cb = [P(para), _bul(bullets)]
    if pre:
        cb.append(P(f"Rulers, dates and lists are in the Prelims note \"{PRE[pre]}\"; this sheet holds the arguments."))
    dc = _split(dcols); vc = _split(vcols)
    secs = [
        S("core", "Core", *cb, *x.get('core', [])),
        S("dimensions", "Dimensions", T(dc, [_split(row, len(dc)) for row in dims]), *x.get('dimensions', [])),
        S("value-adds", "Value-adds for answers", T(vc, [_split(row, len(vc)) for row in va]), *x.get('value-adds', [])),
        S("issues", "Issues and challenges", _bul(issues), *x.get('issues', [])),
        S("way-forward", "Measures and way forward", _bul(wf), *x.get('way-forward', [])),
        S("answer", "Answer skeleton", WE(q, steps, thesis)),
        S("how-asked", "How it is asked", MCQ(*asked)),
    ]
    assert len(code) <= 60, code
    return note(code, title, unit_id(r), one_line, refs, [tuple(_split(m, 4)) for m in rem], secs)


_MK = '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#555"/></marker></defs>'


def timeline(key, events, alt, caption):
    """Vertical timeline: events = [(year, label)], at most 12."""
    assert len(events) <= 12
    h = 24 + 26 * len(events)
    s = f'<svg viewBox="0 0 520 {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{alt}"><line x1="104" y1="14" x2="104" y2="{h - 14}" stroke="#555" stroke-width="2"/>'
    for i, (y, lab) in enumerate(events):
        cy = 24 + 26 * i
        s += (f'<circle cx="104" cy="{cy}" r="5" fill="#2f6f9f"/>'
              f'<text x="118" y="{cy + 4}" font-size="12"><tspan x="92" text-anchor="end" font-weight="bold">{y}</tspan><tspan x="118" text-anchor="start">{lab}</tspan></text>')
    return SVG(key, s + '</svg>', alt, caption)


def flow(key, boxes, alt, caption, loop=None):
    """Left-to-right flow of up to five boxes: boxes = [(head, sub)]; loop = text under a dashed return arrow."""
    n = len(boxes); assert n <= 5
    w = 100; gap = 18; W = 20 + n * w + (n - 1) * gap; H = 120 if loop else 92
    s = f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{alt}">' + _MK
    for i, (hd, sub) in enumerate(boxes):
        x0 = 10 + i * (w + gap); cx = x0 + w // 2
        s += (f'<rect x="{x0}" y="26" width="{w}" height="46" rx="6" fill="#eef3f8" stroke="#555"/>'
              f'<text x="{cx}" y="46" font-size="11" text-anchor="middle" font-weight="bold">{hd}</text>'
              f'<text x="{cx}" y="62" font-size="10" text-anchor="middle" fill="#555">{sub}</text>')
        if i < n - 1:
            s += f'<line x1="{x0 + w}" y1="49" x2="{x0 + w + gap - 2}" y2="49" stroke="#555" marker-end="url(#a)"/>'
    if loop:
        xa = 10 + (n - 1) * (w + gap) + w // 2
        s += (f'<path d="M{xa},74 L{xa},98 L60,98 L60,76" fill="none" stroke="#555" stroke-dasharray="4 3" marker-end="url(#a)"/>'
              f'<text x="{W // 2}" y="113" font-size="10" text-anchor="middle" fill="#555">{loop}</text>')
    return SVG(key, s + '</svg>', alt, caption)


def build():
    return []
