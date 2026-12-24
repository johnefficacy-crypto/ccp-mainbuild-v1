"""QRE-MSS-A part 1: Algebra (40); Matrices and Determinants (20)."""
from itertools import combinations, permutations, product
from math import comb, factorial

import sympy as sp
from sympy import I, Matrix, Rational as R, expand, log, sqrt

x, y, a, b, n = sp.symbols("x y a b n")
w = sp.exp(2 * sp.pi * I / 3)


def pick(d):
    return lambda o: d[o]


def ints(s):
    return {int(v) for v in s.strip("{}").split(",")}


def pairs(s):
    return {tuple(map(int, v.split(","))) for v in s.strip("{}()").replace(" ", "").split("),(")}


def interval(s):
    """'−3 < x < 5' style text -> sympy set."""
    s = s.replace("−", "-")
    if " or " in s:
        l, r = s.split(" or ")
        return interval(l) + interval(r)
    ops = {"<": lambda p, q: p < q, "≤": lambda p, q: p <= q, ">": lambda p, q: p > q, "≥": lambda p, q: p >= q}
    t = s.split()
    X = sp.Symbol("x", real=True)
    v = [X if i == "x" else sp.Rational(i) for i in t[::2]]
    out = sp.S.Reals
    for i, op in enumerate(t[1::2]):
        out = out & sp.solveset(ops[op](v[i], v[i + 1]), X, sp.S.Reals)
    return out


def mat(s):
    return Matrix([[sp.sympify(v.replace("−", "-")) for v in r.split()] for r in s.strip("[]").split(";")])


def add_all(k):
    # ───────────────────────── Algebra ─────────────────────────
    k.mt("mss-sets-operations")
    k.e("How many subsets does the set {p, q, r, s, t} have?", "32",
        ["25 :: squares the number of elements", "10 :: counts only the subsets with two elements",
         "31 :: leaves out one subset, as if finding proper subsets"],
        ["Each of the 5 elements is either in or out of a subset.", "Number of subsets = 2⁵ = 32."],
        c=sum(1 for r in range(6) for _ in combinations("pqrst", r)), f="Number of subsets = 2ⁿ")
    U = range(1, 61)
    k.m("How many integers from 1 to 60 are divisible by 3 or by 5?", "28",
        ["32 :: adds the two counts without removing the multiples of 15", "24 :: removes the multiples of 15 twice",
         "4 :: counts only the multiples of both 3 and 5"],
        ["Multiples of 3: 20; multiples of 5: 12; multiples of 15: 4.", "Union = 20 + 12 − 4 = 28."],
        c=sum(1 for i in U if i % 3 == 0 or i % 5 == 0), f="n(A ∪ B) = n(A) + n(B) − n(A ∩ B)")
    k.m("In a group of 80 cadets, 45 swim, 38 row and 12 do neither. How many cadets do both?", "15",
        ["3 :: ignores the 12 cadets who do neither", "27 :: adds the 12 cadets who do neither to the correct answer",
         "30 :: counts the cadets who only swim"],
        ["Cadets who do at least one = 80 − 12 = 68.", "Both = 45 + 38 − 68 = 15."],
        c=45 + 38 - (80 - 12), f="n(A ∩ B) = n(A) + n(B) − n(A ∪ B)")
    # 100 readers: A 50 B 45 C 40 AB 20 BC 15 CA 18 ABC 8
    k.h("In a survey of 100 people, 50 read paper A, 45 read B and 40 read C. 20 read both A and B, 15 both B and C, "
        "18 both C and A, and 8 read all three. How many read exactly one paper?", "53",
        ["90 :: finds those who read at least one paper", "29 :: finds those who read exactly two papers",
         "82 :: subtracts each overlap only once from the total of 135"],
        ["Only A = 50 − 20 − 18 + 8 = 20.", "Only B = 45 − 20 − 15 + 8 = 18.", "Only C = 40 − 15 − 18 + 8 = 15.",
         "Exactly one = 20 + 18 + 15 = 53."],
        c=(50 + 45 + 40) - 2 * (20 + 15 + 18) + 3 * 8)

    k.mt("mss-de-morgan")
    U = set(range(1, 11)); A = {2, 4, 6, 8}; B = {1, 2, 3, 4}
    k.e("Let U = {1, 2, …, 10}, A = {2, 4, 6, 8} and B = {1, 2, 3, 4}. What is (A ∪ B)′?", "{5, 7, 9, 10}",
        ["{1, 3, 5, 6, 7, 8, 9, 10} :: this is (A ∩ B)′", "{2, 4} :: this is A ∩ B", "{1, 2, 3, 4, 6, 8} :: this is A ∪ B"],
        ["A ∪ B = {1, 2, 3, 4, 6, 8}.", "Its complement is {5, 7, 9, 10}, which equals A′ ∩ B′ by De Morgan's law."],
        p=lambda o: ints(o) == U - (A | B) == (U - A) & (U - B), f="(A ∪ B)′ = A′ ∩ B′")
    S = [1, 2, 3, 4]
    R1 = {"R₁ = {(1, 1), (2, 2), (3, 3), (4, 4), (1, 2), (2, 1)}": 0, "R₂ = {(1, 1), (2, 2), (3, 3), (1, 2), (2, 1)}": 0,
          "R₃ = {(1, 1), (2, 2), (3, 3), (4, 4), (1, 2)}": 0,
          "R₄ = {(1, 1), (2, 2), (3, 3), (4, 4), (1, 2), (2, 1), (2, 3), (3, 2)}": 0}

    def equiv(o):
        r = pairs(o.split("= ")[1])
        return (all((i, i) in r for i in S) and all((q, p) in r for p, q in r)
                and all((p, s) in r for p, q in r for q2, s in r if q == q2))
    ks = list(R1)
    k.m("Which of these relations on {1, 2, 3, 4} is an equivalence relation?", ks[0],
        [f"{ks[1]} :: not reflexive, because (4, 4) is missing", f"{ks[2]} :: not symmetric, because (2, 1) is missing",
         f"{ks[3]} :: not transitive, because (1, 2) and (2, 3) are present but (1, 3) is not"],
        ["R₁ contains every (a, a), so it is reflexive.", "(1, 2) and (2, 1) occur together, so it is symmetric.",
         "It is transitive, with classes {1, 2}, {3} and {4}."], p=equiv,
        trap="Check all three properties; a relation that fails only one of them is not an equivalence relation.")
    k.h("A has 3 elements and B has 2 elements. How many non-empty relations are there from A to B?", "63",
        ["64 :: includes the empty relation", "8 :: counts the functions from A to B", "35 :: uses 6² − 1 instead of 2⁶ − 1"],
        ["A × B has 3 × 2 = 6 ordered pairs.", "A relation is any subset of A × B, so there are 2⁶ = 64.",
         "Removing the empty relation leaves 63."],
        c=sum(1 for r in product([0, 1], repeat=len(list(product("abc", "xy")))) if any(r)), f="Number of relations = 2^(mn)")

    k.mt("mss-representation")
    k.e("Which number lies between √2 and √3 on the number line?", "1.6",
        ["1.4 :: 1.4² = 1.96, which is less than 2", "1.75 :: 1.75² = 3.0625, which is more than 3",
         "1.8 :: 1.8² = 3.24, which is more than 3"],
        "Squaring keeps the order of positive numbers, so the square must lie between 2 and 3. Here 1.6² = 2.56 does.",
        p=lambda o: 2 < R(o) ** 2 < 3)
    k.m("P and Q represent −7/2 and 5/4 on the number line. Which number does the midpoint of PQ represent?", "−9/8",
        ["−9/4 :: adds the two numbers but does not halve the sum", "19/8 :: halves the distance PQ instead of the sum",
         "9/8 :: drops the negative sign"],
        ["Sum = −14/4 + 5/4 = −9/4.", "Midpoint = half of −9/4 = −9/8."], c=(R(-7, 2) + R(5, 4)) / 2)
    k.h("The points x on the number line whose distance from 2 is less than twice their distance from −1 satisfy which condition?",
        "x < −4 or x > 0", ["−4 < x < 0 :: reverses the inequality after squaring", "x > 0 :: misses the points to the left of −4",
                            "x < 0 or x > 4 :: factorises 3x² + 12x as 3x(x − 4)"],
        ["The condition is |x − 2| < 2|x + 1|.", "Squaring: x² − 4x + 4 < 4x² + 8x + 4, so 3x² + 12x > 0.",
         "3x(x + 4) > 0 gives x < −4 or x > 0."],
        p=lambda o: all((v in interval(o)) == (abs(v - 2) < 2 * abs(v + 1)) for v in [R(i, 4) for i in range(-40, 41)]))

    k.mt("mss-complex")
    k.e("What is the value of i³⁸ + i⁴⁰?", "0", ["2 :: takes i³⁸ as 1", "−2 :: takes i⁴⁰ as −1", "1 − i :: takes i³⁸ as i³"],
        ["38 = 4 × 9 + 2, so i³⁸ = i² = −1.", "40 = 4 × 10, so i⁴⁰ = 1.", "Sum = −1 + 1 = 0."], c=I**38 + I**40, cx=True)
    k.m("What is (3 + 2i)/(1 − i) in the form a + bi?", "1/2 + 5i/2",
        ["5/2 − i/2 :: multiplies the numerator by 1 − i instead of its conjugate", "1 + 5i :: forgets to divide by 2",
         "1/2 − 5i/2 :: changes the sign of the imaginary part"],
        ["Multiply above and below by the conjugate 1 + i.", "Numerator: (3 + 2i)(1 + i) = 1 + 5i; denominator: 1² + 1² = 2.",
         "The value is 1/2 + 5i/2."], c=(3 + 2 * I) / (1 - I), cx=True)
    k.m("If ω is a complex cube root of unity, what is (1 + ω − ω²)³?", "−8",
        ["8 :: loses the negative sign of −2ω²", "0 :: uses 1 + ω + ω² = 0 without noticing the minus sign",
         "−2 :: does not cube the factor 2"],
        ["1 + ω + ω² = 0, so 1 + ω = −ω².", "The bracket is −2ω².", "Its cube is −8ω⁶ = −8."],
        c=sp.simplify(expand((1 + w - w**2) ** 3, complex=True)), f="1 + ω + ω² = 0, ω³ = 1")
    X, Y = sp.symbols("X Y", real=True)
    z = X + I * Y
    circ = sp.expand(sp.expand_complex(4 * (z + 1) * sp.conjugate(z + 1) - (z - 2) * sp.conjugate(z - 2)) / 3)
    assert sp.expand(circ - (X**2 + Y**2 + 4 * X)) == 0
    k.h("z is a complex number with |z − 2| = 2|z + 1|. On the Argand plane z describes a circle of which radius?", "2",
        ["4 :: takes the constant term of the completed square without its root", "1 :: halves the coefficient of x twice",
         "√2 :: takes the root of the radius"],
        ["Squaring: (x − 2)² + y² = 4[(x + 1)² + y²].", "This simplifies to x² + y² + 4x = 0.",
         "(x + 2)² + y² = 4, a circle of radius 2."], c=sqrt((R(4, 2)) ** 2 - 0))

    k.mt("mss-binary")
    k.e("What is the decimal value of the binary number 110101?", "53",
        ["43 :: reads the digits from the wrong end", "52 :: misses the units digit", "37 :: misses the digit in the 16s place"],
        "110101 = 32 + 16 + 0 + 4 + 0 + 1 = 53.", c=int("110101", 2))
    k.m("What is the sum of the binary numbers 10111 and 1101?", "100100",
        ["100010 :: loses a carry", "11100 :: adds without the final carries", "101000 :: carries one place too far"],
        ["10111 = 23 and 1101 = 13.", "23 + 13 = 36 = 32 + 4.", "In binary this is 100100."],
        c=format(0b10111 + 0b1101, "b"))
    k.h("What is the binary form of the decimal number 13.625?", "1101.101",
        ["1101.110 :: places the last two fractional digits wrongly", "1011.101 :: writes 11 for the whole part",
         "1101.011 :: converts .375 instead of .625"],
        ["13 = 8 + 4 + 1 = 1101.", "0.625 × 2 = 1.25, 0.25 × 2 = 0.5 and 0.5 × 2 = 1.0 give the digits 1, 0, 1.",
         "So 13.625 = 1101.101."],
        p=lambda o: int(o.split(".")[0], 2) + R(int(o.split(".")[1], 2), 2 ** len(o.split(".")[1])) == R("13.625"))

    k.mt("mss-arithmetic-geometric")
    k.e("The 4th term of an AP is 14 and the 9th term is 34. What is the 15th term?", "58",
        ["62 :: finds the 16th term", "54 :: finds the 14th term", "60 :: multiplies the common difference 4 by 15"],
        ["5d = 34 − 14 = 20, so d = 4.", "First term = 14 − 3 × 4 = 2.", "15th term = 2 + 14 × 4 = 58."],
        c=(14 - 3 * R(20, 5)) + 14 * R(20, 5), f="aₙ = a + (n − 1)d")
    k.m("The arithmetic mean of two positive numbers is 10 and their geometric mean is 8. What is their harmonic mean?", "6.4",
        ["9 :: averages the two given means", "12.5 :: computes AM²/GM", "0.8 :: computes GM/AM only"],
        ["For two positive numbers, GM² = AM × HM.", "HM = 64/10 = 6.4."], c=R(64, 10), f="GM² = AM × HM")
    k.m("An infinite GP has first term 12 and sum 18. What is its common ratio?", "1/3",
        ["2/3 :: gives 1 − r instead of r", "3/2 :: divides the sum by the first term", "1/2 :: takes the ratio as 6/12"],
        ["12/(1 − r) = 18, so 1 − r = 2/3.", "r = 1/3."], c=sp.solve(12 / (1 - x) - 18, x)[0], f="S∞ = a/(1 − r), |r| < 1")
    k.h("What is the sum of the first 10 terms of the series 1·2 + 2·3 + 3·4 + … ?", "440",
        ["385 :: sums only the squares", "330 :: stops one term early", "495 :: adds the sum of 1 to 10 twice"],
        ["The rth term is r(r + 1) = r² + r.", "Σr² = 385 and Σr = 55 for r = 1 to 10.", "The sum is 385 + 55 = 440."],
        c=sum(r * (r + 1) for r in range(1, 11)), f="Σr(r + 1) = n(n + 1)(n + 2)/3")

    k.mt("mss-quadratic")
    k.e("What are the roots of 2x² − 7x + 3 = 0?", "3 and 1/2",
        ["−3 and −1/2 :: reverses both signs", "3/2 and 1 :: splits the constant term wrongly", "6 and 1 :: factorises x² − 7x + 6 instead"],
        ["2x² − 7x + 3 = (2x − 1)(x − 3).", "So x = 1/2 or x = 3."],
        p=lambda o: {sp.Rational(v.replace("−", "-")) for v in o.split(" and ")} == set(sp.solve(2 * x**2 - 7 * x + 3, x)))
    k.m("If α and β are the roots of x² − 5x + 3 = 0, what is α² + β²?", "19",
        ["25 :: squares the sum but does not subtract 2αβ", "31 :: adds 2αβ instead of subtracting it", "22 :: subtracts αβ only once"],
        ["α + β = 5 and αβ = 3.", "α² + β² = 5² − 2 × 3 = 19."],
        c=sp.simplify(sum(r**2 for r in sp.solve(x**2 - 5 * x + 3, x))), f="α² + β² = (α + β)² − 2αβ")
    k.m("For which values of k does x² + kx + 9 = 0 have equal roots?", "k = 6 or k = −6",
        ["k = 6 only :: takes only the positive square root", "k = 3 or k = −3 :: uses k² = 9 instead of k² = 36",
         "k = 9 or k = −9 :: confuses k with the constant term"],
        ["Equal roots need discriminant k² − 36 = 0.", "So k = 6 or k = −6."],
        p=lambda o: {int(v.replace("−", "-").replace("only", "")) for v in o.replace("k = ", "").split(" or ")}
        == set(sp.solve(a**2 - 36, a)), f="Discriminant = b² − 4ac")
    s1, p1 = R(4, 2), R(1, 2)
    k.h("α and β are the roots of 2x² − 4x + 1 = 0. Which equation has roots 1/α and 1/β?", "x² − 4x + 2 = 0",
        ["2x² + 4x + 1 = 0 :: only changes the sign of the roots", "x² + 4x + 2 = 0 :: gets the sign of the sum wrong",
         "x² − 2x + 4 = 0 :: interchanges the new sum and product"],
        ["α + β = 2 and αβ = 1/2.", "Sum of the new roots = (α + β)/αβ = 4; product = 1/αβ = 2.", "The equation is x² − 4x + 2 = 0."],
        p=lambda o: all(sp.simplify(_poly(o).subs(x, 1 / r)) == 0 for r in sp.solve(2 * x**2 - 4 * x + 1, x)))

    k.mt("mss-linear-inequations")
    k.e("Which point satisfies the inequation 2x + 3y < 12?", "(2, 2)",
        ["(3, 2) :: gives exactly 12, which is not less than 12", "(0, 5) :: gives 15", "(5, 1) :: gives 13"],
        "At (2, 2), 2x + 3y = 4 + 6 = 10, which is less than 12. The boundary line itself is not included.",
        p=lambda o: (lambda q: 2 * q[0] + 3 * q[1] < 12)(eval(o)))
    k.m("On a graph, the solution set of x ≥ 0, y ≥ 0 and x + y ≤ 6 is a triangular region. What is its area in square units?", "18",
        ["36 :: forgets the factor one half", "12 :: adds the two sides of length 6", "9 :: halves the area once too often"],
        ["The corners are (0, 0), (6, 0) and (0, 6).", "Area = ½ × 6 × 6 = 18."],
        c=sp.Triangle((0, 0), (6, 0), (0, 6)).area)

    def corner():
        pts = []
        L = [(1, 2, 10), (3, 1, 15), (1, 0, 0), (0, 1, 0)]
        for (p, q, r), (s, t, u) in combinations(L, 2):
            m = Matrix([[p, q], [s, t]])
            if m.det():
                v = m.solve(Matrix([r, u]))
                if v[0] >= 0 and v[1] >= 0 and v[0] + 2 * v[1] <= 10 and 3 * v[0] + v[1] <= 15:
                    pts.append(tuple(v))
        return pts
    k.h("What is the greatest value of 3x + 4y subject to x + 2y ≤ 10, 3x + y ≤ 15, x ≥ 0 and y ≥ 0?", "24",
        ["20 :: uses the corner (0, 5)", "15 :: uses the corner (5, 0)", "30 :: uses (10, 0), which breaks 3x + y ≤ 15"],
        ["The lines x + 2y = 10 and 3x + y = 15 meet at (4, 3).", "The corners are (0, 0), (5, 0), (4, 3) and (0, 5).",
         "3x + 4y takes the values 0, 15, 24 and 20, so the greatest is 24."], c=max(3 * p + 4 * q for p, q in corner()))

    k.mt("mss-permutation")
    k.e("In how many ways can the letters of the word CADET be arranged?", "120",
        ["25 :: squares the number of letters", "60 :: divides by 2 although no letter repeats", "24 :: uses 4! instead of 5!"],
        "The 5 letters are all different, so the number of arrangements is 5! = 120.", c=len(set(permutations("CADET"))))
    k.m("How many different arrangements are there of the letters of the word BALLOON?", "1260",
        ["5040 :: ignores the repeated letters", "2520 :: allows for only one of the two repeated letters",
         "630 :: divides by 2! once too often"],
        ["There are 7 letters, with L twice and O twice.", "Arrangements = 7!/(2! × 2!) = 5040/4 = 1260."],
        c=len(set(permutations("BALLOON"))), f="n!/(p! q!)")
    k.m("A team of 5 is chosen from 6 men and 4 women. In how many ways can it have exactly 2 women?", "120",
        ["26 :: adds the two selections instead of multiplying", "252 :: chooses any 5 of the 10 people", "240 :: treats the order of the two women as important"],
        ["Choose 2 women from 4: 6 ways.", "Choose 3 men from 6: 20 ways.", "Total = 6 × 20 = 120."],
        c=sum(1 for t in combinations("MMMMMMWWWW", 5) if t.count("W") == 2), f="ⁿCᵣ = n!/(r!(n − r)!)")
    k.h("How many 4-digit even numbers with no repeated digit can be formed from the digits 0, 1, 2, 3, 4 and 5?", "156",
        ["180 :: allows 0 as the first digit", "60 :: counts only the numbers ending in 0", "96 :: leaves out the numbers ending in 0"],
        ["Ending in 0: 5 × 4 × 3 = 60 numbers.", "Ending in 2 or 4: the first digit has 4 choices (not 0), then 4 and 3, so 2 × 48 = 96.",
         "Total = 60 + 96 = 156."],
        c=sum(1 for t in permutations(range(6), 4) if t[0] and t[3] % 2 == 0))

    k.mt("mss-binomial-theorem")
    k.e("What is the coefficient of x³ in the expansion of (1 + x)⁷?", "35",
        ["21 :: gives the coefficient of x²", "210 :: uses ⁷P₃ instead of ⁷C₃", "7 :: gives the coefficient of x"],
        "The coefficient of x³ is ⁷C₃ = (7 × 6 × 5)/(3 × 2 × 1) = 35.", c=expand((1 + x) ** 7).coeff(x, 3), f="Tᵣ₊₁ = ⁿCᵣ aⁿ⁻ʳ bʳ")
    k.e("How many terms are there in the expansion of (2x − 3y)¹², after like terms are collected?", "13",
        ["12 :: takes the index itself", "24 :: doubles the index because there are two variables", "11 :: subtracts 1 instead of adding 1"],
        "The expansion of (a + b)ⁿ has n + 1 terms, so here there are 12 + 1 = 13.", c=len(expand((2 * x - 3 * y) ** 12).args))
    k.m("What is the term independent of x in the expansion of (x + 2/x)⁶?", "160",
        ["20 :: leaves out the factor 2³", "240 :: takes the wrong value of r", "64 :: takes only 2⁶"],
        ["Tᵣ₊₁ = ⁶Cᵣ x⁶⁻ʳ (2/x)ʳ = ⁶Cᵣ 2ʳ x⁶⁻²ʳ.", "6 − 2r = 0 gives r = 3.", "The term is 20 × 8 = 160."],
        c=expand((x + 2 / x) ** 6).coeff(x, 0))
    k.h("What is the remainder when 7¹⁰⁰ is divided by 48?", "1",
        ["7 :: this is the remainder for an odd power of 7", "0 :: assumes 48 divides the power", "47 :: takes 49 as −1 more than a multiple of 48"],
        ["7¹⁰⁰ = 49⁵⁰ = (1 + 48)⁵⁰.", "Every term of the binomial expansion after the first contains the factor 48.", "So the remainder is 1."],
        c=pow(7, 100, 48))

    k.mt("mss-logarithms")
    k.e("What is the value of log₂ 32 + log₃ 27?", "8",
        ["15 :: multiplies the two logarithms", "2 :: subtracts instead of adding", "59 :: adds the numbers 32 and 27"],
        "log₂ 32 = 5 because 2⁵ = 32, and log₃ 27 = 3 because 3³ = 27. The sum is 8.", c=log(32, 2) + log(27, 3))
    k.m("If log₁₀ 2 = 0.3010, how many digits does 2⁵⁰ have?", "16",
        ["15 :: takes the characteristic without adding 1", "17 :: adds 2 to the characteristic", "50 :: takes the index as the number of digits"],
        ["log₁₀ 2⁵⁰ = 50 × 0.3010 = 15.05.", "The characteristic is 15, so the number has 15 + 1 = 16 digits."],
        c=len(str(2**50)), f="Number of digits = characteristic + 1")
    k.h("If log₂ x + log₂ (x − 2) = 3, what is the value of x?", "4",
        ["−2 :: solves the quadratic but gives a negative argument to the logarithm", "5 :: solves 2x − 2 = 8 by adding the arguments",
         "8 :: takes x itself as 2³"],
        ["x(x − 2) = 2³ = 8, so x² − 2x − 8 = 0.", "(x − 4)(x + 2) = 0 gives x = 4 or x = −2.", "x must exceed 2, so x = 4."],
        c=[r for r in sp.solve(x * (x - 2) - 8, x) if r > 2][0])
    k.h("What is the value of (log₃ 4)(log₄ 5)(log₅ 6)(log₆ 7)(log₇ 8)(log₈ 9)?", "2",
        ["1 :: cancels every factor completely", "3 :: gives the ratio 9/3", "9 :: gives the last argument"],
        ["Write each factor as a ratio, such as log₃ 4 = log 4/log 3.", "The product telescopes to log 9/log 3.", "This is log₃ 9 = 2."],
        c=sp.simplify(sp.prod([log(i + 1) / log(i) for i in range(3, 9)]).subs(log(9), 2 * log(3))), f="logₐ b × log_b c = logₐ c")

    # ───────────────── Matrices and Determinants (6/8/6) ─────────────────
    k.mt("mss-types-of-matrices")
    k.e("A is a 3 × 4 matrix and B is a 4 × 2 matrix. What is the order of AB?", "3 × 2",
        ["4 × 4 :: keeps the inner orders instead of the outer ones", "2 × 3 :: gives the order of the transpose of AB", "3 × 4 :: gives the order of A"],
        "AB is defined because A has 4 columns and B has 4 rows. It has the rows of A and the columns of B, so its order is 3 × 2.",
        c="{} × {}".format(*(sp.zeros(3, 4) * sp.zeros(4, 2)).shape))
    k.e("Matrices are written row by row, with rows separated by semicolons. Which matrix is skew-symmetric?", "[0 5; −5 0]",
        ["[0 5; 5 0] :: this is symmetric", "[1 5; −5 1] :: its diagonal entries are not zero", "[5 0; 0 −5] :: this is a diagonal matrix, so it is symmetric"],
        "A skew-symmetric matrix satisfies A′ = −A, so its diagonal entries are 0 and opposite entries differ in sign. Only [0 5; −5 0] does this.",
        p=lambda o: mat(o).T == -mat(o))
    A1 = Matrix([[1, 2], [0, 3]])
    k.m("If A = [1 2; 0 3], with rows separated by semicolons, what is A²?", "[1 8; 0 9]",
        ["[1 4; 0 9] :: squares each entry separately", "[2 4; 0 6] :: doubles A instead of squaring it", "[1 6; 0 9] :: drops the 1 × 2 part of the top-right entry"],
        ["Top row: [1×1 + 2×0, 1×2 + 2×3] = [1, 8].", "Bottom row: [0, 0×2 + 3×3] = [0, 9].", "So A² = [1 8; 0 9]."], p=lambda o: mat(o) == A1**2)
    k.m("A = [2 3; −1 4], with rows separated by semicolons, is written as P + Q with P symmetric and Q skew-symmetric. What is P?",
        "[2 1; 1 4]", ["[0 2; −2 0] :: this is the skew-symmetric part Q", "[4 2; 2 8] :: this is A + A′, not halved", "[2 −1; 3 4] :: this is the transpose of A"],
        ["P = ½(A + A′).", "A + A′ = [4 2; 2 8].", "So P = [2 1; 1 4]."],
        p=lambda o: mat(o) == (Matrix([[2, 3], [-1, 4]]) + Matrix([[2, 3], [-1, 4]]).T) / 2, f="A = ½(A + A′) + ½(A − A′)")
    N = Matrix([[1, 1], [0, 1]])
    k.h("If A = [1 1; 0 1], with rows separated by semicolons, what is the sum of all the entries of A + A² + A³ + … + A²⁰?", "250",
        ["230 :: starts the powers from A⁰ and stops at A¹⁹", "210 :: adds only the top-right entries", "60 :: takes every power as equal to A"],
        ["Aⁿ = [1 n; 0 1], so its entries add up to n + 2.", "Sum from n = 1 to 20 of (n + 2) = 210 + 40.", "The total is 250."],
        c=sum(sum(N**i) for i in range(1, 21)))

    k.mt("mss-determinants")
    k.e("What is the value of the determinant with rows (4, 3) and (2, 5)?", "14",
        ["26 :: adds the two products", "−14 :: subtracts in the wrong order", "2 :: multiplies along the rows"],
        "The determinant is 4 × 5 − 3 × 2 = 20 − 6 = 14.", c=Matrix([[4, 3], [2, 5]]).det(), f="ad − bc")
    k.m("A is a 3 × 3 matrix with determinant 5. What is the determinant of 2A?", "40",
        ["10 :: takes out the factor 2 only once", "20 :: takes out the factor 2 twice, as for a 2 × 2 matrix", "30 :: multiplies by 2 × 3"],
        ["Each of the 3 rows of 2A has a factor 2.", "det(2A) = 2³ × 5 = 40."], c=(2 * sp.diag(5, 1, 1)).det(), f="det(kA) = kⁿ det A")
    k.m("For which value of x is the determinant with rows (1, 2, 3), (4, x, 6) and (7, 8, 9) equal to zero?", "5",
        ["0 :: assumes a zero entry makes the determinant zero", "6 :: copies the neighbouring entry", "−5 :: makes a sign error in the expansion"],
        ["Expanding: 1(9x − 48) − 2(36 − 42) + 3(32 − 7x) = 0.", "9x − 48 + 12 + 96 − 21x = 60 − 12x = 0.", "So x = 5."],
        c=sp.solve(Matrix([[1, 2, 3], [4, x, 6], [7, 8, 9]]).det(), x)[0])
    d3 = sp.factor(Matrix([[1, a, a**2], [1, b, b**2], [1, y, y**2]]).det())
    D3 = Matrix([[1, 2, 4], [1, 5, 25], [1, 9, 81]]).det()
    assert D3 == d3.subs({a: 2, b: 5, y: 9})
    k.h("What is the value of the determinant with rows (1, 2, 4), (1, 5, 25) and (1, 9, 81)?", "84",
        ["−84 :: takes one of the three differences in the wrong order", "90 :: uses the product 2 × 5 × 9", "14 :: adds the three differences"],
        ["Each row has the form (1, a, a²) with a = 2, 5, 9.", "Its value is (5 − 2)(9 − 5)(9 − 2).", "This is 3 × 4 × 7 = 84."],
        c=D3, f="Rows (1, a, a²), (1, b, b²), (1, c, c²): (b − a)(c − b)(c − a)")
    M4 = Matrix([[a + 1, 1, 1], [1, a + 1, 1], [1, 1, a + 1]])
    k.h("What is the determinant with rows (a + 1, 1, 1), (1, a + 1, 1) and (1, 1, a + 1)?", "a²(a + 3)",
        ["a³ :: leaves out the contribution of the 1s", "a(a + 3) :: takes out one factor of a too few", "(a + 1)³ :: multiplies the diagonal entries only"],
        ["Adding all rows to the first makes it (a + 3) times (1, 1, 1).", "Subtracting that row of 1s from the others leaves a on the diagonal twice.",
         "The value is a²(a + 3)."], c=M4.det())

    k.mt("mss-adjoint")
    M5 = Matrix([[3, 5], [1, 2]])
    k.e("What is the adjoint of A = [3 5; 1 2], with rows separated by semicolons?", "[2 −5; −1 3]",
        ["[2 5; 1 3] :: swaps the diagonal but keeps the other signs", "[3 1; 5 2] :: this is the transpose", "[−3 5; 1 −2] :: changes the signs of the wrong entries"],
        "For a 2 × 2 matrix, swap the diagonal entries and change the signs of the other two. This gives [2 −5; −1 3].",
        p=lambda o: mat(o) == M5.adjugate())
    k.e("For which value of k does the matrix [k 6; 2 3], with rows separated by semicolons, have no inverse?", "4",
        ["−4 :: makes a sign error in the determinant", "9 :: solves k = 6 + 3", "1 :: divides 6 by 6"],
        "A square matrix has no inverse when its determinant is zero. Here 3k − 12 = 0, so k = 4.", c=sp.solve(Matrix([[x, 6], [2, 3]]).det(), x)[0])
    M6 = Matrix([[4, 7], [2, 6]])
    k.m("What is the inverse of [4 7; 2 6], with rows separated by semicolons?", "[3/5 −7/10; −1/5 2/5]",
        ["[6 −7; −2 4] :: this is the adjoint, not divided by the determinant", "[2/5 −7/10; −1/5 3/5] :: does not swap the diagonal entries",
         "[3/5 7/10; 1/5 2/5] :: does not change the signs off the diagonal"],
        ["Determinant = 24 − 14 = 10.", "Adjoint = [6 −7; −2 4].", "Dividing by 10 gives [3/5 −7/10; −1/5 2/5]."],
        p=lambda o: mat(o) * M6 == sp.eye(2), f="A⁻¹ = adj A/det A")
    k.m("A is a 3 × 3 matrix with determinant 4. What is the determinant of adj A?", "16",
        ["4 :: assumes A and adj A have the same determinant", "64 :: uses the power 3 instead of 2", "1/4 :: gives the determinant of A⁻¹"],
        ["det(adj A) = (det A)ⁿ⁻¹ for an n × n matrix.", "Here it is 4² = 16."], c=sp.diag(4, 1, 1).adjugate().det(), f="det(adj A) = (det A)ⁿ⁻¹")
    M7 = Matrix([[2, 1], [3, 4]])
    pq = sp.solve(list(M7**2 + x * M7 + y * sp.eye(2)), [x, y])
    Minv = M7.inv()
    AB = sp.solve(list(Minv - x * sp.eye(2) - y * M7), [x, y])
    k.h("A = [2 1; 3 4], with rows separated by semicolons, satisfies A² − 6A + 5I = O. Which expression equals A⁻¹?", "(6I − A)/5",
        ["(A − 6I)/5 :: has the opposite sign", "(6I + A)/5 :: adds A instead of subtracting it", "6I − A :: forgets to divide by 5"],
        ["Multiply A² − 6A + 5I = O by A⁻¹: A − 6I + 5A⁻¹ = O.", "So 5A⁻¹ = 6I − A and A⁻¹ = (6I − A)/5."],
        p=lambda o: {"(6I − A)/5": (6 * sp.eye(2) - M7) / 5, "(A − 6I)/5": (M7 - 6 * sp.eye(2)) / 5, "(6I + A)/5": (6 * sp.eye(2) + M7) / 5,
                     "6I − A": 6 * sp.eye(2) - M7}[o] == Minv and pq == {x: -6, y: 5} and AB == {x: R(6, 5), y: R(-1, 5)})

    k.mt("mss-solution-of-linear")
    sol = sp.solve([2 * x + 3 * y - 13, 5 * x - y - 7], [x, y])
    k.m("By Cramer's rule, x = D₁/D for the system 2x + 3y = 13, 5x − y = 7. What are D and D₁?", "D = −17, D₁ = −34",
        ["D = 13, D₁ = −34 :: adds 15 instead of subtracting it in D", "D = −17, D₁ = −51 :: gives the determinant for y", "D = 17, D₁ = −34 :: loses the sign of D"],
        ["D = (2)(−1) − (3)(5) = −17.", "D₁ replaces the x-column by the constants: (13)(−1) − (3)(7) = −34.", "So x = 2."],
        c="D = {}, D₁ = {}".format(Matrix([[2, 3], [5, -1]]).det(), Matrix([[13, 3], [7, -1]]).det()).replace("-", "−") if sol[x] == 2 else "")
    k.e("If the matrix equation AX = B has a non-singular square matrix A, what is X?", "A⁻¹B",
        ["BA⁻¹ :: multiplies on the wrong side", "AB⁻¹ :: inverts B instead of A", "AB :: does not invert A"],
        "Multiplying AX = B on the left by A⁻¹ gives X = A⁻¹B. The side matters because matrix multiplication is not commutative.",
        p=lambda o: (lambda A, X: {"A⁻¹B": A.inv() * (A * X), "BA⁻¹": (A * X) * A.inv(), "AB⁻¹": A * (A * X).inv(), "AB": A * A * X}[o] == X)(M6, M5))
    k.m("For which value of k does the system x + 2y = 5, 3x + ky = 15 have infinitely many solutions?", "6",
        ["2 :: copies the coefficient from the first equation", "5 :: takes the constant term", "−6 :: makes a sign error"],
        ["The equations must be multiples of each other.", "3/1 = k/2 = 15/5 = 3, so k = 6."],
        c=[v for v in range(-20, 21) if Matrix([[1, 2], [3, v]]).det() == 0 and Matrix([[1, 2, 5], [3, v, 15]]).rank() == 1][0])
    kk = sp.solve(Matrix([[1, 1, 1], [1, 2, 3], [1, 4, x]]).det(), x)[0]
    k.h("For which value of k does the system x + y + z = 0, x + 2y + 3z = 0, x + 4y + kz = 0 have a non-zero solution?", "7",
        ["9 :: takes the third row as (1, 4, 9)", "5 :: makes an arithmetic slip in the expansion", "0 :: assumes a zero coefficient is needed"],
        ["A homogeneous system has a non-zero solution only if its determinant is 0.", "1(2k − 12) − 1(k − 3) + 1(4 − 2) = k − 7.", "So k = 7."], c=kk)
    s3 = sp.solve([x + y + a - 6, x - y + a - 2, 2 * x + y - a - 1], [x, y, a])
    k.h("What is the value of xyz for the solution of x + y + z = 6, x − y + z = 2, 2x + y − z = 1?", "6",
        ["8 :: takes x = y = z = 2", "3 :: leaves out the value of y", "12 :: takes z as 6"],
        ["Subtracting the second equation from the first gives 2y = 4, so y = 2.", "Then x + z = 4 and 2x − z = −1.", "Adding, 3x = 3, so x = 1 and z = 3.",
         "xyz = 1 × 2 × 3 = 6."], c=s3[x] * s3[y] * s3[a])


def _poly(o):
    from net_h import P
    return P(o.replace(" = 0", "")).subs(sp.Symbol("x"), x)
