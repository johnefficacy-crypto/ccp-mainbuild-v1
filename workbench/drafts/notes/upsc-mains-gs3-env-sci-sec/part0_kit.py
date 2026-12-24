"""UPSC Mains GS3 (environment, S&T, security, disaster) notes: shared builder.
Not a content file: build() returns no notes. The other part files call N()."""
import json, pathlib
from notes_lib import *

HERE = pathlib.Path(__file__).resolve().parent
SUBJECT = 'upsc-cse-mains-gs3'
TOPICS = ['Environment, Ecology and Bio-diversity', 'Science and Technology', 'Internal Security', 'Disaster Management']
SOON = "2027-05-31"          # stale_by for every dated fact: within six months of drafting (guide 9.4)
IDS = {unit_id(r)[:8]: unit_id(r) for r in units(SUBJECT, topics=TOPICS)}
PRE = {}
for _d in ('upsc-prelims-geo-env', 'upsc-prelims-sci-ir'):
    for _f in (HERE.parent / _d / 'notes').glob('*.json'):
        _n = json.loads(_f.read_text(encoding='utf-8'))
        PRE[_n['card_code']] = _n['title'].split(':')[0]
META = []                    # per-note facts for REVIEW.md
FACTS = []                   # (card_code, claim, value, as_of, where to check, carried-from-Prelims?)


def F(key, claim, value, as_of, inst, pre=False):
    """A dated fact. pre=True: value carried from the neighbouring Prelims note, not confirmed by this run."""
    assert len(value) <= 120 and len(inst) <= 120 and len(claim) <= 200, (key, len(value), len(inst))
    d = fig(key, claim, value, as_of=as_of, stale_by=SOON, inst=inst)
    d['_pre'] = pre
    return d


def flow(labels, subs=None, loop=None, w=None):
    """A row of boxes joined by arrows, with an optional dashed return arrow and note."""
    n = len(labels); bw = 104 if n <= 4 else 92; gap = 18; W = w or (20 + n * bw + (n - 1) * gap); H = 118 if loop else 84
    o = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="flow diagram">',
         '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#555"/></marker></defs>']
    for i, lab in enumerate(labels):
        x = 10 + i * (bw + gap)
        o.append(f'<rect x="{x}" y="24" width="{bw}" height="44" rx="6" fill="#eef3f8" stroke="#555"/>')
        if subs:
            o.append(f'<text x="{x + bw // 2}" y="43" font-size="11" text-anchor="middle">{lab}</text>')
            o.append(f'<text x="{x + bw // 2}" y="59" font-size="10" text-anchor="middle" fill="#555">{subs[i]}</text>')
        else:
            o.append(f'<text x="{x + bw // 2}" y="50" font-size="11" text-anchor="middle">{lab}</text>')
        if i < n - 1:
            o.append(f'<line x1="{x + bw}" y1="46" x2="{x + bw + gap - 2}" y2="46" stroke="#555" marker-end="url(#a)"/>')
    if loop:
        x0 = 10 + bw // 2; x1 = 10 + (n - 1) * (bw + gap) + bw // 2
        o.append(f'<path d="M{x1},70 L{x1},94 L{x0},94 L{x0},72" fill="none" stroke="#555" stroke-dasharray="4 3" marker-end="url(#a)"/>')
        o.append(f'<text x="{W // 2}" y="110" font-size="10" text-anchor="middle" fill="#555">{loop}</text>')
    o.append('</svg>')
    return ''.join(o)


def N(code, title, idp, one, src, rem, core, dims, va, issues, wf, q, steps, thesis, asked,
      figs=None, pre=None, angle=None, contested=None, dimcols=None, draw=None, extra=None, maps=None, flag=None):
    """One Mains sheet in the fixed 9.2 shape.
    core = (paragraph, [(label, text), ...]); dims / va = table rows; issues / wf = [(label, text), ...];
    figs = [F(...)]; pre = Prelims card_code(s) to name; draw = an SVG(...) block for the dimensions section;
    extra = [S(...)] placed before the answer skeleton; maps = [(section, kind, shows, source, caption)]."""
    para, bullets = core
    cb = [P(para), B(*bullets)]
    pres = [pre] if isinstance(pre, str) else (pre or [])
    if pres:
        names = ' and '.join(f"'{PRE[p]}'" for p in pres)
        cb.append(P(f"Prelims companion: {names} {'hold' if len(pres) > 1 else 'holds'} the lists and provisions; this sheet keeps to issues, evidence and answer structure."))
    vb = [T(["Item", "Year", "Use it for"], va)]
    if figs:
        for f in figs:
            FACTS.append((code, f['claim'], f['value'], f['as_of'], f['institution'], f.pop('_pre')))
        vb.append(FIG(*figs))
    db = [T(dimcols or ["Dimension", "Point", "Support"], dims)]
    if draw: db.append(draw)
    secs = [S("core", "Core", *cb), S("dimensions", "Dimensions", *db), S("value-adds", "Value-adds for answers", *vb),
            S("issues", "Issues and challenges", B(*issues)), S("way-forward", "Measures and way forward", B(*wf))]
    secs += extra or []
    secs += [S("answer", "Answer skeleton", WE(q, steps, thesis)), S("how-asked", "How it is asked", MCQ(*asked))]
    for m in maps or []:
        visual(code, *m)
    assert len(code) <= 60, code
    META.append({"code": code, "id": IDS[idp], "pre": pres, "angle": angle, "contested": contested, "flag": flag,
                 "visuals": (1 if draw else 0) + len(maps or [])})
    return note(code, title, IDS[idp], one, src, rem, secs)


def build():
    return []
