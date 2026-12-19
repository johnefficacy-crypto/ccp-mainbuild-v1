"""QRE-GIR-REF-SYL builder (QR-REF-1): Syllogism — 6 microtopics × 40 (16 · 16 · 8).

Five microtopics drive the GIR-A syllogism engine (gira_logic, imported unchanged) with fresh seeds:
every conclusion is decided by enumerating all admissible Venn-region models. The instruction text and
the verdict options are re-worded here (the engine's are the stock exam phrasings). The Venn-diagram
microtopic is new: class-relationship items (diagram described in words, no images) and set-count items
solved region by region. Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import random  # noqa: E402
from qrref_common import GirBatch, syllogism_record  # noqa: E402
import gira_logic as GL  # noqa: E402
from gira_logic import syl_two, syl_three, syl_which, syl_needed, MS_TWO, MS_THREE, MS_ONLY, MS_POSS, MS_EO  # noqa: E402

X = GirBatch("SYL")
VEN = "reas-venn-diagram-360f6cdd"

# ---- original wording for the engine's stock instruction and verdict texts
X.stem_remap = {
    "In the question below, some statements are followed by two conclusions I and II. Take the statements to be true even if they "
    "seem to be at variance with commonly known facts, and decide which of the conclusions logically follow.":
        "Read the statements as true, however odd they sound, then judge the two conclusions I and II that come after them. "
        "Which of them must hold?",
    "In the question below, some statements are followed by three conclusions. Take the statements to be true even if they seem to be "
    "at variance with commonly known facts, and decide which of the conclusions logically follow.":
        "Read the statements as true, however odd they sound, then judge the three conclusions that come after them. "
        "Which of them must hold?",
    "Taking the statements to be true, which of the following conclusions logically follows?":
        "If every statement above holds, which one of these conclusions must also hold?",
    "Which of the following, taken as Statement II along with Statement I, makes the conclusion follow definitely?":
        "Which second statement, added to Statement I, would make the conclusion certain?",
}
X.remap = {  # same length and meaning as the stock texts: "only" -> "just", "follow(s)" -> "hold(s)"
    "Only I follows": "Just I holds", "Only II follows": "Just II holds", "Only III follows": "Just III holds",
    "Either I or II follows": "Either I or II holds", "Either I or III follows": "Either I or III holds",
    "Either II or III follows": "Either II or III holds", "Neither I nor II follows": "Neither I nor II holds",
    "Both I and II follow": "Both I and II hold", "None follows": "None of them holds",
    "All I, II and III follow": "All of I, II and III hold",
    "Only I and II follow": "Just I and II hold", "Only I and III follow": "Just I and III hold",
    "Only II and III follow": "Just II and III hold",
    "Only III and either I or II follow": "Just III and either I or II hold",
    "Only II and either I or III follow": "Just II and either I or III hold",
    "Only I and either II or III follow": "Just I and either II or III hold",
}

B4, B3, C4 = ["A", "I", "E", "O"], ["A", "I", "E"], ["A", "I", "E", "O"]
OT = ["A", "I", "E", "F", "Y"]


def run(M, band, level, fn, seeds, rule, *a, **kw):
    sh = X.shim(band, rule)
    for s in seeds:
        fn(sh, M, None, level, s, *a, **kw)


def two(M, band, level, tag, wants, k, nst, st, ct, eo="auto", poss=0.0, force=None):
    sh = X.shim(band, f"syl-two-{k}{nst}")
    for i, want in enumerate(wants):
        we = (want == "E") if eo == "auto" else (True if want == "E" else eo)
        syl_two(sh, M, None, level, f"QRG-SYL-{tag}-{i}", k, nst, st, ct, want, want_eo=we, poss_rate=poss, force_types=force)


def three(M, band, level, tag, n_, k, nst, st, ct, eo, counts=None, **kw):
    sh = X.shim(band, f"syl-three-{k}{nst}")
    for i in range(n_):
        syl_three(sh, M, None, level, f"QRG-SYL-{tag}-{i}", k, nst, st, ct, want_eo=eo if not callable(eo) else eo(i),
                  poss_rate=kw.get("poss", 0.0), count=None if counts is None else counts[i], force_types=kw.get("force"))


def which(M, band, level, tag, n_, k, nst, st, ct, **kw):
    sh = X.shim(band, f"syl-which-{k}{nst}")
    for i in range(n_):
        syl_which(sh, M, None, level, f"QRG-SYL-{tag}-{i}", k, nst, st, ct, poss=kw.get("poss", False), force_types=kw.get("force"))


def needed(M, band, level, tag, n_, st):
    sh = X.shim(band, "syl-needed")
    for i in range(n_):
        syl_needed(sh, M, None, level, f"QRG-SYL-{tag}-{i}", st)


# ════════ two-statement ════════
M = MS_TWO
two(M, 1, "L1", "T2a", ["I", "B", "N", "II"], 3, 2, B3, C4, eo=False)
two(M, 1, "L1", "T2b", ["E", "I", "E", "N"], 3, 2, B3, C4)
two(M, 1, "L2", "T2c", ["II", "N", "B", "I"], 3, 2, B4, C4, eo=False)
which(M, 1, "L2", "T2d", 4, 3, 2, B3, C4)
three(M, 2, "L2", "T2e", 4, 3, 2, B4, C4, False, counts=[1, 2, 0, 1])
two(M, 2, "L3", "T2f", ["B", "II", "N", "I"], 3, 2, B4, C4, eo=False)
needed(M, 2, "L3", "T2g", 4, B4)
which(M, 2, "L3", "T2h", 4, 3, 2, B4, C4)
three(M, 3, "L3", "T2i", 4, 3, 2, B4, C4, True)
needed(M, 3, "L3", "T2j", 4, B4)

# ════════ three or more statements ════════
M = MS_THREE
two(M, 1, "L1", "T3a", ["I", "N", "B", "II"], 4, 3, B3, C4, eo=False)
two(M, 1, "L2", "T3b", ["E", "I", "N", "E"], 4, 3, B3, C4)
two(M, 1, "L2", "T3c", ["II", "B", "N", "I"], 4, 3, B4, C4, eo=False)
which(M, 1, "L2", "T3d", 4, 4, 3, B3, C4)
three(M, 2, "L2", "T3e", 4, 4, 3, B4, C4, False, counts=[2, 1, 0, 2])
two(M, 2, "L3", "T3f", ["N", "I", "B", "II"], 5, 4, B4, C4, eo=False)
three(M, 2, "L3", "T3g", 4, 5, 4, B4, C4, lambda i: i == 2, counts=[1, 2, None, 0])
which(M, 2, "L3", "T3h", 4, 5, 4, B4, C4)
three(M, 3, "L3", "T3i", 4, 5, 4, B4, C4, lambda i: i % 2 == 0, counts=[None, 2, None, 1])
which(M, 3, "L3", "T3j", 4, 5, 4, B4, C4, poss=True)

# ════════ only / only a few ════════
M = MS_ONLY
two(M, 1, "L1", "OFa", ["I", "N", "B", "II"], 3, 2, ["F", "A", "I", "E"], C4 + ["F"], eo=False, force=["F"])
two(M, 1, "L2", "OFb", ["E", "II", "N", "I"], 3, 2, ["F", "A", "I", "E"], C4 + ["F"], force=["F"])
two(M, 1, "L2", "OFc", ["B", "I", "N", "II"], 3, 2, ["Y", "A", "I", "E"], C4, eo=False, force=["Y"])
which(M, 1, "L2", "OFd", 4, 3, 2, ["F", "A", "I", "E"], C4 + ["F"], force=["F"])
two(M, 2, "L2", "OFe", ["II", "B", "N", "I"], 4, 3, OT, C4 + ["F", "Y"], eo=False, force=["Y"])
three(M, 2, "L3", "OFf", 4, 4, 3, OT, C4 + ["F", "Y"], False, counts=[1, 2, 0, 1], force=["F", "Y"])
two(M, 2, "L3", "OFg", ["N", "I", "II", "B"], 4, 3, OT, C4 + ["F", "Y"], eo=False, force=["F"])
which(M, 2, "L3", "OFh", 4, 4, 3, OT, C4 + ["F"], force=["Y", "F"])
three(M, 3, "L3", "OFi", 4, 4, 3, OT, C4 + ["F", "Y"], lambda i: i == 1, counts=[2, None, 1, 0], force=["Y"])
which(M, 3, "L3", "OFj", 4, 5, 4, OT, C4 + ["F", "Y"], force=["F", "Y"])

# ════════ possibility ════════
M = MS_POSS
two(M, 1, "L1", "PSa", ["I", "B", "N", "II"], 3, 2, B3 + ["O"], C4, eo=False, poss=0.6)
two(M, 1, "L2", "PSb", ["B", "N", "I", "II"], 3, 2, B3 + ["O"], C4, eo=False, poss=0.7)
which(M, 1, "L2", "PSc", 4, 3, 2, B4, C4, poss=True)
two(M, 1, "L2", "PSd", ["II", "I", "B", "N"], 3, 2, B4, C4, eo=False, poss=0.5)
two(M, 2, "L2", "PSe", ["N", "B", "I", "II"], 4, 3, B4 + ["F"], C4, eo=False, poss=0.7)
three(M, 2, "L3", "PSf", 4, 4, 3, B4 + ["Y"], C4, False, counts=[2, 1, 3, 0], poss=0.6)
which(M, 2, "L3", "PSg", 4, 4, 3, B4, C4, poss=True)
two(M, 2, "L3", "PSh", ["I", "II", "N", "B"], 4, 3, B4 + ["F"], C4, eo=False, poss=0.6)
three(M, 3, "L3", "PSi", 4, 5, 4, B4 + ["Y"], C4, False, counts=[1, 2, 0, 3], poss=0.6)
which(M, 3, "L3", "PSj", 4, 5, 4, B4 + ["F"], C4, poss=True)

# ════════ either-or / complementary pairs ════════
M = MS_EO
two(M, 1, "L1", "EOa", ["E", "E", "I", "E"], 3, 2, B3 + ["O"], C4)
two(M, 1, "L2", "EOb", ["E", "II", "E", "N"], 3, 2, B3 + ["O"], C4, eo=None)
two(M, 1, "L2", "EOc", ["I", "E", "E", "II"], 3, 2, B4, C4)
two(M, 1, "L2", "EOd", ["E", "B", "E", "I"], 3, 2, B4, C4)
three(M, 2, "L2", "EOe", 4, 3, 2, B4, C4, True)
three(M, 2, "L3", "EOf", 4, 4, 3, B4, C4, True)
two(M, 2, "L3", "EOg", ["N", "E", "B", "E"], 4, 3, B4, C4)
two(M, 2, "L3", "EOh", ["E", "I", "E", "II"], 4, 3, B4 + ["F"], C4)
three(M, 3, "L3", "EOi", 4, 4, 3, B4 + ["F"], C4, True)
three(M, 3, "L3", "EOj", 4, 5, 4, B4, C4, True)


# ════════ Venn diagram (new) ════════
D = {
    "SEP": "Three circles, none touching another",
    "IN1": "One circle inside a second; the third apart from both",
    "NEST": "Three circles nested, each inside the next",
    "TWOIN": "Two circles apart from each other, both inside the third",
    "OVIN": "Two overlapping circles, both inside the third",
    "ALL": "Three circles, each overlapping the other two",
    "OV2": "Two overlapping circles; the third apart from both",
    "INOV": "One circle inside a second; the third overlapping both",
    "CHAIN": "One circle overlapping two others that do not meet",
}
DERR = {"SEP": "treated related classes as unrelated", "IN1": "missed an overlap or a containment",
        "NEST": "assumed a containment that does not hold", "TWOIN": "missed that the two subclasses share members or are not both inside",
        "OVIN": "assumed overlap where the classes cannot share members", "ALL": "treated a containment or a separation as a mere overlap",
        "OV2": "missed a containment", "INOV": "assumed a containment that does not hold",
        "CHAIN": "missed that the two outer classes can share members"}
VENN_REL = [  # (band, level, classes, key, reason)
    (1, "L1", ("Rupees", "Currencies", "Dollars"), "TWOIN", "Rupees and dollars are both currencies, and no rupee is a dollar."),
    (1, "L1", ("Mammals", "Whales", "Fish"), "IN1", "Every whale is a mammal; no fish is a mammal or a whale."),
    (1, "L1", ("Asia", "India", "Kerala"), "NEST", "Kerala lies in India, which lies in Asia."),
    (1, "L1", ("Pens", "Pencils", "Erasers"), "SEP", "No object is two of these at once."),
    (1, "L2", ("Metals", "Iron", "Wood"), "IN1", "Iron is a metal; wood is neither."),
    (1, "L2", ("Parents", "Mothers", "Fathers"), "TWOIN", "Mothers and fathers are both parents, and no one is both."),
    (1, "L2", ("Squares", "Rectangles", "Quadrilaterals"), "NEST", "Every square is a rectangle and every rectangle a quadrilateral."),
    (1, "L2", ("Indians", "Engineers", "Cricketers"), "ALL", "Any two of these can share members, and someone can be all three."),
    (2, "L2", ("Doctors", "Surgeons", "Women"), "INOV", "Every surgeon is a doctor; women can be doctors, surgeons, or neither."),
    (2, "L2", ("Students", "Girls", "Chairs"), "OV2", "Some students are girls; chairs are neither."),
    (2, "L2", ("Plants", "Trees", "Flowering plants"), "OVIN", "Trees and flowering plants overlap, and both are plants."),
    (2, "L2", ("Even numbers", "Prime numbers", "Odd numbers"), "CHAIN", "2 is even and prime; 3 is odd and prime; no number is both even and odd."),
    (2, "L3", ("Pets", "Dogs", "Cats"), "CHAIN", "Some dogs and some cats are pets; no dog is a cat."),
    (2, "L3", ("Teachers", "Men", "Fathers"), "INOV", "Every father is a man; teachers may be men, fathers, or neither."),
    (2, "L3", ("Humans", "Doctors", "Singers"), "OVIN", "Doctors and singers can overlap, and all of them are humans."),
    (2, "L3", ("Triangles", "Polygons", "Circles"), "IN1", "Every triangle is a polygon; a circle is not a polygon."),
    (3, "L3", ("Herbivores", "Animals", "Cows"), "NEST", "Cows are herbivores, and herbivores are animals."),
    (3, "L3", ("Reptiles", "Snakes", "Lizards"), "TWOIN", "Snakes and lizards are both reptiles, and none is both."),
]


def venn_rel():
    rng = random.Random("QRG-SYL-VEN-REL")
    for band, level, cls, key, why in VENN_REL:
        others = [k for k in D if k != key]
        rng.shuffle(others)
        X.mcq(VEN, band, level, f"Which arrangement of circles shows how these three classes are related: {cls[0]}, {cls[1]}, {cls[2]}?",
              D[key], [(D[k], DERR[k]) for k in others], [why, f"Diagram: {D[key].lower()}."],
              "Place each pair of classes as inside, overlapping or apart, then combine the three pairs",
              "Check every pair of classes, not just the first two.", rule="venn-classify")


def venn_count():
    rng = random.Random("QRG-SYL-VEN-CNT")
    acts = [("tea", "coffee"), ("chess", "carrom"), ("Hindi films", "Tamil films"), ("cycling", "swimming"),
            ("the newspaper", "the magazine"), ("music", "dance")]
    # two-set counts: 6 band 1 L1, 6 band 1 L2? keep 2 + 6 per band plan below
    plan = [(1, "L1", "neither"), (1, "L1", "only_a"), (1, "L2", "neither"), (1, "L2", "both_from_total"),
            (2, "L2", "only_b"), (2, "L2", "both_from_total"), (2, "L3", "three_only"), (2, "L3", "three_none"),
            (3, "L3", "three_exactly_two"), (3, "L3", "three_atleast_two"), (2, "L3", "three_only"), (2, "L3", "three_none"),
            (1, "L2", "only_a"), (1, "L1", "only_b"), (2, "L2", "neither"), (3, "L3", "three_exactly_one"),
            (3, "L3", "three_none"), (3, "L3", "three_exactly_two"), (1, "L2", "neither"), (2, "L2", "only_a"),
            (3, "L3", "three_atleast_two"), (1, "L2", "only_b")]
    for i, (band, level, kind) in enumerate(plan):
        if kind in ("neither", "only_a", "only_b", "both_from_total"):
            a, b = acts[i % len(acts)]
            both = rng.randint(6, 25)
            oa, ob = rng.randint(8, 40), rng.randint(8, 40)
            none = rng.randint(3, 20)
            N = oa + ob + both + none
            A_, B_ = oa + both, ob + both
            if kind == "neither":
                stem = f"Of {N} people asked, {A_} like {a}, {B_} like {b} and {both} like both. How many like neither?"
                key, c = none, [(N - A_ - B_, "did not add back those who like both"), (N - A_ - B_ + 2 * both, "added back the overlap twice"),
                                (N - both, "subtracted only the overlap"), (oa + ob, "counted those who like exactly one")]
                st = [f"At least one = {A_} + {B_} − {both} = {A_ + B_ - both}", f"Neither = {N} − {A_ + B_ - both} = {none}"]
            elif kind in ("only_a", "only_b"):
                nm, tot, key = (a, A_, oa) if kind == "only_a" else (b, B_, ob)
                stem = f"In a group of {N}, {A_} like {a}, {B_} like {b}, and {both} like both. How many like only {nm}?"
                c = [(tot, "gave everyone who likes it"), (tot + both, "added the overlap instead"), (N - tot, "subtracted from the total"),
                     (oa + ob, "counted exactly one of the two")]
                st = [f"Only {nm} = {tot} − {both} = {key}"]
            else:
                stem = f"Every one of {N - none} people likes {a} or {b} or both; {A_} like {a} and {B_} like {b}. How many like both?"
                key = both
                c = [(A_ + B_, "added the two groups"), (abs(A_ - B_), "subtracted the groups"), ((A_ + B_) - (N - none) + 2, "slipped by two"),
                     ((A_ + B_) // 2, "halved the sum")]
                st = [f"Both = {A_} + {B_} − {N - none} = {both}"]
            X.mcq(VEN, band, level, stem, key, c, st, "n(A ∪ B) = n(A) + n(B) − n(A ∩ B)", "Those in both groups are counted twice.",
                  rule=f"venn-2set-{kind}")
        else:
            subs = ["Hindi", "English", "Marathi"] if i % 2 else ["cricket", "hockey", "football"]
            r = {k: rng.randint(3, 18) for k in ("a", "b", "c", "ab", "bc", "ac", "abc")}
            none = rng.randint(2, 15)
            A_ = r["a"] + r["ab"] + r["ac"] + r["abc"]
            B_ = r["b"] + r["ab"] + r["bc"] + r["abc"]
            C_ = r["c"] + r["ac"] + r["bc"] + r["abc"]
            AB, BC, AC = r["ab"] + r["abc"], r["bc"] + r["abc"], r["ac"] + r["abc"]
            tot = sum(r.values()) + none
            verb = "speak" if subs[0] == "Hindi" else "play"
            data = (f"In a survey of {tot} people, {A_} {verb} {subs[0]}, {B_} {subs[1]} and {C_} {subs[2]}; "
                    f"{AB} {verb} both {subs[0]} and {subs[1]}, {BC} both {subs[1]} and {subs[2]}, {AC} both {subs[0]} and {subs[2]}, "
                    f"and {r['abc']} {verb} all three.")
            one = r["a"] + r["b"] + r["c"]
            two_ = r["ab"] + r["bc"] + r["ac"]
            regions = [f"All three: {r['abc']}", f"Exactly two: {AB} − {r['abc']} = {r['ab']}, {BC} − {r['abc']} = {r['bc']}, {AC} − {r['abc']} = {r['ac']}",
                       f"Only one: {subs[0]} {r['a']}, {subs[1]} {r['b']}, {subs[2]} {r['c']}"]
            if kind == "three_only":
                key, q = r["a"], f"How many {verb} only {subs[0]}?"
                c = [(A_ - AB - AC, "subtracted the pair totals without adding back all three"), (A_ - r["abc"], "removed only the all-three group"),
                     (A_, "gave everyone who " + verb + "s " + subs[0]), (r["a"] + r["abc"], "kept the all-three group")]
            elif kind == "three_none":
                key, q = none, f"How many {verb} none of the three?"
                c = [(tot - (A_ + B_ + C_), "did not correct for overlaps"), (tot - (A_ + B_ + C_ - AB - BC - AC), "forgot to add back all three"),
                     (none + r["abc"], "subtracted all three once too often"), (tot - one, "removed only the single-language group")]
            elif kind == "three_exactly_two":
                key, q = two_, f"How many {verb} exactly two of the three?"
                c = [(AB + BC + AC, "kept the all-three group in each pair"), (two_ + r["abc"], "added the all-three group"),
                     (AB + BC + AC - r["abc"], "removed all three only once"), (one, "counted exactly one")]
            elif kind == "three_exactly_one":
                key, q = one, f"How many {verb} exactly one of the three?"
                c = [(A_ + B_ + C_ - AB - BC - AC, "gave at least one minus all three's correction"), (one + r["abc"], "added the all-three group"),
                     (two_, "counted exactly two"), (A_ + B_ + C_, "added the three totals")]
            else:
                key, q = two_ + r["abc"], f"How many {verb} at least two of the three?"
                c = [(two_, "left out those who " + verb + " all three"), (AB + BC + AC, "counted the all-three group three times"),
                     (two_ + 2 * r["abc"], "counted the all-three group twice"), (one, "counted exactly one")]
            X.mcq(VEN, band, level, data + " " + q, key, c, regions + [f"Answer = {key}"],
                  "Fill the Venn regions from the centre outwards", "Subtract the all-three group from each pair before using the pairs.",
                  rule=f"venn-3set-{kind}")


venn_rel()
venn_count()
X.ix.per_question("syllogism", syllogism_record)  # CNT-IPL-2: statements-and-conclusions items
X.finish()
