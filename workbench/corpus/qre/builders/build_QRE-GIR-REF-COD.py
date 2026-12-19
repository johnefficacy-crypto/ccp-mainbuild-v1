"""QRE-GIR-REF-COD builder (QR-REF-1): Coding-decoding — 6 microtopics × 40 (16 · 16 · 8).

All items are generated here from original word pools and fresh code tables; every key is computed by
the rule the stem states (or forces through its examples) and every distractor is the code produced by
one named wrong reading (shift off by one, order not reversed, condition ignored, ...).
* letter-to-symbol / digit tables are deduced from two examples chosen so that only one reading order
  (left-to-right or reversed) is consistent; jumbled-order examples and message coding are solved by an
  exhaustive search over all one-to-one assignments, so "definitely" and "either ... or" keys are exact;
* word formation counts letters (with multiplicity) against the base word.
Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import random, string  # noqa: E402
from collections import Counter  # noqa: E402
from qrref_common import nth, GirBatch, code_record  # noqa: E402

X = GirBatch("COD")
CND = "reas-conditional-coding-with-rules-0b7eaac9"
SHF = "reas-letter-shifting-and-alphabet-position-e476a433"
SYM = "reas-letter-to-symbol-coding-35896380"
NUM = "reas-number-and-digit-coding-722eaafb"
WFM = "reas-word-formation-from-given-letters-3a6e82a0"
MSG = "reas-word-substitution-message-coding-fe3dbcfc"

A = string.ascii_uppercase
VOW = set("AEIOU")
pos = lambda c: A.index(c) + 1
sh = lambda c, k: A[(A.index(c) + k) % 26]

WORDS = """LAMP ROPE MINT DUSK FERN GLOW HARP JOLT KILN LOFT MOTH NEST OPAL PLUM QUIT RUST SILK TUSK VEIL WISP YARN ZINC
BOLT CLAY DRUM FROG GRIT HUSK IRON JUMP BRICK CHALK DRIFT FLINT GRAPE HOIST JUDGE LEMON MANGO NOBLE OCEAN PRISM
QUILT RIVER STONE TIGER UNCLE VAPOR WHEAT YACHT ZEBRA BASKET CANDLE DONKEY FOREST GARDEN HAMMER ISLAND JACKET
KETTLE LADDER MARBLE NAPKIN ORCHID PEPPER RABBIT SADDLE TEMPLE VELVET WALNUT CAMEL TOWEL PLANET SPIDER BUCKET
COBALT FABRIC GUITAR HELMET MUFFIN PARROT ROCKET SUMMIT TUNNEL WINTER""".split()
DISTINCT = [w for w in WORDS if len(set(w)) == len(w)]

SHORT = """ABLE ACRE AIDE ARCH AUNT BAIT BAND BARN BATH BEAM BEAR BIRD BITE BOAT BOLD BONE BORN BRAN CALM CAMP CANE CAPE
CARE CART CASE CAST CHAIN CHAIR CHANT CHARM CHART CHEST CHIEF CLAN CLIP COAL COAT CODE COIN COLD CONE CORE CORN COST
CRANE CRATE CROP CROW CURE DARE DART DATE DEAN DEBT DENT DIAL DIET DINE DIRT DISH DOME DOSE DOVE DRAIN DREAM DRIP DROP
DUNE DUST EARN EAST EDIT EMIT EPIC EXAM FACE FACT FADE FAIL FAIR FAME FARM FAST FATE FEAT FILE FILM FINE FIRE FIRM FIST
FLAT FOAM FONT FORM FORT FUEL GAIN GATE GEAR GIFT GOAT GOLD GRAB GRIN GRIP HAIL HAIR HALT HAND HARM HEAP HEAT HERB HERO
HIDE HINT HIRE HOPE HORN HOST HOUR HUNT IDEA INCH ITEM LACE LAKE LAMB LAND LANE LATE LEAN LIAR LIME LINE LION LIST LOAD
LOAN LORD LOUD MAIL MAIN MALT MANE MATE MEAL MEAT MELT MEND MILE MILD MIND MINE MIST MOAT MODE MOLE MOST NAME NEAT NOTE
OATH OPEN ORAL OVEN PACE PAID PAIL PAIN PAIR PALE PALM PART PAST PATH PEAK PEAR PIER PILE PINE PINT PLAN PLOT POEM POET
POLE POND PORT POST PRAY RACE RAIL RAIN RATE READ REIN RENT REST RICE RIDE RING RIOT RISE ROAD ROAM ROBE ROLE ROSE SAIL
SALE SALT SAND SCAR SEAL SEAT SHOE SHOP SIGN SING SITE SLOT SNAP SOAP SOAR SOLE SONG SORT SPIN SPOT STAR STEM STIR STOP
TAIL TALE TAME TAPE TEAM TEAR TEND TENT TERM TIDE TILE TIME TIRE TOAD TONE TORN TOUR TRAP TRIM TRIO TUNE TURN UNIT VAIN
VASE VEST VINE VOTE WADE WAGE WAIT WARD WARM WIDE WIRE WISE WORD YEAR ZONE ACTOR ALERT ALIEN ALTER ANGER APRON ARISE
BAKER BARON BASIN BEGIN BREAD CABIN CANOE CEDAR CLAIM CLOAK CORAL CREAM CREST CRIME CROWN DANCE DELTA DINER EARTH ENTER
EVENT FAINT FEAST FIELD FINAL FLAME FLOAT FRAME FRONT GIANT GLARE GRAIN GRAND GRATE GUARD GUEST HEART HONEY HORSE HOTEL
INLET INPUT LATER LEARN LIMIT LINER LUNAR MANOR MEDAL MELON METAL MINOR MODEL MOTEL MOUNT NORTH OLIVE ORBIT ORDER OTTER
PAINT PANEL PASTE PATIO PETAL PILOT PLAIN PLANE PLANT PLATE POINT POLAR PRIDE PRIME PRINT PROUD RADIO RAISE RANCH RATIO
REACT REALM RIDER RIVAL ROAST ROUTE ROYAL SAINT SALAD SATIN SCALE SCORE SCOUT SHADE SHARE SHINE SHORE SHORT SIREN SLATE
SMART SNARE SOLAR SPARE SPARK SPICE SPINE SPORT STAIN STAIR STARE START STEAM STONE STORE STORM STORY STOVE STRAP TABLE
TASTE TEACH TENOR THORN TIGER TIMER TOAST TOTAL TOWER TRACE TRADE TRAIN TREAT TRIAL TRIBE UNION UNITE URBAN VOTER WATER
CARROT PARENT PATROL MENTOR CENTRAL""".split()
BASES = """CONVERSATION TRANSPORTED MANUFACTURE DEMOCRATIC PARLIAMENT LABORATORY HOSPITALITY CHAMPIONSHIP GENERATION
INSTRUMENTAL PHOTOGRAPHIC COMPLAINTS DESTRUCTION REPUBLICAN INFORMATION PERSONALITY CALCULATOR TEMPERATURE CELEBRATION
ARCHITECTURE DICTIONARY UNIVERSITY EXPLORATION MONASTERY DOCUMENTARY HANDWRITING CONSTELLATION""".split()


def mcq(M, band, level, stem, key, cands, steps, formula, trap, rule, **kw):
    return X.mcq(M, band, level, stem, key, cands, steps, formula, trap, rule=rule, **kw)


# ═══════════════════════ letter shifting and alphabet position ═══════════════════════
def e_const(w, k):
    return "".join(sh(c, k) for c in w)


def e_pos(w, b=1, s=1):
    return "".join(sh(c, b + i * s) for i, c in enumerate(w))


def e_alt(w, k):
    return "".join(sh(c, k if i % 2 == 0 else -k) for i, c in enumerate(w))


def e_opp(w):
    return "".join(A[25 - A.index(c)] for c in w)


def e_half(w, k):
    h = len(w) // 2
    return e_const(w[:h][::-1] + w[h:][::-1], k)


def sgn(k):
    return f"+{k}" if k >= 0 else f"−{-k}"


def trace(w, code):
    return ", ".join(f"{a}({pos(a)})→{b}({pos(b)})" for a, b in zip(w, code))


def shift_items():
    rng = random.Random("QRG-COD-SHF")
    used = set()

    def pair(n_min=4, same_len=False):
        for _ in range(500):
            e, t = rng.sample(WORDS, 2)
            if len(e) >= n_min and len(t) >= n_min and (not same_len or len(e) == len(t)) and t not in used:
                used.add(t)
                return e, t
        raise RuntimeError("pair")

    def emit(band, level, rule, e, t, enc, wrong, how, formula, trap, decode=False):
        ce, ct = enc(e), enc(t)
        if decode:
            stem = (f"A code turns {e} into {ce}. Under the same rule, which word has been coded as {ct}?")
            key = t
            cands = [(w_, err) for w_, err in wrong(t, decode=True)]
        else:
            stem = f"A code turns {e} into {ce}. Under the same rule, what does {t} turn into?"
            key = ct
            cands = wrong(t)
        steps = [f"Compare {e} with {ce} letter by letter: {trace(e, ce)}.", how,
                 (f"Undo the rule on {ct}: the word is {t}." if decode else f"Apply it to {t}: {trace(t, ct)} → {ct}.")]
        mcq(SHF, band, level, stem, key, cands, steps, formula, trap, rule)

    # band 1
    for i in range(4):
        k = [1, 2, -1, 3][i]
        e, t = pair()
        emit(1, "L1", "shift-const", e, t, lambda w: e_const(w, k),
             lambda w: [(e_const(w, k + 1), "shift taken one too far"), (e_const(w, -k), "shifted in the opposite direction"),
                        (e_const(w, k - 1) if k != 1 else e_const(w, 2), "shift taken one short"), (e_const(w[::-1], k), "reversed the word as well")],
             f"Every letter moves {sgn(k)} places.", f"Code letter = letter {sgn(k)} (Z wraps to A)", "Count the shift on every letter, not just the first one.")
    for i in range(4):
        e, t = pair()
        emit(1, "L1", "shift-opposite", e, t, e_opp,
             lambda w: [(e_const(w, 1), "used a +1 shift instead of the opposite letter"), (e_opp(w)[::-1], "wrote the opposite letters in reverse order"),
                        ("".join(A[26 - A.index(c) - 2] for c in w), "used 25 − position instead of 27 − position"), (e_const(w, -1), "used a −1 shift")],
             "Each letter is replaced by its opposite letter (A↔Z, B↔Y, ...).", "Opposite letter: position p ↔ 27 − p",
             "Opposite-letter pairs add up to 27 (e.g. M = 13 ↔ N = 14).")
    for i in range(4):
        e, t = pair()
        emit(1, "L2", "shift-position", e, t, e_pos,
             lambda w: [(e_const(w, 1), "used +1 for every letter"), (e_pos(w, 0), "started the increase at 0"),
                        (e_pos(w[::-1]), "reversed the word first"), (e_pos(w, 1, 2), "increased the shift by 2 each time")],
             "The first letter moves +1, the second +2, the third +3, and so on.", "k-th letter moves +k places",
             "The shift grows with the position of the letter.")
    for i in range(4):  # alphabet position
        m, k = rng.randint(6, 14), rng.randint(4, 9)
        dirn = ["right", "left"][i % 2]
        idx = m + k if dirn == "right" else m - k
        if idx < 1:
            idx, dirn = m + k, "right"
        wr = [(A[idx - 2] if dirn == "right" else A[idx], "counted the starting letter as the first step"),
              (A[m - k - 1] if dirn == "right" and m - k >= 1 else A[(m + k - 1) % 26], "counted in the wrong direction"),
              (A[26 - idx], "counted the position from the other end"), (A[idx % 26], "one step too far")]
        mcq(SHF, 1, "L2", f"In the English alphabet, which letter is {nth(k)} to the {dirn} of the {nth(m)} letter from the left end?",
            A[idx - 1], wr, [f"The {nth(m)} letter from the left is {A[m - 1]}.",
                             f"Moving {k} places to the {dirn} gives position {m} {'+' if dirn == 'right' else '−'} {k} = {idx}.",
                             f"Position {idx} is {A[idx - 1]}."],
            "Position after moving = start ± steps", "Do not count the starting letter as one of the steps.", "alpha-position")
    # band 2
    for i in range(4):
        k = [2, 3, 1, 4][i]
        e, t = pair()
        emit(2, "L2", "shift-alternate", e, t, lambda w: e_alt(w, k),
             lambda w: [(e_const(w, k), "used the same shift on every letter"), (e_alt(w, -k), "started with the backward shift"),
                        (e_alt(w, k + 1), "used a shift one too large"), (e_alt(w[::-1], k), "reversed the word first")],
             f"Letters in odd places move {sgn(k)}, letters in even places move {sgn(-k)}.", "Alternate shifts: +k, −k, +k, ...",
             "Check the second letter too: the shift changes direction.")
    for i in range(4):
        k = [2, -2, 1, -3][i]
        e, t = pair()
        emit(2, "L2", "shift-decode", e, t, lambda w: e_const(w, k),
             lambda w, decode=True: [(e_const(e_const(w, k), k), "applied the shift again instead of undoing it"),
                                     (e_const(w, 1 if k != 1 else 2), "undid a shift of the wrong size"),
                                     (e_const(w, -1 if k != -1 else -2), "undid a shift of the wrong size"),
                                     (w[::-1], "read the code word backwards")],
             f"Every letter moves {sgn(k)} places, so decoding moves every letter {sgn(-k)}.", "Decode: letter = code letter − shift",
             "Decoding runs the shift backwards.", decode=True)
    for i in range(4):
        k = [1, 2, -1, 2][i]
        e, t = pair()
        emit(2, "L3", "reverse-shift", e, t, lambda w: e_const(w[::-1], k),
             lambda w: [(e_const(w, k), "did not reverse the word"), (e_const(w[::-1], -k), "shifted the wrong way"),
                        (w[::-1], "reversed but did not shift"), (e_const(w[::-1], k + 1), "shift one too far")],
             f"The word is written backwards, then every letter moves {sgn(k)}.", "Code = shift(reverse(word))",
             "Two operations: check the order of the letters as well as the shift.")
    for i in range(4):  # reverse-alphabet position
        m, k = rng.randint(5, 12), rng.randint(3, 7)
        R = A[::-1]
        dirn = ["left", "right"][i % 2]
        idx_r = 27 - m  # m-th from the right of R, counted from the left of R
        idx = idx_r - k if dirn == "left" else idx_r + k
        key = R[idx - 1]
        wr = [(A[idx - 1], "used the normal alphabet"), (R[idx - 2] if dirn == "right" else R[idx], "one step short"),
              (R[(idx_r + k - 1) % 26] if dirn == "left" else R[idx_r - k - 1], "moved in the wrong direction"),
              (R[m - 1 + (k if dirn == "right" else -k)], "took the m-th letter from the left instead of the right")]
        mcq(SHF, 2, "L3", f"The English alphabet is written in reverse order (Z first, A last). In this new order, which letter is {nth(k)} to "
            f"the {dirn} of the {nth(m)} letter from the right end?", key, wr,
            [f"In reverse order the {nth(m)} letter from the right is the {nth(27 - m)} from the left, i.e. {R[idx_r - 1]}.",
             f"Moving {k} to the {dirn}: position {idx_r} {'−' if dirn == 'left' else '+'} {k} = {idx} from the left of the reversed order.",
             f"The {nth(idx)} letter of Z…A is {key}."], "Convert 'from the right' into 'from the left' (27 − m) before moving",
            "In the reversed order, 'right end' is the letter A side.", "alpha-reverse-position")
    # band 3
    for i in range(4):
        k = [1, 2, -1, 3][i]
        for _ in range(100):
            e, t = pair()
            if len(e) % 2 == 0 and len(t) % 2 == 0:
                break
        emit(3, "L3", "half-reverse-shift", e, t, lambda w: e_half(w, k),
             lambda w: [(e_const(w[::-1], k), "reversed the whole word instead of each half"),
                         (e_const(w, k), "did not reverse the halves"), (e_half(w, -k), "shifted the wrong way"),
                         (e_half(w, k + 1), "shift one too far")],
             f"The word is split into two halves, each half is written backwards, then every letter moves {sgn(k)}.",
             "Code = shift(reverse(first half) + reverse(second half))", "Reverse each half separately; the halves keep their places.")
    for i in range(4):
        e, t = pair()
        emit(3, "L3", "reverse-position-shift", e, t, lambda w: e_pos(w[::-1]),
             lambda w: [(e_pos(w), "did not reverse the word first"), (e_pos(w)[::-1], "shifted first, then reversed"),
                        (e_const(w[::-1], 1), "used +1 for every letter"), (e_pos(w[::-1], 0), "started the increase at 0")],
             "The word is written backwards; then the first letter moves +1, the second +2, and so on.",
             "Code = position-shift(reverse(word))", "Order of operations matters: shift-then-reverse gives a different code.")


# ═══════════════════════ letter-to-symbol coding ═══════════════════════
SYMS = list("@#$%&*+=?!<>^~") + list("23456789")


def reading_ok(pairs, rev):
    m, inv = {}, {}
    for w, code in pairs:
        c = code[::-1] if rev else code
        for a, b in zip(w, c):
            if m.setdefault(a, b) != b or inv.setdefault(b, a) != a:
                return None
    return m


def sym_examples(rng, rev, need, k=2):
    """Two example words (distinct letters) whose codes are consistent only in the stated reading order;
    target t uses letters from both examples."""
    for _ in range(4000):
        ex = rng.sample(DISTINCT, k)
        if any(len(w) > 6 for w in ex):
            continue
        letters = sorted(set("".join(ex)))
        if len(letters) > len(SYMS):
            continue
        mp = dict(zip(letters, rng.sample(SYMS, len(letters))))
        code = lambda w: "".join(mp[c] for c in w)
        pairs = [(w, code(w)[::-1] if rev else code(w)) for w in ex]
        if reading_ok(pairs, not rev) is not None or reading_ok(pairs, rev) is None:
            continue
        cand = [w for w in SHORT + DISTINCT if set(w) <= set(letters) and w not in ex and len(set(w)) == len(w)
                and all(set(w) & set(e) for e in ex) and len(w) >= 4]
        cand = [w for w in cand if w not in need]
        if cand:
            t = rng.choice(cand)
            need.add(t)
            return ex, pairs, mp, t
    raise RuntimeError("sym examples")


def sym_items():
    rng = random.Random("QRG-COD-SYM")
    used = set()

    def direct(band, level, rev, decode, rule):
        ex, pairs, mp, t = sym_examples(rng, rev, used)
        code = "".join(mp[c] for c in t)
        shown = code[::-1] if rev else code
        intro = " and ".join(f"{w} is written as {c}" for w, c in pairs)
        how = ("Reading each code from right to left matches the letters in order; left to right gives one letter two symbols."
               if rev else "Reading each code from left to right matches the letters in order; reading it backwards gives one letter two symbols.")
        table = ", ".join(f"{a} = {mp[a]}" for a in sorted(set(t)))
        if decode:
            others = [w for w in SHORT + DISTINCT if len(w) == len(t) and set(w) <= set(mp) and w != t and len(set(w)) == len(w)]
            rng.shuffle(others)
            wr = [(t[::-1], "read the code in the wrong direction")]
            for w in others:
                diff = sum(a != b for a, b in zip(w, t))
                wr.append((w, f"{diff} symbol(s) decoded with the wrong letter"))
            wr.append((t[1] + t[0] + t[2:], "first two symbols swapped"))
            mcq(SYM, band, level, f"In a code language, {intro}. Which word is written as {shown}?", t, wr,
                [how, f"Symbols used: {table}.", f"{shown} therefore decodes to {t}."],
                "Fix the reading direction from the shared letters, then decode symbol by symbol",
                "Check the reading direction with a letter that occurs in both examples.", rule)
        else:
            wr = [(code[::-1] if not rev else code, "used the wrong reading direction"),
                  (code[1] + code[0] + code[2:] if not rev else (code[1] + code[0] + code[2:])[::-1], "swapped the codes of the first two letters"),
                  ((code[:-1] + rng.choice([s for s in SYMS if s not in code])) if not rev else
                   (code[:-1] + rng.choice([s for s in SYMS if s not in code]))[::-1], "last letter given a symbol not in the table"),
                  (code[:2][::-1] + code[2:], "first two symbols swapped")]
            mcq(SYM, band, level, f"In a code language, {intro}. How is {t} written in that language?", shown, wr,
                [how, f"Symbols needed: {table}.", f"{t} → {shown}."],
                "Fix the reading direction from the shared letters, then encode letter by letter",
                "Same letters, different order: test the direction before encoding.", rule)

    for _ in range(4):
        direct(1, "L1", False, False, "sym-direct")
    for _ in range(4):
        direct(1, "L1", False, True, "sym-direct-decode")
    for _ in range(4):
        direct(1, "L2", True, False, "sym-reverse")
    for _ in range(4):
        direct(1, "L2", True, True, "sym-reverse-decode")
    # band 2 / 3: jumbled codes -> exhaustive assignment
    for lv, n_ex, n_items, band, rule in [("L2", 3, 4, 2, "sym-jumbled-3"), ("L3", 3, 4, 2, "sym-jumbled-3b"),
                                         ("L3", 4, 4, 2, "sym-jumbled-4"), ("L3", 4, 4, 2, "sym-jumbled-decode"),
                                         ("L3", 4, 4, 3, "sym-jumbled-hard"), ("L3", 4, 4, 3, "sym-jumbled-either")]:
        for _ in range(n_items):
            jumbled_item(rng, band, lv, n_ex, rule, used)


def solve_assign(examples, extra_tokens=()):
    """examples: [(tokens, codes)] with a one-to-one token->code map, codes in jumbled order.
    Returns {token: set(possible codes)} over ALL consistent one-to-one assignments."""
    toks = sorted({t for ts, _ in examples for t in ts} | set(extra_tokens))
    codes = sorted({c for _, cs in examples for c in cs})
    cand = {}
    for t in toks:
        s = set(codes)
        for ts, cs in examples:
            s = (s & set(cs)) if t in ts else (s - set(cs))
        cand[t] = s
    poss = {t: set() for t in toks}
    order = sorted(toks, key=lambda t: len(cand[t]))
    found = [0]

    def ok(asg):
        for ts, cs in examples:
            if all(t in asg for t in ts) and sorted(asg[t] for t in ts) != sorted(cs):
                return False
        return True

    def rec(i, asg, usedc):
        if found[0] > 20000:
            return
        if i == len(order):
            found[0] += 1
            for t, c in asg.items():
                poss[t].add(c)
            return
        t = order[i]
        opts = cand[t] if cand[t] else {None}
        for c in sorted(opts, key=str):
            if c is not None and c in usedc:
                continue
            asg[t] = c
            if ok(asg):
                rec(i + 1, asg, usedc | ({c} if c else set()))
            del asg[t]

    rec(0, {}, set())
    return poss, cand


def lerr(c, s_, exs):
    ws = [cs for w, cs in exs if c in w]
    if all(s_ in cs for cs in ws):
        return f"{c} occurs with {s_} in every example, but {c} is fixed to another symbol"
    if any(s_ in cs for cs in ws):
        return f"{c} shares one example with {s_}, but another word containing {c} lacks {s_}"
    return f"no word containing {c} has the symbol {s_}"


def serr(L, x, exs):
    ws = [cs for w, cs in exs if L in w]
    if all(x in cs for cs in ws):
        return f"{x} occurs with {L} in every example, but it is fixed to another letter"
    if any(x in cs for cs in ws):
        return f"{x} is missing from one word that contains {L}"
    return f"{x} only occurs in words without {L}"


def jumbled_item(rng, band, lv, n_ex, rule, used):
    for _ in range(5000):
        ex = rng.sample([w for w in DISTINCT if len(w) <= 6], n_ex)
        letters = sorted(set("".join(ex)))
        if len(letters) > len(SYMS):
            continue
        mp = dict(zip(letters, rng.sample(SYMS, len(letters))))
        exs = [(list(w), rng.sample([mp[c] for c in w], len(w))) for w in ex]
        poss, cand = solve_assign(exs)
        det = [c for c in letters if len(poss[c]) == 1]
        two = [c for c in letters if len(poss[c]) == 2]
        if rule == "sym-jumbled-either":
            if not two:
                continue
            L = rng.choice(two)
            a, b = sorted(poss[L])
            key = f"Either {a} or {b}"
            others = [s for s in mp.values() if s not in poss[L]]
            wr = [(f"Either {a} or {others[0]}", f"{others[0]} cannot stand for {L}: it fails at least one example"),
                  (f"Either {b} or {others[1]}", f"{others[1]} cannot stand for {L}: it fails at least one example"), (f"Only {a}", "treated one of two possible symbols as certain"),
                  (f"Only {b}", "treated one of two possible symbols as certain")]
            q = f"Which symbol could stand for the letter {L}?"
            why = f"{L} can only be {a} or {b}: both assignments fit every example."
        else:
            if len(det) < 2:
                continue
            L = rng.choice(det)
            s_ = next(iter(poss[L]))
            pool = sorted(cand[L] - {s_}) + [x for x in mp.values() if x not in cand[L]]
            if rule == "sym-jumbled-decode":
                key = L
                lp = [c for c in letters if c != L]
                rng.shuffle(lp)
                lp.sort(key=lambda c: -sum(1 for w, cs in exs if c in w and s_ in cs))
                wr = [(c, lerr(c, s_, exs)) for c in lp]
                q = f"Which letter is coded as {s_}?"
            else:
                key = s_
                wr = [(x, serr(L, x, exs)) for x in pool]
                q = f"Which symbol stands for the letter {L}?"
            why = f"Only {s_} survives for {L}: it occurs in every example containing {L} and in none without it, after the fixed letters are removed."
        intro = "; ".join(f"{''.join(w)} is coded as {' '.join(c)}" for w, c in exs)
        stem = (f"In a code language each letter always has the same symbol, but the symbols of a word are written in a jumbled order. "
                f"{intro}. {q}")
        if X.echo(SYM, stem):
            continue
        steps = [f"Example symbols: " + "; ".join(f"{''.join(w)} → {{{', '.join(sorted(c))}}}" for w, c in exs) + ".",
                 "A letter's symbol must appear in every example that contains the letter and in no example that lacks it.",
                 why, "Checked by trying every one-to-one letter–symbol assignment consistent with the examples."]
        mcq(SYM, band, lv, stem, key, wr, steps, "Symbol of a letter = common symbols of its words − symbols of words without it",
            "Common letters share symbols; remove symbols already fixed for other letters before deciding.", rule)
        return
    raise RuntimeError(rule)


# ═══════════════════════ number and digit coding ═══════════════════════
def num_items():
    rng = random.Random("QRG-COD-NUM")
    ws = [w for w in WORDS if 3 <= len(w) <= 6]
    rng.shuffle(ws)
    it = iter(ws)

    def two():
        return next(it), next(it)

    S = lambda w: sum(pos(c) for c in w)
    RS = lambda w: sum(27 - pos(c) for c in w)
    for i in range(4):
        e, t = two()
        X.tita(NUM, 1, "L1", f"If {e} is coded as {S(e)}, what number is the code for {t}?", S(t),
               [f"{e}: " + " + ".join(str(pos(c)) for c in e) + f" = {S(e)} — the code is the sum of the alphabet positions.",
                f"{t}: " + " + ".join(str(pos(c)) for c in t) + f" = {S(t)}."],
               "Code = Σ positions (A = 1 … Z = 26)", "Add every letter, including repeated ones.", rule="num-sum")
    for i in range(4):
        e, t = two()
        c = lambda w: "".join(str(pos(x)) for x in w)
        mcq(NUM, 1, "L1", f"If {e} is written as {c(e)}, how is {t} written?", c(t),
            [("".join(str(pos(x)) for x in t[::-1]), "wrote the positions in reverse order"),
             ("".join(str(27 - pos(x)) for x in t), "used reverse-alphabet positions"),
             ("".join(str(pos(x) + 1) for x in t), "added 1 to each position"), (str(S(t)), "added the positions")],
            [f"{e} → " + " ".join(f"{x}={pos(x)}" for x in e) + " written side by side.", f"{t} → " + " ".join(f"{x}={pos(x)}" for x in t) + f" → {c(t)}."],
            "Code = positions written side by side", "Two-digit positions (J = 10 onwards) are written in full.", "num-concat")
    for i in range(4):
        e, t = two()
        X.tita(NUM, 1, "L2", f"If {e} is coded as {RS(e)}, what number is the code for {t}?", RS(t),
               [f"{e}: reverse positions (Z = 1 … A = 26) " + " + ".join(str(27 - pos(c)) for c in e) + f" = {RS(e)}.",
                f"{t}: " + " + ".join(str(27 - pos(c)) for c in t) + f" = {RS(t)}."],
               "Code = Σ (27 − position)", "Test the example with forward positions first; if it fails, try reverse positions.", rule="num-reverse-sum")
    for i in range(4):
        e, t = two()
        mcq(NUM, 1, "L2", f"If {e} is coded as {2 * S(e)}, what is the code for {t}?", 2 * S(t),
            [(S(t), "forgot to double the sum"), (2 * S(t) + 2, "arithmetic slip in one letter"), (2 * RS(t), "used reverse positions"),
             (S(t) + len(t), "added the number of letters instead of doubling")],
            [f"{e}: positions add to {S(e)}, and {S(e)} × 2 = {2 * S(e)}.", f"{t}: positions add to {S(t)}, so the code is {2 * S(t)}."],
            "Code = 2 × Σ positions", "Find the link between the sum and the code, not only the sum.", "num-double-sum")
    for i in range(4):
        e, t = two()
        f = lambda w: S(w) * len(w)
        mcq(NUM, 2, "L2", f"If {e} is coded as {f(e)}, what is the code for {t}?", f(t),
            [(S(t), "forgot to multiply by the number of letters"), (S(t) + len(t), "added the number of letters"),
             (RS(t) * len(t), "used reverse positions"), (f(t) + len(t), "one letter counted twice")],
            [f"{e}: sum of positions {S(e)}, {len(e)} letters, {S(e)} × {len(e)} = {f(e)}.", f"{t}: {S(t)} × {len(t)} = {f(t)}."],
            "Code = Σ positions × number of letters", "The multiplier is the word length, which changes from word to word.", "num-sum-times-length")
    for i in range(4):
        e, t = two()
        f = lambda w: pos(w[0]) * pos(w[-1])
        mcq(NUM, 2, "L2", f"If {e} is coded as {f(e)}, what is the code for {t}?", f(t),
            [(pos(t[0]) + pos(t[-1]), "added instead of multiplying"), ((27 - pos(t[0])) * (27 - pos(t[-1])), "used reverse positions"),
             (pos(t[0]) * pos(t[-2]), "used the second-last letter"), (S(t), "added all the letters")],
            [f"{e}: first letter {e[0]} = {pos(e[0])}, last letter {e[-1]} = {pos(e[-1])}, product {f(e)}.",
             f"{t}: {pos(t[0])} × {pos(t[-1])} = {f(t)}."],
            "Code = position(first) × position(last)", "Only the end letters are used; the middle letters are a distraction.", "num-ends-product")
    for i in range(4):
        e, t = two()
        f = lambda w: "".join(str(pos(x) + 1) for x in w[::-1])
        mcq(NUM, 2, "L3", f"If {e} is written as {f(e)}, how is {t} written?", f(t),
            [("".join(str(pos(x) + 1) for x in t), "did not reverse the order"), ("".join(str(pos(x)) for x in t[::-1]), "forgot to add 1"),
             ("".join(str(pos(x) - 1) for x in t[::-1]), "subtracted 1 instead of adding"), ("".join(str(pos(x) + 2) for x in t[::-1]), "added 2")],
            [f"{e} read backwards is {e[::-1]}; each position + 1: " + " ".join(f"{x}→{pos(x) + 1}" for x in e[::-1]) + f" → {f(e)}.",
             f"{t} backwards is {t[::-1]} → {f(t)}."],
            "Code = (position + 1) of each letter, word read backwards", "Two changes at once: order and value.", "num-reverse-plus-one")
    for i in range(4):
        digit_table(rng, 2, "L3", "num-digit-table", 2)
    for i in range(4):
        k = [2, 3, 4, 6][i]
        a, b = rng.sample(range(1000, 9999), 2)
        f = lambda v: "".join(str((int(d) + k) % 10) for d in str(v))[::-1]
        mcq(NUM, 3, "L3", f"In a code, {a} is written as {f(a)}. Using the same rule, how is {b} written?", f(b),
            [("".join(str((int(d) + k) % 10) for d in str(b)), "did not reverse the digits"),
             ("".join(str((int(d) + k - 1) % 10) for d in str(b))[::-1], f"added {k - 1} instead of {k}"),
             ("".join(str(int(d) + k) for d in str(b))[::-1], "did not drop the tens digit after 9"),
             (str(b)[::-1], "only reversed the digits")],
            [f"{a} → each digit + {k} (only the units digit kept) → " + "".join(str((int(d) + k) % 10) for d in str(a)) + f", then reversed → {f(a)}.",
             f"{b} → " + "".join(str((int(d) + k) % 10) for d in str(b)) + f" → reversed {f(b)}."],
            f"Code = reverse(each digit + {k}, mod 10)", "A digit pushed past 9 keeps only its units digit (8 + 3 → 1).", "num-digit-shift")
    for i in range(4):
        digit_table(rng, 3, "L3", "num-digit-table-3", 3)


def digit_table(rng, band, lv, rule, k):
    digs = list("0123456789")
    for _ in range(4000):
        ex = rng.sample([w for w in DISTINCT if len(w) <= 6], k)
        letters = sorted(set("".join(ex)))
        if len(letters) > 10:
            continue
        mp = dict(zip(letters, rng.sample(digs, len(letters))))
        code = lambda w: "".join(mp[c] for c in w)
        pairs = [(w, code(w)) for w in ex]
        if reading_ok(pairs, True) is not None:
            continue
        cand = [w for w in SHORT + DISTINCT if set(w) <= set(letters) and w not in ex and len(w) >= 4 and len(set(w)) == len(w)
                and sum(1 for e in ex if set(w) & set(e)) >= 2]
        if not cand:
            continue
        t = rng.choice(cand)
        ct = code(t)
        stem = f"In a code, {'; '.join(f'{w} is written as {c}' for w, c in pairs)}. How is {t} written in that code?"
        if X.echo(NUM, stem):
            continue
        mcq(NUM, band, lv, stem, ct,
            [(ct[::-1], "wrote the digits in reverse order"), (ct[1] + ct[0] + ct[2:], "swapped the first two digits"),
             (ct[:-1] + next(d for d in digs if d not in ct), "last letter given a digit not in the examples"),
             (ct[:-2] + ct[-1] + ct[-2], "swapped the last two digits")],
            [f"Each example is coded letter by letter, left to right (a letter shared by two examples keeps the same digit).",
             "Digits needed: " + ", ".join(f"{c} = {mp[c]}" for c in t) + ".", f"{t} → {ct}."],
            "Letter → fixed digit, same order", "Confirm the digit of a shared letter in both examples before using it.", rule)
        return
    raise RuntimeError(rule)


# ═══════════════════════ conditional coding ═══════════════════════
COND = {
    "VC": ("the first letter is a vowel and the last letter is a consonant", "the codes of the first and the last letters are interchanged",
           lambda w: w[0] in VOW and w[-1] not in VOW),
    "VV": ("both the first and the last letters are vowels", "both of them are coded as {s1}",
           lambda w: w[0] in VOW and w[-1] in VOW),
    "CV": ("the first letter is a consonant and the last letter is a vowel", "the first letter is coded as {s2}",
           lambda w: w[0] not in VOW and w[-1] in VOW),
    "CC": ("both the first and the last letters are consonants", "the codes of the second and the second-last letters are interchanged",
           lambda w: w[0] not in VOW and w[-1] not in VOW),
}


def c_apply(name, codes, s1, s2):
    c = list(codes)
    if name == "VC":
        c[0], c[-1] = c[-1], c[0]
    elif name == "VV":
        c[0] = c[-1] = s1
    elif name == "CV":
        c[0] = s2
    elif name == "CC":
        c[1], c[-2] = c[-2], c[1]
    return "".join(c)


def cnd_table(rng):
    vows = rng.sample(sorted(VOW), 3)
    cons = rng.sample([c for c in A if c not in VOW], 6)
    letters = sorted(vows + cons)
    codes = rng.sample(list("0123456789") + list("@#$%&*"), len(letters))
    return letters, dict(zip(letters, codes))


def cnd_group(rng, letters, want, conds, n=5):
    for _ in range(3000):
        g = "".join(rng.sample(letters, n))
        fired = [c for c in conds if COND[c][2](g)]
        if (want is None and not fired) or (fired and fired[0] == want):
            return g
    raise RuntimeError("group")


def cnd_text(letters, mp, conds, s1, s2):
    tab = "Letter: " + " ".join(letters) + "\nCode:   " + " ".join(mp[c] for c in letters)
    lines = [f"({['i', 'ii', 'iii', 'iv'][i]}) If {COND[c][0]}, {COND[c][1].format(s1=s1, s2=s2)}." for i, c in enumerate(conds)]
    return (f"Each letter group is coded with the table below, subject to the conditions that follow. If more than one condition "
            f"fits, only the first that fits is used; if none fits, every letter takes its table code.\n\n{tab}\n\nConditions:\n" + "\n".join(lines))


def cnd_question(rng, band, lv, letters, mp, conds, s1, s2, want, rule, group=None, stim=None):
    g = cnd_group(rng, letters, want, conds, rng.choice([5, 6]))
    plain = "".join(mp[c] for c in g)
    key = c_apply(want, plain, s1, s2) if want else plain
    wr = []
    if want:
        wr.append((plain, "ignored the condition"))
    for c in conds:  # only conditions the stem lists
        if c != want:
            v = c_apply(c, plain, s1, s2)
            wr.append((v, f"applied the condition for '{COND[c][0]}', which this group does not meet first"))
    if want in ("VC", "CC"):
        wr.append((c_apply("CC" if want == "VC" else "VC", plain, s1, s2), "interchanged the wrong pair of codes"))
    wr.append((plain[1] + plain[0] + plain[2:], "interchanged the first two codes instead"))
    wr.append((key[::-1], "wrote the codes in reverse order"))
    stem = (stim or cnd_text(letters, mp, conds, s1, s2)) + f"\n\nWhat is the code for the group {g}?"
    fired = [c for c in conds if COND[c][2](g)]
    steps = [f"Table codes for {g}: {' '.join(mp[c] for c in g)}.",
             f"First letter {g[0]} is a {'vowel' if g[0] in VOW else 'consonant'}; last letter {g[-1]} is a {'vowel' if g[-1] in VOW else 'consonant'}.",
             (f"Condition '{COND[want][0]}' is the first that fits, so {COND[want][1].format(s1=s1, s2=s2)}." if want else
              "No condition fits, so the table codes are used as they are."), f"Code: {key}."]
    if len(fired) > 1:
        steps.insert(2, "More than one condition fits; only the first listed one is applied.")
    mcq(CND, band, lv, stem, key, wr, steps, "Check the conditions in the order listed; apply only the first that fits",
        "Read the first and last letters carefully before choosing the condition.", rule, group=group)


def cnd_items():
    rng = random.Random("QRG-COD-CND")
    plan = [(1, "L1", ["VC"], ["VC", "VC", None, None], "cnd-one"), (1, "L1", ["CV"], ["CV", None, "CV", None], "cnd-one-b"),
            (1, "L2", ["VC", "VV"], ["VV", "VC", "VV", None], "cnd-two"), (1, "L2", ["CC", "CV"], ["CC", "CV", None, "CC"], "cnd-two-b"),
            (2, "L2", ["VC", "VV", "CC"], ["CC", "VV", "VC", "CC"], "cnd-three"), (2, "L2", ["CV", "VC", "CC"], ["VC", "CV", "CC", "CV"], "cnd-three-b"),
            (2, "L3", ["VV", "CC", "CV"], ["CV", "CC", "VV", "CC"], "cnd-three-c"), (2, "L3", ["VC", "CV", "VV"], ["VV", "CV", "VC", None], "cnd-three-d")]
    for band, lv, conds, wants, rule in plan:
        for w in wants:
            letters, mp = cnd_table(rng)
            s1, s2 = rng.sample([s for s in "©£¥§" if s not in mp.values()], 2)
            cnd_question(rng, band, lv, letters, mp, conds, s1, s2, w, rule)
    for si, (conds, wants) in enumerate([(["VC", "VV", "CC", "CV"], ["CC", "VV", "CV", "VC"]), (["CC", "CV", "VC", "VV"], ["VC", "CC", "VV", "CV"])]):
        letters, mp = cnd_table(rng)
        s1, s2 = rng.sample([s for s in "©£¥§" if s not in mp.values()], 2)
        stim = cnd_text(letters, mp, conds, s1, s2)
        for w in wants:
            cnd_question(rng, 3, "L4", letters, mp, conds, s1, s2, w, None, group=f"QRGCOD-CND-{si + 1:02d}", stim=stim)


# ═══════════════════════ word formation ═══════════════════════
def fits(w, base):
    b = Counter(base)
    return all(b[c] >= n for c, n in Counter(w).items())


def short_of(w, base):
    b = Counter(base)
    miss = [(c, n - b[c]) for c, n in Counter(w).items() if b[c] < n]
    c, k = miss[0]
    return (f"needs {c}, which is not in {base}" if b[c] == 0 else f"needs {c} {Counter(w)[c]} times, but {base} has it only {b[c]} time(s)")


def wfm_items():
    rng = random.Random("QRG-COD-WFM")
    bases = list(BASES)
    rng.shuffle(bases)
    bi = [0]
    usedq = set()

    def nb():
        b = bases[bi[0] % len(bases)]
        bi[0] += 1
        return b

    def pick(base, ok, n, repeat=False, minlen=4):
        pool = [w for w in SHORT if len(w) >= minlen and (w not in usedq or (repeat and not ok)) and w not in base and fits(w, base) == ok]
        rng.shuffle(pool)
        if not ok and repeat:  # every letter present, one needed too often: at least one such trap, listed first
            traps = [w for w in pool if set(w) <= set(base)]
            if not traps:
                return []
            pool = traps[:1] + [w for w in pool if w != traps[0]] if n > 1 else traps
        return pool[:n]

    def one(band, lv, want_can, repeat, rule, minlen=4):
        for _ in range(200):
            base = nb()
            k = pick(base, want_can, 1, repeat=repeat and not want_can, minlen=minlen)
            o = pick(base, not want_can, 3, repeat=repeat and want_can, minlen=minlen)
            if k and len(o) == 3:
                break
        else:
            raise RuntimeError(rule)
        key = k[0]
        usedq.update(k + o)
        if want_can:
            stem = f"Which of the following words can be made from the letters of {base}, using each letter only as often as it appears there?"
            wr = [(w, "it " + short_of(w, base)) for w in o]
            steps = [f"Letters of {base}: " + ", ".join(f"{c}×{n}" if n > 1 else c for c, n in sorted(Counter(base).items())) + "."] + \
                    [f"{w}: {short_of(w, base)}." for w in o] + [f"{key}: every letter is available often enough."]
        else:
            stem = f"Which of the following words cannot be made from the letters of {base}, using each letter only as often as it appears there?"
            wr = [(w, "every letter of this word is available, so it can be made") for w in o]
            steps = [f"Letters of {base}: " + ", ".join(f"{c}×{n}" if n > 1 else c for c, n in sorted(Counter(base).items())) + "."] + \
                    [f"{w}: all letters available." for w in o] + [f"{key}: it {short_of(key, base)}."]
        mcq(WFM, band, lv, stem, key, wr, steps, "A word can be made only if each of its letters occurs in the base word at least as often",
            "Check repeated letters: one copy in the base word cannot be used twice.", rule)

    def count_q(band, lv, rule, repeat):
        for _ in range(200):
            base = nb()
            n_ok = rng.randint(1, 4)
            ok = pick(base, True, n_ok)
            bad = pick(base, False, 5 - n_ok, repeat=repeat)
            if len(ok) == n_ok and len(bad) == 5 - n_ok:
                break
        else:
            raise RuntimeError(rule)
        ws = ok + bad
        rng.shuffle(ws)
        usedq.update(ws)
        traps = [w for w in bad if set(w) <= set(base)]
        wr = [(n_ok + len(traps), "counted words whose letters are present but needed more than once")] if traps else []
        wr += [(n_ok + 1, "counted one word that cannot be made"), (n_ok - 1 if n_ok > 1 else n_ok + 2, "missed a word that can be made"),
               (5 - n_ok, "counted the words that cannot be made"), (0 if n_ok else 1, "assumed none can be made")]
        mcq(WFM, band, lv, f"How many of the words {', '.join(ws)} can be made from the letters of {base}, using each letter only as often as it appears there?",
            n_ok, wr, [f"{w}: " + ("can be made." if fits(w, base) else f"cannot — it {short_of(w, base)}.") for w in ws] + [f"Count = {n_ok}."],
            "Count the words that pass the letter-count test", "Check each word separately; letters are not shared between the words.", rule)

    for _ in range(4):
        one(1, "L1", False, False, "wf-cannot")
    for _ in range(4):
        one(1, "L1", False, False, "wf-cannot-b")
    for _ in range(4):
        one(1, "L2", True, False, "wf-can")
    for _ in range(4):
        one(1, "L2", False, True, "wf-cannot-repeat")
    for _ in range(4):
        count_q(2, "L2", "wf-count", False)
    for _ in range(4):
        one(2, "L3", True, True, "wf-can-repeat", minlen=5)
    for _ in range(4):
        count_q(2, "L3", "wf-count-repeat", True)
    for _ in range(4):
        one(2, "L3", False, True, "wf-cannot-repeat-long", minlen=5)
    for i in range(8):  # band 3: pairs that together fit
        for _ in range(400):
            base = nb()
            pool = [w for w in SHORT if fits(w, base) and w not in usedq and len(w) >= 4]
            if len(pool) < 6:
                continue
            rng.shuffle(pool)
            pairs = [(a, b) for j, a in enumerate(pool[:10]) for b in pool[j + 1:10]]
            good = [p for p in pairs if fits(p[0] + p[1], base)]
            bad = [p for p in pairs if not fits(p[0] + p[1], base)]
            if good and len(bad) >= 3:
                key = good[0]
                bd = bad[:3]
                break
        else:
            raise RuntimeError("pairs")
        usedq.update(key + tuple(w for p in bd for w in p))
        f = lambda p: f"{p[0]} and {p[1]}"
        wr = [(f(p), "each word can be made alone, but together they " + short_of(p[0] + p[1], base).replace("needs", "need")) for p in bd]
        mcq(WFM, 3, "L3", f"Which pair of words can both be made at the same time from the letters of {base}, using each letter only as often "
            f"as it appears there (a letter used by one word is not available to the other)?", f(key), wr,
            [f"Letters of {base}: " + ", ".join(f"{c}×{n}" if n > 1 else c for c, n in sorted(Counter(base).items())) + "."] +
            [f"{f(p)}: together they {short_of(p[0] + p[1], base).replace('needs', 'need')}." for p in bd] +
            [f"{f(key)}: the combined letters fit."], "Add the letter counts of both words, then compare with the base word",
            "Each word alone fitting does not mean the pair fits.", "wf-pair")


# ═══════════════════════ word-substitution message coding ═══════════════════════
VOCAB = """sky blue rain falls birds sing early morning cold wind blows river flows fast green leaves grow tall trees stand quiet
night moon shines bright stars glow sweet mango ripe fresh bread hot tea milk boils small boat sails calm lake old clock ticks
slowly""".split()
CODES = [a + b for a in "bdfgklmnprstvz" for b in "aeiou"]


def msg_world(rng, n_sent, sizes=(3, 4)):
    for _ in range(20000):
        words = rng.sample(VOCAB, 9)
        sents = []
        for _ in range(n_sent):
            k = rng.choice(sizes)
            sents.append(rng.sample(words, k))
        toks = sorted({t for s in sents for t in s})
        mp = dict(zip(toks, rng.sample(CODES, len(toks))))
        exs = [(s, rng.sample([mp[t] for t in s], len(s))) for s in sents]
        poss, cand = solve_assign(exs)
        yield sents, exs, mp, poss, cand


def msg_text(exs):
    return ("In a code language, the codes of the words of each sentence are written in a jumbled order:\n" +
            "\n".join(f"- '{' '.join(s)}' is written as '{' '.join(c)}'" for s, c in exs))


def msg_steps(exs, poss, extra):
    common = []
    for i in range(len(exs)):
        for j in range(i + 1, len(exs)):
            sh_ = sorted(set(exs[i][0]) & set(exs[j][0]))
            if sh_:
                common.append(f"sentences {i + 1} and {j + 1} share {', '.join(sh_)} and the codes {', '.join(sorted(set(exs[i][1]) & set(exs[j][1])))}")
    return (["Compare the sentences in pairs: " + ("; ".join(common) if common else "no shared words") + "."] + extra +
            ["Checked by trying every one-to-one word–code assignment that fits all the sentences."])


def msg_q(rng, kind, exs, mp, poss):
    toks = sorted(poss)
    det = [t for t in toks if len(poss[t]) == 1]
    codes_all = sorted(set(mp.values()))
    if kind == "code":
        if not det:
            return None
        t = rng.choice(det)
        c = mp[t]
        near = [x for s, cs in exs if t in s for x in cs if x != c]
        wr = [(x, "this code is in a sentence with the word but is fixed for another word") for x in near] + \
             [(x, "this code belongs to a sentence without the word") for x in codes_all if x != c]
        return (f"What is the code for '{t}'?", c, wr, [f"'{t}' must be '{c}': it is the only code left in every sentence containing '{t}'."])
    if kind == "word":
        if not det:
            return None
        t = rng.choice(det)
        c = mp[t]
        near = [x for s, _ in exs if t in s for x in s if x != t]
        wr = [(x, "this word shares a sentence with the code but its code is different") for x in near] + \
             [(x, "this word's sentences do not all contain the code") for x in toks if x != t]
        return (f"Which word is coded as '{c}'?", t, wr, [f"'{c}' can only be the code of '{t}'."])
    if kind == "either":
        two = [t for t in toks if len(poss[t]) == 2]
        if not two:
            return None
        t = rng.choice(two)
        a, b = sorted(poss[t])
        oth = [x for x in codes_all if x not in poss[t]]
        if len(oth) < 2:
            return None
        wr = [(f"Either '{a}' or '{oth[0]}'", f"'{oth[0]}' cannot be the code of '{t}'"), (f"Either '{b}' or '{oth[1]}'", f"'{oth[1]}' cannot be the code of '{t}'"),
              (f"'{a}' only", "treated one of two possible codes as certain"), (f"'{b}' only", "treated one of two possible codes as certain")]
        return (f"What could be the code for '{t}'?", f"Either '{a}' or '{b}'", wr,
                [f"'{t}' can be '{a}' or '{b}'; both fit every sentence, so it cannot be fixed further."])
    if kind == "count":
        k = len(det)
        wr = [(k + 1, "counted a word whose code has two possibilities"), (k - 1 if k > 1 else k + 2, "missed a word whose code is fixed"),
              (len(toks), "assumed every code can be found"), (len(toks) - k, "counted the words that cannot be fixed")]
        return (f"For how many of the words used above can the code be found definitely?", k, wr,
                [f"Codes fixed definitely: " + (", ".join(f"{t} = {next(iter(poss[t]))}" for t in det) or "none") + f" → {k}."])
    if kind == "new":
        if len(det) < 2:
            return None
        a, b = rng.sample(det, 2)
        fresh = rng.choice([c for c in CODES if c not in mp.values()])
        used = rng.choice([c for c in mp.values() if c not in (mp[a], mp[b])])
        other = rng.choice([c for c in mp.values() if c not in (mp[a], mp[b], used)])
        new = rng.choice([w for w in VOCAB if w not in poss])
        f = lambda xs: "'" + " ".join(xs) + "'"
        key = f([mp[b], fresh, mp[a]])
        wr = [(f([mp[a], used, mp[b]]), f"'{used}' already belongs to another word, so it cannot code '{new}'"),
              (f([fresh, other, mp[a]]), f"'{other}' is not the code of '{b}'"),
              (f([mp[b], fresh, other]), f"'{other}' is not the code of '{a}'")]
        return (f"Which of the following could be the code for '{a} {b} {new}' (the word '{new}' does not occur above)?", key, wr,
                [f"'{a}' = '{mp[a]}' and '{b}' = '{mp[b]}' are fixed.", f"'{new}' needs a code not used for any word above, such as '{fresh}'.",
                 "Only one option has both fixed codes plus an unused code (order inside a code does not matter)."])


def msg_items():
    rng = random.Random("QRG-COD-MSG")
    plan = [(1, "L1", 2, "code", "msg-code-2"), (1, "L1", 2, "word", "msg-word-2"), (1, "L2", 3, "code", "msg-code-3"),
            (1, "L2", 3, "word", "msg-word-3"), (2, "L2", 3, "either", "msg-either"), (2, "L3", 3, "new", "msg-new"),
            (2, "L3", 4, "code", "msg-code-4"), (2, "L3", 4, "count", "msg-count")]
    for band, lv, ns, kind, rule in plan:
        for _ in range(4):
            for sents, exs, mp, poss, cand in msg_world(rng, ns, (3,) if ns == 2 else (3, 4)):
                r = msg_q(rng, kind, exs, mp, poss)
                if not r:
                    continue
                q, key, wr, extra = r
                stem = msg_text(exs) + f"\n\n{q}"
                if X.echo(MSG, stem):
                    continue
                mcq(MSG, band, lv, stem, key, wr, msg_steps(exs, poss, extra),
                    "A word's code is common to every sentence containing it and absent from every sentence without it",
                    "Codes are jumbled: never match a word to a code by its position.", rule)
                break
    for si in range(2):  # band 3: one message, four questions
        kinds = ["code", "word", "either", "count"] if si == 0 else ["word", "new", "code", "count"]
        for sents, exs, mp, poss, cand in msg_world(rng, 4, (3, 4)):
            rs, rr = [], random.Random(f"QRG-COD-MSG-SET-{si}")
            for k in kinds:
                r = msg_q(rr, k, exs, mp, poss)
                if not r:
                    break
                rs.append(r)
            if len(rs) == 4 and len({r[0] for r in rs}) == 4 and not any(X.echo(MSG, msg_text(exs) + "\n\n" + r[0]) for r in rs):
                break
        for q, key, wr, extra in rs:
            mcq(MSG, 3, "L4", msg_text(exs) + f"\n\n{q}", key, wr, msg_steps(exs, poss, extra),
                "A word's code is common to every sentence containing it and absent from every sentence without it",
                "Codes are jumbled: never match a word to a code by its position.", None, group=f"QRGCOD-MSG-{si + 1:02d}")


cnd_items()
shift_items()
sym_items()
num_items()
wfm_items()
msg_items()
X.ix.per_question("code_map", code_record)  # CNT-IPL-2: letter / word coding microtopics only
X.finish()
