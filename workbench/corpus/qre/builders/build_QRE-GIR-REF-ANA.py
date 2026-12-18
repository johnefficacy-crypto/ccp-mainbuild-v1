"""QRE-GIR-REF-ANA builder (QR-REF-1): Analogy and classification — 3 microtopics × 40 (16 · 16 · 8).

* number / letter analogies: examples are checked against a family of number rules (powers, ×k, +k,
  n² ± k, n³ ± k, n(n ± 1), …) and the key is kept only if every rule that fits the examples gives the
  same answer; letter analogies are position shifts computed letter by letter;
* odd one out: number and letter groups are generated so that exactly one option breaks the rule (each
  option is tested against the rule); word groups come from curated category lists with clear membership;
* word analogies: curated relation frames (worker → tool / material / product, animal → young / sound /
  home, word → synonym / antonym, instrument → what it measures, collective nouns); every distractor is
  linked to the third term by a DIFFERENT relation, which is what makes it wrong.
Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import itertools, math, random, string  # noqa: E402
from qrref_common import GirBatch, EchoError  # noqa: E402

X = GirBatch("ANA")
X.clean_default = True
NLA = "reas-number-and-letter-analogy-2d75e3a9"
ODD = "reas-odd-one-out-from-a-list-f44030fa"
WMA = "reas-word-and-meaning-analogy-101b7b75"
A = string.ascii_uppercase
P = lambda c: A.index(c) + 1
Lt = lambda p: A[(p - 1) % 26]


SEEN = set()


def mq(*a, **k):
    if (a[0], a[3]) in SEEN:  # same stem already used in this microtopic
        return False
    SEEN.add((a[0], a[3]))
    try:
        X.mcq(*a, **k)
        return True
    except EchoError:
        return False


def loop(fn, n=400):
    for _ in range(n):
        if fn():
            return
    raise RuntimeError(fn)


# ═══════════════════════ number and letter analogy ═══════════════════════
RULES = {}
for k in range(2, 4):
    RULES[f"n^{k}"] = (lambda k: lambda n: n ** k)(k)
for c in range(-5, 6):
    if c:
        RULES[f"n^2{c:+d}"] = (lambda c: lambda n: n * n + c)(c)
        RULES[f"n^3{c:+d}"] = (lambda c: lambda n: n ** 3 + c)(c)
for k in range(2, 10):
    RULES[f"×{k}"] = (lambda k: lambda n: n * k)(k)
for k in range(1, 20):
    RULES[f"+{k}"] = (lambda k: lambda n: n + k)(k)
RULES["n(n+1)"] = lambda n: n * (n + 1)
RULES["n(n-1)"] = lambda n: n * (n - 1)
RULES["n^2+n+1"] = lambda n: n * n + n + 1
RULES["2n^2"] = lambda n: 2 * n * n
RULES["n^3-n"] = lambda n: n ** 3 - n
RULES["(n+1)^2"] = lambda n: (n + 1) ** 2
RULES["(n-1)^2"] = lambda n: (n - 1) ** 2
TEXT = {"n(n+1)": "n × (n + 1)", "n(n-1)": "n × (n − 1)", "n^2+n+1": "n² + n + 1", "2n^2": "2 × n²", "n^3-n": "n³ − n",
        "(n+1)^2": "(n + 1)²", "(n-1)^2": "(n − 1)²"}


def rtext(r):
    if r in TEXT:
        return TEXT[r]
    if r.startswith("n^"):
        return r.replace("n^2", "n²").replace("n^3", "n³").replace("+", " + ").replace("-", " − ")
    return f"n {r}" if r[0] in "×+" else r


def nla_items():
    rng = random.Random("QRG-ANA-NLA")

    def num(band, level, rule_pool, n_ex, tag):
        def go():
            r = rng.choice(rule_pool)
            f = RULES[r]
            xs = rng.sample(range(2, 13), n_ex + 1)
            ex, t = xs[:n_ex], xs[n_ex]
            pairs = [(x, f(x)) for x in ex]
            fit = [q for q, g in RULES.items() if all(g(x) == y for x, y in pairs)]
            if {RULES[q](t) for q in fit} != {f(t)}:
                return False
            key = f(t)
            stem = (" :: ".join(f"{x} : {y}" for x, y in pairs) + f" :: {t} : ?" if n_ex > 1 else f"{pairs[0][0]} : {pairs[0][1]} :: {t} : ?")
            stem = f"Find the number that completes the analogy.\n\n{stem}"
            wrong = [(RULES[q](t), f"applied the rule {rtext(q)}, which does not fit every example") for q in RULES
                     if q not in fit and RULES[q](t) != key and all(abs(RULES[q](x) - y) <= max(3, y // 4) for x, y in pairs[:1])]
            rng.shuffle(wrong)
            cands = wrong[:4] + [(key + 1, "off by one"), (key - 1, "off by one"), (key + t, "added an extra n")]
            return mq(NLA, band, level, stem, key, cands,
                      [f"Rule: " + ", ".join(f"{x} → {y}" for x, y in pairs) + f" all fit {rtext(r)}.",
                       f"Every rule that fits the example(s) gives {key} for {t}.", f"{t} → {key}."],
                      "Find one rule that turns every left number into its right number", "Test the rule on every given pair.", rule=f"nla-{tag}")
        for _ in range(4):
            loop(go)

    def letters(band, level, kind, tag):
        def go():
            n = rng.choice([3, 4])
            a, c = ("".join(rng.sample(A, n)) for _ in range(2))
            if kind == "shift":
                ks = [rng.choice([1, 2, 3, -1, -2])] * n if rng.random() < 0.5 else [rng.choice([1, 2, -1, 3]) for _ in range(n)]
                enc = lambda w: "".join(Lt(P(ch) + k) for ch, k in zip(w, ks))
                how = "letter-by-letter shifts " + ", ".join(f"{k:+d}" for k in ks)
            elif kind == "reverse":
                k = rng.choice([1, 2, -1])
                ks = [k] * n
                enc = lambda w: "".join(Lt(P(ch) + k) for ch in w[::-1])
                how = f"the group is reversed, then every letter moves {k:+d}"
            else:  # opposite letters
                enc = lambda w: "".join(Lt(27 - P(ch)) for ch in w)
                ks = None
                how = "each letter is replaced by its opposite (A↔Z, B↔Y, …)"
            b, key = enc(a), enc(c)
            alts = []
            for j in range(n):
                for dd in (1, -1):
                    alts.append((key[:j] + Lt(P(key[j]) + dd) + key[j + 1:], f"letter {j + 1} one place off"))
            alts = [(key[::-1], "wrote the letters in reverse order")] + alts
            if kind == "reverse":
                alts.insert(0, ("".join(Lt(P(ch) + ks[0]) for ch in c), "did not reverse the group"))
            rng.shuffle(alts)
            stem = f"Find the letter group that completes the analogy.\n\n{a} : {b} :: {c} : ?"
            return mq(NLA, band, level, stem, key, alts, [f"{a} → {b}: {how}.", f"Apply the same to {c}: {key}."],
                      "Compare the two groups position by position", "Check every position; shifts may differ.", rule=f"nla-{tag}")
        for _ in range(4):
            loop(go)

    def letter_number(band, level, tag, mode):
        def go():
            if mode == "square":
                a, c = rng.sample(A[1:15], 2)
                f = lambda ch: P(ch) ** 2
                how = "position squared"
                al = lambda ch: [(P(ch) * 2, "doubled the position"), ((27 - P(ch)) ** 2, "used the reverse position"), (P(ch) ** 2 + 1, "one too many")]
            elif mode == "wordsum":
                a, c = rng.sample(["CAT", "DOG", "SUN", "PEN", "BOX", "MAP", "INK", "TOY", "JAM", "OWL", "FAN", "RUG"], 2)
                f = lambda w: sum(P(ch) for ch in w)
                how = "sum of the letter positions"
                al = lambda w: [(sum(27 - P(ch) for ch in w), "used reverse positions"), (f(w) + len(w), "added the number of letters"),
                                (f(w) - 1, "one less")]
            else:  # product of two letters
                a = "".join(rng.sample(A[:12], 2))
                c = "".join(rng.sample(A[:12], 2))
                f = lambda w: P(w[0]) * P(w[1])
                how = "product of the two letter positions"
                al = lambda w: [(P(w[0]) + P(w[1]), "added instead of multiplying"), (f(w) + 1, "one too many"),
                                ((27 - P(w[0])) * (27 - P(w[1])), "used reverse positions")]
            if a == c:
                return False
            key = f(c)
            stem = f"Find the number that completes the analogy.\n\n{a} : {f(a)} :: {c} : ?"
            return mq(NLA, band, level, stem, key, al(c) + [(key + 2, "slip in the arithmetic"), (key - 2, "slip in the arithmetic")],
                      [f"{a} → {f(a)}: {how}.", f"{c} → {key}."], "Turn letters into alphabet positions (A = 1) and find the operation",
                      "Use the rule that turns the example exactly into its number; check it before applying.", rule=f"nla-{tag}")
        for _ in range(4):
            loop(go)

    def pair_choice(band, level, tag):
        def go():
            r = rng.choice(["n^2+1", "n^3-1", "n(n+1)", "n^2-1", "2n^2", "n^3+1"])
            f = RULES[r]
            xs = rng.sample(range(2, 13), 5)
            given = (xs[0], f(xs[0]))
            key = f"{xs[1]} : {f(xs[1])}"
            others = []
            for x in xs[2:]:
                y = f(x) + rng.choice([-2, -1, 1, 2])
                fit = [q for q in RULES if RULES[q](given[0]) == given[1] and RULES[q](x) == y]
                if fit:
                    return False
                others.append((f"{x} : {y}", f"{x} under {rtext(r)} gives {f(x)}, not {y}"))
            stem = f"Which pair has the same relationship as {given[0]} : {given[1]}?"
            fit_all = [q for q in RULES if RULES[q](given[0]) == given[1]]
            if any(RULES[q](xs[1]) != f(xs[1]) for q in fit_all):
                return False
            return mq(NLA, band, level, stem, key, others, [f"{given[0]} → {given[1]}: {rtext(r)}.", f"{key} follows it; each other pair misses by 1 or 2."],
                      "Find the rule from the given pair, then test every option", "Options are deliberately close to the rule; compute exactly.", rule=f"nla-{tag}")
        for _ in range(4):
            loop(go)

    num(1, "L1", ["n^2", "n^3"], 2, "power")
    letters(1, "L1", "shift", "letter-shift")
    num(1, "L2", [r for r in RULES if r.startswith("n^2") and len(r) > 3], 2, "power-plus")
    letter_number(1, "L2", "letter-square", "square")
    num(2, "L2", ["n(n+1)", "n(n-1)", "n^2+n+1"], 2, "product")
    letters(2, "L2", "reverse", "letter-reverse")
    num(2, "L3", [r for r in RULES if r.startswith("n^3") and len(r) > 3], 2, "cube-plus")
    letter_number(2, "L3", "word-sum", "wordsum")
    pair_choice(3, "L3", "pair-choice")
    letters(3, "L3", "opposite", "letter-opposite")


# ═══════════════════════ odd one out ═══════════════════════
CATS = {
    "fruit": ["Mango", "Guava", "Papaya", "Banana", "Apple", "Grapes", "Orange", "Pineapple", "Litchi"],
    "vegetable": ["Potato", "Carrot", "Cabbage", "Spinach", "Onion", "Radish", "Cauliflower", "Beetroot"],
    "bird": ["Sparrow", "Parrot", "Eagle", "Crow", "Pigeon", "Peacock", "Kingfisher", "Vulture"],
    "mammal": ["Tiger", "Elephant", "Whale", "Dolphin", "Bat", "Horse", "Camel", "Giraffe"],
    "metal": ["Iron", "Copper", "Silver", "Gold", "Zinc", "Aluminium", "Nickel"],
    "non-metal": ["Carbon", "Sulphur", "Oxygen", "Iodine", "Nitrogen", "Phosphorus"],
    "string instrument": ["Sitar", "Violin", "Guitar", "Veena", "Sarod", "Santoor"],
    "percussion instrument": ["Tabla", "Drum", "Mridangam", "Dholak", "Kettledrum"],
    "wind instrument": ["Flute", "Shehnai", "Trumpet", "Clarinet", "Saxophone"],
    "plane figure": ["Square", "Circle", "Triangle", "Rectangle", "Pentagon", "Rhombus"],
    "solid figure": ["Cube", "Sphere", "Cone", "Cylinder", "Pyramid", "Cuboid"],
    "unit of length": ["Metre", "Kilometre", "Mile", "Inch", "Centimetre", "Yard"],
    "unit of mass": ["Kilogram", "Gram", "Tonne", "Milligram", "Quintal"],
    "measuring instrument": ["Thermometer", "Barometer", "Hygrometer", "Odometer", "Ammeter", "Anemometer"],
    "viewing instrument": ["Telescope", "Microscope", "Periscope", "Binoculars"],
}
CLOSE = [("fruit", "vegetable"), ("bird", "mammal"), ("metal", "non-metal"), ("string instrument", "percussion instrument"),
         ("string instrument", "wind instrument"), ("percussion instrument", "wind instrument"), ("plane figure", "solid figure"),
         ("unit of length", "unit of mass"), ("measuring instrument", "viewing instrument")]


def is_prime(n):
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


def odd_items():
    rng = random.Random("QRG-ANA-ODD")

    def emit(band, level, stem, key, others, why, formula, trap, rule):
        return mq(ODD, band, level, stem, key, [(o, "fits the common rule of the group") for o in others], why, formula, trap, rule=rule)

    def squares(band, level):
        sq = rng.sample(range(6, 32), 3)
        nums = [s * s for s in sq]
        bad = rng.choice(sq) ** 2 + rng.choice([-2, -1, 1, 2, 3])
        if any(math.isqrt(bad) ** 2 == bad for _ in [0]):
            return False
        return emit(band, level, f"Which number is the odd one out?\n\n{', '.join(map(str, sorted(nums + [bad])))}", bad, nums,
                    [f"{', '.join(f'{x} = {math.isqrt(x)}²' for x in nums)} are perfect squares.", f"{bad} is not a perfect square."],
                    "Look for the property three numbers share", "Close neighbours of a square are a common trap.", "odd-squares")

    def category(band, level, close=True, rule="odd-category"):
        a, b = rng.choice(CLOSE) if close else rng.sample(list(CATS), 2)
        rng.shuffle(l := [a, b])
        a, b = l
        grp = rng.sample(CATS[a], 3)
        key = rng.choice(CATS[b])
        return emit(band, level, f"Which word is the odd one out?\n\n{', '.join(sorted(grp + [key]))}", key, grp,
                    [f"{', '.join(grp)}: each is a {a}.", f"{key} is a {b}."], "Name the class that three of the words belong to",
                    "Pick the narrowest class that still contains three of them.", rule)

    def letter_gap(band, level, opposite=False):
        groups = []
        if opposite:
            for _ in range(3):
                s = rng.randint(1, 13)
                groups.append(Lt(s) + Lt(27 - s))
            s = rng.randint(1, 13)
            bad = Lt(s) + Lt(27 - s + rng.choice([-1, 1]))
            why = "the two letters of each group are opposites (positions add to 27)"
        else:
            g = rng.choice([2, 3, 4])
            for _ in range(3):
                s = rng.randint(1, 26 - 2 * g)
                groups.append("".join(Lt(s + i * g) for i in range(3)))
            s = rng.randint(1, 20)
            g2 = g + rng.choice([-1, 1])
            bad = Lt(s) + Lt(s + g) + Lt(s + g + g2)
            why = f"each group moves +{g}, +{g}"
        if bad in groups or len(set(groups)) < 3:
            return False
        return emit(band, level, f"Which letter group is the odd one out?\n\n{', '.join(sorted(groups + [bad]))}", bad, groups,
                    [f"{', '.join(groups)}: {why}.", f"{bad} breaks the pattern."], "Convert letters to positions and compare the gaps",
                    "Check every gap, not only the first.", "odd-letter-opposite" if opposite else "odd-letter-gap")

    def pair_rule(band, level, triple=False):
        r = rng.choice(["n^2+1", "n^2-1", "n^3+1", "n(n+1)", "2n^2"] if not triple else ["sum", "prod"])
        if triple:
            ts = []
            for _ in range(3):
                a, b = rng.randint(2, 12), rng.randint(2, 12)
                ts.append((a, b, a * b + a + b if r == "sum" else a * b - (a + b)))
            a, b = rng.randint(2, 12), rng.randint(2, 12)
            good = a * b + a + b if r == "sum" else a * b - (a + b)
            bad_t = (a, b, good + rng.choice([-2, -1, 1, 2]))
            fmt = lambda t: f"({t[0]}, {t[1]}, {t[2]})"
            desc = "third = first × second + first + second" if r == "sum" else "third = first × second − (first + second)"
            return emit(band, level, f"Which set of numbers is the odd one out?\n\n{', '.join(sorted(map(fmt, ts + [bad_t])))}", fmt(bad_t),
                        list(map(fmt, ts)), [f"In {', '.join(map(fmt, ts))}: {desc}.", f"{fmt(bad_t)} gives {good}, not {bad_t[2]}."],
                        "Find how the third number comes from the first two", "Test the rule on every set.", "odd-triplet")
        f = RULES[r]
        xs = rng.sample(range(2, 13), 4)
        prs = [(x, f(x)) for x in xs[:3]]
        bad_p = (xs[3], f(xs[3]) + rng.choice([-2, -1, 1, 2]))
        fmt = lambda p: f"{p[0]} : {p[1]}"
        if any(all(RULES[q](x) == y for x, y in prs + [bad_p]) for q in RULES):
            return False
        return emit(band, level, f"Which pair is the odd one out?\n\n{', '.join(sorted(map(fmt, prs + [bad_p])))}", fmt(bad_p), list(map(fmt, prs)),
                    [f"{', '.join(map(fmt, prs))}: second = {rtext(r)}.", f"{fmt(bad_p)}: {rtext(r)} gives {f(bad_p[0])}."],
                    "Find the rule the pairs share", "Compute exactly; the odd pair misses by a little.", "odd-pair-rule")

    def primes(band, level):
        pr = [p for p in range(23, 140) if is_prime(p)]
        comp = [c for c in (51, 57, 87, 91, 111, 119, 121, 133, 143, 117, 69, 93) if c < 150]
        good = rng.sample(pr, 3)
        bad = rng.choice(comp)
        f = next(d for d in range(2, bad) if bad % d == 0)
        return emit(band, level, f"Which number is the odd one out?\n\n{', '.join(map(str, sorted(good + [bad])))}", bad, good,
                    [f"{', '.join(map(str, good))} are prime.", f"{bad} = {f} × {bad // f} is not."], "Test each number for divisors up to its square root",
                    "Odd numbers ending in 1, 3, 7 or 9 are not automatically prime.", "odd-prime")

    def digit_rule(band, level):
        mode = rng.choice(["sum", "mult"])
        if mode == "sum":
            s = rng.randint(10, 20)
            good = []
            while len(good) < 3:
                n = rng.randint(100, 999)
                if sum(map(int, str(n))) == s and n not in good:
                    good.append(n)
            while True:
                bad = rng.randint(100, 999)
                if sum(map(int, str(bad))) in (s - 1, s + 1):
                    break
            why, dbad = f"digits add up to {s}", f"digits of {bad} add up to {sum(map(int, str(bad)))}"
        else:
            k = rng.choice([7, 11, 13])
            good = [k * rng.randint(9, 70) for _ in range(3)]
            bad = rng.choice(good) + rng.choice([1, 2, 3, k - 1])
            if bad % k == 0 or len(set(good)) < 3:
                return False
            why, dbad = f"each is a multiple of {k}", f"{bad} leaves remainder {bad % k} on division by {k}"
        return emit(band, level, f"Which number is the odd one out?\n\n{', '.join(map(str, sorted(good + [bad])))}", bad, good,
                    [f"{', '.join(map(str, good))}: {why}.", f"{dbad}."], "Check digit sums and divisibility as well as size", "The rule may be hidden in the digits.",
                    "odd-digit-rule")

    def letter_sum(band, level):
        s = rng.randint(20, 40)
        good = []
        while len(good) < 3:
            a, b, c = sorted(rng.sample(range(1, 27), 3))
            if a + b + c == s and (a, b, c) not in good:
                good.append((a, b, c))
        while True:
            a, b, c = sorted(rng.sample(range(1, 27), 3))
            if a + b + c in (s - 1, s + 1, s + 2):
                break
        f = lambda t: "".join(Lt(x) for x in t)
        return emit(band, level, f"Which letter group is the odd one out?\n\n{', '.join(sorted([f(t) for t in good] + [f((a, b, c))]))}", f((a, b, c)),
                    [f(t) for t in good], [f"Positions add to {s} in " + ", ".join(f"{f(t)} ({'+'.join(map(str, t))})" for t in good) + ".",
                                           f"{f((a, b, c))}: {a} + {b} + {c} = {a + b + c}."],
                    "Turn letters into positions and test sums and gaps", "When the gaps look random, try the sum.", "odd-letter-sum")

    plan = [(lambda: squares(1, "L1"),), (lambda: category(1, "L1"),), (lambda: letter_gap(1, "L2"),), (lambda: pair_rule(1, "L2"),),
            (lambda: primes(2, "L2"),), (lambda: letter_gap(2, "L2", True),), (lambda: pair_rule(2, "L3", True),),
            (lambda: category(2, "L3", True, "odd-category-close"),), (lambda: digit_rule(3, "L3"),), (lambda: letter_sum(3, "L3"),)]
    for (fn,) in plan:
        for _ in range(4):
            loop(fn)


# ═══════════════════════ word and meaning analogy ═══════════════════════
WORKER = {"Carpenter": ("Saw", "Wood", "Furniture"), "Tailor": ("Needle", "Cloth", "Shirt"), "Potter": ("Wheel", "Clay", "Pot"),
          "Blacksmith": ("Anvil", "Iron", "Horseshoe"), "Cobbler": ("Awl", "Leather", "Shoes"), "Sculptor": ("Chisel", "Stone", "Statue"),
          "Baker": ("Oven", "Flour", "Bread"), "Weaver": ("Loom", "Yarn", "Fabric"), "Mason": ("Trowel", "Brick", "Wall"),
          "Author": ("Pen", "Paper", "Book"), "Painter": ("Brush", "Paint", "Portrait")}
ANIMAL = {"Lion": ("Cub", "Roar", "Den"), "Horse": ("Foal", "Neigh", "Stable"), "Cow": ("Calf", "Moo", "Shed"), "Hen": ("Chick", "Cluck", "Coop"),
          "Pig": ("Piglet", "Grunt", "Sty"), "Frog": ("Tadpole", "Croak", "Pond"), "Dog": ("Puppy", "Bark", "Kennel"),
          "Sheep": ("Lamb", "Bleat", "Fold"), "Owl": ("Owlet", "Hoot", "Hollow"), "Bee": ("Larva", "Buzz", "Hive")}
WORD = {"Abundant": ("Plentiful", "Scarce"), "Brave": ("Courageous", "Cowardly"), "Ancient": ("Old", "Modern"),
        "Generous": ("Magnanimous", "Stingy"), "Victory": ("Triumph", "Defeat"), "Expand": ("Enlarge", "Shrink"),
        "Humble": ("Modest", "Arrogant"), "Rapid": ("Swift", "Slow"), "Hostile": ("Unfriendly", "Friendly"),
        "Transparent": ("Clear", "Opaque"), "Fragile": ("Delicate", "Sturdy"), "Diligent": ("Industrious", "Lazy"),
        "Candid": ("Frank", "Evasive"), "Timid": ("Shy", "Bold"), "Vacant": ("Empty", "Occupied"), "Permanent": ("Lasting", "Temporary")}
MEASURE = {"Thermometer": "Temperature", "Barometer": "Air pressure", "Odometer": "Distance travelled", "Ammeter": "Electric current",
           "Hygrometer": "Humidity", "Anemometer": "Wind speed", "Speedometer": "Speed", "Altimeter": "Altitude", "Voltmeter": "Voltage",
           "Seismograph": "Earthquake waves"}
COLLECT = {"Lions": "Pride", "Wolves": "Pack", "Ships": "Fleet", "Cattle": "Herd", "Bees": "Swarm", "Fish": "Shoal", "Grapes": "Bunch",
           "Sheep": "Flock", "Singers": "Choir", "Flowers": "Bouquet", "Puppies": "Litter", "Mountains": "Range"}


def wma_items():
    rng = random.Random("QRG-ANA-WMA")

    def frame(band, level, table, rel, names, tag, pair_opts=False):
        def go():
            a, c = rng.sample(list(table), 2)
            ia = names.index(rel)
            key = table[c][ia]
            others = [(table[c][j], f"{table[c][j]} is the {names[j]} of {c}, not the {rel}") for j in range(len(names)) if j != ia]
            stray = [(table[x][ia], f"{table[x][ia]} is the {rel} of {x}, not of {c}") for x in rng.sample([x for x in table if x not in (a, c)], 2)]
            if pair_opts:
                b = table[a][ia]
                d = rng.choice([x for x in table if x not in (a, c)])
                key2 = f"{c} : {key}"
                cands = [(f"{c} : {v}", e) for v, e in others] + [(f"{d} : {table[c][ia]}", f"{table[c][ia]} belongs to {c}, not {d}")]
                stem = f"Which pair shows the same relationship as {a} : {b}?"
                return mq(WMA, band, level, stem, key2, cands, [f"{b} is the {rel} of {a}.", f"Likewise {key} is the {rel} of {c}.",
                                                                 "The other pairs link a different item or a different relation."],
                          f"State the relation in a sentence ('{b} is the {rel} of {a}') and test each pair with it", "Same subject, wrong relation is the usual trap.",
                          rule=f"wma-{tag}")
            stem = f"{a} : {table[a][ia]} :: {c} : ?"
            return mq(WMA, band, level, f"Choose the word that completes the analogy.\n\n{stem}", key, others + stray,
                      [f"{table[a][ia]} is the {rel} of {a}.", f"The {rel} of {c} is {key}."],
                      f"Say the relation as a sentence: '{table[a][ia]} is the {rel} of {a}'", "Other words linked to the third term by a different relation are traps.",
                      rule=f"wma-{tag}")
        for _ in range(4):
            loop(go)

    def single(band, level, table, rel, tag):
        def go():
            a, c = rng.sample(list(table), 2)
            key = table[c]
            cands = [(table[x], f"{table[x]} goes with {x}, not {c}") for x in rng.sample([x for x in table if x not in (a, c)], 4)]
            stem = f"Choose the word that completes the analogy.\n\n{a} : {table[a]} :: {c} : ?"
            return mq(WMA, band, level, stem, key, cands, [f"{table[a]} is the {rel} of {a}.", f"The {rel} of {c} is {key}."],
                      "Name the relation, then apply it to the third word", "Every option is a real word of the same kind; only one matches.", rule=f"wma-{tag}")
        for _ in range(4):
            loop(go)

    frame(1, "L1", WORKER, "tool", ["tool", "material", "product"], "worker-tool")
    frame(1, "L1", ANIMAL, "young one", ["young one", "sound", "home"], "animal-young")
    frame(1, "L2", WORD, "synonym", ["synonym", "antonym"], "synonym")
    frame(1, "L2", WORD, "antonym", ["synonym", "antonym"], "antonym")
    single(2, "L2", MEASURE, "quantity measured", "instrument")
    single(2, "L2", COLLECT, "collective noun", "collective")
    frame(2, "L3", WORKER, "product", ["tool", "material", "product"], "worker-product")
    frame(2, "L3", ANIMAL, "home", ["young one", "sound", "home"], "animal-home")
    frame(3, "L3", WORKER, "material", ["tool", "material", "product"], "worker-material-pair", pair_opts=True)
    frame(3, "L3", ANIMAL, "sound", ["young one", "sound", "home"], "animal-sound-pair", pair_opts=True)


nla_items()
odd_items()
wma_items()
X.finish()
