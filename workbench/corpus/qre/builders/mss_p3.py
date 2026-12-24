"""QRE-MSS-A part 3: Differential Calculus (30); Integral Calculus and Differential Equations (30)."""
import sympy as sp
from sympy import E, Rational as R, cos, diff, exp, integrate, limit, log, oo, pi, sin, sqrt, tan

from mss_p1 import interval
from net_h import P

x, y, c, t = sp.symbols("x y c t")
C = sp.Symbol("C")
XR = sp.Symbol("x", real=True)


def anti(f, chop=" + C"):
    """The option is an antiderivative of f."""
    def go(o):
        assert o.endswith(chop), o
        g = P(o[:-len(chop)])
        return sp.simplify(diff(g, x) - f) == 0
    return go


def at(f, g, pts=(0.3, 0.7, 1.9)):
    return all(abs(complex(sp.N((f - g).subs(x, v)))) < 1e-9 for v in pts)


def is_expr(f):
    return lambda o: at(P(o), f)


def ode(res, chk_const=True):
    """The option 'y = …' (with constant C) solves res(x, y, y') = 0."""
    def go(o):
        g = P(o.replace("y = ", ""))
        return (sp.simplify(res(x, g, diff(g, x))) == 0) and (not chk_const or C in g.free_symbols)
    return go


def ode2(res, cs):
    def go(o):
        g = P(o.replace("y = ", ""))
        return sp.simplify(res(x, g, diff(g, x), diff(g, x, 2))) == 0
    return go


def de(o):
    """'dy/dx = …' -> right-hand side."""
    return P(o.split(" = ")[1])


def add_all(k):
    # ───────────────── Differential Calculus (9/12/9) ─────────────────
    k.mt("mss-real-valued")
    k.e("What is the domain of the real function f(x) = √(x − 3)?", "x ≥ 3", ["x > 3 :: leaves out x = 3, where f(3) = 0 is defined", "x ≤ 3 :: reverses the inequality", "x ≥ 0 :: applies the condition to x, not to x − 3"],
        "The square root is real only when x − 3 ≥ 0. So the domain is x ≥ 3.",
        p=lambda o: interval(o) == sp.calculus.util.continuous_domain(sqrt(XR - 3), XR, sp.S.Reals))
    k.m("What is the range of f(x) = x² − 4x + 7 for real x?", "y ≥ 3", ["y ≥ 7 :: takes the constant term as the least value", "y ≥ 2 :: gives the x-value of the lowest point", "y ≤ 3 :: treats the parabola as opening downwards"],
        ["f(x) = (x − 2)² + 3.", "The square is at least 0, so f(x) ≥ 3, and every such value is taken."],
        p=lambda o: interval(o.replace("y", "x")) == sp.calculus.util.function_range(XR**2 - 4 * XR + 7, XR, sp.S.Reals))
    k.h("What is the domain of f(x) = 1/√(|x| − x)?", "x < 0", ["x > 0 :: takes |x| − x as positive for positive x", "x ≤ 0 :: includes x = 0, where the denominator is 0", "x ≥ 0 :: gives the values for which |x| − x = 0"],
        ["The expression under the root must be positive, so |x| > x.", "For x ≥ 0, |x| = x and the difference is 0.", "For x < 0, |x| − x = −2x > 0, so the domain is x < 0."],
        p=lambda o: all((v in interval(o)) == (abs(v) - v > 0) for v in [R(i, 3) for i in range(-9, 10)]))

    k.mt("mss-composite")
    f, g = 2 * x + 3, x**2
    k.e("If f(x) = 2x + 3 and g(x) = x², what is g(f(2))?", "49", ["11 :: finds f(g(2))", "28 :: multiplies f(2) by g(2)", "14 :: doubles f(2) instead of squaring it"],
        "f(2) = 2 × 2 + 3 = 7. So g(f(2)) = 7² = 49.", c=g.subs(x, f.subs(x, 2)))
    inv = sp.solve((3 * x + 1) / (x - 2) - y, x)[0].subs(y, x)
    k.m("If f(x) = (3x + 1)/(x − 2) for x ≠ 2, what is f⁻¹(x)?", "(2x + 1)/(x − 3)",
        ["(x − 2)/(3x + 1) :: gives the reciprocal 1/f(x)", "(2x − 1)/(x − 3) :: makes a sign error with the constant", "(2x + 1)/(x + 3) :: makes a sign error in the denominator"],
        ["Let y = (3x + 1)/(x − 2), so xy − 2y = 3x + 1.", "x(y − 3) = 2y + 1, so x = (2y + 1)/(y − 3).", "Hence f⁻¹(x) = (2x + 1)/(x − 3)."], c=inv.subs(x, sp.Symbol("x")))
    fs = {"f(x) = x³ + 2": XR**3 + 2, "f(x) = x² + 2": XR**2 + 2, "f(x) = 2ˣ": 2**XR, "f(x) = |x|": sp.Abs(XR)}

    def bij(o):
        h = fs[o]
        vals = [h.subs(XR, v) for v in range(-6, 7)]
        return len(set(vals)) == len(vals) and sp.calculus.util.function_range(h, XR, sp.S.Reals) == sp.S.Reals
    k.h("Which function from R to R is both one-one and onto?", "f(x) = x³ + 2",
        ["f(x) = x² + 2 :: is not one-one, since f(1) = f(−1)", "f(x) = 2ˣ :: is one-one but takes only positive values", "f(x) = |x| :: is neither one-one nor onto"],
        ["x³ + 2 increases throughout, so it is one-one.", "x³ + 2 = y has the real solution x = ∛(y − 2) for every y, so it is onto."], p=bij)

    k.mt("mss-limits")
    k.e("What is the limit of (x² − 9)/(x − 3) as x tends to 3?", "6", ["0 :: substitutes in the numerator only", "3 :: cancels x − 3 but forgets to add 3", "9 :: takes the constant term"],
        "For x ≠ 3 the expression equals x + 3. Its limit as x tends to 3 is 6.", c=limit((x**2 - 9) / (x - 3), x, 3))
    k.m("What is the limit of (sin 5x)/(3x) as x tends to 0?", "5/3", ["3/5 :: inverts the ratio", "1 :: treats 5x and 3x as the same", "0 :: substitutes x = 0 in the numerator only"],
        ["Write it as (5/3) × (sin 5x)/(5x).", "(sin 5x)/(5x) tends to 1, so the limit is 5/3."], c=limit(sin(5 * x) / (3 * x), x, 0), f="lim (sin x)/x = 1 as x → 0")
    k.m("What is the limit of (3x² − 2x + 1)/(2x² + 5) as x tends to infinity?", "3/2", ["1/5 :: compares the constant terms", "0 :: assumes the denominator grows faster", "−2/5 :: compares the wrong coefficients"],
        ["Divide above and below by x².", "The terms in 1/x and 1/x² tend to 0, which leaves 3/2."], c=limit((3 * x**2 - 2 * x + 1) / (2 * x**2 + 5), x, oo))
    k.h("What is the limit of (1 − cos 4x)/x² as x tends to 0?", "8", ["4 :: squares 2 but forgets the factor 2", "16 :: uses 1 − cos 4x ≈ (4x)² without halving", "2 :: takes sin 2x as x"],
        ["1 − cos 4x = 2 sin² 2x.", "The expression is 2 × 4 × [(sin 2x)/(2x)]².", "The limit is 8."], c=limit((1 - cos(4 * x)) / x**2, x, 0))

    k.mt("mss-continuity")
    k.e("At how many real points is f(x) = (x + 1)/(x² − 5x + 6) discontinuous?", "2", ["1 :: finds only one root of the denominator", "3 :: also counts the zero of the numerator", "0 :: overlooks the zeros of the denominator"],
        "The denominator (x − 2)(x − 3) is zero at x = 2 and x = 3. The function is undefined there and continuous elsewhere, so there are 2 points.",
        c=len(sp.solve(x**2 - 5 * x + 6, x)))
    k.m("f(x) = kx + 1 for x ≤ 2 and f(x) = 3x − 5 for x > 2. Which value of k makes f continuous at x = 2?", "0",
        ["1/2 :: solves 2k = 1", "3 :: makes the slopes equal instead of the values", "1 :: gives the right-hand limit, not k"],
        ["The right-hand limit is 3 × 2 − 5 = 1.", "The left-hand value is 2k + 1.", "2k + 1 = 1 gives k = 0."], c=sp.solve(2 * t + 1 - limit(3 * x - 5, x, 2), t)[0])
    k.h("f(x) = (√(1 + x) − 1)/x for x ≠ 0. What must f(0) be for f to be continuous at x = 0?", "1/2",
        ["0 :: takes the value of the numerator", "1 :: takes √(1 + x) − 1 as x", "2 :: inverts the limit"],
        ["Multiply above and below by √(1 + x) + 1.", "The expression becomes 1/(√(1 + x) + 1).", "Its limit as x tends to 0 is 1/2."], c=limit((sqrt(1 + x) - 1) / x, x, 0))

    k.mt("mss-derivative-at-a-point")
    k.e("What is the slope of the tangent to y = x² − 3x at the point where x = 4?", "5", ["4 :: gives the value of y at x = 4", "8 :: leaves out the derivative of −3x", "13 :: substitutes x = 4 wrongly as 16 − 3"],
        "dy/dx = 2x − 3. At x = 4 the slope is 8 − 3 = 5.", c=diff(x**2 - 3 * x, x).subs(x, 4))
    s = 2 * t**3 - 9 * t**2 + 12 * t
    k.m("A particle moves so that its distance after t seconds is s = 2t³ − 9t² + 12t metres. At which times is its velocity zero?", "t = 1 and t = 2",
        ["t = 0 and t = 2 :: includes the starting time instead of t = 1", "t = 3/2 only :: gives the time of zero acceleration", "t = 2 and t = 3 :: factorises the quadratic wrongly"],
        ["Velocity = ds/dt = 6t² − 18t + 12 = 6(t − 1)(t − 2).", "It is zero at t = 1 and t = 2."],
        p=lambda o: {R(v.replace("t = ", "").replace(" only", "")) for v in o.split(" and ")} == set(sp.solve(diff(s, t), t)))
    tl = diff(x**3, x).subs(x, 1) * (x - 1) + 1
    k.h("The tangent to the curve y = x³ at (1, 1) meets the curve again at which point?", "(−2, −8)", ["(−1, −1) :: takes the reflection of the point in the origin", "(2, 8) :: loses the negative sign of the root", "(0, 0) :: takes the point where the tangent is horizontal"],
        ["The slope at (1, 1) is 3, so the tangent is y = 3x − 2.", "x³ − 3x + 2 = (x − 1)²(x + 2) = 0.", "The other point has x = −2 and y = −8."],
        c="({}, {})".format(*[(v, v**3) for v in sp.solve(x**3 - tl, x) if v != 1][0]).replace("-", "−"))

    k.mt("mss-derivatives-of-sum")
    k.e("What is the derivative of x² sin x with respect to x?", "2x sin x + x² cos x", ["2x cos x :: multiplies the two derivatives", "2x sin x − x² cos x :: takes the derivative of sin x as −cos x", "x² cos x :: differentiates only one factor"],
        "By the product rule, the derivative is (2x)(sin x) + (x²)(cos x).", p=lambda o: at(_trig(o), diff(x**2 * sin(x), x)), f="(uv)′ = u′v + uv′")
    k.m("What is the derivative of (2x + 1)/(x − 3)?", "−7/(x − 3)²", ["7/(x − 3)² :: subtracts in the wrong order", "2/(x − 3)² :: differentiates only the numerator", "−5/(x − 3)² :: makes a sign error with the constant 1"],
        ["By the quotient rule: [2(x − 3) − (2x + 1)]/(x − 3)².", "The numerator is −7."], c=diff((2 * x + 1) / (x - 3), x), f="(u/v)′ = (u′v − uv′)/v²")
    k.m("If y = (3x² + 1)⁵, what is dy/dx?", "30x(3x² + 1)⁴", ["5(3x² + 1)⁴ :: leaves out the derivative of the bracket", "15x(3x² + 1)⁴ :: takes the derivative of 3x² as 3x", "30x(3x² + 1)⁵ :: does not reduce the power"],
        ["By the chain rule, dy/dx = 5(3x² + 1)⁴ × 6x.", "This is 30x(3x² + 1)⁴."], c=diff((3 * x**2 + 1) ** 5, x))
    k.h("If y = xˣ for x > 0, what is dy/dx at x = e?", "2eᵉ", ["eᵉ :: applies the power rule x·xˣ⁻¹ only", "eᵉ⁻¹ :: reduces the power but does not multiply by it", "eᵉ + 1 :: adds instead of multiplying"],
        ["Taking logarithms, log y = x log x.", "(1/y) dy/dx = log x + 1, so dy/dx = xˣ(1 + log x).", "At x = e this is eᵉ(1 + 1) = 2eᵉ."],
        p=lambda o: abs(sp.N({"2eᵉ": 2 * E**E, "eᵉ": E**E, "eᵉ⁻¹": E ** (E - 1), "eᵉ + 1": E**E + 1}[o] - diff(x**x, x).subs(x, E))) < 1e-12)

    k.mt("mss-second-order")
    k.e("If y = x⁴ − 2x³ + 5, what is d²y/dx² at x = 1?", "0", ["−2 :: gives dy/dx at x = 1", "4 :: gives the value of y at x = 1", "12 :: leaves out the term from −2x³"],
        "dy/dx = 4x³ − 6x² and d²y/dx² = 12x² − 12x. At x = 1 this is 0.", c=diff(x**4 - 2 * x**3 + 5, x, 2).subs(x, 1))
    Y = 3 * sin(2 * x) + 4 * cos(2 * x)
    k.m("If y = 3 sin 2x + 4 cos 2x, what is d²y/dx²?", "−4y", ["4y :: loses the negative sign", "−2y :: applies the factor 2 only once", "−y :: leaves out the factor from the angle 2x"],
        ["dy/dx = 6 cos 2x − 8 sin 2x.", "d²y/dx² = −12 sin 2x − 16 cos 2x = −4y."], p=lambda o: sp.simplify(P(o).subs(sp.Symbol("y"), Y) - diff(Y, x, 2)) == 0)
    d1 = diff(2 * t**3, t) / diff(t**2, t)
    k.h("If x = t² and y = 2t³ with t > 0, what is d²y/dx² in terms of t?", "3/(2t)", ["3 :: differentiates dy/dx with respect to t only", "6t :: divides y″(t) by x″(t)", "3t :: gives dy/dx"],
        ["dy/dx = 6t²/(2t) = 3t.", "d²y/dx² = [d(3t)/dt] ÷ (dx/dt) = 3/(2t)."], c=(diff(d1, t) / diff(t**2, t)))

    k.mt("mss-increasing")
    k.e("For which values of x is f(x) = x² − 6x + 5 increasing?", "x > 3", ["x < 3 :: gives where f is decreasing", "x > 5 :: uses a root of f instead of f′", "x > 6 :: solves 2x − 6 > 6"],
        "f′(x) = 2x − 6. This is positive when x > 3, so f is increasing there.", p=lambda o: interval(o) == sp.solveset(diff(XR**2 - 6 * XR + 5, XR) > 0, XR, sp.S.Reals))
    q3 = 2 * XR**3 - 15 * XR**2 + 36 * XR + 1
    k.m("In which interval is f(x) = 2x³ − 15x² + 36x + 1 decreasing?", "2 < x < 3", ["x < 2 or x > 3 :: gives where f is increasing", "−3 < x < −2 :: reverses the signs of the roots", "1 < x < 6 :: factorises x² − 7x + 6 instead"],
        ["f′(x) = 6x² − 30x + 36 = 6(x − 2)(x − 3).", "This is negative between the roots, so f is decreasing for 2 < x < 3."],
        p=lambda o: interval(o) == sp.solveset(diff(q3, XR) < 0, XR, sp.S.Reals))
    k.h("What is the least value of k for which f(x) = x³ + 3x² + kx + 1 is increasing for all real x?", "3", ["0 :: requires only f′(0) ≥ 0", "9 :: leaves the coefficient 3 out of the discriminant", "1 :: takes the constant term"],
        ["f′(x) = 3x² + 6x + k must never be negative.", "Its discriminant must satisfy 36 − 12k ≤ 0.", "So k ≥ 3, and the least value is 3."], c=sp.solve(sp.discriminant(3 * x**2 + 6 * x + t, x), t)[0])

    k.mt("mss-maxima")
    k.e("What is the greatest value of f(x) = 5 + 4x − x²?", "9", ["2 :: gives the value of x at the maximum", "5 :: gives f(0)", "13 :: adds the square instead of subtracting it"],
        "f′(x) = 4 − 2x is zero at x = 2, and f″(x) = −2 is negative. The greatest value is f(2) = 5 + 8 − 4 = 9.",
        c=sp.calculus.util.maximum(5 + 4 * XR - XR**2, XR))
    k.m("What is the local maximum value of f(x) = x³ − 3x + 2?", "4", ["0 :: this is the local minimum value", "−1 :: gives the value of x, not of f", "2 :: gives f(0)"],
        ["f′(x) = 3x² − 3 = 0 at x = ±1.", "f″(−1) = −6 < 0, so x = −1 gives a maximum.", "f(−1) = −1 + 3 + 2 = 4."],
        c=[(x**3 - 3 * x + 2).subs(x, v) for v in sp.solve(3 * x**2 - 3, x) if (6 * v) < 0][0])
    k.m("A rectangle has a perimeter of 40 cm. What is the greatest area it can have?", "100", ["400 :: takes the side as half the perimeter", "96 :: uses sides 12 cm and 8 cm", "160 :: multiplies the perimeter by 4"],
        ["Let the sides be x and 20 − x, so A = 20x − x².", "dA/dx = 20 − 2x = 0 at x = 10.", "The greatest area is 10 × 10 = 100 cm²."],
        c=sp.calculus.util.maximum(XR * (20 - XR), XR, sp.Interval(0, 20)), u=" cm²")
    V = x * (18 - 2 * x) ** 2
    k.h("Equal squares are cut from the corners of an 18 cm square sheet and the sides are folded up to make an open box. What is the greatest possible volume?", "432",
        ["324 :: gives the area of the sheet", "400 :: uses a cut of 4 cm", "320 :: uses a cut of 5 cm"],
        ["With a cut of x cm, V = x(18 − 2x)².", "dV/dx = (18 − 2x)(18 − 6x) = 0 gives x = 3 (x = 9 gives no box).", "V = 3 × 12² = 432 cm³."],
        c=max(V.subs(x, v) for v in sp.solve(diff(V, x), x)), u=" cm³")

    # ───────── Integral Calculus and Differential Equations (9/12/9) ─────────
    k.mt("mss-integration-as-inverse")
    k.e("Which function has the derivative 6x² − 4x + 1?", "2x³ − 2x² + x + 7", ["12x − 4 :: differentiates again instead of integrating", "6x³ − 4x² + x :: does not divide by the new powers", "2x³ − 4x² + x + 1 :: integrates 4x wrongly"],
        "Differentiating 2x³ − 2x² + x + 7 gives 6x² − 4x + 1. The constant 7 disappears.", p=lambda o: sp.expand(diff(P(o), x) - (6 * x**2 - 4 * x + 1)) == 0)
    F = integrate(3 * x**2 + 2 * x, x)
    k.m("If f′(x) = 3x² + 2x and f(1) = 5, what is f(2)?", "15", ["12 :: leaves out the constant of integration", "16 :: gives f′(2)", "17 :: adds 5 as the constant without using x = 1"],
        ["f(x) = x³ + x² + C.", "f(1) = 2 + C = 5, so C = 3.", "f(2) = 8 + 4 + 3 = 15."], c=F.subs(x, 2) + 5 - F.subs(x, 1))
    v0 = integrate(6 * t - 4, t) + 1
    k.h("A particle starts from the origin with velocity 1 m/s and moves in a line with acceleration (6t − 4) m/s² at time t s. How far from the origin is it after 3 s?", "12",
        ["16 :: gives the velocity after 3 s", "9 :: leaves out the initial velocity", "30 :: leaves out the term −2t²"],
        ["Velocity: v = 3t² − 4t + 1.", "Distance from the origin: s = t³ − 2t² + t.", "At t = 3, s = 27 − 18 + 3 = 12 m."], c=integrate(v0, (t, 0, 3)), u=" m")

    k.mt("mss-integration-by-substitution")
    k.e("What is ∫ 2x(x² + 1)³ dx?", "(x² + 1)⁴/4 + C", ["(x² + 1)⁴ + C :: does not divide by the new power", "x²(x² + 1)⁴/4 + C :: also integrates the factor 2x separately", "3(x² + 1)² + C :: differentiates the power"],
        "Put u = x² + 1, so du = 2x dx. The integral is ∫ u³ du = u⁴/4 + C.", p=anti(2 * x * (x**2 + 1) ** 3))
    k.m("What is ∫ x e^x dx?", "(x − 1) e^x + C", ["(x + 1) e^x + C :: adds the second term instead of subtracting it", "x² e^x/2 + C :: integrates the factors separately", "x e^x + C :: stops after the first term"],
        ["Take u = x and dv = eˣ dx.", "The integral is x eˣ − ∫ eˣ dx = (x − 1) eˣ + C."], p=anti(x * exp(x)), f="∫ u dv = uv − ∫ v du")
    k.m("What is ∫ (log x)/x dx for x > 0?", "(log x)²/2 + C", ["log(log x) + C :: integrates 1/(x log x) instead", "(log x)² + C :: does not divide by 2", "1/x² + C :: treats log x as 1/x"],
        ["Put u = log x, so du = dx/x.", "The integral is ∫ u du = u²/2 + C = (log x)²/2 + C."],
        p=lambda o: at(diff({"(log x)²/2 + C": log(x) ** 2 / 2, "log(log x) + C": log(log(x)), "(log x)² + C": log(x) ** 2, "1/x² + C": x**-2}[o], x), log(x) / x, (1.7, 2.9)))
    k.h("What is ∫ e^x (sin x + cos x) dx?", "e^x sin x + C", ["e^x cos x + C :: its derivative is eˣ(cos x − sin x)", "e^x (sin x − cos x) + C :: its derivative is 2eˣ sin x", "e^x (sin x + cos x) + C :: assumes eˣ makes the integral unchanged"],
        ["The integrand has the form eˣ[f(x) + f′(x)] with f(x) = sin x.", "Such an integral is eˣ f(x) + C.", "So the answer is eˣ sin x + C."],
        p=lambda o: at(diff({"e^x sin x + C": exp(x) * sin(x), "e^x cos x + C": exp(x) * cos(x), "e^x (sin x − cos x) + C": exp(x) * (sin(x) - cos(x)),
                             "e^x (sin x + cos x) + C": exp(x) * (sin(x) + cos(x))}[o], x), exp(x) * (sin(x) + cos(x))), f="∫ eˣ[f(x) + f′(x)] dx = eˣ f(x) + C")

    k.mt("mss-standard-integrals")
    T = {"tan x + C": tan(x), "sec x + C": 1 / cos(x), "−tan x + C": -tan(x), "sec³ x/3 + C": 1 / (3 * cos(x) ** 3)}
    k.e("What is ∫ sec² x dx?", "tan x + C", ["sec x + C :: its derivative is sec x tan x", "−tan x + C :: has the opposite sign", "sec³ x/3 + C :: applies the power rule to sec x"],
        "The derivative of tan x is sec² x. So the integral is tan x + C.", p=lambda o: at(diff(T[o], x), 1 / cos(x) ** 2))
    T2 = {"(1/3) tan⁻¹(x/3) + C": sp.atan(x / 3) / 3, "tan⁻¹(x/3) + C": sp.atan(x / 3), "(1/9) tan⁻¹(x/9) + C": sp.atan(x / 9) / 9, "log(x² + 9) + C": log(x**2 + 9)}
    k.m("What is ∫ dx/(x² + 9)?", "(1/3) tan⁻¹(x/3) + C", ["tan⁻¹(x/3) + C :: leaves out the factor 1/3", "(1/9) tan⁻¹(x/9) + C :: uses a = 9 instead of a = 3", "log(x² + 9) + C :: needs 2x in the numerator"],
        "This is the standard form ∫ dx/(x² + a²) with a = 3. The integral is (1/3) tan⁻¹(x/3) + C.", p=lambda o: at(diff(T2[o], x), 1 / (x**2 + 9)), f="∫ dx/(x² + a²) = (1/a) tan⁻¹(x/a) + C")
    T3 = {"(1/4) log|(x − 2)/(x + 2)| + C": log((x - 2) / (x + 2)) / 4, "(1/4) log|(x + 2)/(x − 2)| + C": log((x + 2) / (x - 2)) / 4,
          "(1/2) log|(x − 2)/(x + 2)| + C": log((x - 2) / (x + 2)) / 2, "(1/2) tan⁻¹(x/2) + C": sp.atan(x / 2) / 2}
    k.h("What is ∫ dx/(x² − 4)?", "(1/4) log|(x − 2)/(x + 2)| + C", ["(1/4) log|(x + 2)/(x − 2)| + C :: gives the integral of 1/(4 − x²)", "(1/2) log|(x − 2)/(x + 2)| + C :: uses 1/a instead of 1/(2a)", "(1/2) tan⁻¹(x/2) + C :: gives the integral of 1/(x² + 4)"],
        ["1/(x² − 4) = (1/4)[1/(x − 2) − 1/(x + 2)].", "Integrating gives (1/4)(log|x − 2| − log|x + 2|) + C.", "This is (1/4) log|(x − 2)/(x + 2)| + C."],
        p=lambda o: at(diff(T3[o], x), 1 / (x**2 - 4), (2.6, 3.9, 5.1)), f="∫ dx/(x² − a²) = (1/2a) log|(x − a)/(x + a)| + C")

    k.mt("mss-definite")
    k.e("What is the value of ∫ (3x² − 1) dx from x = 0 to x = 2?", "6", ["8 :: leaves out the integral of −1", "11 :: gives the value of the integrand at x = 2", "10 :: adds 2 instead of subtracting it"],
        "The antiderivative is x³ − x. Its value from 0 to 2 is 8 − 2 = 6.", c=integrate(3 * x**2 - 1, (x, 0, 2)))
    k.m("What is the area bounded by the curve y = x² and the line y = 4, in square units?", "32/3", ["16/3 :: finds only the half with x > 0", "8/3 :: finds the area under the curve from 0 to 2", "16 :: gives the area of the enclosing rectangle"],
        ["The curve meets the line at x = −2 and x = 2.", "Area = ∫ (4 − x²) dx from −2 to 2.", "This is 16 − 16/3 = 32/3."], c=integrate(4 - x**2, (x, -2, 2)))
    k.m("What is the value of ∫ |x − 1| dx from x = 0 to x = 3?", "5/2", ["3/2 :: ignores the modulus sign", "2 :: counts only the part from x = 1 to x = 3", "9/2 :: integrates x alone"],
        ["From 0 to 1 the integrand is 1 − x, which gives 1/2.", "From 1 to 3 it is x − 1, which gives 2.", "The total is 5/2."],
        c=integrate(1 - x, (x, 0, 1)) + integrate(x - 1, (x, 1, 3)))
    k.h("What is the value of ∫ (sin x)/(sin x + cos x) dx from x = 0 to x = π/2?", "π/4", ["π/2 :: adds the two forms but does not halve", "1 :: integrates the numerator alone", "0 :: assumes that the two forms cancel"],
        ["Replacing x by π/2 − x changes the integrand to (cos x)/(sin x + cos x) without changing I.", "Adding, 2I = ∫ 1 dx from 0 to π/2 = π/2.", "So I = π/4."],
        c=sp.nsimplify(sp.Integral(sin(x) / (sin(x) + cos(x)), (x, 0, pi / 2)).evalf(25) / pi.evalf(25), rational=True, tolerance=1e-15) * pi, f="∫ f(x) dx = ∫ f(a − x) dx over [0, a]")

    k.mt("mss-order-and-degree")
    p1, p2, p3 = sp.symbols("p1 p2 p3")

    def od(poly):
        """order, degree of a polynomial equation in p1 = y′, p2 = y″, p3 = y‴"""
        o = max(i for i, s in ((1, p1), (2, p2), (3, p3)) if poly.has(s))
        return "Order {}, degree {}".format(o, sp.Poly(poly, [p1, p2, p3][o - 1]).degree())
    k.e("What are the order and degree of the equation (d²y/dx²)³ + 4(dy/dx)⁵ + y = 0?", "Order 2, degree 3", ["Order 3, degree 2 :: interchanges order and degree", "Order 2, degree 5 :: takes the highest power of any derivative", "Order 1, degree 5 :: looks at the first derivative"],
        "The highest derivative is d²y/dx², so the order is 2. Its power is 3, so the degree is 3.", c=od(p2**3 + 4 * p1**5 + y))
    k.m("What are the order and degree of the equation d²y/dx² = √(1 + (dy/dx)²)?", "Order 2, degree 2", ["Order 2, degree 1 :: reads the degree before removing the root", "Order 1, degree 2 :: takes dy/dx as the highest derivative", "Order 2, degree 4 :: squares twice"],
        ["Squaring removes the root: (d²y/dx²)² = 1 + (dy/dx)².", "The highest derivative has order 2 and power 2."], c=od(p2**2 - 1 - p1**2),
        trap="Clear roots and fractional powers of the derivatives before reading the degree.")
    k.h("What are the order and degree of the equation [1 + (dy/dx)²]^(3/2) = 5 d³y/dx³?", "Order 3, degree 2", ["Order 3, degree 1 :: does not clear the fractional power", "Order 1, degree 6 :: reads the power of dy/dx after squaring", "Order 3, degree 3 :: takes the numerator of 3/2 as the degree"],
        ["Squaring both sides gives [1 + (dy/dx)²]³ = 25(d³y/dx³)².", "The highest derivative is of order 3.", "Its power is 2, so the degree is 2."], c=od((1 + p1**2) ** 3 - 25 * p3**2))

    k.mt("mss-formation")
    k.e("What is the order of the differential equation of the family y = a sin x + b cos x, where a and b are arbitrary constants?", "2", ["1 :: counts only one arbitrary constant", "3 :: counts x as well as the two constants", "0 :: eliminates no constants"],
        "Each independent arbitrary constant needs one differentiation to remove it. There are two, so the order is 2 (the equation is y″ + y = 0).",
        c=2 if sp.simplify(diff(sp.Symbol("a") * sin(x) + sp.Symbol("b") * cos(x), x, 2) + sp.Symbol("a") * sin(x) + sp.Symbol("b") * cos(x)) == 0 and sp.simplify(sp.wronskian([sin(x), cos(x)], x)) != 0 else 0)
    A = sp.Symbol("A")
    k.m("What is the differential equation of the family of curves y = Ax², where A is an arbitrary constant?", "dy/dx = 2y/x", ["dy/dx = 2x :: takes A as 1", "dy/dx = y/x :: belongs to the lines y = Ax", "dy/dx = 2xy :: multiplies by x instead of dividing"],
        ["Differentiating, dy/dx = 2Ax.", "From the equation, A = y/x².", "So dy/dx = 2y/x."], p=lambda o: sp.simplify(de(o).subs(sp.Symbol("y"), A * x**2) - 2 * A * x) == 0)
    # circles (x − h)² + y² = h²: y' = (h − x)/y with h = (x² + y²)/(2x)
    rhs = (((x**2 + y**2) / (2 * x)) - x) / y
    k.h("What is the differential equation of the circles that touch the y-axis at the origin?", "dy/dx = (y² − x²)/(2xy)", ["dy/dx = (x² − y²)/(2xy) :: has the opposite sign", "dy/dx = (x² + y²)/(2xy) :: loses the negative sign of x²", "dy/dx = −x/y :: belongs to circles centred at the origin"],
        ["The family is x² + y² = 2hx.", "Differentiating, x + y dy/dx = h.", "Replacing h by (x² + y²)/(2x) gives 2xy dy/dx = y² − x²."], p=lambda o: sp.simplify(de(o) - rhs) == 0)

    k.mt("mss-general-and")
    k.e("How many arbitrary constants are there in the particular solution of a third-order differential equation?", "0", ["3 :: this is the number in the general solution", "1 :: assumes one constant always remains", "2 :: subtracts one from the order"],
        "A particular solution is found by giving definite values to all the constants of the general solution. So it has no arbitrary constant.",
        c=len((lambda g: g.subs({s: 1 for s in g.free_symbols - {x}}).free_symbols - {x})(sp.symbols("c1") + sp.symbols("c2") * x + sp.symbols("c3") * x**2)))
    k.m("What is the particular solution of dy/dx = 2x for which y = 5 when x = 2?", "y = x² + 1", ["y = x² + 5 :: takes the value of y as the constant", "y = x² − 1 :: makes a sign error in the constant", "y = 2x + 1 :: does not integrate"],
        ["Integrating, y = x² + C.", "5 = 4 + C gives C = 1.", "So y = x² + 1."], p=lambda o: (lambda g: sp.expand(diff(g, x) - 2 * x) == 0 and g.subs(x, 2) == 5)(P(o.replace("y = ", ""))))
    D2 = {"y = A eˣ + B e⁻²ˣ": (1, -2), "y = A e⁻ˣ + B e²ˣ": (-1, 2), "y = A eˣ + B e²ˣ": (1, 2), "y = A e⁻ˣ + B e⁻²ˣ": (-1, -2)}
    k.h("Which is the general solution of d²y/dx² + dy/dx − 2y = 0, where A and B are arbitrary constants?", "y = A eˣ + B e⁻²ˣ",
        ["y = A e⁻ˣ + B e²ˣ :: reverses the signs of both roots", "y = A eˣ + B e²ˣ :: solves y″ − 3y′ + 2y = 0", "y = A e⁻ˣ + B e⁻²ˣ :: solves y″ + 3y′ + 2y = 0"],
        ["Try y = eᵐˣ: m² + m − 2 = 0.", "(m − 1)(m + 2) = 0 gives m = 1 and m = −2.", "The general solution is y = A eˣ + B e⁻²ˣ."],
        p=lambda o: all(m * m + m - 2 == 0 for m in D2[o]))

    k.mt("mss-first-order")
    k.e("What is the general solution of dy/dx = 3y?", "y = C e^(3x)", ["y = 3x + C :: ignores the y on the right-hand side", "y = C e^(x/3) :: inverts the constant 3", "y = e^(3x) + C :: adds the constant instead of multiplying"],
        "Separating variables, dy/y = 3 dx, so log y = 3x + constant. Hence y = C e^(3x).", p=ode(lambda X, Y_, d: d - 3 * Y_))
    k.m("What is the integrating factor of dy/dx + (2/x)y = x² for x > 0?", "x²", ["2 log x :: gives the exponent, not the factor", "1/x² :: uses −2/x in the exponent", "x :: leaves out the coefficient 2"],
        ["The integrating factor is e raised to ∫ (2/x) dx.", "This is e^(2 log x) = x²."], p=lambda o: at({"x²": x**2, "2 log x": 2 * log(x), "1/x²": x**-2, "x": x}[o], sp.simplify(exp(integrate(2 / x, x)))), f="I.F. = e^(∫P dx) for dy/dx + Py = Q")
    k.m("What is the solution of dy/dx = x/y with y = 3 when x = 0?", "y² − x² = 9", ["y² + x² = 9 :: solves dy/dx = −x/y", "y² − x² = 3 :: uses y instead of y² for the constant", "y − x = 3 :: cancels the variables before integrating"],
        ["Separating variables, y dy = x dx.", "y²/2 = x²/2 + constant, so y² − x² = C.", "With x = 0 and y = 3, C = 9."],
        p=lambda o: (lambda e: e.subs({x: 0, y: 3}) == 0 and sp.simplify(-diff(e, x) / diff(e, y) - x / y) == 0)((lambda l, r: P(l) - P(r))(*o.split(" = "))))
    k.h("What is the solution of x dy/dx + y = 3x² for x > 0, given that y = 2 when x = 1?", "y = x² + 1/x", ["y = x² + 1 :: does not divide the constant by x", "y = x³ + 1/x :: does not divide x³ by x", "y = 3x² − 1/x :: does not integrate 3x²"],
        ["The left-hand side is d(xy)/dx, so d(xy)/dx = 3x².", "xy = x³ + C, and x = 1, y = 2 give C = 1.", "So y = x² + 1/x."],
        p=lambda o: (lambda g: sp.simplify(x * diff(g, x) + g - 3 * x**2) == 0 and g.subs(x, 1) == 2)(P(o.replace("y = ", ""))))

    k.mt("mss-growth")
    k.e("A culture grows at a rate proportional to its size and doubles every 3 hours. By what factor does it grow in 12 hours?", "16", ["8 :: doubles three times", "4 :: counts the doublings without raising 2 to that power", "24 :: multiplies 2 by 12"],
        "12 hours contain 4 doubling periods. The factor is 2⁴ = 16.", c=2 ** R(12, 3))
    k.m("A radioactive substance has a half-life of 6 years. What fraction of it has decayed after 18 years?", "7/8", ["1/8 :: gives the fraction that remains", "3/4 :: allows only two half-lives", "1/2 :: allows only one half-life"],
        ["18 years are 3 half-lives, so 1/2³ = 1/8 remains.", "The fraction that has decayed is 1 − 1/8 = 7/8."], c=1 - R(1, 2) ** 3)
    # T − 20 = 80 e^(−kt), 60 at 10 min
    k.h("A body cools from 100 °C to 60 °C in 10 minutes in surroundings at 20 °C, at a rate proportional to its excess temperature over them. What is its temperature after 20 minutes?", "40",
        ["20 :: assumes the same fall of 40 °C in each interval", "30 :: takes the excess after 20 minutes as 10 °C", "36 :: halves the temperature by the ratio 0.6 and ignores the surroundings"],
        ["The excess temperature decays exponentially: it falls from 80 °C to 40 °C in 10 minutes.", "So it halves every 10 minutes and is 20 °C after 20 minutes.", "The temperature is 20 + 20 = 40 °C."],
        c=20 + 80 * R(60 - 20, 100 - 20) ** 2, u=" °C", f="T − Tₛ = (T₀ − Tₛ)e⁻ᵏᵗ")


def _trig(o):
    return {"2x sin x + x² cos x": 2 * x * sin(x) + x**2 * cos(x), "2x cos x": 2 * x * cos(x), "2x sin x − x² cos x": 2 * x * sin(x) - x**2 * cos(x),
            "x² cos x": x**2 * cos(x)}[o]
