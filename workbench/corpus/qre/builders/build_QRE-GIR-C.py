"""QRE-CORPUS builder: GIR-C (general intelligence & reasoning, batch C; CNT-IPL-1).

The catalogue rows the 60-row reasoning list was missing (`lists/GIR-C.tsv`): Venn diagram (under
Syllogism), the seven Non-verbal microtopics and Clerical Aptitude (topic row + five microtopics).
Items for Venn (5 foundation + 10 officer) and the five Clerical microtopics (5 + 5 each); 65 in all.
Non-verbal rows get no items (they need figures) and the Clerical topic-level row is not a microtopic.

Every key is computed, never typed: Venn counts from a region model, word building from letter
multisets, indexing by sorting, address / date-city matching by exact string comparison, and
classification by applying the stated rules. Each item asserts exactly one option is correct.
Run: python3 builders/build_QRE-GIR-C.py"""
import os as _os, sys, re, json
_REG = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
_ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_REG)))
sys.path.insert(0, _REG)
from reglib import Batch  # noqa: E402
from collections import Counter  # noqa: E402

B = Batch("QRE-GIR-C", "general-intelligence-reasoning", "GRC",
          list_file=_os.path.join(_REG, "lists", "GIR-C.tsv"))

VENN = "reas-venn-diagram-360f6cdd"
WORD = "reas-word-building-cf0d9916"
INDX = "reas-indexing-521d4edc"
ADDR = "reas-address-matching-26879b1d"
DATE = "reas-date-and-city-matching-33f80075"
CODE = "reas-code-and-roll-number-classification-c786fbbc"
ITEM_SLUGS = (VENN, WORD, INDX, ADDR, DATE, CODE)
NO_ITEMS = {
    "reas-clerical-aptitude-842b80f5",  # topic level, not a microtopic
    "reas-figural-analogy-d57e5009", "reas-figural-classification-6ad4c6e4",
    "reas-embedded-figures-11b42321", "reas-spatial-visualisation-ab6cad5a",
    "reas-visual-memory-1fef00b3", "reas-figure-series-and-pattern-completion-f9140d07",
    "reas-mirror-water-image-and-paper-folding-a18a0c58",  # Non-verbal: need figures
}


def q(micro, level, tier, stem, correct, wrongs, steps, formula, trap, kind="conceptual", group=None):
    assert str(correct) not in [str(w[0]) for w in wrongs]
    return B.add(micro, level, stem, correct, wrongs, steps, formula, trap, kind=kind, group=group, tier=tier)


def pick(correct, pool, n=3):
    """First n distractors from `pool` (text, error) that differ from the key and each other."""
    out, seen = [], {str(correct)}
    for t, e in pool:
        if str(t) not in seen:
            out.append((t, e)); seen.add(str(t))
        if len(out) == n:
            return out
    raise AssertionError(f"not enough distractors for {correct}: {pool}")


# ══ Venn diagram ═════════════════════════════════════════════════════════════

def two_set(total, a, b, both):
    union = a + b - both
    return {"union": union, "neither": total - union, "only_a": a - both, "only_b": b - both}


def three_set(n, a, b, c, ab, bc, ac, abc):
    """Region model from the usual survey figures; asserts every region is non-negative."""
    r = {"abc": abc, "ab": ab - abc, "bc": bc - abc, "ac": ac - abc}
    r["a"] = a - r["ab"] - r["ac"] - abc
    r["b"] = b - r["ab"] - r["bc"] - abc
    r["c"] = c - r["ac"] - r["bc"] - abc
    r["none"] = n - sum(r.values())
    assert all(v >= 0 for v in r.values()), r
    return r


# Diagram fit. A relation triple is (X–Y, X–Z, Y–Z) with "in" (first inside second), "has" (second
# inside first), "ovl" (partly overlapping) or "sep" (no common member). Each option is written as
# text and its triple; exactly one triple must equal the true one.
def fit(level, tier, classes, truth, options, why, trap):
    true_opts = [t for t, rel in options if rel == truth]
    assert len(true_opts) == 1, (classes, true_opts)
    assert len({t for t, _ in options}) == 4
    correct = true_opts[0]
    wrongs = [(t, "draws a relation the classes do not have") for t, rel in options if rel != truth]
    stem = (f"Which diagram best represents the relationship between the following classes?\n\n"
            f"{classes}")
    q(VENN, level, tier, stem, correct, wrongs, why,
      "Settle each pair: one inside the other, partly overlapping, or separate", trap)


def venn():
    # ── foundation ──
    r = two_set(50, 28, 22, 9)
    q(VENN, "L1", "foundation",
      "In a class of 50 students, 28 play cricket, 22 play football and 9 play both. "
      "How many students play neither game?",
      r["neither"], pick(r["neither"], [(r["union"], "gave the number who play at least one game"),
                                        (50 - (28 + 22 - 18), "subtracted the 9 who play both twice"),
                                        (50 - 28 - 22, "ignored the overlap of 9")]),
      [f"At least one game = 28 + 22 − 9 = {r['union']}.", f"Neither = 50 − {r['union']} = {r['neither']}."],
      "n(A ∪ B) = n(A) + n(B) − n(A ∩ B)", "Those who play both are counted in both 28 and 22.", kind="numerical")

    r = two_set(80, 45, 38, 15)
    q(VENN, "L1", "foundation",
      "Of 80 employees in an office, 45 speak Tamil, 38 speak Telugu and 15 speak both. "
      "How many speak only Telugu?",
      r["only_b"], pick(r["only_b"], [(38, "counted every Telugu speaker"),
                                      (r["only_a"], "gave those who speak only Tamil"),
                                      (r["neither"], "gave those who speak neither")]),
      [f"Only Telugu = 38 − 15 = {r['only_b']}."],
      "Only B = n(B) − n(A ∩ B)", "“Only Telugu” excludes the 15 who also speak Tamil.", kind="numerical")

    both = 70 + 55 - (120 - 20)
    q(VENN, "L2", "foundation",
      "In a survey of 120 households, 70 own a car, 55 own a scooter and 20 own neither. "
      "How many households own both?",
      both, pick(both, [(70 + 55 - 120, "ignored the 20 households that own neither"),
                        (70 - both, "gave car-only households"),
                        (55 - both, "gave scooter-only households")]),
      ["At least one = 120 − 20 = 100.", f"Both = 70 + 55 − 100 = {both}."],
      "n(A ∩ B) = n(A) + n(B) − n(A ∪ B)", "Remove the “neither” group before using the formula.",
      kind="numerical")

    fit("L1", "foundation", "Pens, Stationery, Furniture",
        ("in", "sep", "sep"),
        [("Pens inside Stationery; Furniture separate from both", ("in", "sep", "sep")),
         ("Three separate circles with no overlap at all", ("sep", "sep", "sep")),
         ("Pens inside Stationery, which is inside Furniture", ("in", "in", "in")),
         ("Three circles, each overlapping the other two", ("ovl", "ovl", "ovl"))],
        ["Every pen is stationery, so Pens sits inside Stationery.",
         "No furniture is stationery, so Furniture stands apart from both."],
        "Pens are stationery, never furniture; Furniture shares no member with either.")

    fit("L2", "foundation", "Women, Doctors, Mothers",
        ("ovl", "has", "ovl"),
        [("Mothers inside Women; Doctors overlapping both", ("ovl", "has", "ovl")),
         ("Mothers inside Women; Doctors separate from both", ("sep", "has", "sep")),
         ("Doctors inside Women; Mothers overlapping both", ("has", "ovl", "ovl")),
         ("Women, Doctors and Mothers as three separate circles", ("sep", "sep", "sep"))],
        ["Every mother is a woman, so Mothers sits inside Women.",
         "Some doctors are women and some are mothers, but not all, so Doctors overlaps both."],
        "Doctors is not inside Women: men are doctors too.")

    # ── officer ──
    fit("L2", "officer", "Indians, Teachers, Engineers",
        ("ovl", "ovl", "ovl"),
        [("Three circles, each overlapping the other two", ("ovl", "ovl", "ovl")),
         ("Teachers and Engineers inside Indians, not overlapping", ("has", "has", "sep")),
         ("Teachers inside Indians; Engineers separate from both", ("has", "sep", "sep")),
         ("Engineers inside Teachers, which is inside Indians", ("has", "has", "has"))],
        ["Some Indians are teachers and some are engineers; some teachers are engineers.",
         "No class lies wholly inside another, so all three overlap."],
        "Not every teacher is Indian, so Teachers is not inside Indians.")

    fit("L3", "officer", "Graduates, Singers, Postgraduates",
        ("ovl", "has", "ovl"),
        [("Postgraduates inside Graduates; Singers overlapping both", ("ovl", "has", "ovl")),
         ("Postgraduates inside Graduates; Singers overlapping Graduates only", ("ovl", "has", "sep")),
         ("Singers inside Graduates; Postgraduates overlapping both", ("has", "ovl", "ovl")),
         ("Graduates, Singers and Postgraduates all fully separate", ("sep", "sep", "sep"))],
        ["Every postgraduate is a graduate, so Postgraduates sits inside Graduates.",
         "Some singers hold a postgraduate degree and some are not graduates, so Singers overlaps both."],
        "A singer can be a postgraduate, so Singers must touch Postgraduates too.")

    r = three_set(100, 50, 45, 40, 18, 15, 12, 6)
    q(VENN, "L3", "officer",
      "Of 100 aspirants, 50 prepare for SSC, 45 for banking and 40 for railway exams. 18 prepare for SSC and "
      "banking, 15 for banking and railways, 12 for SSC and railways, and 6 for all three. "
      "How many prepare for none of the three?",
      r["none"], pick(r["none"], [(100 - (135 - 45), "left out the 6 who prepare for all three"),
                                  (100 - (135 - 45 - 6), "subtracted the 6 instead of adding them back"),
                                  (r["a"] + r["b"] + r["c"], "gave those preparing for exactly one")]),
      ["At least one = 50 + 45 + 40 − 18 − 15 − 12 + 6 = 96.", f"None = 100 − 96 = {r['none']}."],
      "n(A ∪ B ∪ C) = ΣA − Σ(pairs) + n(all three)",
      "The triple overlap is removed three times by the pair terms, so it is added back once.",
      kind="numerical")

    r = three_set(150, 70, 60, 55, 25, 20, 22, 10)
    one = r["a"] + r["b"] + r["c"]
    q(VENN, "L3", "officer",
      "In a housing society of 150 residents, 70 use the gym, 60 the pool and 55 the library. 25 use the gym "
      "and pool, 20 the pool and library, 22 the gym and library, and 10 use all three. "
      "How many residents use exactly one of the three facilities?",
      one, pick(one, [(70 + 60 + 55 - 25 - 20 - 22 + 10, "gave those using at least one"),
                      (r["ab"] + r["bc"] + r["ac"], "gave those using exactly two"),
                      (one + 10, "added the 10 who use all three")]),
      [f"Gym only = {r['a']}, pool only = {r['b']}, library only = {r['c']}.",
       f"Exactly one = {r['a']} + {r['b']} + {r['c']} = {one}."],
      "Only A = n(A) − n(A∩B) − n(A∩C) + n(A∩B∩C)",
      "Each pair figure includes the 10 who use all three.", kind="numerical")

    r = three_set(200, 90, 85, 70, 30, 28, 26, 12)
    two = r["ab"] + r["bc"] + r["ac"]
    q(VENN, "L3", "officer",
      "In a college of 200 students, 90 take Economics, 85 History and 70 Geography. 30 take Economics and "
      "History, 28 History and Geography, 26 Economics and Geography, and 12 take all three. "
      "How many take exactly two of these subjects?",
      two, pick(two, [(30 + 28 + 26, "did not remove the 12 taking all three"),
                      (30 + 28 + 26 - 12, "removed the 12 only once"),
                      (r["a"] + r["b"] + r["c"], "gave those taking exactly one")]),
      ["Exactly two = (30 + 28 + 26) − 3 × 12.", f"= 84 − 36 = {two}."],
      "Exactly two = Σ(pairs) − 3 × n(all three)",
      "Each of the three pair figures contains the 12 who take all three.", kind="numerical")

    least = 320 + 260 - 500
    q(VENN, "L3", "officer",
      "In a town of 500 adults, 320 read newspaper A and 260 read newspaper B. "
      "At least how many adults must read both newspapers?",
      least, pick(least, [(260, "gave the most that can read both"),
                          (500 - 320, "gave those who do not read A"),
                          (500 - 260, "gave those who do not read B")]),
      ["320 + 260 = 580 exceeds 500.", f"The excess {least} must be counted in both."],
      "Minimum overlap = n(A) + n(B) − total (if positive)",
      "The question asks for the least possible overlap, not the most.", kind="numerical")

    # L4 case set: a three-figure diagram described as a region table.
    regions = {"G": 14, "S": 9, "W": 11, "GS": 6, "GW": 8, "SW": 5, "GSW": 4}
    stim = ("In a diagram, a circle stands for graduates, a square for government employees and a triangle "
            "for women. The figures overlap, and each number gives the people in one region:\n\n"
            "| Region | People |\n|---|---|\n"
            "| Graduates only | 14 |\n| Government employees only | 9 |\n| Women only | 11 |\n"
            "| Graduates and government employees, not women | 6 |\n"
            "| Graduates and women, not government employees | 8 |\n"
            "| Government employees and women, not graduates | 5 |\n| All three | 4 |")

    def tot(pred):
        return sum(v for k, v in regions.items() if pred(set(k)))
    grads = tot(lambda s: "G" in s)
    wom_g_or_s = tot(lambda s: "W" in s and ("G" in s or "S" in s))
    s_not_w = tot(lambda s: "S" in s and "W" not in s)
    g_xor = tot(lambda s: "G" in s and (("S" in s) != ("W" in s)))
    cs = "venn-gsw"
    q(VENN, "L4", "officer", stim + "\n\nHow many graduates are there in all?",
      grads, pick(grads, [(14, "gave graduates only"), (14 + 6 + 8, "left out the 4 in all three"),
                          (grads + 5, "added a region outside the circle")]),
      ["Graduates = every region inside the circle.", f"14 + 6 + 8 + 4 = {grads}."],
      "Total of a class = sum of every region inside its figure",
      "The 4 in all three regions are graduates too.", kind="case", group=cs)
    q(VENN, "L4", "officer", stim + "\n\nHow many women are graduates or government employees (or both)?",
      wom_g_or_s, pick(wom_g_or_s, [(8 + 5, "left out the 4 in all three"),
                                    (11 + 8 + 5 + 4, "counted every woman, including women only"),
                                    (8 + 5 + 4 + 6, "added graduates who are not women")]),
      ["Women inside the circle or the square: 8 + 5 + 4.", f"= {wom_g_or_s}."],
      "Count only the triangle regions that also lie in the circle or the square",
      "“Women only” (11) lies outside both other figures.", kind="case", group=cs)
    q(VENN, "L4", "officer", stim + "\n\nHow many government employees are not women?",
      s_not_w, pick(s_not_w, [(9, "gave government employees only"), (9 + 6 + 4, "included the 4 in all three"),
                              (9 + 5, "took the women region instead of the graduate one")]),
      ["Square regions outside the triangle: 9 + 6.", f"= {s_not_w}."],
      "Inside one figure, outside another",
      "The all-three region lies inside the triangle, so it is excluded.", kind="case", group=cs)
    q(VENN, "L4", "officer", stim +
      "\n\nHow many graduates are either government employees or women, but not both?",
      g_xor, pick(g_xor, [(6 + 8 + 4, "included the 4 who are both"), (6, "counted government employees only"),
                          (14 + 6 + 8, "added graduates only")]),
      ["Graduates in exactly one of square and triangle: 6 + 8.", f"= {g_xor}."],
      "“Either … but not both” excludes the common region",
      "The 4 in all three are both, so they are excluded.", kind="case", group=cs)


# ══ Word building ════════════════════════════════════════════════════════════

def can_form(word, source):
    need, have = Counter(word.upper()), Counter(source.upper())
    return all(have[ch] >= n for ch, n in need.items())


def missing(word, source):
    need, have = Counter(word.upper()), Counter(source.upper())
    short = [ch for ch, n in need.items() if have[ch] < n]
    return ", ".join(f"{ch} ({'not in the word' if have[ch] == 0 else f'only {have[ch]} available'})"
                     for ch in short)


def wb_can(level, tier, source, options, trap):
    ok = [w for w in options if can_form(w, source)]
    assert len(ok) == 1, (source, ok)
    wrongs = [(w, f"needs {missing(w, source)}") for w in options if w not in ok]
    q(WORD, level, tier, f"Which of the following words can be formed using the letters of the word "
      f"'{source}'? Each letter may be used only as many times as it appears.",
      ok[0], wrongs, [f"{ok[0]} uses only letters available in {source}.",
                      "Each other option needs a letter that is missing or used too often."],
      "Compare letter counts: the word may not use a letter more often than the source", trap)


def wb_cannot(level, tier, source, options, trap):
    bad = [w for w in options if not can_form(w, source)]
    assert len(bad) == 1, (source, bad)
    wrongs = [(w, "can be formed") for w in options if w not in bad]
    q(WORD, level, tier, f"Which of the following words cannot be formed using the letters of the word "
      f"'{source}'? Each letter may be used only as many times as it appears.",
      bad[0], wrongs, [f"{bad[0]} needs {missing(bad[0], source)}.", "Every other option can be formed."],
      "Compare letter counts: the word may not use a letter more often than the source", trap)


def wb_count(level, tier, source, words, trap):
    n = sum(can_form(w, source) for w in words)
    listing = "\n".join(f"{i + 1}. {w}" for i, w in enumerate(words))
    bad = [w for w in words if not can_form(w, source)]
    q(WORD, level, tier, f"How many of the following words can be formed using the letters of the word "
      f"'{source}'? Each letter may be used only as many times as it appears.\n\n{listing}",
      n, pick(n, [(n + 1, "missed a repeated-letter shortfall"), (n - 1, "rejected a word that can be formed"),
                  (n + 2, "checked letters but not their counts"), (n - 2, "rejected two valid words")]),
      [f"Cannot be formed: {'; '.join(f'{w} (needs {missing(w, source)})' for w in bad)}.",
       f"The other {n} can be formed."],
      "Check each word's letter counts against the source", trap, kind="numerical")


def wb_all(level, tier, source, sets, trap):
    ok = [s for s in sets if all(can_form(w, source) for w in s)]
    assert len(ok) == 1, (source, ok)
    text = lambda s: ", ".join(s)  # noqa: E731
    wrongs = []
    for s in sets:
        if s is ok[0]:
            continue
        w = next(w for w in s if not can_form(w, source))
        wrongs.append((text(s), f"{w} needs {missing(w, source)}"))
    q(WORD, level, tier, f"In which option can every word be formed using the letters of the word '{source}'? "
      f"Each letter may be used only as many times as it appears in it.",
      text(ok[0]), wrongs, [f"{text(ok[0])}: each word fits within the letters of {source}.",
                            "Every other option has one word that does not fit."],
      "Check every word in the option, not just the first", trap)


def words():
    wb_can("L1", "foundation", "GOVERNMENT", ["MENTOR", "MONTH", "GARMENT", "VENTURE"],
           "A word that looks close may still need one letter the source lacks.")
    wb_cannot("L1", "foundation", "PARLIAMENT", ["PLANET", "MENTAL", "TRAIL", "PARTNER"],
              "PARLIAMENT has only one R.")
    wb_can("L2", "foundation", "ADMINISTRATION", ["STATION", "MANDATORY", "INSTRUCTION", "DIRECTION"],
           "Long source words still lack some common letters, such as C, E and Y here.")
    wb_cannot("L2", "foundation", "ESTABLISHMENT", ["STABLE", "HAMLET", "TALENTS", "MANLINESS"],
              "ESTABLISHMENT has only one N.")
    wb_count("L2", "foundation", "CONVERSATION",
             ["RATIONS", "SONATA", "CONVERT", "VACATION", "NOTICES"],
             "CONVERSATION has only one A.")
    # officer
    wb_count("L3", "officer", "DEMONSTRATION",
             ["MENTOR", "ROTATION", "MONSOON", "DOMINATES", "TORMENTS", "STATIONED"],
             "MONSOON needs three Os; DEMONSTRATION has two.")
    wb_cannot("L3", "officer", "RESPONSIBILITY", ["POSSIBLY", "RESPONSIBLY", "SENSORY", "PROSPERITY"],
              "PROSPERITY needs two Ps and two Rs; RESPONSIBILITY has one of each.")
    wb_all("L3", "officer", "ENCYCLOPAEDIA",
           [("PLACED", "CANOPY"), ("POLICE", "DANCER"), ("LEOPARD", "CYCLE"), ("PEACOCK", "CANDLE")],
           "One unavailable letter (R or K) rules a pair out.")
    wb_all("L3", "officer", "UNDERSTANDING",
           [("STRANGE", "DURING", "STANDING"), ("GARDENS", "DANGEROUS", "STAND"),
            ("INSTEAD", "GRANITE", "TRUSTING"), ("UNDERSTAND", "DRINKS", "SING")],
           "TRUSTING needs two Ts; UNDERSTANDING has one.")
    wb_count("L3", "officer", "CORPORATION",
             ["PORTION", "CAPTION", "PROTECTION", "RATION", "OPTION", "CORONATION"],
             "PROTECTION needs an E; CORONATION needs two Ns, and CORPORATION has one.")


# ══ Indexing ════════════════════════════════════════════════════════════════

def letters(s):
    return re.sub(r"[^a-z]", "", s.lower())


def nth_word(level, tier, items, n, key, stem_rule, trap, reverse=False):
    order = sorted(items, key=key, reverse=reverse)
    assert len({key(x) for x in items}) == len(items), "ties make the order ambiguous"
    ans = order[n - 1]
    listing = "\n".join(f"{i + 1}. {x}" for i, x in enumerate(items))
    ordinal = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth"}[n]
    wrongs = pick(ans, [(order[i], f"took the item in position {i + 1}") for i in
                        sorted(range(len(order)), key=lambda i: abs(i - (n - 1)))])
    q(INDX, level, tier, f"{stem_rule} Which item comes {ordinal}?\n\n{listing}",
      ans, wrongs, [f"Order: {' → '.join(order)}.", f"Position {n} is {ans}."],
      "Compare letter by letter from the left; the first difference decides", trap)


def dict_order_options(level, tier, words, trap):
    """Which sequence of the numbered words is in dictionary order (exactly one)."""
    order = sorted(range(len(words)), key=lambda i: words[i].lower())
    good = "".join(str(i + 1) for i in order)
    cands = []
    for a in range(len(order) - 1):  # adjacent swaps make close wrong sequences
        o = list(order); o[a], o[a + 1] = o[a + 1], o[a]
        cands.append(("".join(str(i + 1) for i in o), f"swapped {words[o[a + 1]]} and {words[o[a]]}"))
    listing = "\n".join(f"{i + 1}. {w}" for i, w in enumerate(words))
    q(INDX, level, tier, f"Which sequence puts the following words in dictionary order?\n\n{listing}",
      ", ".join(good), [(", ".join(t), e) for t, e in pick(good, cands)],
      [f"Dictionary order: {' → '.join(words[i] for i in order)}.", f"Sequence: {', '.join(good)}."],
      "Compare letter by letter from the left; the first difference decides", trap)


def stay_same(level, tier, words, trap):
    order = sorted(words, key=str.lower)
    n = sum(a == b for a, b in zip(words, order))
    listing = "\n".join(f"{i + 1}. {w}" for i, w in enumerate(words))
    q(INDX, level, tier, "If the following words are arranged in dictionary order, how many of them stay in the "
      f"same position?\n\n{listing}",
      n, pick(n, [(n + 1, "counted a word that moves"), (n - 1, "missed a word that stays"),
                  (n + 2, "counted two words that move"), (0, "assumed every word moves")]),
      [f"Order: {' → '.join(order)}.", f"Unmoved: {', '.join(w for w, o in zip(words, order) if w == o) or 'none'}."],
      "Arrange first, then compare position by position", trap, kind="numerical")


TITLES = ("Dr ", "Shri ", "Smt ", "Ms ", "Mr ")


def surname_key(name):
    for t in TITLES:
        if name.startswith(t):
            name = name[len(t):]
    first, last = name.rsplit(" ", 1)
    return (last.lower(), first.lower())


def indexing():
    nth_word("L1", "foundation", ["Ledger", "Leader", "Legend", "Lesson", "Lever"], 3, str.lower,
             "The following words are arranged in dictionary order.", "Lea- comes before Led-, which comes before Leg-.")
    nth_word("L1", "foundation", ["Banner", "Bangle", "Banquet", "Bandit", "Banish"], 5, str.lower,
             "The following words are arranged in dictionary order.", "All five share Ban-; the fourth letter decides.")
    nth_word("L2", "foundation", ["Ravi Menon", "Anita Mehta", "Kiran Menon", "Sunil Mehra", "Divya Mehta"], 2,
             surname_key, "Files are indexed by surname, and by first name when surnames are the same.",
             "Mehra comes before Mehta; the two Mehtas are then ordered by first name.")
    nth_word("L2", "foundation", ["Precise", "Prefect", "Premier", "Prelude", "Prepare"], 3, str.lower,
             "The following words are arranged in dictionary order.", "Pre- is common to all; compare the fourth letter.")
    dict_order_options("L2", "foundation", ["Monsoon", "Monitor", "Monarch", "Monument"],
                       "Monarch (a) comes before Monitor (i) and Monsoon (s).")
    # officer
    nth_word("L3", "officer", ["Dr Arun Saxena", "Smt Lata Sahni", "Shri Mohan Saxena", "Ms Rekha Sahu",
                               "Mr Vinod Sahni", "Dr Meena Sachdev"], 4, surname_key,
             "Files are indexed by surname, then first name; titles such as Dr, Shri, Smt, Ms and Mr are ignored.",
             "Sahni and Sahu differ at the fourth letter: n comes before u.")
    nth_word("L3", "officer", ["New Delhi Traders", "Newark Steels", "New Age Prints", "Newton & Co"], 2,
             letters, "Company files are indexed letter by letter, ignoring spaces and symbols.",
             "Word-by-word filing would put Newark third; letter-by-letter puts it second.")
    stay_same("L3", "officer", ["Cascade", "Cashier", "Castle", "Casement", "Casual", "Catalyst"],
              "Casement comes before Cashier: e comes before h.")
    nth_word("L3", "officer", ["Terminal", "Terrain", "Tertiary", "Termite", "Terrace", "Territory"], 3,
             str.lower, "The following words are arranged in reverse dictionary order (Z to A).",
             "Reverse order starts from the end of the dictionary.", reverse=True)
    dict_order_options("L3", "officer", ["Granular", "Granite", "Grandeur", "Grantee", "Grandson"],
                       "Grand- words come before Grani-, Granu- and Grant-.")


# ══ Address matching / date and city matching ═══════════════════════════════

def exact_match(micro, level, tier, original, variants, kind_word, trap):
    assert len(variants) == 3 and original not in variants and len(set(variants)) == 3
    wrongs = []
    for v in variants:
        diff = next(i for i, (a, b) in enumerate(zip(original + " ", v + " ")) if a != b)
        wrongs.append((v, f"differs from the original near character {diff + 1}"))
    q(micro, level, tier, f"Which option is exactly the same as the given {kind_word}?\n\n**{original}**",
      original, wrongs, ["Compare each option character by character with the original.",
                         "Only one option has no difference."],
      "Check digits, spelling and punctuation in order", trap)


def pair_count(micro, level, tier, pairs, ask, pred, trap, what):
    n = sum(pred(a, b) for a, b in pairs)
    table = "| # | List I | List II |\n|---|---|---|\n" + "\n".join(
        f"| {i + 1} | {a} | {b} |" for i, (a, b) in enumerate(pairs))
    hits = [str(i + 1) for i, (a, b) in enumerate(pairs) if pred(a, b)]
    q(micro, level, tier, f"Compare the entries in List I and List II.\n\n{table}\n\n{ask}",
      n, pick(n, [(n + 1, "missed one difference"), (n - 1, f"missed one {what}"),
                  (n + 2, "missed two differences"), (n - 2, f"missed two {what}s"), (0, "found none")]),
      [f"Rows that qualify: {', '.join(hits) or 'none'}.", f"Count = {n}."],
      "Compare each pair field by field", trap, kind="numerical")


same = (lambda a, b: a == b)  # noqa: E731


def pin_only(a, b):
    ha, pa = a.rsplit(" ", 1)
    hb, pb = b.rsplit(" ", 1)
    return ha == hb and pa != pb


def addresses():
    exact_match(ADDR, "L1", "foundation", "14/3, Laxmi Nagar, Pune 411027",
                ["14/3, Laxmi Nagar, Pune 411072", "41/3, Laxmi Nagar, Pune 411027", "14/3, Lakshmi Nagar, Pune 411027"],
                "address", "Swapped digits in a PIN code are easy to miss.")
    exact_match(ADDR, "L1", "foundation", "B-207, Sector 15, Noida 201301",
                ["B-207, Sector 51, Noida 201301", "B-270, Sector 15, Noida 201301", "B-207, Sector 15, Noida 201310"],
                "address", "Check the house number as closely as the PIN.")
    exact_match(ADDR, "L2", "foundation", "56, Gandhi Road, Shivaji Park, Kolhapur 416012",
                ["56, Gandhi Raod, Shivaji Park, Kolhapur 416012", "56, Gandhi Road, Shivaji Park, Kolhapur 416021",
                 "56, Gandhi Road, Shivajee Park, Kolhapur 416012"], "address",
                "Transposed letters (Raod) read as correct at a glance.")
    pair_count(ADDR, "L2", "foundation",
               [("12, MG Road, Indore 452001", "12, MG Road, Indore 452001"),
                ("7/B, Civil Lines, Agra 282002", "7/B, Civil Line, Agra 282002"),
                ("33, Lake View, Bhopal 462003", "33, Lake View, Bhopal 462003"),
                ("9, Park Street, Ranchi 834001", "9, Park Street, Ranchi 834010")],
               "In how many rows are the two addresses exactly the same?", same,
               "A dropped final letter (Lines/Line) is a difference.", "identical row")
    pair_count(ADDR, "L2", "foundation",
               [("C-14, Vasant Kunj, Delhi 110070", "C-14, Vasant Kunj, Delhi 110070"),
                ("21, Rajpur Road, Dehradun 248001", "12, Rajpur Road, Dehradun 248001"),
                ("4, Hill Top, Shimla 171001", "4, Hill Top, Shimla 171001"),
                ("88, Station Road, Kota 324002", "88, Station Road, Kota 324002")],
               "In how many rows are the two addresses exactly the same?", same,
               "A reversed house number (21/12) is a difference.", "identical row")
    # officer
    pair_count(ADDR, "L3", "officer",
               [("17, Nehru Nagar, Jaipur 302016", "17, Nehru Nagar, Jaipur 302016"),
                ("5/A, Ring Road, Surat 395002", "5/A, Ring Road, Surat 395020"),
                ("230, Model Town, Ludhiana 141002", "230, Model Town, Ludhiana 141002"),
                ("61, Temple Street, Madurai 625001", "61, Temple Street, Madurai 625001"),
                ("3, Beach Road, Vizag 530002", "3, Beach Raod, Vizag 530002"),
                ("44, Fort Area, Jodhpur 342001", "44, Fort Area, Jodhpur 342001")],
               "In how many rows are the two addresses exactly the same?", same,
               "Raod and 395020 each make a row differ.", "identical row")
    pair_count(ADDR, "L3", "officer",
               [("18, Canal Road, Patna 800001", "18, Canal Road, Patna 800010"),
                ("9/2, Mall Road, Kanpur 208001", "9/2, Mall Road, Kanpur 208001"),
                ("75, Old Market, Cuttack 753002", "57, Old Market, Cuttack 753002"),
                ("2, River Side, Nashik 422001", "2, River Side, Nashik 422100"),
                ("60, Gold Lane, Thrissur 680001", "60, Gold Lane, Thrisur 680001")],
               "In how many rows is the PIN code the only difference between the two addresses?", pin_only,
               "Rows that also differ in the house number or the spelling do not count.", "PIN-only row")
    exact_match(ADDR, "L3", "officer", "Flat 3C, Shanti Apartments, 112 Residency Road, Bengaluru 560025",
                ["Flat 3C, Shanti Apartment, 112 Residency Road, Bengaluru 560025",
                 "Flat 3C, Shanti Apartments, 121 Residency Road, Bengaluru 560025",
                 "Flat 3C, Shanti Apartments, 112 Residency Road, Bengaluru 560052"],
                "address", "Long addresses hide a single dropped letter or swapped digit.")
    pair_count(ADDR, "L3", "officer",
               [("27, Ashok Vihar, Delhi 110052", "27, Ashok Vihar, Delhi 110052"),
                ("14, Lal Bagh, Lucknow 226001", "14, Lal Bag, Lucknow 226001"),
                ("8, Hazratganj, Lucknow 226001", "8, Hazratganj, Lucknow 226001"),
                ("101, Salt Lake, Kolkata 700091", "101, Salt Lake, Kolkata 700091"),
                ("36, Anna Salai, Chennai 600002", "36, Anna Salai, Chennai 600020"),
                ("5, Marine Drive, Kochi 682031", "5, Marine Drive, Kochi 682031"),
                ("72, Jail Road, Nagpur 440001", "27, Jail Road, Nagpur 440001")],
               "In how many rows are the two addresses not exactly the same?", lambda a, b: a != b,
               "Count the rows that differ, not those that match.", "differing row")
    exact_match(ADDR, "L3", "officer", "Plot 19, Phase II, Industrial Area, Mohali, Punjab 160055",
                ["Plot 19, Phase II, Industrial Area, Mohali, Punjab 160555",
                 "Plot 91, Phase II, Industrial Area, Mohali, Punjab 160055",
                 "Plot 19, Phase III, Industrial Area, Mohali, Punjab 160055"],
                "address", "An extra I in a Roman numeral changes the address.")


def date_only(a, b):
    da, ca = a.split(" ", 1)
    db, cb = b.split(" ", 1)
    return da != db and ca == cb


def both_match(a, b):
    return a == b


def dates():
    exact_match(DATE, "L1", "foundation", "17-08-2021 Thiruvananthapuram",
                ["17-08-2021 Thiruvanathapuram", "17-08-2012 Thiruvananthapuram", "71-08-2021 Thiruvananthapuram"],
                "record", "Long city names lose a letter easily.")
    exact_match(DATE, "L1", "foundation", "03-11-2019 Bhubaneswar",
                ["03-11-2019 Bhubaneshwar", "30-11-2019 Bhubaneswar", "03-11-2018 Bhubaneswar"],
                "record", "Bhubaneswar and Bhubaneshwar are different spellings for this task.")
    exact_match(DATE, "L2", "foundation", "29-02-2024 Visakhapatnam",
                ["29-02-2024 Vishakhapatnam", "29-02-2042 Visakhapatnam", "29-20-2024 Visakhapatnam"],
                "record", "An impossible date is still just a different string here.")
    pair_count(DATE, "L2", "foundation",
               [("12-05-2020 Mysuru", "12-05-2020 Mysuru"), ("08-09-2018 Guwahati", "08-09-2018 Guwahati"),
                ("21-01-2022 Varanasi", "12-01-2022 Varanasi"), ("30-06-2017 Amritsar", "30-06-2017 Amritsar")],
               "In how many rows do both the date and the city match exactly?", both_match,
               "21 and 12 swap the day digits.", "matching row")
    pair_count(DATE, "L2", "foundation",
               [("05-04-2016 Raipur", "05-04-2016 Raipur"), ("14-12-2020 Shillong", "14-12-2020 Shilong"),
                ("09-07-2019 Udaipur", "09-07-2019 Udaipur"), ("26-10-2021 Gwalior", "26-01-2021 Gwalior")],
               "In how many rows do both the date and the city match exactly?", both_match,
               "Shilong drops an L; 10 and 01 differ.", "matching row")
    # officer
    pair_count(DATE, "L3", "officer",
               [("11-03-2015 Puducherry", "11-03-2015 Puducherry"), ("27-08-2019 Tiruchirappalli", "27-08-2019 Tiruchirapalli"),
                ("02-12-2021 Chandigarh", "20-12-2021 Chandigarh"), ("16-06-2018 Aurangabad", "16-06-2018 Aurangabad"),
                ("31-01-2020 Jamshedpur", "31-01-2020 Jamshedpur"), ("19-09-2017 Vijayawada", "19-09-2017 Vijaywada")],
               "In how many rows do both the date and the city match exactly?", both_match,
               "Long South Indian city names often drop one letter in the copy.", "matching row")
    pair_count(DATE, "L3", "officer",
               [("04-05-2022 Dhanbad", "04-05-2022 Dhanbad"), ("18-11-2016 Bareilly", "18-11-2016 Bareily"),
                ("23-07-2019 Kozhikode", "23-07-2091 Kozhikode"), ("10-10-2020 Siliguri", "01-10-2020 Siliguri"),
                ("07-02-2018 Jabalpur", "07-02-2018 Jabalpur"), ("15-08-2021 Imphal", "15-08-2012 Imphal")],
               "In how many rows is the date the only difference?", date_only,
               "Bareily differs in the city, so that row does not count.", "date-only row")
    exact_match(DATE, "L3", "officer", "14-11-2023 Thiruvananthapuram (Kerala)",
                ["14-11-2023 Thiruvananthapuram (Kerela)", "14-11-2032 Thiruvananthapuram (Kerala)",
                 "14-11-2023 Thiruvanantapuram (Kerala)"],
                "record", "The bracketed state name is part of the record too.")
    pair_count(DATE, "L3", "officer",
               [("06-06-2016 Ahmedabad", "06-06-2016 Ahmadabad"), ("13-03-2019 Gangtok", "13-03-2019 Gangtok"),
                ("28-02-2021 Belagavi", "28-02-2021 Belagavi"), ("09-12-2017 Panaji", "09-12-2017 Panaji"),
                ("22-04-2020 Agartala", "22-04-2020 Agartala"), ("01-09-2018 Kohima", "10-09-2018 Kohima"),
                ("17-05-2022 Aizawl", "17-05-2022 Aizawl")],
               "In how many rows do the two records differ?", lambda a, b: a != b,
               "Count the rows that differ, not those that match.", "differing row")
    exact_match(DATE, "L3", "officer", "Exam held on 08-10-2023 at Navi Mumbai, Centre 0417",
                ["Exam held on 08-10-2023 at Navi Mumbai, Centre 0471",
                 "Exam held on 08-01-2023 at Navi Mumbai, Centre 0417",
                 "Exam held on 08-10-2023 at New Mumbai, Centre 0417"],
                "record", "A centre number is as exact as the date.")


# ══ Code and roll-number classification ═════════════════════════════════════

RULE_A = ("Roll numbers are placed in groups as follows:\n"
          "- **Group P:** begins with 3 and ends with an odd digit;\n"
          "- **Group Q:** begins with 3 and ends with an even digit;\n"
          "- **Group R:** does not begin with 3, and its digit sum is even;\n"
          "- **Group S:** does not begin with 3, and its digit sum is odd.")


def group_a(roll):
    if roll[0] == "3":
        return "Group P" if int(roll[-1]) % 2 else "Group Q"
    return "Group R" if sum(map(int, roll)) % 2 == 0 else "Group S"


def classify(level, tier, roll, trap):
    g = group_a(roll)
    others = [x for x in ("Group P", "Group Q", "Group R", "Group S") if x != g]
    ds = sum(map(int, roll))
    why = (f"{roll} begins with 3 and ends with {roll[-1]}." if roll[0] == "3"
           else f"{roll} does not begin with 3; digit sum = {ds} ({'even' if ds % 2 == 0 else 'odd'}).")
    q(CODE, level, tier, f"{RULE_A}\n\nWhich group does roll number **{roll}** belong to?",
      g, [(o, "applied the wrong condition") for o in others], [why, f"So it is in {g}."],
      "Test the first digit before anything else", trap)


def count_group(level, tier, rolls, target, rules, fn, trap):
    n = sum(fn(r) == target for r in rolls)
    hits = [r for r in rolls if fn(r) == target]
    q(CODE, level, tier, f"{rules}\n\nHow many of these roll numbers belong to {target}?\n\n" + ", ".join(rolls),
      n, pick(n, [(n + 1, "counted a number from another group"), (n - 1, "missed one"),
                  (n + 2, "used the wrong test for one condition"), (n - 2, "missed two"), (0, "found none")]),
      [f"In {target}: {', '.join(hits) or 'none'}.", f"Count = {n}."],
      "Apply every condition of the group to each number", trap, kind="numerical")


RULE_B = ("Candidates are coded as follows:\n"
          "- **Group X:** roll number has 6 digits, begins with 7, and its last two digits form a number "
          "divisible by 4;\n"
          "- **Group Y:** roll number has 6 digits, begins with 7, and fails the divisibility test;\n"
          "- **Group Z:** roll number has 6 digits and does not begin with 7;\n"
          "- **Rejected:** roll number does not have 6 digits.")


def group_b(roll):
    if len(roll) != 6:
        return "Rejected"
    if roll[0] != "7":
        return "Group Z"
    return "Group X" if int(roll[-2:]) % 4 == 0 else "Group Y"


def make_code(name, city, year, roll):
    """Code = first two letters of the surname + first letter of the city + last two digits of the year
    + last three digits of the roll number."""
    surname = name.split()[-1]
    return f"{surname[:2].upper()}{city[0].upper()}{year % 100:02d}{roll[-3:]}"


CODE_RULE = ("A candidate's code is formed from: the first two letters of the surname, then the first letter "
             "of the exam city, then the last two digits of the year of birth, then the last three digits of "
             "the roll number (letters in capitals).")


def code_item(level, tier, name, city, year, roll, trap):
    c = make_code(name, city, year, roll)
    surname = name.split()[-1]
    fake = [
        (f"{name.split()[0][:2].upper()}{city[0].upper()}{year % 100:02d}{roll[-3:]}", "took the first name, not the surname"),
        (f"{surname[:2].upper()}{city[0].upper()}{year % 100:02d}{roll[:3]}", "took the first three digits of the roll number"),
        (f"{surname[:2].upper()}{city[0].upper()}{str(year)[:2]}{roll[-3:]}", "took the first two digits of the year"),
        (f"{surname[:2].upper()}{city[-1].upper()}{year % 100:02d}{roll[-3:]}", "took the last letter of the city"),
    ]
    q(CODE, level, tier, f"{CODE_RULE}\n\nWhat is the code for **{name}**, born in {year}, writing the exam in "
      f"{city}, roll number {roll}?",
      c, pick(c, fake), [f"{surname[:2].upper()} + {city[0].upper()} + {year % 100:02d} + {roll[-3:]} = {c}."],
      "Take each part in the stated order", trap)


def coding():
    classify("L1", "foundation", "36418", "Begins with 3, so only the last digit matters: 8 is even.")
    classify("L1", "foundation", "52734", "5 + 2 + 7 + 3 + 4 = 21 is odd.")
    classify("L2", "foundation", "83165", "It does not begin with 3; ignore the 3 in the second place.")
    classify("L2", "foundation", "31907", "Begins with 3 and ends with 7, an odd digit.")
    count_group("L2", "foundation", ["35217", "42618", "30554", "71023", "38291", "64400"], "Group Q",
                RULE_A, group_a, "Group Q needs both a leading 3 and an even last digit.")
    # officer
    count_group("L3", "officer", ["712348", "703315", "79412", "528836", "760000", "7841232", "744458"],
                "Group X", RULE_B, group_b, "A 5- or 7-digit roll number is rejected before any other test.")
    count_group("L3", "officer", ["736522", "71818", "917344", "700150", "758891", "7066604", "744426"],
                "Group Y", RULE_B, group_b, "50 is not divisible by 4, so 700150 is in Group Y.")
    code_item("L3", "officer", "Ritu Malhotra", "Guwahati", 1998, "4417263",
              "Use the surname (Malhotra), not the first name.")
    code_item("L3", "officer", "Farhan Qureshi", "Lucknow", 2001, "5590148",
              "The year part is 01, keeping the leading zero.")
    count_group("L3", "officer", ["31842", "60755", "39990", "24618", "88231", "30001", "57319"], "Group S",
                RULE_A, group_a, "Group S needs an odd digit sum and a first digit other than 3.")


venn(); words(); indexing(); addresses(); dates(); coding()

# ── asserts ──────────────────────────────────────────────────────────────────
# Every list slug resolves in a repo catalogue (migration 308, CAT-WAVE1-1, the QRE topics export).
_src = open(_os.path.join(_ROOT, "app/supabase/migrations/308_gir_venn_diagram_and_english_duplicate_audit.sql")).read()
_src += open(_os.path.join(_ROOT, "workbench/catalogs/cat_wave1_1_topics.json")).read()
_src += open(_os.path.join(_ROOT, "workbench/catalogs/topic_catalog_qre.json")).read()
for slug in B.cat:
    assert f'"{slug}"' in _src or f"'{slug}'" in _src, f"slug not in a repo catalogue: {slug}"
assert set(B.cat) == set(ITEM_SLUGS) | NO_ITEMS, set(B.cat) ^ (set(ITEM_SLUGS) | NO_ITEMS)

c = Counter((x["microtopic_slug"], x["exam_tier"]) for x in B.Q)
assert (c[(VENN, "foundation")], c[(VENN, "officer")]) == (5, 10), c
for s in ITEM_SLUGS[1:]:
    assert (c[(s, "foundation")], c[(s, "officer")]) == (5, 5), (s, c)
assert not any(x["microtopic_slug"] in NO_ITEMS for x in B.Q)
for x in B.Q:  # level discipline (BRIEF_QRE): foundation L1–L2 (a few L3), officer L2–L4
    assert x["rubric_level"] in (("L1", "L2", "L3") if x["exam_tier"] == "foundation" else ("L2", "L3", "L4")), x["id"]
    assert 1 <= len(x["explanation"]["steps"]) <= 3, x["id"]
groups = Counter(x["stimulus_group"] for x in B.Q if x["stimulus_group"])
assert all(3 <= v <= 5 for v in groups.values()), groups
assert len(B.Q) == 65, len(B.Q)

# No duplicate stems, within the batch or against GIR-A / GIR-B.
_prior = set()
for b in ("QRE-GIR-A", "QRE-GIR-B"):
    _prior |= {x["stem"].strip().lower() for x in json.load(open(_os.path.join(_REG, "out", f"{b}.json")))["questions"]}
_stems = [x["stem"].strip().lower() for x in B.Q]
assert len(set(_stems)) == len(_stems), "duplicate stem within GIR-C"
assert not set(_stems) & _prior, "stem duplicates GIR-A/GIR-B"

B.write()

# Length cue (BRIEF_QRE): the longest option must not be the key and > 1.15 × the runner-up.
_cue = 0
for x in B.Q:
    L = sorted(len(o["text"]) for o in x["options"])
    k = [len(o["text"]) for o in x["options"] if o["is_correct"]][0]
    if L[-1] >= 25 and k == L[-1] and k > 1.15 * L[-2]:
        _cue += 1; print("length cue:", x["id"])
assert _cue == 0, _cue
assert all(sum(o["is_correct"] for o in x["options"]) == 1 for x in B.Q)
