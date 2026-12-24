# QRE-MSS-A — mathematics-senior-secondary — SME review sheet (230 Q)

Levels {'L1': 69, 'L2': 92, 'L3': 69} · key positions {'B': 58, 'C': 57, 'A': 58, 'D': 57} · microtopics covered 66/66
Status `ai_drafted` / `draft`. ⚠ = verify_fact (statute / rate / threshold — check against current official text).


---

## MSS-001 · L1 · easy · Sets, operations on sets and Venn diagrams · None

How many subsets does the set {p, q, r, s, t} have?

- **A.** 25  _(error: squares the number of elements)_
- **B.** 32 ✅
- **C.** 10  _(error: counts only the subsets with two elements)_
- **D.** 31  _(error: leaves out one subset, as if finding proper subsets)_

**Working**

1. Each of the 5 elements is either in or out of a subset.
2. Number of subsets = 2⁵ = 32.

**Formula:** Number of subsets = 2ⁿ  
**Trap:** Common wrong answer '25': squares the number of elements.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-002 · L2 · medium · Sets, operations on sets and Venn diagrams · None

How many integers from 1 to 60 are divisible by 3 or by 5?

- **A.** 24  _(error: removes the multiples of 15 twice)_
- **B.** 32  _(error: adds the two counts without removing the multiples of 15)_
- **C.** 28 ✅
- **D.** 4  _(error: counts only the multiples of both 3 and 5)_

**Working**

1. Multiples of 3: 20; multiples of 5: 12; multiples of 15: 4.
2. Union = 20 + 12 − 4 = 28.

**Formula:** n(A ∪ B) = n(A) + n(B) − n(A ∩ B)  
**Trap:** Common wrong answer '32': adds the two counts without removing the multiples of 15.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-003 · L2 · medium · Sets, operations on sets and Venn diagrams · None

In a group of 80 cadets, 45 swim, 38 row and 12 do neither. How many cadets do both?

- **A.** 30  _(error: counts the cadets who only swim)_
- **B.** 27  _(error: adds the 12 cadets who do neither to the correct answer)_
- **C.** 15 ✅
- **D.** 3  _(error: ignores the 12 cadets who do neither)_

**Working**

1. Cadets who do at least one = 80 − 12 = 68.
2. Both = 45 + 38 − 68 = 15.

**Formula:** n(A ∩ B) = n(A) + n(B) − n(A ∪ B)  
**Trap:** Common wrong answer '3': ignores the 12 cadets who do neither.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-004 · L3 · hard · Sets, operations on sets and Venn diagrams · None

In a survey of 100 people, 50 read paper A, 45 read B and 40 read C. 20 read both A and B, 15 both B and C, 18 both C and A, and 8 read all three. How many read exactly one paper?

- **A.** 53 ✅
- **B.** 90  _(error: finds those who read at least one paper)_
- **C.** 29  _(error: finds those who read exactly two papers)_
- **D.** 82  _(error: subtracts each overlap only once from the total of 135)_

**Working**

1. Only A = 50 − 20 − 18 + 8 = 20.
2. Only B = 45 − 20 − 15 + 8 = 18.
3. Only C = 40 − 15 − 18 + 8 = 15.
4. Exactly one = 20 + 18 + 15 = 53.

**Formula:**   
**Trap:** Common wrong answer '90': finds those who read at least one paper.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-005 · L1 · easy · De Morgan laws, Cartesian product and relations · None

Let U = {1, 2, …, 10}, A = {2, 4, 6, 8} and B = {1, 2, 3, 4}. What is (A ∪ B)′?

- **A.** {2, 4}  _(error: this is A ∩ B)_
- **B.** {5, 7, 9, 10} ✅
- **C.** {1, 2, 3, 4, 6, 8}  _(error: this is A ∪ B)_
- **D.** {1, 3, 5, 6, 7, 8, 9, 10}  _(error: this is (A ∩ B)′)_

**Working**

1. A ∪ B = {1, 2, 3, 4, 6, 8}.
2. Its complement is {5, 7, 9, 10}, which equals A′ ∩ B′ by De Morgan's law.

**Formula:** (A ∪ B)′ = A′ ∩ B′  
**Trap:** Common wrong answer '{1, 3, 5, 6, 7, 8, 9, 10}': this is (A ∩ B)′.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-006 · L2 · medium · De Morgan laws, Cartesian product and relations · None

Which of these relations on {1, 2, 3, 4} is an equivalence relation?

- **A.** R₂ = {(1, 1), (2, 2), (3, 3), (1, 2), (2, 1)}  _(error: not reflexive, because (4, 4) is missing)_
- **B.** R₃ = {(1, 1), (2, 2), (3, 3), (4, 4), (1, 2)}  _(error: not symmetric, because (2, 1) is missing)_
- **C.** R₁ = {(1, 1), (2, 2), (3, 3), (4, 4), (1, 2), (2, 1)} ✅
- **D.** R₄ = {(1, 1), (2, 2), (3, 3), (4, 4), (1, 2), (2, 1), (2, 3), (3, 2)}  _(error: not transitive, because (1, 2) and (2, 3) are present but (1, 3) is not)_

**Working**

1. R₁ contains every (a, a), so it is reflexive.
2. (1, 2) and (2, 1) occur together, so it is symmetric.
3. It is transitive, with classes {1, 2}, {3} and {4}.

**Formula:**   
**Trap:** Check all three properties; a relation that fails only one of them is not an equivalence relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-007 · L3 · hard · De Morgan laws, Cartesian product and relations · None

A has 3 elements and B has 2 elements. How many non-empty relations are there from A to B?

- **A.** 35  _(error: uses 6² − 1 instead of 2⁶ − 1)_
- **B.** 63 ✅
- **C.** 64  _(error: includes the empty relation)_
- **D.** 8  _(error: counts the functions from A to B)_

**Working**

1. A × B has 3 × 2 = 6 ordered pairs.
2. A relation is any subset of A × B, so there are 2⁶ = 64.
3. Removing the empty relation leaves 63.

**Formula:** Number of relations = 2^(mn)  
**Trap:** Common wrong answer '64': includes the empty relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-008 · L1 · easy · Representation of real numbers on a line · None

Which number lies between √2 and √3 on the number line?

- **A.** 1.75  _(error: 1.75² = 3.0625, which is more than 3)_
- **B.** 1.6 ✅
- **C.** 1.4  _(error: 1.4² = 1.96, which is less than 2)_
- **D.** 1.8  _(error: 1.8² = 3.24, which is more than 3)_

**Working**

1. Squaring keeps the order of positive numbers, so the square must lie between 2 and 3. Here 1.6² = 2.56 does.

**Formula:**   
**Trap:** Common wrong answer '1.4': 1.4² = 1.96, which is less than 2.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-009 · L2 · medium · Representation of real numbers on a line · None

P and Q represent −7/2 and 5/4 on the number line. Which number does the midpoint of PQ represent?

- **A.** −9/8 ✅
- **B.** 19/8  _(error: halves the distance PQ instead of the sum)_
- **C.** −9/4  _(error: adds the two numbers but does not halve the sum)_
- **D.** 9/8  _(error: drops the negative sign)_

**Working**

1. Sum = −14/4 + 5/4 = −9/4.
2. Midpoint = half of −9/4 = −9/8.

**Formula:**   
**Trap:** Common wrong answer '−9/4': adds the two numbers but does not halve the sum.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-010 · L3 · hard · Representation of real numbers on a line · None

The points x on the number line whose distance from 2 is less than twice their distance from −1 satisfy which condition?

- **A.** x > 0  _(error: misses the points to the left of −4)_
- **B.** x < 0 or x > 4  _(error: factorises 3x² + 12x as 3x(x − 4))_
- **C.** −4 < x < 0  _(error: reverses the inequality after squaring)_
- **D.** x < −4 or x > 0 ✅

**Working**

1. The condition is |x − 2| < 2|x + 1|.
2. Squaring: x² − 4x + 4 < 4x² + 8x + 4, so 3x² + 12x > 0.
3. 3x(x + 4) > 0 gives x < −4 or x > 0.

**Formula:**   
**Trap:** Common wrong answer '−4 < x < 0': reverses the inequality after squaring.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-011 · L1 · easy · Complex numbers and cube roots of unity · None

What is the value of i³⁸ + i⁴⁰?

- **A.** −2  _(error: takes i⁴⁰ as −1)_
- **B.** 1 − i  _(error: takes i³⁸ as i³)_
- **C.** 2  _(error: takes i³⁸ as 1)_
- **D.** 0 ✅

**Working**

1. 38 = 4 × 9 + 2, so i³⁸ = i² = −1.
2. 40 = 4 × 10, so i⁴⁰ = 1.
3. Sum = −1 + 1 = 0.

**Formula:**   
**Trap:** Common wrong answer '2': takes i³⁸ as 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-012 · L2 · medium · Complex numbers and cube roots of unity · None

What is (3 + 2i)/(1 − i) in the form a + bi?

- **A.** 5/2 − i/2  _(error: multiplies the numerator by 1 − i instead of its conjugate)_
- **B.** 1 + 5i  _(error: forgets to divide by 2)_
- **C.** 1/2 + 5i/2 ✅
- **D.** 1/2 − 5i/2  _(error: changes the sign of the imaginary part)_

**Working**

1. Multiply above and below by the conjugate 1 + i.
2. Numerator: (3 + 2i)(1 + i) = 1 + 5i; denominator: 1² + 1² = 2.
3. The value is 1/2 + 5i/2.

**Formula:**   
**Trap:** Common wrong answer '5/2 − i/2': multiplies the numerator by 1 − i instead of its conjugate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-013 · L2 · medium · Complex numbers and cube roots of unity · None

If ω is a complex cube root of unity, what is (1 + ω − ω²)³?

- **A.** 0  _(error: uses 1 + ω + ω² = 0 without noticing the minus sign)_
- **B.** −2  _(error: does not cube the factor 2)_
- **C.** −8 ✅
- **D.** 8  _(error: loses the negative sign of −2ω²)_

**Working**

1. 1 + ω + ω² = 0, so 1 + ω = −ω².
2. The bracket is −2ω².
3. Its cube is −8ω⁶ = −8.

**Formula:** 1 + ω + ω² = 0, ω³ = 1  
**Trap:** Common wrong answer '8': loses the negative sign of −2ω².

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-014 · L3 · hard · Complex numbers and cube roots of unity · None

z is a complex number with |z − 2| = 2|z + 1|. On the Argand plane z describes a circle of which radius?

- **A.** √2  _(error: takes the root of the radius)_
- **B.** 4  _(error: takes the constant term of the completed square without its root)_
- **C.** 2 ✅
- **D.** 1  _(error: halves the coefficient of x twice)_

**Working**

1. Squaring: (x − 2)² + y² = 4[(x + 1)² + y²].
2. This simplifies to x² + y² + 4x = 0.
3. (x + 2)² + y² = 4, a circle of radius 2.

**Formula:**   
**Trap:** Common wrong answer '4': takes the constant term of the completed square without its root.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-015 · L1 · easy · Binary system of numbers · None

What is the decimal value of the binary number 110101?

- **A.** 43  _(error: reads the digits from the wrong end)_
- **B.** 37  _(error: misses the digit in the 16s place)_
- **C.** 53 ✅
- **D.** 52  _(error: misses the units digit)_

**Working**

1. 110101 = 32 + 16 + 0 + 4 + 0 + 1 = 53.

**Formula:**   
**Trap:** Common wrong answer '43': reads the digits from the wrong end.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-016 · L2 · medium · Binary system of numbers · None

What is the sum of the binary numbers 10111 and 1101?

- **A.** 101000  _(error: carries one place too far)_
- **B.** 11100  _(error: adds without the final carries)_
- **C.** 100100 ✅
- **D.** 100010  _(error: loses a carry)_

**Working**

1. 10111 = 23 and 1101 = 13.
2. 23 + 13 = 36 = 32 + 4.
3. In binary this is 100100.

**Formula:**   
**Trap:** Common wrong answer '100010': loses a carry.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-017 · L3 · hard · Binary system of numbers · None

What is the binary form of the decimal number 13.625?

- **A.** 1101.101 ✅
- **B.** 1101.110  _(error: places the last two fractional digits wrongly)_
- **C.** 1101.011  _(error: converts .375 instead of .625)_
- **D.** 1011.101  _(error: writes 11 for the whole part)_

**Working**

1. 13 = 8 + 4 + 1 = 1101.
2. 0.625 × 2 = 1.25, 0.25 × 2 = 0.5 and 0.5 × 2 = 1.0 give the digits 1, 0, 1.
3. So 13.625 = 1101.101.

**Formula:**   
**Trap:** Common wrong answer '1101.110': places the last two fractional digits wrongly.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-018 · L1 · easy · Arithmetic, Geometric and Harmonic progressions · None

The 4th term of an AP is 14 and the 9th term is 34. What is the 15th term?

- **A.** 58 ✅
- **B.** 54  _(error: finds the 14th term)_
- **C.** 62  _(error: finds the 16th term)_
- **D.** 60  _(error: multiplies the common difference 4 by 15)_

**Working**

1. 5d = 34 − 14 = 20, so d = 4.
2. First term = 14 − 3 × 4 = 2.
3. 15th term = 2 + 14 × 4 = 58.

**Formula:** aₙ = a + (n − 1)d  
**Trap:** Common wrong answer '62': finds the 16th term.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-019 · L2 · medium · Arithmetic, Geometric and Harmonic progressions · None

The arithmetic mean of two positive numbers is 10 and their geometric mean is 8. What is their harmonic mean?

- **A.** 9  _(error: averages the two given means)_
- **B.** 12.5  _(error: computes AM²/GM)_
- **C.** 0.8  _(error: computes GM/AM only)_
- **D.** 6.4 ✅

**Working**

1. For two positive numbers, GM² = AM × HM.
2. HM = 64/10 = 6.4.

**Formula:** GM² = AM × HM  
**Trap:** Common wrong answer '9': averages the two given means.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-020 · L2 · medium · Arithmetic, Geometric and Harmonic progressions · None

An infinite GP has first term 12 and sum 18. What is its common ratio?

- **A.** 1/2  _(error: takes the ratio as 6/12)_
- **B.** 3/2  _(error: divides the sum by the first term)_
- **C.** 2/3  _(error: gives 1 − r instead of r)_
- **D.** 1/3 ✅

**Working**

1. 12/(1 − r) = 18, so 1 − r = 2/3.
2. r = 1/3.

**Formula:** S∞ = a/(1 − r), |r| < 1  
**Trap:** Common wrong answer '2/3': gives 1 − r instead of r.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-021 · L3 · hard · Arithmetic, Geometric and Harmonic progressions · None

What is the sum of the first 10 terms of the series 1·2 + 2·3 + 3·4 + … ?

- **A.** 440 ✅
- **B.** 495  _(error: adds the sum of 1 to 10 twice)_
- **C.** 385  _(error: sums only the squares)_
- **D.** 330  _(error: stops one term early)_

**Working**

1. The rth term is r(r + 1) = r² + r.
2. Σr² = 385 and Σr = 55 for r = 1 to 10.
3. The sum is 385 + 55 = 440.

**Formula:** Σr(r + 1) = n(n + 1)(n + 2)/3  
**Trap:** Common wrong answer '385': sums only the squares.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-022 · L1 · easy · Quadratic equations with real coefficients · None

What are the roots of 2x² − 7x + 3 = 0?

- **A.** −3 and −1/2  _(error: reverses both signs)_
- **B.** 3 and 1/2 ✅
- **C.** 3/2 and 1  _(error: splits the constant term wrongly)_
- **D.** 6 and 1  _(error: factorises x² − 7x + 6 instead)_

**Working**

1. 2x² − 7x + 3 = (2x − 1)(x − 3).
2. So x = 1/2 or x = 3.

**Formula:**   
**Trap:** Common wrong answer '−3 and −1/2': reverses both signs.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-023 · L2 · medium · Quadratic equations with real coefficients · None

If α and β are the roots of x² − 5x + 3 = 0, what is α² + β²?

- **A.** 31  _(error: adds 2αβ instead of subtracting it)_
- **B.** 25  _(error: squares the sum but does not subtract 2αβ)_
- **C.** 22  _(error: subtracts αβ only once)_
- **D.** 19 ✅

**Working**

1. α + β = 5 and αβ = 3.
2. α² + β² = 5² − 2 × 3 = 19.

**Formula:** α² + β² = (α + β)² − 2αβ  
**Trap:** Common wrong answer '25': squares the sum but does not subtract 2αβ.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-024 · L2 · medium · Quadratic equations with real coefficients · None

For which values of k does x² + kx + 9 = 0 have equal roots?

- **A.** k = 6 or k = −6 ✅
- **B.** k = 3 or k = −3  _(error: uses k² = 9 instead of k² = 36)_
- **C.** k = 9 or k = −9  _(error: confuses k with the constant term)_
- **D.** k = 6 only  _(error: takes only the positive square root)_

**Working**

1. Equal roots need discriminant k² − 36 = 0.
2. So k = 6 or k = −6.

**Formula:** Discriminant = b² − 4ac  
**Trap:** Common wrong answer 'k = 6 only': takes only the positive square root.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-025 · L3 · hard · Quadratic equations with real coefficients · None

α and β are the roots of 2x² − 4x + 1 = 0. Which equation has roots 1/α and 1/β?

- **A.** x² + 4x + 2 = 0  _(error: gets the sign of the sum wrong)_
- **B.** x² − 4x + 2 = 0 ✅
- **C.** x² − 2x + 4 = 0  _(error: interchanges the new sum and product)_
- **D.** 2x² + 4x + 1 = 0  _(error: only changes the sign of the roots)_

**Working**

1. α + β = 2 and αβ = 1/2.
2. Sum of the new roots = (α + β)/αβ = 4; product = 1/αβ = 2.
3. The equation is x² − 4x + 2 = 0.

**Formula:**   
**Trap:** Common wrong answer '2x² + 4x + 1 = 0': only changes the sign of the roots.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-026 · L1 · easy · Linear inequations of two variables by graphs · None

Which point satisfies the inequation 2x + 3y < 12?

- **A.** (0, 5)  _(error: gives 15)_
- **B.** (3, 2)  _(error: gives exactly 12, which is not less than 12)_
- **C.** (5, 1)  _(error: gives 13)_
- **D.** (2, 2) ✅

**Working**

1. At (2, 2), 2x + 3y = 4 + 6 = 10, which is less than 12. The boundary line itself is not included.

**Formula:**   
**Trap:** Common wrong answer '(3, 2)': gives exactly 12, which is not less than 12.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-027 · L2 · medium · Linear inequations of two variables by graphs · None

On a graph, the solution set of x ≥ 0, y ≥ 0 and x + y ≤ 6 is a triangular region. What is its area in square units?

- **A.** 12  _(error: adds the two sides of length 6)_
- **B.** 9  _(error: halves the area once too often)_
- **C.** 18 ✅
- **D.** 36  _(error: forgets the factor one half)_

**Working**

1. The corners are (0, 0), (6, 0) and (0, 6).
2. Area = ½ × 6 × 6 = 18.

**Formula:**   
**Trap:** Common wrong answer '36': forgets the factor one half.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-028 · L3 · hard · Linear inequations of two variables by graphs · None

What is the greatest value of 3x + 4y subject to x + 2y ≤ 10, 3x + y ≤ 15, x ≥ 0 and y ≥ 0?

- **A.** 30  _(error: uses (10, 0), which breaks 3x + y ≤ 15)_
- **B.** 24 ✅
- **C.** 20  _(error: uses the corner (0, 5))_
- **D.** 15  _(error: uses the corner (5, 0))_

**Working**

1. The lines x + 2y = 10 and 3x + y = 15 meet at (4, 3).
2. The corners are (0, 0), (5, 0), (4, 3) and (0, 5).
3. 3x + 4y takes the values 0, 15, 24 and 20, so the greatest is 24.

**Formula:**   
**Trap:** Common wrong answer '20': uses the corner (0, 5).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-029 · L1 · easy · Permutation and Combination · None

In how many ways can the letters of the word CADET be arranged?

- **A.** 24  _(error: uses 4! instead of 5!)_
- **B.** 120 ✅
- **C.** 60  _(error: divides by 2 although no letter repeats)_
- **D.** 25  _(error: squares the number of letters)_

**Working**

1. The 5 letters are all different, so the number of arrangements is 5! = 120.

**Formula:**   
**Trap:** Common wrong answer '25': squares the number of letters.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-030 · L2 · medium · Permutation and Combination · None

How many different arrangements are there of the letters of the word BALLOON?

- **A.** 1260 ✅
- **B.** 5040  _(error: ignores the repeated letters)_
- **C.** 2520  _(error: allows for only one of the two repeated letters)_
- **D.** 630  _(error: divides by 2! once too often)_

**Working**

1. There are 7 letters, with L twice and O twice.
2. Arrangements = 7!/(2! × 2!) = 5040/4 = 1260.

**Formula:** n!/(p! q!)  
**Trap:** Common wrong answer '5040': ignores the repeated letters.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-031 · L2 · medium · Permutation and Combination · None

A team of 5 is chosen from 6 men and 4 women. In how many ways can it have exactly 2 women?

- **A.** 120 ✅
- **B.** 26  _(error: adds the two selections instead of multiplying)_
- **C.** 240  _(error: treats the order of the two women as important)_
- **D.** 252  _(error: chooses any 5 of the 10 people)_

**Working**

1. Choose 2 women from 4: 6 ways.
2. Choose 3 men from 6: 20 ways.
3. Total = 6 × 20 = 120.

**Formula:** ⁿCᵣ = n!/(r!(n − r)!)  
**Trap:** Common wrong answer '26': adds the two selections instead of multiplying.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-032 · L3 · hard · Permutation and Combination · None

How many 4-digit even numbers with no repeated digit can be formed from the digits 0, 1, 2, 3, 4 and 5?

- **A.** 96  _(error: leaves out the numbers ending in 0)_
- **B.** 156 ✅
- **C.** 60  _(error: counts only the numbers ending in 0)_
- **D.** 180  _(error: allows 0 as the first digit)_

**Working**

1. Ending in 0: 5 × 4 × 3 = 60 numbers.
2. Ending in 2 or 4: the first digit has 4 choices (not 0), then 4 and 3, so 2 × 48 = 96.
3. Total = 60 + 96 = 156.

**Formula:**   
**Trap:** Common wrong answer '180': allows 0 as the first digit.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-033 · L1 · easy · Binomial theorem and its applications · None

What is the coefficient of x³ in the expansion of (1 + x)⁷?

- **A.** 21  _(error: gives the coefficient of x²)_
- **B.** 210  _(error: uses ⁷P₃ instead of ⁷C₃)_
- **C.** 7  _(error: gives the coefficient of x)_
- **D.** 35 ✅

**Working**

1. The coefficient of x³ is ⁷C₃ = (7 × 6 × 5)/(3 × 2 × 1) = 35.

**Formula:** Tᵣ₊₁ = ⁿCᵣ aⁿ⁻ʳ bʳ  
**Trap:** Common wrong answer '21': gives the coefficient of x².

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-034 · L1 · easy · Binomial theorem and its applications · None

How many terms are there in the expansion of (2x − 3y)¹², after like terms are collected?

- **A.** 24  _(error: doubles the index because there are two variables)_
- **B.** 13 ✅
- **C.** 12  _(error: takes the index itself)_
- **D.** 11  _(error: subtracts 1 instead of adding 1)_

**Working**

1. The expansion of (a + b)ⁿ has n + 1 terms, so here there are 12 + 1 = 13.

**Formula:**   
**Trap:** Common wrong answer '12': takes the index itself.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-035 · L2 · medium · Binomial theorem and its applications · None

What is the term independent of x in the expansion of (x + 2/x)⁶?

- **A.** 64  _(error: takes only 2⁶)_
- **B.** 20  _(error: leaves out the factor 2³)_
- **C.** 240  _(error: takes the wrong value of r)_
- **D.** 160 ✅

**Working**

1. Tᵣ₊₁ = ⁶Cᵣ x⁶⁻ʳ (2/x)ʳ = ⁶Cᵣ 2ʳ x⁶⁻²ʳ.
2. 6 − 2r = 0 gives r = 3.
3. The term is 20 × 8 = 160.

**Formula:**   
**Trap:** Common wrong answer '20': leaves out the factor 2³.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-036 · L3 · hard · Binomial theorem and its applications · None

What is the remainder when 7¹⁰⁰ is divided by 48?

- **A.** 0  _(error: assumes 48 divides the power)_
- **B.** 1 ✅
- **C.** 47  _(error: takes 49 as −1 more than a multiple of 48)_
- **D.** 7  _(error: this is the remainder for an odd power of 7)_

**Working**

1. 7¹⁰⁰ = 49⁵⁰ = (1 + 48)⁵⁰.
2. Every term of the binomial expansion after the first contains the factor 48.
3. So the remainder is 1.

**Formula:**   
**Trap:** Common wrong answer '7': this is the remainder for an odd power of 7.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-037 · L1 · easy · Logarithms and their applications · None

What is the value of log₂ 32 + log₃ 27?

- **A.** 2  _(error: subtracts instead of adding)_
- **B.** 59  _(error: adds the numbers 32 and 27)_
- **C.** 15  _(error: multiplies the two logarithms)_
- **D.** 8 ✅

**Working**

1. log₂ 32 = 5 because 2⁵ = 32, and log₃ 27 = 3 because 3³ = 27. The sum is 8.

**Formula:**   
**Trap:** Common wrong answer '15': multiplies the two logarithms.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-038 · L2 · medium · Logarithms and their applications · None

If log₁₀ 2 = 0.3010, how many digits does 2⁵⁰ have?

- **A.** 15  _(error: takes the characteristic without adding 1)_
- **B.** 17  _(error: adds 2 to the characteristic)_
- **C.** 16 ✅
- **D.** 50  _(error: takes the index as the number of digits)_

**Working**

1. log₁₀ 2⁵⁰ = 50 × 0.3010 = 15.05.
2. The characteristic is 15, so the number has 15 + 1 = 16 digits.

**Formula:** Number of digits = characteristic + 1  
**Trap:** Common wrong answer '15': takes the characteristic without adding 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-039 · L3 · hard · Logarithms and their applications · None

If log₂ x + log₂ (x − 2) = 3, what is the value of x?

- **A.** −2  _(error: solves the quadratic but gives a negative argument to the logarithm)_
- **B.** 5  _(error: solves 2x − 2 = 8 by adding the arguments)_
- **C.** 4 ✅
- **D.** 8  _(error: takes x itself as 2³)_

**Working**

1. x(x − 2) = 2³ = 8, so x² − 2x − 8 = 0.
2. (x − 4)(x + 2) = 0 gives x = 4 or x = −2.
3. x must exceed 2, so x = 4.

**Formula:**   
**Trap:** Common wrong answer '−2': solves the quadratic but gives a negative argument to the logarithm.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-040 · L3 · hard · Logarithms and their applications · None

What is the value of (log₃ 4)(log₄ 5)(log₅ 6)(log₆ 7)(log₇ 8)(log₈ 9)?

- **A.** 1  _(error: cancels every factor completely)_
- **B.** 2 ✅
- **C.** 9  _(error: gives the last argument)_
- **D.** 3  _(error: gives the ratio 9/3)_

**Working**

1. Write each factor as a ratio, such as log₃ 4 = log 4/log 3.
2. The product telescopes to log 9/log 3.
3. This is log₃ 9 = 2.

**Formula:** logₐ b × log_b c = logₐ c  
**Trap:** Common wrong answer '1': cancels every factor completely.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-041 · L1 · easy · Types of matrices and operations on matrices · None

A is a 3 × 4 matrix and B is a 4 × 2 matrix. What is the order of AB?

- **A.** 3 × 2 ✅
- **B.** 2 × 3  _(error: gives the order of the transpose of AB)_
- **C.** 3 × 4  _(error: gives the order of A)_
- **D.** 4 × 4  _(error: keeps the inner orders instead of the outer ones)_

**Working**

1. AB is defined because A has 4 columns and B has 4 rows. It has the rows of A and the columns of B, so its order is 3 × 2.

**Formula:**   
**Trap:** Common wrong answer '4 × 4': keeps the inner orders instead of the outer ones.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-042 · L1 · easy · Types of matrices and operations on matrices · None

Matrices are written row by row, with rows separated by semicolons. Which matrix is skew-symmetric?

- **A.** [0 5; −5 0] ✅
- **B.** [1 5; −5 1]  _(error: its diagonal entries are not zero)_
- **C.** [5 0; 0 −5]  _(error: this is a diagonal matrix, so it is symmetric)_
- **D.** [0 5; 5 0]  _(error: this is symmetric)_

**Working**

1. A skew-symmetric matrix satisfies A′ = −A, so its diagonal entries are 0 and opposite entries differ in sign. Only [0 5; −5 0] does this.

**Formula:**   
**Trap:** Common wrong answer '[0 5; 5 0]': this is symmetric.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-043 · L2 · medium · Types of matrices and operations on matrices · None

If A = [1 2; 0 3], with rows separated by semicolons, what is A²?

- **A.** [2 4; 0 6]  _(error: doubles A instead of squaring it)_
- **B.** [1 8; 0 9] ✅
- **C.** [1 6; 0 9]  _(error: drops the 1 × 2 part of the top-right entry)_
- **D.** [1 4; 0 9]  _(error: squares each entry separately)_

**Working**

1. Top row: [1×1 + 2×0, 1×2 + 2×3] = [1, 8].
2. Bottom row: [0, 0×2 + 3×3] = [0, 9].
3. So A² = [1 8; 0 9].

**Formula:**   
**Trap:** Common wrong answer '[1 4; 0 9]': squares each entry separately.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-044 · L2 · medium · Types of matrices and operations on matrices · None

A = [2 3; −1 4], with rows separated by semicolons, is written as P + Q with P symmetric and Q skew-symmetric. What is P?

- **A.** [0 2; −2 0]  _(error: this is the skew-symmetric part Q)_
- **B.** [4 2; 2 8]  _(error: this is A + A′, not halved)_
- **C.** [2 −1; 3 4]  _(error: this is the transpose of A)_
- **D.** [2 1; 1 4] ✅

**Working**

1. P = ½(A + A′).
2. A + A′ = [4 2; 2 8].
3. So P = [2 1; 1 4].

**Formula:** A = ½(A + A′) + ½(A − A′)  
**Trap:** Common wrong answer '[0 2; −2 0]': this is the skew-symmetric part Q.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-045 · L3 · hard · Types of matrices and operations on matrices · None

If A = [1 1; 0 1], with rows separated by semicolons, what is the sum of all the entries of A + A² + A³ + … + A²⁰?

- **A.** 60  _(error: takes every power as equal to A)_
- **B.** 230  _(error: starts the powers from A⁰ and stops at A¹⁹)_
- **C.** 210  _(error: adds only the top-right entries)_
- **D.** 250 ✅

**Working**

1. Aⁿ = [1 n; 0 1], so its entries add up to n + 2.
2. Sum from n = 1 to 20 of (n + 2) = 210 + 40.
3. The total is 250.

**Formula:**   
**Trap:** Common wrong answer '230': starts the powers from A⁰ and stops at A¹⁹.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-046 · L1 · easy · Determinants and their basic properties · None

What is the value of the determinant with rows (4, 3) and (2, 5)?

- **A.** 14 ✅
- **B.** 2  _(error: multiplies along the rows)_
- **C.** −14  _(error: subtracts in the wrong order)_
- **D.** 26  _(error: adds the two products)_

**Working**

1. The determinant is 4 × 5 − 3 × 2 = 20 − 6 = 14.

**Formula:** ad − bc  
**Trap:** Common wrong answer '26': adds the two products.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-047 · L2 · medium · Determinants and their basic properties · None

A is a 3 × 3 matrix with determinant 5. What is the determinant of 2A?

- **A.** 10  _(error: takes out the factor 2 only once)_
- **B.** 30  _(error: multiplies by 2 × 3)_
- **C.** 20  _(error: takes out the factor 2 twice, as for a 2 × 2 matrix)_
- **D.** 40 ✅

**Working**

1. Each of the 3 rows of 2A has a factor 2.
2. det(2A) = 2³ × 5 = 40.

**Formula:** det(kA) = kⁿ det A  
**Trap:** Common wrong answer '10': takes out the factor 2 only once.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-048 · L2 · medium · Determinants and their basic properties · None

For which value of x is the determinant with rows (1, 2, 3), (4, x, 6) and (7, 8, 9) equal to zero?

- **A.** 5 ✅
- **B.** 6  _(error: copies the neighbouring entry)_
- **C.** 0  _(error: assumes a zero entry makes the determinant zero)_
- **D.** −5  _(error: makes a sign error in the expansion)_

**Working**

1. Expanding: 1(9x − 48) − 2(36 − 42) + 3(32 − 7x) = 0.
2. 9x − 48 + 12 + 96 − 21x = 60 − 12x = 0.
3. So x = 5.

**Formula:**   
**Trap:** Common wrong answer '0': assumes a zero entry makes the determinant zero.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-049 · L3 · hard · Determinants and their basic properties · None

What is the value of the determinant with rows (1, 2, 4), (1, 5, 25) and (1, 9, 81)?

- **A.** 14  _(error: adds the three differences)_
- **B.** 90  _(error: uses the product 2 × 5 × 9)_
- **C.** 84 ✅
- **D.** −84  _(error: takes one of the three differences in the wrong order)_

**Working**

1. Each row has the form (1, a, a²) with a = 2, 5, 9.
2. Its value is (5 − 2)(9 − 5)(9 − 2).
3. This is 3 × 4 × 7 = 84.

**Formula:** Rows (1, a, a²), (1, b, b²), (1, c, c²): (b − a)(c − b)(c − a)  
**Trap:** Common wrong answer '−84': takes one of the three differences in the wrong order.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-050 · L3 · hard · Determinants and their basic properties · None

What is the determinant with rows (a + 1, 1, 1), (1, a + 1, 1) and (1, 1, a + 1)?

- **A.** a(a + 3)  _(error: takes out one factor of a too few)_
- **B.** a³  _(error: leaves out the contribution of the 1s)_
- **C.** a²(a + 3) ✅
- **D.** (a + 1)³  _(error: multiplies the diagonal entries only)_

**Working**

1. Adding all rows to the first makes it (a + 3) times (1, 1, 1).
2. Subtracting that row of 1s from the others leaves a on the diagonal twice.
3. The value is a²(a + 3).

**Formula:**   
**Trap:** Common wrong answer 'a³': leaves out the contribution of the 1s.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-051 · L1 · easy · Adjoint and inverse of a square matrix · None

What is the adjoint of A = [3 5; 1 2], with rows separated by semicolons?

- **A.** [2 5; 1 3]  _(error: swaps the diagonal but keeps the other signs)_
- **B.** [3 1; 5 2]  _(error: this is the transpose)_
- **C.** [−3 5; 1 −2]  _(error: changes the signs of the wrong entries)_
- **D.** [2 −5; −1 3] ✅

**Working**

1. For a 2 × 2 matrix, swap the diagonal entries and change the signs of the other two. This gives [2 −5; −1 3].

**Formula:**   
**Trap:** Common wrong answer '[2 5; 1 3]': swaps the diagonal but keeps the other signs.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-052 · L1 · easy · Adjoint and inverse of a square matrix · None

For which value of k does the matrix [k 6; 2 3], with rows separated by semicolons, have no inverse?

- **A.** 9  _(error: solves k = 6 + 3)_
- **B.** 4 ✅
- **C.** −4  _(error: makes a sign error in the determinant)_
- **D.** 1  _(error: divides 6 by 6)_

**Working**

1. A square matrix has no inverse when its determinant is zero. Here 3k − 12 = 0, so k = 4.

**Formula:**   
**Trap:** Common wrong answer '−4': makes a sign error in the determinant.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-053 · L2 · medium · Adjoint and inverse of a square matrix · None

What is the inverse of [4 7; 2 6], with rows separated by semicolons?

- **A.** [3/5 7/10; 1/5 2/5]  _(error: does not change the signs off the diagonal)_
- **B.** [2/5 −7/10; −1/5 3/5]  _(error: does not swap the diagonal entries)_
- **C.** [3/5 −7/10; −1/5 2/5] ✅
- **D.** [6 −7; −2 4]  _(error: this is the adjoint, not divided by the determinant)_

**Working**

1. Determinant = 24 − 14 = 10.
2. Adjoint = [6 −7; −2 4].
3. Dividing by 10 gives [3/5 −7/10; −1/5 2/5].

**Formula:** A⁻¹ = adj A/det A  
**Trap:** Common wrong answer '[6 −7; −2 4]': this is the adjoint, not divided by the determinant.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-054 · L2 · medium · Adjoint and inverse of a square matrix · None

A is a 3 × 3 matrix with determinant 4. What is the determinant of adj A?

- **A.** 16 ✅
- **B.** 1/4  _(error: gives the determinant of A⁻¹)_
- **C.** 4  _(error: assumes A and adj A have the same determinant)_
- **D.** 64  _(error: uses the power 3 instead of 2)_

**Working**

1. det(adj A) = (det A)ⁿ⁻¹ for an n × n matrix.
2. Here it is 4² = 16.

**Formula:** det(adj A) = (det A)ⁿ⁻¹  
**Trap:** Common wrong answer '4': assumes A and adj A have the same determinant.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-055 · L3 · hard · Adjoint and inverse of a square matrix · None

A = [2 1; 3 4], with rows separated by semicolons, satisfies A² − 6A + 5I = O. Which expression equals A⁻¹?

- **A.** 6I − A  _(error: forgets to divide by 5)_
- **B.** (A − 6I)/5  _(error: has the opposite sign)_
- **C.** (6I − A)/5 ✅
- **D.** (6I + A)/5  _(error: adds A instead of subtracting it)_

**Working**

1. Multiply A² − 6A + 5I = O by A⁻¹: A − 6I + 5A⁻¹ = O.
2. So 5A⁻¹ = 6I − A and A⁻¹ = (6I − A)/5.

**Formula:**   
**Trap:** Common wrong answer '(A − 6I)/5': has the opposite sign.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-056 · L2 · medium · Solution of linear equations by Cramer's rule and matrix method · None

By Cramer's rule, x = D₁/D for the system 2x + 3y = 13, 5x − y = 7. What are D and D₁?

- **A.** D = 17, D₁ = −34  _(error: loses the sign of D)_
- **B.** D = −17, D₁ = −51  _(error: gives the determinant for y)_
- **C.** D = −17, D₁ = −34 ✅
- **D.** D = 13, D₁ = −34  _(error: adds 15 instead of subtracting it in D)_

**Working**

1. D = (2)(−1) − (3)(5) = −17.
2. D₁ replaces the x-column by the constants: (13)(−1) − (3)(7) = −34.
3. So x = 2.

**Formula:**   
**Trap:** Common wrong answer 'D = 13, D₁ = −34': adds 15 instead of subtracting it in D.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-057 · L1 · easy · Solution of linear equations by Cramer's rule and matrix method · None

If the matrix equation AX = B has a non-singular square matrix A, what is X?

- **A.** A⁻¹B ✅
- **B.** AB  _(error: does not invert A)_
- **C.** BA⁻¹  _(error: multiplies on the wrong side)_
- **D.** AB⁻¹  _(error: inverts B instead of A)_

**Working**

1. Multiplying AX = B on the left by A⁻¹ gives X = A⁻¹B. The side matters because matrix multiplication is not commutative.

**Formula:**   
**Trap:** Common wrong answer 'BA⁻¹': multiplies on the wrong side.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-058 · L2 · medium · Solution of linear equations by Cramer's rule and matrix method · None

For which value of k does the system x + 2y = 5, 3x + ky = 15 have infinitely many solutions?

- **A.** 5  _(error: takes the constant term)_
- **B.** −6  _(error: makes a sign error)_
- **C.** 6 ✅
- **D.** 2  _(error: copies the coefficient from the first equation)_

**Working**

1. The equations must be multiples of each other.
2. 3/1 = k/2 = 15/5 = 3, so k = 6.

**Formula:**   
**Trap:** Common wrong answer '2': copies the coefficient from the first equation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-059 · L3 · hard · Solution of linear equations by Cramer's rule and matrix method · None

For which value of k does the system x + y + z = 0, x + 2y + 3z = 0, x + 4y + kz = 0 have a non-zero solution?

- **A.** 5  _(error: makes an arithmetic slip in the expansion)_
- **B.** 9  _(error: takes the third row as (1, 4, 9))_
- **C.** 7 ✅
- **D.** 0  _(error: assumes a zero coefficient is needed)_

**Working**

1. A homogeneous system has a non-zero solution only if its determinant is 0.
2. 1(2k − 12) − 1(k − 3) + 1(4 − 2) = k − 7.
3. So k = 7.

**Formula:**   
**Trap:** Common wrong answer '9': takes the third row as (1, 4, 9).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-060 · L3 · hard · Solution of linear equations by Cramer's rule and matrix method · None

What is the value of xyz for the solution of x + y + z = 6, x − y + z = 2, 2x + y − z = 1?

- **A.** 6 ✅
- **B.** 12  _(error: takes z as 6)_
- **C.** 8  _(error: takes x = y = z = 2)_
- **D.** 3  _(error: leaves out the value of y)_

**Working**

1. Subtracting the second equation from the first gives 2y = 4, so y = 2.
2. Then x + z = 4 and 2x − z = −1.
3. Adding, 3x = 3, so x = 1 and z = 3.
4. xyz = 1 × 2 × 3 = 6.

**Formula:**   
**Trap:** Common wrong answer '8': takes x = y = z = 2.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-061 · L1 · easy · Angles in degrees and radians · None

What is 150° in radians?

- **A.** 3π/4  _(error: this is 135°)_
- **B.** 2π/3  _(error: this is 120°)_
- **C.** 5π/6 ✅
- **D.** 6π/5  _(error: inverts the ratio 150/180)_

**Working**

1. Multiply degrees by π/180. So 150° = 150π/180 = 5π/6.

**Formula:** Radians = degrees × π/180  
**Trap:** Common wrong answer '2π/3': this is 120°.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-062 · L2 · medium · Angles in degrees and radians · None

An arc of a circle of radius 21 cm subtends 60° at the centre. What is the length of the arc? (Take π = 22/7.)

- **A.** 11 cm  _(error: takes 30° instead of 60°)_
- **B.** 1260 cm  _(error: multiplies the radius by the angle in degrees)_
- **C.** 22 cm ✅
- **D.** 44 cm  _(error: uses the diameter instead of the radius)_

**Working**

1. 60° = π/3 radians.
2. Arc = rθ = 21 × (22/7) × (1/3) = 22 cm.

**Formula:** s = rθ, with θ in radians  
**Trap:** Common wrong answer '11 cm': takes 30° instead of 60°.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-063 · L3 · hard · Angles in degrees and radians · None

What is the angle between the hands of a clock at 3:40?

- **A.** 120°  _(error: moves the hour hand on to 4)_
- **B.** 130° ✅
- **C.** 140°  _(error: moves the hour hand by 10° instead of 20°)_
- **D.** 150°  _(error: treats the hour hand as still at 3)_

**Working**

1. The minute hand is at 40 × 6° = 240°.
2. The hour hand is at 3 × 30° + 40 × ½° = 110°.
3. The angle is 240° − 110° = 130°.

**Formula:**   
**Trap:** Common wrong answer '150°': treats the hour hand as still at 3.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-064 · L1 · easy · Trigonometrical ratios and identities · None

If sin θ = 5/13 and θ is acute, what is tan θ?

- **A.** 5/12 ✅
- **B.** 13/12  _(error: this is sec θ)_
- **C.** 12/13  _(error: this is cos θ)_
- **D.** 12/5  _(error: this is cot θ)_

**Working**

1. The third side is √(13² − 5²) = 12. So tan θ = opposite/adjacent = 5/12.

**Formula:**   
**Trap:** Common wrong answer '12/13': this is cos θ.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-065 · L1 · easy · Trigonometrical ratios and identities · None

What is the value of sin 60° cos 30° + cos 60° sin 30°?

- **A.** 3/4  _(error: leaves out the second product)_
- **B.** √3/2  _(error: takes only one of the ratios)_
- **C.** 1 ✅
- **D.** 1/2  _(error: gives cos 60°, the value of the difference form)_

**Working**

1. The products are (√3/2)(√3/2) = 3/4 and (1/2)(1/2) = 1/4. Their sum is 1, which is sin 90°.

**Formula:**   
**Trap:** Common wrong answer '1/2': gives cos 60°, the value of the difference form.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-066 · L2 · medium · Trigonometrical ratios and identities · None

Which expression equals sin θ/(1 + cos θ) + (1 + cos θ)/sin θ?

- **A.** 2 sec θ  _(error: writes 1/cos θ for 1/sin θ)_
- **B.** 2 cot θ  _(error: leaves an extra cos θ in the numerator)_
- **C.** 2 sin θ  _(error: inverts the final ratio)_
- **D.** 2 cosec θ ✅

**Working**

1. Common denominator: [sin²θ + (1 + cos θ)²]/[sin θ(1 + cos θ)].
2. Numerator = 2 + 2cos θ = 2(1 + cos θ).
3. The expression is 2/sin θ = 2 cosec θ.

**Formula:**   
**Trap:** Common wrong answer '2 sec θ': writes 1/cos θ for 1/sin θ.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-067 · L2 · medium · Trigonometrical ratios and identities · None

If sec θ + tan θ = 5, what is sec θ?

- **A.** 13/5 ✅
- **B.** 5/13  _(error: this is cos θ)_
- **C.** 12/5  _(error: this is tan θ)_
- **D.** 26/5  _(error: does not halve the sum)_

**Working**

1. (sec θ + tan θ)(sec θ − tan θ) = 1, so sec θ − tan θ = 1/5.
2. Adding, 2 sec θ = 26/5, so sec θ = 13/5.

**Formula:** sec²θ − tan²θ = 1  
**Trap:** Common wrong answer '12/5': this is tan θ.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-068 · L3 · hard · Trigonometrical ratios and identities · None

If sin θ + cos θ = 7/5, what is sin³ θ + cos³ θ?

- **A.** 259/125  _(error: adds the product instead of subtracting it)_
- **B.** 91/125 ✅
- **C.** 343/125  _(error: cubes the sum)_
- **D.** 133/125  _(error: subtracts half the product only)_

**Working**

1. Squaring: 1 + 2 sin θ cos θ = 49/25, so sin θ cos θ = 12/25.
2. sin³θ + cos³θ = (sin θ + cos θ)(1 − sin θ cos θ).
3. This is (7/5)(13/25) = 91/125.

**Formula:** a³ + b³ = (a + b)(a² − ab + b²)  
**Trap:** Common wrong answer '343/125': cubes the sum.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-069 · L1 · easy · Sum and difference formulae · None

What is the value of sin 75°?

- **A.** (√6 − √2)/4  _(error: this is sin 15°)_
- **B.** (√3 + 1)/4  _(error: loses a factor √2)_
- **C.** (√3 + √2)/2  _(error: adds sin 60° and sin 45°)_
- **D.** (√6 + √2)/4 ✅

**Working**

1. sin 75° = sin(45° + 30°) = sin 45° cos 30° + cos 45° sin 30°. This is (√6 + √2)/4.

**Formula:** sin(A + B) = sin A cos B + cos A sin B  
**Trap:** Common wrong answer '(√6 − √2)/4': this is sin 15°.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-070 · L2 · medium · Sum and difference formulae · None

If tan A = 1/2 and tan B = 1/3, where A and B are acute, what is A + B?

- **A.** 30°  _(error: guesses from tan 30° = 1/√3)_
- **B.** 60°  _(error: takes tan(A + B) as √3)_
- **C.** 45° ✅
- **D.** 90°  _(error: treats 1 − tan A tan B as zero)_

**Working**

1. tan(A + B) = (1/2 + 1/3)/(1 − 1/6) = (5/6)/(5/6) = 1.
2. So A + B = 45°.

**Formula:** tan(A + B) = (tan A + tan B)/(1 − tan A tan B)  
**Trap:** Common wrong answer '30°': guesses from tan 30° = 1/√3.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-071 · L2 · medium · Sum and difference formulae · None

What is the value of cos 80° cos 20° + sin 80° sin 20°?

- **A.** 1  _(error: ignores that the angles differ)_
- **B.** −1/2  _(error: takes cos 120° instead of cos 60°)_
- **C.** 1/2 ✅
- **D.** √3/2  _(error: takes sin 60° instead of cos 60°)_

**Working**

1. The expression has the form cos A cos B + sin A sin B = cos(A − B). So it is cos 60° = 1/2.

**Formula:** cos(A − B) = cos A cos B + sin A sin B  
**Trap:** Common wrong answer '√3/2': takes sin 60° instead of cos 60°.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-072 · L3 · hard · Sum and difference formulae · None

What is the greatest value of 5 sin x + 12 cos x + 3?

- **A.** 20  _(error: adds all three numbers)_
- **B.** 13  _(error: leaves out the constant 3)_
- **C.** 10  _(error: subtracts the constant 3)_
- **D.** 16 ✅

**Working**

1. a sin x + b cos x has greatest value √(a² + b²).
2. √(25 + 144) = 13.
3. Adding 3 gives 16.

**Formula:**   
**Trap:** Common wrong answer '20': adds all three numbers.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-073 · L3 · hard · Sum and difference formulae · None

What is the value of tan 20° + tan 25° + tan 20° tan 25°?

- **A.** 1 ✅
- **B.** 0  _(error: moves the product to the wrong side)_
- **C.** 1/√3  _(error: takes the sum of the angles as 30°)_
- **D.** √3  _(error: takes the sum of the angles as 60°)_

**Working**

1. 20° + 25° = 45°, so (tan 20° + tan 25°)/(1 − tan 20° tan 25°) = 1.
2. Hence tan 20° + tan 25° = 1 − tan 20° tan 25°.
3. The required value is 1.

**Formula:**   
**Trap:** Common wrong answer '√3': takes the sum of the angles as 60°.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-074 · L1 · easy · Multiple and sub-multiple angles · None

If cos θ = 3/5, what is cos 2θ?

- **A.** 18/25  _(error: forgets to subtract 1)_
- **B.** −7/25 ✅
- **C.** 7/25  _(error: reverses the subtraction)_
- **D.** 6/5  _(error: doubles cos θ)_

**Working**

1. cos 2θ = 2cos²θ − 1 = 18/25 − 1 = −7/25.

**Formula:** cos 2θ = 2cos²θ − 1  
**Trap:** Common wrong answer '7/25': reverses the subtraction.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-075 · L1 · easy · Multiple and sub-multiple angles · None

What is the value of 2 sin 15° cos 15°?

- **A.** 1/4  _(error: leaves out the factor 2)_
- **B.** 1/2 ✅
- **C.** 1  _(error: takes the value of sin 90°)_
- **D.** √3/2  _(error: takes cos 30° instead of sin 30°)_

**Working**

1. 2 sin θ cos θ = sin 2θ, so the value is sin 30° = 1/2.

**Formula:** sin 2θ = 2 sin θ cos θ  
**Trap:** Common wrong answer '1': takes the value of sin 90°.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-076 · L2 · medium · Multiple and sub-multiple angles · None

If tan(θ/2) = 1/2, what is sin θ?

- **A.** 2/5  _(error: leaves out the factor 2 in the numerator)_
- **B.** 3/5  _(error: this is cos θ)_
- **C.** 4/3  _(error: this is tan θ)_
- **D.** 4/5 ✅

**Working**

1. sin θ = 2t/(1 + t²) with t = tan(θ/2).
2. This is 1/(1 + 1/4) = 4/5.

**Formula:** sin θ = 2t/(1 + t²)  
**Trap:** Common wrong answer '3/5': this is cos θ.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-077 · L2 · medium · Multiple and sub-multiple angles · None

Which expression equals (1 − cos 2θ)/sin 2θ?

- **A.** sin θ  _(error: cancels cos θ as well)_
- **B.** tan θ ✅
- **C.** tan 2θ  _(error: does not halve the angle)_
- **D.** cot θ  _(error: uses 1 + cos 2θ in the numerator)_

**Working**

1. 1 − cos 2θ = 2 sin²θ and sin 2θ = 2 sin θ cos θ.
2. The ratio is sin θ/cos θ = tan θ.

**Formula:**   
**Trap:** Common wrong answer 'cot θ': uses 1 + cos 2θ in the numerator.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-078 · L3 · hard · Multiple and sub-multiple angles · None

What is the value of cos 20° cos 40° cos 80°?

- **A.** √3/8  _(error: this is sin 20° sin 40° sin 80°)_
- **B.** 1/4  _(error: divides by 2 twice instead of three times)_
- **C.** 1/16  _(error: includes the extra factor cos 60°)_
- **D.** 1/8 ✅

**Working**

1. Multiply and divide by 2 sin 20°, using 2 sin θ cos θ = sin 2θ repeatedly.
2. The product becomes sin 160°/(8 sin 20°).
3. sin 160° = sin 20°, so the value is 1/8.

**Formula:**   
**Trap:** Common wrong answer '1/4': divides by 2 twice instead of three times.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-079 · L1 · easy · Inverse trigonometric functions · None

What is the principal value of sin⁻¹(−1/2)?

- **A.** 5π/6  _(error: uses the sine +1/2 in the second quadrant)_
- **B.** 7π/6  _(error: lies outside the principal range)_
- **C.** −π/3  _(error: uses the angle whose sine is −√3/2)_
- **D.** −π/6 ✅

**Working**

1. The principal range of sin⁻¹ is [−π/2, π/2]. Since sin(−π/6) = −1/2, the principal value is −π/6.

**Formula:**   
**Trap:** Common wrong answer '7π/6': lies outside the principal range.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-080 · L2 · medium · Inverse trigonometric functions · None

What is the value of cos(sin⁻¹(8/17))?

- **A.** 15/17 ✅
- **B.** 9/17  _(error: subtracts 8 from 17)_
- **C.** 8/15  _(error: this is the tangent of the angle)_
- **D.** 8/17  _(error: treats cos and sin⁻¹ as cancelling)_

**Working**

1. Let θ = sin⁻¹(8/17), so sin θ = 8/17.
2. cos θ = √(1 − 64/289) = √(225/289) = 15/17.

**Formula:**   
**Trap:** Common wrong answer '8/17': treats cos and sin⁻¹ as cancelling.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-081 · L2 · medium · Inverse trigonometric functions · None

What is the principal value of cos⁻¹(cos(7π/6))?

- **A.** π/6  _(error: loses the negative sign of the cosine)_
- **B.** −π/6  _(error: subtracts π and changes the sign)_
- **C.** 7π/6  _(error: lies outside the principal range [0, π])_
- **D.** 5π/6 ✅

**Working**

1. 7π/6 is outside [0, π], so it is not the answer.
2. cos(7π/6) = −√3/2 = cos(5π/6).
3. The principal value is 5π/6.

**Formula:**   
**Trap:** Common wrong answer '7π/6': lies outside the principal range [0, π].

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-082 · L3 · hard · Inverse trigonometric functions · None

What is the value of tan⁻¹ 1 + tan⁻¹ 2 + tan⁻¹ 3?

- **A.** 0  _(error: does not add π when the product of the arguments exceeds 1)_
- **B.** π/2  _(error: takes tan⁻¹ 2 + tan⁻¹ 3 as π/4)_
- **C.** π ✅
- **D.** 3π/4  _(error: gives the sum of the last two terms)_

**Working**

1. For tan⁻¹ 2 + tan⁻¹ 3 the product 2 × 3 exceeds 1, so the sum is π + tan⁻¹(5/(1 − 6)).
2. This is π − π/4 = 3π/4.
3. Adding tan⁻¹ 1 = π/4 gives π.

**Formula:**   
**Trap:** Common wrong answer '0': does not add π when the product of the arguments exceeds 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-083 · L1 · easy · Height and distance · None

From a point 30 m from the foot of a tower on level ground, the angle of elevation of its top is 60°. How tall is the tower?

- **A.** 10√3 m  _(error: uses tan 30°)_
- **B.** 60 m  _(error: finds the slant distance to the top)_
- **C.** 15√3 m  _(error: uses sin 60° with 30 m as the hypotenuse)_
- **D.** 30√3 m ✅

**Working**

1. tan 60° = height/30, so the height is 30√3 m.

**Formula:**   
**Trap:** Common wrong answer '10√3 m': uses tan 30°.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-084 · L2 · medium · Height and distance · None

From the top of a cliff 60 m high, the angles of depression of two boats in line with its foot, on the same side, are 45° and 30°. How far apart are the boats?

- **A.** 60√3 m  _(error: gives the distance of the farther boat from the foot)_
- **B.** 20(3 − √3) m  _(error: takes the farther angle as 60°)_
- **C.** 60(√3 − 1) m ✅
- **D.** 60(√3 + 1) m  _(error: adds the distances, as if the boats were on opposite sides)_

**Working**

1. The nearer boat is 60/tan 45° = 60 m from the foot.
2. The farther boat is 60/tan 30° = 60√3 m from the foot.
3. They are 60(√3 − 1) m apart.

**Formula:**   
**Trap:** Common wrong answer '60(√3 + 1) m': adds the distances, as if the boats were on opposite sides.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-085 · L2 · medium · Height and distance · None

A 10 m ladder leans against a vertical wall and makes 60° with level ground. How high up the wall does it reach?

- **A.** 10√3 m  _(error: uses tan 60° with 10 m as the base)_
- **B.** 10√3/3 m  _(error: uses tan 30° with 10 m as the base)_
- **C.** 5√3 m ✅
- **D.** 5 m  _(error: gives the distance of its foot from the wall)_

**Working**

1. The ladder is the hypotenuse, so the height is 10 sin 60° = 5√3 m.

**Formula:**   
**Trap:** Common wrong answer '5 m': gives the distance of its foot from the wall.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-086 · L3 · hard · Height and distance · None

The angle of elevation of the top of a tower is 30°. On walking 40 m towards the tower on level ground, it becomes 60°. What is the height of the tower?

- **A.** 40√3 m  _(error: takes 40 m as the remaining distance)_
- **B.** 20√3 m ✅
- **C.** 40√3/3 m  _(error: takes 40 m as the original distance)_
- **D.** 20 m  _(error: gives the remaining distance to the tower)_

**Working**

1. Let the height be h; the distances are h√3 and h/√3.
2. h√3 − h/√3 = 40, so 2h/√3 = 40.
3. h = 20√3 m.

**Formula:**   
**Trap:** Common wrong answer '40√3 m': takes 40 m as the remaining distance.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-087 · L1 · easy · Properties of triangles · None

In triangle ABC, A = 30°, B = 45° and a = 6 cm. What is b?

- **A.** 6√2 cm ✅
- **B.** 6√3 cm  _(error: uses sin 60° in place of sin 45°)_
- **C.** 9 cm  _(error: takes sides as proportional to angles)_
- **D.** 3√2 cm  _(error: leaves out the division by sin A)_

**Working**

1. By the sine rule, b = a sin B/sin A = 6 × (1/√2)/(1/2) = 6√2 cm.

**Formula:** a/sin A = b/sin B = c/sin C  
**Trap:** Common wrong answer '3√2 cm': leaves out the division by sin A.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-088 · L2 · medium · Properties of triangles · None

The sides of a triangle are 7 cm, 8 cm and 13 cm. What is its largest angle?

- **A.** 150°  _(error: takes the cosine as −√3/2)_
- **B.** 90°  _(error: assumes the triangle is right-angled)_
- **C.** 60°  _(error: loses the negative sign of the cosine)_
- **D.** 120° ✅

**Working**

1. The largest angle is opposite 13 cm.
2. cos C = (49 + 64 − 169)/(2 × 7 × 8) = −56/112 = −1/2.
3. So C = 120°.

**Formula:** cos C = (a² + b² − c²)/(2ab)  
**Trap:** Common wrong answer '60°': loses the negative sign of the cosine.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-089 · L3 · hard · Properties of triangles · None

The sides of a triangle are 13 cm, 14 cm and 15 cm. What is the radius of its inscribed circle?

- **A.** 8 cm  _(error: gives the diameter)_
- **B.** 2 cm  _(error: divides the area by the perimeter)_
- **C.** 4 cm ✅
- **D.** 65/8 cm  _(error: this is the radius of the circumscribed circle)_

**Working**

1. s = 21, and the area is √(21 × 8 × 7 × 6) = 84 cm².
2. Inradius = area/s = 84/21 = 4 cm.

**Formula:** r = Δ/s  
**Trap:** Common wrong answer '65/8 cm': this is the radius of the circumscribed circle.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-090 · L3 · hard · Properties of triangles · None

In triangle ABC, a = 2b and the angles satisfy A = 3B. What is the angle C?

- **A.** 90°  _(error: gives the angle A)_
- **B.** 30°  _(error: gives the angle B)_
- **C.** 60° ✅
- **D.** 45°  _(error: takes the three angles as unrelated to the sides)_

**Working**

1. By the sine rule sin 3B = 2 sin B, so 3 − 4 sin²B = 2.
2. sin B = 1/2, so B = 30° (150° is impossible) and A = 90°.
3. C = 180° − 120° = 60°.

**Formula:**   
**Trap:** Common wrong answer '90°': gives the angle A.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-091 · L1 · easy · Rectangular Cartesian coordinate system and distance formula · None

What is the distance between the points (−2, 3) and (4, −5)?

- **A.** 14  _(error: adds the two differences)_
- **B.** 100  _(error: does not take the square root)_
- **C.** 2√2  _(error: subtracts the coordinates without regard to their signs)_
- **D.** 10 ✅

**Working**

1. The differences are 6 and −8. So the distance is √(36 + 64) = 10.

**Formula:** √((x₂ − x₁)² + (y₂ − y₁)²)  
**Trap:** Common wrong answer '2√2': subtracts the coordinates without regard to their signs.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-092 · L2 · medium · Rectangular Cartesian coordinate system and distance formula · None

In what ratio does the x-axis divide the line segment joining A(2, −3) and B(5, 6), measured from A?

- **A.** 1 : 3  _(error: compares one part with the whole segment)_
- **B.** 2 : 1  _(error: measures the ratio from B)_
- **C.** 1 : 2 ✅
- **D.** 2 : 5  _(error: uses the x-coordinates)_

**Working**

1. On the x-axis y = 0; let the ratio be k : 1.
2. (6k − 3)/(k + 1) = 0 gives k = 1/2.
3. The ratio is 1 : 2.

**Formula:**   
**Trap:** Common wrong answer '2 : 1': measures the ratio from B.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-093 · L2 · medium · Rectangular Cartesian coordinate system and distance formula · None

What is the area of the triangle with vertices (1, 2), (4, 6) and (7, 1)?

- **A.** 9.5  _(error: loses the negative sign of 4(1 − 2))_
- **B.** 27  _(error: does not halve the determinant)_
- **C.** 13.5 ✅
- **D.** 6.75  _(error: halves twice)_

**Working**

1. Area = ½|1(6 − 1) + 4(1 − 2) + 7(2 − 6)|.
2. This is ½|5 − 4 − 28| = 27/2 = 13.5 square units.

**Formula:**   
**Trap:** Common wrong answer '27': does not halve the determinant.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-094 · L1 · easy · Equation of a line and angle between two lines · None

What is the slope of the line 3x − 4y + 8 = 0?

- **A.** 3/4 ✅
- **B.** 2  _(error: gives the y-intercept)_
- **C.** −3/4  _(error: makes a sign error when moving 4y)_
- **D.** 4/3  _(error: inverts the slope)_

**Working**

1. Writing it as y = (3/4)x + 2 shows that the slope is 3/4.

**Formula:** y = mx + c  
**Trap:** Common wrong answer '−3/4': makes a sign error when moving 4y.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-095 · L2 · medium · Equation of a line and angle between two lines · None

What is the equation of the line through (2, −1) perpendicular to 2x + 3y = 5?

- **A.** 3x − 2y = 8 ✅
- **B.** 3x + 2y = 4  _(error: has slope −3/2 instead of 3/2)_
- **C.** 3x − 2y = 4  _(error: makes a sign error with the y-coordinate)_
- **D.** 2x + 3y = 1  _(error: is parallel, not perpendicular)_

**Working**

1. The given line has slope −2/3, so the perpendicular has slope 3/2.
2. y + 1 = (3/2)(x − 2) simplifies to 3x − 2y = 8.

**Formula:**   
**Trap:** Common wrong answer '2x + 3y = 1': is parallel, not perpendicular.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-096 · L3 · hard · Equation of a line and angle between two lines · None

What is the acute angle between the lines y = 2x + 1 and y = −3x + 4?

- **A.** 45° ✅
- **B.** 30°  _(error: takes the tangent as 1/√3)_
- **C.** 90°  _(error: treats the lines as perpendicular)_
- **D.** 60°  _(error: takes the tangent as √3)_

**Working**

1. tan θ = |(2 − (−3))/(1 + 2 × (−3))| = |5/(−5)| = 1.
2. So θ = 45°.

**Formula:** tan θ = |(m₁ − m₂)/(1 + m₁m₂)|  
**Trap:** Common wrong answer '30°': takes the tangent as 1/√3.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-097 · L1 · easy · Distance of a point from a line · None

What is the distance of the point (3, −2) from the line 4x − 3y + 2 = 0?

- **A.** 18/5  _(error: leaves out the constant term)_
- **B.** 8/5  _(error: makes a sign error with the y-coordinate)_
- **C.** 20  _(error: does not divide by 5)_
- **D.** 4 ✅

**Working**

1. The distance is |4(3) − 3(−2) + 2|/√(16 + 9) = 20/5 = 4.

**Formula:** |ax₁ + by₁ + c|/√(a² + b²)  
**Trap:** Common wrong answer '20': does not divide by 5.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-098 · L2 · medium · Distance of a point from a line · None

What is the distance between the parallel lines 3x + 4y = 10 and 6x + 8y = 5?

- **A.** 1/2  _(error: divides 5 by 10)_
- **B.** 1  _(error: subtracts the constants without making the coefficients equal)_
- **C.** 3/2 ✅
- **D.** 5/2  _(error: adds the constants instead of subtracting)_

**Working**

1. Write the second line as 3x + 4y = 5/2.
2. Distance = |10 − 5/2|/√(9 + 16) = (15/2)/5 = 3/2.

**Formula:**   
**Trap:** Common wrong answer '1': subtracts the constants without making the coefficients equal.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-099 · L3 · hard · Distance of a point from a line · None

The perpendicular from the origin to the line x + y = c is 3√2 units long, where c > 0. What area does the line cut off with the axes, in square units?

- **A.** 12  _(error: gives the sum of the two intercepts)_
- **B.** 9  _(error: takes the intercepts as 3√2 each)_
- **C.** 18 ✅
- **D.** 36  _(error: does not halve the product of the intercepts)_

**Working**

1. c/√2 = 3√2 gives c = 6.
2. The intercepts are 6 and 6.
3. Area = ½ × 6 × 6 = 18.

**Formula:**   
**Trap:** Common wrong answer '36': does not halve the product of the intercepts.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-100 · L1 · easy · Equation of a circle · None

What are the centre and radius of the circle x² + y² − 6x + 4y − 12 = 0?

- **A.** Centre (3, −2), radius 25  _(error: gives the square of the radius)_
- **B.** Centre (−3, 2), radius 5  _(error: reverses the signs of the centre)_
- **C.** Centre (3, −2), radius 5 ✅
- **D.** Centre (6, −4), radius 5  _(error: does not halve the coefficients)_

**Working**

1. Completing squares gives (x − 3)² + (y + 2)² = 25. So the centre is (3, −2) and the radius is 5.

**Formula:**   
**Trap:** Common wrong answer 'Centre (−3, 2), radius 5': reverses the signs of the centre.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-101 · L2 · medium · Equation of a circle · None

What is the equation of the circle with (1, 2) and (5, 6) as ends of a diameter?

- **A.** x² + y² + 6x + 8y + 17 = 0  _(error: reverses the signs of the centre)_
- **B.** x² + y² − 6x − 8y + 25 = 0  _(error: gives a point circle with radius 0)_
- **C.** x² + y² − 6x − 8y − 7 = 0  _(error: uses the diameter in place of the radius)_
- **D.** x² + y² − 6x − 8y + 17 = 0 ✅

**Working**

1. (x − 1)(x − 5) + (y − 2)(y − 6) = 0.
2. Expanding: x² + y² − 6x − 8y + 17 = 0.

**Formula:** (x − x₁)(x − x₂) + (y − y₁)(y − y₂) = 0  
**Trap:** Common wrong answer 'x² + y² + 6x + 8y + 17 = 0': reverses the signs of the centre.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-102 · L3 · hard · Equation of a circle · None

For which positive value of c is the line y = 2x + c a tangent to the circle x² + y² = 20?

- **A.** 100  _(error: does not take the square root)_
- **B.** 20  _(error: takes c as r²)_
- **C.** 2√5  _(error: takes c equal to the radius)_
- **D.** 10 ✅

**Working**

1. The centre (0, 0) must be at distance √20 from 2x − y + c = 0.
2. c/√5 = √20, so c = √100 = 10.

**Formula:** c² = r²(1 + m²)  
**Trap:** Common wrong answer '20': takes c as r².

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-103 · L1 · easy · Parabola, ellipse and hyperbola · None

What is the focus of the parabola y² = 12x?

- **A.** (3, 0) ✅
- **B.** (0, 3)  _(error: places the focus on the wrong axis)_
- **C.** (−3, 0)  _(error: this point lies on the directrix)_
- **D.** (12, 0)  _(error: does not divide by 4)_

**Working**

1. Comparing with y² = 4ax gives 4a = 12, so a = 3. The focus is (a, 0) = (3, 0).

**Formula:**   
**Trap:** Common wrong answer '(0, 3)': places the focus on the wrong axis.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-104 · L2 · medium · Parabola, ellipse and hyperbola · None

What is the length of the latus rectum of the ellipse x²/25 + y²/16 = 1?

- **A.** 32/5 ✅
- **B.** 8  _(error: gives the length of the minor axis)_
- **C.** 16/5  _(error: gives the semi-latus rectum)_
- **D.** 25/2  _(error: interchanges a and b)_

**Working**

1. Here a = 5 and b² = 16.
2. Latus rectum = 2b²/a = 32/5.

**Formula:** 2b²/a  
**Trap:** Common wrong answer '25/2': interchanges a and b.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-105 · L3 · hard · Parabola, ellipse and hyperbola · None

Which value of c makes the line y = x + c a tangent to the parabola y² = 8x?

- **A.** 8  _(error: takes c as 4a)_
- **B.** 4  _(error: takes c as 2a)_
- **C.** −2  _(error: gives a line that cuts the parabola twice)_
- **D.** 2 ✅

**Working**

1. Substituting: (x + c)² = 8x, so x² + (2c − 8)x + c² = 0.
2. Equal roots need (2c − 8)² = 4c².
3. This gives 64 − 32c = 0, so c = 2.

**Formula:** c = a/m for y² = 4ax  
**Trap:** Common wrong answer '8': takes c as 4a.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-106 · L1 · easy · Eccentricity and axis of a conic · None

What is the eccentricity of the ellipse x²/25 + y²/9 = 1?

- **A.** 3/5  _(error: gives b/a)_
- **B.** 4/5 ✅
- **C.** 16/25  _(error: gives e²)_
- **D.** 5/4  _(error: inverts the ratio, but an ellipse has e < 1)_

**Working**

1. e² = 1 − b²/a² = 1 − 9/25 = 16/25, so e = 4/5.

**Formula:** e = √(1 − b²/a²)  
**Trap:** Common wrong answer '3/5': gives b/a.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-107 · L2 · medium · Eccentricity and axis of a conic · None

What is the eccentricity of the hyperbola 9x² − 16y² = 144?

- **A.** 5/3  _(error: uses the conjugate hyperbola)_
- **B.** √7/4  _(error: uses the formula for an ellipse)_
- **C.** 5/4 ✅
- **D.** 25/16  _(error: gives e²)_

**Working**

1. Dividing by 144 gives x²/16 − y²/9 = 1.
2. e² = 1 + 9/16 = 25/16, so e = 5/4.

**Formula:** e = √(1 + b²/a²)  
**Trap:** Common wrong answer '5/3': uses the conjugate hyperbola.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-108 · L3 · hard · Eccentricity and axis of a conic · None

The latus rectum of an ellipse is equal to half of its major axis. What is its eccentricity?

- **A.** 1/2  _(error: gives e²)_
- **B.** 1/√2 ✅
- **C.** √3/2  _(error: takes the latus rectum as half of the semi-major axis)_
- **D.** 1/√3  _(error: takes b² as 2a²/3)_

**Working**

1. 2b²/a = ½ × 2a = a, so b²/a² = 1/2.
2. e² = 1 − 1/2 = 1/2, so e = 1/√2.

**Formula:**   
**Trap:** Common wrong answer '1/2': gives e².

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-109 · L1 · easy · Points and distance in three-dimensional space · None

What is the distance between (1, −2, 3) and (3, 1, −3)?

- **A.** 11  _(error: adds the three differences)_
- **B.** 49  _(error: does not take the square root)_
- **C.** √5  _(error: subtracts without regard to signs)_
- **D.** 7 ✅

**Working**

1. The differences are 2, 3 and −6. So the distance is √(4 + 9 + 36) = 7.

**Formula:**   
**Trap:** Common wrong answer '49': does not take the square root.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-110 · L2 · medium · Points and distance in three-dimensional space · None

Which point divides the join of A(1, 2, 3) and B(4, −4, 9) internally in the ratio 2 : 1?

- **A.** (2, 0, 5)  _(error: divides AB in the ratio 1 : 2)_
- **B.** (5/2, −1, 6)  _(error: is the midpoint)_
- **C.** (7, −10, 15)  _(error: divides AB externally in the ratio 2 : 1)_
- **D.** (3, −2, 7) ✅

**Working**

1. x = (2 × 4 + 1 × 1)/3 = 3.
2. y = (2 × (−4) + 1 × 2)/3 = −2 and z = (2 × 9 + 1 × 3)/3 = 7.
3. The point is (3, −2, 7).

**Formula:**   
**Trap:** Common wrong answer '(2, 0, 5)': divides AB in the ratio 1 : 2.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-111 · L3 · hard · Points and distance in three-dimensional space · None

What is the distance of the point (3, 4, 5) from the x-axis?

- **A.** 5  _(error: gives the distance from the xy-plane)_
- **B.** √41 ✅
- **C.** 5√2  _(error: gives the distance from the origin)_
- **D.** 3  _(error: gives the distance from the yz-plane)_

**Working**

1. The foot of the perpendicular on the x-axis is (3, 0, 0).
2. Distance = √(4² + 5²) = √41.

**Formula:**   
**Trap:** Common wrong answer '3': gives the distance from the yz-plane.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-112 · L1 · easy · Direction cosines and direction ratios · None

The direction ratios of a line are 2, −1, 2. What are its direction cosines?

- **A.** 2/5, −1/5, 2/5  _(error: divides by the sum of the magnitudes)_
- **B.** 2/3, 1/3, 2/3  _(error: loses the negative sign)_
- **C.** 2/9, −1/9, 2/9  _(error: divides by the sum of squares, not its root)_
- **D.** 2/3, −1/3, 2/3 ✅

**Working**

1. √(4 + 1 + 4) = 3. Dividing each direction ratio by 3 gives 2/3, −1/3, 2/3.

**Formula:**   
**Trap:** Common wrong answer '2/9, −1/9, 2/9': divides by the sum of squares, not its root.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-113 · L2 · medium · Direction cosines and direction ratios · None

A line makes angles 60° and 45° with the positive x- and y-axes, and an acute angle with the positive z-axis. What is that acute angle?

- **A.** 75°  _(error: makes the three angles add up to 180°)_
- **B.** 30°  _(error: takes cos²γ as 3/4)_
- **C.** 45°  _(error: assumes two of the angles must be equal to 45°)_
- **D.** 60° ✅

**Working**

1. cos²60° + cos²45° + cos²γ = 1.
2. 1/4 + 1/2 + cos²γ = 1, so cos²γ = 1/4.
3. γ is acute, so γ = 60°.

**Formula:** cos²α + cos²β + cos²γ = 1  
**Trap:** Common wrong answer '45°': assumes two of the angles must be equal to 45°.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-114 · L3 · hard · Direction cosines and direction ratios · None

A line makes angles α, β and γ with the coordinate axes. What is the value of sin²α + sin²β + sin²γ?

- **A.** 2 ✅
- **B.** 1  _(error: this is the sum of the squares of the cosines)_
- **C.** 3  _(error: does not subtract the sum of the squared cosines)_
- **D.** 0  _(error: subtracts the squared cosines too often)_

**Working**

1. cos²α + cos²β + cos²γ = 1.
2. Replacing each cos² by 1 − sin² gives 3 − (sin²α + sin²β + sin²γ) = 1.
3. So the sum is 2.

**Formula:**   
**Trap:** Common wrong answer '1': this is the sum of the squares of the cosines.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-115 · L2 · medium · Equation of a plane and a line; angle between planes · None

What is the equation of the plane through (1, 2, −1) with normal in the direction (2, −3, 4)?

- **A.** 2x − 3y + 4z + 8 = 0 ✅
- **B.** 2x − 3y + 4z − 8 = 0  _(error: makes a sign error in the constant)_
- **C.** 2x + 3y + 4z − 4 = 0  _(error: loses the sign of the y-coefficient)_
- **D.** x + 2y − z + 8 = 0  _(error: uses the point as the normal)_

**Working**

1. 2(x − 1) − 3(y − 2) + 4(z + 1) = 0.
2. This simplifies to 2x − 3y + 4z + 8 = 0.

**Formula:**   
**Trap:** Common wrong answer '2x − 3y + 4z − 8 = 0': makes a sign error in the constant.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-116 · L2 · medium · Equation of a plane and a line; angle between planes · None

What is the angle between the planes x + y = 1 and y + z = 1?

- **A.** 60° ✅
- **B.** 45°  _(error: uses the length of only one normal)_
- **C.** 90°  _(error: assumes the planes are perpendicular)_
- **D.** 30°  _(error: takes the sine instead of the cosine)_

**Working**

1. The normals are (1, 1, 0) and (0, 1, 1).
2. cos θ = 1/(√2 × √2) = 1/2.
3. So θ = 60°.

**Formula:**   
**Trap:** Common wrong answer '90°': assumes the planes are perpendicular.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-117 · L3 · hard · Equation of a plane and a line; angle between planes · None

At which point does the line (x − 1)/2 = (y − 2)/1 = (z − 3)/(−2) meet the plane x + y + z = 8?

- **A.** (1, 2, 3)  _(error: takes the fixed point on the line)_
- **B.** (3, 3, 1)  _(error: takes the parameter as 1)_
- **C.** (5, 4, 7)  _(error: uses +2 for the z-direction)_
- **D.** (5, 4, −1) ✅

**Working**

1. A point on the line is (1 + 2t, 2 + t, 3 − 2t).
2. The sum of the coordinates is 6 + t = 8, so t = 2.
3. The point is (5, 4, −1).

**Formula:**   
**Trap:** Common wrong answer '(3, 3, 1)': takes the parameter as 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-118 · L1 · easy · Equation of a sphere · None

What is the radius of the sphere x² + y² + z² − 2x + 4y − 6z − 2 = 0?

- **A.** 16  _(error: gives the square of the radius)_
- **B.** 4 ✅
- **C.** 2√3  _(error: subtracts the 2 instead of adding it)_
- **D.** √58  _(error: does not halve the coefficients)_

**Working**

1. Completing squares gives (x − 1)² + (y + 2)² + (z − 3)² = 14 + 2 = 16. So the radius is 4.

**Formula:** √(u² + v² + w² − d)  
**Trap:** Common wrong answer '16': gives the square of the radius.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-119 · L2 · medium · Equation of a sphere · None

What is the equation of the sphere with centre (2, −1, 3) that passes through the origin?

- **A.** x² + y² + z² + 4x − 2y + 6z = 0  _(error: reverses the signs of the centre)_
- **B.** x² + y² + z² − 2x + y − 3z = 0  _(error: does not double the coordinates of the centre)_
- **C.** x² + y² + z² − 4x + 2y − 6z = 14  _(error: does not pass through the origin)_
- **D.** x² + y² + z² − 4x + 2y − 6z = 0 ✅

**Working**

1. The radius squared is 4 + 1 + 9 = 14.
2. (x − 2)² + (y + 1)² + (z − 3)² = 14.
3. Expanding gives x² + y² + z² − 4x + 2y − 6z = 0.

**Formula:**   
**Trap:** Common wrong answer 'x² + y² + z² + 4x − 2y + 6z = 0': reverses the signs of the centre.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-120 · L3 · hard · Equation of a sphere · None

The plane x + 2y + 2z = 9 cuts the sphere x² + y² + z² = 25 in a circle. What is the radius of the circle?

- **A.** 3  _(error: gives the distance of the plane from the centre)_
- **B.** 4 ✅
- **C.** 2  _(error: subtracts the distance 3 from the radius 5)_
- **D.** 16  _(error: does not take the square root)_

**Working**

1. The distance of the plane from the origin is 9/√(1 + 4 + 4) = 3.
2. The radius of the circle is √(25 − 9) = 4.

**Formula:**   
**Trap:** Common wrong answer '3': gives the distance of the plane from the centre.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-121 · L1 · easy · Real valued functions: domain, range and graph · None

What is the domain of the real function f(x) = √(x − 3)?

- **A.** x ≤ 3  _(error: reverses the inequality)_
- **B.** x ≥ 3 ✅
- **C.** x > 3  _(error: leaves out x = 3, where f(3) = 0 is defined)_
- **D.** x ≥ 0  _(error: applies the condition to x, not to x − 3)_

**Working**

1. The square root is real only when x − 3 ≥ 0. So the domain is x ≥ 3.

**Formula:**   
**Trap:** Common wrong answer 'x > 3': leaves out x = 3, where f(3) = 0 is defined.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-122 · L2 · medium · Real valued functions: domain, range and graph · None

What is the range of f(x) = x² − 4x + 7 for real x?

- **A.** y ≥ 3 ✅
- **B.** y ≤ 3  _(error: treats the parabola as opening downwards)_
- **C.** y ≥ 2  _(error: gives the x-value of the lowest point)_
- **D.** y ≥ 7  _(error: takes the constant term as the least value)_

**Working**

1. f(x) = (x − 2)² + 3.
2. The square is at least 0, so f(x) ≥ 3, and every such value is taken.

**Formula:**   
**Trap:** Common wrong answer 'y ≥ 7': takes the constant term as the least value.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-123 · L3 · hard · Real valued functions: domain, range and graph · None

What is the domain of f(x) = 1/√(|x| − x)?

- **A.** x > 0  _(error: takes |x| − x as positive for positive x)_
- **B.** x < 0 ✅
- **C.** x ≥ 0  _(error: gives the values for which |x| − x = 0)_
- **D.** x ≤ 0  _(error: includes x = 0, where the denominator is 0)_

**Working**

1. The expression under the root must be positive, so |x| > x.
2. For x ≥ 0, |x| = x and the difference is 0.
3. For x < 0, |x| − x = −2x > 0, so the domain is x < 0.

**Formula:**   
**Trap:** Common wrong answer 'x > 0': takes |x| − x as positive for positive x.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-124 · L1 · easy · Composite, one-one, onto and inverse functions · None

If f(x) = 2x + 3 and g(x) = x², what is g(f(2))?

- **A.** 11  _(error: finds f(g(2)))_
- **B.** 49 ✅
- **C.** 28  _(error: multiplies f(2) by g(2))_
- **D.** 14  _(error: doubles f(2) instead of squaring it)_

**Working**

1. f(2) = 2 × 2 + 3 = 7. So g(f(2)) = 7² = 49.

**Formula:**   
**Trap:** Common wrong answer '11': finds f(g(2)).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-125 · L2 · medium · Composite, one-one, onto and inverse functions · None

If f(x) = (3x + 1)/(x − 2) for x ≠ 2, what is f⁻¹(x)?

- **A.** (x − 2)/(3x + 1)  _(error: gives the reciprocal 1/f(x))_
- **B.** (2x + 1)/(x − 3) ✅
- **C.** (2x − 1)/(x − 3)  _(error: makes a sign error with the constant)_
- **D.** (2x + 1)/(x + 3)  _(error: makes a sign error in the denominator)_

**Working**

1. Let y = (3x + 1)/(x − 2), so xy − 2y = 3x + 1.
2. x(y − 3) = 2y + 1, so x = (2y + 1)/(y − 3).
3. Hence f⁻¹(x) = (2x + 1)/(x − 3).

**Formula:**   
**Trap:** Common wrong answer '(x − 2)/(3x + 1)': gives the reciprocal 1/f(x).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-126 · L3 · hard · Composite, one-one, onto and inverse functions · None

Which function from R to R is both one-one and onto?

- **A.** f(x) = x³ + 2 ✅
- **B.** f(x) = x² + 2  _(error: is not one-one, since f(1) = f(−1))_
- **C.** f(x) = 2ˣ  _(error: is one-one but takes only positive values)_
- **D.** f(x) = |x|  _(error: is neither one-one nor onto)_

**Working**

1. x³ + 2 increases throughout, so it is one-one.
2. x³ + 2 = y has the real solution x = ∛(y − 2) for every y, so it is onto.

**Formula:**   
**Trap:** Common wrong answer 'f(x) = x² + 2': is not one-one, since f(1) = f(−1).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-127 · L1 · easy · Limits and standard limits · None

What is the limit of (x² − 9)/(x − 3) as x tends to 3?

- **A.** 9  _(error: takes the constant term)_
- **B.** 3  _(error: cancels x − 3 but forgets to add 3)_
- **C.** 0  _(error: substitutes in the numerator only)_
- **D.** 6 ✅

**Working**

1. For x ≠ 3 the expression equals x + 3. Its limit as x tends to 3 is 6.

**Formula:**   
**Trap:** Common wrong answer '0': substitutes in the numerator only.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-128 · L2 · medium · Limits and standard limits · None

What is the limit of (sin 5x)/(3x) as x tends to 0?

- **A.** 5/3 ✅
- **B.** 3/5  _(error: inverts the ratio)_
- **C.** 1  _(error: treats 5x and 3x as the same)_
- **D.** 0  _(error: substitutes x = 0 in the numerator only)_

**Working**

1. Write it as (5/3) × (sin 5x)/(5x).
2. (sin 5x)/(5x) tends to 1, so the limit is 5/3.

**Formula:** lim (sin x)/x = 1 as x → 0  
**Trap:** Common wrong answer '3/5': inverts the ratio.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-129 · L2 · medium · Limits and standard limits · None

What is the limit of (3x² − 2x + 1)/(2x² + 5) as x tends to infinity?

- **A.** 1/5  _(error: compares the constant terms)_
- **B.** −2/5  _(error: compares the wrong coefficients)_
- **C.** 3/2 ✅
- **D.** 0  _(error: assumes the denominator grows faster)_

**Working**

1. Divide above and below by x².
2. The terms in 1/x and 1/x² tend to 0, which leaves 3/2.

**Formula:**   
**Trap:** Common wrong answer '1/5': compares the constant terms.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-130 · L3 · hard · Limits and standard limits · None

What is the limit of (1 − cos 4x)/x² as x tends to 0?

- **A.** 16  _(error: uses 1 − cos 4x ≈ (4x)² without halving)_
- **B.** 8 ✅
- **C.** 4  _(error: squares 2 but forgets the factor 2)_
- **D.** 2  _(error: takes sin 2x as x)_

**Working**

1. 1 − cos 4x = 2 sin² 2x.
2. The expression is 2 × 4 × [(sin 2x)/(2x)]².
3. The limit is 8.

**Formula:**   
**Trap:** Common wrong answer '4': squares 2 but forgets the factor 2.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-131 · L1 · easy · Continuity of functions · None

At how many real points is f(x) = (x + 1)/(x² − 5x + 6) discontinuous?

- **A.** 3  _(error: also counts the zero of the numerator)_
- **B.** 1  _(error: finds only one root of the denominator)_
- **C.** 0  _(error: overlooks the zeros of the denominator)_
- **D.** 2 ✅

**Working**

1. The denominator (x − 2)(x − 3) is zero at x = 2 and x = 3. The function is undefined there and continuous elsewhere, so there are 2 points.

**Formula:**   
**Trap:** Common wrong answer '1': finds only one root of the denominator.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-132 · L2 · medium · Continuity of functions · None

f(x) = kx + 1 for x ≤ 2 and f(x) = 3x − 5 for x > 2. Which value of k makes f continuous at x = 2?

- **A.** 1  _(error: gives the right-hand limit, not k)_
- **B.** 1/2  _(error: solves 2k = 1)_
- **C.** 3  _(error: makes the slopes equal instead of the values)_
- **D.** 0 ✅

**Working**

1. The right-hand limit is 3 × 2 − 5 = 1.
2. The left-hand value is 2k + 1.
3. 2k + 1 = 1 gives k = 0.

**Formula:**   
**Trap:** Common wrong answer '1/2': solves 2k = 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-133 · L3 · hard · Continuity of functions · None

f(x) = (√(1 + x) − 1)/x for x ≠ 0. What must f(0) be for f to be continuous at x = 0?

- **A.** 0  _(error: takes the value of the numerator)_
- **B.** 2  _(error: inverts the limit)_
- **C.** 1/2 ✅
- **D.** 1  _(error: takes √(1 + x) − 1 as x)_

**Working**

1. Multiply above and below by √(1 + x) + 1.
2. The expression becomes 1/(√(1 + x) + 1).
3. Its limit as x tends to 0 is 1/2.

**Formula:**   
**Trap:** Common wrong answer '0': takes the value of the numerator.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-134 · L1 · easy · Derivative at a point and its interpretation · None

What is the slope of the tangent to y = x² − 3x at the point where x = 4?

- **A.** 13  _(error: substitutes x = 4 wrongly as 16 − 3)_
- **B.** 8  _(error: leaves out the derivative of −3x)_
- **C.** 5 ✅
- **D.** 4  _(error: gives the value of y at x = 4)_

**Working**

1. dy/dx = 2x − 3. At x = 4 the slope is 8 − 3 = 5.

**Formula:**   
**Trap:** Common wrong answer '4': gives the value of y at x = 4.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-135 · L2 · medium · Derivative at a point and its interpretation · None

A particle moves so that its distance after t seconds is s = 2t³ − 9t² + 12t metres. At which times is its velocity zero?

- **A.** t = 0 and t = 2  _(error: includes the starting time instead of t = 1)_
- **B.** t = 2 and t = 3  _(error: factorises the quadratic wrongly)_
- **C.** t = 1 and t = 2 ✅
- **D.** t = 3/2 only  _(error: gives the time of zero acceleration)_

**Working**

1. Velocity = ds/dt = 6t² − 18t + 12 = 6(t − 1)(t − 2).
2. It is zero at t = 1 and t = 2.

**Formula:**   
**Trap:** Common wrong answer 't = 0 and t = 2': includes the starting time instead of t = 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-136 · L3 · hard · Derivative at a point and its interpretation · None

The tangent to the curve y = x³ at (1, 1) meets the curve again at which point?

- **A.** (2, 8)  _(error: loses the negative sign of the root)_
- **B.** (0, 0)  _(error: takes the point where the tangent is horizontal)_
- **C.** (−2, −8) ✅
- **D.** (−1, −1)  _(error: takes the reflection of the point in the origin)_

**Working**

1. The slope at (1, 1) is 3, so the tangent is y = 3x − 2.
2. x³ − 3x + 2 = (x − 1)²(x + 2) = 0.
3. The other point has x = −2 and y = −8.

**Formula:**   
**Trap:** Common wrong answer '(−1, −1)': takes the reflection of the point in the origin.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-137 · L1 · easy · Derivatives of sum, product, quotient and composite functions · None

What is the derivative of x² sin x with respect to x?

- **A.** 2x cos x  _(error: multiplies the two derivatives)_
- **B.** 2x sin x + x² cos x ✅
- **C.** x² cos x  _(error: differentiates only one factor)_
- **D.** 2x sin x − x² cos x  _(error: takes the derivative of sin x as −cos x)_

**Working**

1. By the product rule, the derivative is (2x)(sin x) + (x²)(cos x).

**Formula:** (uv)′ = u′v + uv′  
**Trap:** Common wrong answer '2x cos x': multiplies the two derivatives.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-138 · L2 · medium · Derivatives of sum, product, quotient and composite functions · None

What is the derivative of (2x + 1)/(x − 3)?

- **A.** −7/(x − 3)² ✅
- **B.** 2/(x − 3)²  _(error: differentiates only the numerator)_
- **C.** −5/(x − 3)²  _(error: makes a sign error with the constant 1)_
- **D.** 7/(x − 3)²  _(error: subtracts in the wrong order)_

**Working**

1. By the quotient rule: [2(x − 3) − (2x + 1)]/(x − 3)².
2. The numerator is −7.

**Formula:** (u/v)′ = (u′v − uv′)/v²  
**Trap:** Common wrong answer '7/(x − 3)²': subtracts in the wrong order.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-139 · L2 · medium · Derivatives of sum, product, quotient and composite functions · None

If y = (3x² + 1)⁵, what is dy/dx?

- **A.** 15x(3x² + 1)⁴  _(error: takes the derivative of 3x² as 3x)_
- **B.** 30x(3x² + 1)⁵  _(error: does not reduce the power)_
- **C.** 5(3x² + 1)⁴  _(error: leaves out the derivative of the bracket)_
- **D.** 30x(3x² + 1)⁴ ✅

**Working**

1. By the chain rule, dy/dx = 5(3x² + 1)⁴ × 6x.
2. This is 30x(3x² + 1)⁴.

**Formula:**   
**Trap:** Common wrong answer '5(3x² + 1)⁴': leaves out the derivative of the bracket.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-140 · L3 · hard · Derivatives of sum, product, quotient and composite functions · None

If y = xˣ for x > 0, what is dy/dx at x = e?

- **A.** eᵉ + 1  _(error: adds instead of multiplying)_
- **B.** eᵉ  _(error: applies the power rule x·xˣ⁻¹ only)_
- **C.** 2eᵉ ✅
- **D.** eᵉ⁻¹  _(error: reduces the power but does not multiply by it)_

**Working**

1. Taking logarithms, log y = x log x.
2. (1/y) dy/dx = log x + 1, so dy/dx = xˣ(1 + log x).
3. At x = e this is eᵉ(1 + 1) = 2eᵉ.

**Formula:**   
**Trap:** Common wrong answer 'eᵉ': applies the power rule x·xˣ⁻¹ only.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-141 · L1 · easy · Second order derivatives · None

If y = x⁴ − 2x³ + 5, what is d²y/dx² at x = 1?

- **A.** −2  _(error: gives dy/dx at x = 1)_
- **B.** 12  _(error: leaves out the term from −2x³)_
- **C.** 0 ✅
- **D.** 4  _(error: gives the value of y at x = 1)_

**Working**

1. dy/dx = 4x³ − 6x² and d²y/dx² = 12x² − 12x. At x = 1 this is 0.

**Formula:**   
**Trap:** Common wrong answer '−2': gives dy/dx at x = 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-142 · L2 · medium · Second order derivatives · None

If y = 3 sin 2x + 4 cos 2x, what is d²y/dx²?

- **A.** −y  _(error: leaves out the factor from the angle 2x)_
- **B.** −4y ✅
- **C.** 4y  _(error: loses the negative sign)_
- **D.** −2y  _(error: applies the factor 2 only once)_

**Working**

1. dy/dx = 6 cos 2x − 8 sin 2x.
2. d²y/dx² = −12 sin 2x − 16 cos 2x = −4y.

**Formula:**   
**Trap:** Common wrong answer '4y': loses the negative sign.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-143 · L3 · hard · Second order derivatives · None

If x = t² and y = 2t³ with t > 0, what is d²y/dx² in terms of t?

- **A.** 6t  _(error: divides y″(t) by x″(t))_
- **B.** 3/(2t) ✅
- **C.** 3t  _(error: gives dy/dx)_
- **D.** 3  _(error: differentiates dy/dx with respect to t only)_

**Working**

1. dy/dx = 6t²/(2t) = 3t.
2. d²y/dx² = [d(3t)/dt] ÷ (dx/dt) = 3/(2t).

**Formula:**   
**Trap:** Common wrong answer '3': differentiates dy/dx with respect to t only.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-144 · L1 · easy · Increasing and decreasing functions · None

For which values of x is f(x) = x² − 6x + 5 increasing?

- **A.** x > 3 ✅
- **B.** x > 5  _(error: uses a root of f instead of f′)_
- **C.** x > 6  _(error: solves 2x − 6 > 6)_
- **D.** x < 3  _(error: gives where f is decreasing)_

**Working**

1. f′(x) = 2x − 6. This is positive when x > 3, so f is increasing there.

**Formula:**   
**Trap:** Common wrong answer 'x < 3': gives where f is decreasing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-145 · L2 · medium · Increasing and decreasing functions · None

In which interval is f(x) = 2x³ − 15x² + 36x + 1 decreasing?

- **A.** x < 2 or x > 3  _(error: gives where f is increasing)_
- **B.** 1 < x < 6  _(error: factorises x² − 7x + 6 instead)_
- **C.** 2 < x < 3 ✅
- **D.** −3 < x < −2  _(error: reverses the signs of the roots)_

**Working**

1. f′(x) = 6x² − 30x + 36 = 6(x − 2)(x − 3).
2. This is negative between the roots, so f is decreasing for 2 < x < 3.

**Formula:**   
**Trap:** Common wrong answer 'x < 2 or x > 3': gives where f is increasing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-146 · L3 · hard · Increasing and decreasing functions · None

What is the least value of k for which f(x) = x³ + 3x² + kx + 1 is increasing for all real x?

- **A.** 1  _(error: takes the constant term)_
- **B.** 0  _(error: requires only f′(0) ≥ 0)_
- **C.** 9  _(error: leaves the coefficient 3 out of the discriminant)_
- **D.** 3 ✅

**Working**

1. f′(x) = 3x² + 6x + k must never be negative.
2. Its discriminant must satisfy 36 − 12k ≤ 0.
3. So k ≥ 3, and the least value is 3.

**Formula:**   
**Trap:** Common wrong answer '0': requires only f′(0) ≥ 0.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-147 · L1 · easy · Maxima and minima · None

What is the greatest value of f(x) = 5 + 4x − x²?

- **A.** 2  _(error: gives the value of x at the maximum)_
- **B.** 5  _(error: gives f(0))_
- **C.** 13  _(error: adds the square instead of subtracting it)_
- **D.** 9 ✅

**Working**

1. f′(x) = 4 − 2x is zero at x = 2, and f″(x) = −2 is negative. The greatest value is f(2) = 5 + 8 − 4 = 9.

**Formula:**   
**Trap:** Common wrong answer '2': gives the value of x at the maximum.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-148 · L2 · medium · Maxima and minima · None

What is the local maximum value of f(x) = x³ − 3x + 2?

- **A.** 2  _(error: gives f(0))_
- **B.** 4 ✅
- **C.** 0  _(error: this is the local minimum value)_
- **D.** −1  _(error: gives the value of x, not of f)_

**Working**

1. f′(x) = 3x² − 3 = 0 at x = ±1.
2. f″(−1) = −6 < 0, so x = −1 gives a maximum.
3. f(−1) = −1 + 3 + 2 = 4.

**Formula:**   
**Trap:** Common wrong answer '0': this is the local minimum value.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-149 · L2 · medium · Maxima and minima · None

A rectangle has a perimeter of 40 cm. What is the greatest area it can have?

- **A.** 100 cm² ✅
- **B.** 160 cm²  _(error: multiplies the perimeter by 4)_
- **C.** 96 cm²  _(error: uses sides 12 cm and 8 cm)_
- **D.** 400 cm²  _(error: takes the side as half the perimeter)_

**Working**

1. Let the sides be x and 20 − x, so A = 20x − x².
2. dA/dx = 20 − 2x = 0 at x = 10.
3. The greatest area is 10 × 10 = 100 cm².

**Formula:**   
**Trap:** Common wrong answer '400 cm²': takes the side as half the perimeter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-150 · L3 · hard · Maxima and minima · None

Equal squares are cut from the corners of an 18 cm square sheet and the sides are folded up to make an open box. What is the greatest possible volume?

- **A.** 320 cm³  _(error: uses a cut of 5 cm)_
- **B.** 432 cm³ ✅
- **C.** 324 cm³  _(error: gives the area of the sheet)_
- **D.** 400 cm³  _(error: uses a cut of 4 cm)_

**Working**

1. With a cut of x cm, V = x(18 − 2x)².
2. dV/dx = (18 − 2x)(18 − 6x) = 0 gives x = 3 (x = 9 gives no box).
3. V = 3 × 12² = 432 cm³.

**Formula:**   
**Trap:** Common wrong answer '324 cm³': gives the area of the sheet.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-151 · L1 · easy · Integration as inverse of differentiation · None

Which function has the derivative 6x² − 4x + 1?

- **A.** 12x − 4  _(error: differentiates again instead of integrating)_
- **B.** 2x³ − 2x² + x + 7 ✅
- **C.** 2x³ − 4x² + x + 1  _(error: integrates 4x wrongly)_
- **D.** 6x³ − 4x² + x  _(error: does not divide by the new powers)_

**Working**

1. Differentiating 2x³ − 2x² + x + 7 gives 6x² − 4x + 1. The constant 7 disappears.

**Formula:**   
**Trap:** Common wrong answer '12x − 4': differentiates again instead of integrating.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-152 · L2 · medium · Integration as inverse of differentiation · None

If f′(x) = 3x² + 2x and f(1) = 5, what is f(2)?

- **A.** 16  _(error: gives f′(2))_
- **B.** 17  _(error: adds 5 as the constant without using x = 1)_
- **C.** 12  _(error: leaves out the constant of integration)_
- **D.** 15 ✅

**Working**

1. f(x) = x³ + x² + C.
2. f(1) = 2 + C = 5, so C = 3.
3. f(2) = 8 + 4 + 3 = 15.

**Formula:**   
**Trap:** Common wrong answer '12': leaves out the constant of integration.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-153 · L3 · hard · Integration as inverse of differentiation · None

A particle starts from the origin with velocity 1 m/s and moves in a line with acceleration (6t − 4) m/s² at time t s. How far from the origin is it after 3 s?

- **A.** 12 m ✅
- **B.** 16 m  _(error: gives the velocity after 3 s)_
- **C.** 9 m  _(error: leaves out the initial velocity)_
- **D.** 30 m  _(error: leaves out the term −2t²)_

**Working**

1. Velocity: v = 3t² − 4t + 1.
2. Distance from the origin: s = t³ − 2t² + t.
3. At t = 3, s = 27 − 18 + 3 = 12 m.

**Formula:**   
**Trap:** Common wrong answer '16 m': gives the velocity after 3 s.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-154 · L1 · easy · Integration by substitution and by parts · None

What is ∫ 2x(x² + 1)³ dx?

- **A.** (x² + 1)⁴ + C  _(error: does not divide by the new power)_
- **B.** (x² + 1)⁴/4 + C ✅
- **C.** 3(x² + 1)² + C  _(error: differentiates the power)_
- **D.** x²(x² + 1)⁴/4 + C  _(error: also integrates the factor 2x separately)_

**Working**

1. Put u = x² + 1, so du = 2x dx. The integral is ∫ u³ du = u⁴/4 + C.

**Formula:**   
**Trap:** Common wrong answer '(x² + 1)⁴ + C': does not divide by the new power.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-155 · L2 · medium · Integration by substitution and by parts · None

What is ∫ x e^x dx?

- **A.** (x − 1) e^x + C ✅
- **B.** (x + 1) e^x + C  _(error: adds the second term instead of subtracting it)_
- **C.** x² e^x/2 + C  _(error: integrates the factors separately)_
- **D.** x e^x + C  _(error: stops after the first term)_

**Working**

1. Take u = x and dv = eˣ dx.
2. The integral is x eˣ − ∫ eˣ dx = (x − 1) eˣ + C.

**Formula:** ∫ u dv = uv − ∫ v du  
**Trap:** Common wrong answer '(x + 1) e^x + C': adds the second term instead of subtracting it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-156 · L2 · medium · Integration by substitution and by parts · None

What is ∫ (log x)/x dx for x > 0?

- **A.** (log x)²/2 + C ✅
- **B.** 1/x² + C  _(error: treats log x as 1/x)_
- **C.** log(log x) + C  _(error: integrates 1/(x log x) instead)_
- **D.** (log x)² + C  _(error: does not divide by 2)_

**Working**

1. Put u = log x, so du = dx/x.
2. The integral is ∫ u du = u²/2 + C = (log x)²/2 + C.

**Formula:**   
**Trap:** Common wrong answer 'log(log x) + C': integrates 1/(x log x) instead.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-157 · L3 · hard · Integration by substitution and by parts · None

What is ∫ e^x (sin x + cos x) dx?

- **A.** e^x sin x + C ✅
- **B.** e^x cos x + C  _(error: its derivative is eˣ(cos x − sin x))_
- **C.** e^x (sin x − cos x) + C  _(error: its derivative is 2eˣ sin x)_
- **D.** e^x (sin x + cos x) + C  _(error: assumes eˣ makes the integral unchanged)_

**Working**

1. The integrand has the form eˣ[f(x) + f′(x)] with f(x) = sin x.
2. Such an integral is eˣ f(x) + C.
3. So the answer is eˣ sin x + C.

**Formula:** ∫ eˣ[f(x) + f′(x)] dx = eˣ f(x) + C  
**Trap:** Common wrong answer 'e^x cos x + C': its derivative is eˣ(cos x − sin x).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-158 · L1 · easy · Standard integrals · None

What is ∫ sec² x dx?

- **A.** tan x + C ✅
- **B.** −tan x + C  _(error: has the opposite sign)_
- **C.** sec³ x/3 + C  _(error: applies the power rule to sec x)_
- **D.** sec x + C  _(error: its derivative is sec x tan x)_

**Working**

1. The derivative of tan x is sec² x. So the integral is tan x + C.

**Formula:**   
**Trap:** Common wrong answer 'sec x + C': its derivative is sec x tan x.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-159 · L2 · medium · Standard integrals · None

What is ∫ dx/(x² + 9)?

- **A.** tan⁻¹(x/3) + C  _(error: leaves out the factor 1/3)_
- **B.** log(x² + 9) + C  _(error: needs 2x in the numerator)_
- **C.** (1/3) tan⁻¹(x/3) + C ✅
- **D.** (1/9) tan⁻¹(x/9) + C  _(error: uses a = 9 instead of a = 3)_

**Working**

1. This is the standard form ∫ dx/(x² + a²) with a = 3. The integral is (1/3) tan⁻¹(x/3) + C.

**Formula:** ∫ dx/(x² + a²) = (1/a) tan⁻¹(x/a) + C  
**Trap:** Common wrong answer 'tan⁻¹(x/3) + C': leaves out the factor 1/3.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-160 · L3 · hard · Standard integrals · None

What is ∫ dx/(x² − 4)?

- **A.** (1/2) tan⁻¹(x/2) + C  _(error: gives the integral of 1/(x² + 4))_
- **B.** (1/4) log|(x − 2)/(x + 2)| + C ✅
- **C.** (1/2) log|(x − 2)/(x + 2)| + C  _(error: uses 1/a instead of 1/(2a))_
- **D.** (1/4) log|(x + 2)/(x − 2)| + C  _(error: gives the integral of 1/(4 − x²))_

**Working**

1. 1/(x² − 4) = (1/4)[1/(x − 2) − 1/(x + 2)].
2. Integrating gives (1/4)(log|x − 2| − log|x + 2|) + C.
3. This is (1/4) log|(x − 2)/(x + 2)| + C.

**Formula:** ∫ dx/(x² − a²) = (1/2a) log|(x − a)/(x + a)| + C  
**Trap:** Common wrong answer '(1/4) log|(x + 2)/(x − 2)| + C': gives the integral of 1/(4 − x²).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-161 · L1 · easy · Definite integrals and areas bounded by curves · None

What is the value of ∫ (3x² − 1) dx from x = 0 to x = 2?

- **A.** 8  _(error: leaves out the integral of −1)_
- **B.** 10  _(error: adds 2 instead of subtracting it)_
- **C.** 6 ✅
- **D.** 11  _(error: gives the value of the integrand at x = 2)_

**Working**

1. The antiderivative is x³ − x. Its value from 0 to 2 is 8 − 2 = 6.

**Formula:**   
**Trap:** Common wrong answer '8': leaves out the integral of −1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-162 · L2 · medium · Definite integrals and areas bounded by curves · None

What is the area bounded by the curve y = x² and the line y = 4, in square units?

- **A.** 8/3  _(error: finds the area under the curve from 0 to 2)_
- **B.** 16/3  _(error: finds only the half with x > 0)_
- **C.** 16  _(error: gives the area of the enclosing rectangle)_
- **D.** 32/3 ✅

**Working**

1. The curve meets the line at x = −2 and x = 2.
2. Area = ∫ (4 − x²) dx from −2 to 2.
3. This is 16 − 16/3 = 32/3.

**Formula:**   
**Trap:** Common wrong answer '16/3': finds only the half with x > 0.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-163 · L2 · medium · Definite integrals and areas bounded by curves · None

What is the value of ∫ |x − 1| dx from x = 0 to x = 3?

- **A.** 5/2 ✅
- **B.** 3/2  _(error: ignores the modulus sign)_
- **C.** 2  _(error: counts only the part from x = 1 to x = 3)_
- **D.** 9/2  _(error: integrates x alone)_

**Working**

1. From 0 to 1 the integrand is 1 − x, which gives 1/2.
2. From 1 to 3 it is x − 1, which gives 2.
3. The total is 5/2.

**Formula:**   
**Trap:** Common wrong answer '3/2': ignores the modulus sign.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-164 · L3 · hard · Definite integrals and areas bounded by curves · None

What is the value of ∫ (sin x)/(sin x + cos x) dx from x = 0 to x = π/2?

- **A.** π/2  _(error: adds the two forms but does not halve)_
- **B.** π/4 ✅
- **C.** 1  _(error: integrates the numerator alone)_
- **D.** 0  _(error: assumes that the two forms cancel)_

**Working**

1. Replacing x by π/2 − x changes the integrand to (cos x)/(sin x + cos x) without changing I.
2. Adding, 2I = ∫ 1 dx from 0 to π/2 = π/2.
3. So I = π/4.

**Formula:** ∫ f(x) dx = ∫ f(a − x) dx over [0, a]  
**Trap:** Common wrong answer 'π/2': adds the two forms but does not halve.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-165 · L1 · easy · Order and degree of a differential equation · None

What are the order and degree of the equation (d²y/dx²)³ + 4(dy/dx)⁵ + y = 0?

- **A.** Order 2, degree 3 ✅
- **B.** Order 1, degree 5  _(error: looks at the first derivative)_
- **C.** Order 3, degree 2  _(error: interchanges order and degree)_
- **D.** Order 2, degree 5  _(error: takes the highest power of any derivative)_

**Working**

1. The highest derivative is d²y/dx², so the order is 2. Its power is 3, so the degree is 3.

**Formula:**   
**Trap:** Common wrong answer 'Order 3, degree 2': interchanges order and degree.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-166 · L2 · medium · Order and degree of a differential equation · None

What are the order and degree of the equation d²y/dx² = √(1 + (dy/dx)²)?

- **A.** Order 2, degree 2 ✅
- **B.** Order 2, degree 4  _(error: squares twice)_
- **C.** Order 2, degree 1  _(error: reads the degree before removing the root)_
- **D.** Order 1, degree 2  _(error: takes dy/dx as the highest derivative)_

**Working**

1. Squaring removes the root: (d²y/dx²)² = 1 + (dy/dx)².
2. The highest derivative has order 2 and power 2.

**Formula:**   
**Trap:** Clear roots and fractional powers of the derivatives before reading the degree.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-167 · L3 · hard · Order and degree of a differential equation · None

What are the order and degree of the equation [1 + (dy/dx)²]^(3/2) = 5 d³y/dx³?

- **A.** Order 3, degree 2 ✅
- **B.** Order 1, degree 6  _(error: reads the power of dy/dx after squaring)_
- **C.** Order 3, degree 3  _(error: takes the numerator of 3/2 as the degree)_
- **D.** Order 3, degree 1  _(error: does not clear the fractional power)_

**Working**

1. Squaring both sides gives [1 + (dy/dx)²]³ = 25(d³y/dx³)².
2. The highest derivative is of order 3.
3. Its power is 2, so the degree is 2.

**Formula:**   
**Trap:** Common wrong answer 'Order 3, degree 1': does not clear the fractional power.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-168 · L1 · easy · Formation of a differential equation · None

What is the order of the differential equation of the family y = a sin x + b cos x, where a and b are arbitrary constants?

- **A.** 3  _(error: counts x as well as the two constants)_
- **B.** 1  _(error: counts only one arbitrary constant)_
- **C.** 2 ✅
- **D.** 0  _(error: eliminates no constants)_

**Working**

1. Each independent arbitrary constant needs one differentiation to remove it. There are two, so the order is 2 (the equation is y″ + y = 0).

**Formula:**   
**Trap:** Common wrong answer '1': counts only one arbitrary constant.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-169 · L2 · medium · Formation of a differential equation · None

What is the differential equation of the family of curves y = Ax², where A is an arbitrary constant?

- **A.** dy/dx = 2xy  _(error: multiplies by x instead of dividing)_
- **B.** dy/dx = 2x  _(error: takes A as 1)_
- **C.** dy/dx = y/x  _(error: belongs to the lines y = Ax)_
- **D.** dy/dx = 2y/x ✅

**Working**

1. Differentiating, dy/dx = 2Ax.
2. From the equation, A = y/x².
3. So dy/dx = 2y/x.

**Formula:**   
**Trap:** Common wrong answer 'dy/dx = 2x': takes A as 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-170 · L3 · hard · Formation of a differential equation · None

What is the differential equation of the circles that touch the y-axis at the origin?

- **A.** dy/dx = −x/y  _(error: belongs to circles centred at the origin)_
- **B.** dy/dx = (x² + y²)/(2xy)  _(error: loses the negative sign of x²)_
- **C.** dy/dx = (x² − y²)/(2xy)  _(error: has the opposite sign)_
- **D.** dy/dx = (y² − x²)/(2xy) ✅

**Working**

1. The family is x² + y² = 2hx.
2. Differentiating, x + y dy/dx = h.
3. Replacing h by (x² + y²)/(2x) gives 2xy dy/dx = y² − x².

**Formula:**   
**Trap:** Common wrong answer 'dy/dx = (x² − y²)/(2xy)': has the opposite sign.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-171 · L1 · easy · General and particular solutions · None

How many arbitrary constants are there in the particular solution of a third-order differential equation?

- **A.** 1  _(error: assumes one constant always remains)_
- **B.** 0 ✅
- **C.** 3  _(error: this is the number in the general solution)_
- **D.** 2  _(error: subtracts one from the order)_

**Working**

1. A particular solution is found by giving definite values to all the constants of the general solution. So it has no arbitrary constant.

**Formula:**   
**Trap:** Common wrong answer '3': this is the number in the general solution.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-172 · L2 · medium · General and particular solutions · None

What is the particular solution of dy/dx = 2x for which y = 5 when x = 2?

- **A.** y = x² + 1 ✅
- **B.** y = 2x + 1  _(error: does not integrate)_
- **C.** y = x² + 5  _(error: takes the value of y as the constant)_
- **D.** y = x² − 1  _(error: makes a sign error in the constant)_

**Working**

1. Integrating, y = x² + C.
2. 5 = 4 + C gives C = 1.
3. So y = x² + 1.

**Formula:**   
**Trap:** Common wrong answer 'y = x² + 5': takes the value of y as the constant.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-173 · L3 · hard · General and particular solutions · None

Which is the general solution of d²y/dx² + dy/dx − 2y = 0, where A and B are arbitrary constants?

- **A.** y = A e⁻ˣ + B e⁻²ˣ  _(error: solves y″ + 3y′ + 2y = 0)_
- **B.** y = A eˣ + B e⁻²ˣ ✅
- **C.** y = A eˣ + B e²ˣ  _(error: solves y″ − 3y′ + 2y = 0)_
- **D.** y = A e⁻ˣ + B e²ˣ  _(error: reverses the signs of both roots)_

**Working**

1. Try y = eᵐˣ: m² + m − 2 = 0.
2. (m − 1)(m + 2) = 0 gives m = 1 and m = −2.
3. The general solution is y = A eˣ + B e⁻²ˣ.

**Formula:**   
**Trap:** Common wrong answer 'y = A e⁻ˣ + B e²ˣ': reverses the signs of both roots.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-174 · L1 · easy · First order and first degree differential equations · None

What is the general solution of dy/dx = 3y?

- **A.** y = C e^(x/3)  _(error: inverts the constant 3)_
- **B.** y = 3x + C  _(error: ignores the y on the right-hand side)_
- **C.** y = C e^(3x) ✅
- **D.** y = e^(3x) + C  _(error: adds the constant instead of multiplying)_

**Working**

1. Separating variables, dy/y = 3 dx, so log y = 3x + constant. Hence y = C e^(3x).

**Formula:**   
**Trap:** Common wrong answer 'y = 3x + C': ignores the y on the right-hand side.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-175 · L2 · medium · First order and first degree differential equations · None

What is the integrating factor of dy/dx + (2/x)y = x² for x > 0?

- **A.** x² ✅
- **B.** 1/x²  _(error: uses −2/x in the exponent)_
- **C.** 2 log x  _(error: gives the exponent, not the factor)_
- **D.** x  _(error: leaves out the coefficient 2)_

**Working**

1. The integrating factor is e raised to ∫ (2/x) dx.
2. This is e^(2 log x) = x².

**Formula:** I.F. = e^(∫P dx) for dy/dx + Py = Q  
**Trap:** Common wrong answer '2 log x': gives the exponent, not the factor.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-176 · L2 · medium · First order and first degree differential equations · None

What is the solution of dy/dx = x/y with y = 3 when x = 0?

- **A.** y² − x² = 3  _(error: uses y instead of y² for the constant)_
- **B.** y² + x² = 9  _(error: solves dy/dx = −x/y)_
- **C.** y − x = 3  _(error: cancels the variables before integrating)_
- **D.** y² − x² = 9 ✅

**Working**

1. Separating variables, y dy = x dx.
2. y²/2 = x²/2 + constant, so y² − x² = C.
3. With x = 0 and y = 3, C = 9.

**Formula:**   
**Trap:** Common wrong answer 'y² + x² = 9': solves dy/dx = −x/y.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-177 · L3 · hard · First order and first degree differential equations · None

What is the solution of x dy/dx + y = 3x² for x > 0, given that y = 2 when x = 1?

- **A.** y = x² + 1/x ✅
- **B.** y = 3x² − 1/x  _(error: does not integrate 3x²)_
- **C.** y = x² + 1  _(error: does not divide the constant by x)_
- **D.** y = x³ + 1/x  _(error: does not divide x³ by x)_

**Working**

1. The left-hand side is d(xy)/dx, so d(xy)/dx = 3x².
2. xy = x³ + C, and x = 1, y = 2 give C = 1.
3. So y = x² + 1/x.

**Formula:**   
**Trap:** Common wrong answer 'y = x² + 1': does not divide the constant by x.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-178 · L1 · easy · Growth and decay problems · None

A culture grows at a rate proportional to its size and doubles every 3 hours. By what factor does it grow in 12 hours?

- **A.** 8  _(error: doubles three times)_
- **B.** 4  _(error: counts the doublings without raising 2 to that power)_
- **C.** 16 ✅
- **D.** 24  _(error: multiplies 2 by 12)_

**Working**

1. 12 hours contain 4 doubling periods. The factor is 2⁴ = 16.

**Formula:**   
**Trap:** Common wrong answer '8': doubles three times.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-179 · L2 · medium · Growth and decay problems · None

A radioactive substance has a half-life of 6 years. What fraction of it has decayed after 18 years?

- **A.** 7/8 ✅
- **B.** 1/2  _(error: allows only one half-life)_
- **C.** 1/8  _(error: gives the fraction that remains)_
- **D.** 3/4  _(error: allows only two half-lives)_

**Working**

1. 18 years are 3 half-lives, so 1/2³ = 1/8 remains.
2. The fraction that has decayed is 1 − 1/8 = 7/8.

**Formula:**   
**Trap:** Common wrong answer '1/8': gives the fraction that remains.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-180 · L3 · hard · Growth and decay problems · None

A body cools from 100 °C to 60 °C in 10 minutes in surroundings at 20 °C, at a rate proportional to its excess temperature over them. What is its temperature after 20 minutes?

- **A.** 20 °C  _(error: assumes the same fall of 40 °C in each interval)_
- **B.** 40 °C ✅
- **C.** 36 °C  _(error: halves the temperature by the ratio 0.6 and ignores the surroundings)_
- **D.** 30 °C  _(error: takes the excess after 20 minutes as 10 °C)_

**Working**

1. The excess temperature decays exponentially: it falls from 80 °C to 40 °C in 10 minutes.
2. So it halves every 10 minutes and is 20 °C after 20 minutes.
3. The temperature is 20 + 20 = 40 °C.

**Formula:** T − Tₛ = (T₀ − Tₛ)e⁻ᵏᵗ  
**Trap:** Common wrong answer '20 °C': assumes the same fall of 40 °C in each interval.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-181 · L1 · easy · Vectors in two and three dimensions; magnitude and direction · None

What is the magnitude of the vector 2i − 3j + 6k?

- **A.** 7 ✅
- **B.** 49  _(error: does not take the square root)_
- **C.** √31  _(error: subtracts 9 instead of adding it)_
- **D.** 5  _(error: adds the components)_

**Working**

1. The magnitude is √(4 + 9 + 36) = √49 = 7.

**Formula:** |a| = √(a₁² + a₂² + a₃²)  
**Trap:** Common wrong answer '5': adds the components.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-182 · L2 · medium · Vectors in two and three dimensions; magnitude and direction · None

A vector in the xy-plane has magnitude 8 and makes 150° with the positive x-axis. Which vector is it?

- **A.** −4i + 4√3 j  _(error: interchanges sine and cosine)_
- **B.** −4√3 i + 4j ✅
- **C.** −4√3 i − 4j  _(error: takes sin 150° as negative)_
- **D.** 4√3 i + 4j  _(error: loses the negative sign of cos 150°)_

**Working**

1. x-component = 8 cos 150° = −4√3.
2. y-component = 8 sin 150° = 4.

**Formula:**   
**Trap:** Common wrong answer '4√3 i + 4j': loses the negative sign of cos 150°.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-183 · L3 · hard · Vectors in two and three dimensions; magnitude and direction · None

The position vectors of A, B and C are i + 2j + 3k, 3i + 5j + 9k and 7i + 11j + 21k. What is the ratio AB : BC?

- **A.** 1 : 3  _(error: compares AB with AC)_
- **B.** 1 : 2 ✅
- **C.** 2 : 1  _(error: reverses the ratio)_
- **D.** 2 : 3  _(error: compares BC with AC)_

**Working**

1. AB = 2i + 3j + 6k, so |AB| = 7.
2. BC = 4i + 6j + 12k, so |BC| = 14.
3. The ratio is 1 : 2 (and the points are collinear).

**Formula:**   
**Trap:** Common wrong answer '1 : 3': compares AB with AC.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-184 · L1 · easy · Unit and null vectors · None

Which is the unit vector in the direction of 3i − 4j?

- **A.** (3i + 4j)/5  _(error: points in a different direction)_
- **B.** (3i − 4j)/25  _(error: divides by the square of the magnitude)_
- **C.** 3i − 4j  _(error: has magnitude 5)_
- **D.** (3i − 4j)/5 ✅

**Working**

1. The magnitude is √(9 + 16) = 5. Dividing the vector by 5 gives (3i − 4j)/5.

**Formula:**   
**Trap:** Common wrong answer '(3i − 4j)/25': divides by the square of the magnitude.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-185 · L2 · medium · Unit and null vectors · None

For which positive value of p is (2i + pj − k)/3 a unit vector?

- **A.** √5  _(error: leaves out the k-component)_
- **B.** 3  _(error: gives the magnitude of 2i + pj − k)_
- **C.** 4  _(error: gives p²)_
- **D.** 2 ✅

**Working**

1. The magnitude of 2i + pj − k must be 3.
2. 4 + p² + 1 = 9 gives p² = 4, so p = 2.

**Formula:**   
**Trap:** Common wrong answer '4': gives p².

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-186 · L3 · hard · Unit and null vectors · None

Which vector has magnitude 14 and is opposite in direction to 2i − 3j + 6k?

- **A.** 4i − 6j + 12k  _(error: has the same direction)_
- **B.** −4i + 6j − 12k ✅
- **C.** −2i + 3j − 6k  _(error: has magnitude 7)_
- **D.** −28i + 42j − 84k  _(error: does not divide by the magnitude 7)_

**Working**

1. |2i − 3j + 6k| = 7.
2. The required vector is −14 × (2i − 3j + 6k)/7.
3. This is −4i + 6j − 12k.

**Formula:**   
**Trap:** Common wrong answer '4i − 6j + 12k': has the same direction.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-187 · L1 · easy · Addition of vectors and scalar multiplication · None

If a = 2i + j − k and b = i − 3j + 2k, what is 2a − b?

- **A.** 3i + 5j  _(error: takes −2k − 2k as 0)_
- **B.** i + 4j − 3k  _(error: finds a − b)_
- **C.** 3i − j  _(error: adds b instead of subtracting it)_
- **D.** 3i + 5j − 4k ✅

**Working**

1. 2a = 4i + 2j − 2k. Subtracting b gives 3i + 5j − 4k.

**Formula:**   
**Trap:** Common wrong answer '3i − j': adds b instead of subtracting it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-188 · L2 · medium · Addition of vectors and scalar multiplication · None

In triangle ABC, D is the midpoint of BC. What is AB + AC as a vector?

- **A.** BC  _(error: this is AC − AB)_
- **B.** AD  _(error: leaves out the factor 2)_
- **C.** 2AD ✅
- **D.** 2BC  _(error: doubles the wrong vector)_

**Working**

1. AB = AD + DB and AC = AD + DC.
2. DB + DC = 0 because D is the midpoint of BC.
3. So AB + AC = 2AD.

**Formula:**   
**Trap:** Common wrong answer 'AD': leaves out the factor 2.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-189 · L3 · hard · Addition of vectors and scalar multiplication · None

|a| = 3, |b| = 4 and |a + b| = 5. What is |a − b|?

- **A.** 1  _(error: subtracts the magnitudes)_
- **B.** 5 ✅
- **C.** √7  _(error: finds √(4² − 3²))_
- **D.** 7  _(error: adds the magnitudes)_

**Working**

1. |a + b|² + |a − b|² = 2(|a|² + |b|²).
2. 25 + |a − b|² = 2(9 + 16) = 50.
3. So |a − b| = 5.

**Formula:** |a + b|² + |a − b|² = 2(|a|² + |b|²)  
**Trap:** Common wrong answer '1': subtracts the magnitudes.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-190 · L1 · easy · Scalar (dot) product · None

What is (2i − 3j + k) · (4i + j − 2k)?

- **A.** 3 ✅
- **B.** −3  _(error: reverses the final sign)_
- **C.** 13  _(error: takes every product as positive)_
- **D.** 7  _(error: loses the sign of −2)_

**Working**

1. Multiply matching components and add: 8 − 3 − 2 = 3.

**Formula:**   
**Trap:** Common wrong answer '13': takes every product as positive.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-191 · L2 · medium · Scalar (dot) product · None

For which value of m are the vectors 3i + mj − 2k and 2i − 4j + 5k perpendicular?

- **A.** −5/2  _(error: leaves out the i-components)_
- **B.** −1 ✅
- **C.** −4  _(error: takes all three products as positive)_
- **D.** 1  _(error: makes a sign error in solving for m)_

**Working**

1. The dot product must be zero.
2. 6 − 4m − 10 = 0, so −4m = 4 and m = −1.

**Formula:**   
**Trap:** Common wrong answer '1': makes a sign error in solving for m.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-192 · L2 · medium · Scalar (dot) product · None

What is the angle between the vectors i + j and j + k?

- **A.** 30°  _(error: uses the sine instead of the cosine)_
- **B.** 45°  _(error: divides by the magnitude of only one vector)_
- **C.** 60° ✅
- **D.** 90°  _(error: assumes the vectors are perpendicular)_

**Working**

1. The dot product is 1 and each magnitude is √2.
2. cos θ = 1/2, so θ = 60°.

**Formula:** cos θ = a · b/(|a||b|)  
**Trap:** Common wrong answer '45°': divides by the magnitude of only one vector.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-193 · L3 · hard · Scalar (dot) product · None

a, b and c are unit vectors with a + b + c = 0. What is a · b + b · c + c · a?

- **A.** −3  _(error: does not divide by 2)_
- **B.** −3/2 ✅
- **C.** 3/2  _(error: loses the negative sign)_
- **D.** 0  _(error: assumes the vectors are perpendicular)_

**Working**

1. Squaring a + b + c = 0 gives 3 + 2(a · b + b · c + c · a) = 0.
2. So the sum is −3/2.

**Formula:**   
**Trap:** Common wrong answer '3/2': loses the negative sign.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-194 · L1 · easy · Vector (cross) product · None

What is (i × j) + (k × j)?

- **A.** k − i ✅
- **B.** i − k  _(error: reverses both signs)_
- **C.** k + i  _(error: takes k × j as i)_
- **D.** 0  _(error: assumes the two products cancel)_

**Working**

1. i × j = k. Since j × k = i, reversing the order gives k × j = −i.

**Formula:**   
**Trap:** Common wrong answer 'k + i': takes k × j as i.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-195 · L2 · medium · Vector (cross) product · None

What is the area of the parallelogram whose adjacent sides are the vectors 3i + j and i + 2j?

- **A.** 7  _(error: adds the products 6 and 1)_
- **B.** 5√2  _(error: multiplies the magnitudes √10 and √5)_
- **C.** 5/2  _(error: gives the area of the triangle)_
- **D.** 5 ✅

**Working**

1. (3i + j) × (i + 2j) = (6 − 1)k = 5k.
2. The area is the magnitude, 5 square units.

**Formula:** Area = |a × b|  
**Trap:** Common wrong answer '5/2': gives the area of the triangle.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-196 · L2 · medium · Vector (cross) product · None

What is a × b if a = i + 2j + 3k and b = 2i − j + k?

- **A.** 5i − 5j − 5k  _(error: forgets the sign of the j-component in the expansion)_
- **B.** 2i − 2j + 3k  _(error: multiplies matching components)_
- **C.** −5i − 5j + 5k  _(error: this is b × a)_
- **D.** 5i + 5j − 5k ✅

**Working**

1. i-component: 2 × 1 − 3 × (−1) = 5.
2. j-component: 3 × 2 − 1 × 1 = 5.
3. k-component: 1 × (−1) − 2 × 2 = −5.

**Formula:**   
**Trap:** Common wrong answer '5i − 5j − 5k': forgets the sign of the j-component in the expansion.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-197 · L3 · hard · Vector (cross) product · None

|a| = 5, |b| = 4 and |a × b| = 12. If the angle between a and b is obtuse, what is a · b?

- **A.** −8  _(error: subtracts 12 from 20 and changes the sign)_
- **B.** −16 ✅
- **C.** 16  _(error: takes the angle as acute)_
- **D.** −12  _(error: assumes the dot and cross products have equal size)_

**Working**

1. |a × b|² + (a · b)² = |a|²|b|² = 400.
2. (a · b)² = 400 − 144 = 256.
3. The angle is obtuse, so a · b = −16.

**Formula:** |a × b|² + (a · b)² = |a|²|b|²  
**Trap:** Common wrong answer '16': takes the angle as acute.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-198 · L1 · easy · Applications: work done and moment of a force · None

A force of 3i + 2j − k newtons moves a particle through a displacement of 4i − j + 5k metres. What is the work done?

- **A.** 5 J ✅
- **B.** 15 J  _(error: loses the negative sign of −5)_
- **C.** 19 J  _(error: takes every product as positive)_
- **D.** 9 J  _(error: loses the negative sign of −2)_

**Working**

1. Work = F · d = 12 − 2 − 5 = 5 J.

**Formula:** W = F · d  
**Trap:** Common wrong answer '19 J': takes every product as positive.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-199 · L2 · medium · Applications: work done and moment of a force · None

A constant force F = 2i − j + 3k N moves a particle from (1, 0, 2) to (4, 3, 5), distances being in metres. What is the work done?

- **A.** 12 J ✅
- **B.** 20 J  _(error: takes the dot product with the final position vector)_
- **C.** 8 J  _(error: takes the dot product with the initial position vector)_
- **D.** 18 J  _(error: loses the negative sign of the j-product)_

**Working**

1. Displacement = 3i + 3j + 3k.
2. Work = 6 − 3 + 9 = 12 J.

**Formula:**   
**Trap:** Common wrong answer '20 J': takes the dot product with the final position vector.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-200 · L3 · hard · Applications: work done and moment of a force · None

A force 2i + 3k N acts at the point with position vector i + 2j − k (in metres). What is the magnitude of its moment about the origin?

- **A.** √77 N m ✅
- **B.** 2√13 N m  _(error: leaves out the j-component of the moment)_
- **C.** √13 N m  _(error: gives the magnitude of the force)_
- **D.** √78 N m  _(error: multiplies the two magnitudes)_

**Working**

1. Moment = r × F = (i + 2j − k) × (2i + 3k).
2. This equals 6i − 5j − 4k.
3. Its magnitude is √(36 + 25 + 16) = √77 N m.

**Formula:** M = r × F  
**Trap:** Common wrong answer '2√13 N m': leaves out the j-component of the moment.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-201 · L1 · easy · Classification of data and frequency distribution · None

What is the class mark of the class interval 35–45?

- **A.** 10  _(error: gives the class width)_
- **B.** 40 ✅
- **C.** 45  _(error: gives the upper limit)_
- **D.** 80  _(error: does not halve the sum of the limits)_

**Working**

1. The class mark is the average of the limits: (35 + 45)/2 = 40.

**Formula:**   
**Trap:** Common wrong answer '10': gives the class width.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-202 · L2 · medium · Classification of data and frequency distribution · None

The classes 0–10, 10–20, 20–30, 30–40 and 40–50 have frequencies 5, 9, 16, 12 and 8. What is the cumulative frequency of the class 20–30?

- **A.** 16  _(error: gives the frequency of the class itself)_
- **B.** 42  _(error: includes the next class)_
- **C.** 14  _(error: stops at the class before)_
- **D.** 30 ✅

**Working**

1. The less-than cumulative frequency adds all frequencies up to and including the class. So it is 5 + 9 + 16 = 30.

**Formula:**   
**Trap:** Common wrong answer '16': gives the frequency of the class itself.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-203 · L3 · hard · Classification of data and frequency distribution · None

The class marks of a distribution with equal class widths are 12, 19, 26, 33 and 40. What is the class whose mark is 26?

- **A.** 23–29  _(error: takes the half-width as 3)_
- **B.** 19–33  _(error: uses the neighbouring marks as limits)_
- **C.** 22.5–29.5 ✅
- **D.** 26–33  _(error: takes the mark as the lower limit)_

**Working**

1. The class width is the gap between marks, 19 − 12 = 7.
2. The limits are 26 − 3.5 and 26 + 3.5.
3. The class is 22.5–29.5.

**Formula:**   
**Trap:** Common wrong answer '19–33': uses the neighbouring marks as limits.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-204 · L1 · easy · Histogram, pie chart and frequency polygon · None

In a pie chart, what is the central angle of a sector that represents 35% of the data?

- **A.** 144°  _(error: takes 40% of 360°)_
- **B.** 63°  _(error: takes 35% of 180°)_
- **C.** 126° ✅
- **D.** 35°  _(error: treats the percentage as degrees)_

**Working**

1. The whole circle is 360°. So the angle is 35% of 360° = 126°.

**Formula:**   
**Trap:** Common wrong answer '35°': treats the percentage as degrees.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-205 · L2 · medium · Histogram, pie chart and frequency polygon · None

In a histogram with unequal classes, the class 10–30 has frequency 24 and the class 30–40 has frequency 15. What is the ratio of the heights of their rectangles?

- **A.** 5 : 4  _(error: reverses the ratio)_
- **B.** 4 : 5 ✅
- **C.** 8 : 5  _(error: compares the frequencies directly)_
- **D.** 16 : 5  _(error: multiplies the first frequency by the ratio of widths)_

**Working**

1. Height is frequency divided by class width.
2. The heights are 24/20 = 1.2 and 15/10 = 1.5.
3. The ratio is 1.2 : 1.5 = 4 : 5.

**Formula:**   
**Trap:** Common wrong answer '8 : 5': compares the frequencies directly.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-206 · L2 · medium · Histogram, pie chart and frequency polygon · None

A frequency polygon is drawn for classes of width 10 with class marks 15, 25, 35 and 45. At which two points on the x-axis is the polygon closed?

- **A.** 10 and 50  _(error: uses the class boundaries)_
- **B.** 0 and 60  _(error: goes half a class too far on each side)_
- **C.** 5 and 55 ✅
- **D.** 15 and 45  _(error: uses the first and last class marks)_

**Working**

1. The polygon is closed at the marks of imagined empty classes on each side.
2. These marks are 15 − 10 = 5 and 45 + 10 = 55.

**Formula:**   
**Trap:** Common wrong answer '10 and 50': uses the class boundaries.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-207 · L1 · easy · Measures of central tendency · None

What is the median of 12, 7, 19, 4, 15, 9 and 21?

- **A.** 15  _(error: takes the fifth number in order)_
- **B.** 12 ✅
- **C.** 4  _(error: takes the middle number without arranging the data)_
- **D.** 9  _(error: takes the third number in order)_

**Working**

1. In order the data are 4, 7, 9, 12, 15, 19, 21. The fourth of the seven values is 12.

**Formula:**   
**Trap:** Common wrong answer '4': takes the middle number without arranging the data.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-208 · L2 · medium · Measures of central tendency · None

The mean of 20 observations is 15. One observation, 36, was wrongly recorded as 16. What is the correct mean?

- **A.** 35  _(error: adds 20 to the mean)_
- **B.** 16 ✅
- **C.** 15.8  _(error: divides only 16 by 20)_
- **D.** 14  _(error: subtracts the correction)_

**Working**

1. Recorded total = 20 × 15 = 300.
2. Correct total = 300 − 16 + 36 = 320.
3. Correct mean = 320/20 = 16.

**Formula:**   
**Trap:** Common wrong answer '14': subtracts the correction.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-209 · L3 · hard · Measures of central tendency · None

The classes 0–10, 10–20, 20–30 and 30–40 have frequencies 6, 14, 20 and 10. What is the median?

- **A.** 25  _(error: takes the class mark of the median class)_
- **B.** 20  _(error: takes the lower limit of the median class)_
- **C.** 22.5 ✅
- **D.** 27.5  _(error: measures back from the upper limit of the class)_

**Working**

1. N = 50, so N/2 = 25, which lies in the class 20–30 (cumulative frequency before it is 20).
2. Median = 20 + [(25 − 20)/20] × 10.
3. This is 22.5.

**Formula:** Median = l + [(N/2 − cf)/f] × h  
**Trap:** Common wrong answer '25': takes the class mark of the median class.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-210 · L1 · easy · Variance and standard deviation · None

What is the variance of 2, 4, 6, 8 and 10?

- **A.** 40  _(error: does not divide by the number of values)_
- **B.** 8 ✅
- **C.** 10  _(error: divides by 4 instead of 5)_
- **D.** 2√2  _(error: gives the standard deviation)_

**Working**

1. The mean is 6 and the squared deviations are 16, 4, 0, 4 and 16. Their average is 40/5 = 8.

**Formula:**   
**Trap:** Common wrong answer '2√2': gives the standard deviation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-211 · L2 · medium · Variance and standard deviation · None

The standard deviation of a set of data is 4. Each value is multiplied by 3 and then increased by 5. What is the new standard deviation?

- **A.** 17  _(error: also adds 5)_
- **B.** 4  _(error: assumes no change)_
- **C.** 12 ✅
- **D.** 36  _(error: multiplies by the square of 3)_

**Working**

1. Adding a constant does not change the spread.
2. Multiplying by 3 multiplies the standard deviation by 3.
3. The new value is 3 × 4 = 12.

**Formula:** SD(ax + b) = |a| SD(x)  
**Trap:** Common wrong answer '17': also adds 5.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-212 · L3 · hard · Variance and standard deviation · None

For 10 observations, Σx = 60 and Σx² = 500. What is the coefficient of variation?

- **A.** 14.0%  _(error: gives the variance itself)_
- **B.** 62.4% ✅
- **C.** 160.4%  _(error: divides the mean by the standard deviation)_
- **D.** 37.4%  _(error: divides by 10 instead of the mean 6)_

**Working**

1. Mean = 6 and variance = 50 − 36 = 14.
2. Standard deviation = √14 ≈ 3.742.
3. Coefficient of variation = (3.742/6) × 100 ≈ 62.4%.

**Formula:** CV = (σ/mean) × 100  
**Trap:** Common wrong answer '14.0%': gives the variance itself.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-213 · L2 · medium · Correlation and regression · None

The regression coefficient of y on x is 0.8 and that of x on y is 0.45. What is the correlation coefficient?

- **A.** −0.6  _(error: takes the wrong sign for the root)_
- **B.** 0.36  _(error: does not take the square root)_
- **C.** 0.6 ✅
- **D.** 0.625  _(error: takes the average of the two coefficients)_

**Working**

1. r² = 0.8 × 0.45 = 0.36.
2. Both coefficients are positive, so r is positive.
3. r = 0.6.

**Formula:** r² = b_yx × b_xy  
**Trap:** Common wrong answer '0.36': does not take the square root.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-214 · L2 · medium · Correlation and regression · None

For two variables, the covariance is 18 and the standard deviations are 5 and 6. What is the correlation coefficient?

- **A.** 0.3  _(error: divides by twice the product)_
- **B.** 1.64  _(error: divides by the sum of the standard deviations)_
- **C.** 0.02  _(error: divides by the product of the variances)_
- **D.** 0.6 ✅

**Working**

1. r = covariance/(σₓσᵧ) = 18/(5 × 6) = 0.6.

**Formula:** r = Cov(x, y)/(σₓσᵧ)  
**Trap:** Common wrong answer '0.3': divides by twice the product.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-215 · L3 · hard · Correlation and regression · None

The two lines of regression are 4x − 5y + 33 = 0 and 20x − 9y − 107 = 0. What are the means of x and y?

- **A.** Mean of x = 13, mean of y = 17 ✅
- **B.** Mean of x = 3, mean of y = 9  _(error: satisfies the first line only)_
- **C.** Mean of x = 33, mean of y = 107  _(error: reads off the constant terms)_
- **D.** Mean of x = 17, mean of y = 13  _(error: interchanges the two means)_

**Working**

1. Both regression lines pass through the point of means.
2. Multiplying the first by 5: 20x − 25y = −165; subtracting it from 20x − 9y = 107 gives 16y = 272.
3. So y = 17 and x = (5 × 17 − 33)/4 = 13.

**Formula:**   
**Trap:** Common wrong answer 'Mean of x = 17, mean of y = 13': interchanges the two means.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-216 · L1 · easy · Sample space and events · None

A coin is tossed three times. How many outcomes are in the sample space?

- **A.** 9  _(error: finds 3² instead of 2³)_
- **B.** 8 ✅
- **C.** 4  _(error: counts only the number of heads)_
- **D.** 6  _(error: multiplies 2 by 3)_

**Working**

1. Each toss has 2 results, so there are 2 × 2 × 2 = 8 outcomes.

**Formula:**   
**Trap:** Common wrong answer '6': multiplies 2 by 3.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-217 · L2 · medium · Sample space and events · None

Two dice are thrown. Which pair of events is mutually exclusive?

- **A.** The sum is 7 and the sum is 8 ✅
- **B.** The first die shows 3 and the sum is 7  _(error: both happen for (3, 4))_
- **C.** The first die shows 6 and the sum exceeds 9  _(error: both happen for (6, 4))_
- **D.** The sum is even and both dice show the same number  _(error: both happen for (1, 1))_

**Working**

1. Mutually exclusive events have no common outcome. One throw cannot give a sum of 7 and a sum of 8 together.

**Formula:**   
**Trap:** Common wrong answer 'The first die shows 3 and the sum is 7': both happen for (3, 4).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-218 · L3 · hard · Sample space and events · None

A die is thrown twice. How many outcomes are favourable to the event 'the product of the two numbers is a multiple of 6'?

- **A.** 16  _(error: counts (6, 6) twice)_
- **B.** 15 ✅
- **C.** 11  _(error: counts only the outcomes that include a 6)_
- **D.** 6  _(error: takes one-sixth of the 36 outcomes)_

**Working**

1. Outcomes that include a 6: 6 + 6 − 1 = 11.
2. Without a 6, one number must be 3 and the other 2 or 4: (3, 2), (2, 3), (3, 4), (4, 3).
3. Total = 11 + 4 = 15.

**Formula:**   
**Trap:** Common wrong answer '16': counts (6, 6) twice.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-219 · L1 · easy · Classical and statistical definitions of probability · None

One card is drawn at random from a pack of 52. What is the probability that it is a king or a heart?

- **A.** 4/13 ✅
- **B.** 17/52  _(error: counts the king of hearts twice)_
- **C.** 1/52  _(error: finds the probability of the king of hearts)_
- **D.** 15/52  _(error: removes the king of hearts twice)_

**Working**

1. There are 4 kings and 13 hearts, and the king of hearts is in both groups. The probability is 16/52 = 4/13.

**Formula:**   
**Trap:** Common wrong answer '17/52': counts the king of hearts twice.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-220 · L2 · medium · Classical and statistical definitions of probability · None

Two balls are drawn together at random from a bag with 5 red and 4 blue balls. What is the probability that they have different colours?

- **A.** 5/18  _(error: counts only one of the two orders)_
- **B.** 20/81  _(error: treats the draws as made with replacement in one order)_
- **C.** 5/9 ✅
- **D.** 4/9  _(error: gives the probability of the same colour)_

**Working**

1. Total selections: ⁹C₂ = 36.
2. Favourable: 5 × 4 = 20.
3. Probability = 20/36 = 5/9.

**Formula:**   
**Trap:** Common wrong answer '20/81': treats the draws as made with replacement in one order.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-221 · L3 · hard · Classical and statistical definitions of probability · None

The letters of the word SCHOOL are arranged at random in a row. What is the probability that the two O's are together?

- **A.** 1/3 ✅
- **B.** 1/5  _(error: divides 1 by the number of adjacent places)_
- **C.** 2/3  _(error: gives the probability that they are apart)_
- **D.** 1/6  _(error: orders the two O's when counting all pairs of places but not adjacent ones)_

**Working**

1. Places for the two O's: ⁶C₂ = 15 equally likely pairs.
2. Adjacent pairs of places: 5.
3. Probability = 5/15 = 1/3.

**Formula:**   
**Trap:** Common wrong answer '1/6': orders the two O's when counting all pairs of places but not adjacent ones.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-222 · L1 · easy · Conditional probability and Bayes' theorem · None

If P(A) = 0.5, P(B) = 0.4 and P(A ∩ B) = 0.2, what is P(A | B)?

- **A.** 0.08  _(error: multiplies P(A ∩ B) by P(B))_
- **B.** 0.4  _(error: finds P(B | A))_
- **C.** 0.2  _(error: gives P(A ∩ B))_
- **D.** 0.5 ✅

**Working**

1. P(A | B) = P(A ∩ B)/P(B) = 0.2/0.4 = 0.5.

**Formula:** P(A | B) = P(A ∩ B)/P(B)  
**Trap:** Common wrong answer '0.4': finds P(B | A).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-223 · L2 · medium · Conditional probability and Bayes' theorem · None

Two dice are thrown and the sum is found to be 8. What is the probability that at least one die shows 3?

- **A.** 1/5  _(error: counts only one of (3, 5) and (5, 3))_
- **B.** 1/18  _(error: divides by all 36 outcomes)_
- **C.** 2/5 ✅
- **D.** 11/36  _(error: ignores the given sum)_

**Working**

1. Sum 8: (2, 6), (3, 5), (4, 4), (5, 3), (6, 2), which is 5 outcomes.
2. Two of these contain a 3.
3. The probability is 2/5.

**Formula:**   
**Trap:** Common wrong answer '1/18': divides by all 36 outcomes.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-224 · L3 · hard · Conditional probability and Bayes' theorem · None

Machine X makes 60% of the items in a factory and machine Y makes 40%. Of their items, 2% and 5% respectively are defective. An item chosen at random is defective. What is the probability that Y made it?

- **A.** 5/7  _(error: ignores the shares of production)_
- **B.** 5/8 ✅
- **C.** 3/8  _(error: gives the probability for X)_
- **D.** 2/5  _(error: ignores the information that the item is defective)_

**Working**

1. P(X and defective) = 0.6 × 0.02 = 0.012.
2. P(Y and defective) = 0.4 × 0.05 = 0.020.
3. P(Y | defective) = 0.020/0.032 = 5/8.

**Formula:** Bayes: P(Eᵢ | A) = P(Eᵢ)P(A | Eᵢ)/ΣP(Eⱼ)P(A | Eⱼ)  
**Trap:** Common wrong answer '3/8': gives the probability for X.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-225 · L1 · easy · Random variable · None

A random variable takes the values 1, 2, 3 and 4 with probabilities k, 2k, 3k and 4k. What is k?

- **A.** 0.25  _(error: assumes equal probabilities)_
- **B.** 10  _(error: inverts the value)_
- **C.** 0.4  _(error: gives the probability of 4)_
- **D.** 0.1 ✅

**Working**

1. The probabilities must add up to 1. So 10k = 1 and k = 0.1.

**Formula:**   
**Trap:** Common wrong answer '0.25': assumes equal probabilities.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-226 · L2 · medium · Random variable · None

Two fair coins are tossed. A player gains ₹10 for two heads, gains ₹2 for exactly one head and loses ₹8 for no head. What is the player's expected gain?

- **A.** ₹4  _(error: adds the three amounts)_
- **B.** ₹1.33  _(error: treats the three results as equally likely)_
- **C.** ₹5.50  _(error: takes the loss as a gain)_
- **D.** ₹1.50 ✅

**Working**

1. Probabilities: 1/4, 1/2 and 1/4.
2. Expected gain = 10/4 + 2/2 − 8/4 = 2.5 + 1 − 2 = ₹1.50.

**Formula:**   
**Trap:** Common wrong answer '₹4': adds the three amounts.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-227 · L3 · hard · Random variable · None

X is the number shown by a fair die. What is the variance of X?

- **A.** 35/2  _(error: does not divide the sum of squared deviations by 6)_
- **B.** 7/2  _(error: gives the mean)_
- **C.** 91/6  _(error: gives E(X²))_
- **D.** 35/12 ✅

**Working**

1. E(X) = 21/6 = 7/2.
2. E(X²) = 91/6.
3. Variance = 91/6 − 49/4 = 35/12.

**Formula:** Var(X) = E(X²) − [E(X)]²  
**Trap:** Common wrong answer '91/6': gives E(X²).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-228 · L1 · easy · Binomial distribution · None

A binomial distribution has n = 20 and p = 0.3. What is its mean?

- **A.** 6 ✅
- **B.** 14  _(error: uses q = 0.7)_
- **C.** 20.3  _(error: adds n and p)_
- **D.** 4.2  _(error: gives the variance)_

**Working**

1. The mean of a binomial distribution is np = 20 × 0.3 = 6.

**Formula:** Mean = np, variance = npq  
**Trap:** Common wrong answer '4.2': gives the variance.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-229 · L2 · medium · Binomial distribution · None

A fair coin is tossed 5 times. What is the probability of exactly 3 heads?

- **A.** 1/2  _(error: gives the probability of at least 3 heads)_
- **B.** 1/32  _(error: leaves out the factor ⁵C₃)_
- **C.** 3/5  _(error: divides 3 by 5)_
- **D.** 5/16 ✅

**Working**

1. P(X = 3) = ⁵C₃ (1/2)⁵.
2. This is 10/32 = 5/16.

**Formula:** P(X = r) = ⁿCᵣ pʳ qⁿ⁻ʳ  
**Trap:** Common wrong answer '3/5': divides 3 by 5.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## MSS-230 · L3 · hard · Binomial distribution · None

The mean and variance of a binomial distribution are 6 and 4. What is the number of trials?

- **A.** 9  _(error: divides 6 by q = 2/3)_
- **B.** 24  _(error: multiplies the mean by the variance)_
- **C.** 10  _(error: adds the mean and the variance)_
- **D.** 18 ✅

**Working**

1. npq/np = q = 4/6 = 2/3, so p = 1/3.
2. np = 6 gives n = 6 × 3 = 18.

**Formula:**   
**Trap:** Common wrong answer '24': multiplies the mean by the variance.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:
