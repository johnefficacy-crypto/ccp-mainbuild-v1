"""QRE-QA-REF-PCT builder (QA-REF-1): Percentage — 5 microtopics × 40 (16 band-1 · 16 band-2 · 8 band-3).

Calibrated (pattern / difficulty only) against the coaching reference set; every stem, figure and
distractor here is original. Each distractor carries the error that produces it.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("PCT")
nm = Names(0)

IES = "qa-income-expenditure-and-savings-20025343"
CMP = "qa-percentage-comparison-what-percent-of-more-than-b5ef5d48"
INC = "qa-percentage-increase-and-decrease-85f661e1"
POP = "qa-population-strength-and-quantity-change-e737e151"
SUC = "qa-successive-percentage-change-8a4031e7"


def rs(v):
    return R(v, 2) if abs(v - round(v)) > 1e-9 else R(v)


# ════════════════════════ Income, expenditure and savings ════════════════════════
def ies():
    M = IES
    # B1 · L1 — spending from income and saving share
    for inc, s in [(24000, 15), (36500, 20), (52000, F(25, 2)), (18800, 25)]:
        who = nm()
        sp = inc * (100 - s) / 100
        X.mcq(M, 1, "L1", f"{who} takes home {R(inc)} every month and manages to put {pc(s)} of it into a recurring deposit; "
              f"everything else goes on household costs. What are {who}'s monthly household costs?", sp,
              [(inc * s / 100, "computed the deposit instead of the spending"),
               (inc - s, f"subtracted {n(s)} rupees, not {n(s)} per cent"),
               (inc * (100 + s) / 100, "added the saving share to the income")],
              [f"Spending share = 100% − {pc(s)} = {pc(100 - s)}", f"Spending = {pc(100 - s)} of {R(inc)} = {rs(sp)}"],
              "Spending = Income × (100 − saving %)/100", "Read which part is asked — the deposit is the saving, not the spending.",
              fmt=rs)
    for sav, s in [(4200, 14), (6750, 18), (3900, 12), (9600, 32)]:
        who = nm()
        inc = sav * 100 / s
        X.mcq(M, 1, "L1", f"At the end of each month {who} has {R(sav)} left over, and this left-over amount is exactly {s}% of the "
              f"monthly pay. What is the monthly pay?", inc,
              [(sav * (100 + s) / 100, f"added {s}% to the left-over amount"),
               (sav * 100 / (100 - s), "treated the left-over amount as the spending share"),
               (sav * s / 100, f"took {s}% of the left-over amount")],
              [f"{s}% of pay = {R(sav)}", f"Pay = {R(sav)} × 100/{s} = {rs(inc)}"],
              "Whole = Part × 100/Part %", "The amount given is the part; divide by its percentage, do not add to it.", fmt=rs)
    # B1 · L2 — several heads as % of income, remainder saved
    for r_, f_, t_, sav in [(25, 30, 15, 7500), (20, 35, 10, 8400), (28, 22, 12, 11400), (18, 27, 15, 12800)]:
        who = nm()
        spent = r_ + f_ + t_
        inc = sav * 100 / (100 - spent)
        X.mcq(M, 1, "L2", f"{who}'s budget: rent takes {r_}% of the salary, groceries {f_}% and commuting {t_}%. "
              f"Whatever remains, {R(sav)}, is saved. Find the salary.", inc,
              [(sav * 100 / spent, "divided the saving by the spent share"),
               (sav * 100 / (100 - r_ - f_), "left out the commuting head"),
               (sav * (100 + spent) / 100, "added the spent share to the saving")],
              [f"Spent share = {r_} + {f_} + {t_} = {spent}%", f"Saved share = {100 - spent}% = {R(sav)}",
               f"Salary = {R(sav)} × 100/{100 - spent} = {rs(inc)}"],
              "Salary = Saving × 100/(100 − total spent %)", "All three heads are shares of the same salary, so they add directly.",
              fmt=rs)
    for p, q_, sav, ask in [(7, 5, 3600, "income"), (9, 7, 5000, "income"), (11, 8, 6300, "income"), (5, 4, 4400, "spending")]:
        who = nm()
        unit = sav / (p - q_)
        key = unit * (p if ask == "income" else q_)
        other = unit * (q_ if ask == "income" else p)
        X.mcq(M, 1, "L2", f"For {who}, monthly income and monthly spending stand as {p} : {q_}. The difference, {R(sav)}, is "
              f"saved. What is {who}'s monthly {ask}?", key,
              [(other, f"gave the {'spending' if ask == 'income' else 'income'} instead"),
               (sav * (p if ask == 'income' else q_) / q_ if ask == "income" else sav * q_ / p,
                "divided the saving by the wrong ratio term"),
               (unit * (p + q_), "added both ratio terms")],
              [f"Saving = ({p} − {q_}) parts = {R(sav)} ⇒ 1 part = {rs(unit)}",
               f"{ask.capitalize()} = {p if ask == 'income' else q_} parts = {rs(key)}"],
              "Income : Spending = p : q ⇒ Saving = (p − q) parts", "The saving is the difference of the ratio terms, not either term.",
              fmt=rs)
    # B2 · L2 — staged spending (each head on what is left)
    for r_, f_, t_, sav in [(20, 25, 10, 16200), (15, 20, 25, 20400), (30, 20, F(25, 2), 17150), (25, 40, 20, 12960)]:
        who = nm()
        keep = (1 - F(r_, 100)) * (1 - F(f_, 100)) * (1 - F(t_, 100))
        sal = F(sav) / keep
        X.mcq(M, 2, "L2", f"{who} first pays rent of {pc(r_)} of the salary. Of what is left, {pc(f_)} goes on food, and of what "
              f"remains after that, {pc(t_)} goes on travel. The final balance of {R(sav)} is saved. What is the salary?", sal,
              [(F(sav) / (1 - F(r_ + f_ + t_, 100)), "took every head as a share of the full salary"),
               (F(sav) / ((1 - F(r_, 100)) * (1 - F(f_, 100))), "left out the travel stage"),
               (F(sav) / keep * (1 - F(r_, 100)), "stopped at the amount left after rent")],
              [f"Fraction kept = {n(1 - F(r_, 100), 4)} × {n(1 - F(f_, 100), 4)} × {n(1 - F(t_, 100), 4)} = {n(keep, 4)}",
               f"Salary = {R(sav)} ÷ {n(keep, 4)} = {rs(sal)}"],
              "Kept fraction = (1 − a)(1 − b)(1 − c) when each head is taken on the remainder",
              "'Of what is left' makes the shares multiply; they cannot be added.", fmt=lambda v: rs(float(v)))
    # B2 · L3 — % change in savings
    for s, a, b in [(20, 10, 5), (25, 12, 8), (40, 15, 20), (30, 20, 10)]:
        who = nm()
        I1, E1 = 100 + a, (100 - s) * (100 + b) / 100
        S1 = I1 - E1
        ch = (S1 - s) / s * 100
        X.mcq(M, 2, "L3", f"{who} saves {s}% of the income. Next year the income goes up by {a}% and the spending goes up by {b}%. "
              f"By what percentage does the saving change?", ch,
              [(a - b, "subtracted the two growth rates"), (S1 - s, "reported the change in points of income"),
               ((S1 - s) / S1 * 100, "divided by the new saving instead of the old")],
              [f"Take income = 100 ⇒ spending = {100 - s}, saving = {s}", f"New income = {I1}, new spending = {n(E1)}",
               f"New saving = {n(S1)}; change = ({n(S1)} − {s})/{s} × 100 = {n(ch)}%"],
              "Saving = Income − Spending; % change on the old saving",
              "Growth rates of income and spending apply to different bases, so they cannot be subtracted.",
              fmt=lambda v: (("+" if v > 0 else "") + pc(v)) if v else "No change")
    # B2 · L3 — two earners, income and spending ratios, equal savings
    for p, q_, r_, s_, sav in [(4, 3, 3, 2, 6000), (5, 4, 9, 7, 5000), (7, 5, 6, 4, 8000), (3, 2, 5, 3, 2400)]:
        a_, b_ = nm(2)
        # p x − r y = sav ; q x − s y = sav
        d = p * (-s_) - q_ * (-r_)
        x = F(sav * (-s_) - sav * (-r_), d)
        y = F(p * sav - q_ * sav, d)
        assert x > 0 and y > 0 and p * x - r_ * y == sav == q_ * x - s_ * y
        X.mcq(M, 2, "L3", f"The monthly incomes of {a_} and {b_} compare as {p} : {q_}, and their monthly spending as {r_} : {s_}. "
              f"Each of them saves {R(sav)} a month. What is {a_}'s monthly income?", p * x,
              [(q_ * x, f"gave {b_}'s income"), (x, "reported one ratio part as the income"),
               (r_ * y, f"gave {a_}'s spending"), ((p + q_) * x, "added the two incomes"),
               (p * x + sav, "added the saving to the income")],
              [f"Let incomes be {p}x, {q_}x and spending {r_}y, {s_}y.", f"{p}x − {r_}y = {sav} and {q_}x − {s_}y = {sav}",
               f"Solving: x = {n(x)}, y = {n(y)}", f"{a_}'s income = {p} × {n(x)} = {rs(float(p * x))}"],
              "Income − Spending = Saving, with a separate ratio unit for income and for spending",
              "Income and spending ratios use different units; one common unit gives a wrong system.",
              fmt=lambda v: rs(float(v)))
    # B2 · L2 — saving split across instruments
    for f_, g_, rem, s in [(40, 25, 9450, 30), (50, 30, 7000, 25), (20, 50, 6400, 20), (35, 20, 8320, 40)]:
        who = nm()
        sav = F(rem) / ((1 - F(f_, 100)) * (1 - F(g_, 100)))
        sal = sav * 100 / s
        X.mcq(M, 2, "L2", f"{who} saves {s}% of the monthly salary. Of these savings, {f_}% buys a fixed deposit and {g_}% of the "
              f"balance goes into a mutual fund; the last {R(rem)} stays in the bank. What is the monthly salary?", sal,
              [(sav, "stopped at the savings and did not scale up to the salary"),
               (F(rem) / (1 - F(f_ + g_, 100)) * 100 / s, "applied the mutual-fund share to the whole savings"),
               (sav * s / 100, f"multiplied the savings by {s}% instead of dividing")],
              [f"Bank share of savings = (1 − {f_}%) × (1 − {g_}%) = {n((1 - F(f_, 100)) * (1 - F(g_, 100)))}",
               f"Savings = {R(rem)} ÷ {n((1 - F(f_, 100)) * (1 - F(g_, 100)))} = {rs(float(sav))}",
               f"Salary = {rs(float(sav))} × 100/{s} = {rs(float(sal))}"],
              "Work back stage by stage: remainder → savings → salary",
              "The {g}% is of the balance after the deposit, and the savings are only {s}% of the salary.".format(g=g_, s=s),
              fmt=lambda v: rs(float(v)))
    # B3 · L3 — two earners, different income and spending shares (TITA ×2)
    for i, (a, e1, e2, d) in enumerate([(25, 70, 80, 5250), (20, 75, 85, 4800), (50, 80, 90, 7000), (10, 60, 70, 3500)]):
        a_, b_ = nm(2)
        k = (1 - F(e1, 100)) * (1 + F(a, 100)) - (1 - F(e2, 100))
        B_ = F(d) / k
        stem = (f"{a_} earns {a}% more than {b_}. {a_} spends {e1}% of the income and {b_} spends {e2}% of the income, "
                f"and {a_} saves {R(d)} more than {b_} every month. What is {b_}'s monthly income (in ₹)?")
        steps = [f"Let {b_}'s income = B; {a_}'s = {n(1 + F(a, 100))}B",
                 f"Savings: {a_} = {n(1 - F(e1, 100), 4)} × {n(1 + F(a, 100), 4)}B = {n((1 - F(e1, 100)) * (1 + F(a, 100)), 4)}B; "
                 f"{b_} = {n(1 - F(e2, 100), 4)}B",
                 f"Difference = {n(k, 4)}B = {R(d)} ⇒ B = {rs(float(B_))}"]
        frm, trap = "Saving = Income × (1 − spending share)", "Apply each person's spending share to that person's own income."
        if i < 2:
            X.tita(M, 3, "L3", stem, B_, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem.replace(" (in ₹)", ""), B_,
                  [((1 + F(a, 100)) * B_, f"gave {a_}'s income"),
                   (F(d) / ((1 - F(e1, 100)) - (1 - F(e2, 100))), f"ignored that {a_} earns more"),
                   (F(d) / (F(e2 - e1, 100) * (1 + F(a, 100))), "applied the income gap to the spending gap")],
                  steps, frm, trap, fmt=lambda v: rs(float(v)))
    # B3 · L3 — % change in spending when income and saving grow (TITA ×2)
    for i, (s, a, b) in enumerate([(20, 20, 40), (40, 25, 10), (25, 10, 20), (30, 15, 50)]):
        who = nm()
        E0, S1 = 100 - s, F(s) * (100 + b) / 100
        E1 = (100 + a) - S1
        ch = (E1 - E0) / E0 * 100
        stem = (f"{who} saves {s}% of the income. This year the income rose by {a}% and the amount saved rose by {b}%. "
                f"By what percentage did {who}'s spending rise?")
        steps = [f"Income 100 ⇒ saving {s}, spending {E0}", f"New income {100 + a}, new saving {n(S1)}",
                 f"New spending = {100 + a} − {n(S1)} = {n(E1)}", f"Change = ({n(E1)} − {E0})/{E0} × 100 = {n(ch)}%"]
        frm, trap = "Spending = Income − Saving; % change on the old spending", "The base for the change is the old spending, not 100."
        if i < 2:
            X.tita(M, 3, "L3", stem, ch, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem.replace("By what percentage did", "How did").replace("spending rise?", "spending change?"), ch,
                  [(a - b, "subtracted the growth rates"), (E1 - E0, "reported the change in points of income"),
                   (a, "assumed spending grows with income"), (b, "gave the rise in saving instead")], steps, frm, trap,
                  fmt=lambda v: f"Rose by {pc(v)}" if v > 0 else (f"Fell by {pc(-v)}" if v < 0 else "No change"))


# ════════════════════════ Percentage comparison ════════════════════════
def cmp_():
    M = CMP
    for part, whole, ctx in [(84, 240, "Of {w} aspirants in a coaching batch, {p} cleared the preliminary round."),
                             (18, 120, "A library lent out {p} of its {w} new titles in the first week."),
                             (135, 180, "In a housing society of {w} flats, {p} have rooftop solar panels."),
                             (75, 300, "A cooperative dairy tested {w} milk samples and found {p} below the fat norm.")]:
        k = F(part * 100, whole)
        X.mcq(M, 1, "L1", ctx.format(p=part, w=whole) + " Express this group as a percentage of the total.", k,
              [(F(whole * 100, part), "divided the total by the group"), (F((whole - part) * 100, whole), "gave the other group's share"),
               (F(part, whole), "did not multiply by 100")],
              [f"Share = {part}/{whole} × 100 = {pc(k)}"], "Percentage = Part/Whole × 100",
              "The total always goes in the denominator.", fmt=pc)
    for p in [25, 50, 20, 60]:
        a_, b_ = nm(2)
        k = F(p * 100, 100 + p)
        X.mcq(M, 1, "L1", f"{a_}'s weekly study hours are {p}% more than {b_}'s. By what percentage are {b_}'s hours fewer "
              f"than {a_}'s?", k,
              [(p, "assumed 'more than' and 'less than' are symmetric"), (F(p * 100, 100 - p), "divided by (100 − p) instead of (100 + p)"),
               (100 - p, "subtracted the percentage from 100"), (F(10000, 100 + p), f"gave {b_}'s hours as a percentage of {a_}'s")],
              [f"Take {b_} = 100 ⇒ {a_} = {100 + p}", f"Shortfall of {b_} = {p} on a base of {100 + p}",
               f"= {p}/{100 + p} × 100 = {pc(k)}"], "If A = B(1 + p%), B is less than A by p/(100 + p) × 100%",
              "The base changes: 'less than A' is measured on A.", fmt=pc)
    for p in [20, 40, F(75, 2), 10]:
        a_, b_ = nm(2)
        k = F(p) * 100 / (100 - F(p))
        X.mcq(M, 1, "L2", f"The fare on route A is {pc(p)} lower than the fare on route B. By what percentage is the route-B fare "
              f"higher than the route-A fare?", k,
              [(p, "assumed the two comparisons are equal"), (F(p) * 100 / (100 + F(p)), "divided by (100 + p)"),
               (100 + F(p), "gave B as a percentage of A")],
              [f"Take B = 100 ⇒ A = {n(100 - F(p))}", f"B exceeds A by {n(p)} on a base of {n(100 - F(p))}",
               f"= {n(p)}/{n(100 - F(p))} × 100 = {pc(k)}"], "If A = B(1 − p%), B is more than A by p/(100 − p) × 100%",
              "'Higher than route A' is measured on route A's smaller fare.", fmt=pc)
    for x, y in [(40, 60), (25, 35), (72, 48), (45, 27)]:
        k = F(y * 100, x)
        X.mcq(M, 1, "L2", f"{x}% of the stock in godown P equals {y}% of the stock in godown Q. The stock in P is what percentage "
              f"of the stock in Q?", k,
              [(F(x * 100, y), "inverted the ratio"), (100 + y - x, "added the difference of the percentages to 100"),
               (F(x * y, 100), "multiplied the two percentages")],
              [f"{x}% × P = {y}% × Q ⇒ P/Q = {y}/{x}", f"P = {pc(k)} of Q"],
              "aP = bQ ⇒ P/Q = b/a", "The larger percentage sits on the smaller quantity.", fmt=pc)
    # B2 · L2 — A vs B through a common reference C
    for a, b in [(20, 20), (26, 10), (17, 10), (44, 20)]:
        k = (F(100 + a) / (100 - b) - 1) * 100
        X.mcq(M, 2, "L2", f"Company A's turnover is {a}% above company C's, while company B's turnover is {b}% below C's. "
              f"By what percentage does A's turnover exceed B's?", k,
              [(a + b, "added the two percentages"), ((1 - F(100 - b, 100 + a)) * 100, "measured the gap on A instead of B"),
               (F(100 + a, 100 - b) * 100, "gave A as a percentage of B")],
              [f"C = 100 ⇒ A = {100 + a}, B = {100 - b}", f"Excess = {a + b} on a base of {100 - b}",
               f"= {a + b}/{100 - b} × 100 = {pc(k)}"], "Compare both with C first, then take the gap on B",
              "The percentages are of C; the answer is on B's base.", fmt=pc)
    # B2 · L3 — two candidates fix the maximum marks
    for p1, f1, p2, g2 in [(30, 24, 42, 36), (28, 35, 45, 50), (35, 42, 50, 48), (40, 60, 52, 36)]:
        a_, b_ = nm(2)
        mx = F(f1 + g2) * 100 / (p2 - p1)
        pm = F(p1) * mx / 100 + f1
        X.mcq(M, 2, "L3", f"In a qualifying test, {a_} scores {p1}% of the maximum marks and misses the pass mark by {f1}. "
              f"{b_} scores {p2}% of the maximum and clears the pass mark by {g2}. What are the maximum marks?", mx,
              [(F(abs(g2 - f1)) * 100 / (p2 - p1), "subtracted the two margins instead of adding"),
               (pm, "gave the pass mark"), (F(f1 + g2) * 100 / (p2 + p1), "added the two percentages")],
              [f"Pass mark = {p1}% M + {f1} = {p2}% M − {g2}", f"({p2} − {p1})% M = {f1 + g2} ⇒ M = {n(mx)}",
               f"(Pass mark = {n(pm)})"], "Equate both expressions for the pass mark",
              "One margin is below the pass mark and one is above, so the margins add.", fmt=n)
    # B2 · L2 — overall pass rate across two groups
    for g, pb, pg in [(40, 70, 85), (55, 60, 80), (35, 72, 92), (60, 45, 65)]:
        b_share = 100 - g
        k = F(b_share * pb + g * pg, 100)
        X.mcq(M, 2, "L2", f"Women make up {g}% of a training batch. In the final assessment the clearance rate is {pg}% for "
              f"women and {pb}% for men. What percentage of the whole batch clears it?", k,
              [(F(pb + pg, 2), "took the simple average of the two pass rates"),
               (F(g * pb + b_share * pg, 100), "swapped the weights of the two groups"),
               (F(g * pg, 100), "counted only the women who passed")],
              [f"Men = {b_share}%, women = {g}%", f"Passed = {b_share}% × {pb}% + {g}% × {pg}% = {n(b_share * pb / 100)} + {n(g * pg / 100)}",
               f"= {pc(k)}"], "Overall rate = Σ(group share × group rate)",
              "A plain average is right only when the groups are equal in size.", fmt=pc)
    # B2 · L3 — comparing incomes from what each spends on one head
    for x, p, y, q_ in [(9000, 30, 7200, 20), (6300, 35, 8400, 40), (5400, 24, 4500, 18), (11200, 28, 9600, 32)]:
        a_, b_ = nm(2)
        ia, ib = F(x * 100, p), F(y * 100, q_)
        k = ib / ia * 100
        X.mcq(M, 2, "L3", f"{a_} pays {R(x)} a month as rent, which is {p}% of {a_}'s income. {b_} pays {R(y)} as rent, which is "
              f"{q_}% of {b_}'s income. {b_}'s income is what percentage of {a_}'s?", k,
              [(F(y * 100, x), "compared the rents instead of the incomes"), (ia / ib * 100, "inverted the comparison"),
               (F(y * q_ * 100, x * p), "multiplied each rent by its share instead of dividing"),
               ((ib - ia) / ia * 100, "gave the percentage by which one income exceeds the other")],
              [f"{a_}'s income = {R(x)} × 100/{p} = {rs(float(ia))}", f"{b_}'s income = {R(y)} × 100/{q_} = {rs(float(ib))}",
               f"Required = {rs(float(ib))}/{rs(float(ia))} × 100 = {pc(k)}"], "Recover each whole first, then compare",
              "Equal-looking rents hide different incomes; scale each rent by its own share.", fmt=pc)
    # B3 · L3 — group size from overall pass rate (TITA ×2)
    for i, (n_, pb, pg, ov) in enumerate([(600, 60, 80, 68), (450, 55, 70, 60), (800, 45, 75, 63), (720, 50, 90, 65)]):
        g = F(n_) * (ov - pb) / (pg - pb)
        assert g.denominator == 1
        stem = (f"A college has {n_} final-year students. The placement cell reports an offer rate of {pb}% among boys, "
                f"{pg}% among girls and {ov}% for the year as a whole. How many girls are in the final year?")
        steps = [f"Let girls = G, boys = {n_} − G", f"{pg}% G + {pb}% ({n_} − G) = {ov}% × {n_}",
                 f"({pg} − {pb})% G = ({ov} − {pb})% × {n_} ⇒ G = {n_} × {ov - pb}/{pg - pb} = {n(g)}"]
        frm, trap = "Alligation on rates: G/Total = (overall − boys' rate)/(girls' rate − boys' rate)", \
            "The overall rate lies between the group rates; it is closer to the larger group."
        if i < 2:
            X.tita(M, 3, "L3", stem, g, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, g,
                  [(n_ - g, "gave the number of boys"), (F(n_) * (pg - ov) / (pg - pb), "set up the alligation the wrong way"),
                   (F(n_ * pg, 100), "applied the girls' rate to the whole year"),
                   (F(n_ * ov, 100), "gave the total number of offers")], steps, frm, trap)
    # B3 · L3 — chained comparison
    for a, b, c in [(85, 25, 20), (125, 20, 40), (90, 50, 30), (60, 75, 20)]:
        k = F(a, 100) * (1 + F(b, 100)) * (1 - F(c, 100)) * 100
        X.mcq(M, 3, "L3", f"Plant P's output is {a}% of plant Q's. Q produces {b}% more than plant R, and R produces {c}% less "
              f"than plant S. P's output is what percentage of S's?", k,
              [(a + b - c, "added and subtracted the percentages directly"),
               (F(a, 100) * (1 + F(b, 100)) * 100, "left out the R-to-S step"),
               (F(a, 100) * (1 - F(b, 100)) * (1 + F(c, 100)) * 100, "reversed the directions of the last two steps")],
              [f"S = 100 ⇒ R = {100 - c}", f"Q = {n(1 + F(b, 100))} × {100 - c} = {n((1 + F(b, 100)) * (100 - c))}",
               f"P = {a}% of that = {pc(k)} of S"], "Chain the multipliers: P/S = (P/Q)(Q/R)(R/S)",
              "Each percentage is on a different base, so the multipliers chain.", fmt=pc)


# ════════════════════════ Percentage increase and decrease ════════════════════════
def inc():
    M = INC
    for p, new, item in [(15, 1150, "an electric kettle"), (8, 2160, "a school bag"), (25, 3750, "a pressure cooker"),
                         (12, 2016, "a ceiling fan")]:
        old = F(new * 100, 100 + p)
        X.mcq(M, 1, "L1", f"After its price was raised by {p}%, {item} now costs {R(new)}. What did it cost before the rise?", old,
              [(F(new * (100 - p), 100), f"took {p}% off the new price"), (new - p, f"subtracted {p} rupees"),
               (F(new * 100, 100 - p), f"divided by (100 − {p})")],
              [f"New = Old × {100 + p}/100", f"Old = {R(new)} × 100/{100 + p} = {rs(float(old))}"],
              "Old = New × 100/(100 + p)", "The increase was on the old price, so undo it by division.", fmt=lambda v: rs(float(v)))
    for a, b, ctx in [(640, 800, "daily footfall at a museum went from {a} to {b}"),
                      (2500, 2150, "a village's water use fell from {a} kilolitres to {b} kilolitres"),
                      (125, 180, "a bakery's daily loaf output went from {a} to {b}"),
                      (4800, 4080, "the members of a gym went from {a} to {b}")]:
        k = F((b - a) * 100, a)
        word = "increase" if b > a else "decrease"
        X.mcq(M, 1, "L1", f"Over a year, {ctx.format(a=inr(a), b=inr(b))}. Find the percentage {word}.", abs(k),
              [(abs(F((b - a) * 100, b)), "divided the change by the new value"), (F(b * 100, a), "gave the new value as a % of the old"),
               (abs(b - a), "reported the change itself")],
              [f"Change = {abs(b - a)}", f"% {word} = {abs(b - a)}/{a} × 100 = {pc(abs(k))}"],
              "% change = Change/Original × 100", "The base is the starting value.", fmt=pc)
    for p in [20, 25, 30, 40]:
        who = nm()
        k = F(p * 100, 100 - p)
        X.mcq(M, 1, "L2", f"The price of cooking oil drops by {p}%. By what percentage can {who} raise the quantity bought "
              f"without spending any more money?", k,
              [(p, "assumed quantity rises by the same percentage"), (F(p * 100, 100 + p), "divided by (100 + p)"),
               (100 - p, "gave the new price as a percentage")],
              [f"Price 100 → {100 - p}; spend fixed ⇒ quantity × {100 - p} = 100", f"Quantity rises by {p}/{100 - p} × 100 = {pc(k)}"],
              "Price × Quantity = constant ⇒ quantity change = p/(100 − p) × 100", "The rise is measured on the reduced price.", fmt=pc)
    for a, b in [(20, 10), (25, 25), (40, 30), (10, 12)]:
        r_ = F(100 - b, 100 + a)
        def rt(v):
            v = F(v)
            return f"{v.numerator} : {v.denominator}"
        X.mcq(M, 1, "L2", f"Raising x by {a}% gives the same number as lowering y by {b}%. Find x : y.", rt(r_),
              [(rt(1 / r_), "inverted the ratio"), (rt(F(100 + b, 100 - a) if a < 100 else 2), "swapped the increase and decrease"),
               (rt(F(100 + a, 100 + b)), "treated both changes as increases"),
               (rt(F(100 - b, 100)), "ignored the rise applied to x")],
              [f"{n(1 + F(a, 100))}x = {n(1 - F(b, 100))}y", f"x/y = {100 - b}/{100 + a} = {rt(r_)}"],
              "x(1 + a%) = y(1 − b%)", "The factor on x goes to the denominator of x/y.", kind="numerical")
    # B2 · L2 — price up, consumption cut → spending change
    for p, c in [(25, 20), (20, 10), (30, 25), (15, 20)]:
        who = nm()
        k = ((1 + F(p, 100)) * (1 - F(c, 100)) - 1) * 100
        X.mcq(M, 2, "L2", f"Electricity tariffs go up by {p}%, and {who}'s household cuts its units used by {c}%. What happens to "
              f"the monthly electricity bill?", k,
              [(p - c, "subtracted the percentages"), (p - c + F(p * c, 100), "added the product term instead of subtracting"),
               (-(p - c) if p != c else 5, "reversed the direction of the change")],
              [f"Bill factor = {n(1 + F(p, 100), 4)} × {n(1 - F(c, 100), 4)} = {n((1 + F(p, 100)) * (1 - F(c, 100)), 4)}",
               f"Change = {pc(k)}"], "New bill = (1 + p%)(1 − c%) × old bill",
              "The cut applies to the units, the rise to the rate; the product decides.",
              fmt=lambda v: "No change" if v == 0 else (f"Rises by {pc(v)}" if v > 0 else f"Falls by {pc(-v)}"))
    # B2 · L3 — spending up, price up → consumption change
    for p, e in [(25, 10), (20, 8), (60, 20), (-20, 12)]:
        who = nm()
        k = (F(100 + e, 100 + p) - 1) * 100
        verb = f"rises by {abs(p)}%" if p > 0 else f"falls by {abs(p)}%"
        X.mcq(M, 2, "L3", f"The price of rice {verb}, while {who}'s monthly spending on rice goes up by {e}%. By what percentage "
              f"does the quantity of rice bought change?", k,
              [(e - p, "subtracted the price change from the spending change"), ((F(100 + p, 100 + e) - 1) * 100, "inverted the ratio"),
               (-k if k else 5, "got the direction of the change wrong")],
              [f"Quantity = Spending/Price", f"Factor = {100 + e}/{100 + p} = {n(F(100 + e, 100 + p), 4)}", f"Change = {pc(k)}"],
              "Quantity factor = (1 + e%)/(1 + p%)", "Divide the factors; do not subtract the percentages.",
              fmt=lambda v: f"Up {pc(v)}" if v > 0 else f"Down {pc(-v)}")
    # B2 · L3 — recover the original fraction
    for a, b, V in [(25, 20, F(5, 2)), (50, 25, F(8, 3)), (40, 30, F(4)), (20, 10, F(16, 9))]:
        k = V * (1 - F(b, 100)) / (1 + F(a, 100))
        X.mcq(M, 2, "L3", f"The numerator of a fraction is raised by {a}% and its denominator is lowered by {b}%. The new "
              f"fraction is {fr(V)}. What was the original fraction?", k,
              [(V * (1 + F(a, 100)) / (1 - F(b, 100)), "applied the changes instead of undoing them"),
               (V * (1 - F(a, 100)) * (1 + F(b, 100)), "reversed the percentages by subtraction"),
               (V * (1 - F(b, 100)) * (1 - F(a, 100)), "lowered both parts")],
              [f"New = Old × (1 + {a}%)/(1 − {b}%) = Old × {fr(F(100 + a, 100 - b))}", f"Old = {fr(V)} × {fr(F(100 - b, 100 + a))} = {fr(k)}"],
              "New fraction = Old × (1 + a%)/(1 − b%)", "A smaller denominator makes the fraction larger.", fmt=fr)
    # B2 · L2 — net effect of a rise then a fall
    for a, b in [(20, 20), (25, 20), (30, 10), (40, 25)]:
        k = a - b - F(a * b, 100)
        X.mcq(M, 2, "L2", f"A share price climbs {a}% in one week and slides {b}% the next. What is the net change over the "
              f"two weeks?", k,
              [(a - b, "ignored the product term"), (a - b + F(a * b, 100), "added the product term"),
               (F(a * b, 100), "kept only the product term"), (a + b + F(a * b, 100), "treated both weeks as rises")],
              [f"Net = {a} − {b} − ({a} × {b})/100 = {pc(k)}"], "Net % = a − b − ab/100",
              "The fall acts on the higher, already-raised price.",
              fmt=lambda v: "No change" if v == 0 else (f"Gain of {pc(v)}" if v > 0 else f"Loss of {pc(-v)}"))
    # B3 · L3 — same % up then down; find x (TITA ×2)
    for i, D in enumerate([F(4), F(9), F(36, 25), F(25, 4)]):
        x = F(int(round(math.sqrt(float(D) * 100))))
        assert x * x == D * 100
        stem = (f"A wage is first raised by x% and later cut by x%. It ends up {n(D)}% below where it started. Find x.")
        steps = [f"Net = −x²/100 %", f"x²/100 = {n(D)} ⇒ x² = {n(D * 100)} ⇒ x = {n(x)}"]
        frm, trap = "Up x% then down x% ⇒ net −x²/100 %", "Equal rises and cuts never cancel; the cut acts on a larger base."
        if i < 2:
            X.tita(M, 3, "L3", stem, x, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, x, [(D, "took the net loss as x"), (D * 10, "took x² = 10 × loss"),
                                        (F(int(D * 100)), "forgot the square root")], steps, frm, trap, fmt=n)
    # B3 · L3 — quantity now bought
    for a, e, Q in [(25, 10, 50), (20, 5, 24), (60, 20, 32), (-20, 12, 30)]:
        who = nm()
        k = F(Q) * (100 + e) / (100 + a)
        verb = f"went up by {a}%" if a > 0 else f"came down by {abs(a)}%"
        X.mcq(M, 3, "L3", f"{who}'s café used to buy {Q} kg of coffee beans a month. The price per kg {verb}, and the monthly "
              f"spend on beans was allowed to rise by {e}%. How many kg does the café buy now?", k,
              [(F(Q) * (100 + e - a) / 100, "subtracted the percentages"), (F(Q) * (100 + a) / (100 + e), "inverted the factor"),
               (F(Q) * (100 - a) / 100 * (100 + e) / 100, "applied the price change as a cut on quantity and then the spend rise")],
              [f"Quantity = Spend/Price", f"New quantity = {Q} × {100 + e}/{100 + a} = {n(k)} kg"],
              "Q₂ = Q₁ × (1 + e%)/(1 + p%)", "Spend and price move together; quantity is their ratio.", fmt=n, unit=" kg")


# ════════════════════════ Population, strength and quantity change ════════════════════════
def pop():
    M = POP
    for P, r_ in [(50000, 10), (80000, 5), (125000, 4), (64000, F(25, 2))]:
        k = F(P) * (1 + F(r_, 100)) ** 2
        X.mcq(M, 1, "L1", f"A town has {inr(P)} residents and grows by {pc(r_)} every year. What will its population be after "
              f"2 years?", k,
              [(F(P) * (1 + 2 * F(r_, 100)), "added the growth twice on the original number"), (F(P) * (1 + F(r_, 100)), "stopped after one year"),
               (k - P, "gave only the increase")],
              [f"After year 1: {inr(P)} × {n(1 + F(r_, 100), 4)} = {n(F(P) * (1 + F(r_, 100)))}", f"After year 2: {n(k)}"],
              "P₂ = P(1 + r%)²", "Growth in year 2 acts on the year-1 total.", fmt=n)
    for V, d in [(200000, 10), (75000, 20), (160000, 25), (400000, 15)]:
        k = F(V) * (1 - F(d, 100)) ** 2
        X.mcq(M, 1, "L1", f"A delivery van bought for {R(V)} loses {d}% of its value each year. What is it worth after two years?", k,
              [(F(V) * (1 - 2 * F(d, 100)), "subtracted the loss twice on the purchase price"), (F(V) * (1 - F(d, 100)), "stopped after one year"),
               (F(V) * (1 + F(d, 100)) ** 2, "grew the value instead of reducing it")],
              [f"Value = {R(V)} × ({n(1 - F(d, 100))})² = {rs(float(k))}"], "V₂ = V(1 − d%)²",
              "Depreciation is charged on the reduced value each year.", fmt=lambda v: rs(float(v)))
    for A, r_ in [(72600, 10), (112360, 6), (43740, 8), (216000, 20)]:
        k = F(A) / (1 + F(r_, 100)) ** 2
        X.mcq(M, 1, "L2", f"A district's count of registered voters will be {inr(A)} in two years if it keeps rising {r_}% a year. "
              f"How many voters are registered now?", k,
              [(F(A) / (1 + 2 * F(r_, 100)), "undid simple, not compound, growth"), (F(A) * (1 - F(r_, 100)) ** 2, "cut the future figure by r% twice"),
               (F(A) / (1 + F(r_, 100)), "undid only one year")],
              [f"Now = {inr(A)} ÷ ({n(1 + F(r_, 100))})² = {n(k)}"], "P = P₂/(1 + r%)²",
              "Undo growth by dividing; taking r% off the bigger number undoes too much.", fmt=n)
    for T, a, b, T2 in [(1200, 10, 5, 1290), (1500, 20, 10, 1680), (900, 8, 12, 990), (2000, 15, -5, 2100)]:
        boys = F(T2 - T - F(b * T, 100)) / F(a - b, 100)
        assert boys.denominator == 1 and 0 < boys < T
        gv = f"girls went up by {b}%" if b > 0 else f"girls fell by {abs(b)}%"
        X.mcq(M, 1, "L2", f"A school had {inr(T)} pupils. Next session boys went up by {a}% and {gv}, taking the roll to {inr(T2)}. "
              f"How many boys were there at first?", boys,
              [(T - boys, "gave the number of girls"), (boys * (100 + a) / 100, "gave the boys after the increase"),
               (F(T2 - T) * 100 / a, "assumed only the boys changed"),
               ((T - boys) * (100 + F(b)) / 100, "gave the girls after the change"), (F(T, 2), "split the roll equally")],
              [f"Let boys = B ⇒ {n(F(a, 100))}B + {n(F(b, 100))}({inr(T)} − B) = {T2 - T}", f"B = {n(boys)}"],
              "Increase = a% of boys + b% of girls", "Both groups changed; the total increase splits between them.", fmt=n)
    # B2 · L2 — births and deaths
    for P, b, d in [(40000, 6, 2), (250000, F(7, 2), F(3, 2)), (90000, 4, 6), (160000, F(15, 2), F(5, 2))]:
        r_ = F(b) - F(d)
        k = F(P) * (1 + r_ / 100) ** 2
        X.mcq(M, 2, "L2", f"A city of {inr(P)} has an annual birth rate of {pc(b)} and a death rate of {pc(d)}, with no migration. "
              f"What will its population be after two years?", k,
              [(F(P) * (1 + F(b, 100)) * (1 - F(d, 100)), "applied the two rates as separate successive changes"),
               (F(P) * (1 + 2 * r_ / 100), "used simple growth"), (F(P) * (1 + r_ / 100), "stopped after one year")],
              [f"Net rate = {n(b)} − {n(d)} = {n(r_)}% a year", f"P₂ = {inr(P)} × ({n(1 + r_ / 100, 4)})² = {n(k)}"],
              "Net growth = birth rate − death rate, compounded", "Births and deaths act on the same population in the same year.", fmt=n)
    # B2 · L3 — undo two different yearly changes
    for a, b, Fv in [(10, -10, 59400), (20, -25, 81000), (5, 8, 90720), (-12, 25, 110000)]:
        k = F(Fv) / ((1 + F(a, 100)) * (1 + F(b, 100)))
        w = lambda x: f"rose {x}%" if x > 0 else f"fell {abs(x)}%"
        X.mcq(M, 2, "L3", f"The membership of a cooperative {w(a)} in the first year and {w(b)} in the second, ending at {inr(Fv)}. "
              f"What was the membership at the start?", k,
              [(F(Fv) / (1 + F(a + b, 100)), "combined the two changes by adding"),
               (F(Fv) * (1 - F(a, 100)) * (1 - F(b, 100)), "undid the changes by reversing their signs"),
               (F(Fv) / (1 + F(a, 100)), "undid only the first year")],
              [f"Start × {n(1 + F(a, 100))} × {n(1 + F(b, 100))} = {inr(Fv)}", f"Start = {n(k)}"],
              "Final = Start × (1 + a%)(1 + b%)", "A rise and an equal fall do not cancel.", fmt=n)
    # B2 · L3 — how many must join to reach a target share
    for N, x, y in [(40, 25, 40), (60, 30, 50), (50, 20, 50), (80, 35, 48)]:
        g = F(N * x, 100)
        k = (F(y, 100) * N - g) / (1 - F(y, 100))
        assert k.denominator == 1
        X.mcq(M, 2, "L3", f"A hockey academy has {N} trainees, {x}% of them girls. Only girls are admitted next. How many girls "
              f"must join so that girls make up {y}% of the academy?", k,
              [(F(y, 100) * N - g, "ignored that the total also grows"), (F((y - x) * N, 100), "applied the gap in percentages to the old total"),
               (k + g, "gave the final number of girls"), (F(y * N, 100), "gave the girls needed at the old total"),
               ((F(y, 100) * N - g) / F(y, 100), "divided by the target share instead of (1 − share)")],
              [f"Girls now = {n(g)}", f"({n(g)} + k)/({N} + k) = {y}/100", f"k = ({y}% × {N} − {n(g)})/(1 − {y}%) = {n(k)}"],
              "(g + k)/(N + k) = target share", "Each new girl adds to both the numerator and the total.", fmt=n)
    # B2 · L3 — election with invalid votes
    for i_, w, Mj in [(20, 55, 1200), (10, 60, 3240), (15, 52, 1020), (5, 58, 2432)]:
        k = F(Mj) / ((1 - F(i_, 100)) * F(2 * w - 100, 100))
        X.mcq(M, 2, "L3", f"In a two-candidate panchayat election, {i_}% of the votes cast were rejected. The winner took {w}% of "
              f"the valid votes and won by {inr(Mj)} votes. How many votes were cast?", k,
              [(F(Mj) / F(2 * w - 100, 100), "ignored the rejected votes"), (F(Mj) / ((1 - F(i_, 100)) * F(w - 50, 100)), "took the margin as (w − 50)%"),
               (F(Mj) / ((1 - F(i_, 100)) * F(w, 100)), "took the margin as the winner's whole share")],
              [f"Valid = {100 - i_}% of cast", f"Margin = ({w} − {100 - w})% of valid = {2 * w - 100}% of valid",
               f"Cast = {inr(Mj)} ÷ ({n(1 - F(i_, 100))} × {n(F(2 * w - 100, 100))}) = {n(k)}"],
              "Margin = (w − (100 − w))% × valid votes", "The margin is the gap between the two shares, on valid votes only.", fmt=n)
    # B3 · L3 — per-capita output and population (TITA ×2)
    for i, (a, b) in enumerate([(26, 5), (21, 10), (17, -10), (44, F(25, 2))]):
        k = (F(100 + a) / (100 + F(b)) - 1) * 100
        verb = f"rose by {pc(b)}" if b > 0 else f"fell by {pc(-b)}"
        stem = (f"A district's total milk output rose by {a}% over five years, while output per head of population {verb}. "
                f"By what percentage did the population change?")
        steps = ["Per-head output = Total/Population ⇒ Population = Total/Per-head",
                 f"Factor = {100 + a}/{n(100 + F(b))} = {n(F(100 + a) / (100 + F(b)), 4)}", f"Change = {pc(k)}"]
        frm, trap = "Population factor = (1 + a%)/(1 + b%)", "Divide the factors; do not subtract the rates."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the percentage.)", k, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, k, [(a - F(b), "subtracted the two rates"), ((F(100 + F(b)) / (100 + a) - 1) * 100, "inverted the factor"),
                                        (a + F(b), "added the rates")], steps, frm, trap,
                  fmt=lambda v: f"Rose by {pc(v)}" if v > 0 else f"Fell by {pc(-v)}")
    # B3 · L3 — growth with yearly out-migration
    for i, (P, r_, Mg) in enumerate([(50000, 10, 2000), (80000, 5, 1000), (120000, 8, 5000), (30000, 20, 4000)]):
        y1 = F(P) * (1 + F(r_, 100)) - Mg
        k = y1 * (1 + F(r_, 100)) - Mg
        stem = (f"A hill town of {inr(P)} people grows by {r_}% each year, but at the end of each year {inr(Mg)} people move away "
                f"after the growth is counted. What is the population after two years?")
        steps = [f"Year 1: {inr(P)} × {n(1 + F(r_, 100))} − {inr(Mg)} = {n(y1)}", f"Year 2: {n(y1)} × {n(1 + F(r_, 100))} − {inr(Mg)} = {n(k)}"]
        frm, trap = "P(n+1) = P(n)(1 + r%) − M", "The year-1 departures do not grow in year 2."
        if i < 1:
            X.tita(M, 3, "L3", stem, k, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, k,
                  [(F(P) * (1 + F(r_, 100)) ** 2 - 2 * Mg, "grew the whole town for two years and removed both groups at the end"),
                   (F(P) * (1 + F(r_, 100)) ** 2 - Mg, "removed only one year's departures"),
                   ((F(P) - Mg) * (1 + F(r_, 100)) ** 2, "removed the departures before the first year's growth")],
                  steps, frm, trap, fmt=n)


# ════════════════════════ Successive percentage change ════════════════════════
def suc():
    M = SUC
    for a, b in [(10, 20), (20, 25), (5, 10), (30, 10)]:
        k = a + b + F(a * b, 100)
        X.mcq(M, 1, "L1", f"A monthly subscription fee goes up by {a}% in January and by a further {b}% in July. What single "
              f"increase would have the same effect?", k,
              [(a + b, "added the two rises"), (a + b - F(a * b, 100), "subtracted the product term"),
               ((1 + F(a, 100)) * (1 + F(b, 100)) * 100, "gave the overall multiplier as a percentage")],
              [f"Equivalent = {a} + {b} + ({a} × {b})/100 = {pc(k)}"], "Successive rises: a + b + ab/100",
              "The second rise also acts on the first rise.", fmt=pc)
    for a, b in [(10, 10), (20, 15), (25, 20), (12, 5)]:
        k = a + b - F(a * b, 100)
        X.mcq(M, 1, "L1", f"A shop gives {a}% off at the counter and then another {b}% off on the reduced bill for paying by UPI. "
              f"What single discount is this equal to?", k,
              [(a + b, "added the two discounts"), (a + b + F(a * b, 100), "added the product term"),
               (F(a * b, 100), "multiplied the discounts")],
              [f"Single discount = {a} + {b} − ({a} × {b})/100 = {pc(k)}"], "Successive discounts: a + b − ab/100",
              "The second discount is on an already reduced bill.", fmt=pc)
    for P, a in [(2400, 15), (5000, 20), (640, 25), (12500, 8)]:
        k = F(P) * (1 - F(a * a, 10000))
        X.mcq(M, 1, "L2", f"A bicycle priced at {R(P)} is marked up by {a}% before the festival and marked down by {a}% after it. "
              f"What is its price now?", k,
              [(P, "assumed equal changes cancel"), (F(P) * (1 + F(a * a, 10000)), "added the product term"),
               (F(P) * (1 - F(a, 100)), "applied only the mark-down")],
              [f"Factor = {n(1 + F(a, 100))} × {n(1 - F(a, 100))} = {n(1 - F(a * a, 10000), 4)}", f"Price = {rs(float(k))}"],
              "Up a% then down a% ⇒ × (1 − a²/10000)", "The mark-down acts on the higher price.", fmt=lambda v: rs(float(v)))
    for a, b, S in [(10, 20, 39600), (25, 8, 54000), (15, 10, 63250), (F(25, 2), 20, 48600)]:
        who = nm()
        k = F(S) / ((1 + F(a, 100)) * (1 + F(b, 100)))
        X.mcq(M, 1, "L2", f"{who}'s stipend was raised by {pc(a)} and, a year later, by another {pc(b)}. It is now {R(S)}. What "
              f"was it before the first raise?", k,
              [(F(S) / (1 + F(a + b, 100)), "combined the raises by adding"), (F(S) * (1 - F(a, 100)) * (1 - F(b, 100)), "cut the new stipend by both rates"),
               (F(S) / (1 + F(b, 100)), "undid only the second raise")],
              [f"Original × {n(1 + F(a, 100), 4)} × {n(1 + F(b, 100), 4)} = {R(S)}", f"Original = {rs(float(k))}"],
              "Original = Final ÷ [(1 + a%)(1 + b%)]", "Undo by dividing by each factor.", fmt=lambda v: rs(float(v)))
    # B2 · L2 — three changes
    for a, b, c in [(20, 25, 10), (10, 10, 10), (25, 20, 5), (50, 40, 20)]:
        k = ((1 + F(a, 100)) * (1 - F(b, 100)) * (1 + F(c, 100)) - 1) * 100
        X.mcq(M, 2, "L2", f"A stock rises {a}% on Monday, drops {b}% on Tuesday and rises {c}% on Wednesday. What is its net "
              f"change over the three days?", k,
              [(a - b + c, "added and subtracted the percentages"), (((1 + F(a, 100)) * (1 - F(b, 100)) - 1) * 100, "left out Wednesday"),
               (((1 - F(a, 100)) * (1 + F(b, 100)) * (1 - F(c, 100)) - 1) * 100, "reversed every direction"),
               (((1 + F(a, 100)) * (1 + F(b, 100)) * (1 + F(c, 100)) - 1) * 100, "treated the drop as a rise")],
              [f"Factor = {n(1 + F(a, 100))} × {n(1 - F(b, 100))} × {n(1 + F(c, 100))} = {n(k / 100 + 1, 4)}", f"Net = {pc(k)}"],
              "Net factor = product of the daily factors", "Percent changes multiply; they do not add.",
              fmt=lambda v: "No change" if v == 0 else (f"Up {pc(v)}" if v > 0 else f"Down {pc(-v)}"))
    # B2 · L3 — three successive discounts
    for a, b, c in [(10, 20, 25), (20, 20, 10), (5, 10, 20), (15, 10, 20)]:
        k = (1 - (1 - F(a, 100)) * (1 - F(b, 100)) * (1 - F(c, 100))) * 100
        X.mcq(M, 2, "L3", f"A wholesaler offers three discounts one after another: {a}%, {b}% and {c}%. What single discount "
              f"gives the same final price?", k,
              [(a + b + c, "added the three discounts"), (a + b - F(a * b, 100) + c, "combined only the first two properly"),
               ((1 - F(a, 100)) * (1 - F(b, 100)) * (1 - F(c, 100)) * 100, "gave the fraction paid, not the discount")],
              [f"Paid fraction = {n(1 - F(a, 100))} × {n(1 - F(b, 100))} × {n(1 - F(c, 100))} = {n(1 - k / 100, 4)}",
               f"Single discount = {pc(k)}"], "Single discount = 1 − Π(1 − dᵢ)", "Each discount applies to the already discounted price.",
              fmt=pc)
    # B2 · L3 — find the second change
    for a, c in [(25, 0), (20, 8), (60, 20), (50, -10)]:
        b = (1 - F(100 + c, 100 + a)) * 100
        res = "is back where it started" if c == 0 else (f"is {c}% above where it started" if c > 0 else f"is {abs(c)}% below where it started")
        X.mcq(M, 2, "L3", f"A commodity's price rose {a}% and then fell by some percentage, after which it {res}. By what percentage "
              f"did it fall?", b,
              [(a - c, "subtracted the net change from the rise"),
               ((F(a - c) / (100 + c)) * 100, "measured the fall on the final price"), (F(100 + c, 100 + a) * 100, "gave the price left, not the fall"),
               (a + c, "added the rise and the net change"), (F(a - c, 2), "halved the gap between the rise and the net change")],
              [f"(1 + {a}%)(1 − x) = {n(1 + F(c, 100))}", f"1 − x = {fr(F(100 + c, 100 + a))} ⇒ x = {pc(b)}"],
              "(1 + a%)(1 − b%) = 1 + c%", "The fall is measured on the higher, risen price.", fmt=pc)
    # B2 · L2 — compound growth over three years
    for r_ in [10, 20, 50, 30]:
        k = ((1 + F(r_, 100)) ** 3 - 1) * 100
        X.mcq(M, 2, "L2", f"A start-up's user base grows {r_}% every year. By what total percentage does it grow over three years?", k,
              [(3 * r_, "multiplied the yearly rate by 3"), (((1 + F(r_, 100)) ** 2 - 1) * 100, "compounded for two years only"),
               ((1 + F(r_, 100)) ** 3 * 100, "gave the final size as a percentage")],
              [f"Factor = ({n(1 + F(r_, 100))})³ = {n((1 + F(r_, 100)) ** 3, 4)}", f"Growth = {pc(k)}"],
              "Total growth = (1 + r%)ⁿ − 1", "Each year's growth acts on the previous total.", fmt=pc)
    # B3 · L3 — three dimensions change (TITA ×2)
    for i, (a, b, c) in enumerate([(10, 20, 25), (25, 20, 20), (30, 50, 40), (5, 10, 20)]):
        k = ((1 + F(a, 100)) * (1 - F(b, 100)) * (1 + F(c, 100)) - 1) * 100
        stem = (f"A storage crate is redesigned: its length grows by {a}%, its width shrinks by {b}% and its height grows by {c}%. "
                f"By what percentage does its volume change?")
        steps = [f"Volume factor = {n(1 + F(a, 100))} × {n(1 - F(b, 100))} × {n(1 + F(c, 100))} = {n(1 + k / 100, 4)}", f"Change = {pc(k)}"]
        frm, trap = "V = l × w × h ⇒ factor = product of the three factors", "Changes in different dimensions multiply."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the percentage increase.)", k, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, k, [(a - b + c, "added the percentage changes"),
                                        (((1 + F(a, 100)) * (1 - F(b, 100)) - 1) * 100, "left out the height"),
                                        (((1 - F(a, 100)) * (1 + F(b, 100)) * (1 - F(c, 100)) - 1) * 100, "reversed every direction")],
                  steps, frm, trap, fmt=lambda v: f"Up {pc(v)}" if v > 0 else f"Down {pc(-v)}")
    # B3 · L3 — equal successive rises from the total (TITA ×2)
    for i, Rt in enumerate([21, 44, 69, F(225, 4)]):
        fac = F(100 + Rt, 100)
        root = F(int(round(math.sqrt(float(fac) * 10000))), 100)
        assert root * root == fac
        x = (root - 1) * 100
        stem = (f"A bus fare was raised twice by the same percentage, and the two raises together lifted it by {pc(Rt)}. "
                f"What was each raise?")
        steps = [f"(1 + x%)² = {n(fac, 4)}", f"1 + x% = {n(root)} ⇒ x = {pc(x)}"]
        frm, trap = "(1 + x%)² = 1 + R%", "Halving the total ignores the compounding."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the percentage.)", x, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, x, [(F(Rt) / 2, "halved the total rise"), (F(Rt) / 2 - 1, "halved the total and adjusted by 1"),
                                        (root * 100, "gave the factor, not the rise")], steps, frm, trap, fmt=pc)


for fn in (ies, cmp_, inc, pop, suc):
    fn()
X.finish()
