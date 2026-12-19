"""QRE-GIR-REF-ARR builder (QR-REF-1): Seating arrangement — 6 microtopics × 40, as 10 original sets × 4 questions.

Every set is one original arrangement (fresh hidden world and clue set) built with the GIR-A engines
(gira_engine / gira_geo / gira_arr / gira_misc, imported unchanged). Clue sets are proven to admit
exactly one arrangement by exhaustive enumeration; for the row of unknown length the solver enumerates
every row length up to 60 and every placement, asserting a unique (length, placement).
Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import random  # noqa: E402
from qrref_common import GirBatch, questions_clean, board_for_set  # noqa: E402
from gira_geo import Line, RowMix, Circle  # noqa: E402
from gira_arr import make_puzzle, questions_for, anchor_hint  # noqa: E402
from gira_misc import ru_generate, ru_questions, NMAX  # noqa: E402
from gira_geo import lst  # noqa: E402

X = GirBatch("ARR")

CFC = "reas-circular-arrangement-facing-centre-49054cf2"
CMX = "reas-circular-arrangement-mixed-facing-5596b070"
LBD = "reas-linear-row-facing-both-directions-08c55ceb"
LSR = "reas-linear-row-single-row-one-direction-3c93ae0f"
RUN = "reas-row-with-unknown-number-of-persons-cb13e578"
SQR = "reas-square-and-rectangular-arrangement-18e7b720"

# fresh letter pools (not the GIR-A pools) so sets read differently from the existing bank
POOLS = ["CDFGJKLM", "NPRSTVWY", "ABEHKMQU", "DGJLNQTW", "BCFHMPRV", "EGKNSUXZ", "AFJMPSVY", "BDHLQTXZ"]


def lets(rng, k):
    return list(rng.choice(POOLS)[:k])


def LN(k, attrs=()):
    return lambda rng: Line("row", lets(rng, k), list(attrs), rng)


def RM(k, attrs=()):
    return lambda rng: RowMix(lets(rng, k), list(attrs), rng)


def CI(k, facing="in", attrs=(), shape="circle"):
    return lambda rng: Circle(lets(rng, k), list(attrs), rng, facing=facing, shape=shape)


SPECS = {
    LSR: [(1, "L1", LN(5), ["at", "rel", "btw", "slot"]),
          (1, "L1", LN(5), ["rel", "slot", "at", "cnt"]),
          (1, "L2", LN(6), ["btw", "rel", "stmt", "slot"]),
          (1, "L2", LN(6), ["slot", "cnt", "rel", "btw"]),
          (2, "L2", LN(6, ["city"]), ["attr_rel", "attr_of", "rel", "btw"]),
          (2, "L2", LN(7), ["stmt", "rel", "btw", "cnt"]),
          (2, "L3", LN(7, ["dept"]), ["attr_who", "stmt_not", "rel", "slot"]),
          (2, "L3", LN(7, ["fruit"]), ["attr_of", "btw", "stmt", "attr_rel"]),
          (3, "L3", LN(8, ["sport"]), ["rel", "attr_of", "btw", "stmt"]),
          (3, "L4", LN(8, ["car"]), ["attr_rel", "attr_who", "stmt_not", "cnt"])],
    LBD: [(1, "L1", RM(5), ["ends", "rel", "facecount", "posrel"]),
          (1, "L1", RM(5), ["rel", "posrel", "ends", "btw"]),
          (1, "L2", RM(6), ["facecount", "rel", "posrel", "stmt"]),
          (1, "L2", RM(6), ["posrel", "btw", "rel", "ends"]),
          (2, "L2", RM(6, ["sport"]), ["attr_rel", "rel", "facecount", "attr_of"]),
          (2, "L2", RM(7), ["rel", "stmt", "posrel", "btw"]),
          (2, "L3", RM(7, ["city"]), ["attr_who", "rel", "stmt_not", "facecount"]),
          (2, "L3", RM(7), ["posrel", "btw", "stmt", "rel"]),
          (3, "L3", RM(8), ["rel", "posrel", "facecount", "stmt"]),
          (3, "L4", RM(7, ["dept"]), ["attr_rel", "attr_who", "stmt_not", "posrel"])],
    CFC: [(1, "L1", CI(5), ["rel", "posrel", "btwdir", "stmt"]),
          (1, "L1", CI(5), ["posrel", "rel", "stmt", "btwdir"]),
          (1, "L2", CI(6), ["opp", "rel", "btwdir", "posrel"]),
          (1, "L2", CI(6), ["rel", "opp", "stmt", "posrel"]),
          (2, "L2", CI(6, attrs=["subject"]), ["attr_rel", "opp", "attr_of", "rel"]),
          (2, "L2", CI(7), ["posrel", "rel", "btwdir", "stmt"]),
          (2, "L3", CI(7, attrs=["car"]), ["attr_who", "posrel", "stmt_not", "rel"]),
          (2, "L3", CI(8), ["opp", "btwdir", "stmt", "rel"]),
          (3, "L3", CI(8, attrs=["city"]), ["rel", "attr_of", "opp", "stmt"]),
          (3, "L4", CI(7, attrs=["fruit"]), ["attr_rel", "posrel", "stmt_not", "attr_who"])],
    CMX: [(1, "L1", CI(5, "mixed"), ["facecount", "rel", "posrel", "stmt"]),
          (1, "L1", CI(5, "mixed"), ["rel", "facecount", "posrel", "btwdir"]),
          (1, "L2", CI(6, "mixed"), ["rel", "opp", "facecount", "posrel"]),
          (1, "L2", CI(6, "mixed"), ["posrel", "rel", "stmt", "opp"]),
          (2, "L2", CI(6, "mixed", ["dept"]), ["attr_rel", "facecount", "rel", "attr_of"]),
          (2, "L2", CI(7, "mixed"), ["rel", "posrel", "stmt", "facecount"]),
          (2, "L3", CI(7, "mixed", ["sport"]), ["attr_who", "rel", "stmt_not", "posrel"]),
          (2, "L3", CI(8, "mixed"), ["opp", "facecount", "rel", "stmt"]),
          (3, "L3", CI(8, "mixed"), ["rel", "posrel", "facecount", "btwdir"]),
          (3, "L4", CI(7, "mixed", ["city"]), ["attr_rel", "attr_who", "stmt_not", "rel"])],
    SQR: [(1, "L1", CI(6, "in", shape="rect"), ["rel", "opp", "posrel", "stmt"]),
          (1, "L1", CI(6, "in", shape="rect"), ["rel", "posrel", "stmt", "opp"]),
          (1, "L2", CI(6, "in", shape="rect"), ["posrel", "rel", "opp", "stmt"]),
          (1, "L2", CI(8, "in", shape="square"), ["opp", "rel", "posrel", "stmt"]),
          (2, "L2", CI(8, "in", shape="square"), ["rel", "opp", "stmt", "posrel"]),
          (2, "L2", CI(6, "in", ["fruit"], shape="rect"), ["attr_rel", "rel", "attr_of", "opp"]),
          (2, "L3", CI(8, "sq", shape="square"), ["rel", "posrel", "stmt_not", "opp"]),
          (2, "L3", CI(8, "mixed", shape="square"), ["rel", "facecount", "stmt", "posrel"]),
          (3, "L3", CI(8, "sq", ["dept"], shape="square"), ["rel", "attr_of", "odd_cat", "posrel"]),
          (3, "L4", CI(8, "sq", ["city"], shape="square"), ["attr_rel", "attr_who", "stmt_not", "rel"])],
}


def emit_set(M, band, level, geo, w, clues, qs, gid):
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
    board_for_set(X, qids, gid, "board_seating", geo, w, clues)  # CNT-IPL-2 (CI2-a/d)


def set_echoes(M, geo, clues, qs):
    """True if any question of the prospective set would fail the novelty gate (rules i–iii)."""
    stim = geo.intro() + "\n\n" + "\n".join(f"- {c.text}" for c in clues)
    return any(X.echo(M, stim + "\n\n" + q["q"], [q["correct"]] + [w for w, _ in q["wrongs"][:3]]) for q in qs)


def arrangement_sets():
    for M, sets in SPECS.items():
        code = {LSR: "LSR", LBD: "LBD", CFC: "CFC", CMX: "CMX", SQR: "SQR"}[M]
        for si, (band, level, fac, prefs) in enumerate(sets):
            for att in range(40):  # a fresh puzzle if this one cannot carry four distinct questions or echoes a source
                geo, w, clues, rng = make_puzzle(fac, f"QRG-ARR-{M}-{si}" + (f"r{att}" if att else ""), direct_last=level != "L1")
                try:
                    qs = questions_clean(X, M, geo, w, clues, rng, prefs, 4)
                except AssertionError:
                    continue
                if not set_echoes(M, geo, clues, qs):
                    break
            else:
                raise RuntimeError(f"set {M} {si}")
            emit_set(M, band, level, geo, w, clues, qs, f"QRGARR-{code}-{si + 1:02d}")


# ───────────── row with an unknown number of persons ─────────────
RU_SETS = [  # (band, level, named persons, row-length range, question types)
    (1, "L1", 3, (9, 14), ["total", "right", "btw", "leftpos"]),
    (1, "L1", 3, (10, 15), ["total", "rightcnt", "leftpos", "btw"]),
    (1, "L2", 4, (11, 17), ["total", "btw", "right", "rightcnt"]),
    (1, "L2", 4, (12, 18), ["right", "total", "leftpos", "btw"]),
    (2, "L2", 4, (14, 21), ["total", "btw", "rightcnt", "right"]),
    (2, "L2", 5, (14, 22), ["total", "right", "btw", "leftpos"]),
    (2, "L3", 5, (16, 25), ["total", "btw", "right", "rightcnt"]),
    (2, "L3", 5, (17, 26), ["total", "leftpos", "btw", "rightcnt"]),
    (3, "L3", 6, (18, 30), ["total", "btw", "right", "rightcnt"]),
    (3, "L4", 6, (20, 32), ["total", "btw", "leftpos", "right"]),
]


def ru_sets():
    for si, (band, level, k, (lo, hi), prefs) in enumerate(RU_SETS):
        for att in range(300):
            rng = random.Random(f"QRG-ARR-RU-{si}#{att}")
            names = lets(rng, k)
            n = rng.randint(lo, hi)
            r = ru_generate(names, n, rng)
            if r:
                break
        else:
            raise RuntimeError(f"row set {si}")
        clues, pos = r
        qs = ru_questions(names, n, pos, rng, prefs)
        stim = (f"Some people sit in one straight row, all facing north. {lst(names)} are among them; "
                f"the number of people in the row is not stated.\n\n" + "\n".join(f"- {c.text}" for c in clues))
        placement = ", ".join(f"{names[i]} – seat {pos[i] + 1}" for i in sorted(range(k), key=lambda i: pos[i]))
        gid = f"QRGARR-RUN-{si + 1:02d}"
        qids = []
        for q in qs:
            qids.append(X.mcq(RUN, band, level, stim + "\n\n" + q["q"], q["correct"], q["wrongs"],
                  [f"Enumerating every row length from {k} to {NMAX} and every placement of the named people leaves exactly one "
                   f"combination that satisfies all {len(clues)} statements: {n} people.",
                   f"Seats from the left: {placement}.", q["how"]],
                  "Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues",
                  q["trap"], group=gid))
        X.ix.add(qids, "board_seating", None, f"row of unknown length ({k}–{NMAX} seats searched; {n} in the solution): "
                 "no fixed board", gid)  # CNT-IPL-2: board limit 12 seats, length is part of the answer


arrangement_sets()
ru_sets()
X.finish()
