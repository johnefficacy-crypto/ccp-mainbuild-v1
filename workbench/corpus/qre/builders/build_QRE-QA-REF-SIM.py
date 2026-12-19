"""QRE-QA-REF-SIM builder (QA-REF-1): Simplification — 5 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every stem, figure and
distractor here is original. Each distractor carries the error that produces it.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("SIM")
nm = Names(7)

AP = "qa-approximation-with-decimals-and-surds-5e910263"
BO = "qa-bodmas-and-order-of-operations-eaf71d19"
FP = "qa-fraction-and-percentage-equivalents-475121ec"
MT = "qa-missing-term-simplification-find-47d869c3"
SR = "qa-square-roots-cube-roots-and-powers-f19808cb"

OPS = {"+": "+", "−": "-", "×": "*", "÷": "/"}


def nf(x):
    x = F(x)
    return n(x) if (x * 100).denominator == 1 else fr(x)


def mx(x):
    """Mixed number: 11/4 -> '2 3/4'."""
    x = F(x)
    if x.denominator == 1:
        return n(x)
    w = x.numerator // x.denominator
    return f"{w} {fr(x - w)}" if w else fr(x)


def mp(x):
    """Mixed percent: 300/11 -> '27 3/11%'."""
    return mx(x) + "%"


def rnd(x):
    return n(int(round(float(x))))


def pos(cands):
    return [c for c in cands if not isinstance(c[0], str) and c[0] > 0 or isinstance(c[0], str)]


def croot(v):
    r = round(v ** (1 / 3))
    assert r ** 3 == v, v
    return r


def sroot(v):
    r = math.isqrt(v)
    assert r * r == v, v
    return r


def bodmas(tokens):
    """tokens = [num, op, num, op, …] with op in + − × ÷ → exact value under BODMAS."""
    t = [F(tokens[0])]
    ops = []
    for op, v in zip(tokens[1::2], tokens[2::2]):
        if op in ("×", "÷"):
            t[-1] = t[-1] * F(v) if op == "×" else t[-1] / F(v)
        else:
            ops.append(op)
            t.append(F(v))
    out = t[0]
    for op, v in zip(ops, t[1:]):
        out = out + v if op == "+" else out - v
    return out


def ltr(tokens):
    out = F(tokens[0])
    for op, v in zip(tokens[1::2], tokens[2::2]):
        out = {"+": out + v, "−": out - v, "×": out * v, "÷": out / F(v)}[op]
    return out


def show(tokens):
    return " ".join(str(x) for x in tokens)


# ════════════════════════ Approximation ════════════════════════
def ap():
    M = AP
    # B1 · L1
    for pd, p, yd, y in [("24.97", 25, "1,603.8", 1600), ("39.98", 40, "2,249.6", 2250), ("12.03", 12, "749.9", 750), ("64.96", 65, "1,199.7", 1200)]:
        key = F(p * y, 100)
        X.mcq(M, 1, "L1", f"{pd}% of {yd} is closest to which value?", key,
              [(F(p * y, 10), "slipped a decimal place"), (y - key, "gave the remaining share"), (F(y * 100, p), "divided by the percent instead of multiplying"),
               (2 * key, "doubled the rate")],
              [f"{pd}% ≈ {p}%, {yd} ≈ {n(y)}", f"{p}% of {n(y)} = {n(key)}"], "Round to friendly numbers, then compute",
              "Round each figure first; the answer only needs to be near.", fmt=rnd)
    for r, rd, a, ad, b, bd in [(50, "2,503", 12, "11.96", 4, "4.02"), (30, "899.6", 8, "7.98", 15, "15.04"), (45, "2,026", 6, "5.97", 13, "13.02"),
                                (60, "3,598.8", 9, "9.03", 11, "10.97")]:
        key = r + a * b
        X.mcq(M, 1, "L1", f"Estimate √{rd} + {ad} × {bd}.", key,
              pos([(r + a + b, "added instead of multiplying"), ((r + a) * b, "added before multiplying"), (a * b - r, "subtracted the root"), (2 * r + a * b, "doubled the root")]),
              [f"√{rd} ≈ {r}; {ad} × {bd} ≈ {a} × {b} = {a * b}", f"Sum ≈ {key}"], "√(near-square) ≈ its root; then BODMAS",
              "Multiply before adding even when estimating.", fmt=rnd)
    # B1 · L2
    for N, nd, d, dd, m, md, a, ad in [(800, "799.8", 20, "20.04", 3, "2.98", 160, "159.9"), (630, "630.2", 15, "14.97", 4, "4.03", 75, "74.8"),
                                       (960, "959.7", 24, "23.98", 5, "5.02", 130, "130.3"), (1350, "1,349.6", 45, "45.03", 7, "6.96", 88, "88.2")]:
        key = N // d * m + a
        X.mcq(M, 1, "L2", f"What is the nearest value of ({nd} ÷ {dd}) × {md} + {ad}?", key,
              [(F(N, d * m) + a, "divided by the product"), (F(N, d) * (m + a), "added before multiplying"), (F(N, d) + m + a, "added instead of multiplying"),
               (F(N, d) * m - a, "subtracted the last term")],
              [f"{nd} ÷ {dd} ≈ {N} ÷ {d} = {N // d}", f"× {m} = {N // d * m}; + {a} = {key}"], "Approximate each figure, then BODMAS",
              "The bracket is done first, then the product, then the sum.", fmt=rnd)
    for a, ad, b, bd, c, cd in [(12, "12.02", 15, "14.97", 6, "5.99"), (18, "17.96", 25, "25.03", 9, "8.98"), (24, "24.04", 11, "10.98", 7, "7.02"),
                                (16, "15.97", 35, "35.02", 13, "12.99")]:
        key = a * b - c * c
        X.mcq(M, 1, "L2", f"Estimate {ad} × {bd} − ({cd})².", key,
              [(a * b - 2 * c, "doubled instead of squaring"), (a * b + c * c, "added the square"), (a * b - c, "dropped the square"), ((a - c) * b, "subtracted before multiplying")],
              [f"≈ {a} × {b} − {c}²", f"= {a * b} − {c * c} = {key}"], "Round, square, then subtract",
              "(x)² means x × x, not 2x.", fmt=rnd)
    # B2 · L2
    for r, rd, m, md, c, cd in [(19, "361.2", 5, "4.97", 15, "3,374"), (23, "529.4", 4, "3.98", 12, "1,727.6"), (17, "288.8", 6, "6.02", 9, "729.3"),
                                (26, "676.3", 3, "2.97", 18, "5,831.2")]:
        key = r * m + c
        X.mcq(M, 2, "L2", f"√{rd} × {md} + ∛{cd} is approximately", key,
              [(r * m + math.sqrt(c ** 3), "took a square root instead of a cube root"), (r + m + c, "added throughout"), (r * (m + c), "added before multiplying"),
               (r * m - c, "subtracted the cube root")],
              [f"√{rd} ≈ {r}; ∛{cd} ≈ {c}", f"{r} × {m} + {c} = {key}"], "Know squares to 30 and cubes to 20",
              "The ∛ sign needs a cube, not a square.", fmt=rnd)
    for p1, p1d, y1, y1d, p2, p2d, y2, y2d in [(35, "35.02", 480, "479.9", 65, "64.98", 320, "320.1"), (45, "44.97", 260, "260.3", 55, "55.04", 540, "539.8"),
                                               (15, "15.03", 620, "619.7", 85, "84.96", 380, "380.2"), (72, "71.98", 150, "150.4", 28, "28.02", 850, "849.6")]:
        key = F(p1 * y1 + p2 * y2, 100)
        X.mcq(M, 2, "L2", f"Find the approximate value of {p1d}% of {y1d} + {p2d}% of {y2d}.", key,
              [(F(p1 * y2 + p2 * y1, 100), "swapped the bases"), (F((p1 + p2) * y1, 100), "used one base for both"),
               (F(p1 * y1, 100) + F(p2 * y2, 1000), "slipped a decimal place in the second term"), (F(y1 + y2, 2), "averaged the bases")],
              [f"{p1}% of {y1} = {n(F(p1 * y1, 100))}", f"{p2}% of {y2} = {n(F(p2 * y2, 100))}", f"Sum ≈ {n(key)}"], "Each percent applies to its own base",
              "Keep each rate with its own number.", fmt=rnd)
    # B2 · L3
    for c, cd, s, sd, d, dd in [(24, "13,820", 14, "195.9", 7, "6.98"), (18, "5,830", 15, "224.8", 9, "9.02"), (21, "9,262", 16, "256.3", 12, "11.97"),
                                (16, "4,097", 27, "729.4", 8, "7.96")]:
        key = F(c * s, d)
        X.mcq(M, 2, "L3", f"∛{cd} × √{sd} ÷ {dd} ≈ ?", key,
              [(c * s, "forgot to divide"), (math.sqrt(c ** 3) * s / d, "took a square root instead of a cube root"), (F(c * d, s), "inverted the last two factors"),
               (c + F(s, d), "added instead of multiplying")],
              [f"∛{cd} ≈ {c}; √{sd} ≈ {s}; {dd} ≈ {d}", f"{c} × {s} ÷ {d} = {n(key)}"], "Spot near-cubes and near-squares",
              "∛ of a five-digit number is two digits.", fmt=rnd)
    for p, q, Y1, Y1d, r, rd, Y2, Y2d in [(3, 7, 2100, "2,099.6", 42, "41.9", 1200, "1,199.4"), (5, 9, 3600, "3,600.4", 28, "28.04", 750, "749.8"),
                                          (4, 11, 2750, "2,749.7", 64, "63.98", 450, "450.2"), (2, 13, 3900, "3,899.5", 36, "36.03", 1250, "1,249.9")]:
        k1, k2 = F(p * Y1, q), F(r * Y2, 100)
        X.mcq(M, 2, "L3", f"Estimate {p}/{q} of {Y1d} + {rd}% of {Y2d}.", k1 + k2,
              [(F(q * Y1, p) + k2, "inverted the fraction"), (k1 + F(r * Y2, 1000), "slipped a decimal place in the percent"), (k1 + F(r * Y1, 100), "applied the percent to the first number"),
               (k1, "dropped the second term")],
              [f"{p}/{q} of {n(Y1)} = {n(k1)}", f"{r}% of {n(Y2)} = {n(k2)}", f"Sum ≈ {n(k1 + k2)}"], "Fraction of: × p ÷ q; percent of: × r ÷ 100",
              "Round each figure to one that the denominator divides.", fmt=rnd)
    # B3 · L3
    for a, d in [(100, 20), (50, 12), (200, 60), (300, 120)]:
        key = F(d, a)
        X.mcq(M, 3, "L3", f"√{n(a * a + d)} − √{n(a * a - d)} is closest to", key,
              [(F(2 * d, a), "forgot the 2 in 2a"), (math.sqrt(2 * d), "took the root of the difference"), (F(d, 2 * a), "halved twice"), (F(d, a * a), "divided by a² instead of a")],
              [f"√(a² ± d) ≈ a ± d/(2a) with a = {a}", f"Difference ≈ 2d/(2a) = {d}/{a} = {n(key)}"], "√(a² + d) ≈ a + d/(2a) for small d",
              "The two roots differ by far less than the numbers do.", fmt=lambda v: n(v, 2))
    for i, (x1, y1, x2, y2) in enumerate([("17.96", "25.04", "8.02", "44.98"), ("11.97", "30.05", "6.04", "24.96"), ("23.94", "16.03", "9.04", "19.98"),
                                          ("14.03", "39.96", "5.96", "15.04")]):
        ex = F(x1) * F(y1) - F(x2) * F(y2)
        near = round(ex)
        naive = round(F(x1)) * round(F(y1)) - round(F(x2)) * round(F(y2))
        assert naive != near and abs(ex - near) < F(2, 5), (x1, ex, naive)
        other = math.floor(ex) if near != math.floor(ex) else math.ceil(ex)
        stem = f"Without a calculator, find the integer nearest to {x1} × {y1} − {x2} × {y2}."
        steps = [f"Rounded: {round(F(x1))} × {round(F(y1))} − {round(F(x2))} × {round(F(y2))} = {naive}",
                 f"Corrections: {x1} × {y1} = {n(F(x1) * F(y1), 4)}, {x2} × {y2} = {n(F(x2) * F(y2), 4)}", f"Difference = {n(ex, 4)} ⇒ {near}"]
        frm, trap = "(a ± e)(b ± f) = ab ± af ± be ± ef: keep the cross terms", "Rounding every factor can shift the result by a whole unit."
        if i < 2:
            X.tita(M, 3, "L3", stem, near, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, near, [(naive, "rounded every factor before multiplying"), (2 * near - naive, "applied the correction in the wrong direction"),
                                           (other, "truncated instead of rounding"), (near + 2, "added the cross terms twice")], steps, frm, trap)


# ════════════════════════ BODMAS ════════════════════════
def bo():
    M = BO
    # B1 · L1
    for a, b, c, d, e in [(17, 6, 8, 45, 9), (23, 4, 12, 56, 8), (9, 7, 5, 48, 12), (31, 3, 14, 63, 7)]:
        t = [a, "+", b, "×", c, "−", d, "÷", e]
        key = bodmas(t)
        X.mcq(M, 1, "L1", f"Evaluate: {show(t)}", key,
              pos([(ltr(t), "worked strictly left to right"), ((a + b) * c - F(d, e), "added before multiplying"), (a + b * c - F(e, d), "divided the wrong way"),
                   (a + b * c - d - e, "subtracted the divisor")]),
              [f"{b} × {c} = {b * c}; {d} ÷ {e} = {nf(F(d, e))}", f"{a} + {b * c} − {nf(F(d, e))} = {nf(key)}"], "÷ and × before + and −",
              "Left to right applies only within the same rank.", fmt=nf)
    for a, b, c, d in [(50, 32, 19, 7), (64, 41, 23, 9), (45, 28, 17, 11), (72, 50, 26, 8)]:
        key = a - (b - (c - d))
        X.mcq(M, 1, "L1", f"Evaluate: {a} − [{b} − ({c} − {d})]", key,
              pos([(a - b + c + d, "dropped the inner bracket"), (a - b - c - d, "ignored every bracket"), (a + b - c + d, "flipped every sign"),
                   (a - b - (c - d), "did not flip the inner bracket's sign")]),
              [f"({c} − {d}) = {c - d}", f"[{b} − {c - d}] = {b - (c - d)}", f"{a} − {b - (c - d)} = {key}"], "Innermost bracket first",
              "A minus before a bracket flips every sign inside it.", fmt=n)
    # B1 · L2
    for a, p, q, b, e in [(60, 3, 4, 16, 7), (90, 2, 5, 45, 4), (84, 3, 7, 28, 5), (120, 5, 6, 36, 9)]:
        of = F(p, q) * b
        key = a / of + e
        X.mcq(M, 1, "L2", f"Evaluate: {a} ÷ {p}/{q} of {b} + {e}", key,
              pos([(a / F(p, q) * b + e, "applied ÷ before 'of'"), (a / (of + e), "added before dividing"), (a / F(p, q) + e, "dropped 'of " + str(b) + "'"),
                   (a / of * e, "multiplied the last term")]),
              [f"{p}/{q} of {b} = {nf(of)}", f"{a} ÷ {nf(of)} = {nf(a / of)}; + {e} = {nf(key)}"], "'of' ranks above ÷ in BODMAS",
              "'of' is worked before the division sign.", fmt=nf)
    for a, b, c, d, e in [(8, 2, 3, 18, 3), (5, 3, 2, 32, 4), (12, 2, 5, 50, 5), (7, 4, 2, 45, 3)]:
        key = a + b ** 3 * c - F(d, e * e)
        X.mcq(M, 1, "L2", f"Evaluate: {a} + {b}³ × {c} − {d} ÷ {e}²", key,
              pos([(a + 3 * b * c - F(d, e * e), f"treated {b}³ as 3 × {b}"), ((a + b ** 3) * c - F(d, e * e), "added before multiplying"),
                   (a + b ** 3 * c - F(d, e), f"divided by {e}, not {e}²"), (a + b ** 3 * c - F(d, e) ** 2, "squared after dividing")]),
              [f"{b}³ = {b ** 3}; {e}² = {e * e}", f"{a} + {b ** 3 * c} − {nf(F(d, e * e))} = {nf(key)}"], "Powers, then × ÷, then + −",
              "Powers bind tighter than division.", fmt=nf)
    # B2 · L2
    for a, b, c, d in [(2, 3, 4, 5), (3, 4, 6, 5), (4, 5, 2, 3), (2, 5, 3, 4)]:
        key = F(1, a) + F(1, b) / F(1, c) * F(1, d)
        X.mcq(M, 2, "L2", f"Simplify: 1/{a} + 1/{b} ÷ 1/{c} × 1/{d}", key,
              [((F(1, a) + F(1, b)) / F(1, c) * F(1, d), "worked left to right"), (F(1, a) + F(1, b) / (F(1, c) * F(1, d)), "multiplied before dividing"),
               (F(1, a) + F(1, b * c * d), "multiplied by 1/" + str(c) + " instead of dividing"), (F(1, a) + F(1, b) * c * d, "inverted both fractions")],
              [f"1/{b} ÷ 1/{c} = {fr(F(c, b))}", f"× 1/{d} = {fr(F(c, b * d))}", f"1/{a} + {fr(F(c, b * d))} = {fr(key)}"], "÷ and × left to right, then +",
              "Dividing by 1/c is multiplying by c.", fmt=fr)
    for a, b, c, d in [(144, 12, 3, 2), (360, 6, 4, 3), (480, 8, 5, 2), (720, 9, 4, 5)]:
        key = F(a, b) / c * d
        X.mcq(M, 2, "L2", f"Evaluate: {a} ÷ {b} ÷ {c} × {d}", key,
              [(F(a) / (F(b, c)) * d, "divided right to left"), (F(a, b * c * d), "multiplied all the divisors"), (F(a) / (F(b, c) * d), "grouped everything after the first ÷"),
               (F(a, b * c) / d, "divided by the last number")],
              [f"{a} ÷ {b} = {nf(F(a, b))}", f"÷ {c} = {nf(F(a, b * c))}", f"× {d} = {nf(key)}"], "Same-rank operations go left to right",
              "÷ and × share one rank: take them in the order written.", fmt=nf)
    # B2 · L3
    for mp_, t in [({"P": "×", "Q": "÷", "R": "+", "S": "−"}, [18, "Q", 3, "R", 4, "P", 5, "S", 7]),
                   ({"K": "+", "L": "−", "M": "×", "N": "÷"}, [40, "L", 24, "N", 6, "K", 3, "M", 7]),
                   ({"T": "−", "U": "+", "V": "÷", "W": "×"}, [9, "W", 6, "T", 45, "V", 5, "U", 8]),
                   ({"P": "÷", "Q": "−", "R": "×", "S": "+"}, [72, "P", 8, "S", 6, "R", 9, "Q", 15])]:
        real = [mp_.get(x, x) for x in t]
        key = bodmas(real)
        swap_md = [{"×": "÷", "÷": "×"}.get(x, x) for x in real]
        swap_as = [{"+": "−", "−": "+"}.get(x, x) for x in real]
        legend = ", ".join(f"{k} means {v}" for k, v in mp_.items())
        X.mcq(M, 2, "L3", f"If {legend}, find the value of {show(t)}.", key,
              pos([(ltr(real), "substituted, then worked left to right"), (bodmas(swap_md), "swapped the meanings of × and ÷"), (bodmas(swap_as), "swapped the meanings of + and −"),
                   (bodmas(real[:-2]), "stopped before the last term")]),
              [f"Substitute: {show(real)}", f"× ÷ first, then + − ⇒ {nf(key)}"], "Substitute every symbol, then apply BODMAS",
              "Substitution does not change the order of operations.", fmt=nf)
    for t, (i0, j0) in [([6, "×", 4, "+", 8, "−", 2], (1, 2)), ([9, "+", 3, "×", 5, "−", 2], (0, 1)), ([20, "−", 4, "×", 3, "+", 1], (0, 1)),
                        ([7, "×", 8, "−", 3, "+", 5], (1, 2))]:
        nums, ops = t[0::2], t[1::2]

        def place(i, j):
            parts = []
            for k, v in enumerate(nums):
                parts.append(("(" if k == i else "") + str(v) + (")" if k == j else ""))
            s = parts[0]
            for op, p in zip(ops, parts[1:]):
                s += f" {op} {p}"
            return s

        def val(i, j):
            py = place(i, j)
            for k, v in OPS.items():
                py = py.replace(k, v)
            return F(eval(py.replace(" ", ""), {"__builtins__": {}}))  # our own literal digits/operators only

        target = val(i0, j0)
        others = [(place(i, j), val(i, j)) for i in range(4) for j in range(i + 1, 4) if (i, j) != (0, 3) and (i, j) != (i0, j0)]
        assert all(v != target for _, v in others) and bodmas(t) != target
        X.mcq(M, 2, "L3", f"Where must one pair of brackets go so that {show(t)} = {nf(target)}?", place(i0, j0),
              [(s, f"gives {nf(v)}, not {nf(target)}") for s, v in others],
              [f"Without brackets: {nf(bodmas(t))}", f"{place(i0, j0)} = {nf(target)}"], "Brackets override the BODMAS order",
              "Check each option by working it out in full.", kind="conceptual")
    # B3 · L3
    for a, b, c, d in [(1, 2, 3, 4), (2, 1, 3, 2), (1, 3, 2, 5), (3, 2, 1, 4)]:
        inner = c + F(1, d)
        mid = b + 1 / inner
        key = a + 1 / mid
        X.mcq(M, 3, "L3", f"Simplify: {a} + 1/({b} + 1/({c} + 1/{d}))", key,
              [(a + F(1, b) + F(1, c) + F(1, d), "dropped the nesting"), (a + 1 / (b + c + F(1, d)), "forgot to invert the inner fraction"),
               (a + 1 / (b + F(1, c) + F(1, d)), "inverted only the middle term"), (a + mid, "never inverted the outer level")],
              [f"{c} + 1/{d} = {fr(inner)}", f"{b} + {fr(1 / inner)} = {fr(mid)}", f"{a} + {fr(1 / mid)} = {fr(key)}"], "Continued fractions: work from the bottom up",
              "Each level inverts the whole level below it.", fmt=fr)
    for i, (a, b, c, d) in enumerate([(47, 53, 38, 29), (36, 64, 51, 26), (73, 27, 61, 18), (58, 42, 35, 17)]):
        key = a + b + c - d
        stem = f"Simplify: ({a}³ + {b}³)/({a}² − {a}×{b} + {b}²) + ({c}³ − {d}³)/({c}² + {c}×{d} + {d}²)"
        steps = [f"x³ + y³ = (x + y)(x² − xy + y²) ⇒ first part = {a} + {b} = {a + b}", f"x³ − y³ = (x − y)(x² + xy + y²) ⇒ second part = {c} − {d} = {c - d}",
                 f"Total = {key}"]
        frm, trap = "x³ ± y³ = (x ± y)(x² ∓ xy + y²)", "Match each denominator to its identity before cancelling."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, pos([(a + b + c + d, "used the sum identity for both"), (a - b + c - d, "used the difference identity for both"),
                                              ((a + b) * (c - d), "multiplied the two parts"), (a + b, "dropped the second fraction")]), steps, frm, trap)


# ════════════════════════ Fraction and percentage equivalents ════════════════════════
def fp():
    M = FP
    # B1 · L1
    for p, q in [(3, 8), (7, 16), (5, 12), (9, 40)]:
        key = F(100 * p, q)
        X.mcq(M, 1, "L1", f"Write {p}/{q} as a percentage.", mp(key),
              [(n(F(p, q), 4) + "%", "forgot to multiply by 100"), (mp(F(100 * q, p)), "inverted the fraction"), (mp(100 - key), "gave the complement"),
               (mp(F(10 * p, q)), "multiplied by 10")],
              [f"{p}/{q} × 100 = {mp(key)}"], "Percent = fraction × 100", "Multiply by 100 before adding the % sign.")
    for x in [F(125, 2), F(175, 2), F(75, 4), F(225, 4)]:
        key = x / 100
        X.mcq(M, 1, "L1", f"Write {n(x)}% as a fraction in lowest terms.", key,
              [(F(int(x), 100), "dropped the decimal part"), (1 - key, "gave the complement"), (1 / key, "inverted the fraction"), (key / 10, "divided by 1,000")],
              [f"{n(x)}% = {n(x)}/100", f"= {fr(key)}"], "Percent ÷ 100, then reduce", "Clear the decimal before reducing.", fmt=fr)
    # B1 · L2
    for k, y in [(6, 846), (7, 1729), (9, 2754), (12, 1932)]:
        key = F(y, k)
        X.mcq(M, 1, "L2", f"Using a fraction equivalent, find {mp(F(100, k))} of {n(y)}.", key,
              [(F(int(F(100, k)) * y, 100), "dropped the fractional part of the percent"), (F(y, k + 1), f"took it as 1/{k + 1}"), (F(y, k - 1), f"took it as 1/{k - 1}"),
               (F(2 * y, k), "doubled the fraction")],
              [f"{mp(F(100, k))} = 1/{k}", f"{n(y)} ÷ {k} = {n(key)}"], f"{mp(F(100, k))} = 1/{k}", "Learn the 1/n table: it saves the long division.",
              fmt=lambda v: n(v, 2))
    for p1, v, p2 in [(F(75, 2), 141, F(125, 2)), (F(25, 2), 46, F(175, 2)), (F(125, 2), 85, F(75, 2)), (F(75, 4), 57, F(125, 4))]:
        N_ = v * 100 / p1
        key = N_ * p2 / 100
        X.mcq(M, 1, "L2", f"{n(p1)}% of a number is {v}. What is {n(p2)}% of the same number?", key,
              [(v * p2 / 100, "took the percent of the given value"), (v + (p2 - p1) / 100 * v, "applied the gap in percent to the value"), (N_, "gave the number itself"),
               (v + p2 - p1, "added the difference of the percents")],
              [f"{n(p1)}% = {fr(p1 / 100)}, {n(p2)}% = {fr(p2 / 100)}", f"Number = {v} × {fr(100 / p1)} = {n(N_)}", f"{fr(p2 / 100)} × {n(N_)} = {n(key)}"],
              "Scale by the ratio of the two percents", "Find the whole before taking the second share.", fmt=n)
    # B2 · L2
    for ad, af, a, bd, bf, b in [("87.5%", F(7, 8), 64, "66 2/3%", F(2, 3), 135), ("62.5%", F(5, 8), 96, "33 1/3%", F(1, 3), 117),
                                 ("37.5%", F(3, 8), 216, "83 1/3%", F(5, 6), 90), ("12.5%", F(1, 8), 328, "44 4/9%", F(4, 9), 81)]:
        k1, k2 = af * a, bf * b
        X.mcq(M, 2, "L2", f"Find {ad} of {a} + {bd} of {b}.", k1 + k2,
              [(k1 + F(int(bf * 100) * b, 100), f"rounded {bd} down to a whole percent"), (a / af + b / bf, "inverted both fractions"), (k1 + (1 - bf) * b, "used the complement of the second fraction"),
               (k1 * k2 / 10, "multiplied the parts")],
              [f"{ad} = {fr(af)}, {bd} = {fr(bf)}", f"{fr(af)} × {a} = {n(k1)}; {fr(bf)} × {b} = {n(k2)}", f"Sum = {n(k1 + k2)}"], "Swap each percent for its fraction",
              "A rounded percent is close, not exact.", fmt=lambda v: n(v, 2))
    for p, q, r, s, t, N_ in [(3, 5, 45, 2, 3, 1500), (4, 7, 35, 3, 4, 2800), (5, 6, 24, 2, 5, 4500), (2, 9, 75, 5, 8, 4320)]:
        key = F(p, q) * F(r, 100) * F(s, t) * N_
        X.mcq(M, 2, "L2", f"Find {p}/{q} of {r}% of {s}/{t} of {n(N_)}.", key,
              [(F(p, q) * F(r, 100) * F(t, s) * N_, f"inverted {s}/{t}"), (key / 10, f"read {r}% as {n(F(r, 10))}%"), (F(r, 100) * F(s, t) * N_, f"dropped the {p}/{q}"),
               (F(p, q) * F(r, 100) * N_, f"dropped the {s}/{t}")],
              [f"{s}/{t} of {n(N_)} = {n(F(s, t) * N_)}", f"{r}% of that = {n(F(r, 100) * F(s, t) * N_)}", f"{p}/{q} of that = {n(key)}"], "'of' means multiply: chain the factors",
              "Every factor in the chain applies once.", fmt=lambda v: n(v, 2))
    # B2 · L3
    for items in [[("7/12", F(7, 12)), ("58%", F(58, 100)), ("0.583", F(583, 1000)), ("4/7", F(4, 7))],
                  [("5/9", F(5, 9)), ("55.5%", F(555, 1000)), ("0.56", F(56, 100)), ("6/11", F(6, 11))],
                  [("3/8", F(3, 8)), ("37%", F(37, 100)), ("0.38", F(38, 100)), ("8/21", F(8, 21))],
                  [("11/16", F(11, 16)), ("68.5%", F(685, 1000)), ("0.69", F(69, 100)), ("9/13", F(9, 13))]]:
        asc = sorted(items, key=lambda z: z[1])
        assert len({v for _, v in items}) == 4
        gaps = [(asc[i + 1][1] - asc[i][1], i) for i in range(3)]
        _, gi = min(gaps)
        sw = asc[:]
        sw[gi], sw[gi + 1] = sw[gi + 1], sw[gi]
        j = lambda L: " < ".join(s for s, _ in L)
        X.mcq(M, 2, "L3", f"Arrange in ascending order: {', '.join(s for s, _ in items)}.", j(asc),
              [(j(sw), "swapped the two closest values"), (j(items), "kept the order given"), (j(asc[::-1]), "gave descending order"),
               (j([asc[1], asc[0], asc[2], asc[3]]), "misjudged the smallest")],
              ["As decimals: " + ", ".join(f"{s} = {n(v, 4)}" for s, v in items), "Ascending: " + j(asc)], "Convert all to 4-place decimals",
              "Two-place decimals can tie; take four places.", kind="conceptual")
    for r in [F(75, 2), F(175, 2), F(125, 2), F(25, 2)]:
        f = r / 100
        key = f / (1 + f) * 100
        X.mcq(M, 2, "L3", f"X is {n(r)}% more than Y. By what percent is Y less than X?", mp(key),
              [(mp(r), "assumed the same percent"), (mp(100 - r), "took the complement of the rate"), (mp(r / (100 + 2 * r) * 100), "added the rise twice to the base"),
               (mp(key / 2), "halved the rate")],
              [f"{n(r)}% = {fr(f)} ⇒ X = {fr(1 + f)} Y", f"Y is less by ({fr(f)}) ÷ ({fr(1 + f)}) = {fr(f / (1 + f))} = {mp(key)}"], "r/(100 + r) × 100",
              "The base changes: compare with X, not Y.")
    # B3 · L3
    def rec(s, t):
        a, ln = int(s + t), len(s) + len(t)
        val = F(a - int(s), 10 ** len(s) * (10 ** len(t) - 1))
        return val, F(a, 10 ** ln), F(a, 10 ** ln - 1), F(a - int(s), 10 ** ln - 1)

    for s, t in [("3", "45"), ("4", "6"), ("2", "18"), ("5", "3")]:
        key, term, allr, nines = rec(s, t)
        X.mcq(M, 3, "L3", f"Express 0.{s}{t * 3}… (the block {t} repeating after the {s}) as a fraction in lowest terms.", key,
              [(term, "treated it as terminating"), (allr, "made every digit repeat"), (nines, "used only 9s in the denominator"), (key * 10, "shifted the decimal once")],
              [f"x = 0.{s}{t}{t}…; ×{10 ** (len(s) + len(t))} and ×{10 ** len(s)}", f"Difference: {int(s + t) - int(s)} = {10 ** len(s) * (10 ** len(t) - 1)}x",
               f"x = {fr(key)}"], "Mixed recurring: (all digits − non-recurring)/(9s then 0s)", "A non-repeating digit adds a 0 to the denominator.", fmt=fr)
    for i, (s, t) in enumerate([("2", "36"), ("1", "27"), ("4", "09"), ("6", "81")]):
        key, term, allr, nines = rec(s, t)
        S = key.numerator + key.denominator
        stem = f"0.{s}{t * 3}… (the block {t} repeating after the {s}) equals p/q in lowest terms. Find p + q."
        steps = [f"x = ({int(s + t)} − {int(s)})/{10 ** len(s) * (10 ** len(t) - 1)} = {fr(key)}", f"p + q = {key.numerator} + {key.denominator} = {S}"]
        frm, trap = "Mixed recurring decimal → fraction, then reduce", "Reduce fully before adding p and q."
        if i < 2:
            X.tita(M, 3, "L3", stem, S, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, S, [(term.numerator + term.denominator, "treated it as terminating"), (allr.numerator + allr.denominator, "made every digit repeat"),
                                         (nines.numerator + nines.denominator, "used only 9s in the denominator"),
                                         (int(s + t) - int(s) + 10 ** len(s) * (10 ** len(t) - 1), "did not reduce")], steps, frm, trap)


# ════════════════════════ Missing term ════════════════════════
def mt():
    M = MT
    # B1 · L1
    for a, b, c in [(14, 6, 130), (9, 13, 200), (17, 8, 175), (12, 15, 251)]:
        key = c - a * b
        X.mcq(M, 1, "L1", f"Find ?: ? + {a} × {b} = {c}", key,
              pos([(c + a * b, "kept the sign when moving the term"), (c - a - b, "added instead of multiplying"), (F(c - a, b), "undid the operations in the wrong order"),
                   (a * b - c, "subtracted the wrong way")]),
              [f"{a} × {b} = {a * b}", f"? = {c} − {a * b} = {key}"], "Do × first, then move the term across", "Moving a term across = changes its sign.", fmt=lambda v: n(v, 2))
    for a, b in [(35, 287), (F(25, 2), 96), (64, 448), (45, 621)]:
        key = F(b * 100) / a
        X.mcq(M, 1, "L1", f"Find ?: {n(a)}% of ? = {b}", key,
              [(F(a) * b / 100, "took the percent of the result"), (key / 10, "dropped a zero"), (F(b * 100) / (100 - a), "used the remaining share"), (key * 2, "doubled the base")],
              [f"? = {b} × 100/{n(a)}", f"= {n(key)}"], "? = value × 100 / rate", "Divide by the rate, do not multiply.", fmt=lambda v: n(v, 2))
    # B1 · L2
    for a, b, c in [(7, 5, 6), (12, 4, 9), (5, 3, 11), (9, 7, 4)]:
        r = b * c - a
        X.mcq(M, 1, "L2", f"Find ?: √? + {a} = {b} × {c}", r * r,
              [(r, "forgot to square"), ((b * c + a) ** 2, "moved the term without changing its sign"), ((b * c) ** 2 - a * a, "squared each term separately"), (2 * r, "doubled instead of squaring")],
              [f"√? = {b * c} − {a} = {r}", f"? = {r}² = {r * r}"], "Isolate the root, then square", "The final step is squaring the root.", fmt=n)
    for a, b, c in [(8, 6, 69), (12, 5, 85), (15, 4, 52), (9, 7, 98)]:
        key = F(a * c, b)
        X.mcq(M, 1, "L2", f"Find ?: (? ÷ {a}) × {b} = {c}", key,
              [(F(b * c, a), "swapped the multiplier and divisor"), (F(c, a * b), "divided by both"), (a * b * c, "multiplied by both"), (c * a - b, "subtracted the multiplier")],
              [f"? ÷ {a} = {c}/{b} = {nf(F(c, b))}", f"? = {nf(F(c, b))} × {a} = {nf(key)}"], "Undo × with ÷ and ÷ with ×", "Undo operations in reverse order.", fmt=lambda v: n(v, 2))
    # B2 · L2
    for A, B, C in [(F(7, 3), F(11, 6), F(13, 4)), (F(17, 5), F(5, 2), F(47, 10)), (F(7, 4), F(8, 3), F(31, 6)), (F(33, 8), F(3, 2), F(17, 6))]:
        key = C + B - A
        X.mcq(M, 2, "L2", f"Find ?: {mx(A)} + ? − {mx(B)} = {mx(C)}", key,
              pos([(C - A - B, f"moved {mx(B)} with the wrong sign"), (C + A - B, f"moved {mx(A)} with the wrong sign"), (C + A + B, "added every term"),
                   (A + B - C, "subtracted the wrong way")]),
              [f"? = {mx(C)} + {mx(B)} − {mx(A)}", f"= {fr(C)} + {fr(B)} − {fr(A)} = {mx(key)}"], "Convert to improper fractions with a common denominator",
              "A term crossing the = changes sign.", fmt=mx)
    for x, a, b, c in [(24, 350, 15, 640), (36, 225, 48, 175), (55, 180, 32, 425), (16, 725, 64, 150)]:
        d = F(x * a + b * c, 100)
        X.mcq(M, 2, "L2", f"Find ?: ?% of {a} + {b}% of {c} = {nf(d)}", x,
              pos([(F(x, 10), "dropped a zero"), ((d + F(b * c, 100)) * 100 / a, "added instead of subtracting"), (d * 100 / a - b, "subtracted the percents"),
                   (d - F(b * c, 100), "stopped before converting to a percent")]),
              [f"{b}% of {c} = {nf(F(b * c, 100))}", f"?% of {a} = {nf(d - F(b * c, 100))}", f"? = {nf(d - F(b * c, 100))} × 100/{a} = {x}"], "Isolate the unknown share, then ×100/base",
              "Convert the share back to a percent of its own base.", fmt=lambda v: n(v, 2))
    # B2 · L3
    for b, m, t in [(3, 5, 19), (5, 3, 15), (7, 4, 22), (2, 7, 17)]:
        key = F(t - m, 2)
        X.mcq(M, 2, "L3", f"Find ?: ({b}^2)^? × {b}^{m} = {b}^{t}", key,
              [(t - m, "forgot the outer power 2"), (F(t + m, 2), "added the exponent instead of subtracting"), (2 * (t - m), "multiplied by 2 instead of dividing"),
               (F(t, 2) - m, "halved only the right side")],
              [f"2·? + {m} = {t}", f"? = ({t} − {m})/2 = {nf(key)}"], "(aᵐ)ⁿ = aᵐⁿ; aᵐ × aⁿ = aᵐ⁺ⁿ", "Power of a power multiplies the exponents.", fmt=lambda v: n(v, 2))
    for c, a, b in [(4, 11, 16), (5, 19, 20), (6, 31, 12), (4, 9, 24)]:
        s1 = c * c - a
        s2 = s1 * s1 - b
        assert s1 > 0 and s2 > 0
        key = s2 * s2
        X.mcq(M, 2, "L3", f"Find ?: √({a} + √({b} + √?)) = {c}", key,
              [(s2, "forgot the last square"), ((c * c - a - b) ** 2, "subtracted both before squaring"), ((s1 * s1 + b) ** 2, "added the middle term"), (2 * s2, "doubled instead of squaring")],
              [f"{a} + √({b} + √?) = {c * c} ⇒ √({b} + √?) = {s1}", f"{b} + √? = {s1 * s1} ⇒ √? = {s2}", f"? = {key}"], "Square and isolate one layer at a time",
              "Each root layer needs its own squaring.", fmt=n)
    # B3 · L3
    for i, (a, b) in enumerate([(12, 27), (8, 18), (20, 45), (7, 28)]):
        r = sroot(a * b)
        key = 4 * r
        stem = f"Find ?: (√{a} + √{b})² − (√{a} − √{b})² = ?"
        steps = [f"(x + y)² − (x − y)² = 4xy", f"4√({a} × {b}) = 4 × {r} = {key}"]
        frm, trap = "(x + y)² − (x − y)² = 4xy", "The squares cancel; only the cross terms remain."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [(2 * r, "counted the cross term once"), (2 * (a + b), "kept the square terms"), (4 * a * b, "dropped the root"),
                                          (a + b, "added the numbers")], steps, frm, trap)
    for x, a, b, c, d in [(22, 4, 3, 6, 4), (35, 5, 6, 7, 6), (26, 2, 8, 9, 5), (40, 10, 5, 8, 12)]:
        e = F(x - a, b) + F(x + c, d)
        assert e.denominator == 1
        k = F(1, b) + F(1, d)
        X.mcq(M, 3, "L3", f"Find ?: (? − {a})/{b} + (? + {c})/{d} = {nf(e)}", x,
              pos([((e - F(a, b) - F(c, d)) / k, "kept −" + str(a) + " on the wrong side"), ((e + F(a, b) + F(c, d)) / k, f"moved +{c} with the wrong sign"),
                   ((e + a - c) / 2, "ignored the denominators"), (e * b * d / (b + d), "dropped the constants")]),
              [f"Multiply by {b * d // math.gcd(b, d)}", f"? × ({fr(k)}) = {nf(e)} + {fr(F(a, b))} − {fr(F(c, d))} = {fr(e + F(a, b) - F(c, d))}", f"? = {x}"],
              "Clear denominators, collect the ? terms", "Each constant crosses with its own sign.", fmt=lambda v: n(v, 2))


# ════════════════════════ Roots and powers ════════════════════════
def sr():
    M = SR
    # B1 · L1
    for a, b in [(32, 50), (20, 45), (28, 63), (8, 98)]:
        key = sroot(a * b)
        X.mcq(M, 1, "L1", f"Find √{a} × √{b}.", key,
              [(math.sqrt(a) + math.sqrt(b), "added the roots"), (a * b, "forgot the root"), (math.sqrt(a + b), "added under the root"), (2 * key, "doubled the root")],
              [f"√{a} × √{b} = √{a * b}", f"= {key}"], "√a × √b = √(ab)", "Multiply under one root first.", fmt=lambda v: n(v, 2))
    for a, b in [(2744, 729), (4913, 1331), (6859, 2197), (10648, 3375)]:
        ca, cb = croot(a), croot(b)
        X.mcq(M, 1, "L1", f"Find ∛{n(a)} − ∛{n(b)}.", ca - cb,
              [((a - b) ** (1 / 3), "subtracted under the root"), (math.sqrt(a) - math.sqrt(b), "took square roots"), (ca + cb, "added the roots"), (ca * cb, "multiplied the roots")],
              [f"∛{n(a)} = {ca}; ∛{n(b)} = {cb}", f"Difference = {ca - cb}"], "Learn cubes up to 25³", "A root of a difference is not the difference of roots.",
              fmt=lambda v: n(v, 2))
    # B1 · L2
    for a, b, c in [(5, 3, 2), (7, 4, 3), (3, 5, 2), (9, 2, 4)]:
        key = a + 2 * b - 3 * c
        X.mcq(M, 1, "L2", f"If 2^{a} × 4^{b} ÷ 8^{c} = 2^k, find k.", key,
              pos([(a + b - c, "ignored that 4 = 2² and 8 = 2³"), (a + 2 * b + 3 * c, "added the divisor's power"), (a + 2 * b - c, "converted only the 4"),
                   (a + b + c, "added every exponent")]),
              [f"4^{b} = 2^{2 * b}; 8^{c} = 2^{3 * c}", f"k = {a} + {2 * b} − {3 * c} = {key}"], "Bring every term to the same base",
              "Exponents add only when the bases match.", fmt=n)
    for x, y in [("0.0169", "1.44"), ("0.0256", "3.61"), ("0.0049", "2.25"), ("0.0361", "1.96")]:
        r1, r2 = F(sroot(int(x.replace("0.", ""))), 100), F(sroot(int(y.replace(".", ""))), 10)
        X.mcq(M, 1, "L2", f"Find √{x} + √{y}.", r1 + r2,
              [(r1 / 10 + r2, "misplaced the decimal in the first root"), (r1 + r2 / 10, "misplaced the decimal in the second root"), ((r1 + r2) * 10, "lost one decimal place"),
               (r1 * 10 + r2, "took the first root to one place")],
              [f"√{x} = {n(r1)}; √{y} = {n(r2)}", f"Sum = {n(r1 + r2)}"], "√ halves the number of decimal places", "Count decimal places in pairs.",
              fmt=lambda v: n(v, 3))
    # B2 · L2
    for k, (a, b, c) in [(5, (45, 80, 20)), (3, (27, 75, 12)), (2, (50, 98, 32)), (7, (63, 112, 28))]:
        p, q, r = (sroot(v // k) for v in (a, b, c))
        coef = p + q - r
        X.mcq(M, 2, "L2", f"Simplify √{a} + √{b} − √{c}.", f"{coef}√{k}",
              [(f"√{a + b - c}", "combined everything under one root"), (f"{p + q + r}√{k}", "added all three"), (f"{p + q}√{k}", "dropped the subtraction"),
               (f"{p - q + r}√{k}", "attached the minus to the wrong term")],
              [f"√{a} = {p}√{k}; √{b} = {q}√{k}; √{c} = {r}√{k}", f"({p} + {q} − {r})√{k} = {coef}√{k}"], "Pull out square factors, then add like surds",
              "Only like surds combine.", kind="conceptual")
    for k, rv, (a, b, c) in [(2, "1.414", (18, 50, 8)), (3, "1.732", (12, 48, 27)), (5, "2.236", (20, 125, 45)), (2, "1.414", (32, 72, 50))]:
        p, q, r = (sroot(v // k) for v in (a, b, c))
        key = (p + q - r) * F(rv)
        X.mcq(M, 2, "L2", f"Given √{k} ≈ {rv}, find √{a} + √{b} − √{c}.", key,
              [(math.sqrt(a + b - c), "combined everything under one root"), ((p + q + r) * F(rv), "added all three"), ((p + q) * F(rv), "dropped the subtraction"),
               ((p + q - r) * F(rv) * 2, "doubled the coefficient")],
              [f"= {p}√{k} + {q}√{k} − {r}√{k} = {p + q - r}√{k}", f"≈ {p + q - r} × {rv} = {n(key, 3)}"], "Simplify the surds before substituting",
              "Substitute once, after combining.", fmt=lambda v: n(v, 3))
    # B2 · L3
    for a, b, key, w1, w2, w3 in [(5, 3, "4 + √15", "4 − √15", "8 + 2√15", "4 + 2√15"), (7, 5, "6 + √35", "6 − √35", "12 + 2√35", "6 + 2√35"),
                                  (6, 2, "2 + √3", "2 − √3", "8 + 4√3", "2 + 4√3"), (11, 9, "10 + 3√11", "10 − 3√11", "20 + 6√11", "10 + 6√11")]:
        X.mcq(M, 2, "L3", f"Rationalise and simplify (√{a} + √{b})/(√{a} − √{b}).", key,
              [(w1, "used the wrong sign in the cross term"), (w2, f"did not divide by {a} − {b}"), (w3, "divided only the whole-number part")],
              [f"Multiply by (√{a} + √{b})/(√{a} + √{b})", f"= ({a + b} + 2√{a * b})/{a - b} = {key}"], "Multiply by the conjugate", "Divide every term of the numerator.",
              kind="conceptual")
    for bse, k in [(5, 4), (3, 6), (2, 9), (4, 5)]:
        N_ = bse ** (k + 1) - bse ** k
        X.mcq(M, 2, "L3", f"If {bse}^(x + 1) − {bse}^x = {n(N_)}, find x.", k,
              [(k + 1, "gave x + 1"), (k - 1, "took one factor too few"), (2 * k, "doubled the exponent"), (k + 2, "counted the extra factor twice")],
              [f"{bse}^x ({bse} − 1) = {n(N_)}", f"{bse}^x = {n(bse ** k)} ⇒ x = {k}"], "Factor out the smaller power", "Take out bˣ before comparing powers.", fmt=n)
    # B3 · L3
    for i, m in enumerate([16, 25, 49, 81]):
        r = sroot(m)
        stem = f"Find 1/(√1 + √2) + 1/(√2 + √3) + 1/(√3 + √4) + … + 1/(√{m - 1} + √{m})."
        steps = [f"1/(√k + √(k + 1)) = √(k + 1) − √k", f"The sum telescopes to √{m} − √1 = {r} − 1 = {r - 1}"]
        frm, trap = "Rationalise each term, then telescope", "Only the first and last roots survive."
        if i < 2:
            X.tita(M, 3, "L3", stem, r - 1, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, r - 1, [(r, "missed the −√1 term"), (r + 1, "telescoped with the wrong sign"), (m - 1, "dropped the roots"), (F(r - 1, 2), "halved the sum")],
                  steps, frm, trap, fmt=nf)
    SUP = {2: "√", 3: "∛", 4: "⁴√", 6: "⁶√"}
    for items in [[(2, 2), (3, 3), (5, 4), (11, 6)], [(3, 2), (5, 3), (10, 4), (30, 6)], [(4, 3), (2, 2), (6, 4), (15, 6)], [(6, 3), (3, 2), (11, 4), (35, 6)]]:
        lab = lambda z: f"{SUP[z[1]]}{z[0]}"
        val = lambda z: F(z[0]) ** (12 // z[1])
        big = max(items, key=val)
        rad = max(items, key=lambda z: z[0])
        sml = min(items, key=lambda z: z[1])
        rest = [z for z in items if z not in (big, rad, sml)]
        assert big not in (rad, sml) and len(rest) == 1 and len({val(z) for z in items}) == 4
        X.mcq(M, 3, "L3", f"Which is the largest: {', '.join(lab(z) for z in items)}?", lab(big),
              [(lab(rad), "picked the largest number under the root"), (lab(sml), "picked the smallest root index"), (lab(rest[0]), "compared after raising to unequal powers")],
              ["Raise each to the 12th power: " + ", ".join(f"{lab(z)} → {n(val(z))}" for z in items), f"Largest: {lab(big)}"],
              "Compare surds at a common index (LCM of the indices)", "Neither the radicand nor the index alone decides.", kind="conceptual")


for fn in (ap, bo, fp, mt, sr):
    fn()
X.finish()
