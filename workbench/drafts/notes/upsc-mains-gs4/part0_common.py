"""Shared helpers for the GS4 parts. Strings are pipe- or colon-delimited to keep the part files readable.
build() returns no notes; build.py imports every part*.py."""
from notes_lib import *
sys.path.insert(0, str(REPO / "app" / "backend"))
from app.content.topic_note_validator import word_count as _wc

SUBJ = "upsc-cse-mains-gs4"
_ID = {r["microtopic_name"]: unit_id(r) for r in units(SUBJ)}

# Sources named once (guide 9.9)
ARC4 = "Second Administrative Reforms Commission, 4th Report: Ethics in Governance (2007)"
ARC10 = "Second Administrative Reforms Commission, 10th Report: Refurbishing of Personnel Administration (2008)"
ARC12 = "Second Administrative Reforms Commission, 12th Report: Citizen Centric Administration (2009)"
AIS = "All India Services (Conduct) Rules, 1968 (as amended 2014)"
CCS = "Central Civil Services (Conduct) Rules, 1964"
NOLAN = "Committee on Standards in Public Life (Nolan Committee, UK), First Report (1995)"
CONST = "Constitution of India"
SYL = "UPSC Civil Services (Main) Examination syllabus, General Studies Paper IV"
STALE = "2027-06-01"


LONG = []


def uid(prefix):
    m = [v for k, v in _ID.items() if k.startswith(prefix)]
    assert len(m) == 1, (prefix, len(m))
    return m[0]


def N(code, title, unit, one_line, src, rem, *secs):
    if _wc(one_line) > 35: LONG.append((code, _wc(one_line), one_line))
    r = [tuple(x.split("|")) for x in rem]
    assert all(len(x) == 4 for x in r), code
    return note("gs4-" + code, title, uid(unit), one_line, src, r, list(secs))


def tb(head, *rows, caption=None):
    cols = head.split("|")
    out = [r.split("|") for r in rows]
    assert all(len(r) == len(cols) for r in out), [r for r in out if len(r) != len(cols)]
    return T(cols, out, caption)


def bl(*items):
    return B(*[tuple(i.split(": ", 1)) if ": " in i else i for i in items])


def kt(*items):
    return KT(*[tuple(i.split(": ", 1)) for i in items])


def fg(*items):
    """key|claim|value|as_of|institution"""
    out = []
    for i in items:
        k, c, v, a, inst = i.split("|")
        assert len(v) <= 120 and len(c) <= 200, (k, len(v), len(c))
        out.append(fig(k, c, v, as_of=a, stale_by=STALE, inst=inst))
    return FIG(*out)


def CORE(*b): return S("core", "Core", *b)
def DIM(*b, t="In administration"): return S("dimensions", t, *b)
def VA(*rows, head="Item|Year|Use it for"): return S("value-adds", "Value-adds for answers", tb(head, *rows))
def ISS(*i, t="Issues and challenges"): return S("issues", t, bl(*i))
def WF(*i, t="Measures and way forward"): return S("way-forward", t, bl(*i))
def ANS(prompt, steps, answer, t="Answer skeleton"): return S("answer", t, WE(prompt, steps, answer))
def CASE(prompt, steps, answer): return S("answer", "Worked case", WE(prompt, steps, answer))
def FRAME(*rows): return S("frame", "Reusable answer frame", tb("Step|What to write|Tip", *rows))
def HOW(*a):
    assert len(a) == 5
    return S("how-asked", "How it is asked", MCQ(*a))


def build():
    return []
