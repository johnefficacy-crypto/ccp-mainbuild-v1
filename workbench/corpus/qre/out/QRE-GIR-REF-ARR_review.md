# QRE-GIR-REF-ARR — general-intelligence-reasoning — SME review sheet (240 Q)

Levels {'L1': 48, 'L2': 96, 'L3': 72, 'L4': 24} · key positions {'A': 60, 'C': 60, 'D': 60, 'B': 60} · microtopics covered 6/6
Status `ai_drafted` / `draft`. ⚠ = verify_fact (statute / rate / threshold — check against current official text).


---

## QRGARR-001 · L1 · easy · Linear row — single row, one direction · foundation

Five persons – D, G, J, L and N – sit in a straight row, all facing north.

- N sits second to the left of D.
- J does not sit adjacent to N.
- Only two persons sit between L and N.

Who sits third from the left end?

- **A.** D ✅
- **B.** G  _(error: off by one position)_
- **C.** J  _(error: not at that position)_
- **D.** L  _(error: off by one position)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'N sits second to the left of D.' and 'Only two persons sit between L and N.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – N; 2nd from the left end – G; 3rd from the left end – D; 4th from the left end – L; 5th from the left end – J.
4. 3rd from the left end is occupied by D.

**Formula:** Unique arrangement by case elimination  
**Trap:** Check which end the count starts from.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-002 · L1 · easy · Linear row — single row, one direction · foundation

Five persons – D, G, J, L and N – sit in a straight row, all facing north.

- N sits second to the left of D.
- J does not sit adjacent to N.
- Only two persons sit between L and N.

Who sits immediately to the left of G?

- **A.** L  _(error: not at the required position)_
- **B.** J  _(error: not at the required position)_
- **C.** N ✅
- **D.** D  _(error: direction reversed (to the right of instead of to the left of))_

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'N sits second to the left of D.' and 'Only two persons sit between L and N.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – N; 2nd from the left end – G; 3rd from the left end – D; 4th from the left end – L; 5th from the left end – J.
4. G is at 2nd from the left end; the person asked for is at 1st from the left end, i.e. N.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-003 · L1 · easy · Linear row — single row, one direction · foundation

Five persons – D, G, J, L and N – sit in a straight row, all facing north.

- N sits second to the left of D.
- J does not sit adjacent to N.
- Only two persons sit between L and N.

What is the position of D from the left end of the row?

- **A.** 5th from the left end  _(error: off by two positions)_
- **B.** 4th from the left end  _(error: off by one position)_
- **C.** 2nd from the left end  _(error: off by one position)_
- **D.** 3rd from the left end ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'N sits second to the left of D.' and 'Only two persons sit between L and N.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – N; 2nd from the left end – G; 3rd from the left end – D; 4th from the left end – L; 5th from the left end – J.
4. D is at 3rd from the left end.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the position from the correct end.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-004 · L1 · easy · Linear row — single row, one direction · foundation

Five persons – D, G, J, L and N – sit in a straight row, all facing north.

- N sits second to the left of D.
- J does not sit adjacent to N.
- Only two persons sit between L and N.

Which one of these statements is correct?

- **A.** L sits third to the left of G.  _(error: false in the solved arrangement)_
- **B.** D sits second to the right of L.  _(error: false in the solved arrangement)_
- **C.** L sits fourth to the right of D.  _(error: false in the solved arrangement)_
- **D.** G sits third to the left of J. ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'N sits second to the left of D.' and 'Only two persons sit between L and N.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – N; 2nd from the left end – G; 3rd from the left end – D; 4th from the left end – L; 5th from the left end – J.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-005 · L1 · easy · Linear row — single row, one direction · foundation

Five persons – A, B, E, H and K – sit in a straight row, all facing north.

- A sits first from the left end.
- Only three persons sit between A and H.
- B sits immediately to the left of E.
- Only one person sits between B and H.

Who sits third to the right of A?

- **A.** K  _(error: not at the required position)_
- **B.** B  _(error: counted one place short)_
- **C.** E ✅
- **D.** H  _(error: counted one place too far)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only three persons sit between A and H.' and 'A sits first from the left end.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – A; 2nd from the left end – K; 3rd from the left end – B; 4th from the left end – E; 5th from the left end – H.
4. A is at 1st from the left end; the person asked for is at 4th from the left end, i.e. E.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-006 · L1 · easy · Linear row — single row, one direction · foundation

Five persons – A, B, E, H and K – sit in a straight row, all facing north.

- A sits first from the left end.
- Only three persons sit between A and H.
- B sits immediately to the left of E.
- Only one person sits between B and H.

What is the position of B from the left end of the row?

- **A.** 5th from the left end  _(error: off by two positions)_
- **B.** 2nd from the left end  _(error: off by one position)_
- **C.** 4th from the left end  _(error: off by one position)_
- **D.** 3rd from the left end ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only three persons sit between A and H.' and 'A sits first from the left end.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – A; 2nd from the left end – K; 3rd from the left end – B; 4th from the left end – E; 5th from the left end – H.
4. B is at 3rd from the left end.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the position from the correct end.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-007 · L1 · easy · Linear row — single row, one direction · foundation

Five persons – A, B, E, H and K – sit in a straight row, all facing north.

- A sits first from the left end.
- Only three persons sit between A and H.
- B sits immediately to the left of E.
- Only one person sits between B and H.

Who sits third from the left end?

- **A.** E  _(error: off by one position)_
- **B.** B ✅
- **C.** K  _(error: off by one position)_
- **D.** A  _(error: not at that position)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only three persons sit between A and H.' and 'A sits first from the left end.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – A; 2nd from the left end – K; 3rd from the left end – B; 4th from the left end – E; 5th from the left end – H.
4. 3rd from the left end is occupied by B.

**Formula:** Unique arrangement by case elimination  
**Trap:** Check which end the count starts from.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-008 · L1 · easy · Linear row — single row, one direction · foundation

Five persons – A, B, E, H and K – sit in a straight row, all facing north.

- A sits first from the left end.
- Only three persons sit between A and H.
- B sits immediately to the left of E.
- Only one person sits between B and H.

Which one of these statements is correct?

- **A.** Only three persons sit between A and E, and A is to the right of E.  _(error: false in the solved arrangement)_
- **B.** Only two persons sit between A and H, and A is to the right of H.  _(error: false in the solved arrangement)_
- **C.** Only one person sits between B and H, and B is to the right of H.  _(error: false in the solved arrangement)_
- **D.** Only two persons sit between H and K, and H is to the right of K. ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only three persons sit between A and H.' and 'A sits first from the left end.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – A; 2nd from the left end – K; 3rd from the left end – B; 4th from the left end – E; 5th from the left end – H.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-009 · L2 · medium · Linear row — single row, one direction · foundation

Six persons – B, C, F, H, M and P – sit in a straight row, all facing north.

- As many persons sit to the right of P as to the left of H.
- M sits second to the right of C.
- Only one person sits between F and P, and F is to the right of P.
- M sits immediately to the right of F.

How many persons sit between H and P?

- **A.** Six  _(error: counted both named persons)_
- **B.** Four ✅
- **C.** Three  _(error: counted one short)_
- **D.** Five  _(error: counted one of the two named persons)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'M sits second to the right of C.' and 'Only one person sits between F and P, and F is to the right of P.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – P; 2nd from the left end – C; 3rd from the left end – F; 4th from the left end – M; 5th from the left end – B; 6th from the left end – H.
4. H is at 6th from the left end and P at 1st from the left end; 4 position(s) lie strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-010 · L2 · medium · Linear row — single row, one direction · foundation

Six persons – B, C, F, H, M and P – sit in a straight row, all facing north.

- As many persons sit to the right of P as to the left of H.
- M sits second to the right of C.
- Only one person sits between F and P, and F is to the right of P.
- M sits immediately to the right of F.

Who sits third to the left of B?

- **A.** F  _(error: counted one place short)_
- **B.** H  _(error: not at the required position)_
- **C.** C ✅
- **D.** P  _(error: counted one place too far)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'M sits second to the right of C.' and 'Only one person sits between F and P, and F is to the right of P.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – P; 2nd from the left end – C; 3rd from the left end – F; 4th from the left end – M; 5th from the left end – B; 6th from the left end – H.
4. B is at 5th from the left end; the person asked for is at 2nd from the left end, i.e. C.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-011 · L2 · medium · Linear row — single row, one direction · foundation

Six persons – B, C, F, H, M and P – sit in a straight row, all facing north.

- As many persons sit to the right of P as to the left of H.
- M sits second to the right of C.
- Only one person sits between F and P, and F is to the right of P.
- M sits immediately to the right of F.

Which one of these statements is correct?

- **A.** Only three persons sit between C and F.  _(error: false in the solved arrangement)_
- **B.** Only four persons sit between F and P.  _(error: false in the solved arrangement)_
- **C.** F sits immediately to the right of C. ✅
- **D.** B sits immediately to the right of F.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'M sits second to the right of C.' and 'Only one person sits between F and P, and F is to the right of P.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – P; 2nd from the left end – C; 3rd from the left end – F; 4th from the left end – M; 5th from the left end – B; 6th from the left end – H.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-012 · L2 · medium · Linear row — single row, one direction · foundation

Six persons – B, C, F, H, M and P – sit in a straight row, all facing north.

- As many persons sit to the right of P as to the left of H.
- M sits second to the right of C.
- Only one person sits between F and P, and F is to the right of P.
- M sits immediately to the right of F.

What is the position of B from the left end of the row?

- **A.** 2nd from the left end  _(error: counted from the opposite end)_
- **B.** 6th from the left end  _(error: off by one position)_
- **C.** 5th from the left end ✅
- **D.** 4th from the left end  _(error: off by one position)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'M sits second to the right of C.' and 'Only one person sits between F and P, and F is to the right of P.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – P; 2nd from the left end – C; 3rd from the left end – F; 4th from the left end – M; 5th from the left end – B; 6th from the left end – H.
4. B is at 5th from the left end.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the position from the correct end.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-013 · L2 · medium · Linear row — single row, one direction · foundation

Six persons – E, G, K, N, S and U – sit in a straight row, all facing north.

- U sits immediately to the right of S.
- Only one person sits between N and K, and N is to the right of K.
- Only three persons sit between E and U.
- Only one person sits between G and U, and G is to the right of U.

What is the position of S from the left end of the row?

- **A.** 1st from the left end ✅
- **B.** 6th from the left end  _(error: counted from the opposite end)_
- **C.** 3rd from the left end  _(error: off by two positions)_
- **D.** 2nd from the left end  _(error: off by one position)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only one person sits between G and U, and G is to the right of U.' and 'Only one person sits between N and K, and N is to the right of K.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – S; 2nd from the left end – U; 3rd from the left end – K; 4th from the left end – G; 5th from the left end – N; 6th from the left end – E.
4. S is at 1st from the left end.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the position from the correct end.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-014 · L2 · medium · Linear row — single row, one direction · foundation

Six persons – E, G, K, N, S and U – sit in a straight row, all facing north.

- U sits immediately to the right of S.
- Only one person sits between N and K, and N is to the right of K.
- Only three persons sit between E and U.
- Only one person sits between G and U, and G is to the right of U.

Who sits immediately to the right of S?

- **A.** G  _(error: not at the required position)_
- **B.** U ✅
- **C.** K  _(error: counted one place too far)_
- **D.** E  _(error: not at the required position)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only one person sits between G and U, and G is to the right of U.' and 'Only one person sits between N and K, and N is to the right of K.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – S; 2nd from the left end – U; 3rd from the left end – K; 4th from the left end – G; 5th from the left end – N; 6th from the left end – E.
4. S is at 1st from the left end; the person asked for is at 2nd from the left end, i.e. U.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-015 · L2 · medium · Linear row — single row, one direction · foundation

Six persons – E, G, K, N, S and U – sit in a straight row, all facing north.

- U sits immediately to the right of S.
- Only one person sits between N and K, and N is to the right of K.
- Only three persons sit between E and U.
- Only one person sits between G and U, and G is to the right of U.

How many persons sit between E and S?

- **A.** Five  _(error: counted one of the two named persons)_
- **B.** Three  _(error: counted one short)_
- **C.** Six  _(error: counted both named persons)_
- **D.** Four ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only one person sits between G and U, and G is to the right of U.' and 'Only one person sits between N and K, and N is to the right of K.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – S; 2nd from the left end – U; 3rd from the left end – K; 4th from the left end – G; 5th from the left end – N; 6th from the left end – E.
4. E is at 6th from the left end and S at 1st from the left end; 4 position(s) lie strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-016 · L2 · medium · Linear row — single row, one direction · foundation

Six persons – E, G, K, N, S and U – sit in a straight row, all facing north.

- U sits immediately to the right of S.
- Only one person sits between N and K, and N is to the right of K.
- Only three persons sit between E and U.
- Only one person sits between G and U, and G is to the right of U.

Which one of these statements is correct?

- **A.** Only two persons sit between G and U, and G is to the right of U.  _(error: false in the solved arrangement)_
- **B.** Only four persons sit between U and E, and U is to the right of E.  _(error: false in the solved arrangement)_
- **C.** Only three persons sit between K and G, and K is to the right of G.  _(error: false in the solved arrangement)_
- **D.** Only two persons sit between G and S, and G is to the right of S. ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only one person sits between G and U, and G is to the right of U.' and 'Only one person sits between N and K, and N is to the right of K.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – S; 2nd from the left end – U; 3rd from the left end – K; 4th from the left end – G; 5th from the left end – N; 6th from the left end – E.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-017 · L2 · medium · Linear row — single row, one direction · officer

Six persons – A, F, J, M, P and S – sit in a straight row, all facing north. Each of them is from a different city among Bhopal, Chennai, Delhi, Indore, Jaipur and Patna.

- J sits fourth to the left of the one from Bhopal.
- Only one person sits between S and A, and S is to the right of A.
- J sits immediately to the left of the one from Indore.
- The one from Chennai sits second to the left of P.
- S sits immediately to the right of P.
- Only two persons sit between A and J, and A is to the right of J.
- Only three persons sit between the one from Delhi and M, and the one from Delhi is to the right of M.
- J is not from Jaipur.

Who sits immediately to the right of the one from Bhopal?

- **A.** S ✅
- **B.** F  _(error: not at the required position)_
- **C.** J  _(error: not at the required position)_
- **D.** A  _(error: direction reversed (to the left of instead of to the right of))_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 720 city assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'Only two persons sit between A and J, and A is to the right of J.' and 'Only one person sits between S and A, and S is to the right of A.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – J (Patna); 2nd from the left end – M (Indore); 3rd from the left end – F (Chennai); 4th from the left end – A (Jaipur); 5th from the left end – P (Bhopal); 6th from the left end – S (Delhi).
4. The one from Bhopal is at 5th from the left end; the person asked for is at 6th from the left end, i.e. S.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-018 · L2 · medium · Linear row — single row, one direction · officer

Six persons – A, F, J, M, P and S – sit in a straight row, all facing north. Each of them is from a different city among Bhopal, Chennai, Delhi, Indore, Jaipur and Patna.

- J sits fourth to the left of the one from Bhopal.
- Only one person sits between S and A, and S is to the right of A.
- J sits immediately to the left of the one from Indore.
- The one from Chennai sits second to the left of P.
- S sits immediately to the right of P.
- Only two persons sit between A and J, and A is to the right of J.
- Only three persons sit between the one from Delhi and M, and the one from Delhi is to the right of M.
- J is not from Jaipur.

Which city is M from?

- **A.** Patna  _(error: attribute of J, a neighbour of M)_
- **B.** Indore ✅
- **C.** Bhopal  _(error: attribute of P)_
- **D.** Chennai  _(error: attribute of F, a neighbour of M)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 720 city assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'Only two persons sit between A and J, and A is to the right of J.' and 'Only one person sits between S and A, and S is to the right of A.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – J (Patna); 2nd from the left end – M (Indore); 3rd from the left end – F (Chennai); 4th from the left end – A (Jaipur); 5th from the left end – P (Bhopal); 6th from the left end – S (Delhi).
4. M is from Indore in the solved arrangement.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the attribute off the solved arrangement, not off the nearest clue that mentions it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-019 · L2 · medium · Linear row — single row, one direction · officer

Six persons – A, F, J, M, P and S – sit in a straight row, all facing north. Each of them is from a different city among Bhopal, Chennai, Delhi, Indore, Jaipur and Patna.

- J sits fourth to the left of the one from Bhopal.
- Only one person sits between S and A, and S is to the right of A.
- J sits immediately to the left of the one from Indore.
- The one from Chennai sits second to the left of P.
- S sits immediately to the right of P.
- Only two persons sit between A and J, and A is to the right of J.
- Only three persons sit between the one from Delhi and M, and the one from Delhi is to the right of M.
- J is not from Jaipur.

Who sits immediately to the right of A?

- **A.** F  _(error: direction reversed (to the left of instead of to the right of))_
- **B.** J  _(error: not at the required position)_
- **C.** S  _(error: counted one place too far)_
- **D.** P ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 720 city assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'Only two persons sit between A and J, and A is to the right of J.' and 'Only one person sits between S and A, and S is to the right of A.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – J (Patna); 2nd from the left end – M (Indore); 3rd from the left end – F (Chennai); 4th from the left end – A (Jaipur); 5th from the left end – P (Bhopal); 6th from the left end – S (Delhi).
4. A is at 4th from the left end; the person asked for is at 5th from the left end, i.e. P.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-020 · L2 · medium · Linear row — single row, one direction · officer

Six persons – A, F, J, M, P and S – sit in a straight row, all facing north. Each of them is from a different city among Bhopal, Chennai, Delhi, Indore, Jaipur and Patna.

- J sits fourth to the left of the one from Bhopal.
- Only one person sits between S and A, and S is to the right of A.
- J sits immediately to the left of the one from Indore.
- The one from Chennai sits second to the left of P.
- S sits immediately to the right of P.
- Only two persons sit between A and J, and A is to the right of J.
- Only three persons sit between the one from Delhi and M, and the one from Delhi is to the right of M.
- J is not from Jaipur.

How many persons sit between J and S?

- **A.** Five  _(error: counted one of the two named persons)_
- **B.** Four ✅
- **C.** Six  _(error: counted both named persons)_
- **D.** Three  _(error: counted one short)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 720 city assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'Only two persons sit between A and J, and A is to the right of J.' and 'Only one person sits between S and A, and S is to the right of A.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – J (Patna); 2nd from the left end – M (Indore); 3rd from the left end – F (Chennai); 4th from the left end – A (Jaipur); 5th from the left end – P (Bhopal); 6th from the left end – S (Delhi).
4. J is at 1st from the left end and S at 6th from the left end; 4 position(s) lie strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-021 · L2 · medium · Linear row — single row, one direction · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row, all facing north.

- P sits somewhere to the right of F.
- J sits second to the left of F.
- V sits third to the left of M.
- M sits second to the right of A.
- S does not sit at either extreme end.
- V sits second to the left of J.

Which one of these statements is correct?

- **A.** A sits adjacent to S.  _(error: false in the solved arrangement)_
- **B.** S sits third to the left of V.  _(error: false in the solved arrangement)_
- **C.** P sits adjacent to S. ✅
- **D.** P does not sit adjacent to S.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'V sits third to the left of M.' and 'J sits second to the left of F.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – V; 2nd from the left end – A; 3rd from the left end – J; 4th from the left end – M; 5th from the left end – F; 6th from the left end – S; 7th from the left end – P.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-022 · L2 · medium · Linear row — single row, one direction · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row, all facing north.

- P sits somewhere to the right of F.
- J sits second to the left of F.
- V sits third to the left of M.
- M sits second to the right of A.
- S does not sit at either extreme end.
- V sits second to the left of J.

Who sits second to the right of V?

- **A.** F  _(error: not at the required position)_
- **B.** A  _(error: counted one place short)_
- **C.** J ✅
- **D.** M  _(error: counted one place too far)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'V sits third to the left of M.' and 'J sits second to the left of F.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – V; 2nd from the left end – A; 3rd from the left end – J; 4th from the left end – M; 5th from the left end – F; 6th from the left end – S; 7th from the left end – P.
4. V is at 1st from the left end; the person asked for is at 3rd from the left end, i.e. J.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-023 · L2 · medium · Linear row — single row, one direction · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row, all facing north.

- P sits somewhere to the right of F.
- J sits second to the left of F.
- V sits third to the left of M.
- M sits second to the right of A.
- S does not sit at either extreme end.
- V sits second to the left of J.

How many persons sit between A and P?

- **A.** Three  _(error: counted one short)_
- **B.** Six  _(error: counted both named persons)_
- **C.** Four ✅
- **D.** Five  _(error: counted one of the two named persons)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'V sits third to the left of M.' and 'J sits second to the left of F.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – V; 2nd from the left end – A; 3rd from the left end – J; 4th from the left end – M; 5th from the left end – F; 6th from the left end – S; 7th from the left end – P.
4. A is at 2nd from the left end and P at 7th from the left end; 4 position(s) lie strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-024 · L2 · medium · Linear row — single row, one direction · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row, all facing north.

- P sits somewhere to the right of F.
- J sits second to the left of F.
- V sits third to the left of M.
- M sits second to the right of A.
- S does not sit at either extreme end.
- V sits second to the left of J.

How many persons sit to the right of A?

- **A.** One  _(error: counted to the left of instead of to the right of)_
- **B.** Six  _(error: included the person named)_
- **C.** Five ✅
- **D.** Four  _(error: missed the extreme position)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'V sits third to the left of M.' and 'J sits second to the left of F.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – V; 2nd from the left end – A; 3rd from the left end – J; 4th from the left end – M; 5th from the left end – F; 6th from the left end – S; 7th from the left end – P.
4. A is at 2nd from the left end; 5 position(s) lie beyond it in that direction.

**Formula:** Unique arrangement by case elimination  
**Trap:** Count only the persons beyond the one named, in the stated direction.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-025 · L3 · hard · Linear row — single row, one direction · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row, all facing north. Each of them works in a different department among Admin, Audit, HR, IT, Legal, Marketing and Sales.

- The one who works in IT sits third to the left of S.
- A sits immediately to the left of P.
- S sits fourth to the right of M.
- Only five persons sit between F and V, and F is to the right of V.
- Only two persons sit between the one who works in Admin and M.
- Only four persons sit between the one who works in HR and V.
- The one who works in Marketing sits second to the right of M.
- The one who works in Audit sits fourth to the right of A.
- As many persons sit to the right of the one who works in Legal as to the left of F.

Who works in Sales?

- **A.** V  _(error: neighbour of the correct person)_
- **B.** A  _(error: neighbour of the correct person)_
- **C.** M ✅
- **D.** P  _(error: no clue links this person to that attribute)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 5,040 dept assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'Only five persons sit between F and V, and F is to the right of V.' and 'S sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – V (Legal); 2nd from the left end – M (Sales); 3rd from the left end – A (IT); 4th from the left end – P (Marketing); 5th from the left end – J (Admin); 6th from the left end – S (HR); 7th from the left end – F (Audit).
4. M works in Sales.

**Formula:** Unique arrangement by case elimination  
**Trap:** Attribute clues often name the attribute, not the person; resolve them only after positions are fixed.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-026 · L3 · hard · Linear row — single row, one direction · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row, all facing north. Each of them works in a different department among Admin, Audit, HR, IT, Legal, Marketing and Sales.

- The one who works in IT sits third to the left of S.
- A sits immediately to the left of P.
- S sits fourth to the right of M.
- Only five persons sit between F and V, and F is to the right of V.
- Only two persons sit between the one who works in Admin and M.
- Only four persons sit between the one who works in HR and V.
- The one who works in Marketing sits second to the right of M.
- The one who works in Audit sits fourth to the right of A.
- As many persons sit to the right of the one who works in Legal as to the left of F.

Which one of these statements is incorrect?

- **A.** Only two persons sit between P and V.  _(error: this statement is true in the solved arrangement)_
- **B.** Only three persons sit between M and S.  _(error: this statement is true in the solved arrangement)_
- **C.** Only four persons sit between F and M.  _(error: this statement is true in the solved arrangement)_
- **D.** Only two persons sit between M and S. ✅

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 5,040 dept assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'Only five persons sit between F and V, and F is to the right of V.' and 'S sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – V (Legal); 2nd from the left end – M (Sales); 3rd from the left end – A (IT); 4th from the left end – P (Marketing); 5th from the left end – J (Admin); 6th from the left end – S (HR); 7th from the left end – F (Audit).
4. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-027 · L3 · hard · Linear row — single row, one direction · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row, all facing north. Each of them works in a different department among Admin, Audit, HR, IT, Legal, Marketing and Sales.

- The one who works in IT sits third to the left of S.
- A sits immediately to the left of P.
- S sits fourth to the right of M.
- Only five persons sit between F and V, and F is to the right of V.
- Only two persons sit between the one who works in Admin and M.
- Only four persons sit between the one who works in HR and V.
- The one who works in Marketing sits second to the right of M.
- The one who works in Audit sits fourth to the right of A.
- As many persons sit to the right of the one who works in Legal as to the left of F.

Who sits second to the left of P?

- **A.** S  _(error: direction reversed (to the right of instead of to the left of))_
- **B.** M ✅
- **C.** V  _(error: counted one place too far)_
- **D.** A  _(error: counted one place short)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 5,040 dept assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'Only five persons sit between F and V, and F is to the right of V.' and 'S sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – V (Legal); 2nd from the left end – M (Sales); 3rd from the left end – A (IT); 4th from the left end – P (Marketing); 5th from the left end – J (Admin); 6th from the left end – S (HR); 7th from the left end – F (Audit).
4. P is at 4th from the left end; the person asked for is at 2nd from the left end, i.e. M.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-028 · L3 · hard · Linear row — single row, one direction · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row, all facing north. Each of them works in a different department among Admin, Audit, HR, IT, Legal, Marketing and Sales.

- The one who works in IT sits third to the left of S.
- A sits immediately to the left of P.
- S sits fourth to the right of M.
- Only five persons sit between F and V, and F is to the right of V.
- Only two persons sit between the one who works in Admin and M.
- Only four persons sit between the one who works in HR and V.
- The one who works in Marketing sits second to the right of M.
- The one who works in Audit sits fourth to the right of A.
- As many persons sit to the right of the one who works in Legal as to the left of F.

What is the position of F from the left end of the row?

- **A.** 6th from the left end  _(error: off by one position)_
- **B.** 1st from the left end  _(error: counted from the opposite end)_
- **C.** 7th from the left end ✅
- **D.** 5th from the left end  _(error: off by two positions)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 5,040 dept assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'Only five persons sit between F and V, and F is to the right of V.' and 'S sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – V (Legal); 2nd from the left end – M (Sales); 3rd from the left end – A (IT); 4th from the left end – P (Marketing); 5th from the left end – J (Admin); 6th from the left end – S (HR); 7th from the left end – F (Audit).
4. F is at 7th from the left end.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the position from the correct end.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-029 · L3 · hard · Linear row — single row, one direction · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row, all facing north. Each of them likes a different fruit among Apple, Banana, Cherry, Guava, Litchi, Mango and Orange.

- D sits immediately to the left of C.
- Only one person sits between the one who likes Orange and the one who likes Guava, and the one who likes Orange is to the right of the one who likes Guava.
- J sits immediately to the left of K.
- F does not like Guava.
- G sits immediately to the left of the one who likes Banana.
- The one who likes Cherry sits immediately to the left of the one who likes Orange.
- J sits immediately to the right of G.
- The one who likes Mango sits third to the right of the one who likes Litchi.
- Only two persons sit between the one who likes Orange and L.

Which fruit does J like?

- **A.** Banana ✅
- **B.** Guava  _(error: attribute of D)_
- **C.** Apple  _(error: attribute of K, a neighbour of J)_
- **D.** Litchi  _(error: attribute of G, a neighbour of J)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 5,040 fruit assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'D sits immediately to the left of C.' and 'J sits immediately to the left of K.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – G (Litchi); 2nd from the left end – J (Banana); 3rd from the left end – K (Apple); 4th from the left end – L (Mango); 5th from the left end – D (Guava); 6th from the left end – C (Cherry); 7th from the left end – F (Orange).
4. J likes Banana in the solved arrangement.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the attribute off the solved arrangement, not off the nearest clue that mentions it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-030 · L3 · hard · Linear row — single row, one direction · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row, all facing north. Each of them likes a different fruit among Apple, Banana, Cherry, Guava, Litchi, Mango and Orange.

- D sits immediately to the left of C.
- Only one person sits between the one who likes Orange and the one who likes Guava, and the one who likes Orange is to the right of the one who likes Guava.
- J sits immediately to the left of K.
- F does not like Guava.
- G sits immediately to the left of the one who likes Banana.
- The one who likes Cherry sits immediately to the left of the one who likes Orange.
- J sits immediately to the right of G.
- The one who likes Mango sits third to the right of the one who likes Litchi.
- Only two persons sit between the one who likes Orange and L.

How many persons sit between F and G?

- **A.** Seven  _(error: counted both named persons)_
- **B.** Five ✅
- **C.** Six  _(error: counted one of the two named persons)_
- **D.** Four  _(error: counted one short)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 5,040 fruit assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'D sits immediately to the left of C.' and 'J sits immediately to the left of K.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – G (Litchi); 2nd from the left end – J (Banana); 3rd from the left end – K (Apple); 4th from the left end – L (Mango); 5th from the left end – D (Guava); 6th from the left end – C (Cherry); 7th from the left end – F (Orange).
4. F is at 7th from the left end and G at 1st from the left end; 5 position(s) lie strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-031 · L3 · hard · Linear row — single row, one direction · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row, all facing north. Each of them likes a different fruit among Apple, Banana, Cherry, Guava, Litchi, Mango and Orange.

- D sits immediately to the left of C.
- Only one person sits between the one who likes Orange and the one who likes Guava, and the one who likes Orange is to the right of the one who likes Guava.
- J sits immediately to the left of K.
- F does not like Guava.
- G sits immediately to the left of the one who likes Banana.
- The one who likes Cherry sits immediately to the left of the one who likes Orange.
- J sits immediately to the right of G.
- The one who likes Mango sits third to the right of the one who likes Litchi.
- Only two persons sit between the one who likes Orange and L.

Which one of these statements is correct?

- **A.** C sits second to the left of J.  _(error: false in the solved arrangement)_
- **B.** C sits fourth to the right of L.  _(error: false in the solved arrangement)_
- **C.** D sits second to the left of F. ✅
- **D.** L sits second to the right of C.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 5,040 fruit assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'D sits immediately to the left of C.' and 'J sits immediately to the left of K.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – G (Litchi); 2nd from the left end – J (Banana); 3rd from the left end – K (Apple); 4th from the left end – L (Mango); 5th from the left end – D (Guava); 6th from the left end – C (Cherry); 7th from the left end – F (Orange).
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-032 · L3 · hard · Linear row — single row, one direction · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row, all facing north. Each of them likes a different fruit among Apple, Banana, Cherry, Guava, Litchi, Mango and Orange.

- D sits immediately to the left of C.
- Only one person sits between the one who likes Orange and the one who likes Guava, and the one who likes Orange is to the right of the one who likes Guava.
- J sits immediately to the left of K.
- F does not like Guava.
- G sits immediately to the left of the one who likes Banana.
- The one who likes Cherry sits immediately to the left of the one who likes Orange.
- J sits immediately to the right of G.
- The one who likes Mango sits third to the right of the one who likes Litchi.
- Only two persons sit between the one who likes Orange and L.

Who sits immediately to the left of the one who likes Cherry?

- **A.** L  _(error: counted one place too far)_
- **B.** D ✅
- **C.** G  _(error: not at the required position)_
- **D.** F  _(error: direction reversed (to the right of instead of to the left of))_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 5,040 fruit assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'D sits immediately to the left of C.' and 'J sits immediately to the left of K.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – G (Litchi); 2nd from the left end – J (Banana); 3rd from the left end – K (Apple); 4th from the left end – L (Mango); 5th from the left end – D (Guava); 6th from the left end – C (Cherry); 7th from the left end – F (Orange).
4. The one who likes Cherry is at 6th from the left end; the person asked for is at 5th from the left end, i.e. D.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-033 · L3 · hard · Linear row — single row, one direction · officer

Eight persons – A, F, J, M, P, S, V and Y – sit in a straight row, all facing north. Each of them plays a different game among Badminton, Chess, Cricket, Football, Hockey, Kabaddi, Tennis and Volleyball.

- P sits fourth to the right of Y.
- The one who plays Chess sits immediately to the left of the one who plays Kabaddi.
- F sits fourth to the right of M.
- The one who plays Football sits fourth to the left of A.
- Y sits fourth to the left of the one who plays Tennis.
- Only one person sits between M and the one who plays Hockey.
- The one who plays Hockey sits fourth to the left of the one who plays Volleyball.
- F sits immediately to the right of A.
- Only one person sits between J and the one who plays Cricket, and J is to the right of the one who plays Cricket.
- A sits adjacent to V.
- Only six persons sit between F and Y.

Who sits second to the right of V?

- **A.** J  _(error: not at the required position)_
- **B.** M  _(error: direction reversed (to the left of instead of to the right of))_
- **C.** F ✅
- **D.** A  _(error: counted one place short)_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 40,320 sport assignments leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'Only six persons sit between F and Y.' and 'F sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – Y (Cricket); 2nd from the left end – S (Hockey); 3rd from the left end – J (Football); 4th from the left end – M (Badminton); 5th from the left end – P (Tennis); 6th from the left end – V (Volleyball); 7th from the left end – A (Chess); 8th from the left end – F (Kabaddi).
4. V is at 6th from the left end; the person asked for is at 8th from the left end, i.e. F.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-034 · L3 · hard · Linear row — single row, one direction · officer

Eight persons – A, F, J, M, P, S, V and Y – sit in a straight row, all facing north. Each of them plays a different game among Badminton, Chess, Cricket, Football, Hockey, Kabaddi, Tennis and Volleyball.

- P sits fourth to the right of Y.
- The one who plays Chess sits immediately to the left of the one who plays Kabaddi.
- F sits fourth to the right of M.
- The one who plays Football sits fourth to the left of A.
- Y sits fourth to the left of the one who plays Tennis.
- Only one person sits between M and the one who plays Hockey.
- The one who plays Hockey sits fourth to the left of the one who plays Volleyball.
- F sits immediately to the right of A.
- Only one person sits between J and the one who plays Cricket, and J is to the right of the one who plays Cricket.
- A sits adjacent to V.
- Only six persons sit between F and Y.

Which game does Y play?

- **A.** Cricket ✅
- **B.** Kabaddi  _(error: attribute of F)_
- **C.** Badminton  _(error: attribute of M)_
- **D.** Hockey  _(error: attribute of S, a neighbour of Y)_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 40,320 sport assignments leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'Only six persons sit between F and Y.' and 'F sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – Y (Cricket); 2nd from the left end – S (Hockey); 3rd from the left end – J (Football); 4th from the left end – M (Badminton); 5th from the left end – P (Tennis); 6th from the left end – V (Volleyball); 7th from the left end – A (Chess); 8th from the left end – F (Kabaddi).
4. Y plays Cricket in the solved arrangement.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the attribute off the solved arrangement, not off the nearest clue that mentions it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-035 · L3 · hard · Linear row — single row, one direction · officer

Eight persons – A, F, J, M, P, S, V and Y – sit in a straight row, all facing north. Each of them plays a different game among Badminton, Chess, Cricket, Football, Hockey, Kabaddi, Tennis and Volleyball.

- P sits fourth to the right of Y.
- The one who plays Chess sits immediately to the left of the one who plays Kabaddi.
- F sits fourth to the right of M.
- The one who plays Football sits fourth to the left of A.
- Y sits fourth to the left of the one who plays Tennis.
- Only one person sits between M and the one who plays Hockey.
- The one who plays Hockey sits fourth to the left of the one who plays Volleyball.
- F sits immediately to the right of A.
- Only one person sits between J and the one who plays Cricket, and J is to the right of the one who plays Cricket.
- A sits adjacent to V.
- Only six persons sit between F and Y.

How many persons sit between A and Y?

- **A.** Five ✅
- **B.** Seven  _(error: counted both named persons)_
- **C.** Six  _(error: counted one of the two named persons)_
- **D.** Four  _(error: counted one short)_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 40,320 sport assignments leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'Only six persons sit between F and Y.' and 'F sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – Y (Cricket); 2nd from the left end – S (Hockey); 3rd from the left end – J (Football); 4th from the left end – M (Badminton); 5th from the left end – P (Tennis); 6th from the left end – V (Volleyball); 7th from the left end – A (Chess); 8th from the left end – F (Kabaddi).
4. A is at 7th from the left end and Y at 1st from the left end; 5 position(s) lie strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-036 · L3 · hard · Linear row — single row, one direction · officer

Eight persons – A, F, J, M, P, S, V and Y – sit in a straight row, all facing north. Each of them plays a different game among Badminton, Chess, Cricket, Football, Hockey, Kabaddi, Tennis and Volleyball.

- P sits fourth to the right of Y.
- The one who plays Chess sits immediately to the left of the one who plays Kabaddi.
- F sits fourth to the right of M.
- The one who plays Football sits fourth to the left of A.
- Y sits fourth to the left of the one who plays Tennis.
- Only one person sits between M and the one who plays Hockey.
- The one who plays Hockey sits fourth to the left of the one who plays Volleyball.
- F sits immediately to the right of A.
- Only one person sits between J and the one who plays Cricket, and J is to the right of the one who plays Cricket.
- A sits adjacent to V.
- Only six persons sit between F and Y.

Which one of these statements is correct?

- **A.** Only two persons sit between the one who plays Football and the one who plays Chess, and the one who plays Football is to the right of the one who plays Chess.  _(error: false in the solved arrangement)_
- **B.** Only four persons sit between the one who plays Chess and the one who plays Hockey, and the one who plays Chess is to the right of the one who plays Hockey. ✅
- **C.** Only four persons sit between the one who plays Badminton and the one who plays Tennis, and the one who plays Badminton is to the right of the one who plays Tennis.  _(error: false in the solved arrangement)_
- **D.** Only one person sits between the one who plays Hockey and the one who plays Tennis, and the one who plays Hockey is to the right of the one who plays Tennis.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 40,320 sport assignments leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'Only six persons sit between F and Y.' and 'F sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – Y (Cricket); 2nd from the left end – S (Hockey); 3rd from the left end – J (Football); 4th from the left end – M (Badminton); 5th from the left end – P (Tennis); 6th from the left end – V (Volleyball); 7th from the left end – A (Chess); 8th from the left end – F (Kabaddi).
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-037 · L4 · hard · Linear row — single row, one direction · officer

Eight persons – A, B, E, H, K, M, Q and U – sit in a straight row, all facing north. Each of them owns a car of a different colour among black, blue, green, grey, red, silver, white and yellow.

- A sits second to the left of U.
- A sits fourth to the left of Q.
- Only two persons sit between K and the owner of the yellow car.
- The owner of the white car sits immediately to the left of E.
- A sits immediately to the left of the owner of the grey car.
- As many persons sit to the right of the owner of the red car as to the left of the owner of the green car.
- Only one person sits between the owner of the black car and E, and the owner of the black car is to the right of E.
- M does not own the green car.
- Q sits second to the left of H.
- E sits fourth to the right of M.
- Only four persons sit between B and the owner of the silver car, and B is to the right of the owner of the silver car.

Who sits second to the right of the owner of the yellow car?

- **A.** B  _(error: counted one place short)_
- **B.** A  _(error: not at the required position)_
- **C.** H ✅
- **D.** U  _(error: direction reversed (to the left of instead of to the right of))_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 40,320 car assignments leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'A sits fourth to the left of Q.' and 'E sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – M (red); 2nd from the left end – A (silver); 3rd from the left end – K (grey); 4th from the left end – U (white); 5th from the left end – E (blue); 6th from the left end – Q (yellow); 7th from the left end – B (black); 8th from the left end – H (green).
4. The owner of the yellow car is at 6th from the left end; the person asked for is at 8th from the left end, i.e. H.

**Formula:** Unique arrangement by case elimination  
**Trap:** Keep the direction fixed by the question; one-off counting and reversed direction are the usual slips.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-038 · L4 · hard · Linear row — single row, one direction · officer

Eight persons – A, B, E, H, K, M, Q and U – sit in a straight row, all facing north. Each of them owns a car of a different colour among black, blue, green, grey, red, silver, white and yellow.

- A sits second to the left of U.
- A sits fourth to the left of Q.
- Only two persons sit between K and the owner of the yellow car.
- The owner of the white car sits immediately to the left of E.
- A sits immediately to the left of the owner of the grey car.
- As many persons sit to the right of the owner of the red car as to the left of the owner of the green car.
- Only one person sits between the owner of the black car and E, and the owner of the black car is to the right of E.
- M does not own the green car.
- Q sits second to the left of H.
- E sits fourth to the right of M.
- Only four persons sit between B and the owner of the silver car, and B is to the right of the owner of the silver car.

Who owns the black car?

- **A.** Q  _(error: neighbour of the correct person)_
- **B.** H  _(error: neighbour of the correct person)_
- **C.** B ✅
- **D.** E  _(error: no clue links this person to that attribute)_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 40,320 car assignments leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'A sits fourth to the left of Q.' and 'E sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – M (red); 2nd from the left end – A (silver); 3rd from the left end – K (grey); 4th from the left end – U (white); 5th from the left end – E (blue); 6th from the left end – Q (yellow); 7th from the left end – B (black); 8th from the left end – H (green).
4. B owns the black car.

**Formula:** Unique arrangement by case elimination  
**Trap:** Attribute clues often name the attribute, not the person; resolve them only after positions are fixed.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-039 · L4 · hard · Linear row — single row, one direction · officer

Eight persons – A, B, E, H, K, M, Q and U – sit in a straight row, all facing north. Each of them owns a car of a different colour among black, blue, green, grey, red, silver, white and yellow.

- A sits second to the left of U.
- A sits fourth to the left of Q.
- Only two persons sit between K and the owner of the yellow car.
- The owner of the white car sits immediately to the left of E.
- A sits immediately to the left of the owner of the grey car.
- As many persons sit to the right of the owner of the red car as to the left of the owner of the green car.
- Only one person sits between the owner of the black car and E, and the owner of the black car is to the right of E.
- M does not own the green car.
- Q sits second to the left of H.
- E sits fourth to the right of M.
- Only four persons sit between B and the owner of the silver car, and B is to the right of the owner of the silver car.

Which one of these statements is incorrect?

- **A.** The owner of the blue car sits immediately to the left of Q.  _(error: this statement is true in the solved arrangement)_
- **B.** Only one person sits between B and the owner of the blue car.  _(error: this statement is true in the solved arrangement)_
- **C.** The owner of the red car sits immediately to the left of H. ✅
- **D.** Only four persons sit between the owner of the red car and Q.  _(error: this statement is true in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 40,320 car assignments leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'A sits fourth to the left of Q.' and 'E sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – M (red); 2nd from the left end – A (silver); 3rd from the left end – K (grey); 4th from the left end – U (white); 5th from the left end – E (blue); 6th from the left end – Q (yellow); 7th from the left end – B (black); 8th from the left end – H (green).
4. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-040 · L4 · hard · Linear row — single row, one direction · officer

Eight persons – A, B, E, H, K, M, Q and U – sit in a straight row, all facing north. Each of them owns a car of a different colour among black, blue, green, grey, red, silver, white and yellow.

- A sits second to the left of U.
- A sits fourth to the left of Q.
- Only two persons sit between K and the owner of the yellow car.
- The owner of the white car sits immediately to the left of E.
- A sits immediately to the left of the owner of the grey car.
- As many persons sit to the right of the owner of the red car as to the left of the owner of the green car.
- Only one person sits between the owner of the black car and E, and the owner of the black car is to the right of E.
- M does not own the green car.
- Q sits second to the left of H.
- E sits fourth to the right of M.
- Only four persons sit between B and the owner of the silver car, and B is to the right of the owner of the silver car.

How many persons sit to the right of B?

- **A.** One ✅
- **B.** Two  _(error: included the person named)_
- **C.** Six  _(error: counted to the left of instead of to the right of)_
- **D.** None  _(error: missed the extreme position)_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 40,320 car assignments leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'A sits fourth to the left of Q.' and 'E sits fourth to the right of M.'; then place the others by elimination.
3. Solved arrangement — Left to right: 1st from the left end – M (red); 2nd from the left end – A (silver); 3rd from the left end – K (grey); 4th from the left end – U (white); 5th from the left end – E (blue); 6th from the left end – Q (yellow); 7th from the left end – B (black); 8th from the left end – H (green).
4. B is at 7th from the left end; 1 position(s) lie beyond it in that direction.

**Formula:** Unique arrangement by case elimination  
**Trap:** Count only the persons beyond the one named, in the stated direction.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-041 · L1 · easy · Linear row — facing both directions · foundation

Five persons – N, P, R, S and T – sit in a straight row. Some of them face north and the others face south.

- T sits immediately to the left of N.
- P and S face the same direction.
- T faces south.
- S sits immediately to the right of P.
- S sits immediately to the right of R.
- T sits third to the right of S.
- R and T face opposite directions.

Who sit at the two extreme ends of the row?

- **A.** N and S  _(error: second-from-end persons)_
- **B.** T and S  _(error: one person taken from the second position)_
- **C.** T and P ✅
- **D.** N and P  _(error: one person taken from the second position)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 7 conditions.
2. Solved arrangement — West to east: T (faces south); N (faces north); R (faces north); S (faces south); P (faces south).
3. Extreme ends: T and P.

**Formula:** Unique arrangement by case elimination  
**Trap:** Ends are fixed by the solved order, whatever the facings.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-042 · L1 · easy · Linear row — facing both directions · foundation

Five persons – N, P, R, S and T – sit in a straight row. Some of them face north and the others face south.

- T sits immediately to the left of N.
- P and S face the same direction.
- T faces south.
- S sits immediately to the right of P.
- S sits immediately to the right of R.
- T sits third to the right of S.
- R and T face opposite directions.

Who sits second to the right of P?

- **A.** T  _(error: not at that position)_
- **B.** S  _(error: counted one place off)_
- **C.** R ✅
- **D.** N  _(error: counted one place off)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 7 conditions.
2. Solved arrangement — West to east: T (faces south); N (faces north); R (faces north); S (faces south); P (faces south).
3. P faces south, so P's right is towards the west; counting 2 place(s) that way gives R.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-043 · L1 · easy · Linear row — facing both directions · foundation

Five persons – N, P, R, S and T – sit in a straight row. Some of them face north and the others face south.

- T sits immediately to the left of N.
- P and S face the same direction.
- T faces south.
- S sits immediately to the right of P.
- S sits immediately to the right of R.
- T sits third to the right of S.
- R and T face opposite directions.

How many persons face north?

- **A.** Four  _(error: off by two)_
- **B.** One  _(error: off by one)_
- **C.** Three  _(error: counted south-facing persons)_
- **D.** Two ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 7 conditions.
2. Solved arrangement — West to east: T (faces south); N (faces north); R (faces north); S (faces south); P (faces south).
3. North-facing: N, R.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every person's facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-044 · L1 · easy · Linear row — facing both directions · foundation

Five persons – N, P, R, S and T – sit in a straight row. Some of them face north and the others face south.

- T sits immediately to the left of N.
- P and S face the same direction.
- T faces south.
- S sits immediately to the right of P.
- S sits immediately to the right of R.
- T sits third to the right of S.
- R and T face opposite directions.

What is the position of P with respect to S?

- **A.** Second to the right  _(error: reversed and off by one)_
- **B.** Second to the left  _(error: counted one place extra)_
- **C.** Immediately to the right  _(error: measured from the viewer's side / reversed)_
- **D.** Immediately to the left ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 7 conditions.
2. Solved arrangement — West to east: T (faces south); N (faces north); R (faces north); S (faces south); P (faces south).
3. S faces south; from S's own right-left, P is immediately to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Use the reference person's facing, not the viewer's.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-045 · L1 · easy · Linear row — facing both directions · foundation

Five persons – N, P, R, S and T – sit in a straight row. Some of them face north and the others face south.

- T sits at one of the extreme ends.
- P sits immediately to the left of S.
- N sits third to the right of P.
- P and T face the same direction.
- Both immediate neighbours of N face south.

Who sits immediately to the right of S?

- **A.** N  _(error: counted one place off)_
- **B.** T  _(error: not at that position)_
- **C.** R ✅
- **D.** P  _(error: treated S as facing north (viewer's right))_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'T sits at one of the extreme ends.'; then place the others by elimination.
3. Solved arrangement — West to east: T (faces south); N (faces north); R (faces south); S (faces south); P (faces south).
4. S faces south, so S's right is towards the west; counting 1 place(s) that way gives R.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-046 · L1 · easy · Linear row — facing both directions · foundation

Five persons – N, P, R, S and T – sit in a straight row. Some of them face north and the others face south.

- T sits at one of the extreme ends.
- P sits immediately to the left of S.
- N sits third to the right of P.
- P and T face the same direction.
- Both immediate neighbours of N face south.

What is the position of S with respect to P?

- **A.** Immediately to the right ✅
- **B.** Second to the left  _(error: reversed and off by one)_
- **C.** Second to the right  _(error: counted one place extra)_
- **D.** Immediately to the left  _(error: measured from the viewer's side / reversed)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'T sits at one of the extreme ends.'; then place the others by elimination.
3. Solved arrangement — West to east: T (faces south); N (faces north); R (faces south); S (faces south); P (faces south).
4. P faces south; from P's own right-left, S is immediately to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Use the reference person's facing, not the viewer's.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-047 · L1 · easy · Linear row — facing both directions · foundation

Five persons – N, P, R, S and T – sit in a straight row. Some of them face north and the others face south.

- T sits at one of the extreme ends.
- P sits immediately to the left of S.
- N sits third to the right of P.
- P and T face the same direction.
- Both immediate neighbours of N face south.

Who sit at the two extreme ends of the row?

- **A.** N and P  _(error: one person taken from the second position)_
- **B.** T and P ✅
- **C.** N and S  _(error: second-from-end persons)_
- **D.** T and S  _(error: one person taken from the second position)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'T sits at one of the extreme ends.'; then place the others by elimination.
3. Solved arrangement — West to east: T (faces south); N (faces north); R (faces south); S (faces south); P (faces south).
4. Extreme ends: T and P.

**Formula:** Unique arrangement by case elimination  
**Trap:** Ends are fixed by the solved order, whatever the facings.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-048 · L1 · easy · Linear row — facing both directions · foundation

Five persons – N, P, R, S and T – sit in a straight row. Some of them face north and the others face south.

- T sits at one of the extreme ends.
- P sits immediately to the left of S.
- N sits third to the right of P.
- P and T face the same direction.
- Both immediate neighbours of N face south.

How many persons sit between R and T?

- **A.** Three  _(error: counted both named persons)_
- **B.** One ✅
- **C.** Four  _(error: miscounted)_
- **D.** Two  _(error: counted one of the two named persons)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'T sits at one of the extreme ends.'; then place the others by elimination.
3. Solved arrangement — West to east: T (faces south); N (faces north); R (faces south); S (faces south); P (faces south).
4. 1 person(s) sit strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-049 · L2 · medium · Linear row — facing both directions · foundation

Six persons – B, C, F, H, M and P – sit in a straight row. Some of them face north and the others face south.

- F and P face the same direction.
- B sits immediately to the right of P.
- H and M face the same direction.
- C and P face the same direction.
- H faces south.
- Only three persons sit between C and P.
- M sits third to the left of B.
- M sits immediately to the right of F.

How many persons face north?

- **A.** Two  _(error: counted south-facing persons)_
- **B.** Four ✅
- **C.** Five  _(error: off by one)_
- **D.** Three  _(error: off by one)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'Only three persons sit between C and P.'; then place the others by elimination.
3. Solved arrangement — West to east: C (faces north); F (faces north); M (faces south); H (faces south); P (faces north); B (faces north).
4. North-facing: B, C, F, P.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every person's facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-050 · L2 · medium · Linear row — facing both directions · foundation

Six persons – B, C, F, H, M and P – sit in a straight row. Some of them face north and the others face south.

- F and P face the same direction.
- B sits immediately to the right of P.
- H and M face the same direction.
- C and P face the same direction.
- H faces south.
- Only three persons sit between C and P.
- M sits third to the left of B.
- M sits immediately to the right of F.

Who sits second to the left of H?

- **A.** P  _(error: counted one place off)_
- **B.** C  _(error: not at that position)_
- **C.** F  _(error: treated H as facing north (viewer's left))_
- **D.** B ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'Only three persons sit between C and P.'; then place the others by elimination.
3. Solved arrangement — West to east: C (faces north); F (faces north); M (faces south); H (faces south); P (faces north); B (faces north).
4. H faces south, so H's left is towards the east; counting 2 place(s) that way gives B.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-051 · L2 · medium · Linear row — facing both directions · foundation

Six persons – B, C, F, H, M and P – sit in a straight row. Some of them face north and the others face south.

- F and P face the same direction.
- B sits immediately to the right of P.
- H and M face the same direction.
- C and P face the same direction.
- H faces south.
- Only three persons sit between C and P.
- M sits third to the left of B.
- M sits immediately to the right of F.

What is the position of B with respect to M?

- **A.** Fourth to the left  _(error: counted one place extra)_
- **B.** Second to the left  _(error: counted one place short)_
- **C.** Third to the right  _(error: measured from the viewer's side / reversed)_
- **D.** Third to the left ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'Only three persons sit between C and P.'; then place the others by elimination.
3. Solved arrangement — West to east: C (faces north); F (faces north); M (faces south); H (faces south); P (faces north); B (faces north).
4. M faces south; from M's own right-left, B is third to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Use the reference person's facing, not the viewer's.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-052 · L2 · medium · Linear row — facing both directions · foundation

Six persons – B, C, F, H, M and P – sit in a straight row. Some of them face north and the others face south.

- F and P face the same direction.
- B sits immediately to the right of P.
- H and M face the same direction.
- C and P face the same direction.
- H faces south.
- Only three persons sit between C and P.
- M sits third to the left of B.
- M sits immediately to the right of F.

Which one of these statements is correct?

- **A.** The persons at the two extreme ends face opposite directions.  _(error: false in the solved arrangement)_
- **B.** Both immediate neighbours of C face south.  _(error: false in the solved arrangement)_
- **C.** The immediate neighbours of B face opposite directions.  _(error: false in the solved arrangement)_
- **D.** The immediate neighbours of F face opposite directions. ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'Only three persons sit between C and P.'; then place the others by elimination.
3. Solved arrangement — West to east: C (faces north); F (faces north); M (faces south); H (faces south); P (faces north); B (faces north).
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-053 · L2 · medium · Linear row — facing both directions · foundation

Six persons – B, C, F, H, M and P – sit in a straight row. Some of them face north and the others face south.

- C faces north.
- M sits second to the left of F.
- Exactly four persons face north.
- H sits immediately to the left of P.
- F sits second to the right of M.
- M sits immediately to the right of P.
- F sits immediately to the right of C.
- H sits at one of the extreme ends.

What is the position of P with respect to B?

- **A.** Fifth to the right  _(error: counted one place extra)_
- **B.** Fourth to the right ✅
- **C.** Fourth to the left  _(error: measured from the viewer's side / reversed)_
- **D.** Third to the right  _(error: counted one place short)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'H sits at one of the extreme ends.'; then place the others by elimination.
3. Solved arrangement — West to east: H (faces south); P (faces north); M (faces north); C (faces north); F (faces north); B (faces south).
4. B faces south; from B's own right-left, P is fourth to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Use the reference person's facing, not the viewer's.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-054 · L2 · medium · Linear row — facing both directions · foundation

Six persons – B, C, F, H, M and P – sit in a straight row. Some of them face north and the others face south.

- C faces north.
- M sits second to the left of F.
- Exactly four persons face north.
- H sits immediately to the left of P.
- F sits second to the right of M.
- M sits immediately to the right of P.
- F sits immediately to the right of C.
- H sits at one of the extreme ends.

How many persons sit between B and H?

- **A.** Three  _(error: counted one short)_
- **B.** Four ✅
- **C.** Five  _(error: counted one of the two named persons)_
- **D.** Six  _(error: counted both named persons)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'H sits at one of the extreme ends.'; then place the others by elimination.
3. Solved arrangement — West to east: H (faces south); P (faces north); M (faces north); C (faces north); F (faces north); B (faces south).
4. 4 person(s) sit strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-055 · L2 · medium · Linear row — facing both directions · foundation

Six persons – B, C, F, H, M and P – sit in a straight row. Some of them face north and the others face south.

- C faces north.
- M sits second to the left of F.
- Exactly four persons face north.
- H sits immediately to the left of P.
- F sits second to the right of M.
- M sits immediately to the right of P.
- F sits immediately to the right of C.
- H sits at one of the extreme ends.

Who sits immediately to the left of H?

- **A.** B  _(error: not at that position)_
- **B.** C  _(error: not at that position)_
- **C.** P ✅
- **D.** M  _(error: counted one place off)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'H sits at one of the extreme ends.'; then place the others by elimination.
3. Solved arrangement — West to east: H (faces south); P (faces north); M (faces north); C (faces north); F (faces north); B (faces south).
4. H faces south, so H's left is towards the east; counting 1 place(s) that way gives P.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-056 · L2 · medium · Linear row — facing both directions · foundation

Six persons – B, C, F, H, M and P – sit in a straight row. Some of them face north and the others face south.

- C faces north.
- M sits second to the left of F.
- Exactly four persons face north.
- H sits immediately to the left of P.
- F sits second to the right of M.
- M sits immediately to the right of P.
- F sits immediately to the right of C.
- H sits at one of the extreme ends.

Who sit at the two extreme ends of the row?

- **A.** H and B ✅
- **B.** P and B  _(error: one person taken from the second position)_
- **C.** P and F  _(error: second-from-end persons)_
- **D.** H and F  _(error: one person taken from the second position)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'H sits at one of the extreme ends.'; then place the others by elimination.
3. Solved arrangement — West to east: H (faces south); P (faces north); M (faces north); C (faces north); F (faces north); B (faces south).
4. Extreme ends: H and B.

**Formula:** Unique arrangement by case elimination  
**Trap:** Ends are fixed by the solved order, whatever the facings.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-057 · L2 · medium · Linear row — facing both directions · officer

Six persons – N, P, R, S, T and V – sit in a straight row. Some of them face north and the others face south. Each of them plays a different game among Chess, Football, Hockey, Kabaddi, Tennis and Volleyball.

- T does not play Volleyball.
- The one who plays Chess sits second to the left of T.
- P does not play Kabaddi.
- Both immediate neighbours of the one who plays Hockey face north.
- Only four persons sit between P and T.
- T sits immediately to the left of S.
- R sits immediately to the right of the one who plays Football.
- V sits immediately to the left of the one who plays Kabaddi.
- N sits third to the left of P.
- Exactly four persons face north.

Who sits second to the right of the one who plays Hockey?

- **A.** N  _(error: counted one place off)_
- **B.** R ✅
- **C.** P  _(error: not at that position)_
- **D.** V  _(error: counted one place off)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns × 720 sport assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between P and T.'; then place the others by elimination.
3. Solved arrangement — West to east: P (faces south, Volleyball); V (faces north, Football); R (faces north, Kabaddi); N (faces north, Chess); S (faces south, Hockey); T (faces north, Tennis).
4. S faces south, so S's right is towards the west; counting 2 place(s) that way gives R.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-058 · L2 · medium · Linear row — facing both directions · officer

Six persons – N, P, R, S, T and V – sit in a straight row. Some of them face north and the others face south. Each of them plays a different game among Chess, Football, Hockey, Kabaddi, Tennis and Volleyball.

- T does not play Volleyball.
- The one who plays Chess sits second to the left of T.
- P does not play Kabaddi.
- Both immediate neighbours of the one who plays Hockey face north.
- Only four persons sit between P and T.
- T sits immediately to the left of S.
- R sits immediately to the right of the one who plays Football.
- V sits immediately to the left of the one who plays Kabaddi.
- N sits third to the left of P.
- Exactly four persons face north.

Who sits immediately to the right of S?

- **A.** P  _(error: not at that position)_
- **B.** T  _(error: treated S as facing north (viewer's right))_
- **C.** N ✅
- **D.** R  _(error: counted one place off)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns × 720 sport assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between P and T.'; then place the others by elimination.
3. Solved arrangement — West to east: P (faces south, Volleyball); V (faces north, Football); R (faces north, Kabaddi); N (faces north, Chess); S (faces south, Hockey); T (faces north, Tennis).
4. S faces south, so S's right is towards the west; counting 1 place(s) that way gives N.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-059 · L2 · medium · Linear row — facing both directions · officer

Six persons – N, P, R, S, T and V – sit in a straight row. Some of them face north and the others face south. Each of them plays a different game among Chess, Football, Hockey, Kabaddi, Tennis and Volleyball.

- T does not play Volleyball.
- The one who plays Chess sits second to the left of T.
- P does not play Kabaddi.
- Both immediate neighbours of the one who plays Hockey face north.
- Only four persons sit between P and T.
- T sits immediately to the left of S.
- R sits immediately to the right of the one who plays Football.
- V sits immediately to the left of the one who plays Kabaddi.
- N sits third to the left of P.
- Exactly four persons face north.

How many persons face north?

- **A.** Four ✅
- **B.** Three  _(error: off by one)_
- **C.** Five  _(error: off by one)_
- **D.** Two  _(error: counted south-facing persons)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns × 720 sport assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between P and T.'; then place the others by elimination.
3. Solved arrangement — West to east: P (faces south, Volleyball); V (faces north, Football); R (faces north, Kabaddi); N (faces north, Chess); S (faces south, Hockey); T (faces north, Tennis).
4. North-facing: N, R, T, V.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every person's facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-060 · L2 · medium · Linear row — facing both directions · officer

Six persons – N, P, R, S, T and V – sit in a straight row. Some of them face north and the others face south. Each of them plays a different game among Chess, Football, Hockey, Kabaddi, Tennis and Volleyball.

- T does not play Volleyball.
- The one who plays Chess sits second to the left of T.
- P does not play Kabaddi.
- Both immediate neighbours of the one who plays Hockey face north.
- Only four persons sit between P and T.
- T sits immediately to the left of S.
- R sits immediately to the right of the one who plays Football.
- V sits immediately to the left of the one who plays Kabaddi.
- N sits third to the left of P.
- Exactly four persons face north.

Which game does S play?

- **A.** Kabaddi  _(error: attribute of R)_
- **B.** Tennis  _(error: attribute of T, a neighbour of S)_
- **C.** Chess  _(error: attribute of N, a neighbour of S)_
- **D.** Hockey ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 62 facing patterns × 720 sport assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between P and T.'; then place the others by elimination.
3. Solved arrangement — West to east: P (faces south, Volleyball); V (faces north, Football); R (faces north, Kabaddi); N (faces north, Chess); S (faces south, Hockey); T (faces north, Tennis).
4. S plays Hockey in the solved arrangement.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the attribute off the solved arrangement, not off the nearest clue that mentions it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-061 · L2 · medium · Linear row — facing both directions · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row. Some of them face north and the others face south.

- F faces south.
- P sits immediately to the left of A.
- J sits immediately to the left of F.
- F and J face opposite directions.
- J sits adjacent to S.
- J and S face opposite directions.
- J and P face the same direction.
- F sits immediately to the right of V.
- P sits third to the right of F.
- Only four persons sit between J and M.
- A and M face opposite directions.

Who sits second to the left of F?

- **A.** S ✅
- **B.** J  _(error: counted one place off)_
- **C.** A  _(error: treated F as facing north (viewer's left))_
- **D.** M  _(error: not at that position)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between J and M.' and 'J sits adjacent to S.'; then place the others by elimination.
3. Solved arrangement — West to east: M (faces south); P (faces north); A (faces north); V (faces north); F (faces south); J (faces north); S (faces south).
4. F faces south, so F's left is towards the east; counting 2 place(s) that way gives S.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-062 · L2 · medium · Linear row — facing both directions · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row. Some of them face north and the others face south.

- F faces south.
- P sits immediately to the left of A.
- J sits immediately to the left of F.
- F and J face opposite directions.
- J sits adjacent to S.
- J and S face opposite directions.
- J and P face the same direction.
- F sits immediately to the right of V.
- P sits third to the right of F.
- Only four persons sit between J and M.
- A and M face opposite directions.

Which one of these statements is correct?

- **A.** F sits immediately to the left of J. ✅
- **B.** Only five persons sit between F and J.  _(error: false in the solved arrangement)_
- **C.** Only four persons sit between A and M.  _(error: false in the solved arrangement)_
- **D.** A sits immediately to the left of M.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between J and M.' and 'J sits adjacent to S.'; then place the others by elimination.
3. Solved arrangement — West to east: M (faces south); P (faces north); A (faces north); V (faces north); F (faces south); J (faces north); S (faces south).
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-063 · L2 · medium · Linear row — facing both directions · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row. Some of them face north and the others face south.

- F faces south.
- P sits immediately to the left of A.
- J sits immediately to the left of F.
- F and J face opposite directions.
- J sits adjacent to S.
- J and S face opposite directions.
- J and P face the same direction.
- F sits immediately to the right of V.
- P sits third to the right of F.
- Only four persons sit between J and M.
- A and M face opposite directions.

What is the position of A with respect to J?

- **A.** Second to the left  _(error: counted one place short)_
- **B.** Third to the left ✅
- **C.** Fourth to the left  _(error: counted one place extra)_
- **D.** Third to the right  _(error: measured from the viewer's side / reversed)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between J and M.' and 'J sits adjacent to S.'; then place the others by elimination.
3. Solved arrangement — West to east: M (faces south); P (faces north); A (faces north); V (faces north); F (faces south); J (faces north); S (faces south).
4. J faces north; from J's own right-left, A is third to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Use the reference person's facing, not the viewer's.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-064 · L2 · medium · Linear row — facing both directions · officer

Seven persons – A, F, J, M, P, S and V – sit in a straight row. Some of them face north and the others face south.

- F faces south.
- P sits immediately to the left of A.
- J sits immediately to the left of F.
- F and J face opposite directions.
- J sits adjacent to S.
- J and S face opposite directions.
- J and P face the same direction.
- F sits immediately to the right of V.
- P sits third to the right of F.
- Only four persons sit between J and M.
- A and M face opposite directions.

How many persons sit between J and M?

- **A.** Four ✅
- **B.** Five  _(error: counted one of the two named persons)_
- **C.** Three  _(error: counted one short)_
- **D.** Six  _(error: counted both named persons)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between J and M.' and 'J sits adjacent to S.'; then place the others by elimination.
3. Solved arrangement — West to east: M (faces south); P (faces north); A (faces north); V (faces north); F (faces south); J (faces north); S (faces south).
4. 4 person(s) sit strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-065 · L3 · hard · Linear row — facing both directions · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row. Some of them face north and the others face south. Each of them is from a different city among Agra, Bhopal, Chennai, Indore, Jaipur, Kochi and Patna.

- K faces north.
- The one from Jaipur sits immediately to the left of C.
- G sits third to the right of D.
- The one from Patna sits second to the right of J.
- D and G face opposite directions.
- J is not from Indore.
- G faces north.
- D is not from Kochi.
- L faces north.
- D sits adjacent to L.
- G sits immediately to the right of J.
- Exactly five persons face north.
- K is not from Chennai.
- The one from Chennai sits immediately to the right of D.
- F is not from Patna.
- D sits adjacent to K.
- F is not from Indore.
- D is not from Indore.
- K does not sit at either extreme end.
- D and the one from Bhopal face opposite directions.

Who is from Bhopal?

- **A.** K  _(error: no clue links this person to that attribute)_
- **B.** D  _(error: no clue links this person to that attribute)_
- **C.** J ✅
- **D.** G  _(error: neighbour of the correct person)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns × 5,040 city assignments leaves exactly one arrangement that satisfies all 20 conditions.
2. Start from the most restrictive position clue(s): 'D sits adjacent to K.' and 'D sits adjacent to L.'; then place the others by elimination.
3. Solved arrangement — West to east: J (faces north, Bhopal); G (faces north, Jaipur); C (faces north, Patna); L (faces north, Chennai); D (faces south, Agra); K (faces north, Indore); F (faces south, Kochi).
4. J is from Bhopal.

**Formula:** Unique arrangement by case elimination  
**Trap:** Attribute clues often name the attribute, not the person; resolve them only after positions are fixed.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-066 · L3 · hard · Linear row — facing both directions · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row. Some of them face north and the others face south. Each of them is from a different city among Agra, Bhopal, Chennai, Indore, Jaipur, Kochi and Patna.

- K faces north.
- The one from Jaipur sits immediately to the left of C.
- G sits third to the right of D.
- The one from Patna sits second to the right of J.
- D and G face opposite directions.
- J is not from Indore.
- G faces north.
- D is not from Kochi.
- L faces north.
- D sits adjacent to L.
- G sits immediately to the right of J.
- Exactly five persons face north.
- K is not from Chennai.
- The one from Chennai sits immediately to the right of D.
- F is not from Patna.
- D sits adjacent to K.
- F is not from Indore.
- D is not from Indore.
- K does not sit at either extreme end.
- D and the one from Bhopal face opposite directions.

Who sits immediately to the right of D?

- **A.** F  _(error: not at that position)_
- **B.** C  _(error: counted one place off)_
- **C.** L ✅
- **D.** K  _(error: treated D as facing north (viewer's right))_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns × 5,040 city assignments leaves exactly one arrangement that satisfies all 20 conditions.
2. Start from the most restrictive position clue(s): 'D sits adjacent to K.' and 'D sits adjacent to L.'; then place the others by elimination.
3. Solved arrangement — West to east: J (faces north, Bhopal); G (faces north, Jaipur); C (faces north, Patna); L (faces north, Chennai); D (faces south, Agra); K (faces north, Indore); F (faces south, Kochi).
4. D faces south, so D's right is towards the west; counting 1 place(s) that way gives L.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-067 · L3 · hard · Linear row — facing both directions · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row. Some of them face north and the others face south. Each of them is from a different city among Agra, Bhopal, Chennai, Indore, Jaipur, Kochi and Patna.

- K faces north.
- The one from Jaipur sits immediately to the left of C.
- G sits third to the right of D.
- The one from Patna sits second to the right of J.
- D and G face opposite directions.
- J is not from Indore.
- G faces north.
- D is not from Kochi.
- L faces north.
- D sits adjacent to L.
- G sits immediately to the right of J.
- Exactly five persons face north.
- K is not from Chennai.
- The one from Chennai sits immediately to the right of D.
- F is not from Patna.
- D sits adjacent to K.
- F is not from Indore.
- D is not from Indore.
- K does not sit at either extreme end.
- D and the one from Bhopal face opposite directions.

Which one of these statements is incorrect?

- **A.** D sits second to the left of C. ✅
- **B.** F and G face opposite directions.  _(error: this statement is true in the solved arrangement)_
- **C.** The one from Chennai faces north.  _(error: this statement is true in the solved arrangement)_
- **D.** G sits second to the left of L.  _(error: this statement is true in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns × 5,040 city assignments leaves exactly one arrangement that satisfies all 20 conditions.
2. Start from the most restrictive position clue(s): 'D sits adjacent to K.' and 'D sits adjacent to L.'; then place the others by elimination.
3. Solved arrangement — West to east: J (faces north, Bhopal); G (faces north, Jaipur); C (faces north, Patna); L (faces north, Chennai); D (faces south, Agra); K (faces north, Indore); F (faces south, Kochi).
4. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-068 · L3 · hard · Linear row — facing both directions · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row. Some of them face north and the others face south. Each of them is from a different city among Agra, Bhopal, Chennai, Indore, Jaipur, Kochi and Patna.

- K faces north.
- The one from Jaipur sits immediately to the left of C.
- G sits third to the right of D.
- The one from Patna sits second to the right of J.
- D and G face opposite directions.
- J is not from Indore.
- G faces north.
- D is not from Kochi.
- L faces north.
- D sits adjacent to L.
- G sits immediately to the right of J.
- Exactly five persons face north.
- K is not from Chennai.
- The one from Chennai sits immediately to the right of D.
- F is not from Patna.
- D sits adjacent to K.
- F is not from Indore.
- D is not from Indore.
- K does not sit at either extreme end.
- D and the one from Bhopal face opposite directions.

How many persons face north?

- **A.** Five ✅
- **B.** Four  _(error: off by one)_
- **C.** Six  _(error: off by one)_
- **D.** Two  _(error: counted south-facing persons)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns × 5,040 city assignments leaves exactly one arrangement that satisfies all 20 conditions.
2. Start from the most restrictive position clue(s): 'D sits adjacent to K.' and 'D sits adjacent to L.'; then place the others by elimination.
3. Solved arrangement — West to east: J (faces north, Bhopal); G (faces north, Jaipur); C (faces north, Patna); L (faces north, Chennai); D (faces south, Agra); K (faces north, Indore); F (faces south, Kochi).
4. North-facing: C, G, J, K, L.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every person's facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-069 · L3 · hard · Linear row — facing both directions · officer

Seven persons – N, P, R, S, T, V and W – sit in a straight row. Some of them face north and the others face south.

- V sits immediately to the right of T.
- P faces north.
- N sits immediately to the left of S.
- V sits third to the left of R.
- S sits third to the right of W.
- The immediate neighbours of R face opposite directions.
- P and V face the same direction.
- N and T face the same direction.
- W sits second to the right of P.

What is the position of W with respect to N?

- **A.** Third to the right  _(error: counted one place short)_
- **B.** Fifth to the right  _(error: counted one place extra)_
- **C.** Fourth to the right ✅
- **D.** Fourth to the left  _(error: measured from the viewer's side / reversed)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Solved arrangement — West to east: N (faces north); S (faces north); P (faces north); R (faces south); W (faces south); T (faces north); V (faces north).
3. N faces north; from N's own right-left, W is fourth to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Use the reference person's facing, not the viewer's.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-070 · L3 · hard · Linear row — facing both directions · officer

Seven persons – N, P, R, S, T, V and W – sit in a straight row. Some of them face north and the others face south.

- V sits immediately to the right of T.
- P faces north.
- N sits immediately to the left of S.
- V sits third to the left of R.
- S sits third to the right of W.
- The immediate neighbours of R face opposite directions.
- P and V face the same direction.
- N and T face the same direction.
- W sits second to the right of P.

How many persons sit between V and W?

- **A.** One ✅
- **B.** Two  _(error: counted one of the two named persons)_
- **C.** Three  _(error: counted both named persons)_
- **D.** Four  _(error: miscounted)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Solved arrangement — West to east: N (faces north); S (faces north); P (faces north); R (faces south); W (faces south); T (faces north); V (faces north).
3. 1 person(s) sit strictly between them.

**Formula:** Unique arrangement by case elimination  
**Trap:** 'Between' excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-071 · L3 · hard · Linear row — facing both directions · officer

Seven persons – N, P, R, S, T, V and W – sit in a straight row. Some of them face north and the others face south.

- V sits immediately to the right of T.
- P faces north.
- N sits immediately to the left of S.
- V sits third to the left of R.
- S sits third to the right of W.
- The immediate neighbours of R face opposite directions.
- P and V face the same direction.
- N and T face the same direction.
- W sits second to the right of P.

Which one of these statements is correct?

- **A.** R sits at one of the extreme ends.  _(error: false in the solved arrangement)_
- **B.** Exactly five persons face north. ✅
- **C.** Exactly three persons face north.  _(error: false in the solved arrangement)_
- **D.** P and S face opposite directions.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Solved arrangement — West to east: N (faces north); S (faces north); P (faces north); R (faces south); W (faces south); T (faces north); V (faces north).
3. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-072 · L3 · hard · Linear row — facing both directions · officer

Seven persons – N, P, R, S, T, V and W – sit in a straight row. Some of them face north and the others face south.

- V sits immediately to the right of T.
- P faces north.
- N sits immediately to the left of S.
- V sits third to the left of R.
- S sits third to the right of W.
- The immediate neighbours of R face opposite directions.
- P and V face the same direction.
- N and T face the same direction.
- W sits second to the right of P.

Who sits immediately to the right of W?

- **A.** R ✅
- **B.** N  _(error: not at that position)_
- **C.** P  _(error: counted one place off)_
- **D.** T  _(error: treated W as facing north (viewer's right))_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Solved arrangement — West to east: N (faces north); S (faces north); P (faces north); R (faces south); W (faces south); T (faces north); V (faces north).
3. W faces south, so W's right is towards the west; counting 1 place(s) that way gives R.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-073 · L3 · hard · Linear row — facing both directions · officer

Eight persons – A, F, J, M, P, S, V and Y – sit in a straight row. Some of them face north and the others face south.

- The immediate neighbours of V face opposite directions.
- J sits adjacent to S.
- F sits second to the left of S.
- P sits second to the right of Y.
- V sits second to the left of F.
- M faces north.
- Both immediate neighbours of Y face north.
- J sits third to the left of A.
- The immediate neighbours of F face opposite directions.
- Only five persons sit between A and V.

Who sits second to the right of Y?

- **A.** P ✅
- **B.** V  _(error: counted one place off)_
- **C.** A  _(error: not at that position)_
- **D.** J  _(error: treated Y as facing north (viewer's right))_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'Only five persons sit between A and V.' and 'J sits adjacent to S.'; then place the others by elimination.
3. Solved arrangement — West to east: P (faces north); V (faces north); Y (faces south); F (faces north); J (faces north); S (faces north); M (faces north); A (faces north).
4. Y faces south, so Y's right is towards the west; counting 2 place(s) that way gives P.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-074 · L3 · hard · Linear row — facing both directions · officer

Eight persons – A, F, J, M, P, S, V and Y – sit in a straight row. Some of them face north and the others face south.

- The immediate neighbours of V face opposite directions.
- J sits adjacent to S.
- F sits second to the left of S.
- P sits second to the right of Y.
- V sits second to the left of F.
- M faces north.
- Both immediate neighbours of Y face north.
- J sits third to the left of A.
- The immediate neighbours of F face opposite directions.
- Only five persons sit between A and V.

What is the position of M with respect to A?

- **A.** Second to the left  _(error: counted one place extra)_
- **B.** Immediately to the right  _(error: measured from the viewer's side / reversed)_
- **C.** Immediately to the left ✅
- **D.** Second to the right  _(error: reversed and off by one)_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'Only five persons sit between A and V.' and 'J sits adjacent to S.'; then place the others by elimination.
3. Solved arrangement — West to east: P (faces north); V (faces north); Y (faces south); F (faces north); J (faces north); S (faces north); M (faces north); A (faces north).
4. A faces north; from A's own right-left, M is immediately to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Use the reference person's facing, not the viewer's.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-075 · L3 · hard · Linear row — facing both directions · officer

Eight persons – A, F, J, M, P, S, V and Y – sit in a straight row. Some of them face north and the others face south.

- The immediate neighbours of V face opposite directions.
- J sits adjacent to S.
- F sits second to the left of S.
- P sits second to the right of Y.
- V sits second to the left of F.
- M faces north.
- Both immediate neighbours of Y face north.
- J sits third to the left of A.
- The immediate neighbours of F face opposite directions.
- Only five persons sit between A and V.

How many persons face north?

- **A.** Six  _(error: off by one)_
- **B.** Seven ✅
- **C.** One  _(error: counted south-facing persons)_
- **D.** Eight  _(error: off by one)_

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'Only five persons sit between A and V.' and 'J sits adjacent to S.'; then place the others by elimination.
3. Solved arrangement — West to east: P (faces north); V (faces north); Y (faces south); F (faces north); J (faces north); S (faces north); M (faces north); A (faces north).
4. North-facing: A, F, J, M, P, S, V.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every person's facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-076 · L3 · hard · Linear row — facing both directions · officer

Eight persons – A, F, J, M, P, S, V and Y – sit in a straight row. Some of them face north and the others face south.

- The immediate neighbours of V face opposite directions.
- J sits adjacent to S.
- F sits second to the left of S.
- P sits second to the right of Y.
- V sits second to the left of F.
- M faces north.
- Both immediate neighbours of Y face north.
- J sits third to the left of A.
- The immediate neighbours of F face opposite directions.
- Only five persons sit between A and V.

Which one of these statements is correct?

- **A.** F sits immediately to the left of S.  _(error: false in the solved arrangement)_
- **B.** V sits at one of the extreme ends.  _(error: false in the solved arrangement)_
- **C.** Only six persons sit between F and Y.  _(error: false in the solved arrangement)_
- **D.** P sits at one of the extreme ends. ✅

**Working**

1. Exhaustive enumeration over 40,320 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'Only five persons sit between A and V.' and 'J sits adjacent to S.'; then place the others by elimination.
3. Solved arrangement — West to east: P (faces north); V (faces north); Y (faces south); F (faces north); J (faces north); S (faces north); M (faces north); A (faces north).
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-077 · L4 · hard · Linear row — facing both directions · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row. Some of them face north and the others face south. Each of them works in a different department among Admin, Audit, Finance, HR, IT, Marketing and Sales.

- C faces south.
- G sits immediately to the left of D.
- The one who works in Finance sits immediately to the right of L.
- D faces north.
- The one who works in Sales and the one who works in HR face the same direction.
- F sits third to the right of J.
- The one who works in Sales sits second to the left of K.
- F and J face the same direction.
- The one who works in Marketing sits third to the left of the one who works in HR.
- J sits immediately to the right of K.
- The one who works in Audit sits second to the right of F.
- Only four persons sit between D and J.
- The one who works in Admin sits immediately to the left of K.

Who sits second to the right of the one who works in Marketing?

- **A.** J  _(error: counted one place off)_
- **B.** C  _(error: not at that position)_
- **C.** F  _(error: treated K as facing north (viewer's right))_
- **D.** L ✅

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns × 5,040 dept assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between D and J.'; then place the others by elimination.
3. Solved arrangement — West to east: L (faces north, IT); J (faces north, Finance); K (faces south, Marketing); C (faces south, Admin); F (faces north, Sales); G (faces north, HR); D (faces north, Audit).
4. K faces south, so K's right is towards the west; counting 2 place(s) that way gives L.

**Formula:** Unique arrangement by case elimination  
**Trap:** Right and left are taken from the reference person's own facing; a south-facing person's right is the viewer's left.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-078 · L4 · hard · Linear row — facing both directions · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row. Some of them face north and the others face south. Each of them works in a different department among Admin, Audit, Finance, HR, IT, Marketing and Sales.

- C faces south.
- G sits immediately to the left of D.
- The one who works in Finance sits immediately to the right of L.
- D faces north.
- The one who works in Sales and the one who works in HR face the same direction.
- F sits third to the right of J.
- The one who works in Sales sits second to the left of K.
- F and J face the same direction.
- The one who works in Marketing sits third to the left of the one who works in HR.
- J sits immediately to the right of K.
- The one who works in Audit sits second to the right of F.
- Only four persons sit between D and J.
- The one who works in Admin sits immediately to the left of K.

Who works in HR?

- **A.** D  _(error: neighbour of the correct person)_
- **B.** G ✅
- **C.** C  _(error: no clue links this person to that attribute)_
- **D.** F  _(error: neighbour of the correct person)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns × 5,040 dept assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between D and J.'; then place the others by elimination.
3. Solved arrangement — West to east: L (faces north, IT); J (faces north, Finance); K (faces south, Marketing); C (faces south, Admin); F (faces north, Sales); G (faces north, HR); D (faces north, Audit).
4. G works in HR.

**Formula:** Unique arrangement by case elimination  
**Trap:** Attribute clues often name the attribute, not the person; resolve them only after positions are fixed.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-079 · L4 · hard · Linear row — facing both directions · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row. Some of them face north and the others face south. Each of them works in a different department among Admin, Audit, Finance, HR, IT, Marketing and Sales.

- C faces south.
- G sits immediately to the left of D.
- The one who works in Finance sits immediately to the right of L.
- D faces north.
- The one who works in Sales and the one who works in HR face the same direction.
- F sits third to the right of J.
- The one who works in Sales sits second to the left of K.
- F and J face the same direction.
- The one who works in Marketing sits third to the left of the one who works in HR.
- J sits immediately to the right of K.
- The one who works in Audit sits second to the right of F.
- Only four persons sit between D and J.
- The one who works in Admin sits immediately to the left of K.

Which one of these statements is incorrect?

- **A.** F and K face opposite directions.  _(error: this statement is true in the solved arrangement)_
- **B.** J sits second to the right of F. ✅
- **C.** L sits second to the right of K.  _(error: this statement is true in the solved arrangement)_
- **D.** D sits at one of the extreme ends.  _(error: this statement is true in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns × 5,040 dept assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between D and J.'; then place the others by elimination.
3. Solved arrangement — West to east: L (faces north, IT); J (faces north, Finance); K (faces south, Marketing); C (faces south, Admin); F (faces north, Sales); G (faces north, HR); D (faces north, Audit).
4. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-080 · L4 · hard · Linear row — facing both directions · officer

Seven persons – C, D, F, G, J, K and L – sit in a straight row. Some of them face north and the others face south. Each of them works in a different department among Admin, Audit, Finance, HR, IT, Marketing and Sales.

- C faces south.
- G sits immediately to the left of D.
- The one who works in Finance sits immediately to the right of L.
- D faces north.
- The one who works in Sales and the one who works in HR face the same direction.
- F sits third to the right of J.
- The one who works in Sales sits second to the left of K.
- F and J face the same direction.
- The one who works in Marketing sits third to the left of the one who works in HR.
- J sits immediately to the right of K.
- The one who works in Audit sits second to the right of F.
- Only four persons sit between D and J.
- The one who works in Admin sits immediately to the left of K.

What is the position of C with respect to D?

- **A.** Fourth to the left  _(error: counted one place extra)_
- **B.** Second to the left  _(error: counted one place short)_
- **C.** Third to the left ✅
- **D.** Third to the right  _(error: measured from the viewer's side / reversed)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 126 facing patterns × 5,040 dept assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'Only four persons sit between D and J.'; then place the others by elimination.
3. Solved arrangement — West to east: L (faces north, IT); J (faces north, Finance); K (faces south, Marketing); C (faces south, Admin); F (faces north, Sales); G (faces north, HR); D (faces north, Audit).
4. D faces north; from D's own right-left, C is third to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Use the reference person's facing, not the viewer's.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-081 · L1 · easy · Circular arrangement — facing centre · foundation

Five persons – N, P, R, S and T – sit around a circular table, all facing the centre.

- T sits second to the right of R.
- N sits second to the right of P.
- R sits immediately to the right of P.

Who sits second to the left of T?

- **A.** R ✅
- **B.** S  _(error: not at that seat)_
- **C.** P  _(error: direction reversed)_
- **D.** N  _(error: counted one seat short)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'N sits second to the right of P.' and 'R sits immediately to the right of P.'; then place the others by elimination.
3. Solved arrangement — Clockwise from N: N; R; P; S; T.
4. T faces the centre, so T's left runs clockwise; 2 seat(s) that way is R.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-082 · L1 · easy · Circular arrangement — facing centre · foundation

Five persons – N, P, R, S and T – sit around a circular table, all facing the centre.

- T sits second to the right of R.
- N sits second to the right of P.
- R sits immediately to the right of P.

What is the position of N with respect to R?

- **A.** Immediately to the left  _(error: direction reversed)_
- **B.** Second to the left  _(error: reversed and off by one)_
- **C.** Immediately to the right ✅
- **D.** Second to the right  _(error: counted one seat extra)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'N sits second to the right of P.' and 'R sits immediately to the right of P.'; then place the others by elimination.
3. Solved arrangement — Clockwise from N: N; R; P; S; T.
4. R faces the centre; counted from R's own right/left, N is immediately to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-083 · L1 · easy · Circular arrangement — facing centre · foundation

Five persons – N, P, R, S and T – sit around a circular table, all facing the centre.

- T sits second to the right of R.
- N sits second to the right of P.
- R sits immediately to the right of P.

Which one of these statements is correct?

- **A.** T sits second to the left of S.  _(error: false in the solved arrangement)_
- **B.** N sits second to the left of S. ✅
- **C.** P sits second to the right of R.  _(error: false in the solved arrangement)_
- **D.** R is an immediate neighbour of S.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'N sits second to the right of P.' and 'R sits immediately to the right of P.'; then place the others by elimination.
3. Solved arrangement — Clockwise from N: N; R; P; S; T.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-084 · L1 · easy · Circular arrangement — facing centre · foundation

Five persons – N, P, R, S and T – sit around a circular table, all facing the centre.

- T sits second to the right of R.
- N sits second to the right of P.
- R sits immediately to the right of P.

Who sits second to the left of P?

- **A.** N  _(error: direction reversed)_
- **B.** T ✅
- **C.** R  _(error: not at that seat)_
- **D.** S  _(error: counted one seat short)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'N sits second to the right of P.' and 'R sits immediately to the right of P.'; then place the others by elimination.
3. Solved arrangement — Clockwise from N: N; R; P; S; T.
4. P faces the centre, so P's left runs clockwise; 2 seat(s) that way is T.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-085 · L1 · easy · Circular arrangement — facing centre · foundation

Five persons – D, G, J, L and N – sit around a circular table, all facing the centre.

- D sits second to the right of L.
- D sits second to the left of G.
- L sits second to the right of N.

What is the position of D with respect to L?

- **A.** Second to the right ✅
- **B.** Second to the left  _(error: direction reversed)_
- **C.** Immediately to the right  _(error: counted one seat short)_
- **D.** Third to the right  _(error: counted one seat extra)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the left of G.' and 'D sits second to the right of L.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D; J; L; G; N.
4. L faces the centre; counted from L's own right/left, D is second to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-086 · L1 · easy · Circular arrangement — facing centre · foundation

Five persons – D, G, J, L and N – sit around a circular table, all facing the centre.

- D sits second to the right of L.
- D sits second to the left of G.
- L sits second to the right of N.

Who sits second to the left of N?

- **A.** G  _(error: not at that seat)_
- **B.** L  _(error: direction reversed)_
- **C.** J ✅
- **D.** D  _(error: counted one seat short)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the left of G.' and 'D sits second to the right of L.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D; J; L; G; N.
4. N faces the centre, so N's left runs clockwise; 2 seat(s) that way is J.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-087 · L1 · easy · Circular arrangement — facing centre · foundation

Five persons – D, G, J, L and N – sit around a circular table, all facing the centre.

- D sits second to the right of L.
- D sits second to the left of G.
- L sits second to the right of N.

Which one of these statements is correct?

- **A.** G sits second to the left of D.  _(error: false in the solved arrangement)_
- **B.** L is an immediate neighbour of N.  _(error: false in the solved arrangement)_
- **C.** N sits second to the left of L. ✅
- **D.** G sits second to the right of N.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the left of G.' and 'D sits second to the right of L.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D; J; L; G; N.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-088 · L1 · easy · Circular arrangement — facing centre · foundation

Five persons – D, G, J, L and N – sit around a circular table, all facing the centre.

- D sits second to the right of L.
- D sits second to the left of G.
- L sits second to the right of N.

Who sits immediately to the right of G?

- **A.** N  _(error: direction reversed)_
- **B.** L ✅
- **C.** J  _(error: counted one seat too far)_
- **D.** D  _(error: not at that seat)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the left of G.' and 'D sits second to the right of L.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D; J; L; G; N.
4. G faces the centre, so G's right runs anticlockwise; 1 seat(s) that way is L.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-089 · L2 · medium · Circular arrangement — facing centre · foundation

Six persons – B, C, F, H, M and P – sit around a circular table, all facing the centre.

- H sits immediately to the right of M.
- M sits second to the right of B.
- P sits second to the left of F.

Who sits opposite C?

- **A.** B  _(error: seat next to the opposite seat)_
- **B.** M  _(error: seat next to the opposite seat)_
- **C.** H  _(error: not opposite)_
- **D.** F ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'H sits immediately to the right of M.' and 'M sits second to the right of B.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B; P; C; H; M; F.
4. The seat 3 places away from C in either direction is F's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-090 · L2 · medium · Circular arrangement — facing centre · foundation

Six persons – B, C, F, H, M and P – sit around a circular table, all facing the centre.

- H sits immediately to the right of M.
- M sits second to the right of B.
- P sits second to the left of F.

Who sits second to the right of C?

- **A.** B ✅
- **B.** P  _(error: counted one seat short)_
- **C.** M  _(error: direction reversed)_
- **D.** F  _(error: counted one seat too far)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'H sits immediately to the right of M.' and 'M sits second to the right of B.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B; P; C; H; M; F.
4. C faces the centre, so C's right runs anticlockwise; 2 seat(s) that way is B.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-091 · L2 · medium · Circular arrangement — facing centre · foundation

Six persons – B, C, F, H, M and P – sit around a circular table, all facing the centre.

- H sits immediately to the right of M.
- M sits second to the right of B.
- P sits second to the left of F.

How many persons sit between P and C when counted from the right of P?

- **A.** Three  _(error: counted one short)_
- **B.** None  _(error: counted from the other side)_
- **C.** Five  _(error: counted one named person)_
- **D.** Four ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'H sits immediately to the right of M.' and 'M sits second to the right of B.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B; P; C; H; M; F.
4. Moving to P's right, 4 person(s) are passed before reaching C.

**Formula:** Unique arrangement by case elimination  
**Trap:** The count depends on the side; the other side gives n − 2 − m.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-092 · L2 · medium · Circular arrangement — facing centre · foundation

Six persons – B, C, F, H, M and P – sit around a circular table, all facing the centre.

- H sits immediately to the right of M.
- M sits second to the right of B.
- P sits second to the left of F.

What is the position of H with respect to M?

- **A.** Second to the left  _(error: reversed and off by one)_
- **B.** Second to the right  _(error: counted one seat extra)_
- **C.** Immediately to the right ✅
- **D.** Immediately to the left  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'H sits immediately to the right of M.' and 'M sits second to the right of B.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B; P; C; H; M; F.
4. M faces the centre; counted from M's own right/left, H is immediately to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-093 · L2 · medium · Circular arrangement — facing centre · foundation

Six persons – B, C, F, H, M and P – sit around a circular table, all facing the centre.

- B sits immediately to the left of C.
- Only one person sits between H and P when counted from the right of H.
- F sits second to the right of B.

Who sits immediately to the left of F?

- **A.** C ✅
- **B.** B  _(error: counted one seat too far)_
- **C.** M  _(error: not at that seat)_
- **D.** H  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'B sits immediately to the left of C.' and 'F sits second to the right of B.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B; P; M; H; F; C.
4. F faces the centre, so F's left runs clockwise; 1 seat(s) that way is C.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-094 · L2 · medium · Circular arrangement — facing centre · foundation

Six persons – B, C, F, H, M and P – sit around a circular table, all facing the centre.

- B sits immediately to the left of C.
- Only one person sits between H and P when counted from the right of H.
- F sits second to the right of B.

Who sits opposite B?

- **A.** H ✅
- **B.** F  _(error: seat next to the opposite seat)_
- **C.** M  _(error: seat next to the opposite seat)_
- **D.** C  _(error: not opposite)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'B sits immediately to the left of C.' and 'F sits second to the right of B.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B; P; M; H; F; C.
4. The seat 3 places away from B in either direction is H's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-095 · L2 · medium · Circular arrangement — facing centre · foundation

Six persons – B, C, F, H, M and P – sit around a circular table, all facing the centre.

- B sits immediately to the left of C.
- Only one person sits between H and P when counted from the right of H.
- F sits second to the right of B.

Which one of these statements is correct?

- **A.** C sits immediately to the right of B. ✅
- **B.** F sits immediately to the right of P.  _(error: false in the solved arrangement)_
- **C.** F sits immediately to the left of B.  _(error: false in the solved arrangement)_
- **D.** M is not an immediate neighbour of P.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'B sits immediately to the left of C.' and 'F sits second to the right of B.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B; P; M; H; F; C.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-096 · L2 · medium · Circular arrangement — facing centre · foundation

Six persons – B, C, F, H, M and P – sit around a circular table, all facing the centre.

- B sits immediately to the left of C.
- Only one person sits between H and P when counted from the right of H.
- F sits second to the right of B.

What is the position of F with respect to C?

- **A.** Immediately to the left  _(error: direction reversed)_
- **B.** Second to the right  _(error: counted one seat extra)_
- **C.** Second to the left  _(error: reversed and off by one)_
- **D.** Immediately to the right ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders leaves exactly one arrangement that satisfies all 3 conditions.
2. Start from the most restrictive position clue(s): 'B sits immediately to the left of C.' and 'F sits second to the right of B.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B; P; M; H; F; C.
4. C faces the centre; counted from C's own right/left, F is immediately to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-097 · L2 · medium · Circular arrangement — facing centre · officer

Six persons – D, G, J, L, N and Q – sit around a circular table, all facing the centre. Each of them teaches a different subject among Botany, Chemistry, Civics, History, Physics and Zoology.

- J sits immediately to the right of Q.
- The one who teaches Zoology sits immediately to the left of N.
- The one who teaches History sits immediately to the right of N.
- G sits second to the right of D.
- L does not teach Chemistry.
- D sits second to the right of the one who teaches Civics.
- N teaches Physics.
- Q sits immediately to the right of L.

Who sits immediately to the left of the one who teaches Zoology?

- **A.** G  _(error: not at that seat)_
- **B.** J ✅
- **C.** Q  _(error: counted one seat too far)_
- **D.** N  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 720 subject assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'G sits second to the right of D.' and 'J sits immediately to the right of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D (Zoology); J (Chemistry); Q (Civics); L (Botany); G (History); N (Physics).
4. D faces the centre, so D's left runs clockwise; 1 seat(s) that way is J.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-098 · L2 · medium · Circular arrangement — facing centre · officer

Six persons – D, G, J, L, N and Q – sit around a circular table, all facing the centre. Each of them teaches a different subject among Botany, Chemistry, Civics, History, Physics and Zoology.

- J sits immediately to the right of Q.
- The one who teaches Zoology sits immediately to the left of N.
- The one who teaches History sits immediately to the right of N.
- G sits second to the right of D.
- L does not teach Chemistry.
- D sits second to the right of the one who teaches Civics.
- N teaches Physics.
- Q sits immediately to the right of L.

Who sits opposite J?

- **A.** G ✅
- **B.** D  _(error: not opposite)_
- **C.** N  _(error: seat next to the opposite seat)_
- **D.** L  _(error: seat next to the opposite seat)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 720 subject assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'G sits second to the right of D.' and 'J sits immediately to the right of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D (Zoology); J (Chemistry); Q (Civics); L (Botany); G (History); N (Physics).
4. The seat 3 places away from J in either direction is G's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-099 · L2 · medium · Circular arrangement — facing centre · officer

Six persons – D, G, J, L, N and Q – sit around a circular table, all facing the centre. Each of them teaches a different subject among Botany, Chemistry, Civics, History, Physics and Zoology.

- J sits immediately to the right of Q.
- The one who teaches Zoology sits immediately to the left of N.
- The one who teaches History sits immediately to the right of N.
- G sits second to the right of D.
- L does not teach Chemistry.
- D sits second to the right of the one who teaches Civics.
- N teaches Physics.
- Q sits immediately to the right of L.

Which subject does Q teach?

- **A.** Chemistry  _(error: attribute of J, a neighbour of Q)_
- **B.** Civics ✅
- **C.** Physics  _(error: attribute of N)_
- **D.** Botany  _(error: attribute of L, a neighbour of Q)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 720 subject assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'G sits second to the right of D.' and 'J sits immediately to the right of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D (Zoology); J (Chemistry); Q (Civics); L (Botany); G (History); N (Physics).
4. Q teaches Civics in the solved arrangement.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the attribute off the solved arrangement, not off the nearest clue that mentions it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-100 · L2 · medium · Circular arrangement — facing centre · officer

Six persons – D, G, J, L, N and Q – sit around a circular table, all facing the centre. Each of them teaches a different subject among Botany, Chemistry, Civics, History, Physics and Zoology.

- J sits immediately to the right of Q.
- The one who teaches Zoology sits immediately to the left of N.
- The one who teaches History sits immediately to the right of N.
- G sits second to the right of D.
- L does not teach Chemistry.
- D sits second to the right of the one who teaches Civics.
- N teaches Physics.
- Q sits immediately to the right of L.

Who sits immediately to the right of L?

- **A.** Q ✅
- **B.** J  _(error: counted one seat too far)_
- **C.** D  _(error: not at that seat)_
- **D.** G  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 720 subject assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'G sits second to the right of D.' and 'J sits immediately to the right of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D (Zoology); J (Chemistry); Q (Civics); L (Botany); G (History); N (Physics).
4. L faces the centre, so L's right runs anticlockwise; 1 seat(s) that way is Q.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-101 · L2 · medium · Circular arrangement — facing centre · officer

Seven persons – D, G, J, L, N, Q and T – sit around a circular table, all facing the centre.

- G sits second to the right of L.
- D sits third to the right of T.
- N is not an immediate neighbour of T.
- D sits second to the right of J.
- L sits second to the right of T.

What is the position of L with respect to Q?

- **A.** Second to the right  _(error: counted one seat short)_
- **B.** Third to the left  _(error: direction reversed)_
- **C.** Third to the right ✅
- **D.** Fourth to the right  _(error: counted one seat extra)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the right of J.' and 'D sits third to the right of T.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D; L; J; T; Q; N; G.
4. Q faces the centre; counted from Q's own right/left, L is third to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-102 · L2 · medium · Circular arrangement — facing centre · officer

Seven persons – D, G, J, L, N, Q and T – sit around a circular table, all facing the centre.

- G sits second to the right of L.
- D sits third to the right of T.
- N is not an immediate neighbour of T.
- D sits second to the right of J.
- L sits second to the right of T.

Who sits second to the right of D?

- **A.** G  _(error: counted one seat short)_
- **B.** Q  _(error: counted one seat too far)_
- **C.** J  _(error: direction reversed)_
- **D.** N ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the right of J.' and 'D sits third to the right of T.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D; L; J; T; Q; N; G.
4. D faces the centre, so D's right runs anticlockwise; 2 seat(s) that way is N.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-103 · L2 · medium · Circular arrangement — facing centre · officer

Seven persons – D, G, J, L, N, Q and T – sit around a circular table, all facing the centre.

- G sits second to the right of L.
- D sits third to the right of T.
- N is not an immediate neighbour of T.
- D sits second to the right of J.
- L sits second to the right of T.

How many persons sit between T and J when counted from the left of T?

- **A.** None  _(error: counted from the other side)_
- **B.** Six  _(error: counted one named person)_
- **C.** Five ✅
- **D.** Four  _(error: counted one short)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the right of J.' and 'D sits third to the right of T.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D; L; J; T; Q; N; G.
4. Moving to T's left, 5 person(s) are passed before reaching J.

**Formula:** Unique arrangement by case elimination  
**Trap:** The count depends on the side; the other side gives n − 2 − m.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-104 · L2 · medium · Circular arrangement — facing centre · officer

Seven persons – D, G, J, L, N, Q and T – sit around a circular table, all facing the centre.

- G sits second to the right of L.
- D sits third to the right of T.
- N is not an immediate neighbour of T.
- D sits second to the right of J.
- L sits second to the right of T.

Which one of these statements is correct?

- **A.** J sits third to the right of N. ✅
- **B.** T sits second to the right of L.  _(error: false in the solved arrangement)_
- **C.** N sits third to the right of T.  _(error: false in the solved arrangement)_
- **D.** L is an immediate neighbour of T.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the right of J.' and 'D sits third to the right of T.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D; L; J; T; Q; N; G.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-105 · L3 · hard · Circular arrangement — facing centre · officer

Seven persons – A, F, J, M, P, S and V – sit around a circular table, all facing the centre. Each of them owns a car of a different colour among black, blue, green, red, silver, white and yellow.

- J does not own the black car.
- The owner of the blue car sits second to the left of V.
- F sits third to the right of S.
- J sits third to the right of P.
- V sits third to the left of P.
- The owner of the black car sits immediately to the left of the owner of the white car.
- Only one person sits between M and the owner of the red car when counted from the right of M.
- M sits second to the left of P.
- J does not own the yellow car.
- The owner of the silver car sits third to the left of F.

Who owns the green car?

- **A.** V  _(error: neighbour of the correct person)_
- **B.** F  _(error: neighbour of the correct person)_
- **C.** P  _(error: no clue links this person to that attribute)_
- **D.** J ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 5,040 car assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'F sits third to the right of S.' and 'J sits third to the right of P.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A (yellow); P (red); S (silver); M (white); V (black); J (green); F (blue).
4. J owns the green car.

**Formula:** Unique arrangement by case elimination  
**Trap:** Attribute clues often name the attribute, not the person; resolve them only after positions are fixed.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-106 · L3 · hard · Circular arrangement — facing centre · officer

Seven persons – A, F, J, M, P, S and V – sit around a circular table, all facing the centre. Each of them owns a car of a different colour among black, blue, green, red, silver, white and yellow.

- J does not own the black car.
- The owner of the blue car sits second to the left of V.
- F sits third to the right of S.
- J sits third to the right of P.
- V sits third to the left of P.
- The owner of the black car sits immediately to the left of the owner of the white car.
- Only one person sits between M and the owner of the red car when counted from the right of M.
- M sits second to the left of P.
- J does not own the yellow car.
- The owner of the silver car sits third to the left of F.

What is the position of M with respect to J?

- **A.** Second to the right ✅
- **B.** Third to the left  _(error: reversed and off by one)_
- **C.** Third to the right  _(error: counted one seat extra)_
- **D.** Second to the left  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 5,040 car assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'F sits third to the right of S.' and 'J sits third to the right of P.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A (yellow); P (red); S (silver); M (white); V (black); J (green); F (blue).
4. J faces the centre; counted from J's own right/left, M is second to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-107 · L3 · hard · Circular arrangement — facing centre · officer

Seven persons – A, F, J, M, P, S and V – sit around a circular table, all facing the centre. Each of them owns a car of a different colour among black, blue, green, red, silver, white and yellow.

- J does not own the black car.
- The owner of the blue car sits second to the left of V.
- F sits third to the right of S.
- J sits third to the right of P.
- V sits third to the left of P.
- The owner of the black car sits immediately to the left of the owner of the white car.
- Only one person sits between M and the owner of the red car when counted from the right of M.
- M sits second to the left of P.
- J does not own the yellow car.
- The owner of the silver car sits third to the left of F.

Which one of these statements is incorrect?

- **A.** P sits third to the right of the owner of the black car.  _(error: this statement is true in the solved arrangement)_
- **B.** The owner of the silver car sits third to the right of J.  _(error: this statement is true in the solved arrangement)_
- **C.** F sits third to the right of the owner of the white car. ✅
- **D.** J sits second to the right of the owner of the yellow car.  _(error: this statement is true in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 5,040 car assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'F sits third to the right of S.' and 'J sits third to the right of P.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A (yellow); P (red); S (silver); M (white); V (black); J (green); F (blue).
4. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-108 · L3 · hard · Circular arrangement — facing centre · officer

Seven persons – A, F, J, M, P, S and V – sit around a circular table, all facing the centre. Each of them owns a car of a different colour among black, blue, green, red, silver, white and yellow.

- J does not own the black car.
- The owner of the blue car sits second to the left of V.
- F sits third to the right of S.
- J sits third to the right of P.
- V sits third to the left of P.
- The owner of the black car sits immediately to the left of the owner of the white car.
- Only one person sits between M and the owner of the red car when counted from the right of M.
- M sits second to the left of P.
- J does not own the yellow car.
- The owner of the silver car sits third to the left of F.

Who sits second to the left of M?

- **A.** V  _(error: counted one seat short)_
- **B.** J ✅
- **C.** F  _(error: counted one seat too far)_
- **D.** P  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 5,040 car assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'F sits third to the right of S.' and 'J sits third to the right of P.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A (yellow); P (red); S (silver); M (white); V (black); J (green); F (blue).
4. M faces the centre, so M's left runs clockwise; 2 seat(s) that way is J.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-109 · L3 · hard · Circular arrangement — facing centre · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a circular table, all facing the centre.

- Only one person sits between M and P when counted from the right of M.
- Only one person sits between Y and V when counted from the right of Y.
- F sits opposite M.
- A is an immediate neighbour of S.
- A sits immediately to the left of J.

Who sits opposite Y?

- **A.** A  _(error: seat next to the opposite seat)_
- **B.** S ✅
- **C.** F  _(error: seat next to the opposite seat)_
- **D.** J  _(error: not opposite)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'A sits immediately to the left of J.' and 'F sits opposite M.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A; S; F; V; P; Y; M; J.
4. The seat 4 places away from Y in either direction is S's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-110 · L3 · hard · Circular arrangement — facing centre · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a circular table, all facing the centre.

- Only one person sits between M and P when counted from the right of M.
- Only one person sits between Y and V when counted from the right of Y.
- F sits opposite M.
- A is an immediate neighbour of S.
- A sits immediately to the left of J.

How many persons sit between J and M when counted from the left of J?

- **A.** None  _(error: counted from the other side)_
- **B.** Seven  _(error: counted one named person)_
- **C.** Five  _(error: counted one short)_
- **D.** Six ✅

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'A sits immediately to the left of J.' and 'F sits opposite M.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A; S; F; V; P; Y; M; J.
4. Moving to J's left, 6 person(s) are passed before reaching M.

**Formula:** Unique arrangement by case elimination  
**Trap:** The count depends on the side; the other side gives n − 2 − m.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-111 · L3 · hard · Circular arrangement — facing centre · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a circular table, all facing the centre.

- Only one person sits between M and P when counted from the right of M.
- Only one person sits between Y and V when counted from the right of Y.
- F sits opposite M.
- A is an immediate neighbour of S.
- A sits immediately to the left of J.

Which one of these statements is correct?

- **A.** F is an immediate neighbour of M.  _(error: false in the solved arrangement)_
- **B.** M sits second to the right of P.  _(error: false in the solved arrangement)_
- **C.** J sits immediately to the left of F.  _(error: false in the solved arrangement)_
- **D.** J sits second to the right of S. ✅

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'A sits immediately to the left of J.' and 'F sits opposite M.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A; S; F; V; P; Y; M; J.
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-112 · L3 · hard · Circular arrangement — facing centre · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a circular table, all facing the centre.

- Only one person sits between M and P when counted from the right of M.
- Only one person sits between Y and V when counted from the right of Y.
- F sits opposite M.
- A is an immediate neighbour of S.
- A sits immediately to the left of J.

Who sits second to the left of J?

- **A.** A  _(error: counted one seat short)_
- **B.** F  _(error: counted one seat too far)_
- **C.** Y  _(error: direction reversed)_
- **D.** S ✅

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'A sits immediately to the left of J.' and 'F sits opposite M.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A; S; F; V; P; Y; M; J.
4. J faces the centre, so J's left runs clockwise; 2 seat(s) that way is S.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-113 · L3 · hard · Circular arrangement — facing centre · officer

Eight persons – D, G, J, L, N, Q, T and W – sit around a circular table, all facing the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Indore, Jaipur, Kochi and Patna.

- N sits immediately to the left of L.
- G is from Patna.
- The one from Jaipur sits opposite W.
- D sits third to the left of the one from Bhopal.
- T is from Agra.
- Only two persons sit between W and the one from Delhi when counted from the right of W.
- The one from Indore sits opposite J.
- The one from Bhopal sits immediately to the right of the one from Chennai.
- G sits opposite N.
- G sits immediately to the right of Q.

Who sits second to the right of G?

- **A.** T  _(error: counted one seat short)_
- **B.** W  _(error: counted one seat too far)_
- **C.** D ✅
- **D.** J  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 40,320 city assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'G sits immediately to the right of Q.' and 'G sits opposite N.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D (Indore); T (Agra); G (Patna); Q (Jaipur); J (Delhi); L (Bhopal); N (Chennai); W (Kochi).
4. G faces the centre, so G's right runs anticlockwise; 2 seat(s) that way is D.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-114 · L3 · hard · Circular arrangement — facing centre · officer

Eight persons – D, G, J, L, N, Q, T and W – sit around a circular table, all facing the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Indore, Jaipur, Kochi and Patna.

- N sits immediately to the left of L.
- G is from Patna.
- The one from Jaipur sits opposite W.
- D sits third to the left of the one from Bhopal.
- T is from Agra.
- Only two persons sit between W and the one from Delhi when counted from the right of W.
- The one from Indore sits opposite J.
- The one from Bhopal sits immediately to the right of the one from Chennai.
- G sits opposite N.
- G sits immediately to the right of Q.

Which city is T from?

- **A.** Patna  _(error: attribute of G, a neighbour of T)_
- **B.** Indore  _(error: attribute of D, a neighbour of T)_
- **C.** Agra ✅
- **D.** Jaipur  _(error: attribute of Q)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 40,320 city assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'G sits immediately to the right of Q.' and 'G sits opposite N.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D (Indore); T (Agra); G (Patna); Q (Jaipur); J (Delhi); L (Bhopal); N (Chennai); W (Kochi).
4. T is from Agra in the solved arrangement.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the attribute off the solved arrangement, not off the nearest clue that mentions it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-115 · L3 · hard · Circular arrangement — facing centre · officer

Eight persons – D, G, J, L, N, Q, T and W – sit around a circular table, all facing the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Indore, Jaipur, Kochi and Patna.

- N sits immediately to the left of L.
- G is from Patna.
- The one from Jaipur sits opposite W.
- D sits third to the left of the one from Bhopal.
- T is from Agra.
- Only two persons sit between W and the one from Delhi when counted from the right of W.
- The one from Indore sits opposite J.
- The one from Bhopal sits immediately to the right of the one from Chennai.
- G sits opposite N.
- G sits immediately to the right of Q.

Who sits opposite T?

- **A.** N  _(error: seat next to the opposite seat)_
- **B.** D  _(error: not opposite)_
- **C.** J  _(error: seat next to the opposite seat)_
- **D.** L ✅

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 40,320 city assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'G sits immediately to the right of Q.' and 'G sits opposite N.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D (Indore); T (Agra); G (Patna); Q (Jaipur); J (Delhi); L (Bhopal); N (Chennai); W (Kochi).
4. The seat 4 places away from T in either direction is L's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-116 · L3 · hard · Circular arrangement — facing centre · officer

Eight persons – D, G, J, L, N, Q, T and W – sit around a circular table, all facing the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Indore, Jaipur, Kochi and Patna.

- N sits immediately to the left of L.
- G is from Patna.
- The one from Jaipur sits opposite W.
- D sits third to the left of the one from Bhopal.
- T is from Agra.
- Only two persons sit between W and the one from Delhi when counted from the right of W.
- The one from Indore sits opposite J.
- The one from Bhopal sits immediately to the right of the one from Chennai.
- G sits opposite N.
- G sits immediately to the right of Q.

Which one of these statements is correct?

- **A.** T sits opposite W.  _(error: false in the solved arrangement)_
- **B.** L is not from Jaipur. ✅
- **C.** G sits third to the left of T.  _(error: false in the solved arrangement)_
- **D.** L is not from Bhopal.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 40,320 city assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'G sits immediately to the right of Q.' and 'G sits opposite N.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D (Indore); T (Agra); G (Patna); Q (Jaipur); J (Delhi); L (Bhopal); N (Chennai); W (Kochi).
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-117 · L4 · hard · Circular arrangement — facing centre · officer

Seven persons – B, C, F, H, M, P and R – sit around a circular table, all facing the centre. Each of them likes a different fruit among Apple, Banana, Cherry, Guava, Litchi, Mango and Orange.

- The one who likes Apple sits immediately to the left of R.
- Only one person sits between R and the one who likes Banana when counted from the right of R.
- P sits third to the left of R.
- The one who likes Guava sits second to the left of M.
- B sits second to the left of R.
- M sits immediately to the left of F.
- C sits second to the right of the one who likes Mango.
- The one who likes Orange sits third to the left of P.
- Only two persons sit between R and the one who likes Cherry when counted from the right of R.

Who sits immediately to the right of the one who likes Litchi?

- **A.** P  _(error: direction reversed)_
- **B.** C ✅
- **C.** F  _(error: not at that seat)_
- **D.** R  _(error: counted one seat too far)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 5,040 fruit assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'B sits second to the left of R.' and 'M sits immediately to the left of F.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B (Litchi); P (Mango); F (Cherry); M (Banana); H (Orange); R (Guava); C (Apple).
4. B faces the centre, so B's right runs anticlockwise; 1 seat(s) that way is C.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-118 · L4 · hard · Circular arrangement — facing centre · officer

Seven persons – B, C, F, H, M, P and R – sit around a circular table, all facing the centre. Each of them likes a different fruit among Apple, Banana, Cherry, Guava, Litchi, Mango and Orange.

- The one who likes Apple sits immediately to the left of R.
- Only one person sits between R and the one who likes Banana when counted from the right of R.
- P sits third to the left of R.
- The one who likes Guava sits second to the left of M.
- B sits second to the left of R.
- M sits immediately to the left of F.
- C sits second to the right of the one who likes Mango.
- The one who likes Orange sits third to the left of P.
- Only two persons sit between R and the one who likes Cherry when counted from the right of R.

What is the position of H with respect to M?

- **A.** Immediately to the left ✅
- **B.** Immediately to the right  _(error: direction reversed)_
- **C.** Second to the left  _(error: counted one seat extra)_
- **D.** Second to the right  _(error: reversed and off by one)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 5,040 fruit assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'B sits second to the left of R.' and 'M sits immediately to the left of F.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B (Litchi); P (Mango); F (Cherry); M (Banana); H (Orange); R (Guava); C (Apple).
4. M faces the centre; counted from M's own right/left, H is immediately to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-119 · L4 · hard · Circular arrangement — facing centre · officer

Seven persons – B, C, F, H, M, P and R – sit around a circular table, all facing the centre. Each of them likes a different fruit among Apple, Banana, Cherry, Guava, Litchi, Mango and Orange.

- The one who likes Apple sits immediately to the left of R.
- Only one person sits between R and the one who likes Banana when counted from the right of R.
- P sits third to the left of R.
- The one who likes Guava sits second to the left of M.
- B sits second to the left of R.
- M sits immediately to the left of F.
- C sits second to the right of the one who likes Mango.
- The one who likes Orange sits third to the left of P.
- Only two persons sit between R and the one who likes Cherry when counted from the right of R.

Which one of these statements is incorrect?

- **A.** B sits third to the left of C. ✅
- **B.** F sits third to the right of R.  _(error: this statement is true in the solved arrangement)_
- **C.** R sits second to the right of B.  _(error: this statement is true in the solved arrangement)_
- **D.** R sits third to the left of F.  _(error: this statement is true in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 5,040 fruit assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'B sits second to the left of R.' and 'M sits immediately to the left of F.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B (Litchi); P (Mango); F (Cherry); M (Banana); H (Orange); R (Guava); C (Apple).
4. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-120 · L4 · hard · Circular arrangement — facing centre · officer

Seven persons – B, C, F, H, M, P and R – sit around a circular table, all facing the centre. Each of them likes a different fruit among Apple, Banana, Cherry, Guava, Litchi, Mango and Orange.

- The one who likes Apple sits immediately to the left of R.
- Only one person sits between R and the one who likes Banana when counted from the right of R.
- P sits third to the left of R.
- The one who likes Guava sits second to the left of M.
- B sits second to the left of R.
- M sits immediately to the left of F.
- C sits second to the right of the one who likes Mango.
- The one who likes Orange sits third to the left of P.
- Only two persons sit between R and the one who likes Cherry when counted from the right of R.

Who likes Apple?

- **A.** P  _(error: no clue links this person to that attribute)_
- **B.** R  _(error: neighbour of the correct person)_
- **C.** C ✅
- **D.** B  _(error: neighbour of the correct person)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 5,040 fruit assignments leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'B sits second to the left of R.' and 'M sits immediately to the left of F.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B (Litchi); P (Mango); F (Cherry); M (Banana); H (Orange); R (Guava); C (Apple).
4. C likes Apple.

**Formula:** Unique arrangement by case elimination  
**Trap:** Attribute clues often name the attribute, not the person; resolve them only after positions are fixed.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-121 · L1 · easy · Circular arrangement — mixed facing · foundation

Five persons – N, P, R, S and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- T faces away from the centre.
- N faces the centre.
- R sits immediately to the left of S.
- S sits second to the left of N.
- R faces away from the centre.
- N sits second to the right of P.

How many persons face the centre?

- **A.** Two  _(error: off by one)_
- **B.** Four  _(error: counted those facing outside)_
- **C.** One ✅
- **D.** None  _(error: off by one)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 6 conditions.
2. Solved arrangement — Clockwise from N: N [faces centre]; R [faces outside]; S [faces outside]; P [faces outside]; T [faces outside].
3. Facing the centre: N.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-122 · L1 · easy · Circular arrangement — mixed facing · foundation

Five persons – N, P, R, S and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- T faces away from the centre.
- N faces the centre.
- R sits immediately to the left of S.
- S sits second to the left of N.
- R faces away from the centre.
- N sits second to the right of P.

Who sits immediately to the right of T?

- **A.** S  _(error: not at that seat)_
- **B.** P  _(error: treated T as facing the centre)_
- **C.** N ✅
- **D.** R  _(error: counted one seat too far)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 6 conditions.
2. Solved arrangement — Clockwise from N: N [faces centre]; R [faces outside]; S [faces outside]; P [faces outside]; T [faces outside].
3. T faces away from the centre, so T's right runs clockwise; 1 seat(s) that way is N.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-123 · L1 · easy · Circular arrangement — mixed facing · foundation

Five persons – N, P, R, S and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- T faces away from the centre.
- N faces the centre.
- R sits immediately to the left of S.
- S sits second to the left of N.
- R faces away from the centre.
- N sits second to the right of P.

What is the position of R with respect to N?

- **A.** Immediately to the left ✅
- **B.** Second to the right  _(error: reversed and off by one)_
- **C.** Second to the left  _(error: counted one seat extra)_
- **D.** Immediately to the right  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 6 conditions.
2. Solved arrangement — Clockwise from N: N [faces centre]; R [faces outside]; S [faces outside]; P [faces outside]; T [faces outside].
3. N faces the centre; counted from N's own right/left, R is immediately to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-124 · L1 · easy · Circular arrangement — mixed facing · foundation

Five persons – N, P, R, S and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- T faces away from the centre.
- N faces the centre.
- R sits immediately to the left of S.
- S sits second to the left of N.
- R faces away from the centre.
- N sits second to the right of P.

Which one of these statements is correct?

- **A.** S is an immediate neighbour of T.  _(error: false in the solved arrangement)_
- **B.** S sits second to the right of N.  _(error: false in the solved arrangement)_
- **C.** R and S face opposite directions.  _(error: false in the solved arrangement)_
- **D.** P sits second to the right of N. ✅

**Working**

1. Exhaustive enumeration over 24 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 6 conditions.
2. Solved arrangement — Clockwise from N: N [faces centre]; R [faces outside]; S [faces outside]; P [faces outside]; T [faces outside].
3. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-125 · L1 · easy · Circular arrangement — mixed facing · foundation

Five persons – D, G, J, L and N – sit around a circular table. Some of them face the centre and the others face away from the centre.

- L and N face the same direction.
- Both immediate neighbours of L face the centre.
- N sits immediately to the left of J.
- J sits immediately to the left of G.
- L sits second to the right of G.

Who sits second to the left of J?

- **A.** G  _(error: not at that seat)_
- **B.** L ✅
- **C.** D  _(error: treated J as facing the centre)_
- **D.** N  _(error: counted one seat short)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 5 conditions.
2. Solved arrangement — Clockwise from D: D [faces centre]; L [faces centre]; N [faces centre]; J [faces outside]; G [faces outside].
3. J faces away from the centre, so J's left runs anticlockwise; 2 seat(s) that way is L.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-126 · L1 · easy · Circular arrangement — mixed facing · foundation

Five persons – D, G, J, L and N – sit around a circular table. Some of them face the centre and the others face away from the centre.

- L and N face the same direction.
- Both immediate neighbours of L face the centre.
- N sits immediately to the left of J.
- J sits immediately to the left of G.
- L sits second to the right of G.

How many persons face the centre?

- **A.** Five  _(error: off by two)_
- **B.** Two  _(error: counted those facing outside)_
- **C.** Four  _(error: off by one)_
- **D.** Three ✅

**Working**

1. Exhaustive enumeration over 24 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 5 conditions.
2. Solved arrangement — Clockwise from D: D [faces centre]; L [faces centre]; N [faces centre]; J [faces outside]; G [faces outside].
3. Facing the centre: D, L, N.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-127 · L1 · easy · Circular arrangement — mixed facing · foundation

Five persons – D, G, J, L and N – sit around a circular table. Some of them face the centre and the others face away from the centre.

- L and N face the same direction.
- Both immediate neighbours of L face the centre.
- N sits immediately to the left of J.
- J sits immediately to the left of G.
- L sits second to the right of G.

What is the position of J with respect to N?

- **A.** Second to the right  _(error: reversed and off by one)_
- **B.** Immediately to the left ✅
- **C.** Immediately to the right  _(error: direction reversed)_
- **D.** Second to the left  _(error: counted one seat extra)_

**Working**

1. Exhaustive enumeration over 24 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 5 conditions.
2. Solved arrangement — Clockwise from D: D [faces centre]; L [faces centre]; N [faces centre]; J [faces outside]; G [faces outside].
3. N faces the centre; counted from N's own right/left, J is immediately to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-128 · L1 · easy · Circular arrangement — mixed facing · foundation

Five persons – D, G, J, L and N – sit around a circular table. Some of them face the centre and the others face away from the centre.

- L and N face the same direction.
- Both immediate neighbours of L face the centre.
- N sits immediately to the left of J.
- J sits immediately to the left of G.
- L sits second to the right of G.

How many persons sit between N and G when counted from the right of N?

- **A.** One  _(error: counted from the other side)_
- **B.** Three  _(error: counted one named person)_
- **C.** Four  _(error: counted both named persons)_
- **D.** Two ✅

**Working**

1. Exhaustive enumeration over 24 seat/position orders × 30 facing patterns leaves exactly one arrangement that satisfies all 5 conditions.
2. Solved arrangement — Clockwise from D: D [faces centre]; L [faces centre]; N [faces centre]; J [faces outside]; G [faces outside].
3. Moving to N's right, 2 person(s) are passed before reaching G.

**Formula:** Unique arrangement by case elimination  
**Trap:** The count depends on the side; the other side gives n − 2 − m.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-129 · L2 · medium · Circular arrangement — mixed facing · foundation

Six persons – N, P, R, S, T and V – sit around a circular table. Some of them face the centre and the others face away from the centre.

- V sits second to the left of N.
- Only one person sits between T and P when counted from the left of T.
- T sits second to the left of R.
- S sits second to the left of V.
- T sits immediately to the right of N.
- The immediate neighbours of R face opposite directions.
- N sits immediately to the left of P.
- R faces the centre.

Who sits immediately to the right of P?

- **A.** N  _(error: treated P as facing the centre)_
- **B.** S  _(error: not at that seat)_
- **C.** V ✅
- **D.** R  _(error: counted one seat too far)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Solved arrangement — Clockwise from N: N [faces centre]; P [faces outside]; V [faces centre]; R [faces centre]; S [faces outside]; T [faces centre].
3. P faces away from the centre, so P's right runs clockwise; 1 seat(s) that way is V.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-130 · L2 · medium · Circular arrangement — mixed facing · foundation

Six persons – N, P, R, S, T and V – sit around a circular table. Some of them face the centre and the others face away from the centre.

- V sits second to the left of N.
- Only one person sits between T and P when counted from the left of T.
- T sits second to the left of R.
- S sits second to the left of V.
- T sits immediately to the right of N.
- The immediate neighbours of R face opposite directions.
- N sits immediately to the left of P.
- R faces the centre.

Who sits opposite T?

- **A.** V ✅
- **B.** P  _(error: seat next to the opposite seat)_
- **C.** R  _(error: seat next to the opposite seat)_
- **D.** N  _(error: not opposite)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Solved arrangement — Clockwise from N: N [faces centre]; P [faces outside]; V [faces centre]; R [faces centre]; S [faces outside]; T [faces centre].
3. The seat 3 places away from T in either direction is V's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-131 · L2 · medium · Circular arrangement — mixed facing · foundation

Six persons – N, P, R, S, T and V – sit around a circular table. Some of them face the centre and the others face away from the centre.

- V sits second to the left of N.
- Only one person sits between T and P when counted from the left of T.
- T sits second to the left of R.
- S sits second to the left of V.
- T sits immediately to the right of N.
- The immediate neighbours of R face opposite directions.
- N sits immediately to the left of P.
- R faces the centre.

How many persons face the centre?

- **A.** Two  _(error: counted those facing outside)_
- **B.** Five  _(error: off by one)_
- **C.** Three  _(error: off by one)_
- **D.** Four ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Solved arrangement — Clockwise from N: N [faces centre]; P [faces outside]; V [faces centre]; R [faces centre]; S [faces outside]; T [faces centre].
3. Facing the centre: N, R, T, V.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-132 · L2 · medium · Circular arrangement — mixed facing · foundation

Six persons – N, P, R, S, T and V – sit around a circular table. Some of them face the centre and the others face away from the centre.

- V sits second to the left of N.
- Only one person sits between T and P when counted from the left of T.
- T sits second to the left of R.
- S sits second to the left of V.
- T sits immediately to the right of N.
- The immediate neighbours of R face opposite directions.
- N sits immediately to the left of P.
- R faces the centre.

What is the position of S with respect to T?

- **A.** Immediately to the right ✅
- **B.** Second to the left  _(error: reversed and off by one)_
- **C.** Second to the right  _(error: counted one seat extra)_
- **D.** Immediately to the left  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 8 conditions.
2. Solved arrangement — Clockwise from N: N [faces centre]; P [faces outside]; V [faces centre]; R [faces centre]; S [faces outside]; T [faces centre].
3. T faces the centre; counted from T's own right/left, S is immediately to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-133 · L2 · medium · Circular arrangement — mixed facing · foundation

Six persons – B, D, H, L, Q and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- H is not an immediate neighbour of T.
- H sits immediately to the left of D.
- L sits immediately to the right of T.
- The immediate neighbours of H face opposite directions.
- T sits second to the left of B.
- The immediate neighbours of T face opposite directions.
- L faces the centre.
- The immediate neighbours of Q face opposite directions.
- Q sits second to the left of L.

What is the position of B with respect to T?

- **A.** Third to the left  _(error: reversed and off by one)_
- **B.** Third to the right  _(error: counted one seat extra)_
- **C.** Second to the left  _(error: direction reversed)_
- **D.** Second to the right ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'H is not an immediate neighbour of T.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B [faces outside]; Q [faces centre]; H [faces centre]; D [faces outside]; T [faces outside]; L [faces centre].
4. T faces away from the centre; counted from T's own right/left, B is second to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-134 · L2 · medium · Circular arrangement — mixed facing · foundation

Six persons – B, D, H, L, Q and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- H is not an immediate neighbour of T.
- H sits immediately to the left of D.
- L sits immediately to the right of T.
- The immediate neighbours of H face opposite directions.
- T sits second to the left of B.
- The immediate neighbours of T face opposite directions.
- L faces the centre.
- The immediate neighbours of Q face opposite directions.
- Q sits second to the left of L.

Who sits immediately to the right of D?

- **A.** T ✅
- **B.** B  _(error: not at that seat)_
- **C.** L  _(error: counted one seat too far)_
- **D.** H  _(error: treated D as facing the centre)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'H is not an immediate neighbour of T.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B [faces outside]; Q [faces centre]; H [faces centre]; D [faces outside]; T [faces outside]; L [faces centre].
4. D faces away from the centre, so D's right runs clockwise; 1 seat(s) that way is T.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-135 · L2 · medium · Circular arrangement — mixed facing · foundation

Six persons – B, D, H, L, Q and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- H is not an immediate neighbour of T.
- H sits immediately to the left of D.
- L sits immediately to the right of T.
- The immediate neighbours of H face opposite directions.
- T sits second to the left of B.
- The immediate neighbours of T face opposite directions.
- L faces the centre.
- The immediate neighbours of Q face opposite directions.
- Q sits second to the left of L.

Which one of these statements is correct?

- **A.** B is not an immediate neighbour of Q.  _(error: false in the solved arrangement)_
- **B.** Exactly four persons face the centre.  _(error: false in the solved arrangement)_
- **C.** H sits immediately to the right of T.  _(error: false in the solved arrangement)_
- **D.** Exactly three persons face the centre. ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'H is not an immediate neighbour of T.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B [faces outside]; Q [faces centre]; H [faces centre]; D [faces outside]; T [faces outside]; L [faces centre].
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-136 · L2 · medium · Circular arrangement — mixed facing · foundation

Six persons – B, D, H, L, Q and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- H is not an immediate neighbour of T.
- H sits immediately to the left of D.
- L sits immediately to the right of T.
- The immediate neighbours of H face opposite directions.
- T sits second to the left of B.
- The immediate neighbours of T face opposite directions.
- L faces the centre.
- The immediate neighbours of Q face opposite directions.
- Q sits second to the left of L.

Who sits opposite B?

- **A.** H  _(error: seat next to the opposite seat)_
- **B.** D ✅
- **C.** T  _(error: seat next to the opposite seat)_
- **D.** L  _(error: not opposite)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'H is not an immediate neighbour of T.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B [faces outside]; Q [faces centre]; H [faces centre]; D [faces outside]; T [faces outside]; L [faces centre].
4. The seat 3 places away from B in either direction is D's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-137 · L2 · medium · Circular arrangement — mixed facing · officer

Six persons – D, G, J, L, N and Q – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them works in a different department among Admin, Finance, HR, Legal, Marketing and Sales.

- The one who works in Finance sits second to the left of L.
- N does not work in Legal.
- Exactly three persons face the centre.
- G sits second to the right of the one who works in Sales.
- Q faces the centre.
- The one who works in Finance sits immediately to the right of the one who works in HR.
- N sits immediately to the right of D.
- Only one person sits between G and the one who works in Marketing when counted from the right of G.
- N is not an immediate neighbour of Q.
- G sits opposite N.

Who sits immediately to the left of the one who works in Sales?

- **A.** N ✅
- **B.** L  _(error: treated J as facing the centre)_
- **C.** G  _(error: not at that seat)_
- **D.** D  _(error: counted one seat too far)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns × 720 dept assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'G sits opposite N.' and 'N is not an immediate neighbour of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [faces outside] (Marketing); N [faces centre] (Admin); J [faces outside] (Sales); L [faces centre] (Legal); G [faces outside] (HR); Q [faces centre] (Finance).
4. J faces away from the centre, so J's left runs anticlockwise; 1 seat(s) that way is N.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-138 · L2 · medium · Circular arrangement — mixed facing · officer

Six persons – D, G, J, L, N and Q – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them works in a different department among Admin, Finance, HR, Legal, Marketing and Sales.

- The one who works in Finance sits second to the left of L.
- N does not work in Legal.
- Exactly three persons face the centre.
- G sits second to the right of the one who works in Sales.
- Q faces the centre.
- The one who works in Finance sits immediately to the right of the one who works in HR.
- N sits immediately to the right of D.
- Only one person sits between G and the one who works in Marketing when counted from the right of G.
- N is not an immediate neighbour of Q.
- G sits opposite N.

How many persons face the centre?

- **A.** Five  _(error: off by two)_
- **B.** Two  _(error: off by one)_
- **C.** Four  _(error: off by one)_
- **D.** Three ✅

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns × 720 dept assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'G sits opposite N.' and 'N is not an immediate neighbour of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [faces outside] (Marketing); N [faces centre] (Admin); J [faces outside] (Sales); L [faces centre] (Legal); G [faces outside] (HR); Q [faces centre] (Finance).
4. Facing the centre: L, N, Q.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-139 · L2 · medium · Circular arrangement — mixed facing · officer

Six persons – D, G, J, L, N and Q – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them works in a different department among Admin, Finance, HR, Legal, Marketing and Sales.

- The one who works in Finance sits second to the left of L.
- N does not work in Legal.
- Exactly three persons face the centre.
- G sits second to the right of the one who works in Sales.
- Q faces the centre.
- The one who works in Finance sits immediately to the right of the one who works in HR.
- N sits immediately to the right of D.
- Only one person sits between G and the one who works in Marketing when counted from the right of G.
- N is not an immediate neighbour of Q.
- G sits opposite N.

Who sits second to the left of G?

- **A.** J ✅
- **B.** N  _(error: counted one seat too far)_
- **C.** D  _(error: treated G as facing the centre)_
- **D.** L  _(error: counted one seat short)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns × 720 dept assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'G sits opposite N.' and 'N is not an immediate neighbour of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [faces outside] (Marketing); N [faces centre] (Admin); J [faces outside] (Sales); L [faces centre] (Legal); G [faces outside] (HR); Q [faces centre] (Finance).
4. G faces away from the centre, so G's left runs anticlockwise; 2 seat(s) that way is J.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-140 · L2 · medium · Circular arrangement — mixed facing · officer

Six persons – D, G, J, L, N and Q – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them works in a different department among Admin, Finance, HR, Legal, Marketing and Sales.

- The one who works in Finance sits second to the left of L.
- N does not work in Legal.
- Exactly three persons face the centre.
- G sits second to the right of the one who works in Sales.
- Q faces the centre.
- The one who works in Finance sits immediately to the right of the one who works in HR.
- N sits immediately to the right of D.
- Only one person sits between G and the one who works in Marketing when counted from the right of G.
- N is not an immediate neighbour of Q.
- G sits opposite N.

In which department does D work?

- **A.** Marketing ✅
- **B.** Admin  _(error: attribute of N, a neighbour of D)_
- **C.** Sales  _(error: attribute of J)_
- **D.** Finance  _(error: attribute of Q, a neighbour of D)_

**Working**

1. Exhaustive enumeration over 120 seat/position orders × 62 facing patterns × 720 dept assignments leaves exactly one arrangement that satisfies all 10 conditions.
2. Start from the most restrictive position clue(s): 'G sits opposite N.' and 'N is not an immediate neighbour of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [faces outside] (Marketing); N [faces centre] (Admin); J [faces outside] (Sales); L [faces centre] (Legal); G [faces outside] (HR); Q [faces centre] (Finance).
4. D works in Marketing in the solved arrangement.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the attribute off the solved arrangement, not off the nearest clue that mentions it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-141 · L2 · medium · Circular arrangement — mixed facing · officer

Seven persons – D, G, J, L, N, Q and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- The immediate neighbours of L face opposite directions.
- L faces away from the centre.
- G sits immediately to the left of N.
- L sits immediately to the right of D.
- Only one person sits between L and T when counted from the left of L.
- T faces the centre.
- Q sits immediately to the left of G.
- Only two persons sit between Q and D when counted from the right of Q.
- Q sits third to the right of D.

Who sits second to the left of D?

- **A.** T  _(error: counted one seat short)_
- **B.** N ✅
- **C.** G  _(error: counted one seat too far)_
- **D.** J  _(error: treated D as facing the centre)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Solved arrangement — Clockwise from D: D [faces outside]; L [faces outside]; J [faces centre]; Q [faces centre]; G [faces outside]; N [faces outside]; T [faces centre].
3. D faces away from the centre, so D's left runs anticlockwise; 2 seat(s) that way is N.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-142 · L2 · medium · Circular arrangement — mixed facing · officer

Seven persons – D, G, J, L, N, Q and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- The immediate neighbours of L face opposite directions.
- L faces away from the centre.
- G sits immediately to the left of N.
- L sits immediately to the right of D.
- Only one person sits between L and T when counted from the left of L.
- T faces the centre.
- Q sits immediately to the left of G.
- Only two persons sit between Q and D when counted from the right of Q.
- Q sits third to the right of D.

What is the position of G with respect to Q?

- **A.** Immediately to the right  _(error: direction reversed)_
- **B.** Immediately to the left ✅
- **C.** Second to the left  _(error: counted one seat extra)_
- **D.** Second to the right  _(error: reversed and off by one)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Solved arrangement — Clockwise from D: D [faces outside]; L [faces outside]; J [faces centre]; Q [faces centre]; G [faces outside]; N [faces outside]; T [faces centre].
3. Q faces the centre; counted from Q's own right/left, G is immediately to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-143 · L2 · medium · Circular arrangement — mixed facing · officer

Seven persons – D, G, J, L, N, Q and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- The immediate neighbours of L face opposite directions.
- L faces away from the centre.
- G sits immediately to the left of N.
- L sits immediately to the right of D.
- Only one person sits between L and T when counted from the left of L.
- T faces the centre.
- Q sits immediately to the left of G.
- Only two persons sit between Q and D when counted from the right of Q.
- Q sits third to the right of D.

Which one of these statements is correct?

- **A.** T sits third to the right of J. ✅
- **B.** T sits third to the right of N.  _(error: false in the solved arrangement)_
- **C.** G and N face opposite directions.  _(error: false in the solved arrangement)_
- **D.** J is an immediate neighbour of N.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Solved arrangement — Clockwise from D: D [faces outside]; L [faces outside]; J [faces centre]; Q [faces centre]; G [faces outside]; N [faces outside]; T [faces centre].
3. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-144 · L2 · medium · Circular arrangement — mixed facing · officer

Seven persons – D, G, J, L, N, Q and T – sit around a circular table. Some of them face the centre and the others face away from the centre.

- The immediate neighbours of L face opposite directions.
- L faces away from the centre.
- G sits immediately to the left of N.
- L sits immediately to the right of D.
- Only one person sits between L and T when counted from the left of L.
- T faces the centre.
- Q sits immediately to the left of G.
- Only two persons sit between Q and D when counted from the right of Q.
- Q sits third to the right of D.

How many persons face the centre?

- **A.** Five  _(error: off by two)_
- **B.** Three ✅
- **C.** Two  _(error: off by one)_
- **D.** Four  _(error: counted those facing outside)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Solved arrangement — Clockwise from D: D [faces outside]; L [faces outside]; J [faces centre]; Q [faces centre]; G [faces outside]; N [faces outside]; T [faces centre].
3. Facing the centre: J, Q, T.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-145 · L3 · hard · Circular arrangement — mixed facing · officer

Seven persons – A, F, J, M, P, S and V – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them plays a different game among Chess, Cricket, Football, Hockey, Kabaddi, Tennis and Volleyball.

- A sits third to the right of V.
- A plays Chess.
- F plays Kabaddi.
- M plays Volleyball.
- A sits immediately to the right of P.
- Exactly three persons face the centre.
- A faces the centre.
- Only one person sits between M and the one who plays Tennis when counted from the right of M.
- S sits immediately to the left of M.
- M faces the centre.
- S plays Football.
- P faces the centre.
- V plays Hockey.

Who plays Hockey?

- **A.** J  _(error: neighbour of the correct person)_
- **B.** V ✅
- **C.** M  _(error: neighbour of the correct person)_
- **D.** P  _(error: no clue links this person to that attribute)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns × 5,040 sport assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Solved arrangement — Clockwise from A: A [faces centre] (Chess); P [faces centre] (Cricket); F [faces outside] (Kabaddi); J [faces outside] (Tennis); V [faces outside] (Hockey); M [faces centre] (Volleyball); S [faces outside] (Football).
3. V plays Hockey.

**Formula:** Unique arrangement by case elimination  
**Trap:** Attribute clues often name the attribute, not the person; resolve them only after positions are fixed.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-146 · L3 · hard · Circular arrangement — mixed facing · officer

Seven persons – A, F, J, M, P, S and V – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them plays a different game among Chess, Cricket, Football, Hockey, Kabaddi, Tennis and Volleyball.

- A sits third to the right of V.
- A plays Chess.
- F plays Kabaddi.
- M plays Volleyball.
- A sits immediately to the right of P.
- Exactly three persons face the centre.
- A faces the centre.
- Only one person sits between M and the one who plays Tennis when counted from the right of M.
- S sits immediately to the left of M.
- M faces the centre.
- S plays Football.
- P faces the centre.
- V plays Hockey.

Who sits second to the right of S?

- **A.** F  _(error: counted one seat too far)_
- **B.** A  _(error: counted one seat short)_
- **C.** P ✅
- **D.** V  _(error: treated S as facing the centre)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns × 5,040 sport assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Solved arrangement — Clockwise from A: A [faces centre] (Chess); P [faces centre] (Cricket); F [faces outside] (Kabaddi); J [faces outside] (Tennis); V [faces outside] (Hockey); M [faces centre] (Volleyball); S [faces outside] (Football).
3. S faces away from the centre, so S's right runs clockwise; 2 seat(s) that way is P.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-147 · L3 · hard · Circular arrangement — mixed facing · officer

Seven persons – A, F, J, M, P, S and V – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them plays a different game among Chess, Cricket, Football, Hockey, Kabaddi, Tennis and Volleyball.

- A sits third to the right of V.
- A plays Chess.
- F plays Kabaddi.
- M plays Volleyball.
- A sits immediately to the right of P.
- Exactly three persons face the centre.
- A faces the centre.
- Only one person sits between M and the one who plays Tennis when counted from the right of M.
- S sits immediately to the left of M.
- M faces the centre.
- S plays Football.
- P faces the centre.
- V plays Hockey.

Which one of these statements is incorrect?

- **A.** S sits third to the left of V. ✅
- **B.** A and M face the same direction.  _(error: this statement is true in the solved arrangement)_
- **C.** V sits second to the right of F.  _(error: this statement is true in the solved arrangement)_
- **D.** J sits third to the left of A.  _(error: this statement is true in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns × 5,040 sport assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Solved arrangement — Clockwise from A: A [faces centre] (Chess); P [faces centre] (Cricket); F [faces outside] (Kabaddi); J [faces outside] (Tennis); V [faces outside] (Hockey); M [faces centre] (Volleyball); S [faces outside] (Football).
3. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-148 · L3 · hard · Circular arrangement — mixed facing · officer

Seven persons – A, F, J, M, P, S and V – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them plays a different game among Chess, Cricket, Football, Hockey, Kabaddi, Tennis and Volleyball.

- A sits third to the right of V.
- A plays Chess.
- F plays Kabaddi.
- M plays Volleyball.
- A sits immediately to the right of P.
- Exactly three persons face the centre.
- A faces the centre.
- Only one person sits between M and the one who plays Tennis when counted from the right of M.
- S sits immediately to the left of M.
- M faces the centre.
- S plays Football.
- P faces the centre.
- V plays Hockey.

What is the position of J with respect to A?

- **A.** Third to the left ✅
- **B.** Fourth to the left  _(error: counted one seat extra)_
- **C.** Second to the left  _(error: counted one seat short)_
- **D.** Third to the right  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns × 5,040 sport assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Solved arrangement — Clockwise from A: A [faces centre] (Chess); P [faces centre] (Cricket); F [faces outside] (Kabaddi); J [faces outside] (Tennis); V [faces outside] (Hockey); M [faces centre] (Volleyball); S [faces outside] (Football).
3. A faces the centre; counted from A's own right/left, J is third to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-149 · L3 · hard · Circular arrangement — mixed facing · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a circular table. Some of them face the centre and the others face away from the centre.

- Y sits immediately to the right of F.
- A sits opposite Y.
- M sits immediately to the left of V.
- F sits immediately to the left of S.
- J and M face the same direction.
- Both immediate neighbours of J face the centre.
- S sits third to the left of J.
- P faces the centre.
- V sits immediately to the right of A.

Who sits opposite A?

- **A.** J  _(error: seat next to the opposite seat)_
- **B.** F  _(error: seat next to the opposite seat)_
- **C.** Y ✅
- **D.** M  _(error: not opposite)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'A sits opposite Y.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [faces outside]; V [faces centre]; M [faces centre]; J [faces centre]; Y [faces centre]; F [faces centre]; S [faces outside]; P [faces centre].
4. The seat 4 places away from A in either direction is Y's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-150 · L3 · hard · Circular arrangement — mixed facing · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a circular table. Some of them face the centre and the others face away from the centre.

- Y sits immediately to the right of F.
- A sits opposite Y.
- M sits immediately to the left of V.
- F sits immediately to the left of S.
- J and M face the same direction.
- Both immediate neighbours of J face the centre.
- S sits third to the left of J.
- P faces the centre.
- V sits immediately to the right of A.

How many persons face the centre?

- **A.** Six ✅
- **B.** Five  _(error: off by one)_
- **C.** Two  _(error: counted those facing outside)_
- **D.** Seven  _(error: off by one)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'A sits opposite Y.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [faces outside]; V [faces centre]; M [faces centre]; J [faces centre]; Y [faces centre]; F [faces centre]; S [faces outside]; P [faces centre].
4. Facing the centre: F, J, M, P, V, Y.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-151 · L3 · hard · Circular arrangement — mixed facing · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a circular table. Some of them face the centre and the others face away from the centre.

- Y sits immediately to the right of F.
- A sits opposite Y.
- M sits immediately to the left of V.
- F sits immediately to the left of S.
- J and M face the same direction.
- Both immediate neighbours of J face the centre.
- S sits third to the left of J.
- P faces the centre.
- V sits immediately to the right of A.

Who sits immediately to the left of A?

- **A.** V  _(error: treated A as facing the centre)_
- **B.** F  _(error: not at that seat)_
- **C.** P ✅
- **D.** S  _(error: counted one seat too far)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'A sits opposite Y.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [faces outside]; V [faces centre]; M [faces centre]; J [faces centre]; Y [faces centre]; F [faces centre]; S [faces outside]; P [faces centre].
4. A faces away from the centre, so A's left runs anticlockwise; 1 seat(s) that way is P.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-152 · L3 · hard · Circular arrangement — mixed facing · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a circular table. Some of them face the centre and the others face away from the centre.

- Y sits immediately to the right of F.
- A sits opposite Y.
- M sits immediately to the left of V.
- F sits immediately to the left of S.
- J and M face the same direction.
- Both immediate neighbours of J face the centre.
- S sits third to the left of J.
- P faces the centre.
- V sits immediately to the right of A.

Which one of these statements is correct?

- **A.** Y sits third to the right of M.  _(error: false in the solved arrangement)_
- **B.** J is an immediate neighbour of P.  _(error: false in the solved arrangement)_
- **C.** Y sits third to the right of P. ✅
- **D.** F and P face opposite directions.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 9 conditions.
2. Start from the most restrictive position clue(s): 'A sits opposite Y.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [faces outside]; V [faces centre]; M [faces centre]; J [faces centre]; Y [faces centre]; F [faces centre]; S [faces outside]; P [faces centre].
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-153 · L3 · hard · Circular arrangement — mixed facing · officer

Eight persons – B, D, H, L, Q, T, X and Z – sit around a circular table. Some of them face the centre and the others face away from the centre.

- D sits opposite H.
- Only one person sits between T and Q when counted from the left of T.
- The immediate neighbours of D face opposite directions.
- The immediate neighbours of B face opposite directions.
- T faces away from the centre.
- H sits second to the right of Z.
- X faces away from the centre.
- Only two persons sit between B and Q when counted from the left of B.
- D is not an immediate neighbour of L.
- H faces away from the centre.
- T sits immediately to the left of D.

Who sits immediately to the left of B?

- **A.** H  _(error: not at that seat)_
- **B.** L  _(error: treated B as facing the centre)_
- **C.** D  _(error: counted one seat too far)_
- **D.** T ✅

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'D sits opposite H.' and 'D is not an immediate neighbour of L.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B [faces outside]; L [faces centre]; H [faces outside]; X [faces outside]; Z [faces centre]; Q [faces centre]; D [faces centre]; T [faces outside].
4. B faces away from the centre, so B's left runs anticlockwise; 1 seat(s) that way is T.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-154 · L3 · hard · Circular arrangement — mixed facing · officer

Eight persons – B, D, H, L, Q, T, X and Z – sit around a circular table. Some of them face the centre and the others face away from the centre.

- D sits opposite H.
- Only one person sits between T and Q when counted from the left of T.
- The immediate neighbours of D face opposite directions.
- The immediate neighbours of B face opposite directions.
- T faces away from the centre.
- H sits second to the right of Z.
- X faces away from the centre.
- Only two persons sit between B and Q when counted from the left of B.
- D is not an immediate neighbour of L.
- H faces away from the centre.
- T sits immediately to the left of D.

What is the position of Z with respect to X?

- **A.** Second to the right  _(error: counted one seat extra)_
- **B.** Immediately to the right ✅
- **C.** Second to the left  _(error: reversed and off by one)_
- **D.** Immediately to the left  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'D sits opposite H.' and 'D is not an immediate neighbour of L.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B [faces outside]; L [faces centre]; H [faces outside]; X [faces outside]; Z [faces centre]; Q [faces centre]; D [faces centre]; T [faces outside].
4. X faces away from the centre; counted from X's own right/left, Z is immediately to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-155 · L3 · hard · Circular arrangement — mixed facing · officer

Eight persons – B, D, H, L, Q, T, X and Z – sit around a circular table. Some of them face the centre and the others face away from the centre.

- D sits opposite H.
- Only one person sits between T and Q when counted from the left of T.
- The immediate neighbours of D face opposite directions.
- The immediate neighbours of B face opposite directions.
- T faces away from the centre.
- H sits second to the right of Z.
- X faces away from the centre.
- Only two persons sit between B and Q when counted from the left of B.
- D is not an immediate neighbour of L.
- H faces away from the centre.
- T sits immediately to the left of D.

How many persons face the centre?

- **A.** Three  _(error: off by one)_
- **B.** Five  _(error: off by one)_
- **C.** Four ✅
- **D.** Six  _(error: off by two)_

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'D sits opposite H.' and 'D is not an immediate neighbour of L.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B [faces outside]; L [faces centre]; H [faces outside]; X [faces outside]; Z [faces centre]; Q [faces centre]; D [faces centre]; T [faces outside].
4. Facing the centre: D, L, Q, Z.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-156 · L3 · hard · Circular arrangement — mixed facing · officer

Eight persons – B, D, H, L, Q, T, X and Z – sit around a circular table. Some of them face the centre and the others face away from the centre.

- D sits opposite H.
- Only one person sits between T and Q when counted from the left of T.
- The immediate neighbours of D face opposite directions.
- The immediate neighbours of B face opposite directions.
- T faces away from the centre.
- H sits second to the right of Z.
- X faces away from the centre.
- Only two persons sit between B and Q when counted from the left of B.
- D is not an immediate neighbour of L.
- H faces away from the centre.
- T sits immediately to the left of D.

How many persons sit between Q and D when counted from the right of Q?

- **A.** Seven  _(error: counted one named person)_
- **B.** None  _(error: counted from the other side)_
- **C.** Five  _(error: counted one short)_
- **D.** Six ✅

**Working**

1. Exhaustive enumeration over 5,040 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'D sits opposite H.' and 'D is not an immediate neighbour of L.'; then place the others by elimination.
3. Solved arrangement — Clockwise from B: B [faces outside]; L [faces centre]; H [faces outside]; X [faces outside]; Z [faces centre]; Q [faces centre]; D [faces centre]; T [faces outside].
4. Moving to Q's right, 6 person(s) are passed before reaching D.

**Formula:** Unique arrangement by case elimination  
**Trap:** The count depends on the side; the other side gives n − 2 − m.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-157 · L4 · hard · Circular arrangement — mixed facing · officer

Seven persons – E, G, K, N, S, U and X – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Jaipur, Kochi and Patna.

- E is not from Delhi.
- X sits second to the right of E.
- U faces the centre.
- Only one person sits between U and the one from Patna when counted from the left of U.
- The one from Patna faces the centre.
- N is not an immediate neighbour of X.
- Exactly four persons face the centre.
- S is not from Patna.
- The one from Kochi sits immediately to the left of E.
- Only two persons sit between U and the one from Jaipur when counted from the right of U.
- E sits immediately to the right of G.
- K is an immediate neighbour of X.
- X is not from Bhopal.
- The one from Chennai sits third to the left of G.
- E sits immediately to the right of the one from Delhi.
- E and X face opposite directions.

Who sits second to the right of the one from Kochi?

- **A.** X  _(error: counted one seat too far)_
- **B.** K ✅
- **C.** S  _(error: treated G as facing the centre)_
- **D.** E  _(error: counted one seat short)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns × 5,040 city assignments leaves exactly one arrangement that satisfies all 16 conditions.
2. Start from the most restrictive position clue(s): 'K is an immediate neighbour of X.' and 'N is not an immediate neighbour of X.'; then place the others by elimination.
3. Solved arrangement — Clockwise from E: E [faces outside] (Jaipur); K [faces centre] (Delhi); X [faces centre] (Agra); U [faces centre] (Chennai); S [faces outside] (Bhopal); N [faces centre] (Patna); G [faces outside] (Kochi).
4. G faces away from the centre, so G's right runs clockwise; 2 seat(s) that way is K.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-158 · L4 · hard · Circular arrangement — mixed facing · officer

Seven persons – E, G, K, N, S, U and X – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Jaipur, Kochi and Patna.

- E is not from Delhi.
- X sits second to the right of E.
- U faces the centre.
- Only one person sits between U and the one from Patna when counted from the left of U.
- The one from Patna faces the centre.
- N is not an immediate neighbour of X.
- Exactly four persons face the centre.
- S is not from Patna.
- The one from Kochi sits immediately to the left of E.
- Only two persons sit between U and the one from Jaipur when counted from the right of U.
- E sits immediately to the right of G.
- K is an immediate neighbour of X.
- X is not from Bhopal.
- The one from Chennai sits third to the left of G.
- E sits immediately to the right of the one from Delhi.
- E and X face opposite directions.

Who is from Chennai?

- **A.** S  _(error: neighbour of the correct person)_
- **B.** E  _(error: no clue links this person to that attribute)_
- **C.** X  _(error: neighbour of the correct person)_
- **D.** U ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns × 5,040 city assignments leaves exactly one arrangement that satisfies all 16 conditions.
2. Start from the most restrictive position clue(s): 'K is an immediate neighbour of X.' and 'N is not an immediate neighbour of X.'; then place the others by elimination.
3. Solved arrangement — Clockwise from E: E [faces outside] (Jaipur); K [faces centre] (Delhi); X [faces centre] (Agra); U [faces centre] (Chennai); S [faces outside] (Bhopal); N [faces centre] (Patna); G [faces outside] (Kochi).
4. U is from Chennai.

**Formula:** Unique arrangement by case elimination  
**Trap:** Attribute clues often name the attribute, not the person; resolve them only after positions are fixed.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-159 · L4 · hard · Circular arrangement — mixed facing · officer

Seven persons – E, G, K, N, S, U and X – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Jaipur, Kochi and Patna.

- E is not from Delhi.
- X sits second to the right of E.
- U faces the centre.
- Only one person sits between U and the one from Patna when counted from the left of U.
- The one from Patna faces the centre.
- N is not an immediate neighbour of X.
- Exactly four persons face the centre.
- S is not from Patna.
- The one from Kochi sits immediately to the left of E.
- Only two persons sit between U and the one from Jaipur when counted from the right of U.
- E sits immediately to the right of G.
- K is an immediate neighbour of X.
- X is not from Bhopal.
- The one from Chennai sits third to the left of G.
- E sits immediately to the right of the one from Delhi.
- E and X face opposite directions.

Which one of these statements is incorrect?

- **A.** The immediate neighbours of U face opposite directions.  _(error: this statement is true in the solved arrangement)_
- **B.** Both immediate neighbours of N face away from the centre.  _(error: this statement is true in the solved arrangement)_
- **C.** K sits immediately to the right of the one from Agra.  _(error: this statement is true in the solved arrangement)_
- **D.** K sits immediately to the right of the one from Bhopal. ✅

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns × 5,040 city assignments leaves exactly one arrangement that satisfies all 16 conditions.
2. Start from the most restrictive position clue(s): 'K is an immediate neighbour of X.' and 'N is not an immediate neighbour of X.'; then place the others by elimination.
3. Solved arrangement — Clockwise from E: E [faces outside] (Jaipur); K [faces centre] (Delhi); X [faces centre] (Agra); U [faces centre] (Chennai); S [faces outside] (Bhopal); N [faces centre] (Patna); G [faces outside] (Kochi).
4. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-160 · L4 · hard · Circular arrangement — mixed facing · officer

Seven persons – E, G, K, N, S, U and X – sit around a circular table. Some of them face the centre and the others face away from the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Jaipur, Kochi and Patna.

- E is not from Delhi.
- X sits second to the right of E.
- U faces the centre.
- Only one person sits between U and the one from Patna when counted from the left of U.
- The one from Patna faces the centre.
- N is not an immediate neighbour of X.
- Exactly four persons face the centre.
- S is not from Patna.
- The one from Kochi sits immediately to the left of E.
- Only two persons sit between U and the one from Jaipur when counted from the right of U.
- E sits immediately to the right of G.
- K is an immediate neighbour of X.
- X is not from Bhopal.
- The one from Chennai sits third to the left of G.
- E sits immediately to the right of the one from Delhi.
- E and X face opposite directions.

Who sits second to the right of E?

- **A.** K  _(error: counted one seat short)_
- **B.** U  _(error: counted one seat too far)_
- **C.** X ✅
- **D.** N  _(error: treated E as facing the centre)_

**Working**

1. Exhaustive enumeration over 720 seat/position orders × 126 facing patterns × 5,040 city assignments leaves exactly one arrangement that satisfies all 16 conditions.
2. Start from the most restrictive position clue(s): 'K is an immediate neighbour of X.' and 'N is not an immediate neighbour of X.'; then place the others by elimination.
3. Solved arrangement — Clockwise from E: E [faces outside] (Jaipur); K [faces centre] (Delhi); X [faces centre] (Agra); U [faces centre] (Chennai); S [faces outside] (Bhopal); N [faces centre] (Patna); G [faces outside] (Kochi).
4. E faces away from the centre, so E's right runs clockwise; 2 seat(s) that way is X.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-161 · L1 · easy · Square and rectangular arrangement · foundation

Six persons – D, G, J, L, N and Q – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- L sits immediately to the right of J.
- J sits second to the left of Q.
- D sits second to the right of L.
- D is an immediate neighbour of G.
- J sits at one of the shorter sides of the table.

Who sits immediately to the left of D?

- **A.** J  _(error: not at that seat)_
- **B.** Q ✅
- **C.** L  _(error: counted one seat too far)_
- **D.** G  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the right of L.' and 'J sits second to the left of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [shorter side]; Q [longer side]; L [longer side]; J [shorter side]; N [longer side]; G [longer side].
4. D faces the centre, so D's left runs clockwise; 1 seat(s) that way is Q.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-162 · L1 · easy · Square and rectangular arrangement · foundation

Six persons – D, G, J, L, N and Q – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- L sits immediately to the right of J.
- J sits second to the left of Q.
- D sits second to the right of L.
- D is an immediate neighbour of G.
- J sits at one of the shorter sides of the table.

Who sits opposite J?

- **A.** G  _(error: seat next to the opposite seat)_
- **B.** Q  _(error: seat next to the opposite seat)_
- **C.** L  _(error: not opposite)_
- **D.** D ✅

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the right of L.' and 'J sits second to the left of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [shorter side]; Q [longer side]; L [longer side]; J [shorter side]; N [longer side]; G [longer side].
4. The seat 3 places away from J in either direction is D's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-163 · L1 · easy · Square and rectangular arrangement · foundation

Six persons – D, G, J, L, N and Q – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- L sits immediately to the right of J.
- J sits second to the left of Q.
- D sits second to the right of L.
- D is an immediate neighbour of G.
- J sits at one of the shorter sides of the table.

What is the position of D with respect to L?

- **A.** Second to the left  _(error: direction reversed)_
- **B.** Third to the right  _(error: counted one seat extra)_
- **C.** Second to the right ✅
- **D.** Third to the left  _(error: reversed and off by one)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the right of L.' and 'J sits second to the left of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [shorter side]; Q [longer side]; L [longer side]; J [shorter side]; N [longer side]; G [longer side].
4. L faces the centre; counted from L's own right/left, D is second to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-164 · L1 · easy · Square and rectangular arrangement · foundation

Six persons – D, G, J, L, N and Q – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- L sits immediately to the right of J.
- J sits second to the left of Q.
- D sits second to the right of L.
- D is an immediate neighbour of G.
- J sits at one of the shorter sides of the table.

Which one of these statements is correct?

- **A.** Only one person sits between G and Q when counted from the left of G. ✅
- **B.** L sits at one of the shorter sides of the table.  _(error: false in the solved arrangement)_
- **C.** Only one person sits between Q and N when counted from the right of Q.  _(error: false in the solved arrangement)_
- **D.** Only one person sits between G and L when counted from the left of G.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 5 conditions.
2. Start from the most restrictive position clue(s): 'D sits second to the right of L.' and 'J sits second to the left of Q.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [shorter side]; Q [longer side]; L [longer side]; J [shorter side]; N [longer side]; G [longer side].
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-165 · L1 · easy · Square and rectangular arrangement · foundation

Six persons – N, P, R, S, T and V – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- S sits immediately to the right of R.
- S sits at one of the shorter sides of the table.
- Only one person sits between V and T when counted from the left of V.
- Only one person sits between P and S when counted from the right of P.

Who sits second to the left of V?

- **A.** R  _(error: direction reversed)_
- **B.** S  _(error: counted one seat too far)_
- **C.** N  _(error: counted one seat short)_
- **D.** T ✅

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only one person sits between P and S when counted from the right of P.' and 'Only one person sits between V and T when counted from the left of V.'; then place the others by elimination.
3. Solved arrangement — Clockwise from V: V [shorter side]; N [longer side]; T [longer side]; S [shorter side]; R [longer side]; P [longer side].
4. V faces the centre, so V's left runs clockwise; 2 seat(s) that way is T.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-166 · L1 · easy · Square and rectangular arrangement · foundation

Six persons – N, P, R, S, T and V – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- S sits immediately to the right of R.
- S sits at one of the shorter sides of the table.
- Only one person sits between V and T when counted from the left of V.
- Only one person sits between P and S when counted from the right of P.

What is the position of N with respect to S?

- **A.** Second to the right ✅
- **B.** Second to the left  _(error: direction reversed)_
- **C.** Third to the left  _(error: reversed and off by one)_
- **D.** Third to the right  _(error: counted one seat extra)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only one person sits between P and S when counted from the right of P.' and 'Only one person sits between V and T when counted from the left of V.'; then place the others by elimination.
3. Solved arrangement — Clockwise from V: V [shorter side]; N [longer side]; T [longer side]; S [shorter side]; R [longer side]; P [longer side].
4. S faces the centre; counted from S's own right/left, N is second to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-167 · L1 · easy · Square and rectangular arrangement · foundation

Six persons – N, P, R, S, T and V – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- S sits immediately to the right of R.
- S sits at one of the shorter sides of the table.
- Only one person sits between V and T when counted from the left of V.
- Only one person sits between P and S when counted from the right of P.

Which one of these statements is correct?

- **A.** P sits immediately to the left of T.  _(error: false in the solved arrangement)_
- **B.** P is not an immediate neighbour of V.  _(error: false in the solved arrangement)_
- **C.** T sits immediately to the right of P.  _(error: false in the solved arrangement)_
- **D.** S sits immediately to the left of T. ✅

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only one person sits between P and S when counted from the right of P.' and 'Only one person sits between V and T when counted from the left of V.'; then place the others by elimination.
3. Solved arrangement — Clockwise from V: V [shorter side]; N [longer side]; T [longer side]; S [shorter side]; R [longer side]; P [longer side].
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-168 · L1 · easy · Square and rectangular arrangement · foundation

Six persons – N, P, R, S, T and V – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- S sits immediately to the right of R.
- S sits at one of the shorter sides of the table.
- Only one person sits between V and T when counted from the left of V.
- Only one person sits between P and S when counted from the right of P.

Who sits opposite S?

- **A.** R  _(error: not opposite)_
- **B.** V ✅
- **C.** P  _(error: seat next to the opposite seat)_
- **D.** N  _(error: seat next to the opposite seat)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 4 conditions.
2. Start from the most restrictive position clue(s): 'Only one person sits between P and S when counted from the right of P.' and 'Only one person sits between V and T when counted from the left of V.'; then place the others by elimination.
3. Solved arrangement — Clockwise from V: V [shorter side]; N [longer side]; T [longer side]; S [shorter side]; R [longer side]; P [longer side].
4. The seat 3 places away from S in either direction is V's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-169 · L2 · medium · Square and rectangular arrangement · foundation

Six persons – A, B, E, H, K and M – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- H sits on one of the longer sides of the table.
- A sits second to the left of E.
- H is an immediate neighbour of M.
- K sits opposite M.
- B sits second to the right of H.
- K sits on one of the longer sides of the table.

What is the position of M with respect to E?

- **A.** Second to the right ✅
- **B.** Second to the left  _(error: direction reversed)_
- **C.** Third to the left  _(error: reversed and off by one)_
- **D.** Third to the right  _(error: counted one seat extra)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'A sits second to the left of E.' and 'B sits second to the right of H.'; then place the others by elimination.
3. Solved arrangement — Clockwise from E: E [shorter side]; K [longer side]; A [longer side]; B [shorter side]; M [longer side]; H [longer side].
4. E faces the centre; counted from E's own right/left, M is second to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-170 · L2 · medium · Square and rectangular arrangement · foundation

Six persons – A, B, E, H, K and M – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- H sits on one of the longer sides of the table.
- A sits second to the left of E.
- H is an immediate neighbour of M.
- K sits opposite M.
- B sits second to the right of H.
- K sits on one of the longer sides of the table.

Who sits second to the right of A?

- **A.** E ✅
- **B.** K  _(error: counted one seat short)_
- **C.** H  _(error: counted one seat too far)_
- **D.** M  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'A sits second to the left of E.' and 'B sits second to the right of H.'; then place the others by elimination.
3. Solved arrangement — Clockwise from E: E [shorter side]; K [longer side]; A [longer side]; B [shorter side]; M [longer side]; H [longer side].
4. A faces the centre, so A's right runs anticlockwise; 2 seat(s) that way is E.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-171 · L2 · medium · Square and rectangular arrangement · foundation

Six persons – A, B, E, H, K and M – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- H sits on one of the longer sides of the table.
- A sits second to the left of E.
- H is an immediate neighbour of M.
- K sits opposite M.
- B sits second to the right of H.
- K sits on one of the longer sides of the table.

Who sits opposite A?

- **A.** E  _(error: seat next to the opposite seat)_
- **B.** H ✅
- **C.** M  _(error: seat next to the opposite seat)_
- **D.** B  _(error: not opposite)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'A sits second to the left of E.' and 'B sits second to the right of H.'; then place the others by elimination.
3. Solved arrangement — Clockwise from E: E [shorter side]; K [longer side]; A [longer side]; B [shorter side]; M [longer side]; H [longer side].
4. The seat 3 places away from A in either direction is H's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-172 · L2 · medium · Square and rectangular arrangement · foundation

Six persons – A, B, E, H, K and M – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre.

- H sits on one of the longer sides of the table.
- A sits second to the left of E.
- H is an immediate neighbour of M.
- K sits opposite M.
- B sits second to the right of H.
- K sits on one of the longer sides of the table.

Which one of these statements is correct?

- **A.** B is not an immediate neighbour of M.  _(error: false in the solved arrangement)_
- **B.** M sits immediately to the right of E.  _(error: false in the solved arrangement)_
- **C.** K sits immediately to the left of A.  _(error: false in the solved arrangement)_
- **D.** M sits immediately to the left of B. ✅

**Working**

1. Exhaustive enumeration over 360 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'A sits second to the left of E.' and 'B sits second to the right of H.'; then place the others by elimination.
3. Solved arrangement — Clockwise from E: E [shorter side]; K [longer side]; A [longer side]; B [shorter side]; M [longer side]; H [longer side].
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-173 · L2 · medium · Square and rectangular arrangement · foundation

Eight persons – D, G, J, L, N, Q, T and W – sit around a square table: four sit at the four corners and four sit one at the middle of each side, all facing the centre.

- N sits at one of the corners.
- Only two persons sit between L and T when counted from the right of L.
- D is an immediate neighbour of G.
- J sits third to the right of G.
- G sits second to the left of W.
- G sits third to the right of N.
- Only two persons sit between D and T when counted from the left of D.

Who sits opposite D?

- **A.** W  _(error: seat next to the opposite seat)_
- **B.** G  _(error: not opposite)_
- **C.** J ✅
- **D.** T  _(error: seat next to the opposite seat)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 7 conditions.
2. Start from the most restrictive position clue(s): 'G sits second to the left of W.' and 'G sits third to the right of N.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [corner]; Q [middle of side]; N [corner]; T [middle of side]; J [corner]; W [middle of side]; L [corner]; G [middle of side].
4. The seat 4 places away from D in either direction is J's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-174 · L2 · medium · Square and rectangular arrangement · foundation

Eight persons – D, G, J, L, N, Q, T and W – sit around a square table: four sit at the four corners and four sit one at the middle of each side, all facing the centre.

- N sits at one of the corners.
- Only two persons sit between L and T when counted from the right of L.
- D is an immediate neighbour of G.
- J sits third to the right of G.
- G sits second to the left of W.
- G sits third to the right of N.
- Only two persons sit between D and T when counted from the left of D.

Who sits third to the left of T?

- **A.** D  _(error: direction reversed)_
- **B.** W  _(error: counted one seat short)_
- **C.** L ✅
- **D.** G  _(error: counted one seat too far)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 7 conditions.
2. Start from the most restrictive position clue(s): 'G sits second to the left of W.' and 'G sits third to the right of N.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [corner]; Q [middle of side]; N [corner]; T [middle of side]; J [corner]; W [middle of side]; L [corner]; G [middle of side].
4. T faces the centre, so T's left runs clockwise; 3 seat(s) that way is L.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-175 · L2 · medium · Square and rectangular arrangement · foundation

Eight persons – D, G, J, L, N, Q, T and W – sit around a square table: four sit at the four corners and four sit one at the middle of each side, all facing the centre.

- N sits at one of the corners.
- Only two persons sit between L and T when counted from the right of L.
- D is an immediate neighbour of G.
- J sits third to the right of G.
- G sits second to the left of W.
- G sits third to the right of N.
- Only two persons sit between D and T when counted from the left of D.

What is the position of G with respect to J?

- **A.** Fourth to the right  _(error: reversed and off by one)_
- **B.** Third to the left ✅
- **C.** Fourth to the left  _(error: counted one seat extra)_
- **D.** Third to the right  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 7 conditions.
2. Start from the most restrictive position clue(s): 'G sits second to the left of W.' and 'G sits third to the right of N.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [corner]; Q [middle of side]; N [corner]; T [middle of side]; J [corner]; W [middle of side]; L [corner]; G [middle of side].
4. J faces the centre; counted from J's own right/left, G is third to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-176 · L2 · medium · Square and rectangular arrangement · foundation

Eight persons – D, G, J, L, N, Q, T and W – sit around a square table: four sit at the four corners and four sit one at the middle of each side, all facing the centre.

- N sits at one of the corners.
- Only two persons sit between L and T when counted from the right of L.
- D is an immediate neighbour of G.
- J sits third to the right of G.
- G sits second to the left of W.
- G sits third to the right of N.
- Only two persons sit between D and T when counted from the left of D.

Which one of these statements is correct?

- **A.** N sits third to the left of W.  _(error: false in the solved arrangement)_
- **B.** G sits third to the right of T.  _(error: false in the solved arrangement)_
- **C.** G sits second to the right of W.  _(error: false in the solved arrangement)_
- **D.** Q sits third to the left of L. ✅

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 7 conditions.
2. Start from the most restrictive position clue(s): 'G sits second to the left of W.' and 'G sits third to the right of N.'; then place the others by elimination.
3. Solved arrangement — Clockwise from D: D [corner]; Q [middle of side]; N [corner]; T [middle of side]; J [corner]; W [middle of side]; L [corner]; G [middle of side].
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-177 · L2 · medium · Square and rectangular arrangement · officer

Eight persons – B, D, H, L, Q, T, X and Z – sit around a square table: four sit at the four corners and four sit one at the middle of each side, all facing the centre.

- X sits second to the left of T.
- T sits immediately to the right of H.
- D sits third to the left of X.
- Only one person sits between L and D when counted from the right of L.
- D sits at the middle of one of the sides.
- B sits immediately to the right of Z.

Who sits third to the right of D?

- **A.** H  _(error: counted one seat too far)_
- **B.** B  _(error: counted one seat short)_
- **C.** T  _(error: direction reversed)_
- **D.** X ✅

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'B sits immediately to the right of Z.' and 'D sits third to the left of X.'; then place the others by elimination.
3. Solved arrangement — Clockwise from X: X [corner]; B [middle of side]; Z [corner]; D [middle of side]; Q [corner]; L [middle of side]; T [corner]; H [middle of side].
4. D faces the centre, so D's right runs anticlockwise; 3 seat(s) that way is X.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-178 · L2 · medium · Square and rectangular arrangement · officer

Eight persons – B, D, H, L, Q, T, X and Z – sit around a square table: four sit at the four corners and four sit one at the middle of each side, all facing the centre.

- X sits second to the left of T.
- T sits immediately to the right of H.
- D sits third to the left of X.
- Only one person sits between L and D when counted from the right of L.
- D sits at the middle of one of the sides.
- B sits immediately to the right of Z.

Who sits opposite D?

- **A.** H ✅
- **B.** X  _(error: seat next to the opposite seat)_
- **C.** T  _(error: seat next to the opposite seat)_
- **D.** B  _(error: not opposite)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'B sits immediately to the right of Z.' and 'D sits third to the left of X.'; then place the others by elimination.
3. Solved arrangement — Clockwise from X: X [corner]; B [middle of side]; Z [corner]; D [middle of side]; Q [corner]; L [middle of side]; T [corner]; H [middle of side].
4. The seat 4 places away from D in either direction is H's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-179 · L2 · medium · Square and rectangular arrangement · officer

Eight persons – B, D, H, L, Q, T, X and Z – sit around a square table: four sit at the four corners and four sit one at the middle of each side, all facing the centre.

- X sits second to the left of T.
- T sits immediately to the right of H.
- D sits third to the left of X.
- Only one person sits between L and D when counted from the right of L.
- D sits at the middle of one of the sides.
- B sits immediately to the right of Z.

Which one of these statements is correct?

- **A.** B sits opposite L. ✅
- **B.** B sits opposite Q.  _(error: false in the solved arrangement)_
- **C.** H sits at one of the corners.  _(error: false in the solved arrangement)_
- **D.** B sits third to the left of H.  _(error: false in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'B sits immediately to the right of Z.' and 'D sits third to the left of X.'; then place the others by elimination.
3. Solved arrangement — Clockwise from X: X [corner]; B [middle of side]; Z [corner]; D [middle of side]; Q [corner]; L [middle of side]; T [corner]; H [middle of side].
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-180 · L2 · medium · Square and rectangular arrangement · officer

Eight persons – B, D, H, L, Q, T, X and Z – sit around a square table: four sit at the four corners and four sit one at the middle of each side, all facing the centre.

- X sits second to the left of T.
- T sits immediately to the right of H.
- D sits third to the left of X.
- Only one person sits between L and D when counted from the right of L.
- D sits at the middle of one of the sides.
- B sits immediately to the right of Z.

What is the position of X with respect to Z?

- **A.** Third to the right  _(error: counted one seat extra)_
- **B.** Third to the left  _(error: reversed and off by one)_
- **C.** Second to the left  _(error: direction reversed)_
- **D.** Second to the right ✅

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'B sits immediately to the right of Z.' and 'D sits third to the left of X.'; then place the others by elimination.
3. Solved arrangement — Clockwise from X: X [corner]; B [middle of side]; Z [corner]; D [middle of side]; Q [corner]; L [middle of side]; T [corner]; H [middle of side].
4. Z faces the centre; counted from Z's own right/left, X is second to the right.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-181 · L2 · medium · Square and rectangular arrangement · officer

Six persons – A, B, E, H, K and M – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre. Each of them likes a different fruit among Apple, Banana, Guava, Litchi, Mango and Papaya.

- The one who likes Litchi sits on one of the longer sides of the table.
- B sits at one of the shorter sides of the table.
- The one who likes Mango sits second to the left of A.
- The one who likes Banana sits immediately to the left of H.
- The one who likes Apple sits second to the right of B.
- M sits immediately to the left of A.
- K sits second to the left of E.
- Only one person sits between the one who likes Guava and E when counted from the right of the one who likes Guava.

Who sits second to the right of the one who likes Mango?

- **A.** H  _(error: counted one seat too far)_
- **B.** A ✅
- **C.** K  _(error: direction reversed)_
- **D.** M  _(error: counted one seat short)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders × 720 fruit assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'K sits second to the left of E.' and 'M sits immediately to the left of A.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [shorter side] (Banana); M [longer side] (Apple); E [longer side] (Mango); B [shorter side] (Papaya); K [longer side] (Guava); H [longer side] (Litchi).
4. E faces the centre, so E's right runs anticlockwise; 2 seat(s) that way is A.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-182 · L2 · medium · Square and rectangular arrangement · officer

Six persons – A, B, E, H, K and M – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre. Each of them likes a different fruit among Apple, Banana, Guava, Litchi, Mango and Papaya.

- The one who likes Litchi sits on one of the longer sides of the table.
- B sits at one of the shorter sides of the table.
- The one who likes Mango sits second to the left of A.
- The one who likes Banana sits immediately to the left of H.
- The one who likes Apple sits second to the right of B.
- M sits immediately to the left of A.
- K sits second to the left of E.
- Only one person sits between the one who likes Guava and E when counted from the right of the one who likes Guava.

Who sits second to the right of M?

- **A.** K  _(error: counted one seat too far)_
- **B.** H ✅
- **C.** B  _(error: direction reversed)_
- **D.** A  _(error: counted one seat short)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders × 720 fruit assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'K sits second to the left of E.' and 'M sits immediately to the left of A.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [shorter side] (Banana); M [longer side] (Apple); E [longer side] (Mango); B [shorter side] (Papaya); K [longer side] (Guava); H [longer side] (Litchi).
4. M faces the centre, so M's right runs anticlockwise; 2 seat(s) that way is H.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-183 · L2 · medium · Square and rectangular arrangement · officer

Six persons – A, B, E, H, K and M – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre. Each of them likes a different fruit among Apple, Banana, Guava, Litchi, Mango and Papaya.

- The one who likes Litchi sits on one of the longer sides of the table.
- B sits at one of the shorter sides of the table.
- The one who likes Mango sits second to the left of A.
- The one who likes Banana sits immediately to the left of H.
- The one who likes Apple sits second to the right of B.
- M sits immediately to the left of A.
- K sits second to the left of E.
- Only one person sits between the one who likes Guava and E when counted from the right of the one who likes Guava.

Which fruit does K like?

- **A.** Papaya  _(error: attribute of B, a neighbour of K)_
- **B.** Guava ✅
- **C.** Litchi  _(error: attribute of H, a neighbour of K)_
- **D.** Apple  _(error: attribute of M)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders × 720 fruit assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'K sits second to the left of E.' and 'M sits immediately to the left of A.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [shorter side] (Banana); M [longer side] (Apple); E [longer side] (Mango); B [shorter side] (Papaya); K [longer side] (Guava); H [longer side] (Litchi).
4. K likes Guava in the solved arrangement.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the attribute off the solved arrangement, not off the nearest clue that mentions it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-184 · L2 · medium · Square and rectangular arrangement · officer

Six persons – A, B, E, H, K and M – sit around a rectangular table: two sit on each of the longer sides and one sits at each of the shorter sides, all facing the centre. Each of them likes a different fruit among Apple, Banana, Guava, Litchi, Mango and Papaya.

- The one who likes Litchi sits on one of the longer sides of the table.
- B sits at one of the shorter sides of the table.
- The one who likes Mango sits second to the left of A.
- The one who likes Banana sits immediately to the left of H.
- The one who likes Apple sits second to the right of B.
- M sits immediately to the left of A.
- K sits second to the left of E.
- Only one person sits between the one who likes Guava and E when counted from the right of the one who likes Guava.

Who sits opposite A?

- **A.** B ✅
- **B.** K  _(error: seat next to the opposite seat)_
- **C.** E  _(error: seat next to the opposite seat)_
- **D.** H  _(error: not opposite)_

**Working**

1. Exhaustive enumeration over 360 seat/position orders × 720 fruit assignments leaves exactly one arrangement that satisfies all 8 conditions.
2. Start from the most restrictive position clue(s): 'K sits second to the left of E.' and 'M sits immediately to the left of A.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [shorter side] (Banana); M [longer side] (Apple); E [longer side] (Mango); B [shorter side] (Papaya); K [longer side] (Guava); H [longer side] (Litchi).
4. The seat 3 places away from A in either direction is B's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-185 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – C, D, F, G, J, K, L and M – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre.

- L sits second to the right of M.
- F sits at one of the corners.
- C sits second to the right of J.
- D sits second to the left of J.
- C sits immediately to the right of F.
- K is an immediate neighbour of L.

Who sits second to the right of J?

- **A.** G  _(error: counted one seat short)_
- **B.** C ✅
- **C.** F  _(error: counted one seat too far)_
- **D.** D  _(error: treated J as facing the centre)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'C sits immediately to the right of F.' and 'C sits second to the right of J.'; then place the others by elimination.
3. Solved arrangement — Clockwise from G: G [faces centre, corner]; C [faces outside, middle of side]; F [faces centre, corner]; K [faces outside, middle of side]; L [faces centre, corner]; D [faces outside, middle of side]; M [faces centre, corner]; J [faces outside, middle of side].
4. J faces away from the centre, so J's right runs clockwise; 2 seat(s) that way is C.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-186 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – C, D, F, G, J, K, L and M – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre.

- L sits second to the right of M.
- F sits at one of the corners.
- C sits second to the right of J.
- D sits second to the left of J.
- C sits immediately to the right of F.
- K is an immediate neighbour of L.

What is the position of F with respect to D?

- **A.** Third to the left ✅
- **B.** Third to the right  _(error: direction reversed)_
- **C.** Fourth to the right  _(error: reversed and off by one)_
- **D.** Fourth to the left  _(error: counted one seat extra)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'C sits immediately to the right of F.' and 'C sits second to the right of J.'; then place the others by elimination.
3. Solved arrangement — Clockwise from G: G [faces centre, corner]; C [faces outside, middle of side]; F [faces centre, corner]; K [faces outside, middle of side]; L [faces centre, corner]; D [faces outside, middle of side]; M [faces centre, corner]; J [faces outside, middle of side].
4. D faces away from the centre; counted from D's own right/left, F is third to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-187 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – C, D, F, G, J, K, L and M – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre.

- L sits second to the right of M.
- F sits at one of the corners.
- C sits second to the right of J.
- D sits second to the left of J.
- C sits immediately to the right of F.
- K is an immediate neighbour of L.

Which one of these statements is incorrect?

- **A.** Only one person sits between G and M when counted from the right of G.  _(error: this statement is true in the solved arrangement)_
- **B.** Only one person sits between J and D when counted from the left of J.  _(error: this statement is true in the solved arrangement)_
- **C.** Only one person sits between M and L when counted from the left of M. ✅
- **D.** Only two persons sit between G and D when counted from the right of G.  _(error: this statement is true in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'C sits immediately to the right of F.' and 'C sits second to the right of J.'; then place the others by elimination.
3. Solved arrangement — Clockwise from G: G [faces centre, corner]; C [faces outside, middle of side]; F [faces centre, corner]; K [faces outside, middle of side]; L [faces centre, corner]; D [faces outside, middle of side]; M [faces centre, corner]; J [faces outside, middle of side].
4. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-188 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – C, D, F, G, J, K, L and M – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre.

- L sits second to the right of M.
- F sits at one of the corners.
- C sits second to the right of J.
- D sits second to the left of J.
- C sits immediately to the right of F.
- K is an immediate neighbour of L.

Who sits opposite K?

- **A.** J ✅
- **B.** G  _(error: seat next to the opposite seat)_
- **C.** C  _(error: not opposite)_
- **D.** M  _(error: seat next to the opposite seat)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders leaves exactly one arrangement that satisfies all 6 conditions.
2. Start from the most restrictive position clue(s): 'C sits immediately to the right of F.' and 'C sits second to the right of J.'; then place the others by elimination.
3. Solved arrangement — Clockwise from G: G [faces centre, corner]; C [faces outside, middle of side]; F [faces centre, corner]; K [faces outside, middle of side]; L [faces centre, corner]; D [faces outside, middle of side]; M [faces centre, corner]; J [faces outside, middle of side].
4. The seat 4 places away from K in either direction is J's.

**Formula:** Unique arrangement by case elimination  
**Trap:** Opposite means exactly half-way round the table.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-189 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Some of them face the centre and the others face away from the centre.

- F sits immediately to the right of P.
- A faces the centre.
- S faces away from the centre.
- Y sits third to the left of J.
- S and Y face the same direction.
- A and M face the same direction.
- S sits opposite V.
- S sits second to the right of F.
- F and S face opposite directions.
- Both immediate neighbours of M face the centre.
- F sits at one of the corners.

Who sits second to the right of Y?

- **A.** F  _(error: counted one seat short)_
- **B.** P ✅
- **C.** A  _(error: treated Y as facing the centre)_
- **D.** V  _(error: counted one seat too far)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'S sits opposite V.' and 'F sits at one of the corners.'; then place the others by elimination.
3. Solved arrangement — Clockwise from J: J [faces centre, corner]; A [faces centre, middle of side]; S [faces outside, corner]; Y [faces outside, middle of side]; F [faces centre, corner]; P [faces centre, middle of side]; V [faces centre, corner]; M [faces centre, middle of side].
4. Y faces away from the centre, so Y's right runs clockwise; 2 seat(s) that way is P.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-190 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Some of them face the centre and the others face away from the centre.

- F sits immediately to the right of P.
- A faces the centre.
- S faces away from the centre.
- Y sits third to the left of J.
- S and Y face the same direction.
- A and M face the same direction.
- S sits opposite V.
- S sits second to the right of F.
- F and S face opposite directions.
- Both immediate neighbours of M face the centre.
- F sits at one of the corners.

How many persons face the centre?

- **A.** Seven  _(error: off by one)_
- **B.** Two  _(error: counted those facing outside)_
- **C.** Five  _(error: off by one)_
- **D.** Six ✅

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'S sits opposite V.' and 'F sits at one of the corners.'; then place the others by elimination.
3. Solved arrangement — Clockwise from J: J [faces centre, corner]; A [faces centre, middle of side]; S [faces outside, corner]; Y [faces outside, middle of side]; F [faces centre, corner]; P [faces centre, middle of side]; V [faces centre, corner]; M [faces centre, middle of side].
4. Facing the centre: A, F, J, M, P, V.

**Formula:** Unique arrangement by case elimination  
**Trap:** Fix every facing before counting.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-191 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Some of them face the centre and the others face away from the centre.

- F sits immediately to the right of P.
- A faces the centre.
- S faces away from the centre.
- Y sits third to the left of J.
- S and Y face the same direction.
- A and M face the same direction.
- S sits opposite V.
- S sits second to the right of F.
- F and S face opposite directions.
- Both immediate neighbours of M face the centre.
- F sits at one of the corners.

Which one of these statements is correct?

- **A.** S and V face the same direction.  _(error: false in the solved arrangement)_
- **B.** F sits third to the left of V.  _(error: false in the solved arrangement)_
- **C.** V sits second to the right of M.  _(error: false in the solved arrangement)_
- **D.** S sits third to the left of M. ✅

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'S sits opposite V.' and 'F sits at one of the corners.'; then place the others by elimination.
3. Solved arrangement — Clockwise from J: J [faces centre, corner]; A [faces centre, middle of side]; S [faces outside, corner]; Y [faces outside, middle of side]; F [faces centre, corner]; P [faces centre, middle of side]; V [faces centre, corner]; M [faces centre, middle of side].
4. Only this statement holds in the unique arrangement; each of the others contradicts it.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-192 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – A, F, J, M, P, S, V and Y – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Some of them face the centre and the others face away from the centre.

- F sits immediately to the right of P.
- A faces the centre.
- S faces away from the centre.
- Y sits third to the left of J.
- S and Y face the same direction.
- A and M face the same direction.
- S sits opposite V.
- S sits second to the right of F.
- F and S face opposite directions.
- Both immediate neighbours of M face the centre.
- F sits at one of the corners.

What is the position of J with respect to S?

- **A.** Second to the left ✅
- **B.** Second to the right  _(error: direction reversed)_
- **C.** Third to the left  _(error: counted one seat extra)_
- **D.** Third to the right  _(error: reversed and off by one)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 254 facing patterns leaves exactly one arrangement that satisfies all 11 conditions.
2. Start from the most restrictive position clue(s): 'S sits opposite V.' and 'F sits at one of the corners.'; then place the others by elimination.
3. Solved arrangement — Clockwise from J: J [faces centre, corner]; A [faces centre, middle of side]; S [faces outside, corner]; Y [faces outside, middle of side]; F [faces centre, corner]; P [faces centre, middle of side]; V [faces centre, corner]; M [faces centre, middle of side].
4. S faces away from the centre; counted from S's own right/left, J is second to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-193 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – A, B, E, H, K, M, Q and U – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre. Each of them works in a different department among Admin, Audit, Finance, HR, IT, Legal, Marketing and Sales.

- The one who works in Audit sits third to the left of H.
- The one who works in Sales sits immediately to the right of E.
- The one who works in IT sits at one of the corners.
- Only one person sits between A and the one who works in Admin when counted from the right of A.
- A is an immediate neighbour of E.
- M sits at one of the corners.
- Q sits immediately to the right of K.
- The one who works in Legal sits opposite the one who works in Marketing.
- U sits third to the right of A.
- H sits third to the left of K.
- The one who works in Legal is not an immediate neighbour of M.
- U sits third to the left of M.
- The one who works in Finance sits immediately to the right of B.

Who sits third to the left of H?

- **A.** U  _(error: counted one seat short)_
- **B.** K ✅
- **C.** M  _(error: treated H as facing the centre)_
- **D.** Q  _(error: counted one seat too far)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 40,320 dept assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'H sits third to the left of K.' and 'Q sits immediately to the right of K.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [faces centre, corner] (IT); E [faces outside, middle of side] (HR); M [faces centre, corner] (Sales); Q [faces outside, middle of side] (Marketing); K [faces centre, corner] (Audit); U [faces outside, middle of side] (Finance); B [faces centre, corner] (Admin); H [faces outside, middle of side] (Legal).
4. H faces away from the centre, so H's left runs anticlockwise; 3 seat(s) that way is K.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-194 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – A, B, E, H, K, M, Q and U – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre. Each of them works in a different department among Admin, Audit, Finance, HR, IT, Legal, Marketing and Sales.

- The one who works in Audit sits third to the left of H.
- The one who works in Sales sits immediately to the right of E.
- The one who works in IT sits at one of the corners.
- Only one person sits between A and the one who works in Admin when counted from the right of A.
- A is an immediate neighbour of E.
- M sits at one of the corners.
- Q sits immediately to the right of K.
- The one who works in Legal sits opposite the one who works in Marketing.
- U sits third to the right of A.
- H sits third to the left of K.
- The one who works in Legal is not an immediate neighbour of M.
- U sits third to the left of M.
- The one who works in Finance sits immediately to the right of B.

In which department does U work?

- **A.** Audit  _(error: attribute of K, a neighbour of U)_
- **B.** Finance ✅
- **C.** Sales  _(error: attribute of M)_
- **D.** Admin  _(error: attribute of B, a neighbour of U)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 40,320 dept assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'H sits third to the left of K.' and 'Q sits immediately to the right of K.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [faces centre, corner] (IT); E [faces outside, middle of side] (HR); M [faces centre, corner] (Sales); Q [faces outside, middle of side] (Marketing); K [faces centre, corner] (Audit); U [faces outside, middle of side] (Finance); B [faces centre, corner] (Admin); H [faces outside, middle of side] (Legal).
4. U works in Finance in the solved arrangement.

**Formula:** Unique arrangement by case elimination  
**Trap:** Read the attribute off the solved arrangement, not off the nearest clue that mentions it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-195 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – A, B, E, H, K, M, Q and U – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre. Each of them works in a different department among Admin, Audit, Finance, HR, IT, Legal, Marketing and Sales.

- The one who works in Audit sits third to the left of H.
- The one who works in Sales sits immediately to the right of E.
- The one who works in IT sits at one of the corners.
- Only one person sits between A and the one who works in Admin when counted from the right of A.
- A is an immediate neighbour of E.
- M sits at one of the corners.
- Q sits immediately to the right of K.
- The one who works in Legal sits opposite the one who works in Marketing.
- U sits third to the right of A.
- H sits third to the left of K.
- The one who works in Legal is not an immediate neighbour of M.
- U sits third to the left of M.
- The one who works in Finance sits immediately to the right of B.

Three of the following four are alike in a certain way based on their positions in the arrangement and so form a group. Which one does not belong to that group?

- **A.** A  _(error: belongs to the group (facing the centre))_
- **B.** K  _(error: belongs to the group (facing the centre))_
- **C.** H ✅
- **D.** M  _(error: belongs to the group (facing the centre))_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 40,320 dept assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'H sits third to the left of K.' and 'Q sits immediately to the right of K.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [faces centre, corner] (IT); E [faces outside, middle of side] (HR); M [faces centre, corner] (Sales); Q [faces outside, middle of side] (Marketing); K [faces centre, corner] (Audit); U [faces outside, middle of side] (Finance); B [faces centre, corner] (Admin); H [faces outside, middle of side] (Legal).
4. M, K, A are all facing the centre; H is not.

**Formula:** Unique arrangement by case elimination  
**Trap:** Look for the positional property the three share, not for the letters' alphabetical pattern.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-196 · L3 · hard · Square and rectangular arrangement · officer

Eight persons – A, B, E, H, K, M, Q and U – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre. Each of them works in a different department among Admin, Audit, Finance, HR, IT, Legal, Marketing and Sales.

- The one who works in Audit sits third to the left of H.
- The one who works in Sales sits immediately to the right of E.
- The one who works in IT sits at one of the corners.
- Only one person sits between A and the one who works in Admin when counted from the right of A.
- A is an immediate neighbour of E.
- M sits at one of the corners.
- Q sits immediately to the right of K.
- The one who works in Legal sits opposite the one who works in Marketing.
- U sits third to the right of A.
- H sits third to the left of K.
- The one who works in Legal is not an immediate neighbour of M.
- U sits third to the left of M.
- The one who works in Finance sits immediately to the right of B.

What is the position of Q with respect to M?

- **A.** Second to the right  _(error: reversed and off by one)_
- **B.** Immediately to the left ✅
- **C.** Second to the left  _(error: counted one seat extra)_
- **D.** Immediately to the right  _(error: direction reversed)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 40,320 dept assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'H sits third to the left of K.' and 'Q sits immediately to the right of K.'; then place the others by elimination.
3. Solved arrangement — Clockwise from A: A [faces centre, corner] (IT); E [faces outside, middle of side] (HR); M [faces centre, corner] (Sales); Q [faces outside, middle of side] (Marketing); K [faces centre, corner] (Audit); U [faces outside, middle of side] (Finance); B [faces centre, corner] (Admin); H [faces outside, middle of side] (Legal).
4. M faces the centre; counted from M's own right/left, Q is immediately to the left.

**Formula:** Unique arrangement by case elimination  
**Trap:** Positions are always read from the reference person's facing.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-197 · L4 · hard · Square and rectangular arrangement · officer

Eight persons – N, P, R, S, T, V, W and Y – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Indore, Jaipur, Kochi and Patna.

- The one from Kochi sits opposite W.
- T sits immediately to the left of the one from Bhopal.
- T sits second to the right of the one from Patna.
- P sits third to the right of W.
- The one from Agra sits second to the left of W.
- R sits immediately to the left of N.
- The one from Patna sits at one of the corners.
- The one from Delhi sits opposite T.
- W sits second to the left of R.
- N sits opposite the one from Chennai.
- The one from Jaipur sits second to the left of S.
- Only two persons sit between R and Y when counted from the right of R.
- V sits at the middle of one of the sides.

Who sits third to the right of the one from Jaipur?

- **A.** T  _(error: treated R as facing the centre)_
- **B.** V  _(error: counted one seat too far)_
- **C.** S  _(error: counted one seat short)_
- **D.** Y ✅

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 40,320 city assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'Only two persons sit between R and Y when counted from the right of R.' and 'P sits third to the right of W.'; then place the others by elimination.
3. Solved arrangement — Clockwise from N: N [faces centre, corner] (Patna); R [faces outside, middle of side] (Jaipur); P [faces centre, corner] (Delhi); S [faces outside, middle of side] (Kochi); Y [faces centre, corner] (Chennai); V [faces outside, middle of side] (Agra); T [faces centre, corner] (Indore); W [faces outside, middle of side] (Bhopal).
4. R faces away from the centre, so R's right runs clockwise; 3 seat(s) that way is Y.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-198 · L4 · hard · Square and rectangular arrangement · officer

Eight persons – N, P, R, S, T, V, W and Y – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Indore, Jaipur, Kochi and Patna.

- The one from Kochi sits opposite W.
- T sits immediately to the left of the one from Bhopal.
- T sits second to the right of the one from Patna.
- P sits third to the right of W.
- The one from Agra sits second to the left of W.
- R sits immediately to the left of N.
- The one from Patna sits at one of the corners.
- The one from Delhi sits opposite T.
- W sits second to the left of R.
- N sits opposite the one from Chennai.
- The one from Jaipur sits second to the left of S.
- Only two persons sit between R and Y when counted from the right of R.
- V sits at the middle of one of the sides.

Who is from Patna?

- **A.** R  _(error: neighbour of the correct person)_
- **B.** S  _(error: no clue links this person to that attribute)_
- **C.** W  _(error: neighbour of the correct person)_
- **D.** N ✅

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 40,320 city assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'Only two persons sit between R and Y when counted from the right of R.' and 'P sits third to the right of W.'; then place the others by elimination.
3. Solved arrangement — Clockwise from N: N [faces centre, corner] (Patna); R [faces outside, middle of side] (Jaipur); P [faces centre, corner] (Delhi); S [faces outside, middle of side] (Kochi); Y [faces centre, corner] (Chennai); V [faces outside, middle of side] (Agra); T [faces centre, corner] (Indore); W [faces outside, middle of side] (Bhopal).
4. N is from Patna.

**Formula:** Unique arrangement by case elimination  
**Trap:** Attribute clues often name the attribute, not the person; resolve them only after positions are fixed.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-199 · L4 · hard · Square and rectangular arrangement · officer

Eight persons – N, P, R, S, T, V, W and Y – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Indore, Jaipur, Kochi and Patna.

- The one from Kochi sits opposite W.
- T sits immediately to the left of the one from Bhopal.
- T sits second to the right of the one from Patna.
- P sits third to the right of W.
- The one from Agra sits second to the left of W.
- R sits immediately to the left of N.
- The one from Patna sits at one of the corners.
- The one from Delhi sits opposite T.
- W sits second to the left of R.
- N sits opposite the one from Chennai.
- The one from Jaipur sits second to the left of S.
- Only two persons sit between R and Y when counted from the right of R.
- V sits at the middle of one of the sides.

Which one of these statements is incorrect?

- **A.** The one from Indore sits opposite S. ✅
- **B.** The one from Patna sits opposite Y.  _(error: this statement is true in the solved arrangement)_
- **C.** P is not an immediate neighbour of V.  _(error: this statement is true in the solved arrangement)_
- **D.** R sits immediately to the right of P.  _(error: this statement is true in the solved arrangement)_

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 40,320 city assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'Only two persons sit between R and Y when counted from the right of R.' and 'P sits third to the right of W.'; then place the others by elimination.
3. Solved arrangement — Clockwise from N: N [faces centre, corner] (Patna); R [faces outside, middle of side] (Jaipur); P [faces centre, corner] (Delhi); S [faces outside, middle of side] (Kochi); Y [faces centre, corner] (Chennai); V [faces outside, middle of side] (Agra); T [faces centre, corner] (Indore); W [faces outside, middle of side] (Bhopal).
4. This statement fails in the unique arrangement; the other three hold.

**Formula:** Unique arrangement by case elimination  
**Trap:** Test every option against the final arrangement; a statement that merely sounds like a clue is not automatically true.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-200 · L4 · hard · Square and rectangular arrangement · officer

Eight persons – N, P, R, S, T, V, W and Y – sit around a square table: four sit at the four corners and four sit one at the middle of each side. Those at the corners face the centre and those at the middle of the sides face away from the centre. Each of them is from a different city among Agra, Bhopal, Chennai, Delhi, Indore, Jaipur, Kochi and Patna.

- The one from Kochi sits opposite W.
- T sits immediately to the left of the one from Bhopal.
- T sits second to the right of the one from Patna.
- P sits third to the right of W.
- The one from Agra sits second to the left of W.
- R sits immediately to the left of N.
- The one from Patna sits at one of the corners.
- The one from Delhi sits opposite T.
- W sits second to the left of R.
- N sits opposite the one from Chennai.
- The one from Jaipur sits second to the left of S.
- Only two persons sit between R and Y when counted from the right of R.
- V sits at the middle of one of the sides.

Who sits second to the left of W?

- **A.** Y  _(error: counted one seat too far)_
- **B.** T  _(error: counted one seat short)_
- **C.** R  _(error: treated W as facing the centre)_
- **D.** V ✅

**Working**

1. Exhaustive enumeration over 10,080 seat/position orders × 40,320 city assignments leaves exactly one arrangement that satisfies all 13 conditions.
2. Start from the most restrictive position clue(s): 'Only two persons sit between R and Y when counted from the right of R.' and 'P sits third to the right of W.'; then place the others by elimination.
3. Solved arrangement — Clockwise from N: N [faces centre, corner] (Patna); R [faces outside, middle of side] (Jaipur); P [faces centre, corner] (Delhi); S [faces outside, middle of side] (Kochi); Y [faces centre, corner] (Chennai); V [faces outside, middle of side] (Agra); T [faces centre, corner] (Indore); W [faces outside, middle of side] (Bhopal).
4. W faces away from the centre, so W's left runs anticlockwise; 2 seat(s) that way is V.

**Formula:** Unique arrangement by case elimination  
**Trap:** For a person facing the centre, right is anticlockwise; for one facing outside, right is clockwise.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-201 · L1 · easy · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. A, F and J are among them; the number of people in the row is not stated.

- J is 10th to the right of A.
- F sits immediately to the right of J.
- As many persons sit to the left of A as to the right of F.
- J is 11th from the left end.

How many persons sit in the row?

- **A.** 12 ✅
- **B.** 14  _(error: counted both anchor persons again)_
- **C.** 13  _(error: counted one seat extra at an end)_
- **D.** 11  _(error: left out one end seat)_

**Working**

1. Enumerating every row length from 3 to 60 and every placement of the named people leaves exactly one combination that satisfies all 4 statements: 12 people.
2. Seats from the left: A – seat 1, J – seat 11, F – seat 12.
3. The unique placement needs exactly 12 seats (leftmost occupied seat is 1, rightmost is 12).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-202 · L1 · easy · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. A, F and J are among them; the number of people in the row is not stated.

- J is 10th to the right of A.
- F sits immediately to the right of J.
- As many persons sit to the left of A as to the right of F.
- J is 11th from the left end.

What is the position of A from the right end of the row?

- **A.** 12th ✅
- **B.** 11th  _(error: subtracted one extra)_
- **C.** 13th  _(error: added one extra)_
- **D.** 1st  _(error: gave the position from the left end)_

**Working**

1. Enumerating every row length from 3 to 60 and every placement of the named people leaves exactly one combination that satisfies all 4 statements: 12 people.
2. Seats from the left: A – seat 1, J – seat 11, F – seat 12.
3. A is 1st from the left in a row of 12; from the right: 12 − 1 + 1 = 12.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Position from right = n − (position from left) + 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-203 · L1 · easy · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. A, F and J are among them; the number of people in the row is not stated.

- J is 10th to the right of A.
- F sits immediately to the right of J.
- As many persons sit to the left of A as to the right of F.
- J is 11th from the left end.

How many persons sit between A and J?

- **A.** 10  _(error: included one of the two named persons)_
- **B.** 8  _(error: counted one short)_
- **C.** 11  _(error: included both named persons)_
- **D.** 9 ✅

**Working**

1. Enumerating every row length from 3 to 60 and every placement of the named people leaves exactly one combination that satisfies all 4 statements: 12 people.
2. Seats from the left: A – seat 1, J – seat 11, F – seat 12.
3. A is at seat 1 and J at seat 11 (from the left); 9 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-204 · L1 · easy · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. A, F and J are among them; the number of people in the row is not stated.

- J is 10th to the right of A.
- F sits immediately to the right of J.
- As many persons sit to the left of A as to the right of F.
- J is 11th from the left end.

What is the position of A from the left end of the row?

- **A.** 3rd  _(error: subtracted one extra)_
- **B.** 1st ✅
- **C.** 2nd  _(error: added one extra)_
- **D.** 12th  _(error: gave the position from the right end)_

**Working**

1. Enumerating every row length from 3 to 60 and every placement of the named people leaves exactly one combination that satisfies all 4 statements: 12 people.
2. Seats from the left: A – seat 1, J – seat 11, F – seat 12.
3. A occupies seat 1 from the left.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Fix the row length first, then convert end-positions.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-205 · L1 · easy · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. A, B and E are among them; the number of people in the row is not stated.

- A sits immediately to the right of E.
- A is 1st from the right end.
- Exactly nine persons sit between A and B, and A is to the right of B.
- As many persons sit to the left of A as to the right of B.

How many persons sit in the row?

- **A.** 13  _(error: counted both anchor persons again)_
- **B.** 10  _(error: left out one end seat)_
- **C.** 11 ✅
- **D.** 12  _(error: counted one seat extra at an end)_

**Working**

1. Enumerating every row length from 3 to 60 and every placement of the named people leaves exactly one combination that satisfies all 4 statements: 11 people.
2. Seats from the left: B – seat 1, E – seat 10, A – seat 11.
3. The unique placement needs exactly 11 seats (leftmost occupied seat is 1, rightmost is 11).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-206 · L1 · easy · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. A, B and E are among them; the number of people in the row is not stated.

- A sits immediately to the right of E.
- A is 1st from the right end.
- Exactly nine persons sit between A and B, and A is to the right of B.
- As many persons sit to the left of A as to the right of B.

How many persons sit to the right of B?

- **A.** 11  _(error: included the person named)_
- **B.** 9  _(error: counted one short)_
- **C.** 0  _(error: counted to the left instead)_
- **D.** 10 ✅

**Working**

1. Enumerating every row length from 3 to 60 and every placement of the named people leaves exactly one combination that satisfies all 4 statements: 11 people.
2. Seats from the left: B – seat 1, E – seat 10, A – seat 11.
3. B is at seat 1 of 11; 10 persons sit to the right.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Persons to the right = n − (position from left).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-207 · L1 · easy · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. A, B and E are among them; the number of people in the row is not stated.

- A sits immediately to the right of E.
- A is 1st from the right end.
- Exactly nine persons sit between A and B, and A is to the right of B.
- As many persons sit to the left of A as to the right of B.

What is the position of E from the left end of the row?

- **A.** 11th  _(error: added one extra)_
- **B.** 9th  _(error: subtracted one extra)_
- **C.** 10th ✅
- **D.** 2nd  _(error: gave the position from the right end)_

**Working**

1. Enumerating every row length from 3 to 60 and every placement of the named people leaves exactly one combination that satisfies all 4 statements: 11 people.
2. Seats from the left: B – seat 1, E – seat 10, A – seat 11.
3. E occupies seat 10 from the left.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Fix the row length first, then convert end-positions.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-208 · L1 · easy · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. A, B and E are among them; the number of people in the row is not stated.

- A sits immediately to the right of E.
- A is 1st from the right end.
- Exactly nine persons sit between A and B, and A is to the right of B.
- As many persons sit to the left of A as to the right of B.

How many persons sit between A and B?

- **A.** 8  _(error: counted one short)_
- **B.** 9 ✅
- **C.** 11  _(error: included both named persons)_
- **D.** 10  _(error: included one of the two named persons)_

**Working**

1. Enumerating every row length from 3 to 60 and every placement of the named people leaves exactly one combination that satisfies all 4 statements: 11 people.
2. Seats from the left: B – seat 1, E – seat 10, A – seat 11.
3. A is at seat 11 and B at seat 1 (from the left); 9 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-209 · L2 · medium · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. B, C, F and H are among them; the number of people in the row is not stated.

- H sits immediately to the right of C.
- Only 14 persons sit to the left of B.
- Exactly eleven persons sit between B and H, and B is to the right of H.
- As many persons sit to the left of B as to the right of C.
- Exactly three persons sit between F and H, and F is to the right of H.

How many persons sit in the row?

- **A.** 17  _(error: counted one seat extra at an end)_
- **B.** 18  _(error: counted both anchor persons again)_
- **C.** 16 ✅
- **D.** 15  _(error: left out one end seat)_

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 16 people.
2. Seats from the left: C – seat 2, H – seat 3, F – seat 7, B – seat 15.
3. The unique placement needs exactly 16 seats (leftmost occupied seat is 1, rightmost is 16).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-210 · L2 · medium · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. B, C, F and H are among them; the number of people in the row is not stated.

- H sits immediately to the right of C.
- Only 14 persons sit to the left of B.
- Exactly eleven persons sit between B and H, and B is to the right of H.
- As many persons sit to the left of B as to the right of C.
- Exactly three persons sit between F and H, and F is to the right of H.

How many persons sit between B and C?

- **A.** 11  _(error: counted one short)_
- **B.** 13  _(error: included one of the two named persons)_
- **C.** 12 ✅
- **D.** 14  _(error: included both named persons)_

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 16 people.
2. Seats from the left: C – seat 2, H – seat 3, F – seat 7, B – seat 15.
3. B is at seat 15 and C at seat 2 (from the left); 12 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-211 · L2 · medium · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. B, C, F and H are among them; the number of people in the row is not stated.

- H sits immediately to the right of C.
- Only 14 persons sit to the left of B.
- Exactly eleven persons sit between B and H, and B is to the right of H.
- As many persons sit to the left of B as to the right of C.
- Exactly three persons sit between F and H, and F is to the right of H.

What is the position of F from the right end of the row?

- **A.** 7th  _(error: gave the position from the left end)_
- **B.** 11th  _(error: added one extra)_
- **C.** 9th  _(error: subtracted one extra)_
- **D.** 10th ✅

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 16 people.
2. Seats from the left: C – seat 2, H – seat 3, F – seat 7, B – seat 15.
3. F is 7th from the left in a row of 16; from the right: 16 − 7 + 1 = 10.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Position from right = n − (position from left) + 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-212 · L2 · medium · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. B, C, F and H are among them; the number of people in the row is not stated.

- H sits immediately to the right of C.
- Only 14 persons sit to the left of B.
- Exactly eleven persons sit between B and H, and B is to the right of H.
- As many persons sit to the left of B as to the right of C.
- Exactly three persons sit between F and H, and F is to the right of H.

How many persons sit to the right of B?

- **A.** 1 ✅
- **B.** 14  _(error: counted to the left instead)_
- **C.** 0  _(error: counted one short)_
- **D.** 2  _(error: included the person named)_

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 16 people.
2. Seats from the left: C – seat 2, H – seat 3, F – seat 7, B – seat 15.
3. B is at seat 15 of 16; 1 persons sit to the right.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Persons to the right = n − (position from left).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-213 · L2 · medium · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. E, G, K and N are among them; the number of people in the row is not stated.

- Exactly five persons sit between E and G.
- As many persons sit to the left of K as to the right of N.
- N is 3rd to the right of E.
- E is 10th to the right of K.
- If K and G interchange their positions, K becomes 7th from the left end.

What is the position of G from the right end of the row?

- **A.** 11th  _(error: subtracted one extra)_
- **B.** 12th ✅
- **C.** 7th  _(error: gave the position from the left end)_
- **D.** 13th  _(error: added one extra)_

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 18 people.
2. Seats from the left: K – seat 3, G – seat 7, E – seat 13, N – seat 16.
3. G is 7th from the left in a row of 18; from the right: 18 − 7 + 1 = 12.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Position from right = n − (position from left) + 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-214 · L2 · medium · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. E, G, K and N are among them; the number of people in the row is not stated.

- Exactly five persons sit between E and G.
- As many persons sit to the left of K as to the right of N.
- N is 3rd to the right of E.
- E is 10th to the right of K.
- If K and G interchange their positions, K becomes 7th from the left end.

How many persons sit in the row?

- **A.** 17  _(error: left out one end seat)_
- **B.** 20  _(error: counted both anchor persons again)_
- **C.** 19  _(error: counted one seat extra at an end)_
- **D.** 18 ✅

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 18 people.
2. Seats from the left: K – seat 3, G – seat 7, E – seat 13, N – seat 16.
3. The unique placement needs exactly 18 seats (leftmost occupied seat is 1, rightmost is 18).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-215 · L2 · medium · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. E, G, K and N are among them; the number of people in the row is not stated.

- Exactly five persons sit between E and G.
- As many persons sit to the left of K as to the right of N.
- N is 3rd to the right of E.
- E is 10th to the right of K.
- If K and G interchange their positions, K becomes 7th from the left end.

What is the position of E from the left end of the row?

- **A.** 6th  _(error: gave the position from the right end)_
- **B.** 12th  _(error: subtracted one extra)_
- **C.** 14th  _(error: added one extra)_
- **D.** 13th ✅

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 18 people.
2. Seats from the left: K – seat 3, G – seat 7, E – seat 13, N – seat 16.
3. E occupies seat 13 from the left.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Fix the row length first, then convert end-positions.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-216 · L2 · medium · Row with unknown number of persons · foundation

Some people sit in one straight row, all facing north. E, G, K and N are among them; the number of people in the row is not stated.

- Exactly five persons sit between E and G.
- As many persons sit to the left of K as to the right of N.
- N is 3rd to the right of E.
- E is 10th to the right of K.
- If K and G interchange their positions, K becomes 7th from the left end.

How many persons sit between E and G?

- **A.** 4  _(error: counted one short)_
- **B.** 6  _(error: included one of the two named persons)_
- **C.** 5 ✅
- **D.** 7  _(error: included both named persons)_

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 18 people.
2. Seats from the left: K – seat 3, G – seat 7, E – seat 13, N – seat 16.
3. E is at seat 13 and G at seat 7 (from the left); 5 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-217 · L2 · medium · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. B, D, H and L are among them; the number of people in the row is not stated.

- H is 8th from the right end.
- If B and L interchange their positions, B becomes 18th from the left end.
- L sits immediately to the right of D.
- L is 4th to the right of H.
- B is 13th from the right end.

How many persons sit in the row?

- **A.** 20  _(error: left out one end seat)_
- **B.** 22  _(error: counted one seat extra at an end)_
- **C.** 23  _(error: counted both anchor persons again)_
- **D.** 21 ✅

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 21 people.
2. Seats from the left: B – seat 9, H – seat 14, D – seat 17, L – seat 18.
3. The unique placement needs exactly 21 seats (leftmost occupied seat is 1, rightmost is 21).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-218 · L2 · medium · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. B, D, H and L are among them; the number of people in the row is not stated.

- H is 8th from the right end.
- If B and L interchange their positions, B becomes 18th from the left end.
- L sits immediately to the right of D.
- L is 4th to the right of H.
- B is 13th from the right end.

How many persons sit between B and L?

- **A.** 8 ✅
- **B.** 9  _(error: included one of the two named persons)_
- **C.** 7  _(error: counted one short)_
- **D.** 10  _(error: included both named persons)_

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 21 people.
2. Seats from the left: B – seat 9, H – seat 14, D – seat 17, L – seat 18.
3. B is at seat 9 and L at seat 18 (from the left); 8 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-219 · L2 · medium · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. B, D, H and L are among them; the number of people in the row is not stated.

- H is 8th from the right end.
- If B and L interchange their positions, B becomes 18th from the left end.
- L sits immediately to the right of D.
- L is 4th to the right of H.
- B is 13th from the right end.

How many persons sit to the right of L?

- **A.** 4  _(error: included the person named)_
- **B.** 17  _(error: counted to the left instead)_
- **C.** 2  _(error: counted one short)_
- **D.** 3 ✅

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 21 people.
2. Seats from the left: B – seat 9, H – seat 14, D – seat 17, L – seat 18.
3. L is at seat 18 of 21; 3 persons sit to the right.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Persons to the right = n − (position from left).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-220 · L2 · medium · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. B, D, H and L are among them; the number of people in the row is not stated.

- H is 8th from the right end.
- If B and L interchange their positions, B becomes 18th from the left end.
- L sits immediately to the right of D.
- L is 4th to the right of H.
- B is 13th from the right end.

What is the position of L from the right end of the row?

- **A.** 18th  _(error: gave the position from the left end)_
- **B.** 3rd  _(error: subtracted one extra)_
- **C.** 4th ✅
- **D.** 5th  _(error: added one extra)_

**Working**

1. Enumerating every row length from 4 to 60 and every placement of the named people leaves exactly one combination that satisfies all 5 statements: 21 people.
2. Seats from the left: B – seat 9, H – seat 14, D – seat 17, L – seat 18.
3. L is 18th from the left in a row of 21; from the right: 21 − 18 + 1 = 4.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Position from right = n − (position from left) + 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-221 · L2 · medium · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. E, G, K, N and S are among them; the number of people in the row is not stated.

- Exactly 13 persons sit between G and S, and G is to the right of S.
- If N and S interchange their positions, N becomes 4th from the left end.
- G is 9th to the right of E.
- If K and N interchange their positions, K becomes 17th from the left end.
- G is 3rd to the right of K.
- As many persons sit to the left of K as to the right of S.

How many persons sit in the row?

- **A.** 19  _(error: counted one seat extra at an end)_
- **B.** 18 ✅
- **C.** 20  _(error: counted both anchor persons again)_
- **D.** 17  _(error: left out one end seat)_

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 18 people.
2. Seats from the left: S – seat 4, E – seat 9, K – seat 15, N – seat 17, G – seat 18.
3. The unique placement needs exactly 18 seats (leftmost occupied seat is 1, rightmost is 18).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-222 · L2 · medium · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. E, G, K, N and S are among them; the number of people in the row is not stated.

- Exactly 13 persons sit between G and S, and G is to the right of S.
- If N and S interchange their positions, N becomes 4th from the left end.
- G is 9th to the right of E.
- If K and N interchange their positions, K becomes 17th from the left end.
- G is 3rd to the right of K.
- As many persons sit to the left of K as to the right of S.

What is the position of K from the right end of the row?

- **A.** 5th  _(error: added one extra)_
- **B.** 15th  _(error: gave the position from the left end)_
- **C.** 4th ✅
- **D.** 3rd  _(error: subtracted one extra)_

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 18 people.
2. Seats from the left: S – seat 4, E – seat 9, K – seat 15, N – seat 17, G – seat 18.
3. K is 15th from the left in a row of 18; from the right: 18 − 15 + 1 = 4.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Position from right = n − (position from left) + 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-223 · L2 · medium · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. E, G, K, N and S are among them; the number of people in the row is not stated.

- Exactly 13 persons sit between G and S, and G is to the right of S.
- If N and S interchange their positions, N becomes 4th from the left end.
- G is 9th to the right of E.
- If K and N interchange their positions, K becomes 17th from the left end.
- G is 3rd to the right of K.
- As many persons sit to the left of K as to the right of S.

How many persons sit between E and S?

- **A.** 4 ✅
- **B.** 3  _(error: counted one short)_
- **C.** 5  _(error: included one of the two named persons)_
- **D.** 6  _(error: included both named persons)_

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 18 people.
2. Seats from the left: S – seat 4, E – seat 9, K – seat 15, N – seat 17, G – seat 18.
3. E is at seat 9 and S at seat 4 (from the left); 4 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-224 · L2 · medium · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. E, G, K, N and S are among them; the number of people in the row is not stated.

- Exactly 13 persons sit between G and S, and G is to the right of S.
- If N and S interchange their positions, N becomes 4th from the left end.
- G is 9th to the right of E.
- If K and N interchange their positions, K becomes 17th from the left end.
- G is 3rd to the right of K.
- As many persons sit to the left of K as to the right of S.

What is the position of G from the left end of the row?

- **A.** 17th  _(error: subtracted one extra)_
- **B.** 1st  _(error: gave the position from the right end)_
- **C.** 19th  _(error: added one extra)_
- **D.** 18th ✅

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 18 people.
2. Seats from the left: S – seat 4, E – seat 9, K – seat 15, N – seat 17, G – seat 18.
3. G occupies seat 18 from the left.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Fix the row length first, then convert end-positions.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-225 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. B, C, F, H and M are among them; the number of people in the row is not stated.

- If F and C interchange their positions, F becomes 15th from the left end.
- B is 6th to the right of H.
- C is 7th to the right of B.
- As many persons sit to the left of F as to the right of H.
- Exactly three persons sit between B and M, and B is to the right of M.
- F is 8th to the right of B.

How many persons sit in the row?

- **A.** 16  _(error: left out one end seat)_
- **B.** 17 ✅
- **C.** 19  _(error: counted both anchor persons again)_
- **D.** 18  _(error: counted one seat extra at an end)_

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 17 people.
2. Seats from the left: H – seat 2, M – seat 4, B – seat 8, C – seat 15, F – seat 16.
3. The unique placement needs exactly 17 seats (leftmost occupied seat is 1, rightmost is 17).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-226 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. B, C, F, H and M are among them; the number of people in the row is not stated.

- If F and C interchange their positions, F becomes 15th from the left end.
- B is 6th to the right of H.
- C is 7th to the right of B.
- As many persons sit to the left of F as to the right of H.
- Exactly three persons sit between B and M, and B is to the right of M.
- F is 8th to the right of B.

How many persons sit between C and H?

- **A.** 12 ✅
- **B.** 11  _(error: counted one short)_
- **C.** 14  _(error: included both named persons)_
- **D.** 13  _(error: included one of the two named persons)_

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 17 people.
2. Seats from the left: H – seat 2, M – seat 4, B – seat 8, C – seat 15, F – seat 16.
3. C is at seat 15 and H at seat 2 (from the left); 12 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-227 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. B, C, F, H and M are among them; the number of people in the row is not stated.

- If F and C interchange their positions, F becomes 15th from the left end.
- B is 6th to the right of H.
- C is 7th to the right of B.
- As many persons sit to the left of F as to the right of H.
- Exactly three persons sit between B and M, and B is to the right of M.
- F is 8th to the right of B.

What is the position of F from the right end of the row?

- **A.** 16th  _(error: gave the position from the left end)_
- **B.** 1st  _(error: subtracted one extra)_
- **C.** 3rd  _(error: added one extra)_
- **D.** 2nd ✅

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 17 people.
2. Seats from the left: H – seat 2, M – seat 4, B – seat 8, C – seat 15, F – seat 16.
3. F is 16th from the left in a row of 17; from the right: 17 − 16 + 1 = 2.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Position from right = n − (position from left) + 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-228 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. B, C, F, H and M are among them; the number of people in the row is not stated.

- If F and C interchange their positions, F becomes 15th from the left end.
- B is 6th to the right of H.
- C is 7th to the right of B.
- As many persons sit to the left of F as to the right of H.
- Exactly three persons sit between B and M, and B is to the right of M.
- F is 8th to the right of B.

How many persons sit to the right of H?

- **A.** 14  _(error: counted one short)_
- **B.** 1  _(error: counted to the left instead)_
- **C.** 16  _(error: included the person named)_
- **D.** 15 ✅

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 17 people.
2. Seats from the left: H – seat 2, M – seat 4, B – seat 8, C – seat 15, F – seat 16.
3. H is at seat 2 of 17; 15 persons sit to the right.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Persons to the right = n − (position from left).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-229 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. C, D, F, G and J are among them; the number of people in the row is not stated.

- If F and J interchange their positions, F becomes 13th from the left end.
- Exactly twelve persons sit between C and J.
- Exactly 14 persons sit between F and D, and F is to the right of D.
- Exactly six persons sit between F and G, and F is to the right of G.
- G is 11th from the right end.
- G is 3rd to the right of J.

How many persons sit in the row?

- **A.** 27  _(error: counted one seat extra at an end)_
- **B.** 25  _(error: left out one end seat)_
- **C.** 26 ✅
- **D.** 28  _(error: counted both anchor persons again)_

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 26 people.
2. Seats from the left: D – seat 8, J – seat 13, G – seat 16, F – seat 23, C – seat 26.
3. The unique placement needs exactly 26 seats (leftmost occupied seat is 1, rightmost is 26).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-230 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. C, D, F, G and J are among them; the number of people in the row is not stated.

- If F and J interchange their positions, F becomes 13th from the left end.
- Exactly twelve persons sit between C and J.
- Exactly 14 persons sit between F and D, and F is to the right of D.
- Exactly six persons sit between F and G, and F is to the right of G.
- G is 11th from the right end.
- G is 3rd to the right of J.

What is the position of F from the left end of the row?

- **A.** 24th  _(error: added one extra)_
- **B.** 22nd  _(error: subtracted one extra)_
- **C.** 23rd ✅
- **D.** 4th  _(error: gave the position from the right end)_

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 26 people.
2. Seats from the left: D – seat 8, J – seat 13, G – seat 16, F – seat 23, C – seat 26.
3. F occupies seat 23 from the left.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Fix the row length first, then convert end-positions.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-231 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. C, D, F, G and J are among them; the number of people in the row is not stated.

- If F and J interchange their positions, F becomes 13th from the left end.
- Exactly twelve persons sit between C and J.
- Exactly 14 persons sit between F and D, and F is to the right of D.
- Exactly six persons sit between F and G, and F is to the right of G.
- G is 11th from the right end.
- G is 3rd to the right of J.

How many persons sit between C and G?

- **A.** 8  _(error: counted one short)_
- **B.** 11  _(error: included both named persons)_
- **C.** 10  _(error: included one of the two named persons)_
- **D.** 9 ✅

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 26 people.
2. Seats from the left: D – seat 8, J – seat 13, G – seat 16, F – seat 23, C – seat 26.
3. C is at seat 26 and G at seat 16 (from the left); 9 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-232 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. C, D, F, G and J are among them; the number of people in the row is not stated.

- If F and J interchange their positions, F becomes 13th from the left end.
- Exactly twelve persons sit between C and J.
- Exactly 14 persons sit between F and D, and F is to the right of D.
- Exactly six persons sit between F and G, and F is to the right of G.
- G is 11th from the right end.
- G is 3rd to the right of J.

How many persons sit to the right of F?

- **A.** 4  _(error: included the person named)_
- **B.** 3 ✅
- **C.** 22  _(error: counted to the left instead)_
- **D.** 2  _(error: counted one short)_

**Working**

1. Enumerating every row length from 5 to 60 and every placement of the named people leaves exactly one combination that satisfies all 6 statements: 26 people.
2. Seats from the left: D – seat 8, J – seat 13, G – seat 16, F – seat 23, C – seat 26.
3. F is at seat 23 of 26; 3 persons sit to the right.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Persons to the right = n − (position from left).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-233 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. A, B, E, H, K and M are among them; the number of people in the row is not stated.

- Exactly 17 persons sit between H and B, and H is to the right of B.
- Exactly nine persons sit between K and E, and K is to the right of E.
- Exactly 16 persons sit between H and E, and H is to the right of E.
- Exactly three persons sit between A and K, and A is to the right of K.
- Exactly 22 persons sit between H and M, and H is to the right of M.
- As many persons sit to the left of H as to the right of M.
- If A and E interchange their positions, A becomes 10th from the left end.

How many persons sit in the row?

- **A.** 30 ✅
- **B.** 32  _(error: counted both anchor persons again)_
- **C.** 31  _(error: counted one seat extra at an end)_
- **D.** 29  _(error: left out one end seat)_

**Working**

1. Enumerating every row length from 6 to 60 and every placement of the named people leaves exactly one combination that satisfies all 7 statements: 30 people.
2. Seats from the left: M – seat 4, B – seat 9, E – seat 10, K – seat 20, A – seat 24, H – seat 27.
3. The unique placement needs exactly 30 seats (leftmost occupied seat is 1, rightmost is 30).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-234 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. A, B, E, H, K and M are among them; the number of people in the row is not stated.

- Exactly 17 persons sit between H and B, and H is to the right of B.
- Exactly nine persons sit between K and E, and K is to the right of E.
- Exactly 16 persons sit between H and E, and H is to the right of E.
- Exactly three persons sit between A and K, and A is to the right of K.
- Exactly 22 persons sit between H and M, and H is to the right of M.
- As many persons sit to the left of H as to the right of M.
- If A and E interchange their positions, A becomes 10th from the left end.

How many persons sit between A and E?

- **A.** 14  _(error: included one of the two named persons)_
- **B.** 13 ✅
- **C.** 12  _(error: counted one short)_
- **D.** 15  _(error: included both named persons)_

**Working**

1. Enumerating every row length from 6 to 60 and every placement of the named people leaves exactly one combination that satisfies all 7 statements: 30 people.
2. Seats from the left: M – seat 4, B – seat 9, E – seat 10, K – seat 20, A – seat 24, H – seat 27.
3. A is at seat 24 and E at seat 10 (from the left); 13 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-235 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. A, B, E, H, K and M are among them; the number of people in the row is not stated.

- Exactly 17 persons sit between H and B, and H is to the right of B.
- Exactly nine persons sit between K and E, and K is to the right of E.
- Exactly 16 persons sit between H and E, and H is to the right of E.
- Exactly three persons sit between A and K, and A is to the right of K.
- Exactly 22 persons sit between H and M, and H is to the right of M.
- As many persons sit to the left of H as to the right of M.
- If A and E interchange their positions, A becomes 10th from the left end.

What is the position of A from the right end of the row?

- **A.** 6th  _(error: subtracted one extra)_
- **B.** 24th  _(error: gave the position from the left end)_
- **C.** 7th ✅
- **D.** 8th  _(error: added one extra)_

**Working**

1. Enumerating every row length from 6 to 60 and every placement of the named people leaves exactly one combination that satisfies all 7 statements: 30 people.
2. Seats from the left: M – seat 4, B – seat 9, E – seat 10, K – seat 20, A – seat 24, H – seat 27.
3. A is 24th from the left in a row of 30; from the right: 30 − 24 + 1 = 7.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Position from right = n − (position from left) + 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-236 · L3 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. A, B, E, H, K and M are among them; the number of people in the row is not stated.

- Exactly 17 persons sit between H and B, and H is to the right of B.
- Exactly nine persons sit between K and E, and K is to the right of E.
- Exactly 16 persons sit between H and E, and H is to the right of E.
- Exactly three persons sit between A and K, and A is to the right of K.
- Exactly 22 persons sit between H and M, and H is to the right of M.
- As many persons sit to the left of H as to the right of M.
- If A and E interchange their positions, A becomes 10th from the left end.

How many persons sit to the right of H?

- **A.** 4  _(error: included the person named)_
- **B.** 3 ✅
- **C.** 2  _(error: counted one short)_
- **D.** 26  _(error: counted to the left instead)_

**Working**

1. Enumerating every row length from 6 to 60 and every placement of the named people leaves exactly one combination that satisfies all 7 statements: 30 people.
2. Seats from the left: M – seat 4, B – seat 9, E – seat 10, K – seat 20, A – seat 24, H – seat 27.
3. H is at seat 27 of 30; 3 persons sit to the right.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Persons to the right = n − (position from left).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-237 · L4 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. C, D, F, G, J and K are among them; the number of people in the row is not stated.

- Exactly four persons sit between K and D, and K is to the right of D.
- As many persons sit to the left of F as to the right of J.
- Exactly 20 persons sit between K and C, and K is to the right of C.
- K is 7th to the right of J.
- K is 12th to the right of G.
- If J and F interchange their positions, J becomes 9th from the left end.
- Exactly nine persons sit between G and F, and G is to the right of F.

How many persons sit in the row?

- **A.** 33  _(error: counted one seat extra at an end)_
- **B.** 32 ✅
- **C.** 31  _(error: left out one end seat)_
- **D.** 34  _(error: counted both anchor persons again)_

**Working**

1. Enumerating every row length from 6 to 60 and every placement of the named people leaves exactly one combination that satisfies all 7 statements: 32 people.
2. Seats from the left: F – seat 9, C – seat 10, G – seat 19, J – seat 24, D – seat 26, K – seat 31.
3. The unique placement needs exactly 32 seats (leftmost occupied seat is 1, rightmost is 32).

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Total = (position from left) + (position from right) − 1 for the same person.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-238 · L4 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. C, D, F, G, J and K are among them; the number of people in the row is not stated.

- Exactly four persons sit between K and D, and K is to the right of D.
- As many persons sit to the left of F as to the right of J.
- Exactly 20 persons sit between K and C, and K is to the right of C.
- K is 7th to the right of J.
- K is 12th to the right of G.
- If J and F interchange their positions, J becomes 9th from the left end.
- Exactly nine persons sit between G and F, and G is to the right of F.

How many persons sit between C and J?

- **A.** 14  _(error: included one of the two named persons)_
- **B.** 13 ✅
- **C.** 15  _(error: included both named persons)_
- **D.** 12  _(error: counted one short)_

**Working**

1. Enumerating every row length from 6 to 60 and every placement of the named people leaves exactly one combination that satisfies all 7 statements: 32 people.
2. Seats from the left: F – seat 9, C – seat 10, G – seat 19, J – seat 24, D – seat 26, K – seat 31.
3. C is at seat 10 and J at seat 24 (from the left); 13 seats lie between.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Between excludes both named persons.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-239 · L4 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. C, D, F, G, J and K are among them; the number of people in the row is not stated.

- Exactly four persons sit between K and D, and K is to the right of D.
- As many persons sit to the left of F as to the right of J.
- Exactly 20 persons sit between K and C, and K is to the right of C.
- K is 7th to the right of J.
- K is 12th to the right of G.
- If J and F interchange their positions, J becomes 9th from the left end.
- Exactly nine persons sit between G and F, and G is to the right of F.

What is the position of G from the left end of the row?

- **A.** 14th  _(error: gave the position from the right end)_
- **B.** 18th  _(error: subtracted one extra)_
- **C.** 20th  _(error: added one extra)_
- **D.** 19th ✅

**Working**

1. Enumerating every row length from 6 to 60 and every placement of the named people leaves exactly one combination that satisfies all 7 statements: 32 people.
2. Seats from the left: F – seat 9, C – seat 10, G – seat 19, J – seat 24, D – seat 26, K – seat 31.
3. G occupies seat 19 from the left.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Fix the row length first, then convert end-positions.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGARR-240 · L4 · hard · Row with unknown number of persons · officer

Some people sit in one straight row, all facing north. C, D, F, G, J and K are among them; the number of people in the row is not stated.

- Exactly four persons sit between K and D, and K is to the right of D.
- As many persons sit to the left of F as to the right of J.
- Exactly 20 persons sit between K and C, and K is to the right of C.
- K is 7th to the right of J.
- K is 12th to the right of G.
- If J and F interchange their positions, J becomes 9th from the left end.
- Exactly nine persons sit between G and F, and G is to the right of F.

What is the position of J from the right end of the row?

- **A.** 9th ✅
- **B.** 24th  _(error: gave the position from the left end)_
- **C.** 8th  _(error: subtracted one extra)_
- **D.** 10th  _(error: added one extra)_

**Working**

1. Enumerating every row length from 6 to 60 and every placement of the named people leaves exactly one combination that satisfies all 7 statements: 32 people.
2. Seats from the left: F – seat 9, C – seat 10, G – seat 19, J – seat 24, D – seat 26, K – seat 31.
3. J is 24th from the left in a row of 32; from the right: 32 − 24 + 1 = 9.

**Formula:** Fix the row length by linking a left-end anchor and a right-end anchor through the relative clues  
**Trap:** Position from right = n − (position from left) + 1.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:
