# QRE-GIR-REF-BLD — general-intelligence-reasoning — SME review sheet (160 Q)

Levels {'L1': 24, 'L2': 56, 'L3': 72, 'L4': 8} · key positions {'A': 40, 'B': 40, 'D': 40, 'C': 40} · microtopics covered 4/4
Status `ai_drafted` / `draft`. ⚠ = verify_fact (statute / rate / threshold — check against current official text).


---

## QRGBLD-001 · L1 · easy · Coded blood relation · foundation

Symbols stand for family relations:
- P $ Q stands for 'P is Q's brother'
- P # Q stands for 'P is Q's mother'
- P % Q stands for 'P is Q's father'
- P @ Q stands for 'P is Q's husband'
- P * Q stands for 'P is Q's sister'
- P + Q stands for 'P is Q's wife'

Given that 'D % E $ F' holds, how is D related to F?

- **A.** Father ✅
- **B.** Mother  _(error: gender of the person reversed)_
- **C.** Grandfather  _(error: generation or in-law link misread)_
- **D.** Uncle  _(error: generation or in-law link misread)_

**Working**

1. Decode: D is the father of E. E is the brother of F.
2. From the tree, D is the father of F.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-002 · L1 · easy · Coded blood relation · foundation

Symbols stand for family relations:
- P # Q stands for 'P is Q's son'
- P * Q stands for 'P is Q's brother'
- P % Q stands for 'P is Q's father'
- P @ Q stands for 'P is Q's daughter'
- P $ Q stands for 'P is Q's sister'
- P ÷ Q stands for 'P is Q's mother'

Given that 'K ÷ L # M' holds, how is M related to K?

- **A.** Wife  _(error: gender of the person reversed)_
- **B.** Husband ✅
- **C.** Father  _(error: generation or in-law link misread)_
- **D.** Brother-in-law  _(error: generation or in-law link misread)_

**Working**

1. Decode: K is the mother of L. L is the son of M.
2. From the tree, M is the husband of K.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-003 · L1 · easy · Coded blood relation · foundation

Symbols stand for family relations:
- P $ Q stands for 'P is Q's son'
- P # Q stands for 'P is Q's mother'
- P @ Q stands for 'P is Q's daughter'
- P % Q stands for 'P is Q's wife'
- P * Q stands for 'P is Q's husband'
- P ÷ Q stands for 'P is Q's brother'

Given that 'R @ S % T' holds, how is R related to T?

- **A.** Son  _(error: gender of the person reversed)_
- **B.** Daughter ✅
- **C.** Niece  _(error: generation or in-law link misread)_
- **D.** Granddaughter  _(error: generation or in-law link misread)_

**Working**

1. Decode: R is the daughter of S. S is the wife of T.
2. From the tree, R is the daughter of T.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-004 · L1 · easy · Coded blood relation · foundation

Symbols stand for family relations:
- P $ Q stands for 'P is Q's father'
- P * Q stands for 'P is Q's brother'
- P # Q stands for 'P is Q's son'
- P ÷ Q stands for 'P is Q's wife'
- P + Q stands for 'P is Q's sister'
- P & Q stands for 'P is Q's husband'

Given that 'B # C & D' holds, how is D related to B?

- **A.** Grandmother  _(error: generation or in-law link misread)_
- **B.** Mother ✅
- **C.** Aunt  _(error: generation or in-law link misread)_
- **D.** Father  _(error: gender of the person reversed)_

**Working**

1. Decode: B is the son of C. C is the husband of D.
2. From the tree, D is the mother of B.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-005 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P @ Q stands for 'P is Q's sister'
- P + Q stands for 'P is Q's brother'
- P ÷ Q stands for 'P is Q's daughter'
- P # Q stands for 'P is Q's husband'
- P $ Q stands for 'P is Q's mother'
- P & Q stands for 'P is Q's son'

Given that 'D @ E ÷ F + G' holds, how is D related to G?

- **A.** Niece ✅
- **B.** Granddaughter  _(error: generation or in-law link misread)_
- **C.** Nephew  _(error: gender of the person reversed)_
- **D.** Daughter  _(error: generation or in-law link misread)_

**Working**

1. Decode: D is the sister of E. E is the daughter of F. F is the brother of G.
2. From the tree, D is the niece of G.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-006 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P % Q stands for 'P is Q's son'
- P & Q stands for 'P is Q's brother'
- P $ Q stands for 'P is Q's father'
- P @ Q stands for 'P is Q's husband'
- P # Q stands for 'P is Q's sister'
- P * Q stands for 'P is Q's daughter'

Given that 'K & L % M % N' holds, how is K related to N?

- **A.** Grandson ✅
- **B.** Nephew  _(error: generation or in-law link misread)_
- **C.** Granddaughter  _(error: gender of the person reversed)_
- **D.** Son  _(error: generation or in-law link misread)_

**Working**

1. Decode: K is the brother of L. L is the son of M. M is the son of N.
2. From the tree, K is the grandson of N.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-007 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P + Q stands for 'P is Q's mother'
- P ÷ Q stands for 'P is Q's son'
- P & Q stands for 'P is Q's father'
- P % Q stands for 'P is Q's brother'
- P $ Q stands for 'P is Q's wife'
- P @ Q stands for 'P is Q's husband'

Given that 'R @ S + T & U' holds, how is R related to U?

- **A.** Paternal grandfather ✅
- **B.** Maternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_
- **C.** Paternal grandmother  _(error: gender of the person reversed)_
- **D.** Father  _(error: generation or in-law link misread)_

**Working**

1. Decode: R is the husband of S. S is the mother of T. T is the father of U.
2. From the tree, R is the paternal grandfather of U.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-008 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P ÷ Q stands for 'P is Q's brother'
- P # Q stands for 'P is Q's son'
- P + Q stands for 'P is Q's wife'
- P @ Q stands for 'P is Q's daughter'
- P $ Q stands for 'P is Q's mother'
- P & Q stands for 'P is Q's husband'

Given that 'B # C $ D ÷ E' holds, how is B related to E?

- **A.** Brother ✅
- **B.** Cousin  _(error: generation or in-law link misread)_
- **C.** Sister  _(error: gender of the person reversed)_
- **D.** Brother-in-law  _(error: generation or in-law link misread)_

**Working**

1. Decode: B is the son of C. C is the mother of D. D is the brother of E.
2. From the tree, B is the brother of E.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-009 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P % Q stands for 'P is Q's brother'
- P + Q stands for 'P is Q's son'
- P # Q stands for 'P is Q's husband'
- P & Q stands for 'P is Q's mother'
- P $ Q stands for 'P is Q's sister'
- P ÷ Q stands for 'P is Q's father'

Given that 'D + E + F # G' holds, how is G related to D?

- **A.** Paternal grandfather  _(error: gender of the person reversed)_
- **B.** Paternal grandmother ✅
- **C.** Maternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Mother  _(error: generation or in-law link misread)_

**Working**

1. Decode: D is the son of E. E is the son of F. F is the husband of G.
2. From the tree, G is the paternal grandmother of D.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-010 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P % Q stands for 'P is Q's son'
- P # Q stands for 'P is Q's mother'
- P @ Q stands for 'P is Q's sister'
- P + Q stands for 'P is Q's brother'
- P ÷ Q stands for 'P is Q's father'
- P $ Q stands for 'P is Q's husband'

Given that 'K @ L % M $ N' holds, how is N related to K?

- **A.** Grandmother  _(error: generation or in-law link misread)_
- **B.** Aunt  _(error: generation or in-law link misread)_
- **C.** Father  _(error: gender of the person reversed)_
- **D.** Mother ✅

**Working**

1. Decode: K is the sister of L. L is the son of M. M is the husband of N.
2. From the tree, N is the mother of K.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-011 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P # Q stands for 'P is Q's wife'
- P $ Q stands for 'P is Q's daughter'
- P & Q stands for 'P is Q's son'
- P @ Q stands for 'P is Q's husband'
- P + Q stands for 'P is Q's brother'
- P * Q stands for 'P is Q's father'

Given that 'R $ S * T & U' holds, how is U related to R?

- **A.** Father  _(error: gender of the person reversed)_
- **B.** Aunt  _(error: generation or in-law link misread)_
- **C.** Mother ✅
- **D.** Grandmother  _(error: generation or in-law link misread)_

**Working**

1. Decode: R is the daughter of S. S is the father of T. T is the son of U.
2. From the tree, U is the mother of R.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-012 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P @ Q stands for 'P is Q's mother'
- P & Q stands for 'P is Q's wife'
- P $ Q stands for 'P is Q's son'
- P # Q stands for 'P is Q's sister'
- P ÷ Q stands for 'P is Q's father'
- P * Q stands for 'P is Q's daughter'

Given that 'B $ C # D & E' holds, how is E related to B?

- **A.** Maternal uncle ✅
- **B.** Father  _(error: generation or in-law link misread)_
- **C.** Paternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Maternal aunt  _(error: gender of the person reversed)_

**Working**

1. Decode: B is the son of C. C is the sister of D. D is the wife of E.
2. From the tree, E is the maternal uncle of B.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-013 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P & Q stands for 'P is Q's brother'
- P @ Q stands for 'P is Q's son'
- P # Q stands for 'P is Q's wife'
- P $ Q stands for 'P is Q's sister'
- P * Q stands for 'P is Q's daughter'
- P % Q stands for 'P is Q's mother'

Given that 'D * E @ F # G' holds, how is D related to G?

- **A.** Niece  _(error: generation or in-law link misread)_
- **B.** Grandson  _(error: gender of the person reversed)_
- **C.** Daughter  _(error: generation or in-law link misread)_
- **D.** Granddaughter ✅

**Working**

1. Decode: D is the daughter of E. E is the son of F. F is the wife of G.
2. From the tree, D is the granddaughter of G.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-014 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P & Q stands for 'P is Q's sister'
- P $ Q stands for 'P is Q's wife'
- P + Q stands for 'P is Q's son'
- P # Q stands for 'P is Q's father'
- P @ Q stands for 'P is Q's mother'
- P % Q stands for 'P is Q's daughter'

Given that 'K % L $ M + N' holds, how is K related to N?

- **A.** Daughter  _(error: generation or in-law link misread)_
- **B.** Granddaughter ✅
- **C.** Niece  _(error: generation or in-law link misread)_
- **D.** Grandson  _(error: gender of the person reversed)_

**Working**

1. Decode: K is the daughter of L. L is the wife of M. M is the son of N.
2. From the tree, K is the granddaughter of N.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-015 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P % Q stands for 'P is Q's sister'
- P & Q stands for 'P is Q's wife'
- P * Q stands for 'P is Q's brother'
- P $ Q stands for 'P is Q's mother'
- P ÷ Q stands for 'P is Q's husband'
- P @ Q stands for 'P is Q's father'

Given that 'R $ S % T @ U' holds, how is R related to U?

- **A.** Mother  _(error: generation or in-law link misread)_
- **B.** Maternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_
- **C.** Paternal grandmother ✅
- **D.** Paternal grandfather  _(error: gender of the person reversed)_

**Working**

1. Decode: R is the mother of S. S is the sister of T. T is the father of U.
2. From the tree, R is the paternal grandmother of U.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-016 · L2 · medium · Coded blood relation · foundation

Symbols stand for family relations:
- P % Q stands for 'P is Q's mother'
- P ÷ Q stands for 'P is Q's brother'
- P + Q stands for 'P is Q's husband'
- P $ Q stands for 'P is Q's sister'
- P @ Q stands for 'P is Q's daughter'
- P * Q stands for 'P is Q's wife'

Given that 'B $ C ÷ D $ E' holds, how is B related to E?

- **A.** Brother  _(error: gender of the person reversed)_
- **B.** Cousin  _(error: generation or in-law link misread)_
- **C.** Sister ✅
- **D.** Sister-in-law  _(error: generation or in-law link misread)_

**Working**

1. Decode: B is the sister of C. C is the brother of D. D is the sister of E.
2. From the tree, B is the sister of E.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-017 · L2 · medium · Coded blood relation · officer

Symbols stand for family relations:
- P * Q stands for 'P is Q's husband'
- P @ Q stands for 'P is Q's brother'
- P + Q stands for 'P is Q's son'
- P ÷ Q stands for 'P is Q's daughter'
- P $ Q stands for 'P is Q's mother'
- P & Q stands for 'P is Q's father'

Given that 'D $ E $ F $ G' holds, how is D related to G?

- **A.** Grandmother  _(error: generation or in-law link misread)_
- **B.** Great-grandfather  _(error: gender of the person reversed)_
- **C.** Mother  _(error: generation or in-law link misread)_
- **D.** Great-grandmother ✅

**Working**

1. Decode: D is the mother of E. E is the mother of F. F is the mother of G.
2. From the tree, D is the great-grandmother of G.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-018 · L2 · medium · Coded blood relation · officer

Symbols stand for family relations:
- P & Q stands for 'P is Q's wife'
- P * Q stands for 'P is Q's son'
- P % Q stands for 'P is Q's brother'
- P # Q stands for 'P is Q's husband'
- P + Q stands for 'P is Q's daughter'
- P $ Q stands for 'P is Q's mother'

Given that 'K % L * M + N' holds, how is K related to N?

- **A.** Grandson ✅
- **B.** Son  _(error: generation or in-law link misread)_
- **C.** Granddaughter  _(error: gender of the person reversed)_
- **D.** Nephew  _(error: generation or in-law link misread)_

**Working**

1. Decode: K is the brother of L. L is the son of M. M is the daughter of N.
2. From the tree, K is the grandson of N.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-019 · L2 · medium · Coded blood relation · officer

Symbols stand for family relations:
- P & Q stands for 'P is Q's son'
- P @ Q stands for 'P is Q's wife'
- P * Q stands for 'P is Q's mother'
- P $ Q stands for 'P is Q's brother'
- P % Q stands for 'P is Q's husband'
- P + Q stands for 'P is Q's father'

Given that 'R + S * T $ U' holds, how is R related to U?

- **A.** Maternal grandmother  _(error: gender of the person reversed)_
- **B.** Maternal grandfather ✅
- **C.** Father  _(error: generation or in-law link misread)_
- **D.** Paternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. Decode: R is the father of S. S is the mother of T. T is the brother of U.
2. From the tree, R is the maternal grandfather of U.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-020 · L2 · medium · Coded blood relation · officer

Symbols stand for family relations:
- P # Q stands for 'P is Q's father'
- P + Q stands for 'P is Q's brother'
- P % Q stands for 'P is Q's husband'
- P & Q stands for 'P is Q's wife'
- P @ Q stands for 'P is Q's mother'
- P * Q stands for 'P is Q's son'

Given that 'B * C @ D # E' holds, how is B related to E?

- **A.** Maternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_
- **B.** Paternal aunt  _(error: gender of the person reversed)_
- **C.** Paternal uncle ✅
- **D.** Father  _(error: generation or in-law link misread)_

**Working**

1. Decode: B is the son of C. C is the mother of D. D is the father of E.
2. From the tree, B is the paternal uncle of E.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-021 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P + Q stands for 'P is Q's sister'
- P @ Q stands for 'P is Q's brother'
- P ÷ Q stands for 'P is Q's father'
- P # Q stands for 'P is Q's husband'
- P * Q stands for 'P is Q's mother'
- P $ Q stands for 'P is Q's daughter'

Given that 'D * E # F * G + H' holds, how is D related to H?

- **A.** Paternal grandmother ✅
- **B.** Paternal grandfather  _(error: gender of the person reversed)_
- **C.** Maternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Mother  _(error: generation or in-law link misread)_

**Working**

1. Decode: D is the mother of E. E is the husband of F. F is the mother of G. G is the sister of H.
2. From the tree, D is the paternal grandmother of H.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-022 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P % Q stands for 'P is Q's husband'
- P + Q stands for 'P is Q's son'
- P & Q stands for 'P is Q's wife'
- P * Q stands for 'P is Q's brother'
- P ÷ Q stands for 'P is Q's mother'
- P # Q stands for 'P is Q's father'

Given that 'K * L # M + N ÷ O' holds, how is K related to O?

- **A.** Maternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_
- **B.** Paternal aunt  _(error: gender of the person reversed)_
- **C.** Father  _(error: generation or in-law link misread)_
- **D.** Paternal uncle ✅

**Working**

1. Decode: K is the brother of L. L is the father of M. M is the son of N. N is the mother of O.
2. From the tree, K is the paternal uncle of O.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-023 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P % Q stands for 'P is Q's father'
- P * Q stands for 'P is Q's daughter'
- P $ Q stands for 'P is Q's husband'
- P ÷ Q stands for 'P is Q's sister'
- P # Q stands for 'P is Q's wife'
- P @ Q stands for 'P is Q's mother'

Given that 'R $ S ÷ T ÷ U * V' holds, how is R related to V?

- **A.** Son  _(error: generation or in-law link misread)_
- **B.** Son-in-law ✅
- **C.** Daughter-in-law  _(error: gender of the person reversed)_
- **D.** Nephew  _(error: generation or in-law link misread)_

**Working**

1. Decode: R is the husband of S. S is the sister of T. T is the sister of U. U is the daughter of V.
2. From the tree, R is the son-in-law of V.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-024 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P # Q stands for 'P is Q's daughter'
- P $ Q stands for 'P is Q's wife'
- P ÷ Q stands for 'P is Q's father'
- P * Q stands for 'P is Q's mother'
- P & Q stands for 'P is Q's brother'
- P % Q stands for 'P is Q's husband'

Given that 'B # C * D & E * G' holds, how is B related to G?

- **A.** Paternal aunt  _(error: wrong side of the family (paternal/maternal swapped))_
- **B.** Mother  _(error: generation or in-law link misread)_
- **C.** Maternal uncle  _(error: gender of the person reversed)_
- **D.** Maternal aunt ✅

**Working**

1. Decode: B is the daughter of C. C is the mother of D. D is the brother of E. E is the mother of G.
2. From the tree, B is the maternal aunt of G.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-025 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P & Q stands for 'P is Q's mother'
- P % Q stands for 'P is Q's son'
- P ÷ Q stands for 'P is Q's wife'
- P + Q stands for 'P is Q's brother'
- P @ Q stands for 'P is Q's father'
- P # Q stands for 'P is Q's daughter'

Which expression makes W the paternal aunt of Z?

- **A.** W # X @ Y & Z  _(error: decodes to W as maternal aunt of Z)_
- **B.** W + X @ Y @ Z  _(error: decodes to W as no single term of Z)_
- **C.** W # X @ Y @ Z ✅
- **D.** W # X # Y @ Z  _(error: decodes to W as niece of Z)_

**Working**

1. Decode the correct option: W is the daughter of X. X is the father of Y. Y is the father of Z.
2. W is the paternal aunt of Z in every consistent tree.
3. Each other option, decoded the same way, gives a different or undetermined relation.

**Formula:** Decode every option; only one fixes the required relation  
**Trap:** Check gender and side (paternal/maternal) as well as generation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-026 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P ÷ Q stands for 'P is Q's father'
- P % Q stands for 'P is Q's son'
- P + Q stands for 'P is Q's mother'
- P & Q stands for 'P is Q's daughter'
- P * Q stands for 'P is Q's sister'
- P # Q stands for 'P is Q's husband'

Which expression makes W the cousin of Z?

- **A.** W + X * Y + Z  _(error: decodes to W as maternal grandmother of Z)_
- **B.** W & X * Y % Z  _(error: decodes to W as granddaughter of Z)_
- **C.** W & X * Y & Z  _(error: decodes to W as granddaughter of Z)_
- **D.** W & X * Y + Z ✅

**Working**

1. Decode the correct option: W is the daughter of X. X is the sister of Y. Y is the mother of Z.
2. W is the cousin of Z in every consistent tree.
3. Each other option, decoded the same way, gives a different or undetermined relation.

**Formula:** Decode every option; only one fixes the required relation  
**Trap:** Check gender and side (paternal/maternal) as well as generation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-027 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P + Q stands for 'P is Q's wife'
- P # Q stands for 'P is Q's sister'
- P & Q stands for 'P is Q's mother'
- P $ Q stands for 'P is Q's father'
- P * Q stands for 'P is Q's brother'
- P @ Q stands for 'P is Q's daughter'

Which expression makes W the nephew of Z?

- **A.** W * X @ Y $ Z  _(error: decodes to W as brother of Z)_
- **B.** W * X * Y # Z  _(error: decodes to W as brother of Z)_
- **C.** W @ X @ Y # Z  _(error: decodes to W as no single term of Z)_
- **D.** W * X @ Y # Z ✅

**Working**

1. Decode the correct option: W is the brother of X. X is the daughter of Y. Y is the sister of Z.
2. W is the nephew of Z in every consistent tree.
3. Each other option, decoded the same way, gives a different or undetermined relation.

**Formula:** Decode every option; only one fixes the required relation  
**Trap:** Check gender and side (paternal/maternal) as well as generation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-028 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P ÷ Q stands for 'P is Q's mother'
- P # Q stands for 'P is Q's wife'
- P $ Q stands for 'P is Q's husband'
- P * Q stands for 'P is Q's son'
- P & Q stands for 'P is Q's daughter'
- P % Q stands for 'P is Q's father'

Which expression makes W the mother-in-law of Z?

- **A.** W ÷ X # Y * Z  _(error: decodes to W as no single term of Z)_
- **B.** W ÷ X % Y $ Z  _(error: decodes to W as no single term of Z)_
- **C.** W ÷ X % Y * Z ✅
- **D.** W % X % Y * Z  _(error: decodes to W as father-in-law of Z)_

**Working**

1. Decode the correct option: W is the mother of X. X is the father of Y. Y is the son of Z.
2. W is the mother-in-law of Z in every consistent tree.
3. Each other option, decoded the same way, gives a different or undetermined relation.

**Formula:** Decode every option; only one fixes the required relation  
**Trap:** Check gender and side (paternal/maternal) as well as generation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-029 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P % Q stands for 'P is Q's son'
- P @ Q stands for 'P is Q's sister'
- P & Q stands for 'P is Q's mother'
- P ÷ Q stands for 'P is Q's brother'
- P * Q stands for 'P is Q's wife'
- P # Q stands for 'P is Q's husband'

Given that 'D % E & F ÷ G * H' holds, how is H related to D?

- **A.** Sister-in-law  _(error: gender of the person reversed)_
- **B.** Uncle  _(error: generation or in-law link misread)_
- **C.** Brother-in-law ✅
- **D.** Brother  _(error: generation or in-law link misread)_

**Working**

1. Decode: D is the son of E. E is the mother of F. F is the brother of G. G is the wife of H.
2. From the tree, H is the brother-in-law of D.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-030 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P * Q stands for 'P is Q's mother'
- P % Q stands for 'P is Q's husband'
- P $ Q stands for 'P is Q's brother'
- P + Q stands for 'P is Q's daughter'
- P # Q stands for 'P is Q's wife'
- P ÷ Q stands for 'P is Q's father'

Given that 'K ÷ L + M + N % O' holds, how is O related to K?

- **A.** Mother-in-law ✅
- **B.** Father-in-law  _(error: gender of the person reversed)_
- **C.** Aunt  _(error: generation or in-law link misread)_
- **D.** Mother  _(error: generation or in-law link misread)_

**Working**

1. Decode: K is the father of L. L is the daughter of M. M is the daughter of N. N is the husband of O.
2. From the tree, O is the mother-in-law of K.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-031 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P $ Q stands for 'P is Q's husband'
- P ÷ Q stands for 'P is Q's sister'
- P + Q stands for 'P is Q's son'
- P & Q stands for 'P is Q's mother'
- P @ Q stands for 'P is Q's daughter'
- P % Q stands for 'P is Q's wife'

Given that 'R @ S $ T ÷ U $ V' holds, how is V related to R?

- **A.** Maternal uncle  _(error: gender of the person reversed)_
- **B.** Mother  _(error: generation or in-law link misread)_
- **C.** Maternal aunt ✅
- **D.** Paternal aunt  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. Decode: R is the daughter of S. S is the husband of T. T is the sister of U. U is the husband of V.
2. From the tree, V is the maternal aunt of R.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-032 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P $ Q stands for 'P is Q's brother'
- P * Q stands for 'P is Q's wife'
- P @ Q stands for 'P is Q's mother'
- P % Q stands for 'P is Q's sister'
- P & Q stands for 'P is Q's father'
- P ÷ Q stands for 'P is Q's husband'

Given that 'B & C $ D $ E ÷ G' holds, how is G related to B?

- **A.** Daughter-in-law ✅
- **B.** Niece  _(error: generation or in-law link misread)_
- **C.** Daughter  _(error: generation or in-law link misread)_
- **D.** Son-in-law  _(error: gender of the person reversed)_

**Working**

1. Decode: B is the father of C. C is the brother of D. D is the brother of E. E is the husband of G.
2. From the tree, G is the daughter-in-law of B.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-033 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P + Q stands for 'P is Q's mother'
- P ÷ Q stands for 'P is Q's husband'
- P * Q stands for 'P is Q's wife'
- P # Q stands for 'P is Q's sister'
- P @ Q stands for 'P is Q's son'
- P $ Q stands for 'P is Q's brother'

Given that 'D @ E # F # G # H * I' holds, how is I related to D?

- **A.** Father  _(error: generation or in-law link misread)_
- **B.** Maternal aunt  _(error: gender of the person reversed)_
- **C.** Paternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Maternal uncle ✅

**Working**

1. Decode: D is the son of E. E is the sister of F. F is the sister of G. G is the sister of H. H is the wife of I.
2. From the tree, I is the maternal uncle of D.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-034 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P * Q stands for 'P is Q's father'
- P # Q stands for 'P is Q's wife'
- P $ Q stands for 'P is Q's husband'
- P + Q stands for 'P is Q's son'
- P & Q stands for 'P is Q's sister'
- P ÷ Q stands for 'P is Q's brother'

Given that 'K + L # M ÷ N + O + P' holds, how is K related to P?

- **A.** Great-grandson ✅
- **B.** Great-granddaughter  _(error: gender of the person reversed)_
- **C.** Grandson  _(error: generation or in-law link misread)_
- **D.** Son  _(error: generation or in-law link misread)_

**Working**

1. Decode: K is the son of L. L is the wife of M. M is the brother of N. N is the son of O. O is the son of P.
2. From the tree, K is the great-grandson of P.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-035 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P ÷ Q stands for 'P is Q's mother'
- P @ Q stands for 'P is Q's son'
- P + Q stands for 'P is Q's brother'
- P % Q stands for 'P is Q's wife'
- P # Q stands for 'P is Q's father'
- P & Q stands for 'P is Q's daughter'

Given that 'R @ S % T @ U ÷ V # W' holds, how is W related to R?

- **A.** Uncle  _(error: generation shifted)_
- **B.** Nephew  _(error: generation shifted)_
- **C.** Cousin ✅
- **D.** Brother  _(error: treated cousin as sibling)_

**Working**

1. Decode: R is the son of S. S is the wife of T. T is the son of U. U is the mother of V. V is the father of W.
2. From the tree, W is the cousin of R.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-036 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P % Q stands for 'P is Q's husband'
- P + Q stands for 'P is Q's daughter'
- P & Q stands for 'P is Q's brother'
- P # Q stands for 'P is Q's wife'
- P $ Q stands for 'P is Q's mother'
- P * Q stands for 'P is Q's son'

Given that 'B % C $ D $ E & G * H' holds, how is B related to H?

- **A.** Father-in-law ✅
- **B.** Father  _(error: generation or in-law link misread)_
- **C.** Uncle  _(error: generation or in-law link misread)_
- **D.** Mother-in-law  _(error: gender of the person reversed)_

**Working**

1. Decode: B is the husband of C. C is the mother of D. D is the mother of E. E is the brother of G. G is the son of H.
2. From the tree, B is the father-in-law of H.

**Formula:** Decode symbol by symbol, then draw the family tree  
**Trap:** Fix each person's gender from the decoded words before naming the relation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-037 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P # Q stands for 'P is Q's mother'
- P ÷ Q stands for 'P is Q's wife'
- P * Q stands for 'P is Q's brother'
- P & Q stands for 'P is Q's sister'
- P % Q stands for 'P is Q's son'
- P + Q stands for 'P is Q's father'

Which expression makes W the grandson of V?

- **A.** W * X % Y & Z % V ✅
- **B.** W * X % Y % Z % V  _(error: decodes to W as great-grandson of V)_
- **C.** W * X % Y # Z % V  _(error: decodes to W as son of V)_
- **D.** W * X % Y & Z + V  _(error: decodes to W as cousin of V)_

**Working**

1. Decode the correct option: W is the brother of X. X is the son of Y. Y is the sister of Z. Z is the son of V.
2. W is the grandson of V in every consistent tree.
3. Each other option, decoded the same way, gives a different or undetermined relation.

**Formula:** Decode every option; only one fixes the required relation  
**Trap:** Check gender and side (paternal/maternal) as well as generation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-038 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P $ Q stands for 'P is Q's father'
- P # Q stands for 'P is Q's daughter'
- P * Q stands for 'P is Q's sister'
- P + Q stands for 'P is Q's mother'
- P ÷ Q stands for 'P is Q's wife'
- P @ Q stands for 'P is Q's brother'

Which expression makes W the paternal uncle of V?

- **A.** W @ X * Y * Z * V  _(error: decodes to W as brother of V)_
- **B.** W @ X $ Y $ Z * V  _(error: decodes to W as no single term of V)_
- **C.** W @ X $ Y # Z * V  _(error: decodes to W as no single term of V)_
- **D.** W @ X $ Y * Z * V ✅

**Working**

1. Decode the correct option: W is the brother of X. X is the father of Y. Y is the sister of Z. Z is the sister of V.
2. W is the paternal uncle of V in every consistent tree.
3. Each other option, decoded the same way, gives a different or undetermined relation.

**Formula:** Decode every option; only one fixes the required relation  
**Trap:** Check gender and side (paternal/maternal) as well as generation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-039 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P + Q stands for 'P is Q's mother'
- P % Q stands for 'P is Q's brother'
- P ÷ Q stands for 'P is Q's wife'
- P * Q stands for 'P is Q's father'
- P & Q stands for 'P is Q's husband'
- P # Q stands for 'P is Q's daughter'

Which expression makes W the nephew of V?

- **A.** W % X # Y % Z + V  _(error: decodes to W as cousin of V)_
- **B.** W % X # Y + Z + V  _(error: decodes to W as maternal uncle of V)_
- **C.** W % X # Y # Z & V  _(error: decodes to W as grandson of V)_
- **D.** W % X # Y # Z + V ✅

**Working**

1. Decode the correct option: W is the brother of X. X is the daughter of Y. Y is the daughter of Z. Z is the mother of V.
2. W is the nephew of V in every consistent tree.
3. Each other option, decoded the same way, gives a different or undetermined relation.

**Formula:** Decode every option; only one fixes the required relation  
**Trap:** Check gender and side (paternal/maternal) as well as generation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-040 · L3 · hard · Coded blood relation · officer

Symbols stand for family relations:
- P & Q stands for 'P is Q's sister'
- P $ Q stands for 'P is Q's mother'
- P % Q stands for 'P is Q's husband'
- P + Q stands for 'P is Q's brother'
- P # Q stands for 'P is Q's daughter'
- P @ Q stands for 'P is Q's wife'

Which expression makes W the maternal aunt of V?

- **A.** W # X $ Y % Z $ V  _(error: decodes to W as paternal aunt of V)_
- **B.** W # X & Y & Z $ V  _(error: decodes to W as cousin of V)_
- **C.** W # X $ Y & Z $ V ✅
- **D.** W # X $ Y & Z @ V  _(error: decodes to W as sister-in-law of V)_

**Working**

1. Decode the correct option: W is the daughter of X. X is the mother of Y. Y is the sister of Z. Z is the mother of V.
2. W is the maternal aunt of V in every consistent tree.
3. Each other option, decoded the same way, gives a different or undetermined relation.

**Formula:** Decode every option; only one fixes the required relation  
**Trap:** Check gender and side (paternal/maternal) as well as generation.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-041 · L1 · easy · Direct relation from a description · foundation

A is the daughter of B. B is the mother of C. How is A related to C?

- **A.** Brother  _(error: gender of the person reversed)_
- **B.** Sister-in-law  _(error: generation or in-law link misread)_
- **C.** Cousin  _(error: generation or in-law link misread)_
- **D.** Sister ✅

**Working**

1. A is the daughter of B.
2. B is the mother of C.
3. Reading the tree from A to C: A is the sister of C.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-042 · L1 · easy · Direct relation from a description · foundation

P is the father of Q. Q is the son of R. How is R related to P?

- **A.** Husband  _(error: gender of the person reversed)_
- **B.** Mother  _(error: generation or in-law link misread)_
- **C.** Sister-in-law  _(error: generation or in-law link misread)_
- **D.** Wife ✅

**Working**

1. P is the father of Q.
2. Q is the son of R.
3. Reading the tree from R to P: R is the wife of P.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-043 · L1 · easy · Direct relation from a description · foundation

J is the mother of K. K is the daughter of L. How is J related to L?

- **A.** Mother  _(error: generation or in-law link misread)_
- **B.** Husband  _(error: gender of the person reversed)_
- **C.** Sister-in-law  _(error: generation or in-law link misread)_
- **D.** Wife ✅

**Working**

1. J is the mother of K.
2. K is the daughter of L.
3. Reading the tree from J to L: J is the wife of L.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-044 · L1 · easy · Direct relation from a description · foundation

D is the father of E. E is the daughter of F. How is F related to D?

- **A.** Sister-in-law  _(error: generation or in-law link misread)_
- **B.** Mother  _(error: generation or in-law link misread)_
- **C.** Wife ✅
- **D.** Husband  _(error: gender of the person reversed)_

**Working**

1. D is the father of E.
2. E is the daughter of F.
3. Reading the tree from F to D: F is the wife of D.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-045 · L1 · easy · Direct relation from a description · foundation

Pointing to a woman in a photograph, Shabnam said, "She is the daughter of my father." How is that woman related to Shabnam?

- **A.** Sister ✅
- **B.** Brother  _(error: gender of the person reversed)_
- **C.** Cousin  _(error: generation or in-law link misread)_
- **D.** Sister-in-law  _(error: generation or in-law link misread)_

**Working**

1. Shabnam is female.
2. Work from the end of the statement: Shabnam's father first
3. then the daughter of that person
4. So the woman is Shabnam's sister.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-046 · L1 · easy · Direct relation from a description · foundation

Pointing to a man in a photograph, Vinod said, "He is the father of my mother." How is that man related to Vinod?

- **A.** Father  _(error: generation or in-law link misread)_
- **B.** Maternal grandmother  _(error: gender of the person reversed)_
- **C.** Paternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Maternal grandfather ✅

**Working**

1. Vinod is male.
2. Work from the end of the statement: Vinod's mother first
3. then the father of that person
4. So the man is Vinod's maternal grandfather.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-047 · L1 · easy · Direct relation from a description · foundation

Pointing to a woman in a photograph, Ritu said, "She is the mother of my mother." How is that woman related to Ritu?

- **A.** Maternal grandfather  _(error: gender of the person reversed)_
- **B.** Maternal grandmother ✅
- **C.** Paternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Mother  _(error: generation or in-law link misread)_

**Working**

1. Ritu is female.
2. Work from the end of the statement: Ritu's mother first
3. then the mother of that person
4. So the woman is Ritu's maternal grandmother.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-048 · L1 · easy · Direct relation from a description · foundation

Pointing to a man in a photograph, Preeti said, "He is the son of my father." How is that man related to Preeti?

- **A.** Sister  _(error: gender of the person reversed)_
- **B.** Cousin  _(error: generation or in-law link misread)_
- **C.** Brother ✅
- **D.** Brother-in-law  _(error: generation or in-law link misread)_

**Working**

1. Preeti is female.
2. Work from the end of the statement: Preeti's father first
3. then the son of that person
4. So the man is Preeti's brother.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-049 · L2 · medium · Direct relation from a description · foundation

A is the mother of B. B is the sister of C. C is the daughter of D. How is D related to A?

- **A.** Husband ✅
- **B.** Father  _(error: generation or in-law link misread)_
- **C.** Wife  _(error: gender of the person reversed)_
- **D.** Brother-in-law  _(error: generation or in-law link misread)_

**Working**

1. A is the mother of B.
2. B is the sister of C.
3. C is the daughter of D.
4. Reading the tree from D to A: D is the husband of A.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-050 · L2 · medium · Direct relation from a description · foundation

P is the wife of Q. Q is the father of R. R is the mother of S. How is P related to S?

- **A.** Maternal grandfather  _(error: gender of the person reversed)_
- **B.** Mother  _(error: generation or in-law link misread)_
- **C.** Paternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Maternal grandmother ✅

**Working**

1. P is the wife of Q.
2. Q is the father of R.
3. R is the mother of S.
4. Reading the tree from P to S: P is the maternal grandmother of S.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-051 · L2 · medium · Direct relation from a description · foundation

J is the daughter of K. K is the son of L. L is the husband of M. How is M related to J?

- **A.** Mother  _(error: generation or in-law link misread)_
- **B.** Paternal grandmother ✅
- **C.** Maternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Paternal grandfather  _(error: gender of the person reversed)_

**Working**

1. J is the daughter of K.
2. K is the son of L.
3. L is the husband of M.
4. Reading the tree from M to J: M is the paternal grandmother of J.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-052 · L2 · medium · Direct relation from a description · foundation

D is the father of E. E is the sister of F. F is the father of G. How is D related to G?

- **A.** Paternal grandfather ✅
- **B.** Paternal grandmother  _(error: gender of the person reversed)_
- **C.** Maternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Father  _(error: generation or in-law link misread)_

**Working**

1. D is the father of E.
2. E is the sister of F.
3. F is the father of G.
4. Reading the tree from D to G: D is the paternal grandfather of G.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-053 · L2 · medium · Direct relation from a description · foundation

Pointing to a man in a photograph, Om said, "He is the father of the father of my sister." How is that man related to Om?

- **A.** Paternal grandfather ✅
- **B.** Father  _(error: generation or in-law link misread)_
- **C.** Maternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Paternal grandmother  _(error: gender of the person reversed)_

**Working**

1. Om is male.
2. Work from the end of the statement: Om's sister first
3. then the father of that person
4. then the father of that person
5. So the man is Om's paternal grandfather.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-054 · L2 · medium · Direct relation from a description · foundation

Pointing to a woman in a photograph, Kunal said, "She is the sister of the brother of my wife." How is that woman related to Kunal?

- **A.** Sister-in-law ✅
- **B.** Brother-in-law  _(error: gender of the person reversed)_
- **C.** Sister  _(error: generation or in-law link misread)_
- **D.** Aunt  _(error: generation or in-law link misread)_

**Working**

1. Kunal is male.
2. Work from the end of the statement: Kunal's wife first
3. then the brother of that person
4. then the sister of that person
5. So the woman is Kunal's sister-in-law.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-055 · L2 · medium · Direct relation from a description · foundation

Pointing to a man in a photograph, Shabnam said, "He is the father of the mother of my father." How is that man related to Shabnam?

- **A.** Grandfather  _(error: generation or in-law link misread)_
- **B.** Father  _(error: generation or in-law link misread)_
- **C.** Great-grandmother  _(error: gender of the person reversed)_
- **D.** Great-grandfather ✅

**Working**

1. Shabnam is female.
2. Work from the end of the statement: Shabnam's father first
3. then the mother of that person
4. then the father of that person
5. So the man is Shabnam's great-grandfather.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-056 · L2 · medium · Direct relation from a description · foundation

Pointing to a man in a photograph, Jaspal said, "He is the father of the husband of my mother." How is that man related to Jaspal?

- **A.** Father  _(error: generation or in-law link misread)_
- **B.** Paternal grandfather ✅
- **C.** Paternal grandmother  _(error: gender of the person reversed)_
- **D.** Maternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. Jaspal is male.
2. Work from the end of the statement: Jaspal's mother first
3. then the husband of that person
4. then the father of that person
5. So the man is Jaspal's paternal grandfather.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-057 · L2 · medium · Direct relation from a description · officer

A is the brother of B. B is the son of C. C is the brother of D. How is A related to D?

- **A.** Nephew ✅
- **B.** Niece  _(error: gender of the person reversed)_
- **C.** Son  _(error: generation or in-law link misread)_
- **D.** Grandson  _(error: generation or in-law link misread)_

**Working**

1. A is the brother of B.
2. B is the son of C.
3. C is the brother of D.
4. Reading the tree from A to D: A is the nephew of D.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-058 · L2 · medium · Direct relation from a description · officer

P is the mother of Q. Q is the son of R. R is the brother of S. How is P related to S?

- **A.** Sister-in-law ✅
- **B.** Brother-in-law  _(error: gender of the person reversed)_
- **C.** Sister  _(error: generation or in-law link misread)_
- **D.** Aunt  _(error: generation or in-law link misread)_

**Working**

1. P is the mother of Q.
2. Q is the son of R.
3. R is the brother of S.
4. Reading the tree from P to S: P is the sister-in-law of S.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-059 · L2 · medium · Direct relation from a description · officer

J is the mother of K. K is the sister of L. L is the wife of M. How is J related to M?

- **A.** Aunt  _(error: generation or in-law link misread)_
- **B.** Father-in-law  _(error: gender of the person reversed)_
- **C.** Mother  _(error: generation or in-law link misread)_
- **D.** Mother-in-law ✅

**Working**

1. J is the mother of K.
2. K is the sister of L.
3. L is the wife of M.
4. Reading the tree from J to M: J is the mother-in-law of M.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-060 · L2 · medium · Direct relation from a description · officer

D is the daughter of E. E is the husband of F. F is the sister of G. How is D related to G?

- **A.** Granddaughter  _(error: generation or in-law link misread)_
- **B.** Nephew  _(error: gender of the person reversed)_
- **C.** Niece ✅
- **D.** Daughter  _(error: generation or in-law link misread)_

**Working**

1. D is the daughter of E.
2. E is the husband of F.
3. F is the sister of G.
4. Reading the tree from D to G: D is the niece of G.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-061 · L3 · hard · Direct relation from a description · officer

A is the brother of B. B is the husband of C. C is the mother of D. D is the brother of E. How is A related to E?

- **A.** Paternal uncle ✅
- **B.** Paternal aunt  _(error: gender of the person reversed)_
- **C.** Father  _(error: generation or in-law link misread)_
- **D.** Maternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. A is the brother of B.
2. B is the husband of C.
3. C is the mother of D.
4. D is the brother of E.
5. Reading the tree from A to E: A is the paternal uncle of E.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-062 · L3 · hard · Direct relation from a description · officer

P is the son of Q. Q is the mother of R. R is the brother of S. S is the wife of T. How is P related to T?

- **A.** Brother-in-law ✅
- **B.** Brother  _(error: generation or in-law link misread)_
- **C.** Sister-in-law  _(error: gender of the person reversed)_
- **D.** Uncle  _(error: generation or in-law link misread)_

**Working**

1. P is the son of Q.
2. Q is the mother of R.
3. R is the brother of S.
4. S is the wife of T.
5. Reading the tree from P to T: P is the brother-in-law of T.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-063 · L3 · hard · Direct relation from a description · officer

J is the son of K. K is the mother of L. L is the brother of M. M is the husband of N. How is J related to N?

- **A.** Uncle  _(error: generation or in-law link misread)_
- **B.** Brother-in-law ✅
- **C.** Sister-in-law  _(error: gender of the person reversed)_
- **D.** Brother  _(error: generation or in-law link misread)_

**Working**

1. J is the son of K.
2. K is the mother of L.
3. L is the brother of M.
4. M is the husband of N.
5. Reading the tree from J to N: J is the brother-in-law of N.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-064 · L3 · hard · Direct relation from a description · officer

D is the mother of E. E is the sister of F. F is the mother of G. G is the father of H. How is D related to H?

- **A.** Grandmother  _(error: generation or in-law link misread)_
- **B.** Great-grandfather  _(error: gender of the person reversed)_
- **C.** Great-grandmother ✅
- **D.** Mother  _(error: generation or in-law link misread)_

**Working**

1. D is the mother of E.
2. E is the sister of F.
3. F is the mother of G.
4. G is the father of H.
5. Reading the tree from D to H: D is the great-grandmother of H.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-065 · L3 · hard · Direct relation from a description · officer

Pointing to a man in a photograph, Jaspal said, "He is the son of the father of my wife." How is that man related to Jaspal?

- **A.** Sister-in-law  _(error: gender of the person reversed)_
- **B.** Uncle  _(error: generation or in-law link misread)_
- **C.** Brother-in-law ✅
- **D.** Brother  _(error: generation or in-law link misread)_

**Working**

1. Jaspal is male.
2. Work from the end of the statement: Jaspal's wife first
3. then the father of that person
4. then the son of that person
5. So the man is Jaspal's brother-in-law.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-066 · L3 · hard · Direct relation from a description · officer

Pointing to a man in a photograph, Tarun said, "He is the son of the son of my daughter." How is that man related to Tarun?

- **A.** Great-grandson ✅
- **B.** Great-granddaughter  _(error: gender of the person reversed)_
- **C.** Grandson  _(error: generation or in-law link misread)_
- **D.** Son  _(error: generation or in-law link misread)_

**Working**

1. Tarun is male.
2. Work from the end of the statement: Tarun's daughter first
3. then the son of that person
4. then the son of that person
5. So the man is Tarun's great-grandson.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-067 · L3 · hard · Direct relation from a description · officer

Pointing to a man in a photograph, Harsh said, "He is the father of the wife of my father." How is that man related to Harsh?

- **A.** Paternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_
- **B.** Maternal grandmother  _(error: gender of the person reversed)_
- **C.** Maternal grandfather ✅
- **D.** Father  _(error: generation or in-law link misread)_

**Working**

1. Harsh is male.
2. Work from the end of the statement: Harsh's father first
3. then the wife of that person
4. then the father of that person
5. So the man is Harsh's maternal grandfather.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-068 · L3 · hard · Direct relation from a description · officer

Pointing to a woman in a photograph, Usha said, "She is the sister of the brother of my husband." How is that woman related to Usha?

- **A.** Brother-in-law  _(error: gender of the person reversed)_
- **B.** Sister-in-law ✅
- **C.** Sister  _(error: generation or in-law link misread)_
- **D.** Aunt  _(error: generation or in-law link misread)_

**Working**

1. Usha is female.
2. Work from the end of the statement: Usha's husband first
3. then the brother of that person
4. then the sister of that person
5. So the woman is Usha's sister-in-law.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-069 · L3 · hard · Direct relation from a description · officer

A is the brother of B. B is the mother of C. C is the sister of D. D is the daughter of E. How is E related to A?

- **A.** Brother  _(error: generation or in-law link misread)_
- **B.** Uncle  _(error: generation or in-law link misread)_
- **C.** Brother-in-law ✅
- **D.** Sister-in-law  _(error: gender of the person reversed)_

**Working**

1. A is the brother of B.
2. B is the mother of C.
3. C is the sister of D.
4. D is the daughter of E.
5. Reading the tree from E to A: E is the brother-in-law of A.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-070 · L3 · hard · Direct relation from a description · officer

P is the son of Q. Q is the husband of R. R is the sister of S. S is the mother of T. How is T related to P?

- **A.** Brother  _(error: treated cousin as sibling)_
- **B.** Nephew  _(error: generation shifted)_
- **C.** Uncle  _(error: generation shifted)_
- **D.** Cousin ✅

**Working**

1. P is the son of Q.
2. Q is the husband of R.
3. R is the sister of S.
4. S is the mother of T.
5. Reading the tree from T to P: T is the cousin of P.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-071 · L3 · hard · Direct relation from a description · officer

J is the son of K. K is the sister of L. L is the wife of M. M is the father of N. How is N related to J?

- **A.** Uncle  _(error: generation shifted)_
- **B.** Cousin ✅
- **C.** Brother  _(error: treated cousin as sibling)_
- **D.** Nephew  _(error: generation shifted)_

**Working**

1. J is the son of K.
2. K is the sister of L.
3. L is the wife of M.
4. M is the father of N.
5. Reading the tree from N to J: N is the cousin of J.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-072 · L3 · hard · Direct relation from a description · officer

D is the mother of E. E is the brother of F. F is the mother of G. G is the son of H. How is H related to D?

- **A.** Daughter-in-law  _(error: gender of the person reversed)_
- **B.** Son-in-law ✅
- **C.** Nephew  _(error: generation or in-law link misread)_
- **D.** Son  _(error: generation or in-law link misread)_

**Working**

1. D is the mother of E.
2. E is the brother of F.
3. F is the mother of G.
4. G is the son of H.
5. Reading the tree from H to D: H is the son-in-law of D.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-073 · L3 · hard · Direct relation from a description · officer

A is the sister of B. B is the daughter of C. C is the daughter of D. D is the wife of E. E is the father of F. How is A related to F?

- **A.** Nephew  _(error: gender of the person reversed)_
- **B.** Daughter  _(error: generation or in-law link misread)_
- **C.** Granddaughter  _(error: generation or in-law link misread)_
- **D.** Niece ✅

**Working**

1. A is the sister of B.
2. B is the daughter of C.
3. C is the daughter of D.
4. D is the wife of E.
5. E is the father of F.
6. Reading the tree from A to F: A is the niece of F.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-074 · L3 · hard · Direct relation from a description · officer

P is the brother of Q. Q is the sister of R. R is the sister of S. S is the mother of T. T is the son of U. How is U related to P?

- **A.** Brother  _(error: generation or in-law link misread)_
- **B.** Brother-in-law ✅
- **C.** Sister-in-law  _(error: gender of the person reversed)_
- **D.** Uncle  _(error: generation or in-law link misread)_

**Working**

1. P is the brother of Q.
2. Q is the sister of R.
3. R is the sister of S.
4. S is the mother of T.
5. T is the son of U.
6. Reading the tree from U to P: U is the brother-in-law of P.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-075 · L3 · hard · Direct relation from a description · officer

J is the daughter of K. K is the daughter of L. L is the husband of M. M is the sister of N. N is the daughter of O. How is J related to O?

- **A.** Daughter  _(error: generation or in-law link misread)_
- **B.** Great-granddaughter ✅
- **C.** Granddaughter  _(error: generation or in-law link misread)_
- **D.** Great-grandson  _(error: gender of the person reversed)_

**Working**

1. J is the daughter of K.
2. K is the daughter of L.
3. L is the husband of M.
4. M is the sister of N.
5. N is the daughter of O.
6. Reading the tree from J to O: J is the great-granddaughter of O.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-076 · L3 · hard · Direct relation from a description · officer

D is the father of E. E is the daughter of F. F is the daughter of G. G is the father of H. H is the son of I. How is I related to D?

- **A.** Mother  _(error: generation or in-law link misread)_
- **B.** Aunt  _(error: generation or in-law link misread)_
- **C.** Mother-in-law ✅
- **D.** Father-in-law  _(error: gender of the person reversed)_

**Working**

1. D is the father of E.
2. E is the daughter of F.
3. F is the daughter of G.
4. G is the father of H.
5. H is the son of I.
6. Reading the tree from I to D: I is the mother-in-law of D.

**Formula:** Draw the family tree statement by statement; genders come only from the relation words  
**Trap:** Do not assume anyone's gender from a letter; only words such as brother or wife fix it.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-077 · L3 · hard · Direct relation from a description · officer

Pointing to a woman in a photograph, Preeti said, "She is the daughter of the brother of the daughter of my mother." How is that woman related to Preeti?

- **A.** Nephew  _(error: gender of the person reversed)_
- **B.** Niece ✅
- **C.** Daughter  _(error: generation or in-law link misread)_
- **D.** Granddaughter  _(error: generation or in-law link misread)_

**Working**

1. Preeti is female.
2. Work from the end of the statement: Preeti's mother first
3. then the daughter of that person
4. then the brother of that person
5. then the daughter of that person
6. So the woman is Preeti's niece.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-078 · L3 · hard · Direct relation from a description · officer

Pointing to a woman in a photograph, Harsh said, "She is the daughter of the husband of the sister of my wife." How is that woman related to Harsh?

- **A.** Nephew  _(error: gender of the person reversed)_
- **B.** Niece ✅
- **C.** Daughter  _(error: generation or in-law link misread)_
- **D.** Granddaughter  _(error: generation or in-law link misread)_

**Working**

1. Harsh is male.
2. Work from the end of the statement: Harsh's wife first
3. then the sister of that person
4. then the husband of that person
5. then the daughter of that person
6. So the woman is Harsh's niece.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-079 · L3 · hard · Direct relation from a description · officer

Pointing to a man in a photograph, Meera said, "He is the son of the son of the mother of my brother." How is that man related to Meera?

- **A.** Son  _(error: generation or in-law link misread)_
- **B.** Grandson  _(error: generation or in-law link misread)_
- **C.** Niece  _(error: gender of the person reversed)_
- **D.** Nephew ✅

**Working**

1. Meera is female.
2. Work from the end of the statement: Meera's brother first
3. then the mother of that person
4. then the son of that person
5. then the son of that person
6. So the man is Meera's nephew.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-080 · L3 · hard · Direct relation from a description · officer

Pointing to a man in a photograph, Jaspal said, "He is the son of the brother of the sister of my sister." How is that man related to Jaspal?

- **A.** Grandson  _(error: generation or in-law link misread)_
- **B.** Niece  _(error: gender of the person reversed)_
- **C.** Nephew ✅
- **D.** Son  _(error: generation or in-law link misread)_

**Working**

1. Jaspal is male.
2. Work from the end of the statement: Jaspal's sister first
3. then the sister of that person
4. then the brother of that person
5. then the son of that person
6. So the man is Jaspal's nephew.

**Formula:** Unwind 'the X of the Y of my Z' from the speaker outwards  
**Trap:** Start from 'my …' (the speaker), not from the first relation word.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-081 · L1 · easy · Family tree puzzle with generations · foundation

6 people — A, B, C, D, E and F — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- B is male.
- C is the son of F.
- D is the husband of A.

How is F related to B?

- **A.** Husband  _(error: gender of the person reversed)_
- **B.** Wife ✅
- **C.** Sister-in-law  _(error: generation or in-law link misread)_
- **D.** Mother  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: A (F), B (M), C (M), D (M), E (F), F (F).
3. F → B: wife.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-082 · L1 · easy · Family tree puzzle with generations · foundation

6 people — P, Q, R, S, T and U — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- U is the daughter-in-law of S.
- R is the brother of Q.
- P is the mother of R.

How is U related to P?

- **A.** Daughter  _(error: generation or in-law link misread)_
- **B.** Niece  _(error: generation or in-law link misread)_
- **C.** Son-in-law  _(error: gender of the person reversed)_
- **D.** Daughter-in-law ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: P (F), Q (F), R (M), S (M), T (M), U (F).
3. U → P: daughter-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-083 · L1 · easy · Family tree puzzle with generations · foundation

6 people — J, K, L, M, N and O — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- K is the aunt of O.
- M is the husband of L.
- J is male.
- K is the sister of M.

How is J related to L?

- **A.** Father  _(error: generation or in-law link misread)_
- **B.** Mother-in-law  _(error: gender of the person reversed)_
- **C.** Father-in-law ✅
- **D.** Uncle  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: J (M), K (F), L (F), M (M), N (F), O (M).
3. J → L: father-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-084 · L1 · easy · Family tree puzzle with generations · foundation

6 people — D, E, F, G, H and I — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- G is the brother of H.
- E is male.
- I is the grandson of F.

How is G related to D?

- **A.** Brother-in-law  _(error: generation or in-law link misread)_
- **B.** Wife  _(error: gender of the person reversed)_
- **C.** Husband ✅
- **D.** Father  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (F), E (M), F (F), G (M), H (F), I (M).
3. G → D: husband.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-085 · L2 · medium · Family tree puzzle with generations · foundation

6 people — R, S, T, U, V and W — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- T is the son of R.
- S is the father-in-law of V.
- R is the grandmother of U.

How is V related to W?

- **A.** Aunt  _(error: generation or in-law link misread)_
- **B.** Brother-in-law  _(error: gender of the person reversed)_
- **C.** Sister-in-law ✅
- **D.** Sister  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: R (F), S (M), T (M), U (M), V (F), W (F).
3. V → W: sister-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-086 · L2 · medium · Family tree puzzle with generations · foundation

6 people — P, Q, R, S, T and U — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- P is the son of R.
- R is the father of T.
- S is the mother of Q.

How is R related to Q?

- **A.** Paternal grandmother  _(error: gender of the person reversed)_
- **B.** Paternal grandfather ✅
- **C.** Father  _(error: generation or in-law link misread)_
- **D.** Maternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: P (M), Q (M), R (M), S (F), T (F), U (F).
3. R → Q: paternal grandfather.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-087 · L2 · medium · Family tree puzzle with generations · foundation

6 people — D, E, F, G, H and I — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- H is the grandson of I.
- G is the mother-in-law of E.
- F is the sister-in-law of E.

How is H related to F?

- **A.** Nephew ✅
- **B.** Grandson  _(error: generation or in-law link misread)_
- **C.** Son  _(error: generation or in-law link misread)_
- **D.** Niece  _(error: gender of the person reversed)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (M), E (F), F (F), G (F), H (M), I (M).
3. H → F: nephew.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-088 · L2 · medium · Family tree puzzle with generations · foundation

6 people — D, E, F, G, H and I — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- F is the nephew of G.
- I is the father of H.
- H is the husband of E.

How is E related to D?

- **A.** Son-in-law  _(error: gender of the person reversed)_
- **B.** Daughter-in-law ✅
- **C.** Niece  _(error: generation or in-law link misread)_
- **D.** Daughter  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (F), E (F), F (M), G (F), H (M), I (M).
3. E → D: daughter-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-089 · L2 · medium · Family tree puzzle with generations · foundation

7 people — A, B, C, D, E, F and G — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- B is the niece of C.
- A is female.
- D is the mother-in-law of G.
- F is the father of E.

How is F related to B?

- **A.** Paternal grandfather ✅
- **B.** Paternal grandmother  _(error: gender of the person reversed)_
- **C.** Maternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Father  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: A (F), B (F), C (M), D (F), E (M), F (M), G (F).
3. F → B: paternal grandfather.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-090 · L2 · medium · Family tree puzzle with generations · foundation

7 people — D, E, F, G, H, I and J — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- I is the sister of F.
- F is the father of H.
- H is the daughter of G.
- E is the wife of J.

How is G related to D?

- **A.** Brother-in-law  _(error: gender of the person reversed)_
- **B.** Sister  _(error: generation or in-law link misread)_
- **C.** Sister-in-law ✅
- **D.** Aunt  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (M), E (F), F (M), G (F), H (F), I (F), J (M).
3. G → D: sister-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-091 · L2 · medium · Family tree puzzle with generations · foundation

7 people — K, L, M, N, O, P and Q — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- O is the brother-in-law of M.
- P is the son of K.
- N is the father of L.

How is L related to O?

- **A.** Brother  _(error: gender of the person reversed)_
- **B.** Cousin  _(error: generation or in-law link misread)_
- **C.** Sister-in-law  _(error: generation or in-law link misread)_
- **D.** Sister ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: K (F), L (F), M (F), N (M), O (M), P (M), Q (F).
3. L → O: sister.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-092 · L2 · medium · Family tree puzzle with generations · foundation

7 people — D, E, F, G, H, I and J — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- G is the daughter of I.
- F is the brother of E.
- H is the father of E.
- J is the wife of I.

How is D related to H?

- **A.** Sister-in-law  _(error: generation or in-law link misread)_
- **B.** Wife ✅
- **C.** Husband  _(error: gender of the person reversed)_
- **D.** Mother  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (F), E (F), F (M), G (F), H (M), I (M), J (F).
3. D → H: wife.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-093 · L2 · medium · Family tree puzzle with generations · foundation

7 people — P, Q, R, S, T, U and V — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- S is the son of R.
- Q is the grandfather of P.
- T is the brother of V.
- P is the niece of T.

How is U related to R?

- **A.** Son-in-law  _(error: gender of the person reversed)_
- **B.** Niece  _(error: generation or in-law link misread)_
- **C.** Daughter  _(error: generation or in-law link misread)_
- **D.** Daughter-in-law ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: P (F), Q (M), R (F), S (M), T (M), U (F), V (F).
3. U → R: daughter-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-094 · L2 · medium · Family tree puzzle with generations · foundation

7 people — D, E, F, G, H, I and J — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- G is the aunt of E.
- J is the mother of F.
- D is the husband of H.

How is F related to E?

- **A.** Paternal aunt  _(error: gender of the person reversed)_
- **B.** Father  _(error: generation or in-law link misread)_
- **C.** Paternal uncle ✅
- **D.** Maternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (M), E (F), F (M), G (F), H (F), I (M), J (F).
3. F → E: paternal uncle.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-095 · L2 · medium · Family tree puzzle with generations · foundation

7 people — D, E, F, G, H, I and J — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- F is female.
- G is the daughter of F.
- D is the brother of G.
- E is the granddaughter of F.
- I is the sister-in-law of H.

How is H related to E?

- **A.** Paternal aunt  _(error: gender of the person reversed)_
- **B.** Father  _(error: generation or in-law link misread)_
- **C.** Paternal uncle ✅
- **D.** Maternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (M), E (F), F (F), G (F), H (M), I (F), J (M).
3. H → E: paternal uncle.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-096 · L2 · medium · Family tree puzzle with generations · foundation

7 people — J, K, L, M, N, O and P — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- L is the daughter of O.
- P is the brother of M.
- O is the wife of J.
- N is the daughter of P.

How is L related to K?

- **A.** Brother-in-law  _(error: gender of the person reversed)_
- **B.** Sister  _(error: generation or in-law link misread)_
- **C.** Sister-in-law ✅
- **D.** Aunt  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: J (M), K (F), L (F), M (M), N (F), O (F), P (M).
3. L → K: sister-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-097 · L2 · medium · Family tree puzzle with generations · officer

7 people — D, E, F, G, H, I and J — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- H is the son of E.
- J is the brother-in-law of G.
- I is the grandmother of F.

How is G related to D?

- **A.** Brother-in-law  _(error: gender of the person reversed)_
- **B.** Sister  _(error: generation or in-law link misread)_
- **C.** Sister-in-law ✅
- **D.** Aunt  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (F), E (M), F (F), G (F), H (M), I (F), J (M).
3. G → D: sister-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-098 · L2 · medium · Family tree puzzle with generations · officer

7 people — D, E, F, G, H, I and J — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- I is female.
- J is the uncle of F.
- E is the daughter of I.
- H is the son of G.

How is J related to D?

- **A.** Brother  _(error: generation or in-law link misread)_
- **B.** Sister-in-law  _(error: gender of the person reversed)_
- **C.** Uncle  _(error: generation or in-law link misread)_
- **D.** Brother-in-law ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (F), E (F), F (F), G (M), H (M), I (F), J (M).
3. J → D: brother-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-099 · L2 · medium · Family tree puzzle with generations · officer

7 people — D, E, F, G, H, I and J — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- D is the sister-in-law of E.
- F is the father of G.
- E is the son of H.
- I is the father of F.

How is H related to G?

- **A.** Mother  _(error: generation or in-law link misread)_
- **B.** Paternal grandfather  _(error: gender of the person reversed)_
- **C.** Paternal grandmother ✅
- **D.** Maternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (F), E (M), F (M), G (F), H (F), I (M), J (F).
3. H → G: paternal grandmother.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-100 · L2 · medium · Family tree puzzle with generations · officer

7 people — R, S, T, U, V, W and X — make up one family of 3 generations with 2 married couples; both parents of every child are among them.

- R is the mother of V.
- X is the brother-in-law of R.
- S is the mother of T.
- U is the sister of T.

How is S related to V?

- **A.** Mother  _(error: generation or in-law link misread)_
- **B.** Maternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_
- **C.** Paternal grandfather  _(error: gender of the person reversed)_
- **D.** Paternal grandmother ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: R (F), S (F), T (M), U (F), V (F), W (M), X (M).
3. S → V: paternal grandmother.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-101 · L3 · hard · Family tree puzzle with generations · officer

9 people — P, Q, R, S, T, U, V, W and X — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- X is the niece of P.
- R is the aunt of V.
- T is the son-in-law of Q.
- S is the brother-in-law of T.
- U is the father-in-law of T.

How is Q related to R?

- **A.** Aunt  _(error: generation or in-law link misread)_
- **B.** Mother-in-law ✅
- **C.** Mother  _(error: generation or in-law link misread)_
- **D.** Father-in-law  _(error: gender of the person reversed)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: P (F), Q (F), R (F), S (M), T (M), U (M), V (M), W (M), X (F).
3. Q → R: mother-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-102 · L3 · hard · Family tree puzzle with generations · officer

9 people — P, Q, R, S, T, U, V, W and X — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- Q is the husband of W.
- V is the brother-in-law of Q.
- U is the granddaughter of X.
- P is the mother of T.
- S is the nephew of P.
- X is the mother of W.

How is R related to S?

- **A.** Maternal grandmother  _(error: gender of the person reversed)_
- **B.** Father  _(error: generation or in-law link misread)_
- **C.** Maternal grandfather ✅
- **D.** Paternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: P (F), Q (M), R (M), S (M), T (M), U (F), V (M), W (F), X (F).
3. R → S: maternal grandfather.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-103 · L3 · hard · Family tree puzzle with generations · officer

9 people — D, E, F, G, H, I, J, K and L — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- F is the mother-in-law of H.
- F is the wife of G.
- J is the father of L.
- F is the grandmother of D.
- K is the son of J.
- I is the mother of K.

How is H related to J?

- **A.** Brother  _(error: generation or in-law link misread)_
- **B.** Brother-in-law ✅
- **C.** Uncle  _(error: generation or in-law link misread)_
- **D.** Sister-in-law  _(error: gender of the person reversed)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (M), E (F), F (F), G (M), H (M), I (F), J (M), K (M), L (F).
3. H → J: brother-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-104 · L3 · hard · Family tree puzzle with generations · officer

9 people — D, E, F, G, H, I, J, K and L — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- I is the wife of D.
- E is the niece of L.
- J is the grandson of H.
- K is the grandfather of E.
- D is the brother-in-law of G.
- J is the nephew of L.

How is L related to G?

- **A.** Husband  _(error: gender of the person reversed)_
- **B.** Wife ✅
- **C.** Mother  _(error: generation or in-law link misread)_
- **D.** Sister-in-law  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: D (M), E (F), F (M), G (M), H (F), I (F), J (M), K (M), L (F).
3. L → G: wife.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-105 · L3 · hard · Family tree puzzle with generations · officer

9 people — J, K, L, M, N, O, P, Q and R — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- P is the mother of K.
- N is the nephew of J.
- M is the brother-in-law of J.
- N is the grandson of L.
- Q is the grandmother of O.

How is L related to O?

- **A.** Paternal grandfather ✅
- **B.** Maternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_
- **C.** Paternal grandmother  _(error: gender of the person reversed)_
- **D.** Father  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: J (F), K (F), L (M), M (M), N (M), O (F), P (F), Q (F), R (M).
3. L → O: paternal grandfather.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-106 · L3 · hard · Family tree puzzle with generations · officer

9 people — A, B, C, D, E, F, G, H and I — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- C is the uncle of I.
- H is the mother-in-law of F.
- G is the father of C.
- E is the daughter of D.
- A is the sister-in-law of D.

How is B related to I?

- **A.** Uncle  _(error: generation shifted)_
- **B.** Nephew  _(error: generation shifted)_
- **C.** Brother  _(error: treated cousin as sibling)_
- **D.** Cousin ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: A (F), B (F), C (M), D (M), E (F), F (F), G (M), H (F), I (M).
3. B → I: cousin.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-107 · L3 · hard · Family tree puzzle with generations · officer

9 people — R, S, T, U, V, W, X, Y and Z — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- R is the son of T.
- S is the niece of U.
- Y is the aunt of V.
- Z is female.
- Y is the sister-in-law of W.
- S is the granddaughter of Z.
- V is male.

How is Y related to T?

- **A.** Daughter  _(error: generation or in-law link misread)_
- **B.** Daughter-in-law ✅
- **C.** Niece  _(error: generation or in-law link misread)_
- **D.** Son-in-law  _(error: gender of the person reversed)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: R (M), S (F), T (M), U (F), V (M), W (M), X (F), Y (F), Z (F).
3. Y → T: daughter-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-108 · L3 · hard · Family tree puzzle with generations · officer

9 people — A, B, C, D, E, F, G, H and I — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- C is the wife of G.
- G is the brother-in-law of B.
- D is the wife of E.
- H is the daughter of A.
- F is the son of G.

How is C related to E?

- **A.** Daughter-in-law ✅
- **B.** Son-in-law  _(error: gender of the person reversed)_
- **C.** Niece  _(error: generation or in-law link misread)_
- **D.** Daughter  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: A (M), B (F), C (F), D (F), E (M), F (M), G (M), H (F), I (F).
3. C → E: daughter-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-109 · L3 · hard · Family tree puzzle with generations · officer

9 people — P, Q, R, S, T, U, V, W and X — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- S is the cousin of U.
- P is the grandfather of S.
- Q is the husband of W.
- Q is the father of U.
- Q is the brother-in-law of X.
- R is the son of V.

How is R related to Q?

- **A.** Nephew ✅
- **B.** Niece  _(error: gender of the person reversed)_
- **C.** Son  _(error: generation or in-law link misread)_
- **D.** Grandson  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: P (M), Q (M), R (M), S (F), T (F), U (M), V (F), W (F), X (M).
3. R → Q: nephew.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-110 · L3 · hard · Family tree puzzle with generations · officer

9 people — A, B, C, D, E, F, G, H and I — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- E is the daughter of F.
- B is the mother of H.
- C is the mother-in-law of F.
- B is the daughter of G.
- H is the nephew of D.
- C is the grandmother of A.

How is G related to I?

- **A.** Mother-in-law  _(error: gender of the person reversed)_
- **B.** Father  _(error: generation or in-law link misread)_
- **C.** Uncle  _(error: generation or in-law link misread)_
- **D.** Father-in-law ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: A (M), B (F), C (F), D (M), E (F), F (F), G (M), H (M), I (M).
3. G → I: father-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-111 · L3 · hard · Family tree puzzle with generations · officer

9 people — J, K, L, M, N, O, P, Q and R — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- O is the mother-in-law of M.
- R is the husband of Q.
- P is the brother of K.
- J is the daughter of L.

How is M related to R?

- **A.** Sister-in-law  _(error: gender of the person reversed)_
- **B.** Brother-in-law ✅
- **C.** Uncle  _(error: generation or in-law link misread)_
- **D.** Brother  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: J (F), K (F), L (M), M (M), N (M), O (F), P (M), Q (F), R (M).
3. M → R: brother-in-law.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-112 · L3 · hard · Family tree puzzle with generations · officer

9 people — R, S, T, U, V, W, X, Y and Z — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- R is the nephew of S.
- U is the wife of T.
- U is the mother of Z.
- X is the husband of W.
- S is the uncle of Y.

How is V related to W?

- **A.** Grandson  _(error: generation or in-law link misread)_
- **B.** Son  _(error: generation or in-law link misread)_
- **C.** Nephew ✅
- **D.** Niece  _(error: gender of the person reversed)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: R (M), S (M), T (M), U (F), V (M), W (F), X (M), Y (F), Z (F).
3. V → W: nephew.

**Formula:** Fix couples and generations first, then read the relation  
**Trap:** Paternal vs maternal depends on which parent links the two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-113 · L4 · hard · Family tree puzzle with generations · officer

9 people — J, K, L, M, N, O, P, Q and R — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- Q is the grandmother of R.
- J is the son-in-law of P.
- O is the cousin of M.
- O is the niece of N.
- K is male.

How is J related to Q?

- **A.** Son  _(error: generation or in-law link misread)_
- **B.** Son-in-law ✅
- **C.** Nephew  _(error: generation or in-law link misread)_
- **D.** Daughter-in-law  _(error: gender of the person reversed)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: J (M), K (M), L (F), M (M), N (F), O (F), P (M), Q (F), R (M).
3. J → Q: son-in-law.

**Formula:** Anchor on unique roles (the only grandparents, the only in-law) first  
**Trap:** Cousins share grandparents, not parents.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-114 · L4 · hard · Family tree puzzle with generations · officer

9 people — J, K, L, M, N, O, P, Q and R — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- Q is the grandmother of R.
- J is the son-in-law of P.
- O is the cousin of M.
- O is the niece of N.
- K is male.

How is R related to J?

- **A.** Son  _(error: generation or in-law link misread)_
- **B.** Grandson  _(error: generation or in-law link misread)_
- **C.** Niece  _(error: gender of the person reversed)_
- **D.** Nephew ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: J (M), K (M), L (F), M (M), N (F), O (F), P (M), Q (F), R (M).
3. R → J: nephew.

**Formula:** Anchor on unique roles (the only grandparents, the only in-law) first  
**Trap:** Cousins share grandparents, not parents.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-115 · L4 · hard · Family tree puzzle with generations · officer

9 people — J, K, L, M, N, O, P, Q and R — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- Q is the grandmother of R.
- J is the son-in-law of P.
- O is the cousin of M.
- O is the niece of N.
- K is male.

How is K related to N?

- **A.** Brother-in-law  _(error: generation or in-law link misread)_
- **B.** Brother ✅
- **C.** Sister  _(error: gender of the person reversed)_
- **D.** Cousin  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: J (M), K (M), L (F), M (M), N (F), O (F), P (M), Q (F), R (M).
3. K → N: brother.

**Formula:** Anchor on unique roles (the only grandparents, the only in-law) first  
**Trap:** Cousins share grandparents, not parents.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-116 · L4 · hard · Family tree puzzle with generations · officer

9 people — J, K, L, M, N, O, P, Q and R — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- Q is the grandmother of R.
- J is the son-in-law of P.
- O is the cousin of M.
- O is the niece of N.
- K is male.

How is K related to M?

- **A.** Father  _(error: generation or in-law link misread)_
- **B.** Maternal aunt  _(error: gender of the person reversed)_
- **C.** Paternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Maternal uncle ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: J (M), K (M), L (F), M (M), N (F), O (F), P (M), Q (F), R (M).
3. K → M: maternal uncle.

**Formula:** Anchor on unique roles (the only grandparents, the only in-law) first  
**Trap:** Cousins share grandparents, not parents.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-117 · L4 · hard · Family tree puzzle with generations · officer

9 people — A, B, C, D, E, F, G, H and I — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- D is the sister-in-law of C.
- C is the father of F.
- A is the grandfather of I.
- I is the daughter of E.
- I is the granddaughter of H.
- G is the son of A.

How is F related to G?

- **A.** Grandson  _(error: generation or in-law link misread)_
- **B.** Nephew ✅
- **C.** Niece  _(error: gender of the person reversed)_
- **D.** Son  _(error: generation or in-law link misread)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: A (M), B (F), C (M), D (F), E (F), F (M), G (M), H (F), I (F).
3. F → G: nephew.

**Formula:** Anchor on unique roles (the only grandparents, the only in-law) first  
**Trap:** Cousins share grandparents, not parents.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-118 · L4 · hard · Family tree puzzle with generations · officer

9 people — A, B, C, D, E, F, G, H and I — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- D is the sister-in-law of C.
- C is the father of F.
- A is the grandfather of I.
- I is the daughter of E.
- I is the granddaughter of H.
- G is the son of A.

How is A related to D?

- **A.** Uncle  _(error: generation or in-law link misread)_
- **B.** Father-in-law ✅
- **C.** Father  _(error: generation or in-law link misread)_
- **D.** Mother-in-law  _(error: gender of the person reversed)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: A (M), B (F), C (M), D (F), E (F), F (M), G (M), H (F), I (F).
3. A → D: father-in-law.

**Formula:** Anchor on unique roles (the only grandparents, the only in-law) first  
**Trap:** Cousins share grandparents, not parents.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-119 · L4 · hard · Family tree puzzle with generations · officer

9 people — A, B, C, D, E, F, G, H and I — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- D is the sister-in-law of C.
- C is the father of F.
- A is the grandfather of I.
- I is the daughter of E.
- I is the granddaughter of H.
- G is the son of A.

How is B related to F?

- **A.** Nephew  _(error: generation shifted)_
- **B.** Uncle  _(error: generation shifted)_
- **C.** Cousin ✅
- **D.** Brother  _(error: treated cousin as sibling)_

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: A (M), B (F), C (M), D (F), E (F), F (M), G (M), H (F), I (F).
3. B → F: cousin.

**Formula:** Anchor on unique roles (the only grandparents, the only in-law) first  
**Trap:** Cousins share grandparents, not parents.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-120 · L4 · hard · Family tree puzzle with generations · officer

9 people — A, B, C, D, E, F, G, H and I — make up one family of 3 generations with 3 married couples; both parents of every child are among them.

- D is the sister-in-law of C.
- C is the father of F.
- A is the grandfather of I.
- I is the daughter of E.
- I is the granddaughter of H.
- G is the son of A.

How is H related to E?

- **A.** Aunt  _(error: generation or in-law link misread)_
- **B.** Mother  _(error: generation or in-law link misread)_
- **C.** Father-in-law  _(error: gender of the person reversed)_
- **D.** Mother-in-law ✅

**Working**

1. Trying every way of placing the names in the family leaves exactly one arrangement.
2. Members: A (M), B (F), C (M), D (F), E (F), F (M), G (M), H (F), I (F).
3. H → E: mother-in-law.

**Formula:** Anchor on unique roles (the only grandparents, the only in-law) first  
**Trap:** Cousins share grandparents, not parents.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-121 · L1 · easy · Relation with gender ambiguity · foundation

R is the sibling of S. S is the son of T. How is R related to T?

- **A.** Son  _(error: assumed a gender the statements do not fix)_
- **B.** Cannot be determined ✅
- **C.** Niece  _(error: generation or in-law link misread)_
- **D.** Daughter  _(error: assumed a gender the statements do not fix)_

**Working**

1. R is the sibling of S.
2. S is the son of T.
3. Gender not fixed for: R, T.
4. Possible answers: daughter or son — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-122 · L1 · easy · Relation with gender ambiguity · foundation

B is the child of C. C is the daughter of D. How is D related to B?

- **A.** Maternal grandmother  _(error: assumed a gender the statements do not fix)_
- **B.** Cannot be determined ✅
- **C.** Maternal grandfather  _(error: assumed a gender the statements do not fix)_
- **D.** Paternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. B is the child of C.
2. C is the daughter of D.
3. Gender not fixed for: B, D.
4. Possible answers: maternal grandfather or maternal grandmother — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-123 · L1 · easy · Relation with gender ambiguity · foundation

L is the sibling of M. M is the wife of N. How is L related to N?

- **A.** Sister-in-law  _(error: assumed a gender the statements do not fix)_
- **B.** Brother-in-law  _(error: assumed a gender the statements do not fix)_
- **C.** Cannot be determined ✅
- **D.** Brother  _(error: generation or in-law link misread)_

**Working**

1. L is the sibling of M.
2. M is the wife of N.
3. Gender not fixed for: L, N.
4. Possible answers: brother-in-law or sister-in-law — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-124 · L1 · easy · Relation with gender ambiguity · foundation

A is the parent of B. B is the brother of C. How is C related to A?

- **A.** Cannot be determined ✅
- **B.** Son  _(error: assumed a gender the statements do not fix)_
- **C.** Daughter  _(error: assumed a gender the statements do not fix)_
- **D.** Niece  _(error: generation or in-law link misread)_

**Working**

1. A is the parent of B.
2. B is the brother of C.
3. Gender not fixed for: A, C.
4. Possible answers: daughter or son — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-125 · L1 · easy · Relation with gender ambiguity · foundation

R is the sibling of S. S is the husband of T. How is T related to R?

- **A.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **B.** Brother-in-law  _(error: gender of the person reversed)_
- **C.** Sister  _(error: generation or in-law link misread)_
- **D.** Sister-in-law ✅

**Working**

1. R is the sibling of S.
2. S is the husband of T.
3. Gender not fixed for: R, T — but the asked relation is the same either way.
4. Answer: sister-in-law.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-126 · L1 · easy · Relation with gender ambiguity · foundation

B is the father of C. C is the father of D. How is B related to D?

- **A.** Paternal grandfather ✅
- **B.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **C.** Paternal grandmother  _(error: gender of the person reversed)_
- **D.** Maternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. B is the father of C.
2. C is the father of D.
3. Gender not fixed for: D — but the asked relation is the same either way.
4. Answer: paternal grandfather.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-127 · L1 · easy · Relation with gender ambiguity · foundation

L is the mother of M. M is the child of N. How is N related to L?

- **A.** Brother-in-law  _(error: generation or in-law link misread)_
- **B.** Wife  _(error: gender of the person reversed)_
- **C.** Husband ✅
- **D.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_

**Working**

1. L is the mother of M.
2. M is the child of N.
3. Gender not fixed for: M, N — but the asked relation is the same either way.
4. Answer: husband.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-128 · L1 · easy · Relation with gender ambiguity · foundation

A is the brother of B. B is the sister of C. How is A related to C?

- **A.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **B.** Sister  _(error: gender of the person reversed)_
- **C.** Brother ✅
- **D.** Cousin  _(error: generation or in-law link misread)_

**Working**

1. A is the brother of B.
2. B is the sister of C.
3. Gender not fixed for: C — but the asked relation is the same either way.
4. Answer: brother.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-129 · L2 · medium · Relation with gender ambiguity · foundation

R is the husband of S. S is the sibling of T. T is the mother of U. How is U related to R?

- **A.** Nephew  _(error: assumed a gender the statements do not fix)_
- **B.** Son  _(error: generation or in-law link misread)_
- **C.** Cannot be determined ✅
- **D.** Niece  _(error: assumed a gender the statements do not fix)_

**Working**

1. R is the husband of S.
2. S is the sibling of T.
3. T is the mother of U.
4. Gender not fixed for: S, U.
5. Possible answers: nephew or niece — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-130 · L2 · medium · Relation with gender ambiguity · foundation

B is the father of C. C is the sibling of D. D is the parent of E. How is B related to E?

- **A.** Maternal grandmother  _(error: gender of the person reversed)_
- **B.** Paternal grandfather  _(error: assumed a gender the statements do not fix)_
- **C.** Maternal grandfather  _(error: assumed a gender the statements do not fix)_
- **D.** Cannot be determined ✅

**Working**

1. B is the father of C.
2. C is the sibling of D.
3. D is the parent of E.
4. Gender not fixed for: C, D, E.
5. Possible answers: maternal grandfather or paternal grandfather — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-131 · L2 · medium · Relation with gender ambiguity · foundation

L is the father of M. M is the child of N. N is the sister of P. How is P related to L?

- **A.** Sister-in-law  _(error: assumed a gender the statements do not fix)_
- **B.** Cannot be determined ✅
- **C.** Brother-in-law  _(error: assumed a gender the statements do not fix)_
- **D.** Brother  _(error: generation or in-law link misread)_

**Working**

1. L is the father of M.
2. M is the child of N.
3. N is the sister of P.
4. Gender not fixed for: M, P.
5. Possible answers: brother-in-law or sister-in-law — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-132 · L2 · medium · Relation with gender ambiguity · foundation

A is the parent of B. B is the brother of C. C is the wife of D. How is A related to D?

- **A.** Cannot be determined ✅
- **B.** Father-in-law  _(error: assumed a gender the statements do not fix)_
- **C.** Mother-in-law  _(error: assumed a gender the statements do not fix)_
- **D.** Father  _(error: generation or in-law link misread)_

**Working**

1. A is the parent of B.
2. B is the brother of C.
3. C is the wife of D.
4. Gender not fixed for: A, D.
5. Possible answers: father-in-law or mother-in-law — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-133 · L2 · medium · Relation with gender ambiguity · foundation

R is the son of S. S is the son of T. T is the mother of U. How is R related to U?

- **A.** Niece  _(error: gender of the person reversed)_
- **B.** Nephew ✅
- **C.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **D.** Son  _(error: generation or in-law link misread)_

**Working**

1. R is the son of S.
2. S is the son of T.
3. T is the mother of U.
4. Gender not fixed for: U — but the asked relation is the same either way.
5. Answer: nephew.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-134 · L2 · medium · Relation with gender ambiguity · foundation

B is the child of C. C is the mother of D. D is the husband of E. How is E related to B?

- **A.** Brother-in-law  _(error: gender of the person reversed)_
- **B.** Sister  _(error: generation or in-law link misread)_
- **C.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **D.** Sister-in-law ✅

**Working**

1. B is the child of C.
2. C is the mother of D.
3. D is the husband of E.
4. Gender not fixed for: B, E — but the asked relation is the same either way.
5. Answer: sister-in-law.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-135 · L2 · medium · Relation with gender ambiguity · foundation

L is the brother of M. M is the sister of N. N is the mother of P. How is L related to P?

- **A.** Maternal aunt  _(error: gender of the person reversed)_
- **B.** Paternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_
- **C.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **D.** Maternal uncle ✅

**Working**

1. L is the brother of M.
2. M is the sister of N.
3. N is the mother of P.
4. Gender not fixed for: P — but the asked relation is the same either way.
5. Answer: maternal uncle.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-136 · L2 · medium · Relation with gender ambiguity · foundation

A is the child of B. B is the brother of C. C is the wife of D. How is D related to A?

- **A.** Maternal uncle  _(error: wrong side of the family (paternal/maternal swapped))_
- **B.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **C.** Paternal aunt  _(error: gender of the person reversed)_
- **D.** Paternal uncle ✅

**Working**

1. A is the child of B.
2. B is the brother of C.
3. C is the wife of D.
4. Gender not fixed for: A, D — but the asked relation is the same either way.
5. Answer: paternal uncle.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-137 · L2 · medium · Relation with gender ambiguity · officer

R is the mother of S. S is the son of T. T is the sibling of U. How is R related to U?

- **A.** Sister-in-law ✅
- **B.** Sister  _(error: generation or in-law link misread)_
- **C.** Brother-in-law  _(error: gender of the person reversed)_
- **D.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_

**Working**

1. R is the mother of S.
2. S is the son of T.
3. T is the sibling of U.
4. Gender not fixed for: T, U — but the asked relation is the same either way.
5. Answer: sister-in-law.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-138 · L2 · medium · Relation with gender ambiguity · officer

B is the son of C. C is the child of D. D is the mother of E. How is B related to E?

- **A.** Nephew ✅
- **B.** Son  _(error: generation or in-law link misread)_
- **C.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **D.** Niece  _(error: gender of the person reversed)_

**Working**

1. B is the son of C.
2. C is the child of D.
3. D is the mother of E.
4. Gender not fixed for: C, E — but the asked relation is the same either way.
5. Answer: nephew.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-139 · L2 · medium · Relation with gender ambiguity · officer

L is the daughter of M. M is the sibling of N. N is the husband of P. How is L related to P?

- **A.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **B.** Daughter  _(error: generation or in-law link misread)_
- **C.** Niece ✅
- **D.** Nephew  _(error: gender of the person reversed)_

**Working**

1. L is the daughter of M.
2. M is the sibling of N.
3. N is the husband of P.
4. Gender not fixed for: M, P — but the asked relation is the same either way.
5. Answer: niece.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-140 · L2 · medium · Relation with gender ambiguity · officer

A is the mother of B. B is the brother of C. C is the mother of D. How is A related to D?

- **A.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **B.** Paternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_
- **C.** Maternal grandfather  _(error: gender of the person reversed)_
- **D.** Maternal grandmother ✅

**Working**

1. A is the mother of B.
2. B is the brother of C.
3. C is the mother of D.
4. Gender not fixed for: D — but the asked relation is the same either way.
5. Answer: maternal grandmother.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-141 · L3 · hard · Relation with gender ambiguity · officer

R is the wife of S. S is the son of T. T is the father of U. U is the parent of V. How is R related to V?

- **A.** Cannot be determined ✅
- **B.** Maternal uncle  _(error: gender of the person reversed)_
- **C.** Maternal aunt  _(error: assumed a gender the statements do not fix)_
- **D.** Paternal aunt  _(error: assumed a gender the statements do not fix)_

**Working**

1. R is the wife of S.
2. S is the son of T.
3. T is the father of U.
4. U is the parent of V.
5. Gender not fixed for: U, V.
6. Possible answers: maternal aunt or paternal aunt — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-142 · L3 · hard · Relation with gender ambiguity · officer

B is the brother of C. C is the brother of D. D is the parent of E. E is the sibling of G. How is G related to B?

- **A.** Son  _(error: generation or in-law link misread)_
- **B.** Nephew  _(error: assumed a gender the statements do not fix)_
- **C.** Niece  _(error: assumed a gender the statements do not fix)_
- **D.** Cannot be determined ✅

**Working**

1. B is the brother of C.
2. C is the brother of D.
3. D is the parent of E.
4. E is the sibling of G.
5. Gender not fixed for: D, E, G.
6. Possible answers: nephew or niece — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-143 · L3 · hard · Relation with gender ambiguity · officer

L is the sibling of M. M is the sibling of N. N is the father of P. P is the sister of Q. How is L related to Q?

- **A.** Paternal aunt  _(error: assumed a gender the statements do not fix)_
- **B.** Cannot be determined ✅
- **C.** Paternal uncle  _(error: assumed a gender the statements do not fix)_
- **D.** Maternal aunt  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. L is the sibling of M.
2. M is the sibling of N.
3. N is the father of P.
4. P is the sister of Q.
5. Gender not fixed for: L, M, Q.
6. Possible answers: paternal aunt or paternal uncle — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-144 · L3 · hard · Relation with gender ambiguity · officer

A is the daughter of B. B is the parent of C. C is the mother of D. D is the sibling of E. How is E related to A?

- **A.** Son  _(error: generation or in-law link misread)_
- **B.** Nephew  _(error: assumed a gender the statements do not fix)_
- **C.** Niece  _(error: assumed a gender the statements do not fix)_
- **D.** Cannot be determined ✅

**Working**

1. A is the daughter of B.
2. B is the parent of C.
3. C is the mother of D.
4. D is the sibling of E.
5. Gender not fixed for: B, D, E.
6. Possible answers: nephew or niece — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-145 · L3 · hard · Relation with gender ambiguity · officer

R is the sibling of S. S is the daughter of T. T is the son of U. U is the husband of V. How is V related to R?

- **A.** Paternal grandfather  _(error: gender of the person reversed)_
- **B.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **C.** Maternal grandmother  _(error: wrong side of the family (paternal/maternal swapped))_
- **D.** Paternal grandmother ✅

**Working**

1. R is the sibling of S.
2. S is the daughter of T.
3. T is the son of U.
4. U is the husband of V.
5. Gender not fixed for: R, V — but the asked relation is the same either way.
6. Answer: paternal grandmother.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-146 · L3 · hard · Relation with gender ambiguity · officer

B is the mother of C. C is the sibling of D. D is the sister of E. E is the child of G. How is B related to G?

- **A.** Husband  _(error: gender of the person reversed)_
- **B.** Wife ✅
- **C.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **D.** Sister-in-law  _(error: generation or in-law link misread)_

**Working**

1. B is the mother of C.
2. C is the sibling of D.
3. D is the sister of E.
4. E is the child of G.
5. Gender not fixed for: C, E, G — but the asked relation is the same either way.
6. Answer: wife.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-147 · L3 · hard · Relation with gender ambiguity · officer

L is the brother of M. M is the sibling of N. N is the brother of P. P is the wife of Q. How is Q related to L?

- **A.** Brother  _(error: generation or in-law link misread)_
- **B.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_
- **C.** Brother-in-law ✅
- **D.** Sister-in-law  _(error: gender of the person reversed)_

**Working**

1. L is the brother of M.
2. M is the sibling of N.
3. N is the brother of P.
4. P is the wife of Q.
5. Gender not fixed for: M, Q — but the asked relation is the same either way.
6. Answer: brother-in-law.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-148 · L3 · hard · Relation with gender ambiguity · officer

A is the sister of B. B is the daughter of C. C is the daughter of D. D is the parent of E. How is A related to E?

- **A.** Niece ✅
- **B.** Nephew  _(error: gender of the person reversed)_
- **C.** Daughter  _(error: generation or in-law link misread)_
- **D.** Cannot be determined  _(error: assumed the unknown gender changes the answer)_

**Working**

1. A is the sister of B.
2. B is the daughter of C.
3. C is the daughter of D.
4. D is the parent of E.
5. Gender not fixed for: D, E — but the asked relation is the same either way.
6. Answer: niece.

**Formula:** Check whether an unknown gender actually affects the asked relation  
**Trap:** An unknown gender elsewhere in the chain need not make the answer indeterminate.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-149 · L3 · hard · Relation with gender ambiguity · officer

W is the child of X. X is the father of Y. Y is the child of Z. Which one extra fact is enough to fix how W is related to Z?

- **A.** The gender of Y  _(error: that gender is already fixed or does not change the answer)_
- **B.** The gender of X  _(error: that gender is already fixed or does not change the answer)_
- **C.** The gender of W ✅
- **D.** The gender of Z  _(error: that gender is already fixed or does not change the answer)_

**Working**

1. W is the child of X.
2. X is the father of Y.
3. Y is the child of Z.
4. W could be the daughter / son of Z.
5. Only W's gender changes the answer; fixing it settles the relation.

**Formula:** Test each unknown gender for its effect on the asked relation  
**Trap:** Genders already given by words like brother or wife need no extra fact.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-150 · L3 · hard · Relation with gender ambiguity · officer

W is the child of X. X is the daughter of Y. Y is the wife of Z. Which one extra fact is enough to fix how W is related to Z?

- **A.** The gender of W ✅
- **B.** The gender of Y  _(error: that gender is already fixed or does not change the answer)_
- **C.** The gender of Z  _(error: that gender is already fixed or does not change the answer)_
- **D.** The gender of X  _(error: that gender is already fixed or does not change the answer)_

**Working**

1. W is the child of X.
2. X is the daughter of Y.
3. Y is the wife of Z.
4. W could be the granddaughter / grandson of Z.
5. Only W's gender changes the answer; fixing it settles the relation.

**Formula:** Test each unknown gender for its effect on the asked relation  
**Trap:** Genders already given by words like brother or wife need no extra fact.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-151 · L3 · hard · Relation with gender ambiguity · officer

W is the sibling of X. X is the brother of Y. Y is the daughter of Z. Which one extra fact is enough to fix how W is related to Z?

- **A.** The gender of W ✅
- **B.** The gender of Z  _(error: that gender is already fixed or does not change the answer)_
- **C.** The gender of Y  _(error: that gender is already fixed or does not change the answer)_
- **D.** The gender of X  _(error: that gender is already fixed or does not change the answer)_

**Working**

1. W is the sibling of X.
2. X is the brother of Y.
3. Y is the daughter of Z.
4. W could be the daughter / son of Z.
5. Only W's gender changes the answer; fixing it settles the relation.

**Formula:** Test each unknown gender for its effect on the asked relation  
**Trap:** Genders already given by words like brother or wife need no extra fact.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-152 · L3 · hard · Relation with gender ambiguity · officer

W is the daughter of X. X is the father of Y. Y is the parent of Z. Which one extra fact is enough to fix how W is related to Z?

- **A.** The gender of Y ✅
- **B.** The gender of W  _(error: that gender is already fixed or does not change the answer)_
- **C.** The gender of Z  _(error: that gender is already fixed or does not change the answer)_
- **D.** The gender of X  _(error: that gender is already fixed or does not change the answer)_

**Working**

1. W is the daughter of X.
2. X is the father of Y.
3. Y is the parent of Z.
4. W could be the maternal aunt / paternal aunt of Z.
5. Only Y's gender changes the answer; fixing it settles the relation.

**Formula:** Test each unknown gender for its effect on the asked relation  
**Trap:** Genders already given by words like brother or wife need no extra fact.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-153 · L3 · hard · Relation with gender ambiguity · officer

R is the child of S. S is the daughter of T. T is the mother of U. U is the daughter of V. V is the son of W. How is W related to R?

- **A.** Cannot be determined ✅
- **B.** Great-grandmother  _(error: assumed a gender the statements do not fix)_
- **C.** Grandfather  _(error: generation or in-law link misread)_
- **D.** Great-grandfather  _(error: assumed a gender the statements do not fix)_

**Working**

1. R is the child of S.
2. S is the daughter of T.
3. T is the mother of U.
4. U is the daughter of V.
5. V is the son of W.
6. Gender not fixed for: R, W.
7. Possible answers: great-grandfather or great-grandmother — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-154 · L3 · hard · Relation with gender ambiguity · officer

B is the mother of C. C is the daughter of D. D is the brother of E. E is the brother of G. G is the parent of H. How is B related to H?

- **A.** Maternal uncle  _(error: gender of the person reversed)_
- **B.** Cannot be determined ✅
- **C.** Paternal aunt  _(error: assumed a gender the statements do not fix)_
- **D.** Maternal aunt  _(error: assumed a gender the statements do not fix)_

**Working**

1. B is the mother of C.
2. C is the daughter of D.
3. D is the brother of E.
4. E is the brother of G.
5. G is the parent of H.
6. Gender not fixed for: G, H.
7. Possible answers: maternal aunt or paternal aunt — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-155 · L3 · hard · Relation with gender ambiguity · officer

L is the daughter of M. M is the daughter of N. N is the mother of P. P is the son of Q. Q is the child of R. How is R related to L?

- **A.** Great-grandmother  _(error: assumed a gender the statements do not fix)_
- **B.** Great-grandfather  _(error: assumed a gender the statements do not fix)_
- **C.** Grandfather  _(error: generation or in-law link misread)_
- **D.** Cannot be determined ✅

**Working**

1. L is the daughter of M.
2. M is the daughter of N.
3. N is the mother of P.
4. P is the son of Q.
5. Q is the child of R.
6. Gender not fixed for: Q, R.
7. Possible answers: great-grandfather or great-grandmother — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-156 · L3 · hard · Relation with gender ambiguity · officer

A is the parent of B. B is the mother of C. C is the daughter of D. D is the father of E. E is the sibling of F. How is A related to F?

- **A.** Maternal grandfather  _(error: assumed a gender the statements do not fix)_
- **B.** Maternal grandmother  _(error: assumed a gender the statements do not fix)_
- **C.** Cannot be determined ✅
- **D.** Paternal grandfather  _(error: wrong side of the family (paternal/maternal swapped))_

**Working**

1. A is the parent of B.
2. B is the mother of C.
3. C is the daughter of D.
4. D is the father of E.
5. E is the sibling of F.
6. Gender not fixed for: A, E, F.
7. Possible answers: maternal grandfather or maternal grandmother — so it cannot be determined.

**Formula:** Enumerate both genders of every person whose gender is not stated  
**Trap:** Do not assume a gender from a name or a letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-157 · L3 · hard · Relation with gender ambiguity · officer

W is the sibling of X. X is the daughter of Y. Y is the child of Z. Z is the daughter of V. Which one extra fact is enough to fix how W is related to V?

- **A.** The gender of Y  _(error: that gender is already fixed or does not change the answer)_
- **B.** The gender of W ✅
- **C.** The gender of Z  _(error: that gender is already fixed or does not change the answer)_
- **D.** The gender of X  _(error: that gender is already fixed or does not change the answer)_

**Working**

1. W is the sibling of X.
2. X is the daughter of Y.
3. Y is the child of Z.
4. Z is the daughter of V.
5. W could be the great-granddaughter / great-grandson of V.
6. Only W's gender changes the answer; fixing it settles the relation.

**Formula:** Test each unknown gender for its effect on the asked relation  
**Trap:** Genders already given by words like brother or wife need no extra fact.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-158 · L3 · hard · Relation with gender ambiguity · officer

W is the child of X. X is the father of Y. Y is the parent of Z. Z is the son of V. Which one extra fact is enough to fix how W is related to V?

- **A.** The gender of Y  _(error: that gender is already fixed or does not change the answer)_
- **B.** The gender of X  _(error: that gender is already fixed or does not change the answer)_
- **C.** The gender of W ✅
- **D.** The gender of Z  _(error: that gender is already fixed or does not change the answer)_

**Working**

1. W is the child of X.
2. X is the father of Y.
3. Y is the parent of Z.
4. Z is the son of V.
5. W could be the brother-in-law / sister-in-law of V.
6. Only W's gender changes the answer; fixing it settles the relation.

**Formula:** Test each unknown gender for its effect on the asked relation  
**Trap:** Genders already given by words like brother or wife need no extra fact.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-159 · L3 · hard · Relation with gender ambiguity · officer

W is the child of X. X is the son of Y. Y is the sibling of Z. Z is the son of V. Which one extra fact is enough to fix how W is related to V?

- **A.** The gender of W ✅
- **B.** The gender of Z  _(error: that gender is already fixed or does not change the answer)_
- **C.** The gender of Y  _(error: that gender is already fixed or does not change the answer)_
- **D.** The gender of X  _(error: that gender is already fixed or does not change the answer)_

**Working**

1. W is the child of X.
2. X is the son of Y.
3. Y is the sibling of Z.
4. Z is the son of V.
5. W could be the great-granddaughter / great-grandson of V.
6. Only W's gender changes the answer; fixing it settles the relation.

**Formula:** Test each unknown gender for its effect on the asked relation  
**Trap:** Genders already given by words like brother or wife need no extra fact.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## QRGBLD-160 · L3 · hard · Relation with gender ambiguity · officer

W is the parent of X. X is the mother of Y. Y is the father of Z. Z is the sister of V. Which one extra fact is enough to fix how W is related to V?

- **A.** The gender of X  _(error: that gender is already fixed or does not change the answer)_
- **B.** The gender of W ✅
- **C.** The gender of Y  _(error: that gender is already fixed or does not change the answer)_
- **D.** The gender of Z  _(error: that gender is already fixed or does not change the answer)_

**Working**

1. W is the parent of X.
2. X is the mother of Y.
3. Y is the father of Z.
4. Z is the sister of V.
5. W could be the great-grandfather / great-grandmother of V.
6. Only W's gender changes the answer; fixing it settles the relation.

**Formula:** Test each unknown gender for its effect on the asked relation  
**Trap:** Genders already given by words like brother or wife need no extra fact.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:
