"""CNT-NET-NDA-1 authoring helper shared by QRE-MSS-A and QRE-TRA-A.

Needs sympy (``pip install sympy``); the repo does not depend on it, only these builders do.

Part files call, after ``k.mt("<slug prefix>")``, one of ``k.e`` / ``k.m`` / ``k.h``
(easy / medium / hard):

    k.e(stem, key, ["wrong :: why it is wrong", x3], why, c=<computed answer>)
    k.m(stem, key, [...], [step, step], p=<predicate over an option's text>)
    k.h(stem, key, [...], why, t=[True, False, False, False])

N5 - how a keyed answer is proved (every maths item uses exactly one):

* ``c``: the answer computed in code. A sympy value: every option is parsed and compared after
  simplification, so the key must equal it, no distractor may, and no two options may be equal.
  A string: the key must be that string.
* ``p``: a predicate that recomputes whether an option is right. Must hold for the key only.
* ``t``: computed truth values in the order [key, wrong 1, wrong 2, wrong 3].

``u`` is a unit appended to all four options after the check; ``cx`` reads ``i`` as the imaginary unit.
``basis`` (N6): "concept", or the official source. ``doubt``: ``(score 1-3, reason)`` for REVIEW.md
only; it is never written to the batch JSON.
"""
import csv
import math
import os
import re
from collections import Counter, defaultdict

import sympy as sp
from sympy.parsing.sympy_parser import (convert_xor, implicit_multiplication_application, parse_expr,
                                        standard_transformations)

from cntb_h import BANNED_OPT, SIZE_OK, TIME_EXEMPT, TIME_WORDS, US_OK, US_SPELL, _sentences, cue

LV = {"easy": "L1", "medium": "L2", "hard": "L3"}
SHARE = {"easy": 30, "medium": 40, "hard": 30}  # N3, per cent
MICRO_MIN, TOPIC_MIN = 3, 15  # N2
_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻ⁿ", "0123456789-n")
_TF = standard_transformations + (convert_xor, implicit_multiplication_application)


def P(s, cx=False):
    """Parse a plain-text option ('3√2/4', 'x²eˣ' is written 'x² e^x') into a sympy expression."""
    s = s.replace("−", "-").replace("×", "*").replace("·", "*").replace("π", " pi ").replace(",", "")
    s = re.sub(r"(\d)j", r"\1*j", s)  # '4j' would be read as a Python complex literal
    s = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻ⁿ]+", lambda m: "^(" + m.group(0).translate(_SUP) + ")", s)
    s = re.sub(r"√(\d+|[a-z])", r"sqrt(\1)", s).replace("√(", "sqrt(").replace("ln", "log")
    s = s.replace("θ", " theta ").replace("λ", " lam ").replace("ω", " omega ")
    loc = {n: sp.Symbol(n) for n in "abcdhijkmnprtxyzACNS"}
    loc.update({"e": sp.E, "pi": sp.pi, "theta": sp.Symbol("theta"), "lam": sp.Symbol("lam"),
                "omega": sp.Symbol("omega")})
    if cx:
        loc["i"] = sp.I
    return parse_expr(s, local_dict=loc, transformations=_TF)


def same(a, b):
    d = sp.sympify(a) - sp.sympify(b)
    if d == 0:
        return True
    d = sp.simplify(d)
    if d == 0:
        return True
    return bool(not d.free_symbols and abs(sp.N(d, 30)) < sp.Float("1e-20"))


class K:
    def __init__(self, B, maths):
        self.B, self.maths, self.m_ = B, maths, None
        self.doubts, self.checked = {}, Counter()

    def mt(self, key):
        hits = [s for s in self.B.cat if s.startswith(key)]
        assert len(hits) == 1, (key, hits)
        self.m_ = hits[0]

    def e(self, *a, **k): return self._add("easy", *a, **k)
    def m(self, *a, **k): return self._add("medium", *a, **k)
    def h(self, *a, **k): return self._add("hard", *a, **k)

    def _prove(self, stem, key, wt, c, p, t, cx):
        given = [n for n, v in (("c", c), ("p", p), ("t", t)) if v is not None]
        if not given:
            assert not self.maths, f"no computed answer: {stem!r}"
            return "-"
        assert len(given) == 1, stem
        opts = [key, *wt]
        if t is not None:
            assert [bool(v) for v in t] == [True, False, False, False], (stem, t)
        elif p is not None:
            got = [bool(p(o)) for o in opts]
            assert got == [True, False, False, False], (stem, got)
            for i in range(4):  # N5: distinct after simplification wherever the options are expressions
                for j in range(i):
                    if re.search(r"[=<>≤≥,;:\[]|[A-Z]", (opts[i] + opts[j]).replace(" + C", "")):
                        continue  # not a plain expression
                    try:
                        dup = same(P(opts[i], cx), P(opts[j], cx))
                    except Exception:  # noqa: BLE001 - text, a set, an equation: compared as text by Batch.add
                        continue
                    assert not dup, f"equal options {opts[i]!r} = {opts[j]!r}: {stem}"
        elif isinstance(c, str):
            assert c == key, f"KEY {key!r} != computed {c!r}: {stem}"
        else:
            v = [P(o, cx) for o in opts]
            assert same(v[0], c), f"KEY {key!r} != computed {c}: {stem}"
            for i in range(4):
                for j in range(i):
                    assert not same(v[i], v[j]), f"equal options {opts[i]!r} = {opts[j]!r}: {stem}"
        return given[0]

    def _add(self, diff, stem, key, wrongs, why, c=None, p=None, t=None, u="", cx=False,
             f="", trap=None, basis="concept", doubt=None):
        assert self.m_, "call k.mt() first"
        w = [tuple(s.strip() for s in x.split(" :: ")) for x in wrongs]
        assert len(w) == 3 and all(len(x) == 2 and all(x) for x in w), (stem, w)
        how = self._prove(stem, key, [x[0] for x in w], c, p, t, cx)
        steps = [why] if isinstance(why, str) else list(why)
        fact = basis.lower() != "concept"
        qid = self.B.add(micro=self.m_, level=LV[diff], stem=stem, correct=key + u,
                         wrongs=[(a + u, b) for a, b in w], steps=steps,
                         formula=f or (f"Basis: {basis}" if fact else ""),
                         trap=trap or f"Common wrong answer '{w[0][0]}{u}': {w[0][1]}.",
                         kind="numerical" if how == "c" and self.maths else "conceptual",
                         verify_fact=fact, ref=basis, tier="foundation")
        q = self.B.Q[-1]
        # The repo records no tier for UGC NET or NDA (authored_scope.EXAM_TIERS), so rows stay untiered:
        # an untiered row is served to every exam that maps the subject.
        q["exam_tier"] = None
        q["basis"] = basis
        self.checked[how] += 1
        if doubt:
            assert doubt[0] in (1, 2, 3) and doubt[1], qid
            self.doubts[qid] = doubt
        return qid


    _AR = (("Both A and R are true, and R is the correct explanation of A", (1, 1, 1)),
           ("Both A and R are true, but R is not the correct explanation of A", (1, 1, 0)),
           ("A is true, but R is false", (1, 0, 0)), ("A is false, but R is true", (0, 1, 0)))

    def ar(self, diff, A, R, truth, why, **kw):
        """Assertion-Reason item; ``truth`` = (A true, R true, R explains A). Distractor notes follow from it."""
        a, r, x = truth
        diff = {"e": "easy", "m": "medium", "h": "hard"}[diff]
        key = [o for o, v in self._AR if v == (a, r, x)][0]
        w = []
        for o, (a2, r2, x2) in self._AR:
            if o == key:
                continue
            e = ("the assertion is " + ("true" if a else "false") if a2 != a else
                 "the reason is " + ("true" if r else "false") if r2 != r else
                 "the reason does explain the assertion" if x else "the reason does not explain the assertion")
            w.append(f"{o} :: {e}")
        stem = f"Assertion (A): {A}\nReason (R): {R}\nWhich option is correct?"
        return self._add(diff, stem, key, w, why, trap="Judge A and R separately first, and only then ask whether R explains A.", **kw)


def topics_of(B):
    return {r["slug"]: r["topic"] for r in csv.DictReader(open(B.list_file, encoding="utf-8"), delimiter="\t")}


def check(B, only=None, waive_mix=False):
    """N2 / N3 / N4 / N6 gates; asserts with every failure listed. With waive_mix (FACT-NET-1: items dropped
    by a fact-check, never padded), N2 / N3 shortfalls are recorded in B.mix_short for REVIEW.md instead."""
    errs, topic = [], topics_of(B)
    cnt = Counter(q["microtopic_slug"] for q in B.Q)
    td = defaultdict(Counter)
    for q in B.Q:
        td[topic[q["microtopic_slug"]]][q["difficulty"]] += 1
    for s in B.cat:
        if (only is None or topic[s] in only) and cnt[s] < MICRO_MIN:
            errs.append(f"N2 {s}: {cnt[s]} < {MICRO_MIN}")
    for t, c in td.items():
        n = sum(c.values())
        if n < TOPIC_MIN:
            errs.append(f"N2 topic {t}: {n} < {TOPIC_MIN}")
        for d, pc in SHARE.items():
            if c[d] < math.ceil(pc * n / 100):
                errs.append(f"N3 {t}: {d} {c[d]} of {n} < {pc}%")
    seen = {}
    for q in B.Q:
        qid, opts = q["id"], [q["_correct"], *[w for w, _ in q["_wrongs"]]]
        if any(BANNED_OPT.search(o) for o in opts):
            errs.append(f"N4 catch-all option {qid}")
        if cue([len(o) for o in opts], len(opts[0])):
            errs.append(f"N4 length cue {qid}: {opts}")
        steps = q["explanation"]["steps"]
        ns = len(steps) if len(steps) > 1 else len(_sentences(steps[0]))
        if not 1 <= ns <= 4:
            errs.append(f"N4 explanation {qid}: {ns} sentences/steps")
        for x in [q["stem"], *opts, *[e for _, e in q["_wrongs"]], *steps, q["explanation"]["trap"]]:
            y = TIME_EXEMPT.sub("", x)
            if TIME_WORDS.search(y):
                errs.append(f"N6 time-bound wording {qid}: {TIME_WORDS.search(y).group(0)!r}")
            for ok in [*US_OK, "laborator", "Laborator"]:  # "laboratory" is not the US "labor"
                x = x.replace(ok, "")
            errs += [f"N4 US spelling {qid}: {m.group(0)!r}" for m in US_SPELL.finditer(x)
                     if not SIZE_OK.fullmatch(m.group(0))]
        key = re.sub(r"\s+", " ", q["stem"].lower()).strip()
        if key in seen:
            errs.append(f"duplicate stem {qid} = {seen[key]}")
        seen[key] = qid
    B.mix_short = [e for e in errs if waive_mix and e.startswith(("N2 ", "N3 "))]
    errs = [e for e in errs if e not in B.mix_short]
    assert not errs, "\n".join(errs)
    return td


def review(B, k, td, path, title, notes):
    topic, order = topics_of(B), {}
    for s, t in topic.items():
        order.setdefault(t, []).append(s)
    cnt = Counter(q["microtopic_slug"] for q in B.Q)
    tot = Counter(q["difficulty"] for q in B.Q)
    md = [f"# {B.batch} — {title} — REVIEW", "",
          "Status: authored, `ai_drafted`, `draft`. Nothing here is live until the operator imports, publishes and verifies it.", "",
          f"**{len(B.Q)} items** · easy {tot['easy']} / medium {tot['medium']} / hard {tot['hard']} · "
          f"microtopics {len(cnt)}/{len(B.cat)} · tier: untiered (the repo records no tier for this exam)", ""]
    md += [f"- {n}" for n in notes]
    if getattr(B, "mix_short", None):
        md += ["", "## Mix shortfalls after fact-check drops (reported, not padded)", ""] + [f"- {e}" for e in B.mix_short]
    md += ["", "## Items per topic", "", "| Topic | Microtopics | Easy | Medium | Hard | Total |", "|---|---:|---:|---:|---:|---:|"]
    md += [f"| {t} | {len(ss)} | {td[t]['easy']} | {td[t]['medium']} | {td[t]['hard']} | {sum(td[t].values())} |"
           for t, ss in order.items()]
    md += ["", "## Items per microtopic", "", "| Microtopic | Items |", "|---|---:|"]
    md += [f"| {B.cat[s]['name']} | {cnt[s]} |" for s in B.cat]
    if k.maths:
        md += ["", "## How the keys were proved (N5)", "",
               f"- {k.checked['c']} by computing the answer and comparing all four options with it after simplification",
               f"- {k.checked['p']} by recomputing, for each option, whether it satisfies the question",
               f"- {k.checked['t']} by computing the truth value of each of the four options", "",
               "The code proves the key and the distinctness of the options. It does not read the stem or the worked steps, so those still need a human read."]
    else:
        combo = re.compile(r"^(\(?[1-4a-d]\)?(, | and | only|–)*)+$", re.I)
        rows = [q for q in B.Q if q["basis"].lower() != "concept"
                or (re.search(r"\d", q["_correct"]) and not combo.match(q["_correct"]))]
        md += ["", f"## Items whose basis is a number, date, statute or official source ({len(rows)})", "",
               "| ID | Microtopic | Basis | Key |", "|---|---|---|---|"]
        md += [f"| {q['id']} | {q['microtopic_name']} | {q['basis'].replace('|', '/')} | {q['_correct'].replace('|', '/')} |" for q in rows]
    ds = sorted(k.doubts.items(), key=lambda x: (-x[1][0], x[0]))
    assert len(ds) >= 15, f"only {len(ds)} doubts recorded"
    name = {q["id"]: q["microtopic_name"] for q in B.Q}
    md += ["", "## 15 least-certain items", "", "| ID | Microtopic | Why uncertain |", "|---|---|---|"]
    md += [f"| {i} | {name[i]} | {d[1].replace('|', '/')} |" for i, d in ds[:15]]
    open(path, "w", encoding="utf-8").write("\n".join(md) + "\n")


def build(B, parts, title, maths, notes, doubts=(), waive_mix=False):
    k = K(B, maths)
    for p in parts:
        p.add_all(k)
    for sub, score, reason in doubts:
        hit = [q["id"] for q in B.Q if sub in q["stem"]]
        assert len(hit) == 1, (sub, hit)
        k.doubts[hit[0]] = (score, reason)
    td = check(B, waive_mix=waive_mix)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    review(B, k, td, os.path.join(here, "out", f"{B.batch}.REVIEW.md"), title, notes)
    B.write()
    print(f"{B.batch}: proofs {dict(k.checked)}")
