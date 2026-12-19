"""QRE-GIR-REF-PUZ builder (QR-REF-1): Puzzles — 9 microtopics × 40, as 10 original sets × 4 questions.

Every set is one original puzzle (fresh hidden world, fresh clue set) built with the GIR-A engines
(gira_engine / gira_geo / gira_arr, imported unchanged): the clue set is proven to admit exactly one
world by exhaustive enumeration before any question is written. Data-sufficiency sets share one
scenario; each question's sufficiency verdict comes from enumerating the arrangements.
Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import random  # noqa: E402
from qrref_common import GirBatch, questions_clean, board_for_set  # noqa: E402
from gira_engine import P, A, solve, length_cue  # noqa: E402
from gira_geo import Line, Circle, Grid  # noqa: E402
from gira_arr import make_puzzle, questions_for, anchor_hint, letters, pnames, Match  # noqa: E402
from gira_misc import ds_cat, ds_err, ds_targets, DS_OPTS  # noqa: E402

X = GirBatch("PUZ")

BOX = "reas-box-and-stack-puzzle-60988bfb"
CAT = "reas-category-and-attribute-matching-puzzle-e5f2f3ac"
CLK = "reas-clock-time-scheduling-puzzle-6b2a94df"
DSN = "reas-data-sufficiency-with-numbered-statements-cb6e8f2a"
DAY = "reas-day-and-week-scheduling-puzzle-076b2549"
FFL = "reas-floor-and-flat-double-variable-puzzle-fd87d2ea"
FLR = "reas-floor-puzzle-1df93898"
MON = "reas-month-and-date-scheduling-puzzle-3404d95a"
ODD = "reas-odd-one-out-within-an-arrangement-8a59afe3"

# fresh name pools (not the GIR-A ones) so the sets read differently from the existing bank
NAMESETS = [["Abha", "Bindu", "Chetan", "Daksh", "Elina", "Fahad", "Girija", "Hemant"],
            ["Indu", "Jatin", "Kamala", "Lokesh", "Mitali", "Nitin", "Oviya", "Pranav"],
            ["Qasim", "Rekha", "Sohan", "Tanvi", "Umesh", "Vidya", "Waseem", "Yogita"],
            ["Aditi", "Bharat", "Charvi", "Dhruv", "Eshan", "Falguni", "Gagan", "Harini"]]


def names(rng, k):
    return sorted(rng.sample(rng.choice(NAMESETS), k))


def LN(kind, k, attrs=(), nm=letters, **kw):
    return lambda rng: Line(kind, nm(rng, k), list(attrs), rng, **kw)


def CI(k, facing="in", attrs=(), shape="circle"):
    return lambda rng: Circle(letters(rng, k), list(attrs), rng, facing=facing, shape=shape)


def GR(floors, attrs=()):
    return lambda rng: Grid(letters(rng, 2 * floors), floors, list(attrs), rng)


def MA(k, attrs):
    return lambda rng: Match(names(rng, k), list(attrs), rng)


def MO(months, dates, attrs=()):
    k = len(months) * len(dates)
    return lambda rng: Line("month", names(rng, k), list(attrs), rng, months=months, dates=dates)


def YR(k, attrs=(), y0=2017):
    return lambda rng: Line("year", names(rng, k), list(attrs), rng, year0=y0)


# set = (band, level, factory, prefs) ; 10 sets × 4 questions per microtopic (4 · 4 · 2 sets per band)
SPECS = {
    BOX: ("box/stack puzzle", [
        (1, "L1", LN("box", 5), ["at", "rel", "btw", "slot"]),
        (1, "L1", LN("box", 5), ["slot", "cnt", "rel", "at"]),
        (1, "L2", LN("box", 6), ["btw", "cnt", "rel", "stmt"]),
        (1, "L2", LN("box", 6), ["rel", "slot", "stmt", "at"]),
        (2, "L2", LN("box", 6, ["boxcol"]), ["attr_rel", "attr_of", "btw", "cnt"]),
        (2, "L2", LN("box", 7), ["stmt", "btw", "rel", "cnt"]),
        (2, "L3", LN("box", 7, ["item"]), ["attr_who", "attr_rel", "stmt_not", "cnt"]),
        (2, "L3", LN("box", 7, ["boxcol"]), ["attr_of", "rel", "stmt", "btw"]),
        (3, "L3", LN("box", 8, ["item"]), ["attr_rel", "attr_of", "stmt_not", "btw"]),
        (3, "L4", LN("box", 8, ["boxcol"]), ["rel", "attr_who", "stmt", "cnt"])]),
    CAT: ("category matching puzzle", [
        (1, "L1", MA(4, ["fruit", "city"]), ["link", "attr_of", "attr_who", "stmt"]),
        (1, "L1", MA(4, ["sport", "dept"]), ["attr_of", "link", "attr_who", "stmt_not"]),
        (1, "L2", MA(5, ["subject", "city"]), ["link", "attr_who", "attr_of", "stmt"]),
        (1, "L2", MA(5, ["car", "sport"]), ["attr_who", "link", "stmt_not", "attr_of"]),
        (2, "L2", MA(5, ["fruit", "dept"]), ["link", "attr_of", "stmt", "attr_who"]),
        (2, "L2", YR(5, ["city"]), ["attr_rel", "slot", "attr_of", "rel"]),
        (2, "L3", MA(6, ["sport", "city"]), ["link", "attr_who", "stmt_not", "attr_of"]),
        (2, "L3", YR(6, ["subject"]), ["attr_rel", "attr_of", "stmt", "slot"]),
        (3, "L3", YR(6, ["car", "dept"]), ["attr_of", "attr_who", "rel", "stmt"]),
        (3, "L4", YR(5, ["fruit", "sport"], 2020), ["attr_rel", "attr_of", "stmt_not", "slot"])]),
    CLK: ("clock-time scheduling puzzle", [
        (1, "L1", LN("time", 5, nm=names), ["at", "rel", "slot", "btw"]),
        (1, "L1", LN("time", 5, nm=names), ["slot", "rel", "at", "cnt"]),
        (1, "L2", LN("time", 6, nm=names), ["rel", "btw", "slot", "stmt"]),
        (1, "L2", LN("time", 6, nm=names), ["btw", "cnt", "rel", "at"]),
        (2, "L2", LN("time", 6, ["dept"], nm=names), ["attr_rel", "attr_of", "rel", "slot"]),
        (2, "L2", LN("time", 7, nm=names), ["rel", "stmt", "btw", "cnt"]),
        (2, "L3", LN("time", 7, ["city"], nm=names), ["attr_who", "rel", "stmt_not", "slot"]),
        (2, "L3", LN("time", 7, ["subject"], nm=names), ["attr_of", "btw", "stmt", "rel"]),
        (3, "L3", LN("time", 8, ["dept"], nm=names), ["rel", "attr_of", "stmt", "cnt"]),
        (3, "L4", LN("time", 8, ["city"], nm=names), ["attr_who", "slot", "stmt_not", "rel"])]),
    DAY: ("day/week scheduling puzzle", [
        (1, "L1", LN("day", 5, nm=names), ["at", "slot", "rel", "btw"]),
        (1, "L1", LN("day", 5, nm=names), ["rel", "at", "cnt", "slot"]),
        (1, "L2", LN("day", 6, nm=names), ["btw", "rel", "slot", "stmt"]),
        (1, "L2", LN("day", 7, nm=names), ["slot", "cnt", "rel", "btw"]),
        (2, "L2", LN("day", 6, ["sport"], nm=names), ["attr_rel", "attr_of", "slot", "rel"]),
        (2, "L2", LN("day", 7, nm=names), ["stmt", "rel", "btw", "cnt"]),
        (2, "L3", LN("day", 7, ["subject"], nm=names), ["attr_who", "stmt_not", "rel", "slot"]),
        (2, "L3", LN("day", 6, ["fruit"], nm=names), ["attr_of", "btw", "stmt", "attr_rel"]),
        (3, "L3", LN("day", 7, ["dept"], nm=names), ["rel", "attr_of", "slot", "stmt"]),
        (3, "L4", LN("day", 7, ["sport"], nm=names), ["attr_who", "attr_rel", "stmt_not", "cnt"])]),
    FFL: ("floor-and-flat puzzle", [
        (1, "L1", GR(2), ["samefloor", "above", "flat", "cnt"]),
        (1, "L1", GR(2), ["flat", "samefloor", "above", "stmt"]),
        (1, "L2", GR(3), ["above", "flat", "samefloor", "cnt"]),
        (1, "L2", GR(3), ["samefloor", "cnt", "above", "flat"]),
        (2, "L2", GR(3, ["car"]), ["attr_of", "above", "flat", "samefloor"]),
        (2, "L2", GR(3), ["stmt", "above", "flat", "cnt"]),
        (2, "L3", GR(4), ["above", "samefloor", "stmt_not", "flat"]),
        (2, "L3", GR(3, ["city"]), ["attr_who", "attr_of", "samefloor", "cnt"]),
        (3, "L3", GR(4, ["dept"]), ["above", "attr_of", "stmt", "flat"]),
        (3, "L4", GR(4, ["sport"]), ["attr_who", "samefloor", "stmt_not", "above"])]),
    FLR: ("floor puzzle", [
        (1, "L1", LN("floor", 5), ["at", "slot", "rel", "btw"]),
        (1, "L1", LN("floor", 5), ["rel", "at", "cnt", "slot"]),
        (1, "L2", LN("floor", 6), ["btw", "rel", "cnt", "stmt"]),
        (1, "L2", LN("floor", 6), ["slot", "stmt", "rel", "at"]),
        (2, "L2", LN("floor", 6, ["car"]), ["attr_rel", "attr_of", "btw", "rel"]),
        (2, "L2", LN("floor", 7), ["stmt", "cnt", "rel", "btw"]),
        (2, "L3", LN("floor", 7, ["sport"]), ["attr_who", "stmt_not", "rel", "slot"]),
        (2, "L3", LN("floor", 7, ["fruit"]), ["attr_of", "btw", "stmt", "attr_rel"]),
        (3, "L3", LN("floor", 8, ["city"]), ["rel", "attr_of", "btw", "stmt"]),
        (3, "L4", LN("floor", 8, ["dept"]), ["attr_who", "attr_rel", "stmt_not", "slot"])]),
    MON: ("month-and-date scheduling puzzle", [
        (1, "L1", MO(["February", "April", "May", "July", "September"], [14]), ["at", "slot", "rel", "btw"]),
        (1, "L1", MO(["January", "March", "June", "August", "December"], [7]), ["slot", "rel", "at", "cnt"]),
        (1, "L2", MO(["March", "May", "October"], [8, 23]), ["rel", "same", "slot", "btw"]),
        (1, "L2", MO(["April", "August", "November"], [3, 19]), ["same", "slot", "rel", "cnt"]),
        (2, "L2", MO(["January", "June", "September"], [9, 26], ["city"]), ["attr_rel", "same", "slot", "attr_of"]),
        (2, "L2", MO(["February", "July", "October"], [5, 20]), ["stmt", "same", "rel", "btw"]),
        (2, "L3", MO(["March", "May", "August", "December"], [6, 21]), ["same", "slot", "stmt_not", "rel"]),
        (2, "L3", MO(["April", "June", "November"], [12, 27], ["sport"]), ["attr_of", "same", "stmt", "attr_rel"]),
        (3, "L3", MO(["January", "March", "July", "October"], [4, 17], ["fruit"]), ["slot", "same", "attr_of", "stmt"]),
        (3, "L4", MO(["February", "May", "September", "December"], [10, 25], ["dept"]), ["attr_rel", "cnt", "stmt_not", "same"])]),
    ODD: ("odd-one-out in arrangement", [
        (1, "L1", LN("row", 5), ["odd_pairs", "rel", "at", "odd_pairs"]),
        (1, "L1", LN("floor", 5), ["odd_cat", "odd_pairs", "rel", "slot"]),
        (1, "L2", CI(6), ["odd_pairs", "odd_cat", "rel", "posrel"]),
        (1, "L2", LN("floor", 6), ["odd_cat", "odd_pairs", "btw", "stmt"]),
        (2, "L2", CI(6, shape="rect"), ["odd_cat", "odd_pairs", "opp", "rel"]),
        (2, "L2", LN("box", 6), ["odd_pairs", "odd_cat", "cnt", "rel"]),
        (2, "L3", CI(7, "mixed"), ["odd_pairs", "odd_pairs", "rel", "facecount"]),
        (2, "L3", CI(8, "in", shape="square"), ["odd_cat", "odd_pairs", "posrel", "stmt"]),
        (3, "L3", CI(8, "in", ["fruit"]), ["odd_pairs", "odd_cat", "attr_of", "stmt"]),
        (3, "L4", GR(4), ["odd_cat", "odd_pairs", "above", "stmt_not"])]),
}


def board_kind(geo):
    """CI2-a: a person row / table is a seating board; floors, boxes, schedules, dates, years and
    category matching are grids."""
    if isinstance(geo, Circle) or (isinstance(geo, Line) and geo.kind == "row"):
        return "board_seating"
    return "board_grid"


def emit_set(M, band, level, geo, w, clues, qs, gid, topic):
    stim = geo.intro() + "\n\n" + "\n".join(f"- {c.text}" for c in clues)
    hint = anchor_hint(geo, clues)
    qids = []
    for q in qs:
        steps = [f"Exhaustive enumeration over {geo.space_note()} leaves exactly one arrangement that satisfies all "
                 f"{len(clues)} conditions."]
        if hint:
            steps.append(hint)
        steps += [f"Solved arrangement — {geo.describe(w)}.", q["how"]]
        qids.append(X.mcq(M, band, level, stim + "\n\n" + q["q"], q["correct"], q["wrongs"], steps,
                          "Unique arrangement by case elimination", q["trap"], group=gid))
    board_for_set(X, qids, gid, board_kind(geo), geo, w, clues)  # CNT-IPL-2 (CI2-a/d)


def set_echoes(M, geo, clues, qs):
    """True if any question of the prospective set would fail the novelty gate (rules i–iii)."""
    stim = geo.intro() + "\n\n" + "\n".join(f"- {c.text}" for c in clues)
    return any(X.echo(M, stim + "\n\n" + q["q"], [q["correct"]] + [w for w, _ in q["wrongs"][:3]]) for q in qs)


def arrangement_sets():
    codes = {BOX: "BOX", CAT: "CAT", CLK: "CLK", DAY: "DAY", FFL: "FFL", FLR: "FLR", MON: "MON", ODD: "ODD"}
    for M, (topic, sets) in SPECS.items():
        code = codes[M]
        for si, (band, level, fac, prefs) in enumerate(sets):
            for att in range(40):  # a fresh puzzle if this one cannot carry four questions or echoes a source
                seed = f"QRG-PUZ-{M}-{si}" + (f"r{att}" if att else "")
                geo, w, clues, rng = make_puzzle(fac, seed, direct_last=level not in ("L1",))
                try:
                    qs = questions_clean(X, M, geo, w, clues, rng, prefs, 4)
                except AssertionError:
                    continue
                if not set_echoes(M, geo, clues, qs):
                    break
            else:
                raise RuntimeError(f"set {M} {si}")
            emit_set(M, band, level, geo, w, clues, qs, f"QRGPUZ-{code}-{si + 1:02d}", topic)


# ───────────── data sufficiency with numbered statements: one scenario, four DS questions ─────────────
DS_HEAD = ("Each question below is followed by two statements, I and II. Using the common information, decide whether "
           "the statements give enough data to answer the question.")
DS_SETS = [  # (band, level, factory, wanted verdicts for the 4 questions, base-clue count)
    (1, "L1", LN("row", 5), ["I", "II", "B", "E"], 0),
    (1, "L1", LN("floor", 5), ["II", "N", "I", "B"], 0),
    (1, "L2", LN("box", 5), ["B", "E", "II", "N"], 1),
    (1, "L2", LN("day", 5, nm=names), ["E", "I", "N", "II"], 1),
    (2, "L2", LN("height", 6), ["I", "B", "N", "E"], 1),
    (2, "L2", CI(6), ["II", "E", "I", "B"], 1),
    (2, "L3", LN("floor", 6, ["car"]), ["N", "II", "B", "I"], 2),
    (2, "L3", LN("time", 6, nm=names), ["B", "I", "E", "N"], 2),
    (3, "L3", CI(7), ["E", "N", "II", "B"], 2),
    (3, "L4", LN("day", 6, ["subject"], nm=names), ["I", "II", "N", "B"], 2),
]


def ds_question(geo, w, base, pool, want, rng, used):
    dom = geo.domains()
    vals = lambda cl, tf: {tf(x) for x in solve(dom, cl, 5_000_000)}
    targets = ds_targets(geo, w, rng)
    for _ in range(600):
        qt, tf = rng.choice(targets)
        if qt in used or len(vals(base, tf)) == 1:
            continue
        k1, k2 = (1, 1) if want == "N" else (rng.choice((1, 2)), rng.choice((1, 2)))
        pick = rng.sample(pool, k1 + k2)
        S1, S2 = pick[:k1], pick[k1:]
        v1, v2, v12 = vals(base + S1, tf), vals(base + S2, tf), vals(base + S1 + S2, tf)
        s1, s2, s12 = len(v1) == 1, len(v2) == 1, len(v12) == 1
        if ds_cat(s1, s2, s12) != want:
            continue
        nb_all = len(solve(dom, base, 5_000_000))
        if any(len(solve(dom, base + [c], 5_000_000)) == nb_all for c in S1 + S2):
            continue
        return qt, S1, S2, (s1, s2, s12), (len(vals(base, tf)), len(v1), len(v2), len(v12))
    return None


def ds_sets():
    for si, (band, level, fac, wants, nbase) in enumerate(DS_SETS):
        for att in range(40):  # a fresh world until all four verdicts can be realised on it
            rng = random.Random(f"QRG-PUZ-DS-{si}#{att}")
            geo = fac(rng)
            w = geo.rand_world(rng)
            pool = [c for c in geo.pool(w, rng, 0.3) if c.tag != "direct"]
            rng.shuffle(pool)
            base, pool = pool[:nbase], pool[nbase:]
            used, found = set(), []
            for want in wants:
                r = ds_question(geo, w, base, pool, want, rng, used)
                if r is None:
                    break
                used.add(r[0])
                found.append(r)
            if len(found) == len(wants):
                break
        else:
            raise RuntimeError(f"DS set {si} not realisable")
        info = geo.intro() + ((" " + " ".join(c.text for c in base)) if base else "")
        stim = f"{DS_HEAD}\n\nCommon information: {info}"
        gid = f"QRGPUZ-DSN-{si + 1:02d}"
        X.ix.add([gid], board_kind(geo), None, "data-sufficiency set: the common information admits several "
                 "arrangements by design, so there is no single board solution", gid)  # CNT-IPL-2
        for want, (qt, S1, S2, (s1, s2, s12), (b, c1, c2, c12)) in zip(wants, found):
            others = [k for k in DS_OPTS if k != want]
            for _ in range(60):
                pick = rng.sample(others, 3)
                if not length_cue([DS_OPTS[want]] + [DS_OPTS[k] for k in pick], DS_OPTS[want]):
                    break
            yn = lambda s: "a single answer" if s else "more than one possible answer"
            X.mcq(DSN, band, level, f"{stim}\n\nQuestion: {qt}\n\nI. {' '.join(c.text for c in S1)}\n\nII. {' '.join(c.text for c in S2)}",
                  DS_OPTS[want], [(DS_OPTS[k], ds_err(k, s1, s2, s12)) for k in pick],
                  [f"Common information alone allows {b} different answers.",
                   f"With I alone: {c1} possible answer(s) → {yn(s1)}.", f"With II alone: {c2} possible answer(s) → {yn(s2)}.",
                   f"With I and II together: {c12} possible answer(s) → {yn(s12)}."],
                  "Sufficient ⇔ every arrangement consistent with the data gives the same answer",
                  "Test each statement alone (with the common information) before combining them.", group=gid)


if not _os.environ.get("QRG_SKIP_ARR"):
    arrangement_sets()
ds_sets()
X.finish()
