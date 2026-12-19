"""QRE-GIR-REF-INQ builder (QR-REF-1): Inequalities — 4 microtopics × 40 (16 · 16 · 8).

Drives the GIR-A inequality engine (gira_logic, imported unchanged) with fresh seeds: every statement
set is checked for consistency and every conclusion / expression / symbol option is decided by
enumerating all orderings consistent with the statements. The engine's stock instruction lines and
verdict texts are re-worded here. Band 3 of symbol substitution is two L4 case sets (one shared code,
four statement sets each). Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import random  # noqa: E402
from qrref_common import GirBatch, inequality_record  # noqa: E402
from gira_logic import (add_two, add_three, add_expr_true, add_fill_symbol, add_fill_seq, add_symbol, make_code,  # noqa: E402
                        MI_DIRECT, MI_EITHER, MI_MULTI, MI_SYMBOL)

X = GirBatch("INQ")

X.stem_remap = {
    "In the question below, some statements are followed by two conclusions I and II. Assuming the statements to be true, "
    "decide which conclusion(s) definitely follow.":
        "Treat the statements as true and judge the two conclusions I and II under them. Which of them must hold?",
    "In the question below, some statements are followed by three conclusions. Assuming the statements to be true, "
    "decide which conclusion(s) definitely follow.":
        "Treat the statements as true and judge the three conclusions under them. Which of them must hold?",
    "In the following question, the symbols are used with the meanings given below.":
        "Each symbol here stands for one relation, as listed.",
    "Assuming the statements to be true, decide which of the conclusions definitely follow.":
        "Treat the coded statements as true. Which of the coded conclusions must hold?",
    "In which of the following expressions is the expression '": "Which of these expressions makes '",
    "Which of the following symbols should replace the question mark (?) in the expression":
        "Which symbol must stand in for ? in",
    "Which of the following sets of symbols, placed in the blanks from left to right, will make the expressions":
        "Which run of symbols, filled into the gaps in order, makes",
}
X.remap = {  # same length and meaning as the stock texts (no length cue introduced)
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


def two(M, band, level, tag, wants, n, nc):
    sh = X.shim(band, f"inq-two-{n}{nc}")
    for i, w in enumerate(wants):
        add_two(sh, M, None, level, f"QRG-INQ-{tag}-{i}", n, nc, w)


def three(M, band, level, tag, n, nc, eo, counts=(None,) * 4):
    sh = X.shim(band, f"inq-three-{n}{nc}")
    for i, c in enumerate(counts):
        add_three(sh, M, None, level, f"QRG-INQ-{tag}-{i}", n, nc, eo(i) if callable(eo) else eo, count=c)


def expr(M, band, level, tag, n, negs):
    sh = X.shim(band, "inq-expr-false" if all(negs) else ("inq-expr-true" if not any(negs) else "inq-expr"))
    for i, ng in enumerate(negs):
        add_expr_true(sh, M, None, level, f"QRG-INQ-{tag}-{i}", n, negate=ng)


def fill(M, band, level, tag, n, k=4):
    sh = X.shim(band, f"inq-fill-{n}")
    for i in range(k):
        add_fill_symbol(sh, M, None, level, f"QRG-INQ-{tag}-{i}", n)


def seq(M, band, level, tag, n, k=4):
    sh = X.shim(band, f"inq-seq-{n}")
    for i in range(k):
        add_fill_seq(sh, M, None, level, f"QRG-INQ-{tag}-{i}", n)


def sym(M, band, level, tag, n, nc, wants=None, three_eo=None):
    sh = X.shim(band, f"inq-sym-{'three' if three_eo else 'two'}-{n}{nc}")
    if three_eo:
        for i, eo in enumerate(three_eo):
            add_symbol(sh, M, None, level, f"QRG-INQ-{tag}-{i}", n, nc, None, three=True, want_eo=eo)
    else:
        for i, w in enumerate(wants):
            add_symbol(sh, M, None, level, f"QRG-INQ-{tag}-{i}", n, nc, w)


def sym_set(M, band, tag, wants, style):
    rngc = random.Random(f"QRG-INQ-{tag}-code")
    code, codetxt = make_code(rngc, style)
    sh = X.shim(band, None)
    for i, w in enumerate(wants):
        add_symbol(sh, M, None, "L4", f"QRG-INQ-{tag}-{i}", 6 + (i % 2), 2, w, code=code, codetxt=codetxt,
                   group=f"QRGINQ-SYM-{tag[-1]}")


# ════════ direct ════════
M = MI_DIRECT
two(M, 1, "L1", "Da", ["I", "B", "II", "N"], 4, 1)
two(M, 1, "L1", "Db", ["N", "I", "B", "II"], 4, 1)
two(M, 1, "L2", "Dc", ["II", "N", "E", "B"], 5, 1)
expr(M, 1, "L2", "Dd", 5, [False] * 4)
two(M, 2, "L2", "De", ["I", "N", "B", "II"], 6, 2)
three(M, 2, "L3", "Df", 6, 2, False, [1, 2, 0, 1])
expr(M, 2, "L3", "Dg", 6, [False, True, False, True])
two(M, 2, "L3", "Dh", ["B", "E", "N", "I"], 7, 2)
three(M, 3, "L3", "Di", 7, 2, False, [2, 0, 1, 2])
expr(M, 3, "L3", "Dj", 7, [True, False, True, False])

# ════════ either-or ════════
M = MI_EITHER
two(M, 1, "L1", "Ea", ["E", "I", "E", "N"], 4, 1)
two(M, 1, "L2", "Eb", ["E", "II", "B", "E"], 5, 1)
two(M, 1, "L2", "Ec", ["N", "E", "I", "E"], 5, 1)
two(M, 1, "L2", "Ed", ["E", "B", "E", "II"], 5, 1)
three(M, 2, "L2", "Ee", 6, 2, True)
two(M, 2, "L3", "Ef", ["E", "N", "E", "I"], 6, 2)
three(M, 2, "L3", "Eg", 7, 2, True)
two(M, 2, "L3", "Eh", ["II", "E", "B", "E"], 7, 2)
three(M, 3, "L3", "Ei", 7, 2, True)
three(M, 3, "L3", "Ej", 8, 3, True)

# ════════ multi-chain ════════
M = MI_MULTI
two(M, 1, "L2", "Ma", ["I", "N", "B", "II"], 6, 2)
fill(M, 1, "L2", "Mb", 5)
two(M, 1, "L2", "Mc", ["E", "I", "N", "B"], 6, 2)
fill(M, 1, "L2", "Md", 6)
seq(M, 2, "L2", "Me", 5)
two(M, 2, "L3", "Mf", ["E", "II", "N", "I"], 8, 3)
three(M, 2, "L3", "Mg", 8, 3, False, [1, 2, 0, 1])
seq(M, 2, "L3", "Mh", 6)
three(M, 3, "L3", "Mi", 8, 3, lambda i: i % 2 == 0)
two(M, 3, "L3", "Mj", ["B", "N", "E", "I"], 9, 3)

# ════════ symbol substitution ════════
M = MI_SYMBOL
sym(M, 1, "L1", "Sa", 4, 1, ["I", "N", "B", "II"])
sym(M, 1, "L2", "Sb", 5, 1, ["E", "I", "N", "B"])
sym(M, 1, "L2", "Sc", 5, 1, ["II", "B", "E", "N"])
sym(M, 1, "L2", "Sd", 5, 1, ["N", "II", "I", "E"])
sym(M, 2, "L2", "Se", 6, 2, ["B", "I", "E", "N"])
sym(M, 2, "L3", "Sf", 6, 2, three_eo=[False, True, False, True])
sym(M, 2, "L3", "Sg", 7, 2, ["II", "E", "N", "B"])
sym(M, 2, "L3", "Sh", 7, 2, three_eo=[True, False, False, True])
sym_set(M, 3, "SC1", ["E", "I", "N", "B"], 1)
sym_set(M, 3, "SC2", ["II", "B", "E", "N"], 2)

X.ix.per_question("inequality_chain", inequality_record)  # CNT-IPL-2: statements-and-conclusions items
X.finish()
