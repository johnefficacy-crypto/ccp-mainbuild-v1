"""QRE-GIR-REF-SER builder (QR-REF-1): Series — 5 microtopics × 40 (16 · 16 · 8).

Number and wrong-number series are generated from a family of rules (arithmetic, second difference,
geometric, ×a+b, alternating operations, progressive ×k+k, square / cube differences, geometric
differences, interleaved). Every item is checked against the WHOLE family: a next / missing term is keyed
only if every rule (any parameters) that fits the shown terms predicts the same value, and a wrong-number
item is kept only if the series fits some rule when the wrong term is ignored and fits none when any other
option is ignored instead. Letter, alphanumeric and pair-counting items are computed directly.
The recorded rule type is the generating rule, so no series microtopic collapses into one variant family.
Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import random, string  # noqa: E402
from qrref_common import nth, GirBatch  # noqa: E402

X = GirBatch("SER")
ALP = "reas-alphabet-series-b3b70d39"
ALN = "reas-alphanumeric-and-mixed-series-74351adc"
PCT = "reas-letter-and-digit-pair-counting-8acc9fe0"
NUM = "reas-number-series-6232574a"
WNS = "reas-wrong-number-series-31e436e6"
A = string.ascii_uppercase
Lt = lambda p: A[(p - 1) % 26]
P = lambda c: A.index(c) + 1


# ═══════════════════════ number-rule family ═══════════════════════
def g_arith(a, p, n):
    return [a + p[0] * i for i in range(n)]


def g_rec(step):
    def g(a, p, n):
        s = [a]
        for i in range(n - 1):
            s.append(step(s[-1], i, p))
        return s
    return g


FAMS = {
    "arith": (g_arith, [(d,) for d in range(-40, 41) if d]),
    "diff2": (g_rec(lambda x, i, p: x + p[0] + p[1] * i), [(d0, dd) for d0 in range(-25, 31) for dd in range(-8, 11) if dd]),
    "geo": (g_rec(lambda x, i, p: x * p[0]), [(r,) for r in (2, 3, 4, 5, -2)]),
    "muladd": (g_rec(lambda x, i, p: x * p[0] + p[1]), [(a, b) for a in (2, 3, 4) for b in range(-15, 16) if b]),
    "alt": (g_rec(lambda x, i, p: x + p[0] if i % 2 == 0 else x * p[1]), [(a, b) for a in range(-15, 16) if a for b in (2, 3)]),
    "alt2": (g_rec(lambda x, i, p: x * p[1] if i % 2 == 0 else x + p[0]), [(a, b) for a in range(-15, 16) if a for b in (2, 3)]),
    "prog": (g_rec(lambda x, i, p: x * (i + 1) + p[0] * (i + 1)), [(s,) for s in (-2, -1, 0, 1, 2, 3)]),
    "progadd": (g_rec(lambda x, i, p: x * p[0] + (i + 1) * p[1]), [(a, s) for a in (1, 2) for s in (-3, -2, -1, 1, 2, 3)]),
    "sqdiff": (g_rec(lambda x, i, p: x + p[1] * (i + 1 + p[0]) ** 2), [(o, s) for o in range(0, 6) for s in (1, -1)]),
    "cubdiff": (g_rec(lambda x, i, p: x + p[1] * (i + 1 + p[0]) ** 3), [(o, s) for o in range(0, 4) for s in (1, -1)]),
    "diffgeo": (g_rec(lambda x, i, p: x + p[0] * p[1] ** i), [(d0, r) for d0 in range(-10, 11) if d0 for r in (2, 3)]),
}


def interleave(a0, a1, d1, d2, n):
    return [a0 + d1 * (i // 2) if i % 2 == 0 else a1 + d2 * (i // 2) for i in range(n)]


def fits(seq, n, mask=()):
    """all (rule, params, full sequence of length n) agreeing with seq on every index not in mask."""
    out = []
    idx = [i for i in range(len(seq)) if i not in mask]
    if 0 in mask:
        return out
    for name, (g, grid) in FAMS.items():
        for p in grid:
            s = g(seq[0], p, n)
            if all(s[i] == seq[i] for i in idx):
                out.append((name, p, s))
    if 1 not in mask:
        for d1 in range(-30, 31):
            for d2 in range(-30, 31):
                s = interleave(seq[0], seq[1], d1, d2, n)
                if all(s[i] == seq[i] for i in idx):
                    out.append(("interleave", (d1, d2), s))
    return out


def ok_size(s, hi=5000):
    return all(abs(v) <= hi for v in s) and len(set(s)) > 2


DESC = {"arith": "add {0} each time", "diff2": "differences start at {0} and grow by {1}", "geo": "multiply by {0} each time",
        "muladd": "×{0} then {1:+d}", "alt": "alternately {0:+d} and ×{1}", "alt2": "alternately ×{1} and {0:+d}",
        "prog": "×1, ×2, ×3, … with {0:+d}·k added at step k", "progadd": "×{0} then +1·{1}, +2·{1}, +3·{1}, …",
        "sqdiff": "differences are squares ({0}+1)², ({0}+2)², … with sign {1:+d}",
        "cubdiff": "differences are cubes ({0}+1)³, ({0}+2)³, … with sign {1:+d}",
        "diffgeo": "differences {0}, {0}×{1}, {0}×{1}², …", "interleave": "two series alternate: odd places {0:+d}, even places {1:+d}"}


def rule_text(name, p):
    return DESC[name].format(*p)


def make_num(rng, fam, n_show, lo=2, hi=60):
    g, grid = FAMS[fam] if fam != "interleave" else (None, None)
    for _ in range(2000):
        if fam == "interleave":
            p = (rng.randint(-12, 15), rng.randint(-12, 15))
            if p[0] == p[1] or 0 in p:
                continue
            s = interleave(rng.randint(lo, hi), rng.randint(lo, hi), p[0], p[1], n_show + 1)
        else:
            p = rng.choice(grid)
            s = g(rng.randint(lo, hi), p, n_show + 1)
        if ok_size(s):
            return p, s
    raise RuntimeError(fam)


def num_distractors(s, key, fam, p):
    d = s[-2] - s[-3]
    return [(s[-2] + d, "continued with the last difference only"), (key + (abs(d) or 1) // 2 or key + 1, "slip in the last step"),
            (key + 1, "off by one in the final step"), (key - 1, "off by one in the final step"), (key + 2, "slip in the final step"),
            (2 * s[-2] - s[-3] + 1, "treated the series as arithmetic")]


def num_items():
    rng = random.Random("QRG-SER-NUM")

    def nxt(band, level, fam, n_show, tita=False, rule=None):
        for _ in range(400):
            p, s = make_num(rng, fam, n_show)
            shown, key = s[:n_show], s[n_show]
            preds = {f[2][n_show] for f in fits(shown, n_show + 1)}
            if preds != {key}:
                continue
            stem = f"What number comes next in the series?\n\n{', '.join(map(str, shown))}, ?"
            if X.echo(NUM, stem):
                continue
            steps = [f"Rule: {rule_text(fam, p)}.", f"Check: {', '.join(map(str, shown))} all follow it.", f"Next term = {key}."]
            if tita:
                X.tita(NUM, band, level, stem, key, steps, "Find the rule from the differences / ratios, then extend it",
                       "Test the rule on every given term, not just the first two.", rule=rule or f"ns-{fam}")
            else:
                X.mcq(NUM, band, level, stem, key, num_distractors(s, key, fam, p), steps,
                      "Find the rule from the differences / ratios, then extend it", "Test the rule on every given term, not just the first two.",
                      rule=rule or f"ns-{fam}")
            return
        raise RuntimeError(fam)

    def missing(band, level, fam, n=7):
        for _ in range(400):
            p, s = make_num(rng, fam, n - 1)
            m = rng.randint(2, n - 2)
            key = s[m]
            preds = {f[2][m] for f in fits(s, n, mask={m})}
            if preds != {key}:
                continue
            shown = [str(v) if i != m else "?" for i, v in enumerate(s)]
            stem = f"Which number should replace the question mark in the series?\n\n{', '.join(shown)}"
            if X.echo(NUM, stem):
                continue
            prev = s[m - 1]
            X.mcq(NUM, band, level, stem, key,
                  [(prev + (s[m + 1] - prev) // 2 + 1, "averaged the neighbours"), (key + 1, "off by one"), (key - 1, "off by one"),
                   (2 * prev - s[m - 2], "used the earlier difference again"), (key + 2, "slip in the step")],
                  [f"Rule: {rule_text(fam, p)}.", f"Term {m + 1} = {key}; the next term {s[m + 1]} confirms it."],
                  "Work out the rule on both sides of the gap", "The term after the gap must also fit.", rule=f"ns-missing-{fam}")
            return
        raise RuntimeError(fam)

    for f in ("arith", "arith", "diff2", "diff2"):
        nxt(1, "L1", f, 5, tita=True, rule="ns-next-basic")
    for f in ("geo", "geo", "arith", "geo"):
        nxt(1, "L1", f, 5, rule="ns-next-geo-arith")
    for f in ("diff2", "diff2", "sqdiff", "diff2"):
        nxt(1, "L2", f, 5, rule="ns-next-diff")
    for f in ("sqdiff", "sqdiff", "cubdiff", "sqdiff"):
        nxt(1, "L2", f, 5, tita=True, rule="ns-next-power")
    for f in ("muladd", "muladd", "muladd", "muladd"):
        nxt(2, "L2", f, 5)
    for f in ("alt", "alt2", "alt", "alt2"):
        nxt(2, "L2", f, 6, rule="ns-alt")
    for f in ("prog", "progadd", "prog", "progadd"):
        nxt(2, "L3", f, 5, rule="ns-progressive")
    for f in ("diff2", "sqdiff", "muladd", "diffgeo"):
        missing(2, "L3", f)
    for f in ("interleave", "interleave", "interleave", "interleave"):
        nxt(3, "L3", f, 7)
    for f in ("diffgeo", "cubdiff", "diffgeo", "progadd"):
        missing(3, "L3", f, 7)


def wrong_items():
    rng = random.Random("QRG-SER-WNS")
    plan = [(1, "L1", "arith"), (1, "L1", "arith"), (1, "L1", "geo"), (1, "L1", "arith"),
            (1, "L2", "diff2"), (1, "L2", "diff2"), (1, "L2", "geo"), (1, "L2", "diff2"),
            (1, "L2", "sqdiff"), (1, "L2", "sqdiff"), (1, "L2", "diff2"), (1, "L2", "sqdiff"),
            (1, "L2", "muladd"), (1, "L2", "geo"), (1, "L2", "muladd"), (1, "L2", "diff2"),
            (2, "L2", "muladd"), (2, "L2", "muladd"), (2, "L2", "alt"), (2, "L2", "alt2"),
            (2, "L2", "alt"), (2, "L2", "sqdiff"), (2, "L2", "cubdiff"), (2, "L2", "muladd"),
            (2, "L3", "prog"), (2, "L3", "progadd"), (2, "L3", "prog"), (2, "L3", "progadd"),
            (2, "L3", "diffgeo"), (2, "L3", "diffgeo"), (2, "L3", "cubdiff"), (2, "L3", "alt2"),
            (3, "L3", "interleave"), (3, "L3", "interleave"), (3, "L3", "diffgeo"), (3, "L3", "prog"),
            (3, "L3", "cubdiff"), (3, "L3", "interleave"), (3, "L3", "progadd"), (3, "L3", "diffgeo")]
    for band, level, fam in plan:
        for _ in range(2000):
            p, s = make_num(rng, fam, 6)
            wi = rng.randint(2, 6)
            delta = rng.choice([-3, -2, -1, 1, 2, 3, 4, -4]) * (1 if abs(s[wi]) < 100 else rng.choice([1, 2, 5]))
            t = list(s)
            t[wi] += delta
            if t[wi] in s:
                continue
            others = rng.sample([i for i in range(1, 7) if i != wi], 3)
            if not fits(t, 7, mask={wi}):
                continue
            if any(fits(t, 7, mask={j}) for j in others):
                continue
            if fits(t, 7):
                continue
            stem = f"One number in the series below does not follow the pattern. Which one?\n\n{', '.join(map(str, t))}"
            opts = [str(t[j]) for j in others]
            if len(set(opts + [str(t[wi])])) < 4 or X.echo(WNS, stem, [str(t[wi])] + opts):
                continue
            X.mcq(WNS, band, level, stem, str(t[wi]), [(o, "this term fits the rule once the odd term is corrected") for o in opts],
                  [f"Rule: {rule_text(fam, p)}.", f"Expected series: {', '.join(map(str, s))}.",
                   f"Term {wi + 1} should be {s[wi]}, not {t[wi]}; every other term fits."],
                  "Find the rule that fits all terms but one", "Check the terms on both sides: a wrong term spoils two neighbouring differences.",
                  rule=f"wn-{fam}")
            break
        else:
            raise RuntimeError(fam)


# ═══════════════════════ alphabet series ═══════════════════════
def tracks(starts, steps, n, inc=None):
    out = []
    for t in range(n):
        out.append("".join(Lt(s + st * t + ((inc[j] * t * (t - 1) // 2) if inc else 0)) for j, (s, st) in enumerate(zip(starts, steps))))
    return out


def alpha_items():
    rng = random.Random("QRG-SER-ALP")

    def emit(band, level, rule, terms, n_show, why, wrong_fns, missing=None):
        if missing is None:
            stem = f"Which letter group comes next in the series?\n\n{', '.join(terms[:n_show])}, ?"
            key = terms[n_show]
        else:
            stem = "Which letter group replaces the question mark?\n\n" + ", ".join(t if i != missing else "?" for i, t in enumerate(terms[:n_show]))
            key = terms[missing]
        if X.echo(ALP, stem):
            return False
        cands = [(w, e) for w, e in wrong_fns]
        X.mcq(ALP, band, level, stem, key, cands, why + [f"Answer: {key}."],
              "Treat each letter position as its own track and find its step", "Wrap from Z back to A when a track passes Z.", rule=rule)
        return True

    def track_desc(steps, inc=None):
        return "; ".join(f"letter {j + 1} moves {s:+d}" + (f" (step grows by {inc[j]})" if inc and inc[j] else "") for j, s in enumerate(steps))

    def gen(band, level, rule, k, step_pool, n_show=4, inc_pool=None, missing=False, opp=False):
        for _ in range(300):
            starts = [rng.randint(1, 26) for _ in range(k)]
            steps = [rng.choice(step_pool) for _ in range(k)]
            inc = [rng.choice(inc_pool) for _ in range(k)] if inc_pool else None
            terms = tracks(starts, steps, n_show + 1, inc)
            if opp:
                terms = [t[0] + Lt(27 - P(t[0])) for t in terms]
            m = rng.randint(1, n_show - 2) if missing else None
            key = terms[m] if missing else terms[n_show]
            t_idx = m if missing else n_show
            alt = []
            for j in range(len(key)):
                for dd in (1, -1, 2, -2):
                    w = key[:j] + Lt(P(key[j]) + dd) + key[j + 1:]
                    alt.append((w, f"letter {j + 1} moved {abs(dd)} place{'s' if abs(dd) > 1 else ''} too {'far' if dd > 0 else 'short'}"))
            if len(key) > 1:
                alt.append((key[::-1], "wrote the letters of the group in reverse order"))
            prev = terms[t_idx - 1]
            if inc:
                alt.append(("".join(Lt(P(c) + steps[j]) for j, c in enumerate(prev)), "ignored the growth of the step"))
            rng.shuffle(alt)
            why = [f"Tracks: {track_desc(steps, inc)}" + ("; the second letter is the opposite of the first (A↔Z)" if opp else "") + "."]
            if emit(band, level, rule, terms, n_show + (1 if missing else 0), why, alt, missing=m):
                return
        raise RuntimeError(rule)

    small = [s for s in range(-5, 6) if s]
    for _ in range(4):
        gen(1, "L1", "as-single", 1, [2, 3, 4, 5, -2, -3])
    for _ in range(4):
        gen(1, "L1", "as-pair", 2, small)
    for _ in range(4):
        gen(1, "L2", "as-incgap", 1, [1, 2], inc_pool=[1, 2], n_show=5)
    for _ in range(4):
        gen(1, "L2", "as-grp3-same", 3, [1, 2, 3])
    for _ in range(4):
        gen(2, "L2", "as-grp3-mixed", 3, small)
    for _ in range(4):
        gen(2, "L2", "as-opposite", 1, [2, 3, 4, 5], opp=True)
    for _ in range(4):
        gen(2, "L3", "as-missing", 3, small, n_show=5, missing=True)
    for _ in range(4):
        gen(2, "L3", "as-grp4", 4, small)
    for _ in range(4):
        gen(3, "L3", "as-grp-growing", 3, small, inc_pool=[0, 1, 2, -1])
    for _ in range(4):
        gen(3, "L3", "as-grp-growing-missing", 3, small, n_show=5, inc_pool=[1, 2, -1], missing=True)


# ═══════════════════════ alphanumeric / mixed series ═══════════════════════
def generic_alts(t):
    """fallback distractors: one letter or one number of the key term nudged by one."""
    import re
    parts = re.findall(r"[A-Z]|\d+", t)
    out = []
    for i, x in enumerate(parts):
        for dd in (1, -1):
            y = Lt(P(x) + dd) if x.isalpha() else str(int(x) + dd)
            out.append(("".join(parts[:i] + [y] + parts[i + 1:]), "one part of the term slipped by one step"))
    return out


ALN_SEEN = set()


def aln_items():
    rng = random.Random("QRG-SER-ALN")

    def emit(band, level, rule, terms, why, key_i, alts, missing=False):
        if missing:
            stem = "Which term replaces the question mark?\n\n" + ", ".join(t if i != key_i else "?" for i, t in enumerate(terms))
        else:
            stem = f"Which term comes next?\n\n{', '.join(terms[:key_i])}, ?"
        if stem in ALN_SEEN or X.echo(ALN, stem):
            return False  # a repeated stem in this microtopic, or a reference echo: generate again
        ALN_SEEN.add(stem)
        X.mcq(ALN, band, level, stem, terms[key_i], alts, why + [f"Answer: {terms[key_i]}."],
              "Split every term into its letter part and number part; find each rule separately",
              "The letter and the number often follow different rules.", rule=rule)
        return True

    def run(band, level, rule, make, n=5, missing=False):
        for _ in range(400):
            r = make()
            if not r:
                continue
            terms, why, alt = r
            ki = rng.randint(1, n - 2) if missing else n
            if missing:
                terms = terms[:n]
            alts = alt(ki, terms) + generic_alts(terms[ki])
            if emit(band, level, rule, terms, why, ki, alts, missing):
                return
        raise RuntimeError(rule)

    def lstep():
        return rng.choice([2, 3, 4, -2, -3, 5])

    def m_arith():
        l0, ls, n0, ns = rng.randint(1, 20), lstep(), rng.randint(1, 20), rng.choice([2, 3, 4, 5, 7, -2])
        T = [Lt(l0 + ls * i) + str(n0 + ns * i) for i in range(6)]
        if any(int(t[1:]) < 0 for t in T):
            return None
        return T, [f"Letters move {ls:+d}; numbers move {ns:+d}."], lambda k, T: [
            (Lt(l0 + ls * k + 1) + str(n0 + ns * k), "letter one place off"), (Lt(l0 + ls * k) + str(n0 + ns * k + 1), "number one off"),
            (Lt(l0 + ls * k - 1) + str(n0 + ns * k - 1), "both parts one short"), (Lt(l0 + ls * k) + str(n0 + ns * (k + 1)), "number advanced twice")]

    def m_posmult():
        l0, ls, m = rng.randint(1, 8), rng.choice([2, 3, 4]), rng.choice([2, 3, 4, 5])
        T = [Lt(l0 + ls * i) + str(m * (l0 + ls * i)) for i in range(6)]
        if l0 + ls * 5 > 26:
            return None
        return T, [f"Letters move {ls:+d}; each number is {m} × the letter's position."], lambda k, T: [
            (Lt(l0 + ls * k) + str(m * (l0 + ls * k) + m), "multiplied the wrong position"), (Lt(l0 + ls * k + 1) + str(m * (l0 + ls * k)), "letter one place off"),
            (Lt(l0 + ls * k) + str((m + 1) * (l0 + ls * k)), "used the wrong multiplier"), (Lt(l0 + ls * k) + str(m * (l0 + ls * k) - 1), "one less")]

    def m_square():
        l0, ls, b = rng.randint(1, 20), lstep(), rng.randint(1, 6)
        T = [Lt(l0 + ls * i) + str((b + i) ** 2) for i in range(6)]
        return T, [f"Letters move {ls:+d}; numbers are {b}², {b + 1}², {b + 2}², …"], lambda k, T: [
            (Lt(l0 + ls * k) + str((b + k) ** 2 + 1), "added 1 to the square"), (Lt(l0 + ls * k) + str((b + k + 1) ** 2), "skipped a square"),
            (Lt(l0 + ls * k + 1) + str((b + k) ** 2), "letter one place off"), (Lt(l0 + ls * k) + str((b + k) * 2), "doubled instead of squaring")]

    def m_sandwich():
        a0, ad, l0, ls, c0, cd = rng.randint(1, 9), rng.choice([1, 2, 3]), rng.randint(1, 20), lstep(), rng.randint(2, 15), rng.choice([2, 3, 4, 5])
        T = [f"{a0 + ad * i}{Lt(l0 + ls * i)}{c0 + cd * i}" for i in range(6)]
        return T, [f"First number {ad:+d}, letter {ls:+d}, last number {cd:+d}."], lambda k, T: [
            (f"{a0 + ad * k}{Lt(l0 + ls * k)}{c0 + cd * k + 1}", "last number one off"), (f"{a0 + ad * k + 1}{Lt(l0 + ls * k)}{c0 + cd * k}", "first number one off"),
            (f"{a0 + ad * k}{Lt(l0 + ls * k + 1)}{c0 + cd * k}", "letter one place off"), (f"{c0 + cd * k}{Lt(l0 + ls * k)}{a0 + ad * k}", "numbers swapped")]

    def m_geo():
        l0, ls, n0, r = rng.randint(10, 26), rng.choice([-2, -3, -1, -4]), rng.randint(1, 5), rng.choice([2, 3])
        T = [Lt(l0 + ls * i) + str(n0 * r ** i) for i in range(6)]
        return T, [f"Letters move {ls:+d}; numbers are multiplied by {r}."], lambda k, T: [
            (Lt(l0 + ls * k) + str(n0 * r ** k + n0 * r ** (k - 1)), "added the previous number instead of multiplying"),
            (Lt(l0 + ls * k - ls) + str(n0 * r ** k), "letter not advanced"), (Lt(l0 + ls * k) + str(n0 * r ** (k - 1) * (r + 1)), "multiplied by one more"),
            (Lt(l0 + ls * k + 1) + str(n0 * r ** k), "letter one place off")]

    def m_pairsum():
        a0, b0, sa, sb = rng.randint(1, 10), rng.randint(10, 22), rng.choice([1, 2, 3]), rng.choice([-1, -2, 1, 2])
        T = [Lt(a0 + sa * i) + Lt(b0 + sb * i) + str(((a0 + sa * i - 1) % 26 + 1) + ((b0 + sb * i - 1) % 26 + 1)) for i in range(6)]
        return T, [f"First letter {sa:+d}, second letter {sb:+d}; the number is the sum of the two letters' positions."], lambda k, T: [
            (T[k][:2] + str(int(T[k][2:]) + 1), "added the positions wrongly"), (T[k][:2] + str(int(T[k - 1][2:]) + sa), "added only the first letter's step"),
            (T[k][1] + T[k][0] + T[k][2:], "letters in the wrong order"), (Lt(P(T[k][0]) + 1) + T[k][1:], "first letter one place off")]

    def m_revpos():
        l0, ls = rng.randint(1, 12), rng.choice([2, 3])
        T = [Lt(l0 + ls * i) + str(27 - (l0 + ls * i)) for i in range(6)]
        if l0 + ls * 5 > 26:
            return None
        return T, ["Letters move " + f"{ls:+d}" + "; each number is the letter's position counted from Z (27 − position)."], lambda k, T: [
            (T[k][0] + str(P(T[k][0])), "used the forward position"), (T[k][0] + str(26 - P(T[k][0])), "used 26 − position"),
            (Lt(P(T[k][0]) + 1) + T[k][1:], "letter one place off"), (T[k][0] + str(27 - P(T[k][0]) + 1), "one more than the reverse position")]

    def m_prod():
        a0, b0, sa, sb = rng.randint(1, 6), rng.randint(1, 6), rng.choice([1, 2]), rng.choice([1, 2])
        T = [Lt(a0 + sa * i) + Lt(b0 + sb * i) + str((a0 + sa * i) * (b0 + sb * i)) for i in range(6)]
        return T, [f"First letter {sa:+d}, second letter {sb:+d}; the number is the product of the two letters' positions."], lambda k, T: [
            (T[k][:2] + str(P(T[k][0]) + P(T[k][1])), "added instead of multiplying"), (T[k][:2] + str(int(T[k][2:]) + 1), "one more than the product"),
            (T[k][1] + T[k][0] + T[k][2:], "letters in the wrong order"), (Lt(P(T[k][0]) + 1) + T[k][1:], "first letter one place off")]

    def m_diff2():
        l0, l1, ld, n0, d0, dd = rng.randint(1, 8), rng.choice([1, 2]), rng.choice([1, 2]), rng.randint(1, 10), rng.randint(1, 4), rng.choice([2, 3])
        T, lp, nv = [], l0, n0
        for i in range(6):
            T.append(Lt(lp) + str(nv))
            lp += l1 + ld * i
            nv += d0 + dd * i
        return T, [f"Letter steps grow by {ld} (start {l1}); number differences grow by {dd} (start {d0})."], lambda k, T: [
            (T[k][0] + str(int(T[k][1:]) - dd), "kept the last number difference"), (Lt(P(T[k][0]) - ld) + T[k][1:], "kept the last letter step"),
            (T[k][0] + str(int(T[k][1:]) + 1), "number one off"), (Lt(P(T[k][0]) + 1) + T[k][1:], "letter one place off")]

    for _ in range(4):
        run(1, "L1", "an-arith", m_arith)
    for _ in range(4):
        run(1, "L1", "an-position-multiple", m_posmult)
    for _ in range(4):
        run(1, "L2", "an-squares", m_square)
    for _ in range(4):
        run(1, "L2", "an-sandwich", m_sandwich)
    for _ in range(4):
        run(2, "L2", "an-geometric", m_geo)
    for _ in range(4):
        run(2, "L2", "an-pair-sum", m_pairsum)
    for mk in (m_square, m_sandwich, m_geo, m_pairsum):
        run(2, "L3", "an-missing", mk, n=6, missing=True)
    for _ in range(4):
        run(2, "L3", "an-reverse-position", m_revpos)
    for _ in range(4):
        run(3, "L3", "an-product", m_prod)
    for _ in range(4):
        run(3, "L3", "an-growing-steps", m_diff2)


# ═══════════════════════ letter and digit pair counting ═══════════════════════
VOW = set("AEIOU")
SYMB = list("@#$%&*©+")
PC_WORDS = """GARDENING CHEMISTRY ORCHESTRA FURNITURE STADIUM PLATFORM MOUNTAIN HOSPITAL JOURNEY KINGFISHER BLACKSMITH
DOLPHINS FIREWORKS HARVEST LANTERN MEADOWS NORTHERN PARCHMENT QUESTION SPECTRUM THUNDER VOLCANIC WORKSHOP COMPUTER
BACKGROUND DEFINITELY IMPORTANCE LIGHTHOUSE PROMINENT STRAWBERRY UNDERSTAND WATERFALL ADVENTURE BEAUTIFUL""".split()


def pairs_list(w, digits=False, fwd=False):
    v = (lambda c: int(c)) if digits else P
    out = []
    for i in range(len(w)):
        for j in range(i + 1, len(w)):
            d = v(w[j]) - v(w[i])
            if (d == j - i) or (not fwd and -d == j - i):
                out.append(w[i] + w[j])
    return out


def count_fallback(key, miss):
    """extra count distractors, each labelled with the slip that gives it."""
    out = [(key + 1, "counted one element that does not qualify")]
    if key > 1:
        out.append((key - 1, miss))
    return out + [(key + 2, "counted two elements that do not qualify"), (key + 3, "counted three elements that do not qualify")]


def pct_items():
    rng = random.Random("QRG-SER-PCT")
    words = list(PC_WORDS)
    rng.shuffle(words)
    wi = iter(words)

    def word_pairs(band, level, fwd, tita):
        while True:
            w = next(wi)
            both, fw = pairs_list(w), pairs_list(w, fwd=True)
            key = len(fw) if fwd else len(both)
            if key >= 1 and len(fw) != len(both):
                break
        stem = (f"In the word {w}, how many pairs of letters have as many letters between them in the word as in the English alphabet"
                + (", counting only pairs whose letters are in alphabetical order from left to right?" if fwd else " (in either direction)?"))
        steps = ["For letters at places i < j: letters between them in the word = j − i − 1; in the alphabet = |difference of positions| − 1.",
                 f"Qualifying pairs: {', '.join(fw if fwd else both) or 'none'}.", f"Count = {key}."]
        rule = "pc-word-" + ("forward" if fwd else "both")
        if tita:
            X.tita(PCT, band, level, stem, key, steps, "Pair qualifies when |pos(x) − pos(y)| = gap in the word",
                   "Neighbouring letters that are also neighbours in the alphabet count too.", rule=rule)
        else:
            X.mcq(PCT, band, level, stem, key, [(len(both) if fwd else len(fw), "counted only one direction" if not fwd else "counted both directions"),
                                                (key + 1, "counted one pair that does not qualify"), *count_fallback(key, "missed a pair"),
                                                (key + 2, "counted pairs that touch in the alphabet but not in the word"),
                                                (key + 3, "counted pairs with one letter too many between them")], steps,
                  "Pair qualifies when |pos(x) − pos(y)| = gap in the word", "Neighbouring letters that are also neighbours in the alphabet count too.", rule=rule)

    def digit_pairs(band, level, transform=False):
        for _ in range(500):
            d = "".join(rng.choice("123456789") for _ in range(rng.choice([7, 8])))
            t = "".join(str(int(c) + 1) if int(c) % 2 and c != "9" else c for c in d) if transform else d
            key = len(pairs_list(t, True))
            if key == 0:
                continue
            stem = (f"In the number {d}, each odd digit (except 9) is first increased by 1. In the new number, how many pairs of digits have as many digits "
                    f"between them as on the number line (in either direction)?" if transform else
                    f"In the number {d}, how many pairs of digits have as many digits between them in the number as on the number line (in either direction)?")
            if X.echo(PCT, stem):
                continue
            steps = ([f"New number: {t}."] if transform else []) + [
                "Digits a (place i) and b (place j) qualify when |a − b| = j − i.", f"Qualifying pairs: {', '.join(pairs_list(t, True))}.", f"Count = {key}."]
            if transform:
                X.mcq(PCT, band, level, stem, key, [(len(pairs_list(d, True)), "counted on the original number"), (key + 1, "counted one extra pair"),
                                                    *count_fallback(key, "missed a pair"), (len(pairs_list(t, True, fwd=True)), "counted only increasing pairs")],
                      steps, "Transform first, then compare every pair", "Do the change on every odd digit before counting.", rule="pc-digit-transform")
            else:
                X.tita(PCT, band, level, stem, key, steps, "|a − b| = gap in the number", "Adjacent consecutive digits (like 4 then 5) qualify too.",
                       rule="pc-digit")
            return
        raise RuntimeError("digits")

    def seq(n=20):
        while True:
            a = [rng.choice(list("BCDFGHJKLMNPRSTVWZ") * 2 + list("AEIOU") + list("2345678") + SYMB) for _ in range(n)]
            if sum(c.isdigit() for c in a) >= 4 and sum(c in SYMB for c in a) >= 4 and sum(c in VOW for c in a) >= 2:
                return a

    kind = lambda c: "digit" if c.isdigit() else "symbol" if c in SYMB else "vowel" if c in VOW else "consonant"
    is_ = {"digit": lambda c: c.isdigit(), "symbol": lambda c: c in SYMB, "vowel": lambda c: c in VOW,
           "consonant": lambda c: c.isalpha() and c not in VOW, "letter": lambda c: c.isalpha()}

    def adj(band, level, rule):
        for _ in range(500):
            a = seq(18)
            x, y = rng.sample(["digit", "symbol", "letter", "vowel"], 2)
            if {x, y} == {"letter", "vowel"}:
                continue
            key = sum(1 for i in range(len(a) - 1) if is_[x](a[i]) and is_[y](a[i + 1]))
            rev = sum(1 for i in range(1, len(a)) if is_[x](a[i]) and is_[y](a[i - 1]))
            if key == rev or key == 0:
                continue
            stem = f"Look at the sequence:\n\n{' '.join(a)}\n\nHow many {x}s are immediately followed by a {y}?"
            if X.echo(PCT, stem):
                continue
            hits = [f"{a[i]}{a[i + 1]}" for i in range(len(a) - 1) if is_[x](a[i]) and is_[y](a[i + 1])]
            X.mcq(PCT, band, level, stem, key, [(rev, f"counted {x}s immediately preceded by a {y}"), (key + 1, "counted one extra"),
                                                *count_fallback(key, "missed one"), (key + rev, "counted both sides")],
                  [f"Scan left to right for a {x} with a {y} right after it: {', '.join(hits)}.", f"Count = {key}."],
                  "Check each element and its right-hand neighbour", "'Followed by' means the element on the right.", rule=rule)
            return
        raise RuntimeError(rule)

    def tri(band, level, rule, compound=False):
        for _ in range(2000):
            a = seq(22)
            p, m, nx = (rng.choice(list(is_)) for _ in range(3))
            if len({p, m, nx}) < 2:
                continue
            f = lambda i: is_[p](a[i - 1]) and is_[m](a[i]) and is_[nx](a[i + 1])
            if compound:
                p2, m2, n2 = (rng.choice(list(is_)) for _ in range(3))
                g = lambda i: is_[p2](a[i - 1]) and is_[m2](a[i]) and is_[n2](a[i + 1])
                key = sum(1 for i in range(1, len(a) - 1) if f(i) or g(i))
                both = sum(1 for i in range(1, len(a) - 1) if f(i) and g(i))
                one = sum(1 for i in range(1, len(a) - 1) if f(i))
                if key < 2 or both == 0 or one == key:
                    continue
                q = (f"How many elements are either (a) a {m} with a {p} just before it and a {nx} just after it, or (b) a {m2} with a {p2} just before "
                     f"it and a {n2} just after it? (Count an element once even if it fits both.)")
                wr = [(key + both, "counted elements that fit both descriptions twice"), (one, "counted only description (a)"),
                      *count_fallback(key, "missed one")]
            else:
                key = sum(1 for i in range(1, len(a) - 1) if f(i))
                swap = sum(1 for i in range(1, len(a) - 1) if is_[nx](a[i - 1]) and is_[m](a[i]) and is_[p](a[i + 1]))
                if key == 0 or swap == key:
                    continue
                q = f"How many {m}s have a {p} immediately before them and a {nx} immediately after them?"
                wr = [(swap, "swapped 'before' and 'after'"), (key + 1, "counted one extra"), *count_fallback(key, "missed one"),
                      (sum(1 for i in range(1, len(a)) if is_[p](a[i - 1]) and is_[m](a[i])), "checked only the element before")]
            stem = f"Look at the sequence:\n\n{' '.join(a)}\n\n{q}"
            if X.echo(PCT, stem):
                continue
            X.mcq(PCT, band, level, stem, key, wr,
                  ["Check each element from the second to the second-last with its two neighbours.",
                   "Qualifying elements at places: " + ", ".join(str(i + 1) for i in range(1, len(a) - 1) if f(i) or (compound and g(i))) + ".", f"Count = {key}."],
                  "Element qualifies only if both neighbours match", "Before = left neighbour, after = right neighbour.", rule=rule)
            return
        raise RuntimeError(rule)

    def position(band, level, rule, remove=False):
        for _ in range(500):
            a = seq(20)
            b = [c for c in a if c not in SYMB] if remove else a
            m, k = rng.randint(5, 10), rng.randint(2, 6)
            dirn = rng.choice(["left", "right"])
            idx = len(b) - m  # 0-based index of m-th from right
            idx2 = idx - k if dirn == "left" else idx + k
            if not (0 <= idx2 < len(b)) or not (0 <= idx - k < len(b)) or not (0 <= idx + k < len(b)):
                continue
            key = b[idx2]
            wrong_dir = b[idx + k] if dirn == "left" else b[idx - k]
            from_left = b[m - 1 + (k if dirn == "right" else -k)] if 0 <= m - 1 + (k if dirn == "right" else -k) < len(b) else None
            raw = a[len(a) - m + (k if dirn == "right" else -k)] if remove and 0 <= len(a) - m + (k if dirn == "right" else -k) < len(a) else None
            cands = [(c, e) for c, e in [(wrong_dir, "moved in the wrong direction"), (raw, "did not remove the symbols first"),
                                         (from_left, "counted the starting element from the left"),
                                         (b[idx2 + 1] if idx2 + 1 < len(b) else b[idx2 - 2], "one place off"),
                                         (b[idx2 - 1], "one place off")] if c and c != key]
            q = (f"If every symbol is removed from the sequence, which element will be {nth(k)} to the {dirn} of the {nth(m)} element from the right?" if remove
                 else f"Which element is {nth(k)} to the {dirn} of the {nth(m)} element from the right end?")
            stem = f"Look at the sequence:\n\n{' '.join(a)}\n\n{q}"
            if len({c for c, _ in cands}) < 3 or X.echo(PCT, stem):
                continue
            X.mcq(PCT, band, level, stem, key, cands,
                  ([f"After removing symbols: {' '.join(b)}."] if remove else []) +
                  [f"The {nth(m)} element from the right is {b[idx]}.", f"Moving {k} to the {dirn} gives {key}."],
                  "Fix the reference element first, then move", "'From the right' counts from the right end; 'to the left' moves towards the start.",
                  rule=rule)
            return
        raise RuntimeError(rule)

    def same_pos(band, level):
        w = next(wi)
        s = "".join(sorted(w))
        key = sum(1 for a, b in zip(w, s) if a == b)
        rs = "".join(sorted(w, reverse=True))
        rk = sum(1 for a, b in zip(w, rs) if a == b)
        X.mcq(PCT, band, level, f"If the letters of the word {w} are rearranged in alphabetical order from left to right, how many letters will stay in the same place?",
              key, [(rk, "arranged in reverse alphabetical order"), (key + 1, "counted one letter that moves"), (key + 2, "counted repeated letters twice"),
                    *count_fallback(key, "missed a letter that stays")],
              [f"{w} → {s}.", "Places that match: " + (", ".join(f"{a} (place {i + 1})" for i, (a, b) in enumerate(zip(w, s)) if a == b) or "none") + ".",
               f"Count = {key}."], "Write both orders one above the other and compare place by place", "Compare places, not just letters.",
              rule="pc-same-place")

    for _ in range(4):
        word_pairs(1, "L1", False, True)
    for _ in range(4):
        adj(1, "L1", "pc-adjacent")
    for _ in range(4):
        word_pairs(1, "L2", True, False)
    for _ in range(4):
        digit_pairs(1, "L2")
    for _ in range(4):
        tri(2, "L2", "pc-neighbours")
    for _ in range(4):
        position(2, "L2", "pc-position")
    for _ in range(4):
        same_pos(2, "L3")
    for _ in range(4):
        position(2, "L3", "pc-position-remove", remove=True)
    for _ in range(4):
        digit_pairs(3, "L3", transform=True)
    for _ in range(4):
        tri(3, "L3", "pc-neighbours-either", compound=True)


num_items()
wrong_items()
alpha_items()
aln_items()
pct_items()
X.finish()
