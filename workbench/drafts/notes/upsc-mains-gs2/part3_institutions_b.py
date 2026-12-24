"""UPSC Mains GS2 notes, part 3: remaining institution units (5) and first governance units (6)."""
import json
from part0_helpers import *

ARC = "Second Administrative Reforms Commission"


def build():
    n = []

    n.append(N("inst", "local-government", "Local government",
        "Local government: the 73rd and 74th Amendments and the unfinished devolution",
        "The 73rd and 74th Amendments made elected local bodies mandatory but left their powers to State law; regular elections and reservation have succeeded, while functions, funds and functionaries remain largely undevolved.",
        [CONST + ": Parts IX and IXA, Articles 243 to 243ZG; Eleventh and Twelfth Schedules", "Constitution (Seventy-third and Seventy-fourth Amendment) Acts, 1992; Panchayats (Extension to Scheduled Areas) Act, 1996", ARC + ", 6th Report: Local Governance (2007)", "Report of the Fifteenth Finance Commission (2020), chapter on local governments"],
        R="""
dates | When did the 73rd and 74th Amendments come into force? | 24 April 1993 (panchayats) and 1 June 1993 (municipalities). | core
schedules | How many subjects are in the Eleventh and Twelfth Schedules? | 29 for panchayats and 18 for municipalities; devolution is at the State legislature's discretion ('may'). | core
mandatory | Name four mandatory provisions. | Five-year term with elections within six months of dissolution, State Election Commission (243K), State Finance Commission (243I), reservation for SCs, STs and one-third for women. | dimensions
committees | Which committees shaped Panchayati Raj? | Balwantrai Mehta (1957, three tiers), Ashok Mehta (1977, two tiers), G. V. K. Rao (1985), L. M. Singhvi (1986, constitutional status). | value-adds
first | Where was Panchayati Raj first inaugurated? | Nagaur, Rajasthan, on 2 October 1959. | value-adds
triple | What is the 'triple test' for OBC reservation in local bodies? | A dedicated commission, empirical data on backwardness for each body, and total reservation within 50% (K. Krishna Murthy, 2010; Vikas Kishanrao Gawali, 2021). | value-adds
dpc | Which Articles provide for planning committees? | 243ZD (District Planning Committee) and 243ZE (Metropolitan Planning Committee). | dimensions
""",
        CORE="""
¶ Local self-government is a **State subject** (Entry 5, List II) and a Directive Principle (Article 40). The 1992 Amendments created a **third tier** with constitutional status but not constitutionally guaranteed powers.
Rural: Three tiers (village, intermediate, district); Gram Sabha (243A); intermediate tier optional below 20 lakh population.
Urban: Nagar Panchayat, Municipal Council, Municipal Corporation; ward committees above 3 lakh population.
Excluded areas: Scheduled and tribal areas; PESA 1996 extended Part IX to Fifth Schedule areas with Gram Sabha powers.
The '3 Fs': Functions, funds, functionaries.
""",
        DIM="""
Political | Regular elections; over a million women representatives | Many States have raised women's quota to 50%, Bihar first in 2006
Functional | Parallel bodies and line departments keep the subjects | Development authorities, parastatals, MPLADS
Fiscal | Low own revenue; dependence on tied grants | Municipal own revenue is under 1% of GDP
Administrative | Staff belong to State cadres, answer upward | No local cadre in most States
Planning | Bottom-up plans required by Articles 243G and 243ZD | DPCs weak; MPCs absent in most cities
Electoral | State Election Commissions depend on State law for delimitation and timing | Elections delayed pending ward delimitation or quota data
""",
        VAL="""
Balwantrai Mehta Committee | 1957 | 'Democratic decentralisation'; three tiers
Ashok Mehta Committee | 1977 | Two tiers; party-based elections
L. M. Singhvi Committee | 1986 | Constitutional status; Gram Sabha as base
Sixty-fourth Amendment Bill | 1989 | Earlier attempt; failed in the Rajya Sabha
PESA | 1996 | Gram Sabha control over minor forest produce, land alienation, minor minerals
K. Krishna Murthy v. Union of India | 2010 | Reservation in local bodies upheld; triple test
Rajbala v. State of Haryana | 2015 | Educational qualifications for panchayat candidates upheld
Second ARC, 6th Report | 2007 | Subsidiarity; activity mapping; directly elected mayor
Fifteenth Finance Commission | 2020 | About ₹4.36 lakh crore for local bodies, 2021-26, with conditions on accounts and property tax
""",
        ISS="""
Discretionary devolution: Article 243G and 243W say 'may'; few States have transferred all listed subjects.
Finance: State Finance Commissions are delayed and their reports ignored; property tax is under-used.
Parallel structures: Smart City SPVs, development authorities and district bureaucracy bypass elected bodies.
Proxy representation: 'Sarpanch pati' practice undermines women's reservation.
Urban governance: Weak mayors with short terms; commissioner-led administration; no metropolitan government.
Election delays: Administrators appointed when polls are postponed.
Capacity: Few trained staff for accounts, planning and engineering.
""",
        WF="""
Done: e-Gram Swaraj and audit online; Gram Panchayat Development Plans; SVAMITVA property cards; Rashtriya Gram Swaraj Abhiyan.
Second ARC: Apply subsidiarity; clear activity mapping; a local body ombudsman; merge parallel bodies.
Second ARC: Directly elected mayor with a five-year term and a cabinet.
Finance Commissions: Timely State Finance Commissions; audited accounts online; property-tax floor rates.
Proposal: A local-government list or mandatory core functions by constitutional amendment.
Gram Sabha: Social audit and beneficiary selection to deepen accountability.
""",
        Q="\"The 73rd and 74th Amendments created institutions of self-government but not self-governing institutions.\" Critically examine. (15 marks)",
        STEPS="""
Intro: Article 40; 1992 Amendments; what became mandatory.
Achievements: regular elections, reservation, SECs, SFCs, deepening of representation.
Gaps in functions: discretionary schedules, parallel bodies.
Gaps in funds and functionaries: own revenue, tied grants, State cadres.
Urban specifics: mayors, parastatals, MPCs.
Reforms: Second ARC, Finance Commission conditions, activity mapping.
Conclusion: political decentralisation needs fiscal and administrative decentralisation.
For 10 marks: merge the two gap heads.
""",
        THESIS="India decentralised representation without decentralising power; the next step is assured functions, predictable finance and staff answerable to elected local bodies.",
        ASK="""
Critically examine: working of Panchayati Raj after three decades; wants 3 Fs with evidence.
Discuss: fiscal health of urban local bodies; wants own revenue, SFCs, Finance Commission grants.
Analyse: women's reservation in panchayats; wants gains and the proxy problem.
Evaluate: PESA's implementation; wants Gram Sabha powers and State rules.
Comment: directly elected mayors; wants Second ARC and the counter-argument on deadlock.
""",
        PRE="pre-pol-local-governments", ANGLE="Devolution deficit; the Prelims note holds the articles and schedules.",
        FIGS="""
pri-count | Elected panchayat representatives | About 31 lakh in roughly 2.6 lakh panchayats; about 14 lakh (46%) are women | 2024-04-24 | 2027-04-30 | Ministry of Panchayati Raj
"""))

    n.append(N("inst", "ministries-departments-of-government", "Ministries/Departments of government",
        "Ministries and Departments: how the Union executive is organised",
        "Business of the Union is allocated to ministries and departments by rules under Article 77; the structure delivers continuity but suffers from fragmentation, deep hierarchy and weak coordination.",
        [CONST + ": Articles 53, 74, 75 and 77", "Government of India (Allocation of Business) Rules, 1961; Government of India (Transaction of Business) Rules, 1961", ARC + ", 13th Report: Organisational Structure of Government of India (2009)", "Central Secretariat Manual of Office Procedure (Department of Administrative Reforms and Public Grievances)"],
        R="""
art77 | What does Article 77 provide? | All executive action is taken in the President's name; the President makes rules for convenient transaction and allocation of business among ministers. | core
rules | Which two sets of rules organise the Union government? | Allocation of Business Rules, 1961 (who does what) and Transaction of Business Rules, 1961 (how decisions are taken, what goes to Cabinet). | core
levels | What is the hierarchy inside a department? | Department (Secretary), wing (Additional or Joint Secretary), division (Director or Deputy Secretary), branch (Under Secretary), section (Section Officer). | dimensions
attached | Distinguish attached and subordinate offices. | Attached offices give executive direction and technical advice for policy; subordinate offices are field units that carry it out. | core
cabsec | What does the Cabinet Secretariat do? | Serves the Cabinet and its committees, ensures inter-ministerial coordination, administers the business rules; headed by the Cabinet Secretary. | dimensions
arc13 | What did the Second ARC's 13th Report recommend on ministries? | Reduce and group ministries (about 20 to 25), separate policy from implementation through executive agencies, cut levels of decision. | way-forward
karmayogi | What is Mission Karmayogi? | The National Programme for Civil Services Capacity Building, 2020: role-based competencies, iGOT platform, Capacity Building Commission (2021). | value-adds
""",
        CORE="""
¶ A **ministry** is the political unit under a minister; a **department** is the administrative unit under a Secretary. The secretariat makes policy and oversees; field agencies execute.
Political head: Cabinet Minister, Minister of State (with or without independent charge).
Administrative head: Secretary, the minister's principal adviser and chief accounting authority.
Staffing: Tenure system and Central Staffing Scheme; officers come on deputation from All-India and Central Services.
Apex coordination: Cabinet, Cabinet committees, Cabinet Secretariat, PMO, Committee of Secretaries.
Split system: Secretariat (staff) distinct from executive organisations (line), a British legacy.
""",
        DIM="""
Constitutional | Minister is responsible to Parliament for acts of civil servants | Article 75(3); individual responsibility by convention
Structural | Tall hierarchy lengthens file movement | Up to six levels; desk-officer system tried since 1973
Coordination | Subjects cut across ministries | Water, energy and transport split among several until mergers such as Jal Shakti (2019)
Policy versus execution | Ministries do both, so policy work is crowded out | Second ARC: executive agencies
Size | Coalition needs multiplied ministries | 91st Amendment capped ministers, not ministries
Personnel | Generalist rotation; limited domain expertise | Lateral recruitment at Joint Secretary level since 2018-19
Technology | e-Office, PRAGATI, dashboards shorten monitoring loops | PRAGATI launched 2015
""",
        VAL="""
Gopalaswami Ayyangar Report | 1949 | Reorganisation of the machinery of government
First ARC | 1966-70 | Machinery of government; Department of Personnel created in 1970
Allocation and Transaction of Business Rules | 1961 | Legal basis of the structure
Second ARC, 13th Report | 2009 | Grouping of ministries; agencification
Second ARC, 10th Report | 2008 | Personnel administration; domain assignment
Ministry of Cooperation | 2021 | Recent example of a ministry created by amending the Allocation Rules
Mission Karmayogi | 2020 | Capacity building; rule-based to role-based
Sectoral Groups of Secretaries | 2017 | Cross-ministry planning
NITI Aayog | 2015 | Think-tank role once played by the Planning Commission
""",
        ISS="""
Silos: Each department guards its turf; inter-ministerial consultation delays decisions.
Over-centralisation: Small matters travel to the top; delegation is weak.
PMO and ministries: Strong central monitoring speeds projects but can reduce ministerial ownership.
Proliferation: Too many ministries, attached offices and autonomous bodies with overlapping mandates.
Short tenures: Frequent transfers of Secretaries break continuity.
Capacity: Generalists handle technical regulation; evaluation skills are scarce.
Accountability: Diffuse responsibility when files pass many hands.
""",
        WF="""
Done: Mergers (Jal Shakti; Railways budget merged in 2017), e-Office, lateral entry, Capacity Building Commission, rationalisation of autonomous bodies.
Second ARC: First-level integrated ministries by sector; no more than 20 to 25.
Second ARC: Policy in the ministry, execution in agencies with performance agreements.
Second ARC: Not more than three or four levels for any decision.
Second ARC, 10th Report: Fixed minimum tenure; domain specialisation after mid-career.
Proposal: Outcome budgets tied to each Secretary's accountability.
""",
        Q="\"The structure of the Government of India is better suited to control than to delivery.\" Examine and suggest reforms. (15 marks)",
        STEPS="""
Intro: Article 77; the two sets of 1961 rules.
Structure: ministry, department, wings; secretariat and field split.
Why it favours control: hierarchy, file system, centralised finance concurrence.
Costs: silos, delay, weak expertise, diffuse accountability.
Reform done: mergers, e-Office, PRAGATI, Mission Karmayogi, lateral entry.
Reform pending: Second ARC grouping, agencies, level-jumping, tenure.
Conclusion: fewer, flatter, specialised ministries.
For 10 marks: three costs, three reforms.
""",
        THESIS="The secretariat system gives continuity and ministerial control, but delivery needs fewer ministries, flatter decision chains and executing agencies with clear outcomes.",
        ASK="""
Examine: organisation of a Union ministry; wants levels, rules and a critique.
Discuss: role of the Cabinet Secretariat and PMO in coordination; wants distinct functions.
Critically analyse: lateral entry; wants expertise gains against reservation and neutrality concerns.
Evaluate: Mission Karmayogi; wants what changes in training and its limits.
Comment: 'minimum government, maximum governance'; wants mergers and digitisation as evidence.
""",
        SVGB=stack("hierarchy", [("Department", "Secretary"), ("Wing", "Additional / Joint Secretary"), ("Division", "Director / Deputy Secretary"), ("Branch", "Under Secretary"), ("Section", "Section Officer")],
                   "Five stacked layers from department at the top to section at the bottom, each with the officer in charge.",
                   "The standard hierarchy to draw; the Second ARC wanted any decision to pass no more than three or four of these levels.")))

    n.append(N("inst", "political-dynamics", "Political dynamics",
        "Political dynamics: party systems, coalitions and defection",
        "Indian politics has moved from one-party dominance to coalitions and back towards a dominant party with strong regional players; defection, government formation and federal bargaining are where politics tests constitutional offices.",
        [CONST + ": Articles 75, 164 and the Tenth Schedule", "Constitution (Fifty-second Amendment) Act, 1985; Constitution (Ninety-first Amendment) Act, 2003", "Kihoto Hollohan v. Zachillhu (1992); Subhash Desai v. Principal Secretary, Governor of Maharashtra (2023)", "Law Commission of India, 170th Report (1999) and 255th Report (2015)"],
        R="""
kothari | Who described the 'Congress system' and what did it mean? | Rajni Kothari (1964): one dominant party of consensus with opposition parties acting as parties of pressure. | core
phases | Name the phases of the party system. | One-party dominance (1952-67), challenge and restoration (1967-89), coalition era (1989-2014), a new dominant party since 2014 with coalition dependence returning in 2024. | dimensions
tenth | What are the grounds of disqualification under the Tenth Schedule? | Voluntarily giving up membership, or voting or abstaining against the party whip without permission; independents joining a party; nominated members joining after six months. | core
merger | What exemption survives after the 91st Amendment? | Merger: when at least two-thirds of the legislature party agree. The one-third 'split' exemption was deleted in 2003. | core
kihoto | What did Kihoto Hollohan (1992) hold? | The Tenth Schedule is valid; the Speaker acts as a tribunal and the decision is open to judicial review; paragraph 7 struck down. | value-adds
desai | What did the 2023 Maharashtra ruling clarify? | The political party, not the legislature party, appoints the whip; a Governor cannot call a floor test on intra-party dissent alone. | value-adds
aaya | Where does 'Aaya Ram Gaya Ram' come from? | Haryana, 1967: legislator Gaya Lal changed parties three times in a fortnight. | value-adds
""",
        CORE="""
¶ 'Political dynamics' is the play of parties, coalitions and leaders through constitutional offices: who forms government, how it survives, and how the Union and States bargain.
Anchor: Majority in the lower House (Articles 75(3), 164(2)); Tenth Schedule since 1985.
Drivers: Social cleavages (caste, region, language, religion), federalisation of the party system, leadership-centred parties, money and media.
Arenas: Hung legislatures, floor tests, Speaker's decisions, Governor's discretion, Rajya Sabha arithmetic.
Regional parties: Central to coalitions at the Union from 1989 and to State-level two-party or bipolar contests.
""",
        DIM="""
Party system | From dominance to fragmentation to renewed dominance | 1989 to 2014: no single-party majority in the Lok Sabha
Coalitions | Common programmes and coordination committees stabilised minority governments | NDA 1999-2004; UPA 2004-14
Defection | Wholesale 'mergers' and resignations replaced retail defection | Resignations to bring down governments, as in Karnataka 2019
Federal politics | Different parties at Union and State sharpen disputes over Governors and funds | Double-engine versus opposition-ruled States debate
Social base | Mandal (1990) and Dalit assertion widened representation | Rise of OBC and Dalit-led parties
Personalisation | Campaigns centre on leaders; party organisations weaken | High-command culture across parties
""",
        VAL="""
Rajni Kothari | 1964 | 'Congress system'
Fifty-second Amendment | 1985 | Anti-defection law
Ninety-first Amendment | 2003 | Split provision removed; defectors barred from ministerial office
Kihoto Hollohan v. Zachillhu | 1992 | Validity and reviewability
S. R. Bommai v. Union of India | 1994 | Floor test as the only test of majority
Keisham Meghachandra Singh v. Speaker, Manipur | 2020 | Three-month outer limit; tribunal suggested
Subhash Desai v. Governor of Maharashtra | 2023 | Whip, Speaker and Governor's limits
Dinesh Goswami Committee | 1990 | Disqualification to be decided on Election Commission advice
Law Commission, 170th Report | 1999 | Count pre-poll alliances as one party for defection
""",
        ISS="""
Speaker as judge: Party affiliation and delay in deciding petitions; decisions timed to political need.
Dissent suppressed: The whip applies to every vote, turning legislators into numbers.
Loopholes: Two-thirds merger legitimises bulk defection; resign-and-recontest evades the bar.
Resort politics: Legislators moved out of State before floor tests.
Governor's role: Timing of invitations and floor tests can decide outcomes.
Instability versus dominance: Coalitions risk paralysis; large majorities risk weak scrutiny.
Money: High cost of elections drives defection for office.
""",
        WF="""
Done: 91st Amendment; court-set timelines for Speakers.
Goswami Committee and Election Commission: President or Governor to decide disqualification on the Commission's binding advice.
Supreme Court (2020): Consider a permanent tribunal headed by a retired judge.
Law Commission, 170th Report: Delete the merger exemption; treat pre-poll fronts as a party.
Proposal: Confine the whip to confidence motions and money Bills.
Sarkaria and Punchhi: Codify the order of invitation in a hung House; floor test within a fixed time.
""",
        Q="\"The anti-defection law has curbed individual defection but failed to prevent the toppling of governments.\" Critically examine. (15 marks)",
        STEPS="""
Intro: Tenth Schedule, 1985; purpose after 1967-85 instability.
What it achieved: retail defection reduced; ministry cap (2003).
Where it failed: mergers, resignations, Speaker's delay, resort politics; examples from States.
Side effect: loss of legislative dissent.
Judicial response: Kihoto, Meghachandra, 2023 ruling.
Reform: independent adjudicator, narrower whip, no merger exemption.
Conclusion: protect the voter's mandate without silencing the legislator.
For 10 marks: two failures, two reforms.
""",
        THESIS="The law changed the form of defection rather than ending it; an independent adjudicator and a narrower whip would serve stability and deliberation together.",
        ASK="""
Critically examine: working of the anti-defection law; wants loopholes, cases, reform.
Discuss: impact of coalition politics on governance; wants stability, federal voice, policy delay.
Analyse: role of regional parties in national politics; wants federalisation and bargaining.
Comment: Speaker's neutrality in defection cases; wants the tribunal proposal.
Examine: return of coalition dependence after 2024; wants implications for Cabinet and Parliament.
""",
        PRE="pre-pol-political-parties-and-anti-defection", ANGLE="Party-system change and defection in practice; the Prelims note holds the Tenth Schedule text.",
        CONTESTED="Party politics, defection episodes in States, role of Governors and Speakers.",
        FIGS="""
ls-2024 | Largest party and alliance in the 18th Lok Sabha at the 2024 election | BJP 240 of 543 seats; NDA 293; majority mark 272 | 2024-06-04 | 2027-06-01 | Election Commission of India
"""))

    n.append(N("inst", "representation-of-peoples-act", "Representation of People's Act",
        "Representation of the People Acts: disqualification, corrupt practices and reform",
        "The 1950 Act prepares rolls and seats; the 1951 Act governs the conduct of elections, disqualification and disputes. Court rulings since 2002 have added disclosure and immediate disqualification, but money and criminality persist.",
        ["Representation of the People Act, 1950; Representation of the People Act, 1951 (Sections 8, 29A, 33A, 62, 77, 123, 126)", CONST + ": Articles 102, 191 and 324 to 329", "Lily Thomas v. Union of India (2013); Association for Democratic Reforms v. Union of India (2002 and 2024)", "Law Commission of India, 244th Report (2014) and 255th Report (2015)"],
        R="""
two-acts | What does each RPA cover? | 1950: allocation of seats, delimitation, electoral rolls, voter qualification. 1951: conduct of elections, candidate qualification and disqualification, corrupt practices, election disputes. | core
s8 | What does Section 8 of the 1951 Act provide? | Disqualification on conviction: listed offences under 8(1) and (2); any sentence of two years or more under 8(3); for the sentence and six years after release. | core
lily | What did Lily Thomas (2013) strike down? | Section 8(4), which let sitting legislators continue for three months or pending appeal; disqualification is now immediate on conviction. | value-adds
s123 | What are 'corrupt practices'? | Section 123: bribery, undue influence, appeal on religion, race, caste, community or language, promoting enmity, false statements, booth capturing, excess expenditure. | dimensions
adr | What did the 2002 ADR ruling require? | Candidates must disclose criminal antecedents, assets, liabilities and education by affidavit: the voter's right to know under Article 19(1)(a). | value-adds
petition | Where is an election challenged? | By election petition in the High Court within 45 days of the result (Sections 80, 80A, 81); Article 329(b) bars other challenges. | core
s29a | Can the Election Commission deregister a party? | Section 29A provides registration only; no express power to deregister except in narrow cases recognised by the Supreme Court (2002). | issues
""",
        CORE="""
¶ Article 327 lets Parliament legislate on elections; the two Acts are that law. They translate **universal adult franchise (Article 326)** into rolls, constituencies, candidates and results.
Voter: Citizen aged 18 (61st Amendment, 1988), ordinarily resident, enrolled in one constituency.
Qualifying dates: Four a year since the Election Laws (Amendment) Act, 2021, which also permits voluntary Aadhaar linkage.
Candidate: May contest from at most two seats (Section 33(7)).
Campaign rules: Expenditure ceiling (Section 77), 48-hour silence period (126), ban on exit polls during polling (126A).
Prisoners: Those in custody cannot vote (Section 62(5)); undertrials may contest.
""",
        DIM="""
Decriminalisation | Disqualification only on conviction, and trials are slow | Section 8; Public Interest Foundation (2018)
Money | Candidate spending capped; party spending is not | Section 77 Explanation 1
Transparency | Affidavits, publicity of pending cases, scrutiny of funding | Electoral bonds struck down in 2024
Religion and caste | Appeal on these grounds by anyone, about candidate or voter, is corrupt practice | Abhiram Singh (2017), 4 to 3
Voter's choice | NOTA on the ballot; no right to reject | PUCL v. Union of India (2013)
Inclusion | Service voters, overseas electors (2010), postal ballot for over-85s and persons with disabilities | Proxy and remote voting debated
""",
        VAL="""
Association for Democratic Reforms v. Union of India | 2002 | Disclosure by affidavit
Lily Thomas v. Union of India | 2013 | Section 8(4) void
PUCL v. Union of India | 2013 | NOTA
Abhiram Singh v. C. D. Commachen | 2017 | Wide reading of Section 123(3)
Public Interest Foundation v. Union of India | 2018 | Court cannot add disqualification; parties must publicise candidates' cases
Law Commission, 244th Report | 2014 | Disqualify on framing of charges for offences punishable with five years or more
Law Commission, 255th Report | 2015 | Party finance, paid news as an offence, stronger Commission
Indrajit Gupta Committee | 1998 | Partial State funding in kind
Election Laws (Amendment) Act | 2021 | Aadhaar linkage, four qualifying dates, gender-neutral 'spouse'
""",
        ISS="""
Criminalisation: A large and rising share of winners declare criminal cases; parties cite 'winnability'.
Trial delay: Special courts for legislators exist but disposal is slow.
Unlimited party spending: Makes the candidate ceiling notional.
Paid news and social media: Not a defined electoral offence; silence period hard to enforce online.
Freebies: Promises are not corrupt practice under Section 123 (S. Subramaniam Balaji, 2013); the matter was referred to a larger bench.
Election petitions: Six-month target under Section 86 is rarely met.
Deregistration gap: Hundreds of inactive registered parties; limited power to remove them.
""",
        WF="""
Supreme Court (2020): Parties must publish reasons for fielding candidates with criminal cases within 48 hours of selection.
Law Commission (2014): Bar on framing of charges, with safeguards of one-year cut-off before nomination.
Law Commission (2015): Cap or disclose party expenditure; make paid news an offence.
Election Commission: Power to deregister parties and to make rules; totaliser for counting.
Fast-track courts: Decide cases against legislators within a year, as directed in 2014.
Proposal: Remote voting for migrants; common electoral roll.
""",
        Q="\"Despite judicial intervention, the Representation of the People Act has not been able to check criminalisation of politics.\" Examine and suggest measures. (15 marks)",
        STEPS="""
Intro: Section 8 scheme; extent of the problem from affidavit data.
Judicial steps: disclosure (2002), immediate disqualification (2013), NOTA, publicity directions (2018, 2020).
Why the problem persists: conviction threshold, slow trials, party incentives, money.
Limits of courts: cannot legislate a new disqualification.
Measures: Law Commission 244th Report, fast-track courts, party-finance reform, inner-party democracy.
Conclusion: Parliament must act where courts cannot.
For 10 marks: two judicial steps, two causes, two measures.
""",
        THESIS="Courts have widened disclosure and closed the conviction loophole, but only legislative change on charges, trial speed and party finance can break the link between crime and candidacy.",
        ASK="""
Examine: criminalisation of politics; wants Section 8, cases, Law Commission.
Discuss: corrupt practices under Section 123; wants Abhiram Singh and freebies.
Critically analyse: regulation of election expenditure; wants candidate versus party spending.
Evaluate: disqualification on framing of charges; wants presumption of innocence versus public interest.
Comment: Election Commission's powers over parties; wants Section 29A gap.
""",
        PRE="pre-pol-election-and-representation", ANGLE="Disqualification and reform debates; the Prelims note holds Part XV and the Acts' outline.",
        FIGS="""
limits | Candidate expenditure ceiling | Up to ₹95 lakh for a Lok Sabha seat and ₹40 lakh for an Assembly seat in larger States | 2022-01-06 | 2027-06-01 | Election Commission of India; Conduct of Elections Rules, 1961
"""))

    n.append(N("inst", "various-constitutional-dimensions", "Various constitutional dimensions",
        "Constitutional dimensions across the organs: emergency, ordinances, privileges and review",
        "Emergency powers, ordinances, legislative privileges and judicial review are the points where the three organs overlap; each has been narrowed by amendment or judgment to prevent a repeat of 1975-77.",
        [CONST + ": Articles 13, 105, 123, 194, 213, 352 to 360", "Constitution (Forty-fourth Amendment) Act, 1978", "S. R. Bommai v. Union of India (1994); Krishna Kumar Singh v. State of Bihar (2017)", "Commission on Centre-State Relations (Sarkaria), Report (1988)"],
        R="""
a352 | What did the 44th Amendment change in Article 352? | 'Armed rebellion' replaced 'internal disturbance'; written Cabinet advice; approval within one month by special majority; renewal every six months; Lok Sabha can disapprove. | dimensions
times | How many national emergencies have been proclaimed? | Three: 1962 (China), 1971 (Pakistan), 1975 (internal disturbance). Financial emergency (Article 360) has never been used. | core
a356 | What are the time limits on President's Rule? | Approval by both Houses within two months; six months at a time; maximum three years, beyond one year only on stated conditions. | dimensions
bommai | Name three Bommai (1994) rules. | Proclamation is reviewable; Assembly not dissolved before parliamentary approval; majority tested on the floor; secularism can ground Article 356. | value-adds
ordinance | What are the limits on ordinances? | Only when a House is not in session; must be laid on reassembly; lapses six weeks after; satisfaction reviewable; re-promulgation is a fraud on the Constitution. | dimensions
privilege | Are legislative privileges codified? | No. Articles 105(3) and 194(3) leave them as they stood before the 44th Amendment until defined by law; none has been enacted. | dimensions
adm | What became of ADM Jabalpur (1976)? | Expressly overruled in Puttaswamy (2017); Articles 20 and 21 cannot be suspended since 1978. | value-adds
""",
        CORE="""
¶ The catalogue unit is broad; this sheet takes the **cross-cutting provisions** where executive, legislature and judiciary meet, which GS2 questions pair with the institutional units.
Emergency: Part XVIII turns a federal system unitary (Articles 353, 354) and affects rights (358, 359).
Ordinance: Legislative power of the executive (123, 213) for urgent need.
Privileges: Freedom of speech in the House, immunity for votes and publications (105, 194).
Review: Courts test executive and legislative action against the Constitution (13, 32, 226).
Immunity: President and Governors are not answerable to courts for official acts (361), though the acts are reviewable.
""",
        DIM="""
National emergency | Parliament can legislate on State subjects; life of the Lok Sabha extendable a year at a time | Articles 250, 83(2)
President's Rule | State executive power to the President, legislative power to Parliament | Article 356; duty of the Union under 355
Rights in emergency | Article 19 suspended only for war or external aggression; 20 and 21 never | Articles 358, 359 after 1978
Ordinances | Executive convenience against legislative scrutiny | D. C. Wadhwa (1986); Krishna Kumar Singh (2017)
Privileges versus rights | Contempt powers of legislatures against press freedom and Article 21 | In re Keshav Singh (1965)
Office of profit | Legislators barred from executive posts unless exempted by law | Articles 102(1)(a), 191; Jaya Bachchan (2006)
""",
        VAL="""
Forty-second Amendment | 1976 | Widened emergency and curtailed review
Forty-fourth Amendment | 1978 | Safeguards on Articles 352, 356, 359
Shah Commission | 1978 | Record of Emergency excesses
Minerva Mills v. Union of India | 1980 | Proclamation not beyond review
S. R. Bommai v. Union of India | 1994 | Article 356 limits
D. C. Wadhwa v. State of Bihar | 1986 | Re-promulgation condemned
Krishna Kumar Singh v. State of Bihar | 2017 | Laying is mandatory; no permanent rights from a lapsed ordinance
Sarkaria Commission | 1988 | Article 356 as last resort; warning and opportunity to the State first
Punchhi Commission | 2010 | 'Localised emergency' in a district instead of the whole State
""",
        ISS="""
Article 356 misuse: Used over a hundred times, often against opposition-ruled States before 1994; rarer since.
Subjective satisfaction: Review is limited to relevance and mala fides, not sufficiency.
Ordinance raj: Ordinances issued days before or after sessions; States re-promulgate serially.
Uncodified privilege: Vague powers used to summon journalists and citizens; legislators resist codification fearing judicial control.
Emergency memory: Critics argue safeguards depend on a vigilant Lok Sabha; a two-thirds majority could still approve.
Parliament's control: Debates on proclamations and ordinances are brief.
""",
        WF="""
Done: 44th Amendment; Bommai guidelines; laying requirement enforced by courts.
Sarkaria Commission: Exhaust alternatives, issue a warning, and publish the Governor's report before invoking Article 356.
Punchhi Commission: Amend Articles 355 and 356 for localised, time-bound emergency.
NCRWC (2002): Define and delimit privileges; no ordinance when a session is weeks away.
Proposal: Privileges committee to follow natural justice; codify by law as Article 105(3) envisages.
Convention: Refer every ordinance-replacing Bill to a committee.
""",
        Q="\"The 44th Amendment and the Bommai judgment together transformed emergency provisions from instruments of central dominance into exceptional safeguards.\" Discuss. (15 marks)",
        STEPS="""
Intro: Part XVIII; experience of 1975-77 and frequent President's Rule.
44th Amendment: armed rebellion, Cabinet advice in writing, special majority, non-suspension of Articles 20 and 21.
Bommai: review, floor test, no dissolution before approval.
Effect: sharp fall in President's Rule; recent uses limited to breakdown situations.
Remaining gaps: subjective satisfaction, Governor's report, no localised option.
Conclusion: safeguards are legal and political; both must hold.
For 10 marks: three changes from each source.
""",
        THESIS="Amendment and adjudication have made emergency powers reviewable and procedurally costly, so their abuse now requires the failure of Parliament and courts together.",
        ASK="""
Discuss: safeguards against misuse of Article 356; wants Bommai and commissions.
Critically examine: ordinance-making as parallel legislation; wants cases and data sparingly.
Analyse: need to codify parliamentary privileges; wants Articles 105 and 194 and both views.
Comment: effect of a national emergency on Fundamental Rights; wants Articles 358 and 359 distinctions.
Evaluate: could the 1975 Emergency recur; wants 44th Amendment safeguards and their limits.
""",
        PRE=["pre-pol-emergency-provisions", "pre-pol-presiding-officers-privileges-office-of-profit"], ANGLE="Cross-organ friction points; the Prelims notes hold the provisions.",
        DEFECT="Unit name is open-ended; written on emergency, ordinances, privileges, office of profit and review as the cross-cutting constitutional dimensions of the three organs.",
        FIGS="""
p-pr | Most recent President's Rule | Manipur: imposed 13 February 2025, revoked 4 February 2026 | 2026-02-04 | 2027-06-01 | Ministry of Home Affairs
"""))

    # ---- Governance ------------------------------------------------------------------
    ex = json.loads((REPO / "workbench" / "notes-gen" / "exemplars" / "gs2-gov-citizens-charters.json").read_text(encoding="utf-8"))
    n.append(note(ex["card_code"], ex["title"], ID[(TAG["gov"], "Citizens' Charters")], ex["one_line"], ex["source_refs"],
                  [(r["key"], r["prompt"], r["answer"], r["section_key"]) for r in ex["remember"]], ex["sections"]))
    REG["overlap"].append((ex["card_code"], "gs2-sj-citizens-charter-and-rti-act", "This note is the exemplar text, on charters alone; the Social Justice unit takes the RTI Act and treats charters in one row."))

    n.append(N("gov", "civil-society-impact-on-public-policy", "Civil-society organisations' impact on public policy formulation",
        "Civil society and public policy: from protest to pre-legislative consultation",
        "Civil-society organisations have shaped Indian law through campaigns, litigation and drafting, as with RTI, MGNREGA and food security; their influence raises questions of representativeness and accountability.",
        ["Right to Information Act, 2005; National Food Security Act, 2013; Mahatma Gandhi National Rural Employment Guarantee Act, 2005", "Pre-Legislative Consultation Policy (Ministry of Law and Justice, 2014)", ARC + ", 9th Report: Social Capital, A Shared Destiny (2008)", "National Policy on the Voluntary Sector (Planning Commission, 2007)"],
        R="""
define | What is civil society? | The space of voluntary association between family, market and State: NGOs, movements, unions, professional bodies, community groups. | core
rti | Which movement led to the RTI Act? | Mazdoor Kisan Shakti Sangathan's public hearings in Rajasthan (from 1994) and the National Campaign for People's Right to Information (1996). | value-adds
food | How did civil society shape food security law? | PUCL v. Union of India (2001), the 'right to food' case, converted schemes into entitlements and led to the 2013 Act. | value-adds
nac | What was the National Advisory Council? | An advisory body to the Union government (2004-14) through which activists helped draft RTI, MGNREGA and food security laws. | dimensions
plcp | What does the Pre-Legislative Consultation Policy, 2014 require? | Draft Bills and rules to be published for at least 30 days with an explanatory note; comments summarised for the Cabinet. | way-forward
audit | Where is social audit statutory? | Section 17 of MGNREGA; Meghalaya passed the first State social audit law in 2017. | value-adds
routes | Name the four routes of influence. | Agenda-setting, drafting and consultation, litigation, and monitoring implementation. | core
""",
        CORE="""
¶ Policy is no longer made by legislators and officials alone. Civil society brings **information from the ground, voice for the unorganised and scrutiny of delivery**; Article 19(1)(a) to (c) protects its speech, assembly and association.
Stages of influence: Problem definition, agenda-setting, formulation, legitimation, implementation, evaluation.
Methods: Campaigns and protest, research and data, public hearings, PIL, membership of committees, partnership in delivery.
Not the same as: Pressure groups seeking sectional benefit; many civil-society groups claim a public-interest mandate.
Limits: No electoral mandate; influence must pass through Parliament.
""",
        DIM="""
Agenda-setting | Movements turn a grievance into a policy problem | Chipko (1973) and forest policy; Narmada Bachao and rehabilitation policy
Drafting | Activists write model Bills | RTI draft by NCPRI and the Press Council; Jan Lokpal Bill 2011
Litigation | Courts convert demands into enforceable duties | Vishaka (1997); right to food orders from 2001
Institutional access | Advisory councils and consultations | National Advisory Council; pre-budget consultations
Monitoring | Social audit, report cards, budget analysis | Public Affairs Centre's citizen report cards, Bengaluru 1994
Electoral integrity | Disclosure through litigation | ADR cases of 2002 and 2024
""",
        VAL="""
MKSS jan sunwais | 1994 | Origin of transparency campaign
PUCL v. Union of India (right to food) | 2001 | Schemes as legal entitlements; commissioners to monitor
RTI Act | 2005 | Campaign to statute
MGNREGA | 2005 | Drafted with activists; social audit built in
Forest Rights Act | 2006 | Campaign for Survival and Dignity
Lokpal and Lokayuktas Act | 2013 | Followed the 2011 anti-corruption movement
Street Vendors Act | 2014 | National Association of Street Vendors of India
Second ARC, 9th Report | 2008 | Social capital; self-regulation and accreditation
SEWA | 1972 | Organising informal women workers; input to social-security policy
""",
        ISS="""
Representativeness: Who do unelected groups speak for? Critics see urban, English-speaking elites; supporters point to grassroots membership.
Democratic legitimacy: The 2011 demand that Parliament pass a particular draft raised the charge of bypassing representative institutions.
Funding: Foreign and corporate donors may set priorities; FCRA rules tightened in 2020.
State-civil society distrust: Activism on dams, mines and nuclear plants is seen by some in government as obstruction; activists cite constitutional rights.
Uneven access: Well-networked groups are heard; small community organisations are not.
Consultation as formality: Short comment periods; comments not published.
""",
        WF="""
Done: Pre-Legislative Consultation Policy 2014; MyGov platform; social audit units in States.
Second ARC: Accreditation and self-regulation of voluntary bodies; a national policy implemented through an independent council.
National Policy 2007: Enabling environment, partnership and transparent funding.
Parliament: Committees to take oral evidence widely and publish submissions.
Proposal: Statutory pre-legislative consultation with reasons for rejecting suggestions.
Civil society: Publish finances and governance to answer the legitimacy critique.
""",
        Q="\"Civil society has moved from the margins to the centre of public policy formulation in India.\" Examine with examples, and discuss the concerns this raises. (15 marks)",
        STEPS="""
Intro: define civil society; constitutional basis in Article 19.
Routes of influence with one example each: agenda (MKSS), drafting (RTI, MGNREGA), litigation (right to food), monitoring (social audit).
Why it mattered: information, voice, accountability.
Concerns: mandate, funding, elite capture, friction with the State.
Balance: institutionalised consultation, transparency on both sides.
Conclusion: complements, does not replace, representative democracy.
For 10 marks: three examples, three concerns.
""",
        THESIS="Civil society enriches policy by supplying voice and evidence, and stays legitimate when it works through open consultation and remains transparent itself.",
        ASK="""
Examine: role of civil society in policy formulation; wants stages and examples.
Critically analyse: legitimacy of unelected activists in law-making; wants 2011 and both sides.
Discuss: social audit as participatory governance; wants Section 17 and State practice.
Evaluate: the Pre-Legislative Consultation Policy; wants requirements and compliance gaps.
Comment: State regulation of NGO funding and policy advocacy; wants FCRA and rights.
""",
        CONTESTED="Legitimacy of activist influence; State regulation of advocacy groups."))

    n.append(N("gov", "development-process-and-industry", "Development process and industry",
        "Development processes and the development industry: SHGs, donors, charities and CSR",
        "Development is delivered not by the State alone but by a 'development industry' of NGOs, self-help groups, cooperatives, donors, charities and companies; its strength is reach and innovation, its weakness accountability and scale.",
        ["Companies Act, 2013: Section 135 and Schedule VII; Companies (Corporate Social Responsibility Policy) Rules, 2014 (amended 2021)", "Deendayal Antyodaya Yojana-National Rural Livelihoods Mission guidelines (Ministry of Rural Development)", ARC + ", 9th Report: Social Capital, A Shared Destiny (2008)", "Foreign Contribution (Regulation) Act, 2010"],
        R="""
actors | Who makes up the 'development industry'? | NGOs, self-help groups, cooperatives, microfinance institutions, donors (bilateral, multilateral, philanthropic), charities and trusts, corporate CSR arms, social enterprises. | core
csr | Which companies must spend on CSR and how much? | Net worth ₹500 crore, turnover ₹1,000 crore or net profit ₹5 crore: 2% of average net profit of the preceding three years (Section 135). | core
csr-2021 | What changed in CSR rules in 2021? | Unspent amounts must go to a special account or a Schedule VII fund; impact assessment for large projects; penalties for default. | dimensions
shg | When did SHG-bank linkage begin? | 1992, as a NABARD pilot; a group of 10 to 20 members saves, lends internally and borrows from a bank without collateral. | value-adds
nrlm | What is DAY-NRLM? | The livelihoods mission launched in 2011 that federates women's SHGs into village and cluster organisations. | value-adds
malegam | What did the Malegam Committee (2011) do? | After the Andhra Pradesh microfinance crisis of 2010, it proposed the NBFC-MFI category with margin and lending caps. | value-adds
sse | What is the Social Stock Exchange? | A segment of existing exchanges, under SEBI's 2022 framework, where non-profits and social enterprises raise funds, including through zero-coupon zero-principal instruments. | way-forward
""",
        CORE="""
¶ The syllabus phrase covers 'the role of NGOs, SHGs, various groups and associations, donors, charities, institutional and other stakeholders'. They work **between State and market**: mobilising communities, delivering services and funding innovation.
Legal forms: Society (1860 Act), public trust, Section 8 company, cooperative (97th Amendment, 2011).
Donor shift: India moved from aid recipient to development partner; bilateral aid has been limited to a few large donors since 2003.
Corporate role: Mandatory CSR since 1 April 2014; India was among the first countries to legislate it.
State's role: Funder, regulator and partner (convergence with missions).
""",
        DIM="""
Self-help groups | Social collateral; thrift before credit; women's agency | SHG-bank linkage; Kudumbashree (Kerala, 1998)
Cooperatives | Member-owned scale in dairy, credit, sugar | Amul model; Ministry of Cooperation (2021)
Microfinance | Reaches those banks do not; risk of over-indebtedness | Andhra Pradesh crisis 2010
CSR | Private money for public goods; skewed to a few States and sectors | Education and health dominate
Donors and multilaterals | Finance plus technical standards | World Bank, ADB, UN agencies
Philanthropy and social enterprise | Risk capital for innovation | Social Stock Exchange; impact bonds
""",
        VAL="""
Societies Registration Act | 1860 | Oldest legal form for associations
SEWA | 1972 | Union and cooperative model for informal women workers
NABARD SHG-bank linkage | 1992 | World's largest microfinance programme by outreach
Kudumbashree | 1998 | State-backed women's network linked to local government
Vaidyanathan Committee | 2004 | Revival of cooperative credit
Second ARC, 9th Report | 2008 | Social capital; charities law; self-regulation
Malegam Committee | 2011 | Microfinance regulation
Section 135, Companies Act | 2013 | Mandatory CSR
High Level Committee on CSR (Injeti Srinivas) | 2019 | CSR as obligation; carry-forward of unspent funds
""",
        ISS="""
Accountability: Many organisations do not file accounts; weak governance invites misuse.
Dependence: Donor priorities and project cycles crowd out community priorities.
Geographic skew: CSR concentrates where companies operate (Maharashtra, Gujarat, Karnataka), not where need is greatest.
Scale and sustainability: Pilots rarely scale; SHG enterprises remain small with weak market links.
Regulatory friction: FCRA and tax compliance costs fall hardest on small groups; government cites national interest and diversion of funds.
Elite capture: Leaders of groups and cooperatives can become gatekeepers.
Substitution risk: Private provision may let the State withdraw from core duties.
""",
        WF="""
Done: NGO-DARPAN registry (NITI Aayog); SHG federations as business correspondents; 'Lakhpati Didi' enterprise target; Social Stock Exchange.
Second ARC: A modern charities law; independent accreditation; simpler tax rules.
CSR Committee (2019): Align CSR with aspirational districts; allow carry-forward; no tokenism.
Cooperatives: Multi-State Cooperative Societies (Amendment) Act, 2023: election authority and ombudsman.
Proposal: Outcome-based contracts and third-party evaluation for partner NGOs.
Convergence: Link SHGs to panchayats, credit, skilling and markets.
""",
        Q="\"Self-help groups have emerged as the most effective institutional stakeholder in India's development process.\" Critically evaluate. (15 marks)",
        STEPS="""
Intro: define SHG; 1992 linkage; DAY-NRLM.
Contribution: financial inclusion, women's agency, delivery partner (nutrition, sanitation, banking correspondents).
Evidence: outreach numbers; Kudumbashree and JEEViKA as State models.
Limits: small enterprise size, uneven quality, regional skew, debt stress, dependence on promoters.
Comparison: NGOs, cooperatives, CSR complement rather than compete.
Way forward: federations, market links, skilling, digital credit history.
Conclusion: effective for inclusion; enterprise scale is the next test.
For 10 marks: three contributions, three limits.
""",
        THESIS="SHGs have delivered inclusion and agency at a scale no other non-State actor matches, but lasting income gains need federations, markets and finance beyond thrift and credit.",
        ASK="""
Critically evaluate: SHGs in rural development; wants outreach, agency and limits.
Discuss: CSR as a development instrument; wants Section 135, skew and reform.
Examine: role of donors and multilateral agencies; wants India's changing position.
Analyse: accountability of the voluntary sector; wants legal forms, FCRA, self-regulation.
Comment: cooperatives as a third way; wants 97th Amendment and governance problems.
""",
        FIGS="""
shg-count | SHG network under DAY-NRLM | About 10 crore rural women in roughly 90 lakh self-help groups | 2024-12-31 | 2027-04-30 | Ministry of Rural Development
csr-spend | Annual CSR expenditure reported by companies | About ₹30,000 crore in 2022-23 | 2023-03-31 | 2027-04-30 | Ministry of Corporate Affairs (National CSR Portal)
"""))

    n.append(N("gov", "digital-public-infrastructure", "Digital Public Infrastructure",
        "Digital Public Infrastructure: India Stack as a governance model",
        "India built shared digital rails for identity, payments and data exchange as public goods on which government and firms deliver services; the gains in inclusion come with risks of exclusion, privacy harm and concentration.",
        ["Aadhaar (Targeted Delivery of Financial and Other Subsidies, Benefits and Services) Act, 2016; K. S. Puttaswamy v. Union of India (2018)", "G20 New Delhi Leaders' Declaration (September 2023): G20 Framework for Systems of Digital Public Infrastructure", "Digital Personal Data Protection Act, 2023", "Economic Survey 2022-23, chapter on physical and digital infrastructure"],
        R="""
define | How did the G20 define DPI in 2023? | Shared digital systems that are secure and interoperable, built on open standards, to deliver equitable access to public and private services at societal scale. | core
layers | What are the three layers of India Stack? | Identity (Aadhaar, e-KYC), payments (UPI, Aadhaar-enabled payments) and data exchange (DigiLocker, Account Aggregator, consent framework). | core
jam | What is the JAM trinity? | Jan Dhan accounts, Aadhaar and mobile: the base for Direct Benefit Transfer, which began in 2013. | dimensions
aadhaar-case | What did the 2018 Aadhaar judgment decide? | Aadhaar is valid for subsidies and for PAN linkage; Section 57 use by private entities was struck down; not mandatory for bank accounts or SIMs. | value-adds
upi | Who runs UPI and when was it launched? | National Payments Corporation of India, a not-for-profit company promoted by RBI and banks; launched in 2016. | core
sectoral | Name four sectoral DPIs. | CoWIN (vaccination), Ayushman Bharat Digital Mission (health, 2021), ONDC (commerce, 2022), DIKSHA (education). | dimensions
g20 | What did India's G20 presidency secure on DPI? | A common framework, a Global DPI Repository and the One Future Alliance to support DPI in low and middle-income countries. | value-adds
""",
        CORE="""
¶ DPI is a **third path** between State-run monopolies and private walled gardens: government sets open protocols and public rails; many providers compete on top.
Design principles: Open APIs, interoperability, modularity, consent-based data sharing, minimal data.
Governance: UIDAI (statutory), NPCI (company under RBI oversight), National Health Authority, MeitY.
Why it matters for GS2: Changes delivery (targeting, leak-proofing), citizen-State interface, and India's foreign-policy offer to the Global South.
Legal base: Aadhaar Act 2016; Payment and Settlement Systems Act 2007; DPDP Act 2023.
""",
        DIM="""
Inclusion | Low-cost identity and accounts brought the unbanked into formal finance | Jan Dhan from 2014
Welfare delivery | Direct transfers cut intermediaries and duplicate beneficiaries | DBT across several hundred schemes
Economy | Near-zero-cost payments; credit from data trails | UPI; Account Aggregator (2021)
State capacity | Reusable building blocks shorten roll-out of new schemes | CoWIN built on the same stack
Federal | States plug in their own services | State family databases and service portals
Diplomacy | Export of UPI and identity know-how | UPI links with Singapore, UAE, France, Mauritius, Sri Lanka, Nepal, Bhutan
""",
        VAL="""
Aadhaar | 2009 | First number issued in 2010; statutory backing in 2016
Direct Benefit Transfer | 2013 | Subsidies to bank accounts
Unified Payments Interface | 2016 | Real-time interoperable payments
Puttaswamy v. Union of India (Aadhaar) | 2018 | Validity with limits; proportionality
Account Aggregator framework | 2021 | Consent-based financial data sharing under RBI
ONDC | 2022 | Open network to unbundle e-commerce platforms
G20 New Delhi Declaration | 2023 | DPI framework and repository
Digital Personal Data Protection Act | 2023 | Consent, purpose limitation, Data Protection Board
Justice Srikrishna Committee | 2018 | Data protection framework: 'a free and fair digital economy'
""",
        ISS="""
Exclusion: Biometric failure, poor connectivity or seeding errors can deny rations and pensions to the eligible.
Privacy and surveillance: Linking databases enables profiling; the DPDP Act gives the State wide exemptions.
Concentration: Two apps handle most UPI volume; the market-share cap has been repeatedly deferred.
Fraud and security: Rising digital payment fraud; breaches of linked databases.
Digital divide: Gender and rural gaps in smartphone and internet use.
Accountability: Key operators are companies or missions outside direct parliamentary scrutiny; grievance redress is thin.
Sustainability: Zero merchant charges leave banks and apps without revenue to invest.
""",
        WF="""
Done: Offline and feature-phone UPI; face authentication; exception-handling rules in the ration system; DPDP Rules notified.
Supreme Court (2018): No denial of benefits for authentication failure; minimal data retention.
Srikrishna Committee: Independent regulator and strong purpose limits.
RBI and NPCI: Enforce the market-share cap; fund security through a viable pricing model.
Proposal: A statutory framework for DPI governance with audit and grievance redress.
Global: Share modules through the Global DPI Repository with safeguards by design.
""",
        Q="\"Digital Public Infrastructure has transformed service delivery in India, but technology cannot substitute for accountable institutions.\" Discuss. (15 marks)",
        STEPS="""
Intro: G20 definition; three layers of India Stack.
Transformation: inclusion (JAM), DBT, payments, pandemic response.
Governance gains: lower leakage, speed, reusable platforms, federal adoption.
Limits: exclusion errors, privacy, concentration, fraud, digital divide.
Institutions needed: data protection enforcement, grievance redress, statutory oversight, offline alternatives.
Conclusion: DPI is a means; rights and remedies make it public.
For 10 marks: three gains, three limits, one institutional fix.
""",
        THESIS="DPI lowers the cost of reaching every citizen, yet its public character depends on legal safeguards, working grievance redress and alternatives for those the technology fails.",
        ASK="""
Discuss: DPI as a tool of inclusive governance; wants layers and outcomes.
Critically examine: Aadhaar-based welfare delivery; wants savings claims against exclusion evidence.
Analyse: privacy and data protection in DPI; wants Puttaswamy tests and the 2023 Act.
Evaluate: DPI in India's foreign policy; wants G20 outcomes and UPI linkages.
Comment: market concentration in UPI; wants the cap and the pricing issue.
""",
        SVGB=stack("stack", [("Services on top", "banks, apps, schemes, start-ups"), ("Data layer", "DigiLocker, Account Aggregator"), ("Payments layer", "UPI, AePS"), ("Identity layer", "Aadhaar, e-KYC")],
                   "Four stacked layers: identity at the base, then payments, then data exchange, with public and private services on top.",
                   "Draw the stack bottom-up: public rails below, competing providers above."),
        FIGS="""
upi-volume | UPI transactions in a month | Above 20 billion (first crossed in August 2025) | 2025-08-31 | 2027-03-31 | National Payments Corporation of India
p-dpdp | Digital Personal Data Protection Rules | Notified in November 2025 with phased commencement | 2025-11-14 | 2027-06-01 | Ministry of Electronics and Information Technology
"""))

    n.append(N("gov", "e-governance", "e-Governance",
        "e-Governance: models, successes, limits and the SMART test",
        "e-Governance uses ICT to make government simple, accountable, responsive and transparent; India's experience shows that technology works when processes are re-engineered and access gaps are closed first.",
        [ARC + ", 11th Report: Promoting e-Governance, The SMART Way Forward (2008)", "National e-Governance Plan (2006) and e-Kranti (2015), Ministry of Electronics and Information Technology", "Information Technology Act, 2000", "National e-Governance Service Delivery Assessment (Department of Administrative Reforms and Public Grievances)"],
        R="""
smart | What does SMART governance stand for? | Simple, Moral, Accountable, Responsive and Transparent. | core
models | Name the four interaction models. | G2C (citizen), G2B (business), G2G (government) and G2E (employee). | core
negp | What was the National e-Governance Plan? | Approved in 2006: mission mode projects (27, later 31), with State Wide Area Networks, State Data Centres and Common Services Centres as core infrastructure. | value-adds
digital-india | When was Digital India launched and what are its vision areas? | 1 July 2015: infrastructure as a utility to every citizen, governance and services on demand, digital empowerment of citizens. | value-adds
it-act | Which law gives legal recognition to electronic records and signatures? | The Information Technology Act, 2000 (Sections 4 to 10A). | core
arc11 | What is the Second ARC's central lesson on e-governance? | It is about governance reform, not computers: re-engineer processes first, then automate; build capacity and manage change. | way-forward
stages | What are the UN stages of e-government maturity? | Emerging, enhanced, transactional and connected presence. | dimensions
""",
        CORE="""
¶ **e-Government** is putting existing services online; **e-governance** is redesigning the relationship between State and citizen with ICT: fewer visits, less discretion, traceable decisions.
Goals: Better delivery, transparency, efficiency within government, citizen participation.
Pillars: People, process, technology, resources (Second ARC).
Infrastructure: BharatNet, State Data Centres, MeghRaj cloud, Common Services Centres.
Platforms: UMANG (2017), MyGov (2014), CPGRAMS, e-Office, GeM (2016), PFMS, DigiLocker.
Legal: IT Act 2000; State Right to Public Services Acts make online timelines enforceable.
""",
        DIM="""
Service delivery | Single-window, faceless services reduce rent-seeking | Passport Seva; e-District; faceless tax assessment (2020)
Transparency | Records and procurement online | Bhoomi land records (Karnataka, 2001); GeM
Accountability | Dashboards and time stamps expose delay | PRAGATI (2015); CPGRAMS
Participation | Consultation and feedback at scale | MyGov; RTI online
Inclusion | Assisted access for those without devices or literacy | Common Services Centres; Bhashini for languages
Internal efficiency | Paperless files and integrated finance | e-Office; PFMS
""",
        VAL="""
Gyandoot, Dhar (Madhya Pradesh) | 2000 | Early rural intranet kiosks
Bhoomi, Karnataka | 2001 | Computerised land records; reduced petty corruption
e-Seva, Andhra Pradesh | 2001 | One-stop bill and certificate centres
National e-Governance Plan | 2006 | Mission mode projects
Second ARC, 11th Report | 2008 | SMART way forward
Digital India | 2015 | Nine pillars; umbrella programme
NeSDA | 2019 | Benchmarking of State and central portals by DARPG
UN E-Government Survey | 2024 | Biennial index; India in the 'high' development group
National Data Governance Framework Policy (draft) | 2022 | Sharing of non-personal government data
""",
        ISS="""
Digital divide: Access and skills vary by gender, income, language and region; online-only delivery can exclude.
Automation without reform: Old forms and approvals moved online unchanged.
Silos: Departments build separate systems that do not talk to each other.
Cybersecurity and privacy: Ransomware attacks on public systems; large citizen databases.
Sustainability: Projects falter after the champion officer leaves or funding ends.
Capacity: Shortage of in-house technical staff; vendor lock-in.
Accountability of algorithms: Automated decisions without explanation or appeal.
""",
        WF="""
Done: e-Kranti principles ('transformation, not translation'); India Enterprise Architecture; NeSDA rankings; Digital India extension.
Second ARC: Business process re-engineering before automation; clear goals; public-private partnership with safeguards.
Second ARC: Capacity building and change management in every department.
Standards: Interoperability and open APIs; once-only data collection.
Access: Assisted modes and offline alternatives kept open; local-language and voice interfaces.
Trust: Data protection compliance, security audits, human review of automated decisions.
""",
        Q="\"e-Governance is not about 'e' but about governance.\" Elucidate with Indian examples, and identify what limits its impact. (15 marks)",
        STEPS="""
Intro: e-government versus e-governance; SMART.
Process reform examples: Bhoomi, Passport Seva, faceless assessment.
Accountability examples: PRAGATI, CPGRAMS, GeM.
Limits: digital divide, silos, automation without re-engineering, security.
What fixes it: Second ARC's sequence; interoperability; assisted access.
Conclusion: technology amplifies whatever process it is given.
For 10 marks: two examples, three limits.
""",
        THESIS="ICT improves government only where procedures are simplified and responsibility fixed first; otherwise it digitises delay and adds a new barrier for the unconnected.",
        ASK="""
Elucidate: e-governance as governance reform; wants process re-engineering examples.
Discuss: role of e-governance in transparency and accountability; wants specific platforms.
Critically examine: digital divide as a constraint; wants data and assisted-access remedies.
Evaluate: National e-Governance Plan and Digital India; wants infrastructure, services, gaps.
Suggest: measures to secure citizen data in e-governance; wants law, architecture, audit.
""",
        ANGLE="Process reform and delivery; the Digital Public Infrastructure sheet covers the stack and the recent-developments sheet covers current law.",
        FIGS="""
internet-gap | Women and men aged 15 to 49 who have ever used the internet (NFHS-5, 2019-21) | 33.3% of women; 57.1% of men | 2021-11-24 | 2027-06-01 | Ministry of Health and Family Welfare (NFHS)
"""))

    n.append(N("gov", "effective-implementation", "Effective implementation",
        "Policy implementation: why good policies fail and how to fix delivery",
        "Indian policies fail less in design than in delivery: weak last-mile capacity, fragmented responsibility and poor feedback. Fixes that work combine simple design, direct transfers, real-time data and local accountability.",
        [ARC + ", 12th Report: Citizen Centric Administration (2009) and 13th Report (2009)", "NITI Aayog, Development Monitoring and Evaluation Office: Output-Outcome Monitoring Framework", "Report of the Sub-Group of Chief Ministers on Rationalisation of Centrally Sponsored Schemes (NITI Aayog, 2015)", "Comptroller and Auditor General of India: performance audit reports on flagship schemes"],
        R="""
gap | What is the 'implementation gap'? | The distance between a policy's stated objectives and what is delivered, caused by design flaws, capacity deficits or weak incentives. | core
errors | What are the two targeting errors? | Exclusion error: eligible persons left out. Inclusion error: ineligible persons covered. | dimensions
css | How did the 2015 Chief Ministers' sub-group classify Centrally Sponsored Schemes? | Core of the core, core and optional, with different Centre-State sharing ratios. | value-adds
dmeo | What is the DMEO? | Development Monitoring and Evaluation Office, attached to NITI Aayog since 2015; runs the Output-Outcome Monitoring Framework. | value-adds
adp | What is the Aspirational Districts Programme? | Launched in January 2018 for 112 districts: convergence, collaboration and competition, ranked monthly on 49 indicators in five themes. | value-adds
pragati | What does PRAGATI do? | A 2015 platform where the Prime Minister reviews stalled projects and grievances with Union Secretaries and Chief Secretaries. | way-forward
lipsky | What is 'street-level bureaucracy'? | Michael Lipsky's term (1980) for front-line staff whose discretion effectively makes policy for the citizen. | core
""",
        CORE="""
¶ Implementation is the stage where a policy becomes action: rules, budgets, staff, procurement, delivery and feedback. The GS2 syllabus asks for 'issues arising out of design and implementation'.
Design issues: Unclear objectives, one-size-fits-all norms, complex eligibility, unfunded mandates.
Delivery issues: Vacancies, delayed fund flow, poor coordination, leakage, weak monitoring.
Two lenses: Top-down (clear goals, compliance) and bottom-up (front-line discretion, local adaptation).
Lant Pritchett: India as a 'flailing State': a capable head poorly connected to its limbs.
""",
        DIM="""
Design | Simple, universal or self-targeting schemes leak less than complex targeted ones | MGNREGA's self-selection; universal PDS in some States
Capacity | Front-line posts vacant; staff overloaded with schemes | Health, anganwadi and local-body cadres
Finance | Funds arrive late in the year; parking and unspent balances | Single Nodal Agency model and PFMS since 2021
Coordination | Many ministries serve one beneficiary | Convergence in nutrition and aspirational districts
Federal | Central norms versus State priorities and matching-share burden | Centrally Sponsored Scheme rationalisation
Accountability | Outlays tracked, outcomes not | Outcome budget since 2005; OOMF since 2017-18
""",
        VAL="""
Rajiv Gandhi's remark on leakage | 1985 | Only a fraction of each rupee reaches the poor: the classic statement of the problem
B. K. Chaturvedi Committee | 2011 | Restructure and reduce Centrally Sponsored Schemes; flexi-funds
Sub-Group of Chief Ministers | 2015 | Core and optional schemes
Direct Benefit Transfer | 2013 | Removing intermediaries
PRAGATI | 2015 | Top-level project monitoring
Aspirational Districts Programme | 2018 | Data-driven competition; extended to blocks in 2023
Social audit under MGNREGA | 2005 | Community verification of works and payments
Second ARC, 12th Report | 2009 | Citizen-centric delivery; single-window
CAG performance audits | ongoing | Independent evidence on delivery gaps
""",
        ISS="""
Scheme proliferation: Hundreds of small schemes spread thin administrative attention.
Input focus: Success measured by expenditure and assets created, not by learning, health or income.
Data quality: Self-reported dashboards can overstate progress; surveys lag.
Transfers and tenure: Frequent transfers of district officers break continuity.
Elite capture and corruption: Local power relations distort beneficiary selection.
Low awareness: Entitlements unknown to the intended users.
Technology dependence: Authentication and connectivity failures at the last mile.
""",
        WF="""
Done: DBT, Single Nodal Agency, Output-Outcome Framework, Aspirational Districts and Blocks, saturation approach to schemes.
Second ARC: Delegate to the cutting edge; single-window service; simplify procedures.
Fifteenth Finance Commission: Fewer, larger schemes with stable funding and third-party evaluation.
Evaluation: Independent concurrent evaluation with public results (DMEO).
Community: Statutory social audit and grievance redress with penalties.
People: Fill front-line vacancies; fixed tenure; training under Mission Karmayogi.
""",
        Q="\"In India the problem is not the lack of good policies but of their implementation.\" Analyse the causes and suggest measures. (15 marks)",
        STEPS="""
Intro: implementation gap; 'flailing State'.
Design causes: complexity, uniform norms, targeting errors.
Capacity and finance causes: vacancies, fund-flow delay, proliferation.
Accountability causes: input focus, weak feedback, transfers.
What has worked: DBT, aspirational districts, PRAGATI, social audit.
Measures: fewer schemes, outcome evaluation, front-line capacity, community oversight.
Conclusion: design for the capacity that exists, then build capacity.
For 10 marks: one cause per head, three measures.
""",
        THESIS="Implementation improves when schemes are simple enough for the front line to run, money and data move in real time, and citizens can verify and complain.",
        ASK="""
Analyse: causes of poor implementation of welfare schemes; wants design, capacity, accountability.
Discuss: role of technology in plugging leakages; wants DBT and its limits.
Evaluate: Aspirational Districts Programme as a delivery model; wants method and critique.
Critically examine: Centrally Sponsored Schemes and State flexibility; wants 2015 classification.
Suggest: measures for outcome-based governance; wants OOMF, evaluation, social audit.
""",
        SVGB=flow("chain", [("Design", "rules, targeting"), ("Funds", "release, flow"), ("Front line", "staff, delivery"), ("Beneficiary", "access, use"), ("Feedback", "audit, data")],
                  "Five boxes in a row from design through funds, front line and beneficiary to feedback, with a dashed arrow from feedback back to design.",
                  "Locate each failure on this chain in the answer; the return arrow is the step most schemes lack.", loop="evaluation should change the design")))
    return n
