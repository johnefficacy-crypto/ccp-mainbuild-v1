"""MAINS-GS1-GEO: shared helpers for the part files (compact note builder, small SVG drawing kit).
Imported by part1..part5; build() returns no notes."""
from notes_lib import *

P11 = "NCERT Class XI, Fundamentals of Physical Geography"
I11 = "NCERT Class XI, India: Physical Environment"
H12 = "NCERT Class XII, Fundamentals of Human Geography"
E12 = "NCERT Class XII, India: People and Economy"
SOON = "2027-06-20"   # stale_by for anything that may have moved after drafting
TOPICS = ["Geography (World Physical Geography)", "Physical Geography of India, Human Geography, and Economic Geography"]
IDS = {unit_id(r)[:8]: unit_id(r) for r in units('upsc-cse-mains-gs1', topics=TOPICS)}
OVERLAPS, CONTESTED = [], []


def build():
    return []


def F(key, claim, value, as_of, inst, stale=SOON):
    return fig(key, claim, value, as_of=as_of, stale_by=stale, inst=inst)


def _lines(s):
    return [ln.strip() for ln in s.strip().split('\n') if ln.strip()]


def rows(s):
    return [[c.strip() for c in ln.split('|')] for ln in _lines(s)]


def lb(s):
    out = []
    for ln in _lines(s):
        a, b = ln.split(': ', 1)
        out.append((a, b))
    return B(*out)


def N(code, title, id8, one, refs, rem, core, dims, va, issues, wf, q, steps, thesis, asked,
      dim_cols="Dimension | Point | Support", core_p=None, extra=None, pre=None, contested=None):
    """One Mains revision sheet in the fixed 9.2 shape. extra = {section_key: [blocks]} appended to that section.
    pre = (prelims card_code, prelims title, what it holds, angle taken here)."""
    extra = extra or {}
    cb = ([P(core_p)] if core_p else []) + [lb(core)]
    if pre:
        cb.append(P(f"Prelims link: the Prelims note \"{pre[1]}\" holds {pre[2]}; this sheet keeps only what an answer needs."))
        OVERLAPS.append((code, pre[0], pre[3]))
    if contested:
        CONTESTED.append((code, contested))
    dr = rows(dims)
    cols = [c.strip() for c in dim_cols.split('|')]
    assert all(len(r) == len(cols) for r in dr), (code, [r for r in dr if len(r) != len(cols)])
    vr = rows(va)
    assert all(len(r) == 3 for r in vr), (code, [r for r in vr if len(r) != 3])
    secs = [
        S("core", "Core", *cb, *extra.get("core", [])),
        S("dimensions", "Dimensions", T(cols, dr), *extra.get("dimensions", [])),
        S("value-adds", "Value-adds for answers", T(["Item", "Year", "Use it for"], vr), *extra.get("value-adds", [])),
        S("issues", "Issues and challenges", lb(issues), *extra.get("issues", [])),
        S("way-forward", "Measures and way forward", lb(wf), *extra.get("way-forward", [])),
        S("answer", "Answer skeleton", WE(q, _lines(steps), thesis)),
        S("how-asked", "How it is asked", MCQ(*_lines(asked))),
    ]
    rm = [tuple(r) for r in rows(rem)]
    assert all(len(r) == 4 for r in rm), (code, [r for r in rm if len(r) != 4])
    assert len(code) <= 60, code
    return note(code, title, IDS[id8], one, refs, rm, secs)


# ---- small SVG kit: two colours (blue, orange) plus grey ---------------------
BLUE, ORG, GREY, LB, LO, LG = "#2b6cb0", "#c05621", "#555", "#e6eef7", "#fbeadf", "#eeeeee"


class D:
    def __init__(s, w, h, label):
        s.w, s.h, s.label, s.e = w, h, label, []

    def box(s, x, y, w, h, t=None, sub=None, fill=LB, stroke=GREY):
        s.e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}"/>')
        if t:
            s.t(x + w / 2, y + (h / 2 - 2 if sub else h / 2 + 4), t, 12)
        if sub:
            s.t(x + w / 2, y + h / 2 + 13, sub, 10, fill=GREY)
        return s

    def rect(s, x, y, w, h, fill=LG, stroke="none", op=1):
        s.e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" opacity="{op}"/>')
        return s

    def t(s, x, y, txt, size=11, anchor="middle", fill="#222", bold=False):
        fw = ' font-weight="bold"' if bold else ''
        s.e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}"{fw}>{txt}</text>')
        return s

    def arr(s, x1, y1, x2, y2, color=GREY, dash=False, w=1.5):
        m = {GREY: "a", BLUE: "b", ORG: "c"}[color]
        da = ' stroke-dasharray="4 3"' if dash else ''
        s.e.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}"{da} marker-end="url(#{m})"/>')
        return s

    def line(s, x1, y1, x2, y2, color=GREY, dash=False, w=1.5):
        da = ' stroke-dasharray="4 3"' if dash else ''
        s.e.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}"{da}/>')
        return s

    def path(s, d, fill="none", stroke=GREY, w=1.5, dash=False, arrow=None, op=1):
        da = ' stroke-dasharray="4 3"' if dash else ''
        me = f' marker-end="url(#{ {GREY: "a", BLUE: "b", ORG: "c"}[arrow]})"' if arrow else ''
        s.e.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" opacity="{op}"{da}{me}/>')
        return s

    def circ(s, x, y, r, fill=LB, stroke=GREY):
        s.e.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}"/>')
        return s

    def ell(s, x, y, rx, ry, fill="none", stroke=GREY, dash=False):
        da = ' stroke-dasharray="4 3"' if dash else ''
        s.e.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}"{da}/>')
        return s

    def poly(s, pts, fill=LG, stroke=GREY):
        s.e.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}"/>')
        return s

    def svg(s):
        mk = "".join(f'<marker id="{i}" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="{c}"/></marker>'
                     for i, c in (("a", GREY), ("b", BLUE), ("c", ORG)))
        return (f'<svg viewBox="0 0 {s.w} {s.h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{s.label}">'
                f'<defs>{mk}</defs>' + "".join(s.e) + '</svg>')

    def fig(s, key, alt, caption):
        out = s.svg()
        assert out.count('<text') <= 12, (key, out.count('<text'))
        return SVG(key, out, alt, caption)


def chain(key, label, steps, alt, caption, loop=None):
    """A row of boxes joined by arrows; steps = [(title, sub)]; loop = dashed feedback caption."""
    n = len(steps)
    bw = 124 if n <= 4 else 100
    gap = 16
    w = 10 + n * bw + (n - 1) * gap + 10
    d = D(w, 120 if loop else 90, label)
    for i, (a, b) in enumerate(steps):
        x = 10 + i * (bw + gap)
        d.box(x, 24, bw, 46, a, b, fill=LB if i % 2 == 0 else LO)
        if i:
            d.arr(x - gap, 47, x - 2, 47)
    if loop:
        d.path(f"M{w - 10 - bw / 2},72 L{w - 10 - bw / 2},98 L{10 + bw / 2},98 L{10 + bw / 2},74", dash=True, arrow=GREY)
        d.t(w / 2, 114, loop, 10, fill=GREY)
    return d.fig(key, alt, caption)
