"""QRE-GIR-REF-ORD builder (QR-REF-1): Ordering and ranking — 4 microtopics × 40 (16 · 16 · 8).

Comparison items use a small ordering engine written here: a hidden strict order of 4–7 people, clues
drawn from it ("taller than", "… but shorter than …", "exactly k are taller than …"), and every key is
read from the set of ALL orders consistent with the clues (exhaustive enumeration), so "definitely" and
"could be" are exact. Position-in-a-row and total-count items are computed from the position formulas,
with overlap cases enumerated. Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import itertools, random  # noqa: E402
from qrref_common import nth, GirBatch, EchoError  # noqa: E402

X = GirBatch("ORD")
X.clean_default = True  # small counts and person letters are closed option vocabularies


def mq(*a, **k):
    """X.mcq; False (regenerate the item) when no distractor set clears the novelty gate."""
    try:
        X.mcq(*a, **k)
        return True
    except EchoError:
        return False
AGE = "reas-age-and-height-ordering-9e5c27d9"
CMP = "reas-comparison-and-ordering-by-attribute-d24d90e3"
POS = "reas-position-from-either-end-8ab86a4c"
TOT = "reas-total-count-deduction-from-positions-8130a2b3"

ORD = {1: "", 2: "second ", 3: "third ", 4: "fourth ", 5: "fifth ", 6: "sixth ", 7: "seventh "}
NTH = nth
ATTR = {
    "height": dict(noun="height", dfn="are definitely taller than", more="is taller than", but="but shorter than", pl="are taller than", sup="tallest", inf="shortest", unit="cm", lo=140, hi=190),
    "age": dict(noun="age", dfn="are definitely older than", more="is older than", but="but younger than", pl="are older than", sup="oldest", inf="youngest", unit="years", lo=18, hi=60),
    "marks": dict(noun="marks in a test", dfn="definitely scored more than", more="scored more than", but="but less than", pl="scored more than", sup="highest scorer", inf="lowest scorer", unit="marks", lo=40, hi=99),
    "weight": dict(noun="weight", dfn="are definitely heavier than", more="is heavier than", but="but lighter than", pl="are heavier than", sup="heaviest", inf="lightest", unit="kg", lo=45, hi=95),
    "speed": dict(noun="running speed", dfn="definitely run faster than", more="runs faster than", but="but slower than", pl="run faster than", sup="fastest runner", inf="slowest runner", unit="km/h", lo=8, hi=30),
    "savings": dict(noun="savings", dfn="have definitely saved more than", more="has saved more than", but="but less than", pl="have saved more than", sup="biggest saver", inf="smallest saver", unit="thousand rupees", lo=10, hi=90),
}
GROUPS = ["PQRSTUV", "ABCDEFG", "JKLMNOP", "DEFGHIJ", "KLMNOPQ", "RSTUVWX"]


def intro(names, A):
    return f"{', '.join(names[:-1])} and {names[-1]} are compared by {A['noun']}; no two are equal.\n\n"


# ───────── ordering engine ─────────
def clue_pool(order, rng):
    """true clues for a strict order (order[0] = most)."""
    r = {p: i for i, p in enumerate(order)}
    n = len(order)
    pool = []
    for a in order:
        for b in order:
            if r[a] < r[b]:
                pool.append(("gt", a, b))
    for a, b, c in itertools.permutations(order, 3):
        if r[c] < r[a] < r[b]:
            pool.append(("btw", a, b, c))
    for a in order:
        pool.append(("above", a, r[a]))
        if 0 < r[a] < n - 1:
            pool.append(("notext", a))
    rng.shuffle(pool)
    return pool


def holds(c, r, n):
    t = c[0]
    if t == "gt":
        return r[c[1]] < r[c[2]]
    if t == "btw":
        return r[c[3]] < r[c[1]] < r[c[2]]
    if t == "above":
        return r[c[1]] == c[2]
    if t == "notext":
        return 0 < r[c[1]] < n - 1


def orders(names, clues):
    n = len(names)
    out = []
    for perm in itertools.permutations(names):
        r = {p: i for i, p in enumerate(perm)}
        if all(holds(c, r, n) for c in clues):
            out.append(perm)
    return out


def ctext(c, A):
    t = c[0]
    if t == "gt":
        return f"{c[1]} {A['more']} {c[2]}."
    if t == "btw":
        return f"{c[1]} {A['more']} {c[2]} {A['but']} {c[3]}."
    if t == "above":
        return f"Exactly {c[2]} of them {A['pl']} {c[1]}." if c[2] else f"{c[1]} is the {A['sup']}."
    if t == "notext":
        return f"{c[1]} is neither the {A['sup']} nor the {A['inf']}."


def build(names, rng, want_unique=True, max_sol=(2, 12), avoid_above=False):
    truth = list(names)
    rng.shuffle(truth)
    pool = [c for c in clue_pool(truth, rng) if not (avoid_above and c[0] == "above")]
    clues, cur = [], None
    for c in pool:
        if any(c == d for d in clues):
            continue
        sols = orders(names, clues + [c])
        if cur is not None and len(sols) == cur:
            continue  # implied by the clues already chosen
        clues.append(c)
        cur = len(sols)
        if want_unique and len(sols) == 1:
            break
        if not want_unique and max_sol[0] <= len(sols) <= max_sol[1]:
            break
    if want_unique:
        for c in list(clues):
            rest = [d for d in clues if d is not c]
            if len(orders(names, rest)) == 1:
                clues = rest
    sols = orders(names, clues)
    return truth, clues, sols


def kth_items(M, rng, attr_list, plan):
    for band, level, n, rule in plan:
        for i in range(4):
            for _ in range(200):
                A = ATTR[attr_list[i % len(attr_list)]]
                names = sorted(rng.choice(GROUPS)[:n])
                truth, clues, sols = build(names, rng, avoid_above=n <= 4)
                if len(clues) < n - 1:
                    continue
                k = rng.randint(1, n)
                if k > 1 and rng.random() < 0.5:
                    top, word, idx = False, A["inf"], n - k
                    k = n - idx
                else:
                    top, word, idx = True, A["sup"], k - 1
                key = truth[idx]
                q = f"Who is the {ORD[k]}{word}?"
                stem = intro(names, A) + "\n".join(f"- {ctext(c, A)}" for c in clues) + f"\n\n{q}"
                if X.echo(M, stem):
                    continue
                cands = [(truth[n - 1 - idx], f"read the order from the wrong end"), (truth[idx - 1] if idx > 0 else truth[idx + 2], "one place off"),
                         (truth[idx + 1] if idx + 1 < n else truth[idx - 2], "one place off")] + [(p, "not at that place in the only possible order") for p in truth]
                if not mq(M, band, level, stem, key, cands,
                      ["The clues allow exactly one order (checked over every arrangement): " + " > ".join(truth) + f" (from {A['sup']} to {A['inf']}).",
                       f"The {ORD[k]}{word} is {key}."], "Chain the comparisons into one order, from the most to the least",
                      "'… but shorter than …' gives two relations; use both.", rule=rule):
                    continue
                break
            else:
                raise RuntimeError(rule)


def definite_items(M, rng, attr_list, plan):
    for band, level, n, rule in plan:
        for i in range(4):
            for _ in range(500):
                A = ATTR[attr_list[i % len(attr_list)]]
                names = sorted(rng.choice(GROUPS)[:n])
                truth, clues, sols = build(names, rng, want_unique=False, max_sol=(2, 10), avoid_above=True)
                if len(sols) < 2:
                    continue
                given = {(c[1], c[2]) for c in clues if c[0] == "gt"} | {(c[1], c[2]) for c in clues if c[0] == "btw"} | \
                        {(c[3], c[1]) for c in clues if c[0] == "btw"}
                rel = lambda a, b, s: s.index(a) < s.index(b)
                defin = [(a, b) for a in names for b in names if a != b and all(rel(a, b, s) for s in sols) and (a, b) not in given]
                maybe = [(a, b) for a in names for b in names if a != b and any(rel(a, b, s) for s in sols) and not all(rel(a, b, s) for s in sols)]
                if not defin or len(maybe) < 3:
                    continue
                a, b = rng.choice(defin)
                key = f"{a} {A['more']} {b}."
                wr = [(f"{x} {A['more']} {y}.", "possible, but not true in every order the clues allow") for x, y in rng.sample(maybe, 3)]
                stem = intro(names, A) + "\n".join(f"- {ctext(c, A)}" for c in clues) + "\n\nWhich of the following is definitely true?"
                if X.echo(M, stem, [key] + [w for w, _ in wr]):
                    continue
                if not mq(M, band, level, stem, key, wr,
                      [f"The clues allow {len(sols)} orders, e.g. " + "; ".join(" > ".join(s) for s in sols[:3]) + ".",
                       f"{a} is ahead of {b} in every one of them.", "Each other statement fails in at least one allowed order."],
                      "A statement is definite only if it holds in every order the clues allow", "Do not fix an order the clues leave open.", rule=rule):
                    continue
                break
            else:
                raise RuntimeError(rule)


def count_def_items(M, rng, attr_list, band, level, n, rule):
    for i in range(4):
        for _ in range(500):
            A = ATTR[attr_list[i % len(attr_list)]]
            names = sorted(rng.choice(GROUPS)[:n])
            truth, clues, sols = build(names, rng, want_unique=False, max_sol=(2, 8), avoid_above=True)
            if len(sols) < 2:
                continue
            x = rng.choice(names)
            surely = [y for y in names if y != x and all(s.index(y) < s.index(x) for s in sols)]
            maybe = [y for y in names if y != x and any(s.index(y) < s.index(x) for s in sols)]
            k = len(surely)
            if len(maybe) == k or k == 0:
                continue
            stem = intro(names, A) + "\n".join(f"- {ctext(c, A)}" for c in clues) + f"\n\nHow many of them {A['dfn']} {x}?"
            if X.echo(M, stem):
                continue
            if not mq(M, band, level, stem, k, [(len(maybe), "counted everyone who could be ahead"), (k + 1, "counted one person who is not certain"),
                                            (k - 1 if k > 1 else k + 2, "missed a certain one" if k > 1 else "counted two uncertain people"),
                                            (n - 1 - len(maybe), "counted the people definitely behind"),
                                            (n - 1, "assumed everyone else is ahead"), (0, "assumed nothing is certain")],
                  [f"Orders allowed by the clues: {len(sols)}.", f"Ahead of {x} in every one: {', '.join(surely)} → {k}.",
                   f"Ahead in some orders only: {', '.join(y for y in maybe if y not in surely) or 'none'}."],
                  "Definite = true in every allowed order", "Someone who is ahead in only some orders does not count.", rule=rule):
                continue
            break
        else:
            raise RuntimeError(rule)


def numeric_items(M, rng, attr_list, band, level, rule):
    for i in range(4):
        for _ in range(500):
            A = ATTR[attr_list[i % len(attr_list)]]
            n = 5
            names = sorted(rng.choice(GROUPS)[:n])
            truth, clues, sols = build(names, rng, avoid_above=True)
            vals = sorted(rng.sample(range(A["lo"], A["hi"]), n), reverse=True)
            r1, r2 = sorted(rng.sample(range(n), 2))
            if r2 - r1 < 2:
                continue
            j = rng.randint(r1 + 1, r2 - 1)
            lo, hi = vals[r2], vals[r1]
            if hi - lo < 4:
                continue
            key = rng.randint(lo + 1, hi - 1)
            u = A["unit"]
            stem = (intro(names, A) + "\n".join(f"- {ctext(c, A)}" for c in clues) +
                    f"\n\nThe value for the {ORD[r1 + 1]}{A['sup']} is {hi} {u} and for the {ORD[r2 + 1]}{A['sup']} it is {lo} {u}; no two values are "
                    f"equal. Which of the following could be {truth[j]}'s value?")
            if X.echo(M, stem):
                continue
            if not mq(M, band, level, stem, f"{key} {u}", [(f"{hi} {u}", "a value already taken (values are all different)"),
                                                     (f"{hi + rng.randint(2, 6)} {u}", f"{truth[j]} must be below the {ORD[r1 + 1]}{A['sup']}"),
                                                     (f"{lo - rng.randint(2, 6)} {u}", f"{truth[j]} must be above the {ORD[r2 + 1]}{A['sup']}"),
                                                     (f"{lo} {u}", "a value already taken (values are all different)")],
                  ["Only one order fits the clues: " + " > ".join(truth) + ".",
                   f"{truth[j]} is {NTH(j + 1)}, between the {NTH(r1 + 1)} ({hi}) and the {NTH(r2 + 1)} ({lo}).",
                   f"So {truth[j]}'s value lies strictly between {lo} and {hi}: {key} fits."],
                  "Fix the order, then bound the value between its neighbours with known values", "Values are all different, so the bounds themselves are excluded.",
                  rule=rule):
                continue
            break
        else:
            raise RuntimeError(rule)


def diff_items(M, rng, band, level, rule, n, ask_value, as_tita=False, marks=False):
    for i in range(4):
        for _ in range(500):
            names = sorted(rng.choice(GROUPS)[:n])
            base = rng.randint(20, 60)
            facts = []
            order = list(names)
            rng.shuffle(order)
            vals = {order[0]: base}
            for a in order[1:]:
                b = rng.choice([p for p in vals])
                d = rng.choice([v for v in range(-9, 10) if v])
                vals[a] = vals[b] + d
                facts.append(f"{a} scored {abs(d)} marks {'more' if d > 0 else 'fewer'} than {b}." if marks else
                             f"{a} is {abs(d)} years {'older' if d > 0 else 'younger'} than {b}.")
            if len(set(vals.values())) < n:
                continue
            rng.shuffle(facts)
            if ask_value:
                anchor = rng.choice(order)
                tgt = rng.choice([p for p in order if p != anchor])
                key = vals[tgt]
                stem = " ".join(facts) + f" If {anchor} is {vals[anchor]} years old, how old is {tgt}?"
                steps = [f"Take {anchor} = {vals[anchor]} and follow the differences: " + ", ".join(f"{p} = {vals[p]}" for p in order) + ".", f"{tgt} = {key}."]
                if X.echo(M, stem):
                    continue
                if as_tita:
                    X.tita(M, band, level, stem, key, steps, "Fix one age, then add or subtract along the chain",
                           "Older → add, younger → subtract, always relative to the person named second.", rule=rule)
                else:
                    if not mq(M, band, level, stem, key, [(2 * vals[anchor] - key, "added where it should subtract"), (key + 1, "slip in one step"),
                                                      (key - 2, "slip in one step"), (key + 2, "slip in one step")], steps,
                          "Fix one age, then add or subtract along the chain", "Older → add, younger → subtract.", rule=rule, unit=" years"):
                        continue
            else:
                srt = sorted(order, key=lambda p: -vals[p])
                k = rng.randint(1, n - 1)
                key = srt[k - 1]
                stem = " ".join(facts) + (f" Who has the {ORD[k]}highest score?" if marks else f" Who is the {ORD[k]}oldest?")
                if X.echo(M, stem):
                    continue
                if not mq(M, band, level, stem, key, [(srt[n - k], "counted from the youngest"), (srt[k] if k < n else srt[k - 2], "one place off"),
                                                  (srt[k - 2] if k > 1 else srt[k + 1], "one place off")] + [(p, "not at that place") for p in srt],
                      ["Give any one person a convenient age and follow the differences: " + ", ".join(f"{p} = {vals[p]}" for p in order) + ".",
                       "Order: " + " > ".join(srt) + "."], "Convert every comparison into numbers on one scale", "Check the direction of each difference.",
                      rule=rule):
                    continue
            break
        else:
            raise RuntimeError(rule)


def two_attr_items(M, rng, band, level, n, rule):
    for i in range(4):
        for _ in range(500):
            names = sorted(rng.choice(GROUPS)[:n])
            a1, a2 = rng.sample(["height", "weight", "marks", "speed"], 2)
            A1, A2 = ATTR[a1], ATTR[a2]
            t1, c1, s1 = build(names, rng, avoid_above=True)
            t2, c2, s2 = build(names, rng, avoid_above=True)
            if t1 == t2:
                continue
            k = rng.randint(2, n - 1)
            group = t1[:k]
            if len(group) < 2:
                continue
            best = min(group, key=lambda p: t2.index(p))
            key = best
            stem = (f"{', '.join(names[:-1])} and {names[-1]} are compared by {A1['noun']} and by {A2['noun']}; no two are equal in either.\n\n"
                    f"By {A1['noun']}:\n" + "\n".join(f"- {ctext(c, A1)}" for c in c1) + f"\n\nBy {A2['noun']}:\n" +
                    "\n".join(f"- {ctext(c, A2)}" for c in c2) +
                    f"\n\nOf the {k} people ranked highest by {A1['noun']}, who ranks highest by {A2['noun']}?")
            if X.echo(M, stem):
                continue
            if not mq(M, band, level, stem, key, [(t2[0], "took the overall leader of the second comparison"), (t1[0], "answered from the first comparison only"),
                                              (max(group, key=lambda p: t2.index(p)), "took the lowest of the group")] +
                  [(p, "not the highest of that group in the second comparison") for p in group] + [(p, "not in the group") for p in t1[k:]],
                  [f"First comparison order: {' > '.join(t1)} → top {k}: {', '.join(group)}.", f"Second comparison order: {' > '.join(t2)}.",
                   f"Highest of the group there: {key}."], "Solve each comparison separately, then combine", "Keep the two orders apart.", rule=rule):
                continue
            break
        else:
            raise RuntimeError(rule)


def age_items():
    rng = random.Random("QRG-ORD-AGE")
    HA = ["height", "age"]
    kth_items(AGE, rng, HA, [(1, "L1", 4, "ord-kth-4"), (1, "L1", 4, "ord-kth-4b"), (1, "L2", 5, "ord-kth-5")])
    definite_items(AGE, rng, HA, [(1, "L2", 5, "ord-definite-5")])
    kth_items(AGE, rng, HA, [(2, "L2", 6, "ord-kth-6")])
    numeric_items(AGE, rng, HA, 2, "L2", "ord-numeric-bound")
    count_def_items(AGE, rng, HA, 2, "L3", 6, "ord-count-definite")
    diff_items(AGE, rng, 2, "L3", "ord-age-difference", 5, True, as_tita=True)
    kth_items(AGE, rng, HA, [(3, "L3", 7, "ord-kth-7")])
    definite_items(AGE, rng, HA, [(3, "L3", 7, "ord-definite-7")])


def cmp_items():
    rng = random.Random("QRG-ORD-CMP")
    OT = ["marks", "weight", "speed", "savings"]
    kth_items(CMP, rng, OT, [(1, "L1", 4, "cmp-kth-4"), (1, "L1", 4, "cmp-kth-4b"), (1, "L2", 5, "cmp-kth-5")])
    diff_items(CMP, rng, 1, "L2", "cmp-difference-order", 4, False, marks=True)
    kth_items(CMP, rng, OT, [(2, "L2", 6, "cmp-kth-6")])
    two_attr_items(CMP, rng, 2, "L2", 5, "cmp-two-attributes")
    numeric_items(CMP, rng, OT, 2, "L3", "cmp-numeric-bound")
    count_def_items(CMP, rng, OT, 2, "L3", 6, "cmp-count-definite")
    two_attr_items(CMP, rng, 3, "L3", 6, "cmp-two-attributes-6")
    definite_items(CMP, rng, OT, [(3, "L3", 7, "cmp-definite-7")])


# ═══════════════════════ position from either end ═══════════════════════
PEOPLE = ["Anil", "Bina", "Chetna", "Deepak", "Esha", "Firoz", "Gita", "Harish", "Ila", "Jeevan", "Kiran", "Lalita", "Mohit", "Nisha"]


def pos_items():
    rng = random.Random("QRG-POS")
    pc = itertools.cycle(PEOPLE)

    def em(band, level, stem, key, cands, steps, formula, trap, rule, tita=False):
        if X.echo(POS, stem):
            return False
        if tita:
            X.tita(POS, band, level, stem, key, steps, formula, trap, rule=rule)
        else:
            if not mq(POS, band, level, stem, key, cands, steps, formula, trap, rule=rule):
                return False
        return True

    def loop(fn):
        for _ in range(300):
            if fn():
                return
        raise RuntimeError(fn)

    def convert():
        a, n = next(pc), rng.randint(25, 60)
        k = rng.randint(3, n - 3)
        side = rng.choice(["left", "right"])
        other = "right" if side == "left" else "left"
        return em(1, "L1", f"In a row of {n} children, {a} is {NTH(k)} from the {side} end. What is {a}'s position from the {other} end?", n - k + 1, [],
                  [f"Position from the {other} = total − position from the {side} + 1 = {n} − {k} + 1 = {n - k + 1}."],
                  "From one end + from the other end = total + 1", "Do not forget the + 1.", "pos-convert", tita=True)

    def between_same():
        a, b = next(pc), next(pc)
        p, q = sorted(rng.sample(range(2, 30), 2))
        if q - p < 3:
            return False
        key = q - p - 1
        return em(1, "L1", f"In a queue, {a} is {NTH(p)} from the front and {b} is {NTH(q)} from the front. How many people stand between them?", key,
                  [(q - p, "forgot to exclude one of the two"), (q - p + 1, "included both of them"), (key - 1, "subtracted one too many")],
                  [f"Between = {q} − {p} − 1 = {key}."], "Between two positions counted from the same end = difference − 1",
                  "The two people themselves are not 'between'.", "pos-between-same-end")

    def between_ends(level, overlap, rule, band):
        a, b = next(pc), next(pc)
        n = rng.randint(30, 60)
        x = rng.randint(5, n - 10)
        y = rng.randint(5, n - 10)
        bl = n - y + 1
        if overlap != (bl < x) or abs(bl - x) < 3:
            return False
        key = abs(bl - x) - 1
        return em(band, level, f"In a row of {n} people facing north, {a} is {NTH(x)} from the left end and {b} is {NTH(y)} from the right end. "
                  f"How many people are there between {a} and {b}?", key,
                  ([(x + y - n, "did not remove the two people themselves from the overlap"), (abs(n - x - y), "used total − positions as if they had not crossed")]
                   if overlap else []) + [(key + 1, "counted one of the two"), (key + 2, "counted both of them"),
                                          (key - 1 if key > 1 else key + 3, "subtracted one too many" if key > 1 else "counted the end people too")],
                  [f"{b} from the left = {n} − {y} + 1 = {bl}.", f"Between = |{bl} − {x}| − 1 = {key}."],
                  "Convert both positions to the same end first", "If they cross over, total − positions goes negative or wrong.", rule)

    def swap(level, rule, band, want_total=False):
        a, b = next(pc), next(pc)
        n = rng.randint(25, 50)
        pa, pb = rng.sample(range(3, n - 2), 2)
        # after swapping a stands at pb
        if want_total:
            # a: pa from left; b: rb from right; after swap a is pb from left -> total = pb + rb - 1
            rb = n - pb + 1
            return em(band, level, f"In a row, {a} is {NTH(pa)} from the left and {b} is {NTH(rb)} from the right. When they swap places, "
                      f"{a} becomes {NTH(pb)} from the left. How many people are in the row?", n,
                      [(pa + rb - 1, "used the old position of the first person"), (pb + rb, "forgot the − 1"), (pb + rb - 2, "subtracted 2"),
                       (pa + pb, "added the two positions from the left")],
                      [f"After the swap {a} stands where {b} stood, so that place is {NTH(pb)} from the left and {NTH(rb)} from the right.",
                       f"Total = {pb} + {rb} − 1 = {n}."], "One place known from both ends → total = left + right − 1",
                      "Use the place both positions describe — the place after the swap.", rule)
        rb_new = n - pa + 1
        return em(band, level, f"In a row of {n} people, {a} is {NTH(pa)} from the left and {b} is {NTH(pb)} from the left. If they swap places, "
                  f"what will {b}'s position be from the right end?", rb_new,
                  [(n - pb + 1, f"gave {b}'s old position from the right"), (pa, "gave the position from the left"), (rb_new + 1, "forgot the − 1 / + 1"),
                   (rb_new - 1, "subtracted one too many")],
                  [f"After the swap {b} stands at {a}'s old place: {NTH(pa)} from the left.", f"From the right: {n} − {pa} + 1 = {rb_new}."],
                  "Swap → each takes the other's place", "Convert at the end, after the swap.", rule)

    def middle(band, level):
        n = rng.choice(range(21, 61, 2))
        mid = (n + 1) // 2
        k = rng.randint(3, mid - 2)
        a = next(pc)
        side = rng.choice(["left", "right"])
        pl = mid - k if side == "left" else mid + k
        key = n - pl + 1
        return em(band, level, f"In a row of {n} boys facing north, Ravi stands exactly in the middle. {a} is {NTH(k)} to the {side} of Ravi. "
                  f"What is {a}'s position from the right end?", key,
                  [(pl, "gave the position from the left"), (n - (mid + k if side == 'left' else mid - k) + 1, "moved the wrong way from the middle"),
                   (key + 1, "slip in the + 1"), (key - 1, "slip in the + 1")],
                  [f"Middle of {n} = {nth(mid)} from either end.", f"{a} from the left = {pl}.", f"From the right = {n} − {pl} + 1 = {key}."],
                  "Middle of n (odd) = (n + 1)/2", "Facing north: left is the west end.", "pos-middle")

    def join(band, level):
        n = rng.randint(20, 45)
        a = next(pc)
        k = rng.randint(4, n - 4)
        j1, j2 = rng.randint(2, 8), rng.randint(2, 8)
        key = (n + j1 + j2) - (k + j1) + 1
        return em(band, level, f"In a row of {n} students, {a} is {NTH(k)} from the left. Then {j1} more students join at the left end and {j2} at the right end. "
                  f"What is {a}'s position from the right now?", key,
                  [(n - k + 1, "ignored the students who joined"), (n - k + 1 + j1, "added the left-end students on the right"),
                   (k + j1, "gave the new position from the left"), (key + 1, "slip in the + 1")],
                  [f"New total = {n} + {j1} + {j2} = {n + j1 + j2}; new left position = {k} + {j1} = {k + j1}.", f"From the right = {n + j1 + j2} − {k + j1} + 1 = {key}."],
                  "Only joiners on the far side change the position counted from that side", "Joiners on the left do not change the count from the right.",
                  "pos-join")

    def swap_between(band, level):
        a, b = next(pc), next(pc)
        n = rng.randint(30, 55)
        pa, pb = sorted(rng.sample(range(3, n - 2), 2))
        if pb - pa < 4:
            return False
        rb = n - pb + 1
        key = pb - pa - 1
        return em(band, level, f"In a row, {a} is {NTH(pa)} from the left and {b} is {NTH(rb)} from the right. When they swap places, {a} becomes "
                  f"{NTH(pb)} from the left. How many people are between them?", key,
                  [(pb - pa, "forgot the − 1"), (abs(rb - pa) - 1, "subtracted positions measured from opposite ends"), (key + 2, "counted both of them"),
                   (pb + pa, "added the positions")],
                  [f"After the swap {a} stands at {b}'s old place, so {b} was {NTH(pb)} from the left.",
                   f"Between = {pb} − {pa} − 1 = {key} (the total is not needed)."], "Convert both to one end, then difference − 1", "Swapping does not change how many are between them.",
                  "pos-swap-between")

    def rel_total(band, level):
        a, b = next(pc), next(pc)
        n = rng.randint(30, 55)
        pb = rng.randint(15, n - 5)
        d = rng.randint(3, 9)
        pa = pb - d
        rb = n - pb + 1
        return em(band, level, f"{a} is {NTH(d)} to the left of {b}, who is {NTH(rb)} from the right end of a row. {a} is {NTH(pa)} from the left end. "
                  f"How many people are in the row?", n,
                  [(pa + rb - 1, "treated the two as the same person"), (pa + d + rb, "forgot to subtract 1"), (pa + d + rb - 2, "subtracted 2"),
                   (pa + rb + d - 1 + 1, "counted the person between twice")],
                  [f"{b} from the left = {pa} + {d} = {pb}.", f"Total = {pb} + {rb} − 1 = {n}."], "Locate one person from both ends, then left + right − 1",
                  "'k-th to the left of B' means k places from B, not k people between.", "pos-relative-total")

    for _ in range(4):
        loop(convert)
    for _ in range(4):
        loop(between_same)
    for _ in range(4):
        loop(lambda: between_ends("L2", False, "pos-between-ends", 1))
    for _ in range(4):
        loop(lambda: swap("L2", "pos-swap", 1))
    for _ in range(4):
        loop(lambda: between_ends("L2", True, "pos-between-overlap", 2))
    for _ in range(4):
        loop(lambda: middle(2, "L2"))
    for _ in range(4):
        loop(lambda: swap("L3", "pos-swap-total", 2, want_total=True))
    for _ in range(4):
        loop(lambda: join(2, "L3"))
    for _ in range(4):
        loop(lambda: swap_between(3, "L3"))
    for _ in range(4):
        loop(lambda: rel_total(3, "L3"))


# ═══════════════════════ total count from positions ═══════════════════════
def tot_items():
    rng = random.Random("QRG-TOT")
    pc = itertools.cycle(PEOPLE[::-1])

    def em(band, level, stem, key, cands, steps, formula, trap, rule, tita=False):
        if X.echo(TOT, stem):
            return False
        if tita:
            X.tita(TOT, band, level, stem, key, steps, formula, trap, rule=rule)
        else:
            if not mq(TOT, band, level, stem, key, cands, steps, formula, trap, rule=rule):
                return False
        return True

    def loop(fn):
        for _ in range(300):
            if fn():
                return
        raise RuntimeError(fn)

    def one():
        a, t, b = next(pc), rng.randint(5, 30), rng.randint(5, 30)
        return em(1, "L1", f"{a} is {NTH(t)} from the top and {NTH(b)} from the bottom in a class ranking. How many students are in the class?", t + b - 1, [],
                  [f"Total = {t} + {b} − 1 = {t + b - 1} ({a} is counted in both)."], "Total = from one end + from the other − 1",
                  "The person is counted twice; subtract 1.", "tot-one-person", tita=True)

    def passfail():
        a, t, b, f = next(pc), rng.randint(5, 25), rng.randint(5, 25), rng.randint(3, 12)
        p = t + b - 1
        return em(1, "L1", f"Among the students who passed, {a} ranks {NTH(t)} from the top and {NTH(b)} from the bottom. {f} students failed and none were absent. "
                  f"How many students are in the class?", p + f,
                  [(p, "left out those who failed"), (t + b + f, "forgot the − 1"), (p + f - 1, "subtracted 1 twice"), (t + b - 1 - f, "subtracted the failures")],
                  [f"Passed = {t} + {b} − 1 = {p}.", f"Class = {p} + {f} = {p + f}."], "Total = passed + failed", "The ranking covers only those who passed.",
                  "tot-pass-fail")

    def two(band, level, mode, rule):
        a, b = next(pc), next(pc)
        x, y, k = rng.randint(4, 20), rng.randint(4, 20), rng.randint(2, 12)
        n_far = x + y + k
        n_near = x + y - k - 2
        valid_near = n_near >= max(x, y) + 0 and x - k - 1 >= 1 and n_near - y + 1 != x
        if mode == "plain":
            key = n_far
            q = f"{a} is {NTH(x)} from the left and {b} is {NTH(y)} from the right of a row, and there are {k} people between them, with {a} to the left of {b}. How many people are in the row?"
            cands = [(x + y + k - 1, "subtracted 1 for no reason"), (x + y + k + 2, "counted both people again"), (n_near, "assumed they had crossed over"),
                     (x + y - k, "subtracted the people between")]
            steps = [f"Left part: {x} (up to {a}), then {k} between, then {y} (from {b} to the right end).", f"Total = {x} + {k} + {y} = {key}."]
        else:
            if not valid_near:
                return False
            key = n_near
            q = (f"{a} is {NTH(x)} from the left and {b} is {NTH(y)} from the right of a row, and there are {k} people between them. "
                 f"What is the smallest number of people the row can have?")
            cands = [(n_far, "assumed they had not crossed over"), (n_near + 1, "slip in the overlap count"), (n_near - 1, "slip in the overlap count"),
                     (x + y - k, "subtracted the people between without the overlap correction")]
            steps = [f"If {b} is left of {a}: {b} from the left = {x} − {k} − 1 = {x - k - 1}.", f"Total = {x - k - 1} + {y} − 1 = {key} (the other case gives {n_far}).",
                     "Smallest possible = " + str(key) + "."]
        return em(band, level, q, key, cands, steps, "Non-overlap: x + k + y; overlap: x + y − k − 2", "Check both cases when 'smallest' is asked.", rule)

    def swapped(band, level):
        a, b = next(pc), next(pc)
        n = rng.randint(25, 50)
        pa = rng.randint(3, n - 3)
        pb = rng.randint(3, n - 3)
        if pa == pb:
            return False
        rb = n - pb + 1
        return em(band, level, f"{a} is {NTH(pa)} from the left and {b} is {NTH(rb)} from the right in a row. They swap places, and {b} becomes "
                  f"{NTH(n - pa + 1)} from the right. How many people are in the row?", n,
                  [(pa + rb - 1, "combined the two old positions"), (pa + (n - pa + 1), "forgot the − 1"), (rb + (n - pa + 1) - 1, "added two positions from the right"),
                   (n - 1, "subtracted one too many")],
                  [f"After the swap {b} stands at {a}'s old place: {NTH(pa)} from the left and {NTH(n - pa + 1)} from the right.",
                   f"Total = {pa} + {n - pa + 1} − 1 = {n}."], "Find one place known from both ends", "Use the same place for both counts.", "tot-swap")

    def middle(band, level):
        a = next(pc)
        k = rng.randint(6, 30)
        return em(band, level, f"{a} stands exactly in the middle of a row and is {NTH(k)} from the left end. How many people are in the row?", 2 * k - 1,
                  [(2 * k, "doubled without removing the double count"), (2 * k + 1, "added 1 instead of subtracting"), (k * 2 - 2, "subtracted 2"),
                   (k + 1, "added only one side")],
                  [f"Middle → {NTH(k)} from both ends.", f"Total = {k} + {k} − 1 = {2 * k - 1}."], "Middle person: total = 2k − 1", "Count the middle person once.",
                  "tot-middle")

    def three(band, level):
        a, b, c = next(pc), next(pc), next(pc)
        x = rng.randint(4, 15)
        g1, g2 = rng.randint(2, 9), rng.randint(2, 9)
        y = rng.randint(4, 15)
        n = x + g1 + 1 + g2 + 1 + y - 1
        return em(band, level, f"In a row, {a} is {NTH(x)} from the left. {b} is to the right of {a} with {g1} people between them, and {c} is to the right of {b} "
                  f"with {g2} people between them. {c} is {NTH(y)} from the right end. How many people are in the row?", n,
                  [(n + 1, "counted one person twice"), (n - 1, "left out one person"), (x + g1 + g2 + y, f"left out {b}"), (n + 2, "counted both B and C twice")],
                  [f"Up to {a}: {x}; then {g1} people, then {b}; then {g2} people, then {c}; then {y - 1} more to the right end.",
                   f"Total = {x} + {g1} + 1 + {g2} + 1 + {y - 1} = {n}."], "Add the blocks in order; count every named person once",
                  "Do not forget the middle person.", "tot-three-persons")

    def grid(band, level):
        a = next(pc)
        l, r, f, b = (rng.randint(2, 9) for _ in range(4))
        rows, cols = f + b - 1, l + r - 1
        key = rows * cols
        return em(band, level, f"Students stand in rows and columns, every row having the same number of students. {a} is {NTH(l)} from the left and {NTH(r)} "
                  f"from the right in a row, and {NTH(f)} from the front and {NTH(b)} from the back in a column. How many students are there?", key,
                  [((l + r) * (f + b), "forgot to subtract 1 in each direction"), (cols + rows, "added rows and columns"), (cols * (f + b), "forgot the − 1 for the column"),
                   ((l + r) * rows, "forgot the − 1 for the row")],
                  [f"Students per row = {l} + {r} − 1 = {cols}; number of rows = {f} + {b} − 1 = {rows}.", f"Total = {cols} × {rows} = {key}."],
                  "Total = (left + right − 1) × (front + back − 1)", "Subtract 1 in each direction.", "tot-grid")

    for _ in range(4):
        loop(one)
    for _ in range(4):
        loop(passfail)
    for _ in range(4):
        loop(lambda: two(1, "L2", "plain", "tot-two-persons"))
    for _ in range(4):
        loop(lambda: swapped(1, "L2"))
    for _ in range(4):
        loop(lambda: two(2, "L2", "min", "tot-minimum"))
    for _ in range(4):
        loop(lambda: middle(2, "L2"))
    for _ in range(4):
        loop(lambda: three(2, "L3"))
    for _ in range(4):
        loop(lambda: two(2, "L3", "min", "tot-minimum-b"))
    for _ in range(4):
        loop(lambda: grid(3, "L3"))
    for _ in range(4):
        loop(lambda: three(3, "L3"))


age_items()
cmp_items()
pos_items()
tot_items()
X.finish()
