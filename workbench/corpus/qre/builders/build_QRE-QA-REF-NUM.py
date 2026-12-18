"""QRE-QA-REF-NUM builder (QA-REF-1): Number System — 8 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every stem, figure and
distractor here is original. Each distractor carries the error that produces it. Calendar facts are
computed with the standard library, never typed by hand.
"""
import os as _os, sys
import datetime as _dt
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qaref_common import *  # noqa: F401,F403

X = RefBatch("NUM")
nm = Names(13)

CC = "clocks-and-calendars"
LH = "qa-lcm-hcf-and-divisibility-bad12219"
SA = "qa-number-series-arithmetic-and-difference-patterns-130693e5"
SM = "qa-number-series-multiplicative-and-mixed-patterns-340f34bd"
PC = "permutations-and-combinations"
RF = "qa-remainders-and-factors-0faad1db"
CN = "qa-sets-of-consecutive-and-patterned-numbers-57029c73"
WT = "qa-wrong-term-series-af3f2c81"

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def nf(x):
    x = F(x)
    return n(x) if (x * 100).denominator == 1 else fr(x)


def mx(x):
    x = F(x)
    if x.denominator == 1:
        return n(x)
    w = x.numerator // x.denominator
    return f"{w} {fr(x - w)}" if w else fr(x)


def deg(x):
    return mx(x) + "°"


def pos(cands):
    return [c for c in cands if isinstance(c[0], str) or c[0] > 0]


def clock(mins):
    """Minutes after midnight → '8:05 PM' (wraps past midnight)."""
    mins = F(mins)
    assert mins.denominator == 1
    m = int(mins) % (24 * 60)
    hh, mm = divmod(m, 60)
    return f"{hh % 12 or 12}:{mm:02d} {'AM' if hh < 12 else 'PM'}"


def hms(sec):
    h, r = divmod(int(sec), 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}"


def series(ts):
    return ", ".join(n(t) for t in ts)


def ndiv(k):
    return sum(1 for d in range(1, k + 1) if k % d == 0)


def sigma(k):
    return sum(d for d in range(1, k + 1) if k % d == 0)


def pf(k):
    out, p = {}, 2
    while p * p <= k:
        while k % p == 0:
            out[p] = out.get(p, 0) + 1
            k //= p
        p += 1
    if k > 1:
        out[k] = out.get(k, 0) + 1
    return out


def pfs(k):
    return " × ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(pf(k).items()))


def is_leap(y):
    return (y % 4 == 0 and y % 100 != 0) or y % 400 == 0


def dstr(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


# ════════════════════════ Clocks and calendars ════════════════════════
def cc():
    M = CC
    # B1 · L1
    for h, m in [(2, 50), (8, 15), (11, 20), (4, 36)]:
        raw = abs(F(30 * h) - F(11, 2) * m)
        key = min(raw, 360 - raw)
        X.mcq(M, 1, "L1", f"A clock shows {h}:{m:02d}. How large is the smaller angle between its hour and minute hands?", deg(key),
              [(deg(min(abs(30 * h - 6 * m), 360 - abs(30 * h - 6 * m))), "kept the hour hand on the hour mark"), (deg(360 - key), "gave the reflex angle"),
               (deg(min(abs(30 * h - 5 * m), 360 - abs(30 * h - 5 * m))), "used 5° per minute for the minute hand"), (deg(key / 2), "halved the angle")],
              [f"Hour hand: 30 × {h} + {m}/2 = {n(30 * h + F(m, 2))}°; minute hand: 6 × {m} = {6 * m}°", f"Difference = {n(raw)}° ⇒ smaller angle {deg(key)}"],
              "θ = |30H − 5.5M|", "The hour hand moves 0.5° every minute.", kind="numerical")
    for d0, N in [(2, 100), (5, 250), (0, 75), (4, 333)]:
        key = DAYS[(d0 + N) % 7]
        X.mcq(M, 1, "L1", f"Today is {DAYS[d0]}. Which day of the week falls {N} days from today?", key,
              [(DAYS[(d0 + N - 1) % 7], "counted today as day 1"), (DAYS[(d0 - N) % 7], "counted backwards"), (DAYS[(d0 + N + 1) % 7], "added one day too many"),
               (DAYS[d0], "assumed whole weeks")],
              [f"{N} = 7 × {N // 7} + {N % 7}", f"{DAYS[d0]} + {N % 7} days = {key}"], "Only the odd days (N mod 7) move the weekday", "Whole weeks change nothing.")
    # B1 · L2
    for h in [4, 7, 2, 9]:
        key = F(60 * h, 11)
        fm = lambda v: f"{mx(v)} minutes past {h}"
        X.mcq(M, 1, "L2", f"Between {h} and {h + 1} o'clock, the hour and minute hands overlap once. When?", fm(key),
              [(fm(5 * h), "ignored the hour hand's movement"), (fm(F(60 * (h + 1), 11)), "used the next hour"), (fm(F(60 * h, 12)), "divided by 12 instead of 11"),
               (fm(5 * h + h), "added one minute per hour")],
              [f"Minute hand must gain {30 * h}° at 5.5° per minute", f"t = {30 * h}/5.5 = {mx(key)} minutes"], "Together at 60H/11 minutes past H",
              "The minute hand gains only 5.5° a minute.", kind="numerical")
    for (y, mo, dd), k in [((2025, 3, 15), 3), ((2026, 8, 15), 2), ((2027, 1, 26), 5), ((2029, 10, 2), 4)]:
        a = _dt.date(y, mo, dd)
        b = _dt.date(y + k, mo, dd)
        key = DAYS[b.weekday()]
        span = (b - a).days
        leaps = span - 365 * k
        X.mcq(M, 1, "L2", f"{dstr(a)} was a {DAYS[a.weekday()]}. What day of the week is {dstr(b)}?", key,
              [(DAYS[(a.weekday() + k) % 7], "ignored the leap day"), (DAYS[(a.weekday() + k + leaps + 1) % 7], "counted one leap day too many"),
               (DAYS[(a.weekday() - k - leaps) % 7], "counted backwards"), (DAYS[(a.weekday() + k + leaps - 1) % 7], "counted one day short"), (DAYS[(a.weekday() + 2 * k) % 7], "treated every year as a leap year"),
               (DAYS[(a.weekday() + k + leaps + 2) % 7], "counted two days too many")],
              [f"{k} years = {k} odd days + {leaps} leap day{'s' if leaps != 1 else ''}", f"{DAYS[a.weekday()]} + {(k + leaps) % 7} = {key}"],
              "Ordinary year: 1 odd day; leap year: 2", "29 February counts only if it falls inside the span.")
    # B2 · L2
    for s, g, T in [(8, 5, 12), (6, 4, 15), (9, 6, 10), (5, 2, 15)]:
        shown = s * 60 + T * (60 + g)
        key = (s + T) * 60
        X.mcq(M, 2, "L2", f"A clock set right at {clock(s * 60)} runs {g} minutes fast every hour. Later the same day it shows {clock(shown)}. What is the correct time then?",
              clock(key),
              [(clock(shown - g * (shown - s * 60) // 60), "took the gain per clock hour"), (clock(shown + g * T), "added the gain"), (clock(shown - g), "removed one hour's gain"),
               (clock(shown - 60), "took off a full hour")],
              [f"Each true hour, the clock shows {60 + g} minutes", f"Clock advanced {n(F(shown - s * 60, 60))} h ⇒ true {n(F(shown - s * 60, 60 + g))} h", f"Correct time = {clock(key)}"],
              "True time = clock time × 60/(60 + g)", "The gain accrues per true hour, not per clock hour.")
    for y in [2025, 2026, 2027, 2029]:
        key = next(z for z in range(y + 1, y + 40) if _dt.date(z, 1, 1).weekday() == _dt.date(y, 1, 1).weekday() and is_leap(z) == is_leap(y))
        X.mcq(M, 2, "L2", f"The calendar for {y} will next be usable again in which year?", key,
              [(y + 28, "assumed a 28-year cycle every time"), (y + 7, "added one year per weekday"), (y + 6 if key != y + 6 else y + 11, "used the gap for a different leap position"),
               (y + 5, "counted ordinary years only")],
              [f"Add odd days year by year from {y} until the total is a multiple of 7 and the leap status matches", f"Next match: {key}"],
              "Same 1 January weekday and same leap status", "A leap year in between adds 2 odd days.", fmt=str)
    # B2 · L3
    for h in [4, 7, 2, 9]:
        ts = sorted(t for t in (F(60 * h - 180, 11), F(60 * h + 180, 11)) if 0 <= t < 60)
        key = ts[0]
        fm = lambda v: f"{mx(v)} minutes past {h}"
        oth = ts[1] if len(ts) > 1 else F(60 * h + 180, 11) - 60 if F(60 * h + 180, 11) >= 60 else F(60 * h - 180, 11) + 60
        X.mcq(M, 2, "L3", f"Between {h} and {h + 1} o'clock, when are the hands of a clock first at right angles?", fm(key),
              pos([(fm(F(60 * h, 11)), "found when the hands coincide"), (fm(5 * h + 15), "ignored the hour hand's movement"), (fm(oth), "took the other sign in the formula")
                   if 0 <= oth < 60 else (fm(5 * h + 15 + 1), "added a minute per quarter"), (fm(F(60 * h + 360, 11)) if F(60 * h + 360, 11) < 60 else fm(F(60 * h, 12)),
                                                                                              "solved for opposite hands")]),
              [f"Need |{30 * h} − 5.5t| = 90", f"t = (60 × {h} ∓ 180)/11 ⇒ first at {mx(key)} minutes"], "|30H − 5.5M| = 90",
              "Check both signs; keep the earlier valid time.", kind="numerical")
    for what, ang, a, b in [("at right angles", (90, 270), 1, 5), ("pointing in opposite directions", (180,), 2, 10), ("together", (0,), 1, 11), ("at right angles", (90, 270), 7, 11)]:
        cnt = 0
        for k in range(0, 40):
            for g in ang:
                t = F(g + 360 * k, 11) * 2
                if a * 60 < t < b * 60:
                    cnt += 1
        hrs_ = b - a
        X.mcq(M, 2, "L3", f"How often do the two hands of a clock stand {what} strictly between {a} PM and {b} PM? Give the count.", cnt,
              [(hrs_ * len(ang), f"assumed {len(ang)} per hour"), (cnt + 1, "counted a boundary instant"), (cnt - 1, "missed one occurrence"), (hrs_ * 2, "assumed two per hour"), (cnt + 2, "counted both boundary instants")],
              [f"The minute hand gains 360° every 12/11 h", f"Instants in ({a}, {b}) PM: {cnt}"], "Relative speed 5.5°/min ⇒ one lap every 65 5/11 min",
              "Occurrences per hour are slightly fewer than the angle count suggests.", fmt=n)
    # B3 · L3
    for L, shown_h, true_h, d0, sh in [(16, 89, 90, 0, 8), (24, 59, 60, 1, 9), (48, 58, 60, 2, 6), (36, 78, 80, 3, 7)]:
        assert F(shown_h * 1440, 1440 - L) == true_h
        st = d0 * 1440 + sh * 60

        def dt_(mins):
            mins = int(mins)
            return f"{DAYS[(mins // 1440) % 7]}, {clock(mins % 1440)}"
        X.mcq(M, 3, "L3", f"A watch loses {L} minutes every 24 hours. It is set right at {dt_(st)}. What is the correct time when the watch next reads {dt_(st + shown_h * 60).split(', ')[1]} "
              f"on {dt_(st + shown_h * 60).split(', ')[0]}?", dt_(st + true_h * 60),
              [(dt_(st + shown_h * 60), "took the watch reading as correct"), (dt_(st + shown_h * 60 - (true_h - shown_h) * 60), "subtracted the loss"),
               (dt_(st + shown_h * 60 + L * shown_h // 24), "added the loss per shown day only"), (dt_(st + (true_h + 1) * 60), "added an extra hour")],
              [f"Watch shows {1440 - L} min per true 1,440 min", f"Shown {shown_h} h ⇒ true {shown_h} × 1440/{1440 - L} = {true_h} h", f"Correct: {dt_(st + true_h * 60)}"],
              "True elapsed = shown × 1440/(1440 − loss)", "A slow watch's reading lags the true time.")
    for i, (a, b, wd) in enumerate([((2030, 1, 1), (2030, 12, 31), 4), ((2031, 3, 1), (2032, 2, 29), 6), ((2026, 1, 1), (2027, 12, 31), 0), ((2028, 1, 1), (2028, 12, 31), 5)]):
        A, B = _dt.date(*a), _dt.date(*b)
        days = (B - A).days + 1
        key = sum(1 for k in range(days) if (A + _dt.timedelta(k)).weekday() == wd)
        stem = f"{dstr(A)} is a {DAYS[A.weekday()]}. How many {DAYS[wd]}s are there from {dstr(A)} to {dstr(B)}, both days included?"
        steps = [f"Span = {days} days = {days // 7} weeks + {days % 7} days", f"The extra {days % 7} days run from {DAYS[A.weekday()]}", f"{DAYS[wd]}s = {key}"]
        frm, trap = "Whole weeks give one of each day; the remainder days give one more", "Check which weekdays the leftover days cover."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [(days // 7 if days // 7 != key else key - 1, "ignored the leftover days" if days // 7 != key else "dropped a partial week"),
                                         (days // 7 + 1 if days // 7 + 1 != key else key + 1, "counted a leftover day that does not occur"), (key + 2, "counted both end dates again"),
                                         (key - 2, "dropped both end dates")], steps, frm, trap, fmt=n)


# ════════════════════════ LCM, HCF, divisibility ════════════════════════
def lh():
    M = LH
    # B1 · L1
    for a, b, c in [(12, 18, 30), (16, 24, 40), (14, 21, 35), (9, 15, 25)]:
        key = math.lcm(a, b, c)
        X.mcq(M, 1, "L1", f"Which is the smallest number that {a}, {b} and {c} all divide exactly?", key,
              [(a * b * c, "multiplied all three"), (math.gcd(a, b, c), "gave the HCF"), (math.lcm(a, b), "missed the third number"), (2 * key, "doubled the LCM")],
              [f"{a} = {pfs(a)}, {b} = {pfs(b)}, {c} = {pfs(c)}", f"Highest powers: {pfs(key)} = {n(key)}"], "LCM = product of highest prime powers",
              "The product is a common multiple, not the least.", fmt=n)
    for g, r, ks in [(17, 5, (7, 11, 15)), (23, 4, (5, 8, 13)), (19, 7, (6, 10, 17)), (29, 3, (4, 9, 11))]:
        xs = [g * k + r for k in ks]
        assert math.gcd(*ks) == 1 and math.gcd(*[x - r for x in xs]) == g
        X.mcq(M, 1, "L1", f"What is the largest number that leaves remainder {r} when it divides {xs[0]}, {xs[1]} and {xs[2]}?", g,
              [(math.gcd(*xs), "forgot to remove the remainder"), (math.gcd(*[x + r for x in xs]), "added the remainder"), (g + r, "added the remainder to the divisor"),
               (g * 2, "doubled the HCF")],
              [f"Subtract {r}: {', '.join(str(x - r) for x in xs)}", f"HCF = {g}"], "Largest divisor leaving r = HCF of (x − r)",
              "Strip the remainder before taking the HCF.", fmt=n)
    # B1 · L2
    for a, b, c, r in [(6, 8, 15, 4), (9, 12, 20, 7), (10, 14, 35, 3), (8, 18, 27, 5)]:
        L = math.lcm(a, b, c)
        X.mcq(M, 1, "L2", f"Find the least number that leaves remainder {r} on division by each of {a}, {b} and {c}.", L + r,
              [(L - r, "subtracted the remainder"), (L, "ignored the remainder"), (a * b * c + r, "used the product"), (2 * L + r, "took the second multiple")],
              [f"LCM({a}, {b}, {c}) = {L}", f"Least number = {L} + {r} = {L + r}"], "Same remainder r ⇒ LCM + r", "The remainder is added, not subtracted.", fmt=n)
    for N_, k in [(8439, 23), (5617, 19), (9202, 31), (7364, 27)]:
        key = (-N_) % k
        assert key not in (0, N_ % k)
        X.mcq(M, 1, "L2", f"What is the least number to be added to {n(N_)} so that the sum is divisible by {k}?", key,
              [(N_ % k, "gave the remainder instead"), (k, "added the divisor"), (key + k, "added one divisor too many"), (k - key + 1, "subtracted from the divisor plus one")],
              [f"{n(N_)} = {k} × {N_ // k} + {N_ % k}", f"Add {k} − {N_ % k} = {key}"], "To add: divisor − remainder", "The remainder is what to subtract, not add.", fmt=n)
    # B2 · L2
    for a, b, c, (hh, mm) in [(48, 72, 108, (8, 20)), (36, 45, 60, (9, 15)), (40, 56, 70, (7, 42)), (30, 75, 105, (6, 5))]:
        L = math.lcm(a, b, c)
        base = hh * 3600 + mm * 60
        X.mcq(M, 2, "L2", f"Three traffic signals turn green every {a} s, {b} s and {c} s. They turned green together at {hh}:{mm:02d}:00 AM. When will they next turn green together?",
              hms(base + L) + " AM",
              [(hms(base + math.gcd(a, b, c)) + " AM", "used the HCF"), (hms(base + a + b + c) + " AM", "added the intervals"), (hms(base + 2 * L) + " AM", "skipped one meeting"),
               (hms(base + math.lcm(a, b)) + " AM", "ignored the third signal")],
              [f"LCM({a}, {b}, {c}) = {L} s = {L // 60} min {L % 60} s", f"Next together at {hms(base + L)} AM"], "Next coincidence after LCM of the intervals",
              "Use the LCM, not the HCF, of the intervals.")
    for fs in [(F(2, 3), F(4, 9), F(8, 15)), (F(3, 8), F(9, 16), F(15, 4)), (F(5, 12), F(10, 9), F(4, 3)), (F(7, 10), F(14, 15), F(21, 25))]:
        nu, de = [f.numerator for f in fs], [f.denominator for f in fs]
        key = F(math.lcm(*nu), math.gcd(*de))
        X.mcq(M, 2, "L2", f"Find the LCM of {', '.join(fr(f) for f in fs)}.", key,
              [(F(math.gcd(*nu), math.lcm(*de)), "used the HCF formula"), (F(math.lcm(*nu), math.lcm(*de)), "took the LCM of the denominators"),
               (F(math.gcd(*nu), math.gcd(*de)), "took the HCF of the numerators"), (key * 2, "doubled the result")],
              [f"LCM of numerators = {math.lcm(*nu)}", f"HCF of denominators = {math.gcd(*de)}", f"LCM = {fr(key)}"], "LCM of fractions = LCM(numerators)/HCF(denominators)",
              "The denominators take the HCF, not the LCM.", fmt=fr)
    # B2 · L3
    for h, l in [(12, 720), (8, 1680), (10, 360), (18, 3960)]:
        m = l // h
        k = len(pf(m))
        key = 2 ** (k - 1)
        X.mcq(M, 2, "L3", f"How many pairs of natural numbers have HCF {h} and LCM {n(l)}?", key,
              [((ndiv(m) + 1) // 2, "counted every factor pair, not co-prime ones"), (2 ** k, "counted ordered pairs"), (k, "counted one pair per prime"), (ndiv(m), "counted every divisor"), (key - 1, "left out the pair that uses 1")],
              [f"Numbers = {h}a, {h}b with a × b = {m}, a and b co-prime", f"{m} = {pfs(m)} has {k} distinct primes ⇒ {key} pairs"], "Co-prime splits of LCM/HCF: 2^(k − 1)",
              "a and b must share no prime, or the HCF would grow.", fmt=n)
    for ds, rs in [((3, 4, 5), (2, 3, 4)), ((5, 6, 8), (2, 3, 5)), ((7, 9, 12), (3, 5, 8)), ((6, 10, 15), (1, 5, 10))]:
        d = ds[0] - rs[0]
        assert all(x - y == d for x, y in zip(ds, rs))
        L = math.lcm(*ds)
        X.mcq(M, 2, "L3", f"Find the least number that leaves remainders {rs[0]}, {rs[1]} and {rs[2]} on division by {ds[0]}, {ds[1]} and {ds[2]} respectively.", L - d,
              [(L + d, "added the common gap"), (L, "ignored the remainders"), (L + rs[0], "added the first remainder"), (L - rs[-1], "subtracted the last remainder")],
              [f"Each divisor − remainder = {d}", f"Least number = LCM − {d} = {L} − {d} = {L - d}"], "Constant (divisor − remainder) = k ⇒ LCM − k",
              "The number is k short of a common multiple.", fmt=n)
    # B3 · L3
    for a, r1, b, r2 in [(7, 3, 9, 5), (8, 5, 11, 2), (6, 1, 13, 9), (10, 7, 9, 4)]:
        L = a * b // math.gcd(a, b)
        N0 = next(x for x in range(1, L + 1) if x % a == r1 and x % b == r2)
        key = next(x for x in range(100, 100 + L) if x % L == N0 % L)
        X.mcq(M, 3, "L3", f"A number leaves remainder {r1} on division by {a} and remainder {r2} on division by {b}. What is the smallest three-digit such number?", key,
              pos([(N0, "gave the smallest such number"), (key + L, "skipped one cycle"), (L + r1, "added only the first remainder"), (L + r2, "added only the second remainder")]),
              [f"List numbers ≡ {r2} (mod {b}) until one is ≡ {r1} (mod {a}): {N0}", f"Solutions repeat every LCM = {L}", f"Smallest three-digit: {key}"],
              "General solution N₀ + k·LCM", "Find one solution, then step by the LCM.", fmt=n)
    for i, (N_, a, b, mode) in enumerate([(600, 4, 6, "or"), (1000, 6, 15, "neither"), (750, 9, 12, "or"), (900, 8, 12, "neither")]):
        A, B, C = N_ // a, N_ // b, N_ // math.lcm(a, b)
        either = A + B - C
        key = either if mode == "or" else N_ - either
        stem = (f"How many integers from 1 to {n(N_)} are divisible by {a} or {b}?" if mode == "or" else
                f"How many integers from 1 to {n(N_)} are divisible by neither {a} nor {b}?")
        steps = [f"⌊{N_}/{a}⌋ = {A}, ⌊{N_}/{b}⌋ = {B}, ⌊{N_}/{math.lcm(a, b)}⌋ = {C}", f"Divisible by {a} or {b}: {A} + {B} − {C} = {either}"] + \
                ([] if mode == "or" else [f"Neither: {N_} − {either} = {key}"])
        frm, trap = "|A ∪ B| = |A| + |B| − |A ∩ B|, with A ∩ B = multiples of the LCM", "The overlap uses the LCM, not the product."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            wr = (lambda e: e if mode == "or" else N_ - e)
            X.mcq(M, 3, "L3", stem, key, [(wr(A + B), "did not remove the overlap"), (wr(A + B - N_ // (a * b)), "used the product for the overlap"),
                                         (wr(A + B - 2 * C), "removed the overlap twice"), (wr(A), f"counted multiples of {a} only")], steps, frm, trap, fmt=n)


# ════════════════════════ Arithmetic and difference series ════════════════════════
def sa():
    M = SA
    # B1 · L1
    for s, d in [(13, 7), (95, -8), (6, 12), (210, -15)]:
        ts = [s + k * d for k in range(5)]
        key = s + 5 * d
        X.mcq(M, 1, "L1", f"Find the next term: {series(ts)}, ?", key,
              pos([(key + d, "skipped a term"), (key - 2 * d, "reversed the step"), (key + (1 if d > 0 else -1), "miscounted the gap by one"), (ts[-1] - d, "stepped backwards")]),
              [f"Common difference = {d}", f"{ts[-1]} + ({d}) = {key}"], "AP: add the common difference", "Check the sign of the difference.", fmt=n)
    for s, d0, k in [(3, 2, 2), (11, 3, 4), (20, 5, 3), (7, 1, 5)]:
        ts = [s]
        for j in range(4):
            ts.append(ts[-1] + d0 + j * k)
        key = ts[-1] + d0 + 4 * k
        X.mcq(M, 1, "L1", f"Find the next term: {series(ts)}, ?", key,
              [(ts[-1] + d0 + 3 * k, "repeated the last gap"), (key + k, "skipped a gap"), (ts[-1] * 2 - ts[-2], "treated it as an AP"), (key - 2 * k, "stepped the gap down")],
              [f"Gaps: {', '.join(str(d0 + j * k) for j in range(4))} (rising by {k})", f"Next gap {d0 + 4 * k} ⇒ {key}"], "Second differences constant",
              "When the gaps change, look at the gaps of the gaps.", fmt=n)
    # B1 · L2
    for f_, lab, n0 in [(lambda m: m * m + 1, "n² + 1", 1), (lambda m: m * m - 2, "n² − 2", 3), (lambda m: m * m + m, "n² + n", 1), (lambda m: m ** 3 + 1, "n³ + 1", 2)]:
        ts = [f_(m) for m in range(n0, n0 + 5)]
        key = f_(n0 + 5)
        X.mcq(M, 1, "L2", f"Find the next term: {series(ts)}, ?", key,
              [(2 * ts[-1] - ts[-2], "treated it as an AP"), (f_(n0 + 6), "skipped a term"), (ts[-1] + (ts[-1] - ts[-2]) + 1, "added one to the last gap"),
               (key - 2, "dropped the constant")],
              [f"Terms follow {lab} for n = {n0}, {n0 + 1}, …", f"n = {n0 + 5}: {key}"], "Test squares and cubes when gaps grow by odd numbers",
              "Name the rule before extending it.", fmt=n)
    for s, d0, k in [(7, 3, 3), (4, 2, 4), (15, 6, 2), (9, 5, 5)]:
        ts = [s]
        for j in range(5):
            ts.append(ts[-1] + d0 + j * k)
        hid = 3
        shown = [n(t) if j != hid else "?" for j, t in enumerate(ts)]
        key = ts[hid]
        X.mcq(M, 1, "L2", f"Find the missing term: {', '.join(shown)}", key,
              [(ts[2] + d0 + k, "repeated the previous gap"), ((ts[2] + ts[4]) // 2 + (1 if (ts[2] + ts[4]) % 2 else 0), "averaged the neighbours"),
               (ts[4] - (d0 + 4 * k), "used the wrong gap from the right"), (key + k, "overstepped by one rise")],
              [f"Gaps: {', '.join(str(d0 + j * k) for j in range(5))}", f"? = {ts[2]} + {d0 + 2 * k} = {key}"], "Use both neighbours to fix the gap pattern",
              "Check the answer against the term after it.", fmt=n)
    # B2 · L2
    for a, da, b, db in [(5, 4, 40, -5), (12, 7, 90, -9), (3, 6, 64, -8), (20, -3, 4, 5)]:
        ts = []
        for j in range(3):
            ts += [a + j * da, b + j * db]
        ts.append(a + 3 * da)
        key = b + 3 * db
        X.mcq(M, 2, "L2", f"Find the next term: {series(ts)}, ?", key,
              pos([(a + 4 * da, "continued the other strand"), (key + db, "stepped the strand twice"), (ts[-1] + da, "ran the two strands together"), (b + 2 * db, "repeated the last strand term")]),
              [f"Odd places: {a}, {a + da}, … (step {da}); even places: {b}, {b + db}, … (step {db})", f"Next even-place term = {key}"], "Interleaved series: split odd and even places",
              "The next term belongs to the strand whose turn it is.", fmt=n)
    for s, d0, r in [(4, 1, 2), (10, 2, 3), (3, 3, 2), (50, 1, 4)]:
        ts = [s]
        for j in range(4):
            ts.append(ts[-1] + d0 * r ** j)
        key = ts[-1] + d0 * r ** 4
        X.mcq(M, 2, "L2", f"Find the next term: {series(ts)}, ?", key,
              [(ts[-1] + d0 * r ** 3, "repeated the last gap"), (ts[-1] * 2, "doubled the last term"), (ts[-1] + d0 * r ** 5, "skipped a gap"), (key + d0, "added the first gap too")],
              [f"Gaps: {', '.join(str(d0 * r ** j) for j in range(4))} (×{r} each time)", f"Next gap {d0 * r ** 4} ⇒ {key}"], "Gaps in GP", "The gaps multiply, the terms add.", fmt=n)
    # B2 · L3
    for f_, lab, n0 in [(lambda m: m ** 3 + 2, "n³ + 2", 1), (lambda m: m ** 3 - m * m, "n³ − n²", 2), (lambda m: m * (m + 1) * (m + 2), "n(n + 1)(n + 2)", 1),
                        (lambda m: m ** 3 + m, "n³ + n", 2)]:
        ts = [f_(m) for m in range(n0, n0 + 5)]
        key = f_(n0 + 5)
        g1 = [ts[j + 1] - ts[j] for j in range(4)]
        g2 = [g1[j + 1] - g1[j] for j in range(3)]
        X.mcq(M, 2, "L3", f"Find the next term: {series(ts)}, ?", key,
              [(ts[-1] + g1[-1], "repeated the last gap"), (ts[-1] + g1[-1] + g2[-1], "stopped at second differences"), (f_(n0 + 6), "skipped a term"),
               (key + 6, "added an extra third difference")],
              [f"Gaps {g1}; second gaps {g2}; third differences constant", f"Rule {lab}: n = {n0 + 5} ⇒ {key}"], "Third differences constant ⇒ cubic rule",
              "Second differences that rise steadily need one more level.", fmt=n)
    for a, d, L in [(7, 4, 99), (12, 5, 207), (3, 6, 153), (25, 8, 249)]:
        cnt = (L - a) // d + 1
        assert a + (cnt - 1) * d == L
        key = cnt * (a + L) // 2
        X.mcq(M, 2, "L3", f"Find the sum {a} + {a + d} + {a + 2 * d} + … + {L}.", key,
              [((cnt - 1) * (a + L) // 2, "counted one term too few"), ((cnt + 1) * (a + L) // 2, "counted one term too many"), (cnt * (a + L), "forgot to halve"),
               (cnt * L // 2, "used only the last term")],
              [f"Terms = ({L} − {a})/{d} + 1 = {cnt}", f"Sum = {cnt} × ({a} + {L})/2 = {n(key)}"], "Sₙ = n(first + last)/2", "Number of terms = (last − first)/d + 1.", fmt=n)
    # B3 · L3
    for f_, lab, N_ in [(lambda m: m * (m + 1), "n(n + 1)", 20), (lambda m: m * m + 3, "n² + 3", 25), (lambda m: m * (m + 2), "n(n + 2)", 30), (lambda m: 2 * m * m - 1, "2n² − 1", 15)]:
        ts = [f_(m) for m in range(1, 6)]
        key = f_(N_)
        X.mcq(M, 3, "L3", f"Find the {N_}th term of {series(ts)}, …", key,
              [(f_(N_ - 1), "found the term before"), (f_(N_ + 1), "found the term after"), (ts[0] + (N_ - 1) * (ts[1] - ts[0]), "treated it as an AP"),
               (key + N_, "added n once more")],
              [f"Rule: {lab}", f"n = {N_}: {n(key)}"], "Find the general term from the gaps", "An AP rule fits only the first gap.", fmt=n)
    for i, (a, d, cnt) in enumerate([(5, 4, 12), (3, 6, 15), (12, 5, 10), (7, 2, 18)]):
        S = cnt * (2 * a + (cnt - 1) * d) // 2
        stem = f"How many terms of {a} + {a + d} + {a + 2 * d} + … must be added to reach a total of {n(S)}?"
        steps = [f"n/2 × (2 × {a} + (n − 1) × {d}) = {S}", f"Solve: n = {cnt} (the positive root)"]
        frm, trap = "Sₙ = n/2 [2a + (n − 1)d]; solve the quadratic", "Keep only the positive whole-number root."
        if i < 2:
            X.tita(M, 3, "L3", stem, cnt, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, cnt, [(cnt + 1, "counted one term too many"), (cnt - 1, "counted one term too few"), (S // (a + d), "divided by the second term"),
                                         (S // (a + (cnt - 1) * d), "divided by the last term")], steps, frm, trap, fmt=n)


# ════════════════════════ Multiplicative and mixed series ════════════════════════
def gen(s, step, k):
    ts = [s]
    for j in range(k):
        ts.append(step(ts[-1], j))
    return ts


def sm():
    M = SM
    # B1 · L1
    for s, m, c in [(3, 2, 1), (2, 3, -1), (4, 2, 3), (1, 4, 1)]:
        ts = gen(s, lambda t, j: t * m + c, 4)
        key = ts[-1] * m + c
        X.mcq(M, 1, "L1", f"Find the next term: {series(ts)}, ?", key,
              pos([(ts[-1] * m, "dropped the constant"), (ts[-1] * m + 2 * c, "added the constant twice"), (2 * ts[-1] - ts[-2], "assumed equal gaps"),
                   (ts[-1] * (m + 1), "multiplied by one more")]),
              [f"Rule: × {m} {'+' if c > 0 else '−'} {abs(c)}", f"{ts[-1]} × {m} {'+' if c > 0 else '−'} {abs(c)} = {key}"], "×k ± c series", "Check the rule on every step.", fmt=n)
    for s, m, c in [(2, 3, 4), (5, 2, 7), (3, 4, 1), (6, 2, -3)]:
        ts = gen(s, lambda t, j: t * m if j % 2 == 0 else t + c, 5)
        key = ts[-1] * m if 5 % 2 == 0 else ts[-1] + c
        X.mcq(M, 1, "L1", f"Find the next term: {series(ts)}, ?", key,
              pos([(ts[-1] * m if 5 % 2 else ts[-1] + c, "applied the wrong step of the pair"), (ts[-1] + 2 * c, "added twice"), (ts[-1] * m + c, "did both steps at once"),
                   (ts[-1] - c, "reversed the add")]),
              [f"Steps alternate: × {m}, {'+' if c > 0 else '−'} {abs(c)}", f"Next step gives {key}"], "Alternating operations", "Track which step comes next.", fmt=n)
    # B1 · L2
    for s, f0, st in [(5, 1, 1), (7, 2, 1), (4, 1, F(1, 2)), (3, 2, 2)]:
        ts = gen(F(s), lambda t, j: t * (f0 + j * st), 4)
        key = ts[-1] * (f0 + 4 * st)
        X.mcq(M, 1, "L2", f"Find the next term: {series(ts)}, ?", key,
              [(ts[-1] * (f0 + 3 * st), "repeated the last multiplier"), (ts[-1] * (f0 + 5 * st), "skipped a multiplier"), (ts[-1] + ts[-1] - ts[-2], "assumed equal gaps"),
               (ts[-1] * (f0 + 4 * st) + 1, "added one")],
              [f"Multipliers: {', '.join(nf(f0 + j * st) for j in range(4))}", f"Next × {nf(f0 + 4 * st)} ⇒ {n(key)}"], "Rising multipliers", "The multiplier itself follows a pattern.",
              fmt=n)
    for s, m in [(4, 2), (6, 3), (10, 2), (3, 3)]:
        ts = gen(s, lambda t, j: t * m - (j + 1), 4)
        key = ts[-1] * m - 5
        X.mcq(M, 1, "L2", f"Find the next term: {series(ts)}, ?", key,
              [(ts[-1] * m - 4, "repeated the last subtraction"), (ts[-1] * m, "dropped the subtraction"), (ts[-1] * m - 6, "skipped a step"), (2 * ts[-1] - ts[-2], "assumed equal gaps")],
              [f"Rule: × {m} − 1, × {m} − 2, × {m} − 3, …", f"{ts[-1]} × {m} − 5 = {key}"], "× k − n with n rising", "The subtracted amount grows by one each time.", fmt=n)
    # B2 · L2
    for s, p in [(1, 2), (2, 1), (1, 3), (3, 1)]:
        ts = gen(s, lambda t, j: t * (j + 1) + (j + 1) ** p, 4)
        key = ts[-1] * 5 + 5 ** p
        X.mcq(M, 2, "L2", f"Find the next term: {series(ts)}, ?", key,
              [(ts[-1] * 5, "dropped the added power"), (ts[-1] * 4 + 4 ** p, "reused the last step"), (ts[-1] * 5 + 5, "added n instead of its power"),
               (ts[-1] * 6 + 6 ** p, "skipped a step")],
              [f"Rule: tₙ₊₁ = tₙ × n + n{'²' if p == 2 else '³' if p == 3 else ''}", f"{ts[-1]} × 5 + {5 ** p} = {key}"], "Mixed multiply-and-add", "Both parts depend on the step number.",
              fmt=n)
    for start, ks in [(2880, (6, 5, 4, 3, 2)), (5040, (7, 6, 5, 4, 3)), (40320, (2, 3, 4, 5, 6)), (3600, (6, 5, 4, 3, 2))]:
        ts = [F(start)]
        for k in ks[:4]:
            ts.append(ts[-1] / k)
        key = ts[-1] / ks[4]
        assert key.denominator == 1
        X.mcq(M, 2, "L2", f"Find the next term: {series(ts)}, ?", key,
              pos([(ts[-1] / ks[3], "repeated the last divisor"), (ts[-1] - (ts[-2] - ts[-1]), "assumed equal gaps"), (ts[-1] * ks[4], "multiplied instead of dividing"),
                   (ts[-1] / (ks[4] + 1), "used the wrong divisor"), (ts[-1] - ks[4], "subtracted the divisor")]),
              [f"Divisors: {', '.join(str(k) for k in ks[:4])}", f"Next ÷ {ks[4]} ⇒ {n(key)}"], "Falling divisors", "Divide; the divisor follows its own pattern.", fmt=n)
    # B2 · L3
    for s, m, p in [(3, 2, 2), (2, 3, 2), (1, 2, 3), (5, 2, 1)]:
        ts = gen(s, lambda t, j: t * m + (j + 1) ** p, 4)
        key = ts[-1] * m + 5 ** p
        X.mcq(M, 2, "L3", f"Find the next term: {series(ts)}, ?", key,
              [(ts[-1] * m + 4 ** p, "reused the last added power"), (ts[-1] * m, "dropped the added power"), (ts[-1] * (m + 1), "multiplied by one more"),
               (ts[-1] * m + 6 ** p, "skipped a power")],
              [f"Rule: × {m} + n{'²' if p == 2 else '³' if p == 3 else ''}", f"{ts[-1]} × {m} + {5 ** p} = {key}"], "× k plus a power of the step number",
              "Peel off the multiplier, then study what is left.", fmt=n)
    for s, m, c in [(6, 3, -1), (4, 2, 5), (7, 4, -3), (2, 5, 2)]:
        ts = gen(s, lambda t, j: t * m + c, 4)
        shown = [n(t) if j != 1 else "?" for j, t in enumerate(ts)]
        key = ts[1]
        X.mcq(M, 2, "L3", f"Find the missing term: {', '.join(shown)}", key,
              pos([(ts[0] * m, "dropped the constant"), ((ts[2] - c) // m + 1, "undid the rule but rounded up"), (ts[0] * m + 2 * c, "added the constant twice"),
                   ((ts[0] + ts[2]) // 2, "averaged the neighbours")]),
              [f"Rule from the later terms: × {m} {'+' if c > 0 else '−'} {abs(c)}", f"? = {ts[0]} × {m} {'+' if c > 0 else '−'} {abs(c)} = {key}"],
              "Fix the rule on the visible pairs first", "Confirm the missing term against both neighbours.", fmt=n)
    # B3 · L3
    for s, sign in [(1, 1), (2, 1), (3, -1), (4, -1)]:
        if s == 2:  # QA-REF-1-FIX1: this slot duplicated the B2 "× n + n" series (2, 3, 8, 27, 112); a different rule here
            ts = gen(3, lambda t, j: (t + j + 1) * 2, 4)
            key = (ts[-1] + 5) * 2
            X.mcq(M, 3, "L3", f"Find the next term: {series(ts)}, ?", key,
                  pos([(ts[-1] * 2 + 5, "doubled before adding"), ((ts[-1] + 4) * 2, "reused the last addend"), (2 * ts[-1] - ts[-2], "assumed equal gaps"),
                       ((ts[-1] + 5) * 3, "tripled instead of doubling")]),
                  ["Rule: add n, then double (n = 1, 2, 3, …)", f"({ts[-1]} + 5) × 2 = {key}"], "(tₙ + n) × 2",
                  "Order matters: add first, then double.", fmt=n)
            continue
        ts = gen(s, lambda t, j: t * (j + 1) + sign * (j + 1), 4)
        key = ts[-1] * 5 + sign * 5
        X.mcq(M, 3, "L3", f"Find the next term: {series(ts)}, ?", key,
              pos([(ts[-1] * 5, "dropped the ± n part"), (ts[-1] * 4 + sign * 4, "reused the last step"), (ts[-1] * 5 - sign * 5, "used the wrong sign"),
                   (ts[-1] * 6 + sign * 6, "skipped a step")]),
              [f"Rule: tₙ₊₁ = tₙ × n {'+' if sign > 0 else '−'} n", f"{ts[-1]} × 5 {'+' if sign > 0 else '−'} 5 = {key}"], "Multiplier and adjustment both equal the step number",
              "Test the rule on the first two steps, then the last.", fmt=n)
    for i, (s, m) in enumerate([(5, 2), (3, 3), (8, 2), (4, 3)]):
        ts = gen(s, lambda t, j: t * m - (j + 1) ** 2, 4)
        key = ts[-1] * m - 25
        stem = f"Find the next term: {series(ts)}, ?"
        steps = [f"Rule: × {m} − n² (n = 1, 2, 3, …)", f"{ts[-1]} × {m} − 25 = {key}"]
        frm, trap = "× k − n²", "The subtracted squares grow fast; recheck each step."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [(ts[-1] * m - 16, "reused the last square"), (ts[-1] * m - 5, "subtracted n, not n²"), (ts[-1] * m, "dropped the subtraction"),
                                         (ts[-1] * m - 36, "skipped a square")], steps, frm, trap, fmt=n)


# ════════════════════════ Permutations and combinations ════════════════════════
def word_arr(w):
    c = Counter(w)
    out = math.factorial(len(w))
    for v in c.values():
        out //= math.factorial(v)
    return out


def pc_():
    M = PC
    # B1 · L1
    for w in ["PARROT", "BALLOON", "PEPPER", "TOMATO"]:
        key = word_arr(w)
        reps = [v for v in Counter(w).values() if v > 1]
        X.mcq(M, 1, "L1", f"How many distinct arrangements can be made from all the letters of {w}?", key,
              [(math.factorial(len(w)), "ignored the repeats"), (math.factorial(len(w)) // math.factorial(max(reps)) if reps else math.factorial(len(w) - 1), "divided for only one repeat" if reps else "fixed one letter"),
               (math.factorial(len(w) - 1), "fixed one letter"), (key // 2, "halved the count")],
              [f"{len(w)} letters" + (f"; repeats {dict((k, v) for k, v in Counter(w).items() if v > 1)}" if reps else ", all different"), f"{len(w)}!" + "".join(f"/{v}!" for v in reps) + f" = {n(key)}"],
              "n!/(p! q! …) for repeated letters", "Divide by the factorial of each repeat count.", fmt=n)
    for N_, r in [(10, 3), (9, 4), (12, 2), (8, 5)]:
        key = math.comb(N_, r)
        X.mcq(M, 1, "L1", f"A coach must pick {r} players from a squad of {N_}. How many different groups are possible?", key,
              [(math.perm(N_, r), "counted ordered selections"), (math.comb(N_, r - 1), f"chose {r - 1} instead of {r}"), (N_ * r, "multiplied squad by group size"),
               (math.comb(N_, r + 1), f"chose {r + 1}")],
              [f"Order does not matter ⇒ C({N_}, {r})", f"= {n(key)}"], "C(n, r) = n!/(r!(n − r)!)", "A group is a selection, not an arrangement.", fmt=n)
    # B1 · L2
    for m, a, w, b in [(7, 3, 6, 2), (6, 2, 8, 3), (5, 3, 9, 2), (8, 4, 5, 2)]:
        key = math.comb(m, a) * math.comb(w, b)
        X.mcq(M, 1, "L2", f"A panel of {a} men and {b} women is chosen from {m} men and {w} women. In how many ways can it be formed?", key,
              [(math.comb(m, a) + math.comb(w, b), "added instead of multiplying"), (math.comb(m + w, a + b), "ignored the split"), (math.perm(m, a) * math.perm(w, b), "counted ordered selections"),
               (math.comb(m, b) * math.comb(w, a), "swapped the group sizes")],
              [f"C({m}, {a}) = {math.comb(m, a)}; C({w}, {b}) = {math.comb(w, b)}", f"Product = {n(key)}"], "Independent choices multiply", "'And' multiplies; 'or' adds.", fmt=n)
    for w, vows in [("PICTURE", "IUE"), ("DANGERS", "AE"), ("TRIANGLE", "IAE"), ("CAPTAIN", "AAI")]:
        cons = len(w) - len(vows)
        block = word_arr(vows)
        rest = [ch for ch in w if ch not in "AEIOU"]
        key = word_arr("".join(rest) + "#") * block
        X.mcq(M, 1, "L2", f"In how many arrangements of all the letters of {w} do the vowels stay together?", key,
              [(word_arr("".join(rest) + "#"), "forgot to arrange the vowels inside the block"), (word_arr(w), "dropped the 'together' condition"),
               (math.factorial(cons) * math.factorial(len(vows)), "did not count the block as a unit"), (2 * key, "doubled the count")],
              [f"Vowel block + {cons} consonants = {cons + 1} units ⇒ {n(word_arr(''.join(rest) + '#'))}", f"Inside the block: {block}", f"Total = {n(key)}"],
              "Glue the vowels into one unit", "Arrange inside the block too.", fmt=n)
    # B2 · L2
    for digs, L, cond, lab in [((0, 1, 2, 3, 4, 5), 4, lambda s: s[-1] % 2 == 0, "even"), ((0, 2, 3, 5, 7, 8), 3, lambda s: s[-1] in (0, 5), "divisible by 5"),
                               ((0, 1, 2, 3, 4, 5), 4, lambda s: s[0] >= 3, "greater than 3,000"), ((0, 1, 3, 5, 6, 9), 3, lambda s: s[-1] % 2 == 1, "odd")]:
        P = list(itertools.permutations(digs, L))
        key = sum(1 for s in P if s[0] != 0 and cond(s))
        lead0 = sum(1 for s in P if cond(s))
        allv = sum(1 for s in P if s[0] != 0)
        rep = sum(1 for s in itertools.product(digs, repeat=L) if s[0] != 0 and cond(s))
        X.mcq(M, 2, "L2", f"From the digits {', '.join(map(str, digs))} each used at most once, count the {L}-digit numbers that are {lab}.", key,
              [(lead0, "allowed a leading zero"), (allv, "ignored the condition"), (rep, "allowed repeated digits"), (allv // 2, "halved the total")],
              [f"Fix the restricted place first, then fill the rest; exclude a leading 0", f"Count = {n(key)}"], "Restricted places first, then the free ones",
              "A number cannot start with 0.", fmt=n)
    for N_, mode in [(7, "together"), (8, "together"), (6, "apart"), (9, "together")]:
        tog = 2 * math.factorial(N_ - 2)
        key = tog if mode == "together" else math.factorial(N_ - 1) - tog
        p, q = nm(2)
        X.mcq(M, 2, "L2", f"{N_} people, including {p} and {q}, sit around a round table. In how many seatings are {p} and {q} {'next to each other' if mode == 'together' else 'not next to each other'}?",
              key,
              [(2 * math.factorial(N_ - 1) if mode == "together" else math.factorial(N_) - 2 * math.factorial(N_ - 1), "treated the table as a row"),
               (math.factorial(N_ - 2), "forgot the pair's two orders"), (math.factorial(N_ - 1), "ignored the condition"),
               (tog if mode == "apart" else math.factorial(N_ - 1) - tog, "answered the opposite case")],
              [f"Round table: (n − 1)! = {n(math.factorial(N_ - 1))}", f"Pair as a unit: 2 × {N_ - 2}! = {n(tog)}"] + ([] if mode == "together" else [f"Apart: {n(math.factorial(N_ - 1))} − {n(tog)} = {n(key)}"]),
              "Circular: (n − 1)!; glue the pair", "Rotations of a round seating are the same arrangement.", fmt=n)
    # B2 · L3
    for m, w, r, k in [(7, 5, 4, 2), (7, 4, 5, 2), (5, 6, 4, 3), (8, 3, 4, 1)]:
        key = sum(math.comb(w, j) * math.comb(m, r - j) for j in range(k, min(w, r) + 1))
        X.mcq(M, 2, "L3", f"A group of {r} is chosen from {m} men and {w} women. In how many ways can it include at least {k} wom{'a' if k == 1 else 'e'}n?", key,
              [(math.comb(w, k) * math.comb(m, r - k), f"counted exactly {k} only"), (math.comb(w, k) * math.comb(m + w - k, r - k), "fixed the women then chose freely (double counts)"),
               (math.comb(m + w, r), "ignored the condition"), (key - math.comb(w, k) * math.comb(m, r - k), f"left out the case of exactly {k}")],
              ["Add the cases " + " + ".join(f"C({w},{j})·C({m},{r - j})" for j in range(k, min(w, r) + 1)), f"= {n(key)}"], "'At least' = sum of exact cases",
              "Fixing k women and choosing the rest freely counts groups more than once.", fmt=n)
    for (a, b), (c, d) in [((5, 3), (2, 1)), ((6, 4), (3, 2)), ((4, 4), (1, 3)), ((7, 3), (4, 1))]:
        key = math.comb(c + d, c) * math.comb(a - c + b - d, a - c)
        X.mcq(M, 2, "L3", f"On a grid of streets, a walker goes from corner (0, 0) to corner ({a}, {b}) moving only east or north, one block at a time. How many such routes pass through "
              f"({c}, {d})?", key,
              [(math.comb(a + b, a), "ignored the checkpoint"), (math.comb(c + d, c) + math.comb(a - c + b - d, a - c), "added the two legs"), (math.comb(a + b, a) - key, "counted the routes that avoid it"),
               (math.comb(c + d, c), "counted only the first leg")],
              [f"First leg: C({c + d}, {c}) = {math.comb(c + d, c)}", f"Second leg: C({a - c + b - d}, {a - c}) = {math.comb(a - c + b - d, a - c)}", f"Product = {n(key)}"],
              "Routes through a point: multiply the legs", "Each leg is a choice of where the east moves go.", fmt=n)
    # B3 · L3
    for w in ["LEMON", "SUGAR", "BRICK", "PLANT"]:
        perms = sorted(set("".join(p) for p in itertools.permutations(w)))
        key = perms.index(w) + 1
        X.mcq(M, 3, "L3", f"All arrangements of the letters of {w} are listed in dictionary order. At what position does {w} itself appear?", key,
              [(key - 1, "did not count the word itself"), (key + 1, "counted one extra"), (len(perms) - key + 1, "counted from the end"), (key + math.factorial(len(w) - 2), "miscounted one block")],
              [f"Letters in order: {', '.join(sorted(w))}", "For each position, count words starting with a smaller unused letter", f"Rank = {key}"],
              "Rank = 1 + Σ (smaller unused letters) × (remaining)!", "Add 1 for the word itself.", fmt=n)
    for i, (N_, k) in enumerate([(12, 5), (10, 4), (15, 6), (9, 3)]):
        key = math.comb(N_, 3) - math.comb(k, 3)
        stem = f"{N_} points lie in a plane; exactly {k} of them are on one straight line and no other three are in line. How many triangles have all three corners among these points?"
        steps = [f"All triples: C({N_}, 3) = {math.comb(N_, 3)}", f"Collinear triples: C({k}, 3) = {math.comb(k, 3)}", f"Triangles = {key}"]
        frm, trap = "C(n, 3) − C(k, 3)", "Collinear triples do not form triangles."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [(math.comb(N_, 3), "kept the collinear triples"), (math.comb(N_, 3) - math.comb(k, 2), "removed pairs, not triples"),
                                         (math.comb(N_ - k, 3), "used only the off-line points"), (key - 1, "removed the line itself as well")], steps, frm, trap, fmt=n)


# ════════════════════════ Remainders and factors ════════════════════════
def rf():
    M = RF
    # B1 · L1
    for N_ in [360, 1800, 288, 2000]:
        es = list(pf(N_).values())
        key = math.prod(e + 1 for e in es)
        X.mcq(M, 1, "L1", f"How many positive divisors does {n(N_)} have?", key,
              [(math.prod(es), "multiplied the exponents"), (sum(es) + 1, "added the exponents"), (sum(es), "counted prime factors"), (key - 2, "left out 1 and the number")],
              [f"{n(N_)} = {pfs(N_)}", f"Divisors = " + " × ".join(str(e + 1) for e in es) + f" = {key}"], "d(N) = Π(eᵢ + 1)", "Add 1 to each exponent before multiplying.", fmt=n)
    for D, r, d in [(252, 47, 18), (391, 100, 23), (455, 98, 13), (648, 75, 24)]:
        assert D % d == 0
        key = r % d
        X.mcq(M, 1, "L1", f"A number leaves remainder {r} when divided by {D}. What remainder does it leave when divided by {d}?", key,
              [(r, "kept the first remainder"), (d - key, "subtracted from the divisor"), (r // d, "gave the quotient"), (key + 1, "miscounted by one")],
              [f"{d} divides {D}, so only {r} matters", f"{r} = {d} × {r // d} + {key}"], "If d | D, remainder mod d = r mod d", "The multiple of D vanishes mod d.", fmt=n)
    # B1 · L2
    for b, e in [(7, 95), (3, 126), (8, 203), (2, 150)]:
        cyc = [pow(b, k, 10) for k in range(1, 5)]
        key = cyc[(e - 1) % 4]
        X.mcq(M, 1, "L2", f"What is the units digit of {b}^{e}?", key,
              [(cyc[e % 4], "shifted the cycle by one"), (b % 10, "took the base's units digit"), (e % 10, "took the exponent's units digit"), (cyc[(e + 1) % 4], "shifted the cycle by two")],
              [f"Units digits of {b}^k cycle: {', '.join(map(str, cyc))}", f"{e} mod 4 = {e % 4 or 4} ⇒ {key}"], "Units digits cycle with period ≤ 4",
              "Remainder 0 mod 4 means the 4th place in the cycle.", fmt=str)
    for xs, m in [((1234, 1235, 1236), 7), ((515, 517, 524), 9), ((2027, 2028, 2029), 11), ((88, 97, 103), 12)]:
        rs = [x % m for x in xs]
        key = math.prod(rs) % m
        X.mcq(M, 1, "L2", f"Divide {' × '.join(map(str, xs))} by {m}. What remainder is left?", key,
              [(sum(rs) % m, "added the remainders"), (math.prod(rs), "did not reduce the product"), (rs[0], "used only the first remainder"), ((key + 1) % m, "miscounted by one")],
              [f"Remainders: {', '.join(map(str, rs))}", f"Product {math.prod(rs)} ≡ {key} (mod {m})"], "(ab) mod m = (a mod m)(b mod m) mod m",
              "Reduce the product of remainders once more.", fmt=n)
    # B2 · L2
    for N_ in [120, 72, 200, 84]:
        key = sigma(N_)
        X.mcq(M, 2, "L2", f"What is the sum of all positive divisors of {N_}?", key,
              [(ndiv(N_), "counted the divisors"), (key - N_, "left out the number itself"), (sum(pf(N_)), "added the prime factors"), (key - 1, "left out 1")],
              [f"{N_} = {pfs(N_)}", "σ = " + " × ".join(f"(1 + … + {p}^{e})" if e > 1 else f"(1 + {p})" for p, e in sorted(pf(N_).items())) + f" = {key}"],
              "σ(N) = Π(1 + p + … + pᵉ)", "Include both 1 and N.", fmt=n)
    for b, e, m in [(2, 100, 9), (5, 63, 7), (3, 42, 10), (4, 75, 9)]:
        key = pow(b, e, m)
        o = next(k for k in range(1, m + 1) if pow(b, k, m) == 1)
        X.mcq(M, 2, "L2", f"Divide {b}^{e} by {m}. What remainder is left?", key,
              [(pow(b, e % m, m), f"reduced the exponent mod {m}"), (b * e % m, "multiplied instead of powering"), ((m - key) % m, "took the negative remainder"),
               (b % m, "used the base's remainder"), (pow(b, e % o + 1, m), "was off by one in the exponent"), (e % m, "used the exponent's remainder")],
              [f"{b}^{o} ≡ 1 (mod {m})", f"{e} = {o} × {e // o} + {e % o} ⇒ {b}^{e % o} ≡ {key}"], "Find the power that gives 1, then reduce the exponent",
              "Reduce the exponent by the cycle length, not by m.", fmt=n)
    # B2 · L3
    for N_, kind in [(720, "even"), (3600, "perfect squares"), (2160, "odd"), (1296, "multiples of 6")]:
        ds = [d for d in range(1, N_ + 1) if N_ % d == 0]
        test = {"even": lambda d: d % 2 == 0, "odd": lambda d: d % 2 == 1, "perfect squares": lambda d: math.isqrt(d) ** 2 == d, "multiples of 6": lambda d: d % 6 == 0}[kind]
        key = sum(1 for d in ds if test(d))
        X.mcq(M, 2, "L3", f"How many divisors of {n(N_)} are {kind}?", key,
              pos([(len(ds), "counted every divisor"), (len(ds) - key, "counted the opposite kind"), (len(ds) // 2, "assumed half of them"), (key + 1, "counted 1 as well")]),
              [f"{n(N_)} = {pfs(N_)}", f"Restrict the exponents to fit '{kind}' ⇒ {key}"], "Count exponent choices under the restriction", "Fix the required prime powers first.", fmt=n)
    for k in [12, 10, 8, 15]:
        cand = [x for x in range(1, 2000) if ndiv(x) == k]
        key = cand[0]
        X.mcq(M, 2, "L3", f"What is the smallest positive integer with exactly {k} divisors?", key,
              [(2 ** (k - 1), "used a single prime"), (cand[1], "missed a smaller arrangement of exponents"), (cand[2], "put larger exponents on larger primes"),
               (key * 2, "added an extra 2")],
              [f"Write {k} as a product of (eᵢ + 1)", f"Put the largest exponents on the smallest primes ⇒ {key} = {pfs(key)}"], "Exponents descending on 2, 3, 5, …",
              "Compare every factorisation of k.", fmt=n)
    # B3 · L3
    for b, e, m in [(3, 250, 13), (5, 123, 31), (2, 85, 11), (6, 77, 13)]:
        key = pow(b, e, m)
        X.mcq(M, 3, "L3", f"{b}^{e} is divided by {m}. What remainder results?", key,
              [(pow(b, e % m, m), f"reduced the exponent by {m}, not by its cycle"), (b * e % m, "multiplied instead of powering"), ((m - key) % m, "took the negative remainder"),
               (pow(b, e % (m - 1) + 1, m), "was off by one in the exponent")],
              [f"Cycle of {b} mod {m}: order {next(k for k in range(1, m) if pow(b, k, m) == 1)}", f"Reduce the exponent ⇒ remainder {key}"], "Fermat: b^(p − 1) ≡ 1 mod p",
              "Use the cycle length; it divides p − 1.", fmt=n)
    for i, (a, b, c, d) in enumerate([(4, 3, 15, 2), (3, 2, 10, 3), (5, 2, 6, 2), (2, 4, 21, 2)]):
        N_ = (2 ** a) * (3 ** b) * (c ** d)
        key = ndiv(N_)
        stem = f"How many positive divisors does 2^{a} × 3^{b} × {c}^{d} have?"
        steps = [f"{c} = {pfs(c)} ⇒ {c}^{d} contributes each prime to the power {d}", f"Combined: {pfs(N_)}", f"Divisors = {key}"]
        frm, trap = "Factor every base into primes before applying Π(e + 1)", f"{c} is not prime."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [((a + 1) * (b + 1) * (d + 1), f"treated {c} as prime"), (a * b * d, "multiplied the exponents"), (key // 2, "halved the count"),
                                         ((a + 1) * (b + 1), f"dropped {c}^{d}")], steps, frm, trap, fmt=n)


# ════════════════════════ Consecutive and patterned numbers ════════════════════════
def cn():
    M = CN
    # B1 · L1
    for k, step, S, lab in [(3, 2, 96, "even"), (4, 2, 136, "odd"), (5, 1, 215, ""), (3, 2, 147, "odd")]:
        first = (S - step * k * (k - 1) // 2) // k
        nums = [first + step * j for j in range(k)]
        assert sum(nums) == S
        X.mcq(M, 1, "L1", f"The sum of {k} consecutive {lab + ' ' if lab else ''}numbers is {S}. What is the largest of them?", nums[-1],
              [(nums[0], "gave the smallest"), (S // k, "gave the average"), (nums[-1] + step, "added one step too many"), (nums[-1] - 1, "used a step of 1")],
              [f"Middle (average) = {S}/{k} = {nf(F(S, k))}", f"Numbers: {', '.join(map(str, nums))}"], "Average of consecutive numbers = middle value",
              "The largest is above the average.", fmt=n)
    for kind, N_ in [("odd", 25), ("even", 30), ("natural", 45), ("odd", 18)]:
        key = {"odd": N_ * N_, "even": N_ * (N_ + 1), "natural": N_ * (N_ + 1) // 2}[kind]
        X.mcq(M, 1, "L1", f"Add the first {N_} {kind} numbers. What total do you get?", key,
              [(N_ * N_ if kind != "odd" else N_ * (N_ + 1), "used the formula for another kind"), (N_ * (N_ + 1) // 2 if kind != "natural" else N_ * N_, "used the natural-number formula" if kind != "natural" else "used the odd-number formula"),
               (N_ * (N_ - 1) if kind == "even" else (N_ - 1) * N_ // 2 if kind == "natural" else (N_ - 1) ** 2, "stopped one term early"), (2 * key, "doubled")],
              [{"odd": "1 + 3 + … = n²", "even": "2 + 4 + … = n(n + 1)", "natural": "1 + 2 + … = n(n + 1)/2"}[kind], f"n = {N_}: {n(key)}"],
              "n² · n(n + 1) · n(n + 1)/2", "Match the formula to the kind of number.", fmt=n)
    # B1 · L2
    for k, lo, hi in [(7, 100, 300), (9, 200, 500), (12, 50, 400), (8, 150, 450)]:
        ms = [x for x in range(lo + 1, hi) if x % k == 0]
        key = sum(ms)
        X.mcq(M, 1, "L2", f"Find the sum of all multiples of {k} between {lo} and {hi}.", key,
              [(sum(ms[:-1]), "left out the last multiple"), (sum(ms) + ms[-1] + k, "counted one beyond the range"), (len(ms) * (lo + hi) // 2, "averaged the range ends"),
               (sum(ms) - ms[0], "left out the first multiple")],
              [f"First {ms[0]}, last {ms[-1]}, count {len(ms)}", f"Sum = {len(ms)} × ({ms[0]} + {ms[-1]})/2 = {n(key)}"], "AP of multiples: n(first + last)/2",
              "Use the actual first and last multiples, not the range ends.", fmt=n)
    for k, avg in [(7, 33), (5, 48), (9, 21), (6, F(45, 2))]:
        key = avg + k
        X.mcq(M, 1, "L2", f"The average of {k} consecutive integers is {nf(avg)}. What is the average of the next {k} consecutive integers?", key,
              [(avg + 1, "shifted by one"), (avg + 2 * k, "shifted by two blocks"), (avg + k - 1, "shifted by one less"), (avg * 2, "doubled the average")],
              [f"Each of the next {k} numbers is {k} more than its partner", f"New average = {nf(avg)} + {k} = {nf(key)}"], "Shift every term by k ⇒ average shifts by k",
              "The next block starts right after the last term.", fmt=nf)
    # B2 · L2
    for a, step in [(32, 2), (27, 2), (45, 1), (18, 2)]:
        b = a + step
        P = a * b
        X.mcq(M, 2, "L2", f"The product of two consecutive {'even' if step == 2 and a % 2 == 0 else 'odd' if step == 2 else ''} numbers is {n(P)}. What is their sum?".replace("  ", " "), a + b,
              [(a + b + 2 * step, "took the next pair"), (math.isqrt(P) * 2, "doubled the root of the product"), (a + b - 2 * step, "took the previous pair"), (b - a + a, "gave the larger number")],
              [f"√{n(P)} ≈ {n(math.sqrt(P), 1)} ⇒ numbers {a} and {b}", f"Sum = {a + b}"], "Near-square products: the numbers straddle √P", "Check the pair by multiplying.", fmt=n)
    for N_ in [250, 482, 1050, 999]:
        key = sum(len(str(k)) for k in range(1, N_ + 1))
        X.mcq(M, 2, "L2", f"How many digits are printed when the pages of a book are numbered from 1 to {n(N_)}?", key,
              [(sum(len(str(k)) for k in range(1, N_)), "stopped one page early"), (len(str(N_)) * N_, "gave every page the same number of digits"),
               (key - 9, "counted the one-digit pages twice short"), (key + 9, "counted the one-digit pages twice")],
              ["; ".join(f"{n(lo)}–{n(min(N_, 10 * lo - 1))}: " + (f"{n(min(N_, 10 * lo - 1) - lo + 1)} × {d}" if d > 1 else "") + ("" if d == 1 else " = ") + n((min(N_, 10 * lo - 1) - lo + 1) * d) for d, lo in ((1, 1), (2, 10), (3, 100), (4, 1000)) if lo <= N_), f"Total = {n(key)}"], "Count by digit-length blocks", "Each block has a different digit count.", fmt=n)
    # B2 · L3
    for a, b in [(11, 20), (5, 15), (21, 30), (10, 25)]:
        sq = lambda m: m * (m + 1) * (2 * m + 1) // 6
        key = sq(b) - sq(a - 1)
        X.mcq(M, 2, "L3", f"Find {a}² + {a + 1}² + … + {b}².", key,
              [(sq(b) - sq(a), f"also removed {a}²"), ((b * (b + 1) // 2 - (a - 1) * a // 2) ** 2, "squared the sum"), (sq(b), f"started from 1²"), (sq(b - a + 1), "shifted to start at 1")],
              [f"Σ₁ⁿ k² = n(n + 1)(2n + 1)/6", f"Σ₁^{b} − Σ₁^{a - 1} = {sq(b)} − {sq(a - 1)} = {n(key)}"], "Subtract the sum up to (a − 1)", f"Subtract up to {a - 1}, not {a}.",
              fmt=n)
    for dgt, N_ in [(7, 100), (3, 250), (0, 120), (5, 500)]:
        key = sum(str(k).count(str(dgt)) for k in range(1, N_ + 1))
        X.mcq(M, 2, "L3", f"How many times is the digit {dgt} written when all integers from 1 to {N_} are listed?", key,
              [(sum(1 for k in range(1, N_ + 1) if str(dgt) in str(k)), "counted numbers, not digits"), (N_ // 10, "counted only the units place"), (key + 1, "counted one too many"),
               (key - N_ // 100, "missed the hundreds place")],
              ["Count the digit place by place (units, tens, hundreds)", f"Total = {key}"], "Count each place separately", "A number like 77 contributes twice.", fmt=n)
    # B3 · L3
    for ds in [(2, 5, 7), (1, 4, 8), (3, 6, 9), (2, 3, 8)]:
        key = sum(int("".join(map(str, p))) for p in itertools.permutations(ds))
        X.mcq(M, 3, "L3", f"Every three-digit number that uses each of {ds[0]}, {ds[1]} and {ds[2]} exactly once is written down. What is their total?", key,
              [(sum(ds) * 111, "counted each digit once per place"), (sum(ds) * 6, "ignored place values"), (sum(ds) * 222 // 2 * 3, "used 3 copies per place"),
               (sum(ds) * 222 - sum(ds), "dropped one copy of the units")],
              [f"Each digit sits in each place 2 times", f"Sum = 2 × ({' + '.join(map(str, ds))}) × 111 = {n(key)}"], "Σ = (n − 1)! × (sum of digits) × 111…1",
              "Count how often each digit fills each place.", fmt=n)
    for i, N_ in enumerate([100, 250, 500, 1000]):
        key, p = 0, 5
        while p <= N_:
            key += N_ // p
            p *= 5
        stem = f"How many zeros end the number {N_}! ?"
        steps = [" + ".join(f"⌊{N_}/{5 ** j}⌋" for j in range(1, 6) if 5 ** j <= N_), f"= {key}"]
        frm, trap = "Trailing zeros = Σ ⌊N/5ᵏ⌋", "Multiples of 25, 125, … add extra fives."
        if i < 2:
            X.tita(M, 3, "L3", stem, key, steps, frm, trap)
        else:
            X.mcq(M, 3, "L3", stem, key, [(N_ // 5, "counted multiples of 5 only"), (N_ // 10, "counted multiples of 10"), (N_ // 5 + N_ // 25, "stopped at 25"),
                                         (key + N_ // 10, "added the tens again")], steps, frm, trap, fmt=n)


# ════════════════════════ Wrong-term series ════════════════════════
def wt_item(band, level, ts, bad, delta, rule, mode="find"):
    shown = ts[:]
    shown[bad] = ts[bad] + delta
    nb = [j for j in (bad - 1, bad + 1, bad + 2, bad - 2, 0, len(ts) - 1) if 0 <= j < len(ts) and j != bad]
    seen, wr = set(), []
    labels = {bad - 1: "the term before the wrong one, which looks off against it", bad + 1: "the term after the wrong one, which looks off against it"}
    for j in nb:
        if shown[j] in seen:
            continue
        seen.add(shown[j])
        wr.append((shown[j], labels.get(j, "a term that fits the rule")))
    stem = f"One number in this series does not follow the pattern: {series(shown)}. Which number is it?"
    if mode == "find":
        return X.mcq(WT, band, level, stem, shown[bad], wr, [f"Rule: {rule}", f"Position {bad + 1} should be {ts[bad]}, not {shown[bad]}"],
                     "Find the rule from the majority of terms", "A wrong term spoils the gaps on both sides of it.", fmt=n)
    stem2 = f"One number in this series does not follow the pattern: {series(shown)}. What should that number be?"
    steps = [f"Rule: {rule}", f"Wrong term {shown[bad]} ⇒ correct value {ts[bad]}"]
    if mode == "tita":
        return X.tita(WT, band, level, stem2, ts[bad], steps, "Find the rule, then recompute the odd term", "Give the corrected value, not the wrong one.")
    return X.mcq(WT, band, level, stem2, ts[bad], [(shown[bad], "gave the wrong term itself"), (2 * ts[bad] - shown[bad], "corrected in the wrong direction"),
                                                   (ts[bad + 1] if bad + 1 < len(ts) else ts[bad - 1], "gave a neighbouring term"), (ts[bad] + 1, "was off by one")],
                 steps, "Find the rule, then recompute the odd term", "Give the corrected value, not the wrong one.", fmt=n)


def wt():
    # B1 · L1
    for s, d, bad, dl in [(6, 7, 3, 2), (100, -9, 2, 3), (15, 11, 4, -2), (4, 13, 1, 4)]:
        wt_item(1, "L1", [s + k * d for k in range(7)], bad, dl, f"add {d}")
    for c, n0, bad, dl in [(2, 1, 3, 3), (-1, 2, 4, 2), (5, 3, 2, -2), (0, 4, 5, 4)]:
        wt_item(1, "L1", [m * m + c for m in range(n0, n0 + 7)], bad, dl, f"n² {'+' if c >= 0 else '−'} {abs(c)}")
    # B1 · L2
    for s, m, c, bad, dl in [(3, 2, 1, 4, 4), (2, 3, 1, 3, 6), (5, 2, -3, 2, 2), (1, 3, 2, 4, -10)]:
        wt_item(1, "L2", gen(s, lambda t, j: t * m + c, 6), bad, dl, f"× {m} {'+' if c > 0 else '−'} {abs(c)}")
    for s, d0, k, bad, dl in [(4, 3, 2, 3, 2), (10, 1, 3, 4, -3), (2, 5, 4, 2, 3), (7, 2, 5, 5, 6)]:
        ts = [s]
        for j in range(6):
            ts.append(ts[-1] + d0 + j * k)
        wt_item(1, "L2", ts, bad, dl, f"gaps {d0}, {d0 + k}, {d0 + 2 * k}, … (rising by {k})")
    # B2 · L2
    for s, m, c, bad, dl in [(2, 3, 4, 3, 6), (5, 2, 7, 4, -4), (3, 4, 1, 2, 5), (4, 2, -3, 5, 8)]:
        wt_item(2, "L2", gen(s, lambda t, j: t * m if j % 2 == 0 else t + c, 6), bad, dl, f"alternately × {m} and {'+' if c > 0 else '−'} {abs(c)}")
    for s, f0, bad, dl in [(3, 1, 3, 6), (2, 2, 4, 12), (5, 1, 2, 5), (1, 3, 4, -24)]:
        wt_item(2, "L2", gen(s, lambda t, j: t * (f0 + j), 5), bad, dl, f"× {f0}, × {f0 + 1}, × {f0 + 2}, …")
    # B2 · L3
    for f_, lab, n0, bad, dl in [(lambda m: m ** 3 + 1, "n³ + 1", 1, 3, 4), (lambda m: m ** 3 - m, "n³ − n", 2, 2, 6), (lambda m: m * m * (m + 1), "n²(n + 1)", 1, 4, 10),
                                 (lambda m: m ** 3 + 2 * m, "n³ + 2n", 1, 3, -5)]:
        wt_item(2, "L3", [f_(m) for m in range(n0, n0 + 7)], bad, dl, lab)
    for s, m, bad, dl in [(4, 2, 3, 3), (6, 3, 2, -4), (10, 2, 4, 5), (3, 3, 3, 7)]:
        wt_item(2, "L3", gen(s, lambda t, j: t * m - (j + 1), 5), bad, dl, f"× {m} − 1, × {m} − 2, × {m} − 3, …")
    # B3 · L3
    for s, p, bad, dl in [(4, 2, 3, 4), (10, 3, 4, -9), (2, 2, 5, 6), (7, 3, 3, 10)]:
        ts = [s]
        for j in range(1, 7):
            ts.append(ts[-1] + j ** p)
        wt_item(3, "L3", ts, bad, dl, f"gaps are {'squares' if p == 2 else 'cubes'}: 1, {2 ** p}, {3 ** p}, …")
    for i, (s, m, bad, dl) in enumerate([(5, 2, 3, 5), (3, 3, 4, -8), (8, 2, 2, 7), (4, 3, 3, 12)]):
        ts = gen(s, lambda t, j: t * m - (j + 1) ** 2, 5)
        wt_item(3, "L3", ts, bad, dl, f"× {m} − n²", mode="tita" if i < 2 else "fix")


for fn in (cc, lh, sa, sm, pc_, rf, cn, wt):
    fn()
X.finish()
