"""QRE-QA-REF-PL builder (QA-REF-1): Profit and Loss incl. SI/CI — 5 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every stem, figure and
distractor here is original. Each distractor carries the error that produces it.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("PL")
nm = Names(7)

CT = "qa-combined-transactions-and-overall-gain-229905cb"
CP = "qa-cost-price-selling-price-and-margin-fa9cf244"
DM = "qa-discount-and-marked-price-feadd5c6"
EQ = "qa-equal-profit-and-loss-conditions-cdaceb4b"
SI = "qa-simple-and-compound-interest-ee6f76e4"


def rs(v):
    v = float(v)
    return R(v, 2) if abs(v - round(v)) > 1e-9 else R(v)


def gl(v):
    """Signed result as words: 'Gain of 5%' / 'Loss of 3%' / 'Neither gain nor loss'."""
    v = F(v)
    return "Neither gain nor loss" if v == 0 else (f"Gain of {pc(v)}" if v > 0 else f"Loss of {pc(-v)}")


def f1(p):
    return 1 + F(p, 100)


# ════════════════════════ Cost price, selling price and margin ════════════════════════
def cp():
    M = CP
    for c, g, item in [(640, 15, "a wall clock"), (2250, 12, "a mixer jar set"), (480, 35, "a box of crayons"), (5600, 8, "a study table")]:
        s = c * f1(g)
        X.mcq(M, 1, "L1", f"A trader pays {R(c)} for {item} and wants to earn {g}% on that outlay. At what price should it be "
              f"sold?", s, [(c * (1 - F(g, 100)), f"took {g}% off the cost"), (c + g, f"added {g} rupees"),
                           (F(c * g, 100), "gave only the profit")],
              [f"SP = {R(c)} × {n(f1(g))} = {rs(s)}"], "SP = CP × (100 + gain%)/100",
              "Gain per cent is always reckoned on the cost price.", fmt=rs)
    for s, l, item in [(1530, 10, "an old scooter tyre"), (2760, 8, "a used tablet"), (612, 15, "a set of bed sheets"), (4275, 5, "a cycle")]:
        c = F(s) / (1 - F(l, 100))
        X.mcq(M, 1, "L1", f"{nm()} sold {item} for {R(s)} and was out of pocket by {l}% of what it had cost. What had it cost?", c,
              [(s * f1(l), f"added {l}% to the selling price"), (F(s) / f1(l), f"divided by (100 + {l})"),
               (s + l, f"added {l} rupees")],
              [f"SP = CP × (100 − {l})/100", f"CP = {R(s)} × 100/{100 - l} = {rs(c)}"], "CP = SP × 100/(100 − loss%)",
              "The loss is a share of the cost, which is larger than the selling price.", fmt=rs)
    for nb, A, ns, Bv in [(12, 90, 10, 90), (25, 400, 20, 360), (15, 240, 12, 168), (20, 150, 16, 150)]:
        c1, s1 = F(A, nb), F(Bv, ns)
        k = (s1 / c1 - 1) * 100
        X.mcq(M, 1, "L2", f"A fruit seller buys bananas at {nb} for {R(A)} and sells them at {ns} for {R(Bv)}. What is the "
              f"result of the trade?", k,
              [((1 - c1 / s1) * 100, "divided the margin by the selling price"), ((c1 / s1 - 1) * 100, "swapped cost and selling price"),
               (F(Bv - A, A) * 100, "compared the two totals without bringing them to one banana"),
               (s1 - c1, "reported the rupee margin per banana as a percentage")],
              [f"Cost per banana = {R(A)}/{nb} = {rs(c1)}", f"Selling price per banana = {R(Bv)}/{ns} = {rs(s1)}",
               f"Result = ({rs(s1)} − {rs(c1)})/{rs(c1)} × 100 = {gl(k)}"], "Compare per-unit cost and per-unit price",
              "Bring both sides to one banana before taking the percentage.", fmt=gl)
    for s1, l, g in [(1530, 10, 15), (2280, 5, 20), (816, 15, 25), (3500, F(25, 2), 8)]:
        c = F(s1) / (1 - F(l, 100))
        k = c * f1(g)
        X.mcq(M, 1, "L2", f"At {R(s1)} a seller loses {pc(l)} on a carton of tiles. What price would give a {pc(g)} gain instead?", k,
              [(F(s1) * f1(g + l), "added both percentages to the losing price"), (F(s1) * f1(g), "applied the gain to the losing price"),
               (c, "stopped at the cost price")],
              [f"CP = {R(s1)} × 100/{n(100 - F(l))} = {rs(c)}", f"Required SP = {rs(c)} × {n(f1(g))} = {rs(k)}"],
              "Recover CP first, then apply the gain", "Both percentages are on the cost, not on the old selling price.", fmt=rs)
    # B2 · L2 — profit equals selling price of k units
    for N, k_, item in [(36, 6, "files"), (50, 10, "water bottles"), (28, 7, "notebooks"), (22, 2, "lunch boxes")]:
        key = F(k_ * 100, N - k_)
        X.mcq(M, 2, "L2", f"A stationer sells {N} {item} and finds that the gain equals the money received for {k_} of them. "
              f"What is the gain per cent?", key,
              [(F(k_ * 100, N), "divided by all the units sold"), (F(k_ * 100, N + k_), "added the units instead of subtracting"),
               (F((N - k_) * 100, k_), "inverted the fraction")],
              [f"Gain = SP of {k_} ⇒ CP of {N} = SP of {N - k_}", f"Gain % = {k_}/{N - k_} × 100 = {pc(key)}"],
              "If gain = SP of k out of N, gain% = k/(N − k) × 100", "The cost of N units equals the selling price of (N − k) units.",
              fmt=pc)
    # B2 · L3 — a chain of resales
    for a, b, P in [(20, 25, 4500), (10, -10, 3960), (25, 12, 9800), (-20, 50, 6000)]:
        a_, b_, c_ = nm(3)
        k = F(P) / (f1(a) * f1(b))
        w = lambda x: f"{x}% above" if x > 0 else f"{abs(x)}% below"
        X.mcq(M, 2, "L3", f"{a_} sells a used laptop to {b_} at {w(a)} what {a_} paid. {b_} sells it to {c_} at {w(b)} what "
              f"{b_} paid. {c_} pays {R(P)}. What did {a_} pay?", k,
              [(F(P) / f1(a + b), "added the two percentages"), (F(P) * (1 - F(a, 100)) * (1 - F(b, 100)), "reversed each change by subtraction"),
               (F(P) / f1(b), f"gave {b_}'s cost")],
              [f"{c_}'s price = {a_}'s cost × {n(f1(a))} × {n(f1(b))}", f"{a_}'s cost = {R(P)} ÷ {n(f1(a) * f1(b))} = {rs(k)}"],
              "Each resale multiplies by its own factor", "Each percentage is on that seller's own cost.", fmt=rs)
    # B2 · L3 — cheaper purchase, lower sale
    for g1, x, g2, d in [(20, 10, 30, 60), (25, 20, 40, 520), (10, 20, 25, 150), (15, 10, 20, 84)]:
        den = f1(g1) - (1 - F(x, 100)) * f1(g2)
        c = F(d) / den
        X.mcq(M, 2, "L3", f"A dealer sells a bookshelf at a {g1}% gain. Had it been bought {x}% cheaper and sold for {R(d)} less, "
              f"the gain would have been {g2}%. What did the bookshelf cost?", c,
              [(F(d) * 100 / x, "used only the cheaper purchase"), (F(d) * 100 / abs(g2 - g1), "used only the change in gain"),
               (c * f1(g1), "gave the original selling price"), (c * (1 - F(x, 100)), "gave the reduced cost"),
               (c * (1 - F(x, 100)) * f1(g2), "gave the new selling price")],
              [f"Original SP = {n(f1(g1))}C", f"New SP = {n(1 - F(x, 100))}C × {n(f1(g2))} = {n((1 - F(x, 100)) * f1(g2))}C",
               f"Difference = {n(den)}C = {R(d)} ⇒ C = {rs(c)}"], "Write both selling prices in terms of C and subtract",
              "The second gain is on the reduced cost.", fmt=rs)
    # B2 · L2 — margin on selling price → markup on cost
    for r_ in [20, 25, 10, F(75, 2)]:
        k = F(r_) * 100 / (100 - F(r_))
        X.mcq(M, 2, "L2", f"A pharmacy prices its goods so that its margin is {pc(r_)} of the selling price. What is its gain as a "
              f"percentage of cost?", k,
              [(r_, "treated margin on price as margin on cost"), (F(r_) * 100 / (100 + F(r_)), "divided by (100 + r)"),
               (100 - F(r_), "gave the cost as a share of price")],
              [f"SP = 100 ⇒ margin = {n(r_)}, cost = {n(100 - F(r_))}", f"Gain on cost = {n(r_)}/{n(100 - F(r_))} × 100 = {pc(k)}"],
              "Gain% on cost = r/(100 − r) × 100 when r% is on SP", "Retail margins are often quoted on the price; convert the base.",
              fmt=pc)
    # B3 · L3 — costs and prices both move (TITA ×2)
    for i, (m, c, s) in enumerate([(50, 20, 8), (60, 28, 4), (25, 50, 20), (32, 10, 5)]):
        k = (F(100 + m) * f1(s) / (100 + c) - 1) * 100
        stem = (f"A workshop earned {m}% on cost per chair. Then its costs rose {c}% while it could raise the chair's price only "
                f"{s}%. What is its gain or loss per cent on cost now?")
        steps = [f"Old: cost 100, price {100 + m}", f"New: cost {100 + c}, price {n(F(100 + m) * f1(s))}",
                 f"Gain = {n(F(100 + m) * f1(s))}/{100 + c} − 1 = {pc(k)}"]
        frm, trap = "New gain% = (1 + m%)(1 + s%)/(1 + c%) − 1", "Do not subtract the cost rise from the old margin."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the percentage.)", k, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, k, [(m + s - c, "added and subtracted the rates"), (m - c, "ignored the price rise"),
                                        ((F(100 + m) / (100 + c) - 1) * 100 + s, "added the price rise after adjusting the cost")],
                  steps, frm, trap, fmt=gl)
    # B3 · L3 — gain is k times the loss
    for s1, s2, kk in [(1240, 880, 2), (2100, 1600, 4), (3180, 2520, 3), (860, 640, F(3, 2))]:
        c = (F(s1) + kk * s2) / (1 + kk)
        X.mcq(M, 3, "L3", f"Selling a carpet for {R(s1)} earns a gain that is {fr(kk) if kk != 1 else 'equal to'}"
              f"{' times' if kk != 1 else ''} the loss made when it is sold for {R(s2)}. What did the carpet cost?", c,
              [((F(s1) + s2) / 2, "assumed the gain equals the loss"), ((kk * s1 + F(s2)) / (1 + kk), "attached the multiple to the wrong price"),
               ((F(s1) - kk * s2) / (1 - kk) if kk != 1 else (F(s1) + s2) / 3, "subtracted instead of adding")],
              [f"{R(s1)} − C = {fr(kk)} × (C − {R(s2)})", f"C = ({inr(s1)} + {fr(kk)} × {inr(s2)})/(1 + {fr(kk)}) = {rs(c)}"],
              "SP₁ − C = k(C − SP₂)", "Write the gain and the loss from C, then solve.", fmt=rs)


# ════════════════════════ Discount and marked price ════════════════════════
def dm():
    M = DM
    for m, d, item in [(1800, 15, "a pair of running shoes"), (4500, 22, "an air cooler"), (960, 35, "a wall shelf"), (12400, 10, "a sofa set")]:
        s = m * (1 - F(d, 100))
        X.mcq(M, 1, "L1", f"{item.capitalize()} carries a tag of {R(m)}. The store takes {d}% off the tag. What does a customer pay?", s,
              [(F(m * d, 100), "gave the discount amount"), (m - d, f"subtracted {d} rupees"), (m * f1(d), "added the discount")],
              [f"Price = {R(m)} × {n(1 - F(d, 100))} = {rs(s)}"], "SP = MP × (100 − d)/100", "Discount is on the tag (marked) price.",
              fmt=rs)
    for s, d in [(2040, 15), (3120, 22), (1295, 30), (5580, 7)]:
        m = F(s) / (1 - F(d, 100))
        X.mcq(M, 1, "L1", f"After a {d}% markdown, a microwave sells for {R(s)}. What was its tag price?", m,
              [(s * f1(d), f"added {d}% to the sale price"), (F(s) / f1(d), f"divided by (100 + {d})"), (s + d, f"added {d} rupees")],
              [f"Tag × {n(1 - F(d, 100))} = {R(s)}", f"Tag = {rs(m)}"], "MP = SP × 100/(100 − d)",
              "The markdown is a share of the larger tag price.", fmt=rs)
    for u, d in [(40, 25), (50, 20), (25, 20), (20, 25)]:
        k = (f1(u) * (1 - F(d, 100)) - 1) * 100
        X.mcq(M, 1, "L2", f"A shop tags its goods {u}% above cost and then lets customers have {d}% off the tag. What is the "
              f"outcome on cost?", k,
              [(u - d, "subtracted the discount from the markup"), (u - d + F(u * d, 100), "added the product term"),
               (-(u - d) if u != d else 5, "got the direction of the result wrong"), (u, "ignored the discount")],
              [f"Factor = {n(f1(u))} × {n(1 - F(d, 100))} = {n(f1(u) * (1 - F(d, 100)))}", f"Outcome = {gl(k)}"],
              "Outcome = (1 + u%)(1 − d%) − 1", "The discount is on the tag, which is above cost.", fmt=gl)
    for g, d in [(20, 20), (8, 10), (17, 10), (26, 10)]:
        k = (f1(g) / (1 - F(d, 100)) - 1) * 100
        X.mcq(M, 1, "L2", f"A retailer wants a {g}% gain on cost even after allowing {d}% off the tag. By what percentage above "
              f"cost must the tag be set?", k,
              [(g + d, "added the gain and the discount"), (g + d + F(g * d, 100), "combined them as successive rises"),
               *[c for c in [((f1(g) * (1 - F(d, 100)) - 1) * 100, "applied the discount to the target price")] if c[0] > 0],
               (F(g * 100, 100 - d), "divided only the gain by the discount factor")],
              [f"Tag × {n(1 - F(d, 100))} = Cost × {n(f1(g))}", f"Tag/Cost = {n(f1(g))}/{n(1 - F(d, 100))} = {n(f1(g) / (1 - F(d, 100)), 4)}",
               f"Markup = {pc(k)}"], "Markup factor = (1 + g%)/(1 − d%)", "The discount comes off the tag, so divide by its factor.",
              fmt=pc)
    # B2 · L2 — two successive discounts → tag price
    for d1, d2, P in [(20, 10, 1440), (25, 12, 3960), (15, 20, 2720), (10, 5, 5130)]:
        m = F(P) / ((1 - F(d1, 100)) * (1 - F(d2, 100)))
        X.mcq(M, 2, "L2", f"During a clearance, a store takes {d1}% off the tag and then a further {d2}% off the reduced price at "
              f"billing. A buyer pays {R(P)}. What was the tag?", m,
              [(F(P) / (1 - F(d1 + d2, 100)), "added the two discounts"), (F(P) * f1(d1) * f1(d2), "added the discounts back as rises"),
               (F(P) / (1 - F(d1, 100)), "undid only the first discount")],
              [f"Tag × {n(1 - F(d1, 100))} × {n(1 - F(d2, 100))} = {R(P)}", f"Tag = {rs(m)}"],
              "MP = SP ÷ [(1 − d₁)(1 − d₂)]", "The second discount acts on the reduced price.", fmt=rs)
    # B2 · L3 — free items plus a discount → effective discount
    for x, y, d in [(3, 1, 10), (4, 1, 20), (5, 1, 10), (9, 1, 12)]:
        k = (1 - (1 - F(d, 100)) * F(x, x + y)) * 100
        X.mcq(M, 2, "L3", f"A juice brand runs an offer: buy {x} packs, get {y} free, and pay {d}% less than tag for the {x} "
              f"packs bought. What is the effective discount per pack?", k,
              [(F(y * 100, x + y) + d, "added the two discounts"), (F(y * 100, x) + d, "took the free packs over the packs paid for"),
               (F(y * 100, x + y), "ignored the cash discount")],
              [f"Pay for {x} at {n(1 - F(d, 100))} of tag; receive {x + y}", f"Paid per pack = {n(1 - F(d, 100))} × {x}/{x + y} = {n((1 - F(d, 100)) * F(x, x + y), 4)} of tag",
               f"Effective discount = {pc(k)}"], "Effective discount = 1 − (1 − d)·x/(x + y)",
              "Free packs and a cash discount compound; they do not add.", fmt=pc)
    # B2 · L3 — discount that leaves a given gain
    for u, p in [(50, 20), (40, 5), (60, 36), (30, 17)]:
        k = (1 - F(100 + p, 100 + u)) * 100
        X.mcq(M, 2, "L3", f"A furniture maker sets tags {u}% above cost. What discount on the tag still leaves a {p}% gain on cost?", k,
              [(u - p, "subtracted the gain from the markup"), (F(u - p) * 100 / (100 + p), "measured the gap on the selling price"),
               (F(100 + p, 100 + u) * 100, "gave the share of the tag that is paid")],
              [f"Cost 100 ⇒ tag {100 + u}, required price {100 + p}", f"Discount = {u - p}/{100 + u} × 100 = {pc(k)}"],
              "d = (u − p)/(100 + u) × 100", "The discount is a share of the tag, not of the cost.", fmt=pc)
    # B2 · L2 — one big discount vs two smaller ones
    for L, a, b, c in [(5000, 30, 20, 10), (12000, 25, 15, 10), (8400, 20, 10, 10), (6000, 40, 30, 10)]:
        k = F(L * b * c, 10000)
        X.mcq(M, 2, "L2", f"A television is tagged {R(L)}. Store P gives a flat {a}% off; store Q gives {b}% off and then {c}% off "
              f"the reduced price. How much more does a buyer pay at store Q?", k,
              [(0, "assumed the two offers are equal"), (F(L * b * c, 100), "forgot to divide the product term by 100 again"),
               (F(L * a, 100), "gave the discount at store P")],
              [f"P: {R(L)} × {n(1 - F(a, 100))} = {rs(L * (1 - F(a, 100)))}", f"Q: {R(L)} × {n(1 - F(b, 100))} × {n(1 - F(c, 100))} = {rs(L * (1 - F(b, 100)) * (1 - F(c, 100)))}",
               f"Difference = {rs(k)} (= {R(L)} × {b} × {c}/10000)"], "Two discounts b and c are worth b + c − bc/100",
              "Splitting a discount always costs the buyer the product term.", fmt=lambda v: rs(v) if v else "Nothing — both cost the same")
    # B3 · L3 — free items, discount and target gain → markup (TITA ×2)
    for i, (d, x, y, p) in enumerate([(10, 8, 1, 20), (20, 4, 1, 12), (25, 9, 1, 8), (10, 5, 1, 5)]):
        fac = F(x + y) * f1(p) / ((1 - F(d, 100)) * x)
        k = (fac - 1) * 100
        stem = (f"A wholesaler gives {d}% off the tag and also hands over {y} unit free with every {x} units paid for, yet "
                f"still clears a {p}% gain on cost. By what percentage is the tag above cost?")
        steps = [f"For {x + y} units: revenue = {x} × tag × {n(1 - F(d, 100))}; cost = {x + y} × C",
                 f"{x} × {n(1 - F(d, 100))} × tag = {x + y} × {n(f1(p))} × C", f"tag/C = {n(fac, 4)} ⇒ markup = {pc(k)}"]
        frm, trap = "Tag/C = (x + y)(1 + p%)/[x(1 − d%)]", "Count cost on every unit handed over, revenue only on units paid for."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the percentage.)", k, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, k, [(d + p + F(y * 100, x), "added the three percentages"),
                                        ((f1(p) / (1 - F(d, 100)) - 1) * 100, "ignored the free units"),
                                        ((F(x + y, x) * f1(p) - 1) * 100, "ignored the discount")], steps, frm, trap, fmt=pc)
    # B3 · L3 — largest discount that keeps a minimum gain
    for Mp, C, p in [(2400, 1600, 20), (1800, 1200, 5), (4500, 3200, 8), (9600, 6000, 36)]:
        k = (1 - F(C) * f1(p) / Mp) * 100
        X.mcq(M, 3, "L3", f"A bicycle costs a dealer {R(C)} and is tagged {R(Mp)}. The dealer will not accept less than a {p}% gain "
              f"on cost. What is the largest discount on the tag the dealer can offer?", k,
              [(F(Mp - C, Mp) * 100 - p, "subtracted the gain from the margin on the tag"),
               (F(Mp - C, C) * 100 - p, "subtracted the gain from the markup on cost"),
               (F(Mp - C * f1(p), C) * 100, "measured the discount on the cost"),
               (F(Mp - C, Mp) * 100, "gave the whole margin on the tag, leaving no gain")],
              [f"Lowest price = {R(C)} × {n(f1(p))} = {rs(C * f1(p))}", f"Discount = ({R(Mp)} − {rs(C * f1(p))})/{R(Mp)} × 100 = {pc(k)}"],
              "Max discount = (MP − CP(1 + p%))/MP × 100", "The discount is measured on the tag price.", fmt=pc)


# ════════════════════════ Combined transactions and overall gain ════════════════════════
def ct():
    M = CT
    for g, l in [(20, 10), (30, 10), (12, 18), (15, 15)]:
        k = F(g - l, 2)
        X.mcq(M, 1, "L1", f"Two lamps each cost a shop the same amount. One is sold {g}% above cost and the other {l}% below cost. "
              f"What is the overall result?", k,
              [(g - l, "added the two results without averaging"), (F(g + l, 2), "averaged without signs"),
               (g - l - F(g * l, 100), "treated them as successive changes"), (-l, "reported only the loss"),
               (g, "reported only the gain")],
              [f"Costs equal ⇒ overall = ({g} − {l})/2 = {pc(abs(k))}" + (" gain" if k > 0 else (" loss" if k < 0 else ""))],
              "Equal costs ⇒ overall % = average of the signed rates", "Average the rates only when the costs are equal.", fmt=gl)
    for A, g, Bv, l in [(12000, 15, 8000, 10), (6000, 10, 9000, 20), (25000, 8, 15000, 12), (4800, 25, 7200, 5)]:
        k = F(A * g - Bv * l, 100)
        X.mcq(M, 1, "L1", f"{nm()} buys two phones for {R(A)} and {R(Bv)}. The first is resold {g}% above its cost and the second "
              f"{l}% below its cost. What is the net result in rupees?", k,
              [(F(Bv * g - A * l, 100), "applied each rate to the other phone"), (F((A + Bv) * (g - l), 100), "applied the net rate to the total"),
               (F(A * g + Bv * l, 100), "added the loss to the gain"), (F(A * g, 100), "left out the loss on the second phone")],
              [f"Gain on first = {g}% of {R(A)} = {rs(A * g / 100)}", f"Loss on second = {l}% of {R(Bv)} = {rs(Bv * l / 100)}",
               f"Net = {rs(abs(k))} {'gain' if k > 0 else 'loss'}"], "Net = Σ(rate × own cost)",
              "Each rate applies only to its own cost.",
              fmt=lambda v: f"Gain of {rs(v)}" if v > 0 else (f"Loss of {rs(-v)}" if v < 0 else "Neither gain nor loss"))
    for g in [10, 20, 25, 15]:
        k = F(g * g, 100)
        X.mcq(M, 1, "L2", f"Two second-hand bikes are sold for the same price. One fetches {g}% more than it cost and the other {g}% "
              f"less than it cost. What is the overall result?", -k,
              [(0, "assumed the gain and loss cancel"), (-F(2 * g * g, 100), "doubled the loss term"),
               (k, "got the direction wrong"), (-F(g, 10), "took a tenth of the rate")],
              [f"Same selling price, ±{g}% ⇒ overall loss = {g}²/100 = {pc(k)}"], "Same SP, +x% and −x% ⇒ loss of x²/100 %",
              "The losing bike cost more, so the loss outweighs the gain.", fmt=gl)
    for x, g1, G in [(40, 10, 16), (40, -6, 12), (60, 15, 18), (75, 12, 15)]:
        k = (F(G) - F(x, 100) * g1) / (1 - F(x, 100))
        w = f"{g1}% above cost" if g1 > 0 else f"{abs(g1)}% below cost"
        X.mcq(M, 1, "L2", f"A trader sells {x}% of a lot of rice at {w}. At what percentage above cost must the rest be sold to "
              f"make {G}% on the whole lot?", k,
              [(2 * F(G) - g1, "assumed the two parts are equal"), (F(G) - g1, "subtracted the first rate from the target"),
               (F(G) - F(x, 100) * g1, "did not divide by the remaining share")],
              [f"{x}% × {g1} + {100 - x}% × r = {G}", f"r = ({G} − {n(F(x, 100) * g1)})/{n(1 - F(x, 100))} = {pc(k)}"],
              "Overall % = weighted average of part rates", "Weight each rate by the share of the lot it covers.", fmt=pc)
    # B2 · L3 — alligation on rates
    for N, g1, g2, G in [(600, 6, 21, 11), (840, -5, 15, 10), (450, 8, 26, 14), (1200, 12, 30, 18)]:
        k = F(N) * (G - g1) / (g2 - g1)
        X.mcq(M, 2, "L3", f"A wholesaler sells {N} kg of pulses, part at {pc(g1) if g1 > 0 else pc(-g1) + ' below cost'}"
              f"{' above cost' if g1 > 0 else ''} and the rest at {g2}% above cost, making {G}% on the whole. How many kg went at "
              f"{g2}%?", k,
              [(N - k, "gave the quantity at the other rate"), (F(N) * G / (g1 + g2) if g1 + g2 else N / 2, "divided the target by the sum of the rates"),
               (F(N, 2), "assumed equal quantities")],
              [f"Alligation: ({G} − {g1}) : ({g2} − {G}) = {G - g1} : {g2 - G}", f"Quantity at {g2}% = {N} × {G - g1}/{g2 - g1} = {n(k)} kg"],
              "Share at rate₂ = (G − r₁)/(r₂ − r₁)", "The share of the higher rate grows as the target moves towards it.", fmt=n, unit=" kg")
    # B2 · L3 — cost split from overall result
    for T, g, l, o in [(36000, 25, 15, 9), (48000, 12, 8, 4), (90000, 30, 6, 18), (24000, 18, 12, -2)]:
        x = F(T) * (o + l) / (g + l)
        X.mcq(M, 2, "L3", f"{nm()} spends {R(T)} on a refrigerator and a washing machine. The refrigerator is resold {g}% above cost "
              f"and the washing machine {l}% below cost; overall the deal is {pc(abs(o))} {'up' if o > 0 else 'down'}. What did the "
              f"refrigerator cost?", x,
              [c for c in [(T - x, "gave the washing machine's cost"), (F(T) * o / g, "ignored the loss on the washing machine"),
                           (F(T) * (o + l) / g, "left the loss rate out of the denominator"), (F(T, 2), "assumed equal costs"),
                           (F(T) * l / (g + l), "used the loss rate's share of the rate gap")] if 0 < c[0] < T],
              [f"{g}% x − {l}%({inr(T)} − x) = {o}% × {inr(T)}", f"x = {inr(T)} × ({o} + {l})/({g} + {l}) = {rs(x)}"],
              "x = T(o + l)/(g + l)", "Treat the loss as a negative rate.", fmt=rs)
    # B2 · L2 — same selling price, different rates
    for g, l in [(50, 25), (60, 20), (20, 10), (25, 20)]:
        c1, c2 = 1 / f1(g), 1 / (1 - F(l, 100))
        k = (2 / (c1 + c2) - 1) * 100
        X.mcq(M, 2, "L2", f"Two paintings are sold for the same amount: one at {g}% above its cost, the other at {l}% below its cost. "
              f"What is the overall result on the pair?", k,
              [(F(g - l, 2), "averaged the two rates"), (g - l, "subtracted the rates"), (-F(g * l, 100), "used the equal-rate shortcut")],
              [f"Take SP = 1 each ⇒ costs = 1/{n(f1(g))} and 1/{n(1 - F(l, 100))}", f"Total cost = {n(c1 + c2, 4)}; total SP = 2",
               f"Result = 2/{n(c1 + c2, 4)} − 1 = {gl(k)}"], "Same SP ⇒ weight each rate by its cost",
              "Equal selling prices mean unequal costs; the plain average is wrong.", fmt=gl)
    # B2 · L2 — two lots at different prices, sold together
    for n1, p1, n2, p2, s in [(30, 40, 20, 65, 58), (40, 25, 60, 30, 35), (15, 120, 25, 96, 126), (60, 18, 40, 23, 21)]:
        avg = F(n1 * p1 + n2 * p2, n1 + n2)
        k = (F(s) / avg - 1) * 100
        X.mcq(M, 2, "L2", f"A florist buys {n1} bunches at {R(p1)} each and {n2} bunches at {R(p2)} each, then sells all of them at "
              f"{R(s)} a bunch. What is the overall result?", k,
              [((F(s) / F(p1 + p2, 2) - 1) * 100, "used the simple average of the two prices"), ((1 - avg / s) * 100, "measured on the selling price"),
               ((F(s) / min(p1, p2) - 1) * 100, "compared with the cheaper lot only"),
               ((F(s) / max(p1, p2) - 1) * 100, "compared with the dearer lot only")],
              [f"Cost = {n1} × {p1} + {n2} × {p2} = {inr(n1 * p1 + n2 * p2)}", f"Average cost = {rs(avg)} a bunch",
               f"Result = ({s} − {n(avg)})/{n(avg)} × 100 = {gl(k)}"], "Weighted average cost first",
              "Weight each price by the number of bunches.", fmt=gl)
    # B3 · L3 — second item's rate from the overall result (TITA ×2 as loss %)
    for i, (g, o) in enumerate([(50, 0), (60, 20), (20, -4), (50, 20)]):
        c2 = 2 / f1(o) - 1 / f1(g)
        r_ = (1 / c2 - 1) * 100
        stem = (f"Two jackets are sold for the same price. The first brings {g}% over its cost, and the two together "
                f"{'break even' if o == 0 else (f'show a {o}% gain' if o > 0 else f'show a {-o}% loss')}. ")
        steps = [f"Take each SP = 1 ⇒ total cost = 2/{n(f1(o))} = {n(2 / f1(o), 4)}", f"Cost of first = 1/{n(f1(g))} = {n(1 / f1(g), 4)}",
                 f"Cost of second = {n(c2, 4)} ⇒ its result = 1/{n(c2, 4)} − 1 = {gl(r_)}"]
        frm, trap = "Same SP: total cost = 2/(1 + o%)", "Work with costs; rates on equal selling prices do not average."
        if i < 2:
            X.tita(M, 3, "L3", stem + "What percentage loss is made on the second jacket?", -r_, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem + "What is the result on the second jacket?", r_,
                  [(2 * F(o) - g, "averaged the rates"), (F(o) - g, "subtracted the first rate from the overall"),
                   (-(2 * F(o) - g), "averaged and flipped the sign")], steps, frm, trap, fmt=gl)
    # B3 · L3 — three parts of a stock
    for f1_, r1, f2_, r2, r3 in [(F(1, 3), -9, F(1, 4), 12, 18), (F(1, 2), -10, F(1, 5), 25, 20), (F(2, 5), 15, F(1, 3), -6, 30),
                                 (F(1, 4), -20, F(1, 2), 10, 8)]:
        f3_ = 1 - f1_ - f2_
        k = f1_ * r1 + f2_ * r2 + f3_ * r3
        X.mcq(M, 3, "L3", f"A dealer sells {fr(f1_)} of a stock of steel rods at {abs(r1)}% {'below' if r1 < 0 else 'above'} cost, "
              f"{fr(f2_)} at {abs(r2)}% {'below' if r2 < 0 else 'above'} cost and the rest at {r3}% above cost. What is the result on "
              f"the whole stock?", k,
              [(F(r1 + r2 + r3, 3), "took the simple average of the three rates"), (r1 + r2 + r3, "added the three rates"),
               (f1_ * r1 + f2_ * r2 + (1 - f1_) * r3, "used the wrong share for the rest")],
              [f"Rest = 1 − {fr(f1_)} − {fr(f2_)} = {fr(f3_)}", f"Overall = {fr(f1_)}({r1}) + {fr(f2_)}({r2}) + {fr(f3_)}({r3}) = {pc(k)}"],
              "Overall % = Σ(share × rate)", "Weight by the share of stock, keeping signs.", fmt=gl)


# ════════════════════════ Equal profit and loss conditions ════════════════════════
def eq():
    M = EQ
    for w in [950, 800, 960, 875]:
        k = F((1000 - w) * 100, w)
        X.mcq(M, 1, "L1", f"A grocer charges the cost price but uses a {w} g weight in place of a 1 kg weight. What is the grocer's "
              f"gain per cent?", k,
              [(F(1000 - w, 10), "divided the shortfall by 1000 g"), (F((1000 - w) * 100, 1000 + w), "divided by the sum of the weights"),
               (F(1000 - w), "reported the grams held back")],
              [f"Gives {w} g, is paid for 1000 g", f"Gain = {1000 - w}/{w} × 100 = {pc(k)}"], "Gain% = (true − false)/false × 100",
              "The gain is on what is actually handed over.", fmt=pc)
    for A, Bv, item in [(1260, 940, "a chair"), (725, 595, "a kettle"), (3450, 2750, "a cupboard"), (88, 64, "a mug")]:
        c = F(A + Bv, 2)
        X.mcq(M, 1, "L1", f"Selling {item} for {R(A)} gives the same rupee gain as the rupee loss suffered when it sells for {R(Bv)}. "
              f"What did it cost?", c, [(A - Bv, "gave the gap between the prices"), (F(A - Bv, 2), "gave the gain itself"),
                                      (F(A + Bv, 2) + F(A - Bv, 2), "added the gain to the cost")],
              [f"{R(A)} − C = C − {R(Bv)}", f"C = ({inr(A)} + {inr(Bv)})/2 = {rs(c)}"], "Equal gain and loss ⇒ C = (SP₁ + SP₂)/2",
              "The cost sits exactly midway between the two prices.", fmt=rs)
    for A, Bv, p in [(1920, 1280, 25), (575, 425, 12), (8640, 6560, 5), (3330, 2670, 30)]:
        c = F(A + Bv, 2)
        k = c * f1(p)
        X.mcq(M, 1, "L2", f"The gain per cent when an oven is sold for {R(A)} equals the loss per cent when it is sold for {R(Bv)}. "
              f"Which selling price would give the seller a {p}% gain?", k,
              [(c, "stopped at the cost"), (F(A) * f1(p), f"applied {p}% to the higher price"), (F(Bv) * f1(p), f"applied {p}% to the lower price"),
               (c * (1 - F(p, 100)), f"took {p}% off the cost instead of adding it")],
              [f"Equal % on the same cost ⇒ C = ({inr(A)} + {inr(Bv)})/2 = {rs(c)}", f"SP = {rs(c)} × {n(f1(p))} = {rs(k)}"],
              "Equal % gain and % loss on one cost ⇒ C = (SP₁ + SP₂)/2", "Both percentages share the same base, so the amounts are equal too.",
              fmt=rs)
    for g1, g2, D, kind_ in [(8, 14, 420, "gain"), (12, 6, 540, "mixed"), (15, 10, 1250, "mixed"), (4, 10, 270, "gain")]:
        if kind_ == "gain":
            c = F(D) * 100 / (g2 - g1)
            stem = (f"Selling a printer at a {g1}% gain brings in {R(D)} less than selling it at a {g2}% gain. What did the "
                    f"printer cost?")
            steps = [f"Gap = ({g2} − {g1})% of cost = {R(D)}", f"Cost = {R(D)} × 100/{g2 - g1} = {rs(c)}"]
            wr = [(F(D) * 100 / g2, f"divided by {g2}% only"), (F(D) * 100 / (g1 + g2), "added the two rates"),
                  (F(D) * 100 / (g2 - g1) * f1(g2), f"gave the price at {g2}%")]
        else:
            c = F(D) * 100 / (g1 + g2)
            stem = (f"Selling a sewing machine at a {g1}% gain brings in {R(D)} more than selling it at a {g2}% loss. What did it cost?")
            steps = [f"Gap = ({g1} + {g2})% of cost = {R(D)}", f"Cost = {R(D)} × 100/{g1 + g2} = {rs(c)}"]
            wr = [(F(D) * 100 / (g1 - g2), "subtracted the loss rate from the gain rate"), (F(D) * 100 / g1, "used only the gain rate"),
                  (F(D) * 100 / (g1 + g2) * f1(g1), "gave the selling price at the gain")]
        X.mcq(M, 1, "L2", stem, c, wr, steps, "Gap in rupees = gap in rates × cost/100",
              "A gain and a loss lie on opposite sides of cost, so their rates add.", fmt=rs)
    # B2 · L2 — short weight plus markup
    for w, m in [(800, 10), (960, 20), (875, 5), (750, -4)]:
        k = (f1(m) * F(1000, w) - 1) * 100
        X.mcq(M, 2, "L2", f"A spice seller prices goods {abs(m)}% {'above' if m > 0 else 'below'} cost but weighs out only {w} g for "
              f"every kilogram billed. What is the true gain per cent?", k,
              [(m + F(1000 - w, 10), "added the markup to the shortfall measured on 1 kg"),
               (m + F((1000 - w) * 100, w), "added the markup to the weight gain instead of multiplying"),
               ((F(1000, w) - 1) * 100, "ignored the markup"), (m, "ignored the weight cheat")],
              [f"Paid {n(f1(m))} × cost of 1000 g for {w} g", f"Factor = {n(f1(m))} × 1000/{w} = {n(f1(m) * F(1000, w), 4)}", f"Gain = {pc(k)}"],
              "Gain factor = (1 + m%) × true/false weight", "The weight cheat multiplies; it does not add.", fmt=pc)
    # B2 · L3 — cheating while buying and selling
    for b, s in [(10, 10), (5, 16), (8, 10), (4, 20)]:
        k = (f1(b) / (1 - F(s, 100)) - 1) * 100
        X.mcq(M, 2, "L3", f"A cloth merchant takes {b}% more cloth than paid for from suppliers and hands {s}% less than billed to "
              f"customers, charging cost price both ways. What is the gain per cent?", k,
              [c for c in [(b + s, "added the two cheats"), ((f1(b) * f1(s) - 1) * 100, "treated both cheats as rises"),
                           ((f1(b) * (1 - F(s, 100)) - 1) * 100, "multiplied by the shortfall instead of dividing"),
                           (F(s * 100, 100 - s), "counted only the selling cheat")] if c[0] > 0],
              [f"For cost of 100 units the merchant gets {100 + b}", f"Each sale of {100 - s} is billed as 100 ⇒ revenue = {100 + b} × 100/{100 - s}",
               f"Gain = {pc(k)}"], "Gain factor = (1 + b%)/(1 − s%)", "Short-selling shrinks the denominator, so it divides.", fmt=pc)
    # B2 · L3 — loss on price, short weight
    for l, w in [(10, 800), (4, 800), (5, 950), (20, 750)]:
        k = ((1 - F(l, 100)) * F(1000, w) - 1) * 100
        X.mcq(M, 2, "L3", f"A tea dealer announces a {l}% loss sale but hands over only {w} g for each kilogram billed. What is the "
              f"dealer's real result?", k,
              [(F(1000 - w, 10) - l, "subtracted the loss from the weight cheat in tenths"), (-l, "believed the announced loss"),
               ((1 - F(l, 100)) * F(w, 1000) * 100 - 100, "inverted the weight ratio"),
               ((F(1000, w) - 1) * 100, "ignored the price cut")],
              [f"Factor = {n(1 - F(l, 100))} × 1000/{w} = {n((1 - F(l, 100)) * F(1000, w), 4)}", f"Result = {gl(k)}"],
              "Real factor = (1 − l%) × true/false weight", "Combine as factors, not as percentages.", fmt=gl)
    # B2 · L2 — water in milk
    for c, wv, mv, s in [(40, 1, 4, 40), (50, 1, 9, 54), (60, 1, 5, 55), (48, 1, 7, 42)]:
        k = (F(s * (wv + mv), mv * c) - 1) * 100
        X.mcq(M, 2, "L2", f"A dairy buys milk at {R(c)} a litre, adds {wv} litre of water to every {mv} litres of milk and sells the "
              f"mixture at {R(s)} a litre. What is the result?", k,
              [(F(s - c) * 100 / c, "ignored the water"), (F(wv * 100, mv + wv) + F(s - c) * 100 / c, "added the water share to the price gap"),
               ((F(s * mv, (wv + mv) * c) - 1) * 100, "inverted the volumes"),
               (F(wv * 100, mv), "gave the water as a share of the milk")],
              [f"Cost of {wv + mv} L sold = {mv} × {c} = {mv * c}", f"Revenue = {wv + mv} × {s} = {(wv + mv) * s}",
               f"Result = {gl(k)}"], "Compare the cost of the milk with the revenue on the whole mixture",
              "Water is free, so it adds revenue without adding cost.", fmt=gl)
    # B3 · L3 — markup, discount and short weight (TITA ×2)
    for i, (m, d, w) in enumerate([(25, 20, 800), (50, 20, 750), (20, 10, 960), (10, 10, 990)]):
        fac = f1(m) * (1 - F(d, 100)) * F(1000, w)
        k = (fac - 1) * 100
        stem = (f"A shop tags goods {m}% above cost, allows {d}% off the tag and weighs {w} g for every kilogram. What is its gain "
                f"or loss per cent?")
        steps = [f"Price factor = {n(f1(m))} × {n(1 - F(d, 100))} = {n(f1(m) * (1 - F(d, 100)))}",
                 f"Weight factor = 1000/{w} = {n(F(1000, w), 4)}", f"Gain = {n(fac, 4)} − 1 = {pc(k)}"]
        frm, trap = "Gain factor = (1 + m%)(1 − d%) × true/false weight", "All three effects multiply."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the percentage.)", k, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, k, [(m - d + F(1000 - w, 10), "added and subtracted the three effects"),
                                        ((f1(m) * (1 - F(d, 100)) - 1) * 100, "ignored the weight"),
                                        ((f1(m) * F(1000, w) - 1) * 100, "ignored the discount")], steps, frm, trap,
                  fmt=gl)
    # B3 · L3 — tag of x items = cost of y items, then a discount
    for x, y, d in [(10, 14, 10), (12, 15, 12), (8, 12, 20), (20, 25, 20)]:
        k = (F(y, x) * (1 - F(d, 100)) - 1) * 100
        X.mcq(M, 3, "L3", f"The tag price of {x} lanterns equals the cost of {y} lanterns. If the seller allows {d}% off the tag, "
              f"what is the result?", k,
              [((F(y, x) - 1) * 100 - d, "subtracted the discount from the markup"), ((F(y, x) - 1) * 100, "ignored the discount"),
               ((F(x, y) * (1 - F(d, 100)) - 1) * 100, "inverted the counts")],
              [f"Tag/Cost = {y}/{x} = {n(F(y, x))}", f"Factor = {n(F(y, x))} × {n(1 - F(d, 100))} = {n(F(y, x) * (1 - F(d, 100)))}",
               f"Result = {gl(k)}"], "Factor = (y/x)(1 − d%)", "Find the markup from the counts, then apply the discount.", fmt=gl)


# ════════════════════════ Simple and compound interest ════════════════════════
def si():
    M = SI
    for P, r_, t in [(8000, 6, 3), (12500, 8, 2), (25000, F(15, 2), 4), (6400, 9, 5)]:
        k = F(P) * r_ * t / 100
        X.mcq(M, 1, "L1", f"{nm()} lends {R(P)} to a friend at {pc(r_)} a year simple interest for {t} years. How much interest is "
              f"due?", k, [(P + k, "gave the amount, not the interest"), (F(P) * ((1 + F(r_) / 100) ** t - 1), "compounded the interest"),
                           (F(P) * r_ / 100, "charged one year only")],
              [f"SI = P × r × t/100 = {inr(P)} × {n(r_)} × {t}/100 = {rs(k)}"], "SI = Prt/100", "Simple interest does not compound.", fmt=rs)
    for A, r_, t in [(9920, 8, 3), (15750, 10, 5), (6960, 4, 4), (22400, 12, 5)]:
        P = F(A) / (1 + F(r_ * t, 100))
        X.mcq(M, 1, "L1", f"A deposit grows to {R(A)} in {t} years at {r_}% a year simple interest. What was deposited?", P,
              [(F(A) * (1 - F(r_ * t, 100)), "took the interest off the final amount"), (F(A) / (1 + F(r_, 100)) ** t, "undid compound growth"),
               (A - F(A) * r_ * t / 100 / t, "took off one year's interest on the amount")],
              [f"A = P(1 + rt/100) = P × {n(1 + F(r_ * t, 100))}", f"P = {R(A)}/{n(1 + F(r_ * t, 100))} = {rs(P)}"],
              "P = A/(1 + rt/100)", "Interest was earned on P, not on A.", fmt=rs)
    for P, r_ in [(10000, 10), (16000, 5), (62500, 4), (8000, 15)]:
        k = F(P) * ((1 + F(r_, 100)) ** 2 - 1)
        X.mcq(M, 1, "L2", f"What is the compound interest on {R(P)} for 2 years at {r_}% a year, compounded yearly?", k,
              [(F(P * r_ * 2, 100), "used simple interest"), (F(P) * (1 + F(r_, 100)) ** 2, "gave the amount"),
               (F(P * r_, 100), "took one year only")],
              [f"A = {inr(P)} × ({n(f1(r_))})² = {rs(F(P) * f1(r_) ** 2)}", f"CI = {rs(F(P) * f1(r_) ** 2)} − {R(P)} = {rs(k)}"],
              "CI = P[(1 + r%)ⁿ − 1]", "Year-2 interest is also earned on year-1 interest.", fmt=rs)
    for kf, t in [(2, 8), (3, 20), (F(8, 5), 5), (F(7, 4), 5)]:
        r_ = (F(kf) - 1) * 100 / t
        X.mcq(M, 1, "L2", f"At simple interest, a sum becomes {fr(kf) if F(kf).denominator > 1 else kf} times itself in {t} years. "
              f"What is the yearly rate?", r_,
              [(F(kf) * 100 / t, "used the multiple instead of the gain"), (F(100, t), "assumed the sum doubled"),
               (F(kf) - 1, "did not convert to a percentage"),
               ((F(kf) - 1) * 100 / (t * F(kf)), "measured the interest on the final amount")],
              [f"Interest = ({fr(kf)} − 1)P = {fr(F(kf) - 1)}P over {t} years", f"Rate = {fr(F(kf) - 1)} × 100/{t} = {pc(r_)}"],
              "r = (k − 1) × 100/t", "Only the growth beyond the principal is interest.", fmt=pc)
    # B2 · L2 — CI − SI over two years
    for D, r_ in [(48, 4), (72, 6), (125, 5), (196, 7)]:
        P = F(D * 10000, r_ * r_)
        X.mcq(M, 2, "L2", f"For two years at {r_}% a year, compound interest (yearly) on a sum beats simple interest by {R(D)}. "
              f"What is the sum?", P,
              [(F(D * 100, r_), "divided by r instead of r²"), (F(D * 10000, r_), "squared only the 100"),
               (F(D * 10000, 2 * r_ * r_), "halved the difference first")],
              [f"CI − SI (2 yrs) = P × (r/100)²", f"P = {D} × 10000/{r_ * r_} = {rs(P)}"], "CI − SI = P(r/100)² for 2 years",
              "The gap is the interest on the first year's interest.", fmt=rs)
    # B2 · L3 — half-yearly compounding
    for P, r_ in [(40000, 10), (20000, 8), (160000, 5), (50000, 12)]:
        k = F(P) * (1 + F(r_, 200)) ** 2
        X.mcq(M, 2, "L3", f"A bank pays {r_}% a year on fixed deposits, compounded every six months. What does {R(P)} grow to in one "
              f"year?", k,
              [(F(P) * f1(r_), "compounded once a year"), (F(P) * (1 + F(r_, 400)) ** 4, "compounded quarterly"),
               (F(P) * (1 + F(r_, 200)), "took one half-year only")],
              [f"Half-yearly rate = {n(F(r_, 2))}%, 2 periods", f"A = {inr(P)} × ({n(1 + F(r_, 200), 4)})² = {rs(k)}"],
              "A = P(1 + r/200)²ⁿ for half-yearly compounding", "Halve the rate and double the periods.", fmt=rs)
    # B2 · L3 — splitting a sum across two rates
    for T, r1, r2, t, I in [(30000, 8, 12, 1, 3240), (50000, 6, 10, 2, 7400), (24000, 5, 9, 3, 5400), (80000, 7, 11, 1, 7600)]:
        x = (F(I, t) - F(T * r2, 100)) / F(r1 - r2, 100)
        assert 0 < x < T
        X.mcq(M, 2, "L3", f"{nm()} splits {R(T)} between two schemes paying {r1}% and {r2}% a year simple interest. After {t} "
              f"year{'s' if t > 1 else ''} the total interest is {R(I)}. How much went into the {r1}% scheme?", x,
              [c for c in [(T - x, f"gave the {r2}% part"), ((F(I) - F(T * r2, 100)) / F(r1 - r2, 100), "ignored the number of years"),
                           (F(T, 2), "assumed an equal split"), (F(T * r1, r1 + r2), "split the sum in the ratio of the rates")]
               if 0 < c[0] < T],
              [f"Yearly interest = {R(I)}/{t} = {rs(F(I, t))}", f"{r1}% x + {r2}%({inr(T)} − x) = {n(F(I, t))}",
               f"x = {rs(x)}"], "Mix the two rates to the average rate", "Convert total interest to one year first.", fmt=rs)
    # B2 · L2 — principal from two amounts
    for A1, t1, A2, t2 in [(8880, 3, 9600, 5), (14280, 2, 16200, 5), (6500, 4, 7250, 7), (23040, 3, 25920, 6)]:
        yr = F(A2 - A1, t2 - t1)
        P = A1 - yr * t1
        X.mcq(M, 2, "L2", f"At simple interest a sum amounts to {R(A1)} after {t1} years and to {R(A2)} after {t2} years. What is "
              f"the sum?", P,
              [(A1 - yr, "removed only one year's interest"), (F(A2 - A1), "gave the interest between the two dates"),
               (A2 - yr * t1, f"removed {t1} years' interest from the later amount"),
               (A1 - yr * t2, f"removed {t2} years' interest from the earlier amount")],
              [f"Interest for {t2 - t1} years = {R(A2 - A1)} ⇒ {rs(yr)} a year", f"P = {R(A1)} − {t1} × {rs(yr)} = {rs(P)}"],
              "Yearly SI = (A₂ − A₁)/(t₂ − t₁); P = A₁ − t₁ × yearly SI", "Simple interest is the same every year.", fmt=rs)
    # B3 · L3 — rate and principal from successive compound amounts (TITA ×2)
    for i, (A2, A3, P, ask) in enumerate([(24200, 26620, 20000, "rate"), (17280, 20736, 12000, "rate"),
                                          (11025, F(46305, 4), 10000, "sum"), (28090, F(148877, 5), 25000, "sum")]):
        r_ = (F(A3) / A2 - 1) * 100
        assert F(P) * f1(r_) ** 2 == A2
        stem = (f"With interest compounded yearly, a deposit stands at {rs(A2)} after 2 years and {rs(A3)} after 3 years. ")
        steps = [f"Rate = {rs(A3)}/{rs(A2)} − 1 = {pc(r_)}", f"Sum = {rs(A2)} ÷ ({n(f1(r_))})² = {rs(P)}"]
        frm, trap = "A₃/A₂ = 1 + r%; P = A₂/(1 + r%)²", "The year-3 interest is earned on A₂, not on the principal."
        if i < 2:
            X.tita(M, 3, "L3", stem + "What is the yearly rate of interest (in %)?", r_, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem + "What was deposited?", P,
                  [(F(A2) / f1(r_), "undid only one year"), (F(A2) - 2 * (F(A3) - A2), "took off two years of the year-3 interest"),
                   (F(A2) * (1 - F(r_, 100)) ** 2, "took r% off twice")], steps, frm, trap, fmt=rs)
    # B3 · L3 — CI − SI over three years
    for P, r_ in [(10000, 10), (8000, 5), (40000, 20), (25000, 4)]:
        k = F(P) * ((1 + F(r_, 100)) ** 3 - 1) - F(P * r_ * 3, 100)
        X.mcq(M, 3, "L3", f"On {R(P)} at {r_}% a year for 3 years, by how much does yearly-compounded interest exceed simple interest?", k,
              [(F(P * r_ * r_, 10000), "used the 2-year gap formula"), (3 * F(P * r_ * r_, 10000), "tripled the 2-year gap"),
               (F(P) * ((1 + F(r_, 100)) ** 3 - 1), "gave the compound interest itself")],
              [f"Gap = P(r/100)²(3 + r/100)", f"= {inr(P)} × {n(F(r_, 100) ** 2, 4)} × {n(3 + F(r_, 100))} = {rs(k)}"],
              "CI − SI (3 yrs) = P(r/100)²(3 + r/100)", "Three years give three 'interest on interest' pieces plus a second-order term.",
              fmt=rs)


for fn in (cp, dm, ct, eq, si):
    fn()
X.finish()
