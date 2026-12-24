"""Shared helpers and source strings for the UPSC Mains GS3 economy, agriculture and industry notes."""
from notes_lib import *

TOPICS = ["Indian Economy: Planning, Resource Mobilization and Inclusive Growth", "Agriculture",
          "Industry, Infrastructure and Investment Models"]
SUBJECT = "upsc-cse-mains-gs3"
U = {r['microtopic_name']: unit_id(r) for r in units(SUBJECT, topics=TOPICS)}

ES = "Economic Survey 2025-26, Ministry of Finance"
BUD = "Union Budget 2026-27: Budget Speech and Budget at a Glance"
RBIAR = "Reserve Bank of India, Annual Report 2025-26"
N11 = "NCERT Class XI, Indian Economic Development"
N12 = "NCERT Class XII, Introductory Macroeconomics"
CONST = "Constitution of India"

SOON = "2027-03-31"
HALF = "2027-06-15"


def F(key, claim, value, as_of, inst, stale_by=SOON):
    assert len(value) <= 120, f"figure {key}: value is {len(value)} chars"
    d = fig(key, claim, value, as_of=as_of, stale_by=stale_by, inst=inst)
    d['revised_at'] = '2026-12-24T10:00:00+05:30'  # folder re-checked against web sources on this date
    return d


def M(code, title, unit, one, src, rem, core, dims, vals, figs, issues, wf, q, steps, thesis, asked,
      dcols=("Dimension", "Point", "Support"), vcols=("Item", "Year", "Use it for"), core_p=None, extra=None):
    """One Mains note in the fixed 9.2 layout. extra = {section_key: [blocks appended to that section]}."""
    assert len(code) <= 60, code
    assert len(title) <= 80, (code, len(title))
    assert len(one) <= 300 and len(one.split()) <= 40, (code, len(one.split()))
    assert len(asked) == 5, code
    extra = extra or {}
    cb = ([P(core_p)] if core_p else []) + [B(*core)]
    vb = [T(list(vcols), [list(r) for r in vals])] + ([FIG(*figs)] if figs else [])
    secs = [
        S("core", "Core", *cb, *extra.get("core", [])),
        S("dimensions", "Dimensions", T(list(dcols), [list(r) for r in dims]), *extra.get("dimensions", [])),
        S("value-adds", "Value-adds for answers", *vb, *extra.get("value-adds", [])),
        S("issues", "Issues and challenges", B(*issues), *extra.get("issues", [])),
        S("way-forward", "Measures and way forward", B(*wf), *extra.get("way-forward", [])),
        S("answer", "Answer skeleton", WE(q, steps, thesis)),
        S("how-asked", "How it is asked", MCQ(*asked)),
    ]
    return note(code, title, U[unit], one, src, rem, secs)


_MARK = ('<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
         '<path d="M0,0 L8,4 L0,8 z" fill="#555"/></marker></defs>')


def flow(key, boxes, foot, alt, caption, loop=False):
    """A row of up to five labelled boxes joined by arrows; loop=True adds a dashed feedback arrow."""
    n = len(boxes); w = 104 if n == 5 else 118; gap = 14; x0 = 8
    width = x0 * 2 + n * w + (n - 1) * gap
    out = [f'<svg viewBox="0 0 {width} 124" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{key}">', _MARK]
    for i, (t, sub) in enumerate(boxes):
        x = x0 + i * (w + gap); cx = x + w // 2
        out.append(f'<rect x="{x}" y="28" width="{w}" height="46" rx="6" fill="#eef3f8" stroke="#555"/>')
        out.append(f'<text x="{cx}" y="48" font-size="12" text-anchor="middle">{t}</text>')
        out.append(f'<text x="{cx}" y="64" font-size="10" text-anchor="middle" fill="#555">{sub}</text>')
        if i < n - 1:
            out.append(f'<line x1="{x + w}" y1="51" x2="{x + w + gap - 2}" y2="51" stroke="#555" marker-end="url(#a)"/>')
    if loop:
        xa = x0 + (n - 1) * (w + gap) + w // 2; xb = x0 + w // 2
        out.append(f'<path d="M{xa},76 L{xa},98 L{xb},98 L{xb},78" fill="none" stroke="#555" stroke-dasharray="4 3" marker-end="url(#a)"/>')
    out.append(f'<text x="{width // 2}" y="116" font-size="11" text-anchor="middle" fill="#555">{foot}</text>')
    out.append('</svg>')
    return SVG(key, ''.join(out), alt, caption)
