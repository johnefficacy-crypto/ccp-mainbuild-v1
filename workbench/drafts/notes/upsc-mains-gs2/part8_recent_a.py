"""UPSC Mains GS2 notes, part 8a: 'Recent developments' units, institutions and governance (6 notes).

Guide 9.4: background first; every development sits in a figures block with stale_by within six months.
"""
from part0_helpers import *

BG = ["Background", "Standing position", "Source"]
S = "2027-03-31"


def build():
    n = []

    n.append(N("inst", "recent-electoral-political-process-reform", "Recent developments: electoral & political-process reform",
        "Recent developments: electoral and political-process reform",
        "Electoral reform since 2023 turns on four questions: who appoints the Election Commission, how rolls are revised, how parties are funded, and whether elections should be held together.",
        [CONST + ": Articles 324 to 329, 82, 83 and 172", "Representation of the People Acts, 1950 and 1951", "Chief Election Commissioner and Other Election Commissioners (Appointment, Conditions of Service and Term of Office) Act, 2023", "Report of the High Level Committee on Simultaneous Elections (Ram Nath Kovind Committee, March 2024)"],
        R="""
art324 | What does Article 324 vest in the Election Commission? | Superintendence, direction and control of elections to Parliament, State Legislatures and the offices of President and Vice-President, including preparation of rolls. | core
anoop | What did Anoop Baranwal (2023) hold and how did Parliament respond? | Appointments on the advice of the Prime Minister, Leader of the Opposition and Chief Justice until a law was made; the 2023 Act replaced the Chief Justice with a Union Cabinet Minister. | dimensions
bonds | What did the Supreme Court decide on electoral bonds? | ADR v. Union of India (15 February 2024): the scheme and unlimited corporate funding violate voters' right to information under Article 19(1)(a). | dimensions
vvpat | What is the present VVPAT rule? | Slips of five randomly chosen polling stations per Assembly segment are counted; in April 2024 the Court refused full counting and a return to ballot papers. | dimensions
sir | What is a Special Intensive Revision? | A fresh house-to-house preparation of the electoral roll under Section 21(3) of the 1950 Act, as distinct from annual summary revision. | core
onoe | What did the Kovind Committee recommend? | Simultaneous Lok Sabha and Assembly polls as a first step, local bodies within 100 days, and a common electoral roll. | dimensions
""",
        CORE="""
¶ Electoral law rests on **Article 324** (plenary powers of the Commission), **Article 326** (adult suffrage) and the two Representation of the People Acts. Reform has come from three sources: committees, the Supreme Court and the Commission's own orders.
Appointment: A selection committee under the 2023 Act; removal of the Chief Election Commissioner only like a Supreme Court judge.
Rolls: Electoral Registration Officers prepare them; citizenship and ordinary residence are the tests.
Funding: Company donations uncapped since 2017; no ceiling on party spending; candidates' limits apply.
""",
        DIM="""
Commission's independence | Selection by Prime Minister, a Cabinet Minister and Leader of the Opposition | 2023 Act, Section 7; challenge pending in the Supreme Court
Roll revision | Summary revision each year; intensive revision when ordered | RPA 1950, Section 21; Registration of Electors Rules, 1960
Political finance | Bonds scheme struck down; electoral trusts and cash below ₹20,000 continue | ADR (2024)
Voting technology | EVM with VVPAT; limited slip verification | ADR v. ECI (April 2024)
Election cycle | Separate Union and State elections since the late 1960s | Kovind Committee (2024)
""",
        DIMCOLS=BG,
        VAL="""
Dinesh Goswami Committee | 1990 | Electoral reforms blueprint
Indrajit Gupta Committee | 1998 | State funding in kind
Law Commission, 255th Report | 2015 | Collegium for the Commission; finance transparency
Lily Thomas v. Union of India | 2013 | Immediate disqualification on conviction
Anoop Baranwal v. Union of India | 2023 | Independent selection until a law is made
ADR v. Union of India | 2024 | Electoral bonds unconstitutional
ADR v. Election Commission of India | 2024 | EVM-VVPAT system upheld
Kovind Committee | 2024 | Simultaneous elections
""",
        ISS="""
Roll revision debate: The Commission says intensive revision removes dead, shifted and ineligible entries; petitioners and opposition parties say document demands risk excluding the poor and migrants, and that citizenship is not for the Commission to decide.
Appointments: Critics say an executive majority on the panel weakens independence; the Government says Parliament has legislated as the Court invited it to.
Simultaneous elections: Savings and policy continuity against federal concerns and the fate of mid-term dissolutions.
Funding after bonds: No transparent replacement; cash and trusts dominate.
Custody and office: The 130th Amendment Bill is defended as probity and opposed as open to misuse.
""",
        WF="""
Law Commission (255th Report): A collegium for appointments and a permanent secretariat for the Commission.
Supreme Court (2024): Symbol-loading units to be sealed; candidates may seek verification of machine memory.
Kovind Committee: Constitutional amendments with an 'appointed date'; unexpired-term elections after early dissolution.
Finance: Cap on party expenditure, digital donations, audited accounts published by the Commission.
Rolls: Clear published procedure, appeal rights and Aadhaar-linked de-duplication with safeguards.
""",
        Q="\"Recent electoral reforms have raised as many questions about the independence and inclusiveness of the process as they have answered.\" Discuss. (15 marks)",
        STEPS="""
Intro: Article 324; free and fair elections as basic structure (Indira Gandhi v. Raj Narain, 1975).
Appointments: Anoop Baranwal, 2023 Act, the challenge.
Funding: bonds judgment; gap that remains.
Rolls: intensive revision; accuracy against exclusion; the Court's interim directions.
Cycle: simultaneous elections Bill; arguments both ways.
Way forward: Law Commission and committee recommendations; consensus.
For 10 marks: three reforms, one question each, two remedies.
""",
        THESIS="Each recent change addresses a real defect, and each needs procedural safeguards and wider agreement if it is to raise public trust in elections.",
        ASK="""
Discuss: independence of the Election Commission after the 2023 Act; wants judgment, law, critique.
Critically examine: simultaneous elections; wants committee, Bill, federal concerns.
Analyse: political funding after the electoral bonds verdict; wants ruling and options.
Examine: intensive revision of electoral rolls; wants legal basis and both positions.
Comment: EVM-VVPAT verification; wants 2024 ruling and safeguards.
""",
        PRE="pre-pol-election-and-representation", ANGLE="Reform debates of 2023-26; the Prelims note holds composition and powers.",
        CONTESTED="Special Intensive Revision; 2023 appointments Act; simultaneous elections; 130th Amendment Bill.",
        FIGS=f"""
sir | Special Intensive Revision of electoral rolls | Begun in Bihar in June 2025; extended to 12 States and Union Territories from November 2025 | 2025-11-04 | {S} | Election Commission of India
sir-sc | Supreme Court on the Bihar revision | Interim orders: publish deleted names with reasons; accept Aadhaar as a twelfth document | 2025-09-08 | {S} | Supreme Court of India
p-129 | Constitution (129th Amendment) Bill, 2024 on simultaneous elections | Before a Joint Parliamentary Committee; not passed | 2026-07-11 | {S} | Lok Sabha Secretariat
p-130 | Constitution (130th Amendment) Bill, 2025 (ministers in custody for 30 days lose office) | Before a Joint Parliamentary Committee; not passed | 2026-07-17 | {S} | Lok Sabha Secretariat
p-132 | Constitution (132nd Amendment) Bill, 2026 (Lok Sabha up to 850 seats; delimitation; women's reservation) | Passed by both Houses in December 2026; State ratification and assent awaited | 2026-12-03 | {S} | Ministry of Law and Justice
p-cec | Chief Election Commissioner | Gyanesh Kumar, since 19 February 2025 | 2025-02-19 | {S} | Election Commission of India
"""))

    n.append(N("inst", "recent-federalism-reservation-constitutional-status", "Recent developments: federalism, reservation & constitutional status",
        "Recent developments: federalism, reservation and constitutional status",
        "Recent federal debates centre on Governors and assent, fiscal sharing, delimitation and women's reservation, sub-classification and caste enumeration, and the status of Jammu and Kashmir, Ladakh and Manipur.",
        [CONST + ": Articles 200, 201, 143, 280, 82, 15(4), 16(4), 334A, 356", "State of Tamil Nadu v. Governor of Tamil Nadu (2025); Special Reference No. 1 of 2025", "State of Punjab v. Davinder Singh (2024); In re Article 370 of the Constitution (2023)", "Report of the Sixteenth Finance Commission (2025)"],
        R="""
art200 | What options does Article 200 give a Governor on a Bill? | Assent, withhold assent, return it (if not a Money Bill) for reconsideration, or reserve it for the President. | core
tn | What did the April 2025 Tamil Nadu judgment hold? | A Governor cannot sit on Bills indefinitely; the two-judge Bench set timelines and treated ten re-passed Bills as assented using Article 142. | dimensions
ref | What did the Court say in the Presidential Reference? | Courts cannot prescribe fixed timelines or 'deemed assent' for Governors or the President, though prolonged, unexplained inaction is open to limited judicial review. | dimensions
davinder | What did Davinder Singh (2024) decide? | By 6:1, States may sub-classify Scheduled Castes for reservation on quantifiable data; E. V. Chinnaiah (2004) overruled. | dimensions
art370 | What did the 2023 Article 370 judgment direct? | Upheld abrogation; statehood for Jammu and Kashmir 'at the earliest'; Assembly elections by September 2024. | dimensions
indra | What ceiling did Indra Sawhney (1992) set? | Reservations should not exceed 50% save in extraordinary situations; creamy layer excluded among OBCs. | value-adds
""",
        CORE="""
¶ Three strands run through this unit. **Federalism**: the Union-State balance in assent to Bills, finance and representation. **Reservation**: who qualifies, on what data and within what ceiling. **Constitutional status**: special arrangements for particular territories.
Governor: Constitutional head bound by ministerial advice except where the Constitution gives discretion (Shamsher Singh, 1974; Nabam Rebia, 2016).
Representation: Seats frozen on the 1971 census until the first census after 2026 (84th Amendment).
""",
        DIM="""
Governors and Bills | Assent powers have no time limit in the text | Articles 200 and 201; Punchhi Commission suggested six months
Fiscal federalism | Vertical share of States and horizontal formula set every five years | Article 280
Delimitation | Seat readjustment after each census, frozen since 1976 | Articles 82 and 170; 84th Amendment
Women's reservation | One-third of seats, tied to a delimitation | 106th Amendment, Article 334A
Sub-classification | Permitted within Scheduled Castes | Davinder Singh (2024)
Territorial status | Jammu and Kashmir reorganised into two Union Territories in 2019 | Article 370 judgment (2023)
""",
        DIMCOLS=BG,
        VAL="""
S. R. Bommai v. Union of India | 1994 | Limits on Article 356; federalism as basic structure
Indra Sawhney v. Union of India | 1992 | 50% ceiling; creamy layer
Janhit Abhiyan v. Union of India | 2022 | EWS quota upheld 3:2
In re Article 370 | 2023 | Abrogation upheld
State of Punjab v. Davinder Singh | 2024 | Sub-classification
Sarkaria Commission | 1988 | Governor's role
Punchhi Commission | 2010 | Time limit for assent; fixed tenure for Governors
106th Amendment | 2023 | Women's reservation
""",
        ISS="""
Assent after the Reference: States governed by opposition parties see the advisory opinion as leaving them without a timely remedy; the Union's position is that courts cannot rewrite Articles 200 and 201.
Delimitation: Population-based readjustment rewards States with higher growth; southern and some other States seek protection of their share. The Union has said no State will lose seats.
Fiscal space: Cesses and surcharges stay outside the divisible pool.
Reservation ceiling: State laws crossing 50% are repeatedly struck down; demands for Ninth Schedule protection continue.
Caste enumeration: Supporters see evidence for policy; critics fear hardened identities and new quota demands.
Statehood: Jammu and Kashmir awaits restoration; Ladakh seeks constitutional safeguards.
""",
        WF="""
Punchhi Commission: Six-month limit for decisions on Bills; Governors with fixed tenure and impeachment-like removal.
Supreme Court (2025 opinion): Constitutional authorities to act within a reasonable time; dialogue over deadlock.
Finance Commission: Limit reliance on cesses; predictable transfers.
Delimitation: A formula that balances population with a floor for every State, settled by consultation in the Inter-State Council.
Statehood: A time-bound roadmap, as the Court's 2023 direction contemplates.
""",
        Q="\"Recent disputes over assent to Bills, delimitation and fiscal transfers show that Indian federalism is being renegotiated.\" Examine. (15 marks)",
        STEPS="""
Intro: federalism as basic structure (Bommai); 'indestructible Union of destructible States'.
Assent: Tamil Nadu judgment, then the Reference opinion; what remains open.
Representation: frozen seats, the 132nd Amendment Bill, concerns of slow-growing States.
Finance: Sixteenth Finance Commission, GST changes, cesses.
Assessment: cooperative institutions under-used; litigation fills the gap.
Way forward: Punchhi, Inter-State Council, consensus formula.
For 10 marks: three disputes, two reforms.
""",
        THESIS="The text of the Constitution has changed little; what is being renegotiated is practice, and it will hold only if settled through federal consultation instead of litigation alone.",
        ASK="""
Examine: Governor's role in assent to Bills after 2025; wants judgment and Reference.
Discuss: delimitation and federal balance; wants freeze, Bill, concerns.
Critically analyse: sub-classification of Scheduled Castes; wants Davinder Singh and creamy-layer debate.
Evaluate: caste enumeration in the census; wants arguments both ways.
Comment: restoration of statehood to Jammu and Kashmir; wants 2023 direction and status.
""",
        PRE=["pre-pol-centre-state-relations", "pre-pol-special-provisions-for-states-and-areas"], ANGLE="Developments of 2023-26 in federal practice; Prelims notes hold the articles.",
        CONTESTED="Governors and assent; delimitation; caste enumeration; reservation ceiling; Jammu and Kashmir and Ladakh.",
        FIGS=f"""
p-ref | Special Reference No. 1 of 2025 (advisory opinion) | 20 November 2025: no judicially fixed timelines and no deemed assent under Articles 200 and 201 | 2025-11-20 | {S} | Supreme Court of India
p-fc | Sixteenth Finance Commission (2026-27 to 2030-31) | States' share kept at 41%; income distance 42.5%; new 10% weight for contribution to GDP | 2026-02-01 | {S} | Ministry of Finance
p-132 | Constitution (132nd Amendment) Bill, 2026 | Passed by both Houses in December 2026: Lok Sabha up to 850 seats, each State's seats up 50%; ratification awaited | 2026-12-03 | {S} | Ministry of Law and Justice
p-131 | Constitution (131st Amendment) Bill, 2026 | Defeated in the Lok Sabha on 17 April 2026 for want of a two-thirds majority | 2026-04-17 | {S} | Lok Sabha Secretariat
p-census | Census 2027 | Reference date 1 March 2027; digital; caste to be enumerated in the population phase | 2026-01-07 | {S} | Office of the Registrar General of India
p-jk | Jammu and Kashmir | Union Territory with a legislature; statehood not restored | 2026-10-31 | {S} | Ministry of Home Affairs
p-manipur | President's Rule in Manipur | Imposed 13 February 2025; revoked 4 February 2026 | 2026-02-04 | {S} | Ministry of Home Affairs
"""))

    n.append(N("inst", "recent-judiciary-rights-rule-of-law", "Recent developments: judiciary, rights & rule of law",
        "Recent developments: judiciary, rights and the rule of law",
        "The courts have recently drawn lines on executive demolitions, arrest and bail, speech and personal law, while their own accountability, appointments and backlog are under scrutiny; new criminal codes have replaced the colonial statutes.",
        [CONST + ": Articles 14, 19, 21, 22, 124 to 147, 217 and 218", "Bharatiya Nyaya Sanhita, Bharatiya Nagarik Suraksha Sanhita and Bharatiya Sakshya Adhiniyam, 2023", "In Re: Directions in the matter of demolition of structures (2024)", "Judges (Inquiry) Act, 1968"],
        R="""
codes | When did the new criminal laws take effect and what did they replace? | 1 July 2024; they replaced the Indian Penal Code 1860, Code of Criminal Procedure 1973 and Indian Evidence Act 1872. | core
demolition | What did the November 2024 demolition ruling require? | Fifteen days' written notice, a hearing, a reasoned order and videography; officials personally liable for unlawful demolition; the executive cannot punish by razing homes. | dimensions
arrest | What must the police supply on arrest? | Written grounds of arrest (Pankaj Bansal, 2023; Prabir Purkayastha, 2024), flowing from Article 22(1). | dimensions
removal | How is a judge removed? | Address by each House with a majority of total membership and two-thirds present and voting, after inquiry under the 1968 Act, for proved misbehaviour or incapacity. | core
njac | What happened to the NJAC? | The 99th Amendment and the 2014 Act were struck down in 2015; the collegium continues under the Memorandum of Procedure. | value-adds
sedition | What is the status of sedition? | Section 124A IPC was put in abeyance in May 2022; Section 152 of the new Sanhita penalises acts endangering sovereignty, unity and integrity. | dimensions
""",
        CORE="""
¶ 'Rule of law' in Indian doctrine means **government under law, equality before law and judicial review**, part of the basic structure. Recent developments test all three.
Judiciary's structure: Supreme Court, 25 High Courts, district courts; appointments by collegium since 1993.
Rights expansion: Article 21 now covers privacy (2017), dignity in death, protection from climate harm (M. K. Ranjitsinh, 2024) and digital access.
Criminal process: Bail as rule; reverse burdens under special laws (PMLA, UAPA) are the exception.
Accountability: In-house procedure (1999) for complaints against judges; removal only by Parliament.
""",
        DIM="""
Executive action | Demolitions need notice and hearing | 2024 demolition directions under Article 142
Personal liberty | Written grounds of arrest; bail under special laws when trials are delayed | Pankaj Bansal (2023); K. A. Najeeb (2021)
Free speech | Poetry and satire protected; police must read speech as a reasonable person would | Imran Pratapgarhi (2025)
Places of worship | Courts barred from registering new suits or ordering surveys pending challenge to the 1991 Act | Interim order, December 2024
Personal and minority law | Parts of the Waqf (Amendment) Act, 2025 stayed; rest in force pending hearing | Interim order, September 2025
Tribunals | Tenure and appointment provisions repeatedly struck down | Madras Bar Association rulings (2020, 2021, 2025)
Judicial accountability | In-house inquiry followed by a removal motion against a High Court judge | Judges (Inquiry) Act, 1968
""",
        DIMCOLS=BG,
        VAL="""
Second Judges Case | 1993 | Collegium
NJAC judgment | 2015 | Judicial primacy in appointments is basic structure
K. S. Puttaswamy v. Union of India | 2017 | Privacy
Vijay Madanlal Choudhary v. Union of India | 2022 | PMLA upheld; review pending
Pankaj Bansal v. Union of India | 2023 | Grounds of arrest in writing
Demolition directions | 2024 | Due process before razing property
Malimath Committee | 2003 | Criminal justice reform
Law Commission, 245th Report | 2014 | Judge strength by disposal rate
""",
        ISS="""
New codes: The Government presents them as decolonised and victim-centred with timelines and forensics; critics point to wider police custody, vague offences and the cost of transition.
Pendency: More than five crore cases; vacancies in High Courts; undertrials are about three-fourths of prisoners.
Appointments: Opacity of the collegium against fear of executive control; delays in clearing names.
Judicial conduct: The removal motion has revived calls for a statutory accountability mechanism.
Reach and restraint: Article 142 use, governance by court order, and the Reference on assent raise separation-of-powers questions.
""",
        WF="""
Supreme Court (2024): Uniform procedure for demolitions; accountability of officers.
Law Commission (245th Report): More judges, filled vacancies, case management.
Proposal: A Judicial Standards and Accountability law, lapsed in 2014, to be revisited.
Appointments: A transparent, time-bound Memorandum of Procedure; diversity on the Bench.
Criminal justice: Forensic capacity, training, and review of the new codes after data is available.
""",
        Q="\"The judiciary has lately been both a check on executive excess and itself a subject of demands for accountability.\" Discuss with recent examples. (15 marks)",
        STEPS="""
Intro: rule of law and judicial review as basic structure.
Check on the executive: demolitions, arrest safeguards, speech, tribunal independence.
Deference and limits: PMLA, the 2025 Reference opinion.
Accountability within: collegium debate, removal proceedings, pendency.
Legislative change: new criminal codes and their critique.
Way forward: appointments procedure, standards law, capacity.
Conclusion: authority rests on consistency and transparency.
For 10 marks: two examples each side, two reforms.
""",
        THESIS="The courts' recent record on liberty is strongest where they insist on procedure, and their own legitimacy needs the same insistence in appointments, conduct and delay.",
        ASK="""
Discuss: judicial accountability; wants removal process, in-house procedure, reform.
Critically examine: new criminal laws; wants changes and concerns.
Analyse: 'bulldozer justice' and due process; wants the 2024 directions.
Evaluate: collegium system; wants NJAC ruling and alternatives.
Comment: pendency and access to justice; wants data and remedies.
""",
        PRE="pre-pol-supreme-court-jurisdiction-and-composition", ANGLE="Developments since 2023; the Prelims note holds jurisdiction and appointments.",
        CONTESTED="New criminal codes; Waqf (Amendment) Act, 2025; Places of Worship Act; collegium; judicial removal proceedings.",
        FIGS=f"""
p-cji | Chief Justice of India | Justice Surya Kant, 53rd Chief Justice, since 24 November 2025 | 2025-11-24 | 2027-02-15 | Supreme Court of India
p-strength | Sanctioned strength of the Supreme Court | 38 including the Chief Justice, raised from 34 by a 2026 amendment Act | 2026-10-01 | {S} | Ministry of Law and Justice
p-varma | Removal proceedings against Justice Yashwant Varma | Motion admitted in the Lok Sabha and inquiry committee formed in August 2025; outcome to be checked | 2025-08-12 | {S} | Lok Sabha Secretariat
waqf | Waqf (Amendment) Act, 2025 | In force April 2025; Supreme Court interim order of 15 September 2025 stayed some provisions | 2025-09-15 | {S} | Supreme Court of India
tribunal | Tribunals Reforms Act, 2021 | Key tenure and appointment provisions struck down in November 2025 | 2025-11-19 | {S} | Supreme Court of India
pendency | Pending cases in all courts | More than 5 crore, of which about 4.6 crore in district courts | 2025-12-31 | {S} | National Judicial Data Grid
"""))

    n.append(N("gov", "recent-delivery-mechanisms-sectoral-missions", "Recent developments: delivery mechanisms & sectoral missions",
        "Recent developments: delivery mechanisms and sectoral missions",
        "Delivery now runs on the mission mode: fixed targets, saturation, direct transfers and dashboards. Recent changes replace or extend several flagship programmes and add new missions for farms, jobs and manufacturing.",
        ["Union Budget speeches 2024-25, 2025-26 and 2026-27 (Ministry of Finance)", "Viksit Bharat - Guarantee for Rozgar and Ajeevika Mission (Gramin) Act, 2025", "NITI Aayog: Aspirational Districts and Aspirational Blocks Programme documents", "Report of the Fifteenth Finance Commission (2020), chapter on Centrally Sponsored Schemes"],
        R="""
mission | What marks 'mission mode' delivery? | A defined outcome, deadline, dedicated structure, pooled funds, real-time monitoring and a named lead. | core
saturation | What is the saturation approach? | Reaching every eligible household in an area so that discretion and exclusion fall; used in the Viksit Bharat Sankalp Yatra (2023-24). | core
jam | What is the JAM trinity? | Jan Dhan accounts, Aadhaar and mobile, the base of direct benefit transfer since 2013-14. | core
sna | What are SNA and SNA-SPARSH? | Single Nodal Agency accounts for each scheme in each State (2021) and just-in-time release from the RBI to cut idle balances. | dimensions
abp | What is the Aspirational Blocks Programme? | Launched January 2023 for 500 blocks, extending the 2018 districts model of ranking on health, education, agriculture and infrastructure. | dimensions
gati | What is PM Gati Shakti? | A national master plan (2021) on a GIS platform so that ministries plan infrastructure together. | dimensions
""",
        CORE="""
¶ A delivery mechanism joins **design** (entitlement, target group), **finance** (sharing, release), **agency** (department, local body, mission) and **feedback** (data, audit, grievance).
Trend one: From department schemes to missions with deadlines.
Trend two: From subsidies in kind to transfers into accounts.
Trend three: From inputs to dashboards and ranking of States and districts.
Trend four: From Central Sector expansion to convergence of existing schemes in backward areas.
Standing concern: Centralised design, State matching shares, and thin front-line capacity.
""",
        DIM="""
Rural employment | A statutory guarantee of wage work since 2005 | MGNREGA, 2005
Drinking water | Functional household tap connections | Jal Jeevan Mission, 2019
Housing | Pucca houses with basic services | PMAY-Gramin (2016); PMAY-Urban (2015)
Agriculture | Income support and district convergence | PM-KISAN (2019)
Jobs and industry | Production- and employment-linked incentives | PLI schemes (2020 onward)
Energy | Rooftop solar for households | PM Surya Ghar (February 2024)
Backward regions | Ranking and convergence, no large new funds | Aspirational Districts (2018) and Blocks (2023)
""",
        DIMCOLS=BG,
        VAL="""
Direct Benefit Transfer | 2013 | Payments into accounts
Aspirational Districts Programme | 2018 | Competitive federalism in delivery
PM Gati Shakti | 2021 | Integrated infrastructure planning
Single Nodal Agency | 2021 | Fund-flow reform
Aspirational Blocks Programme | 2023 | Block as the unit
Viksit Bharat Sankalp Yatra | 2023 | Saturation campaign
CAG performance audits | annual | Evidence on delivery gaps
Fifteenth Finance Commission | 2020 | Third-party evaluation and pruning of schemes
Second ARC, 12th Report | 2009 | Citizen-centric administration
""",
        ISS="""
Rural employment change: The Government says the 2025 Act raises guaranteed days and links work to durable assets; critics say it dilutes a demand-driven right, shifts cost to States through 60:40 sharing and lets the Union cap allocations.
Targets over outcomes: Tap connections, houses and enrolments counted; functionality and use lag.
State finances: Matching shares strain poorer States.
Front line: Many missions rest on the same overstretched local staff.
Data quality: Dashboards depend on self-reported entries.
Deadline extension: Missions that miss targets are extended, which blunts accountability.
""",
        WF="""
Fifteenth Finance Commission: Fewer, larger schemes with stable funding and independent evaluation.
NITI Aayog: Outcome indicators and third-party verification for every mission.
CAG: Reconcile dashboards with field audits; act on findings.
States: Flexi-funds and local design within national goals.
Local bodies: Give panchayats and municipalities the funds and staff for operation and maintenance.
Citizens: Social audit and time-bound grievance redress in every mission.
""",
        Q="\"Mission-mode delivery has improved speed and coverage, but sustainability and accountability remain weak.\" Examine with reference to recent sectoral missions. (15 marks)",
        STEPS="""
Intro: define mission mode; examples.
Gains: scale and speed in water, housing, sanitation, energy; JAM and fund-flow reforms.
Recent changes: new rural employment law, extended water mission, farm-district and jobs schemes.
Weaknesses: functionality, State burden, capacity, data reliability, deadline drift.
The rural employment debate, both positions.
Way forward: outcomes, evaluation, local bodies, social audit.
Conclusion: from coverage to quality.
For 10 marks: three gains, three weaknesses.
""",
        THESIS="Missions get assets built quickly; keeping them working needs local institutions, verified outcomes and predictable sharing of costs between the Union and States.",
        ASK="""
Examine: mission-mode approach to delivery; wants features, gains, limits.
Critically analyse: replacement of MGNREGA by the 2025 Act; wants both positions.
Discuss: saturation and direct transfers as delivery tools; wants JAM and exclusion risks.
Evaluate: Aspirational Districts and Blocks model; wants method and evidence.
Comment: Jal Jeevan Mission's extension; wants coverage and functionality.
""",
        CONTESTED="VB-G RAM G Act replacing MGNREGA.",
        FIGS=f"""
p-vbg | Viksit Bharat - Guarantee for Rozgar and Ajeevika Mission (Gramin) Act, 2025 | Replaced MGNREGA from 1 July 2026; 125 days a household; 60:40 cost sharing | 2026-07-01 | {S} | Ministry of Rural Development
jjm | Jal Jeevan Mission | Extended to 2028; about 15.7 crore rural households (about 81%) with tap connections | 2025-12-31 | {S} | Ministry of Jal Shakti
dhan | PM Dhan-Dhaanya Krishi Yojana | Approved July 2025 for 100 low-productivity districts, converging 36 schemes; ₹24,000 crore a year for six years | 2025-07-16 | {S} | Ministry of Agriculture and Farmers Welfare
rozgar | PM Viksit Bharat Rozgar Yojana (employment-linked incentive) | From 1 August 2025; outlay about ₹1 lakh crore; aims at 3.5 crore jobs in two years | 2025-08-01 | {S} | Ministry of Labour and Employment
p-codes | Four labour codes | In force from 21 November 2025; central rules finalised 8 May 2026 | 2026-05-08 | {S} | Ministry of Labour and Employment
p-gst | GST rate structure | Mainly 5% and 18%, with 40% on sin and luxury goods, from 22 September 2025 | 2025-09-22 | {S} | GST Council
"""))

    n.append(N("gov", "recent-digital-governance-information-regimes", "Recent developments: digital governance & information regimes",
        "Recent developments: digital governance and information regimes",
        "India now has a data protection law in force, tighter platform rules and an AI framework beside a twenty-year-old right to information; the open question is how privacy, transparency and speech fit together.",
        ["Digital Personal Data Protection Act, 2023 and Digital Personal Data Protection Rules, 2025", "Right to Information Act, 2005, Section 8(1)(j)", "Information Technology Act, 2000 and Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021", "Justice K. S. Puttaswamy v. Union of India (2017)"],
        R="""
dpdp | What are the core ideas of the DPDP Act? | Consent-based processing by 'data fiduciaries', rights of 'data principals', duties, a Data Protection Board, and penalties up to ₹250 crore. | core
exempt | What exemptions does the DPDP Act allow the State? | Section 17: notified State instrumentalities may be exempted for sovereignty, security and public order; processing for research and statistics is also exempt. | dimensions
rti | How did the DPDP Act change the RTI Act? | Section 44(3) replaced Section 8(1)(j): personal information is exempt without the earlier 'larger public interest' test in that clause; Section 8(2) remains. | dimensions
shreya | What did Shreya Singhal (2015) decide? | Struck down Section 66A; read down Section 79 so that intermediaries act on court or government orders. | value-adds
test | What is the Puttaswamy test for restricting privacy? | Legality, legitimate aim, proportionality and procedural safeguards. | core
fcu | What happened to the government Fact Check Unit rule? | The 2023 amendment was struck down by the Bombay High Court in September 2024 (Kunal Kamra v. Union of India). | value-adds
""",
        CORE="""
¶ Two regimes meet here. The **information regime** (RTI Act 2005, proactive disclosure, open data) makes the State transparent to citizens. The **data regime** (DPDP Act, IT Act, Aadhaar Act, Telecommunications Act 2023) governs how citizens' data and online speech are handled.
Constitutional anchors: Article 19(1)(a) for information and speech; Article 21 for privacy.
Institutions: Central and State Information Commissions; Data Protection Board; MeitY; CERT-In; TRAI.
Digital public infrastructure: Aadhaar, UPI, DigiLocker, account aggregator; consent-based data sharing (DEPA).
AI: IndiaAI Mission (March 2024); a guidelines-based approach, not a standalone AI law.
""",
        DIM="""
Data protection | Consent, purpose limitation, breach notice, children's data safeguards | DPDP Act, 2023
State access | Broad exemptions; interception under telecom and IT law | DPDP Act, Section 17; Telecommunications Act, 2023
Transparency | RTI with privacy exemption widened | RTI Act, Section 8(1)(j) as substituted
Platforms | Due diligence, grievance officers, traceability on order | IT Rules, 2021
Blocking | Orders under Section 69A; notices under Section 79(3)(b) through a portal | Shreya Singhal (2015)
Synthetic media | Labelling and faster takedown duties for AI-generated content | IT Rules amendments
AI governance | Principles and sectoral regulators | India AI Governance Guidelines (2025)
""",
        DIMCOLS=BG,
        VAL="""
Right to Information Act | 2005 | Twenty years in 2025
K. S. Puttaswamy v. Union of India | 2017 | Privacy a fundamental right
Justice B. N. Srikrishna Committee | 2018 | Draft data protection law
Aadhaar judgment | 2018 | Proportionality applied
Anuradha Bhasin v. Union of India | 2020 | Internet shutdowns must be published and proportionate
IT Rules | 2021 | Intermediary due diligence
DPDP Act | 2023 | First data protection statute
Telecommunications Act | 2023 | Replaced the 1885 Telegraph Act
""",
        ISS="""
RTI and privacy: The Government says the amendment aligns RTI with the privacy right; transparency campaigners and several former Commissioners say officials can now refuse names, assets and records that expose wrongdoing.
Board's independence: Members are appointed by the Union, which is also the largest data fiduciary.
Exemptions: Wide State carve-outs without independent oversight of surveillance.
Speech: Takedown portals and shorter deadlines are defended as needed against deepfakes and fraud; platforms and civil-liberty groups see risks of over-removal.
Commissions: Vacancies and backlogs in Information Commissions.
""",
        WF="""
Srikrishna Committee: An independent regulator and judicial oversight of State access.
Supreme Court (Puttaswamy): Every intrusion to meet proportionality.
RTI: Use Section 8(2) public-interest override; proactive disclosure under Section 4.
Platforms: Reasoned, published blocking orders with review.
AI: Risk-based obligations, incident reporting, and liability clarity through existing laws.
Capacity: Fill Commission vacancies; build the Board's technical staff; digital literacy.
""",
        Q="\"The Digital Personal Data Protection Act protects privacy but may weaken the right to information.\" Critically examine. (15 marks)",
        STEPS="""
Intro: Puttaswamy; RTI Act as part of Article 19(1)(a).
What the DPDP Act and Rules do: consent, rights, Board, penalties.
The RTI amendment: old and new Section 8(1)(j).
Case for: privacy as a fundamental right; misuse of personal data.
Case against: loss of public-interest test; accountability of officials; exemptions for the State.
Reconciliation: Section 8(2), proportionality, independent oversight.
Conclusion: privacy for persons, transparency for power.
For 10 marks: provision, two arguments each way, one reconciliation.
""",
        THESIS="Privacy and transparency serve the same end, limiting arbitrary power; the law should shield private lives without shielding public acts.",
        ASK="""
Critically examine: DPDP Act and Rules; wants features, exemptions, Board.
Discuss: RTI at twenty; wants achievements, amendments, vacancies.
Analyse: regulation of online platforms and deepfakes; wants IT Rules and speech concerns.
Evaluate: India's approach to AI governance; wants mission, guidelines, gaps.
Comment: surveillance and the proportionality test; wants law and safeguards.
""",
        PRE="pre-sci-data-protection-and-digital-governance", ANGLE="Developments since 2023 and the RTI-privacy debate; the Prelims note holds the DPDP provisions.",
        CONTESTED="RTI amendment through the DPDP Act; takedown regime and synthetic-media rules.",
        FIGS=f"""
p-rules | Digital Personal Data Protection Rules, 2025 | Notified 14 November 2025; phased over 18 months, full compliance due about May 2027 | 2025-11-14 | {S} | Ministry of Electronics and Information Technology
p-board | Data Protection Board of India | Established by notification; chairperson and members not reported as appointed by November 2026 | 2026-11-01 | {S} | Ministry of Electronics and Information Technology
p-rti | Section 8(1)(j) of the RTI Act | Substituted text brought into force with the Rules in November 2025 | 2025-11-14 | {S} | Department of Personnel and Training
p-ai | India AI Impact Summit | New Delhi, 16-20 February 2026; declaration endorsed by about 88 countries and bodies | 2026-02-21 | {S} | Ministry of Electronics and Information Technology
sgi | IT Rules amendment on synthetically generated information | Notified February 2026: mandatory labelling of AI-generated content and shorter takedown time | 2026-02-10 | {S} | Ministry of Electronics and Information Technology
p-cic | Chief Information Commissioner | Raj Kumar Goyal, sworn in 15 December 2025 | 2025-12-15 | {S} | Central Information Commission
p-telecom | Telecommunications Act, 2023 | In force in phases from 26 June 2024; authorisation provisions notified in 2026 | 2026-08-21 | {S} | Department of Telecommunications
"""))

    n.append(N("gov", "recent-governance-indices-accountability", "Recent developments: governance indices & accountability",
        "Recent developments: governance indices and accountability",
        "Indices compress governance into ranks: global ones shape perception and are often disputed on method, while domestic ones drive competition among States. Use them as evidence with their limits stated.",
        ["Department of Administrative Reforms and Public Grievances: Good Governance Index 2021 and National e-Governance Service Delivery Assessment", "NITI Aayog: SDG India Index 2023-24; Fiscal Health Index 2025", "Transparency International: Corruption Perceptions Index 2025 (non-official)", "Economic Advisory Council to the Prime Minister working paper: Why India does poorly on global perception indices (2022)"],
        R="""
ggi | What is the Good Governance Index? | A DARPG index launched on 25 December 2019 (Good Governance Day) ranking States on ten sectors and 58 indicators; second edition 2021. | core
wgi | What are the World Bank's six governance indicators? | Voice and accountability, political stability, government effectiveness, regulatory quality, rule of law, control of corruption. | core
sdg | What does NITI Aayog's SDG India Index show? | A composite score of 71 in 2023-24, up from 66 in 2020-21; Kerala and Uttarakhand led. | dimensions
cpi | How is the Corruption Perceptions Index built? | From expert and business surveys of public-sector corruption, scored 0 to 100; it measures perception, not incidence. | dimensions
eac | What is the official critique of perception indices? | A 2022 EAC-PM paper said several rely on small expert panels and opaque methods, and urged engagement with data-based measures. | issues
ddgi | What is the District Good Governance Index? | A DARPG index at district level, first for Jammu and Kashmir (2022), then Gujarat and others. | dimensions
""",
        CORE="""
¶ An index is useful if it is **transparent in method, built on reliable data, comparable over time and actionable**. Mains answers should cite rank with year and source, then say what it measures.
Global families: Perception-based (CPI, press freedom, democracy indices) and data-based (HDI, SDG report, hunger index).
Domestic families: NITI Aayog indices (health, school education, SDG, fiscal health, export preparedness), DARPG indices, ministry rankings.
Purpose at home: Competitive federalism and outcome monitoring.
Accountability chain: Parliament and its committees, CAG, Lokpal and CVC, Information Commissions, courts, social audit, media.
""",
        DIM="""
Good Governance Index | Ten sectors; States in four groups | DARPG, 2019 and 2021
SDG India Index | 16 goals, State scores, front-runner categories | NITI Aayog, 2018 onward
Fiscal Health Index | Expenditure quality, revenue, debt for 18 major States; Odisha first | NITI Aayog, January 2025
Panchayat Devolution Index | Functions, funds, functionaries; Karnataka first | Ministry of Panchayati Raj, 2025
NeSDA | Online service delivery of States and ministries | DARPG, biennial
Global perception indices | Corruption, press freedom, democracy | Non-official bodies
Global data indices | Human development, SDGs, hunger | UNDP; SDSN; non-official publishers
""",
        DIMCOLS=["Index", "What it measures", "Publisher"],
        VAL="""
World Bank Governance Indicators | 1996 | Six dimensions
Human Development Index | 1990 | Health, education, income
Aspirational Districts ranking | 2018 | Delta ranking on outcomes
Good Governance Index | 2019 | Domestic benchmark
EAC-PM working paper | 2022 | Critique of perception indices
Lokpal and Lokayuktas Act | 2013 | Anti-corruption ombudsman; operational 2019
CPGRAMS | 2007 | Grievance portal; 21-day disposal norm since 2024
Second ARC, 4th Report | 2007 | Ethics in governance
Panchayat Advancement Index | 2025 | Gram panchayats scored on nine localised SDG themes
""",
        ISS="""
Method disputes: The Government has rejected the hunger, press-freedom and democracy rankings as based on small samples or opinion; publishers defend their methods. State both.
Perception versus measurement: Expert surveys can lag reality or carry bias; administrative data can be self-reported.
Gaming: States may chase indicators that are scored and neglect those that are not.
Irregular editions: The Good Governance Index has not been updated since 2021.
Accountability deficits behind ranks: Vacancies in Information Commissions, delayed CAG reports, few Lokpal prosecutions.
Data gaps: Delayed census and surveys weaken every index.
""",
        WF="""
EAC-PM: Engage publishers on method; build credible domestic data-driven indices.
NITI Aayog: Use indices to target support, not only to rank.
DARPG: Regular editions and district-level indices in every State.
Statistics: Timely census, surveys and open administrative data.
Institutions: Fill vacancies; time limits for tabling audit reports; publish action taken.
In answers: Cite two indices, one global and one domestic, with year.
""",
        Q="\"Governance indices are useful mirrors but poor judges.\" Discuss the value and limits of global and domestic indices in assessing governance in India. (15 marks)",
        STEPS="""
Intro: what an index does; examples with year.
Value: benchmarking, competition among States, signalling to investors, focusing reform.
Limits of global perception indices: method, samples; official objections and publishers' replies.
Limits of domestic indices: self-reported data, gaming, irregularity.
What ranks do not capture: accountability institutions' actual working.
Way forward: better data, transparent method, use for support.
Conclusion: read with other evidence.
For 10 marks: two values, three limits, two measures.
""",
        THESIS="Indices help compare and prompt reform; they cannot replace audit, legislative scrutiny and citizen feedback as tests of governance.",
        ASK="""
Discuss: usefulness of governance indices; wants examples and limits.
Critically examine: India's objections to global perception indices; wants both positions.
Evaluate: competitive federalism through NITI Aayog indices; wants instances and effects.
Analyse: working of the Lokpal; wants law, record, gaps.
Comment: Good Governance Index; wants design and findings.
""",
        CONTESTED="Global perception indices (press freedom, democracy, hunger, corruption).",
        FIGS=f"""
p-cpi | Corruption Perceptions Index 2025 | India 91 of 182, score 39 | 2026-02-10 | {S} | Transparency International (non-official)
p-press | World Press Freedom Index 2026 | India 157 of 180 (151 in 2025) | 2026-04-30 | {S} | Reporters Without Borders (non-official)
p-hdi | Human Development Report 2026 | India 127 of 193; HDI 0.700, 'high' category for the first time | 2026-12-01 | 2027-06-01 | United Nations Development Programme
p-ghi | Global Hunger Index 2026 | India 100 of 122, score 24.1 | 2026-10-14 | {S} | Concern Worldwide and Welthungerhilfe (non-official)
p-gii | Global Innovation Index 2025; Global Gender Gap Index 2025 | 38 of 139; 131 of 148 | 2025-09-16 | {S} | WIPO; World Economic Forum (non-official)
sdr | Sustainable Development Report 2025 | India 99 of 167, its first entry into the top 100 | 2025-06-24 | {S} | UN Sustainable Development Solutions Network (non-official)
p-lokpal | Chairperson of the Lokpal | Justice A. M. Khanwilkar, since 10 March 2024 | 2024-03-10 | {S} | Lokpal of India
"""))
    return n
