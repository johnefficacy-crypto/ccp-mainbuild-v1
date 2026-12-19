"""QRE-QA-REF-GEO builder (QA-REF-1): Geometry and Mensuration — 13 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every stem, figure and
distractor here is original and text-only (no diagrams). π is taken as 22/7 where a stem says so;
surd answers are given in exact form. Each distractor carries the error that produces it.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("GEO")

AP = "qa-area-and-perimeter-rectangle-square-triangle-e23db61d"
CI = "qa-circle-area-circumference-and-sectors-e98b662b"
CT = "qa-circle-theorems-chords-tangents-and-cyclic-quadrilaterals-3a6cb205"
CS = "qa-congruence-and-similarity-19870cbb"
CO = "qa-coordinate-and-line-geometry-eb041f58"
LA = "qa-lines-and-angles-f48e31c3"
QP = "qa-quadrilaterals-and-polygons-4a164691"
RS = "qa-reshaping-and-equal-perimeter-problems-ef477223"
TP = "qa-triangle-properties-and-centres-b1451b8f"
VS = "qa-volume-and-surface-area-of-solids-42588cef"
CA = "qa-complementary-angles-c7318569"
HD = "qa-heights-and-distances-7268e06f"
TR = "qa-trigonometric-ratios-and-identities-179e3e31"

PI = F(22, 7)
TK = " (Take π = 22/7.)"


def nf(x):
    x = F(x)
    return n(x) if (x * 100).denominator == 1 else fr(x)


def sg(v):
    v = F(v)
    return ("−" if v < 0 else "") + nf(abs(v))


def u(s):
    return lambda v: nf(v) + s


def deg(v):
    return nf(v) + "°"


def rt3(k, unit=""):
    k = F(k)
    return (("" if k == 1 else nf(k)) + "√3" + unit)


def rt2(k, unit=""):
    k = F(k)
    return (("" if k == 1 else nf(k)) + "√2" + unit)


def pos(c):
    return [x for x in c if isinstance(x[0], str) or x[0] > 0]


def pt(p):
    return f"({sg(p[0])}, {sg(p[1])})"


def tita_or_mcq(M, i, band, level, stem, key, cands, steps, frm, trap, fmt=nf):
    if i < 2:
        X.tita(M, band, level, stem, key, steps, frm, trap)
    else:
        X.mcq(M, band, level, stem, key, cands, steps, frm, trap, fmt=fmt)


# ════════════════════════ Area and perimeter ════════════════════════
def ap():
    M = AP
    for P, l in [(46, 15), (60, 18), (34, 12), (74, 25)]:
        w = P // 2 - l
        X.mcq(M, 1, "L1", f"A rectangle has perimeter {P} cm and length {l} cm. What is its area?", l * w,
              [(l * (P - l), "did not halve the perimeter"), (l * P // 2, "used the half-perimeter as the width"), (2 * l * w, "doubled the area"), (l + w, "added the sides")],
              [f"Width = {P}/2 − {l} = {w}", f"Area = {l} × {w} = {l * w} cm²"], "l + w = P/2", "Half the perimeter is l + w.", fmt=u(" cm²"))
    for d in [10, 14, 18, 22]:
        X.mcq(M, 1, "L1", f"The diagonal of a square is {d} m. What is its area?", F(d * d, 2),
              [(d * d, "squared the diagonal"), (F(d * d, 4), "divided by 4"), (4 * d, "gave four diagonals"), (2 * d * d, "doubled the square")],
              [f"Area = d²/2 = {d * d}/2 = {nf(F(d * d, 2))} m²"], "Square area = d²/2", "The diagonal is not the side.", fmt=u(" m²"))
    for a, b, c in [(13, 14, 15), (9, 10, 17), (20, 21, 29), (11, 13, 20)]:
        s = F(a + b + c, 2)
        q = s * (s - a) * (s - b) * (s - c)
        key = math.isqrt(int(q))
        assert key * key == q
        X.mcq(M, 1, "L2", f"Find the area of a triangle with sides {a} cm, {b} cm and {c} cm.", key,
              [(F(a * b, 2), "took half the product of two sides"), (q, "forgot the square root"), (s * (s - a), "used only two factors"), (2 * key, "used the full perimeter")],
              [f"s = {nf(s)}", f"√({nf(s)} × {nf(s - a)} × {nf(s - b)} × {nf(s - c)}) = {key} cm²"], "Heron: √(s(s − a)(s − b)(s − c))", "s is half the perimeter.", fmt=u(" cm²"))
    for a in [8, 12, 10, 14]:
        k = F(a * a, 4)
        X.mcq(M, 1, "L2", f"Find the area of an equilateral triangle of side {a} cm.", rt3(k, " cm²"),
              [(rt3(F(a * a, 2), " cm²"), "used √3/2 instead of √3/4"), (rt3(a * a, " cm²"), "dropped the 1/4"), (nf(F(a * a, 2)) + " cm²", "used half of side squared"),
               (rt3(F(a, 4) * 3, " cm²"), "did not square the side")],
              [f"(√3/4) × {a}² = {rt3(k)} cm²"], "Equilateral area = (√3/4)a²", "Square the side first.")
    for l, w in [(8, 6), (12, 5), (15, 8), (24, 7)]:
        d, A = math.isqrt(l * l + w * w), l * w
        X.mcq(M, 2, "L2", f"A rectangle has area {A} m² and diagonal {d} m. Find its perimeter.", 2 * (l + w),
              [(2 * abs(l - w), "used (l − w)² instead of (l + w)²"), (4 * d, "took four diagonals"), (l + w, "forgot to double"), (2 * (d + F(A, d)), "added area/diagonal")],
              [f"(l + w)² = d² + 2A = {d * d} + {2 * A} = {(l + w) ** 2}", f"l + w = {l + w} ⇒ perimeter {2 * (l + w)} m"], "(l + w)² = l² + w² + 2lw", "Diagonal² gives l² + w².",
              fmt=u(" m"))
    for l, w, x in [(30, 20, 2), (40, 25, 3), (24, 18, 1), (50, 30, 4)]:
        key = (l + 2 * x) * (w + 2 * x) - l * w
        X.mcq(M, 2, "L2", f"A {l} m × {w} m lawn has a path {x} m wide all round it, outside. What is the area of the path?", key,
              [(l * w - (l - 2 * x) * (w - 2 * x), "put the path inside"), ((l + x) * (w + x) - l * w, "added the width once"), (2 * x * (l + w), "forgot the corners"),
               (2 * x * (l + w) + x * x, "counted one corner")],
              [f"Outer = {l + 2 * x} × {w + 2 * x} = {(l + 2 * x) * (w + 2 * x)}", f"Path = {(l + 2 * x) * (w + 2 * x)} − {l * w} = {key} m²"], "Outer rectangle − lawn",
              "The path adds 2x to each dimension.", fmt=u(" m²"))
    for a, b, c in [(5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29)]:
        P = a + b + c
        key = F(a * b, 2)
        X.mcq(M, 2, "L3", f"A right triangle has perimeter {P} cm and hypotenuse {c} cm. Find its area.", key,
              [(a * b, "forgot to halve"), (F((a + b) ** 2, 8), "assumed equal legs"), (F(c * (a + b), 4), "used the hypotenuse as base"), (F(P * c, 4), "multiplied perimeter by hypotenuse")],
              [f"a + b = {P} − {c} = {a + b}; a² + b² = {c * c}", f"2ab = {(a + b) ** 2} − {c * c} ⇒ area = ab/2 = {nf(key)} cm²"], "(a + b)² − c² = 2ab", "Area is ab/2.",
              fmt=u(" cm²"))
    for x, y in [(20, 10), (30, 20), (10, 10), (15, 20)]:
        k = F((100 + x) * (100 - y), 100) - 100
        f_ = lambda v: ("increase of " if v > 0 else "decrease of ") + nf(abs(v)) + "%"
        X.mcq(M, 2, "L3", f"A rectangle's length rises by {x}% and its breadth falls by {y}%. How does its area change?", f_(k),
              [(f_(x - y) if x != y else "no change", "subtracted the percents"), (f_(x + y), "added the percents"), (f_(-k), "reversed the sign"), (f_(F(x * y, 100)), "kept only the cross term")],
              [f"New area = {nf(F(100 + x, 100))} × {nf(F(100 - y, 100))} = {nf(F((100 + x) * (100 - y), 10000))} of old", f"Change = {sg(k)}%"], "Net % = x − y − xy/100",
              "Percent changes multiply.", fmt=str)
    for P in [46, 50, 38, 58]:
        h = P // 2
        key = (h // 2) * (h - h // 2)
        X.mcq(M, 3, "L3", f"A rectangle with whole-number sides has perimeter {P} cm. What is the largest area it can have?", key,
              [(F(h * h, 4), "allowed non-integer sides"), ((h // 2 - 1) * (h - h // 2 + 1), "stopped one step early"), (h * h, "squared the half-perimeter"), (F(P * P, 16) - 1, "subtracted 1 from (P/4)²")],
              [f"l + w = {h}; product is largest when l and w are closest", f"{h // 2} × {h - h // 2} = {key} cm²"], "Fixed sum ⇒ product peaks when sides are nearest", "Sides must be whole numbers.",
              fmt=u(" cm²"))
    for i, A in enumerate([72, 120, 96, 180]):
        key = sum(1 for w in range(1, A + 1) if A % w == 0 and w * w <= A)
        d = sum(1 for w in range(1, A + 1) if A % w == 0)
        tita_or_mcq(M, i, 3, "L3", f"How many different rectangles with whole-number sides (in cm) have area {A} cm²? (An l × w rectangle is the same as w × l.)", key,
                    [(d, "counted each rectangle twice"), (key - 1, "left out the 1 × n rectangle"), (key + 1, "counted a square twice"), (d - 2, "dropped the extreme pairs")],
                    [f"Factor pairs of {A} with l ≥ w", f"Count = {key}"], "Count factor pairs", "l × w and w × l are one rectangle.")


# ════════════════════════ Circle: area, circumference, sectors ════════════════════════
def ci():
    M = CI
    for C in [88, 132, 44, 176]:
        r = C / (2 * PI)
        X.mcq(M, 1, "L1", f"A circle's circumference is {C} cm. Find its area.{TK}", PI * r * r,
              [(PI * (2 * r) ** 2, "used the diameter as radius"), (PI * r, "used πr"), (2 * PI * r * r, "doubled"), (PI * r * r / 2, "halved")],
              [f"r = {C}/(2π) = {nf(r)} cm", f"Area = π × {nf(r)}² = {nf(PI * r * r)} cm²"], "C = 2πr; A = πr²", "Find r first.", fmt=u(" cm²"))
    for d, dist_m in [(70, 1100), (56, 8800), (42, 2640), (84, 3960)]:
        key = F(dist_m * 100) / (PI * d)
        X.mcq(M, 1, "L1", f"A wheel of diameter {d} cm rolls {n(dist_m)} m. How many revolutions does it make?{TK}", key,
              [(key / 2, "used the diameter as the radius"), (2 * key, "used the radius as the circumference's diameter"), (F(dist_m * 100, d), "left out π"), (key / 100, "did not convert m to cm")],
              [f"Circumference = π × {d} = {nf(PI * d)} cm", f"{n(dist_m * 100)}/{nf(PI * d)} = {nf(key)}"], "Revolutions = distance/circumference", "Use πd, not πr.", fmt=nf)
    for r, th in [(14, 45), (21, 120), (7, 72), (28, 90)]:
        key = F(th, 360) * PI * r * r
        X.mcq(M, 1, "L2", f"Find the area of a sector of radius {r} cm and angle {th}°.{TK}", key,
              [(F(th, 360) * 2 * PI * r, "found the arc length"), (F(th, 180) * PI * r * r, "used 180°"), (PI * r * r, "gave the whole circle"), (F(th, 360) * PI * r, "used r, not r²")],
              [f"{th}/360 × π × {r}² = {nf(key)} cm²"], "Sector = θ/360 × πr²", "Divide by 360°.", fmt=u(" cm²"))
    for r, th in [(21, 60), (14, 135), (35, 72), (49, 90)]:
        key = F(th, 360) * 2 * PI * r
        X.mcq(M, 1, "L2", f"Find the arc length of a sector of radius {r} cm and angle {th}°.{TK}", key,
              [(F(th, 360) * PI * r * r, "found the sector area"), (F(th, 180) * 2 * PI * r, "used 180°"), (F(th, 360) * PI * r, "used πr"), (2 * PI * r, "gave the whole circumference")],
              [f"{th}/360 × 2π × {r} = {nf(key)} cm"], "Arc = θ/360 × 2πr", "Arc uses 2πr.", fmt=u(" cm"))
    for R_, r in [(21, 14), (14, 7), (28, 21), (35, 28)]:
        key = PI * (R_ * R_ - r * r)
        X.mcq(M, 2, "L2", f"A circular ring has outer radius {R_} cm and inner radius {r} cm. Find its area.{TK}", key,
              [(PI * (R_ - r) ** 2, "squared the difference"), (PI * (R_ * R_ + r * r), "added the areas"), (2 * PI * (R_ - r), "used circumferences"), (PI * R_ * R_, "ignored the hole")],
              [f"π({R_}² − {r}²) = {nf(key)} cm²"], "Ring = π(R² − r²)", "(R − r)² ≠ R² − r².", fmt=u(" cm²"))
    for r in [14, 21, 7, 35]:
        key = PI * r + 2 * r
        X.mcq(M, 2, "L2", f"Find the perimeter of a semicircle of radius {r} cm.{TK}", key,
              [(PI * r, "left out the diameter"), (2 * PI * r, "used the full circumference"), (PI * r + r, "added the radius only"), (2 * PI * r + 2 * r, "used the full circle and the diameter")],
              [f"πr + 2r = {nf(PI * r)} + {2 * r} = {nf(key)} cm"], "Semicircle perimeter = πr + 2r", "Include the straight edge.", fmt=u(" cm"))
    for x in [10, 20, 25, 30]:
        k = F((100 + x) ** 2, 100) - 100
        X.mcq(M, 2, "L3", f"The radius of a circle increases by {x}%. By what percentage does its area increase?", k,
              [(2 * x, "doubled the rate"), (x, "used the same rate"), (F(x * x, 100), "kept only the square term"), (F((100 + x) ** 2, 100), "gave the new area as a percent")],
              [f"(1 + {nf(F(x, 100))})² = {nf(F((100 + x) ** 2, 10000))}", f"Increase = {nf(k)}%"], "Area ∝ r²", "2x + x²/100, not 2x.", fmt=lambda v: nf(v) + "%")
    for r, th in [(21, 60), (14, 90), (7, 180), (28, 45)]:
        arc = F(th, 360) * 2 * PI * r
        X.mcq(M, 2, "L3", f"Find the perimeter of a sector of radius {r} cm and angle {th}°.{TK}", 2 * r + arc,
              [(arc, "gave only the arc"), (r + arc, "added one radius"), (2 * r + F(th, 360) * PI * r * r, "added the area"), (2 * r + 2 * arc, "doubled the arc")],
              [f"Arc = {nf(arc)} cm", f"Perimeter = 2 × {r} + {nf(arc)} = {nf(2 * r + arc)} cm"], "Sector perimeter = 2r + arc", "Two radii bound the sector.", fmt=u(" cm"))
    for a in [14, 28, 21, 42]:
        key = a * a - PI * F(a * a, 4)
        X.mcq(M, 3, "L3", f"A circle is drawn inside a square of side {a} cm, touching all four sides. Find the area inside the square but outside the circle.{TK}", key,
              pos([(PI * F(a * a, 4), "gave the circle's area"), (a * a - PI * a * a, "used the side as radius"), (a * a - PI * F(a * a, 2), "used r² = a²/2"), (key / 4, "gave one corner"), (a * a, "gave the square's area")]),
              [f"r = {nf(F(a, 2))}", f"{a * a} − π × {nf(F(a * a, 4))} = {nf(key)} cm²"], "Square − inscribed circle", "The radius is half the side.", fmt=u(" cm²"))
    for i, (r, m) in enumerate([(14, 15), (21, 20), (7, 30), (28, 45)]):
        key = F(m, 60) * PI * r * r
        tita_or_mcq(M, i, 3, "L3", f"A clock's minute hand is {r} cm long. What area (in cm²) does it sweep in {m} minutes?{TK}", key,
                    [(F(m, 60) * 2 * PI * r, "found the arc length"), (F(m, 12 * 60) * PI * r * r, "used the hour hand's rate"), (PI * r * r, "gave the whole circle"), (F(m, 30) * PI * r * r, "used 30 minutes a turn")],
                    [f"{m} minutes = {nf(F(m, 60))} of a turn", f"{nf(F(m, 60))} × π × {r}² = {nf(key)}"], "Swept area = fraction of turn × πr²", "A full turn takes 60 minutes.",
                    fmt=u(" cm²"))


# ════════════════════════ Circle theorems ════════════════════════
def ct():
    M = CT
    for r, d in [(13, 5), (10, 8), (17, 8), (25, 7)]:
        h = math.isqrt(r * r - d * d)
        X.mcq(M, 1, "L1", f"A chord is {d} cm from the centre of a circle of radius {r} cm. How long is the chord?", 2 * h,
              [(h, "gave half the chord"), (2 * (r - d), "subtracted the distance from the radius"), (math.sqrt(r * r + d * d) * 2, "added the squares"), (r + d, "added radius and distance")],
              [f"Half-chord = √({r}² − {d}²) = {h}", f"Chord = {2 * h} cm"], "Perpendicular from centre bisects the chord", "Double the half-chord.", fmt=lambda v: n(v, 2) + " cm")
    for c in [110, 140, 96, 76]:
        X.mcq(M, 1, "L1", f"An arc subtends {c}° at the centre of a circle. What angle does it subtend at a point on the remaining part of the circle?", F(c, 2),
              [(2 * c, "doubled instead of halving"), (180 - c, "took the supplement"), (180 - F(c, 2), "took the supplement of half"), (c, "kept the central angle")],
              [f"Inscribed angle = half the central angle = {nf(F(c, 2))}°"], "Angle at centre = 2 × angle at circumference", "Halve, do not double.", fmt=deg)
    for dd, r in [(13, 5), (25, 7), (17, 8), (10, 6)]:
        t = math.isqrt(dd * dd - r * r)
        X.mcq(M, 1, "L2", f"A point is {dd} cm from the centre of a circle of radius {r} cm. How long is a tangent from the point to the circle?", t,
              [(dd - r, "subtracted the radius"), (math.sqrt(dd * dd + r * r), "added the squares"), (dd + r, "added the radius"), (2 * t, "doubled")],
              [f"Radius ⟂ tangent: t = √({dd}² − {r}²) = {t} cm"], "Tangent² = d² − r²", "The radius meets the tangent at 90°.", fmt=lambda v: n(v, 2) + " cm")
    for p, q in [(2, 3), (4, 5), (1, 5), (7, 8)]:
        A = F(180 * p, p + q)
        X.mcq(M, 1, "L2", f"In a cyclic quadrilateral ABCD, ∠A : ∠C = {p} : {q}. Find ∠A.", A,
              [(F(360 * p, p + q), "used 360°"), (F(180 * q, p + q), "gave ∠C"), (F(90 * p, p + q), "used 90°"), (180 - F(360 * p, p + q) if F(360 * p, p + q) < 180 else F(180, p + q), "mixed the totals")],
              [f"∠A + ∠C = 180°", f"∠A = 180 × {p}/{p + q} = {nf(A)}°"], "Opposite angles of a cyclic quadrilateral sum to 180°", "Opposite, not all four.", fmt=deg)
    for ap_, pb, cp in [(6, 8, 4), (5, 12, 10), (8, 9, 6), (7, 10, 5)]:
        key = F(ap_ * pb, cp)
        X.mcq(M, 2, "L2", f"Chords AB and CD of a circle meet inside it at P. AP = {ap_} cm, PB = {pb} cm and CP = {cp} cm. Find PD.", key,
              [(ap_ + pb - cp, "matched the sums"), (F(ap_ * cp, pb), "paired the wrong segments"), (F(pb * cp, ap_), "paired the other wrong segments"), (ap_ * pb, "forgot to divide")],
              [f"AP × PB = CP × PD", f"PD = {ap_} × {pb}/{cp} = {nf(key)} cm"], "Intersecting chords: AP·PB = CP·PD", "Products, not sums.", fmt=u(" cm"))
    for c in [110, 130, 84, 140]:
        X.mcq(M, 2, "L2", f"Two tangents from an external point touch a circle at A and B, and ∠AOB = {c}° (O the centre). Find the angle between the tangents.", 180 - c,
              [(c, "used the central angle"), (90 - F(c, 2), "halved the central angle from 90°"), (360 - c, "took the reflex angle"), (F(c, 2), "halved the central angle")],
              [f"Quadrilateral OAPB has two right angles", f"∠APB = 180° − {c}° = {180 - c}°"], "∠APB + ∠AOB = 180°", "Radii meet tangents at 90°.", fmt=deg)
    for r1, r2, d in [(9, 4, 13), (10, 4, 10), (12, 5, 25), (15, 6, 41)]:
        key = math.isqrt(d * d - (r1 - r2) ** 2)
        assert key * key == d * d - (r1 - r2) ** 2
        tr = d * d - (r1 + r2) ** 2
        X.mcq(M, 2, "L3", f"Two circles of radii {r1} cm and {r2} cm have centres {d} cm apart. Find the length of a direct common tangent.", key,
              [(math.sqrt(tr) if tr > 0 else d - r2, "used r₁ + r₂ (transverse tangent)" if tr > 0 else "subtracted one radius"), (d - (r1 - r2), "subtracted the radius gap"),
               (math.sqrt(d * d + (r1 - r2) ** 2), "added the squares"), (d, "gave the centre distance")],
              [f"L² = d² − (r₁ − r₂)² = {d * d} − {(r1 - r2) ** 2}", f"L = {key} cm"], "Direct: √(d² − (r₁ − r₂)²)", "Direct tangents use the difference of radii.",
              fmt=lambda v: n(v, 2) + " cm")
    for x in [35, 48, 62, 55]:
        X.mcq(M, 2, "L3", f"A tangent at A meets chord AB at an angle of {x}°. Find the angle AB subtends at the centre.", 2 * x,
              [(x, "gave the inscribed angle"), (180 - 2 * x, "took the supplement"), (90 - x, "took the complement"), (180 - x, "took the supplement of the tangent angle")],
              [f"Alternate segment: inscribed angle = {x}°", f"Centre angle = 2 × {x}° = {2 * x}°"], "Tangent–chord angle = angle in the alternate segment", "The centre angle is twice that.",
              fmt=deg)
    for x in [76, 104, 58, 122]:
        X.mcq(M, 3, "L3", f"ABCD is a cyclic quadrilateral and ∠BAD = {x}°. Side BC is extended to E. Find ∠DCE.", x,
              [(180 - x, "gave the interior angle at C"), (F(x, 2), "halved"), (90 - F(x, 2), "used the half-angle complement"), (360 - x, "took the reflex angle")],
              [f"∠BCD = 180° − {x}°", f"∠DCE = 180° − ∠BCD = {x}°"], "Exterior angle of a cyclic quadrilateral = interior opposite angle", "Two supplements cancel.", fmt=deg)
    for i, (r, a, b) in enumerate([(13, 12, 5), (25, 24, 7), (17, 15, 8), (10, 8, 6)]):
        d1, d2 = math.isqrt(r * r - a * a), math.isqrt(r * r - b * b)
        gap = d2 - d1
        tita_or_mcq(M, i, 3, "L3", f"Two parallel chords of lengths {2 * a} cm and {2 * b} cm lie on the same side of a circle's centre, {gap} cm apart. Find the radius (in cm).", r,
                    [(a + b, "added the half-chords"), (math.isqrt(a * a + b * b) if math.isqrt(a * a + b * b) ** 2 == a * a + b * b else a + gap, "combined the half-chords"), (r + gap, "added the gap"),
                     (a, "gave the longer half-chord")],
                    [f"r² = {a}² + x² = {b}² + (x + {gap})²", f"x = {d1} ⇒ r = {r}"], "Equal radii from both chords", "The longer chord is nearer the centre.")


# ════════════════════════ Congruence and similarity ════════════════════════
def cs():
    M = CS
    for ab, pq, bc in [(6, 9, 8), (4, 10, 6), (5, 8, 10), (12, 18, 14)]:
        key = F(bc * pq, ab)
        X.mcq(M, 1, "L1", f"ΔABC ~ ΔPQR with AB = {ab} cm, PQ = {pq} cm and BC = {bc} cm. Find QR.", key,
              [(bc + pq - ab, "added the difference"), (F(bc * ab, pq), "inverted the scale"), (bc * pq, "forgot to divide"), (F(bc + pq, 2), "averaged")],
              [f"Scale = {pq}/{ab}", f"QR = {bc} × {pq}/{ab} = {nf(key)} cm"], "Corresponding sides are in one ratio", "Scale, do not add.", fmt=u(" cm"))
    for p, q, A in [(3, 5, 36), (2, 7, 20), (4, 5, 48), (5, 6, 75)]:
        key = F(A * q * q, p * p)
        X.mcq(M, 1, "L1", f"Two similar triangles have corresponding sides in the ratio {p} : {q}. The smaller has area {A} cm². Find the larger's area.", key,
              [(F(A * q, p), "scaled the area linearly"), (F(A * q ** 3, p ** 3), "cubed the ratio"), (F(A * p * p, q * q), "inverted the ratio"), (A + (q - p) ** 2, "added the squared gap")],
              [f"Area ratio = {p}² : {q}²", f"{A} × {q * q}/{p * p} = {nf(key)} cm²"], "Areas scale as the square of sides", "Square the side ratio.", fmt=u(" cm²"))
    for ad, db, ae in [(4, 6, 6), (3, 5, 9), (5, 2, 10), (6, 9, 8)]:
        key = F(ae * db, ad)
        X.mcq(M, 1, "L2", f"In ΔABC, DE ∥ BC with D on AB and E on AC. AD = {ad} cm, DB = {db} cm and AE = {ae} cm. Find EC.", key,
              [(F(ae * ad, db), "inverted the ratio"), (ae + db - ad, "added the gap"), (F(ae * (ad + db), ad), "gave AC"), (db, "copied DB")],
              [f"AD/DB = AE/EC", f"EC = {ae} × {db}/{ad} = {nf(key)} cm"], "Basic proportionality theorem", "Pair AD with AE.", fmt=u(" cm"))
    for ab, ac, bc in [(6, 9, 10), (8, 12, 15), (5, 7, 9), (10, 15, 20)]:
        key = F(bc * ab, ab + ac)
        X.mcq(M, 1, "L2", f"In ΔABC, AB = {ab} cm, AC = {ac} cm, BC = {bc} cm. The bisector of ∠A meets BC at D. Find BD.", key,
              [(F(bc, 2), "took the midpoint"), (F(bc * ac, ab + ac), "gave DC"), (F(bc * ab, ac), "used AB/AC directly"), (F(ab + ac, 2), "averaged the sides")],
              [f"BD/DC = AB/AC = {ab}/{ac}", f"BD = {bc} × {ab}/{ab + ac} = {nf(key)} cm"], "Angle bisector divides the opposite side in the ratio of the sides", "BD pairs with AB.",
              fmt=u(" cm"))
    for h1, s1, s2 in [(6, 4, 18), (9, 6, 14), (12, 5, 15), (4, 3, 21)]:
        key = F(h1 * s2, s1)
        X.mcq(M, 2, "L2", f"At the same moment, a {h1} m pole casts a {s1} m shadow and a tower casts a {s2} m shadow. How tall is the tower?", key,
              [(F(s1 * s2, h1), "inverted the ratio"), (h1 + s2 - s1, "added the shadow gap"), (s2, "copied the shadow"), (F(h1 * s1, s2), "scaled the wrong way")],
              [f"Height/shadow is the same: {h1}/{s1}", f"Tower = {s2} × {h1}/{s1} = {nf(key)} m"], "Similar right triangles", "Height and shadow scale together.", fmt=u(" m"))
    for a1, a2, side in [(16, 49, 21), (9, 25, 15), (4, 9, 12), (25, 36, 18)]:
        key = side * F(math.isqrt(a1), math.isqrt(a2))
        X.mcq(M, 2, "L2", f"Two similar triangles have areas in the ratio {a1} : {a2}. A side of the larger is {side} cm. Find the corresponding side of the smaller.", key,
              [(F(side * a1, a2), "used the area ratio for sides"), (side * F(math.isqrt(a2), math.isqrt(a1)), "inverted the ratio"), (side - (math.isqrt(a2) - math.isqrt(a1)), "subtracted the root gap"),
               (F(side, 2), "halved")],
              [f"Side ratio = √{a1} : √{a2} = {math.isqrt(a1)} : {math.isqrt(a2)}", f"{side} × {math.isqrt(a1)}/{math.isqrt(a2)} = {nf(key)} cm"], "Sides ∝ √(areas)", "Take square roots.",
              fmt=u(" cm"))
    for bd, dc in [(4, 9), (2, 8), (5, 20), (9, 16)]:
        key = math.isqrt(bd * dc)
        X.mcq(M, 2, "L3", f"In right ΔABC with ∠A = 90°, AD ⟂ BC. BD = {bd} cm and DC = {dc} cm. Find AD.", key,
              [(F(bd + dc, 2), "averaged the segments"), (math.sqrt(bd * bd + dc * dc), "added their squares"), (bd * dc, "forgot the root"), (abs(dc - bd), "subtracted")],
              [f"AD² = BD × DC = {bd * dc}", f"AD = {key} cm"], "Altitude to the hypotenuse: AD² = BD·DC", "Geometric mean, not arithmetic.", fmt=lambda v: n(v, 2) + " cm")
    for A in [96, 64, 150, 84]:
        X.mcq(M, 2, "L3", f"The midpoints of the sides of a triangle of area {A} cm² are joined. Find the area of the triangle formed.", F(A, 4),
              [(F(A, 2), "halved"), (F(A, 3), "took a third"), (F(A, 8), "divided by 8"), (F(3 * A, 4), "gave the remaining area")],
              [f"Each side halves ⇒ area × 1/4", f"{A}/4 = {nf(F(A, 4))} cm²"], "Midpoint triangle = 1/4 of the area", "Sides halve; areas quarter.", fmt=u(" cm²"))
    for p, q in [(2, 3), (1, 2), (3, 4), (2, 5)]:
        whole = (p + q) ** 2
        X.mcq(M, 3, "L3", f"In ΔABC, DE ∥ BC with AD : DB = {p} : {q}. Find area(ΔADE) : area(trapezium DBCE).", f"{p * p} : {whole - p * p}",
              [(f"{p * p} : {whole}", "compared with the whole triangle"), (f"{p} : {q}", "used the side ratio"), (f"{p * p} : {q * q}", "squared AD : DB"), (f"{p} : {p + q}", "used AD : AB")],
              [f"AD : AB = {p} : {p + q} ⇒ areas {p * p} : {whole}", f"Trapezium = {whole} − {p * p} = {whole - p * p}"], "Area ratio uses AD : AB, squared", "AB = AD + DB.", kind="conceptual")
    for i, (P1, P2, ab) in enumerate([(36, 24, 12), (45, 30, 18), (60, 40, 21), (56, 42, 16)]):
        key = F(ab * P2, P1)
        tita_or_mcq(M, i, 3, "L3", f"ΔABC ~ ΔDEF. Their perimeters are {P1} cm and {P2} cm, and AB = {ab} cm. Find DE (in cm).", key,
                    [(F(ab * P1, P2), "inverted the ratio"), (ab - (P1 - P2), "subtracted the perimeter gap"), (F(ab * P2 * P2, P1 * P1), "squared the ratio"), (F(ab, 2), "halved")],
                    [f"Sides ∝ perimeters: {P2}/{P1}", f"DE = {ab} × {P2}/{P1} = {nf(key)}"], "Perimeters scale like sides", "Not squared.", fmt=u(" cm"))


# ════════════════════════ Coordinate geometry ════════════════════════
def co():
    M = CO
    for A, B in [((1, 2), (4, 6)), ((-2, 3), (10, 8)), ((3, -1), (-5, 5)), ((0, -4), (7, 20))]:
        dx, dy = B[0] - A[0], B[1] - A[1]
        key = math.isqrt(dx * dx + dy * dy)
        X.mcq(M, 1, "L1", f"Find the distance between {pt(A)} and {pt(B)}.", key,
              [(abs(dx) + abs(dy), "added the coordinate gaps"), (dx * dx + dy * dy, "forgot the root"), (math.sqrt(abs(dx * dx - dy * dy)), "subtracted the squares"), (math.sqrt((A[0] + B[0]) ** 2 + (A[1] + B[1]) ** 2), "added coordinates")],
              [f"√({dx}² + {dy}²) = {key}"], "d = √((x₂ − x₁)² + (y₂ − y₁)²)", "Square the gaps, then root.", fmt=lambda v: n(v, 2))
    for A, B, m, k in [((2, 3), (8, 12), 1, 2), ((-4, 1), (6, 6), 3, 2), ((1, -2), (9, 10), 1, 3), ((0, 5), (10, -5), 2, 3)]:
        P = (F(m * B[0] + k * A[0], m + k), F(m * B[1] + k * A[1], m + k))
        Q = (F(k * B[0] + m * A[0], m + k), F(k * B[1] + m * A[1], m + k))
        Mid = (F(A[0] + B[0], 2), F(A[1] + B[1], 2))
        X.mcq(M, 1, "L1", f"Find the point dividing the segment from A{pt(A)} to B{pt(B)} internally in the ratio {m} : {k}.", pt(P),
              [(pt(Q), "swapped the ratio"), (pt(Mid), "gave the midpoint"), (pt((F(m * B[0] - k * A[0], m - k), F(m * B[1] - k * A[1], m - k))) if m != k else pt((0, 0)), "divided externally"),
               (pt((F(m * A[0] + k * B[0], m + k) + 1, F(m * A[1] + k * B[1], m + k))), "slipped one coordinate")],
              [f"((m x₂ + k x₁)/(m + k), (m y₂ + k y₁)/(m + k))", f"= {pt(P)}"], "Section formula", "m pairs with B's coordinates.", kind="numerical")
    for A, B in [((1, 2), (5, 10)), ((-3, 4), (3, 1)), ((2, -5), (6, 7)), ((-1, -1), (4, 2))]:
        dx, dy = B[0] - A[0], B[1] - A[1]
        X.mcq(M, 1, "L2", f"Find the slope of the line through {pt(A)} and {pt(B)}.", F(dy, dx),
              [(F(dx, dy), "inverted Δy/Δx"), (-F(dy, dx), "reversed one subtraction"), (F(B[1] + A[1], B[0] + A[0]) if B[0] + A[0] else F(dy, dx) + 1, "added coordinates"), (F(-dx, dy), "gave the perpendicular slope")],
              [f"m = ({sg(B[1])} − {sg(A[1])})/({sg(B[0])} − {sg(A[0])}) = {sg(F(dy, dx))}"], "m = Δy/Δx", "Subtract in the same order.", fmt=sg)
    for A, B, C in [((0, 0), (6, 0), (2, 5)), ((1, 1), (7, 3), (3, 8)), ((-2, 1), (4, -3), (2, 5)), ((3, -2), (9, 4), (-1, 6))]:
        s2 = A[0] * (B[1] - C[1]) + B[0] * (C[1] - A[1]) + C[0] * (A[1] - B[1])
        key = F(abs(s2), 2)
        X.mcq(M, 1, "L2", f"Find the area of the triangle with vertices {pt(A)}, {pt(B)} and {pt(C)}.", key,
              [(abs(s2), "forgot the ½"), (F(abs(A[0] * B[1] - B[0] * A[1]), 2) or key + 1, "used only two vertices"), (key + 2, "dropped a sign in one term"), (F(abs(s2), 4), "halved twice")],
              [f"½|x₁(y₂ − y₃) + x₂(y₃ − y₁) + x₃(y₁ − y₂)|", f"= ½ × {abs(s2)} = {nf(key)}"], "Shoelace formula", "Take half the absolute value.", fmt=u(" sq units"))
    for (x0, y0), m in [((2, 3), 4), ((-1, 5), -2), ((3, -4), F(1, 2)), ((-2, -3), 3)]:
        c = y0 - m * x0
        X.mcq(M, 2, "L2", f"A line of slope {sg(m)} passes through {pt((x0, y0))}. Where does it cut the y-axis?", f"(0, {sg(c)})",
              [(f"(0, {sg(y0 + m * x0)})", "added m·x₀"), (f"(0, {sg(m)})", "gave the slope"), (f"({sg(-c / m) if m else 0}, 0)", "gave the x-intercept"), (f"(0, {sg(y0)})", "copied y₀")],
              [f"y − {sg(y0)} = {sg(m)}(x − {sg(x0)})", f"At x = 0: y = {sg(c)}"], "y = mx + c, c = y₀ − m x₀", "Substitute x = 0.", kind="numerical")
    for (a, b), bb in [((2, 3), 6), ((4, -5), 10), ((3, 7), 14), ((5, 2), 4)]:
        k = F(-b * bb, a)
        X.mcq(M, 2, "L2", f"The lines {a}x {'+' if b > 0 else '−'} {abs(b)}y = 7 and kx + {bb}y = 5 are perpendicular. Find k.", k,
              [(F(a * bb, b), "used the parallel condition"), (-k, "lost the sign"), (F(b * bb, a), "dropped the minus"), (F(-a * bb, b), "inverted the slopes")],
              [f"Slopes: −{a}/{b} and −k/{bb}", f"Product = −1 ⇒ k = {sg(k)}"], "Perpendicular: m₁m₂ = −1 (a₁a₂ + b₁b₂ = 0)", "a₁a₂ + b₁b₂ = 0.", fmt=sg)
    for (a, b, c), (x0, y0) in [((3, 4, -10), (6, 7)), ((5, 12, 4), (2, -3)), ((8, -15, 6), (1, 2)), ((4, -3, 12), (-2, 5))]:
        num = abs(a * x0 + b * y0 + c)
        den = math.isqrt(a * a + b * b)
        key = F(num, den)
        X.mcq(M, 2, "L3", f"Find the distance of {pt((x0, y0))} from the line {a}x {'+' if b > 0 else '−'} {abs(b)}y {'+' if c > 0 else '−'} {abs(c)} = 0.", key,
              [(num, "forgot to divide"), (F(num, a * a + b * b), "divided by a² + b²"), (F(abs(a * x0 + b * y0), den), "dropped c"), (F(num, a + b) if a + b > 0 else key + 1, "divided by a + b")],
              [f"|{a}×{sg(x0)} + {b}×{sg(y0)} + {c}| = {num}", f"/√({a}² + {b}²) = {num}/{den} = {nf(key)}"], "d = |ax₀ + by₀ + c|/√(a² + b²)", "Divide by the root.", fmt=nf)
    for A, B, xk in [((1, 2), (3, 6), 5), ((-2, 1), (2, 3), 6), ((0, -3), (2, 1), 5), ((1, 5), (4, -1), 7)]:
        m = F(B[1] - A[1], B[0] - A[0])
        key = A[1] + m * (xk - A[0])
        X.mcq(M, 2, "L3", f"The points {pt(A)}, {pt(B)} and ({xk}, k) are collinear. Find k.", key,
              [(A[1] + (xk - A[0]) / m, "used the inverse slope"), (B[1] + m * (xk - A[0]), "started from the wrong point"), (-key, "lost the sign"), (key + m, "stepped once too far")],
              [f"Slope AB = {sg(m)}", f"k = {sg(A[1])} + {sg(m)} × ({xk} − {sg(A[0])}) = {sg(key)}"], "Collinear ⇔ equal slopes", "Use one fixed point.", fmt=sg)
    for (x, y), (a1, b1), (a2, b2) in [((3, 4), (1, 1), (2, -1)), ((6, 8), (1, -1), (1, 1)), ((5, 12), (2, 1), (1, -1)), ((8, 15), (3, -1), (1, 1))]:
        c1, c2 = a1 * x + b1 * y, a2 * x + b2 * y
        key = math.isqrt(x * x + y * y)
        X.mcq(M, 3, "L3", f"The lines {a1 if a1 != 1 else ''}x {'+' if b1 > 0 else '−'} {abs(b1) if abs(b1) != 1 else ''}y = {sg(c1)} and {a2 if a2 != 1 else ''}x {'+' if b2 > 0 else '−'} "
              f"{abs(b2) if abs(b2) != 1 else ''}y = {sg(c2)} meet at P. How far is P from the origin?", key,
              [(x + y, "added the coordinates"), (x * x + y * y, "forgot the root"), (math.sqrt(abs(x * x - y * y)), "subtracted the squares"), (max(x, y), "took the larger coordinate")],
              [f"Solve: P = ({x}, {y})", f"OP = √({x}² + {y}²) = {key}"], "Intersect, then distance", "Solve both equations together.", fmt=lambda v: n(v, 2))
    for i, (A, B) in enumerate([((1, 2), (13, 20)), ((-3, 4), (9, -12)), ((0, 0), (20, 30)), ((2, -1), (26, 17))]):
        dx, dy = abs(B[0] - A[0]), abs(B[1] - A[1])
        g = math.gcd(dx, dy)
        tita_or_mcq(M, i, 3, "L3", f"How many points with integer coordinates lie on the segment from {pt(A)} to {pt(B)}, both ends included?", g + 1,
                    [(g, "left out one end"), (g - 1, "left out both ends"), (dx + 1, "counted every x value"), (math.gcd(dx + 1, dy + 1) + 1, "used gcd of the counts")],
                    [f"Δx = {dx}, Δy = {dy}, gcd = {g}", f"Lattice points = gcd + 1 = {g + 1}"], "Lattice points on a segment = gcd(Δx, Δy) + 1", "Count both ends.")


# ════════════════════════ Lines and angles ════════════════════════
def la():
    M = LA
    for k in [2, 3, 4, 5]:
        key = F(180 * k, k + 1)
        X.mcq(M, 1, "L1", f"An angle is {k} times its supplement. Find the angle.", key,
              [(F(90 * k, k + 1), "used the complement"), (F(180, k + 1), "gave the supplement"), (F(360 * k, k + 1), "used 360°"), (180 - F(180, k), "divided 180 by k")],
              [f"x = {k}(180° − x) ⇒ {k + 1}x = {180 * k}", f"x = {nf(key)}°"], "Supplementary: sum 180°", "Supplement, not complement.", fmt=deg)
    for a, b, c, d in [(2, 10, 3, 20), (4, 5, 1, 25), (3, 15, 2, 15), (5, -10, 2, 22)]:
        x = F(180 - b - d, a + c)
        ang = a * x + b
        X.mcq(M, 1, "L1", f"Two parallel lines are cut by a transversal. The co-interior angles on one side are ({a}x {'+' if b > 0 else '−'} {abs(b)})° and ({c}x + {d})°. Find the first angle.", ang,
              pos([(a * F(d - b, a - c) + b if a != c else ang + 10, "set the angles equal"), (180 - ang, "gave the other angle"), (x, "gave x"), (a * F(360 - b - d, a + c) + b, "used 360°"), (90, "assumed a right angle")]),
              [f"{a}x + {b} + {c}x + {d} = 180 ⇒ x = {nf(x)}", f"Angle = {nf(ang)}°"], "Co-interior angles sum to 180°", "Co-interior are supplementary, not equal.", fmt=deg)
    for parts in [(1, 2, 3, 4), (2, 3, 4, 6), (3, 4, 5, 6), (2, 5, 6, 7)]:
        x = F(360, sum(parts))
        key = x * max(parts)
        X.mcq(M, 1, "L2", f"Four angles meet at a point; their sizes are in the proportion {' : '.join(map(str, parts))}. What is the largest of them?", key,
              [(F(180, sum(parts)) * max(parts), "used 180°"), (x * min(parts), "gave the smallest"), (x, "gave one part"), (F(360, len(parts)), "split equally")],
              [f"Parts sum to {sum(parts)} ⇒ one part = {nf(x)}°", f"Largest = {nf(key)}°"], "Angles at a point sum to 360°", "Use 360°, not 180°.", fmt=deg)
    for a, b, c, d in [(3, -10, 1, 50), (5, -20, 2, 40), (4, 6, 2, 30), (7, -15, 3, 25)]:
        x = F(d - b, a - c)
        vo = c * x + d
        X.mcq(M, 1, "L2", f"Two lines cross at O. ∠AOC = ({a}x {'+' if b > 0 else '−'} {abs(b)})° and its vertically opposite angle ∠BOD = ({c}x + {d})°. Find ∠BOC.", 180 - vo,
              [(vo, "gave ∠AOC"), (x, "gave x"), (360 - 2 * vo, "subtracted both from 360° and stopped"), (90 - vo if vo < 90 else vo - 90, "used 90°")],
              [f"{a}x + {b} = {c}x + {d} ⇒ x = {nf(x)}", f"∠AOC = {nf(vo)}°; ∠BOC = 180° − {nf(vo)}° = {nf(180 - vo)}°"], "Vertically opposite angles are equal; adjacent ones sum to 180°",
              "∠BOC is the linear-pair partner.", fmt=deg)
    for p, q in [(4, 5), (2, 7), (1, 2), (7, 11)]:
        key = F(180 * q, p + q)
        X.mcq(M, 2, "L2", f"Two co-interior angles between parallel lines are in the proportion {p} : {q}. What is the larger one?", key,
              [(F(360 * q, p + q), "used 360°"), (F(180 * p, p + q), "gave the smaller"), (F(90 * q, p + q), "used 90°"), (F(180, 2), "split equally")],
              [f"Sum 180° ⇒ larger = 180 × {q}/{p + q} = {nf(key)}°"], "Co-interior angles are supplementary", "Ratio parts of 180°.", fmt=deg)
    for a, b in [(35, 50), (42, 68), (28, 75), (55, 47)]:
        X.mcq(M, 2, "L2", f"AB ∥ CD. A point E lies between them. ∠BAE = {a}° and ∠DCE = {b}° (both on the same side as E). Find ∠AEC.", a + b,
              [(180 - a - b, "took the supplement"), (abs(a - b), "subtracted"), (360 - a - b, "used 360°"), (F(a + b, 2), "averaged")],
              [f"Draw a line through E parallel to AB", f"∠AEC = {a}° + {b}° = {a + b}°"], "Bend between parallels = sum of alternate angles", "Split ∠AEC with a parallel line.", fmt=deg)
    for k in [3, 4, 5, 6]:
        x = F(90 * k - 180, k - 1)
        X.mcq(M, 2, "L3", f"The supplement of an angle is {k} times its complement. Find the angle.", x,
              [(F(90 * k, k + 1), "set angle = k × complement"), (90 - x, "gave the complement"), (180 - x, "gave the supplement"), (F(180 * k - 90, k), "mixed 90 and 180")],
              [f"180 − x = {k}(90 − x) ⇒ {k - 1}x = {90 * k - 180}", f"x = {nf(x)}°"], "Write both conditions in x", "Supplement 180°, complement 90°.", fmt=deg)
    for ext, p, q in [(115, 2, 3), (120, 1, 3), (130, 5, 8), (108, 4, 5)]:
        key = F(ext * q, p + q)
        X.mcq(M, 2, "L3", f"An exterior angle of a triangle is {ext}°. The two interior opposite angles split it in the proportion {p} : {q}. What is the larger of them?", key,
              [(F(180 * q, p + q), "used 180°"), (F(ext * p, p + q), "gave the smaller"), (180 - ext, "gave the adjacent interior angle"), (F(ext, 2), "split equally")],
              [f"Exterior angle = sum of interior opposite angles = {ext}°", f"Larger = {ext} × {q}/{p + q} = {nf(key)}°"], "Exterior-angle theorem", "Share the exterior angle, not 180°.",
              fmt=deg)
    for x, y in [(70, 50), (124, 40), (36, 88), (100, 44)]:
        X.mcq(M, 3, "L3", f"∠AOB = {x}° and ∠BOC = {y}° are adjacent. Find the angle between their bisectors.", F(x + y, 2),
              [(x + y, "did not halve"), (F(abs(x - y), 2), "halved the difference"), (90, "assumed a linear pair"), (180 - F(x + y, 2), "took the supplement")],
              [f"Half of {x}° + half of {y}° = {nf(F(x + y, 2))}°"], "Bisector angle = (x + y)/2", "Adjacent bisectors meet at half the total.", fmt=deg)
    for i, d in enumerate([40, 64, 22, 90]):
        big = F(180 + d, 2)
        tita_or_mcq(M, i, 3, "L3", f"Two co-interior angles between parallel lines differ by {d}°. Find the larger (in degrees).", big,
                    [(F(180 - d, 2), "gave the smaller"), (F(360 + d, 2), "used 360°"), (180 - d, "subtracted from 180°"), (F(90 + d, 2), "used 90°")],
                    [f"x + y = 180, x − y = {d}", f"x = {nf(big)}"], "Sum and difference", "Co-interior angles sum to 180°.", fmt=deg)


# ════════════════════════ Quadrilaterals and polygons ════════════════════════
def qp():
    M = QP
    for k in [8, 12, 10, 9]:
        X.mcq(M, 1, "L1", f"Find each interior angle of a regular polygon with {k} sides.", F(180 * (k - 2), k),
              [(F(360, k), "gave the exterior angle"), (180 * (k - 2), "gave the angle sum"), (F(180 * k, k + 2), "used (n + 2)"), (F(180 * (k - 1), k), "used (n − 1)")],
              [f"(n − 2) × 180/n = {k - 2} × 180/{k} = {nf(F(180 * (k - 2), k))}°"], "Interior = (n − 2)180/n", "Exterior = 360/n.", fmt=deg)
    for e in [24, 30, 20, 36]:
        X.mcq(M, 1, "L1", f"Each exterior angle of a regular polygon is {e}°. How many sides does it have?", 360 // e,
              [(F(360, 180 - e), "used the interior angle"), (F(180, e), "used 180°"), (360 // e + 2, "added 2"), (360 // e - 2, "subtracted 2")],
              [f"n = 360/{e} = {360 // e}"], "n = 360/exterior", "Exterior angles total 360°.", fmt=nf)
    for k in [10, 12, 15, 8]:
        X.mcq(M, 1, "L2", f"How many diagonals does a polygon with {k} sides have?", k * (k - 3) // 2,
              [(k * (k - 1) // 2, "counted every pair, sides included"), (k * (k - 3), "did not halve"), (k * (k - 2) // 2, "used n − 2"), (k - 3, "counted from one vertex")],
              [f"n(n − 3)/2 = {k}×{k - 3}/2 = {k * (k - 3) // 2}"], "Diagonals = n(n − 3)/2", "Each diagonal is counted from both ends.", fmt=n)
    for d1, d2 in [(16, 12), (24, 10), (30, 16), (18, 24)]:
        s = math.isqrt((d1 // 2) ** 2 + (d2 // 2) ** 2)
        X.mcq(M, 1, "L2", f"A rhombus has diagonals {d1} cm and {d2} cm. Find its perimeter.", 4 * s,
              [(2 * (d1 + d2), "added the diagonals"), (4 * math.sqrt(d1 * d1 + d2 * d2), "used full diagonals"), (s, "gave one side"), (F(d1 * d2, 2), "gave the area")],
              [f"Side = √({d1 // 2}² + {d2 // 2}²) = {s}", f"Perimeter = {4 * s} cm"], "Diagonals bisect at right angles", "Use half-diagonals.", fmt=lambda v: n(v, 2) + " cm")
    for a, b, h in [(12, 20, 8), (15, 9, 10), (22, 14, 7), (30, 18, 12)]:
        X.mcq(M, 2, "L2", f"A trapezium has parallel sides {a} cm and {b} cm, {h} cm apart. Find its area.", F((a + b) * h, 2),
              [((a + b) * h, "forgot to halve"), (F(a * b, 2), "multiplied the parallel sides"), (max(a, b) * h, "used the longer side only"), (F(a + b, 2) + h, "added the height")],
              [f"½({a} + {b}) × {h} = {nf(F((a + b) * h, 2))} cm²"], "Trapezium = ½(a + b)h", "Average the parallel sides.", fmt=u(" cm²"))
    for k in [3, 5, 4, 7]:
        nn = 2 * (k + 1)
        X.mcq(M, 2, "L2", f"Each interior angle of a regular polygon is {k} times its exterior angle. How many sides does it have?", nn,
              [(k + 1, "forgot the factor 2"), (2 * k, "used 2k"), (nn + 2, "added 2"), (F(360, k), "divided 360 by k")],
              [f"Ext + int = 180 ⇒ ext = 180/{k + 1}", f"n = 360 × {k + 1}/180 = {nn}"], "int = k·ext ⇒ n = 2(k + 1)", "Interior + exterior = 180°.", fmt=n)
    for parts in [(2, 3, 4, 5, 6), (3, 4, 5, 6, 7), (1, 2, 3, 4, 5), (4, 5, 6, 7, 8)]:
        one = F(540, sum(parts))
        X.mcq(M, 2, "L3", f"The interior angles of a pentagon are in the ratio {' : '.join(map(str, parts))}. Find the largest angle.", one * max(parts),
              [(F(360, sum(parts)) * max(parts), "used 360°"), (F(720, sum(parts)) * max(parts), "used a hexagon's sum"), (one * min(parts), "gave the smallest"), (108, "assumed a regular pentagon")],
              [f"Pentagon sum = 540°; one part = {nf(one)}°", f"Largest = {nf(one * max(parts))}°"], "Angle sum = (n − 2)180", "A pentagon totals 540°.", fmt=deg)
    for r in [7, 10, 12, 15]:
        X.mcq(M, 2, "L3", f"A square is drawn inside a circle of radius {r} cm with all four corners on the circle. Find the square's area.", 2 * r * r,
              [(4 * r * r, "used the diameter as the side"), (r * r, "used the radius as the side"), (F(r * r, 2), "halved r²"), (math.pi * r * r, "gave the circle's area")],
              [f"Diagonal = diameter = {2 * r}", f"Area = d²/2 = {2 * r * r} cm²"], "Inscribed square: diagonal = 2r", "The diagonal, not the side, is 2r.", fmt=lambda v: n(v, 2) + " cm²")
    for a in [4, 6, 8, 10]:
        X.mcq(M, 3, "L3", f"Find the area of a regular hexagon of side {a} cm.", rt3(F(3 * a * a, 2), " cm²"),
              [(rt3(F(a * a, 4), " cm²"), "gave one triangle"), (rt3(3 * a * a, " cm²"), "forgot the half"), (n(6 * a * a) + " cm²", "used six squares"), (rt3(F(3 * a * a, 4), " cm²"), "used 3 triangles")],
              [f"Six equilateral triangles: 6 × (√3/4) × {a}² = {rt3(F(3 * a * a, 2))} cm²"], "Hexagon = 6 equilateral triangles", "Count all six.")
    for i, d in enumerate([20, 35, 54, 90]):
        nn = next(k for k in range(4, 50) if k * (k - 3) // 2 == d)
        tita_or_mcq(M, i, 3, "L3", f"A polygon has {d} diagonals. How many sides does it have?", nn,
                    [(next(k for k in range(2, 60) if k * (k - 1) // 2 >= d), "used n(n − 1)/2"), (nn + 1, "overshot by one"), (nn - 1, "fell short by one"), (2 * nn, "doubled")],
                    [f"n(n − 3)/2 = {d} ⇒ n² − 3n − {2 * d} = 0", f"n = {nn}"], "Solve n(n − 3) = 2d", "Take the positive root.")


# ════════════════════════ Reshaping ════════════════════════
def rs():
    M = RS
    for a in [11, 22, 33, 44]:
        r = 4 * a / (2 * PI)
        X.mcq(M, 1, "L1", f"A wire bent into a square of side {a} cm is reshaped into a circle. Find the circle's area.{TK}", PI * r * r,
              [(a * a, "kept the square's area"), (PI * (2 * r) ** 2, "used the diameter as radius"), (PI * (4 * a / PI) ** 2 / 4, "used the perimeter as diameter"), (2 * PI * r, "gave the circumference")],
              [f"2πr = {4 * a} ⇒ r = {nf(r)}", f"Area = {nf(PI * r * r)} cm²"], "Same wire ⇒ same perimeter", "Length is conserved, not area.", fmt=u(" cm²"))
    for R_, r in [(6, 4), (3, 2), (9, 6), (12, 8)]:
        h = F(4 * R_ ** 3, 3 * r * r)
        X.mcq(M, 1, "L1", f"A metal sphere of radius {R_} cm is melted into a cylinder of radius {r} cm. Find the cylinder's height.", h,
              [(F(4 * R_ * R_, r * r) / 2, "matched surface areas"), (F(R_ ** 3, r * r), "dropped the 4/3"), (h * 3, "used a cone"), (F(4 * R_ ** 3, 3 * r), "divided by r, not r²")],
              [f"(4/3)π{R_}³ = π{r}²h", f"h = {nf(h)} cm"], "Volume is conserved", "Equate volumes.", fmt=u(" cm"))
    for B, s in [(12, 3), (10, 2), (15, 5), (18, 3)]:
        X.mcq(M, 1, "L2", f"A cube of side {B} cm is melted and recast into cubes of side {s} cm. How many are made?", (B // s) ** 3,
              [((B // s) ** 2, "used areas"), (B // s, "used lengths"), (3 * (B // s), "multiplied by 3"), ((B // s) ** 3 // 2, "halved")],
              [f"({B}/{s})³ = {(B // s) ** 3}"], "Number = (big/small)³", "Volumes scale as the cube.", fmt=n)
    for l, w in [(18, 12), (25, 11), (30, 14), (20, 8)]:
        s = (l + w) // 2
        X.mcq(M, 1, "L2", f"A wire forming a {l} cm × {w} cm rectangle is bent into a square. Find the square's area.", s * s,
              [(l * w, "kept the rectangle's area"), ((l + w) ** 2, "used l + w as the side"), (2 * (l + w), "gave the perimeter"), (F(l + w, 4) ** 2, "quartered l + w")],
              [f"Perimeter = {2 * (l + w)} ⇒ side = {s}", f"Area = {s * s} cm²"], "Same perimeter", "Side = perimeter/4.", fmt=u(" cm²"))
    for R_, th in [(21, 120), (14, 180), (24, 90), (30, 216)]:
        r = F(R_ * th, 360)
        X.mcq(M, 2, "L2", f"A sector of radius {R_} cm and angle {th}° is rolled into a cone (radii joined). Find the cone's base radius.", r,
              [(R_, "used the slant height"), (F(R_ * th, 180), "used 180°"), (math.sqrt(R_ * R_ - r * r), "gave the height"), (F(R_ * 360, th), "inverted the fraction")],
              [f"Arc = base circumference: (θ/360)·2πR = 2πr", f"r = {R_} × {th}/360 = {nf(r)} cm"], "Arc length becomes the base circumference", "The radius becomes the slant height.",
              fmt=u(" cm"))
    for r, h in [(6, 10), (4, 9), (7, 12), (5, 8)]:
        X.mcq(M, 2, "L2", f"A solid cylinder of radius {r} cm and height {h} cm is recast into a cone with the same base radius. Find the cone's height.", 3 * h,
              [(h, "kept the height"), (F(h, 3), "divided by 3"), (2 * h, "doubled"), (3 * h + r, "added the radius")],
              [f"πr²h = (1/3)πr²H ⇒ H = 3h = {3 * h} cm"], "Cone volume is 1/3 of the cylinder's", "Equal bases ⇒ H = 3h.", fmt=u(" cm"))
    for r, h, w in [(3, 16, 2), (4, 15, 2), (6, 10, 3), (5, 12, 5)]:
        key = F(r * r * h, (r + w) ** 2 - r * r)
        X.mcq(M, 2, "L3", f"A well of radius {r} m is dug {h} m deep. The earth is spread evenly as a ring {w} m wide around it. How high is the ring?", key,
              [(F(r * r * h, (r + w) ** 2), "used the full outer circle"), (F(r * r * h, w * w), "used w² as the area"), (F(r * h, w), "used lengths only"), (F(r * r * h, 2 * r * w), "dropped w² in the ring")],
              [f"Volume = π × {r}² × {h}", f"Ring area = π(({r + w})² − {r}²) ⇒ height = {nf(key)} m"], "Volume dug = ring area × height", "Ring = outer − inner circle.", fmt=u(" m"))
    for pair, key, w in [("an equilateral triangle and a square", "4√3 : 9", [("1 : 1", "assumed equal areas"), ("3 : 4", "compared sides"), ("9 : 4√3", "inverted")]),
                         ("a square and a circle", "11 : 14", [("14 : 11", "inverted"), ("1 : 1", "assumed equal areas"), ("7 : 11", "compared perimeter terms")]),
                         ("a regular hexagon and an equilateral triangle", "3 : 2", [("2 : 3", "inverted"), ("6 : 1", "counted small triangles only"), ("1 : 1", "assumed equal areas")]),
                         ("a square and a rectangle whose length is twice its breadth", "9 : 8", [("8 : 9", "inverted"), ("1 : 2", "compared the rectangle's sides"), ("1 : 1", "assumed equal areas")])]:
        X.mcq(M, 2, "L3", f"{pair.capitalize()} have equal perimeters. Find the ratio of their areas (first : second). (Take π = 22/7 if needed.)", key, w,
              ["Express each side through the common perimeter", f"Ratio = {key}"], "Equal perimeter ⇒ compare areas through one variable", "Equal perimeter does not mean equal area.",
              kind="conceptual")
    for a, k in [(6, 27), (8, 8), (12, 64), (10, 125)]:
        s = round(a / k ** (1 / 3))
        old, new = 6 * a * a, k * 6 * s * s
        X.mcq(M, 3, "L3", f"A cube of side {a} cm is cut into {k} equal cubes. By what percentage does the total surface area increase?", F(new - old, old) * 100,
              [(F(new, old) * 100, "gave new as a percent of old"), ((round(k ** (1 / 3)) - 1) * 50, "halved the increase"), (F(new - old, new) * 100, "used the new area as base"), (k * 100, "multiplied by the count")],
              [f"Old = {old}; new = {k} × 6 × {s}² = {new}", f"Increase = {nf(F(new - old, old) * 100)}%"], "Surface area grows with the cut factor", "Base = the original area.",
              fmt=lambda v: nf(v) + "%")
    for i, (L, H, T, (bl, bh, bt)) in enumerate([(800, 300, 25, (25, 10, 12.5)), (1000, 240, 20, (20, 10, 10)), (600, 200, 30, (25, 10, 15)), (900, 250, 24, (30, 10, 12))]):
        key = F(L * H) * F(T) / (F(bl) * F(bh) * F(bt))
        assert key.denominator == 1
        tita_or_mcq(M, i, 3, "L3", f"A wall {L} cm long, {H} cm high and {nf(F(T))} cm thick is built from bricks {nf(F(bl))} cm × {nf(F(bh))} cm × {nf(F(bt))} cm. Ignoring mortar, how many bricks are needed?",
                    key, [(key / 2, "halved"), (F(L * H, F(bl) * F(bh)), "ignored thickness"), (key * 10, "slipped a decimal"), (key + 100, "added a row")],
                    [f"Wall volume = {n(F(L * H) * F(T))} cm³; brick = {nf(F(bl) * F(bh) * F(bt))} cm³", f"Bricks = {n(key)}"], "Count = wall volume/brick volume", "Use volumes, not areas.")


# ════════════════════════ Triangles ════════════════════════
def tp():
    M = TP
    for parts in [(2, 3, 4), (1, 2, 3), (3, 4, 5), (2, 5, 8)]:
        one = F(180, sum(parts))
        X.mcq(M, 1, "L1", f"The angles of a triangle are in the proportion {' : '.join(map(str, parts))}. What is the largest angle?", one * max(parts),
              [(F(360, sum(parts)) * max(parts), "used 360°"), (one * min(parts), "gave the smallest"), (one, "gave one part"), (60, "assumed equilateral")],
              [f"One part = 180/{sum(parts)} = {nf(one)}°", f"Largest = {nf(one * max(parts))}°"], "Angle sum 180°", "Scale the parts.", fmt=deg)
    for a, b in [(5, 9), (7, 12), (4, 10), (8, 15)]:
        key = (a + b - 1) - (b - a + 1) + 1
        X.mcq(M, 1, "L1", f"Two sides of a triangle are {a} cm and {b} cm. How many whole-number lengths are possible for the third side?", key,
              [(key + 2, "included both limits"), (key + 1, "included one limit"), (a + b, "used the sum"), (b - a, "used the difference")],
              [f"{b - a} < x < {a + b}", f"Whole numbers: {b - a + 1} to {a + b - 1} ⇒ {key}"], "|a − b| < c < a + b", "Strict inequalities.", fmt=n)
    for m in [18, 27, 12, 21]:
        X.mcq(M, 1, "L2", f"In ΔABC the median AD is {m} cm and G is the centroid. Find AG.", F(2 * m, 3),
              [(F(m, 2), "halved the median"), (F(m, 3), "gave GD"), (F(3 * m, 4), "used 3 : 1"), (m, "gave the median")],
              [f"AG : GD = 2 : 1", f"AG = 2/3 × {m} = {nf(F(2 * m, 3))} cm"], "Centroid divides medians 2 : 1", "AG is the longer part.", fmt=u(" cm"))
    for a, b in [(7, 24), (9, 40), (11, 60), (12, 35)]:
        c = math.isqrt(a * a + b * b)
        X.mcq(M, 1, "L2", f"The legs of a right triangle are {a} cm and {b} cm. Find the hypotenuse.", c,
              [(a + b, "added the legs"), (math.sqrt(b * b - a * a), "subtracted the squares"), (a * a + b * b, "forgot the root"), (b + 1, "assumed c = b + 1 without checking")] if a + b != c else [],
              [f"√({a}² + {b}²) = {c}"], "Pythagoras", "Square, add, root.", fmt=lambda v: n(v, 2) + " cm")
    for A in [70, 50, 84, 36]:
        X.mcq(M, 2, "L2", f"I is the incentre of ΔABC and ∠A = {A}°. Find ∠BIC.", 90 + F(A, 2),
              [(180 - A, "used the orthocentre rule"), (2 * A, "used the circumcentre rule"), (90 - F(A, 2), "subtracted half A"), (180 - F(A, 2), "took 180 − A/2")],
              [f"∠BIC = 90° + A/2 = {nf(90 + F(A, 2))}°"], "Incentre: ∠BIC = 90° + A/2", "Each centre has its own rule.", fmt=deg)
    for A in [65, 48, 72, 55]:
        X.mcq(M, 2, "L2", f"H is the orthocentre of an acute ΔABC and ∠A = {A}°. Find ∠BHC.", 180 - A,
              [(90 + F(A, 2), "used the incentre rule"), (2 * A, "used the circumcentre rule"), (180 - 2 * A, "doubled A"), (A, "copied A")],
              [f"∠BHC = 180° − A = {180 - A}°"], "Orthocentre: ∠BHC = 180° − A", "Not the incentre rule.", fmt=deg)
    for a, b, c in [(6, 8, 10), (5, 12, 13), (8, 15, 17), (20, 21, 29)]:
        r = F(a + b - c, 2)
        X.mcq(M, 2, "L3", f"A right triangle has sides {a}, {b} and {c} cm. Find its inradius.", r,
              [(F(c, 2), "gave the circumradius"), (F(a * b, a + b + c), "used area/perimeter"), (a + b - c, "forgot to halve"), (F(a * b, 2 * c), "used area/hypotenuse")],
              [f"r = (a + b − c)/2 = {nf(r)} cm"], "Right triangle: r = (a + b − c)/2", "Area/semi-perimeter, not perimeter.", fmt=u(" cm"))
    for a, b, c, m in [(12, 7, 11, 7), (16, 11, 13, 9), (18, 16, 22, 17), (16, 14, 18, 14)]:
        assert 4 * m * m == 2 * b * b + 2 * c * c - a * a
        X.mcq(M, 2, "L3", f"In ΔABC, BC = {a} cm, CA = {b} cm and AB = {c} cm. Find the length of the median from A.", m,
              [(F(b + c, 2), "averaged the other sides"), (math.sqrt(b * b + c * c - a * a), "skipped the halving"), (math.sqrt(2 * b * b + 2 * c * c - a * a), "forgot to halve the root"),
               (F(a, 2), "gave half of BC")],
              [f"m = ½√(2b² + 2c² − a²) = ½√{2 * b * b + 2 * c * c - a * a} = {m} cm"], "Apollonius: 4m² = 2b² + 2c² − a²", "Halve the root.", fmt=lambda v: n(v, 2) + " cm")
    for a in [6, 12, 18, 24]:
        X.mcq(M, 3, "L3", f"An equilateral triangle has area {rt3(F(a * a, 4))} cm². Find its circumradius.", rt3(F(a, 3), " cm"),
              [(rt3(F(a, 6), " cm"), "gave the inradius"), (nf(F(a, 2)) + " cm", "gave half the side"), (rt3(F(a, 2), " cm"), "gave the height"), (nf(a) + " cm", "gave the side")],
              [f"Side a = {a} (from (√3/4)a²)", f"R = a/√3 = {rt3(F(a, 3))} cm"], "Equilateral: R = a/√3 = 2 × inradius", "Find the side first.")
    for i, N_ in enumerate([12, 15, 20, 24]):
        key = sum(1 for x in range(1, N_) for y in range(x, N_) for z in range(y, N_) if x + y + z == N_ and x + y > z)
        tita_or_mcq(M, i, 3, "L3", f"How many triangles with whole-number sides have perimeter {N_}? (Count each set of sides once.)", key,
                    [(sum(1 for x in range(1, N_) for y in range(x, N_) for z in range(y, N_) if x + y + z == N_ and x + y >= z), "allowed degenerate triangles"), (key + 1, "counted one twice"),
                     (key - 1, "missed the equilateral case"), (N_ // 4, "used N/4")],
                    [f"List a ≤ b ≤ c with a + b + c = {N_} and a + b > c", f"Count = {key}"], "Enumerate with the triangle inequality", "a + b must exceed c strictly.")


# ════════════════════════ Volume and surface area ════════════════════════
def vs():
    M = VS
    for l, b, h in [(3, 4, 12), (2, 3, 6), (6, 6, 7), (4, 4, 7)]:
        d = math.isqrt(l * l + b * b + h * h)
        X.mcq(M, 1, "L1", f"Find the longest rod that fits in a box {l} m × {b} m × {h} m.", d,
              [(l + b + h, "added the edges"), (math.sqrt(l * l + b * b), "used the base diagonal"), (l * l + b * b + h * h, "forgot the root"), (h, "used the longest edge")],
              [f"√({l}² + {b}² + {h}²) = {d} m"], "Space diagonal = √(l² + b² + h²)", "Include all three edges.", fmt=lambda v: n(v, 2) + " m")
    for T in [150, 216, 486, 294]:
        a = math.isqrt(T // 6)
        X.mcq(M, 1, "L1", f"A cube has total surface area {T} cm². Find its volume.", a ** 3,
              [(math.isqrt(T // 4) ** 3 if math.isqrt(T // 4) ** 2 == T // 4 else (a + 1) ** 3, "divided by 4 faces"), (a * a, "gave one face"), (T, "repeated the area"), (6 * a ** 3, "multiplied by 6")],
              [f"6a² = {T} ⇒ a = {a}", f"Volume = {a ** 3} cm³"], "TSA = 6a²", "Six faces.", fmt=u(" cm³"))
    for r, h in [(7, 10), (14, 5), (F(7, 2), 8), (21, 4)]:
        X.mcq(M, 1, "L2", f"Find the volume of a cylinder of radius {nf(r)} cm and height {h} cm.{TK}", PI * r * r * h,
              [(2 * PI * r * h, "gave the curved surface"), (PI * r * r * h / 3, "used a cone"), (2 * PI * r * r * h, "doubled"), (PI * r * h, "used r, not r²")],
              [f"π × {nf(r)}² × {h} = {nf(PI * r * r * h)} cm³"], "V = πr²h", "Square the radius.", fmt=u(" cm³"))
    for r, h in [(7, 24), (14, 48), (21, 20), (35, 12)]:
        l = math.isqrt(r * r + h * h)
        X.mcq(M, 1, "L2", f"A cone has radius {r} cm and height {h} cm. Find its curved surface area.{TK}", PI * r * l,
              [(PI * r * h, "used the height for slant"), (PI * r * (l + r), "gave the total surface"), (PI * r * r, "gave the base"), (2 * PI * r * l, "doubled")],
              [f"Slant = √({r}² + {h}²) = {l}", f"πrl = {nf(PI * r * l)} cm²"], "CSA = πrl", "Use the slant height.", fmt=u(" cm²"))
    for r in [7, 14, 21, F(7, 2)]:
        X.mcq(M, 2, "L2", f"Find the surface area of a sphere of radius {nf(r)} cm.{TK}", 4 * PI * r * r,
              [(PI * r * r, "used πr²"), (2 * PI * r * r, "used 2πr²"), (F(4, 3) * PI * r ** 3, "gave the volume"), (3 * PI * r * r, "used a hemisphere")],
              [f"4π × {nf(r)}² = {nf(4 * PI * r * r)} cm²"], "Sphere: 4πr²", "Not the volume formula.", fmt=u(" cm²"))
    for r in [7, 14, 21, F(7, 2)]:
        X.mcq(M, 2, "L2", f"Find the total surface area of a solid hemisphere of radius {nf(r)} cm.{TK}", 3 * PI * r * r,
              [(2 * PI * r * r, "left out the flat face"), (4 * PI * r * r, "used a whole sphere"), (PI * r * r, "gave only the flat face"), (F(2, 3) * PI * r ** 3, "gave the volume")],
              [f"2πr² + πr² = 3πr² = {nf(3 * PI * r * r)} cm²"], "Solid hemisphere: 3πr²", "Include the flat circle.", fmt=u(" cm²"))
    for R_, r, h in [(14, 7, 6), (21, 14, 9), (28, 21, 3), (35, 28, 6)]:
        key = F(h, 3) * PI * (R_ * R_ + r * r + R_ * r)
        X.mcq(M, 2, "L3", f"A frustum has end radii {R_} cm and {r} cm and height {h} cm. Find its volume.{TK}", key,
              [(PI * F(R_ + r, 2) ** 2 * h, "used a cylinder of mean radius"), (F(h, 3) * PI * (R_ * R_ + r * r), "dropped the Rr term"), (h * PI * (R_ * R_ + r * r + R_ * r), "forgot the 1/3"),
               (F(h, 3) * PI * (R_ * R_ - r * r), "subtracted the ends")],
              [f"(h/3)π(R² + r² + Rr) = {h}/3 × π × {R_ * R_ + r * r + R_ * r} = {nf(key)} cm³"], "Frustum volume", "Keep the Rr term.", fmt=u(" cm³"))
    for x, y in [(10, 20), (20, 10), (10, 10), (25, 20)]:
        k = F((100 + x) ** 2 * (100 - y), 10000) - 100
        f_ = lambda v: ("increase of " if v > 0 else "decrease of ") + nf(abs(v)) + "%"
        X.mcq(M, 2, "L3", f"A cylinder's radius rises by {x}% and its height falls by {y}%. How does its volume change?", f_(k),
              [(f_(x - y) if x != y else "no change", "used the radius once"), (f_(2 * x - y), "added 2x − y"), (f_(-k), "reversed the sign"), (f_(F((100 + x) * (100 - y), 100) - 100), "did not square the radius factor")],
              [f"Factor = {nf(F(100 + x, 100))}² × {nf(F(100 - y, 100))} = {nf(F((100 + x) ** 2 * (100 - y), 1000000))}", f"Change = {sg(k)}%"], "V ∝ r²h", "Square the radius factor.",
              fmt=str)
    for a, R_ in [(3, 6), (6, 8), (9, 12), (3, 4)]:
        key = F(4 * a ** 3, 3 * R_ * R_)
        X.mcq(M, 3, "L3", f"A solid ball of radius {a} cm is dropped into a cylindrical jar of radius {R_} cm partly full of water. By how much does the water rise?", key,
              [(F(4 * a ** 3, R_ * R_), "dropped the 1/3"), (F(4 * a * a, R_ * R_), "used surface areas"), (F(a ** 3, R_ * R_), "dropped 4/3"), (F(4 * a ** 3, 3 * R_), "divided by R, not R²")],
              [f"(4/3)π{a}³ = π{R_}²h", f"h = {nf(key)} cm"], "Rise × base area = displaced volume", "Equate volumes.", fmt=u(" cm"))
    for i, ((L, B, H), s) in enumerate([((12, 9, 6), 3), ((20, 15, 10), 5), ((16, 12, 8), 4), ((14, 21, 7), 7)]):
        key = (L // s) * (B // s) * (H // s)
        tita_or_mcq(M, i, 3, "L3", f"How many cubes of edge {s} cm can be cut from a {L} × {B} × {H} cm block?", key,
                    [(F(2 * (L * B + B * H + H * L), 6 * s * s), "divided surface areas"), (key * s, "multiplied by the edge"), ((L // s) * (B // s), "counted one layer"), (key // 2, "halved")],
                    [f"{L // s} × {B // s} × {H // s} = {key}"], "Count along each edge", "Each edge divides exactly here.", fmt=n)


# ════════════════════════ Complementary angles (trigonometry) ════════════════════════
def ca():
    M = CA
    for p, q, c in [(3, 1, 10), (2, 1, 15), (5, 1, 0), (3, 2, -5)]:
        x = F(90 - c, p + q)
        rhs = f"x {'+' if c > 0 else '−'} {abs(c)}°" if c else "x"
        rhs = f"{q}x {'+' if c > 0 else '−'} {abs(c)}°" if q != 1 and c else rhs
        X.mcq(M, 1, "L1", f"If sin {p}x = cos({rhs}) and both angles are acute, find x.", x,
              [(F(-c, p - q) if p != q and F(-c, p - q) > 0 else x + 5, "set the angles equal"), (F(180 - c, p + q), "used 180°"), (90 - x, "gave the complement"), (F(90, p + q), "ignored the constant")],
              [f"sin A = cos B ⇒ A + B = 90°", f"{p}x + {q}x {'+' if c > 0 else '−'} {abs(c)} = 90 ⇒ x = {nf(x)}°"], "sin θ = cos(90° − θ)", "The angles are complementary, not equal.",
              fmt=deg)
    for p, q in [(2, 3), (5, 2), (3, 6), (1, 4)]:
        X.mcq(M, 1, "L1", f"Evaluate {p} tan 35° tan 55° + {q}(sin² 20° + sin² 70°).", p + q,
              [(q, "took tan 35° tan 55° as 0"), (p + 2 * q, "took sin² 20° + sin² 70° as 2"), (p * q, "multiplied"), (p, "dropped the second part")],
              ["tan 35° tan 55° = tan 35° cot 35° = 1", "sin² 20° + sin² 70° = sin² 20° + cos² 20° = 1", f"Total = {p + q}"], "Complementary pairs: tan·tan = 1, sin² + sin² = 1",
              "Pair each angle with its complement.", fmt=n)
    for p, c in [(4, 20), (3, 10), (5, 30), (2, 6)]:
        A = F(90 + c, p + 1)
        X.mcq(M, 1, "L2", f"If sec {p}A = cosec(A − {c}°), with {p}A acute, find A.", A,
              [(F(90 - c, p + 1), "moved the constant the wrong way"), (F(180 + c, p + 1), "used 180°"), (F(c, p - 1), "set the angles equal"), (90 - A, "gave the complement")],
              [f"sec x = cosec y ⇒ x + y = 90°", f"{p}A + A − {c} = 90 ⇒ A = {nf(A)}°"], "sec θ = cosec(90° − θ)", "Watch the sign of the constant.", fmt=deg)
    for p, c in [(2, 15), (3, 10), (4, 5), (2, 30)]:
        A = F(90 - c, p + 1)
        X.mcq(M, 1, "L2", f"If tan {p}A = cot(A + {c}°), with both angles acute, find A.", A,
              [(F(90 + c, p + 1), "moved the constant the wrong way"), (F(c, p - 1), "set the angles equal"), (F(180 - c, p + 1), "used 180°"), (2 * A, "doubled")],
              [f"tan x = cot y ⇒ x + y = 90°", f"{p}A + A + {c} = 90 ⇒ A = {nf(A)}°"], "tan θ = cot(90° − θ)", "Complementary sum is 90°.", fmt=deg)
    for expr, key, w in [("sin((B + C)/2)", "cos(A/2)", ["sin(A/2)", "cos A", "−cos(A/2)"]), ("tan((A + B)/2)", "cot(C/2)", ["tan(C/2)", "cot C", "−tan(C/2)"]),
                         ("cos((A + C)/2)", "sin(B/2)", ["cos(B/2)", "sin B", "−sin(B/2)"]), ("sec((B + C)/2)", "cosec(A/2)", ["sec(A/2)", "cosec A", "cos(A/2)"])]:
        X.mcq(M, 2, "L2", f"In ΔABC, {expr} equals", key, [(w[0], "kept the same function"), (w[1], "forgot the half-angle"), (w[2], "added a sign")],
              ["(B + C)/2 = 90° − A/2 (and similarly for other pairs)", f"⇒ {key}"], "Half-angles in a triangle are complementary pairs", "Switch to the co-function.", kind="conceptual")
    for expr, key, w in [("tan 1° tan 2° tan 3° … tan 89°", 1, [(0, "assumed one factor is 0"), (89, "counted the factors"), (F(1, 2), "took tan 45° as 1/2")]),
                         ("cos 1° cos 2° cos 3° … cos 180°", 0, [(1, "paired them all to 1"), (-1, "took the last factor as the product"), (F(1, 2), "used cos 60°")]),
                         ("cot 15° cot 25° cot 45° cot 65° cot 75°", 1, [(0, "assumed a factor is 0"), (5, "added the factors"), (F(1, 2), "took cot 45° as 1/2")]),
                         ("log tan 1° + log tan 2° + … + log tan 89°", 0, [(1, "took the sum as the product"), (89, "counted terms"), (-1, "took a log as −1")])]:
        X.mcq(M, 2, "L2", f"Find the value of {expr}.", key, w, ["Pair θ with 90° − θ: tan θ tan(90° − θ) = 1; cos 90° = 0", f"Value = {nf(key)}"], "Complementary pairing",
              "Look for a 90° term or full pairing.", fmt=sg)
    for p, q in [(3, 5), (5, 13), (8, 17), (7, 25)]:
        r = math.isqrt(q * q - p * p)
        X.mcq(M, 2, "L3", f"A and B are complementary angles and sin A = {p}/{q}. Find tan B.", F(r, p),
              [(F(p, r), "gave tan A"), (F(r, q), "gave sin B"), (F(q, p), "gave cosec A"), (F(p, q), "copied sin A")],
              [f"cos A = {r}/{q}", f"tan B = cot A = {r}/{p}"], "tan(90° − A) = cot A", "B's ratios are A's co-ratios.", fmt=fr)
    for a, b, key in [(25, 65, 1), (38, 52, 0), (17, 73, 1), (41, 49, 0)]:
        expr = f"sin {a}° cos {b}° + cos {a}° sin {b}°" if key == 1 else f"cos {a}° cos {b}° − sin {a}° sin {b}°"
        X.mcq(M, 2, "L3", f"Find {expr}.", key, [(1 - key, "used the other identity"), (2, "added two 1s"), (-1, "flipped a sign"), (F(1, 2), "took a 30°/60° value")],
              [f"sin {b}° = cos {a}°, cos {b}° = sin {a}°", f"⇒ {'sin² + cos² = 1' if key else 'cos·sin − sin·cos = 0'}"], "Co-function substitution", "Rewrite one angle via its complement.", fmt=sg)
    for d, lab in [(30, "√3/2"), (60, "1/2"), (45, "1/√2"), (60, "sec form: 2")]:
        A = F(90 + d, 2)
        given = {"√3/2": "cos(A − B) = √3/2", "1/2": "cos(A − B) = 1/2", "1/√2": "cos(A − B) = 1/√2", "sec form: 2": "sec(A − B) = 2"}[lab]
        X.mcq(M, 3, "L3", f"If sin(A + B) = 1 and {given}, with A > B and all angles acute, find A.", A,
              [(F(90 - d, 2), "gave B"), (d, "gave A − B"), (90, "gave A + B"), (F(90 + d, 3), "divided by 3")],
              [f"A + B = 90°, A − B = {d}°", f"A = {nf(A)}°"], "Read standard angles, then solve", "Add the two equations.", fmt=deg)
    for i, step in enumerate([10, 6, 2, 18]):
        angs = list(range(step, 90, step))
        val = sum(math.sin(math.radians(t)) ** 2 for t in angs)
        key = round(val)
        assert abs(val - key) < 1e-9
        tita_or_mcq(M, i, 3, "L3", f"Find sin² {step}° + sin² {2 * step}° + … + sin² {90 - step}° (all multiples of {step}° below 90°).", key,
                    [(len(angs), "counted terms"), (key + 1, "added sin² 90°"), (key - 1, "left out one pair"), (2 * len(angs), "took each term as 2")],
                    [f"{len(angs)} terms pair as sin² θ + cos² θ = 1", f"Sum = {len(angs)}/2 = {key}"], "Pair θ with 90° − θ", "No sin² 90° term here.", fmt=nf)


# ════════════════════════ Heights and distances ════════════════════════
def hd():
    M = HD
    for d in [20, 35, 18, 42]:
        X.mcq(M, 1, "L1", f"From a point {d} m from the foot of a tower, the angle of elevation of its top is 60°. Find the tower's height.", rt3(d, " m"),
              [(rt3(F(d, 3), " m"), "used tan 30°"), (nf(d) + " m", "used tan 45°"), (nf(2 * d) + " m", "used sec 60°"), (rt3(F(d, 2), " m"), "used sin 60°")],
              [f"tan 60° = h/{d} ⇒ h = {d}√3 m"], "tan θ = height/distance", "tan 60° = √3.")
    for h in [15, 24, 30, 9]:
        X.mcq(M, 1, "L1", f"Seen from a point on level ground, the top of a {h} m pole is at an elevation of 30°. How far is the point from the pole?", rt3(h, " m"),
              [(rt3(F(h, 3), " m"), "used tan 60°"), (nf(2 * h) + " m", "used the hypotenuse"), (nf(h) + " m", "used 45°"), (rt3(F(h, 2), " m"), "used cos 30°")],
              [f"tan 30° = {h}/d ⇒ d = {h}√3 m"], "d = h/tan θ", "tan 30° = 1/√3.")
    for L in [10, 16, 24, 30]:
        X.mcq(M, 1, "L2", f"A {L} m ladder leans against a wall, making 60° with the ground. How far is its foot from the wall?", nf(F(L, 2)) + " m",
              [(rt3(F(L, 2), " m"), "gave the height"), (nf(L) + " m", "gave the ladder"), (rt3(L, " m"), "used tan 60°"), (nf(F(L, 4)) + " m", "halved twice")],
              [f"cos 60° = d/{L} ⇒ d = {nf(F(L, 2))} m"], "Adjacent = hypotenuse × cos θ", "cos 60° = 1/2.")
    for L in [60, 40, 50, 80]:
        X.mcq(M, 1, "L2", f"A kite string {L} m long makes 45° with the ground. How high is the kite (string straight)?", rt2(F(L, 2), " m"),
              [(nf(L) + " m", "gave the string length"), (rt2(L, " m"), "multiplied by √2"), (nf(F(L, 2)) + " m", "used sin 30°"), (rt3(F(L, 2), " m"), "used sin 60°")],
              [f"h = {L} sin 45° = {L}/√2 = {rt2(F(L, 2))} m"], "Opposite = hypotenuse × sin θ", "sin 45° = 1/√2.")
    for d in [40, 60, 30, 100]:
        X.mcq(M, 2, "L2", f"From two points on the same side of a tower and {d} m apart, the angles of elevation of its top are 30° and 60°. Find the tower's height.", rt3(F(d, 2), " m"),
              [(rt3(d, " m"), "did not halve"), (nf(F(d, 2)) + " m", "dropped √3"), (rt3(F(d, 3), " m"), "used 1/√3"), (nf(d) + " m", "gave the gap")],
              [f"h√3 − h/√3 = {d} ⇒ h(2/√3) = {d}", f"h = {d}√3/2 = {rt3(F(d, 2))} m"], "Two elevations, same side", "Subtract the two distances.")
    for x in [20, 36, 12, 50]:
        X.mcq(M, 2, "L2", f"A tower's shadow is {x} m longer when the sun's elevation is 30° than when it is 60°. Find the tower's height.", rt3(F(x, 2), " m"),
              [(rt3(x, " m"), "did not halve"), (nf(F(x, 2)) + " m", "dropped √3"), (rt3(F(x, 3), " m"), "used 1/√3"), (nf(x) + " m", "gave the gap")],
              [f"h√3 − h/√3 = {x}", f"h = {x}√3/2 = {rt3(F(x, 2))} m"], "Shadow = h cot θ", "Difference of cotangents.")
    for h, side in [(50, "opposite"), (60, "same"), (30, "opposite"), (80, "same")]:
        key = f"{h}(√3 {'+' if side == 'opposite' else '−'} 1) m"
        X.mcq(M, 2, "L3", f"From the top of a {h} m tower, the angles of depression of two cars on {'opposite sides' if side == 'opposite' else 'the same side'} of it, in line with its foot, are 30° and 45°. "
              f"How far apart are the cars?", key,
              [(f"{h}(√3 {'−' if side == 'opposite' else '+'} 1) m", "used the wrong side"), (f"{h}√3 m", "gave only the far car's distance"), (f"{h}(1 + 1/√3) m", "used tan 30° for the far car"),
               (f"{2 * h} m", "assumed both at 45°")],
              [f"Distances: {h}√3 (30°) and {h} (45°)", f"{'Sum' if side == 'opposite' else 'Difference'} = {key}"], "Distance = h cot θ", "Opposite sides add; same side subtracts.",
              kind="conceptual")
    for h in [30, 45, 60, 21]:
        key = f"{h} + {nf(F(h, 3))}√3 m"
        X.mcq(M, 2, "L3", f"From the top of a {h} m building, the angle of elevation of a tower's top is 30° and the angle of depression of its foot is 45°. How tall is the tower?", key,
              [(f"{h} + {h}√3 m", "used tan 60°"), (f"{nf(F(h, 3))}√3 m", "left out the building"), (f"{2 * h} m", "used 45° twice"), (f"{h} − {nf(F(h, 3))}√3 m", "subtracted")],
              [f"Gap = {h} m (45°)", f"Extra height = {h} tan 30° = {nf(F(h, 3))}√3", f"Tower = {key}"], "Split the tower at the building's top", "The building's height is part of the tower.",
              kind="conceptual")
    for k, t in [(50, 10), (40, 16), (45, 10), (75, 25)]:
        d = 2 * k
        v = F(d, t) * F(18, 5)
        X.mcq(M, 3, "L3", f"From the top of a {k}√3 m cliff, the angle of depression of a boat changes from 30° to 60° in {t} seconds as it sails straight towards the cliff. Find its speed in km/h.", v,
              [(F(d, t), "gave m/s"), (F(k, t) * F(18, 5), "used half the distance"), (F(4 * k, t) * F(18, 5), "doubled the distance"), (F(d, t) * F(5, 18), "converted the wrong way")],
              [f"Distances: {k}√3·√3 = {3 * k} m and {k}√3/√3 = {k} m", f"Moved {d} m in {t} s = {nf(F(d, t))} m/s = {nf(v)} km/h"], "Distance = h cot θ, then speed",
              "Convert m/s to km/h (× 18/5).", fmt=lambda x: nf(x) + " km/h")
    for i, h in enumerate([8, 12, 15, 20]):
        tita_or_mcq(M, i, 3, "L3", f"A flagstaff stands on a {h} m building. From a point on the ground, the angles of elevation of the building's top and the flagstaff's top are 30° and 60°. "
                    f"How long is the flagstaff (in m)?", 2 * h,
                    [(h, "assumed equal parts"), (3 * h, "gave the total height"), (4 * h, "doubled twice"), (F(h, 2), "halved")],
                    [f"Distance = {h}√3", f"Total height = {h}√3 × √3 = {3 * h} ⇒ flagstaff = {2 * h}"], "Same distance, two elevations", "Subtract the building.", fmt=u(" m"))


# ════════════════════════ Trigonometric ratios and identities ════════════════════════
def tr():
    M = TR
    for p, q in [(3, 5), (5, 13), (8, 17), (20, 29)]:
        r = math.isqrt(q * q - p * p)
        X.mcq(M, 1, "L1", f"If sin θ = {p}/{q} (θ acute), find tan θ.", F(p, r),
              [(F(r, p), "gave cot θ"), (F(r, q), "gave cos θ"), (F(q, r), "gave sec θ"), (F(p, q), "copied sin θ")],
              [f"cos θ = {r}/{q}", f"tan θ = {p}/{r}"], "tan = sin/cos via the triangle", "Find the third side first.", fmt=fr)
    for a, b, c in [(4, 4, 1), (8, 4, 2), (12, 8, 3), (4, 12, 5)]:
        key = F(a, 4) + F(3 * b, 4) + c
        X.mcq(M, 1, "L1", f"Evaluate {a} sin² 30° + {b} cos² 30° + {c} tan² 45°.", key,
              [(F(3 * a, 4) + F(b, 4) + c, "swapped sin 30° and cos 30°"), (F(a, 4) + F(3 * b, 4), "dropped the tan term"), (F(a, 4) + F(b, 4) + c, "took cos² 30° as 1/4"), (a + b + c, "took every ratio as 1")],
              [f"sin² 30° = 1/4, cos² 30° = 3/4, tan² 45° = 1", f"{nf(F(a, 4))} + {nf(F(3 * b, 4))} + {c} = {nf(key)}"], "Standard values", "Square each ratio.", fmt=nf)
    for expr, key, w in [("(1 + tan² θ) cos² θ", "1", [("sec² θ", "stopped after 1 + tan² θ = sec² θ"), ("tan² θ", "dropped the 1"), ("cos² θ", "ignored the bracket")]),
                         ("sin⁴ θ − cos⁴ θ", "2 sin² θ − 1", [("1", "took (sin² + cos²) as the answer"), ("1 − 2 sin² θ", "reversed the order"), ("sin² θ − cos² θ + 1", "added 1")]),
                         ("(sec θ − tan θ)(sec θ + tan θ)", "1", [("sec² θ + tan² θ", "added the squares"), ("0", "cancelled the terms"), ("2 sec θ", "added the brackets")]),
                         ("(sin θ + cos θ)² + (sin θ − cos θ)²", "2", [("1", "kept one square"), ("4 sin θ cos θ", "kept the cross terms"), ("2 + 4 sin θ cos θ", "doubled the cross term")])]:
        X.mcq(M, 1, "L2", f"Simplify {expr}.", key, [(x, e) for x, e in w], ["Use sin² + cos² = 1 and 1 + tan² = sec²", f"= {key}"], "Pythagorean identities", "Factor before expanding.",
              kind="conceptual")
    for p, q in [(4, 3), (5, 2), (3, 1), (7, 3)]:
        key = F(p * p - q * q, p * p + q * q)
        X.mcq(M, 1, "L2", f"If tan θ = {p}/{q}, find ({p} sin θ − {q} cos θ)/({p} sin θ + {q} cos θ).", key,
              [(F(p - q, p + q), "dropped the squares"), (F(p * p + q * q, p * p - q * q), "inverted"), (F(p * p - q * q, p * p), "divided by p²"), (F(p, q), "copied tan θ")],
              ["Divide top and bottom by cos θ", f"({p}·{p}/{q} − {q})/({p}·{p}/{q} + {q}) = {fr(key)}"], "Divide through by cos θ", "Substitute tan θ after dividing.", fmt=fr)
    for p in [2, 3, 5, 4]:
        key = (p + F(1, p)) / 2
        X.mcq(M, 2, "L2", f"If sec θ + tan θ = {p}, find sec θ.", key,
              [((p - F(1, p)) / 2, "gave tan θ"), (F(1, p), "gave sec θ − tan θ"), (F(p, 2), "halved"), (p + F(1, p), "forgot to halve")],
              [f"sec θ − tan θ = 1/{p}", f"Adding: 2 sec θ = {p} + 1/{p} ⇒ sec θ = {fr(key)}"], "sec² − tan² = 1 ⇒ (sec + tan)(sec − tan) = 1", "Add the two equations.", fmt=fr)
    for p, q in [(4, 5), (12, 13), (15, 17), (3, 5)]:
        s = math.isqrt(q * q - p * p)
        key = F(q + p, s)
        X.mcq(M, 2, "L2", f"If cos θ = {p}/{q} (θ acute), find cosec θ + cot θ.", key,
              [(F(q - p, s), "used cosec θ − cot θ"), (F(q, s), "gave cosec θ"), (F(p, s), "gave cot θ"), (F(q + p, q), "divided by the hypotenuse")],
              [f"sin θ = {s}/{q}", f"(1 + cos θ)/sin θ = {q + p}/{s} = {nf(key)}"], "cosec + cot = (1 + cos)/sin", "Use the third side.", fmt=nf)
    for a, b in [(3, 4), (5, 12), (8, 15), (7, 24)]:
        X.mcq(M, 2, "L3", f"Find the maximum value of {a} sin θ + {b} cos θ.", math.isqrt(a * a + b * b),
              [(a + b, "added the coefficients"), (abs(a - b), "subtracted"), (a * a + b * b, "forgot the root"), (max(a, b), "took the larger coefficient")],
              [f"Max = √({a}² + {b}²) = {math.isqrt(a * a + b * b)}"], "a sin θ + b cos θ ranges over ±√(a² + b²)", "Both terms cannot peak together.", fmt=n)
    for a, b in [(9, 16), (4, 25), (16, 49), (1, 36)]:
        key = 2 * math.isqrt(a) * math.isqrt(b)
        X.mcq(M, 2, "L3", f"Find the minimum value of {a} sec² θ + {b} cos² θ.", key,
              [(a + b, "set θ = 0"), (math.isqrt(a * b), "forgot the 2"), (F(a + b, 2), "averaged"), (abs(b - a), "subtracted")],
              [f"AM ≥ GM: {a} sec² θ + {b} cos² θ ≥ 2√({a}·{b}) = {key}", "Reached when sec⁴ θ = b/a (here valid since b > a)"], "AM–GM on reciprocal terms", "sec² θ · cos² θ = 1.",
              fmt=n)
    for given, ask, key in [("sin θ + sin² θ = 1", "cos² θ + cos⁴ θ", 1), ("tan θ + cot θ = 2", "tan² θ + cot² θ", 2), ("tan θ + cot θ = 3", "tan² θ + cot² θ", 7),
                            ("cos θ + cos² θ = 1", "sin² θ + sin⁴ θ", 1)]:
        X.mcq(M, 3, "L3", f"If {given}, find {ask}.", key,
              [(key + 2, "added 2 instead of subtracting"), (key + 1, "added 1"), (key * 2 if key * 2 != key + 2 else key + 3, "doubled"), (0 if key else 1, "assumed the terms cancel")],
              [f"Use the given relation to swap one ratio for the other", f"Value = {key}"], "Square or substitute the given relation", "(x + 1/x)² = x² + 1/x² + 2.", fmt=n)
    for i, k in enumerate([3, 4, 5, 6]):
        key = k ** 3 - 3 * k
        tita_or_mcq(M, i, 3, "L3", f"If tan θ + cot θ = {k}, find tan³ θ + cot³ θ.", key,
                    [(k ** 3, "dropped the 3k term"), (k ** 3 + 3 * k, "added 3k"), (k ** 3 - k, "subtracted k"), (3 * k, "kept only 3k")],
                    [f"x³ + 1/x³ = (x + 1/x)³ − 3(x + 1/x)", f"= {k ** 3} − {3 * k} = {key}"], "a³ + b³ with ab = 1", "tan θ · cot θ = 1.", fmt=n)


for fn in (ap, ci, ct, cs, co, la, qp, rs, tp, vs, ca, hd, tr):
    fn()
X.finish()
