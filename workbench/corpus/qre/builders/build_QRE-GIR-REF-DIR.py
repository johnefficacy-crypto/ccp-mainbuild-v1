"""QRE-GIR-REF-DIR builder (QR-REF-1): Direction sense — 4 microtopics × 40 (16 · 16 · 8).

Every walk, point network and two-person path is generated on integer coordinates (x east, y north);
directions, turns, shadows and distances are computed from the coordinates, and walks are kept only when
the net displacement is clean (on an axis or a Pythagorean triple) so every key is exact.
Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import itertools, math, random  # noqa: E402
from qrref_common import GirBatch, direction_record  # noqa: E402

X = GirBatch("DIR")
REL = "reas-direction-of-one-point-relative-to-another-783ac0e9"
PATH = "reas-path-tracing-and-final-position-11904573"
PYT = "reas-shortest-distance-by-pythagoras-3a8e0d2c"
TWO = "reas-two-person-path-problems-c50164bd"

D8 = ["North", "North-East", "East", "South-East", "South", "South-West", "West", "North-West"]
VEC = {"North": (0, 1), "East": (1, 0), "South": (0, -1), "West": (-1, 0)}
NAMES = ["Arun", "Bela", "Chirag", "Divya", "Ehsan", "Fiona", "Gopal", "Hina", "Ishaan", "Jaya", "Kabir", "Lata", "Mihir", "Nazia",
         "Owen", "Parul", "Qadir", "Rhea", "Sahil", "Tara"]
TRIPLES = [(3, 4), (6, 8), (5, 12), (8, 15), (9, 12), (12, 16), (7, 24), (15, 20), (12, 5), (4, 3), (8, 6), (20, 15), (16, 12), (24, 7)]


def sgn(v):
    return (v > 0) - (v < 0)


def d8(dx, dy):
    """8-point direction of displacement (dx, dy); None at the origin."""
    if dx == 0 and dy == 0:
        return None
    ang = {(0, 1): 0, (1, 1): 1, (1, 0): 2, (1, -1): 3, (0, -1): 4, (-1, -1): 5, (-1, 0): 6, (-1, 1): 7}[(sgn(dx), sgn(dy))]
    return D8[ang]


def rot(d, k):
    return D8[(D8.index(d) + k) % 8]


def dist(dx, dy):
    h = math.isqrt(dx * dx + dy * dy)
    return h if h * h == dx * dx + dy * dy else None


def tw(d):
    """facing answers are written as phrases ('Towards the north'): four compass points are a closed set."""
    return f"Towards the {d.lower()}"


def mirror(d, axis):
    dx, dy = sgn(VEC8[d][0]), sgn(VEC8[d][1])
    return d8(-dx, dy) if axis == "x" else d8(dx, -dy)


VEC8 = {d: v for d, v in zip(D8, [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)])}


def dir_wrongs(key):
    return [(rot(key, 4), "gave the direction the other way round"), (mirror(key, "x"), "mixed up east and west"),
            (mirror(key, "y"), "mixed up north and south"), (rot(key, 1), "one point off clockwise"),
            (rot(key, -1), "one point off anticlockwise")]


def m(v):
    return f"{v} m"


# ───────── walks ─────────
def walk(rng, n, start=None, lo=2, hi=12, angles=False):
    """random walk with right/left turns; returns (text, moves[(heading, len)], (x, y), final heading)."""
    h = start or rng.choice(list(VEC))
    order = ["North", "East", "South", "West"]
    moves, parts = [], []
    x = y = 0
    for i in range(n):
        if i:
            t = rng.choice(["right", "left"])
            h = order[(order.index(h) + (1 if t == "right" else -1)) % 4]
            parts.append(f"turns {t}")
        L = rng.randint(lo, hi)
        moves.append((h, L))
        parts.append(f"walks {L} m")
        x += VEC[h][0] * L
        y += VEC[h][1] * L
    return moves, (x, y), h


def walk_text(who, start, moves, unit="m"):
    bits = [f"{who} starts from a point facing {start.lower()} and walks {moves[0][1]} {unit}"]
    order = ["North", "East", "South", "West"]
    prev = moves[0][0]
    for h, L in moves[1:]:
        t = "right" if order[(order.index(prev) + 1) % 4] == h else "left"
        bits.append(f"turns {t} and walks {L} {unit}")
        prev = h
    return ", then ".join(bits[:1] + [", ".join(bits[1:])]) if len(bits) > 1 else bits[0]


def walk_steps(moves):
    x = y = 0
    out = []
    for h, L in moves:
        x += VEC[h][0] * L
        y += VEC[h][1] * L
        out.append(f"{L} m {h.lower()} → ({x}, {y})")
    return "Taking the start as (0, 0) with east and north positive: " + "; ".join(out) + "."


def clean_walk(rng, n, need, start=None, lo=2, hi=12, tries=20000):
    for _ in range(tries):
        mv, (x, y), h = walk(rng, n, start, lo, hi)
        if need(x, y):
            return mv, (x, y), h
    raise RuntimeError("walk")


def emit(M, band, level, stem, key, cands, steps, formula, trap, rule, unit="", fmt=None):
    if X.echo(M, stem):
        return False
    try:
        X.mcq(M, band, level, stem, key, cands, steps, formula, trap, rule=rule, unit=unit, fmt=fmt, clean=True)
    except AssertionError as e:
        if "novelty gate" in str(e):
            return False
        raise
    return True


def tita(M, band, level, stem, key, steps, formula, trap, rule):
    if X.echo(M, stem):
        return False
    X.tita(M, band, level, stem, key, steps, formula, trap, rule=rule)
    return True


def retry(fn, n=200):
    for _ in range(n):
        if fn():
            return
    raise RuntimeError(fn)


# ═══════════════════════ direction of one point relative to another ═══════════════════════
def rel_items():
    rng = random.Random("QRG-DIR-REL")
    pts = list("PQRSTUVW")

    def network(k, triple=False):
        """chain of k statements: point[i] is d m <dir> of point[i+1]."""
        for _ in range(5000):
            names = rng.sample(pts, k + 1)
            pos = {names[-1]: (0, 0)}
            st = []
            for i in range(k - 1, -1, -1):
                d = rng.choice(list(VEC))
                L = rng.randint(2, 15)
                bx, by = pos[names[i + 1]]
                pos[names[i]] = (bx + VEC[d][0] * L, by + VEC[d][1] * L)
                st.append((names[i], L, d, names[i + 1]))
            if len(set(pos.values())) < len(pos):
                continue
            a, b = names[0], names[-1]
            dx, dy = pos[a][0] - pos[b][0], pos[a][1] - pos[b][1]
            if dx == 0 or dy == 0:
                continue
            if triple and not dist(dx, dy):
                continue
            return names, pos, st[::-1], a, b, dx, dy
        raise RuntimeError("network")

    def stmt_text(st):
        return " ".join(f"{a} is {L} m {d.lower()} of {b}." for a, L, d, b in st)

    def basic(band, level, k, reverse, rule, triple=False, with_dist=False):
        def go():
            names, pos, st, a, b, dx, dy = network(k, triple or with_dist)
            x, y = (b, a) if reverse else (a, b)
            ddx, ddy = (-dx, -dy) if reverse else (dx, dy)
            key = d8(ddx, ddy)
            steps = [f"Place {names[-1]} at (0, 0) and the others from the statements: " +
                     ", ".join(f"{p} ({q[0]}, {q[1]})" for p, q in pos.items()) + ".",
                     f"{x} − {y} = ({ddx}, {ddy}) → {x} is to the {key.lower()} of {y}."]
            if with_dist:
                h = dist(dx, dy)
                key2 = f"{h} m, {key}"
                c = [(f"{h} m, {rot(key, 4)}", "direction taken the other way round"), (f"{abs(dx) + abs(dy)} m, {key}", "added the two components instead of using Pythagoras"),
                     (f"{h} m, {rot(key, 2)}", "turned the wrong way at one corner"), (f"{h + 1} m, {key}", "slip in the square root")]
                return emit(REL, band, level, stmt_text(st) + f" How far and in which direction is {x} from {y}?", key2, c,
                            steps + [f"Distance = √({ddx}² + {ddy}²) = {h} m."], "Net displacement → direction; Pythagoras → distance",
                            "Measure from the second-named point.", rule)
            return emit(REL, band, level, stmt_text(st) + f" In which direction is {x} with respect to {y}?", key, dir_wrongs(key), steps,
                        "Fix one point at the origin and add the displacements", "'X with respect to Y' means stand at Y and look towards X.", rule)
        retry(go)

    def coded(band, level, k, rule):
        syms = ["@", "#", "$", "%", "&", "*"]

        def go():
            code = dict(zip(rng.sample(syms, 4), ["North", "South", "East", "West"]))
            inv = {d: s for s, d in code.items()}
            names, pos, st, a, b, dx, dy = network(k)
            key = d8(dx, dy)
            legend = "; ".join(f"'P {s} Q' means P is to the {d.lower()} of Q" for s, d in code.items())
            expr = ", ".join(f"{p} {inv[d]} {q} ({L} m)" for p, L, d, q in st)
            return emit(REL, band, level, f"Symbols are used for directions: {legend}. Given {expr}, in which direction is {a} with respect to {b}?",
                        key, dir_wrongs(key), ["Decode: " + " ".join(f"{p} is {L} m {d.lower()} of {q}." for p, L, d, q in st),
                                               f"{a} − {b} = ({dx}, {dy}) → {key.lower()}."],
                        "Decode the symbols, then add the displacements", "Each symbol fixes the first point's position relative to the second.", rule)
        retry(go)

    def rotated(band, level, k, rule):
        def go():
            shift = rng.choice([1, 2, 3, 5, 6, 7])
            names, pos, st, a, b, dx, dy = network(k)
            true = d8(dx, dy)
            key = rot(true, shift)
            return emit(REL, band, level, (f"In a game, every direction is renamed: North is called {rot('North', shift)}, North-East is called "
                                           f"{rot('North-East', shift)}, and every other direction is renamed by the same turn. "
                                           + " ".join(f"{p} is {L} m {d.lower()} of {q} (true directions)." for p, L, d, q in st) +
                                           f" In the game's names, in which direction is {a} from {b}?"),
                        key, [(true, "gave the true direction, not the game's name"), (rot(true, -shift), "renamed the wrong way round"),
                              (rot(key, 4), "gave the direction the other way round"), (rot(key, 1), "one point off")],
                        [f"True direction of {a} from {b}: ({dx}, {dy}) → {true}.", f"Every name is turned {45 * shift}° clockwise, so {true} is called {key}."],
                        "Find the true direction first, then apply the renaming", "Rename only at the end; do the geometry in true directions.", rule)
        retry(go)

    for i in range(4):
        basic(1, "L1", 2, False, "rel-2")
    for i in range(4):
        basic(1, "L1", 2, True, "rel-2-reverse")
    for i in range(4):
        basic(1, "L2", 3, i % 2 == 1, "rel-3")
    for i in range(4):
        coded(1, "L2", 2, "rel-coded-2")
    for i in range(4):
        basic(2, "L2", 4, i % 2 == 0, "rel-4")
    for i in range(4):
        basic(2, "L3", 3, False, "rel-distance", with_dist=True)
    for i in range(4):
        coded(2, "L3", 4, "rel-coded-4")
    for i in range(4):
        rotated(2, "L3", 2, "rel-renamed")
    for i in range(4):
        basic(3, "L3", 5, i % 2 == 1, "rel-distance-5", with_dist=True)
    for i in range(4):
        rotated(3, "L3", 4, "rel-renamed-4")


# ═══════════════════════ path tracing and final position ═══════════════════════
def path_items():
    rng = random.Random("QRG-DIR-PATH")
    nm = itertools.cycle(NAMES)

    def facing(band, level, n, rule):
        def go():
            who = next(nm)
            mv, (x, y), h = walk(rng, n)
            start = mv[0][0]
            key = h
            order = ["North", "East", "South", "West"]
            c = [(order[(order.index(h) + 2) % 4], "reversed one turn"), (order[(order.index(h) + 1) % 4], "took one left turn as right"),
                 (order[(order.index(h) - 1) % 4], "took one right turn as left"), (start, "gave the starting direction")]
            return emit(PATH, band, level, f"{walk_text(who, start, mv)}. Which direction is {who} facing now?", tw(key), [(tw(v), e) for v, e in c],
                        [f"Track the facing only: starts {start.lower()}; each right turn = 90° clockwise, each left = 90° anticlockwise.", f"Final facing: {h}."],
                        "Facing changes only at turns; distances do not matter", "Distances are a distraction in a facing question.", rule)
        retry(go)

    def where(band, level, n, rule):
        def go():
            who = next(nm)
            mv, (x, y), h = clean_walk(rng, n, lambda x, y: x != 0 and y != 0)
            key = d8(x, y)
            return emit(PATH, band, level, f"{walk_text(who, mv[0][0], mv)}. In which direction is {who} now from the starting point?",
                        key, dir_wrongs(key), [walk_steps(mv), f"End point ({x}, {y}) → {key.lower()} of the start."],
                        "Add up the east–west and north–south parts separately", "Ask where the person is, not which way they face.", rule)
        retry(go)

    def how_far(band, level, n, rule, as_tita):
        def go():
            who = next(nm)
            mv, (x, y), h = clean_walk(rng, n, lambda x, y: (x == 0) != (y == 0))
            key = abs(x) + abs(y)
            stem = f"{walk_text(who, mv[0][0], mv)}. How far (in m) is {who} from the starting point?"
            steps = [walk_steps(mv), f"End point ({x}, {y}) lies on a straight line from the start: {key} m."]
            if as_tita:
                return tita(PATH, band, level, stem, key, steps, "Net distance = |net east–west| + |net north–south| when one of them is 0",
                            "Total distance walked is not the distance from the start.", rule)
            tot = sum(L for _, L in mv)
            return emit(PATH, band, level, stem, key, [(tot, "added every distance walked"), (key + 2, "slip in one leg"),
                                                       (abs(abs(x) - abs(y)) + 4, "subtracted the wrong legs"), (key * 2, "doubled back")],
                        steps, "Net distance from the start", "Total distance walked is not the distance from the start.", rule, unit=" m")
        retry(go)

    def turns_only(band, level, k, rule, angles=False):
        def go():
            who = next(nm)
            start = rng.choice(D8 if angles else ["North", "East", "South", "West"])
            ts, cur = [], D8.index(start)
            for _ in range(k):
                a = rng.choice([45, 90, 135, 180] if angles else [90])
                s = rng.choice(["clockwise", "anticlockwise"]) if angles else rng.choice(["right", "left"])
                sgn_ = 1 if s in ("clockwise", "right") else -1
                cur = (cur + sgn_ * a // 45) % 8
                ts.append(f"turns {a}° {s}" if angles else f"turns {s}")
            key = D8[cur]
            stem = f"{who} is facing {start.lower()}. {who} " + ", then ".join(ts) + f". Which direction is {who} facing now?"
            c = [(rot(key, 4), "net turn off by 180°"), (rot(key, 2), "net turn off by 90°"),
                 (rot(key, -2), "net turn off by 90°")] + ([(rot(key, 1), "net turn off by 45°")] if angles else [])
            return emit(PATH, band, level, stem, tw(key), [(tw(v), e) for v, e in c],
                        [f"Net turn: {(D8.index(key) - D8.index(start)) % 8 * 45}° clockwise from {start}.", f"Facing: {key}."],
                        "Add the turns as angles (clockwise +, anticlockwise −) and reduce mod 360°", "Right = clockwise when you face forward.", rule)
        retry(go)

    def shadow(band, level, rule, turns):
        def go():
            who = next(nm)
            t = rng.choice(["morning", "evening"])
            sh = rng.choice(["in front of", "behind", "to the right of", "to the left of"])
            sun = "East" if t == "morning" else "West"
            shadow_dir = "West" if sun == "East" else "East"
            order = ["North", "East", "South", "West"]
            idx = order.index(shadow_dir)
            face = {"in front of": order[idx], "behind": order[(idx + 2) % 4], "to the right of": order[(idx - 1) % 4],
                    "to the left of": order[(idx + 1) % 4]}[sh]
            steps = [f"In the {t} the sun is in the {sun.lower()}, so shadows fall to the {shadow_dir.lower()}.",
                     f"The shadow is {sh} {who}, so {who} faces {face.lower()}."]
            if turns:
                k = rng.randint(2, 3)
                ts = [rng.choice(["right", "left"]) for _ in range(k)]
                cur = order.index(face)
                for x_ in ts:
                    cur = (cur + (1 if x_ == "right" else -1)) % 4
                key = order[cur]
                stem = (f"One {t}, {who} stood with {'his' if NAMES.index(who) % 2 == 0 else 'her'} shadow falling exactly {sh} "
                        f"{'him' if NAMES.index(who) % 2 == 0 else 'her'}. {who} then turned " + ", then ".join(ts) + ". Which direction is "
                        f"{who} facing now?")
                steps.append(f"Turns {', '.join(ts)} → {key.lower()}.")
            else:
                key = face
                stem = (f"One {t}, {who} stood with {'his' if NAMES.index(who) % 2 == 0 else 'her'} shadow falling exactly {sh} "
                        f"{'him' if NAMES.index(who) % 2 == 0 else 'her'}. Which direction was {who} facing?")
            c = [(order[(order.index(key) + 2) % 4], "placed the sun on the wrong side"), (order[(order.index(key) + 1) % 4], "confused right and left"),
                 (order[(order.index(key) - 1) % 4], "confused right and left")]
            return emit(PATH, band, level, stem, tw(key), [(tw(v), e) for v, e in c], steps, "Sun east in the morning, west in the evening; the shadow points away from the sun",
                        "The shadow falls opposite the sun.", rule)
        retry(go)

    def ret(band, level, n, rule):
        def go():
            who = next(nm)
            mv, (x, y), h = clean_walk(rng, n, lambda x, y: (x == 0) != (y == 0))
            back = d8(-x, -y)
            L = abs(x) + abs(y)
            key = f"{L} m {back.lower()}"
            c = [(f"{L} m {d8(x, y).lower()}", "gave the direction of the end point instead of the way back"),
                 (f"{sum(l for _, l in mv)} m {back.lower()}", "used the total distance walked"),
                 (f"{L} m {rot(back, 2).lower()}", "turned the wrong way at one corner"), (f"{L + 2} m {back.lower()}", "slip in one leg")]
            return emit(PATH, band, level, f"{walk_text(who, mv[0][0], mv)}. How far and in which direction must {who} walk to reach the starting point directly?",
                        key, c, [walk_steps(mv), f"To return from ({x}, {y}) walk {L} m {back.lower()}."],
                        "Return path = the net displacement reversed", "Reverse the net displacement, not just the last leg.", rule)
        retry(go)

    def full(band, level, n, rule):
        def go():
            who = next(nm)
            mv, (x, y), h = clean_walk(rng, n, lambda x, y: x != 0 and y != 0 and dist(x, y), lo=2, hi=15)
            D = dist(x, y)
            key = f"{D} m {d8(x, y).lower()}"
            c = [(f"{D} m {rot(d8(x, y), 4).lower()}", "measured from the end point to the start"),
                 (f"{abs(x) + abs(y)} m {d8(x, y).lower()}", "added the two parts instead of using Pythagoras"),
                 (f"{D} m {rot(d8(x, y), 2).lower()}", "one turn taken the wrong way"), (f"{D + 1} m {d8(x, y).lower()}", "slip in the square root")]
            return emit(PATH, band, level, f"{walk_text(who, mv[0][0], mv)}. Where is {who} now with respect to the starting point?", key, c,
                        [walk_steps(mv), f"Net ({x}, {y}) → {D} m to the {d8(x, y).lower()}."], "Net east–west and north–south, then Pythagoras",
                        "Give both distance and direction from the start.", rule)
        retry(go)

    for _ in range(4):
        facing(1, "L1", 3, "path-facing-3")
    for _ in range(4):
        where(1, "L1", 3, "path-where-3")
    for _ in range(4):
        how_far(1, "L2", 4, "path-how-far-4", True)
    for _ in range(4):
        turns_only(1, "L2", 4, "path-turns")
    for _ in range(4):
        shadow(2, "L2", "path-shadow", False)
    for _ in range(4):
        where(2, "L2", 5, "path-where-5")
    for _ in range(4):
        turns_only(2, "L3", 4, "path-angle-turns", angles=True)
    for _ in range(4):
        ret(2, "L3", 6, "path-return-6")
    for _ in range(4):
        full(3, "L3", 6, "path-full-6")
    for _ in range(4):
        shadow(3, "L3", "path-shadow-turns", True)


# ═══════════════════════ shortest distance by Pythagoras ═══════════════════════
def pyt_items():
    rng = random.Random("QRG-DIR-PYT")
    nm = itertools.cycle(NAMES[5:])

    def net(band, level, n, rule, as_tita=False, hi=15):
        def go():
            who = next(nm)
            mv, (x, y), h = clean_walk(rng, n, lambda x, y: x != 0 and y != 0 and dist(x, y), lo=2, hi=hi)
            D = dist(x, y)
            stem = f"{walk_text(who, mv[0][0], mv)}. What is the shortest distance (in m) between {who} and the starting point?"
            steps = [walk_steps(mv), f"Shortest distance = √({x}² + {y}²) = {D} m."]
            if as_tita:
                return tita(PYT, band, level, stem, D, steps, "Shortest distance = √(net east–west² + net north–south²)",
                            "Use the net parts, not the individual legs.", rule)
            tot = sum(L for _, L in mv)
            return emit(PYT, band, level, stem, D, [(abs(x) + abs(y), "added the net parts instead of using Pythagoras"), (tot, "added every leg"),
                                                     (D + 1, "slip in the square root"), (max(abs(x), abs(y)), "used only the longer part")],
                        steps, "Shortest distance = √(net east–west² + net north–south²)", "Use the net parts, not the individual legs.", rule, unit=" m")
        retry(go)

    def two_leg(band, level, rule):
        def go():
            who = next(nm)
            a, b = rng.choice(TRIPLES)
            k = rng.choice([1, 2, 3])
            a, b = a * k, b * k
            d1, d2 = rng.choice([("north", "east"), ("south", "west"), ("east", "south"), ("west", "north"), ("north", "west")])
            stem = f"{who} walks {a} m towards the {d1} and then {b} m towards the {d2}. How far (in m) is {who} from the starting point?"
            return tita(PYT, band, level, stem, dist(a, b), [f"The two legs are at right angles.", f"Distance = √({a}² + {b}²) = {dist(a, b)} m."],
                        "Two perpendicular legs a, b → distance √(a² + b²)", "Do not add the legs.", rule)
        retry(go)

    def missing_leg(band, level, n, rule):
        def go():
            who = next(nm)
            mv, (x, y), h = clean_walk(rng, n, lambda x, y: x != 0 and y != 0 and dist(x, y), lo=2, hi=15)
            D = dist(x, y)
            i = rng.randrange(n)
            hh, L = mv[i]
            txt = walk_text(who, mv[0][0], [(hd, (l if j != i else "some distance")) for j, (hd, l) in enumerate(mv)]).replace("some distance m", "some distance")
            q = (f"{txt}. {who} ends up {D} m from the starting point, to the {d8(x, y).lower()} of it. How many metres did {who} walk on leg {i + 1}?")
            others = [l for j, (_, l) in enumerate(mv) if j != i]
            horiz = hh in ("East", "West")
            sgn_leg = VEC[hh][0] if horiz else VEC[hh][1]
            comp, fixed = (x, y) if horiz else (y, x)
            alt = L - 2 * comp * sgn_leg
            cands = ([(alt, "placed the end point on the wrong side")] if alt > 0 and alt != L else []) + [
                *([(D - sum(others), "subtracted the other legs from the distance")] if D - sum(others) > 0 else []),
                (L + 1, "slip in the arithmetic"), (L - 1, "slip in the arithmetic"), (D, "took the distance itself")]
            return emit(PYT, band, level, q, L, cands,
                        [f"The other legs fix the {'north–south' if horiz else 'east–west'} part at {fixed}.",
                         f"So the {'east–west' if horiz else 'north–south'} part is √({D}² − {fixed}²) = {abs(comp)}, on the "
                         f"{d8(x, y).lower()} side → {comp}.", walk_steps(mv), f"Leg {i + 1} = {L} m."],
                        "Write the net parts in terms of the unknown leg, then use the distance", "Check the direction to choose the sign of each net part.",
                        rule, unit=" m")
        retry(go)

    for _ in range(4):
        two_leg(1, "L1", "pyt-two-legs")
    for _ in range(4):
        net(1, "L1", 3, "pyt-net-3", as_tita=True)
    for _ in range(4):
        net(1, "L2", 4, "pyt-net-4")
    for _ in range(4):
        net(1, "L2", 3, "pyt-net-3-large", hi=24)
    for _ in range(4):
        net(2, "L2", 5, "pyt-net-5")
    for _ in range(4):
        net(2, "L3", 6, "pyt-net-6")
    for _ in range(4):
        missing_leg(2, "L3", 3, "pyt-missing-leg-3")
    for _ in range(4):
        net(2, "L3", 5, "pyt-net-5-large", hi=24)
    for _ in range(4):
        net(3, "L3", 7, "pyt-net-7")
    for _ in range(4):
        missing_leg(3, "L3", 4, "pyt-missing-leg-4")


# ═══════════════════════ two-person paths ═══════════════════════
def two_items():
    rng = random.Random("QRG-DIR-TWO")
    pairs = [(NAMES[i], NAMES[(i + 7) % len(NAMES)]) for i in range(len(NAMES))] * 3
    pi = itertools.cycle(pairs)

    def two_walks(n1, n2, need, offset=False, hi=12):
        for _ in range(20000):
            m1, (x1, y1), _ = walk(rng, n1, hi=hi)
            m2, (x2, y2), _ = walk(rng, n2, hi=hi)
            ox, oy = (rng.choice([-1, 1]) * rng.randint(3, 10), 0) if offset else (0, 0)
            if offset and rng.random() < 0.5:
                ox, oy = 0, ox
            dx, dy = (x1) - (x2 + ox), (y1) - (y2 + oy)
            if need(dx, dy):
                return m1, m2, (ox, oy), dx, dy
        raise RuntimeError("two")

    def lines(a, b, m1, m2, off):
        t1 = walk_text(a, m1[0][0], m1)
        t2 = walk_text(b, m2[0][0], m2)
        if off == (0, 0):
            return f"{a} and {b} start from the same point. {t1}. {t2}."
        ox, oy = off
        where = (f"{abs(ox)} m {'east' if ox > 0 else 'west'}" if ox else f"{abs(oy)} m {'north' if oy > 0 else 'south'}")
        return f"{b} starts from a point {where} of {a}'s starting point. {t1}. {t2}."

    def q_dist(band, level, n1, n2, rule, off=False):
        def go():
            a, b = next(pi)
            m1, m2, o, dx, dy = two_walks(n1, n2, lambda dx, dy: (dx != 0 or dy != 0) and dist(dx, dy) is not None and dist(dx, dy) > 0, off)
            D = dist(dx, dy)
            stem = lines(a, b, m1, m2, o) + f" How far apart (in m) are {a} and {b} now?"
            return emit(TWO, band, level, stem, D, [(abs(dx) + abs(dy) if dx and dy else D + 4, "added the parts instead of using Pythagoras"),
                                                     (sum(l for _, l in m1) + sum(l for _, l in m2), "added every leg of both walks"),
                                                     (D + 2, "slip in one leg"), (D * 2, "doubled the gap"), (D + 1, "slip in the square root")],
                        [f"{a}: " + walk_steps(m1), f"{b}: " + walk_steps(m2) + (f" (then shifted by {o})" if o != (0, 0) else ""),
                         f"Gap = ({dx}, {dy}) → {D} m."], "Put both people on one coordinate grid; distance = √(Δx² + Δy²)",
                        "Work out both end points before comparing them.", rule, unit=" m")
        retry(go)

    def q_dir(band, level, n1, n2, rule, off=False):
        def go():
            a, b = next(pi)
            m1, m2, o, dx, dy = two_walks(n1, n2, lambda dx, dy: dx != 0 and dy != 0, off)
            key = d8(dx, dy)
            stem = lines(a, b, m1, m2, o) + f" In which direction is {a} now with respect to {b}?"
            return emit(TWO, band, level, stem, key, dir_wrongs(key),
                        [f"{a}: " + walk_steps(m1), f"{b}: " + walk_steps(m2), f"{a} − {b} = ({dx}, {dy}) → {key.lower()}."],
                        "Compare the two end points on one grid", "'A with respect to B' — stand at B and look at A.", rule)
        retry(go)

    def q_meet(band, level, n1, rule):
        def go():
            a, b = next(pi)
            m1, m2, o, dx, dy = two_walks(n1, 1, lambda dx, dy: (dx == 0) != (dy == 0))
            L = abs(dx) + abs(dy)
            dd = d8(dx, dy)
            key = f"{L} m {dd.lower()}"
            stem = lines(a, b, m1, m2, o) + f" How far and in which direction must {b} now walk to reach {a}?"
            return emit(TWO, band, level, stem, key, [(f"{L} m {rot(dd, 4).lower()}", "gave the direction from A to B"),
                                                      (f"{L + 2} m {dd.lower()}", "slip in one leg"), (f"{L} m {rot(dd, 2).lower()}", "turned the wrong way"),
                                                      (f"{sum(l for _, l in m1)} m {dd.lower()}", "used the total walked by the first person")],
                        [f"{a}: " + walk_steps(m1), f"{b}: " + walk_steps(m2), f"{a} − {b} = ({dx}, {dy}) → {L} m {dd.lower()}."],
                        "Vector from B's position to A's position", "Measure from the person who has to walk.", rule)
        retry(go)

    for _ in range(4):
        q_dist(1, "L1", 1, 1, "two-one-leg-each")
    for _ in range(4):
        q_dir(1, "L1", 1, 2, "two-direction-1-2")
    for _ in range(4):
        q_dist(1, "L2", 2, 2, "two-two-legs-each")
    for _ in range(4):
        q_dir(1, "L2", 2, 2, "two-direction-2-2")
    for _ in range(4):
        q_dist(2, "L2", 3, 2, "two-three-two")
    for _ in range(4):
        q_dir(2, "L2", 3, 3, "two-direction-3-3")
    for _ in range(4):
        q_meet(2, "L3", 3, "two-meet")
    for _ in range(4):
        q_dist(2, "L3", 3, 3, "two-offset-start", off=True)
    for _ in range(4):
        q_dist(3, "L3", 4, 3, "two-offset-4-3", off=True)
    for _ in range(4):
        q_dir(3, "L3", 4, 4, "two-offset-direction", off=True)


rel_items()
path_items()
pyt_items()
two_items()
X.ix.per_question("direction_plot", direction_record)  # CNT-IPL-2: one-walker items
X.finish()
