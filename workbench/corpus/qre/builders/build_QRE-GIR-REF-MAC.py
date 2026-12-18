"""QRE-GIR-REF-MAC builder (QR-REF-1): Machine input-output and operations — 4 microtopics × 40 (16 · 16 · 8).

* arithmetic machines: the step rules are stated; every step is computed here and the key read off;
* sign interchange: expressions are evaluated with exact fractions under BODMAS; only expressions whose
  value (and every division) is a whole number are used; "which interchange" items test every listed swap;
* rearrangement machines: an illustration (input + every step) shows the rule; the new input is run
  through the same rule here, and inputs are kept only if every step moves exactly one element (so the
  step count is unambiguous). Band 3 rearrangement items are case sets on one input.
Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import itertools, random  # noqa: E402
from fractions import Fraction as Fr  # noqa: E402
from qrref_common import GirBatch, EchoError, nth  # noqa: E402

X = GirBatch("MAC")
X.clean_default = True
ARM = "reas-arithmetic-operation-machine-258cf421"
SGN = "reas-mathematical-operations-sign-interchange-3d6288ea"
SRM = "reas-shifting-and-rearrangement-machine-9b0cb8fb"
STC = "reas-step-count-and-intermediate-step-questions-790ddbf0"
SEEN = set()


def mq(*a, **k):
    if (a[0], a[3]) in SEEN:
        return False
    try:
        X.mcq(*a, **k)
        SEEN.add((a[0], a[3]))
        return True
    except EchoError:
        return False


def loop(fn, n=600):
    for _ in range(n):
        if fn():
            return
    raise RuntimeError(fn)


# ═══════════════════════ arithmetic machine ═══════════════════════
def rev(v):
    return int(str(v)[::-1])


def dsum(v):
    return sum(map(int, str(v)))


OPS = {
    "add": (lambda v, k: v + k, "every number is increased by {k}"),
    "sub": (lambda v, k: v - k, "every number is decreased by {k}"),
    "oddeven": (lambda v, k: v * 2 if v % 2 else v // 2, "every odd number is doubled and every even number is halved"),
    "rev": (lambda v, k: rev(v), "the digits of every number are reversed"),
    "dsum": (lambda v, k: dsum(v), "every number is replaced by the sum of its digits"),
    "tens": (lambda v, k: (v // 10) * (v % 10), "every number is replaced by the product of its tens and units digits"),
    "sqdig": (lambda v, k: (v // 10) ** 2 + v % 10, "every number is replaced by (tens digit)² + units digit"),
    "mod": (lambda v, k: v % k, "every number is replaced by its remainder on division by {k}"),
}


def arm_items():
    rng = random.Random("QRG-MAC-ARM")

    def item(band, level, nsteps, pool, tag):
        def go():
            nums = rng.sample(range(12, 99), 5)
            steps, cur, rows, last_op = [], list(nums), [], None
            for _ in range(nsteps):
                cls = lambda o: "addsub" if o in ("add", "sub") else o  # no repeat, no add right after sub
                op = rng.choice([o for o in pool if not steps or cls(o) != cls(last_op)])
                last_op = op
                k = rng.randint(2, 9)
                f, txt = OPS[op]
                nxt = [f(v, k) for v in cur]
                if any(v < 0 for v in nxt) or len(set(nxt)) < 4:
                    return False
                steps.append(txt.format(k=k))
                rows.append(nxt)
                cur = nxt
            qtype = rng.choice(["sum", "pos", "diff"])
            last = rows[-1]
            if qtype == "sum":
                key = sum(last)
                q = f"What is the sum of the numbers in Step {['I', 'II', 'III', 'IV'][nsteps - 1]}?"
                cands = [(sum(rows[-2]) if nsteps > 1 else sum(nums), "stopped one step early" if nsteps > 1 else "added the input"), (key + 1, "slip in one number"),
                         (key - 2, "slip in one number"), (sum(last[:-1]), "left out the last number")]
            elif qtype == "pos":
                j = rng.randint(1, 5)
                key = last[j - 1]
                q = f"Which number is {nth(j)} from the left in Step {['I', 'II', 'III', 'IV'][nsteps - 1]}?"
                cands = [(last[5 - j], "counted from the right"), ((rows[-2] if nsteps > 1 else nums)[j - 1], "stopped one step early" if nsteps > 1 else "read the input"),
                         (last[j % 5], "one place off"), (key + 1, "slip in the arithmetic")]
            else:
                key = max(last) - min(last)
                q = f"What is the difference between the largest and the smallest number in Step {['I', 'II', 'III', 'IV'][nsteps - 1]}?"
                pr = rows[-2] if nsteps > 1 else nums
                cands = [(max(pr) - min(pr), "used the previous step"), (max(last) - sorted(last)[1], "used the second smallest"),
                         (key + 1, "slip in the subtraction"), (max(last) + min(last), "added instead")]
            stem = (f"A machine works on a list of numbers in steps.\n\nInput: {' '.join(map(str, nums))}\n\n" +
                    "\n".join(f"Step {['I', 'II', 'III', 'IV'][i]}: {s}." for i, s in enumerate(steps)) + f"\n\n{q}")
            return mq(ARM, band, level, stem, key, cands,
                      [f"Step {['I', 'II', 'III', 'IV'][i]}: {' '.join(map(str, r))}" for i, r in enumerate(rows)] + [f"Answer: {key}."],
                      "Apply each step to every number, in order", "Each step works on the output of the previous step, not on the input.",
                      rule=f"arm-{tag}")
        for _ in range(4):
            loop(go)

    item(1, "L1", 1, ["add", "sub", "rev"], "one-step")
    item(1, "L1", 1, ["oddeven", "dsum", "mod"], "one-step-b")
    item(1, "L2", 2, ["add", "sub", "rev"], "two-steps")
    item(1, "L2", 2, ["oddeven", "dsum", "add"], "two-steps-b")
    item(2, "L2", 2, ["tens", "sqdig", "rev", "add"], "two-steps-digits")
    item(2, "L2", 3, ["add", "sub", "rev", "oddeven"], "three-steps")
    item(2, "L3", 3, ["tens", "sqdig", "dsum", "rev", "add"], "three-steps-digits")
    item(2, "L3", 3, ["oddeven", "mod", "add", "rev"], "three-steps-b")
    item(3, "L3", 4, ["add", "rev", "oddeven", "sub"], "four-steps")
    item(3, "L3", 4, ["tens", "sqdig", "add", "rev", "dsum"], "four-steps-digits")


# ═══════════════════════ sign interchange ═══════════════════════
PREC = {"+": 1, "-": 1, "×": 2, "÷": 2}
SHOW = {"+": "+", "-": "−", "×": "×", "÷": "÷"}


def evaluate(tokens, ltr=False):
    """tokens: [n, op, n, op, ...]; exact; None on a non-integer division or division by zero."""
    nums, ops = [Fr(tokens[0])], []
    seq = list(zip(tokens[1::2], tokens[2::2]))
    if ltr:
        v = Fr(tokens[0])
        for o, n in seq:
            if o == "÷" and (n == 0 or v % n):
                return None
            v = {"+": v + n, "-": v - n, "×": v * n, "÷": v / n if n else None}[o]
        return v

    def apply():
        b, a = nums.pop(), nums.pop()
        o = ops.pop()
        if o == "÷":
            if b == 0 or a % b:
                raise ZeroDivisionError
            nums.append(a / b)
        else:
            nums.append({"+": a + b, "-": a - b, "×": a * b}[o])
    try:
        for o, n in seq:
            while ops and PREC[ops[-1]] >= PREC[o]:
                apply()
            ops.append(o)
            nums.append(Fr(n))
        while ops:
            apply()
    except ZeroDivisionError:
        return None
    return nums[0]


def show(tokens):
    return " ".join(str(t) if isinstance(t, int) else SHOW[t] for t in tokens)


def sgn_items():
    rng = random.Random("QRG-MAC-SGN")

    def rand_expr(n_ops):
        nums = [rng.randint(2, 30) for _ in range(n_ops + 1)]
        ops = [rng.choice("+-×÷") for _ in range(n_ops)]
        t = [nums[0]]
        for o, n in zip(ops, nums[1:]):
            t += [o, n]
        return t

    def value(band, level, n_ops, tag, letters=False):
        def go():
            perm = list("+-×÷")
            while True:
                rng.shuffle(perm)
                if all(a != b for a, b in zip(perm, "+-×÷")):
                    break
            mean = dict(zip("+-×÷", perm))  # shown sign -> real operation
            t = rand_expr(n_ops)
            real = [mean[x] if isinstance(x, str) else x for x in t]
            v = evaluate(real)
            if v is None or v.denominator != 1 or v < 0 or v > 500:
                return False
            key = int(v)
            if letters:
                code = dict(zip("+-×÷", rng.sample(["P", "Q", "R", "S"], 4)))
                legend = ", ".join(f"'{code[o]}' means '{SHOW[o]}'" for o in "+-×÷")
                shown = " ".join(str(x) if isinstance(x, int) else code[mean[x]] for x in t)
                stem = f"If {legend}, what is the value of:\n\n{shown}"
                real_shown = show(real)
            else:
                legend = ", ".join(f"'{SHOW[a]}' means '{SHOW[b]}'" for a, b in mean.items())
                stem = f"If {legend}, what is the value of:\n\n{show(t)}"
                real_shown = show(real)
            ltr = evaluate(real, ltr=True)
            orig = evaluate(t)
            cands = ([(int(ltr), "worked left to right, ignoring BODMAS")] if ltr is not None and ltr.denominator == 1 else []) + \
                    ([(int(orig), "did not replace the signs")] if orig is not None and orig.denominator == 1 and not letters else []) + \
                    [(key + 2, "slip in one operation"), (key - 3, "slip in one operation"), (key + 5, "slip in one operation")]
            return mq(SGN, band, level, stem, key, cands, [f"After replacing the signs: {real_shown}.", f"BODMAS: ÷ and × first, then + and −; value = {key}."],
                      "Replace every sign first, then apply BODMAS", "Do not mix the shown signs with the real ones.", rule=f"sgn-{tag}")
        for _ in range(4):
            loop(go)

    PAIRS = [("+", "×"), ("+", "÷"), ("-", "×"), ("-", "÷"), ("+", "-"), ("×", "÷")]

    def which_swap(band, level, n_ops, tag):
        def go():
            t = rand_expr(n_ops)
            good = []
            for a, b in PAIRS:
                sw = [({a: b, b: a}.get(x, x) if isinstance(x, str) else x) for x in t]
                v = evaluate(sw)
                good.append(v)
            # choose a target value that exactly one swap produces
            vals = [v for v in good if v is not None and v.denominator == 1 and v >= 0]
            once = [v for v in vals if vals.count(v) == 1 and good.count(v) == 1]
            if not once:
                return False
            target = rng.choice(once)
            if evaluate(t) == target:
                return False  # already correct without an interchange
            k = good.index(target)
            key = f"{SHOW[PAIRS[k][0]]} and {SHOW[PAIRS[k][1]]}"
            cands = [(f"{SHOW[a]} and {SHOW[b]}", f"this interchange gives {('a fraction' if good[i] is None or good[i].denominator != 1 else int(good[i]))}, not {int(target)}")
                     for i, (a, b) in enumerate(PAIRS) if i != k]
            stem = f"Which two signs must be interchanged to make the equation correct?\n\n{show(t)} = {int(target)}"
            sw = [({PAIRS[k][0]: PAIRS[k][1], PAIRS[k][1]: PAIRS[k][0]}.get(x, x) if isinstance(x, str) else x) for x in t]
            return mq(SGN, band, level, stem, key, cands, [f"Interchanging {key}: {show(sw)} = {int(target)} under BODMAS.",
                                                          "Each other interchange gives a different value."],
                      "Try each listed interchange and evaluate with BODMAS", "Interchange every occurrence of both signs.", rule=f"sgn-{tag}")
        for _ in range(4):
            loop(go)

    def missing(band, level, n_ops, tag):
        def go():
            t = rand_expr(n_ops)
            i = rng.randrange(n_ops)
            res = {}
            for o in "+-×÷":
                tt = list(t)
                tt[1 + 2 * i] = o
                v = evaluate(tt)
                res[o] = v
            ok = [o for o, v in res.items() if v is not None and v.denominator == 1 and v >= 0]
            target = rng.choice(ok) if ok else None
            if target is None or sum(1 for o in ok if res[o] == res[target]) != 1:
                return False
            tt = list(t)
            tt[1 + 2 * i] = "?"
            stem = f"Which sign should replace the question mark to make the equation correct?\n\n{' '.join(str(x) if isinstance(x, int) else ('?' if x == '?' else SHOW[x]) for x in tt)} = {int(res[target])}"
            cands = [(SHOW[o], f"gives {'a non-whole value' if res[o] is None or res[o].denominator != 1 else int(res[o])}") for o in "+-×÷" if o != target]
            return mq(SGN, band, level, stem, SHOW[target], cands, [f"With {SHOW[target]}: value = {int(res[target])} (BODMAS).",
                                                                     "Each other sign gives a different value."],
                      "Try each sign in the blank and evaluate with BODMAS", "The blank's sign changes which operations bind first.", rule=f"sgn-{tag}")
        for _ in range(4):
            loop(go)

    def digit_swap(band, level, tag):
        def go():
            a, b = rng.sample(range(2, 10), 2)
            t = rand_expr(3)
            if not any(x in (a, b) for x in t[::2]):
                return False
            sw = [({a: b, b: a}.get(x, x) if isinstance(x, int) else x) for x in t]
            v, v0 = evaluate(sw), evaluate(t)
            if v is None or v.denominator != 1 or v < 0:
                return False
            key = int(v)
            stem = f"If the numbers {a} and {b} are interchanged wherever they appear (signs unchanged), what is the value of:\n\n{show(t)}"
            cands = ([(int(v0), "did not interchange the numbers")] if v0 is not None and v0.denominator == 1 else []) + \
                    [(key + 1, "slip in one operation"), (key - 2, "slip in one operation"), (key + 4, "slip in one operation")]
            ltr = evaluate(sw, ltr=True)
            if ltr is not None and ltr.denominator == 1:
                cands.insert(0, (int(ltr), "worked left to right"))
            return mq(SGN, band, level, stem, key, cands, [f"After the interchange: {show(sw)}.", f"BODMAS value = {key}."],
                      "Interchange the numbers first, then apply BODMAS", "Only whole numbers equal to the named digits are interchanged.",
                      rule=f"sgn-{tag}")
        for _ in range(4):
            loop(go)

    value(1, "L1", 3, "value-3")
    value(1, "L2", 4, "value-4")
    value(1, "L2", 4, "letter-code", letters=True)
    which_swap(1, "L2", 3, "which-swap-3")
    value(2, "L2", 5, "value-5")
    missing(2, "L2", 3, "missing-sign")
    which_swap(2, "L3", 4, "which-swap-4")
    digit_swap(2, "L3", "number-interchange")
    value(3, "L3", 6, "value-6")
    which_swap(3, "L3", 5, "which-swap-5")


# ═══════════════════════ rearrangement machines ═══════════════════════
WORDS = """apple river stone cloud maple tiger lemon ocean pearl quilt brick candle forest garden harbor island jungle
kettle ladder marble needle orbit parrot rocket saddle tunnel violet window yellow zebra amber bronze cedar dune ember
falcon granite hazel ivory jasmine""".split()


def picker(kind):
    """returns (choose(middle) -> element, description)."""
    if kind == "word_first":
        return (lambda m: min((x for x in m if isinstance(x, str)), default=None), "the word that comes first in the dictionary")
    if kind == "word_last":
        return (lambda m: max((x for x in m if isinstance(x, str)), default=None), "the word that comes last in the dictionary")
    if kind == "num_small":
        return (lambda m: min((x for x in m if isinstance(x, int)), default=None), "the smallest number")
    if kind == "num_large":
        return (lambda m: max((x for x in m if isinstance(x, int)), default=None), "the largest number")


MACHINES = {
    "sort-words-left": [("word_first", "L")],
    "sort-nums-left": [("num_large", "L")],
    "words-left-nums-right": [("word_first", "L"), ("num_small", "R")],
    "nums-left-words-right": [("num_large", "L"), ("word_last", "R")],
    "alt-left": [("word_first", "L"), ("num_large", "L")],
}


def run_machine(inp, spec):
    """each step: take the element chosen by the next picker from the unarranged middle and put it at the
    left or right edge of the middle; returns the list of steps (None if a step would not move anything)."""
    cur, L, R, out = list(inp), 0, 0, []
    i = 0
    while L + R < len(cur):
        mid = cur[L:len(cur) - R]
        kind, side = spec[i % len(spec)]
        pick = picker(kind)[0](mid)
        if pick is None:
            kind, side = spec[(i + 1) % len(spec)]
            pick = picker(kind)[0](mid)
        j = cur.index(pick)
        if (side == "L" and j == L) or (side == "R" and j == len(cur) - R - 1):
            return None  # nothing would move: ambiguous step count
        cur.pop(j)
        if side == "L":
            cur.insert(L, pick)
            L += 1
        else:
            cur.insert(len(cur) - R, pick)
            R += 1
        out.append(list(cur))
        i += 1
        # the last element left in the middle is already placed
        if len(cur) - L - R == 1:
            L += 1
    return out


def fmt(row):
    return " ".join(map(str, row))


def machine_input(rng, spec_name, n_words, n_nums):
    spec = MACHINES[spec_name]
    for _ in range(5000):
        ws = rng.sample(WORDS, n_words)
        ns = rng.sample(range(11, 99), n_nums)
        inp = ws + ns
        rng.shuffle(inp)
        steps = run_machine(inp, spec)
        if steps and len(steps) >= 3:
            return inp, steps
    raise RuntimeError(spec_name)


def describe(spec_name):
    spec = MACHINES[spec_name]
    parts = [f"{picker(k)[1]} goes to the {'left' if s == 'L' else 'right'} end of the part not yet arranged" for k, s in spec]
    return "; then ".join(parts) + ("; the cycle repeats, and once one kind runs out the other continues alone"
                                    if len(spec) > 1 else "; this repeats")


def illus(rng, spec_name, nw, nn):
    inp, steps = machine_input(rng, spec_name, nw, nn)
    return ("A word-and-number arrangement machine rearranges its input one step at a time. An illustration:\n\n"
            f"Input: {fmt(inp)}\n" + "\n".join(f"Step {roman(i + 1)}: {fmt(r)}" for i, r in enumerate(steps)) +
            f"\n\nStep {roman(len(steps))} is the last step for this input.")


def roman(k):
    return ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"][k - 1]


def st(k):
    return f"Step {roman(k)}"


def machine_q(rng, inp, steps, kind):
    n = len(steps)
    if kind == "last":
        key = st(n)
        c = [(st(n + 1), "counted one extra step"), (st(n - 1), "stopped one step early"), (st(len(inp)), "assumed one step per element"),
             (st(max(1, n - 2)), "stopped two steps early"), (st(n + 2), "counted two extra steps")]
        return f"Which step is the last step for this input?", key, c, [f"Steps run until the arrangement is complete: {n} steps."]
    if kind == "elem":
        s = rng.randint(2, n)
        row = steps[s - 1]
        j = rng.randint(1, len(row))
        side = rng.choice(["left", "right"])
        key = row[j - 1] if side == "left" else row[-j]
        prev = steps[s - 2]
        c = [((prev[j - 1] if side == "left" else prev[-j]), "read the previous step"), ((row[-j] if side == "left" else row[j - 1]), "counted from the other end"),
             ((row[j] if side == "left" and j < len(row) else row[j - 2]), "one place off")] + [(x, "not at that place") for x in row]
        return f"In Step {roman(s)}, which element is {nth(j)} from the {side} end?", str(key), [(str(v), e) for v, e in c], \
            [f"Step {roman(s)}: {fmt(row)}."]
    if kind == "which_step":
        s = rng.randint(2, n)
        row = steps[s - 1]
        key = st(s)
        c = [(st(s + 1) if s < n else st(s - 2), "one step off"), (st(s - 1), "one step off"), ("None of the steps", "every arrangement shown is a step"),
             (st(min(n, s + 2)), "two steps off")]
        return f"Which step is the following arrangement?\n\n{fmt(row)}", key, c, [f"Running the rule: Step {roman(s)} = {fmt(row)}."]
    if kind == "between":
        s = rng.randint(2, n)
        row = steps[s - 1]
        a, b = sorted(rng.sample(range(len(row)), 2))
        if b - a < 2:
            return None
        key = b - a - 1
        prev = steps[s - 2]
        pa, pb = sorted((prev.index(row[a]), prev.index(row[b])))
        c = [(pb - pa - 1, "used the previous step"), (key + 1, "counted one of the two elements"), (key + 2, "counted both elements"),
             (max(0, key - 1) if key > 1 else key + 3, "missed one element" if key > 1 else "counted the end elements")]
        return f"In Step {roman(s)}, how many elements are there between {row[a]} and {row[b]}?", key, c, [f"Step {roman(s)}: {fmt(row)}."]


def srm_items():
    rng = random.Random("QRG-MAC-SRM")

    def item(band, level, spec, nw, nn, kinds, tag):
        def go():
            ill = illus(rng, spec, nw, nn)
            inp, steps = machine_input(rng, spec, nw, nn)
            r = machine_q(rng, inp, steps, rng.choice(kinds))
            if not r:
                return False
            q, key, c, why = r
            stem = ill + f"\n\nUsing the same rule, answer the question for this input:\n\nInput: {fmt(inp)}\n\n{q}"
            return mq(SRM, band, level, stem, key, c, [f"Rule from the illustration: {describe(spec)}.",
                                                       "New input, step by step: " + " | ".join(f"{roman(i + 1)}: {fmt(r_)}" for i, r_ in enumerate(steps))] + why,
                      "Find the rule from the illustration, then run it on the new input", "Arranged elements are never moved again.", rule=f"srm-{tag}")
        for _ in range(4):
            loop(go)

    item(1, "L1", "sort-words-left", 5, 0, ["elem"], "words-sort")
    item(1, "L1", "sort-nums-left", 0, 5, ["elem"], "nums-sort")
    item(1, "L2", "words-left-nums-right", 3, 3, ["elem"], "words-nums")
    item(1, "L2", "nums-left-words-right", 3, 3, ["elem", "between"], "nums-words")
    item(2, "L2", "alt-left", 3, 3, ["elem", "between"], "alternate")
    item(2, "L3", "words-left-nums-right", 4, 4, ["elem", "between"], "words-nums-8")
    item(2, "L3", "nums-left-words-right", 4, 4, ["elem", "between"], "nums-words-8")
    item(2, "L3", "alt-left", 4, 3, ["between", "elem"], "alternate-7")
    sets(SRM, rng, 3, [("words-left-nums-right", 4, 4, ["elem", "between", "elem", "between"]),
                       ("alt-left", 4, 4, ["between", "elem", "elem", "between"])], "SRM")


def stc_items():
    rng = random.Random("QRG-MAC-STC")

    def item(band, level, spec, nw, nn, kinds, tag):
        def go():
            ill = illus(rng, spec, nw, nn)
            inp, steps = machine_input(rng, spec, nw, nn)
            r = machine_q(rng, inp, steps, rng.choice(kinds))
            if not r:
                return False
            q, key, c, why = r
            stem = ill + f"\n\nUsing the same rule, answer the question for this input:\n\nInput: {fmt(inp)}\n\n{q}"
            return mq(STC, band, level, stem, key, c, [f"Rule from the illustration: {describe(spec)}.",
                                                       "New input, step by step: " + " | ".join(f"{roman(i + 1)}: {fmt(r_)}" for i, r_ in enumerate(steps))] + why,
                      "Run the rule step by step and count", "Stop counting when nothing is left to arrange.", rule=f"stc-{tag}")
        for _ in range(4):
            loop(go)

    item(1, "L1", "sort-words-left", 5, 0, ["last"], "last-words")
    item(1, "L1", "sort-nums-left", 0, 5, ["which_step"], "which-step-nums")
    item(1, "L2", "words-left-nums-right", 3, 3, ["last"], "last-mixed")
    item(1, "L2", "nums-left-words-right", 3, 3, ["which_step"], "which-step-mixed")
    item(2, "L2", "alt-left", 3, 3, ["last", "which_step"], "alternate")
    item(2, "L3", "words-left-nums-right", 4, 4, ["last"], "last-8")
    item(2, "L3", "nums-left-words-right", 4, 4, ["which_step"], "which-step-8")
    item(2, "L3", "alt-left", 4, 3, ["last", "which_step"], "alternate-7")
    sets(STC, rng, 3, [("nums-left-words-right", 4, 4, ["last", "which_step", "elem", "between"]),
                       ("alt-left", 4, 4, ["which_step", "last", "between", "elem"])], "STC")


def sets(M, rng, band, plans, code):
    for si, (spec, nw, nn, kinds) in enumerate(plans):
        for _ in range(400):
            ill = illus(rng, spec, nw, nn)
            inp, steps = machine_input(rng, spec, nw, nn)
            qs = [machine_q(rng, inp, steps, k) for k in kinds]
            if any(q is None for q in qs) or len({q[0] for q in qs}) < 4:
                continue
            qs = [(q, str(key), [(str(v), e) for v, e in c], why) for q, key, c, why in qs]
            head = ill + f"\n\nUsing the same rule, answer the questions for this input:\n\nInput: {fmt(inp)}"
            if not all(clean_ok(M, head + f"\n\n{q}", key, c) for q, key, c, _ in qs):
                continue  # a closed option vocabulary echoes: fresh input, whole set
            for q, key, c, why in qs:
                X.mcq(M, band, "L4", head + f"\n\n{q}", key, c,
                      [f"Rule from the illustration: {describe(spec)}.",
                       "New input, step by step: " + " | ".join(f"{roman(i + 1)}: {fmt(r_)}" for i, r_ in enumerate(steps))] + why,
                      "Find the rule, run it once on the new input, then read every answer from the steps",
                      "Arranged elements are never moved again.", group=f"QRGMAC-{code}-{si + 1:02d}")
            break
        else:
            raise RuntimeError(code)


def clean_ok(micro, stem, key, cands):
    """True if mcq(clean) will find a distractor set that clears the novelty gate."""
    seen, pool = {key}, []
    for v, _ in cands:
        if v not in seen:
            seen.add(v)
            pool.append(v)
    return any(not X.echo(micro, stem, [key, *c]) for c in itertools.combinations(pool, 3))


arm_items()
sgn_items()
srm_items()
stc_items()
X.finish()
