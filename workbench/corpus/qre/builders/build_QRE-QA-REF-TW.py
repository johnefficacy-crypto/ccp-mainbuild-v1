"""QRE-QA-REF-TW builder (QA-REF-1): Time and Work — 4 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every stem, figure and
distractor here is original. Each distractor carries the error that produces it.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("TW")
nm = Names(23)

EF = "qa-efficiency-comparison-and-relative-capacity-7ef5386a"
IC = "qa-individual-and-combined-work-rates-f1d3f896"
PW = "qa-partial-work-and-remaining-work-problems-3868d723"
PC = "qa-pipes-and-cisterns-567ce8e0"


def tm(v, u="days"):
    """Exact time text: '12 days', '7.5 days', '5 5/7 days' (singular for exactly 1)."""
    v = F(v)
    one = u[:-1] if u.endswith("s") else u
    if v.denominator == 1:
        return f"{v} {one if v == 1 else u}"
    if (v * 100).denominator == 1:
        return f"{n(v)} {u}"
    w = v.numerator // v.denominator
    return f"{w} {fr(v - w)} {u}" if w else f"{fr(v)} {one if v < 1 else u}"


def hrs(v):
    return tm(v, "hours")


def mins(v):
    return tm(v, "minutes")


def hm(v):
    """Hours as 'h min' when the minutes are whole, else exact hours."""
    v = F(v)
    m = v * 60
    if m.denominator != 1:
        return hrs(v)
    h, mm = divmod(int(m), 60)
    return f"{h} h" if not mm else (f"{h} h {mm} min" if h else f"{mm} min")


def joint(*ts):
    return 1 / sum(F(1, t) for t in ts)


def pos(cands):
    return [c for c in cands if c[0] > 0]


# ════════════════════════ Efficiency comparison ════════════════════════
def ef():
    M = EF
    for k, T in [(2, 18), (3, 20), (F(3, 2), 25), (4, 35)]:
        p, q = nm(2)
        key = F(T) / (k + 1)
        X.mcq(M, 1, "L1", f"{p} works {times(k)} as fast as {q}. {q} alone finishes a job in {T} days. How long will the two take "
              f"together?", key,
              [(F(T) / k, f"gave {p}'s time alone"), ((T + F(T) / k) / 2, "averaged the two times"), (T - F(T) / k, "subtracted the two times"),
               (F(T) * k / (k + 1), "split the time in the efficiency ratio")],
              [f"{q}'s rate = 1/{T}; {p}'s rate = {nf(k)}/{T}", f"Together = {T}/(1 + {nf(k)}) = {tm(key)}"],
              "Rates add; time = 1/combined rate", "Faster worker ⇒ larger rate, shorter time.", fmt=tm)
    for p_, a in [(50, 12), (25, 16), (60, 10), (20, 15)]:
        p, q = nm(2)
        key = a * (1 + F(p_, 100))
        X.mcq(M, 1, "L1", f"{p} is {p_}% more efficient than {q} and finishes a task alone in {a} days. How long would {q} take alone?", key,
              [(a * (1 - F(p_, 100)), f"took {p_}% off {p}'s time"), (F(a) / (1 + F(p_, 100)), "divided by the efficiency factor"),
               (a + p_, f"added {p_} days"), (a * (1 + F(p_, 200)), "used half the efficiency gap")],
              [f"Efficiency {p} : {q} = {100 + p_} : 100", f"Time ∝ 1/efficiency ⇒ {q} = {a} × {100 + p_}/100 = {tm(key)}"],
              "Time is inversely proportional to efficiency", "The less efficient worker takes longer.", fmt=tm)
    for a, b, D, mm, ww in [(2, 3, 24, 4, 3), (4, 6, 27, 3, 9), (5, 8, 33, 6, 8), (3, 4, 42, 4, 4)]:
        work = a * D
        units = mm + F(ww * a, b)
        key = work / units
        X.mcq(M, 1, "L2", f"{a} men or {b} women can finish a job in {D} days. How long will {mm} men and {ww} women take together?", key,
              [(F(a * D, mm), "ignored the women"), (F(D * (a + b), mm + ww), "counted men and women as equals"), (F(b * D, ww), "ignored the men"),
               (F(D * (a + b), 2 * (mm + ww)), "averaged the two crews")],
              [f"{a} men = {b} women ⇒ 1 woman = {nf(F(a, b))} man", f"Crew = {mm} + {ww} × {nf(F(a, b))} = {nf(units)} men",
               f"Time = {a} × {D}/{nf(units)} = {tm(key)}"], "Convert everyone to one unit of efficiency",
              "Men and women do different amounts of work per day.", fmt=tm)
    for k, gap in [(3, 20), (2, 12), (4, 18), (3, 16)]:
        t = F(gap, k - 1)
        T = joint(t, k * t)
        X.mcq(M, 1, "L2", f"One mason is {times(k)} as fast as another and finishes a wall {gap} days sooner. How long will they take "
              f"working together?", T,
              [(t, "gave the faster mason's time"), (k * t, "gave the slower mason's time"), ((t + k * t) / 2, "averaged the two times"),
               (F(gap, k + 1), "divided the gap by the total efficiency")],
              [f"Times t and {k}t; {k}t − t = {gap} ⇒ t = {tm(t)}", f"Together = 1/(1/{n(t)} + 1/{n(k * t)}) = {tm(T)}"],
              "Time ratio is the inverse of the efficiency ratio", "Use the gap to find the actual times first.", fmt=tm)
    # B2 · L2
    for T, k in [(18, 2), (12, 3), (10, 4), (15, F(3, 2))]:
        p, q = nm(2)
        A = F(T) * (k + 1) / k
        X.mcq(M, 2, "L2", f"{p} and {q} finish a job together in {T} days. {p} is {times(k)} as efficient as {q}. How long would {p} "
              f"take alone?", A,
              [(F(T) * (k + 1), f"gave {q}'s time alone"), (T * k, "multiplied the joint time by the efficiency"), (2 * T, "doubled the joint time"),
               (F(T) * (k + 1) / (k + 2), "added one unit too many to the denominator")],
              [f"Rates {nf(k)} : 1 ⇒ {p} does {fr(F(k, k + 1))} of the job", f"{p} alone = {T} × {nf(k + 1)}/{nf(k)} = {tm(A)}"],
              "Alone time = joint time × total share/own share", "The more efficient partner does the larger share.", fmt=tm)
    for a, b, d1, c, e, d2 in [(4, 6, 8, 3, 10, 7), (2, 5, 12, 3, 2, 12), (2, 6, 12, 6, 3, 9), (2, 5, 9, 4, 2, F(15, 2))]:
        r = F(d2 * e - d1 * b, d1 * a - d2 * c)
        X.mcq(M, 2, "L2", f"A crew of {a} men and {b} women needs {nf(d1)} days for a job; a crew of {c} men and {e} women needs "
              f"{nf(d2)} days for the same job. What is the ratio of one man's work rate to one woman's?", rt(r, 1),
              [(rt(1, r), "inverted the ratio"), (rt(a, b), "compared the head-counts of the first crew"), (rt(d1, d2), "compared the days"),
               (rt(a + c, b + e), "added the head-counts")],
              [f"{nf(d1)}({a}m + {b}w) = {nf(d2)}({c}m + {e}w)", f"{nf(abs(d1 * a - d2 * c))}m = {nf(abs(d2 * e - d1 * b))}w ⇒ m : w = {rt(r, 1)}"],
              "Equal work ⇒ equate crew × days", "Collect the men on one side and the women on the other.")
    # B2 · L3
    for T, Aal, d, h in [(12, 20, 4, F(1, 2)), (20, 30, 5, F(1, 2)), (10, 15, 4, F(1, 2)), (24, 40, 6, F(1, 2))]:
        B = 1 / (F(1, T) - F(1, Aal))
        rem = 1 - F(d, T)
        rate = F(1, Aal) + h / B
        key = rem / rate
        p, q = nm(2)
        X.mcq(M, 2, "L3", f"{p} and {q} can finish a job together in {T} days; {p} alone needs {Aal} days. Both start on it; after {d} "
              f"days {q}'s efficiency falls to half. How many more days do they need?", key,
              [(rem * T, "kept the old joint rate"), (rem * Aal, f"dropped {q} entirely"), (rem / (F(1, T) * h), "halved the joint rate"),
               (rem * B, f"left {p} out after the drop")],
              [f"{q} alone = {tm(B)}; done in {d} days = {fr(F(d, T))}", f"New rate = 1/{Aal} + 1/{n(2 * B)} = {fr(rate)} per day",
               f"Remaining {fr(rem)} ÷ {fr(rate)} = {tm(key)}"], "Find each person's rate, then rebuild the joint rate",
              "Only the slowed worker's rate changes.", fmt=tm)
    for pm, rmul, Xd in [(2, F(1, 2), 4), (3, F(1, 2), 2), (F(3, 2), F(1, 2), 6), (2, F(1, 3), 3)]:
        p, q, r = nm(3)
        tot = pm + 1 + rmul
        key = Xd * tot
        X.mcq(M, 2, "L3", f"{p} works {times(pm)} as fast as {q}, and {r} works {fr(rmul)} as fast as {q}. Together the three finish a job "
              f"in {Xd} days. How long would {q} take alone?", key,
              [(3 * Xd, "treated the three as equally fast"), (Xd * (pm + rmul), f"left {q} out of the total"), (key / pm, f"gave {p}'s time"),
               (key / rmul, f"gave {r}'s time"), (Xd * (tot + 1), "counted one worker too many")],
              [f"Rates in {q}-units: {nf(pm)} + 1 + {fr(rmul)} = {nf(tot)}", f"{q} alone = {Xd} × {nf(tot)} = {tm(key)}"],
              "Express every rate in one worker's units", "The joint time is shorter than anyone's alone time.", fmt=tm)
    # B3 · L3 (TITA ×2)
    for i, (k, d) in enumerate([(2, 14), (3, 18), (2, 20), (4, 24)]):
        tog = F(d, k)
        Bt = tog * (k + 1)
        p, q = nm(2)
        stem = (f"{p} is {times(k)} as efficient as {q}. Working together they finish a job {d} days sooner than {q} would alone. "
                f"How many days do they take together?")
        steps = [f"Rates {k} : 1 ⇒ together = {q}'s time/{k + 1}", f"{q}'s time − together = {k}/{k + 1} of {q}'s time = {d}",
                 f"{q} = {tm(Bt)}; together = {tm(tog)}"]
        frm, trap = "T_together = T_B/(k + 1)", "The gap is measured against the slower worker."
        if i < 2:
            X.tita(M, 3, "L3", stem, tog, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, tog, [(Bt, f"gave {q}'s time alone"), (Bt / k, f"gave {p}'s time alone"), (F(d, k + 1), "divided the gap by k + 1"),
                                          (d, "gave the gap itself")], steps, frm, trap, fmt=tm)
    for fa, da, fb, db in [(F(1, 4), 3, F(2, 3), 16), (F(2, 5), 6, F(1, 2), 15), (F(1, 6), 2, F(3, 5), 12), (F(3, 8), 6, F(1, 4), 6)]:
        A, B = da / fa, db / fb
        C = joint(A, B)
        key = C / 2
        p, q, r = nm(3)
        X.mcq(M, 3, "L3", f"{p} does {fr(fa)} of a job in {da} days and {q} does {fr(fb)} of it in {db} days. {r} works as fast as {p} and "
              f"{q} together. How long will all three take to finish the job?", key,
              [(C, f"gave {r}'s time alone"), (joint(A, B, (A + B) / 2), f"gave {r} the average of the two times"), (F(da + db, 2), "averaged the days given"),
               (joint(da, db), "combined the part-times as whole-job times")],
              [f"{p} alone = {tm(A)}; {q} alone = {tm(B)}", f"{p} + {q} = {tm(C)}, and {r} matches that", f"All three = {tm(C)}/2 = {tm(key)}"],
              "Scale part-work to whole-job times first", "Doubling the joint rate halves the time.", fmt=tm)


# ════════════════════════ Individual and combined rates ════════════════════════
def ic():
    M = IC
    for x, y in [(12, 18), (21, 28), (20, 30), (24, 40)]:
        p, q = nm(2)
        key = joint(x, y)
        X.mcq(M, 1, "L1", f"{p} can finish a report in {x} days and {q} in {y} days. If they share the work, how many days will it take?", key,
              [(F(x + y, 2), "averaged the two times"), (x + y, "added the times"), (y - x, "subtracted the times"), (F(min(x, y), 2), "halved the faster time")],
              [f"Rate = 1/{x} + 1/{y} = {fr(1 / key)}", f"Time = {tm(key)}"], "T = xy/(x + y)", "Add rates, not times.", fmt=tm)
    for T, a in [(12, 20), (8, 24), (10, 15), (6, 10)]:
        p, q = nm(2)
        B = 1 / (F(1, T) - F(1, a))
        X.mcq(M, 1, "L1", f"{p} and {q} together paint a fence in {T} days. {p} alone would take {a} days. How long would {q} take alone?", B,
              [(a - T, "subtracted the times"), (joint(a, T), "added the rates instead of subtracting"), (2 * T, "doubled the joint time"),
               (a + T, "added the times")],
              [f"{q}'s rate = 1/{T} − 1/{a} = {fr(1 / B)}", f"{q} alone = {tm(B)}"], "1/B = 1/T − 1/A", "Subtract rates, then invert.", fmt=tm)
    for x, y, z in [(10, 12, 15), (6, 9, 18), (12, 18, 36), (24, 40, 60)]:
        key = joint(x, y, z)
        X.mcq(M, 1, "L2", f"Three clerks can clear a backlog alone in {x}, {y} and {z} hours respectively. How long will they take "
              f"working together?", key,
              [(F(x + y + z, 3), "averaged the three times"), (joint(x, y), "left the third clerk out"), (x + y + z, "added the times"),
               (F(x, 3), "divided the fastest time by three")],
              [f"Rate = 1/{x} + 1/{y} + 1/{z} = {fr(1 / key)}", f"Time = {tm(key, 'hours')}"], "1/T = Σ 1/tᵢ", "Add rates, not times.",
              fmt=hrs)
    for a, b, c in [(30, 40, 60), (10, 12, 15), (9, 12, 18), (18, 24, 36)]:
        s = F(1, a) + F(1, b) + F(1, c)
        rA, rB, rC = (F(1, a) - F(1, b) + F(1, c)) / 2, (F(1, a) + F(1, b) - F(1, c)) / 2, (-F(1, a) + F(1, b) + F(1, c)) / 2
        assert min(rA, rB, rC) > 0
        key = 2 / s
        p, q, r = nm(3)
        X.mcq(M, 1, "L2", f"{p} and {q} can finish a job in {a} days, {q} and {r} in {b} days, and {r} and {p} in {c} days. How long will "
              f"all three take together?", key,
              [(1 / s, "forgot that each person is counted twice"), (F(a + b + c, 3), "averaged the pair times"), (3 / s, "multiplied by three"),
               (joint(a, b), "combined only two of the pairs")],
              [f"Sum of pair rates = 1/{a} + 1/{b} + 1/{c} = {fr(s)} = 2 × (all three)", f"All three = 2 ÷ {fr(s)} = {tm(key)}"],
              "Σ pair rates = 2 × combined rate", "Each person appears in two of the pairs.", fmt=tm)
    # B2 · L2
    for a, b, c in [(20, 24, 30), (15, 20, 30), (24, 30, 40), (12, 16, 24)]:
        s = F(1, a) + F(1, b) + F(1, c)
        T = 2 / s
        rA = F(1, T) - F(1, b)
        assert rA > 0 and F(1, T) - F(1, a) > 0 and F(1, T) - F(1, c) > 0
        p, q, r = nm(3)
        X.mcq(M, 2, "L2", f"{p} and {q} can do a job in {a} days, {q} and {r} in {b} days, and {r} and {p} in {c} days. How long would {p} "
              f"take alone?", 1 / rA,
              [(T, "gave the time for all three"), (1 / (F(1, a) - F(1, b)), f"subtracted the second pair from the first"), (2 * T, "doubled the joint time"),
               (1 / (F(1, T) - F(1, a)), f"gave {r}'s time instead")],
              [f"All three: 2/(1/{a} + 1/{b} + 1/{c}) = {tm(T)}", f"{p} = all three − ({q} + {r}) = 1/{n(T)} − 1/{b} ⇒ {tm(1 / rA)}"],
              "One person = all three − the pair without that person", "Remove the pair that does not include the person asked about.", fmt=tm)
    for N, D, d, ch in [(15, 24, 8, 5), (20, 30, 10, 5), (12, 20, 5, -3), (18, 15, 6, 9)]:
        rem = F(N * (D - d), N + ch)
        X.mcq(M, 2, "L2", f"{N} workers can finish a road in {D} days. After {d} days, {abs(ch)} workers {'join' if ch > 0 else 'leave'}. "
              f"In how many days in all is the road finished?", d + rem,
              [(rem, "gave only the days after the change"), (D, "ignored the change"), (F(N * D, N + ch), "applied the change from day one"),
               (d + (D - d) * F(N + ch, N), "scaled the days the wrong way")],
              [f"Work left = {N} × {D - d} = {N * (D - d)} worker-days", f"With {N + ch} workers: {tm(rem)}", f"Total = {d} + {nf(rem)} = {tm(d + rem)}"],
              "Work = workers × days", "Add the days already worked.", fmt=tm)
    # B2 · L3
    for D, k, dd in [(20, 4, 5), (12, 3, 6), (15, 6, 3), (24, 5, 6)]:
        N = F(k * (D + dd), dd)
        X.mcq(M, 2, "L3", f"A crew finishes a job in {D} days. With {k} fewer workers it would take {dd} days longer. How many workers are "
              f"in the crew?", N,
              [(F(k * D, dd), "left out the extra days on the right side"), (k + dd, "added workers and days"), (N - k, "gave the smaller crew"),
               (F(k * (D + dd), D), "divided by the original days"), (N + k, "gave a crew that is too large"), (k * dd, "multiplied the two changes")],
              [f"N × {D} = (N − {k})({D} + {dd})", f"{dd}N = {k} × {D + dd} ⇒ N = {nf(N)}"], "Equal work: N₁D₁ = N₂D₂",
              "Expand the product before solving.", fmt=n)
    for a, b, T, W in [(9, 12, 4, 7200), (10, 15, 5, 4500), (12, 24, 6, 6000), (20, 30, 10, 6000)]:
        cs = 1 - F(T, a) - F(T, b)
        assert cs > 0
        p, q, r = nm(3)
        X.mcq(M, 2, "L3", f"{p} alone can do a job in {a} days and {q} alone in {b} days. With {r}'s help they finish it in {T} days and "
              f"are paid {R(W)}. If pay follows work done, what is {r}'s share?", W * cs,
              [(F(W, 3), "split the pay equally"), (W * F(T, a), f"gave {p}'s share"), (W * F(T, b), f"gave {q}'s share"),
               (W * (1 - F(T, a + b)), "combined the two days before dividing")],
              [f"{p} did {fr(F(T, a))}, {q} did {fr(F(T, b))}", f"{r} did 1 − {fr(F(T, a))} − {fr(F(T, b))} = {fr(cs)}", f"Share = {fr(cs)} × {inr(W)} = {rs(W * cs)}"],
              "Pay ∝ fraction of work done", "Work out each person's fraction over the actual days.", fmt=rs)
    # B3 · L3 (TITA ×2)
    for i, (x, y) in enumerate([(16, 9), (25, 4), (18, 8), (32, 8)]):
        T = math.isqrt(x * y)
        assert T * T == x * y
        p, q = nm(2)
        stem = (f"Working alone, {p} would need {x} days more than {p} and {q} need together, and {q} would need {y} days more than "
                f"they need together. How many days do they need together?")
        steps = [f"Let together = T: 1/(T + {x}) + 1/(T + {y}) = 1/T", f"⇒ T(2T + {x + y}) = (T + {x})(T + {y}) ⇒ T² = {x} × {y}", f"T = √{x * y} = {T}"]
        frm, trap = "T = √(xy) when the alone times are T + x and T + y", "Write both alone times from the same T."
        if i < 2:
            X.tita(M, 3, "L3", stem, T, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, T, [(F(x + y, 2), "averaged the two extras"), (joint(x, y), "combined the extras as whole times"),
                                        (x - y, "subtracted the extras"), (x + y, "added the extras")], steps, frm, trap, fmt=tm)
    for a, b, j, k in [(20, 30, 7, 2), (12, 24, 4, 1), (18, 9, 3, 6), (40, 60, 10, 5)]:
        t = F(a * b + k * b + j * a, a + b)
        p, q = nm(2)
        Tj = joint(a, b)
        X.mcq(M, 3, "L3", f"{p} alone can do a job in {a} days and {q} alone in {b} days. {p} starts; {q} joins after {j} days; {p} leaves "
              f"{k} days before the job ends. How many days does the job take?", t,
              [(Tj, "used the joint time throughout"), (Tj + j + k, "added both gaps to the joint time"), (Tj + k, "added only the final gap"),
               (Tj + j, "added only the opening gap"), (Tj + F(j + k, 2), "added half of both gaps")],
              [f"Total t: {p} works t − {k} days, {q} works t − {j} days", f"(t − {k})/{a} + (t − {j})/{b} = 1", f"t = {tm(t)}"],
              "Write each person's days in terms of the total", "Count the days each person actually worked.", fmt=tm)


# ════════════════════════ Partial and remaining work ════════════════════════
def pw():
    M = PW
    for a, b, d in [(20, 30, 8), (15, 25, 6), (12, 18, 9), (24, 16, 6)]:
        p, q = nm(2)
        rem = 1 - F(d, a)
        X.mcq(M, 1, "L1", f"{p} can finish a job in {a} days and {q} in {b} days. {p} works alone for {d} days and leaves. How long will "
              f"{q} take to finish it?", rem * b,
              [(b - d, f"subtracted the days from {q}'s time"), (rem * a, f"gave {p}'s remaining time"), (F(d, a) * b, "used the part done instead of the part left"),
               (b, f"gave {q}'s whole-job time")],
              [f"{p} did {d}/{a} = {fr(F(d, a))}", f"Left {fr(rem)} ⇒ {q} needs {fr(rem)} × {b} = {tm(rem * b)}"],
              "Remaining work × the finisher's whole-job time", "The finisher works at their own rate on what is left.", fmt=tm)
    for f_, d in [(F(3, 5), 12), (F(2, 3), 10), (F(3, 4), 18), (F(5, 8), 15)]:
        rest = d * (1 - f_) / f_
        X.mcq(M, 1, "L1", f"A painter finishes {fr(f_)} of a mural in {d} days. At the same pace, how many more days are needed?", rest,
              [(d / f_, "gave the whole-job time"), (d * (1 - f_), "applied the remaining fraction to the days done"), (d * f_, "applied the done fraction"),
               (d, "assumed the rest takes as long")],
              [f"Whole job = {d} ÷ {fr(f_)} = {tm(d / f_)}", f"Remaining = {tm(d / f_)} − {d} = {tm(rest)}"],
              "Time for rest = time done × (rest fraction/done fraction)", "Find the whole-job time first.", fmt=tm)
    for a, b, d in [(18, 24, 6), (12, 15, 4), (10, 20, 3), (30, 45, 9)]:
        p, q = nm(2)
        done = d * (F(1, a) + F(1, b))
        key = (1 - done) * b
        X.mcq(M, 1, "L2", f"{p} can do a job in {a} days and {q} in {b} days. Both start on it; after {d} days {p} drops out. How long "
              f"does {q} take to finish?", key,
              [(b - d, f"subtracted the days from {q}'s time"), ((1 - done) * a, f"gave the time if {p} stayed alone"), (joint(a, b) - d, "subtracted from the joint time"),
               ((1 - F(d, b)) * b, f"counted only {q}'s share of the first {d} days")],
              [f"Together for {d} days: {d} × (1/{a} + 1/{b}) = {fr(done)}", f"{q} finishes {fr(1 - done)} in {tm(key)}"],
              "Joint part first, then the remainder at one rate", "Both worked in the first stretch.", fmt=tm)
    for a, b, x in [(20, 30, 5), (12, 18, 3), (24, 12, 6), (40, 60, 10)]:
        t = (1 + F(x, a)) / (F(1, a) + F(1, b))
        p, q = nm(2)
        Tj = joint(a, b)
        X.mcq(M, 1, "L2", f"{p} alone can do a job in {a} days and {q} alone in {b} days. They start together, but {p} leaves {x} days "
              f"before the job is done. How long does the job take?", t,
              [(Tj, "used the joint time throughout"), (Tj + x, "added the gap to the joint time"), (Tj + F(x, 2), "added half the gap"),
               (b - x, f"subtracted the gap from {q}'s time")],
              [f"Total t: {p} works t − {x}, {q} works t", f"(t − {x})/{a} + t/{b} = 1 ⇒ t = {tm(t)}"],
              "Count each person's working days from the total", f"{q} works the whole time; {p} stops early.", fmt=tm)
    # B2 · L2
    for pct, d, e in [(60, 12, 4), (75, 15, 3), (20, 5, 10), (40, 10, 5)]:
        A = F(d * 100, pct)
        rate = (1 - F(pct, 100)) / e
        B = 1 / (rate - 1 / A)
        p, q = nm(2)
        X.mcq(M, 2, "L2", f"{p} completes {pct}% of a job in {d} days. {p} and {q} then finish the rest together in {e} days. How long would "
              f"{q} take alone?", B,
              pos([(1 / rate, "gave the joint time"), (A, f"gave {p}'s time alone"), (F(e * 100, 100 - pct), f"gave {q} all the remaining work"),
                   (1 / rate - A, "subtracted the times"), (A + e, "added the days"), (d + e, "gave the total days spent")]),
              [f"{p} alone = {d} ÷ {pct}% = {tm(A)}", f"Joint rate = {100 - pct}% ÷ {e} = {fr(rate)} per day", f"{q} = 1/({fr(rate)} − 1/{nf(A)}) = {tm(B)}"],
              "Joint rate − known rate = unknown rate", f"{p} keeps working during the joint stretch.", fmt=tm)
    for a, b, c, x, y in [(10, 12, 15, 2, 3), (20, 30, 60, 4, 6), (12, 24, 36, 3, 2), (15, 20, 30, 5, 5)]:
        t = (1 - F(x, a) + F(y, b)) / (F(1, b) + F(1, c))
        assert t.denominator == 1
        p, q, r = nm(3)
        X.mcq(M, 2, "L2", f"{p}, {q} and {r} can do a job alone in {a}, {b} and {c} days. They start together; {p} leaves after {x} days "
              f"and {q} leaves {y} days before the job is finished. How many days does the job take?", t,
              [(joint(a, b, c), "used the three-person time throughout"), ((1 - F(x, a)) / (F(1, b) + F(1, c)), f"let {q} work to the end"),
               (t + y, f"added {q}'s early exit to the total"), (joint(b, c) + x, f"added {p}'s days to the time of the other two")],
              [f"{p}: {x} days; {q}: t − {y}; {r}: t", f"{x}/{a} + (t − {y})/{b} + t/{c} = 1 ⇒ t = {tm(t)}"],
              "Sum of (days worked ÷ alone time) = 1", "Each person contributes only the days they were there.", fmt=tm)
    # B2 · L3
    for N, D, d, ch in [(120, 25, 5, 40), (300, 40, 10, -60), (150, 30, 6, 30), (90, 20, 4, -30)]:
        left = F(N * (D - d), N + ch)
        X.mcq(M, 2, "L3", f"A hostel has food for {N} students for {D} days. After {d} days, {abs(ch)} students "
              f"{'arrive' if ch > 0 else 'leave'}. How long will the remaining food last?", left,
              [(D - d, "ignored the change in head-count"), (F(N * D, N + ch), "applied the change from day one"), (left + d, "added the days already passed"),
               (F((N + ch) * (D - d), N), "inverted the head-count ratio")],
              [f"Food left = {N} × {D - d} = {N * (D - d)} student-days", f"For {N + ch} students: {tm(left)}"],
              "Remaining stock ÷ new head-count", "Only the remaining food matters after the change.", fmt=tm)
    for a, b, s in [(8, 12, 2), (6, 9, 1), (10, 15, 3), (4, 12, 1)]:
        t = (1 + F(s, b)) / (F(1, a) + F(1, b))
        Tj = joint(a, b)
        p, q = nm(2)
        X.mcq(M, 2, "L3", f"{p} can type a manuscript in {a} hours and {q} in {b} hours. {q} starts {s} hour{'s' if s > 1 else ''} after {p}. "
              f"How long after {p} starts is the manuscript finished?", t,
              [(Tj, "ignored the late start"), (Tj + s, "added the delay to the joint time"), (Tj + F(s, 2), "added half the delay"),
               (t - s, f"measured from {q}'s start")],
              [f"Let t from {p}'s start: t/{a} + (t − {s})/{b} = 1", f"t = {hrs(t)}"], "Each worker's hours from the same clock",
              "The late starter works fewer hours.", fmt=hrs)
    # B3 · L3 (TITA ×2)
    for i, (a, b, x, y, z) in enumerate([(12, 24, 4, 4, 6), (20, 30, 6, 3, 8), (15, 30, 5, 5, 10), (18, 36, 6, 6, 4)]):
        rem = 1 - x * (F(1, a) + F(1, b)) - F(y, b)
        C = z / rem
        p, q, r = nm(3)
        stem = (f"{p} can do a job in {a} days and {q} in {b} days. The two start on it; after {x} days {p} drops out and {q} carries on "
                f"for {y} days; {r} finishes the rest in {z} days. How long would {r} take to do the whole job alone?")
        steps = [f"Together: {x} × (1/{a} + 1/{b}) = {fr(x * (F(1, a) + F(1, b)))}", f"{q} alone: {y}/{b} = {fr(F(y, b))}",
                 f"Left {fr(rem)} done by {r} in {z} days ⇒ {r} alone = {tm(C)}"]
        frm, trap = "Whole-job time = days ÷ fraction done", f"Include {q}'s solo stretch before {r} takes over."
        if i < 2:
            X.tita(M, 3, "L3", stem, C, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, C, [(z / (1 - x * (F(1, a) + F(1, b))), f"forgot {q}'s solo days"), (z * 2, "assumed half the job was left"),
                                        (z / (F(y, b)), f"used {q}'s solo share as the remainder"),
                                        (x + y + z, "added all the days"), (z / (1 - F(y, b)), "forgot the joint stretch")], steps, frm, trap, fmt=tm)
    for a, b, j, k in [(30, 20, 6, 4), (15, 30, 4, 1), (24, 12, 2, 4), (20, 60, 5, 10)]:
        t = (1 + F(k, a) + F(j, b)) / (F(1, a) + F(1, b))
        Tj = joint(a, b)
        p, q = nm(2)
        X.mcq(M, 3, "L3", f"{p} and {q} can do a job alone in {a} and {b} days. {q} reports {j} days late, and {p} quits {k} days before "
              f"the finish. How many days does the job take in all?", t,
              pos([(Tj, "used the joint time throughout"), (Tj + j + k, "added both gaps to the joint time"), (Tj + k, "added only the early exit"),
                   (Tj + j, "added only the late start"), ((1 + F(j, a) + F(k, b)) / (F(1, a) + F(1, b)), "attached each gap to the wrong person")]),
              [f"Total t: {p} works t − {k}, {q} works t − {j}", f"(t − {k})/{a} + (t − {j})/{b} = 1 ⇒ t = {tm(t)}"],
              "Count each person's actual days from the total", "Late start and early exit both cut working days.", fmt=tm)


# ════════════════════════ Pipes and cisterns ════════════════════════
def pc_():
    M = PC
    for a, b in [(12, 24), (16, 48), (30, 45), (21, 42)]:
        key = joint(a, b)
        X.mcq(M, 1, "L1", f"Pipe X alone fills a water tank in {a} minutes; pipe Y alone takes {b} minutes. If both run together, how "
              f"long does filling take?", key,
              [(F(a + b, 2), "averaged the two times"), (a + b, "added the times"), (b - a, "subtracted the times"), (F(a, 2), "halved the faster pipe's time")],
              [f"Rate = 1/{a} + 1/{b} = {fr(1 / key)} per minute", f"Time = {mins(key)}"], "Inlet rates add", "Add rates, not times.", fmt=mins)
    for a, e in [(8, 24), (6, 10), (12, 20), (9, 18)]:
        key = 1 / (F(1, a) - F(1, e))
        X.mcq(M, 1, "L1", f"A pump fills a sump in {a} hours, but a crack drains a full sump in {e} hours. With both acting, how long does "
              f"the empty sump take to fill?", key,
              [(joint(a, e), "added the leak's rate"), (e - a, "subtracted the times"), (a + e, "added the times"), (F(a + e, 2), "averaged the times")],
              [f"Net rate = 1/{a} − 1/{e} = {fr(1 / key)} per hour", f"Time = {hrs(key)}"], "Net rate = inlet − outlet", "A leak's rate is subtracted.",
              fmt=hrs)
    for a, b, c in [(10, 15, 30), (12, 18, 36), (8, 12, 24), (20, 30, 15)]:
        net = F(1, a) + F(1, b) - F(1, c)
        X.mcq(M, 1, "L2", f"Inlet P needs {a} hours to fill a cistern, inlet Q needs {b} hours, and outlet R can empty it in {c} hours. "
              f"All three are opened on an empty cistern. How long does it take to fill?", 1 / net,
              [(joint(a, b, c), "added the outlet's rate"), (joint(a, b), "ignored the outlet"), (1 / (F(1, a) - F(1, b) + F(1, c)), "subtracted the wrong pipe"),
               (F(a + b + c, 3), "averaged the three times")],
              [f"Net = 1/{a} + 1/{b} − 1/{c} = {fr(net)} per hour", f"Time = {hrs(1 / net)}"], "Net = Σ inlets − Σ outlets",
              "Outlets subtract from the inflow.", fmt=hrs)
    for a, b in [(6, 8), (9, 12), (10, 12), (4, 5)]:
        L = F(a * b, b - a)
        X.mcq(M, 1, "L2", f"A pipe alone fills a tank in {a} hours, but because of a leak the tank actually takes {b} hours to fill. How long "
              f"would the leak take to empty a full tank?", L,
              [(b - a, "subtracted the times"), (joint(a, b), "added the rates"), (a * b, "multiplied the times without dividing"),
               (F(a * b, a + b) * 2, "doubled the combined time")],
              [f"Leak rate = 1/{a} − 1/{b} = {fr(1 / L)}", f"Leak time = {hrs(L)}"], "Leak = inlet − observed net", "Find the leak's rate, then invert.",
              fmt=hrs)
    # B2 · L2
    for a, b, t in [(12, 18, 4), (10, 15, 3), (16, 24, 6), (20, 30, 8)]:
        done = t * (F(1, a) + F(1, b))
        key = (1 - done) * b
        X.mcq(M, 2, "L2", f"Pipe A takes {a} hours to fill a tank; pipe B takes {b} hours. Both are opened; after {t} hours A is shut. How much longer does "
              f"B take to fill the tank?", key,
              [(b - t, "subtracted the hours from B's time"), ((1 - done) * a, "let A finish instead"), (joint(a, b) - t, "subtracted from the joint time"),
               (done * b, "used the part already filled")],
              [f"In {t} hours: {t} × (1/{a} + 1/{b}) = {fr(done)}", f"B fills {fr(1 - done)} in {hrs(key)}"], "Joint part, then the rest at one rate",
              "Both pipes ran during the first stretch.", fmt=hrs)
    for L, r, E in [(6, 4, 10), (5, 3, 8), (9, 5, 12), (10, 3, 15)]:
        C = F(60 * r * L * E, E - L)
        X.mcq(M, 2, "L2", f"A leak can drain a full tank in {L} hours. An inlet that adds {r} litres a minute is opened, and the full tank now "
              f"drains in {E} hours. What is the tank's capacity?", C,
              [(60 * r * L, "used only the leak's time"), (60 * r * E, "used only the new time"), (60 * r * (E - L), "used the gap in hours"),
               (F(60 * r * L * E, E + L), "added the times in the denominator")],
              [f"Leak rate − inlet = net drain: C/{L} − {60 * r} = C/{E} (per hour)", f"C(1/{L} − 1/{E}) = {60 * r} ⇒ C = {inr(C)} litres"],
              "Convert the inlet to litres per hour, then balance rates", "The inlet slows the drain; it does not stop it.", fmt=n, unit=" litres")
    # B2 · L3
    for a, b in [(10, 15), (6, 12), (12, 18), (20, 30)]:
        per2 = F(1, a) + F(1, b)
        k = int(1 // per2)
        left = 1 - k * per2
        t = 2 * k + (min(left * a, 1) if left > 0 else 0)
        if left > F(1, a):
            t = 2 * k + 1 + (left - F(1, a)) * b
        X.mcq(M, 2, "L3", f"One tap needs {a} hours to fill a tank and another needs {b} hours. They are opened alternately for one hour each, starting with the "
              f"{a}-hour tap. How long does the tank take to fill?", t,
              pos([(joint(a, b), "assumed both run together"), (F(a + b, 2), "averaged the two times"), (2 * joint(a, b) + 1, "added an hour to double the joint time"),
                   (2 * joint(a, b), "doubled the joint time"), (t + 1, "counted one hour too many"),
                   (t - 1, "stopped an hour early"), (a, "used the faster tap alone")]),
              [f"Each 2-hour cycle fills 1/{a} + 1/{b} = {fr(per2)}", f"{k} cycles = {2 * k} hours fill {fr(k * per2)}"]
              + ([f"Left {fr(left)} at 1/{a} per hour ⇒ {hm(t - 2 * k)} more"] if left > 0 else []),
              "Work in whole cycles, then finish the last part", "Check whether the last cycle ends early.", fmt=hm)
    for a, b, c, t0 in [(10, 15, 12, 2), (12, 18, 9, 3), (8, 12, 6, 2), (6, 12, 8, 2)]:
        done = t0 * (F(1, a) + F(1, b))
        net = F(1, a) + F(1, b) - F(1, c)
        after = (1 - done) / net
        X.mcq(M, 2, "L3", f"Inlet A needs {a} hours and inlet B {b} hours to fill a tank; outlet C drains it in {c} hours. A and B are opened on an empty "
              f"tank, and C is opened {t0} hours later. How long after the start is the tank full?", t0 + after,
              [(after, "gave only the time after C opened"), (1 / net, "ran all three from the start"), (joint(a, b), "ignored the outlet"),
               (t0 + 1 / net, "restarted the fill when C opened")],
              [f"First {t0} h: {fr(done)} filled", f"Net with C: {fr(net)} per hour ⇒ {fr(1 - done)} takes {hrs(after)}", f"Total = {hrs(t0 + after)}"],
              "Stage the problem at each change of pipes", "Count the hours before the outlet was opened.", fmt=hrs)
    # B3 · L3 (TITA ×2)
    for i, (a, b, T) in enumerate([(30, 20, 18), (40, 24, 25), (36, 18, 24), (45, 30, 30)]):
        x = b * (1 - F(T, a))
        stem = (f"Pipe A fills a tank in {a} minutes and pipe B in {b} minutes. Both are opened; B is shut after some minutes and the tank "
                f"is full {T} minutes after the start. After how many minutes was B shut?")
        steps = [f"A runs all {T} min: {T}/{a} = {fr(F(T, a))}", f"B fills the rest: x/{b} = {fr(1 - F(T, a))}", f"x = {nf(x)} minutes"]
        frm, trap = "A's share over the full time + B's share = 1", "A runs the whole time; only B stops."
        if i < 2:
            X.tita(M, 3, "L3", stem, x, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, x, [(T - x, "gave the minutes A ran alone"), (F(b * T, a), "scaled B's time by the fill time"), (a - T, "subtracted the times"),
                                        (T - joint(a, b), "compared with the joint time"),
                                        (T * F(b, a + b), "split the time in the pipes' ratio")], steps, frm, trap, fmt=mins)
    for r, h, E in [(5, 8, 6), (4, 10, 8), (6, 12, 9), (3, 6, 4)]:
        C = F(60 * r) / (F(2, h) - F(1, E))
        X.mcq(M, 3, "L3", f"An inlet adds {r} litres a minute to a tank. Each of two identical outlets can drain the full tank in {h} hours. "
              f"With the inlet and both outlets open, the full tank empties in {E} hours. What is the capacity?", C,
              pos(([(F(60 * r) / (F(1, h) - F(1, E)), "counted only one outlet")] if h != E else []) + [(60 * r * E, "ignored the outlets"), (60 * r * h, "used one outlet's time"),
                   (F(60 * r) / (F(2, h) + F(1, E)), "added the net drain to the outlets"), (60 * r * E * 2, "doubled the inlet volume")]),
              [f"Out: 2C/{h} per hour; in: {60 * r} L/h", f"2C/{h} − {60 * r} = C/{E} ⇒ C({fr(F(2, h))} − {fr(F(1, E))}) = {60 * r}", f"C = {inr(C)} litres"],
              "Balance the hourly flows", "Both outlets drain at once.", fmt=n, unit=" litres")


def rs(v):
    v = float(v)
    return R(v, 2) if abs(v - round(v)) > 1e-9 else R(v)


def times(k):
    k = F(k)
    return {2: "twice", 3: "three times", 4: "four times"}.get(k, f"{fr(k) if k.denominator > 2 else n(k)} times")


def nf(x):
    x = F(x)
    return n(x) if (x * 100).denominator == 1 else fr(x)


def rt(*xs):
    xs = [F(x) for x in xs]
    lc = math.lcm(*[x.denominator for x in xs])
    ints = [int(x * lc) for x in xs]
    g = math.gcd(*ints)
    return " : ".join(str(i // g) for i in ints)


for fn in (ef, ic, pw, pc_):
    fn()
X.finish()
