# FACT-NET-1 — fact-check of QRE-TRA-A (UGC NET Paper 1) — REVIEW

Scope: the 86 items listed in `QRE-TRA-A.REVIEW.md`, plus 4 more found in the sweep (TRA-046, 131, 138 and 164): 90 in all. Every verdict, with its source URL and the section relied on, is in `FACT-NET-1.verdicts.csv`. Items with no factual claim were left alone.

## Verdict counts

| Verdict | Items |
|---|---:|
| CONFIRMED | 47 |
| CONFIRMED-CONCEPT | 18 (16 computed arithmetic keys, TRA-002, TRA-146) |
| FIXED | 19 |
| DROPPED | 6 |

## FIXED: keyed fact before → after

| Item | Before | After | Source |
|---|---|---|---|
| TRA-001 | Distractor "Autonomous level :: is not one of the three standard levels" | "Sensorimotor level :: is a Piagetian stage". Key Memory level is unchanged. | NTA UGC NET 2021 paper: "Autonomous development level" appears as an option |
| TRA-004 | Distractor "Synthesis :: original-version category", plus a claim about the original taxonomy | "Understand :: four levels below the highest". Key Create is unchanged. | UGC, *Evaluation Reforms in HEIs*, Appendix 2 |
| TRA-006 | Explanation: "they want to know why something should be learnt" | Explanation follows the sourced Knowles assumptions (orientation, intrinsic motivation). Key is unchanged. | UGC e-PG Pathshala, *Pedagogy and Andragogy* |
| TRA-101 | "Bhatta Mimamsa **and Advaita** accept six pramanas…" | "Bhatta Mimamsa accepts…". Key arthapatti, anupalabdhi is unchanged. | SEP, *Epistemology in Classical Indian Philosophy* §7.2–7.3 |
| TRA-105 | Absence known by anupalabdhi "in **Advaita Vedanta**" | "in **Bhatta Mimamsa**". Key is unchanged. | SEP §7.3 |
| TRA-109 | "Sound is eternal, because produced" → **Viruddha** | IEP example "Jones was not a kind man…" → **Contradiction** | IEP, *Nyaya* §1.b (inferential fallacies) |
| TRA-110 | Swollen river → **Sheshavat** | Swollen river → **From effect to cause** (Nyaya-sutra 1.1.5, threefold inference) | IEP, *Nyaya* §1.b.i |
| TRA-141 | Explanation: "free" courses; credits "after a proctored examination" | Explanation: integrated platform; students take tests and earn academic credits | UGC Annual Report 2022-23 |
| TRA-144 | (b) **Virtual Labs** — remote experiments | (b) **Shodhganga** — repository of theses. The key pattern is unchanged. | UGC Annual Report 2022-23 (INFLIBNET) |
| TRA-176 | Explanation: passed "after the Bhopal gas disaster" | Passed to implement the Stockholm conference decisions of 1972. Key 1986 is unchanged. | Environment (Protection) Act, 1986, preamble (India Code) |
| TRA-181 | Explanation: flourished from the 5th to the 12th century | About 55 miles south-east of Patna. Key Bihar is unchanged. | UGC e-PG Pathshala, *History of Academic Libraries in India* |
| TRA-182 | Explanation: near Rawalpindi; medicine, statecraft, Vedas | Gandhara, now in Pakistan; library held works on medicine, political science and philosophy | same |
| TRA-183 | Explanation: late 8th/early 9th century; Tantric Buddhism | East of Bhagalpur; about 3,000 scholars; large library. Key Dharmapala is unchanged. | same |
| TRA-186 | "The **Kothari Commission** recommended… 6%" | "The **National Policy on Education 1968**, framed on the Kothari report, recommended… 6% of national income" | UGC e-PG Pathshala, *History of Education Policy in India* |
| TRA-187 | IIT Kharagpur "**1951**" | IIT Kharagpur "incorporated by an **Act of 1956**". NAAC 1994 and INFLIBNET 1996 are confirmed; key (c), (b), (a), (d) is unchanged. | IIT Act 1961 s. 39 (India Code); UGC Annual Report 2022-23 §5.10(b)(ii); inflibnet.ac.in/about |
| TRA-191 | Explanation: "set up in 1945 as an advisory body" | Explanation follows the Act's long title. Key AICTE is unchanged. | AICTE Act, 1987 (India Code) |
| TRA-193 | "Integrating it with mainstream education **in a phased manner**" | "**Exposing learners to it in school and higher education**" | MoSPI, *Youth in India 2022*, NEP 2020 salient features (ii) |
| TRA-195 | M. C. Mehta (1991): "**environment be a compulsory subject**" | M. C. Mehta, (1992) 1 SCC 358: awareness through "**mass media, information films and educational courses**" | UGC e-PG Pathshala, *Sources of Domestic Environmental Law* |
| TRA-199 | GER "**50% by 2035**" | GER "**50%**". No reachable source gives the year, and UGC material gives both 2035 and 2037. | MoSPI, *Youth in India 2022*, NEP 2020 salient features (iii) |

## DROPPED (6)

TRA-013 (SWAYAM four quadrants: the 2024 guidelines replaced them with six components, so F4 applies, and the official text was unreachable), TRA-015 (base of Dale's cone), TRA-023 (post-positivism), TRA-032 (APA citation), TRA-049 (Hall's high-context cultures), TRA-133 (binary kilobyte). For none of these did a reachable F3 source state the keyed fact.

## Outcome for the two flagged items

- **TRA-110:** standard accounts agree there are three kinds (Nyaya-sutra 1.1.5). They disagree on how to read the Sanskrit names purvavat and sheshavat. The item was therefore FIXED to the sutra's own description of the kinds, and the river example keys to "from effect to cause".
- **TRA-187:** the key is CONFIRMED: NAAC was established 16 September 1994 (UGC Annual Report 2022-23), and INFLIBNET became an independent inter-university centre on 16 May 1996 (inflibnet.ac.in). The explanation was FIXED, because the only sourced date for IIT Kharagpur is its 1956 Act.

## Mix after drops (F5: reported, not padded)

The drops leave these shortfalls. The builder and `check_cnt_net_nda.py` now report them for QRE-TRA-A instead of failing; the owner approved this in-session.

- Teaching Aptitude 6/7/5 (18), Research Aptitude 6/7/5 (18), Communication 6/7/6 (19) and ICT 6/7/6 (19) are below 30/40/30.
- Microtopics with 2 items: Methods of teaching in institutions of higher learning; Teaching support system; Thesis and article writing.
- Microtopics below 6: **45 of 47**. Most were below 6 before this PR as well, because the batch was written at 3–9 items per microtopic. The full list is in `QRE-TRA-A.REVIEW.md` → Items per microtopic.

## Final importable count

**QRE-TRA-A: 194 items** (easy 60 / medium 76 / hard 58), 47/47 microtopics, 0 duplicate stems, length cue 0.
