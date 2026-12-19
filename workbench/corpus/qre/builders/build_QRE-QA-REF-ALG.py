"""QRE-QA-REF-ALG builder (QA-REF-1): Algebra — 5 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every stem, figure and
distractor here is original. Each distractor carries the error that produces it. Root-comparison keys
come from qab_common.relation over every root pair; inequality counts are brute-forced.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("ALG")
nm = Names(19)

AI = "qa-algebraic-identities-and-factorisation-e8595f7a"
IN = "qa-inequalities-and-relationship-determination-a6a6a638"
LE = "qa-linear-equations-in-one-and-two-variables-dbd6b335"
QR = "qa-quadratic-equations-root-comparison-x-vs-y-03936368"
SE = "qa-simultaneous-equations-from-word-conditions-29e84158"


def nf(x):
    x = F(x)
    return n(x) if (x * 100).denominator == 1 else fr(x)


def sg(v):
    """Signed number text with a true minus sign."""
    v = F(v)
    return ("−" if v < 0 else "") + nf(abs(v))


def pos(c):
    return [x for x in c if isinstance(x[0], str) or x[0] > 0]


def fac(p):
    return f"(x {'+' if p > 0 else '−'} {abs(p)})"


# ════════════════════════ Identities and factorisation ════════════════════════
def ai():
    M = AI
    # B1 · L1
    for s, p in [(9, 14), (11, 24), (7, 10), (13, 30)]:
        key = s * s - 2 * p
        X.mcq(M, 1, "L1", f"If a + b = {s} and ab = {p}, find a² + b².", key,
              [(s * s + 2 * p, "added 2ab"), (s * s - p, "subtracted ab once"), (s * s - 4 * p, "used (a − b)²"), (2 * s - p, "doubled instead of squaring")],
              [f"a² + b² = (a + b)² − 2ab", f"= {s * s} − {2 * p} = {key}"], "a² + b² = (a + b)² − 2ab", "Subtract 2ab, not ab.", fmt=n)
    for a, b in [(103, 97), (205, 195), (52, 48), (1004, 996)]:
        m, d = (a + b) // 2, (a - b) // 2
        key = a * b
        X.mcq(M, 1, "L1", f"Use an identity to evaluate {a} × {b}.", key,
              [(m * m + d * d, "added the square of the gap"), (m * m - d, "subtracted the gap, not its square"), (m * m - 2 * d * d, "doubled the square of the gap"),
               (m * m, "ignored the gap")],
              [f"{a} × {b} = ({m} + {d})({m} − {d}) = {m}² − {d}²", f"= {n(m * m)} − {d * d} = {n(key)}"], "(m + d)(m − d) = m² − d²", "The correction is d², not d.", fmt=n)
    # B1 · L2
    for p, q in [(-3, 8), (5, -9), (-4, -7), (6, 11)]:
        b, c = p + q, p * q
        expr = f"x²{' + ' if b > 0 else ' − '}{abs(b) if abs(b) != 1 else ''}x{' + ' if c > 0 else ' − '}{abs(c)}"
        X.mcq(M, 1, "L2", f"Factorise {expr}.", fac(p) + fac(q),
              [(fac(-p) + fac(-q), "reversed both signs"), (fac(p) + fac(-q), "reversed one sign"), (fac(-p) + fac(q), "reversed the other sign")],
              [f"Need two numbers with product {c} and sum {b}: {p} and {q}", f"= {fac(p)}{fac(q)}"], "x² + (p + q)x + pq = (x + p)(x + q)",
              "Check both the sum and the product.", kind="conceptual")
    for k in [5, 7, 4, 9]:
        X.mcq(M, 1, "L2", f"If x + 1/x = {k}, find x² + 1/x².", k * k - 2,
              [(k * k + 2, "added the cross term"), (k * k, "dropped the cross term"), (2 * k, "doubled instead of squaring"), (k * k - 1, "subtracted 1")],
              [f"(x + 1/x)² = x² + 2 + 1/x²", f"x² + 1/x² = {k * k} − 2 = {k * k - 2}"], "x² + 1/x² = (x + 1/x)² − 2", "The middle term is 2 × x × 1/x = 2.", fmt=n)
    # B2 · L2
    for k in [6, 4, 2, 5]:
        X.mcq(M, 2, "L2", f"If x − 1/x = {k}, find x³ − 1/x³.", k ** 3 + 3 * k,
              [(k ** 3 - 3 * k, "used the sign for x + 1/x"), (k ** 3, "dropped the 3k term"), (k ** 3 + k, "added k, not 3k"), (3 * k, "kept only the 3k term")],
              [f"x³ − 1/x³ = (x − 1/x)³ + 3(x − 1/x)", f"= {k ** 3} + {3 * k} = {k ** 3 + 3 * k}"], "a³ − b³ = (a − b)³ + 3ab(a − b), with ab = 1",
              "For the difference the 3k term is added.", fmt=n)
    for s, p in [(5, 6), (7, 12), (6, 8), (9, 20)]:
        key = s ** 3 - 3 * p * s
        X.mcq(M, 2, "L2", f"If a + b = {s} and ab = {p}, find a³ + b³.", key,
              pos([(s ** 3 + 3 * p * s, "added 3ab(a + b)"), (s ** 3 - 3 * p, "dropped the (a + b) factor"), (s ** 3 - p * s, "used ab(a + b) once"), (s * (s * s - p), "used a² − ab + b² as s² − ab")]),
              [f"a³ + b³ = (a + b)³ − 3ab(a + b)", f"= {s ** 3} − 3 × {p} × {s} = {key}"], "a³ + b³ = s³ − 3ps", "The correction term carries the factor s.", fmt=n)
    # B2 · L3
    for s, q in [(10, 31), (12, 47), (9, 26), (15, 74)]:
        key = s * s - 2 * q
        X.mcq(M, 2, "L3", f"If a + b + c = {s} and ab + bc + ca = {q}, find a² + b² + c².", key,
              pos([(s * s + 2 * q, "added 2(ab + bc + ca)"), (s * s - q, "subtracted the pair sum once"), (s * s - 4 * q, "subtracted it four times"), (s * s - 3 * q, "subtracted it three times")]),
              [f"(a + b + c)² = a² + b² + c² + 2(ab + bc + ca)", f"a² + b² + c² = {s * s} − {2 * q} = {key}"], "Σa² = (Σa)² − 2Σab", "Twice the pair sum.", fmt=n)
    for s, q in [(10, 31), (12, 47), (9, 26), (15, 74)]:
        key = s * (s * s - 3 * q)
        X.mcq(M, 2, "L3", f"If a + b + c = {s} and ab + bc + ca = {q}, find a³ + b³ + c³ − 3abc.", key,
              pos([(s * (s * s - 2 * q), "used Σa² for the second factor"), (s ** 3 - 3 * q, "dropped the factor (a + b + c)"), (s * (s * s - q), "subtracted the pair sum once"),
                   (s * s - 3 * q, "forgot to multiply by a + b + c")]),
              [f"a³ + b³ + c³ − 3abc = (a + b + c)(Σa² − Σab)", f"Σa² − Σab = {s * s} − 3 × {q} = {s * s - 3 * q}", f"× {s} = {key}"],
              "(a + b + c)[(a + b + c)² − 3(ab + bc + ca)]", "Σa² − Σab = s² − 3q.", fmt=n)
    # B3 · L3
    for i, (a, d) in enumerate([(2, 3), (3, 8), (4, 15), (5, 24)]):
        assert a * a - d == 1
        k = 2 * a
        stem = f"If x = {a} + √{d}, find x² + 1/x²."
        steps = [f"1/x = {a} − √{d} (since ({a} + √{d})({a} − √{d}) = 1)", f"x + 1/x = {k}", f"x² + 1/x² = {k}² − 2 = {k * k - 2}"]
        frm, trap = "Rationalise 1/x, then use (x + 1/x)² − 2", "Find x + 1/x first; do not square the surd directly."
        if i < 2:
            X.tita(M, 3, "L3", stem, k * k - 2, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, k * k - 2, [(k * k, "dropped the −2"), (k * k + 2, "added 2"), (2 * k, "doubled x + 1/x"), (2 * (a * a + d), "squared only x")], steps, frm, trap, fmt=n)
    for r, co in [(1, (1, -6, None, -6)), (3, (1, -5, None, -3)), (-1, (1, 4, None, 2)), (2, (2, None, 6, -32))]:
        # P(x) = c3 x³ + c2 x² + c1 x + c0 with one coefficient k unknown; P(r) = 0
        idx = co.index(None)
        known = sum(c * r ** (3 - j) for j, c in enumerate(co) if c is not None)
        key = F(-known, r ** (3 - idx))
        assert key.denominator == 1
        def ptxt(cs):
            out = ""
            for j, c in enumerate(cs):
                pw = 3 - j
                v = "x³" if pw == 3 else "x²" if pw == 2 else "x" if pw == 1 else ""
                if c is None:
                    out += (" + " if out else "") + f"k{v}"
                    continue
                s_ = "−" if c < 0 else "+"
                body = (str(abs(c)) if (abs(c) != 1 or not v) else "") + v
                out += (("−" if c < 0 else "") + body) if not out else f" {s_} {body}"
            return out
        knr = sum(c * (-r) ** (3 - j) for j, c in enumerate(co) if c is not None)
        X.mcq(M, 3, "L3", f"(x {'−' if r > 0 else '+'} {abs(r)}) is a factor of {ptxt(co)}. Find k.", key,
              [(F(-knr, (-r) ** (3 - idx)), f"substituted x = {sg(-r)}"), (-key, "dropped a sign"), (F(-known, r ** (3 - idx)) + 1, "solved P(r) = 1"), (F(known, 1), "stopped before isolating k")],
              [f"Factor theorem: P({sg(r)}) = 0", f"Known terms give {sg(known)}; k × {sg(r ** (3 - idx))} = {sg(-known)}", f"k = {sg(key)}"],
              "(x − r) | P(x) ⇔ P(r) = 0", "Substitute the root r, not −r.", fmt=sg)


# ════════════════════════ Inequalities and relationships ════════════════════════
def count_int(lo, hi, pred):
    return sum(1 for x in range(lo, hi) if pred(x))


def ineq():
    M = IN
    # B1 · L1
    for a, p, q, b in [(-7, 3, 2, 20), (-4, 2, 5, 19), (1, 4, -3, 30), (-9, 5, 1, 26)]:
        pred = lambda x: a <= p * x + q < b
        key = count_int(-100, 100, pred)
        X.mcq(M, 1, "L1", f"How many integers x satisfy {sg(a)} ≤ {p}x {'+' if q > 0 else '−'} {abs(q)} < {b}?", key,
              [(count_int(-100, 100, lambda x: a <= p * x + q <= b), "included the upper end"), (count_int(-100, 100, lambda x: a < p * x + q < b), "excluded the lower end"),
               (key + 2, "counted both end points of the range"), (F(b - a, p), "divided the width by the coefficient")],
              [f"{nf(F(a - q, p))} ≤ x < {nf(F(b - q, p))}", f"Integers: {key}"], "Isolate x, then count integers", "Watch which end is included.", fmt=nf)
    for p, q, r, s in [(5, 7, 3, 9), (7, 4, 4, 17), (6, 11, 2, 9), (9, 2, 5, 31)]:
        bnd = F(s + q, p - r)
        key = math.floor(bnd) + 1
        X.mcq(M, 1, "L1", f"What is the smallest integer x for which {p}x − {q} > {r}x + {s}?", key,
              [(math.floor(bnd) if math.floor(bnd) != key else key - 1, "allowed equality"), (math.ceil(F(s - q, p - r)) if math.ceil(F(s - q, p - r)) != key else key + 2, "moved −" + str(q) + " without changing sign"),
               (key + 1, "skipped the first valid integer"), (-key, "flipped the inequality")],
              [f"{p - r}x > {s + q} ⇒ x > {nf(bnd)}", f"Smallest integer: {key}"], "Collect x terms, divide by a positive number", "Strict '>' excludes the boundary.", fmt=n)
    # B1 · L2
    for p, q, r in [(3, 4, 19), (4, 7, -21), (5, 2, 27), (2, 9, 1)]:
        bnd = F(q - r, p)
        key = math.floor(bnd)
        X.mcq(M, 1, "L2", f"What is the greatest integer x for which −{p}x + {q} ≥ {sg(r)}?", key,
              [(-key if -key != key else key + 1, "did not flip the inequality"), (math.ceil(F(r - q, p)) if math.ceil(F(r - q, p)) != key else key - 1, "solved −px ≥ r − q without flipping"),
               (key + 1, "rounded up"), (key - 1, "took the next integer down")],
              [f"−{p}x ≥ {sg(r - q)} ⇒ x ≤ {nf(bnd)} (sign flips when dividing by −{p})", f"Greatest integer: {key}"], "Dividing by a negative flips the inequality",
              "Flip the sign when dividing by a negative.", fmt=sg)
    for xl, xh, yl, yh in [(2, 7, 3, 9), (-3, 4, 1, 6), (5, 12, -2, 4), (0, 9, 2, 8)]:
        xs, ys = range(xl + 1, xh), range(yl + 1, yh)
        key = max(x - y for x in xs for y in ys)
        X.mcq(M, 1, "L2", f"x and y are integers with {sg(xl)} < x < {xh} and {sg(yl)} < y < {yh}. What is the greatest possible value of x − y?", key,
              [(xh - yl, "used the excluded end points"), (max(xs) - max(ys), "took both maxima"), (xh - 1 - yl, "excluded only x's end"), (min(xs) - min(ys), "took both minima")],
              [f"Largest x = {max(xs)}, smallest y = {min(ys)}", f"x − y = {key}"], "Maximise x − y: largest x, smallest y", "Strict bounds exclude the end points.", fmt=sg)
    # B2 · L2
    for a, b, c, d, e, f_ in [(3, -7, 2, 2, 5, 21), (4, 1, 13, 3, -2, 25), (5, -3, 7, 2, 7, 33), (2, 5, 9, 4, -1, 35)]:
        p1 = lambda x: a * x + b > c
        p2 = lambda x: d * x + e <= f_
        key = count_int(-100, 100, lambda x: p1(x) and p2(x))
        X.mcq(M, 2, "L2", f"How many integers satisfy both {a}x {'+' if b > 0 else '−'} {abs(b)} > {c} and {d}x {'+' if e > 0 else '−'} {abs(e)} ≤ {f_}?", key,
              [(key + 1, "included the strict end"), (key - 1, "excluded the closed end"), (count_int(-20, 40, lambda x: p1(x) or p2(x)) if count_int(-20, 40, lambda x: p1(x) or p2(x)) < 60 else key + 2, "counted either condition"),
               (key + 2, "counted both end points")],
              [f"First: x > {nf(F(c - b, a))}; second: x ≤ {nf(F(f_ - e, d))}", f"Integers in between: {key}"], "Intersect the two ranges", "'Both' means the overlap.", fmt=n)
    for r1, r2 in [(2, 5), (-3, 2), (1, 7), (-6, -1)]:
        sols = [x for x in range(-50, 50) if (x - r1) * (x - r2) < 0]
        key = sum(sols)
        b, c = -(r1 + r2), r1 * r2
        X.mcq(M, 2, "L2", f"Find the sum of all integers x with {poly(1, b, c)[:-4]} < 0.", key,
              [(sum(sols) + r1 + r2, "included the roots"), (r1 + r2, "added the roots only"), (sum(x for x in range(-50, 50) if (x - r1) * (x - r2) > 0 and abs(x) < 10), "took the outside region"),
               (len(sols), "counted instead of adding")],
              [f"Roots {sg(r1)} and {sg(r2)}; the expression is negative between them", f"Integers {', '.join(sg(v) for v in sols)} sum to {sg(key)}"], "Quadratic < 0 between the roots",
              "Roots make the expression zero, not negative.", fmt=sg)
    # B2 · L3
    for a, b in [(5, 7), (3, 11), (7, 5), (1, 13)]:
        sols = [x for x in range(-100, 100) if abs(2 * x - a) < b]
        key = len(sols)
        X.mcq(M, 2, "L3", f"How many integers x satisfy |2x − {a}| < {b}?", key,
              [(len([x for x in range(-100, 100) if abs(2 * x - a) <= b]), "allowed equality"), (2 * b - 1, "counted values of 2x, not x"), (b, "took b as the count"),
               (len([x for x in range(-100, 100) if abs(x - a) < b]), "dropped the 2")],
              [f"−{b} < 2x − {a} < {b} ⇒ {nf(F(a - b, 2))} < x < {nf(F(a + b, 2))}", f"Count = {key}"], "|u| < b ⇔ −b < u < b", "Divide every part by 2.", fmt=n)
    for (r1, r2), q2, txt in [((4, 5), 4, "4"), ((-3, 6), 2, "2"), ((7, 9), 9, "9"), ((-2, -8), -2, "−2")]:
        a, b, c = quad_from_roots(r1, r2)
        key = relation([r1, r2], [q2], QREL)
        wr = [(l, "did not test every root against Quantity II") for l in QREL if l != key]
        wr = [(relation([-r1, -r2], [q2], QREL), "reversed the signs of the roots")] + [(relation([max(r1, r2)], [q2], QREL), "compared only the larger root")] + wr
        X.mcq(M, 2, "L3", f"Quantity I: the roots of {poly(a, b, c)}\nQuantity II: {txt}\n\nHow do the two quantities compare?", key,
              [w for w in wr if w[0] != key], [f"Roots of I: {sg(r1)}, {sg(r2)}", f"Each compared with {txt} ⇒ {key}"], "Compare every root with Quantity II",
              "One root equal to II makes it ≥ or ≤, not >.", kind="conceptual")
    # B3 · L3
    S = {
        "a < b < 0": lambda a, b: a < b < 0, "0 < a < b": lambda a, b: 0 < a < b, "a < 0 < b": lambda a, b: a < 0 < b, "b < a < 0": lambda a, b: b < a < 0}
    ST = [("1/a > 1/b", lambda a, b: F(1, a) > F(1, b)), ("a² > b²", lambda a, b: a * a > b * b), ("ab > 0", lambda a, b: a * b > 0), ("a − b > 0", lambda a, b: a - b > 0),
          ("a/b > 1", lambda a, b: F(a, b) > 1), ("a + b > 0", lambda a, b: a + b > 0), ("a³ < b³", lambda a, b: a ** 3 < b ** 3), ("b/a < 1", lambda a, b: F(b, a) < 1),
          ("1/a < 1/b", lambda a, b: F(1, a) < F(1, b)), ("a² < b²", lambda a, b: a * a < b * b), ("ab < 0", lambda a, b: a * b < 0), ("a + b < 0", lambda a, b: a + b < 0),
          ("a/b < 1", lambda a, b: F(a, b) < 1), ("b/a > 1", lambda a, b: F(b, a) > 1)]
    grid = [(a, b) for a in range(-9, 10) for b in range(-9, 10) if a and b]
    for cond, picks in [("a < b < 0", (0, 2, 3, 5)), ("0 < a < b", (6, 1, 3, 4)), ("a < 0 < b", (0, 1, 2, 5)), ("b < a < 0", (7, 1, 3, 4))]:
        pts = [t for t in grid if S[cond](*t)]
        always = [s_ for s_ in ST if all(s_[1](*t) for t in pts)]
        fails = [s_ for s_ in ST if s_ not in always]
        assert always and len(fails) >= 3, cond
        kpick = always[picks[0] % len(always)]
        chosen = [kpick] + [fails[(picks[1] + j) % len(fails)] for j in range(3)]
        assert len({c[0] for c in chosen}) == 4
        key = kpick[0]
        wr = []
        for s_ in chosen:
            if s_[0] == key:
                continue
            bad = next(t for t in pts if not s_[1](*t))
            wr.append((s_[0], f"fails for a = {bad[0]}, b = {bad[1]}"))
        X.mcq(M, 3, "L3", f"Given {cond}, which statement must be true?", key, wr,
              [f"Test each statement against every case of {cond}", f"Only '{key}' never fails"], "Must-be-true: no counter-example", "One counter-example rules a statement out.",
              kind="conceptual")
    for i, (p, q, N_) in enumerate([(2, 3, 30), (3, 4, 40), (2, 5, 36), (3, 5, 45)]):
        key = sum(1 for x in range(1, N_) for y in range(1, N_) if p * x + q * y <= N_)
        stem = f"How many pairs of positive integers (x, y) satisfy {p}x + {q}y ≤ {N_}?"
        steps = [f"For each y from 1 to {(N_ - p) // q}, x runs from 1 to ⌊({N_} − {q}y)/{p}⌋", f"Total = {key}"]
        frm, trap = "Fix one variable, count the other", "Both variables start at 1, not 0."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [(sum(1 for x in range(0, N_) for y in range(0, N_) if p * x + q * y <= N_), "allowed zero"),
                                         (sum(1 for x in range(1, N_) for y in range(1, N_) if p * x + q * y < N_), "excluded the equality"),
                                         (sum(1 for x in range(1, N_) for y in range(1, N_) if p * x + q * y == N_), "counted only the equality"), (key + 1, "miscounted by one")],
                  steps, frm, trap, fmt=n)


# ════════════════════════ Linear equations ════════════════════════
def le():
    M = LE
    # B1 · L1
    for a, b, c, d, x0 in [(5, 3, 2, 4, 6), (7, 2, 3, 5, 4), (4, 6, 1, 2, 9), (6, 1, 4, 3, 8)]:
        e = a * (x0 - b) - c * (x0 - d)
        x = F(e + a * b - c * d, a - c)
        assert x.denominator == 1
        X.mcq(M, 1, "L1", f"Solve {a}(x − {b}) − {c}(x − {d}) = {e}.", x,
              [(F(e + a * b + c * d, a - c), f"expanded −{c}(x − {d}) as −{c}x − {c * d}"), (F(e - a * b - c * d, a - c), "moved the constants with the wrong sign"),
               (F(e + a * b - c * d, a + c), "added the x coefficients"), (x + 1, "slipped by one")],
              [f"{a}x − {a * b} − {c}x + {c * d} = {e}", f"{a - c}x = {e + a * b - c * d} ⇒ x = {nf(x)}"], "Expand, collect, divide", "−c × −d = +cd.", fmt=sg)
    for p, q, r in [(3, 4, 14), (2, 5, 21), (4, 6, 15), (3, 7, 20)]:
        key = F(r * p * q, p + q)
        X.mcq(M, 1, "L1", f"If x/{p} + x/{q} = {r}, find x.", key,
              [(F(r * (p + q), 1), "multiplied by p + q"), (r * p * q, "multiplied by pq only"), (F(r * (p + q), p * q), "inverted the coefficient"), (F(r * p * q, p + q + 1), "miscounted the LCM")],
              [f"x({q} + {p})/{p * q} = {r}", f"x = {r} × {p * q}/{p + q} = {nf(key)}"], "Combine over the LCM", "Divide by the combined coefficient.", fmt=nf)
    # B1 · L2
    for x, y, (a, b), (d, e) in [(3, 5, (2, 3), (4, -1)), (4, -2, (3, 2), (1, -4)), (7, 2, (1, 5), (3, -2)), (-1, 6, (5, 2), (2, 1))]:
        c, f_ = a * x + b * y, d * x + e * y
        X.mcq(M, 1, "L2", f"If {a}x + {b}y = {c} and {d}x {'+' if e > 0 else '−'} {abs(e)}y = {f_}, find x + y.", x + y,
              [(x - y, "found x − y"), (x * y, "multiplied the values"), (x + y + 1, "slipped by one"), (2 * x + y, "counted x twice")],
              [f"Eliminate one variable: x = {x}, y = {y}", f"x + y = {x + y}"], "Elimination or substitution", "Check both equations with the values.", fmt=sg)
    for a, b, d in [(4, 6, 9), (2, 5, 10), (6, 4, 6), (3, 7, 14)]:
        k = F(a * d, b)
        assert k.denominator == 1
        X.mcq(M, 1, "L2", f"For what value of k do kx + {d}y = 7 and {a}x + {b}y = 11 have no solution?", k,
              [(F(b * d, a), "inverted the ratio"), (F(a * b, d), "matched the wrong coefficients"), (k + 1, "slipped by one"), (F(a * 7, 11), "matched the constants")],
              [f"No solution: k/{a} = {d}/{b} ≠ 7/11", f"k = {nf(k)}"], "Parallel lines: a₁/a₂ = b₁/b₂ ≠ c₁/c₂", "Coefficients in proportion, constants not.", fmt=nf)
    # B2 · L2
    for a, b, c, d, x in [(5, 3, 2, 4, 13), (7, 2, 3, 5, 11), (3, 4, 6, 5, 9), (9, 2, 4, 3, 7)]:
        e = F(x + a, b) - F(x - c, d)
        X.mcq(M, 2, "L2", f"Solve (x + {a})/{b} − (x − {c})/{d} = {nf(e)}.", x,
              [(F(e - F(a, b) + F(c, d), F(1, b) - F(1, d)), "subtracted −c as −c"), (F(e - F(a, b) - F(c, d), F(1, b) + F(1, d)), "added the x terms"),
               (x + b, "slipped by the denominator"), (F(e * b * d, 1), "cleared denominators on one side only")],
              [f"Multiply by {b * d // math.gcd(b, d)} and collect", f"x = {x}"], "Clear fractions with the LCM", "The minus applies to the whole second fraction.", fmt=sg)
    for x, y, z in [(4, 7, 2), (5, 3, 9), (8, 1, 6), (2, 11, 5)]:
        p, q, r = x + y, y + z, z + x
        X.mcq(M, 2, "L2", f"If x + y = {p}, y + z = {q} and z + x = {r}, find x.", x,
              [(F(p + q + r, 2), "gave x + y + z"), (F(p + q - r, 2), "found y"), (F(q + r - p, 2), "found z"), (p - r, "subtracted two equations")],
              [f"x + y + z = ({p} + {q} + {r})/2 = {nf(F(p + q + r, 2))}", f"x = {nf(F(p + q + r, 2))} − {q} = {x}"], "Add all three, halve, subtract", "Subtract the equation without x.", fmt=n)
    # B2 · L3
    for a, b, c, mult in [(3, 2, 5, 2), (4, 6, 9, 3), (2, 5, 7, 4), (5, 3, 8, 2)]:
        k, m = a * mult, c * mult
        X.mcq(M, 2, "L3", f"kx + {b * mult}y = m and {a}x + {b}y = {c} have infinitely many solutions. Find k + m.", k + m,
              [(k - m if k - m > 0 else m - k, "subtracted instead of adding"), (a + c, "kept the second equation's numbers"), (k * m, "multiplied"), (k + m + mult, "added the factor")],
              [f"Same line: second equation × {mult}", f"k = {k}, m = {m} ⇒ k + m = {k + m}"], "Coincident lines: all three ratios equal", "Constants must scale too.", fmt=n)
    for u, v, (a, b), (d, e) in [(F(1, 2), F(1, 3), (4, 3), (6, -6)), (F(1, 4), F(1, 5), (8, 10), (4, -5)), (F(1, 3), F(1, 6), (6, 12), (9, -6)), (F(1, 5), F(1, 2), (10, 4), (5, 6))]:
        c, f_ = a * u + b * v, d * u + e * v
        x, y = 1 / u, 1 / v
        X.mcq(M, 2, "L3", f"If {a}/x + {b}/y = {nf(c)} and {d}/x {'+' if e > 0 else '−'} {abs(e)}/y = {nf(f_)}, find x + y.", x + y,
              [(u + v, "gave 1/x + 1/y"), (x * y, "multiplied x and y"), (F(1, u + v), "inverted the sum"), (x - y if x > y else y - x, "subtracted")],
              [f"Put p = 1/x, q = 1/y: p = {fr(u)}, q = {fr(v)}", f"x = {nf(x)}, y = {nf(y)} ⇒ x + y = {nf(x + y)}"], "Substitute reciprocals", "Invert back at the end.", fmt=nf)
    # B3 · L3
    for i, (x, y, a, b) in enumerate([(1, 2, 3, 4), (2, -1, 5, 3), (3, 1, 2, 7), (-2, 3, 4, 5)]):
        c1 = a * x + 2 * y
        c2 = 3 * x + b * y
        stem = f"The equations px + 2y = {c1} and 3x + qy = {c2} have the solution x = {sg(x)}, y = {sg(y)}. Find p + q."
        steps = [f"p × {sg(x)} + {2 * y} = {c1} ⇒ p = {a}", f"{3 * x} + q × {sg(y)} = {c2} ⇒ q = {b}", f"p + q = {a + b}"]
        frm, trap = "Substitute the given solution and solve each equation", "Substitute both values into each equation."
        if i < 2:
            X.tita(M, 3, "L3", stem, a + b, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, a + b, [(a * b, "multiplied"), (a - b if a > b else b - a, "subtracted"), (F(c1 - 2 * y, 1) + F(c2 - 3 * x, 1), "forgot to divide by x and y"),
                                             (a + b + 1, "slipped by one")], steps, frm, trap, fmt=n)
    for a, b, c in [(3, 5, 61), (4, 7, 100), (5, 3, 77), (2, 9, 85)]:
        sols = [(x, y) for x in range(1, c) for y in range(1, c) if a * x + b * y == c]
        X.mcq(M, 3, "L3", f"How many pairs of positive integers (x, y) satisfy {a}x + {b}y = {c}?", len(sols),
              [(len([(x, y) for x in range(0, c + 1) for y in range(0, c + 1) if a * x + b * y == c]), "allowed zero"), (len(sols) + 1, "counted an extra step"),
               (c // (a * b), "divided by ab"), (len(sols) - 1 if len(sols) > 1 else len(sols) + 2, "missed an end solution"),
               (len(range(1, (c - 1) // b + 1)), "counted every y without checking x"), (len(sols) + 2, "added both zero cases")],
              [f"One solution: {sols[0]}; others step by ({b}, −{a})", f"Count = {len(sols)}"], "General solution: x = x₀ + bt, y = y₀ − at", "x and y must stay positive.", fmt=n)


# ════════════════════════ Quadratic root comparison ════════════════════════
def qr_item(band, level, xr, yr, label=""):
    a, b, c = quad_from_roots(*xr)
    d, e, f_ = quad_from_roots(*yr)
    key, wr = rel_wrongs(list(xr), list(yr))
    X.mcq(QR, band, level, f"I. {poly(a, b, c)}\nII. {poly(d, e, f_, 'y')}\n\nCompare x and y.", key, wr,
          [f"I: x = {', '.join(sg(r) for r in xr)}", f"II: y = {', '.join(sg(r) for r in yr)}", f"Every pair checked ⇒ {key}"], "Solve both, compare every root pair",
          "A shared root gives ≥ or ≤, not > or <.", kind="conceptual")


def qr():
    for xr, yr in [((5, 6), (2, 4)), ((3, 4), (7, 8)), ((6, 9), (2, 6)), ((2, 7), (8, 10))]:
        qr_item(1, "L1", xr, yr)
    for xr, yr in [((-3, -5), (-6, -8)), ((-2, -4), (-4, -7)), ((-7, -9), (-1, -3)), ((-1, -6), (-6, -10))]:
        qr_item(1, "L1", xr, yr)
    for xr, yr in [((-2, 5), (6, 8)), ((3, -4), (-5, -9)), ((-1, 4), (2, 3)), ((6, -3), (-3, -8))]:
        qr_item(1, "L2", xr, yr)
    for xr, yr in [((4, -4), (5, 7)), ((6, -6), (-7, -9)), ((3, -3), (3, 8)), ((5, -5), (-2, 1))]:
        qr_item(1, "L2", xr, yr)
    for xr, yr in [((F(3, 2), 2), (F(1, 2), 1)), ((F(5, 2), 3), (3, 4)), ((F(-3, 2), -2), (F(-1, 3), -1)), ((F(2, 3), F(3, 2)), (F(3, 2), F(5, 2)))]:
        qr_item(2, "L2", xr, yr)
    for xr, yr in [((F(4, 3), 2), (F(1, 2), F(4, 3))), ((F(-5, 2), -1), (F(-3, 4), F(1, 2))), ((F(7, 2), 4), (F(5, 3), 3)), ((F(-2, 3), F(1, 3)), (F(-5, 2), F(-2, 3)))]:
        qr_item(2, "L2", xr, yr)
    for xr, yr in [((4, 4), (4, 6)), ((-3, -3), (-5, -3)), ((F(5, 2), F(5, 2)), (2, F(5, 2))), ((7, 7), (2, 9))]:
        qr_item(2, "L3", xr, yr)
    for xr, yr in [((F(-7, 3), 3), (F(-7, 3), -4)), ((F(9, 4), F(-1, 2)), (F(5, 2), 3)), ((F(-11, 5), F(-6, 5)), (F(-6, 5), F(4, 5))), ((F(13, 6), F(5, 2)), (F(1, 6), F(13, 6)))]:
        qr_item(2, "L3", xr, yr)
    # B3 · L3: cube / square and mixed forms
    for k, m in [(7, 7), (4, 5), (6, 3), (5, 5)]:
        key = relation([k], [m, -m])
        wr = [(relation([k], [m]), "took only the positive square root"), (relation([-k], [m, -m]), "took a negative cube root"), (relation([k, -k], [m, -m]), "gave x two values")]
        wr += [(l, "did not test every pair") for l in XREL]
        X.mcq(QR, 3, "L3", f"I. x³ = {k ** 3}\nII. y² = {m * m}\n\nCompare x and y.", key, [w for w in wr if w[0] != key],
              [f"x = {k} (one real cube root)", f"y = ±{m}", f"Compare ⇒ {key}"], "A cube has one real root; a square has two", "y² = m² gives y = m or −m.", kind="conceptual")
    for xr, yr in [((F(-1, 2), 6), (F(-1, 2), F(-7, 3))), ((F(3, 5), F(-4, 3)), (F(3, 5), F(9, 5))), ((F(-8, 3), F(-5, 2)), (F(-5, 2), F(-1, 4))), ((F(11, 4), F(7, 2)), (F(-2, 5), F(11, 4)))]:
        qr_item(3, "L3", xr, yr)


# ════════════════════════ Simultaneous equations from words ════════════════════════
def se():
    M = SE
    # B1 · L1
    for N_, pa, pc_, ch in [(60, 120, 70, 25), (45, 150, 90, 18), (80, 100, 40, 35), (72, 200, 120, 30)]:
        tot = (N_ - ch) * pa + ch * pc_
        X.mcq(M, 1, "L1", f"A theatre sold {N_} tickets, adults at ₹{pa} and children at ₹{pc_}, collecting ₹{n(tot)} in all. How many child tickets were sold?", ch,
              [(N_ - ch, "gave the adult tickets"), (tot // pa if tot // pa != ch else ch + 1, "divided the takings by one price"), (F(tot, pa + pc_), "divided by the sum of prices"),
               (ch + 5, "slipped by 5")],
              [f"Let c = children: {pa}({N_} − c) + {pc_}c = {tot}", f"{pa - pc_}c = {N_ * pa - tot} ⇒ c = {ch}"], "Two unknowns: count and total value", "The bigger price belongs to adults.", fmt=nf)
    for tot, m in [(60, 4), (72, 5), (56, 3), (90, 2)]:
        son = F(tot, m + 1)
        assert son.denominator == 1
        p, q = nm(2)
        X.mcq(M, 1, "L1", f"{p} and {q}'s ages add up to {tot} years, and {p} is {m} times as old as {q}. How old is {p}?", m * son,
              [(son, f"gave {q}'s age"), (F(tot * m, m - 1) if m > 1 else tot, "used m − 1 parts"), (F(tot, m), "divided by m"), (tot - m, "subtracted m")],
              [f"{q} = x, {p} = {m}x ⇒ {m + 1}x = {tot}", f"x = {son} ⇒ {p} = {m * son}"], "Total = sum of the parts", "There are m + 1 parts in all.", fmt=n)
    # B1 · L2
    for (a1, b1, c1), (a2, b2, c2), (pp, qq) in [((3, 2, 0), (2, 3, 0), (15, 25)), ((4, 3, 0), (2, 5, 0), (18, 30)), ((5, 2, 0), (3, 4, 0), (12, 20)), ((2, 5, 0), (4, 3, 0), (35, 14))]:
        c1, c2 = a1 * pp + b1 * qq, a2 * pp + b2 * qq
        X.mcq(M, 1, "L2", f"{a1} pens and {b1} notebooks cost ₹{c1}; {a2} pens and {b2} notebooks cost ₹{c2}. What do one pen and one notebook cost together?", pp + qq,
              [(F(c1 + c2, a1 + b1 + a2 + b2), "averaged the totals over all items"), (qq - pp if qq > pp else pp - qq, "subtracted the prices"), (pp, "gave the pen price"), (qq, "gave the notebook price")],
              [f"Solve: pen = ₹{pp}, notebook = ₹{qq}", f"Together ₹{pp + qq}"], "Eliminate one price", "Add only after solving both.", fmt=lambda v: "₹" + nf(v))
    for t, u in [(6, 3), (2, 7), (8, 1), (4, 9)]:
        num, rev = 10 * t + u, 10 * u + t
        d = rev - num
        X.mcq(M, 1, "L2", f"The digits of a two-digit number add up to {t + u}. Reversing the digits {'increases' if d > 0 else 'decreases'} the number by {abs(d)}. Find the number.", num,
              [(rev, "gave the reversed number"), (10 * u + t if d < 0 else num + 9, "swapped the tens and units"), (t * u, "multiplied the digits"), (num + 10, "moved a ten")],
              [f"t + u = {t + u}; 9(u − t) = {d}", f"u − t = {d // 9} ⇒ t = {t}, u = {u}", f"Number = {num}"], "Reversal changes the number by 9(u − t)", "Tens digit first.", fmt=n)
    # B2 · L2
    for p, q, a, b in [(3, 5, 1, 2), (4, 7, 2, 1), (5, 8, 3, 2), (4, 9, 1, 3)]:
        # (p + a)/(q + a) and (p − b)/(q − b) given as reduced fractions
        f1, f2 = F(p + a, q + a), F(p - b, q - b)
        X.mcq(M, 2, "L2", f"Adding {a} to both numerator and denominator of a fraction gives {fr(f1)}; subtracting {b} from both gives {fr(f2)}. Find the fraction.", f"{p}/{q}",
              [(f"{q}/{p}", "inverted the fraction"), (f"{p + a}/{q + a}", "gave the first new fraction"), (f"{p - b}/{q - b}", "gave the second new fraction"), (f"{p + 1}/{q + 1}", "added 1")],
              [f"(x + {a})/(y + {a}) = {fr(f1)}; (x − {b})/(y − {b}) = {fr(f2)}", f"Solve ⇒ x = {p}, y = {q}"], "Cross-multiply both conditions", "The original fraction is not the reduced new one.",
              kind="numerical")
    for nC, two, five in [(40, 25, 15), (52, 30, 22), (36, 11, 25), (60, 44, 16)]:
        V = 2 * two + 5 * five
        X.mcq(M, 2, "L2", f"A box has {nC} coins, all ₹2 or ₹5, worth ₹{V} in total. How many ₹5 coins are there?", five,
              [(two, "gave the ₹2 coins"), (F(V, 5), "divided the value by 5"), (F(V - 2 * nC, 5), "did not divide by the price gap"), (five + 3, "slipped by 3")],
              [f"If all were ₹2: ₹{2 * nC}; extra ₹{V - 2 * nC}", f"Each ₹5 coin adds ₹3 ⇒ {five}"], "Assume all low, then convert", "Divide the surplus by the price gap.", fmt=nf)
    # B2 · L3
    for A, B, k, m, j, pz in [(40, 16, 4, 6, 8, None), (35, 15, 5, 3, 5, None), (50, 20, 10, 4, 10, None), (32, 12, 2, 3, 8, None)]:
        m_ = F(A - k, B - k)
        pz = F(A + j, B + j)
        assert m_.denominator == 1 and pz.denominator == 1
        p, q = nm(2)
        X.mcq(M, 2, "L3", f"{k} years ago {p} was {m_} times as old as {q}. In {j} years {p} will be {pz} times as old as {q}. How old is {p} now?", A,
              [(B, f"gave {q}'s age"), (A - k, f"gave {p}'s age {k} years ago"), (A + j, "gave the future age"), (A + k, "added the years ago")],
              [f"{p} − {k} = {m_}({q} − {k}); {p} + {j} = {pz}({q} + {j})", f"⇒ {q} = {B}, {p} = {A}"], "Write both conditions, then solve", "Shift both ages by the same years.", fmt=n)
    for (k1, c1), (k2, c2), kk in [((10, 170), (16, 242), 25), ((8, 150), (14, 240), 20), ((5, 95), (12, 186), 30), ((6, 108), (15, 225), 22)]:
        r = F(c2 - c1, k2 - k1)
        fix = c1 - r * k1
        key = fix + r * kk
        X.mcq(M, 2, "L3", f"A taxi charges a fixed amount plus a rate per km. {'An' if k1 in (8, 11, 18) else 'A'} {k1} km ride costs ₹{c1} and a {k2} km ride costs ₹{c2}. What does a {kk} km ride cost?", key,
              [(F(c1 * kk, k1), "scaled the first fare, ignoring the fixed part"), (r * kk, "forgot the fixed part"), (fix + r * (kk - k1), "counted only the extra km"), (F(c2 * kk, k2), "scaled the second fare")],
              [f"Rate = ({c2} − {c1})/({k2} − {k1}) = ₹{nf(r)}/km; fixed = ₹{nf(fix)}", f"Fare = {nf(fix)} + {nf(r)} × {kk} = ₹{nf(key)}"], "Linear cost: fixed + rate × distance",
              "Proportion fails when there is a fixed charge.", fmt=lambda v: "₹" + nf(v))
    # B3 · L3
    for (a1, b1), (a2, b2), (pa, pb), (qa, qb) in [((3, 4), (5, 2), (12, 9), (7, 6)), ((2, 5), (4, 3), (15, 8), (6, 7)), ((5, 3), (2, 6), (10, 14), (9, 5)), ((4, 1), (3, 5), (20, 11), (8, 4))]:
        c1, c2 = a1 * pa + b1 * pb, a2 * pa + b2 * pb
        key = qa * pa + qb * pb
        X.mcq(M, 3, "L3", f"{a1} apples and {b1} mangoes cost ₹{c1}; {a2} apples and {b2} mangoes cost ₹{c2}. What do {qa} apples and {qb} mangoes cost?", key,
              [(c1 + c2, "added the two bills"), (qa * pb + qb * pa, "swapped the two prices"), (F((c1 + c2) * (qa + qb), a1 + b1 + a2 + b2), "used an average price"), (key + pa, "counted an extra apple")],
              [f"Solve: apple ₹{pa}, mango ₹{pb}", f"{qa} × {pa} + {qb} × {pb} = ₹{key}"], "Solve both prices first", "Average prices mislead when the mixes differ.", fmt=lambda v: "₹" + nf(v))
    for i, (N_, ok, plus, minus) in enumerate([(50, 38, 4, 1), (60, 42, 3, 1), (40, 31, 4, 2), (75, 52, 2, 1)]):
        S = ok * plus - (N_ - ok) * minus
        stem = f"A test has {N_} questions: +{plus} for each correct answer and −{minus} for each wrong one. A candidate attempted all of them and scored {S}. How many were correct?"
        steps = [f"c correct, {N_} − c wrong: {plus}c − {minus}({N_} − c) = {S}", f"{plus + minus}c = {S + minus * N_} ⇒ c = {ok}"]
        frm, trap = "Net score = gain × correct − loss × wrong", "Wrong answers both cost marks and fail to earn them."
        if i < 2:
            X.tita(M, 3, "L3", stem, ok, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, ok, [(F(S, plus), "ignored the negative marking"), (N_ - ok, "gave the wrong answers"), (F(S + minus * N_, plus), "divided by the gain only"),
                                         (ok + 1, "slipped by one")], steps, frm, trap, fmt=nf)


for fn in (ai, ineq, le, qr, se):
    fn()
X.finish()
