# QRE-GIR-C — general-intelligence-reasoning — SME review sheet (65 Q)

Levels {'L1': 13, 'L2': 18, 'L3': 30, 'L4': 4} · key positions {'A': 17, 'D': 16, 'B': 16, 'C': 16} · microtopics covered 6/14
Status `ai_drafted` / `draft`. ⚠ = verify_fact (statute / rate / threshold — check against current official text).


---

## GRC-001 · L1 · easy · Venn diagram · foundation

In a class of 50 students, 28 play cricket, 22 play football and 9 play both. How many students play neither game?

- **A.** 9 ✅
- **B.** 18  _(error: subtracted the 9 who play both twice)_
- **C.** 41  _(error: gave the number who play at least one game)_
- **D.** 0  _(error: ignored the overlap of 9)_

**Working**

1. At least one game = 28 + 22 − 9 = 41.
2. Neither = 50 − 41 = 9.

**Formula:** n(A ∪ B) = n(A) + n(B) − n(A ∩ B)  
**Trap:** Those who play both are counted in both 28 and 22.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-002 · L1 · easy · Venn diagram · foundation

Of 80 employees in an office, 45 speak Tamil, 38 speak Telugu and 15 speak both. How many speak only Telugu?

- **A.** 30  _(error: gave those who speak only Tamil)_
- **B.** 12  _(error: gave those who speak neither)_
- **C.** 38  _(error: counted every Telugu speaker)_
- **D.** 23 ✅

**Working**

1. Only Telugu = 38 − 15 = 23.

**Formula:** Only B = n(B) − n(A ∩ B)  
**Trap:** “Only Telugu” excludes the 15 who also speak Tamil.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-003 · L2 · medium · Venn diagram · foundation

In a survey of 120 households, 70 own a car, 55 own a scooter and 20 own neither. How many households own both?

- **A.** 5  _(error: ignored the 20 households that own neither)_
- **B.** 25 ✅
- **C.** 45  _(error: gave car-only households)_
- **D.** 30  _(error: gave scooter-only households)_

**Working**

1. At least one = 120 − 20 = 100.
2. Both = 70 + 55 − 100 = 25.

**Formula:** n(A ∩ B) = n(A) + n(B) − n(A ∪ B)  
**Trap:** Remove the “neither” group before using the formula.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-004 · L1 · easy · Venn diagram · foundation

Which diagram best represents the relationship between the following classes?

Pens, Stationery, Furniture

- **A.** Pens inside Stationery, which is inside Furniture  _(error: draws a relation the classes do not have)_
- **B.** Pens inside Stationery; Furniture separate from both ✅
- **C.** Three separate circles with no overlap at all  _(error: draws a relation the classes do not have)_
- **D.** Three circles, each overlapping the other two  _(error: draws a relation the classes do not have)_

**Working**

1. Every pen is stationery, so Pens sits inside Stationery.
2. No furniture is stationery, so Furniture stands apart from both.

**Formula:** Settle each pair: one inside the other, partly overlapping, or separate  
**Trap:** Pens are stationery, never furniture; Furniture shares no member with either.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-005 · L2 · medium · Venn diagram · foundation

Which diagram best represents the relationship between the following classes?

Women, Doctors, Mothers

- **A.** Women, Doctors and Mothers as three separate circles  _(error: draws a relation the classes do not have)_
- **B.** Mothers inside Women; Doctors overlapping both ✅
- **C.** Doctors inside Women; Mothers overlapping both  _(error: draws a relation the classes do not have)_
- **D.** Mothers inside Women; Doctors separate from both  _(error: draws a relation the classes do not have)_

**Working**

1. Every mother is a woman, so Mothers sits inside Women.
2. Some doctors are women and some are mothers, but not all, so Doctors overlaps both.

**Formula:** Settle each pair: one inside the other, partly overlapping, or separate  
**Trap:** Doctors is not inside Women: men are doctors too.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-006 · L2 · medium · Venn diagram · officer

Which diagram best represents the relationship between the following classes?

Indians, Teachers, Engineers

- **A.** Three circles, each overlapping the other two ✅
- **B.** Teachers inside Indians; Engineers separate from both  _(error: draws a relation the classes do not have)_
- **C.** Engineers inside Teachers, which is inside Indians  _(error: draws a relation the classes do not have)_
- **D.** Teachers and Engineers inside Indians, not overlapping  _(error: draws a relation the classes do not have)_

**Working**

1. Some Indians are teachers and some are engineers; some teachers are engineers.
2. No class lies wholly inside another, so all three overlap.

**Formula:** Settle each pair: one inside the other, partly overlapping, or separate  
**Trap:** Not every teacher is Indian, so Teachers is not inside Indians.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-007 · L3 · hard · Venn diagram · officer

Which diagram best represents the relationship between the following classes?

Graduates, Singers, Postgraduates

- **A.** Graduates, Singers and Postgraduates all fully separate  _(error: draws a relation the classes do not have)_
- **B.** Singers inside Graduates; Postgraduates overlapping both  _(error: draws a relation the classes do not have)_
- **C.** Postgraduates inside Graduates; Singers overlapping both ✅
- **D.** Postgraduates inside Graduates; Singers overlapping Graduates only  _(error: draws a relation the classes do not have)_

**Working**

1. Every postgraduate is a graduate, so Postgraduates sits inside Graduates.
2. Some singers hold a postgraduate degree and some are not graduates, so Singers overlaps both.

**Formula:** Settle each pair: one inside the other, partly overlapping, or separate  
**Trap:** A singer can be a postgraduate, so Singers must touch Postgraduates too.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-008 · L3 · hard · Venn diagram · officer

Of 100 aspirants, 50 prepare for SSC, 45 for banking and 40 for railway exams. 18 prepare for SSC and banking, 15 for banking and railways, 12 for SSC and railways, and 6 for all three. How many prepare for none of the three?

- **A.** 4 ✅
- **B.** 10  _(error: left out the 6 who prepare for all three)_
- **C.** 63  _(error: gave those preparing for exactly one)_
- **D.** 16  _(error: subtracted the 6 instead of adding them back)_

**Working**

1. At least one = 50 + 45 + 40 − 18 − 15 − 12 + 6 = 96.
2. None = 100 − 96 = 4.

**Formula:** n(A ∪ B ∪ C) = ΣA − Σ(pairs) + n(all three)  
**Trap:** The triple overlap is removed three times by the pair terms, so it is added back once.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-009 · L3 · hard · Venn diagram · officer

In a housing society of 150 residents, 70 use the gym, 60 the pool and 55 the library. 25 use the gym and pool, 20 the pool and library, 22 the gym and library, and 10 use all three. How many residents use exactly one of the three facilities?

- **A.** 37  _(error: gave those using exactly two)_
- **B.** 128  _(error: gave those using at least one)_
- **C.** 91  _(error: added the 10 who use all three)_
- **D.** 81 ✅

**Working**

1. Gym only = 33, pool only = 25, library only = 23.
2. Exactly one = 33 + 25 + 23 = 81.

**Formula:** Only A = n(A) − n(A∩B) − n(A∩C) + n(A∩B∩C)  
**Trap:** Each pair figure includes the 10 who use all three.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-010 · L3 · hard · Venn diagram · officer

In a college of 200 students, 90 take Economics, 85 History and 70 Geography. 30 take Economics and History, 28 History and Geography, 26 Economics and Geography, and 12 take all three. How many take exactly two of these subjects?

- **A.** 48 ✅
- **B.** 72  _(error: removed the 12 only once)_
- **C.** 113  _(error: gave those taking exactly one)_
- **D.** 84  _(error: did not remove the 12 taking all three)_

**Working**

1. Exactly two = (30 + 28 + 26) − 3 × 12.
2. = 84 − 36 = 48.

**Formula:** Exactly two = Σ(pairs) − 3 × n(all three)  
**Trap:** Each of the three pair figures contains the 12 who take all three.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-011 · L3 · hard · Venn diagram · officer

In a town of 500 adults, 320 read newspaper A and 260 read newspaper B. At least how many adults must read both newspapers?

- **A.** 180  _(error: gave those who do not read A)_
- **B.** 80 ✅
- **C.** 240  _(error: gave those who do not read B)_
- **D.** 260  _(error: gave the most that can read both)_

**Working**

1. 320 + 260 = 580 exceeds 500.
2. The excess 80 must be counted in both.

**Formula:** Minimum overlap = n(A) + n(B) − total (if positive)  
**Trap:** The question asks for the least possible overlap, not the most.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-012 · L4 · hard · Venn diagram · officer

In a diagram, a circle stands for graduates, a square for government employees and a triangle for women. The figures overlap, and each number gives the people in one region:

| Region | People |
|---|---|
| Graduates only | 14 |
| Government employees only | 9 |
| Women only | 11 |
| Graduates and government employees, not women | 6 |
| Graduates and women, not government employees | 8 |
| Government employees and women, not graduates | 5 |
| All three | 4 |

How many graduates are there in all?

- **A.** 37  _(error: added a region outside the circle)_
- **B.** 14  _(error: gave graduates only)_
- **C.** 28  _(error: left out the 4 in all three)_
- **D.** 32 ✅

**Working**

1. Graduates = every region inside the circle.
2. 14 + 6 + 8 + 4 = 32.

**Formula:** Total of a class = sum of every region inside its figure  
**Trap:** The 4 in all three regions are graduates too.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-013 · L4 · hard · Venn diagram · officer

In a diagram, a circle stands for graduates, a square for government employees and a triangle for women. The figures overlap, and each number gives the people in one region:

| Region | People |
|---|---|
| Graduates only | 14 |
| Government employees only | 9 |
| Women only | 11 |
| Graduates and government employees, not women | 6 |
| Graduates and women, not government employees | 8 |
| Government employees and women, not graduates | 5 |
| All three | 4 |

How many women are graduates or government employees (or both)?

- **A.** 28  _(error: counted every woman, including women only)_
- **B.** 17 ✅
- **C.** 13  _(error: left out the 4 in all three)_
- **D.** 23  _(error: added graduates who are not women)_

**Working**

1. Women inside the circle or the square: 8 + 5 + 4.
2. = 17.

**Formula:** Count only the triangle regions that also lie in the circle or the square  
**Trap:** “Women only” (11) lies outside both other figures.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-014 · L4 · hard · Venn diagram · officer

In a diagram, a circle stands for graduates, a square for government employees and a triangle for women. The figures overlap, and each number gives the people in one region:

| Region | People |
|---|---|
| Graduates only | 14 |
| Government employees only | 9 |
| Women only | 11 |
| Graduates and government employees, not women | 6 |
| Graduates and women, not government employees | 8 |
| Government employees and women, not graduates | 5 |
| All three | 4 |

How many government employees are not women?

- **A.** 19  _(error: included the 4 in all three)_
- **B.** 15 ✅
- **C.** 9  _(error: gave government employees only)_
- **D.** 14  _(error: took the women region instead of the graduate one)_

**Working**

1. Square regions outside the triangle: 9 + 6.
2. = 15.

**Formula:** Inside one figure, outside another  
**Trap:** The all-three region lies inside the triangle, so it is excluded.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-015 · L4 · hard · Venn diagram · officer

In a diagram, a circle stands for graduates, a square for government employees and a triangle for women. The figures overlap, and each number gives the people in one region:

| Region | People |
|---|---|
| Graduates only | 14 |
| Government employees only | 9 |
| Women only | 11 |
| Graduates and government employees, not women | 6 |
| Graduates and women, not government employees | 8 |
| Government employees and women, not graduates | 5 |
| All three | 4 |

How many graduates are either government employees or women, but not both?

- **A.** 18  _(error: included the 4 who are both)_
- **B.** 14 ✅
- **C.** 28  _(error: added graduates only)_
- **D.** 6  _(error: counted government employees only)_

**Working**

1. Graduates in exactly one of square and triangle: 6 + 8.
2. = 14.

**Formula:** “Either … but not both” excludes the common region  
**Trap:** The 4 in all three are both, so they are excluded.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-016 · L1 · easy · Word building · foundation

Which of the following words can be formed using the letters of the word 'GOVERNMENT'? Each letter may be used only as many times as it appears.

- **A.** MENTOR ✅
- **B.** VENTURE  _(error: needs U (not in the word))_
- **C.** GARMENT  _(error: needs A (not in the word))_
- **D.** MONTH  _(error: needs H (not in the word))_

**Working**

1. MENTOR uses only letters available in GOVERNMENT.
2. Each other option needs a letter that is missing or used too often.

**Formula:** Compare letter counts: the word may not use a letter more often than the source  
**Trap:** A word that looks close may still need one letter the source lacks.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-017 · L1 · easy · Word building · foundation

Which of the following words cannot be formed using the letters of the word 'PARLIAMENT'? Each letter may be used only as many times as it appears.

- **A.** MENTAL  _(error: can be formed)_
- **B.** TRAIL  _(error: can be formed)_
- **C.** PARTNER ✅
- **D.** PLANET  _(error: can be formed)_

**Working**

1. PARTNER needs R (only 1 available).
2. Every other option can be formed.

**Formula:** Compare letter counts: the word may not use a letter more often than the source  
**Trap:** PARLIAMENT has only one R.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-018 · L2 · medium · Word building · foundation

Which of the following words can be formed using the letters of the word 'ADMINISTRATION'? Each letter may be used only as many times as it appears.

- **A.** MANDATORY  _(error: needs Y (not in the word))_
- **B.** DIRECTION  _(error: needs E (not in the word), C (not in the word))_
- **C.** STATION ✅
- **D.** INSTRUCTION  _(error: needs U (not in the word), C (not in the word))_

**Working**

1. STATION uses only letters available in ADMINISTRATION.
2. Each other option needs a letter that is missing or used too often.

**Formula:** Compare letter counts: the word may not use a letter more often than the source  
**Trap:** Long source words still lack some common letters, such as C, E and Y here.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-019 · L2 · medium · Word building · foundation

Which of the following words cannot be formed using the letters of the word 'ESTABLISHMENT'? Each letter may be used only as many times as it appears.

- **A.** STABLE  _(error: can be formed)_
- **B.** HAMLET  _(error: can be formed)_
- **C.** MANLINESS ✅
- **D.** TALENTS  _(error: can be formed)_

**Working**

1. MANLINESS needs N (only 1 available).
2. Every other option can be formed.

**Formula:** Compare letter counts: the word may not use a letter more often than the source  
**Trap:** ESTABLISHMENT has only one N.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-020 · L2 · medium · Word building · foundation

How many of the following words can be formed using the letters of the word 'CONVERSATION'? Each letter may be used only as many times as it appears.

1. RATIONS
2. SONATA
3. CONVERT
4. VACATION
5. NOTICES

- **A.** 2  _(error: rejected a word that can be formed)_
- **B.** 5  _(error: checked letters but not their counts)_
- **C.** 3 ✅
- **D.** 4  _(error: missed a repeated-letter shortfall)_

**Working**

1. Cannot be formed: SONATA (needs A (only 1 available)); VACATION (needs A (only 1 available)).
2. The other 3 can be formed.

**Formula:** Check each word's letter counts against the source  
**Trap:** CONVERSATION has only one A.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-021 · L3 · hard · Word building · officer

How many of the following words can be formed using the letters of the word 'DEMONSTRATION'? Each letter may be used only as many times as it appears.

1. MENTOR
2. ROTATION
3. MONSOON
4. DOMINATES
5. TORMENTS
6. STATIONED

- **A.** 4  _(error: rejected a word that can be formed)_
- **B.** 6  _(error: missed a repeated-letter shortfall)_
- **C.** 5 ✅
- **D.** 7  _(error: checked letters but not their counts)_

**Working**

1. Cannot be formed: MONSOON (needs O (only 2 available)).
2. The other 5 can be formed.

**Formula:** Check each word's letter counts against the source  
**Trap:** MONSOON needs three Os; DEMONSTRATION has two.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-022 · L3 · hard · Word building · officer

Which of the following words cannot be formed using the letters of the word 'RESPONSIBILITY'? Each letter may be used only as many times as it appears.

- **A.** SENSORY  _(error: can be formed)_
- **B.** PROSPERITY ✅
- **C.** POSSIBLY  _(error: can be formed)_
- **D.** RESPONSIBLY  _(error: can be formed)_

**Working**

1. PROSPERITY needs P (only 1 available), R (only 1 available).
2. Every other option can be formed.

**Formula:** Compare letter counts: the word may not use a letter more often than the source  
**Trap:** PROSPERITY needs two Ps and two Rs; RESPONSIBILITY has one of each.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-023 · L3 · hard · Word building · officer

In which option can every word be formed using the letters of the word 'ENCYCLOPAEDIA'? Each letter may be used only as many times as it appears in it.

- **A.** PLACED, CANOPY ✅
- **B.** POLICE, DANCER  _(error: DANCER needs R (not in the word))_
- **C.** PEACOCK, CANDLE  _(error: PEACOCK needs K (not in the word))_
- **D.** LEOPARD, CYCLE  _(error: LEOPARD needs R (not in the word))_

**Working**

1. PLACED, CANOPY: each word fits within the letters of ENCYCLOPAEDIA.
2. Every other option has one word that does not fit.

**Formula:** Check every word in the option, not just the first  
**Trap:** One unavailable letter (R or K) rules a pair out.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-024 · L3 · hard · Word building · officer

In which option can every word be formed using the letters of the word 'UNDERSTANDING'? Each letter may be used only as many times as it appears in it.

- **A.** INSTEAD, GRANITE, TRUSTING  _(error: TRUSTING needs T (only 1 available))_
- **B.** UNDERSTAND, DRINKS, SING  _(error: DRINKS needs K (not in the word))_
- **C.** GARDENS, DANGEROUS, STAND  _(error: DANGEROUS needs O (not in the word))_
- **D.** STRANGE, DURING, STANDING ✅

**Working**

1. STRANGE, DURING, STANDING: each word fits within the letters of UNDERSTANDING.
2. Every other option has one word that does not fit.

**Formula:** Check every word in the option, not just the first  
**Trap:** TRUSTING needs two Ts; UNDERSTANDING has one.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-025 · L3 · hard · Word building · officer

How many of the following words can be formed using the letters of the word 'CORPORATION'? Each letter may be used only as many times as it appears.

1. PORTION
2. CAPTION
3. PROTECTION
4. RATION
5. OPTION
6. CORONATION

- **A.** 4 ✅
- **B.** 3  _(error: rejected a word that can be formed)_
- **C.** 5  _(error: missed a repeated-letter shortfall)_
- **D.** 6  _(error: checked letters but not their counts)_

**Working**

1. Cannot be formed: PROTECTION (needs T (only 1 available), E (not in the word)); CORONATION (needs N (only 1 available)).
2. The other 4 can be formed.

**Formula:** Check each word's letter counts against the source  
**Trap:** PROTECTION needs an E; CORONATION needs two Ns, and CORPORATION has one.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-026 · L1 · easy · Indexing · foundation

The following words are arranged in dictionary order. Which item comes third?

1. Ledger
2. Leader
3. Legend
4. Lesson
5. Lever

- **A.** Leader  _(error: took the item in position 1)_
- **B.** Lesson  _(error: took the item in position 4)_
- **C.** Ledger  _(error: took the item in position 2)_
- **D.** Legend ✅

**Working**

1. Order: Leader → Ledger → Legend → Lesson → Lever.
2. Position 3 is Legend.

**Formula:** Compare letter by letter from the left; the first difference decides  
**Trap:** Lea- comes before Led-, which comes before Leg-.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-027 · L1 · easy · Indexing · foundation

The following words are arranged in dictionary order. Which item comes fifth?

1. Banner
2. Bangle
3. Banquet
4. Bandit
5. Banish

- **A.** Bangle  _(error: took the item in position 2)_
- **B.** Banquet ✅
- **C.** Banish  _(error: took the item in position 3)_
- **D.** Banner  _(error: took the item in position 4)_

**Working**

1. Order: Bandit → Bangle → Banish → Banner → Banquet.
2. Position 5 is Banquet.

**Formula:** Compare letter by letter from the left; the first difference decides  
**Trap:** All five share Ban-; the fourth letter decides.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-028 · L2 · medium · Indexing · foundation

Files are indexed by surname, and by first name when surnames are the same. Which item comes second?

1. Ravi Menon
2. Anita Mehta
3. Kiran Menon
4. Sunil Mehra
5. Divya Mehta

- **A.** Kiran Menon  _(error: took the item in position 4)_
- **B.** Divya Mehta  _(error: took the item in position 3)_
- **C.** Anita Mehta ✅
- **D.** Sunil Mehra  _(error: took the item in position 1)_

**Working**

1. Order: Sunil Mehra → Anita Mehta → Divya Mehta → Kiran Menon → Ravi Menon.
2. Position 2 is Anita Mehta.

**Formula:** Compare letter by letter from the left; the first difference decides  
**Trap:** Mehra comes before Mehta; the two Mehtas are then ordered by first name.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-029 · L2 · medium · Indexing · foundation

The following words are arranged in dictionary order. Which item comes third?

1. Precise
2. Prefect
3. Premier
4. Prelude
5. Prepare

- **A.** Premier  _(error: took the item in position 4)_
- **B.** Prefect  _(error: took the item in position 2)_
- **C.** Prelude ✅
- **D.** Precise  _(error: took the item in position 1)_

**Working**

1. Order: Precise → Prefect → Prelude → Premier → Prepare.
2. Position 3 is Prelude.

**Formula:** Compare letter by letter from the left; the first difference decides  
**Trap:** Pre- is common to all; compare the fourth letter.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-030 · L2 · medium · Indexing · foundation

Which sequence puts the following words in dictionary order?

1. Monsoon
2. Monitor
3. Monarch
4. Monument

- **A.** 3, 2, 1, 4 ✅
- **B.** 3, 1, 2, 4  _(error: swapped Monitor and Monsoon)_
- **C.** 2, 3, 1, 4  _(error: swapped Monarch and Monitor)_
- **D.** 3, 2, 4, 1  _(error: swapped Monsoon and Monument)_

**Working**

1. Dictionary order: Monarch → Monitor → Monsoon → Monument.
2. Sequence: 3, 2, 1, 4.

**Formula:** Compare letter by letter from the left; the first difference decides  
**Trap:** Monarch (a) comes before Monitor (i) and Monsoon (s).

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-031 · L3 · hard · Indexing · officer

Files are indexed by surname, then first name; titles such as Dr, Shri, Smt, Ms and Mr are ignored. Which item comes fourth?

1. Dr Arun Saxena
2. Smt Lata Sahni
3. Shri Mohan Saxena
4. Ms Rekha Sahu
5. Mr Vinod Sahni
6. Dr Meena Sachdev

- **A.** Dr Arun Saxena  _(error: took the item in position 5)_
- **B.** Ms Rekha Sahu ✅
- **C.** Mr Vinod Sahni  _(error: took the item in position 3)_
- **D.** Smt Lata Sahni  _(error: took the item in position 2)_

**Working**

1. Order: Dr Meena Sachdev → Smt Lata Sahni → Mr Vinod Sahni → Ms Rekha Sahu → Dr Arun Saxena → Shri Mohan Saxena.
2. Position 4 is Ms Rekha Sahu.

**Formula:** Compare letter by letter from the left; the first difference decides  
**Trap:** Sahni and Sahu differ at the fourth letter: n comes before u.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-032 · L3 · hard · Indexing · officer

Company files are indexed letter by letter, ignoring spaces and symbols. Which item comes second?

1. New Delhi Traders
2. Newark Steels
3. New Age Prints
4. Newton & Co

- **A.** Newton & Co  _(error: took the item in position 4)_
- **B.** New Delhi Traders  _(error: took the item in position 3)_
- **C.** Newark Steels ✅
- **D.** New Age Prints  _(error: took the item in position 1)_

**Working**

1. Order: New Age Prints → Newark Steels → New Delhi Traders → Newton & Co.
2. Position 2 is Newark Steels.

**Formula:** Compare letter by letter from the left; the first difference decides  
**Trap:** Word-by-word filing would put Newark third; letter-by-letter puts it second.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-033 · L3 · hard · Indexing · officer

If the following words are arranged in dictionary order, how many of them stay in the same position?

1. Cascade
2. Cashier
3. Castle
4. Casement
5. Casual
6. Catalyst

- **A.** 3 ✅
- **B.** 4  _(error: counted a word that moves)_
- **C.** 5  _(error: counted two words that move)_
- **D.** 2  _(error: missed a word that stays)_

**Working**

1. Order: Cascade → Casement → Cashier → Castle → Casual → Catalyst.
2. Unmoved: Cascade, Casual, Catalyst.

**Formula:** Arrange first, then compare position by position  
**Trap:** Casement comes before Cashier: e comes before h.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-034 · L3 · hard · Indexing · officer

The following words are arranged in reverse dictionary order (Z to A). Which item comes third?

1. Terminal
2. Terrain
3. Tertiary
4. Termite
5. Terrace
6. Territory

- **A.** Tertiary  _(error: took the item in position 1)_
- **B.** Terrain ✅
- **C.** Terrace  _(error: took the item in position 4)_
- **D.** Territory  _(error: took the item in position 2)_

**Working**

1. Order: Tertiary → Territory → Terrain → Terrace → Termite → Terminal.
2. Position 3 is Terrain.

**Formula:** Compare letter by letter from the left; the first difference decides  
**Trap:** Reverse order starts from the end of the dictionary.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-035 · L3 · hard · Indexing · officer

Which sequence puts the following words in dictionary order?

1. Granular
2. Granite
3. Grandeur
4. Grantee
5. Grandson

- **A.** 3, 2, 5, 4, 1  _(error: swapped Grandson and Granite)_
- **B.** 5, 3, 2, 4, 1  _(error: swapped Grandeur and Grandson)_
- **C.** 3, 5, 4, 2, 1  _(error: swapped Granite and Grantee)_
- **D.** 3, 5, 2, 4, 1 ✅

**Working**

1. Dictionary order: Grandeur → Grandson → Granite → Grantee → Granular.
2. Sequence: 3, 5, 2, 4, 1.

**Formula:** Compare letter by letter from the left; the first difference decides  
**Trap:** Grand- words come before Grani-, Granu- and Grant-.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-036 · L1 · easy · Address matching · foundation

Which option is exactly the same as the given address?

**14/3, Laxmi Nagar, Pune 411027**

- **A.** 14/3, Laxmi Nagar, Pune 411027 ✅
- **B.** 14/3, Lakshmi Nagar, Pune 411027  _(error: differs from the original near character 9)_
- **C.** 14/3, Laxmi Nagar, Pune 411072  _(error: differs from the original near character 29)_
- **D.** 41/3, Laxmi Nagar, Pune 411027  _(error: differs from the original near character 1)_

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** Swapped digits in a PIN code are easy to miss.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-037 · L1 · easy · Address matching · foundation

Which option is exactly the same as the given address?

**B-207, Sector 15, Noida 201301**

- **A.** B-207, Sector 15, Noida 201301 ✅
- **B.** B-207, Sector 15, Noida 201310  _(error: differs from the original near character 29)_
- **C.** B-207, Sector 51, Noida 201301  _(error: differs from the original near character 15)_
- **D.** B-270, Sector 15, Noida 201301  _(error: differs from the original near character 4)_

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** Check the house number as closely as the PIN.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-038 · L2 · medium · Address matching · foundation

Which option is exactly the same as the given address?

**56, Gandhi Road, Shivaji Park, Kolhapur 416012**

- **A.** 56, Gandhi Road, Shivaji Park, Kolhapur 416012 ✅
- **B.** 56, Gandhi Raod, Shivaji Park, Kolhapur 416012  _(error: differs from the original near character 13)_
- **C.** 56, Gandhi Road, Shivajee Park, Kolhapur 416012  _(error: differs from the original near character 24)_
- **D.** 56, Gandhi Road, Shivaji Park, Kolhapur 416021  _(error: differs from the original near character 45)_

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** Transposed letters (Raod) read as correct at a glance.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-039 · L2 · medium · Address matching · foundation

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | 12, MG Road, Indore 452001 | 12, MG Road, Indore 452001 |
| 2 | 7/B, Civil Lines, Agra 282002 | 7/B, Civil Line, Agra 282002 |
| 3 | 33, Lake View, Bhopal 462003 | 33, Lake View, Bhopal 462003 |
| 4 | 9, Park Street, Ranchi 834001 | 9, Park Street, Ranchi 834010 |

In how many rows are the two addresses exactly the same?

- **A.** 2 ✅
- **B.** 3  _(error: missed one difference)_
- **C.** 4  _(error: missed two differences)_
- **D.** 1  _(error: missed one identical row)_

**Working**

1. Rows that qualify: 1, 3.
2. Count = 2.

**Formula:** Compare each pair field by field  
**Trap:** A dropped final letter (Lines/Line) is a difference.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-040 · L2 · medium · Address matching · foundation

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | C-14, Vasant Kunj, Delhi 110070 | C-14, Vasant Kunj, Delhi 110070 |
| 2 | 21, Rajpur Road, Dehradun 248001 | 12, Rajpur Road, Dehradun 248001 |
| 3 | 4, Hill Top, Shimla 171001 | 4, Hill Top, Shimla 171001 |
| 4 | 88, Station Road, Kota 324002 | 88, Station Road, Kota 324002 |

In how many rows are the two addresses exactly the same?

- **A.** 5  _(error: missed two differences)_
- **B.** 3 ✅
- **C.** 4  _(error: missed one difference)_
- **D.** 2  _(error: missed one identical row)_

**Working**

1. Rows that qualify: 1, 3, 4.
2. Count = 3.

**Formula:** Compare each pair field by field  
**Trap:** A reversed house number (21/12) is a difference.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-041 · L3 · hard · Address matching · officer

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | 17, Nehru Nagar, Jaipur 302016 | 17, Nehru Nagar, Jaipur 302016 |
| 2 | 5/A, Ring Road, Surat 395002 | 5/A, Ring Road, Surat 395020 |
| 3 | 230, Model Town, Ludhiana 141002 | 230, Model Town, Ludhiana 141002 |
| 4 | 61, Temple Street, Madurai 625001 | 61, Temple Street, Madurai 625001 |
| 5 | 3, Beach Road, Vizag 530002 | 3, Beach Raod, Vizag 530002 |
| 6 | 44, Fort Area, Jodhpur 342001 | 44, Fort Area, Jodhpur 342001 |

In how many rows are the two addresses exactly the same?

- **A.** 5  _(error: missed one difference)_
- **B.** 3  _(error: missed one identical row)_
- **C.** 6  _(error: missed two differences)_
- **D.** 4 ✅

**Working**

1. Rows that qualify: 1, 3, 4, 6.
2. Count = 4.

**Formula:** Compare each pair field by field  
**Trap:** Raod and 395020 each make a row differ.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-042 · L3 · hard · Address matching · officer

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | 18, Canal Road, Patna 800001 | 18, Canal Road, Patna 800010 |
| 2 | 9/2, Mall Road, Kanpur 208001 | 9/2, Mall Road, Kanpur 208001 |
| 3 | 75, Old Market, Cuttack 753002 | 57, Old Market, Cuttack 753002 |
| 4 | 2, River Side, Nashik 422001 | 2, River Side, Nashik 422100 |
| 5 | 60, Gold Lane, Thrissur 680001 | 60, Gold Lane, Thrisur 680001 |

In how many rows is the PIN code the only difference between the two addresses?

- **A.** 2 ✅
- **B.** 4  _(error: missed two differences)_
- **C.** 1  _(error: missed one PIN-only row)_
- **D.** 3  _(error: missed one difference)_

**Working**

1. Rows that qualify: 1, 4.
2. Count = 2.

**Formula:** Compare each pair field by field  
**Trap:** Rows that also differ in the house number or the spelling do not count.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-043 · L3 · hard · Address matching · officer

Which option is exactly the same as the given address?

**Flat 3C, Shanti Apartments, 112 Residency Road, Bengaluru 560025**

- **A.** Flat 3C, Shanti Apartments, 121 Residency Road, Bengaluru 560025  _(error: differs from the original near character 30)_
- **B.** Flat 3C, Shanti Apartments, 112 Residency Road, Bengaluru 560052  _(error: differs from the original near character 63)_
- **C.** Flat 3C, Shanti Apartment, 112 Residency Road, Bengaluru 560025  _(error: differs from the original near character 26)_
- **D.** Flat 3C, Shanti Apartments, 112 Residency Road, Bengaluru 560025 ✅

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** Long addresses hide a single dropped letter or swapped digit.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-044 · L3 · hard · Address matching · officer

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | 27, Ashok Vihar, Delhi 110052 | 27, Ashok Vihar, Delhi 110052 |
| 2 | 14, Lal Bagh, Lucknow 226001 | 14, Lal Bag, Lucknow 226001 |
| 3 | 8, Hazratganj, Lucknow 226001 | 8, Hazratganj, Lucknow 226001 |
| 4 | 101, Salt Lake, Kolkata 700091 | 101, Salt Lake, Kolkata 700091 |
| 5 | 36, Anna Salai, Chennai 600002 | 36, Anna Salai, Chennai 600020 |
| 6 | 5, Marine Drive, Kochi 682031 | 5, Marine Drive, Kochi 682031 |
| 7 | 72, Jail Road, Nagpur 440001 | 27, Jail Road, Nagpur 440001 |

In how many rows are the two addresses not exactly the same?

- **A.** 4  _(error: missed one difference)_
- **B.** 3 ✅
- **C.** 2  _(error: missed one differing row)_
- **D.** 5  _(error: missed two differences)_

**Working**

1. Rows that qualify: 2, 5, 7.
2. Count = 3.

**Formula:** Compare each pair field by field  
**Trap:** Count the rows that differ, not those that match.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-045 · L3 · hard · Address matching · officer

Which option is exactly the same as the given address?

**Plot 19, Phase II, Industrial Area, Mohali, Punjab 160055**

- **A.** Plot 19, Phase II, Industrial Area, Mohali, Punjab 160555  _(error: differs from the original near character 55)_
- **B.** Plot 19, Phase III, Industrial Area, Mohali, Punjab 160055  _(error: differs from the original near character 18)_
- **C.** Plot 19, Phase II, Industrial Area, Mohali, Punjab 160055 ✅
- **D.** Plot 91, Phase II, Industrial Area, Mohali, Punjab 160055  _(error: differs from the original near character 6)_

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** An extra I in a Roman numeral changes the address.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-046 · L1 · easy · Date and city matching · foundation

Which option is exactly the same as the given record?

**17-08-2021 Thiruvananthapuram**

- **A.** 17-08-2012 Thiruvananthapuram  _(error: differs from the original near character 9)_
- **B.** 17-08-2021 Thiruvanathapuram  _(error: differs from the original near character 21)_
- **C.** 71-08-2021 Thiruvananthapuram  _(error: differs from the original near character 1)_
- **D.** 17-08-2021 Thiruvananthapuram ✅

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** Long city names lose a letter easily.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-047 · L1 · easy · Date and city matching · foundation

Which option is exactly the same as the given record?

**03-11-2019 Bhubaneswar**

- **A.** 30-11-2019 Bhubaneswar  _(error: differs from the original near character 1)_
- **B.** 03-11-2019 Bhubaneshwar  _(error: differs from the original near character 20)_
- **C.** 03-11-2018 Bhubaneswar  _(error: differs from the original near character 10)_
- **D.** 03-11-2019 Bhubaneswar ✅

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** Bhubaneswar and Bhubaneshwar are different spellings for this task.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-048 · L2 · medium · Date and city matching · foundation

Which option is exactly the same as the given record?

**29-02-2024 Visakhapatnam**

- **A.** 29-20-2024 Visakhapatnam  _(error: differs from the original near character 4)_
- **B.** 29-02-2024 Vishakhapatnam  _(error: differs from the original near character 15)_
- **C.** 29-02-2024 Visakhapatnam ✅
- **D.** 29-02-2042 Visakhapatnam  _(error: differs from the original near character 9)_

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** An impossible date is still just a different string here.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-049 · L2 · medium · Date and city matching · foundation

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | 12-05-2020 Mysuru | 12-05-2020 Mysuru |
| 2 | 08-09-2018 Guwahati | 08-09-2018 Guwahati |
| 3 | 21-01-2022 Varanasi | 12-01-2022 Varanasi |
| 4 | 30-06-2017 Amritsar | 30-06-2017 Amritsar |

In how many rows do both the date and the city match exactly?

- **A.** 2  _(error: missed one matching row)_
- **B.** 3 ✅
- **C.** 5  _(error: missed two differences)_
- **D.** 4  _(error: missed one difference)_

**Working**

1. Rows that qualify: 1, 2, 4.
2. Count = 3.

**Formula:** Compare each pair field by field  
**Trap:** 21 and 12 swap the day digits.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-050 · L2 · medium · Date and city matching · foundation

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | 05-04-2016 Raipur | 05-04-2016 Raipur |
| 2 | 14-12-2020 Shillong | 14-12-2020 Shilong |
| 3 | 09-07-2019 Udaipur | 09-07-2019 Udaipur |
| 4 | 26-10-2021 Gwalior | 26-01-2021 Gwalior |

In how many rows do both the date and the city match exactly?

- **A.** 2 ✅
- **B.** 1  _(error: missed one matching row)_
- **C.** 3  _(error: missed one difference)_
- **D.** 4  _(error: missed two differences)_

**Working**

1. Rows that qualify: 1, 3.
2. Count = 2.

**Formula:** Compare each pair field by field  
**Trap:** Shilong drops an L; 10 and 01 differ.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-051 · L3 · hard · Date and city matching · officer

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | 11-03-2015 Puducherry | 11-03-2015 Puducherry |
| 2 | 27-08-2019 Tiruchirappalli | 27-08-2019 Tiruchirapalli |
| 3 | 02-12-2021 Chandigarh | 20-12-2021 Chandigarh |
| 4 | 16-06-2018 Aurangabad | 16-06-2018 Aurangabad |
| 5 | 31-01-2020 Jamshedpur | 31-01-2020 Jamshedpur |
| 6 | 19-09-2017 Vijayawada | 19-09-2017 Vijaywada |

In how many rows do both the date and the city match exactly?

- **A.** 5  _(error: missed two differences)_
- **B.** 4  _(error: missed one difference)_
- **C.** 3 ✅
- **D.** 2  _(error: missed one matching row)_

**Working**

1. Rows that qualify: 1, 4, 5.
2. Count = 3.

**Formula:** Compare each pair field by field  
**Trap:** Long South Indian city names often drop one letter in the copy.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-052 · L3 · hard · Date and city matching · officer

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | 04-05-2022 Dhanbad | 04-05-2022 Dhanbad |
| 2 | 18-11-2016 Bareilly | 18-11-2016 Bareily |
| 3 | 23-07-2019 Kozhikode | 23-07-2091 Kozhikode |
| 4 | 10-10-2020 Siliguri | 01-10-2020 Siliguri |
| 5 | 07-02-2018 Jabalpur | 07-02-2018 Jabalpur |
| 6 | 15-08-2021 Imphal | 15-08-2012 Imphal |

In how many rows is the date the only difference?

- **A.** 2  _(error: missed one date-only row)_
- **B.** 3 ✅
- **C.** 5  _(error: missed two differences)_
- **D.** 4  _(error: missed one difference)_

**Working**

1. Rows that qualify: 3, 4, 6.
2. Count = 3.

**Formula:** Compare each pair field by field  
**Trap:** Bareily differs in the city, so that row does not count.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-053 · L3 · hard · Date and city matching · officer

Which option is exactly the same as the given record?

**14-11-2023 Thiruvananthapuram (Kerala)**

- **A.** 14-11-2023 Thiruvananthapuram (Kerela)  _(error: differs from the original near character 35)_
- **B.** 14-11-2023 Thiruvananthapuram (Kerala) ✅
- **C.** 14-11-2032 Thiruvananthapuram (Kerala)  _(error: differs from the original near character 9)_
- **D.** 14-11-2023 Thiruvanantapuram (Kerala)  _(error: differs from the original near character 23)_

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** The bracketed state name is part of the record too.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-054 · L3 · hard · Date and city matching · officer

Compare the entries in List I and List II.

| # | List I | List II |
|---|---|---|
| 1 | 06-06-2016 Ahmedabad | 06-06-2016 Ahmadabad |
| 2 | 13-03-2019 Gangtok | 13-03-2019 Gangtok |
| 3 | 28-02-2021 Belagavi | 28-02-2021 Belagavi |
| 4 | 09-12-2017 Panaji | 09-12-2017 Panaji |
| 5 | 22-04-2020 Agartala | 22-04-2020 Agartala |
| 6 | 01-09-2018 Kohima | 10-09-2018 Kohima |
| 7 | 17-05-2022 Aizawl | 17-05-2022 Aizawl |

In how many rows do the two records differ?

- **A.** 4  _(error: missed two differences)_
- **B.** 3  _(error: missed one difference)_
- **C.** 2 ✅
- **D.** 1  _(error: missed one differing row)_

**Working**

1. Rows that qualify: 1, 6.
2. Count = 2.

**Formula:** Compare each pair field by field  
**Trap:** Count the rows that differ, not those that match.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-055 · L3 · hard · Date and city matching · officer

Which option is exactly the same as the given record?

**Exam held on 08-10-2023 at Navi Mumbai, Centre 0417**

- **A.** Exam held on 08-10-2023 at New Mumbai, Centre 0417  _(error: differs from the original near character 29)_
- **B.** Exam held on 08-10-2023 at Navi Mumbai, Centre 0471  _(error: differs from the original near character 50)_
- **C.** Exam held on 08-01-2023 at Navi Mumbai, Centre 0417  _(error: differs from the original near character 17)_
- **D.** Exam held on 08-10-2023 at Navi Mumbai, Centre 0417 ✅

**Working**

1. Compare each option character by character with the original.
2. Only one option has no difference.

**Formula:** Check digits, spelling and punctuation in order  
**Trap:** A centre number is as exact as the date.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-056 · L1 · easy · Code and roll-number classification · foundation

Roll numbers are placed in groups as follows:
- **Group P:** begins with 3 and ends with an odd digit;
- **Group Q:** begins with 3 and ends with an even digit;
- **Group R:** does not begin with 3, and its digit sum is even;
- **Group S:** does not begin with 3, and its digit sum is odd.

Which group does roll number **36418** belong to?

- **A.** Group S  _(error: applied the wrong condition)_
- **B.** Group P  _(error: applied the wrong condition)_
- **C.** Group Q ✅
- **D.** Group R  _(error: applied the wrong condition)_

**Working**

1. 36418 begins with 3 and ends with 8.
2. So it is in Group Q.

**Formula:** Test the first digit before anything else  
**Trap:** Begins with 3, so only the last digit matters: 8 is even.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-057 · L1 · easy · Code and roll-number classification · foundation

Roll numbers are placed in groups as follows:
- **Group P:** begins with 3 and ends with an odd digit;
- **Group Q:** begins with 3 and ends with an even digit;
- **Group R:** does not begin with 3, and its digit sum is even;
- **Group S:** does not begin with 3, and its digit sum is odd.

Which group does roll number **52734** belong to?

- **A.** Group Q  _(error: applied the wrong condition)_
- **B.** Group P  _(error: applied the wrong condition)_
- **C.** Group R  _(error: applied the wrong condition)_
- **D.** Group S ✅

**Working**

1. 52734 does not begin with 3; digit sum = 21 (odd).
2. So it is in Group S.

**Formula:** Test the first digit before anything else  
**Trap:** 5 + 2 + 7 + 3 + 4 = 21 is odd.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-058 · L2 · medium · Code and roll-number classification · foundation

Roll numbers are placed in groups as follows:
- **Group P:** begins with 3 and ends with an odd digit;
- **Group Q:** begins with 3 and ends with an even digit;
- **Group R:** does not begin with 3, and its digit sum is even;
- **Group S:** does not begin with 3, and its digit sum is odd.

Which group does roll number **83165** belong to?

- **A.** Group P  _(error: applied the wrong condition)_
- **B.** Group Q  _(error: applied the wrong condition)_
- **C.** Group S ✅
- **D.** Group R  _(error: applied the wrong condition)_

**Working**

1. 83165 does not begin with 3; digit sum = 23 (odd).
2. So it is in Group S.

**Formula:** Test the first digit before anything else  
**Trap:** It does not begin with 3; ignore the 3 in the second place.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-059 · L2 · medium · Code and roll-number classification · foundation

Roll numbers are placed in groups as follows:
- **Group P:** begins with 3 and ends with an odd digit;
- **Group Q:** begins with 3 and ends with an even digit;
- **Group R:** does not begin with 3, and its digit sum is even;
- **Group S:** does not begin with 3, and its digit sum is odd.

Which group does roll number **31907** belong to?

- **A.** Group R  _(error: applied the wrong condition)_
- **B.** Group S  _(error: applied the wrong condition)_
- **C.** Group Q  _(error: applied the wrong condition)_
- **D.** Group P ✅

**Working**

1. 31907 begins with 3 and ends with 7.
2. So it is in Group P.

**Formula:** Test the first digit before anything else  
**Trap:** Begins with 3 and ends with 7, an odd digit.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-060 · L2 · medium · Code and roll-number classification · foundation

Roll numbers are placed in groups as follows:
- **Group P:** begins with 3 and ends with an odd digit;
- **Group Q:** begins with 3 and ends with an even digit;
- **Group R:** does not begin with 3, and its digit sum is even;
- **Group S:** does not begin with 3, and its digit sum is odd.

How many of these roll numbers belong to Group Q?

35217, 42618, 30554, 71023, 38291, 64400

- **A.** 0  _(error: missed one)_
- **B.** 3  _(error: used the wrong test for one condition)_
- **C.** 1 ✅
- **D.** 2  _(error: counted a number from another group)_

**Working**

1. In Group Q: 30554.
2. Count = 1.

**Formula:** Apply every condition of the group to each number  
**Trap:** Group Q needs both a leading 3 and an even last digit.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-061 · L3 · hard · Code and roll-number classification · officer

Candidates are coded as follows:
- **Group X:** roll number has 6 digits, begins with 7, and its last two digits form a number divisible by 4;
- **Group Y:** roll number has 6 digits, begins with 7, and fails the divisibility test;
- **Group Z:** roll number has 6 digits and does not begin with 7;
- **Rejected:** roll number does not have 6 digits.

How many of these roll numbers belong to Group X?

712348, 703315, 79412, 528836, 760000, 7841232, 744458

- **A.** 4  _(error: used the wrong test for one condition)_
- **B.** 3  _(error: counted a number from another group)_
- **C.** 1  _(error: missed one)_
- **D.** 2 ✅

**Working**

1. In Group X: 712348, 760000.
2. Count = 2.

**Formula:** Apply every condition of the group to each number  
**Trap:** A 5- or 7-digit roll number is rejected before any other test.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-062 · L3 · hard · Code and roll-number classification · officer

Candidates are coded as follows:
- **Group X:** roll number has 6 digits, begins with 7, and its last two digits form a number divisible by 4;
- **Group Y:** roll number has 6 digits, begins with 7, and fails the divisibility test;
- **Group Z:** roll number has 6 digits and does not begin with 7;
- **Rejected:** roll number does not have 6 digits.

How many of these roll numbers belong to Group Y?

736522, 71818, 917344, 700150, 758891, 7066604, 744426

- **A.** 4 ✅
- **B.** 6  _(error: used the wrong test for one condition)_
- **C.** 5  _(error: counted a number from another group)_
- **D.** 3  _(error: missed one)_

**Working**

1. In Group Y: 736522, 700150, 758891, 744426.
2. Count = 4.

**Formula:** Apply every condition of the group to each number  
**Trap:** 50 is not divisible by 4, so 700150 is in Group Y.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-063 · L3 · hard · Code and roll-number classification · officer

A candidate's code is formed from: the first two letters of the surname, then the first letter of the exam city, then the last two digits of the year of birth, then the last three digits of the roll number (letters in capitals).

What is the code for **Ritu Malhotra**, born in 1998, writing the exam in Guwahati, roll number 4417263?

- **A.** MAG19263  _(error: took the first two digits of the year)_
- **B.** RIG98263  _(error: took the first name, not the surname)_
- **C.** MAG98441  _(error: took the first three digits of the roll number)_
- **D.** MAG98263 ✅

**Working**

1. MA + G + 98 + 263 = MAG98263.

**Formula:** Take each part in the stated order  
**Trap:** Use the surname (Malhotra), not the first name.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-064 · L3 · hard · Code and roll-number classification · officer

A candidate's code is formed from: the first two letters of the surname, then the first letter of the exam city, then the last two digits of the year of birth, then the last three digits of the roll number (letters in capitals).

What is the code for **Farhan Qureshi**, born in 2001, writing the exam in Lucknow, roll number 5590148?

- **A.** QUL01148 ✅
- **B.** QUL20148  _(error: took the first two digits of the year)_
- **C.** FAL01148  _(error: took the first name, not the surname)_
- **D.** QUL01559  _(error: took the first three digits of the roll number)_

**Working**

1. QU + L + 01 + 148 = QUL01148.

**Formula:** Take each part in the stated order  
**Trap:** The year part is 01, keeping the leading zero.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:


---

## GRC-065 · L3 · hard · Code and roll-number classification · officer

Roll numbers are placed in groups as follows:
- **Group P:** begins with 3 and ends with an odd digit;
- **Group Q:** begins with 3 and ends with an even digit;
- **Group R:** does not begin with 3, and its digit sum is even;
- **Group S:** does not begin with 3, and its digit sum is odd.

How many of these roll numbers belong to Group S?

31842, 60755, 39990, 24618, 88231, 30001, 57319

- **A.** 4  _(error: counted a number from another group)_
- **B.** 2  _(error: missed one)_
- **C.** 5  _(error: used the wrong test for one condition)_
- **D.** 3 ✅

**Working**

1. In Group S: 60755, 24618, 57319.
2. Count = 3.

**Formula:** Apply every condition of the group to each number  
**Trap:** Group S needs an odd digit sum and a first digit other than 3.

**Reviewer:** ☐ key ☐ stem ☐ distractors ☐ level ☐ fact — notes:
