"""QRE-QA-REF-STD builder (QA-REF-1): Speed, Time and Distance — 5 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every stem, figure and
distractor here is original. Each distractor carries the error that produces it.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("STD")
nm = Names(31)

AS = "qa-average-speed-and-journey-segments-5db28484"
BS = "qa-boats-and-streams-652dae37"
RC = "qa-races-and-circular-tracks-ee936ee3"
RS = "qa-relative-speed-and-meeting-problems-4f10cb81"
TR = "qa-trains-crossing-platforms-and-each-other-fbf3e1f2"

KMH, MS, KM, M_ = " km/h", " m/s", " km", " m"
TO_MS = F(5, 18)


def nf(x):
    x = F(x)
    return n(x) if (x * 100).denominator == 1 else fr(x)


def tm(v, u):
    v = F(v)
    one = u[:-1] if u.endswith("s") else u
    if v.denominator == 1:
        return f"{v} {one if v == 1 else u}"
    if (v * 100).denominator == 1:
        return f"{n(v)} {u}"
    w = v.numerator // v.denominator
    return f"{w} {fr(v - w)} {u}" if w else f"{fr(v)} {u}"


def secs(v):
    return tm(v, "seconds")


def hrs(v):
    return tm(v, "hours")


def hm(v):
    v = F(v)
    m = v * 60
    if m.denominator != 1:
        return hrs(v)
    h, mm = divmod(int(m), 60)
    return f"{h} h" if not mm else (f"{h} h {mm} min" if h else f"{mm} min")


def clock(h):
    """Decimal hour of the day → '11:00 AM'."""
    h = F(h)
    mins = int(h * 60)
    hh, mm = divmod(mins % (24 * 60), 60)
    ap = "AM" if hh < 12 else "PM"
    h12 = hh % 12 or 12
    return f"{h12}:{mm:02d} {ap}"


def spd(v):
    return n(v) + KMH


def pos(cands):
    return [c for c in cands if c[0] > 0]


# ════════════════════════ Average speed and journey segments ════════════════════════
def as_():
    M = AS
    for d1, t1, d2, t2 in [(120, 2, 150, 3), (90, F(3, 2), 210, F(5, 2)), (60, 1, 140, 3), (200, 4, 100, 1)]:
        key = F(d1 + d2) / (t1 + t2)
        X.mcq(M, 1, "L1", f"A van covers {d1} km in {hm(t1)} and then {d2} km in {hm(t2)}. What is its average speed for the whole trip?", key,
              [((F(d1) / t1 + F(d2) / t2) / 2, "averaged the two leg speeds"), (F(d1) / t1, "gave the first leg's speed"), (F(d2) / t2, "gave the second leg's speed"),
               (F(d1 + d2, 2) / ((t1 + t2) / 2) + 1, "rounded the times up")],
              [f"Total distance = {d1 + d2} km; total time = {hm(t1 + t2)}", f"Average = {d1 + d2}/{nf(t1 + t2)} = {spd(key)}"],
              "Average speed = total distance/total time", "Do not average the leg speeds.", fmt=spd)
    for d, t in [(450, 50), (600, 40), (250, 25), (900, 75)]:
        v = F(d, t)
        X.mcq(M, 1, "L1", f"A cyclist covers {d} m in {t} seconds. What is the speed in km/h?", v * F(18, 5),
              [(v, "left the speed in m/s"), (v * TO_MS, "converted the wrong way"), (v * 36, "multiplied by 36 instead of 3.6"), (F(d, t * 60), "divided by minutes instead of seconds")],
              [f"Speed = {d}/{t} = {nf(v)} m/s", f"× 18/5 = {spd(v * F(18, 5))}"], "km/h = m/s × 18/5", "1 m/s is 3.6 km/h.", fmt=spd)
    for a, b in [(40, 60), (36, 45), (60, 90), (48, 72)]:
        key = F(2 * a * b, a + b)
        X.mcq(M, 1, "L2", f"A courier rides to a depot at {a} km/h and returns along the same road at {b} km/h. Find the courier's average "
              f"speed over the round trip.", key,
              [(F(a + b, 2), "averaged the two speeds"), (F(a * b, a + b), "forgot the factor 2"), (a + b, "added the speeds"), (b - a, "subtracted the speeds")],
              [f"Equal distances ⇒ average = 2 × {a} × {b}/({a} + {b})", f"= {spd(key)}"], "Equal distances: 2ab/(a + b)",
              "The slower leg takes longer, so it weighs more.", fmt=spd)
    for a, v in [(30, 40), (45, 60), (50, 60), (36, 40)]:
        x = F(a * v, 2 * a - v)
        X.mcq(M, 1, "L2", f"A driver covers the first half of a route at {a} km/h. What speed on the second half gives an average of {v} km/h "
              f"for the whole route?", x,
              [(2 * v - a, "averaged the two speeds"), (F(a * v, 2 * a + v), "added instead of subtracting"), (v, "gave the average itself"),
               (F(a * v, a), "dropped the factor 2")],
              [f"2/{v} = 1/{a} + 1/x", f"1/x = {fr(F(2, v) - F(1, a))} ⇒ x = {spd(x)}"], "Harmonic mean for equal halves",
              "The halves are equal distances, not equal times.", fmt=spd)
    # B2 · L2
    for s1, s2 in [(60, 45), (72, 60), (80, 64), (100, 85)]:
        key = F(s1 - s2, s1) * 60
        X.mcq(M, 2, "L2", f"Without stops a bus averages {s1} km/h; with stops it averages {s2} km/h. For how many minutes an hour does the bus "
              f"stop?", key,
              [(s1 - s2, "took the speed gap as minutes"), (F(s1 - s2, s2) * 60, "divided by the slower speed"), (F(s2, s1) * 60, "gave the moving minutes"),
               (F(s1 - s2, s1) * 100, "gave the percentage")],
              [f"Distance lost per hour = {s1 - s2} km", f"Time to cover it at {s1} km/h = {s1 - s2}/{s1} × 60 = {nf(key)} min"],
              "Stop time per hour = (s₁ − s₂)/s₁ × 60", "Divide by the speed without stops.", fmt=n, unit=" minutes")
    for segs in [[(40, 45), (80, 60), (30, 40)], [(20, 36), (40, 54), (60, 48)], [(15, 60), (45, 40), (60, 70)], [(50, 48), (70, 36), (60, 54)]]:
        dist = sum(F(m, 60) * s for m, s in segs)
        T = F(sum(m for m, _ in segs), 60)
        key = dist / T
        X.mcq(M, 2, "L2", f"{nm()} drives {segs[0][0]} minutes at {segs[0][1]} km/h, then {segs[1][0]} minutes at {segs[1][1]} km/h, then "
              f"{segs[2][0]} minutes at {segs[2][1]} km/h. Over the whole drive, how fast was the car going on average?", key,
              [(F(sum(s for _, s in segs), 3), "averaged the three speeds"), (3 / sum(F(1, s) for _, s in segs), "treated the legs as equal distances"),
               (dist / 3, "divided the distance by the number of legs"), (max(s for _, s in segs), "took the fastest leg")],
              [" + ".join(f"{nf(F(m, 60))} × {s}" for m, s in segs) + f" = {nf(dist)} km", f"Time = {hm(T)} ⇒ average = {spd(key)}"],
              "Weight each speed by its time", "Equal times would allow a plain average; these are not equal.", fmt=spd)
    # B2 · L3
    for s1, s2, t1, t2 in [(40, 50, 6, 6), (30, 36, 10, 5), (48, 60, 5, 10), (54, 72, 10, 10)]:
        d = F(t1 + t2, 60) * F(s1 * s2, s2 - s1)
        X.mcq(M, 2, "L3", f"Walking to the station at {s1} km/h, {nm()} arrives {t1} minutes late; at {s2} km/h, {t2} minutes early. How far is the "
              f"station?", d,
              pos([(F(abs(t1 - t2), 60) * F(s1 * s2, s2 - s1), "subtracted the minutes"), (F(t1 + t2, 60) * s1, "multiplied the gap by the slower speed"),
                   (F(t1 + t2, 60) * F(s1 * s2, s1 + s2), "added the speeds in the denominator"), (F(t1 + t2, 60) * (s2 - s1), "used the speed gap alone"),
                   (2 * d, "doubled the distance")]),
              [f"Time gap = {t1} + {t2} = {t1 + t2} min = {nf(F(t1 + t2, 60))} h", f"d/{s1} − d/{s2} = {nf(F(t1 + t2, 60))}",
               f"d = {nf(F(t1 + t2, 60))} × {s1} × {s2}/({s2} − {s1}) = {nf(d)} km"],
              "d = gap × s₁s₂/(s₂ − s₁)", "Late and early add up to the full time gap.", fmt=n, unit=KM)
    for d, k, t, v in [(240, 20, 1, 60), (300, 25, 1, 75), (360, 30, 2, 60), (200, 10, 1, 40)]:
        assert F(d, v) - F(d, v + k) == t
        X.mcq(M, 2, "L3", f"Had a car gone {k} km/h faster, a {d} km trip would have taken {hm(t)} less. What was its actual speed?", v,
              [(v + k, "gave the faster speed"), (v - k, "subtracted the increase"), (F(d, t) / 10, "divided the distance by the time saved"),
               (F(d * k, t * (v + k)) + k, "added the increase to the trip ratio")],
              [f"{d}/v − {d}/(v + {k}) = {nf(t)}", f"v(v + {k}) = {nf(F(d * k, t))} ⇒ v = {v}"], "Set up the time difference and solve the quadratic",
              "Check the root in the original time equation.", fmt=spd)
    # B3 · L3 (TITA ×2)
    for i, (a, b, T) in enumerate([(4, 6, 5), (3, 5, 8), (6, 9, 10), (10, 15, 4)]):
        d = F(T * a * b, a + b)
        stem = (f"A hiker climbs a trail at {a} km/h and comes back down the same trail at {b} km/h. The round trip takes {T} hours. How long is "
                f"the trail one way (in km)?")
        steps = [f"d/{a} + d/{b} = {T}", f"d = {T} × {a} × {b}/({a} + {b}) = {nf(d)} km"]
        frm, trap = "Total time = d/a + d/b", "The question asks for one way, not the round trip."
        if i < 2:
            X.tita(M, 3, "L3", stem, d, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, d, [(2 * d, "gave the round trip"), (F(T * (a + b), 2), "used the average speed for the round time"), (F(T * a * b, b - a), "subtracted the speeds"),
                                        (F(T * a, 2), "used the climbing speed for half the time")], steps, frm, trap, fmt=n, unit=KM)
    for v, s, m, D in [(60, 5, 40, 240), (80, 6, 50, 400), (72, 4, 36, 288), (90, 10, 45, 270)]:
        stops = D // m - 1
        key = F(D, v) + F(stops * s, 60)
        X.mcq(M, 3, "L3", f"A courier van moves at {v} km/h and stops for {s} minutes each time it completes {m} km. Find the time it needs to "
              f"deliver to a point {D} km away.", key,
              [(F(D, v), "ignored the halts"), (key + F(s, 60), "counted a halt at the destination"), (F(D, v) + F((stops - 1) * s, 60), "missed one halt"),
               (F(D, v) + F(s * D, 60 * v), "took one halt per hour")],
              [f"Driving = {D}/{v} = {hm(F(D, v))}", f"Halts = {D}/{m} − 1 = {stops} × {s} min", f"Total = {hm(key)}"],
              "No halt is needed after arriving", "Count halts between legs only.", fmt=hm)


# ════════════════════════ Boats and streams ════════════════════════
def bs():
    M = BS
    for b, s, d in [(12, 3, 45), (15, 5, 50), (18, 2, 64), (14, 4, 90)]:
        X.mcq(M, 1, "L1", f"A boat moves at {b} km/h in still water and the river flows at {s} km/h. How long will the boat take to go {d} km "
              f"downstream?", F(d, b + s),
              [(F(d, b - s), "used the upstream speed"), (F(d, b), "ignored the current"), (F(2 * d, b + s), "counted the distance twice"),
               (F(d * 2, 2 * b + s), "added only half the current")],
              [f"Downstream speed = {b} + {s} = {b + s} km/h", f"Time = {d}/{b + s} = {hm(F(d, b + s))}"], "Downstream speed = b + s",
              "Going with the current adds its speed.", fmt=hm)
    for D, U in [(18, 12), (25, 15), (21, 13), (32, 20)]:
        X.mcq(M, 1, "L1", f"A launch goes downstream at {D} km/h and upstream at {U} km/h. What is the speed of the current?", F(D - U, 2),
              [(F(D + U, 2), "gave the speed in still water"), (D - U, "did not halve the difference"), (F(D, U), "divided the two speeds"),
               (F(D + U, 4), "halved the still-water speed")],
              [f"b + s = {D}, b − s = {U}", f"s = ({D} − {U})/2 = {nf(F(D - U, 2))} km/h"], "s = (D − U)/2", "The current is half the gap between the two speeds.",
              fmt=spd)
    for d, t1, t2 in [(36, 3, 6), (48, 4, 6), (30, 2, 3), (60, 3, 5)]:
        D, U = F(d, t1), F(d, t2)
        X.mcq(M, 1, "L2", f"A rower covers {d} km downstream in {t1} hours and the same stretch upstream in {t2} hours. Find the current's "
              f"speed.", (D - U) / 2,
              [((D + U) / 2, "gave the rower's speed in still water"), (D - U, "did not halve the difference"), (F(d, t1 + t2), "divided by the total time"),
               (F(2 * d, t1 + t2), "used the round-trip average")],
              [f"Down = {d}/{t1} = {nf(D)} km/h; up = {d}/{t2} = {nf(U)} km/h", f"Current = ({nf(D)} − {nf(U)})/2 = {spd((D - U) / 2)}"],
              "Convert each leg to a speed first", "Speeds, not times, combine as (D − U)/2.", fmt=spd)
    for b, s, d in [(10, 2, 24), (15, 3, 54), (8, 2, 30), (12, 4, 32)]:
        key = F(d, b + s) + F(d, b - s)
        X.mcq(M, 1, "L2", f"A boat whose still-water speed is {b} km/h goes {d} km downstream and comes back. The current runs at {s} km/h. "
              f"What is the total time?", key,
              [(F(2 * d, b), "ignored the current"), (F(2 * d, b + s), "used the downstream speed both ways"), (F(2 * d, b - s), "used the upstream speed both ways"),
               (F(d, b + s), "gave only the downstream leg")],
              [f"Down: {d}/{b + s} = {hm(F(d, b + s))}; up: {d}/{b - s} = {hm(F(d, b - s))}", f"Total = {hm(key)}"],
              "Time each leg at its own speed", "The current helps one way and hinders the other; it does not cancel.", fmt=hm)
    # B2 · L2
    for b, d, t, s in [(15, 36, 1, 3), (12, 35, 1, 2), (20, 48, 1, 4), (10, 24, 1, 2)]:
        assert F(d, b - s) - F(d, b + s) == t
        X.mcq(M, 2, "L2", f"A motorboat runs at {b} km/h in still water. Going {d} km upstream takes {hm(t)} longer than going the same distance "
              f"downstream. What is the speed of the current?", s,
              pos([(2 * s, "doubled the current"), (b - s, "gave the upstream speed"), (F(d, b) - F(d, b + s) + s * 3, "compared with still water"),
                   (s + 1, "rounded the root up"), (F(d * t, b) + s, "added the time ratio")]),
              [f"{d}/({b} − s) − {d}/({b} + s) = {nf(t)}", f"{2 * d}s = {nf(t)}({b * b} − s²) ⇒ s = {s}"], "Set up the time gap, solve the quadratic",
              "Take the positive root that keeps b − s > 0.", fmt=spd)
    for s, d, t, b in [(3, 18, F(9, 2), 9), (2, 24, 5, 10), (4, 32, 6, 12), (5, 30, F(9, 2), 15)]:
        assert F(d, b + s) + F(d, b - s) == t
        X.mcq(M, 2, "L2", f"The current runs at {s} km/h. A boat goes {d} km downstream and returns in {hm(t)} in all. What is the boat's speed "
              f"in still water?", b,
              [(F(2 * d) / t, "ignored the current"), (F(2 * d) / t + s, "added the current to the average"), (F(2 * d) / t - s, "subtracted the current from the average"),
               (b + s, "gave the downstream speed")],
              [f"{d}/(b + {s}) + {d}/(b − {s}) = {nf(t)}", f"Solve ⇒ b = {b} km/h"], "Sum of leg times = total time",
              "The average speed for the round trip is not the still-water speed.", fmt=spd)
    # B2 · L3
    for f_, d, t in [(F(1, 5), 24, 4), (F(1, 3), 30, 6), (F(1, 9), 40, 5), (F(2, 7), 45, 9)]:
        key = t * (1 - f_) / (1 + f_)
        X.mcq(M, 2, "L3", f"In a river the current is {fr(f_)} of a boat's still-water speed. The boat goes {d} km upstream in {t} hours. How long "
              f"will the return trip downstream take?", key,
              [(t * f_, "scaled by the current fraction"), (t * (1 - f_), "took the fraction off the time"), (F(t, 2), "halved the time"),
               (t * (1 - 2 * f_), "took twice the fraction off"), (t * (1 + f_) / (1 - f_), "inverted the speed ratio")],
              [f"Up = b(1 − {fr(f_)}) = {d}/{t} ⇒ b = {nf(F(d, t) / (1 - f_))} km/h", f"Down = b(1 + {fr(f_)}) = {nf(F(d, t) / (1 - f_) * (1 + f_))} km/h",
               f"Time = {hm(key)}"], "Time ∝ 1/speed: t_down = t_up × (1 − f)/(1 + f)", "Both speeds depend on b; find it first.", fmt=hm)
    for d, b1, b2, s in [(60, 12, 18, 3), (84, 15, 13, 2), (75, 18, 12, 5), (90, 20, 25, 4)]:
        T = F(d, b1 + b2)
        key = (b1 + s) * T
        X.mcq(M, 2, "L3", f"Two boats set off towards each other from river towns {d} km apart. The one leaving the upstream town has a still-water "
              f"speed of {b1} km/h; the other, {b2} km/h. The current is {s} km/h. How far from the upstream town do they meet?", key,
              [(b1 * T, "ignored the current for the first boat"), (F(d, 2), "assumed they meet halfway"), (d - key, "measured from the other town"),
               ((b1 + s) * F(d, b1 + b2 + 2 * s), "added the current to both boats"), ((b1 - s) * T, "subtracted the current for the first boat")],
              [f"Closing speed = ({b1} + {s}) + ({b2} − {s}) = {b1 + b2} km/h", f"Meet after {hm(T)}", f"First boat covers {b1 + s} × {nf(T)} = {nf(key)} km"],
              "The current cancels in the closing speed", "It still changes how far each boat goes.", fmt=n, unit=KM)
    # B3 · L3 (TITA ×2)
    for i, (b, s, T) in enumerate([(8, 2, 4), (9, 3, 3), (10, 2, 5), (7, 3, F(7, 2))]):
        d = T / (F(1, b + s) + F(1, b - s))
        stem = (f"A canoeist paddles at {b} km/h in still water against a {s} km/h current to a landing and back, taking {hm(T)} in all. How far "
                f"is the landing (in km)?")
        steps = [f"d/{b + s} + d/{b - s} = {nf(T)}", f"d = {nf(d)} km"]
        frm, trap = "Total time = d/(b + s) + d/(b − s)", "One leg is with the current and one against it."
        if i < 2:
            X.tita(M, 3, "L3", stem, d, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, d, [(F(T * b, 2), "ignored the current"), (2 * d, "gave the round trip"), (F(T * (b - s), 2), "used the upstream speed both ways"),
                                        (F(T * (b + s), 2), "used the downstream speed both ways")], steps, frm, trap, fmt=n, unit=KM)
    for b, k in [(12, 3), (15, 2), (20, F(3, 2)), (18, F(5, 4))]:
        s = b * (k - 1) / (k + 1)
        X.mcq(M, 3, "L3", f"A boat's still-water speed is {b} km/h. Going upstream takes {times(k)} as long as coming back down the same stretch. "
              f"What is the speed of the current?", s,
              [(F(b) / k, "divided the speed by the ratio"), (b * (k - 1) / k, "used k instead of k + 1"), (F(b) / (k + 1), "divided by k + 1 only"),
               (b * (k - 1) / (k + 1) * 2, "doubled the current"), (b + s, "gave the downstream speed")],
              [f"(b + s)/(b − s) = {nf(k)}", f"s = {b} × ({nf(k)} − 1)/({nf(k)} + 1) = {spd(s)}"], "Time ratio = inverse speed ratio",
              "Upstream takes longer because it is slower.", fmt=spd)


# ════════════════════════ Races and circular tracks ════════════════════════
def rc():
    M = RC
    for R_, x, v in [(400, 40, 8), (500, 50, 10), (1000, 100, 5), (800, 64, 8)]:
        key = F(v * (R_ - x), R_)
        X.mcq(M, 1, "L1", f"In a {R_} m race {nm()} beats a rival by {x} m, running at {v} m/s. What is the rival's speed?", key,
              pos([(F(v * (R_ + x), R_), "scaled up instead of down"), (v - F(x, 10), "subtracted a tenth of the margin"), (F(v * x, R_), "gave the margin's share of the speed"),
                   (v - 1, "took 1 m/s off")]),
              [f"Same time: rival covers {R_ - x} m while the winner covers {R_} m", f"Speed = {v} × {R_ - x}/{R_} = {nf(key)} m/s"],
              "Speed ratio = distance ratio in equal time", "The rival's distance is the race minus the margin.", fmt=n, unit=MS)
    for k, R_ in [(F(5, 4), 200), (F(3, 2), 300), (F(4, 3), 400), (F(6, 5), 480)]:
        start = R_ - R_ / k
        X.mcq(M, 1, "L1", f"One sprinter is {nf(k)} times as fast as another. What head start should the slower one get so that both finish a "
              f"{R_} m race together?", start,
              [(R_ * (k - 1), "took the speed excess of the full distance"), (R_ / k, "gave the slower runner's distance"), (F(R_, 2) * (k - 1), "halved the excess"),
               (R_ - R_ * (2 - k), "subtracted the excess the wrong way")],
              [f"Slower covers {R_}/{nf(k)} = {nf(R_ / k)} m in the same time", f"Start = {R_} − {nf(R_ / k)} = {nf(start)} m"], "Head start = R(1 − 1/k)",
              "Compare distances covered in the same time.", fmt=n, unit=M_)
    for L, v1, v2 in [(600, 4, 6), (400, 3, 5), (900, 5, 7), (1000, 4, 6)]:
        X.mcq(M, 1, "L2", f"Two joggers start from the same point on a {L} m circular track and run in opposite directions at {v1} m/s and {v2} m/s. "
              f"After how long do they first meet?", F(L, v1 + v2),
              [(F(L, v2 - v1), "used the difference of speeds"), (F(L, v1), "used the slower jogger alone"), (F(2 * L, v1 + v2), "doubled the track"),
               (F(L, 2 * v2), "halved the track at the faster speed")],
              [f"Closing speed = {v1} + {v2} = {v1 + v2} m/s", f"Time = {L}/{v1 + v2} = {secs(F(L, v1 + v2))}"], "Opposite directions: L/(v₁ + v₂)",
              "Together they cover one full lap.", fmt=secs)
    for L, v1, v2 in [(400, 5, 7), (600, 3, 5), (360, 5, 8), (750, 6, 9)]:
        X.mcq(M, 1, "L2", f"Two cyclists start together from one point of a {L} m circular track and ride in the same direction at {v1} m/s and "
              f"{v2} m/s. When does the faster first catch up with the slower?", F(L, v2 - v1),
              [(F(L, v1 + v2), "added the speeds"), (F(L, v2), "used the faster rider alone"), (F(2 * L, v2 - v1), "required two laps' lead"),
               (F(L, v1), "used the slower rider alone")],
              [f"Gain per second = {v2} − {v1} = {v2 - v1} m/s", f"Time to gain a lap = {L}/{v2 - v1} = {secs(F(L, v2 - v1))}"], "Same direction: L/(v₂ − v₁)",
              "The faster must gain one full lap.", fmt=secs)
    # B2 · L2
    for R_, x, y in [(100, 10, 10), (200, 20, 25), (500, 50, 40), (1000, 60, 80)]:
        key = R_ - F((R_ - x) * (R_ - y), R_)
        p, q, r = nm(3)
        X.mcq(M, 2, "L2", f"In a {R_} m race {p} beats {q} by {x} m, and {q} beats {r} by {y} m. By how much would {p} beat {r} over {R_} m?", key,
              [(x + y, "added the two margins"), (F(x * y, R_), "multiplied the margins"), (max(x, y), "took the larger margin"),
               (x + y + F(x * y, R_), "added the cross term instead of subtracting")],
              [f"When {p} runs {R_}, {q} runs {R_ - x}", f"In that time {r} runs {R_ - x} × {R_ - y}/{R_} = {nf(R_ - key)}", f"Margin = {nf(key)} m"],
              "Chain the speed ratios", "The second margin applies to a shorter run.", fmt=n, unit=M_)
    for R_, x, t in [(800, 40, 8), (500, 25, 5), (1000, 80, 16), (600, 30, 6)]:
        vB = F(x, t)
        tB = R_ / vB
        p, q = nm(2)
        X.mcq(M, 2, "L2", f"In an {R_} m race {p} beats {q} by {x} m or by {t} seconds. How long does {p} take?" if str(R_).startswith("8")
              else f"In a {R_} m race {p} beats {q} by {x} m or by {t} seconds. How long does {p} take?", tB - t,
              [(tB, f"gave {q}'s time"), (tB + t, "added the gap"), (F(R_ - x, vB), f"timed {q} over the shorter distance"), (F(R_ * t, x) / 2, "halved the time")],
              [f"{q} covers {x} m in {t} s ⇒ {nf(vB)} m/s", f"{q}'s time = {R_}/{nf(vB)} = {nf(tB)} s", f"{p} = {nf(tB)} − {t} = {secs(tB - t)}"],
              "The 'x m or t s' gives the loser's speed", "The margin in metres and seconds both describe the loser.", fmt=secs)
    # B2 · L3
    for L, v1, v2, v3 in [(300, F(5, 2), 3, 5), (240, 4, 6, 10), (600, 6, 8, 12), (400, 5, 8, 10)]:
        laps = [F(L) / v for v in (v1, v2, v3)]
        lcm_num = math.lcm(*[l.numerator for l in laps])
        gcd_den = math.gcd(*[l.denominator for l in laps])
        key = F(lcm_num, gcd_den)
        X.mcq(M, 2, "L3", f"Three runners start together from the same point of a {L} m track at {nf(v1)}, {nf(v2)} and {nf(v3)} m/s, all in the same "
              f"direction. After how long are all three together at the start again?", key,
              [(laps[0] * laps[1] * laps[2] / 100, "multiplied the lap times and scaled down"), (max(laps), "took the slowest lap time"), (sum(laps), "added the lap times"),
               (2 * key, "doubled the common time"), (key / 2, "halved the common time")],
              [f"Lap times = {', '.join(nf(l) for l in laps)} s", f"LCM = {secs(key)}"], "Meet at start after LCM of lap times",
              "Each runner must complete a whole number of laps.", fmt=secs)
    for dir_, p_, q_ in [("opposite", 3, 5), ("the same", 7, 3), ("opposite", 2, 7), ("the same", 9, 4)]:
        key = p_ + q_ if dir_ == "opposite" else abs(p_ - q_)
        X.mcq(M, 2, "L3", f"Two skaters start together and circle a rink in {dir_} direction{'s' if dir_ == 'opposite' else ''} with speeds in the ratio "
              f"{p_} : {q_}. At how many distinct points on the rink will they meet?", key,
              [(p_ * q_, "multiplied the ratio terms"), (abs(p_ - q_) if dir_ == "opposite" else p_ + q_, "used the rule for the other direction"), (max(p_, q_), "took the larger term"),
               (key + 1, "counted the start twice")],
              [f"Ratio in lowest terms {p_} : {q_}", f"{'Opposite: p + q' if dir_ == 'opposite' else 'Same: |p − q|'} = {key}"],
              "Distinct meeting points: p + q (opposite), |p − q| (same)", "Reduce the ratio first.", fmt=n)
    # B3 · L3 (TITA ×2)
    for i, (R_, b, c) in enumerate([(1000, 50, 145), (500, 20, 68), (400, 25, 55), (800, 32, 104)]):
        key = F(R_ * (c - b), R_ - b)
        p, q, r = nm(3)
        stem = (f"Over {R_} m, {p} can give {q} a {b} m start and {r} a {c} m start. How many metres' start can {q} give {r} over {R_} m?")
        steps = [f"When {q} runs {R_ - b} m, {r} runs {R_ - c} m", f"When {q} runs {R_} m, {r} runs {R_} × {R_ - c}/{R_ - b} = {nf(R_ - key)} m",
                 f"Start = {nf(key)} m"]
        frm, trap = "Scale the second runner's distance to the full race", "Subtracting the two starts ignores the different distances."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [(c - b, "subtracted the two starts"), (F(R_ * (c - b), R_ - c), "scaled by the wrong runner"), (c + b, "added the starts")],
                  steps, frm, trap, fmt=n, unit=M_)
    for L, v1, v2 in [(400, 3, 5), (600, 4, 6), (900, 7, 8), (1000, 9, 11)]:
        key = F(L * v2, v1 + v2)
        p, q = nm(2)
        X.mcq(M, 3, "L3", f"{p} and {q} start from the same point of a {L} m loop and walk in opposite directions at {v1} m/s and {v2} m/s. How far "
              f"along {q}'s direction from the start do they first meet?", key,
              pos([(F(L * v1, v1 + v2), f"gave {p}'s distance"), (F(L, 2), "assumed they meet halfway"), (F(L * v2, v2 - v1) % L, "used the difference of speeds"),
                   (F(L * v2, v1 + v2 + v2), "added the faster speed twice")]),
              [f"Meet after {L}/{v1 + v2} = {nf(F(L, v1 + v2))} s", f"{q} covers {v2} × {nf(F(L, v1 + v2))} = {nf(key)} m"],
              "Split the lap in the ratio of speeds", "The faster walker covers the larger share.", fmt=n, unit=M_)


# ════════════════════════ Relative speed and meeting ════════════════════════
def rs_():
    M = RS
    for d, a, b in [(90, 20, 25), (210, 40, 30), (176, 24, 20), (75, 12, 18)]:
        p, q = nm(2)
        X.mcq(M, 1, "L1", f"{p} and {q} set off at the same time from towns {d} km apart and ride towards each other at {a} km/h and {b} km/h. "
              f"When do they meet?", F(d, a + b),
              [(F(d, abs(a - b)), "used the difference of speeds"), (F(2 * d, a + b), "doubled the distance"), (F(d, max(a, b)), "used the faster rider alone"),
               (F(d, a + b) / 2, "halved the time")],
              [f"Closing speed = {a} + {b} = {a + b} km/h", f"Time = {d}/{a + b} = {hm(F(d, a + b))}"], "Towards each other: d/(a + b)",
              "Their speeds add when they approach.", fmt=hm)
    for a, b, delay in [(40, 50, 30), (45, 60, 20), (54, 72, 30), (30, 40, 45)]:
        head = a * F(delay, 60)
        key = head / (b - a)
        X.mcq(M, 1, "L1", f"A van leaves a depot at {a} km/h. {delay} minutes later a car leaves the same depot on the same road at {b} km/h. How "
              f"long after setting out does the car catch the van?", key,
              [(head / (a + b), "added the speeds"), (head / b, "used the car's speed alone"), (key + F(delay, 60), "measured from the van's start"),
               (F(delay, 60) * F(b, b - a), "scaled the delay by the car's speed")],
              [f"Van's lead = {a} × {nf(F(delay, 60))} = {nf(head)} km", f"Gain = {b} − {a} = {b - a} km/h ⇒ {hm(key)}"], "Chase time = lead/(v₂ − v₁)",
              "Count from when the chaser starts.", fmt=hm)
    for d, a, b in [(300, 60, 40), (420, 55, 65), (360, 50, 70), (480, 75, 45)]:
        key = F(d * a, a + b)
        X.mcq(M, 1, "L2", f"Two buses start at the same time from towns P and Q, {d} km apart, and head towards each other at {a} km/h (from P) and "
              f"{b} km/h (from Q). How far from P do they meet?", key,
              [(F(d, 2), "assumed they meet halfway"), (F(d * b, a + b), "measured from Q"), (F(d * a, b), "divided by the other speed only"),
               (F(d * a, a + b) / 2, "halved the distance")],
              [f"Time = {d}/{a + b} = {hm(F(d, a + b))}", f"From P = {a} × {nf(F(d, a + b))} = {nf(key)} km"], "Split d in the ratio of speeds",
              "The faster bus covers more.", fmt=n, unit=KM)
    for d, a, b, lag, st in [(220, 40, 50, 1, 8), (300, 50, 75, 1, 7), (270, 36, 54, 2, 6), (390, 60, 50, 1, 9)]:
        t2 = F(d - a * lag, a + b)
        key = st + lag + t2
        p, q = nm(2)
        X.mcq(M, 1, "L2", f"{p} leaves town A at {clock(st)} towards town B, {d} km away, at {a} km/h. {q} leaves B at {clock(st + lag)} towards A at "
              f"{b} km/h. At what time do they meet?", clock(key),
              [(clock(st + F(d, a + b)), "ignored the later start"), (clock(st + lag + F(d, a + b)), "did not count the head start"),
               (clock(st + F(d - a * lag, a + b)), "measured from the first start"), (clock(key + F(1, 2)), "added half an hour")],
              [f"By {clock(st + lag)}, {p} has gone {a * lag} km; gap = {d - a * lag} km", f"Closing at {a + b} km/h ⇒ {hm(t2)} more", f"Meet at {clock(key)}"],
              "Close the head start, then use the closing speed", "Times are measured on the clock, not from one start.")
    # B2 · L2
    for t1, t2 in [(9, 4), (16, 9), (25, 16), (4, 25)]:
        p, q = nm(2)
        X.mcq(M, 2, "L2", f"{p} and {q} start at the same time towards each other. After they meet, {p} needs {t1} more hours and {q} {t2} more "
              f"hours to reach the other's starting point. What is the ratio of {p}'s speed to {q}'s?", rt(math.isqrt(t2), math.isqrt(t1)),
              [(rt(t1, t2), "used the times directly"), (rt(t2, t1), "inverted the times without square roots"), (rt(math.isqrt(t1), math.isqrt(t2)), "took roots the wrong way round"),
               (rt(t1 + t2, t2), "added the times")],
              [f"a : b = √(t_b) : √(t_a) = √{t2} : √{t1}", f"= {rt(math.isqrt(t2), math.isqrt(t1))}"], "Speeds ∝ √(other's remaining time)",
              "The one with less time left is the faster one.")
    for a, b, gap in [(50, 80, 90), (40, 60, 60), (45, 75, 80), (36, 54, 100)]:
        head = a * F(gap, 60)
        t = head / (b - a)
        key = b * t
        X.mcq(M, 2, "L2", f"Car A leaves a city at {a} km/h. {gap} minutes later car B leaves the same city on the same highway at {b} km/h. How far "
              f"from the city does B overtake A?", key,
              [(head, "gave A's lead"), (a * t, "gave A's distance after B starts"), (head + a * t + head, "counted the lead twice"),
               (b * F(gap, 60), "used the delay as the chase time")],
              [f"A's lead = {nf(head)} km; gain {b - a} km/h ⇒ {hm(t)}", f"B travels {b} × {nf(t)} = {nf(key)} km"], "Overtake point = chaser speed × chase time",
              "The answer is distance from the city, not the lead.", fmt=n, unit=KM)
    # B2 · L3
    for p_, q_ in [(30, 20), (45, 25), (24, 12), (40, 35)]:
        d = 3 * p_ - q_
        p, q = nm(2)
        X.mcq(M, 2, "L3", f"{p} and {q} cycle towards each other from towns X and Y and first meet {p_} km from X. Each rides on to the far town, turns "
              f"at once and heads back; they meet again {q_} km from Y. How far apart are X and Y?", d,
              [(p_ + q_, "added the two distances"), (2 * p_ + q_, "counted only two joint trips"), (3 * p_ + q_, "added the second distance"),
               (2 * (p_ + q_), "doubled the sum")],
              [f"First meeting: together they cover 1 × XY; {p} rides {p_} km", f"Second meeting: together 3 × XY ⇒ {p} rides {3 * p_} km = XY + {q_}",
               f"XY = {3 * p_} − {q_} = {d} km"], "Second meeting after 3 × the distance", "By the second meeting each has ridden three times the first leg.",
              fmt=n, unit=KM)
    for d, a, b, dog in [(12, 4, 2, 9), (20, 6, 4, 15), (15, 3, 2, 8), (24, 5, 7, 18)]:
        T = F(d, a + b)
        X.mcq(M, 2, "L3", f"Two hikers {d} km apart walk towards each other at {a} km/h and {b} km/h. A dog runs back and forth between them at "
              f"{dog} km/h until they meet. How far does the dog run?", dog * T,
              [(d, "gave the starting gap"), (dog * F(d, abs(a - b)), "used the difference of the hikers' speeds"), (dog * F(d, max(a, b)), "timed only the faster hiker"),
               (F(dog * d, a + b + dog), "added the dog to the closing speed")],
              [f"Time until they meet = {d}/{a + b} = {hm(T)}", f"Dog runs {dog} × {nf(T)} = {nf(dog * T)} km"], "Total time × the dog's speed",
              "Do not trace each leg; only the total time matters.", fmt=n, unit=KM)
    # B3 · L3 (TITA ×2)
    for i, (a, b, x) in enumerate([(50, 40, 30), (60, 45, 45), (72, 48, 72), (55, 45, 40)]):
        t = F(x, a - b)
        d = t * (a + b)
        stem = (f"Two trains leave stations M and N at the same time and run towards each other at {a} km/h and {b} km/h. When they meet, one has "
                f"travelled {x} km more than the other. How far apart are M and N (in km)?")
        steps = [f"Extra distance = ({a} − {b})t = {x} ⇒ t = {nf(t)} h", f"MN = ({a} + {b}) × {nf(t)} = {nf(d)} km"]
        frm, trap = "Use the speed gap for the extra distance, the sum for the total", "The extra distance comes from the difference of speeds."
        if i < 2:
            X.tita(M, 3, "L3", stem, d, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, d, [(x * (a + b) // 10, "scaled the extra by a tenth of the closing speed"), (a * t, "gave the faster train's distance"),
                                        (2 * x, "doubled the extra"), (x * F(a + b, a), "divided by the faster speed")], steps, frm, trap, fmt=n, unit=KM)
    for a, s1, s2, catch in [(48, 9, F(21, 2), F(29, 2)), (40, 8, 9, 13), (60, 7, F(17, 2), F(23, 2)), (54, 6, F(22, 3), F(31, 3))]:
        dist = a * (catch - s1)
        v = dist / (catch - s2)
        X.mcq(M, 3, "L3", f"Car A leaves at {clock(s1)} at {a} km/h. Car B leaves the same place at {clock(s2)} on the same road and draws level with "
              f"A at {clock(catch)}. What is B's speed?", v,
              [(dist / (catch - s1), "used A's driving time for B"), (a * (catch - s2) / (catch - s1) + a / 2, "scaled A's speed the wrong way"), (a + a * (s2 - s1), "added the delay times A's speed"),
               (dist / (catch - s2) + (s2 - s1) * 10, "added ten km/h per hour of delay")],
              [f"A drives {hm(catch - s1)} ⇒ {nf(dist)} km", f"B covers it in {hm(catch - s2)} ⇒ {spd(v)}"], "Same distance at the meeting point",
              "B drives for less time than A.", fmt=spd)


# ════════════════════════ Trains ════════════════════════
def tr():
    M = TR
    for L, v in [(240, 72), (150, 54), (360, 81), (175, 45)]:
        key = F(L) / (v * TO_MS)
        X.mcq(M, 1, "L1", f"A {L} m train runs at {v} km/h. How long does it take to pass a signal post?", key,
              [(F(L, v), "did not convert km/h to m/s"), (F(L) / (v * F(18, 5)), "converted the wrong way"), (2 * key, "doubled the length"),
               (F(L) * 60 / (v * 1000), "converted to minutes")],
              [f"{v} km/h = {nf(v * TO_MS)} m/s", f"Time = {L}/{nf(v * TO_MS)} = {secs(key)}"], "Time = length/speed (in m/s)",
              "Passing a post means covering only the train's length.", fmt=secs)
    for L, P, v in [(200, 300, 90), (180, 270, 54), (225, 375, 120), (160, 340, 72)]:
        vs = v * TO_MS
        X.mcq(M, 1, "L1", f"A {L} m train at {v} km/h crosses a {P} m platform. How long does the crossing take?", (L + P) / vs,
              [(P / vs, "used only the platform"), (L / vs, "used only the train"), (F(L + P, v), "did not convert km/h to m/s"), ((P - L) / vs, "subtracted the lengths")],
              [f"Distance = {L} + {P} = {L + P} m", f"Speed = {nf(vs)} m/s ⇒ {secs((L + P) / vs)}"], "Platform: (train + platform)/speed",
              "The train must clear the whole platform.", fmt=secs)
    for L1, L2, v1, v2 in [(150, 200, 60, 66), (210, 240, 48, 60), (300, 240, 80, 82), (180, 180, 40, 32)]:
        rel = (v1 + v2) * TO_MS
        X.mcq(M, 1, "L2", f"Trains of {L1} m and {L2} m run on parallel tracks in opposite directions at {v1} km/h and {v2} km/h. How long do they take "
              f"to pass each other completely?", (L1 + L2) / rel,
              [((L1 + L2) / (abs(v1 - v2) * TO_MS), "used the difference of speeds"), (L1 / rel, "used one train's length"), (F(L1 + L2, v1 + v2), "did not convert to m/s"),
               ((L1 + L2) / (max(v1, v2) * TO_MS), "used the faster train alone")],
              [f"Relative speed = {v1 + v2} km/h = {nf(rel)} m/s", f"Time = {L1 + L2}/{nf(rel)} = {secs((L1 + L2) / rel)}"], "Opposite: (L₁ + L₂)/(v₁ + v₂)",
              "Both lengths must pass.", fmt=secs)
    for L1, L2, v1, v2 in [(180, 120, 72, 54), (150, 100, 80, 62), (240, 210, 100, 64), (220, 180, 96, 60)]:
        rel = (v1 - v2) * TO_MS
        X.mcq(M, 1, "L2", f"A {L1} m express at {v1} km/h overtakes a {L2} m train running at {v2} km/h on the next track in the same direction. How "
              f"long does the overtaking take?", (L1 + L2) / rel,
              [((L1 + L2) / ((v1 + v2) * TO_MS), "added the speeds"), (L1 / rel, "used the express's length only"), (F(L1 + L2, v1 - v2), "did not convert to m/s"),
               (L2 / rel, "used the slower train's length only")],
              [f"Relative speed = {v1 - v2} km/h = {nf(rel)} m/s", f"Time = {L1 + L2}/{nf(rel)} = {secs((L1 + L2) / rel)}"], "Same direction: (L₁ + L₂)/(v₁ − v₂)",
              "Overtaking uses the speed difference.", fmt=secs)
    # B2 · L2
    for P, t1, t2 in [(240, 12, 28), (300, 10, 25), (360, 15, 33), (210, 9, 23)]:
        v = F(P, t2 - t1)
        L = v * t1
        X.mcq(M, 2, "L2", f"A train passes a lamp post in {t1} seconds and a {P} m platform in {t2} seconds. How long is the train?", L,
              [(F(P * t1, t2), "scaled the platform by the time ratio"), (v, "gave the speed in m/s"), (L + P, "added the platform"), (P - L, "subtracted from the platform")],
              [f"Extra {t2 - t1} s covers the platform ⇒ speed = {P}/{t2 - t1} = {nf(v)} m/s", f"Length = {nf(v)} × {t1} = {nf(L)} m"],
              "The time difference covers the platform alone", "The post time gives the train's length.", fmt=n, unit=M_)
    for L, w, t, dirn in [(220, 18, 22, "same"), (180, 9, 12, "opposite"), (300, 6, 20, "same"), (240, 36, 8, "opposite")]:
        rel = F(L, t)
        v = rel + w * TO_MS if dirn == "same" else rel - w * TO_MS
        X.mcq(M, 2, "L2", f"A {L} m train passes a cyclist riding at {w} km/h in the {dirn} direction in {t} seconds. What is the train's speed?",
              v * F(18, 5),
              pos([(rel * F(18, 5), "gave the relative speed"), ((rel - w * TO_MS if dirn == "same" else rel + w * TO_MS) * F(18, 5), "used the wrong direction"),
                   (rel, "left the answer in m/s"), (rel * F(18, 5) + w * 2, "added the cyclist twice")]),
              [f"Relative speed = {L}/{t} = {nf(rel)} m/s", f"Train = {nf(rel)} {'+' if dirn == 'same' else '−'} {nf(w * TO_MS)} = {nf(v)} m/s = {spd(v * F(18, 5))}"],
              "Same direction: v − w; opposite: v + w", "Undo the cyclist's speed in the right direction.", fmt=spd)
    # B2 · L3
    for L1, L2, to, ts in [(150, 250, 10, 50), (200, 200, 8, 40), (180, 120, 10, 30), (160, 140, 10, 50)]:
        S, D = F(L1 + L2, to), F(L1 + L2, ts)
        fast = (S + D) / 2
        X.mcq(M, 2, "L3", f"Trains {L1} m and {L2} m long pass each other in {to} seconds when running in opposite directions and in {ts} seconds when "
              f"running the same way. What is the faster train's speed?", fast * F(18, 5),
              [((S - D) / 2 * F(18, 5), "gave the slower train's speed"), (S * F(18, 5), "gave the sum of speeds"), (fast, "left the answer in m/s"),
               (D * F(18, 5), "gave the difference of speeds")],
              [f"Sum = {L1 + L2}/{to} = {nf(S)} m/s; difference = {L1 + L2}/{ts} = {nf(D)} m/s", f"Faster = ({nf(S)} + {nf(D)})/2 = {nf(fast)} m/s = {spd(fast * F(18, 5))}"],
              "Sum and difference of speeds from the two crossings", "Convert to km/h at the end.", fmt=spd)
    for w1, t1, w2, t2 in [(3, 9, 21, 15), (9, 8, 18, 12), (F(27, 5), 10, F(54, 5), 12), (F(36, 5), 6, F(72, 5), 8)]:
        a, b = w1 * TO_MS, w2 * TO_MS
        v = (t1 * a + t2 * b) / (t2 - t1)
        L = t1 * (v + a)
        X.mcq(M, 2, "L3", f"A train passes a walker coming towards it at {nf(w1)} km/h in {t1} seconds, and a cyclist going its way at {nf(w2)} km/h in "
              f"{t2} seconds. How long is the train?", L,
              [(t1 * v, "ignored the walker's speed"), (t2 * v, "ignored the cyclist's speed"), (t2 * (v + b), "added the cyclist's speed"),
               (F(t1 + t2, 2) * v, "averaged the two times")],
              [f"L = {t1}(v + {nf(a)}) = {t2}(v − {nf(b)})", f"v = {nf(v)} m/s ⇒ L = {nf(L)} m"], "Equate the two expressions for the length",
              "Approaching adds speeds; same direction subtracts.", fmt=n, unit=M_)
    # B3 · L3 (TITA ×2)
    for i, (d, L1, L2, v1, v2) in enumerate([(900, 150, 150, 54, 54), (2000, 200, 300, 72, 108), (1350, 200, 250, 81, 81), (2580, 240, 180, 90, 126)]):
        rel = (v1 + v2) * TO_MS
        key = (d + L1 + L2) / rel
        stem = (f"Two trains, {L1} m and {L2} m long, run towards each other on parallel tracks at {v1} km/h and {v2} km/h. Their fronts are {d} m "
                f"apart. In how many seconds will they have completely passed each other?")
        steps = [f"Distance to close = {d} + {L1} + {L2} = {d + L1 + L2} m", f"Relative speed = {nf(rel)} m/s ⇒ {secs(key)}"]
        frm, trap = "Gap + both lengths, at the summed speed", "The trains must close the gap and then clear each other."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [(d / rel, "stopped when the fronts met"), ((d + L1) / rel, "added one length only"), (F(d + L1 + L2, v1 + v2), "did not convert to m/s")],
                  steps, frm, trap, fmt=secs)
    for L1, v, L2, t in [(300, 72, 200, 50), (250, 90, 350, 60), (180, 63, 270, 90), (220, 81, 330, 110)]:
        rel = F(L1 + L2, t)
        g = v * TO_MS - rel
        X.mcq(M, 3, "L3", f"A {L1} m train at {v} km/h overtakes a {L2} m goods train on the next track in {t} seconds. What is the goods train's speed?",
              g * F(18, 5),
              pos([(rel * F(18, 5), "gave the relative speed"), ((v * TO_MS + rel) * F(18, 5), "added the relative speed"), (g, "left the answer in m/s"),
                   (v - rel * F(18, 5) / 2, "halved the relative speed"), (F(L2, t) * F(18, 5), "used only the goods train's length")]),
              [f"Relative = {L1 + L2}/{t} = {nf(rel)} m/s", f"Goods = {nf(v * TO_MS)} − {nf(rel)} = {nf(g)} m/s = {spd(g * F(18, 5))}"],
              "Overtaking: relative speed = v₁ − v₂", "Subtract the relative speed from the faster train's speed.", fmt=spd)


def times(k):
    k = F(k)
    return {2: "twice", 3: "three times", 4: "four times"}.get(k, f"{fr(k) if k.denominator > 2 else n(k)} times")


def rt(*xs):
    xs = [F(x) for x in xs]
    lc = math.lcm(*[x.denominator for x in xs])
    ints = [int(x * lc) for x in xs]
    g = math.gcd(*ints)
    return " : ".join(str(i // g) for i in ints)


for fn in (as_, bs, rc, rs_, tr):
    fn()
X.finish()
