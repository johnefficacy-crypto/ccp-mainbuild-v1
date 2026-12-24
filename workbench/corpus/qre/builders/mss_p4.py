"""QRE-MSS-A part 4: Vector Algebra (20); Statistics and Probability (30)."""
import statistics as st
from fractions import Fraction as F
from itertools import combinations, product
from math import comb

import sympy as sp
from sympy import Matrix, Rational as R, sqrt

from net_h import P

pi = sp.pi


def V(*a):
    return Matrix(a)


def vec(o):
    """'3i − 2j + k' (optionally '(…)/7') -> column vector."""
    e = sp.expand(P(o))
    return Matrix([e.coeff(sp.Symbol(s)) for s in "ijk"])


def is_vec(v):
    return lambda o: sp.simplify(vec(o) - v) == sp.zeros(3, 1)


def fr(q):
    return R(q.numerator, q.denominator)


def prob(space, ev):
    space = list(space)
    return R(sum(1 for s in space if ev(s)), len(space))


def binom(n, p, r):
    return comb(n, r) * R(p) ** r * (1 - R(p)) ** (n - r)


def add_all(k):
    # ───────────────── Vector Algebra (6/8/6) ─────────────────
    k.mt("mss-vectors-in-two")
    k.e("What is the magnitude of the vector 2i − 3j + 6k?", "7", ["5 :: adds the components", "49 :: does not take the square root", "√31 :: subtracts 9 instead of adding it"],
        "The magnitude is √(4 + 9 + 36) = √49 = 7.", c=V(2, -3, 6).norm(), f="|a| = √(a₁² + a₂² + a₃²)")
    k.m("A vector in the xy-plane has magnitude 8 and makes 150° with the positive x-axis. Which vector is it?", "−4√3 i + 4j",
        ["4√3 i + 4j :: loses the negative sign of cos 150°", "−4i + 4√3 j :: interchanges sine and cosine", "−4√3 i − 4j :: takes sin 150° as negative"],
        ["x-component = 8 cos 150° = −4√3.", "y-component = 8 sin 150° = 4."], p=lambda o: is_vec(V(8 * sp.cos(5 * pi / 6), 8 * sp.sin(5 * pi / 6), 0))(o.replace("√3 i", "√3*i").replace("√3 j", "√3*j")))
    k.h("The position vectors of A, B and C are i + 2j + 3k, 3i + 5j + 9k and 7i + 11j + 21k. What is the ratio AB : BC?", "1 : 2",
        ["1 : 3 :: compares AB with AC", "2 : 1 :: reverses the ratio", "2 : 3 :: compares BC with AC"],
        ["AB = 2i + 3j + 6k, so |AB| = 7.", "BC = 4i + 6j + 12k, so |BC| = 14.", "The ratio is 1 : 2 (and the points are collinear)."],
        p=lambda o: R(*map(int, o.split(" : "))) == (V(3, 5, 9) - V(1, 2, 3)).norm() / (V(7, 11, 21) - V(3, 5, 9)).norm())

    k.mt("mss-unit-and-null")
    k.e("Which is the unit vector in the direction of 3i − 4j?", "(3i − 4j)/5", ["(3i − 4j)/25 :: divides by the square of the magnitude", "(3i + 4j)/5 :: points in a different direction", "3i − 4j :: has magnitude 5"],
        "The magnitude is √(9 + 16) = 5. Dividing the vector by 5 gives (3i − 4j)/5.", p=is_vec(V(3, -4, 0) / V(3, -4, 0).norm()))
    a1 = sp.Symbol("t")
    k.m("For which positive value of p is (2i + pj − k)/3 a unit vector?", "2", ["4 :: gives p²", "√5 :: leaves out the k-component", "3 :: gives the magnitude of 2i + pj − k"],
        ["The magnitude of 2i + pj − k must be 3.", "4 + p² + 1 = 9 gives p² = 4, so p = 2."], c=[v for v in sp.solve(4 + a1**2 + 1 - 9, a1) if v > 0][0])
    k.h("Which vector has magnitude 14 and is opposite in direction to 2i − 3j + 6k?", "−4i + 6j − 12k", ["4i − 6j + 12k :: has the same direction", "−2i + 3j − 6k :: has magnitude 7", "−28i + 42j − 84k :: does not divide by the magnitude 7"],
        ["|2i − 3j + 6k| = 7.", "The required vector is −14 × (2i − 3j + 6k)/7.", "This is −4i + 6j − 12k."], p=is_vec(-14 * V(2, -3, 6) / V(2, -3, 6).norm()))

    k.mt("mss-addition-of-vectors")
    k.e("If a = 2i + j − k and b = i − 3j + 2k, what is 2a − b?", "3i + 5j − 4k", ["3i − j :: adds b instead of subtracting it", "i + 4j − 3k :: finds a − b", "3i + 5j :: takes −2k − 2k as 0"],
        "2a = 4i + 2j − 2k. Subtracting b gives 3i + 5j − 4k.", p=is_vec(2 * V(2, 1, -1) - V(1, -3, 2)))
    k.m("In triangle ABC, D is the midpoint of BC. What is AB + AC as a vector?", "2AD", ["AD :: leaves out the factor 2", "BC :: this is AC − AB", "2BC :: doubles the wrong vector"],
        ["AB = AD + DB and AC = AD + DC.", "DB + DC = 0 because D is the midpoint of BC.", "So AB + AC = 2AD."],
        p=lambda o: (lambda A, B, C_: {"2AD": 2 * ((B + C_) / 2 - A), "AD": (B + C_) / 2 - A, "BC": C_ - B, "2BC": 2 * (C_ - B)}[o] == (B - A) + (C_ - A))(V(1, 2, 5), V(4, -1, 3), V(-2, 7, 8)))
    k.h("|a| = 3, |b| = 4 and |a + b| = 5. What is |a − b|?", "5", ["1 :: subtracts the magnitudes", "7 :: adds the magnitudes", "√7 :: finds √(4² − 3²)"],
        ["|a + b|² + |a − b|² = 2(|a|² + |b|²).", "25 + |a − b|² = 2(9 + 16) = 50.", "So |a − b| = 5."], c=sqrt(2 * (9 + 16) - 25), f="|a + b|² + |a − b|² = 2(|a|² + |b|²)")

    k.mt("mss-scalar-dot")
    k.e("What is (2i − 3j + k) · (4i + j − 2k)?", "3", ["13 :: takes every product as positive", "7 :: loses the sign of −2", "−3 :: reverses the final sign"],
        "Multiply matching components and add: 8 − 3 − 2 = 3.", c=V(2, -3, 1).dot(V(4, 1, -2)))
    k.m("For which value of m are the vectors 3i + mj − 2k and 2i − 4j + 5k perpendicular?", "−1", ["1 :: makes a sign error in solving for m", "−5/2 :: leaves out the i-components", "−4 :: takes all three products as positive"],
        ["The dot product must be zero.", "6 − 4m − 10 = 0, so −4m = 4 and m = −1."], c=sp.solve(V(3, a1, -2).dot(V(2, -4, 5)), a1)[0])
    k.m("What is the angle between the vectors i + j and j + k?", "60", ["45 :: divides by the magnitude of only one vector", "90 :: assumes the vectors are perpendicular", "30 :: uses the sine instead of the cosine"],
        ["The dot product is 1 and each magnitude is √2.", "cos θ = 1/2, so θ = 60°."], c=sp.acos(V(1, 1, 0).dot(V(0, 1, 1)) / 2) * 180 / pi, u="°", f="cos θ = a · b/(|a||b|)")
    k.h("a, b and c are unit vectors with a + b + c = 0. What is a · b + b · c + c · a?", "−3/2", ["3/2 :: loses the negative sign", "−3 :: does not divide by 2", "0 :: assumes the vectors are perpendicular"],
        ["Squaring a + b + c = 0 gives 3 + 2(a · b + b · c + c · a) = 0.", "So the sum is −3/2."],
        c=(lambda a, b, d: sp.simplify(a.dot(b) + b.dot(d) + d.dot(a)))(V(1, 0, 0), V(R(-1, 2), sqrt(3) / 2, 0), V(R(-1, 2), -sqrt(3) / 2, 0)))

    k.mt("mss-vector-cross")
    k.e("What is (i × j) + (k × j)?", "k − i", ["k + i :: takes k × j as i", "i − k :: reverses both signs", "0 :: assumes the two products cancel"],
        "i × j = k. Since j × k = i, reversing the order gives k × j = −i.", p=is_vec(V(1, 0, 0).cross(V(0, 1, 0)) + V(0, 0, 1).cross(V(0, 1, 0))))
    k.m("What is the area of the parallelogram whose adjacent sides are the vectors 3i + j and i + 2j?", "5", ["5/2 :: gives the area of the triangle", "7 :: adds the products 6 and 1", "5√2 :: multiplies the magnitudes √10 and √5"],
        ["(3i + j) × (i + 2j) = (6 − 1)k = 5k.", "The area is the magnitude, 5 square units."], c=V(3, 1, 0).cross(V(1, 2, 0)).norm(), f="Area = |a × b|")
    k.m("What is a × b if a = i + 2j + 3k and b = 2i − j + k?", "5i + 5j − 5k", ["5i − 5j − 5k :: forgets the sign of the j-component in the expansion", "−5i − 5j + 5k :: this is b × a", "2i − 2j + 3k :: multiplies matching components"],
        ["i-component: 2 × 1 − 3 × (−1) = 5.", "j-component: 3 × 2 − 1 × 1 = 5.", "k-component: 1 × (−1) − 2 × 2 = −5."], p=is_vec(V(1, 2, 3).cross(V(2, -1, 1))))
    k.h("|a| = 5, |b| = 4 and |a × b| = 12. If the angle between a and b is obtuse, what is a · b?", "−16", ["16 :: takes the angle as acute", "−8 :: subtracts 12 from 20 and changes the sign", "−12 :: assumes the dot and cross products have equal size"],
        ["|a × b|² + (a · b)² = |a|²|b|² = 400.", "(a · b)² = 400 − 144 = 256.", "The angle is obtuse, so a · b = −16."], c=-sqrt(400 - 144), f="|a × b|² + (a · b)² = |a|²|b|²")

    k.mt("mss-applications")
    k.e("A force of 3i + 2j − k newtons moves a particle through a displacement of 4i − j + 5k metres. What is the work done?", "5", ["19 :: takes every product as positive", "15 :: loses the negative sign of −5", "9 :: loses the negative sign of −2"],
        "Work = F · d = 12 − 2 − 5 = 5 J.", c=V(3, 2, -1).dot(V(4, -1, 5)), u=" J", f="W = F · d")
    k.m("A constant force F = 2i − j + 3k N moves a particle from (1, 0, 2) to (4, 3, 5), distances being in metres. What is the work done?", "12",
        ["20 :: takes the dot product with the final position vector", "18 :: loses the negative sign of the j-product", "8 :: takes the dot product with the initial position vector"],
        ["Displacement = 3i + 3j + 3k.", "Work = 6 − 3 + 9 = 12 J."], c=V(2, -1, 3).dot(V(4, 3, 5) - V(1, 0, 2)), u=" J")
    mo = V(1, 2, -1).cross(V(2, 0, 3))
    k.h("A force 2i + 3k N acts at the point with position vector i + 2j − k (in metres). What is the magnitude of its moment about the origin?", "√77", ["2√13 :: leaves out the j-component of the moment", "√13 :: gives the magnitude of the force", "√78 :: multiplies the two magnitudes"],
        ["Moment = r × F = (i + 2j − k) × (2i + 3k).", "This equals 6i − 5j − 4k.", "Its magnitude is √(36 + 25 + 16) = √77 N m."], c=mo.norm(), u=" N m", f="M = r × F")

    # ───────────────── Statistics and Probability (9/12/9) ─────────────────
    k.mt("mss-classification")
    k.e("What is the class mark of the class interval 35–45?", "40", ["10 :: gives the class width", "45 :: gives the upper limit", "80 :: does not halve the sum of the limits"],
        "The class mark is the average of the limits: (35 + 45)/2 = 40.", c=R(35 + 45, 2))
    fq = [5, 9, 16, 12, 8]
    k.m("The classes 0–10, 10–20, 20–30, 30–40 and 40–50 have frequencies 5, 9, 16, 12 and 8. What is the cumulative frequency of the class 20–30?", "30",
        ["16 :: gives the frequency of the class itself", "14 :: stops at the class before", "42 :: includes the next class"],
        "The less-than cumulative frequency adds all frequencies up to and including the class. So it is 5 + 9 + 16 = 30.", c=sum(fq[:3]))
    k.h("The class marks of a distribution with equal class widths are 12, 19, 26, 33 and 40. What is the class whose mark is 26?", "22.5–29.5",
        ["19–33 :: uses the neighbouring marks as limits", "23–29 :: takes the half-width as 3", "26–33 :: takes the mark as the lower limit"],
        ["The class width is the gap between marks, 19 − 12 = 7.", "The limits are 26 − 3.5 and 26 + 3.5.", "The class is 22.5–29.5."],
        p=lambda o: (lambda l, u: (l + u) / 2 == 26 and u - l == 7)(*map(R, o.split("–"))))

    k.mt("mss-histogram")
    k.e("In a pie chart, what is the central angle of a sector that represents 35% of the data?", "126", ["35 :: treats the percentage as degrees", "63 :: takes 35% of 180°", "144 :: takes 40% of 360°"],
        "The whole circle is 360°. So the angle is 35% of 360° = 126°.", c=R(35, 100) * 360, u="°")
    k.m("In a histogram with unequal classes, the class 10–30 has frequency 24 and the class 30–40 has frequency 15. What is the ratio of the heights of their rectangles?", "4 : 5",
        ["8 : 5 :: compares the frequencies directly", "5 : 4 :: reverses the ratio", "16 : 5 :: multiplies the first frequency by the ratio of widths"],
        ["Height is frequency divided by class width.", "The heights are 24/20 = 1.2 and 15/10 = 1.5.", "The ratio is 1.2 : 1.5 = 4 : 5."],
        p=lambda o: R(*map(int, o.split(" : "))) == R(24, 20) / R(15, 10))
    k.m("A frequency polygon is drawn for classes of width 10 with class marks 15, 25, 35 and 45. At which two points on the x-axis is the polygon closed?", "5 and 55",
        ["10 and 50 :: uses the class boundaries", "15 and 45 :: uses the first and last class marks", "0 and 60 :: goes half a class too far on each side"],
        ["The polygon is closed at the marks of imagined empty classes on each side.", "These marks are 15 − 10 = 5 and 45 + 10 = 55."], c="{} and {}".format(15 - 10, 45 + 10))

    k.mt("mss-measures-of-central")
    k.e("What is the median of 12, 7, 19, 4, 15, 9 and 21?", "12", ["4 :: takes the middle number without arranging the data", "15 :: takes the fifth number in order", "9 :: takes the third number in order"],
        "In order the data are 4, 7, 9, 12, 15, 19, 21. The fourth of the seven values is 12.", c=st.median([12, 7, 19, 4, 15, 9, 21]))
    k.m("The mean of 20 observations is 15. One observation, 36, was wrongly recorded as 16. What is the correct mean?", "16", ["14 :: subtracts the correction", "15.8 :: divides only 16 by 20", "35 :: adds 20 to the mean"],
        ["Recorded total = 20 × 15 = 300.", "Correct total = 300 − 16 + 36 = 320.", "Correct mean = 320/20 = 16."], c=R(20 * 15 - 16 + 36, 20))
    k.h("The classes 0–10, 10–20, 20–30 and 30–40 have frequencies 6, 14, 20 and 10. What is the median?", "22.5", ["25 :: takes the class mark of the median class", "20 :: takes the lower limit of the median class", "27.5 :: measures back from the upper limit of the class"],
        ["N = 50, so N/2 = 25, which lies in the class 20–30 (cumulative frequency before it is 20).", "Median = 20 + [(25 − 20)/20] × 10.", "This is 22.5."],
        c=20 + R(25 - (6 + 14), 20) * 10, f="Median = l + [(N/2 − cf)/f] × h")

    k.mt("mss-variance")
    k.e("What is the variance of 2, 4, 6, 8 and 10?", "8", ["2√2 :: gives the standard deviation", "40 :: does not divide by the number of values", "10 :: divides by 4 instead of 5"],
        "The mean is 6 and the squared deviations are 16, 4, 0, 4 and 16. Their average is 40/5 = 8.", c=st.pvariance([2, 4, 6, 8, 10]))
    k.m("The standard deviation of a set of data is 4. Each value is multiplied by 3 and then increased by 5. What is the new standard deviation?", "12", ["17 :: also adds 5", "4 :: assumes no change", "36 :: multiplies by the square of 3"],
        ["Adding a constant does not change the spread.", "Multiplying by 3 multiplies the standard deviation by 3.", "The new value is 3 × 4 = 12."],
        c=sqrt(st.pvariance([3 * v + 5 for v in (1, 9)])) if st.pvariance([1, 9]) == 16 else 0, f="SD(ax + b) = |a| SD(x)")
    k.h("For 10 observations, Σx = 60 and Σx² = 500. What is the coefficient of variation?", "62.4", ["14.0 :: gives the variance itself", "37.4 :: divides by 10 instead of the mean 6", "160.4 :: divides the mean by the standard deviation"],
        ["Mean = 6 and variance = 50 − 36 = 14.", "Standard deviation = √14 ≈ 3.742.", "Coefficient of variation = (3.742/6) × 100 ≈ 62.4%."],
        p=lambda o: abs(sqrt(R(500, 10) - 36).evalf() / 6 * 100 - float(o)) < 0.05, u="%", f="CV = (σ/mean) × 100")

    k.mt("mss-correlation")
    k.m("The regression coefficient of y on x is 0.8 and that of x on y is 0.45. What is the correlation coefficient?", "0.6", ["0.36 :: does not take the square root", "0.625 :: takes the average of the two coefficients", "−0.6 :: takes the wrong sign for the root"],
        ["r² = 0.8 × 0.45 = 0.36.", "Both coefficients are positive, so r is positive.", "r = 0.6."], c=sqrt(R("0.8") * R("0.45")), f="r² = b_yx × b_xy")
    k.m("For two variables, the covariance is 18 and the standard deviations are 5 and 6. What is the correlation coefficient?", "0.6", ["0.3 :: divides by twice the product", "1.64 :: divides by the sum of the standard deviations", "0.02 :: divides by the product of the variances"],
        "r = covariance/(σₓσᵧ) = 18/(5 × 6) = 0.6.", c=R(18, 30), f="r = Cov(x, y)/(σₓσᵧ)")
    X, Y = sp.symbols("x y")
    mm = sp.solve([4 * X - 5 * Y + 33, 20 * X - 9 * Y - 107], [X, Y])
    k.h("The two lines of regression are 4x − 5y + 33 = 0 and 20x − 9y − 107 = 0. What are the means of x and y?", "Mean of x = 13, mean of y = 17",
        ["Mean of x = 17, mean of y = 13 :: interchanges the two means", "Mean of x = 33, mean of y = 107 :: reads off the constant terms", "Mean of x = 3, mean of y = 9 :: satisfies the first line only"],
        ["Both regression lines pass through the point of means.", "Multiplying the first by 5: 20x − 25y = −165; subtracting it from 20x − 9y = 107 gives 16y = 272.", "So y = 17 and x = (5 × 17 − 33)/4 = 13."],
        c=f"Mean of x = {mm[X]}, mean of y = {mm[Y]}")

    dice = list(product(range(1, 7), repeat=2))
    k.mt("mss-sample-space")
    k.e("A coin is tossed three times. How many outcomes are in the sample space?", "8", ["6 :: multiplies 2 by 3", "9 :: finds 3² instead of 2³", "4 :: counts only the number of heads"],
        "Each toss has 2 results, so there are 2 × 2 × 2 = 8 outcomes.", c=len(list(product("HT", repeat=3))))
    ev = {"The sum is 7 and the sum is 8": (lambda d: sum(d) == 7, lambda d: sum(d) == 8), "The first die shows 3 and the sum is 7": (lambda d: d[0] == 3, lambda d: sum(d) == 7),
          "The sum is even and both dice show the same number": (lambda d: sum(d) % 2 == 0, lambda d: d[0] == d[1]), "The first die shows 6 and the sum exceeds 9": (lambda d: d[0] == 6, lambda d: sum(d) > 9)}
    k.m("Two dice are thrown. Which pair of events is mutually exclusive?", "The sum is 7 and the sum is 8",
        ["The first die shows 3 and the sum is 7 :: both happen for (3, 4)", "The sum is even and both dice show the same number :: both happen for (1, 1)", "The first die shows 6 and the sum exceeds 9 :: both happen for (6, 4)"],
        "Mutually exclusive events have no common outcome. One throw cannot give a sum of 7 and a sum of 8 together.", p=lambda o: not any(ev[o][0](d) and ev[o][1](d) for d in dice))
    k.h("A die is thrown twice. How many outcomes are favourable to the event 'the product of the two numbers is a multiple of 6'?", "15", ["16 :: counts (6, 6) twice", "11 :: counts only the outcomes that include a 6", "6 :: takes one-sixth of the 36 outcomes"],
        ["Outcomes that include a 6: 6 + 6 − 1 = 11.", "Without a 6, one number must be 3 and the other 2 or 4: (3, 2), (2, 3), (3, 4), (4, 3).", "Total = 11 + 4 = 15."],
        c=sum(1 for d in dice if d[0] * d[1] % 6 == 0))

    k.mt("mss-classical")
    k.e("One card is drawn at random from a pack of 52. What is the probability that it is a king or a heart?", "4/13", ["17/52 :: counts the king of hearts twice", "1/52 :: finds the probability of the king of hearts", "15/52 :: removes the king of hearts twice"],
        "There are 4 kings and 13 hearts, and the king of hearts is in both groups. The probability is 16/52 = 4/13.",
        c=prob(product(range(13), "SHDC"), lambda q: q[0] == 12 or q[1] == "H"))
    k.m("Two balls are drawn together at random from a bag with 5 red and 4 blue balls. What is the probability that they have different colours?", "5/9", ["20/81 :: treats the draws as made with replacement in one order", "4/9 :: gives the probability of the same colour", "5/18 :: counts only one of the two orders"],
        ["Total selections: ⁹C₂ = 36.", "Favourable: 5 × 4 = 20.", "Probability = 20/36 = 5/9."], c=prob(combinations("RRRRRBBBB", 2), lambda q: q[0] != q[1]))
    k.h("The letters of the word SCHOOL are arranged at random in a row. What is the probability that the two O's are together?", "1/3", ["1/6 :: orders the two O's when counting all pairs of places but not adjacent ones", "2/3 :: gives the probability that they are apart", "1/5 :: divides 1 by the number of adjacent places"],
        ["Places for the two O's: ⁶C₂ = 15 equally likely pairs.", "Adjacent pairs of places: 5.", "Probability = 5/15 = 1/3."], c=prob(combinations(range(6), 2), lambda q: q[1] - q[0] == 1))

    k.mt("mss-conditional")
    k.e("If P(A) = 0.5, P(B) = 0.4 and P(A ∩ B) = 0.2, what is P(A | B)?", "0.5", ["0.4 :: finds P(B | A)", "0.2 :: gives P(A ∩ B)", "0.08 :: multiplies P(A ∩ B) by P(B)"],
        "P(A | B) = P(A ∩ B)/P(B) = 0.2/0.4 = 0.5.", c=R("0.2") / R("0.4"), f="P(A | B) = P(A ∩ B)/P(B)")
    k.m("Two dice are thrown and the sum is found to be 8. What is the probability that at least one die shows 3?", "2/5", ["1/18 :: divides by all 36 outcomes", "1/5 :: counts only one of (3, 5) and (5, 3)", "11/36 :: ignores the given sum"],
        ["Sum 8: (2, 6), (3, 5), (4, 4), (5, 3), (6, 2), which is 5 outcomes.", "Two of these contain a 3.", "The probability is 2/5."], c=prob([d for d in dice if sum(d) == 8], lambda d: 3 in d))
    k.h("Machine X makes 60% of the items in a factory and machine Y makes 40%. Of their items, 2% and 5% respectively are defective. An item chosen at random is defective. What is the probability that Y made it?", "5/8",
        ["3/8 :: gives the probability for X", "5/7 :: ignores the shares of production", "2/5 :: ignores the information that the item is defective"],
        ["P(X and defective) = 0.6 × 0.02 = 0.012.", "P(Y and defective) = 0.4 × 0.05 = 0.020.", "P(Y | defective) = 0.020/0.032 = 5/8."],
        c=(R("0.4") * R("0.05")) / (R("0.4") * R("0.05") + R("0.6") * R("0.02")), f="Bayes: P(Eᵢ | A) = P(Eᵢ)P(A | Eᵢ)/ΣP(Eⱼ)P(A | Eⱼ)")

    k.mt("mss-random")
    q = sp.Symbol("q")
    k.e("A random variable takes the values 1, 2, 3 and 4 with probabilities k, 2k, 3k and 4k. What is k?", "0.1", ["0.25 :: assumes equal probabilities", "0.4 :: gives the probability of 4", "10 :: inverts the value"],
        "The probabilities must add up to 1. So 10k = 1 and k = 0.1.", c=sp.solve(q + 2 * q + 3 * q + 4 * q - 1, q)[0])
    k.m("Two fair coins are tossed. A player gains ₹10 for two heads, gains ₹2 for exactly one head and loses ₹8 for no head. What is the player's expected gain?", "₹1.50",
        ["₹4 :: adds the three amounts", "₹5.50 :: takes the loss as a gain", "₹1.33 :: treats the three results as equally likely"],
        ["Probabilities: 1/4, 1/2 and 1/4.", "Expected gain = 10/4 + 2/2 − 8/4 = 2.5 + 1 − 2 = ₹1.50."],
        c="₹{:.2f}".format(float(sum({2: 10, 1: 2, 0: -8}[o.count("H")] * R(1, 4) for o in product("HT", repeat=2)))))
    k.h("X is the number shown by a fair die. What is the variance of X?", "35/12", ["91/6 :: gives E(X²)", "7/2 :: gives the mean", "35/2 :: does not divide the sum of squared deviations by 6"],
        ["E(X) = 21/6 = 7/2.", "E(X²) = 91/6.", "Variance = 91/6 − 49/4 = 35/12."], c=R(sum(v * v for v in range(1, 7)), 6) - R(21, 6) ** 2, f="Var(X) = E(X²) − [E(X)]²")

    k.mt("mss-binomial-distribution")
    k.e("A binomial distribution has n = 20 and p = 0.3. What is its mean?", "6", ["4.2 :: gives the variance", "14 :: uses q = 0.7", "20.3 :: adds n and p"],
        "The mean of a binomial distribution is np = 20 × 0.3 = 6.", c=sum(r * binom(20, "0.3", r) for r in range(21)), f="Mean = np, variance = npq")
    k.m("A fair coin is tossed 5 times. What is the probability of exactly 3 heads?", "5/16", ["3/5 :: divides 3 by 5", "1/32 :: leaves out the factor ⁵C₃", "1/2 :: gives the probability of at least 3 heads"],
        ["P(X = 3) = ⁵C₃ (1/2)⁵.", "This is 10/32 = 5/16."], c=prob(product("HT", repeat=5), lambda s: s.count("H") == 3), f="P(X = r) = ⁿCᵣ pʳ qⁿ⁻ʳ")
    n_, p_ = [(n, R(1) - R(4, 1) / 6) for n in range(1, 100) if n * (1 - R(4, 6)) == 6][0]
    k.h("The mean and variance of a binomial distribution are 6 and 4. What is the number of trials?", "18", ["24 :: multiplies the mean by the variance", "9 :: divides 6 by q = 2/3", "10 :: adds the mean and the variance"],
        ["npq/np = q = 4/6 = 2/3, so p = 1/3.", "np = 6 gives n = 6 × 3 = 18."], c=n_)
