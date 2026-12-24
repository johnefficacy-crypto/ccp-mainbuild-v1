"""Shared helpers for the GS1 culture and society parts. Holds no notes (build() returns [])."""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
from notes_lib import *

TOPICS = ['Indian Culture', 'Indian Society']
U = {r['microtopic_name']: unit_id(r) for r in units('upsc-cse-mains-gs1', topics=TOPICS)}
ASI = 'Archaeological Survey of India'
NM = 'National Museum, New Delhi'
ICP = 'Indian Culture portal, Ministry of Culture'
STALE = '2027-06-15'   # six months from the drafting date


def _sp(s, n):
    p = [x.strip() for x in s.split(' | ')]
    assert len(p) == n, (n, s)
    return p


def _bl(items):
    out = []
    for i in items:
        a, b = i.split(': ', 1)
        out.append((a, b))
    return B(*out)


def F(key, claim, value, as_of, inst, stale=STALE):
    return fig(key, claim, value, as_of=as_of, stale_by=stale, inst=inst)


def mk(code, title, unit, one, src, rem, core, dims, vals, issues, wf, q, steps, thesis, asked,
       para=None, link=None, dcols='Dimension | Point | Support', extra=None, vis=()):
    """One Mains note in the fixed 9.2 shape. Tables and bullets are given as ' | ' and ': ' separated strings."""
    assert len(code) <= 60, code
    assert len(one.split()) <= 35, (code, len(one.split()))
    extra = extra or {}
    cb = [P(para)] if para else []
    core = list(core) + ([f"Related note: {link}"] if link else [])
    cb.append(_bl(core))
    cols = _sp(dcols, dcols.count(' | ') + 1)
    secs = [
        S('core', 'Core', *cb, *extra.get('core', [])),
        S('dimensions', 'Dimensions', T(cols, [_sp(r, len(cols)) for r in dims]), *extra.get('dimensions', [])),
        S('value-adds', 'Value-adds for answers', T(['Item', 'Year', 'Use it for'], [_sp(r, 3) for r in vals]), *extra.get('value-adds', [])),
        S('issues', 'Issues and challenges', _bl(issues), *extra.get('issues', [])),
        S('way-forward', 'Measures and way forward', _bl(wf), *extra.get('way-forward', [])),
        S('answer', 'Answer skeleton', WE(q, steps, thesis)),
        S('how-asked', 'How it is asked', MCQ(*asked)),
    ]
    assert len(asked) == 5, code
    for v in vis:
        visual(code, *v)
    return note(code, title, U[unit], one, src, [tuple(_sp(r, 4)) for r in rem], secs)


# ---- drawn figures -------------------------------------------------------
_HEAD = '<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{a}">'
_MARK = '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#555"/></marker></defs>'


def flow(key, boxes, alt, caption, foot=None):
    """A row of up to five boxes joined by arrows; boxes = [(head, sub)], foot = one grey line underneath."""
    n = len(boxes); bw = 118; gap = 16; w = n * bw + (n - 1) * gap + 20
    s = _HEAD.format(w=w, h=104 if foot else 84, a=alt[:60]) + _MARK
    for i, (h, sub) in enumerate(boxes):
        x = 10 + i * (bw + gap)
        s += f'<rect x="{x}" y="20" width="{bw}" height="46" rx="6" fill="#eef3f8" stroke="#555"/>'
        s += f'<text x="{x + bw // 2}" y="40" font-size="12" text-anchor="middle">{h}</text>'
        s += f'<text x="{x + bw // 2}" y="56" font-size="10" text-anchor="middle" fill="#555">{sub}</text>'
        if i < n - 1:
            s += f'<line x1="{x + bw}" y1="43" x2="{x + bw + gap - 2}" y2="43" stroke="#555" marker-end="url(#a)"/>'
    if foot:
        s += f'<text x="{w // 2}" y="92" font-size="11" text-anchor="middle" fill="#555">{foot}</text>'
    return SVG(key, s + '</svg>', alt, caption)


def timeline(key, points, alt, caption):
    """A horizontal timeline of up to six points; points = [(date, label)]."""
    n = len(points); step = 104; w = 40 + step * n
    s = _HEAD.format(w=w, h=96, a=alt[:60])
    s += f'<line x1="20" y1="48" x2="{w - 20}" y2="48" stroke="#555" stroke-width="2"/>'
    for i, (d, lab) in enumerate(points):
        x = 20 + step // 2 + i * step
        s += f'<circle cx="{x}" cy="48" r="5" fill="#2f6f9f"/>'
        s += f'<text x="{x}" y="32" font-size="12" text-anchor="middle" font-weight="bold">{d}</text>'
        s += f'<text x="{x}" y="70" font-size="10" text-anchor="middle" fill="#555">{lab}</text>'
    return SVG(key, s + '</svg>', alt, caption)


def build():
    return []
