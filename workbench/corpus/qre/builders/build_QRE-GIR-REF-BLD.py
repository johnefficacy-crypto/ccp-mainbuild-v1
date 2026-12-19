"""QRE-GIR-REF-BLD builder (QR-REF-1): Blood relations — 4 microtopics × 40 (16 · 16 · 8).

Every item is decided by the GIR-B kinship engine (girb_kin, imported unchanged): statements are applied
to a family model, every gender left open is enumerated, and an answer is keyed only when it is the same
in every consistent model ("cannot be determined" is keyed only when two models disagree). Chains, codes,
"pointing" statements and family-tree clue sets are generated here with fresh seeds; family-tree clue sets
are grown until exactly one name-to-position assignment survives (exhaustive search) and then pruned.
Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import itertools, random  # noqa: E402
from qrref_common import GirBatch, family_record  # noqa: E402
from girb_kin import Kin, Contradiction, build_chain, confusers, cap  # noqa: E402
from girb_p2 import (find_chain, det, rel_opts, chain_sentence, explain_chain, tpl, CBD, GENDERED,  # noqa: E402
                     SIMPLE, INTERESTING)

X = GirBatch("BLD")
CODED = "reas-coded-blood-relation-c6693c9c"
DIRECT = "reas-direct-relation-from-a-description-e0847737"
TREE = "reas-family-tree-puzzle-with-generations-78d7886d"
AMB = "reas-relation-with-gender-ambiguity-0d4e3334"
NEUT = GENDERED + ["child", "sibling", "parent"]
LETTERS = ["ABCDEF", "PQRSTU", "JKLMNO", "DEFGHI", "KLMNOP", "RSTUVW", "BCDEGH", "LMNPQR"]
FORMULA = "Draw the family tree statement by statement; genders come only from the relation words"


def ask(x, y):
    return f"How is {x} related to {y}?"


def chain_board(qid, rule, stem, k, pp, r):
    """CNT-IPL-2 (CI2-a): family_tree record for a chain item, or the reason it stays plain."""
    if rule.startswith("amb-amb"):
        return X.ix.add([qid], "family_tree", None, "gender left open by design: no single tree (key: cannot be determined)")
    if rule.startswith("amb-fixer"):
        return X.ix.add([qid], "family_tree", None, "asks which fact would fix the relation: the tree is open by design")
    if stem.startswith("Symbols stand for"):
        legend, expr = stem.split("\n\nGiven that '", 1)
        statements = [ln[2:] for ln in legend.split("\n")[1:]] + [expr.split("' holds", 1)[0]]
    else:
        body = stem.rsplit(" How is ", 1)[0]
        statements = [t if t.endswith(".") else t + "." for t in body.split(". ")]
    X.ix.add([qid], "family_tree", family_record(k, {p: p for p in pp}, statements, r[0], r[1]), unit=qid)


def chain_item(M, band, level, rule, seed, n, pool, cond, pp, used, make):
    """find a chain (fresh seed suffix while the item would echo a source), then let make() emit it."""
    for att in range(60):
        ops, k, r = find_chain(f"{seed}~{att}", n, pool, cond, people=pp, avoid=used)
        item = make(ops, k, r)
        if not X.echo(M, item[0], [item[1]] + [w for w, _ in item[2][:3]]):
            used.add(tuple(ops))
            stem, key, cands, steps, formula, trap = item
            qid = X.mcq(M, band, level, stem, key, cands, steps, formula, trap, rule=rule)
            chain_board(qid, rule, stem, k, pp, r)
            return
    raise RuntimeError(seed)


# ═══════════════════════ direct relation from a description ═══════════════════════
def direct_items():
    used = set()

    def plain(band, level, n, f2l, allowed, tag, i):
        pp = list(LETTERS[i % len(LETTERS)])[: n + 1]

        def make(ops, k, r):
            x, y, key = r
            return (chain_sentence(pp, ops) + " " + ask(x, y), cap(key), rel_opts(key),
                    explain_chain(pp, ops) + [f"Reading the tree from {x} to {y}: {x} is the {key} of {y}."], FORMULA,
                    "Do not assume anyone's gender from a letter; only words such as brother or wife fix it.")
        chain_item(DIRECT, band, level, f"dir-chain-{n}{'f' if f2l else 'r'}", f"QRG-BLD-D{tag}{i}", n, GENDERED,
                   det(f2l, True, allowed), pp, used, make)

    MEN = ["Kunal", "Rafiq", "Tarun", "Vinod", "Harsh", "Jaspal", "Om", "Lalit"]
    WOMEN = ["Meera", "Shabnam", "Nirmala", "Ritu", "Gauri", "Farida", "Preeti", "Usha"]

    def pointing(band, level, depth, allowed, tag, i):
        rng = random.Random(f"QRG-BLD-P{tag}{i}")
        for att in range(5000):
            g = rng.choice("mf")
            spk = rng.choice(MEN if g == "m" else WOMEN)
            rels = [rng.choice(GENDERED) for _ in range(depth)]
            k = Kin()
            k.person(spk, g)
            chain = [spk] + [f"P{j}" for j in range(1, depth)] + ["T"]
            try:
                for j in range(depth):  # chain[j+1] is the rels[-1-j] of chain[j]
                    k.apply(chain[j + 1], rels[depth - 1 - j], chain[j])
                if not k.worlds():
                    continue
            except Contradiction:
                continue
            s = k.rel_set("T", spk, True)
            if len(s) != 1 or None in s:
                continue
            key = next(iter(s))
            base = key.replace("paternal ", "").replace("maternal ", "")
            if base not in allowed or base == rels[0]:
                continue
            pron = "He" if k.g.get("T") == "m" else "She" if k.g.get("T") == "f" else None
            if not pron:
                continue
            obj = "a man" if pron == "He" else "a woman"
            phrase = " of ".join(f"the {r}" for r in rels[:-1]) + f" of my {rels[-1]}" if depth > 1 else f"my {rels[0]}"
            stem = f"Pointing to {obj} in a photograph, {spk} said, \"{pron} is {phrase}.\" How is that {obj.split()[1]} related to {spk}?"
            cands = rel_opts(key)
            if X.echo(DIRECT, stem, [cap(key)] + [w for w, _ in cands[:3]]):
                continue
            steps = [f"{spk} is {'male' if g == 'm' else 'female'}.", f"Work from the end of the statement: {spk}'s {rels[-1]} first"] + \
                    [f"then the {r} of that person" for r in rels[-2::-1]] + [f"So the {obj.split()[1]} is {spk}'s {key}."]
            qid = X.mcq(DIRECT, band, level, stem, cap(key), cands, steps, "Unwind 'the X of the Y of my Z' from the speaker outwards",
                        "Start from 'my …' (the speaker), not from the first relation word.", rule=f"dir-pointing-{depth}")
            X.ix.add([qid], "family_tree", None, "pointing statement: the chain runs through unnamed people")
            return
        raise RuntimeError(tag)

    for i in range(4):
        plain(1, "L1", 2, i % 2 == 0, SIMPLE, "a", i)
    for i in range(4):
        pointing(1, "L1", 2, SIMPLE, "b", i)
    for i in range(4):
        plain(1, "L2", 3, i % 2 == 1, SIMPLE, "c", i)
    for i in range(4):
        pointing(1, "L2", 3, SIMPLE | INTERESTING, "d", i)
    for i in range(4):
        plain(2, "L2", 3, True, INTERESTING, "e", i)
    for i in range(4):
        plain(2, "L3", 4, True, INTERESTING, "f", i)
    for i in range(4):
        pointing(2, "L3", 3, INTERESTING, "g", i)
    for i in range(4):
        plain(2, "L3", 4, False, INTERESTING, "h", i)
    for i in range(4):
        plain(3, "L3", 5, i % 2 == 0, INTERESTING, "i", i)
    for i in range(4):
        pointing(3, "L3", 4, INTERESTING, "j", i)


# ═══════════════════════ coded blood relation ═══════════════════════
SYMS = ["@", "#", "$", "%", "&", "*", "+", "÷"]


def code_block(codes):
    return "\n".join(f"- P {s} Q stands for 'P is Q's {r}'" for s, r in codes.items())


def coded_items():
    used = set()

    def one(band, level, n, f2l, allowed, tag, i):
        rng = random.Random(f"QRG-BLD-C{tag}{i}")
        rels = rng.sample(GENDERED, 6)
        codes = dict(zip(rng.sample(SYMS, 6), rels))
        inv = {r: s for s, r in codes.items()}
        pp = list(LETTERS[(i + 3) % len(LETTERS)])[: n + 1]

        def make(ops, k, r):
            x, y, key = r
            expr = " ".join(pp[j] + " " + inv[ops[j]] for j in range(n)) + " " + pp[n]
            return (f"Symbols stand for family relations:\n{code_block(codes)}\n\nGiven that '{expr}' holds, how is {x} related to {y}?",
                    cap(key), rel_opts(key), ["Decode: " + " ".join(explain_chain(pp, ops)), f"From the tree, {x} is the {key} of {y}."],
                    "Decode symbol by symbol, then draw the family tree", "Fix each person's gender from the decoded words before naming the relation.")
        chain_item(CODED, band, level, f"code-chain-{n}{'f' if f2l else 'r'}", f"QRG-BLD-C{tag}{i}", n, rels,
                   det(f2l, True, allowed), pp, used, make)

    def which_expr(band, level, tag, i, nops=3):
        rng = random.Random(f"QRG-BLD-W{tag}{i}")
        for att in range(50):
            rels = rng.sample(GENDERED, 6)
            codes = dict(zip(rng.sample(SYMS, 6), rels))
            inv = {r: s for s, r in codes.items()}
            pp = list("WXYZV")[: nops + 1]
            res = {}
            for ops in itertools.product(rels, repeat=nops):
                try:
                    k = build_chain(pp, list(ops))
                except Contradiction:
                    continue
                res[ops] = frozenset(k.rel_set(pp[0], pp[-1], True))
            targets = sorted({next(iter(s)) for s in res.values() if len(s) == 1 and None not in s and
                              next(iter(s)).replace("paternal ", "").replace("maternal ", "") in INTERESTING})
            if not targets:
                continue
            target = rng.choice(targets)
            keys = [o for o, s in res.items() if s == frozenset([target])]
            kops = rng.choice(keys)
            close = [o for o, s in res.items() if s != frozenset([target]) and sum(a == b for a, b in zip(o, kops)) == nops - 1]
            rng.shuffle(close)
            if len(close) < 3:
                continue
            ex = lambda o: " ".join(pp[j] + " " + inv[o[j]] for j in range(nops)) + " " + pp[-1]
            wr = [(ex(o), f"decodes to {pp[0]} as " + " / ".join(sorted(x or "no single term" for x in res[o])) + f" of {pp[-1]}") for o in close[:3]]
            stem = f"Symbols stand for family relations:\n{code_block(codes)}\n\nWhich expression makes {pp[0]} the {target} of {pp[-1]}?"
            if X.echo(CODED, stem, [ex(kops)] + [w for w, _ in wr]):
                continue
            qid = X.mcq(CODED, band, level, stem, ex(kops), wr,
                  ["Decode the correct option: " + " ".join(explain_chain(pp, list(kops))), f"{pp[0]} is the {target} of {pp[-1]} in every consistent tree.",
                   "Each other option, decoded the same way, gives a different or undetermined relation."],
                  "Decode every option; only one fixes the required relation", "Check gender and side (paternal/maternal) as well as generation.",
                  rule=f"code-which-{nops}")
            X.ix.add([qid], "family_tree", None, "options are coded expressions: a tree for the item would show the key")
            return
        raise RuntimeError(tag)

    for i in range(4):
        one(1, "L1", 2, i % 2 == 0, SIMPLE, "a", i)
    for i in range(4):
        one(1, "L2", 3, True, SIMPLE, "b", i)
    for i in range(4):
        one(1, "L2", 3, False, SIMPLE, "c", i)
    for i in range(4):
        one(1, "L2", 3, True, SIMPLE | INTERESTING, "d", i)
    for i in range(4):
        one(2, "L2", 3, True, INTERESTING, "e", i)
    for i in range(4):
        one(2, "L3", 4, True, INTERESTING, "f", i)
    for i in range(4):
        which_expr(2, "L3", "g", i)
    for i in range(4):
        one(2, "L3", 4, False, INTERESTING, "h", i)
    for i in range(4):
        one(3, "L3", 5, i % 2 == 1, INTERESTING, "i", i)
    for i in range(4):
        which_expr(3, "L3", "j", i, nops=4)


# ═══════════════════════ gender ambiguity ═══════════════════════
def amb_items():
    used = set()

    def amb(f2l):
        def c(k, pp):
            x, y = (pp[0], pp[-1]) if f2l else (pp[-1], pp[0])
            s = k.rel_set(x, y, True)
            if len(s) == 2 and None not in s and sorted(s)[0].replace("maternal ", "").replace("paternal ", "") in SIMPLE | INTERESTING:
                return (x, y, s)
            return None
        return c

    def trap(f2l):
        def c(k, pp):
            if len(k.worlds()) < 2:
                return None
            x, y = (pp[0], pp[-1]) if f2l else (pp[-1], pp[0])
            s = k.rel_set(x, y, True)
            return (x, y, next(iter(s))) if len(s) == 1 and None not in s else None
        return c

    def one(band, level, n, mode, f2l, tag, i):
        pp = list(LETTERS[(i + 5) % len(LETTERS)])[: n + 1]

        def make(ops, k, r):
            x, y = r[0], r[1]
            stem = chain_sentence(pp, ops) + " " + ask(x, y)
            unk = sorted(p for p in k.g if k.g[p] is None)
            if mode == "amb":
                s = sorted(r[2])
                wr = [(cap(t), "assumed a gender the statements do not fix") for t in s]
                wr += [(cap(t), e) for t, e in confusers(s[0]) if t not in s]
                return (stem, CBD, wr, explain_chain(pp, ops) + [f"Gender not fixed for: {', '.join(unk)}.",
                                                                 f"Possible answers: {' or '.join(s)} — so it cannot be determined."],
                        "Enumerate both genders of every person whose gender is not stated", "Do not assume a gender from a name or a letter.")
            key = r[2]
            return (stem, cap(key), [(CBD, "assumed the unknown gender changes the answer")] + rel_opts(key)[:-1],
                    explain_chain(pp, ops) + [f"Gender not fixed for: {', '.join(unk)} — but the asked relation is the same either way.", f"Answer: {key}."],
                    "Check whether an unknown gender actually affects the asked relation",
                    "An unknown gender elsewhere in the chain need not make the answer indeterminate.")
        chain_item(AMB, band, level, f"amb-{mode}-{n}", f"QRG-BLD-A{tag}{i}", n, NEUT, (amb if mode == "amb" else trap)(f2l), pp, used, make)

    def fixer_item(band, level, tag, i, n=3):
        pp = list("WXYZV")[: n + 1]

        def fx(k, pp):
            s2 = k.rel_set(pp[0], pp[-1], True)
            if len(s2) < 2 or None in s2:
                return None
            ok = []
            for who in sorted(p for p in k.g if k.g[p] is None):
                vals = []
                for g in "mf":
                    k.g[who] = g
                    try:
                        vals.append(k.rel_set(pp[0], pp[-1], True) if k.worlds() else {None})
                    finally:
                        k.g[who] = None
                if all(len(v) == 1 and None not in v for v in vals):
                    ok.append(who)
            return (s2, ok[0]) if len(ok) == 1 else None

        def make(ops, k, r):
            s2, good = r
            others = [w for w in pp if w != good]
            return (chain_sentence(pp, ops) + f" Which one extra fact is enough to fix how {pp[0]} is related to {pp[-1]}?",
                    f"The gender of {good}", [(f"The gender of {o}", "that gender is already fixed or does not change the answer") for o in others],
                    explain_chain(pp, ops) + [f"{pp[0]} could be the {' / '.join(sorted(s2))} of {pp[-1]}.",
                                              f"Only {good}'s gender changes the answer; fixing it settles the relation."],
                    "Test each unknown gender for its effect on the asked relation", "Genders already given by words like brother or wife need no extra fact.")
        chain_item(AMB, band, level, f"amb-fixer-{n}", f"QRG-BLD-F{tag}{i}", n, NEUT, fx, pp, used, make)

    for i in range(4):
        one(1, "L1", 2, "amb", i % 2 == 0, "a", i)
    for i in range(4):
        one(1, "L1", 2, "trap", i % 2 == 1, "b", i)
    for i in range(4):
        one(1, "L2", 3, "amb", i % 2 == 1, "c", i)
    for i in range(4):
        one(1, "L2", 3, "trap", i % 2 == 0, "d", i)
    for i in range(4):
        one(2, "L2", 3, "trap", True, "e", i)
    for i in range(4):
        one(2, "L3", 4, "amb", i % 2 == 0, "f", i)
    for i in range(4):
        one(2, "L3", 4, "trap", i % 2 == 1, "g", i)
    for i in range(4):
        fixer_item(2, "L3", "h", i)
    for i in range(4):
        one(3, "L3", 5, "amb", i % 2 == 1, "i", i)
    for i in range(4):
        fixer_item(3, "L3", "j", i, n=4)


# ═══════════════════════ family-tree puzzles ═══════════════════════
def solutions(slots, R, G, kin, names, clues, cap_=2):
    """name -> slot assignments satisfying every clue (backtracking, stops at cap_)."""
    out = []
    by_last = {}
    order = list(names)
    for c in clues:
        involved = [c[1]] + ([c[3]] if c[0] == "rel" else [])
        by_last.setdefault(max(order.index(p) for p in involved), []).append(c)

    def ok(c, m):
        if c[0] == "rel":
            return R[(m[c[1]], m[c[3]])] == c[2]
        if c[0] == "g":
            return G[m[c[1]]] == c[2]
        if c[0] == "nochild":
            return not kin.children(m[c[1]])
        return True

    def rec(i, m, used):
        if len(out) >= cap_:
            return
        if i == len(order):
            out.append(dict(m))
            return
        for s in slots:
            if s in used:
                continue
            m[order[i]] = s
            if all(ok(c, m) for c in by_last.get(i, [])):
                rec(i + 1, m, used | {s})
            del m[order[i]]

    rec(0, {}, set())
    return out


def clue_text(c):
    if c[0] == "rel":
        return f"{c[1]} is the {c[2]} of {c[3]}."
    if c[0] == "g":
        return f"{c[1]} is {'male' if c[2] == 'm' else 'female'}."
    return f"{c[1]} has no children."


TREE_SHAPE = {"T1": (3, 3), "T2": (3, 2), "T3": (3, 2), "T4": (3, 3)}


def tree_puzzle(kind, names, rng):
    k = tpl(kind)
    G = k.worlds()[0]
    slots = sorted(k.g)
    R = {(a, b): (k.rel(a, b, G, False) if a != b else None) for a in slots for b in slots}
    truth = dict(zip(names, rng.sample(slots, len(slots))))
    inv = {v: n for n, v in truth.items()}
    pool = [("rel", inv[a], R[(a, b)], inv[b]) for a in slots for b in slots if a != b and R[(a, b)]]
    pool += [("g", n, G[truth[n]]) for n in names]
    rng.shuffle(pool)
    clues = []
    for c in pool:
        clues.append(c)
        if len(solutions(slots, R, G, k, names, clues)) == 1:
            break
    for c in list(clues):  # prune redundant clues
        rest = [x for x in clues if x is not c]
        if len(solutions(slots, R, G, k, names, rest)) == 1:
            clues = rest
    assert len(solutions(slots, R, G, k, names, clues)) == 1
    return k, G, truth, clues


def tree_intro(names, kind, clues):
    gens, couples = TREE_SHAPE[kind]
    return (f"{len(names)} people — {', '.join(names[:-1])} and {names[-1]} — make up one family of {gens} generations with {couples} "
            f"married couples; both parents of every child are among them.\n\n" + "\n".join(f"- {clue_text(c)}" for c in clues))


def tree_question(k, G, truth, clues, rng, avoid):
    names = list(truth)
    pairs = [(x, y) for x in names for y in names if x != y and (x, y) not in avoid]
    rng.shuffle(pairs)
    given = {(c[1], c[3]) for c in clues if c[0] == "rel"} | {(c[3], c[1]) for c in clues if c[0] == "rel"}
    for x, y in pairs:
        if (x, y) in given:
            continue
        key = k.rel(truth[x], truth[y], G, True)
        if key and key.replace("paternal ", "").replace("maternal ", "") in INTERESTING | SIMPLE:
            return x, y, key
    return None


def tree_items():
    NS = [list("ABCDEFGHI"), list("PQRSTUVWX"), list("JKLMNOPQR"), list("DEFGHIJKL"), list("KLMNOPQRS"), list("RSTUVWXYZ")]

    def standalone(band, level, kind, tag, i, prefer_interesting=False):
        rng = random.Random(f"QRG-BLD-T{tag}{i}")
        for att in range(40):
            names = NS[(i + att) % len(NS)][: len(tpl(kind).g)]
            k, G, truth, clues = tree_puzzle(kind, names, rng)
            r = tree_question(k, G, truth, clues, rng, set())
            if not r:
                continue
            x, y, key = r
            if prefer_interesting and key.replace("paternal ", "").replace("maternal ", "") not in INTERESTING:
                continue
            stem = tree_intro(names, kind, clues) + "\n\n" + ask(x, y)
            cands = rel_opts(key)
            if X.echo(TREE, stem, [cap(key)] + [w for w, _ in cands[:3]]):
                continue
            qid = X.mcq(TREE, band, level, stem, cap(key), cands,
                  ["Trying every way of placing the names in the family leaves exactly one arrangement.",
                   "Members: " + ", ".join(f"{n} ({'M' if G[truth[n]] == 'm' else 'F'})" for n in names) + ".",
                   f"{x} → {y}: {key}."],
                  "Fix couples and generations first, then read the relation", "Paternal vs maternal depends on which parent links the two.",
                  rule=f"tree-{kind}")
            X.ix.add([qid], "family_tree", family_record(k, {n: truth[n] for n in names}, [clue_text(c) for c in clues], x, y, G),
                     unit=qid)
            return
        raise RuntimeError(tag)

    for i in range(4):
        standalone(1, "L1", "T2", "a", i)
    for i in range(4):
        standalone(1, "L2", "T2", "b", i, True)
    for i in range(4):
        standalone(1, "L2", "T3", "c", i)
    for i in range(4):
        standalone(1, "L2", "T3", "d", i, True)
    for i in range(4):
        standalone(2, "L2", "T3", "e", i, True)
    for i in range(4):
        standalone(2, "L3", "T1", "f", i)
    for i in range(4):
        standalone(2, "L3", "T4", "g", i, True)
    for i in range(4):
        standalone(2, "L3", "T1", "h", i, True)
    for si, kind in enumerate(["T1", "T4"]):  # band 3: one tree, four questions
        rng = random.Random(f"QRG-BLD-TS{si}")
        names = list("JKLMNOPQR") if si == 0 else list("ABCDEFGHI")
        for att in range(40):
            k, G, truth, clues = tree_puzzle(kind, names, rng)
            qs, avoid = [], set()
            for _ in range(4):
                r = tree_question(k, G, truth, clues, rng, avoid)
                if not r:
                    break
                avoid.add((r[0], r[1]))
                avoid.add((r[1], r[0]))
                qs.append(r)
            head = tree_intro(names, kind, clues)
            if len(qs) == 4 and len({q[2] for q in qs}) >= 3 and not any(
                    X.echo(TREE, head + "\n\n" + ask(x, y), [cap(key)] + [w for w, _ in rel_opts(key)[:3]]) for x, y, key in qs):
                break
        else:
            raise RuntimeError("tree set")
        for x, y, key in qs:
            qid = X.mcq(TREE, 3, "L4", head + "\n\n" + ask(x, y), cap(key), rel_opts(key),
                  ["Trying every way of placing the names in the family leaves exactly one arrangement.",
                   "Members: " + ", ".join(f"{n} ({'M' if G[truth[n]] == 'm' else 'F'})" for n in names) + ".", f"{x} → {y}: {key}."],
                  "Anchor on unique roles (the only grandparents, the only in-law) first", "Cousins share grandparents, not parents.",
                  group=f"QRGBLD-TREE-{si + 1:02d}")
            X.ix.add([qid], "family_tree", family_record(k, {n: truth[n] for n in names}, [clue_text(c) for c in clues], x, y, G),
                     unit=qid)


coded_items()
direct_items()
tree_items()
amb_items()
X.finish()
