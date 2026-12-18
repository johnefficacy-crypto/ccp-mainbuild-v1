"""QRE-QA-REF-RAT builder (QA-REF-1): Ratio and Proportion — 7 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every stem, figure and
distractor here is original. Each distractor carries the error that produces it.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("RAT")
nm = Names(11)

AG = "qa-ages-present-past-and-future-0a8b95a2"
AV = "qa-averages-simple-and-weighted-1f479970"
MD = "qa-median-and-mode-9fcb6443"
MX = "qa-mixtures-and-alligation-921971ac"
PS = "qa-partnership-and-profit-sharing-055fa70d"
PD = "qa-proportional-division-of-quantities-14622c51"
SR = "qa-simple-and-compound-ratio-ae9a2833"

YR, KG, L_ = " years", " kg", " litres"


def rs(v):
    v = float(v)
    return R(v, 2) if abs(v - round(v)) > 1e-9 else R(v)


def rt(*xs):
    """Ratio in lowest whole terms: rt(F(3,2), 2) -> '3 : 4'."""
    xs = [F(x) for x in xs]
    lc = math.lcm(*[x.denominator for x in xs])
    ints = [int(x * lc) for x in xs]
    g = math.gcd(*ints)
    return " : ".join(str(i // g) for i in ints)


def times(k):
    k = F(k)
    return {2: "twice", 3: "three times", 4: "four times"}.get(k, f"{fr(k) if k.denominator > 2 else n(k)} times")


def yrs(v):
    return n(v) + (" year" if v == 1 else " years")


def nf(x):
    """Exact text: decimal when it terminates within 2 places, else a fraction."""
    x = F(x)
    return n(x) if (x * 100).denominator == 1 else fr(x)


def ordn(k):
    return f"{k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


def pos(cands):
    return [c for c in cands if not isinstance(c[0], str) and c[0] > 0 or isinstance(c[0], str)]


# ════════════════════════ Ages ════════════════════════
def ag():
    M = AG
    for a, b, S in [(4, 5, 54), (3, 7, 60), (5, 8, 78), (2, 9, 66)]:
        x, y = F(S * a, a + b), F(S * b, a + b)
        p, q = nm(2)
        X.mcq(M, 1, "L1", f"The ages of {p} and {q} are in the ratio {a} : {b} and add up to {S} years. How old is {q}?", y,
              [(x, f"gave {p}'s age"), (F(S, 2), "split the total equally"), (y - x, "gave the gap between the ages"),
               (F(S * b, a), "divided by the first term instead of the sum of terms")],
              [f"One part = {S}/({a} + {b}) = {n(F(S, a + b))} years", f"{q} = {b} × {n(F(S, a + b))} = {n(y)} years"],
              "Share = total × term/(sum of terms)", "Divide by the sum of the ratio terms, not by one term.", fmt=yrs)
    for Fa, S, m in [(40, 12, 2), (45, 15, 2), (50, 14, 3), (56, 16, 3)]:
        t = F(Fa - m * S, m - 1)
        p = nm()
        X.mcq(M, 1, "L1", f"{p} is {Fa} and {p}'s son is {S}. In how many years will {p} be {times(m)} as old as the son?", t,
              [(F(Fa - m * S, m), "let only the son grow older"), (Fa + t, "gave the father's age at that time"),
               (S + t, "gave the son's age at that time"), (Fa - m * S, f"did not divide by ({m} − 1)")],
              [f"{Fa} + t = {m}({S} + t)", f"t = ({Fa} − {m * S})/({m} − 1) = {n(t)}"], "Both ages rise by the same t",
              "The father ages too, so the gap is shared over (m − 1).", fmt=yrs)
    for a, b, t, c, d in [(3, 5, 10, 5, 7), (4, 7, 6, 5, 8), (2, 3, 8, 3, 4), (5, 9, 4, 3, 5)]:
        x = F(t * (c - d), d * a - c * b)
        assert (a * x + t) * d == (b * x + t) * c
        p, q = nm(2)
        X.mcq(M, 1, "L2", f"The present ages of {p} and {q} are in the ratio {a} : {b}. In {t} years the ratio will be {c} : {d}. "
              f"What is {p}'s present age?", a * x,
              [(b * x, f"gave {q}'s age"), (a * x + t, f"gave {p}'s age {t} years on"), (a * t, "used the gap in years as one ratio part"),
               (x, "stopped at one ratio part"), (b * x + t, f"gave {q}'s age {t} years on"), ((a + b) * x, "gave the sum of the ages")],
              [f"Ages {a}x and {b}x", f"({a}x + {t})/({b}x + {t}) = {c}/{d} ⇒ x = {n(x)}", f"{p} = {a} × {n(x)} = {n(a * x)} years"],
              "Cross-multiply the future ratio and solve for x", "Add the years to both ages before comparing.", fmt=yrs)
    for N, A, Bv in [(5, 26, 25), (4, 34, 36), (6, 25, 24), (4, 27, 28)]:
        y = F(N * A - (N - 1) * Bv, N)
        X.mcq(M, 1, "L2", f"A family of {N} has a mean age of {A} years. When its youngest member was born, the average age of "
              f"the other {N - 1} was {Bv} years. How old is the youngest member now?", y,
              [(N * A - (N - 1) * Bv, "forgot that the others have aged too"), (F(N * A - (N - 1) * Bv, N - 1), "divided by the older members only"),
               (F(N * A - (N - 1) * Bv, N + 1), "divided by one more than the family size")],
              [f"Total now = {N} × {A} = {N * A}", f"Others then = {N - 1} × {Bv} = {(N - 1) * Bv}; since then all {N} have aged y years "
               f"(the youngest from 0)", f"{N * A} = {(N - 1) * Bv} + {N}y ⇒ y = {n(y)}"],
              "Present total = past total + (number of people × years passed)", "Every member ages, including the newborn.",
              fmt=yrs)
    # B2 · L2
    for a, b, t, p_, q_ in [(3, 4, 10, 1, 2), (5, 6, 6, 3, 4), (7, 9, 8, 5, 7), (4, 5, 9, 1, 2)]:
        x = F(t * (q_ - p_), q_ * a - p_ * b)
        assert (a * x - t) * q_ == (b * x - t) * p_
        S = (a + b) * x
        p, q = nm(2)
        X.mcq(M, 2, "L2", f"{t} years ago the ages of {p} and {q} were in the ratio {p_} : {q_}. Their present ages are in the "
              f"ratio {a} : {b}. What is the sum of their present ages?", S,
              [(S - 2 * t, "gave the sum as it was then"), (S + 2 * t, "added the years instead of subtracting"),
               ((a + b) * t, "used the years as one ratio part"), ((b - a) * x, "gave the gap between the ages")],
              [f"Ages {a}x and {b}x", f"({a}x − {t})/({b}x − {t}) = {p_}/{q_} ⇒ x = {n(x)}", f"Sum = {a + b}x = {n(S)} years"],
              "Cross-multiply the past ratio and solve for x", "Subtract the years from both ages.", fmt=yrs)
    for S, k, m, t in [(50, 5, 4, 4), (66, 6, 5, 3), (72, 4, 3, 6), (56, 8, 3, 2)]:
        x = F(S + k * (m - 1), m + 1)
        X.mcq(M, 2, "L2", f"A father and son are {S} years old together. {k} years ago the father was {times(m)} as old as the son. "
              f"How old will the son be {t} years from now?", x + t,
              [(x, "gave the son's present age"), (x - k, f"gave the son's age {k} years ago"),
               (F(S, m + 1) + t, f"ignored the shift to {k} years ago"), (S - x + t, "gave the father's age")],
              [f"Son x, father {S} − x", f"{S} − x − {k} = {m}(x − {k}) ⇒ {m + 1}x = {S + k * (m - 1)} ⇒ x = {n(x)}",
               f"In {t} years: {n(x + t)}"], "Write both past ages from one unknown",
              "Answer for the date asked, not the present.", fmt=yrs)
    # B2 · L3
    for N, t in [(8, 4), (10, 3), (6, 5), (12, 2)]:
        X.mcq(M, 2, "L3", f"The average age of a {N}-member committee is the same today as it was {t} years ago, because one member "
              f"was replaced by a younger person. How much younger is the new member than the one replaced?", N * t,
              [(t, "gave only the years passed"), ((N - 1) * t, "aged only the members who stayed"), (N + t, "added members and years"),
               (2 * N * t, "counted the ageing twice")],
              [f"In {t} years the committee's total age would rise by {N} × {t} = {N * t}",
               "The average did not change, so the swap removed exactly that much", f"Gap = {N * t} years"],
              "Unchanged average ⇒ swap gap = n × years", "The whole committee's ageing is cancelled by one swap.",
              fmt=yrs)
    for a, b, c, t, S in [(2, 3, 4, 5, 57), (3, 5, 7, 4, 63), (4, 5, 6, 6, 57), (5, 6, 9, 3, 51)]:
        x = F(S + 3 * t, a + b + c)
        assert a * x > t
        p, q, r = nm(3)
        X.mcq(M, 2, "L3", f"The present ages of {p}, {q} and {r} are in the ratio {a} : {b} : {c}. {t} years ago their ages added up "
              f"to {S}. How old is {q} now?", b * x,
              [(F(S * b, a + b + c), "ignored the years"), (F((S + t) * b, a + b + c), "added the years once, not for each person"),
               (b * x - t, f"gave {q}'s age {t} years ago"), (c * x, f"gave {r}'s age")],
              [f"Present total = {S} + 3 × {t} = {S + 3 * t}", f"One part = {S + 3 * t}/{a + b + c} = {n(x)}",
               f"{q} = {b} × {n(x)} = {n(b * x)}"], "Past total + (people × years) = present total",
              "Three people each gained the years.", fmt=yrs)
    # B3 · L3 (TITA ×2)
    for i, (x_, y_) in enumerate([(10, 46), (16, 52), (8, 38), (14, 59)]):
        d = F(y_ - x_, 3)
        Bn, An = x_ + d, x_ + 2 * d
        p, q = nm(2)
        stem = (f"When {p} was as old as {q} is now, {q} was {x_}. When {q} reaches {p}'s present age, {p} will be {y_}. "
                f"How old is {p} now?")
        steps = [f"Let the gap be d: {q} now = {x_} + d, {p} now = {x_} + 2d", f"{p} later = {x_} + 3d = {y_} ⇒ d = {n(d)}",
                 f"{p} now = {n(An)}"]
        frm, trap = "Each jump back or forward is the same age gap d", "Both people move through time together; the gap never changes."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the age in years.)", An, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, An, [(F(x_ + y_, 2), "averaged the two ages given"), (Bn, f"gave {q}'s age"),
                                         (y_ - x_, "gave the three gaps combined"), (2 * d, "gave twice the gap")],
                  steps, frm, trap, fmt=yrs)
    for A_, k, B_ in [(25, 8, 24), (27, 10, 26), (24, 6, 21), (30, 12, 30)]:
        c = 3 * B_ - 2 * (A_ + k)
        assert 0 < c <= k
        p, q = nm(2)
        X.mcq(M, 3, "L3", f"When {p} and {q} married {k} years ago, their average age was {A_}. Today the average age of the two of "
              f"them and their child is {B_}. How old is the child?", c,
              pos([(3 * B_ - 2 * A_, "forgot that the couple have aged"), (3 * B_ - 2 * A_ - k, "aged the couple by the years only once"),
                   (k, "assumed the child was born at the wedding"), (B_ - A_ + k, "worked with the averages alone")]),
              [f"Couple's total now = 2 × ({A_} + {k}) = {2 * (A_ + k)}", f"Family total now = 3 × {B_} = {3 * B_}",
               f"Child = {3 * B_} − {2 * (A_ + k)} = {c}"], "Bring each total to the same date before subtracting",
              "Each spouse gained the years since the wedding.", fmt=yrs)


# ════════════════════════ Averages ════════════════════════
def av():
    M = AV
    for xs in [(42, 57, 38, 63, 50), (118, 96, 134, 105, 122), (23, 31, 19, 28, 34), (640, 712, 598, 655, 705)]:
        s = sum(xs)
        X.mcq(M, 1, "L1", f"{nm()}'s stall sold {', '.join(map(str, xs[:-1]))} and {xs[-1]} cups of tea on five days. What was the "
              f"average daily sale?", F(s, 5),
              [(F(s, 4), "divided by one fewer than the count"), (xs[2], "took the middle entry as listed"),
               (F(max(xs) + min(xs), 2), "averaged only the highest and lowest"), (sorted(xs)[2], "gave the median instead")],
              [f"Total = {s}", f"Average = {s}/5 = {n(F(s, 5))}"], "Average = sum/count", "Use every value, then divide by how many there are.",
              fmt=n, unit=" cups")
    for N, A, Bv in [(10, 24, 23), (8, 35, 36), (12, 15, 14), (6, 42, 40)]:
        k = N * A - (N - 1) * Bv
        X.mcq(M, 1, "L1", f"The average of {N} numbers is {A}. When one of them is removed, the average of the rest is {Bv}. Which "
              f"number was removed?", k,
              pos([(abs(N * (A - Bv)), "multiplied the change by the count"), (A + (A - Bv), "added the change only once"),
                   (N * Bv - (N - 1) * A, "subtracted the totals the wrong way round"), (A, "gave the old average")]),
              [f"Old total = {N} × {A} = {N * A}", f"New total = {N - 1} × {Bv} = {(N - 1) * Bv}", f"Removed = {k}"],
              "Removed value = old total − new total", "Work with totals; averages cannot be subtracted directly.", fmt=n)
    for n1, a1, n2, a2 in [(30, 62, 20, 72), (25, 48, 35, 60), (18, 40, 12, 55), (45, 70, 15, 50)]:
        k = F(n1 * a1 + n2 * a2, n1 + n2)
        X.mcq(M, 1, "L2", f"One section has {n1} students with an average score of {a1}; another has {n2} students averaging {a2}. "
              f"What is the average score of all {n1 + n2} students?", k,
              [(F(a1 + a2, 2), "averaged the two averages"), (F(n2 * a1 + n1 * a2, n1 + n2), "attached each average to the other section"),
               (a1 if n1 > n2 else a2, "took the larger section's average"), (a2 if n1 > n2 else a1, "took the smaller section's average")],
              [f"Total = {n1} × {a1} + {n2} × {a2} = {n1 * a1 + n2 * a2}", f"Average = {n1 * a1 + n2 * a2}/{n1 + n2} = {n(k)}"],
              "Combined average = Σ(n × avg)/Σn", "Weight each average by its group size.", fmt=n)
    for N, d, x in [(10, 3, 45), (12, F(3, 2), 36), (6, 4, 28), (15, 2, 50)]:
        k = x + N * d
        X.mcq(M, 1, "L2", f"A member weighing {x} kg leaves a group of {N} and a newcomer takes the place; the group's mean weight "
              f"goes up by {n(d)} kg. What does the newcomer weigh?", k,
              [(x + d, "added the rise only once"), (x - N * d, "subtracted the total rise"), (N * d, "gave only the total rise"),
               (x + (N - 1) * d, "spread the rise over the others only")],
              [f"Total rises by {N} × {n(d)} = {n(N * d)} kg", f"Newcomer = {x} + {n(N * d)} = {n(k)} kg"],
              "New member = old member + n × rise", "The whole group's rise comes from one swap.", fmt=n, unit=KG)
    # B2 · L2
    for N, avg, kind in [(7, 39, "odd"), (9, 52, "even"), (5, 81, "odd"), (11, 70, "even")]:
        h = (N - 1) // 2
        X.mcq(M, 2, "L2", f"The average of {N} consecutive {kind} numbers is {avg}. What is the largest of them?", avg + 2 * h,
              [(avg + h, "stepped by 1 instead of 2"), (avg + 2 * (N - 1), "counted every step from the middle"),
               (avg - 2 * h, "gave the smallest"), (avg + N, "added the count")],
              [f"The average is the middle ({ordn(h + 1)}) number", f"Largest = {avg} + {h} × 2 = {avg + 2 * h}"],
              "Equally spaced ⇒ average = middle term", "Consecutive odd or even numbers are 2 apart.", fmt=n)
    for N, s, d in [(16, 87, 3), (20, 96, 2), (11, 75, 4), (24, 110, 3)]:
        new = s - N * d
        X.mcq(M, 2, "L2", f"After {N} innings a batter has a certain average. A score of {s} in the next innings raises it by {d}. "
              f"What is the new average?", new,
              [(new - d, "gave the old average"), (F(s, N + 1), "spread the new score over all innings"),
               (s - (N - 1) * d, "counted one innings too few"), (new + d, "added the rise twice")],
              [f"Old average a: {N}a + {s} = {N + 1}(a + {d})", f"a = {s} − {N + 1} × {d} = {new - d}", f"New average = {new}"],
              "New average = score − n × rise", "The new score lifts all n earlier innings as well as itself.", fmt=n)
    # B2 · L3
    for a, b, c, N in [(68, 80, 75, 36), (52, 61, 55, 45), (40, 48, 45, 40), (72, 60, 67, 60)]:
        g = N * F(c - a, b - a)
        X.mcq(M, 2, "L3", f"In a class of {N}, the boys average {a} marks and the girls {b}. The class average is {c}. How many girls "
              f"are there?", g,
              [(N - g, "gave the number of boys"), (F(N, 2), "assumed equal numbers"), (abs(b - a), "gave the gap between the two averages"),
               (abs(c - a), "gave the girls' alligation term as the count")],
              [f"Alligation: girls : boys = ({c} − {a}) : ({b} − {c}) = {rt(abs(c - a), abs(b - c))}", f"Girls = {N} × {fr(F(c - a, b - a))} = {n(g)}"],
              "Share of group 2 = (overall − avg₁)/(avg₂ − avg₁)", "The group whose average is nearer the overall is the larger one.", fmt=n)
    for s1, s2, s3 in [(12, 20, 30), (15, 20, 60), (24, 40, 60), (20, 25, 100)]:
        k = 3 / (F(1, s1) + F(1, s2) + F(1, s3))
        X.mcq(M, 2, "L3", f"A courier covers three equal stretches of a route at {s1}, {s2} and {s3} km/h. Find the courier's average "
              f"speed over the whole route.", k,
              [(F(s1 + s2 + s3, 3), "averaged the speeds"), (s2, "took the middle speed"), (F(2 * s1 * s3, s1 + s3), "used the two-speed formula on the outer legs"),
               (F(s1 + s3, 2), "averaged the slowest and fastest")],
              [f"Take each stretch = {math.lcm(s1, s2, s3)} km", f"Time = {math.lcm(s1, s2, s3) // s1} + {math.lcm(s1, s2, s3) // s2} + "
               f"{math.lcm(s1, s2, s3) // s3} h", f"Average = {3 * math.lcm(s1, s2, s3)}/{n(3 * math.lcm(s1, s2, s3) / k)} = {n(k)} km/h"],
              "Equal distances ⇒ average speed = harmonic mean", "Slow stretches take longer, so they weigh more.", fmt=n, unit=" km/h")
    # B3 · L3 (TITA ×2)
    for i, (N, A, k, a1, a2) in enumerate([(25, 18, 12, 14, 17), (21, 30, 10, 28, 31), (17, 45, 8, 42, 46), (31, 20, 15, 18, 19)]):
        assert N == 2 * k + 1
        mid = N * A - k * a1 - k * a2
        stem = (f"A set of {N} results has a mean of {A}. The first {k} have a mean of {a1} and the last {k} a mean of {a2}. "
                f"Find the {ordn(k + 1)} result.")
        steps = [f"Total = {N} × {A} = {N * A}", f"First {k} = {k * a1}; last {k} = {k * a2}", f"{ordn(k + 1)} = {N * A} − {k * a1} − {k * a2} = {mid}"]
        frm, trap = "Middle value = total − both group totals", "Convert every average to a total first."
        if i < 2:
            X.tita(M, 3, "L3", stem, mid, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, mid, [(3 * A - a1 - a2, "treated each average as a single result"), (F(a1 + a2, 2), "averaged the two group averages"),
                                          (mid - A, "also subtracted the overall average")], steps, frm, trap, fmt=n)
    for n_, A, Bv, C in [(40, 62, 50, 60), (36, 55, 75, 60), (45, 70, 40, 65), (24, 48, 78, 54)]:
        k = n_ * F(A - C, C - Bv)
        X.mcq(M, 3, "L3", f"A batch of {n_} trainees averages {A} on a test. Some new trainees, who average {Bv}, join, and the average "
              f"of the enlarged batch becomes {C}. How many joined?", k,
              [(n_ * abs(F(C - Bv, A - C)), "inverted the alligation ratio"), (n_ * abs(F(A - C, A - Bv)), "divided by the gap between the two averages"),
               (abs(A - C), "gave only the change in average"), (abs(C - Bv), "gave the newcomers' gap from the new average")],
              [f"{n_}({A} − {C}) = k({C} − {Bv})" if A > C else f"{n_}({C} − {A}) = k({Bv} − {C})", f"k = {n_} × {abs(A - C)}/{abs(C - Bv)} = {n(k)}"],
              "Gains above the average balance losses below it", "Each side's gap from the new average is multiplied by its own count.", fmt=n)


# ════════════════════════ Median and mode ════════════════════════
def md():
    M = MD
    for xs in [(14, 9, 21, 17, 11, 25, 16), (48, 52, 39, 61, 44, 57, 50), (7, 13, 5, 11, 9, 15, 6), (83, 76, 91, 68, 79, 88, 72)]:
        s = sorted(xs)
        X.mcq(M, 1, "L1", f"Seven students scored {', '.join(map(str, xs[:-1]))} and {xs[-1]} in a quiz. What is the median score?", s[3],
              [(xs[3], "took the middle entry without sorting"), (F(sum(xs), 7), "gave the mean"), (F(s[0] + s[-1], 2), "averaged the smallest and largest"),
               (s[2], "counted to the third value"), (s[4], "counted to the fifth value")],
              [f"Sorted: {', '.join(map(str, s))}", f"Median = 4th value = {s[3]}"], "Odd n ⇒ median = ((n + 1)/2)th value in order",
              "Sort before picking the middle.", fmt=n)
    for ctx, xs in [("Shoe sizes sold in one morning", (4, 7, 5, 7, 9, 4, 7, 6, 8)), ("Goals per match in nine games", (2, 1, 2, 4, 1, 2, 0, 3, 2)),
                    ("Books borrowed by nine members", (3, 8, 8, 5, 3, 8, 6, 2, 9)), ("Daily orders at a kiosk over nine days", (21, 25, 23, 25, 22, 21, 25, 24, 20))]:
        from collections import Counter as _C
        cnt = _C(xs).most_common()
        mode, second = cnt[0][0], cnt[1][0]
        assert cnt[0][1] > cnt[1][1]
        s = sorted(xs)
        X.mcq(M, 1, "L1", f"{ctx} were: {', '.join(map(str, xs))}. What is the mode?", mode,
              [(F(sum(xs), 9), "gave the mean"), (s[4], "gave the median"), (max(xs), "gave the largest value"), (second, "picked a value that repeats less often"),
               (cnt[0][1], "gave how many times the mode occurs")],
              [f"Counts: {', '.join(f'{v}×{c}' for v, c in sorted(cnt))}", f"Most frequent = {mode}"], "Mode = most frequent value",
              "Count repetitions; size and position do not matter.", fmt=n)
    for xs in [(34, 27, 45, 31, 39, 52, 29, 41), (115, 98, 124, 107, 132, 101, 119, 110), (6, 14, 9, 11, 4, 13, 8, 10), (62, 75, 58, 81, 69, 73, 66, 70)]:
        s = sorted(xs)
        k = F(s[3] + s[4], 2)
        X.mcq(M, 1, "L2", f"The waiting times (minutes) of eight patients were {', '.join(map(str, xs))}. What is the median waiting time?", k,
              [(s[3], "took the 4th value alone"), (s[4], "took the 5th value alone"), (F(xs[3] + xs[4], 2), "averaged the middle two entries without sorting"),
               (F(sum(xs), 8), "gave the mean")],
              [f"Sorted: {', '.join(map(str, s))}", f"Median = ({s[3]} + {s[4]})/2 = {n(k)}"], "Even n ⇒ median = mean of the two middle values",
              "With an even count there is no single middle value.", fmt=n, unit=" min")
    for ctx, xs, fs in [("Marks out of 10 scored by a class", (2, 4, 6, 8, 10), (2, 3, 5, 9, 11)),
                        ("Rainfall (mm) recorded on 34 days", (10, 20, 30, 40, 50), (9, 12, 6, 4, 3)),
                        ("Children per household in a survey", (0, 1, 2, 3, 4), (5, 9, 8, 4, 1)),
                        ("Ages of players in a youth squad", (15, 16, 17, 18, 19), (3, 5, 6, 8, 10))]:
        N = sum(fs)
        flat = [x for x, f in zip(xs, fs) for _ in range(f)]
        med = F(flat[(N - 1) // 2] + flat[N // 2], 2)
        mode = xs[fs.index(max(fs))]
        mean = F(sum(flat), N)
        X.mcq(M, 1, "L2", f"{ctx}: " + ", ".join(f"{x} ({f})" for x, f in zip(xs, fs)) + ". Figures in brackets are frequencies. "
              f"What is the median?", med,
              [(mode, "gave the mode"), (xs[2], "took the middle value of the table"), (mean, "gave the mean"), (max(fs), "gave a frequency instead of a value")],
              [f"n = {N}; median = " + (f"{(N + 1) // 2}th value" if N % 2 else f"mean of the {N // 2}th and {N // 2 + 1}th values"),
               "Cumulative frequencies: " + ", ".join(str(sum(fs[:j + 1])) for j in range(len(fs))), f"Median = {n(med)}"],
              "Locate the middle position with cumulative frequencies", "The middle of the table is not the middle of the data.", fmt=n)
    # B2 · L2
    for N, A, Mdn, d in [(9, 40, 38, 27), (11, 52, 50, 33), (7, 25, 24, 14), (15, 60, 57, 45)]:
        nm_ = A + F(d, N)
        X.mcq(M, 2, "L2", f"{N} readings have a mean of {A} and a median of {Mdn}. The largest reading turns out to be {d} too low and "
              f"is corrected upward. What are the new mean and median?", f"Mean {n(nm_)}, median {Mdn}",
              [(f"Mean {n(nm_)}, median {n(Mdn + F(d, N))}", "shifted the median as well"), (f"Mean {A + d}, median {Mdn}", "added the full correction to the mean"),
               (f"Mean {A}, median {Mdn}", "assumed nothing changes"), (f"Mean {n(nm_)}, median {Mdn + d}", "moved the median by the full correction")],
              [f"Total rises by {d} ⇒ mean = {A} + {d}/{N} = {n(nm_)}", "The largest value stays largest, so the middle value is unchanged"],
              "Mean uses every value; median uses only the middle position", "Changing an extreme value does not move the median.")
    for xs_, xv, m in [((12, 15, 18, 15, 21, 12), 17, 16), ((24, 30, 26, 30, 22, 27), 28, 27), ((5, 10, 6, 10), 13, 10), ((40, 45, 40, 46, 50), 41, 43)]:
        N = len(xs_) + 3
        assert sum(xs_) + 3 * xv == N * m
        shown = list(xs_)
        for j, at in enumerate((1, 3, 5)):
            shown.insert(min(at + j, len(shown)), "x")
        from collections import Counter as _C
        rep = _C(xs_).most_common(1)[0][0]
        X.mcq(M, 2, "L2", f"In the data {', '.join(map(str, shown))}, the mean is {m}. What is the mode?", xv,
              [(m, "gave the mean"), (N * m - sum(xs_), "forgot to divide by the three x's"), (F(N * m - sum(xs_), N), "divided by all the values"),
               (rep, "took the value repeated among the known numbers")],
              [f"Total = {N} × {m} = {N * m}; known values add to {sum(xs_)}", f"3x = {N * m - sum(xs_)} ⇒ x = {xv}",
               f"x appears three times, more than any other value ⇒ mode = {xv}"],
              "Find x from the total, then count frequencies", "The unknown appears three times, so it can outnumber the others.", fmt=n)
    # B2 · L3
    for ctx, xs, fs in [("Members per household in a survey of 40 homes", (1, 2, 3, 4, 5), (4, 9, 7, 12, 8)),
                        ("Defects per batch across 40 batches", (0, 1, 2, 3, 4), (6, 10, 4, 12, 8)),
                        ("Scores (out of 50) of 40 applicants", (10, 20, 30, 40, 50), (7, 8, 5, 14, 6)),
                        ("Hours of practice logged by 50 players", (2, 4, 6, 8, 10), (10, 9, 6, 15, 10))]:
        N = sum(fs)
        flat = [x for x, f in zip(xs, fs) for _ in range(f)]
        lo, hi = flat[N // 2 - 1], flat[N // 2]
        assert lo != hi
        med = F(lo + hi, 2)
        X.mcq(M, 2, "L3", f"{ctx}: " + ", ".join(f"{x} ({f})" for x, f in zip(xs, fs)) + ". Figures in brackets are frequencies. "
              f"What is the median?", med,
              [(lo, "took only the lower middle value"), (hi, "took only the upper middle value"), (xs[fs.index(max(fs))], "gave the mode"),
               (F(sum(flat), N), "gave the mean"), (xs[2], "took the middle value of the table")],
              ["Cumulative frequencies: " + ", ".join(str(sum(fs[:j + 1])) for j in range(len(fs))),
               f"{N // 2}th value = {lo}, {N // 2 + 1}th value = {hi}", f"Median = ({lo} + {hi})/2 = {n(med)}"],
              "Even n ⇒ average the (n/2)th and (n/2 + 1)th values", "Here the two middle positions fall in different classes.", fmt=n)
    for N, mean, med in [(5, 10, 9), (5, 12, 10), (7, 15, 12), (5, 20, 16)]:
        h = (N - 1) // 2
        key = N * mean - h * (h + 1) // 2 - med - sum(med + j for j in range(1, h))
        rep = N * mean - h - h * med
        X.mcq(M, 2, "L3", f"{N} different positive whole numbers have a mean of {mean} and a median of {med}. What is the largest value "
              f"the biggest of them can take?", key,
              [(N * mean - med, "subtracted only the median"), (rep, "allowed repeated values"),
               (key + h * (h + 1) // 2, "forgot the numbers below the median"), (N * mean, "gave the total")],
              [f"Total = {N} × {mean} = {N * mean}", f"Keep the rest as small as possible: {', '.join(str(j) for j in range(1, h + 1))}, {med}"
               + "".join(f", {med + j}" for j in range(1, h)), f"Largest = {key}"],
              "Maximise one value by minimising all the others", "Distinct values cannot repeat the median or each other.", fmt=n)
    # B3 · L3 (TITA ×2)
    for i, (m, d, o, r) in enumerate([(18, 20, 23, 15), (24, 25, 30, 18), (15, 16, 19, 12), (30, 32, 36, 20)]):
        a = o - r
        b = 5 * m - d - 2 * o - a
        assert a < b < d < o
        stem = (f"Five whole numbers have a mean of {m}, a median of {d} and a single mode of {o}; their range is {r}. What is the "
                f"second-smallest number?")
        steps = [f"Mode {o} > median ⇒ the two largest are both {o}", f"Smallest = {o} − {r} = {a}",
                 f"Second-smallest = {5 * m} − {d} − {2 * o} − {a} = {b}"]
        frm, trap = "Pin the values the conditions fix, then use the total", "A mode above the median must fill the top two places."
        if i < 2:
            X.tita(M, 3, "L3", stem, b, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, b, [(a, "gave the smallest"), (5 * m - d - 2 * o, "forgot the smallest number"),
                                        (5 * m - d - o - a, "counted the mode only once"), (m, "gave the mean")], steps, frm, trap, fmt=n)
    for mean, med in [(42, 39), (55, 58), (36, 40), (64, 60)]:
        mode = 3 * med - 2 * mean
        X.mcq(M, 3, "L3", f"For a moderately skewed distribution the mean is {mean} and the median is {med}. Using the empirical "
              f"relation between them, what is the mode?", mode,
              [(3 * mean - 2 * med, "swapped mean and median in the formula"), (2 * med - mean, "used 2 × median − mean"),
               (F(mean + med, 2), "averaged the mean and median"), (2 * mean - med, "used 2 × mean − median")],
              [f"Mode = 3 × median − 2 × mean", f"= 3 × {med} − 2 × {mean} = {mode}"], "Mode ≈ 3 Median − 2 Mean",
              "The median sits between the mean and the mode, nearer the mean.", fmt=n)


# ════════════════════════ Mixtures and alligation ════════════════════════
def mx():
    M = MX
    for q1, p1, q2, p2 in [(20, 42, 30, 52), (15, 120, 10, 145), (8, 60, 12, 75), (25, 36, 15, 44)]:
        k = F(q1 * p1 + q2 * p2, q1 + q2)
        X.mcq(M, 1, "L1", f"A grocer mixes {q1} kg of rice at {R(p1)}/kg with {q2} kg at {R(p2)}/kg. What does the mixture cost per kg?", k,
              [(F(p1 + p2, 2), "averaged the two prices"), (F(q2 * p1 + q1 * p2, q1 + q2), "weighted each price by the other quantity"),
               (max(p1, p2), "priced it at the dearer grade"), (min(p1, p2), "priced it at the cheaper grade")],
              [f"Cost = {q1} × {p1} + {q2} × {p2} = {inr(q1 * p1 + q2 * p2)}", f"Per kg = {inr(q1 * p1 + q2 * p2)}/{q1 + q2} = {rs(k)}"],
              "Mean price = total cost/total quantity", "Weight each price by its quantity.", fmt=rs)
    for p1, p2, mm in [(30, 45, 40), (24, 36, 27), (60, 90, 72), (16, 30, 21)]:
        X.mcq(M, 1, "L1", f"In what ratio must tea at {R(p1)}/kg be mixed with tea at {R(p2)}/kg so that the blend costs {R(mm)}/kg? "
              f"(cheaper : dearer)", rt(p2 - mm, mm - p1),
              [(rt(mm - p1, p2 - mm), "inverted the alligation"), (rt(p1, p2), "compared the prices themselves"), (rt(mm - p1, p2 - p1), "used the full price gap"),
               (rt(p2 - mm, p2 - p1), "used the full price gap for the cheaper side")],
              [f"Cheaper : dearer = ({p2} − {mm}) : ({mm} − {p1}) = {rt(p2 - mm, mm - p1)}"], "Alligation: (d − m) : (m − c)",
              "Each grade's share is the other grade's distance from the mean.")
    for V, a, b, c, d in [(60, 5, 1, 5, 3), (45, 7, 2, 7, 5), (72, 5, 3, 5, 4), (90, 7, 3, 3, 2)]:
        milk, water = F(V * a, a + b), F(V * b, a + b)
        need = milk * F(d, c)
        X.mcq(M, 1, "L2", f"A {V}-litre mix has milk to water as {a} : {b}. What quantity of water should be poured in so that the "
              f"proportion becomes {c} : {d}?", need - water,
              pos([(need, "gave the total water needed"), (V * F(d, c + d) - water, "applied the new water share to the old volume"),
                   (V * F(d, c) - water, "treated the whole volume as milk"), (need - water + F(V, a + b), "added one extra ratio part")]),
              [f"Milk = {n(milk)} L, water = {n(water)} L", f"Water needed = {n(milk)} × {d}/{c} = {n(need)} L", f"Add {n(need)} − {n(water)} = {n(need - water)} L"],
              "Hold the milk fixed; scale the water to the new ratio", "Only water is added, so the milk quantity does not change.",
              fmt=n, unit=L_)
    for V, x, k in [(40, 4, 2), (80, 8, 3), (50, 10, 2), (60, 12, 2)]:
        left = V * (1 - F(x, V)) ** k
        X.mcq(M, 1, "L2", f"A can holds {V} litres of pure milk. {x} litres are taken out and replaced with water; this is done "
              f"{ {2: 'twice', 3: 'three times'}[k] } in all. How much milk is left?", left,
              [(V - k * x, "took out pure milk every time"), (V * (1 - F(x, V)) ** (k - 1), "stopped one round short"), (V - left, "gave the water"),
               (V * (1 - F(k * x, V)), "removed the whole draw at once")],
              [f"Each round keeps {n(1 - F(x, V))} of the milk", f"Milk = {V} × ({n(1 - F(x, V))})^{k} = {n(left)} L"],
              "Milk left = V(1 − x/V)ⁿ", "After the first round each draw removes mixture, not pure milk.", fmt=n, unit=L_)
    # B2 · L2
    for a, b, c, d in [(3, 1, 5, 3), (2, 3, 4, 1), (5, 2, 3, 4), (7, 5, 1, 2)]:
        milk = F(a, a + b) + F(c, c + d)
        water = 2 - milk
        X.mcq(M, 2, "L2", f"Vessel P has milk to water as {a} : {b}; vessel Q has it as {c} : {d}. Equal volumes from "
              f"the two are poured together. What is the milk : water ratio of the blend?", rt(milk, water),
              [(rt(a + c, b + d), "added the ratio terms"), (rt(water, milk), "swapped milk and water"), (rt(a * c, b * d), "multiplied the ratio terms"),
               (rt(a, b), "kept vessel P's ratio"), (rt(c, d), "kept vessel Q's ratio")],
              [f"Milk = {fr(F(a, a + b))} + {fr(F(c, c + d))} = {fr(milk)}", f"Water = 2 − {fr(milk)} = {fr(water)}", f"Ratio = {rt(milk, water)}"],
              "Convert each ratio to a fraction of its volume, then add", "Ratio terms of different totals cannot be added directly.")
    for lo, hi, V, t in [(30, 60, 20, 40), (10, 40, 15, 25), (20, 50, 24, 30), (25, 75, 12, 40)]:
        x = V * F(hi - t, t - lo)
        X.mcq(M, 2, "L2", f"How many litres of a {lo}% acid solution must be added to {V} litres of a {hi}% solution to get a {t}% "
              f"solution?", x,
              [(V * F(t - lo, hi - t), "inverted the alligation"), (V * F(hi - t, hi - lo), "divided by the full gap"), (V, "assumed equal volumes"),
               (V * F(t, hi), "scaled by the strengths"), (V * F(hi - t, t), "divided by the target instead of the gap"),
               (V + x, "gave the final volume")],
              [f"Weak : strong = ({hi} − {t}) : ({t} − {lo}) = {rt(hi - t, t - lo)}", f"Weak = {V} × {fr(F(hi - t, t - lo))} = {n(x)} L"],
              "Alligation on concentrations", "Pair each solution with the other's distance from the target.", fmt=n, unit=L_)
    # B2 · L3
    for V, a, b, x in [(50, 7, 3, 10), (60, 3, 1, 12), (40, 5, 3, 8), (80, 9, 7, 16)]:
        m0, w0 = F(V * a, a + b), F(V * b, a + b)
        keep = 1 - F(x, V)
        milk, water = m0 * keep, w0 * keep + x
        X.mcq(M, 2, "L3", f"A {V}-litre can has milk to water as {a} : {b}. {x} litres of the mixture are drawn off and "
              f"replaced with water. What is the new milk : water ratio?", rt(milk, water),
              [(rt(m0, w0 + x), "removed no milk with the draw"), (rt(m0 - x, w0 + x), "took the whole draw out of the milk"),
               (rt(milk, w0 * keep), "forgot to pour the water in"), (rt(water, milk), "swapped milk and water")],
              [f"Milk {n(m0)} → {n(milk)} L; water {n(w0)} → {n(w0 * keep)} + {x} = {n(water)} L", f"Ratio = {rt(milk, water)}"],
              "The draw removes both liquids in the current ratio", "Water is both removed and then added back.")
    for p1, p2, a, b, s in [(180, 280, 3, 2, 264), (120, 150, 2, 1, 143), (250, 325, 2, 3, 354), (400, 550, 1, 2, 575)]:
        cost = F(a * p1 + b * p2, a + b)
        k = (F(s) / cost - 1) * 100
        X.mcq(M, 2, "L3", f"Two teas costing {R(p1)} and {R(p2)} per kg are blended in the ratio {a} : {b}, and the blend is sold at "
              f"{R(s)} per kg. What is the gain per cent?", k,
              [((F(s) / F(p1 + p2, 2) - 1) * 100, "used the simple average of the prices"), ((F(s) / F(b * p1 + a * p2, a + b) - 1) * 100, "attached the ratio to the wrong prices"),
               ((1 - cost / s) * 100, "measured the gain on the selling price"), (F(s - cost), "gave the gain in rupees as a percentage")],
              [f"Cost/kg = ({a} × {p1} + {b} × {p2})/{a + b} = {rs(cost)}", f"Gain = ({s} − {n(cost)})/{n(cost)} × 100 = {pc(k)}"],
              "Weighted cost first, then gain on cost", "The blend's cost depends on the mixing ratio.", fmt=pc)
    # B3 · L3 (TITA ×2)
    for i, (q1, p1, q2, p2, t, p3) in enumerate([(30, 40, 20, 55, 45, 35), (40, 60, 10, 90, 62, 52), (25, 120, 15, 160, 130, 110), (12, 75, 18, 95, 84, 69)]):
        C0, Q0 = q1 * p1 + q2 * p2, q1 + q2
        x = F(C0 - t * Q0, t - p3)
        stem = (f"A trader has {q1} kg of rice at {R(p1)}/kg and {q2} kg at {R(p2)}/kg. How many kg of a third rice at {R(p3)}/kg "
                f"must be added so that the whole lot costs {R(t)}/kg?")
        steps = [f"Current cost {inr(C0)} for {Q0} kg", f"{inr(C0)} + {p3}x = {t}({Q0} + x) ⇒ {t - p3}x = {C0 - t * Q0}", f"x = {n(x)} kg"]
        frm, trap = "Total cost after = target × total quantity after", "Both the cost and the quantity grow when the third rice is added."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the quantity in kg.)", x, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, x, [(F(F(p1 + p2, 2) * Q0 - t * Q0, t - p3), "used the simple average of the first two prices"),
                                        (F(C0 - t * Q0, t), "divided by the target price instead of the gap"),
                                        (F(C0 - t * Q0, F(C0, Q0) - p3), "measured the third grade against the current average")],
                  steps, frm, trap, fmt=n, unit=KG)
    for V, x, th in [(100, 20, 60), (80, 16, 45), (60, 15, 50), (50, 5, 70)]:
        r_, k = 1 - F(x, V), 1
        while r_ ** k > F(th, 100):
            k += 1
        lin = math.ceil(F(100 - th) / (F(x, V) * 100))
        X.mcq(M, 3, "L3", f"A {V}-litre tank is full of pure juice. Each round, {x} litres are drawn off and replaced with water. After "
              f"how many rounds does the juice first fall to {th}% of the tank or less?", k,
              [(lin, "treated each round as removing a fixed amount of juice"), (k - 1, "stopped while the share was still above the limit"),
               (k + 1, "counted one extra round"), (k + 2, "counted two extra rounds")],
              [f"Juice share after n rounds = ({n(r_)})ⁿ"] + [f"n = {j}: {n(r_ ** j * 100)}%" for j in range(k - 1, k + 1)],
              "Share left = (1 − x/V)ⁿ; find the first n at or below the limit", "Later rounds remove less juice than earlier ones.",
              fmt=lambda v: str(int(v)), unit=" rounds")


# ════════════════════════ Partnership ════════════════════════
def ps():
    M = PS
    for a, b, P in [(24000, 36000, 15000), (45000, 30000, 20000), (18000, 42000, 9000), (50000, 70000, 36000)]:
        p, q = nm(2)
        X.mcq(M, 1, "L1", f"{p} and {q} invest {R(a)} and {R(b)} in a shop for the same period. Of a profit of {R(P)}, what is {p}'s "
              f"share?", P * F(a, a + b),
              [(P * F(b, a + b), f"gave {q}'s share"), (F(P, 2), "split the profit equally"), (P * F(a, b), "divided by the partner's capital instead of the total")],
              [f"Ratio = {rt(a, b)}", f"{p} = {inr(P)} × {fr(F(a, a + b))} = {rs(P * F(a, a + b))}"], "Equal periods ⇒ share ∝ capital",
              "Divide by the total capital, not one partner's.", fmt=rs)
    for a, t1, b, t2, P in [(30000, 12, 40000, 6, 26000), (20000, 8, 15000, 12, 34000), (60000, 12, 45000, 8, 27000), (25000, 10, 40000, 5, 18000)]:
        p, q = nm(2)
        k = P * F(b * t2, a * t1 + b * t2)
        X.mcq(M, 1, "L1", f"{p} puts {R(a)} into a firm for {t1} months and {q} puts {R(b)} in for {t2} months. The profit is {R(P)}. "
              f"What is {q}'s share?", k,
              [(P * F(b, a + b), "ignored the periods"), (P - k, f"gave {p}'s share"), (P * F(t2, t1 + t2), "used only the months")],
              [f"Ratio = {a} × {t1} : {b} × {t2} = {rt(a * t1, b * t2)}", f"{q} = {rs(k)}"], "Share ∝ capital × time",
              "Multiply each capital by its own period.", fmt=rs)
    for a, m, b, P in [(50000, 4, 60000, 27000), (36000, 3, 40000, 22000), (80000, 6, 120000, 49000), (45000, 4, 54000, 36000)]:
        p, q = nm(2)
        k = P * F(12 * a, 12 * a + (12 - m) * b)
        X.mcq(M, 1, "L2", f"{p} starts a firm with {R(a)}. {m} months later {q} joins with {R(b)}. At the end of the year the profit is "
              f"{R(P)}. What is {p}'s share?", k,
              [(P * F(a, a + b), "ignored when the partner joined"), (P * F(12 * a, 12 * a + m * b), "used the months before joining for the partner"),
               (P - k, f"gave {q}'s share"), (F(P, 2), "split the profit equally")],
              [f"Ratio = {a} × 12 : {b} × {12 - m} = {rt(12 * a, (12 - m) * b)}", f"{p} = {rs(k)}"], "Share ∝ capital × months invested",
              "The late partner's money works only for the months left.", fmt=rs)
    for a, b in [(24000, 36000), (27000, 36000), (20000, 48000), (35000, 60000)]:
        stay = F(12 * a, b)
        p, q = nm(2)
        X.mcq(M, 1, "L2", f"{p} starts a business with {R(a)}; {q} joins some months later with {R(b)}. At the year's end the profit is "
              f"shared equally. After how many months did {q} join?", 12 - stay,
              [(stay, f"gave the months {q} was in"), (12 * F(b - a, a), "compared the gap with the first capital"),
               (F(12 * (b - a), a + b), "used the total capital"), (12 * F(b - a, b) + 1, "counted from month 1 instead of month 0")],
              [f"{a} × 12 = {b} × (12 − m)", f"12 − m = {n(stay)} ⇒ m = {n(12 - stay)}"], "Equal profits ⇒ equal capital × time",
              "Solve for the months in, then subtract from 12.", fmt=n, unit=" months")
    # B2 · L2
    for a, k_, ch, b, P in [(40000, 4, -10000, 35000, 41000), (60000, 6, 20000, 63000, 47500), (50000, 3, -20000, 45000, 32000), (30000, 8, 15000, 40000, 45000)]:
        A_ = a * k_ + (a + ch) * (12 - k_)
        B_ = 12 * b
        p, q = nm(2)
        key = P * F(A_, A_ + B_)
        X.mcq(M, 2, "L2", f"{p} and {q} start a business with {R(a)} and {R(b)}. After {k_} months {p} {'withdraws' if ch < 0 else 'adds'} "
              f"{R(abs(ch))}. Of a year-end profit of {R(P)}, what is {p}'s share?", key,
              [(P * F(a, a + b), "ignored the change"), (P * F(a + ch, a + ch + b), "applied the change from the start"), (P - key, f"gave {q}'s share")],
              [f"{p}: {a} × {k_} + {a + ch} × {12 - k_} = {inr(A_)}", f"{q}: {b} × 12 = {inr(B_)}", f"{p} = {inr(P)} × {fr(F(A_, A_ + B_))} = {rs(key)}"],
              "Split the year where the capital changes", "Each slice of the year uses the capital in place then.", fmt=rs)
    for a, b, c_, P in [(30000, 20000, 10, 25000), (60000, 40000, 20, 30000), (45000, 30000, 12, 50000), (24000, 40000, 15, 32000)]:
        comm = P * F(c_, 100)
        rest = P - comm
        p, q = nm(2)
        key = rest * F(b, a + b) + comm
        X.mcq(M, 2, "L2", f"{p} puts in {R(a)} and {q} puts in {R(b)}. {q} runs the business and first takes {c_}% of the profit as a "
              f"management fee; the rest is shared in the ratio of capitals. Out of a profit of {R(P)}, how much does {q} get in all?", key,
              [(P * F(b, a + b), "ignored the fee"), (P * F(b, a + b) + comm, "shared the whole profit and then added the fee"),
               (rest * F(b, a + b), "left out the fee"), (rest * F(a, a + b) + comm, "used the other partner's capital share")],
              [f"Fee = {c_}% of {inr(P)} = {rs(comm)}", f"Rest {rs(rest)} in {rt(a, b)} ⇒ {q} gets {rs(rest * F(b, a + b))}", f"Total = {rs(key)}"],
              "Take the fee off the top, then share the rest", "The fee comes out before the capital split.", fmt=rs)
    # B2 · L3
    for a, b, p_, q_, t in [(3, 5, 9, 10, 12), (4, 7, 8, 7, 10), (5, 3, 10, 9, 8), (7, 4, 7, 6, 6)]:
        tB = t * F(q_ * a, p_ * b)
        p, q = nm(2)
        X.mcq(M, 2, "L3", f"{p} and {q} invest in the ratio {a} : {b} and share profits in the ratio {p_} : {q_}. {p}'s money was in for "
              f"{t} months. For how many months was {q}'s money in?", tB,
              [(t * F(p_ * b, q_ * a), "inverted the capital ratio"), (t * F(q_, p_), "ignored the capitals"), (t * F(a, b), "ignored the profits"),
               (t * F(b, a), "used only the capital ratio, inverted")],
              [f"{a} × {t} : {b} × t = {p_} : {q_}", f"t = {t} × {q_} × {a}/({p_} × {b}) = {n(tB)}"], "Profit ratio = capital × time ratio",
              "Divide out the capital ratio from the profit ratio.", fmt=n, unit=" months")
    for a, b, c, k_, P in [(40000, 30000, 50000, 6, 44000), (36000, 24000, 30000, 4, 39000), (60000, 50000, 40000, 8, 42000), (48000, 45000, 54000, 3, 43000)]:
        A_ = a * k_ + F(a, 2) * (12 - k_)
        B_, C_ = 12 * b, 12 * c
        T = A_ + B_ + C_
        p, q, r = nm(3)
        X.mcq(M, 2, "L3", f"{p}, {q} and {r} start a venture with {R(a)}, {R(b)} and {R(c)}. After {k_} months {p} withdraws half of "
              f"the money put in. Of a year-end profit of {R(P)}, what is {r}'s share?", P * C_ / T,
              [(P * F(c, a + b + c), "ignored the withdrawal"), (F(P, 3), "split the profit three ways equally"), (P * A_ / T, f"gave {p}'s share"),
               (P * B_ / T, f"gave {q}'s share"), (P * C_ / (6 * a + B_ + C_), "halved the first partner's money for the whole year")],
              [f"{p}: {a} × {k_} + {n(F(a, 2))} × {12 - k_} = {inr(A_)}", f"{q}: {inr(B_)}; {r}: {inr(C_)}", f"{r} = {rs(P * C_ / T)}"],
              "Share ∝ Σ(capital × months)", "Split the year where the capital changes.", fmt=rs)
    # B3 · L3 (TITA ×2)
    for i, (b, inc, k_) in enumerate([(60000, 50, 4), (48000, 100, 6), (70000, 25, 4), (54000, 50, 6)]):
        A0 = F(12 * b) / (k_ + (1 + F(inc, 100)) * (12 - k_))
        p, q = nm(2)
        stem = (f"{q} invests {R(b)} for a year. {p} invests some money and, after {k_} months, raises it by {inc}%. If their profits "
                f"are equal, how much did {p} invest at first?")
        steps = [f"{p}: A × {k_} + {n(1 + F(inc, 100))}A × {12 - k_} = {n(k_ + (1 + F(inc, 100)) * (12 - k_))}A",
                 f"{n(k_ + (1 + F(inc, 100)) * (12 - k_))}A = {b} × 12 = {inr(12 * b)}", f"A = {rs(A0)}"]
        frm, trap = "Equal profits ⇒ equal capital × time", "The raised capital works only for the remaining months."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the amount in rupees.)", A0, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, A0, [(F(b) / (1 + F(inc, 100)), "applied the increase for the whole year"), (b, "ignored the increase"),
                                         (F(12 * b) / ((1 + F(inc, 100)) * k_ + (12 - k_)), "applied the increase to the first months instead"),
                                         (b * F(12 - k_, 12), "scaled the other capital by the months after the raise")],
                  steps, frm, trap, fmt=rs)
    for m, n_, tA, tB, tC, P in [(2, 3, 6, 9, 12, 50000), (3, 2, 4, 8, 12, 39000), (2, 2, 12, 6, 9, 46000), (3, 4, 4, 6, 12, 35000)]:
        wA, wB, wC = m * n_ * tA, n_ * tB, tC
        T = wA + wB + wC
        p, q, r = nm(3)
        X.mcq(M, 3, "L3", f"{p}'s capital is {times(m)} {q}'s, and {q}'s is {times(n_)} {r}'s. Their money stays in for {tA}, {tB} and "
              f"{tC} months respectively. Of a profit of {R(P)}, what is {q}'s share?", P * F(wB, T),
              [(P * F(n_, m * n_ + n_ + 1), "ignored the periods"), (P * F(tB, tA + tB + tC), "ignored the capitals"), (P * F(wA, T), f"gave {p}'s share"),
               (P * F(wC, T), f"gave {r}'s share")],
              [f"Capitals {p} : {q} : {r} = {m * n_} : {n_} : 1", f"× months ⇒ {rt(wA, wB, wC)}", f"{q} = {inr(P)} × {fr(F(wB, T))} = {rs(P * F(wB, T))}"],
              "Chain the capital ratios, then multiply by time", "Start from the smallest capital as 1.", fmt=rs)


# ════════════════════════ Proportional division ════════════════════════
def pd():
    M = PD
    for S, (a, b, c) in [(8100, (2, 3, 4)), (5600, (3, 5, 6)), (12600, (4, 5, 9)), (4950, (1, 3, 5))]:
        p, q, r = nm(3)
        X.mcq(M, 1, "L1", f"{R(S)} is divided among {p}, {q} and {r} in the ratio {a} : {b} : {c}. How much does {q} get?", S * F(b, a + b + c),
              [(F(S, 3), "split equally"), (S * F(b, a + c), "divided by the other two terms only"), (S * F(c, a + b + c), f"gave {r}'s share"),
               (S * F(a, a + b + c), f"gave {p}'s share")],
              [f"One part = {inr(S)}/{a + b + c} = {rs(F(S, a + b + c))}", f"{q} = {b} parts = {rs(S * F(b, a + b + c))}"],
              "Share = total × term/sum of terms", "Divide by the sum of all the terms.", fmt=rs)
    for S, (p_, q_) in [(3500, (2, 5)), (7200, (3, 5)), (4500, (4, 5)), (9900, (5, 6))]:
        p, q = nm(2)
        k = S * F(p_, p_ + q_)
        X.mcq(M, 1, "L1", f"{R(S)} is shared between {p} and {q} so that {p}'s share is {p_}/{q_} of {q}'s. What does {p} get?", k,
              [(S * F(p_, q_), "multiplied the total by the fraction"), (S - k, f"gave {q}'s share"), (F(S, 2), "split equally")],
              [f"{p} : {q} = {p_} : {q_}", f"{p} = {inr(S)} × {p_}/{p_ + q_} = {rs(k)}"], "a = (p/q)b ⇒ a : b = p : q",
              "The fraction compares the two shares, not a share with the total.", fmt=rs)
    for S, fs in [(1800, (F(1, 3), F(1, 4), F(1, 6))), (3100, (F(1, 2), F(1, 3), F(1, 5))), (4050, (F(2, 3), F(3, 4), F(5, 6))), (7400, (F(1, 4), F(1, 5), F(1, 6)))]:
        lc = math.lcm(*[f.denominator for f in fs])
        w = [int(f * lc) for f in fs]
        g = math.gcd(*w)
        w = [x // g for x in w]
        unit = F(S, sum(w))
        dens = [f.denominator for f in fs]
        X.mcq(M, 1, "L2", f"{R(S)} is to be divided among three cousins in the ratio {' : '.join(fr(f) for f in fs)}. What is the largest "
              f"share?", unit * max(w),
              [(S * F(max(dens), sum(dens)), "used the denominators as the ratio"), (F(S, 3), "split equally"), (unit * min(w), "gave the smallest share"),
               (S * F(max(f.numerator for f in fs), sum(f.numerator for f in fs)), "used the numerators as the ratio")],
              [f"Multiply by {lc}: ratio = {' : '.join(map(str, w))}", f"Largest = {inr(S)} × {max(w)}/{sum(w)} = {rs(unit * max(w))}"],
              "Clear fractions with the LCM of the denominators", "A larger fraction means a larger share, so the denominators do not give the ratio.", fmt=rs)
    for (a, b, c), V in [((2, 3, 4), 360), ((5, 6, 8), 210), ((3, 4, 8), 490), ((1, 2, 4), 270)]:
        vps = a + F(b, 2) + F(c, 4)
        sets = F(V) / vps
        X.mcq(M, 1, "L2", f"A box holds ₹1, 50-paise and 25-paise coins in the ratio {a} : {b} : {c} by number. The coins are worth "
              f"{R(V)} in all. How many 50-paise coins are there?", b * sets,
              [(V * F(b, a + b + c), "treated the count ratio as a value ratio"), (b * sets / 2, "gave the rupee value of the 50-paise coins"),
               (sets, "stopped at the number of sets"), ((a + b + c) * sets, "gave the total number of coins")],
              [f"One set = {a} × ₹1 + {b} × ₹0.50 + {c} × ₹0.25 = {rs(vps)}", f"Sets = {V}/{n(vps)} = {n(sets)}", f"50-paise coins = {b} × {n(sets)} = {n(b * sets)}"],
              "Value of one 'set' of the ratio, then scale", "A count ratio is not a value ratio.", fmt=n)
    # B2 · L2
    for (a, b), (c, d), S in [((2, 3), (4, 5), 7000), ((3, 4), (6, 7), 10500), ((5, 6), (3, 4), 5700), ((1, 2), (3, 5), 9500)]:
        wA, wB, wC = a * c, b * c, b * d
        T = wA + wB + wC
        p, q, r = nm(3)
        X.mcq(M, 2, "L2", f"{R(S)} is shared so that {p} : {q} = {a} : {b} and {q} : {r} = {c} : {d}. What is {r}'s share?", S * F(wC, T),
              [(S * F(d, a + b + d), f"joined the ratios without matching {q}"), (S * F(wA, T), f"gave {p}'s share"), (S * F(wB, T), f"gave {q}'s share")],
              [f"Match {q}: {p} : {q} : {r} = {a * c} : {b * c} : {b * d}", f"{r} = {inr(S)} × {wC}/{T} = {rs(S * F(wC, T))}"],
              "Make the common term equal before joining ratios", f"{q} must have the same number of parts in both ratios.", fmt=rs)
    for x, y, S in [(20, 50, 9000), (25, 40, 11200), (40, 50, 6000), (30, 60, 14100)]:
        A_ = 1 - F(x, 100)
        C_ = A_ * (1 + F(y, 100))
        T = 1 + A_ + C_
        p, q, r = nm(3)
        X.mcq(M, 2, "L2", f"{R(S)} is shared among {p}, {q} and {r}. {p} gets {x}% less than {q}, and {r} gets {y}% more than {p}. How "
              f"much does {q} get?", S / T,
              [(F(S, 3), "split equally"), (S * A_ / T, f"gave {p}'s share"), (S / (2 - F(x, 100) + F(y, 100)), f"took {r} as {y}% more than {q}"),
               (S * C_ / T, f"gave {r}'s share")],
              [f"{q} = 1 ⇒ {p} = {n(A_)}, {r} = {n(A_)} × {n(1 + F(y, 100))} = {n(C_)}", f"{q} = {inr(S)}/{n(T)} = {rs(S / T)}"],
              "Express every share in terms of one person", f"{r}'s increase is on {p}'s share, not {q}'s.", fmt=rs)
    # B2 · L3
    for (a, b, c), S in [((2, 3, 4), 5200), ((3, 4, 6), 9000), ((4, 5, 10), 4400), ((2, 5, 6), 7800)]:
        inv = [F(1, a), F(1, b), F(1, c)]
        T = sum(inv)
        p, q, r = nm(3)
        X.mcq(M, 2, "L3", f"{R(S)} is divided among {p}, {q} and {r} so that {a} times {p}'s share = {b} times {q}'s = {c} times {r}'s. "
              f"What is {p}'s share?", S * inv[0] / T,
              [(S * F(a, a + b + c), "shared in the ratio of the multipliers"), (F(S, 3), "split equally"), (S * inv[2] / T, f"gave {r}'s share"),
               (S * inv[1] / T, f"gave {q}'s share")],
              [f"Shares ∝ 1/{a} : 1/{b} : 1/{c} = {rt(*inv)}", f"{p} = {rs(S * inv[0] / T)}"], "ax = by = cz ⇒ x : y : z = 1/a : 1/b : 1/c",
              "A bigger multiplier means a smaller share.", fmt=rs)
    for (ns, nj, nt), (sj, jt), S in [((3, 4, 6), (2, F(3, 2)), 6720), ((2, 5, 8), (3, 2), 9000), ((4, 6, 5), (F(3, 2), 2), 11600), ((1, 3, 4), (2, F(4, 3)), 9600)]:
        units = ns * sj * jt + nj * jt + nt
        key = S * jt / units
        X.mcq(M, 2, "L3", f"A bonus pool of {R(S)} is shared by {ns} senior{'s' if ns > 1 else ''}, {nj} juniors and {nt} trainees. Each "
              f"senior gets {times(sj)} what a junior gets, and each junior gets {times(jt)} what a trainee gets. How much does each junior get?", key,
              [(nj * key, "gave the juniors' combined share"), (S * jt / (sj * jt + jt + 1), "ignored how many people are in each group"),
               (S / units, "gave a trainee's share"), (key * sj, "gave a senior's share")],
              [f"Trainee = 1 ⇒ junior = {nf(jt)}, senior = {nf(sj * jt)}", f"Units = {ns} × {nf(sj * jt)} + {nj} × {nf(jt)} + {nt} = {nf(units)}",
               f"Junior = {inr(S)} × {nf(jt)}/{nf(units)} = {rs(key)}"], "Per-person ratio × head-count = group weight",
              "Multiply each per-person share by the number of people.", fmt=rs)
    # B3 · L3 (TITA ×2)
    for i, (S, (r1, r2, r3), (a, b, c)) in enumerate([(750, (5, 10, 15), (3, 4, 5)), (1032, (6, 8, 10), (2, 3, 4)), (870, (10, 20, 30), (4, 5, 6)), (1500, (25, 50, 75), (3, 5, 7))]):
        k = F(S - r1 - r2 - r3, a + b + c)
        Cs = c * k + r3
        p, q, r = nm(3)
        stem = (f"{R(S)} is split among {p}, {q} and {r}. If their shares are cut by {R(r1)}, {R(r2)} and {R(r3)} respectively, the "
                f"amounts left stand in the proportion {a} : {b} : {c}. Find {r}'s share.")
        steps = [f"After cuts: {inr(S)} − {r1 + r2 + r3} = {inr(S - r1 - r2 - r3)} in {a} : {b} : {c}", f"One part = {n(k)}",
                 f"{r} = {c} × {n(k)} + {r3} = {n(Cs)}"]
        frm, trap = "Remove the cuts, share the rest, add the cut back", "The ratio applies to what is left, not to the original shares."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the amount in rupees.)", Cs, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, Cs, [(S * F(c, a + b + c), "ignored the cuts"), (c * k, "gave what is left after the cut"),
                                         (c * k - r3, "subtracted the cut instead of adding it back")], steps, frm, trap, fmt=rs)
    for (a, b), (c, d), s in [((3, 4), (5, 7), 1500), ((5, 6), (3, 4), 2000), ((4, 5), (7, 9), 1200), ((5, 7), (3, 5), 3000)]:
        x = F(s * (d - c), d * a - c * b)
        p, q = nm(2)
        X.mcq(M, 3, "L3", f"{p}'s and {q}'s incomes compare as {a} : {b}, and what they spend compares as {c} : {d}. Each saves "
              f"{R(s)} a month. What is {p}'s monthly income?", a * x,
              [(b * x, f"gave {q}'s income"), (a * x - s, f"gave {p}'s spending"), (a * s, "multiplied the saving by the first ratio term"),
               (x, "stopped at one ratio part")],
              [f"Incomes {a}x, {b}x; spending {a}x − {s} and {b}x − {s}", f"({a}x − {s})/({b}x − {s}) = {c}/{d} ⇒ x = {n(x)}", f"{p} = {rs(a * x)}"],
              "Spending = income − saving; set up the spending ratio", "Equal savings do not keep the income ratio.", fmt=rs)


# ════════════════════════ Simple and compound ratio ════════════════════════
def sr():
    M = SR
    for s1, s2, x, y, nx, ny in [("₹2.40", "60 paise", 240, 60, F(240, 100), 60), ("1.5 km", "750 m", 1500, 750, F(3, 2), 750),
                                 ("45 minutes", "2 hours", 45, 120, 45, 2), ("800 g", "2.4 kg", 800, 2400, 800, F(12, 5))]:
        X.mcq(M, 1, "L1", f"Express {s1} : {s2} in its simplest form.", rt(x, y),
              [(rt(nx, ny), "compared the numbers without converting units"), (rt(y, x), "inverted the ratio"), (rt(x, x + y), "compared with the total")],
              [f"Same unit: {x} : {y}", f"Simplest = {rt(x, y)}"], "Convert to one unit, then divide by the HCF",
              "A ratio compares like quantities in the same unit.")
    for a, b, c, d in [(2, 3, 9, 8), (5, 7, 14, 15), (6, 5, 10, 9), (7, 3, 9, 14)]:
        X.mcq(M, 1, "L1", f"What is the compound ratio of {a} : {b} and {c} : {d}?", rt(a * c, b * d),
              [(rt(a + c, b + d), "added the terms"), (rt(a * d, b * c), "divided the ratios instead of compounding"), (rt(a * a, b * b), "squared the first ratio"),
               (rt(c * c, d * d), "squared the second ratio")],
              [f"({a} × {c}) : ({b} × {d}) = {a * c} : {b * d} = {rt(a * c, b * d)}"], "Compound ratio = product of antecedents : product of consequents",
              "Compounding multiplies; it never adds.")
    for a, b, c, d in [(3, 4, 64, 9), (5, 2, 4, 25), (2, 5, 25, 16), (3, 2, 4, 81)]:
        rc, rd = math.isqrt(c), math.isqrt(d)
        assert rc * rc == c and rd * rd == d
        X.mcq(M, 1, "L2", f"Find the compound of the duplicate ratio of {a} : {b} and the sub-duplicate ratio of {c} : {d}.", rt(a * a * rc, b * b * rd),
              [(rt(a * c, b * d), "compounded without squaring or rooting"), (rt(a * a * c, b * b * d), "forgot to root the second ratio"),
               (rt(a * rc, b * rd), "forgot to square the first ratio"), (rt(a * a * c * c, b * b * d * d), "squared both ratios")],
              [f"Duplicate of {a} : {b} = {a * a} : {b * b}", f"Sub-duplicate of {c} : {d} = {rc} : {rd}",
               f"Compound = {a * a * rc} : {b * b * rd} = {rt(a * a * rc, b * b * rd)}"], "Duplicate = squares; sub-duplicate = square roots",
              "Apply each operation to its own ratio before compounding.")
    for (a, b), (c, d) in [((3, 4), (6, 7)), ((2, 5), (3, 8)), ((5, 6), (4, 9)), ((7, 8), (2, 3))]:
        X.mcq(M, 1, "L2", f"If A : B = {a} : {b} and B : C = {c} : {d}, what is A : C?", rt(a * c, b * d),
              [(rt(a, d), "joined the outer terms"), (rt(b * d, a * c), "inverted the result"), (rt(a + c, b + d), "added the terms")],
              [f"A/C = (A/B) × (B/C) = {a}/{b} × {c}/{d}", f"A : C = {rt(a * c, b * d)}"], "A : C = (A : B) × (B : C)",
              "Chain the ratios through the shared term B.")
    # B2 · L2
    for a, b, k, c, d in [(3, 5, 10, 1, 1), (2, 3, 6, 4, 5), (4, 7, 9, 5, 6), (1, 3, 12, 3, 5)]:
        x = F(k * (c + d), c * b - d * a)
        assert (a * x + k) * d == (b * x - k) * c
        T = (a + b) * x
        X.mcq(M, 2, "L2", f"Two boxes hold marbles in the ratio {a} : {b}. If {k} marbles are moved from the second box to the first, the "
              f"ratio becomes {c} : {d}. How many marbles are there in all?", T,
              [(a * x, "gave the first box's count"), (k * (a + b), "used the transfer as one ratio part"), (k * (c + d), "used the new ratio's parts with the transfer"),
               (T + k, "counted the moved marbles twice"), (b * x, "gave the second box's count")],
              [f"Boxes {a}x and {b}x", f"({a}x + {k})/({b}x − {k}) = {c}/{d} ⇒ x = {n(x)}", f"Total = {a + b}x = {n(T)}"],
              "The total is unchanged by a transfer", "Add to one box and subtract from the other.", fmt=n)
    for a, b, c, d in [(9, 12, 4, 25), (16, 20, 9, 16), (4, 10, 3, 27), (25, 30, 2, 32)]:
        x = F(b * b, a)
        y = math.isqrt(c * d)
        assert y * y == c * d
        X.mcq(M, 2, "L2", f"x is the third proportional to {a} and {b}, and y is the mean proportional between {c} and {d}. What is x + y?", x + y,
              [(F(a * a, b) + y, "squared the first term for the third proportional"), (x + F(c + d, 2), "took the average for the mean proportional"),
               ((2 * b - a) + y, "continued the difference instead of the ratio")],
              [f"{a} : {b} = {b} : x ⇒ x = {b}²/{a} = {n(x)}", f"y = √({c} × {d}) = {y}", f"x + y = {n(x + y)}"],
              "Third proportional = b²/a; mean proportional = √(ac)", "Proportionals continue the ratio, not the difference.", fmt=n)
    # B2 · L3
    for a, b, p_, q_ in [(4, 5, 25, 20), (3, 4, 20, 25), (5, 7, 40, 25), (7, 8, 20, 5)]:
        p, q = nm(2)
        X.mcq(M, 2, "L3", f"The salaries of {p} and {q} are in the ratio {a} : {b}. {p}'s pay rises by {p_}% and {q}'s by {q_}%. What is "
              f"the new ratio?", rt(a * (100 + p_), b * (100 + q_)),
              [(rt(a * (100 + q_), b * (100 + p_)), "swapped the two raises"), (rt(a * (100 + p_), b * 100), "raised only the first salary"),
               (rt(a + p_, b + q_), "added the percentages to the ratio terms"), (rt(a, b), "assumed the ratio stays the same")],
              [f"{a} × {100 + p_} : {b} × {100 + q_} = {a * (100 + p_)} : {b * (100 + q_)}", f"= {rt(a * (100 + p_), b * (100 + q_))}"],
              "Scale each term by its own growth factor", "Percentages multiply the terms; they are not added to them.")
    for (a, b, c), S in [((2, 3, 5), 1368), ((3, 4, 5), 1250), ((1, 2, 4), 1344), ((2, 5, 6), 2340)]:
        k2 = F(S, a * a + b * b + c * c)
        k = math.isqrt(int(k2))
        assert k * k == k2
        X.mcq(M, 2, "L3", f"Three numbers stand in the ratio {a} : {b} : {c}; their squares add up to {S}. Find the largest of the "
              f"three.", c * k,
              [(F(S * c, a + b + c), "shared the sum of squares in the ratio"), (c * k2, "did not take the square root"), (a * k, "gave the smallest number"),
               (b * k, "gave the middle number")],
              [f"({a}² + {b}² + {c}²)k² = {S} ⇒ k² = {n(k2)}", f"k = {k}; largest = {c}k = {c * k}"], "Numbers ak, bk, ck ⇒ Σ squares = (a² + b² + c²)k²",
              "Squares scale with k², so take the root at the end.", fmt=n)
    # B3 · L3 (TITA ×2)
    for i, (m1, d1, E, m2, d2) in enumerate([(12, 8, 28800, 15, 6), (9, 10, 13500, 12, 8), (20, 6, 36000, 15, 10), (16, 5, 24000, 10, 12)]):
        key = F(E * m2 * d2, m1 * d1)
        stem = f"{m1} workers earn {R(E)} in {d1} days. At the same daily rate per worker, how much do {m2} workers earn in {d2} days?"
        steps = [f"Earnings ∝ workers × days", f"= {inr(E)} × ({m2}/{m1}) × ({d2}/{d1}) = {rs(key)}"]
        frm, trap = "Compound proportion: multiply by each ratio in turn", "Both workers and days rise or fall together with earnings."
        if i < 2:
            X.tita(M, 3, "L3", stem + " (Enter the amount in rupees.)", key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [(F(E * m2 * d1, m1 * d2), "inverted the days ratio"), (F(E * m2, m1), "adjusted only for workers"),
                                          (F(E * d2, d1), "adjusted only for days")], steps, frm, trap, fmt=rs)
    for m, n_ in [(5, 3), (7, 3), (9, 5), (3, 1)]:
        X.mcq(M, 3, "L3", f"If (x + y) : (x − y) = {m} : {n_}, what is (x² + y²) : (x² − y²)?", rt(m * m + n_ * n_, 2 * m * n_),
              [(rt(m + n_, m - n_), "stopped at x : y"), (rt(m * m, n_ * n_), "squared the given ratio"), (rt(m * m + n_ * n_, m * m - n_ * n_), "used m² − n² for the second term")],
              [f"Componendo–dividendo: x : y = {m + n_} : {m - n_}", f"x² + y² : x² − y² = {(m + n_) ** 2 + (m - n_) ** 2} : {(m + n_) ** 2 - (m - n_) ** 2}",
               f"= {rt(m * m + n_ * n_, 2 * m * n_)}"], "Componendo–dividendo, then substitute", "Find x : y first; do not square the given ratio.")


for fn in (ag, av, md, mx, ps, pd, sr):
    fn()
X.finish()
