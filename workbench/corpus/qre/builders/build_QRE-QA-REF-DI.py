"""QRE-QA-REF-DI builder (QA-REF-1): Data Interpretation — 7 microtopics × 40 (16 · 16 · 8).

Every microtopic is built from grouped sets (QR-c): 10 original data sets × 4 questions, given as
text / markdown tables (no images). Bar, line and pie charts are given as their plotted values.
Data are generated from fixed seeds (deterministic); every key and distractor is computed, and every
distractor carries the error that produces it. Data-sufficiency sets share a scenario and are keyed
by exhaustive enumeration (qab_common.ds_eval).
"""
import os as _os, sys, random
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("DI")

TAB = "qa-tabular-data-interpretation-e6e4b3de"
BAR = "qa-bar-and-line-graph-interpretation-35302e14"
PIE = "qa-pie-chart-interpretation-32cf3346"
CAS = "qa-caselet-data-interpretation-372ea92b"
SET = "qa-set-based-data-interpretation-8e13c5a7"
MIX = "qa-mixed-and-combined-di-4edc5bb5"
DSF = "qa-data-sufficiency-0fd64dd8"

LEVELS = {1: ("L1", "L1", "L2", "L2"), 2: ("L2", "L2", "L3", "L3"), 3: ("L3", "L3", "L4", "L4")}


def rt(a, b):
    a, b = F(a), F(b)
    lc = math.lcm(a.denominator, b.denominator)
    x, y = int(a * lc), int(b * lc)
    g = math.gcd(x, y)
    return f"{x // g} : {y // g}"


def p2(v):
    return n(v, 2)


def pos(c):
    return [x for x in c if isinstance(x[0], str) or x[0] > 0]


def emit(M, band, gid, stim, qs):
    """qs: list of 4 dicts (q, key, cands, steps, formula, trap, fmt, unit)."""
    assert len(qs) == 4
    for lv, q in zip(LEVELS[band], qs):
        cands = q["cands"]
        if not q.get("signed") and not isinstance(q["key"], str) and q["key"] > 0:
            cands = [c for c in cands if isinstance(c[0], str) or c[0] > 0]
        X.mcq(M, band, lv, stim + "\n\n" + q["q"], q["key"], cands, q["steps"], q["formula"], q["trap"],
              fmt=q.get("fmt", p2), unit=q.get("unit", ""), kind="case", group=gid)


def Q(q, key, cands, steps, formula, trap, fmt=p2, unit="", signed=False):
    return dict(q=q, key=key, cands=cands, steps=steps, formula=formula, trap=trap, fmt=fmt, unit=unit, signed=signed)


# ════════════════════════ shared table templates (rows = entities, cols = periods) ════════════════════════
def t_total(names, cols, V, c, unit):
    s = sum(V[r][c] for r in range(len(names)))
    return Q(f"What is the total for {cols[c]} across all {len(names)}?", s,
             [(s - V[-1][c], "missed the last row"), (sum(V[r][(c + 1) % len(cols)] for r in range(len(names))), "read the wrong column"),
              (s + V[0][c], "counted the first row twice"), (F(s, len(names)), "gave the average")],
             [" + ".join(str(V[r][c]) for r in range(len(names))) + f" = {s}"], "Column total", "Add every row of the right column.", unit=unit)


def t_diff(names, cols, V, r1, r2, c, unit):
    d = abs(V[r1][c] - V[r2][c])
    o = (c + 1) % len(cols)
    return Q(f"By how much does {names[r1]} differ from {names[r2]} in {cols[c]}?", d,
             pos([(V[r1][c] + V[r2][c], "added the two values"), (abs(V[r1][o] - V[r2][o]), "read the wrong column"), (abs(V[r1][c] - V[r2][o]), "compared across columns"),
                  (d + 5, "misread one value by 5")]),
             [f"{V[r1][c]} − {V[r2][c]} = {d}" if V[r1][c] >= V[r2][c] else f"{V[r2][c]} − {V[r1][c]} = {d}"], "Difference of two cells", "Stay in one column.", unit=unit)


def t_avg_row(names, cols, V, r, unit):
    s = sum(V[r])
    return Q(f"What is the average for {names[r]} over {cols[0]}–{cols[-1]}?", F(s, len(cols)),
             [(s, "forgot to divide"), (F(sum(V[r][:-1]), len(cols) - 1), "left out the last column"), (F(s, len(cols) + 1), "divided by one too many"),
              (F(V[r][0] + V[r][-1], 2), "averaged only the ends")],
             [f"({' + '.join(map(str, V[r]))})/{len(cols)} = {p2(F(s, len(cols)))}"], "Average = total/count", "Divide by the number of columns.", unit=unit)


def t_ratio(names, cols, V, r1, c1, r2, c2):
    a, b = V[r1][c1], V[r2][c2]
    return Q(f"Give, in lowest terms, the ratio of {names[r1]} in {cols[c1]} to {names[r2]} in {cols[c2]}.", rt(a, b),
             [(rt(b, a), "inverted the ratio"), (rt(a, V[r2][c1]), f"took {names[r2]} from {cols[c1]}"), (rt(V[r1][c2], b), f"took {names[r1]} from {cols[c2]}"),
              (rt(a - b if a > b else b - a, b), "used the difference")],
             [f"{a} : {b} = {rt(a, b)}"], "Ratio of two cells, reduced", "Keep the order asked.", fmt=str)


def t_pct(names, cols, V, r, c1, c2):
    a, b = V[r][c1], V[r][c2]
    assert b > a
    k = F(b - a, a) * 100
    return Q(f"By what percentage did {names[r]} rise from {cols[c1]} to {cols[c2]}?", k,
             [(F(b - a, b) * 100, "used the later value as base"), (F(b, a) * 100, "gave the ratio as a percent"), (b - a, "gave the absolute rise"),
              (F(b - a, a) * 10, "slipped a decimal place")],
             [f"({b} − {a})/{a} × 100 = {p2(k)}%"], "% change = change/old × 100", "The base is the earlier value.", fmt=lambda v: p2(v) + "%")


def t_share(names, cols, V, r, c):
    tot = sum(V[x][c] for x in range(len(names)))
    v = V[r][c]
    k = F(v, tot) * 100
    o = (c + 1) % len(cols)
    return Q(f"What percentage of the {cols[c]} total came from {names[r]}?", k,
             [(F(v, tot - v) * 100, "compared with the rest instead of the total"), (F(v, sum(V[x][o] for x in range(len(names)))) * 100, "used another column's total"),
              (F(v, sum(map(sum, V))) * 100, "used the grand total"), (F(tot, v), "inverted the share")],
             [f"Total = {tot}", f"{v}/{tot} × 100 = {p2(k)}%"], "Share = part/total × 100", "Use the total of the same column.", fmt=lambda v: p2(v) + "%")


def t_maxgrowth(names, cols, V, c1, c2):
    g = [F(V[r][c2] - V[r][c1], V[r][c1]) for r in range(len(names))]
    ab = [V[r][c2] - V[r][c1] for r in range(len(names))]
    k = max(range(len(names)), key=lambda r: g[r])
    assert sorted(g)[-1] != sorted(g)[-2]
    cands = [(names[max(range(len(names)), key=lambda r: ab[r])], "picked the largest absolute rise"), (names[max(range(len(names)), key=lambda r: V[r][c2])], f"picked the largest {cols[c2]} value"),
             (names[min(range(len(names)), key=lambda r: g[r])], "picked the smallest growth"), (names[max(range(len(names)), key=lambda r: V[r][c1])], f"picked the largest {cols[c1]} value")]
    cands += [(names[r], "misjudged a close growth rate") for r in sorted(range(len(names)), key=lambda r: -g[r])[1:]]
    return Q(f"Which one had the highest percentage growth from {cols[c1]} to {cols[c2]}?", names[k], cands,
             ["Growth: " + ", ".join(f"{names[r]} {p2(g[r] * 100)}%" for r in range(len(names)))], "Compare change/old for each", "Largest rise ≠ largest % rise.", fmt=str)


def t_ratio_sums(names, cols, V, rs, c1, c2):
    a = sum(V[r][c1] for r in rs)
    b = sum(V[r][c2] for r in rs)
    others = [r for r in range(len(names)) if r not in rs]
    a2, b2 = sum(V[r][c1] for r in others), sum(V[r][c2] for r in others)
    lab = " and ".join(names[r] for r in rs)
    return Q(f"For {lab} together, what is the ratio of the {cols[c1]} total to the {cols[c2]} total?", rt(a, b),
             [(rt(b, a), "inverted the ratio"), (rt(a2, b2), "used the other rows"), (rt(V[rs[0]][c1], V[rs[0]][c2]), f"used {names[rs[0]]} only"),
              (rt(a + a2, b + b2), "used every row")],
             [f"{cols[c1]}: {a}; {cols[c2]}: {b}", f"Ratio = {rt(a, b)}"], "Add first, then form the ratio", "Ratios of sums are not sums of ratios.", fmt=str)


def t_project(names, cols, V, r, unit):
    a, b = V[r][-2], V[r][-1]
    k = F(b * b, a)
    return Q(f"If {names[r]} grows at the same percentage rate from {cols[-1]} to the next period as it did from {cols[-2]} to {cols[-1]}, what will the next value be?", k,
             [(2 * b - a, "added the same absolute rise"), (b + F(b - a, a) * 100, "added the percent as a number"), (b * (1 + F(b - a, 2 * a)), "halved the growth"),
              (F(a * a, b) if b < a else b + a, "applied the rate to the earlier value")],
             [f"Rate = ({b} − {a})/{a} = {p2(F(b - a, a) * 100)}%", f"Next = {b} × {b}/{a} = {p2(k)}"], "Same % rate ⇒ multiply by b/a again", "Equal % rise is not an equal absolute rise.",
             unit=unit)


def t_avg_growth(names, cols, V, r):
    a, b, c = V[r][0], V[r][1], V[r][2]
    g1, g2 = F(b - a, a) * 100, F(c - b, b) * 100
    k = (g1 + g2) / 2
    return Q(f"What is the average of {names[r]}'s two yearly percentage changes ({cols[0]}→{cols[1]} and {cols[1]}→{cols[2]})?", k,
             [(F(c - a, a) * 50, "halved the two-period change"), (F(c - a, a) * 100, "gave the two-period change"), (g2, "used only the second change"), (g1, "used only the first change")],
             [f"{cols[0]}→{cols[1]}: {p2(g1)}%; {cols[1]}→{cols[2]}: {p2(g2)}%", f"Average = {p2(k)}%"], "Average of the period changes",
             "Each change uses its own base.", fmt=lambda v: p2(v) + "%")


def t_pct_total(names, cols, V, c1, c2):
    a = sum(V[r][c1] for r in range(len(names)))
    b = sum(V[r][c2] for r in range(len(names)))
    assert b != a
    k = F(abs(b - a), a) * 100
    word = "more" if b > a else "less"
    return Q(f"By what percentage is the {cols[c2]} total {word} than the {cols[c1]} total?", k,
             [(F(abs(b - a), b) * 100, "used the wrong total as base"), (abs(b - a), "gave the absolute gap"), (F(b, a) * 100, "gave the ratio as a percent"),
              (F(abs(b - a), a) * 10, "slipped a decimal place")],
             [f"Totals: {cols[c1]} {a}, {cols[c2]} {b}", f"|{b} − {a}|/{a} × 100 = {p2(k)}%"], "Compare with the base named after 'than'",
             "The 'than' total is the base.", fmt=lambda v: p2(v) + "%")


def t_count_above(names, cols, V, c):
    avg = F(sum(V[r][c] for r in range(len(names))), len(names))
    k = sum(1 for r in range(len(names)) if V[r][c] > avg)
    o = (c + 1) % len(cols)
    avg_o = F(sum(V[r][o] for r in range(len(names))), len(names))
    return Q(f"How many of the {len(names)} were above the {cols[c]} average in {cols[c]}?", k,
             [(sum(1 for r in range(len(names)) if V[r][c] >= avg) + (1 if all(V[r][c] != avg for r in range(len(names))) else 0), "counted values at or near the average"),
              (sum(1 for r in range(len(names)) if V[r][c] > avg_o), "used the other column's average"), (len(names) - k, "counted those below"), (k + 2, "miscounted")],
             [f"Average = {p2(avg)}", f"Above it: {', '.join(names[r] for r in range(len(names)) if V[r][c] > avg)}"], "Find the mean, then compare",
             "Compute the average before counting.", fmt=n)


TAB_THEMES = [("factories", ["P", "Q", "R", "S", "T"], "units made (thousands)"), ("bank branches", ["Agra", "Bhopal", "Cuttack", "Dehradun", "Erode"], "loans disbursed (₹ crore)"),
              ("districts", ["North", "South", "East", "West", "Central"], "wheat output ('000 tonnes)"), ("stores", ["S1", "S2", "S3", "S4", "S5"], "laptops sold"),
              ("colleges", ["Arts", "Commerce", "Science", "Law", "Design"], "students enrolled"), ("airlines", ["AirA", "AirB", "AirC", "AirD", "AirE"], "passengers flown ('000)"),
              ("power plants", ["Hydel", "Thermal", "Solar", "Wind", "Gas"], "electricity generated (GWh)"), ("publishers", ["Lotus", "Maple", "Neem", "Oak", "Pine"], "books printed ('000)"),
              ("hospitals", ["H1", "H2", "H3", "H4", "H5"], "patients treated"), ("ports", ["Alpha", "Beta", "Gamma", "Delta", "Omega"], "cargo handled ('000 tonnes)")]
YEARS = [["2021", "2022", "2023"], ["2022", "2023", "2024"], ["2020", "2021", "2022"], ["Q1", "Q2", "Q3"], ["2023", "2024", "2025"]]


def make_table(rng, rows, cols, lo, hi, step, rising=True, check=None):
    for _ in range(5000):
        if rising:
            V = []
            for _r in range(rows):
                row = [rng.randrange(lo, hi, step)]
                for _c in range(cols - 1):
                    row.append(row[-1] + rng.randrange(step, (hi - lo) // 3, step))
                V.append(row)
        else:
            V = [[rng.randrange(lo, hi, step) for _ in range(cols)] for _ in range(rows)]
        if check and not check(V):
            continue
        return V
    raise AssertionError("no table")


def growth_ok(V):
    g = [F(V[r][2] - V[r][0], V[r][0]) for r in range(len(V))]
    ab = [V[r][2] - V[r][0] for r in range(len(V))]
    gs = sorted(g)
    return gs[-1] != gs[-2] and max(range(len(V)), key=lambda r: g[r]) != max(range(len(V)), key=lambda r: ab[r]) and \
        max(range(len(V)), key=lambda r: g[r]) != max(range(len(V)), key=lambda r: V[r][2])


def tab():
    M = TAB
    rng = random.Random(4101)
    for i, (ent, names, unit) in enumerate(TAB_THEMES):
        band = 1 if i < 4 else 2 if i < 8 else 3
        cols = YEARS[i % len(YEARS)]
        V = make_table(rng, 5, 3, 40, 200, 5, rising=True, check=growth_ok)
        stim = f"The table gives {unit} for five {ent} over three periods.\n\n" + table([ent[:-1].capitalize() if not ent.endswith("es") else ent[:-2].capitalize()] + cols,
                                                                                        [[nm_] + V[r] for r, nm_ in enumerate(names)])
        a, b = rng.sample(range(5), 2)
        if band == 1:
            qs = [t_total(names, cols, V, 2, ""), t_diff(names, cols, V, a, b, 1, ""), t_avg_row(names, cols, V, b, ""), t_ratio(names, cols, V, a, 0, b, 2)]
        elif band == 2:
            qs = [t_pct(names, cols, V, a, 0, 2), t_share(names, cols, V, b, 1), t_maxgrowth(names, cols, V, 0, 2), t_ratio_sums(names, cols, V, sorted([a, b]), 0, 2)]
        else:
            qs = [t_project(names, cols, V, a, ""), t_avg_growth(names, cols, V, b), t_pct_total(names, cols, V, 0, 2), t_count_above(names, cols, V, 2)]
        emit(M, band, f"QRFDI-TAB-{i + 1}", stim, qs)


# ════════════════════════ Bar and line graphs (values read off the chart) ════════════════════════
BAR_THEMES = [("bar", "exports", "imports", "₹ crore"), ("line", "revenue", "expenses", "₹ lakh"), ("bar", "cars produced", "cars sold", "thousand"),
              ("line", "rainfall in town X", "rainfall in town Y", "mm"), ("bar", "applications from men", "applications from women", "hundred"),
              ("line", "visitors to Park A", "visitors to Park B", "thousand"), ("bar", "wheat procured", "rice procured", "lakh tonnes"),
              ("line", "online orders", "store orders", "thousand"), ("bar", "boys enrolled", "girls enrolled", "hundred"), ("line", "electricity demand", "electricity supply", "MW × 100")]


def bar():
    M = BAR
    rng = random.Random(4202)
    for i, (kind, s1, s2, unit) in enumerate(BAR_THEMES):
        band = 1 if i < 4 else 2 if i < 8 else 3
        yrs = [str(2019 + j) for j in range(6)]
        for _ in range(5000):
            A = [rng.randrange(150, 500, 10) for _ in range(6)]
            B = [rng.randrange(150, 500, 10) for _ in range(6)]
            gA = [F(A[j] - A[j - 1], A[j - 1]) for j in range(1, 6)]
            diffs = [A[j] - B[j] for j in range(6)]
            ratios = [abs(F(A[j], B[j]) - 1) for j in range(6)]
            if (len(set(gA)) == 5 and sorted(gA)[-1] > 0 and len(set(map(abs, diffs))) == 6 and 1 < sum(1 for d in diffs if d > 0) < 5 and len(set(ratios)) == 6
                    and A[-1] > A[-2] and sum(A) != sum(B) and all(d != 0 for d in diffs)):
                break
        what = "bar chart" if kind == "bar" else "line graph"
        stim = (f"A {what} shows {s1} and {s2} (in {unit}) for {yrs[0]}–{yrs[-1]}. The plotted values are:\n\n" +
                table(["Year"] + yrs, [[s1.capitalize()] + A, [s2.capitalize()] + B]))
        y1, y2 = sorted(rng.sample(range(6), 2))
        if band == 1:
            j = rng.randrange(6)
            d = abs(A[j] - B[j])
            q1 = Q(f"What is the gap between {s1} and {s2} in {yrs[j]}?", d,
                   pos([(A[j] + B[j], "added the two values"), (abs(A[(j + 1) % 6] - B[(j + 1) % 6]), "read the next year"), (abs(A[j] - B[(j + 1) % 6]), "compared across years"),
                        (d + 10, "misread one value by 10")]), [f"|{A[j]} − {B[j]}| = {d}"], "Read both series at one year", "Stay on the same year.", unit="")
            sA = sum(A)
            q2 = Q(f"What is the total of {s1} over the six years?", sA, [(sA - A[-1], "left out the last year"), (sum(B), f"added {s2} instead"), (sA + A[0], "counted the first year twice"),
                                                                           (F(sA, 6), "gave the average")], [" + ".join(map(str, A)) + f" = {sA}"], "Sum the series", "Six values, one series.", unit="")
            k = max(range(6), key=lambda t: A[t])
            q3 = Q(f"In which year was {s1} the highest?", yrs[k], [(yrs[max(range(6), key=lambda t: B[t])], f"read the {s2} series"), (yrs[min(range(6), key=lambda t: A[t])], "picked the lowest"),
                                                                      (yrs[max(range(6), key=lambda t: A[t] - B[t])], "picked the biggest gap"), (yrs[(k + 1) % 6], "misread the year axis")],
                   [f"Highest {s1}: {A[k]} in {yrs[k]}"], "Scan for the maximum", "Read the right series.", fmt=str)
            q4 = Q(f"What is the average of {s2} for {yrs[y1]} and {yrs[y2]}?", F(B[y1] + B[y2], 2),
                   [(B[y1] + B[y2], "forgot to divide"), (F(A[y1] + A[y2], 2), f"used {s1}"), (F(sum(B[y1:y2 + 1]), y2 - y1 + 1), "averaged every year in between"), (F(B[y1] + B[y2], 3), "divided by 3")],
                   [f"({B[y1]} + {B[y2]})/2 = {p2(F(B[y1] + B[y2], 2))}"], "Average of two readings", "Only the two years named.", unit="")
            qs = [q1, q2, q3, q4]
        elif band == 2:
            a, b = A[y1], A[y2]
            pc_ = F(b - a, a) * 100
            q1 = Q(f"By what percentage did {s1} change from {yrs[y1]} to {yrs[y2]}?", (("rise of " if b > a else "fall of ") + p2(abs(pc_)) + "%"),
                   [(("rise of " if b > a else "fall of ") + p2(abs(F(b - a, b) * 100)) + "%", "used the later value as base"),
                    (("fall of " if b > a else "rise of ") + p2(abs(pc_)) + "%", "reversed the direction"), (("rise of " if b > a else "fall of ") + p2(abs(b - a)) + "%", "gave the absolute change as a percent"),
                    (("rise of " if b > a else "fall of ") + p2(abs(pc_) / 10) + "%", "slipped a decimal place")],
                   [f"({b} − {a})/{a} × 100 = {p2(pc_)}%"], "% change on the earlier value", "Base = the earlier year.", fmt=str)
            q2 = Q(f"Give, in lowest terms, the ratio of total {s1} to total {s2} over the six years.", rt(sum(A), sum(B)),
                   [(rt(sum(B), sum(A)), "inverted the ratio"), (rt(A[-1], B[-1]), "used only the last year"), (rt(sum(A[:-1]), sum(B[:-1])), "left out the last year"),
                    (rt(sum(A), sum(A) + sum(B)), "compared with the combined total")], [f"Totals {sum(A)} and {sum(B)}", f"Ratio = {rt(sum(A), sum(B))}"], "Sum, then reduce",
                   "Keep the order asked.", fmt=str)
            cnt = sum(1 for j in range(6) if A[j] > B[j])
            q3 = Q(f"In how many of the six years did {s1} exceed {s2}?", cnt, [(6 - cnt, "counted the opposite years"), (cnt + 1, "counted a near-tie"), (cnt - 1, "missed a year"), (6, "assumed every year")],
                   [f"Years with {s1} > {s2}: {', '.join(yrs[j] for j in range(6) if A[j] > B[j])}"], "Compare year by year", "Check every year.", fmt=n)
            k = max(range(1, 6), key=lambda j: gA[j - 1])
            kab = max(range(1, 6), key=lambda j: A[j] - A[j - 1])
            q4 = Q(f"In which year did {s1} grow fastest in percentage terms over the previous year?", yrs[k],
                   [(yrs[kab], "picked the largest absolute rise"), (yrs[max(range(6), key=lambda t: A[t])], "picked the highest value"), (yrs[min(range(1, 6), key=lambda j: gA[j - 1])], "picked the slowest"),
                    (yrs[k - 1], "credited the base year")] + [(yrs[j], "misjudged a close rate") for j in range(1, 6)],
                   ["Changes: " + ", ".join(f"{yrs[j]} {p2(gA[j - 1] * 100)}%" for j in range(1, 6))], "Year-on-year % change", "Largest jump ≠ largest % jump.", fmt=str)
            qs = [q1, q2, q3, q4]
        else:
            k = F(A[-1] * A[-1], A[-2])
            q1 = Q(f"If {s1} grows from {yrs[-1]} to {int(yrs[-1]) + 1} at the same percentage rate as from {yrs[-2]} to {yrs[-1]}, what will it be in {int(yrs[-1]) + 1}?", k,
                   [(2 * A[-1] - A[-2], "added the same absolute rise"), (A[-1] + F(A[-1] - A[-2], A[-2]) * 100, "added the percent as a number"),
                    (A[-1] * (1 + F(A[-1] - A[-2], 2 * A[-2])), "halved the growth"), (A[-1] + A[-2], "added the two years")],
                   [f"Rate = {p2(F(A[-1] - A[-2], A[-2]) * 100)}%", f"{A[-1]} × {A[-1]}/{A[-2]} = {p2(k)}"], "Same % rate ⇒ multiply by the same factor", "Equal % rise is not equal absolute rise.")
            tA, tB = sum(A), sum(B)
            k2 = F(abs(tA - tB), tB) * 100
            q2 = Q(f"By what percentage is total {s1} {'more' if tA > tB else 'less'} than total {s2} over the six years?", k2,
                   [(F(abs(tA - tB), tA) * 100, "used the wrong base"), (abs(tA - tB), "gave the absolute gap"), (F(tA, tB) * 100, "gave the ratio as a percent"), (k2 / 6, "averaged over the years")],
                   [f"Totals {tA} and {tB}", f"|{tA} − {tB}|/{tB} × 100 = {p2(k2)}%"], "Base = the total after 'than'", "The comparison base is the second total.",
                   fmt=lambda v: p2(v) + "%")
            ds_ = [A[j] - B[j] for j in range(6)]
            k3 = F(sum(ds_), 6)
            q3 = Q(f"What is the average yearly value of ({s1} − {s2}) over the six years? (A negative answer means {s2} was larger on average.)", k3,
                   [(F(sum(map(abs, ds_)), 6), "ignored the signs"), (sum(ds_), "forgot to divide"), (F(sum(ds_), 5), "divided by 5"), (-k3, "reversed the subtraction")],
                   [f"Yearly gaps: {', '.join(map(str, ds_))}", f"Average = {p2(k3)}"], "Mean of signed differences", "Keep the sign of each gap.",
                   fmt=lambda v: p2(v), signed=True)
            kk = min(range(6), key=lambda j: abs(F(A[j], B[j]) - 1))
            q4 = Q(f"In which year was the ratio of {s1} to {s2} closest to 1?", yrs[kk],
                   [(yrs[min(range(6), key=lambda j: abs(A[j] - B[j]))], "used the smallest absolute gap"), (yrs[max(range(6), key=lambda j: abs(F(A[j], B[j]) - 1))], "picked the farthest"),
                    (yrs[max(range(6), key=lambda j: A[j])], f"picked the highest {s1}")] + [(yrs[j], "misjudged a close ratio") for j in sorted(range(6), key=lambda j: abs(F(A[j], B[j]) - 1))[1:]],
                   ["Ratios: " + ", ".join(f"{yrs[j]} {n(F(A[j], B[j]), 3)}" for j in range(6))], "Compare A/B with 1", "Smallest gap is not always the ratio nearest 1.", fmt=str)
            qs = [q1, q2, q3, q4]
        emit(M, band, f"QRFDI-BAR-{i + 1}", stim, qs)


# ════════════════════════ Pie charts ════════════════════════
PIE_THEMES = [("monthly household budget", "₹", ["Food", "Rent", "Transport", "Education", "Health", "Savings"]),
              ("cost of printing a book", "₹ per copy ×", ["Paper", "Printing", "Binding", "Royalty", "Transport", "Promotion"]),
              ("students of a university by faculty", "students", ["Arts", "Science", "Commerce", "Law", "Medicine", "Engineering"]),
              ("a firm's sales by region", "₹ lakh", ["North", "South", "East", "West", "Central", "Overseas"]),
              ("a city's waste by type", "tonnes", ["Organic", "Plastic", "Paper", "Glass", "Metal", "Other"]),
              ("a state's budget by sector", "₹ crore", ["Health", "Education", "Roads", "Power", "Water", "Others"]),
              ("visitors to a museum by gallery", "visitors", ["Coins", "Textiles", "Sculpture", "Paintings", "Arms", "Maps"]),
              ("a farm's land by crop", "hectares", ["Wheat", "Rice", "Pulses", "Cotton", "Sugarcane", "Fallow"]),
              ("a company's staff by department", "employees", ["Sales", "Production", "Finance", "HR", "IT", "Logistics"]),
              ("a channel's air-time by programme type", "minutes", ["News", "Films", "Sports", "Music", "Serials", "Ads"])]


def pie_split(rng):
    for _ in range(5000):
        ps = [rng.randrange(5, 35) for _ in range(5)]
        last = 100 - sum(ps)
        if 5 <= last <= 34:
            ps.append(last)
            if len(set(ps)) == 6:
                return ps
    raise AssertionError


def pie():
    M = PIE
    rng = random.Random(4303)
    for i, (what, unit, cats) in enumerate(PIE_THEMES):
        band = 1 if i < 4 else 2 if i < 8 else 3
        ps = pie_split(rng)
        N1 = rng.randrange(20, 80) * 500
        a, b = rng.sample(range(6), 2)
        u = "" if unit in ("students", "tonnes", "visitors", "hectares", "employees", "minutes") else unit + " "
        val = lambda p, N: F(p * N, 100)
        if band in (1, 3):
            stim = f"A pie chart shows the distribution of {what}; the total is {n(N1)} {unit}. Sector shares:\n\n" + table(["Category"] + cats, [["Share (%)"] + ps])
        else:
            ps2 = pie_split(rng)
            N2 = N1 + rng.randrange(-10, 30) * 500
            stim = (f"Two pie charts show the distribution of {what} in two years. Year 1 total: {n(N1)} {unit}; Year 2 total: {n(N2)} {unit}.\n\n" +
                    table(["Category"] + cats, [["Year 1 (%)"] + ps, ["Year 2 (%)"] + ps2]))
        if band == 1:
            q1 = Q(f"How much is the {cats[a]} portion?", val(ps[a], N1), [(F(ps[a] * N1, 1000), "slipped a decimal place"), (val(100 - ps[a], N1), "took the rest of the pie"),
                                                                     (val(ps[b], N1), f"read {cats[b]}"), (ps[a] * 360, "used degrees")],
                   [f"{ps[a]}% of {n(N1)} = {p2(val(ps[a], N1))}"], "Value = share × total", "Multiply by the total, not by 360.")
            q2 = Q(f"How many degrees does the {cats[b]} sector span?", F(ps[b] * 360, 100),
                   [(ps[b], "gave the percentage"), (F(ps[b] * 180, 100), "used 180°"), (F(ps[b] * 100, 360), "inverted the conversion"), (F(ps[a] * 360, 100), f"used {cats[a]}")],
                   [f"{ps[b]}% × 3.6 = {p2(F(ps[b] * 360, 100))}°"], "Angle = share × 3.6°", "A full circle is 360°.", fmt=lambda v: p2(v) + "°")
            d = abs(val(ps[a], N1) - val(ps[b], N1))
            q3 = Q(f"How much more (or less) is {cats[a]} than {cats[b]}?", d, [(abs(ps[a] - ps[b]), "gave the gap in percentage points"), (val(ps[a] + ps[b], N1), "added the two"),
                                                                        (d * 10, "slipped a decimal place"), (abs(F(ps[a] - ps[b], ps[b]) * 100), "gave a percent difference")],
                   [f"|{ps[a]} − {ps[b]}|% of {n(N1)} = {p2(d)}"], "Difference of shares × total", "Convert points to values.")
            c = rng.choice([x for x in range(6) if x not in (a, b)])
            q4 = Q(f"Give, in lowest terms, the ratio of {cats[a]} + {cats[b]} to {cats[c]}.", rt(ps[a] + ps[b], ps[c]),
                   [(rt(ps[c], ps[a] + ps[b]), "inverted the ratio"), (rt(ps[a], ps[c]), f"left out {cats[b]}"), (rt(ps[a] + ps[b], 100), "compared with the whole"),
                    (rt(ps[a] + ps[b] + ps[c], ps[c]), "added the third sector")], [f"({ps[a]} + {ps[b]}) : {ps[c]} = {rt(ps[a] + ps[b], ps[c])}"], "Ratios of sectors = ratios of shares",
                   "The total cancels in a ratio.", fmt=str)
            qs = [q1, q2, q3, q4]
        elif band == 2:
            v1, v2 = val(ps[a], N1), val(ps2[a], N2)
            k = (v2 - v1) / v1 * 100
            q1 = Q(f"By what percentage did the value for {cats[a]} change from Year 1 to Year 2?", ("rise of " if k > 0 else "fall of ") + p2(abs(k)) + "%",
                   [(("rise of " if ps2[a] > ps[a] else "fall of ") + p2(abs(F(ps2[a] - ps[a], ps[a]) * 100)) + "%", "compared shares, ignoring the totals"),
                    (("rise of " if k > 0 else "fall of ") + p2(abs((v2 - v1) / v2 * 100)) + "%", "used Year 2 as base"),
                    (("fall of " if k > 0 else "rise of ") + p2(abs(k)) + "%", "reversed the direction"), (("rise of " if k > 0 else "fall of ") + p2(abs(ps2[a] - ps[a])) + "%", "gave the points change")],
                   [f"Year 1: {p2(v1)}; Year 2: {p2(v2)}", f"Change = {p2(k)}%"], "Convert shares to values before comparing", "Different totals: shares are not comparable.", fmt=str)
            dv = [val(ps2[j], N2) - val(ps[j], N1) for j in range(6)]
            kk = max(range(6), key=lambda j: dv[j])
            q2 = Q("Which category had the largest increase in value from Year 1 to Year 2?", cats[kk],
                   [(cats[max(range(6), key=lambda j: ps2[j] - ps[j])], "compared shares, not values"), (cats[max(range(6), key=lambda j: ps2[j])], "picked the largest Year 2 share"),
                    (cats[min(range(6), key=lambda j: dv[j])], "picked the smallest change")] + [(cats[j], "misjudged a close change") for j in sorted(range(6), key=lambda j: -dv[j])[1:]],
                   ["Changes: " + ", ".join(f"{cats[j]} {p2(dv[j])}" for j in range(6))], "Value change = Y2 value − Y1 value", "Shares alone hide the change in total.", fmt=str)
            comb = val(ps[b], N1) + val(ps2[b], N2)
            q3 = Q(f"What is the combined value for {cats[b]} over both years?", comb,
                   [(val(ps[b] + ps2[b], N1), "applied both shares to Year 1's total"), (val(ps[b] + ps2[b], N2), "applied both shares to Year 2's total"),
                    (val(F(ps[b] + ps2[b], 2), N1 + N2), "averaged the shares"), (comb / 2, "averaged the years")],
                   [f"{p2(val(ps[b], N1))} + {p2(val(ps2[b], N2))} = {p2(comb)}"], "Each share with its own total", "The totals differ between years.")
            q4 = Q(f"By how many degrees did the {cats[b]} sector's angle change from Year 1 to Year 2?", abs(F((ps2[b] - ps[b]) * 360, 100)),
                   pos([(abs(ps2[b] - ps[b]), "gave the change in percentage points"), (abs(F((ps2[b] - ps[b]) * 180, 100)), "used 180°"), (F(ps2[b] * 360, 100), "gave the Year 2 angle"),
                        (F(ps[b] * 360, 100), "gave the Year 1 angle")]), [f"|{ps2[b]} − {ps[b]}| × 3.6 = {p2(abs(F((ps2[b] - ps[b]) * 360, 100)))}°"], "Angle change = point change × 3.6",
                   "Angles depend only on shares.", fmt=lambda v: p2(v) + "°")
            qs = [q1, q2, q3, q4]
        else:
            m, f_ = rng.choice([(3, 2), (5, 3), (4, 1), (7, 5), (2, 3)])
            a = sorted(range(6), key=lambda j: -ps[j])[1]
            va = val(ps[a], N1)
            sub = va * m / (m + f_)
            q1 = Q(f"Within {cats[a]}, the split between part X and part Y is {m} : {f_}. Find the value of part X.", sub,
                   [(va * f_ / (m + f_), "took the other part"), (va * F(m, f_), "used m/f instead of m/(m + f)"), (val(ps[a], N1) * m / 10, "divided by 10"), (va, "ignored the split")],
                   [f"{cats[a]} = {p2(va)}", f"X = {p2(va)} × {m}/{m + f_} = {p2(sub)}"], "Part = whole × share/(sum of ratio terms)", "Divide by m + f, not by f.")
            k2 = F(m, m + f_) * ps[a]
            q2 = Q(f"Using the same split, what percentage of the whole pie is part X of {cats[a]}?", k2,
                   [(F(m, m + f_) * 100, "gave X's share within the sector"), (ps[a], "gave the whole sector"), (F(m, f_) * ps[a], "used m/f"), (k2 * F(36, 10), "converted to degrees")],
                   [f"{ps[a]}% × {m}/{m + f_} = {p2(k2)}%"], "Share of a share multiplies", "Scale by the sector's own share.", fmt=lambda v: p2(v) + "%")
            target = rng.choice([x for x in range(6) if ps[x] < ps[a]])
            need = val(ps[a], N1) - val(ps[target], N1)
            k3 = need / val(ps[target], N1) * 100
            q3 = Q(f"By what percentage must {cats[target]} rise to match the current {cats[a]} figure?", k3,
                   [(need / val(ps[a], N1) * 100, "used the larger sector as base"), (ps[a] - ps[target], "gave the gap in points"), (F(ps[a], ps[target]) * 100, "gave the ratio as a percent"),
                    (k3 / 2, "halved the rise")],
                   [f"Gap = {p2(need)}", f"Rise = {p2(need)}/{p2(val(ps[target], N1))} × 100 = {p2(k3)}%"], "Rise on the smaller value", "The base is the sector that must rise.",
                   fmt=lambda v: p2(v) + "%")
            top3 = sorted(range(6), key=lambda j: -ps[j])[:3]
            k4 = sum(ps[j] for j in top3) * F(360, 100)
            q4 = Q("What is the total central angle of the three largest sectors?", k4,
                   [(sum(ps[j] for j in top3), "gave the percentage"), (360 - k4, "took the other three"), (sum(sorted(ps)[-2:]) * F(360, 100), "took only two sectors"),
                    (k4 / 2, "used 180°")], [f"Largest three: {', '.join(cats[j] for j in top3)} = {sum(ps[j] for j in top3)}%", f"× 3.6 = {p2(k4)}°"], "Sum the shares, then × 3.6",
                   "Rank the sectors before adding.", fmt=lambda v: p2(v) + "°")
            qs = [q1, q2, q3, q4]
        emit(M, band, f"QRFDI-PIE-{i + 1}", stim, qs)


# ════════════════════════ Caselets ════════════════════════
def cas():
    M = CAS
    rng = random.Random(4404)
    org = ["a software firm", "a textile mill", "a bank's regional office", "a logistics company", "a hospital", "a call centre", "a seed company", "a newspaper",
           "a cement plant", "an engineering college"]
    for i in range(10):
        band = 1 if i < 4 else 2 if i < 8 else 3
        for _ in range(10000):
            E = rng.randrange(8, 30) * 40
            p = rng.choice([20, 25, 30, 35])
            it = E * p // 100
            d = rng.randrange(2, 12) * 5
            sales = it - d
            fin = sales // 2 if sales % 2 == 0 else None
            hr = E * rng.choice([5, 10, 15]) // 100
            if fin is None:
                continue
            ops = E - it - sales - fin - hr
            if ops <= 20 or len({it, sales, fin, hr, ops}) < 5:
                continue
            ratios = {"IT": rng.choice([(3, 2), (5, 3), (7, 3), (4, 1)]), "Sales": rng.choice([(1, 1), (2, 3), (3, 1), (5, 2)]),
                      "Finance": rng.choice([(1, 1), (3, 2), (2, 1)]), "HR": rng.choice([(1, 2), (1, 3), (2, 3)]), "Operations": rng.choice([(4, 1), (3, 1), (5, 3), (7, 1)])}
            cnt = {"IT": it, "Sales": sales, "Finance": fin, "HR": hr, "Operations": ops}
            if all(cnt[k] % sum(ratios[k]) == 0 for k in cnt):
                break
        fem = {k: cnt[k] * ratios[k][1] // sum(ratios[k]) for k in cnt}
        men = {k: cnt[k] - fem[k] for k in cnt}
        stim = (f"{org[i].capitalize()} employs {n(E)} people in five departments. IT has {p}% of all employees. Sales has {d} fewer employees than IT, and Finance has half as many as "
                f"Sales. HR has {n(hr)} employees and the rest work in Operations. The ratio of men to women is {ratios['IT'][0]} : {ratios['IT'][1]} in IT, "
                f"{ratios['Sales'][0]} : {ratios['Sales'][1]} in Sales, {ratios['Finance'][0]} : {ratios['Finance'][1]} in Finance, {ratios['HR'][0]} : {ratios['HR'][1]} in HR and "
                f"{ratios['Operations'][0]} : {ratios['Operations'][1]} in Operations.")
        tf = sum(fem.values())
        if band == 1:
            q1 = Q("How many employees work in Operations?", ops, [(E - it - sales - fin, "forgot to subtract HR"), (E - it - sales - hr, "forgot to subtract Finance"), (ops + d, "took Sales equal to IT"),
                                                               (E - it - sales - fin - hr - d, "subtracted the gap again")],
                   [f"IT = {p}% of {E} = {it}; Sales = {it} − {d} = {sales}; Finance = {fin}; HR = {hr}", f"Operations = {E} − {it + sales + fin + hr} = {ops}"],
                   "Build each department in order", "Subtract every other department.", fmt=n)
            q2 = Q("How many women work in IT?", fem["IT"], [(men["IT"], "took the men"), (it * ratios["IT"][1] // ratios["IT"][0], "used women : men as women : total"), (it // 2, "split evenly"),
                                                             (fem["Sales"], "used Sales")], [f"IT = {it}; women = {it} × {ratios['IT'][1]}/{sum(ratios['IT'])} = {fem['IT']}"],
                   "Part = total × term/(sum of terms)", "Men come first in the ratio.", fmt=n)
            q3 = Q("How many people work in Sales and Finance together?", sales + fin, [(it + fin, "used IT for Sales"), (sales + sales, "took Finance equal to Sales"),
                                                                                         (sales + fin + d, "added the gap"), (it + it // 2, "halved IT for Finance")],
                   [f"Sales {sales} + Finance {fin} = {sales + fin}"], "Read the chain of relations", "Finance is half of Sales, not of IT.", fmt=n)
            q4 = Q("Give, in lowest terms, the ratio of men in Operations to men in HR.", rt(men["Operations"], men["HR"]),
                   [(rt(men["HR"], men["Operations"]), "inverted the ratio"), (rt(ops, hr), "used department totals"), (rt(fem["Operations"], fem["HR"]), "used women"),
                    (rt(men["Operations"], fem["HR"]), "mixed men and women")], [f"Men: Operations {men['Operations']}, HR {men['HR']}"], "Compute each count, then reduce",
                   "Use men in both terms.", fmt=str)
            qs = [q1, q2, q3, q4]
        elif band == 2:
            k1 = F(tf, E) * 100
            q1 = Q("What percentage of all employees are women?", k1, [(F(tf, E - tf) * 100, "compared women with men"), (F(fem["IT"], it) * 100, "used IT only"),
                                                                     (F(sum(F(r[1], sum(r)) for r in ratios.values()), 5) * 100, "averaged the department ratios"), (100 - k1, "gave the men's share")],
                   [f"Women: " + " + ".join(str(fem[k]) for k in cnt) + f" = {tf}", f"{tf}/{E} × 100 = {p2(k1)}%"], "Total women/total staff", "Department ratios cannot be averaged directly.",
                   fmt=lambda v: p2(v) + "%")
            kk = max(cnt, key=lambda k: fem[k])
            q2 = Q("Which department has the most women?", kk, [(max(cnt, key=lambda k: F(ratios[k][1], sum(ratios[k]))), "picked the highest women's share"), (max(cnt, key=lambda k: cnt[k]), "picked the largest department"),
                                                                (min(cnt, key=lambda k: fem[k]), "picked the fewest")] + [(k, "misread a close count") for k in sorted(cnt, key=lambda k: -fem[k])[1:]],
                   ["Women: " + ", ".join(f"{k} {fem[k]}" for k in cnt)], "Count, do not compare ratios", "A high share in a small department can mean few people.", fmt=str)
            k3 = F(men["IT"] - men["Sales"], men["Sales"]) * 100
            q3 = Q("By what percentage do men in IT outnumber men in Sales (negative if fewer)?", k3,
                   [(F(men["IT"] - men["Sales"], men["IT"]) * 100, "used IT as the base"), (men["IT"] - men["Sales"], "gave the absolute gap"), (F(it - sales, sales) * 100, "used department totals"),
                    (F(men["IT"], men["Sales"]) * 100, "gave the ratio as a percent")],
                   [f"Men: IT {men['IT']}, Sales {men['Sales']}", f"({men['IT']} − {men['Sales']})/{men['Sales']} × 100 = {p2(k3)}%"], "Base = the 'than' group",
                   "Use men, not department totals.", fmt=lambda v: p2(v) + "%", signed=True)
            q4 = Q("What is the overall ratio of men to women in the firm?", rt(E - tf, tf),
                   [(rt(tf, E - tf), "inverted the ratio"), (rt(sum(r[0] for r in ratios.values()), sum(r[1] for r in ratios.values())), "added the ratio terms"),
                    (rt(men["IT"], fem["IT"]), "used IT only"), (rt(E, tf), "compared all staff with women")], [f"Men {E - tf}, women {tf}"], "Add counts, then form the ratio",
                   "Ratio terms from different departments cannot be added.", fmt=str)
            qs = [q1, q2, q3, q4]
        else:
            mv = rng.choice(["IT", "Sales"])
            x = rng.choice([10, 20, 30])
            moved = fem[mv] * x // 100 if fem[mv] * x % 100 == 0 else None
            if moved is None:
                x, moved = 50, fem[mv] // 2
            nf_ops = fem["Operations"] + moved
            k1 = F(nf_ops, ops + moved) * 100
            q1 = Q(f"If {x}% of the women in {mv} transfer to Operations, what percentage of Operations' staff will then be women?", k1,
                   [(F(nf_ops, ops) * 100, "kept the old Operations total"), (F(fem["Operations"], ops) * 100, "ignored the transfer"), (F(nf_ops, E) * 100, "divided by all employees"),
                    (F(moved, ops + moved) * 100, "counted only the transferees")],
                   [f"Moved = {x}% of {fem[mv]} = {moved}", f"Operations: {ops + moved} staff, {nf_ops} women", f"Share = {p2(k1)}%"], "Update both the part and the whole",
                   "A transfer changes the department total too.", fmt=lambda v: p2(v) + "%")
            mino, majo = ("men", "women") if men["HR"] < fem["HR"] else ("women", "men")
            lo_, hi_ = min(men["HR"], fem["HR"]), max(men["HR"], fem["HR"])
            need = hi_ - lo_
            assert need >= 4
            q2 = Q(f"How many {mino} must HR hire (and no one else) so that {mino} make up at least half of HR?", need,
                   [(need - 1, "stopped one short of parity"), (need // 2, "aimed at half the old total"), (hi_, f"matched the {majo}' total"), (need * 2, "doubled the hiring"),
                    (need + 1, "overshot by one")],
                   [f"HR: {men['HR']} men, {fem['HR']} women", f"Need {mino} ≥ {majo} ⇒ hire {hi_} − {lo_} = {need}"], "New hires join the total as well",
                   "Half of the new total, not the old one.", fmt=n)
            k3 = F(tf + d, E + d) * 100
            q3 = Q(f"The firm hires {d} women into Sales. What percentage of all employees are women now?", k3,
                   [(F(tf + d, E) * 100, "kept the old total"), (F(tf, E) * 100, "ignored the hiring"), (F(fem["Sales"] + d, sales + d) * 100, "gave Sales' share only"),
                    (F(tf + d, E + 2 * d) * 100, "added the hires twice")], [f"Women {tf} + {d} = {tf + d}; staff {E + d}", f"Share = {p2(k3)}%"], "Update the numerator and the denominator",
                   "New hires raise the total.", fmt=lambda v: p2(v) + "%")
            ord_ = sorted(cnt, key=lambda k: -F(fem[k], cnt[k]))
            q4 = Q("Rank departments by women's share of their own staff. Which is second?", ord_[1],
                   [(sorted(cnt, key=lambda k: -fem[k])[1], "ranked by number of women"), (ord_[0], "took the top one"), (ord_[2], "took the third"), (ord_[-1], "ranked in reverse")],
                   ["Shares: " + ", ".join(f"{k} {p2(F(fem[k], cnt[k]) * 100)}%" for k in cnt)], "Share = women/department total", "Rank shares, not counts.", fmt=str)
            assert len(set(F(fem[k], cnt[k]) for k in cnt)) == 5 or ord_[1] != ord_[2]
            qs = [q1, q2, q3, q4]
        emit(M, band, f"QRFDI-CAS-{i + 1}", stim, qs)


# ════════════════════════ Set-based (Venn) DI ════════════════════════
SET_THEMES = [("residents", ("Hindi", "English"), "newspapers they read"), ("students", ("cricket", "football"), "games they play"), ("employees", ("tea", "coffee"), "drinks they take"),
              ("shoppers", ("cards", "UPI"), "ways they pay"), ("members", ("yoga", "swimming", "tennis"), "activities they joined"), ("viewers", ("news", "sports", "films"), "channels they watch"),
              ("candidates", ("Maths", "Physics", "Chemistry"), "subjects they cleared"), ("commuters", ("bus", "metro", "auto"), "modes they used this week"),
              ("farmers", ("wheat", "mustard", "gram"), "crops they sowed"), ("readers", ("Hindi", "English", "Marathi"), "languages they read")]


def setdi():
    M = SET
    rng = random.Random(4505)
    for i, (who, cats, what) in enumerate(SET_THEMES):
        band = 1 if i < 4 else 2 if i < 8 else 3
        if band == 1:
            a_, b_ = cats
            oa, ob, ab, none = (rng.randrange(20, 120) for _ in range(4))
            N_ = oa + ob + ab + none
            A, B = oa + ab, ob + ab
            stim = f"A survey of {n(N_)} {who} asked about the {what}. {A} chose {a_}, {B} chose {b_}, and {ab} chose both."
            q1 = Q(f"How many chose {a_} only?", oa, [(A, "did not remove the overlap"), (A - 2 * ab, "removed the overlap twice"), (ob, f"gave {b_} only"), (A + ab, "added the overlap")],
                   [f"{A} − {ab} = {oa}"], "Only A = A − both", "The overlap sits inside both totals.", fmt=n)
            q2 = Q(f"How many chose neither?", none, pos([(N_ - A - B, "subtracted the overlap twice"), (N_ - A - B + 2 * ab, "added the overlap back twice"), (N_ - A, f"subtracted only {a_}"),
                                                       (none + ab, "kept the overlap"), (N_ - B, f"subtracted only {b_}"), (none - ab, "subtracted the overlap again"), (N_ - ab, "subtracted only the overlap")]), [f"At least one = {A} + {B} − {ab} = {A + B - ab}", f"Neither = {N_} − {A + B - ab} = {none}"],
                   "Neither = total − (A + B − both)", "Add back the overlap once.", fmt=n)
            q3 = Q("How many chose exactly one of the two?", oa + ob, [(A + B, "counted the overlap twice"), (A + B - ab, "included those who chose both"), (oa, f"counted {a_} only"),
                                                                     (N_ - none, "counted at least one")], [f"{oa} + {ob} = {oa + ob}"], "Exactly one = A + B − 2·both", "Remove the overlap from both sets.", fmt=n)
            q4 = Q(f"What percentage of those surveyed chose both?", F(ab * 100, N_),
                   [(F(ab * 100, A), f"used {a_}'s total as base"), (F(ab * 100, A + B - ab), "used 'at least one' as base"), (F(ab * 100, N_ - none) / 2, "halved"),
                    (F((A + B) * 100, N_) - 100, "used A% + B% − 100%")], [f"{ab}/{N_} × 100 = {p2(F(ab * 100, N_))}%"], "Share of the whole survey", "The base is everyone surveyed.",
                   fmt=lambda v: p2(v) + "%")
            qs = [q1, q2, q3, q4]
        else:
            for _ in range(5000):
                r = {k: rng.randrange(8, 60) for k in ("a", "b", "c", "ab", "ac", "bc", "abc", "none")}
                if len(set(r.values())) == 8:
                    break
            A = r["a"] + r["ab"] + r["ac"] + r["abc"]
            B = r["b"] + r["ab"] + r["bc"] + r["abc"]
            C = r["c"] + r["ac"] + r["bc"] + r["abc"]
            AB, AC, BC = r["ab"] + r["abc"], r["ac"] + r["abc"], r["bc"] + r["abc"]
            N_ = sum(r.values())
            x, y, z = cats
            if band == 2:
                stim = (f"A survey of {n(N_)} {who} asked about the {what}. {A} chose {x}, {B} chose {y} and {C} chose {z}. {AB} chose both {x} and {y}, {AC} chose both {x} and {z}, "
                        f"{BC} chose both {y} and {z}, and {r['abc']} chose all three.")
            else:
                ex2 = r["ab"] + r["ac"] + r["bc"]
                stim = (f"A survey of {n(N_)} {who} asked about the {what}. {A} chose {x}, {B} chose {y} and {C} chose {z}. Exactly {ex2} chose exactly two of the three, and {r['none']} chose "
                        f"none of them.")
            only = r["a"] + r["b"] + r["c"]
            ex2 = r["ab"] + r["ac"] + r["bc"]
            if band == 2:
                q1 = Q(f"How many chose {x} only?", r["a"], [(A - AB - AC, "subtracted the triple overlap twice"), (A - r["ab"] - r["ac"], "forgot the triple group"), (A, "did not remove the overlaps"),
                                                             (r["b"], f"gave {y} only")], [f"{A} − {AB} − {AC} + {r['abc']} = {r['a']}"], "Only A = A − AB − AC + ABC", "Add the triple back once.", fmt=n)
                q2 = Q("How many chose exactly two?", ex2, [(AB + AC + BC, "included the triple group"), (AB + AC + BC - 2 * r["abc"], "removed the triple group once only"),
                                                             (ex2 + r["abc"], "added the triple group"), (ex2 - r["abc"], "removed the triple twice")],
                       [f"({AB} + {AC} + {BC}) − 3 × {r['abc']} = {ex2}"], "Exactly two = Σ pairs − 3·all three", "Each pair count includes the all-three group.", fmt=n)
                atl = N_ - r["none"]
                q3 = Q("How many chose none of the three?", r["none"], [(N_ - (A + B + C), "did not correct for overlaps"), (N_ - (A + B + C - AB - AC - BC), "forgot to add back the triple"),
                                                                     (N_ - (A + B + C - AB - AC - BC + 2 * r["abc"]), "added back the triple twice"), (r["none"] + r["abc"], "kept the triple"),
                        (N_ - only, "subtracted only the 'exactly one' group"), (r["none"] + ex2, "kept the 'exactly two' group"), (2 * r["none"], "doubled")],
                       [f"At least one = {A} + {B} + {C} − {AB} − {AC} − {BC} + {r['abc']} = {atl}", f"None = {N_} − {atl} = {r['none']}"], "Inclusion–exclusion for three sets",
                       "Add the triple back once.", fmt=n)
                q4 = Q("How many chose exactly one?", only, [(A + B + C, "added the totals"), (only + ex2, "counted at least one but not all"), (only - r["abc"], "subtracted the triple"),
                                                              (N_ - r["none"], "counted at least one")], [f"{r['a']} + {r['b']} + {r['c']} = {only}"], "Exactly one = sum of the 'only' regions",
                       "Overlap regions are not 'exactly one'.", fmt=n)
            else:
                atl = N_ - r["none"]
                abc = r["abc"]
                assert A + B + C - ex2 - 2 * abc == atl
                q1 = Q("How many chose all three?", abc, [(A + B + C - ex2 - atl, "did not halve"), (ex2 - abc if ex2 - abc != abc else abc + 1, "confused 'exactly two' with 'all three'"),
                                                        (abc + r["none"], "added the 'none' group"), (atl - ex2, "took 'at least one' minus 'exactly two'")], [f"At least one = {N_} − {r['none']} = {atl}", f"A + B + C = 1·(only) + 2·(exactly two) + 3·(all three)",
                                                                                 f"{A + B + C} − {atl} = {ex2} + 2x ⇒ x = {abc}"], "Σ sets = (exactly 1) + 2(exactly 2) + 3(all 3)",
                       "Count how many times each region is counted in A + B + C.", fmt=n)
                q2 = Q("How many chose exactly one?", only, [(atl - ex2, "forgot to remove the all-three group"), (A + B + C - 2 * ex2, "removed the pairs from the totals"), (atl, "counted at least one"),
                                                              (only + abc, "kept the triple group")], [f"Exactly one = {atl} − {ex2} − {abc} = {only}"], "At least one − exactly two − all three",
                       "Find the triple count first.", fmt=n)
                q3 = Q(f"What percentage of those surveyed chose at least two?", F((ex2 + abc) * 100, N_),
                       [(F(ex2 * 100, N_), "left out the all-three group"), (F((ex2 + abc) * 100, atl), "used 'at least one' as base"), (F(abc * 100, N_), "counted only all three"),
                        (F((ex2 + 2 * abc) * 100, N_), "counted the triple twice")], [f"At least two = {ex2} + {abc} = {ex2 + abc}", f"/{N_} × 100 = {p2(F((ex2 + abc) * 100, N_))}%"],
                       "At least two = exactly two + all three", "Include the all-three group.", fmt=lambda v: p2(v) + "%")
                k4 = F(atl, N_) * 100
                q4 = Q("What percentage chose at least one?", k4, [(F(A + B + C, N_) * 100, "added the totals"), (F(only, N_) * 100, "counted exactly one"), (100 - k4, "gave the 'none' share"),
                                                                 (F(atl, N_ + r["none"]) * 100, "added 'none' to the base")], [f"{atl}/{N_} × 100 = {p2(k4)}%"], "1 − none/total",
                       "Use the survey total as the base.", fmt=lambda v: p2(v) + "%")
            qs = [q1, q2, q3, q4]
        emit(M, band, f"QRFDI-SET-{i + 1}", stim, qs)


# ════════════════════════ Mixed DI (pie + table) ════════════════════════
MIX_THEMES = [("a company", "employees", ["Sales", "Production", "Finance", "HR", "IT"]), ("a university", "students", ["Arts", "Science", "Commerce", "Law", "Medicine"]),
              ("a hospital", "patients", ["Cardiology", "Orthopaedics", "Paediatrics", "ENT", "Dermatology"]), ("a city", "voters", ["Ward 1", "Ward 2", "Ward 3", "Ward 4", "Ward 5"]),
              ("a bank", "accounts", ["Savings", "Current", "Fixed", "Recurring", "NRI"]), ("a school", "pupils", ["Class VI", "Class VII", "Class VIII", "Class IX", "Class X"]),
              ("a factory", "workers", ["Shift A", "Shift B", "Shift C", "Shift D", "Shift E"]), ("a library", "members", ["Students", "Teachers", "Researchers", "Retired", "Others"]),
              ("a cooperative", "farmers", ["Village P", "Village Q", "Village R", "Village S", "Village T"]), ("an exam centre", "candidates", ["Hall 1", "Hall 2", "Hall 3", "Hall 4", "Hall 5"])]


def mix():
    M = MIX
    rng = random.Random(4606)
    for i, (org, who, parts) in enumerate(MIX_THEMES):
        band = 1 if i < 4 else 2 if i < 8 else 3
        for _ in range(10000):
            ps = [rng.randrange(10, 35) for _ in range(4)]
            if not 10 <= 100 - sum(ps) <= 34:
                continue
            ps.append(100 - sum(ps))
            N_ = rng.randrange(10, 60) * 200
            fs = [rng.choice([20, 25, 30, 35, 40, 45, 55, 60, 65, 70, 75]) for _ in range(5)]
            cnt = [N_ * p // 100 for p in ps]
            if all(N_ * p % 100 == 0 for p in ps) and all(c * f % 100 == 0 for c, f in zip(cnt, fs)) and len(set(ps)) == 5 and len(set(fs)) >= 4:
                fem = [c * f // 100 for c, f in zip(cnt, fs)]
                if len(set(fem)) == 5:
                    break
        tag = "women" if who in ("employees", "workers", "voters", "farmers", "members") else "girls" if who in ("students", "pupils", "candidates") else "female"
        fw = "girls" if tag == "girls" else f"{tag} {who}"
        stim = (f"{org.capitalize()} has {n(N_)} {who}. The pie chart gives their split by section, and the table gives the percentage who are {tag} in each section.\n\n" +
                table(["Section"] + parts, [["Share of all " + who + " (%)"] + ps, [f"{tag.capitalize()} (%)"] + fs]))
        a, b = rng.sample(range(5), 2)
        tf = sum(fem)
        if band == 1:
            q1 = Q(f"How many {who} are in {parts[a]}?", cnt[a], [(F(N_ * fs[a], 100), "used the second row"), (F(N_ * ps[a], 1000), "slipped a decimal place"), (cnt[b], f"read {parts[b]}"),
                                                               (N_ - cnt[a], "took the rest")], [f"{ps[a]}% of {n(N_)} = {cnt[a]}"], "Section = share × total", "Use the first row for the split.", fmt=n)
            q2 = Q(f"How many {fw} are in {parts[b]}?", fem[b], [(cnt[b] - fem[b], "took the others"), (F(N_ * fs[b], 100), "applied the % to the grand total"), (cnt[b], "ignored the second row"),
                                                                        (fem[a], f"read {parts[a]}")], [f"{parts[b]}: {cnt[b]}", f"{fs[b]}% of {cnt[b]} = {fem[b]}"],
                   "Chain the two percentages", "Apply the second % to the section, not the total.", fmt=n)
            q3 = Q(f"What is the difference in size between {parts[a]} and {parts[b]}?", abs(cnt[a] - cnt[b]), pos([(abs(ps[a] - ps[b]), "gave the point gap"), (abs(fem[a] - fem[b]), f"compared {tag} counts"),
                                                                                                                    (cnt[a] + cnt[b], "added them"), (abs(cnt[a] - cnt[b]) * 2, "doubled")]),
                   [f"|{cnt[a]} − {cnt[b]}| = {abs(cnt[a] - cnt[b])}"], "Convert shares to counts", "Points are not people.", fmt=n)
            q4 = Q(f"Give, in lowest terms, the ratio of {fw} in {parts[a]} to those in {parts[b]}.", rt(fem[a], fem[b]),
                   [(rt(fem[b], fem[a]), "inverted"), (rt(fs[a], fs[b]), "compared the percentages"), (rt(cnt[a], cnt[b]), "compared section sizes"), (rt(fem[a], cnt[b]), "mixed counts")],
                   [f"{fem[a]} : {fem[b]}"], "Counts, then reduce", "Percentages of different bases do not compare.", fmt=str)
            qs = [q1, q2, q3, q4]
        elif band == 2:
            q1 = Q(f"How many {fw} are there in all?", tf, [(F(N_ * sum(fs), 500), "averaged the percentages"), (N_ - tf, "took the others"), (tf - fem[-1], "left out the last section"),
                                                                 (sum(fs) * 10, "added the percentages")], [" + ".join(map(str, fem)) + f" = {tf}"], "Sum the section counts",
                   "Section percentages cannot be averaged.", fmt=n)
            k2 = F(fem[a], tf) * 100
            q2 = Q(f"What percentage of all {fw} are in {parts[a]}?", k2, [(F(fs[a], sum(fs)) * 100, "compared the percentages"), (fs[a], "gave the section's own %"), (F(fem[a], N_) * 100, "used all " + who),
                                                                             (ps[a], "gave the section's share")], [f"{fem[a]}/{tf} × 100 = {p2(k2)}%"], "Part/total of the same kind",
                   "Base = all " + fw + ".", fmt=lambda v: p2(v) + "%")
            kk = max(range(5), key=lambda j: fem[j])
            q3 = Q(f"Which section has the most {fw}?", parts[kk], [(parts[max(range(5), key=lambda j: fs[j])], "picked the highest percentage"), (parts[max(range(5), key=lambda j: ps[j])], "picked the largest section"),
                                                                           (parts[min(range(5), key=lambda j: fem[j])], "picked the fewest")] + [(parts[j], "misjudged a close count") for j in sorted(range(5), key=lambda j: -fem[j])[1:]],
                   ["Counts: " + ", ".join(f"{parts[j]} {fem[j]}" for j in range(5))], "Compare counts", "A high % of a small section can be few people.", fmt=str)
            others = [cnt[j] - fem[j] for j in range(5)]
            q4 = Q(f"Give, in lowest terms, the ratio of {tag} to the others across the whole {org.split()[-1]}.", rt(tf, N_ - tf),
                   [(rt(N_ - tf, tf), "inverted"), (rt(sum(fs), 500 - sum(fs)), "added the percentages"), (rt(fem[a], others[a]), f"used {parts[a]} only"), (rt(tf, N_), "compared with the whole")],
                   [f"{tf} : {N_ - tf}"], "Totals, then the ratio", "Use counts, not percentages.", fmt=str)
            qs = [q1, q2, q3, q4]
        else:
            k1 = F(tf, N_) * 100
            q1 = Q(f"What percentage of all {who} are {tag}?", k1, [(F(sum(fs), 5), "averaged the section percentages"), (F(sum(p * f for p, f in zip(ps, fs)), 100) / 5, "averaged the weighted terms"),
                                                                  (100 - k1, "gave the others"), (k1 / 2, "halved")], [f"Σ share × %: {p2(F(sum(p * f for p, f in zip(ps, fs)), 100))}%"],
                   "Weighted average of the section percentages", "Weights are the section sizes.", fmt=lambda v: p2(v) + "%")
            j = min(range(5), key=lambda t: fs[t])
            target = rng.choice([50, 60]) if fs[j] < 50 else 75
            h = next(hh for hh in range(0, 5000) if F(fem[j] + hh, cnt[j] + hh) * 100 >= target)
            q2 = Q(f"How many {tag} must join {parts[j]} (no one else joining) for its {tag} share to reach {target}%?", h,
                   [(cnt[j] * target // 100 - fem[j], "aimed at the old total"), (h - 1, "stopped one short"), (h * 2, "doubled"), (cnt[j] - fem[j] - fem[j], "matched the others")],
                   [f"({fem[j]} + h)/({cnt[j]} + h) ≥ {target}% ⇒ h = {h}"], "New members raise both counts", "The section total grows with each new member.", fmt=n)
            nn = N_ + 1000
            k3 = F(cnt[a] + 1000, nn) * 100
            q3 = Q(f"If 1,000 new {who} all join {parts[a]}, what share of the {org.split()[-1]} will {parts[a]} then have?", k3,
                   [(F(cnt[a] + 1000, N_) * 100, "kept the old total"), (ps[a] + F(1000 * 100, N_), "added the new share to the old"), (ps[a], "ignored the joiners"),
                    (F(1000, nn) * 100, "counted only the joiners")], [f"({cnt[a]} + 1,000)/{nn} × 100 = {p2(k3)}%"], "Update part and whole", "The total grows too.",
                   fmt=lambda v: p2(v) + "%")
            gap = [abs(2 * fem[t] - cnt[t]) for t in range(5)]
            kk = min(range(5), key=lambda t: gap[t])
            assert sorted(gap)[0] != sorted(gap)[1]
            q4 = Q(f"In which section is the number of {tag} closest to the number of others?", parts[kk],
                   [(parts[min(range(5), key=lambda t: abs(fs[t] - 50) * 1000 + t)], "used the percentage nearest 50%") if parts[min(range(5), key=lambda t: abs(fs[t] - 50) * 1000 + t)] != parts[kk] else (parts[(kk + 1) % 5], "misread a section"),
                    (parts[max(range(5), key=lambda t: gap[t])], "picked the largest gap"), (parts[min(range(5), key=lambda t: cnt[t])], "picked the smallest section")] +
                   [(parts[t], "misjudged a close gap") for t in sorted(range(5), key=lambda t: gap[t])[1:]],
                   ["Gaps |" + tag + " − others|: " + ", ".join(f"{parts[t]} {gap[t]}" for t in range(5))], "Compare absolute gaps", "Closest in count, not in percent.", fmt=str)
            qs = [q1, q2, q3, q4]
        emit(M, band, f"QRFDI-MIX-{i + 1}", stim, qs)


# ════════════════════════ Data sufficiency (shared scenarios) ════════════════════════
DS_LEAD = "Decide whether statements I and II give enough information to answer the question."
DS_FORM = "Test each statement alone, then together"


def cap(t):
    """Sentence-case a statement without touching variable names (x, B, S − C …)."""
    w = t.split(" ", 1)[0]
    return t[:1].upper() + t[1:] if len(w) > 1 and w.isalpha() and w.islower() else t


def dsf():
    M = DSF
    R = range
    sc = [
        (1, "x and y are positive integers, each from 1 to 12.", list(itertools.product(R(1, 13), R(1, 13))), lambda t: True, [
            ("What is x?", lambda t: t[0], "2x + 3 = 17", lambda t: 2 * t[0] + 3 == 17, "x + y = 10", lambda t: t[0] + t[1] == 10),
            ("What is y?", lambda t: t[1], "x = 4", lambda t: t[0] == 4, "y² = 36", lambda t: t[1] ** 2 == 36),
            ("What is x + y?", lambda t: t[0] + t[1], "x − y = 2", lambda t: t[0] - t[1] == 2, "x = 2y", lambda t: t[0] == 2 * t[1]),
            ("Is x even?", lambda t: t[0] % 2 == 0, "3x is even", lambda t: 3 * t[0] % 2 == 0, "x + 1 is odd", lambda t: (t[0] + 1) % 2 == 1)]),
        (1, "A shop prices a pen at ₹p and a notebook at ₹q, whole rupees with 1 ≤ p < q ≤ 40.", [(p, q) for p in R(1, 41) for q in R(p + 1, 41)], lambda t: True, [
            ("What is q?", lambda t: t[1], "q = 3p", lambda t: t[1] == 3 * t[0], "2 notebooks cost ₹54", lambda t: 2 * t[1] == 54),
            ("What is p?", lambda t: t[0], "2 pens cost ₹14", lambda t: 2 * t[0] == 14, "q − p = 10", lambda t: t[1] - t[0] == 10),
            ("What do one pen and one notebook cost together?", lambda t: sum(t), "q = p + 9", lambda t: t[1] == t[0] + 9, "3 pens and 3 notebooks cost ₹75", lambda t: 3 * sum(t) == 75),
            ("What is p?", lambda t: t[0], "q is a multiple of p", lambda t: t[1] % t[0] == 0, "q = 36", lambda t: t[1] == 36)]),
        (1, "Three friends A, B and C are each between 10 and 40 years old (whole years).", list(itertools.product(R(10, 41), repeat=3)), lambda t: True, [
            ("How old is A?", lambda t: t[0], "B is 22", lambda t: t[1] == 22, "A is older than B", lambda t: t[0] > t[1]),
            ("Who is the oldest?", lambda t: max(R(3), key=lambda k: (t[k], -k)) if len(set(t)) == 3 else -1, "A is older than B", lambda t: t[0] > t[1], "C is older than A", lambda t: t[2] > t[0]),
            ("What is their average age?", lambda t: F(sum(t), 3), "their ages add to 75", lambda t: sum(t) == 75, "A is 20", lambda t: t[0] == 20),
            ("Is B older than C?", lambda t: t[1] > t[2], "B = C + 3", lambda t: t[1] == t[2] + 3, "B − C = 3", lambda t: t[1] - t[2] == 3)]),
        (1, "A rectangle has whole-number sides l ≥ w, each at most 30 cm.", [(l, w) for l in R(1, 31) for w in R(1, l + 1)], lambda t: True, [
            ("What is its area?", lambda t: t[0] * t[1], "its perimeter is 30 cm and l − w = 5", lambda t: 2 * (t[0] + t[1]) == 30 and t[0] - t[1] == 5, "its length is twice its width", lambda t: t[0] == 2 * t[1]),
            ("What is its perimeter?", lambda t: 2 * sum(t), "its area is 60 cm²", lambda t: t[0] * t[1] == 60, "l + w = 17", lambda t: sum(t) == 17),
            ("Is it a square?", lambda t: t[0] == t[1], "l = w", lambda t: t[0] == t[1], "its area is 49 cm²", lambda t: t[0] * t[1] == 49),
            ("What is its length?", lambda t: t[0], "its area is 36 cm²", lambda t: t[0] * t[1] == 36, "w is even", lambda t: t[1] % 2 == 0)]),
        (2, "N is a two-digit number.", [(k,) for k in R(10, 100)], lambda t: True, [
            ("What is N?", lambda t: t[0], "its digits add to 9", lambda t: sum(map(int, str(t[0]))) == 9, "its tens digit is twice its units digit", lambda t: t[0] // 10 == 2 * (t[0] % 10)),
            ("Is N divisible by 6?", lambda t: t[0] % 6 == 0, "N is divisible by 12", lambda t: t[0] % 12 == 0, "N is divisible by 3", lambda t: t[0] % 3 == 0),
            ("What is N's units digit?", lambda t: t[0] % 10, "N is an odd perfect square", lambda t: math.isqrt(t[0]) ** 2 == t[0] and t[0] % 2, "N is divisible by 25", lambda t: t[0] % 25 == 0),
            ("What is N?", lambda t: t[0], "N is prime", lambda t: all(t[0] % d for d in R(2, t[0])), "N + 3 is a perfect square", lambda t: math.isqrt(t[0] + 3) ** 2 == t[0] + 3)]),
        (2, "An article's cost price C and selling price S are whole rupees from 100 to 500.", list(itertools.product(R(100, 501), R(100, 501))), lambda t: True, [
            ("What is the profit percentage?", lambda t: F(t[1] - t[0], t[0]), "S − C = 60", lambda t: t[1] - t[0] == 60, "4S = 5C", lambda t: 4 * t[1] == 5 * t[0]),
            ("What is C?", lambda t: t[0], "S − C = 60", lambda t: t[1] - t[0] == 60, "4S = 5C", lambda t: 4 * t[1] == 5 * t[0]),
            ("Is the article sold at a profit?", lambda t: t[1] > t[0], "S − C = 60", lambda t: t[1] - t[0] == 60, "4S = 5C", lambda t: 4 * t[1] == 5 * t[0]),
            ("What is S?", lambda t: t[1], "C = 200 and the profit is 30%", lambda t: t[0] == 200 and 10 * t[1] == 13 * t[0], "S + C = 460 and S − C = 60",
             lambda t: sum(t) == 460 and t[1] - t[0] == 60)]),
        (2, "Working alone, A finishes a job in a days and B in b days; a and b are whole numbers from 2 to 30.", list(itertools.product(R(2, 31), R(2, 31))), lambda t: True, [
            ("How many days do A and B take together?", lambda t: F(t[0] * t[1], t[0] + t[1]), "a = 12", lambda t: t[0] == 12, "b = 24", lambda t: t[1] == 24),
            ("What is a?", lambda t: t[0], "A works twice as fast as B", lambda t: t[1] == 2 * t[0], "A finishes half the job in 3 days", lambda t: t[0] == 6),
            ("Is A faster than B?", lambda t: t[0] < t[1], "a < b", lambda t: t[0] < t[1], "b − a = 5", lambda t: t[1] - t[0] == 5),
            ("What is b?", lambda t: t[1], "a + b = 25", lambda t: sum(t) == 25, "a × b = 150", lambda t: t[0] * t[1] == 150)]),
        (2, "A vessel holds m litres of milk and w litres of water, whole numbers from 1 to 60.", list(itertools.product(R(1, 61), R(1, 61))), lambda t: True, [
            ("What is the ratio of milk to water?", lambda t: F(t[0], t[1]), "m = 3w", lambda t: t[0] == 3 * t[1], "m + w = 40", lambda t: sum(t) == 40),
            ("What is m?", lambda t: t[0], "m + w = 40 and m − w = 20", lambda t: sum(t) == 40 and t[0] - t[1] == 20, "m = 3w and m − w = 20", lambda t: t[0] == 3 * t[1] and t[0] - t[1] == 20),
            ("What is w?", lambda t: t[1], "m − w = 12 and m + w = 36", lambda t: t[0] - t[1] == 12 and sum(t) == 36, "m = 24 and m = 2w", lambda t: t[0] == 24 and t[0] == 2 * t[1]),
            ("Is there more milk than water?", lambda t: t[0] > t[1], "m − w = 12", lambda t: t[0] - t[1] == 12, "m : w = 2 : 1", lambda t: t[0] == 2 * t[1])]),
        (3, "a, b and c are positive integers with a ≤ b ≤ c ≤ 15.", [(a, b, c) for a in R(1, 16) for b in R(a, 16) for c in R(b, 16)], lambda t: True, [
            ("What is c?", lambda t: t[2], "a + b + c = 12", lambda t: sum(t) == 12, "a, b and c are consecutive", lambda t: t[1] == t[0] + 1 and t[2] == t[1] + 1),
            ("Is c greater than 10?", lambda t: t[2] > 10, "a + b + c = 36", lambda t: sum(t) == 36, "c = 2a", lambda t: t[2] == 2 * t[0]),
            ("What is b?", lambda t: t[1], "abc = 30", lambda t: t[0] * t[1] * t[2] == 30, "a + b + c = 10", lambda t: sum(t) == 10),
            ("What is a?", lambda t: t[0], "abc = 36", lambda t: t[0] * t[1] * t[2] == 36, "a + b + c = 13", lambda t: sum(t) == 13)]),
        (3, "A sum P (a multiple of ₹1,000 up to ₹20,000) is lent at r% simple interest a year (r a whole number from 1 to 20) for t years (t from 1 to 5).",
         list(itertools.product(R(1000, 20001, 1000), R(1, 21), R(1, 6))), lambda t: True, [
            ("What is the interest earned?", lambda t: F(t[0] * t[1] * t[2], 100), "P = ₹5,000 and r = 8", lambda t: t[0] == 5000 and t[1] == 8, "t = 3", lambda t: t[2] == 3),
            ("What is r?", lambda t: t[1], "the amount after 2 years is ₹7,200", lambda t: t[2] == 2 and t[0] + F(t[0] * t[1] * 2, 100) == 7200,
             "the interest for 2 years on ₹6,000 is ₹1,200", lambda t: t[0] == 6000 and t[2] == 2 and F(t[0] * t[1] * 2, 100) == 1200),
            ("What is P?", lambda t: t[0], "the interest after 3 years is ₹1,800", lambda t: t[2] == 3 and F(t[0] * t[1] * 3, 100) == 1800, "r = 12", lambda t: t[1] == 12),
            ("Is the interest at least ₹1,000?", lambda t: t[0] * t[1] * t[2] >= 100000, "P = ₹10,000 and r ≥ 5", lambda t: t[0] == 10000 and t[1] >= 5, "t ≥ 2", lambda t: t[2] >= 2)]),
    ]
    drop = {"I": "N", "II": "N", "E": "N", "B": "E", "N": "E"}
    keys = Counter()
    for i, (band, scen, dom, base, qs_) in enumerate(sc):
        stim = DS_LEAD + "\n\n" + scen
        for lv, (q, tgt, t1, p1, t2, p2_) in zip(LEVELS[band], qs_):
            k = ds_eval(dom, base, p1, p2_, tgt)
            keys[k] += 1
            wr = [(DS[x], DS_ERR[x]) for x in DS if x not in (k, drop[k])]
            X.mcq(M, band, lv, stim + "\n\n" + f"{q}\n\nI. {cap(t1)}.\nII. {cap(t2)}.", DS[k], wr,
                  [f"I alone: {'fixes' if k in ('I', 'E') else 'does not fix'} the answer", f"II alone: {'fixes' if k in ('II', 'E') else 'does not fix'} the answer",
                   f"Verdict: {DS[k]}"], DS_FORM, "Test each statement alone before combining.", kind="case", group=f"QRFDI-DS-{i + 1}")
    print("DS keys", dict(keys))


for fn in (tab, bar, pie, cas, setdi, mix, dsf):
    fn()
X.finish()
