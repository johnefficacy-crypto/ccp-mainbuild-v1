"""QRE-MSS-A part 2: Trigonometry (30); Analytical Geometry of Two and Three Dimensions (30)."""
import sympy as sp
from sympy import (Point, Point3D, Rational as R, acos, asin, atan, cos, pi, sin, sqrt, tan)

from net_h import P

x, y, z, t = sp.symbols("x y z t")
deg = pi / 180


def D(p, q):
    return sqrt(sum((R(a) - R(b)) ** 2 for a, b in zip(p, q)))


def eq(o, *syms):
    """'3x + 4y − 7 = 0' -> expression lhs − rhs in sympy symbols x, y, z."""
    l, r = o.split(" = ")
    return sp.expand(P(l) - P(r))


def on(o, *pts):
    e = eq(o)
    return all(sp.simplify(e.subs(dict(zip(sp.symbols("x y z"), p)))) == 0 for p in pts)


def num_id(f, vals=(0.37, 0.81, 1.13)):
    """Numerical identity test of f(θ) = 0 at several angles."""
    return all(abs(complex(sp.N(f(v)))) < 1e-9 for v in vals)


def val(o, v):
    """Evaluate a trigonometric option such as '2 cosec θ' at θ = v."""
    c = {"sin θ": sp.sin(v), "cos θ": sp.cos(v), "tan θ": sp.tan(v), "sec θ": 1 / sp.cos(v), "cosec θ": 1 / sp.sin(v), "cot θ": 1 / sp.tan(v),
         "tan 2θ": sp.tan(2 * v), "sin 2θ": sp.sin(2 * v), "cos 2θ": sp.cos(2 * v), "cot 2θ": 1 / sp.tan(2 * v)}
    m = 1
    if o[0].isdigit():
        m, o = int(o[0]), o[1:].strip()
    return m * c[o]


def add_all(k):
    # ───────────────── Trigonometry (9/12/9) ─────────────────
    k.mt("mss-angles")
    k.e("What is 150° in radians?", "5π/6", ["2π/3 :: this is 120°", "3π/4 :: this is 135°", "6π/5 :: inverts the ratio 150/180"],
        "Multiply degrees by π/180. So 150° = 150π/180 = 5π/6.", c=150 * deg, f="Radians = degrees × π/180")
    k.m("An arc of a circle of radius 21 cm subtends 60° at the centre. What is the length of the arc? (Take π = 22/7.)", "22",
        ["11 :: takes 30° instead of 60°", "44 :: uses the diameter instead of the radius", "1260 :: multiplies the radius by the angle in degrees"],
        ["60° = π/3 radians.", "Arc = rθ = 21 × (22/7) × (1/3) = 22 cm."], c=21 * R(22, 7) / 3, u=" cm", f="s = rθ, with θ in radians")
    k.h("What is the angle between the hands of a clock at 3:40?", "130",
        ["150 :: treats the hour hand as still at 3", "120 :: moves the hour hand on to 4", "140 :: moves the hour hand by 10° instead of 20°"],
        ["The minute hand is at 40 × 6° = 240°.", "The hour hand is at 3 × 30° + 40 × ½° = 110°.", "The angle is 240° − 110° = 130°."],
        c=40 * 6 - (3 * 30 + 40 * R(1, 2)), u="°")

    k.mt("mss-trigonometrical-ratios")
    k.e("If sin θ = 5/13 and θ is acute, what is tan θ?", "5/12",
        ["12/13 :: this is cos θ", "12/5 :: this is cot θ", "13/12 :: this is sec θ"],
        "The third side is √(13² − 5²) = 12. So tan θ = opposite/adjacent = 5/12.", c=tan(asin(R(5, 13))))
    k.e("What is the value of sin 60° cos 30° + cos 60° sin 30°?", "1",
        ["1/2 :: gives cos 60°, the value of the difference form", "√3/2 :: takes only one of the ratios", "3/4 :: leaves out the second product"],
        "The products are (√3/2)(√3/2) = 3/4 and (1/2)(1/2) = 1/4. Their sum is 1, which is sin 90°.",
        c=sin(60 * deg) * cos(30 * deg) + cos(60 * deg) * sin(30 * deg))
    k.m("Which expression equals sin θ/(1 + cos θ) + (1 + cos θ)/sin θ?", "2 cosec θ",
        ["2 sec θ :: writes 1/cos θ for 1/sin θ", "2 sin θ :: inverts the final ratio", "2 cot θ :: leaves an extra cos θ in the numerator"],
        ["Common denominator: [sin²θ + (1 + cos θ)²]/[sin θ(1 + cos θ)].", "Numerator = 2 + 2cos θ = 2(1 + cos θ).", "The expression is 2/sin θ = 2 cosec θ."],
        p=lambda o: num_id(lambda v: sin(v) / (1 + cos(v)) + (1 + cos(v)) / sin(v) - val(o, v)))
    s = sp.solve([x + y - R(17, 13), x**2 + y**2 - 1], [x, y])
    k.m("If sec θ + tan θ = 5, what is sec θ?", "13/5",
        ["12/5 :: this is tan θ", "5/13 :: this is cos θ", "26/5 :: does not halve the sum"],
        ["(sec θ + tan θ)(sec θ − tan θ) = 1, so sec θ − tan θ = 1/5.", "Adding, 2 sec θ = 26/5, so sec θ = 13/5."],
        c=sp.solve([x + y - 5, x**2 - y**2 - 1], [x, y])[0][0], f="sec²θ − tan²θ = 1")
    k.h("If sin θ + cos θ = 7/5, what is sin³ θ + cos³ θ?", "91/125",
        ["343/125 :: cubes the sum", "259/125 :: adds the product instead of subtracting it", "133/125 :: subtracts half the product only"],
        ["Squaring: 1 + 2 sin θ cos θ = 49/25, so sin θ cos θ = 12/25.", "sin³θ + cos³θ = (sin θ + cos θ)(1 − sin θ cos θ).", "This is (7/5)(13/25) = 91/125."],
        c=sum(v**3 for v in sp.solve([x + y - R(7, 5), x**2 + y**2 - 1], [x, y])[0]), f="a³ + b³ = (a + b)(a² − ab + b²)")

    k.mt("mss-sum-and-difference")
    k.e("What is the value of sin 75°?", "(√6 + √2)/4", ["(√6 − √2)/4 :: this is sin 15°", "(√3 + 1)/4 :: loses a factor √2", "(√3 + √2)/2 :: adds sin 60° and sin 45°"],
        "sin 75° = sin(45° + 30°) = sin 45° cos 30° + cos 45° sin 30°. This is (√6 + √2)/4.",
        c=sp.expand(sin(45 * deg) * cos(30 * deg) + cos(45 * deg) * sin(30 * deg)), f="sin(A + B) = sin A cos B + cos A sin B")
    k.m("If tan A = 1/2 and tan B = 1/3, where A and B are acute, what is A + B?", "45",
        ["30 :: guesses from tan 30° = 1/√3", "60 :: takes tan(A + B) as √3", "90 :: treats 1 − tan A tan B as zero"],
        ["tan(A + B) = (1/2 + 1/3)/(1 − 1/6) = (5/6)/(5/6) = 1.", "So A + B = 45°."],
        c=sp.nsimplify(sp.N((atan(R(1, 2)) + atan(R(1, 3))) / deg, 30), rational=True, tolerance=1e-20), u="°", f="tan(A + B) = (tan A + tan B)/(1 − tan A tan B)")
    k.m("What is the value of cos 80° cos 20° + sin 80° sin 20°?", "1/2",
        ["√3/2 :: takes sin 60° instead of cos 60°", "−1/2 :: takes cos 120° instead of cos 60°", "1 :: ignores that the angles differ"],
        "The expression has the form cos A cos B + sin A sin B = cos(A − B). So it is cos 60° = 1/2.",
        c=sp.nsimplify(sp.N(cos(80 * deg) * cos(20 * deg) + sin(80 * deg) * sin(20 * deg), 30), rational=True, tolerance=1e-20), f="cos(A − B) = cos A cos B + sin A sin B")
    k.h("What is the greatest value of 5 sin x + 12 cos x + 3?", "16",
        ["20 :: adds all three numbers", "13 :: leaves out the constant 3", "10 :: subtracts the constant 3"],
        ["a sin x + b cos x has greatest value √(a² + b²).", "√(25 + 144) = 13.", "Adding 3 gives 16."],
        c=sqrt(5**2 + 12**2) + 3)
    k.h("What is the value of tan 20° + tan 25° + tan 20° tan 25°?", "1",
        ["√3 :: takes the sum of the angles as 60°", "0 :: moves the product to the wrong side", "1/√3 :: takes the sum of the angles as 30°"],
        ["20° + 25° = 45°, so (tan 20° + tan 25°)/(1 − tan 20° tan 25°) = 1.", "Hence tan 20° + tan 25° = 1 − tan 20° tan 25°.", "The required value is 1."],
        c=sp.nsimplify(sp.N(tan(20 * deg) + tan(25 * deg) + tan(20 * deg) * tan(25 * deg), 30), rational=True, tolerance=1e-20))

    k.mt("mss-multiple")
    k.e("If cos θ = 3/5, what is cos 2θ?", "−7/25", ["7/25 :: reverses the subtraction", "6/5 :: doubles cos θ", "18/25 :: forgets to subtract 1"],
        "cos 2θ = 2cos²θ − 1 = 18/25 − 1 = −7/25.", c=cos(2 * acos(R(3, 5))).expand(trig=True), f="cos 2θ = 2cos²θ − 1")
    k.e("What is the value of 2 sin 15° cos 15°?", "1/2", ["1 :: takes the value of sin 90°", "√3/2 :: takes cos 30° instead of sin 30°", "1/4 :: leaves out the factor 2"],
        "2 sin θ cos θ = sin 2θ, so the value is sin 30° = 1/2.", c=sp.simplify(2 * sin(15 * deg) * cos(15 * deg)), f="sin 2θ = 2 sin θ cos θ")
    k.m("If tan(θ/2) = 1/2, what is sin θ?", "4/5",
        ["3/5 :: this is cos θ", "4/3 :: this is tan θ", "2/5 :: leaves out the factor 2 in the numerator"],
        ["sin θ = 2t/(1 + t²) with t = tan(θ/2).", "This is 1/(1 + 1/4) = 4/5."], c=sp.simplify(sin(2 * atan(R(1, 2)))), f="sin θ = 2t/(1 + t²)")
    k.m("Which expression equals (1 − cos 2θ)/sin 2θ?", "tan θ",
        ["cot θ :: uses 1 + cos 2θ in the numerator", "tan 2θ :: does not halve the angle", "sin θ :: cancels cos θ as well"],
        ["1 − cos 2θ = 2 sin²θ and sin 2θ = 2 sin θ cos θ.", "The ratio is sin θ/cos θ = tan θ."],
        p=lambda o: num_id(lambda v: (1 - cos(2 * v)) / sin(2 * v) - val(o, v)))
    k.h("What is the value of cos 20° cos 40° cos 80°?", "1/8",
        ["1/4 :: divides by 2 twice instead of three times", "√3/8 :: this is sin 20° sin 40° sin 80°", "1/16 :: includes the extra factor cos 60°"],
        ["Multiply and divide by 2 sin 20°, using 2 sin θ cos θ = sin 2θ repeatedly.", "The product becomes sin 160°/(8 sin 20°).", "sin 160° = sin 20°, so the value is 1/8."],
        c=sp.nsimplify(sp.N(cos(20 * deg) * cos(40 * deg) * cos(80 * deg), 30), rational=True, tolerance=1e-20))

    k.mt("mss-inverse")
    k.e("What is the principal value of sin⁻¹(−1/2)?", "−π/6", ["7π/6 :: lies outside the principal range", "−π/3 :: uses the angle whose sine is −√3/2", "5π/6 :: uses the sine +1/2 in the second quadrant"],
        "The principal range of sin⁻¹ is [−π/2, π/2]. Since sin(−π/6) = −1/2, the principal value is −π/6.", c=asin(R(-1, 2)))
    k.m("What is the value of cos(sin⁻¹(8/17))?", "15/17",
        ["8/17 :: treats cos and sin⁻¹ as cancelling", "8/15 :: this is the tangent of the angle", "9/17 :: subtracts 8 from 17"],
        ["Let θ = sin⁻¹(8/17), so sin θ = 8/17.", "cos θ = √(1 − 64/289) = √(225/289) = 15/17."], c=cos(asin(R(8, 17))))
    k.m("What is the principal value of cos⁻¹(cos(7π/6))?", "5π/6",
        ["7π/6 :: lies outside the principal range [0, π]", "π/6 :: loses the negative sign of the cosine", "−π/6 :: subtracts π and changes the sign"],
        ["7π/6 is outside [0, π], so it is not the answer.", "cos(7π/6) = −√3/2 = cos(5π/6).", "The principal value is 5π/6."], c=acos(cos(7 * pi / 6)))
    k.h("What is the value of tan⁻¹ 1 + tan⁻¹ 2 + tan⁻¹ 3?", "π",
        ["0 :: does not add π when the product of the arguments exceeds 1", "3π/4 :: gives the sum of the last two terms", "π/2 :: takes tan⁻¹ 2 + tan⁻¹ 3 as π/4"],
        ["For tan⁻¹ 2 + tan⁻¹ 3 the product 2 × 3 exceeds 1, so the sum is π + tan⁻¹(5/(1 − 6)).", "This is π − π/4 = 3π/4.", "Adding tan⁻¹ 1 = π/4 gives π."],
        c=sp.nsimplify(sp.N((atan(1) + atan(2) + atan(3)) / pi, 30), rational=True, tolerance=1e-20) * pi)

    k.mt("mss-height")
    k.e("From a point 30 m from the foot of a tower on level ground, the angle of elevation of its top is 60°. How tall is the tower?", "30√3",
        ["10√3 :: uses tan 30°", "15√3 :: uses sin 60° with 30 m as the hypotenuse", "60 :: finds the slant distance to the top"],
        "tan 60° = height/30, so the height is 30√3 m.", c=30 * tan(pi / 3), u=" m")
    k.m("From the top of a cliff 60 m high, the angles of depression of two boats in line with its foot, on the same side, are 45° and 30°. How far apart are the boats?",
        "60(√3 − 1)", ["60(√3 + 1) :: adds the distances, as if the boats were on opposite sides", "60√3 :: gives the distance of the farther boat from the foot",
                      "20(3 − √3) :: takes the farther angle as 60°"],
        ["The nearer boat is 60/tan 45° = 60 m from the foot.", "The farther boat is 60/tan 30° = 60√3 m from the foot.", "They are 60(√3 − 1) m apart."],
        c=60 / tan(pi / 6) - 60 / tan(pi / 4), u=" m")
    k.m("A 10 m ladder leans against a vertical wall and makes 60° with level ground. How high up the wall does it reach?", "5√3",
        ["5 :: gives the distance of its foot from the wall", "10√3 :: uses tan 60° with 10 m as the base", "10√3/3 :: uses tan 30° with 10 m as the base"],
        "The ladder is the hypotenuse, so the height is 10 sin 60° = 5√3 m.", c=10 * sin(pi / 3), u=" m")
    h_ = sp.solve(x / tan(pi / 6) - x / tan(pi / 3) - 40, x)[0]
    k.h("The angle of elevation of the top of a tower is 30°. On walking 40 m towards the tower on level ground, it becomes 60°. What is the height of the tower?", "20√3",
        ["40√3 :: takes 40 m as the remaining distance", "20 :: gives the remaining distance to the tower", "40√3/3 :: takes 40 m as the original distance"],
        ["Let the height be h; the distances are h√3 and h/√3.", "h√3 − h/√3 = 40, so 2h/√3 = 40.", "h = 20√3 m."], c=h_, u=" m")

    k.mt("mss-properties")
    k.e("In triangle ABC, A = 30°, B = 45° and a = 6 cm. What is b?", "6√2",
        ["3√2 :: leaves out the division by sin A", "9 :: takes sides as proportional to angles", "6√3 :: uses sin 60° in place of sin 45°"],
        "By the sine rule, b = a sin B/sin A = 6 × (1/√2)/(1/2) = 6√2 cm.", c=6 * sin(pi / 4) / sin(pi / 6), u=" cm", f="a/sin A = b/sin B = c/sin C")
    k.m("The sides of a triangle are 7 cm, 8 cm and 13 cm. What is its largest angle?", "120",
        ["60 :: loses the negative sign of the cosine", "90 :: assumes the triangle is right-angled", "150 :: takes the cosine as −√3/2"],
        ["The largest angle is opposite 13 cm.", "cos C = (49 + 64 − 169)/(2 × 7 × 8) = −56/112 = −1/2.", "So C = 120°."],
        c=acos(R(49 + 64 - 169, 2 * 7 * 8)) / deg, u="°", f="cos C = (a² + b² − c²)/(2ab)")
    area = sp.sqrt(21 * 8 * 7 * 6)
    k.h("The sides of a triangle are 13 cm, 14 cm and 15 cm. What is the radius of its inscribed circle?", "4",
        ["65/8 :: this is the radius of the circumscribed circle", "2 :: divides the area by the perimeter", "8 :: gives the diameter"],
        ["s = 21, and the area is √(21 × 8 × 7 × 6) = 84 cm².", "Inradius = area/s = 84/21 = 4 cm."], c=area / 21, u=" cm", f="r = Δ/s")
    k.h("In triangle ABC, a = 2b and the angles satisfy A = 3B. What is the angle C?", "60",
        ["90 :: gives the angle A", "30 :: gives the angle B", "45 :: takes the three angles as unrelated to the sides"],
        ["By the sine rule sin 3B = 2 sin B, so 3 − 4 sin²B = 2.", "sin B = 1/2, so B = 30° (150° is impossible) and A = 90°.", "C = 180° − 120° = 60°."],
        c=[180 - 4 * b for b in range(1, 45) if abs(sp.N(sin(3 * b * deg) - 2 * sin(b * deg), 20)) < 1e-12][0], u="°")

    # ───────── Analytical Geometry of Two and Three Dimensions (9/12/9) ─────────
    k.mt("mss-rectangular")
    k.e("What is the distance between the points (−2, 3) and (4, −5)?", "10",
        ["2√2 :: subtracts the coordinates without regard to their signs", "14 :: adds the two differences", "100 :: does not take the square root"],
        "The differences are 6 and −8. So the distance is √(36 + 64) = 10.", c=D((-2, 3), (4, -5)), f="√((x₂ − x₁)² + (y₂ − y₁)²)")
    k.m("In what ratio does the x-axis divide the line segment joining A(2, −3) and B(5, 6), measured from A?", "1 : 2",
        ["2 : 1 :: measures the ratio from B", "2 : 5 :: uses the x-coordinates", "1 : 3 :: compares one part with the whole segment"],
        ["On the x-axis y = 0; let the ratio be k : 1.", "(6k − 3)/(k + 1) = 0 gives k = 1/2.", "The ratio is 1 : 2."],
        p=lambda o: (lambda m, n: R(m * 6 + n * -3, m + n) == 0)(*map(int, o.split(" : "))))
    k.m("What is the area of the triangle with vertices (1, 2), (4, 6) and (7, 1)?", "13.5",
        ["27 :: does not halve the determinant", "6.75 :: halves twice", "9.5 :: loses the negative sign of 4(1 − 2)"],
        ["Area = ½|1(6 − 1) + 4(1 − 2) + 7(2 − 6)|.", "This is ½|5 − 4 − 28| = 27/2 = 13.5 square units."],
        c=abs(sp.Triangle((1, 2), (4, 6), (7, 1)).area))

    k.mt("mss-equation-of-a-line")
    k.e("What is the slope of the line 3x − 4y + 8 = 0?", "3/4", ["−3/4 :: makes a sign error when moving 4y", "4/3 :: inverts the slope", "2 :: gives the y-intercept"],
        "Writing it as y = (3/4)x + 2 shows that the slope is 3/4.", c=sp.solve(3 * x - 4 * y + 8, y)[0].diff(x), f="y = mx + c")
    k.m("What is the equation of the line through (2, −1) perpendicular to 2x + 3y = 5?", "3x − 2y = 8",
        ["2x + 3y = 1 :: is parallel, not perpendicular", "3x + 2y = 4 :: has slope −3/2 instead of 3/2", "3x − 2y = 4 :: makes a sign error with the y-coordinate"],
        ["The given line has slope −2/3, so the perpendicular has slope 3/2.", "y + 1 = (3/2)(x − 2) simplifies to 3x − 2y = 8."],
        p=lambda o: on(o, (2, -1)) and eq(o).coeff(x) * 2 + eq(o).coeff(y) * 3 == 0)
    k.h("What is the acute angle between the lines y = 2x + 1 and y = −3x + 4?", "45",
        ["30 :: takes the tangent as 1/√3", "60 :: takes the tangent as √3", "90 :: treats the lines as perpendicular"],
        ["tan θ = |(2 − (−3))/(1 + 2 × (−3))| = |5/(−5)| = 1.", "So θ = 45°."], c=atan(abs(R(2 + 3, 1 - 6))) / deg, u="°", f="tan θ = |(m₁ − m₂)/(1 + m₁m₂)|")

    k.mt("mss-distance-of-a-point")
    k.e("What is the distance of the point (3, −2) from the line 4x − 3y + 2 = 0?", "4",
        ["20 :: does not divide by 5", "8/5 :: makes a sign error with the y-coordinate", "18/5 :: leaves out the constant term"],
        "The distance is |4(3) − 3(−2) + 2|/√(16 + 9) = 20/5 = 4.", c=sp.Line(4 * x - 3 * y + 2).distance(Point(3, -2)), f="|ax₁ + by₁ + c|/√(a² + b²)")
    k.m("What is the distance between the parallel lines 3x + 4y = 10 and 6x + 8y = 5?", "3/2",
        ["1 :: subtracts the constants without making the coefficients equal", "1/2 :: divides 5 by 10", "5/2 :: adds the constants instead of subtracting"],
        ["Write the second line as 3x + 4y = 5/2.", "Distance = |10 − 5/2|/√(9 + 16) = (15/2)/5 = 3/2."],
        c=sp.Line(3 * x + 4 * y - 10).distance(Point(0, R(5, 8))))
    k.h("The perpendicular from the origin to the line x + y = c is 3√2 units long, where c > 0. What area does the line cut off with the axes, in square units?", "18",
        ["36 :: does not halve the product of the intercepts", "9 :: takes the intercepts as 3√2 each", "12 :: gives the sum of the two intercepts"],
        ["c/√2 = 3√2 gives c = 6.", "The intercepts are 6 and 6.", "Area = ½ × 6 × 6 = 18."], c=sp.solve(x / sqrt(2) - 3 * sqrt(2), x)[0] ** 2 / 2)

    k.mt("mss-equation-of-a-circle")
    k.e("What are the centre and radius of the circle x² + y² − 6x + 4y − 12 = 0?", "Centre (3, −2), radius 5",
        ["Centre (−3, 2), radius 5 :: reverses the signs of the centre", "Centre (3, −2), radius 25 :: gives the square of the radius", "Centre (6, −4), radius 5 :: does not halve the coefficients"],
        "Completing squares gives (x − 3)² + (y + 2)² = 25. So the centre is (3, −2) and the radius is 5.",
        c="Centre ({}, −{}), radius {}".format(sp.Circle(x**2 + y**2 - 6 * x + 4 * y - 12).center.x, -sp.Circle(x**2 + y**2 - 6 * x + 4 * y - 12).center.y,
                                             sp.Circle(x**2 + y**2 - 6 * x + 4 * y - 12).radius))
    k.m("What is the equation of the circle with (1, 2) and (5, 6) as ends of a diameter?", "x² + y² − 6x − 8y + 17 = 0",
        ["x² + y² + 6x + 8y + 17 = 0 :: reverses the signs of the centre", "x² + y² − 6x − 8y + 25 = 0 :: gives a point circle with radius 0", "x² + y² − 6x − 8y − 7 = 0 :: uses the diameter in place of the radius"],
        ["(x − 1)(x − 5) + (y − 2)(y − 6) = 0.", "Expanding: x² + y² − 6x − 8y + 17 = 0."],
        p=lambda o: sp.expand(eq(o) - ((x - 1) * (x - 5) + (y - 2) * (y - 6))) == 0, f="(x − x₁)(x − x₂) + (y − y₁)(y − y₂) = 0")
    k.h("For which positive value of c is the line y = 2x + c a tangent to the circle x² + y² = 20?", "10",
        ["20 :: takes c as r²", "2√5 :: takes c equal to the radius", "100 :: does not take the square root"],
        ["The centre (0, 0) must be at distance √20 from 2x − y + c = 0.", "c/√5 = √20, so c = √100 = 10."],
        c=max(sp.solve(sp.discriminant(x**2 + (2 * x + t) ** 2 - 20, x), t)), f="c² = r²(1 + m²)")

    k.mt("mss-parabola")
    k.e("What is the focus of the parabola y² = 12x?", "(3, 0)", ["(0, 3) :: places the focus on the wrong axis", "(12, 0) :: does not divide by 4", "(−3, 0) :: this point lies on the directrix"],
        "Comparing with y² = 4ax gives 4a = 12, so a = 3. The focus is (a, 0) = (3, 0).",
        p=lambda o: (lambda f, g: sp.expand((x - f) ** 2 + (y - g) ** 2 - (x + f) ** 2 - (y**2 - 12 * x)) == 0)(*eval(o.replace("−", "-"))))
    k.m("What is the length of the latus rectum of the ellipse x²/25 + y²/16 = 1?", "32/5",
        ["25/2 :: interchanges a and b", "16/5 :: gives the semi-latus rectum", "8 :: gives the length of the minor axis"],
        ["Here a = 5 and b² = 16.", "Latus rectum = 2b²/a = 32/5."], c=2 * sp.Ellipse(Point(0, 0), 5, 4).semilatus_rectum, f="2b²/a")
    k.h("Which value of c makes the line y = x + c a tangent to the parabola y² = 8x?", "2",
        ["8 :: takes c as 4a", "4 :: takes c as 2a", "−2 :: gives a line that cuts the parabola twice"],
        ["Substituting: (x + c)² = 8x, so x² + (2c − 8)x + c² = 0.", "Equal roots need (2c − 8)² = 4c².", "This gives 64 − 32c = 0, so c = 2."],
        c=sp.solve(sp.discriminant((x + t) ** 2 - 8 * x, x), t)[0], f="c = a/m for y² = 4ax")

    k.mt("mss-eccentricity")
    k.e("What is the eccentricity of the ellipse x²/25 + y²/9 = 1?", "4/5", ["3/5 :: gives b/a", "5/4 :: inverts the ratio, but an ellipse has e < 1", "16/25 :: gives e²"],
        "e² = 1 − b²/a² = 1 − 9/25 = 16/25, so e = 4/5.", c=sp.Ellipse(Point(0, 0), 5, 3).eccentricity, f="e = √(1 − b²/a²)")
    k.m("What is the eccentricity of the hyperbola 9x² − 16y² = 144?", "5/4",
        ["5/3 :: uses the conjugate hyperbola", "√7/4 :: uses the formula for an ellipse", "25/16 :: gives e²"],
        ["Dividing by 144 gives x²/16 − y²/9 = 1.", "e² = 1 + 9/16 = 25/16, so e = 5/4."], c=sqrt(1 + R(9, 16)), f="e = √(1 + b²/a²)")
    k.h("The latus rectum of an ellipse is equal to half of its major axis. What is its eccentricity?", "1/√2",
        ["1/2 :: gives e²", "√3/2 :: takes the latus rectum as half of the semi-major axis", "1/√3 :: takes b² as 2a²/3"],
        ["2b²/a = ½ × 2a = a, so b²/a² = 1/2.", "e² = 1 − 1/2 = 1/2, so e = 1/√2."], c=[v for v in sp.solve(2 * (1 - x**2) - 1, x) if v > 0][0])

    k.mt("mss-points-and-distance")
    k.e("What is the distance between (1, −2, 3) and (3, 1, −3)?", "7", ["49 :: does not take the square root", "√5 :: subtracts without regard to signs", "11 :: adds the three differences"],
        "The differences are 2, 3 and −6. So the distance is √(4 + 9 + 36) = 7.", c=D((1, -2, 3), (3, 1, -3)))
    k.m("Which point divides the join of A(1, 2, 3) and B(4, −4, 9) internally in the ratio 2 : 1?", "(3, −2, 7)",
        ["(2, 0, 5) :: divides AB in the ratio 1 : 2", "(5/2, −1, 6) :: is the midpoint", "(7, −10, 15) :: divides AB externally in the ratio 2 : 1"],
        ["x = (2 × 4 + 1 × 1)/3 = 3.", "y = (2 × (−4) + 1 × 2)/3 = −2 and z = (2 × 9 + 1 × 3)/3 = 7.", "The point is (3, −2, 7)."],
        c="({}, {}, {})".format(*[(2 * q + p) / R(3) for p, q in zip((1, 2, 3), (4, -4, 9))]).replace("-", "−"))
    k.h("What is the distance of the point (3, 4, 5) from the x-axis?", "√41",
        ["3 :: gives the distance from the yz-plane", "5 :: gives the distance from the xy-plane", "5√2 :: gives the distance from the origin"],
        ["The foot of the perpendicular on the x-axis is (3, 0, 0).", "Distance = √(4² + 5²) = √41."], c=sp.Line3D(Point3D(0, 0, 0), Point3D(1, 0, 0)).distance(Point3D(3, 4, 5)))

    k.mt("mss-direction-cosines")
    k.e("The direction ratios of a line are 2, −1, 2. What are its direction cosines?", "2/3, −1/3, 2/3",
        ["2/9, −1/9, 2/9 :: divides by the sum of squares, not its root", "2/3, 1/3, 2/3 :: loses the negative sign", "2/5, −1/5, 2/5 :: divides by the sum of the magnitudes"],
        "√(4 + 1 + 4) = 3. Dividing each direction ratio by 3 gives 2/3, −1/3, 2/3.",
        c=", ".join(str(R(v, 3)) for v in (2, -1, 2)).replace("-", "−") if sqrt(4 + 1 + 4) == 3 else "")
    k.m("A line makes angles 60° and 45° with the positive x- and y-axes, and an acute angle with the positive z-axis. What is that acute angle?", "60",
        ["45 :: assumes two of the angles must be equal to 45°", "75 :: makes the three angles add up to 180°", "30 :: takes cos²γ as 3/4"],
        ["cos²60° + cos²45° + cos²γ = 1.", "1/4 + 1/2 + cos²γ = 1, so cos²γ = 1/4.", "γ is acute, so γ = 60°."],
        c=acos(sqrt(1 - cos(pi / 3) ** 2 - cos(pi / 4) ** 2)) / deg, u="°", f="cos²α + cos²β + cos²γ = 1")
    u1, u2 = sp.Matrix([1, 1, 0]), sp.Matrix([0, 1, 1])
    k.h("A line makes angles α, β and γ with the coordinate axes. What is the value of sin²α + sin²β + sin²γ?", "2",
        ["1 :: this is the sum of the squares of the cosines", "3 :: does not subtract the sum of the squared cosines", "0 :: subtracts the squared cosines too often"],
        ["cos²α + cos²β + cos²γ = 1.", "Replacing each cos² by 1 − sin² gives 3 − (sin²α + sin²β + sin²γ) = 1.", "So the sum is 2."],
        c=sum(1 - (R(v) / 7) ** 2 for v in (2, 3, 6)))

    k.mt("mss-equation-of-a-plane")
    k.m("What is the equation of the plane through (1, 2, −1) with normal in the direction (2, −3, 4)?", "2x − 3y + 4z + 8 = 0",
        ["2x − 3y + 4z − 8 = 0 :: makes a sign error in the constant", "x + 2y − z + 8 = 0 :: uses the point as the normal", "2x + 3y + 4z − 4 = 0 :: loses the sign of the y-coefficient"],
        ["2(x − 1) − 3(y − 2) + 4(z + 1) = 0.", "This simplifies to 2x − 3y + 4z + 8 = 0."],
        p=lambda o: on(o, (1, 2, -1)) and sp.Matrix([eq(o).coeff(v) for v in (x, y, z)]).cross(sp.Matrix([2, -3, 4])).norm() == 0)
    k.m("What is the angle between the planes x + y = 1 and y + z = 1?", "60",
        ["90 :: assumes the planes are perpendicular", "45 :: uses the length of only one normal", "30 :: takes the sine instead of the cosine"],
        ["The normals are (1, 1, 0) and (0, 1, 1).", "cos θ = 1/(√2 × √2) = 1/2.", "So θ = 60°."], c=acos(u1.dot(u2) / (u1.norm() * u2.norm())) / deg, u="°")
    tt = sp.solve((1 + 2 * t) + (2 + t) + (3 - 2 * t) - 8, t)[0]
    k.h("At which point does the line (x − 1)/2 = (y − 2)/1 = (z − 3)/(−2) meet the plane x + y + z = 8?", "(5, 4, −1)",
        ["(3, 3, 1) :: takes the parameter as 1", "(1, 2, 3) :: takes the fixed point on the line", "(5, 4, 7) :: uses +2 for the z-direction"],
        ["A point on the line is (1 + 2t, 2 + t, 3 − 2t).", "The sum of the coordinates is 6 + t = 8, so t = 2.", "The point is (5, 4, −1)."],
        c="({}, {}, {})".format(1 + 2 * tt, 2 + tt, 3 - 2 * tt).replace("-", "−"))

    k.mt("mss-equation-of-a-sphere")
    k.e("What is the radius of the sphere x² + y² + z² − 2x + 4y − 6z − 2 = 0?", "4", ["16 :: gives the square of the radius", "2√3 :: subtracts the 2 instead of adding it", "√58 :: does not halve the coefficients"],
        "Completing squares gives (x − 1)² + (y + 2)² + (z − 3)² = 14 + 2 = 16. So the radius is 4.", c=sqrt(1 + 4 + 9 + 2), f="√(u² + v² + w² − d)")
    k.m("What is the equation of the sphere with centre (2, −1, 3) that passes through the origin?", "x² + y² + z² − 4x + 2y − 6z = 0",
        ["x² + y² + z² + 4x − 2y + 6z = 0 :: reverses the signs of the centre", "x² + y² + z² − 2x + y − 3z = 0 :: does not double the coordinates of the centre",
         "x² + y² + z² − 4x + 2y − 6z = 14 :: does not pass through the origin"],
        ["The radius squared is 4 + 1 + 9 = 14.", "(x − 2)² + (y + 1)² + (z − 3)² = 14.", "Expanding gives x² + y² + z² − 4x + 2y − 6z = 0."],
        p=lambda o: sp.expand(eq(o) - ((x - 2) ** 2 + (y + 1) ** 2 + (z - 3) ** 2 - 14)) == 0)
    k.h("The plane x + 2y + 2z = 9 cuts the sphere x² + y² + z² = 25 in a circle. What is the radius of the circle?", "4",
        ["3 :: gives the distance of the plane from the centre", "2 :: subtracts the distance 3 from the radius 5", "16 :: does not take the square root"],
        ["The distance of the plane from the origin is 9/√(1 + 4 + 4) = 3.", "The radius of the circle is √(25 − 9) = 4."],
        c=sqrt(25 - sp.Plane(Point3D(9, 0, 0), normal_vector=(1, 2, 2)).distance(Point3D(0, 0, 0)) ** 2))
