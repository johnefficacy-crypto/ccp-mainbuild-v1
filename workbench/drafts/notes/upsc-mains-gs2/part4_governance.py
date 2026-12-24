"""UPSC Mains GS2 notes, part 4: governance, policies and development processes (11 notes)."""
from part0_helpers import *

ARC = "Second Administrative Reforms Commission"


def build():
    n = []

    n.append(N("gov", "elections-in-india", "Elections in India",
        "Elections in India: system, integrity and the reform agenda",
        "India runs first-past-the-post elections under an independent Commission with high turnout and accepted results; the reform agenda is about money, rolls, delimitation and the proposal for simultaneous polls.",
        [CONST + ": Articles 81, 82, 170, 324 to 329", "Report of the High Level Committee on Simultaneous Elections (Ram Nath Kovind Committee, March 2024)", "Law Commission of India, 170th Report (1999) and 255th Report (2015)", "Association for Democratic Reforms v. Union of India (2024)"],
        R="""
fptp | Which electoral systems does India use? | First-past-the-post in single-member seats for the Lok Sabha and Assemblies; proportional representation by single transferable vote for the Rajya Sabha, Councils, President and Vice-President. | core
freeze | What is the delimitation freeze? | Seats among States are frozen on the 1971 census (42nd Amendment), extended by the 84th Amendment, 2001 until the first census after 2026. | dimensions
kovind | What did the Kovind Committee (2024) recommend? | Simultaneous Lok Sabha and Assembly elections first, local-body polls within 100 days after; unexpired-term elections if a House falls early. | value-adds
evm | When were EVMs and VVPATs adopted? | EVMs tried in 1982 (Kerala), used everywhere from 2004; VVPAT ordered in 2013 and used in all seats in 2019. | value-adds
bonds | What happened to electoral bonds? | Introduced in 2018; struck down on 15 February 2024 as violating voters' right to information under Article 19(1)(a). | value-adds
first | When was the first general election? | October 1951 to February 1952; Sukumar Sen was the first Chief Election Commissioner. | core
women | What does the 106th Amendment provide? | One-third of seats in the Lok Sabha and Assemblies for women, for 15 years, to begin after a delimitation. | dimensions
""",
        CORE="""
¶ Free and fair elections are part of the **basic structure** (Indira Gandhi v. Raj Narain, 1975). The design: universal adult suffrage (Article 326), one general roll (325), an independent Commission (324), courts kept out until the result (329).
System: First-past-the-post, chosen for simplicity and stable majorities.
Reserved seats: For SCs and STs by population share (Articles 330, 332).
Delimitation: By an independent Commission whose orders cannot be challenged in court.
Law: Representation of the People Acts, 1950 and 1951; Conduct of Elections Rules, 1961.
Scale: The 2024 general election had about 97 crore electors.
""",
        DIM="""
Representation | First-past-the-post gives majorities on minority vote shares | Winning parties often have under 40% of votes
Delimitation | Population-based seats would shift weight from south to north | Freeze since 1976; next exercise after the 2027 census
Simultaneous elections | Cost and governance continuity versus federalism and accountability | Held together until 1967; Kovind Committee 2024
Money | Costly campaigns; opaque party funds | Electoral bonds struck down; no cap on party spending
Technology | EVM-VVPAT speeds counting; trust depends on verifiability | Five booths per Assembly segment tallied since 2019
Inclusion | Rising women's turnout; migrants and the homeless under-enrolled | Remote voting prototype shown in 2023
""",
        VAL="""
Tarkunde Committee | 1975 | Early civil-society blueprint for reform
Dinesh Goswami Committee | 1990 | EVMs, photo identity, Commission's independence
Vohra Committee | 1993 | Nexus of crime, politics and bureaucracy
Indrajit Gupta Committee | 1998 | Partial State funding in kind
Law Commission, 170th Report | 1999 | Mixed system: list seats alongside first-past-the-post
Law Commission, 255th Report | 2015 | Finance transparency; totaliser; paid news
Subramanian Swamy v. Election Commission | 2013 | Paper trail indispensable
ADR v. Union of India (electoral bonds) | 2024 | Anonymity of funding unconstitutional
Kovind Committee | 2024 | Simultaneous elections road map
""",
        ISS="""
Money power: Seizures and declared spending both rising; incumbents have a funding advantage.
Criminal candidates: Disclosure has not reduced their success rate.
Roll accuracy: Deletions and duplicate entries; the 2025 intensive revision drew complaints on documents and deadlines, while the Commission cited the need to clean rolls.
Model Code enforcement: Charges of uneven action; no statutory backing.
Simultaneous polls: Opponents fear national issues will swamp State ones and that curtailing terms breaches federalism; supporters cite cost, policy paralysis and voter fatigue.
Delimitation: States that controlled population fear a penalty.
Misinformation: Deepfakes and targeted messaging outpace the silence-period rule.
""",
        WF="""
Done: VVPAT in every booth; cVIGIL app; home voting for the elderly; four qualifying dates for enrolment.
Supreme Court (2024): Seal symbol-loading units; allow candidates to seek microcontroller checks.
Law Commission (2015): Regulate party finance; cap or disclose expenditure; independent Commission secretariat.
Kovind Committee: Constitutional amendments for synchronised cycles; single roll with State Election Commissions.
Delimitation: Options include a larger House or weights that protect States with low fertility.
Proposal: Statutory framework for online campaigning and synthetic media.
""",
        Q="Critically examine the proposal for simultaneous elections to the Lok Sabha and State Assemblies. (15 marks)",
        STEPS="""
Intro: practice until 1967; Kovind Committee, 2024; amendment Bill before a joint committee.
Case for: cost, security deployment, fewer Model Code interruptions, turnout.
Case against: federalism, accountability through staggered polls, fate of mid-term dissolutions, logistics of machines.
Constitutional hurdles: Articles 83, 172, 356; ratification question.
Middle paths: two clusters of elections; constructive no-confidence.
Conclusion: feasible only with consensus and safeguards for State autonomy.
For 10 marks: three arguments each side and one hurdle.
""",
        THESIS="Simultaneous elections trade the efficiency of one cycle against the accountability of many; the proposal's legitimacy rests on consensus among States, not on arithmetic alone.",
        ASK="""
Critically examine: simultaneous elections; wants both sides and constitutional changes needed.
Discuss: delimitation and federal balance; wants the freeze, 84th Amendment, southern concerns.
Evaluate: first-past-the-post versus proportional representation; wants Law Commission's mixed model.
Analyse: electoral funding after the bonds verdict; wants transparency versus donor privacy.
Comment: trust in EVMs; wants VVPAT rulings and safeguards.
""",
        PRE="pre-pol-election-and-representation", ANGLE="System-level reform debates; the Prelims note holds Part XV and the Acts.",
        CONTESTED="Simultaneous elections; delimitation; conduct of the Election Commission; roll revision.",
        FIGS="""
turnout-2024 | Turnout in the 2024 Lok Sabha election | About 66% of roughly 97 crore electors | 2024-06-04 | 2027-06-01 | Election Commission of India
p-129 | Constitution (129th Amendment) Bill, 2024 on simultaneous elections | Before a Joint Parliamentary Committee; not passed | 2026-07-11 | 2027-03-31 | Lok Sabha Secretariat
p-132 | Constitution (132nd Amendment) Bill, 2026 (Lok Sabha up to 850 seats; delimitation; women's reservation) | Now the Constitution (107th Amendment) Act, 2026: ratified by 14 States; in force 12 December 2026 | 2026-12-12 | 2027-03-31 | Lok Sabha Secretariat
p-census | Next census | Population count February 2027; reference date 1 March 2027 | 2026-04-01 | 2027-04-30 | Registrar General and Census Commissioner
"""))

    n.append(N("gov", "government-intervention", "Government intervention",
        "Government interventions for development: rationale, instruments and design issues",
        "The State intervenes to correct market failure and secure equity through provision, subsidy, regulation and transfers; the debate is no longer whether to intervene but which instrument does the job with least distortion.",
        [CONST + ": Articles 38, 39, 41, 43, 47 and the Seventh Schedule", "Economic Survey 2019-20, Volume 1 (chapters on markets and government intervention)", "Jan Vishwas (Amendment of Provisions) Act, 2023", "NITI Aayog: Strategy for New India @75 (2018)"],
        R="""
why | What are the standard reasons for State intervention? | Public goods, externalities, information asymmetry, natural monopoly (market failures), and equity or merit goods. | core
tools | Name the main instruments of intervention. | Direct provision, subsidies and transfers, regulation and licensing, taxation, public enterprise, procurement, information and nudges. | core
survey | What did the Economic Survey 2019-20 argue? | Interventions that outlive their purpose (essential commodities controls, price caps, debt waivers) can undermine markets; be 'pro-business', not 'pro-crony'. | value-adds
pli | What is the Production Linked Incentive scheme? | Launched in 2020: incentives on incremental sales for firms in notified sectors (fourteen in all) to build manufacturing scale. | dimensions
pmkisan | What does PM-KISAN provide? | ₹6,000 a year in three instalments to landholding farmer families, by direct transfer, since 2019. | dimensions
janvishwas | What did the Jan Vishwas Act, 2023 do? | Decriminalised 183 provisions across 42 Central Acts to reduce the compliance burden. | value-adds
nudge | Which Economic Survey introduced behavioural 'nudges' as policy? | 2018-19, citing Swachh Bharat and Beti Bachao Beti Padhao. | value-adds
""",
        CORE="""
¶ The Directive Principles commit India to a **welfare State**; the 1991 reforms changed the State's role from owner and controller to **facilitator, regulator and provider of public goods**. GS2 asks for interventions 'in various sectors and issues arising out of their design and implementation'.
Forms: Central Sector schemes (fully Union-funded), Centrally Sponsored Schemes (shared), State schemes, regulation, public enterprise.
Constitutional frame: Subject must fall in the right List; Article 282 allows grants for any public purpose.
Test of a good intervention: Clear objective, right instrument, least distortion, measurable outcome, exit rule.
""",
        DIM="""
Agriculture | Price support, input subsidy, income transfer | MSP on recommendation of CACP; PM-KISAN; crop insurance (2016)
Industry | From licensing to incentives and ease of doing business | New Industrial Policy 1991; PLI 2020
Health and education | Public provision plus purchase from private providers | Ayushman Bharat 2018; Samagra Shiksha 2018
Infrastructure | Public capital expenditure and coordination | PM Gati Shakti 2021; National Infrastructure Pipeline
Social protection | Rights-based entitlements | NFSA 2013; rural employment guarantee
Regulation | Independent regulators for natural monopolies and finance | TRAI, CERC, SEBI
""",
        VAL="""
Industrial Policy Resolution | 1956 | High point of State-led development
New Industrial Policy | 1991 | Delicensing; start of the regulatory State
Shanta Kumar Committee | 2015 | Restructure FCI; move to cash transfers; MSP reaches few farmers
Economic Survey 2016-17 | 2017 | Universal basic income discussed as an alternative to many subsidies
Economic Survey 2018-19 | 2019 | Behavioural economics
Economic Survey 2019-20 | 2020 | 'Undermining markets: when government intervention hurts more than it helps'
Fifteenth Finance Commission | 2020 | Rationalise schemes; evaluate before renewal
Jan Vishwas Act | 2023 | Decriminalisation of minor offences
Direct Benefit Transfer | 2013 | Changing the delivery instrument without changing the entitlement
""",
        ISS="""
Instrument choice: Price controls and input subsidies distort; cash transfers need banking reach and can erode with inflation.
Targeting: Exclusion and inclusion errors; outdated beneficiary lists.
Fiscal cost: Food, fertiliser and fuel subsidies crowd out capital spending; 'freebies' debate between welfare and fiscal prudence.
Federal overlap: Union schemes in State subjects; branding and cost-sharing disputes.
Regulatory burden: Multiple inspections and licences; criminal penalties for minor lapses.
Crowding out and capture: Public enterprise and incentives may favour incumbents.
No sunset: Schemes continue without evaluation.
""",
        WF="""
Done: DBT; scheme rationalisation with each Finance Commission cycle; Jan Vishwas; National Single Window System.
Economic Survey 2019-20: Review interventions periodically; remove those where markets now work.
Shanta Kumar Committee: Shift subsidy from price to income support.
Fifteenth Finance Commission: Third-party evaluation; threshold funding below which schemes close.
NITI Aayog: Cooperative design with States; outcome-based transfers.
Proposal: Regulatory impact assessment before new rules; sunset clauses.
""",
        Q="\"Government intervention is necessary for development, but its design determines whether it helps or hurts.\" Discuss with examples. (15 marks)",
        STEPS="""
Intro: welfare State (Articles 38, 39); post-1991 role.
Why intervene: market failure and equity, with one example each.
Design that helped: DBT, MGNREGA self-targeting, UPI as public infrastructure.
Design that hurt: blanket price controls, untargeted subsidies, licence-era controls.
Design principles: right instrument, evaluation, sunset, federal consultation.
Conclusion: a capable, restrained State.
For 10 marks: two examples each side.
""",
        THESIS="The case for intervention is settled by market failure and equity; its success is settled by instrument choice, targeting and willingness to withdraw when the purpose is served.",
        ASK="""
Discuss: rationale for government intervention in social sectors; wants merit goods and constitutional basis.
Critically examine: subsidies versus direct transfers; wants evidence and limits of each.
Analyse: issues in design of Centrally Sponsored Schemes; wants federal and fiscal angles.
Evaluate: industrial incentives such as PLI; wants aims, early results, risks.
Comment: welfare schemes versus 'freebies'; wants criteria to distinguish, both views.
""",
        CONTESTED="Freebies versus welfare; scope of State intervention.",
        ANGLE="Rationale and instruments; 'Need and importance of government policies' covers the policy process and 'Effective implementation' covers delivery."))

    n.append(N("gov", "governance-transparency-accountability", "Important aspects of governance, transparency and accountability",
        "Governance, transparency and accountability: concepts, tools and gaps",
        "Good governance means power exercised under law, openly and answerably; India has built the tools (RTI, audit, vigilance, Lokpal, social audit) but vacancies, exemptions and weak follow-up limit them.",
        ["Right to Information Act, 2005; Lokpal and Lokayuktas Act, 2013; Prevention of Corruption Act, 1988 (as amended in 2018)", ARC + ", 1st Report: Right to Information, Master Key to Good Governance (2006)", ARC + ", 4th Report: Ethics in Governance (2007)", "Good Governance Index (Department of Administrative Reforms and Public Grievances)"],
        R="""
undp | What are the eight features of good governance (UN)? | Participation, rule of law, transparency, responsiveness, consensus orientation, equity and inclusiveness, effectiveness and efficiency, accountability. | core
wb | Who brought 'governance' into development policy? | The World Bank: 'Sub-Saharan Africa' report (1989) and 'Governance and Development' (1992). | core
types | Distinguish vertical, horizontal and social accountability. | Vertical: to voters. Horizontal: between institutions (legislature, CAG, courts). Social: citizens monitoring directly (social audit, RTI). | dimensions
s4 | What does Section 4 of the RTI Act require? | Proactive (suo motu) disclosure of organisation, functions, budgets, decisions and subsidy recipients. | dimensions
s17a | What did the 2018 amendment to the Prevention of Corruption Act add? | Section 17A: prior approval before inquiry into decisions of public servants; bribe-giving made an offence; trial within two years. | value-adds
whistle | What is the status of the Whistle Blowers Protection Act, 2014? | Enacted but not brought into force; a 2015 amendment Bill to narrow it lapsed. | issues
ggd | When is Good Governance Day? | 25 December, observed since 2014. | value-adds
""",
        CORE="""
¶ **Governance** is how authority is exercised in managing a country's affairs; **transparency** is the availability of information on decisions; **accountability** is the obligation to explain and face consequences. Transparency without accountability only informs; accountability without transparency cannot begin.
Constitutional roots: Rule of law (Article 14), responsible government (75(3)), audit (148), right to know (19(1)(a)).
Statutory tools: RTI Act 2005, Lokpal Act 2013, CVC Act 2003, Public Services Guarantee Acts.
Administrative tools: Citizens' charters, e-governance, grievance redress (CPGRAMS), outcome budgets.
Kautilya and Gandhi: Ruler's happiness in subjects' welfare; the 'talisman' of the poorest.
""",
        DIM="""
Political | Legislature questions the executive | Question Hour, committees, PAC on CAG reports
Legal | Courts review arbitrariness | Articles 32, 226; PIL
Administrative | Hierarchy, vigilance, conduct rules | CVC; departmental inquiries
Financial | Audit of spending and results | CAG; outcome budget
Social | Users verify delivery | Social audit; jan sunwai; citizen report cards
Informational | Disclosure by default, secrecy by exception | RTI Sections 4, 8; Official Secrets Act 1923 as counter-pull
""",
        VAL="""
World Bank, Governance and Development | 1992 | Definition and four elements
State of Uttar Pradesh v. Raj Narain | 1975 | Right to know flows from Article 19(1)(a)
Santhanam Committee | 1964 | Vigilance architecture
Second ARC, 1st Report | 2006 | Repeal the Official Secrets Act; RTI as master key
Second ARC, 4th Report | 2007 | Ethics framework; false claims law; protect honest officers
Lokpal and Lokayuktas Act | 2013 | Ombudsman over public servants including the Prime Minister with safeguards
Good Governance Index | 2019 | DARPG ranking of States on ten sectors
Vineet Narain v. Union of India | 1997 | Independence of investigation
Whistle Blowers Protection Act | 2014 | Protection for public-interest disclosures; awaiting commencement
""",
        ISS="""
RTI erosion: Vacancies and backlogs in Information Commissions; 2019 amendment on tenure; wider personal-information exemption after the data protection law.
Secrecy culture: Official Secrets Act and conduct rules still shape officials' instincts.
Weak ombudsman: Lokpal has seen few prosecutions; several States have weak Lokayuktas.
No whistle-blower cover: Attacks on RTI users; the 2014 Act is not in force.
Decision paralysis: Fear of post-facto inquiry slows honest officers; Section 17A answers this but can shield the corrupt.
Diffuse responsibility: Many signatures, no owner.
Political finance: Opacity at the source of corruption.
""",
        WF="""
Done: Online RTI, CPGRAMS reforms, GeM, DBT, faceless assessments, Mission Karmayogi.
Second ARC: Replace the Official Secrets Act with a chapter in the National Security Act; oath of transparency.
Second ARC: Code of ethics for ministers, legislators, civil servants; Lokpal at Union, Lokayukta in every State.
Operationalise: Whistle Blowers Protection Act; time-bound filling of Commission vacancies.
Proactive disclosure: Third-party audit of Section 4 compliance.
Social audit: Extend beyond rural employment to food, pensions, housing.
""",
        Q="\"Transparency and accountability are the twin pillars of good governance.\" Discuss the mechanisms available in India and their limitations. (15 marks)",
        STEPS="""
Intro: define the three terms; link in one line.
Transparency mechanisms: RTI (Sections 4, 6, 8), e-governance, proactive disclosure.
Accountability mechanisms: Parliament, CAG, courts, CVC, Lokpal, social audit.
Limitations: vacancies, exemptions, secrecy law, weak follow-up, no whistle-blower protection.
Reforms: Second ARC 1st and 4th Reports.
Conclusion: institutions exist; enforcement and culture lag.
For 10 marks: two mechanisms per pillar, three limits.
""",
        THESIS="India's accountability architecture is broad but shallow: information is available more than ever, while consequences for failure remain uncertain.",
        ASK="""
Discuss: mechanisms of accountability in Indian governance; wants a typology with examples.
Critically examine: RTI Act after two decades; wants achievements and dilution concerns.
Analyse: Lokpal's limited impact; wants design and practice reasons.
Evaluate: social audit as an accountability tool; wants statutory base and results.
Comment: tension between transparency and privacy; wants Section 8(1)(j) and the data protection law.
""",
        PRE="pre-pol-governance-transparency-and-accountability", ANGLE="Concepts and gaps; the Prelims note holds the provisions of RTI and service rules.",
        FIGS="""
p-cpi | India in the Corruption Perceptions Index 2025 (released February 2026) | Rank 91 of 182; score 39 | 2026-02-10 | 2027-03-31 | Transparency International (non-official; cite with attribution)
p-8-1-j | Amendment of Section 8(1)(j), RTI Act by the Digital Personal Data Protection Act, 2023 | In force with the Rules notified in November 2025 | 2025-11-14 | 2027-06-01 | Ministry of Electronics and Information Technology
"""))

    n.append(N("gov", "local-government-and-governance", "Local government and governance",
        "Local governance in practice: cities, villages and service delivery",
        "Local bodies deliver water, sanitation, roads and records, yet control little money or staff; India's urban governance in particular is fragmented among parastatals, missions and weak municipalities.",
        ["Report on Municipal Finances (Reserve Bank of India, 2022)", "Report of the High Powered Expert Committee on Urban Infrastructure and Services (Isher Judge Ahluwalia, 2011)", ARC + ", 6th Report: Local Governance (2007)", "Report of the Fifteenth Finance Commission (2020), chapter on local governments"],
        R="""
angle | How does this sheet differ from the constitutional one? | That sheet covers Parts IX and IXA; this one covers how local bodies actually govern: finance, planning, missions, capacity. | core
hpec | What did the Ahluwalia Committee (2011) estimate? | Urban infrastructure needs of ₹39.2 lakh crore over 20 years (2009-10 prices) and reform of municipal finance and governance. | value-adds
rbi | What did the RBI's 2022 municipal finance report find? | Municipal revenue has stayed around 1% of GDP; heavy dependence on transfers; little borrowing. | dimensions
gpdp | What is a GPDP? | Gram Panchayat Development Plan: an annual participatory plan prepared with the Gram Sabha, required for Finance Commission grants since 2015. | dimensions
svamitva | What does SVAMITVA do? | Launched in 2020: drone survey of village inhabited areas and issue of property cards, enabling credit and property tax. | value-adds
missions | Name the main urban missions. | Smart Cities Mission and AMRUT (2015), Swachh Bharat Mission-Urban (2014), PMAY-Urban (2015), AMRUT 2.0 (2021). | dimensions
kerala | What was Kerala's People's Plan Campaign? | From 1996, about a third of State plan funds were devolved to local bodies for participatory planning. | value-adds
""",
        CORE="""
¶ Governance at the third tier is judged by **services delivered**, not by elections held. Three questions decide it: who plans, who pays, who is answerable.
Rural: Gram panchayats implement employment, housing, water and sanitation schemes; most funds are tied to those schemes.
Urban: Municipalities share functions with development authorities, water boards and special purpose vehicles.
Finance: Own revenue (property tax, user charges), State transfers, Finance Commission grants, scheme funds, borrowing.
Urbanisation: 31.2% urban in Census 2011; many 'census towns' are still governed as villages.
""",
        DIM="""
Planning | Master plans by State agencies, not elected councils | 74th Amendment's planning committees dormant
Finance | Low property-tax yield; few cities borrow | Municipal bonds revived from 2017 (Pune and others)
Executive | Commissioner holds power; mayors serve short, indirect terms | Mayor-in-Council in Kolkata as an exception
Missions | Project delivery through SPVs outside the council | Smart Cities Mission, 100 cities
Participation | Gram Sabha works unevenly; urban ward committees rare | Area Sabha proposed in the Community Participation Law
Digital | Accounts and plans online | e-Gram Swaraj (2020); audit online
""",
        VAL="""
JNNURM | 2005 | First reform-linked urban mission; model municipal and disclosure laws
Second ARC, 6th Report | 2007 | Subsidiarity; unified metropolitan authority; local ombudsman
Ahluwalia Committee | 2011 | Investment need; governance reform
Fourteenth Finance Commission | 2015 | Basic grants direct to gram panchayats
Smart Cities Mission | 2015 | Area-based development through SPVs
Fifteenth Finance Commission | 2020 | Grants conditional on audited online accounts and property-tax floor rates
RBI Report on Municipal Finances | 2022 | Revenue stagnation
NITI Aayog, Reforms in Urban Planning Capacity | 2021 | Shortage of planners; statutory towns without master plans
Localisation of SDGs in panchayats | 2022 | Nine themes; Panchayat Development Index
""",
        ISS="""
Fragmentation: A city's water, transport, planning and housing answer to different State bodies.
Fiscal dependence: Octroi and entry tax ended with GST with no assured replacement.
Staff: Engineers, accountants and planners are few; vacancies high.
Tied funds: Panchayats implement schemes designed elsewhere; little untied money.
Unplanned growth: Peri-urban areas outside municipal limits lack services.
Elections and terms: Postponed polls leave administrators in charge.
Accountability: Citizens cannot tell which agency is responsible; grievance systems are split.
""",
        WF="""
Done: Finance Commission conditions; e-Gram Swaraj; SVAMITVA; municipal bond incentives; AMRUT 2.0 reforms.
Second ARC: One metropolitan authority chaired by an elected leader; parastatals answerable to local bodies.
Ahluwalia Committee: Municipal cadre; property-tax reform; share of GST for cities.
Fifteenth Finance Commission: Publish audited accounts; notify property-tax floors; State Finance Commissions on time.
NITI Aayog (2021): Planning capacity in every city; update town-planning laws.
Proposal: Empowered mayors with five-year terms; ward-level participatory budgeting.
""",
        Q="\"Indian cities are governed by many agencies but led by none.\" Examine the problems of urban local governance and suggest reforms. (15 marks)",
        STEPS="""
Intro: 74th Amendment's promise; fragmentation today.
Functional: parastatals, SPVs, planning outside councils.
Fiscal: 1% of GDP revenue, property tax, GST effect, weak borrowing.
Political: weak mayors, delayed elections, absent ward committees.
Reforms: Second ARC, Ahluwalia, Finance Commission conditions, NITI planning report.
Conclusion: empowered and accountable city governments.
For 10 marks: one fact per problem, three reforms.
""",
        THESIS="Urban India needs governments, not just administrations: a single accountable elected authority with its own revenue and professional staff.",
        ASK="""
Examine: challenges of urban local governance; wants functions, finance, leadership.
Discuss: municipal finance; wants RBI findings, property tax, bonds.
Evaluate: Smart Cities Mission and the role of SPVs; wants delivery against democratic accountability.
Analyse: participatory planning in panchayats; wants GPDP, Gram Sabha, Kerala.
Comment: impact of GST on local-body finances; wants subsumed taxes and remedies.
""",
        ANGLE="Service delivery and urban governance; the institutional sheet 'Local government' covers the constitutional scheme.",
        FIGS="""
muni-revenue | Municipal revenue as a share of GDP | About 1%, flat for over a decade | 2022-11-10 | 2027-06-01 | Reserve Bank of India, Report on Municipal Finances
"""))

    n.append(N("gov", "need-and-importance-of-government-policies", "Need and importance of government policies",
        "Public policy: why it matters and how it is made",
        "Public policy is the State's chosen course of action on a public problem; it turns constitutional goals into programmes, and its quality depends on evidence, consultation and evaluation across the policy cycle.",
        [CONST + ": Part IV; Articles 73, 77, 162", "Pre-Legislative Consultation Policy (Ministry of Law and Justice, 2014)", "NITI Aayog: Strategy for New India @75 (2018)", ARC + ", 13th Report: Organisational Structure of Government of India (2009)"],
        R="""
dye | Give a standard definition of public policy. | Thomas Dye: 'whatever governments choose to do or not to do'. | core
cycle | What are the stages of the policy cycle? | Problem identification, agenda-setting, formulation, adoption (legitimation), implementation, evaluation. | core
lowi | What are Lowi's types of policy? | Distributive, redistributive, regulatory and constituent. | dimensions
actors | Who makes policy in India? | Cabinet and ministries (formulation), Parliament (legitimation), NITI Aayog (advice), judiciary (review and direction), States, with civil society and media influencing. | core
lindblom | What is incrementalism? | Charles Lindblom's view that policy moves by small adjustments to what exists ('muddling through'), not by comprehensive rational choice. | value-adds
niti | When did NITI Aayog replace the Planning Commission? | 1 January 2015, by Cabinet resolution. | value-adds
plcp | What does the 2014 consultation policy require? | Draft legislation to be published for 30 days with a plain-language explanatory note. | way-forward
""",
        CORE="""
¶ A policy is a **statement of intent with instruments attached**: a law, a scheme, a budget line, a regulation. It differs from a decision (one-off) and from a programme (the vehicle).
Why needed: To give effect to Directive Principles, allocate scarce resources, correct market failure, manage conflict among interests, give predictability to citizens and investors.
Forms: Constitutional amendment, statute, executive policy statement (National Education Policy 2020), rules, court-mandated guidelines.
Federal: Union, State and Concurrent subjects; many national policies need State adoption.
Standard of a good policy: Legality, evidence, feasibility, equity, clarity of outcome.
""",
        DIM="""
Developmental | Sets direction for long-horizon goals | Five-Year Plans to 2017; SDG localisation
Welfare | Converts need into entitlement | National Food Security Act 2013
Regulatory | Sets rules for markets and conduct | Consumer Protection Act 2019; data protection law 2023
Economic | Signals to investors | New Industrial Policy 1991; GST
Social change | Uses law to shift norms | Prohibition of Child Marriage Act 2006
Crisis response | Rapid rule-making under uncertainty | Disaster Management Act 2005 used in 2020
""",
        VAL="""
Thomas Dye | 1972 | Definition
Charles Lindblom | 1959 | Incrementalism
Yehezkel Dror | 1968 | 'Optimal' model: rational plus extra-rational inputs
National Policy on Education | 1968, 1986, 2020 | A policy revised across generations
National Health Policy | 2017 | Target of public health spending at 2.5% of GDP
NITI Aayog | 2015 | Think tank; cooperative federalism
Pre-Legislative Consultation Policy | 2014 | Public comment on draft laws
Economic Survey 2020-21 | 2021 | Policy under uncertainty; over-regulation and discretion
Second ARC, 13th Report | 2009 | Separate policy-making from implementation
""",
        ISS="""
Weak evidence base: Old data (delayed census, irregular surveys) and little ex-ante impact assessment.
Ad hocism: Announcements precede design; frequent reversals create uncertainty.
Thin consultation: Bills passed without committee study or stakeholder input; farm laws of 2020 were repealed in 2021.
Centralisation: Uniform national templates for diverse States.
Implementation blindness: Policies assume capacity that the front line lacks.
Poor evaluation: Little learning from failure; evaluation not public.
Judicial policy-making: Courts fill gaps, raising separation-of-powers questions.
""",
        WF="""
Done: NITI Aayog and DMEO; Output-Outcome Framework; consultation policy; SDG India Index for States.
Second ARC: Ministries to focus on policy; build policy analysis units.
Proposal: Regulatory and social impact assessment before Cabinet approval.
Parliament: Refer Bills to committees; post-legislative scrutiny after three to five years.
Data: Timely census and surveys; open administrative data.
Federal: Use the Inter-State Council and NITI Governing Council for policies in State subjects.
""",
        Q="\"Public policy-making in India suffers from a deficit of evidence and consultation.\" Examine, and suggest how the policy process can be strengthened. (15 marks)",
        STEPS="""
Intro: define policy; cycle in one line.
Importance: constitutional goals to programmes; predictability.
Evidence deficit: data lags, absence of impact assessment, weak evaluation.
Consultation deficit: committee bypass, short comment windows; example of repeal after protest.
Strengthening: consultation policy made statutory, impact assessment, post-legislative scrutiny, DMEO.
Conclusion: process quality decides policy durability.
For 10 marks: two examples per deficit.
""",
        THESIS="Policies last when they are built on current evidence and negotiated with those affected; shortcuts at formulation are paid for at implementation.",
        ASK="""
Examine: stages of the policy process in India; wants actors at each stage.
Discuss: importance of public policy for development; wants functions with examples.
Critically analyse: role of NITI Aayog in policy-making; wants think-tank role, lack of financial powers.
Evaluate: pre-legislative consultation; wants 2014 policy and compliance.
Comment: judiciary as policy-maker; wants examples and limits.
""",
        SVGB=flow("cycle", [("Problem", "agenda"), ("Formulate", "options, evidence"), ("Adopt", "Cabinet, House"), ("Implement", "rules, funds"), ("Evaluate", "outcomes")],
                  "Five boxes in a row for the policy cycle with a dashed arrow from evaluation back to the problem stage.",
                  "The policy cycle; most Indian critiques locate the weakness at the second and fifth boxes.", loop="evaluation feeds the next round")))

    n.append(N("gov", "ngos", "NGOs",
        "NGOs: roles, regulation and the accountability debate",
        "NGOs extend the State's reach, innovate and hold it to account; India regulates them through registration, tax and foreign-contribution laws, and the balance between oversight and autonomy is contested.",
        ["Foreign Contribution (Regulation) Act, 2010 and the Foreign Contribution (Regulation) Amendment Act, 2020", "Noel Harper v. Union of India (2022)", "National Policy on the Voluntary Sector (Planning Commission, 2007)", ARC + ", 9th Report: Social Capital, A Shared Destiny (2008)"],
        R="""
define | What is an NGO? | A voluntary, non-profit, non-governmental organisation working for a public purpose; registered as a society, trust or Section 8 company. | core
fcra2020 | What did the 2020 FCRA amendment change? | No transfer of foreign funds to other organisations; administrative expenses capped at 20% (from 50%); receipt only through a designated SBI branch in New Delhi; Aadhaar for office-bearers. | dimensions
harper | What did Noel Harper (2022) hold? | The 2020 amendments are valid; receiving foreign donations is not an absolute right and may be regulated for sovereignty and public order. | value-adds
darpan | What is NGO-DARPAN? | NITI Aayog's portal giving NGOs a unique ID, needed to receive government grants. | way-forward
lokpal | Are NGOs under the Lokpal? | Yes, if they receive government funds above ₹1 crore or foreign contributions above ₹10 lakh a year. | dimensions
policy | What did the 2007 National Policy aim at? | An enabling environment, partnership with government, mobilising resources and encouraging self-regulation. | value-adds
roles | List five roles of NGOs. | Service delivery, advocacy, watchdog, capacity building, innovation and research. | core
""",
        CORE="""
¶ NGOs are the organised part of civil society. Their legitimacy rests on **Article 19(1)(c)** (right to form associations) and on results: reach in places and among groups the State serves poorly.
Legal forms: Societies Registration Act 1860; Indian Trusts Act 1882 and State public trust laws; Section 8, Companies Act 2013.
Tax: Registration under Sections 12A and 80G of the Income-tax Act.
Foreign funds: FCRA registration from the Ministry of Home Affairs, renewed every five years.
Typology: Operational (deliver services) and advocacy (change policy); many do both.
Partnership: Implementing agencies for health, education, livelihoods and disaster relief.
""",
        DIM="""
Service delivery | Fill gaps and pilot models the State later scales | Akshaya Patra in school meals; Aravind Eye Care
Evidence | Independent data on outcomes | Pratham's ASER surveys since 2005
Rights advocacy | Push laws and litigation | RTI, right to food, forest rights
Disaster response | Speed and local knowledge | Gujarat 2001; Kerala 2018; pandemic relief
Regulation | State's interest in transparency and security | FCRA; income-tax scrutiny
Accountability | To donors more than to communities | Self-regulation bodies such as Credibility Alliance
""",
        VAL="""
Societies Registration Act | 1860 | Oldest legal basis
CAPART | 1986 | Government funding channel for rural voluntary agencies
Foreign Contribution (Regulation) Act | 2010 | Replaced the 1976 Act; bars organisations 'of a political nature' from foreign funds
National Policy on the Voluntary Sector | 2007 | Partnership framework
Second ARC, 9th Report | 2008 | Independent accreditation; national council
CBI's submission to the Supreme Court | 2015 | About 31 lakh registered NGOs; under a tenth filed accounts
FCRA Amendment Act | 2020 | Tighter flow and use of foreign funds
Noel Harper v. Union of India | 2022 | Amendments upheld
Lokpal and Lokayuktas Act | 2013 | NGOs with large public or foreign funding come within corruption inquiry
""",
        ISS="""
Opacity: Many NGOs do not file returns; some are fronts for diverting funds.
Regulatory squeeze: Cancellations and non-renewal of FCRA licences; small grassroots groups that relied on sub-grants were hit by the 2020 bar. The Government's position is that the changes stop misuse and protect national interest.
Dependence: Donor or government funding shapes agenda and mutes criticism.
Capacity: Short project cycles; poor pay; weak monitoring.
Legitimacy: Advocacy against projects is seen by some as anti-development; NGOs cite constitutional rights and affected communities.
Concentration: Few large NGOs get most funds; uneven regional presence.
""",
        WF="""
Done: NGO-DARPAN; online FCRA filings; CSR funds as a domestic source since 2014.
Second ARC: A National Accreditation Council; single-window registration; decentralise FCRA processing.
National Policy 2007: Joint consultative groups; simplified tax and registration rules.
Supreme Court (2017): Directed a regulatory mechanism for NGOs receiving public funds.
Self-regulation: Published accounts, governance norms, social audit of NGO projects.
Balance: Clear, appealable grounds for licence cancellation; proportionate penalties.
""",
        Q="\"NGOs are indispensable partners in development, yet their regulation has become a source of friction with the State.\" Discuss. (15 marks)",
        STEPS="""
Intro: define; Article 19(1)(c); scale of the sector.
Indispensable: delivery, innovation, evidence, advocacy with one example each.
Why regulate: opacity, diversion, security concerns; CBI's 2015 figures.
Friction: FCRA 2020 changes, cancellations; Noel Harper (2022); effect on small groups.
Reconciling: accreditation, transparent and appealable regulation, domestic philanthropy.
Conclusion: oversight should discipline the sector without shrinking civic space.
For 10 marks: two roles, two concerns, two reforms.
""",
        THESIS="The State is right to demand transparency and NGOs are right to demand room; proportionate, rule-based regulation and self-disclosure serve both.",
        ASK="""
Discuss: role of NGOs in development; wants typology and examples.
Critically examine: FCRA amendments of 2020; wants provisions, court ruling, both views.
Analyse: accountability of NGOs; wants upward and downward accountability.
Evaluate: government-NGO partnership in welfare delivery; wants successes and dependency risk.
Suggest: a regulatory framework for the voluntary sector; wants Second ARC proposals.
""",
        CONTESTED="FCRA regulation and cancellation of licences; advocacy NGOs and development projects.",
        ANGLE="NGOs as organisations and their regulation; 'Civil-society organisations' impact' covers policy influence and 'Development process and industry' covers SHGs, CSR and donors."))

    n.append(N("gov", "political-parties-in-india", "Political parties in India",
        "Political parties: regulation, finance and inner-party democracy",
        "Parties are the working machinery of representative democracy but are almost unregulated internally: the law registers them and gives symbols, yet says little on how they choose leaders, candidates or raise money.",
        ["Representation of the People Act, 1951: Sections 29A, 29B, 29C and 77", "Election Symbols (Reservation and Allotment) Order, 1968", "Law Commission of India, 170th Report (1999) and 255th Report (2015)", "Association for Democratic Reforms v. Union of India (2024)"],
        R="""
text | Where does the Constitution mention political parties? | Only in the Tenth Schedule (1985); the original text was silent. | core
s29a | What does Section 29A require? | Registration with the Election Commission, with a pledge of allegiance to the Constitution, socialism, secularism, democracy and India's integrity. | core
national | How does a party become a national party? | Under the 1968 Symbols Order: for example 6% of votes in four States plus four Lok Sabha seats, or 2% of Lok Sabha seats from three States, or State-party status in four States. | core
s29c | What must parties disclose under Section 29C? | Donations above ₹20,000 in an annual report to the Election Commission, to keep their tax exemption. | dimensions
cash | What is the cash donation limit? | ₹2,000 from one person, since the Finance Act, 2017. | dimensions
cic | What did the CIC rule in 2013? | Six national parties are 'public authorities' under the RTI Act; the parties have not complied and the issue is before the Supreme Court. | value-adds
bonds | Why were electoral bonds struck down? | Anonymous, unlimited corporate funding violated the voter's right to information; proportionality test failed (2024). | value-adds
""",
        CORE="""
¶ A political party aggregates interests, selects candidates, forms government or opposition and educates voters. India has a **multi-party system** with national, State and registered unrecognised parties.
Legal anchor: Section 29A, RPA 1951; Symbols Order 1968; Tenth Schedule.
Privileges of recognition: Reserved symbol, free broadcast time, copies of rolls, more star campaigners.
Funding sources: Membership, donations, electoral trusts (2013 scheme), corporate contributions (Section 182, Companies Act).
Tax: Income exempt under Section 13A of the Income-tax Act if accounts are audited and reports filed.
""",
        DIM="""
Internal democracy | No law requires elections for party posts or open candidate selection | Leadership often dynastic or nominated
Finance | Large share of income from undisclosed sources | Donations below ₹20,000 need no donor name
Regulation | Commission can register but not deregister or audit | Section 29A gap
Ideology and identity | Caste, region and religion organise many parties | Regional parties govern many States
Federalisation | State parties shape national coalitions | 1989 to 2014; again after 2024
Technology | Data-driven campaigns and social media | Spending outside candidate limits
""",
        VAL="""
Election Symbols Order | 1968 | Recognition and symbols; paragraph 15 on splits
Law Commission, 170th Report | 1999 | A law on internal democracy, accounts and audits
NCRWC | 2002 | Comprehensive law regulating parties
Second ARC, 4th Report | 2007 | Partial State funding; audit of party accounts
Central Information Commission order | 2013 | Parties as public authorities
Law Commission, 255th Report | 2015 | Disclosure, penalties, cap on anonymous income
ADR v. Union of India | 2024 | Electoral bonds void; unlimited corporate donations provision struck down
Sadiq Ali v. Election Commission | 1971 | Test of majority in organisation and legislature wings in a split
German Political Parties Act | 1967 | Comparative model for mandated internal democracy
""",
        ISS="""
Opacity of funds: Even after the bonds verdict, most donations can remain below disclosure thresholds or come through trusts.
Corporate influence: Removal of the 7.5% cap in 2017 was reversed by the Court; the quid pro quo risk remains.
Dynasty and high command: Ticket distribution and leadership are centralised across parties.
Criminalisation: Parties field candidates with serious cases, citing winnability.
RTI resistance: Parties argue disclosure would expose strategy; transparency advocates cite public funding through tax exemption and land.
Proliferation: Thousands of registered unrecognised parties, some used for tax evasion.
Manifesto accountability: No mechanism to hold parties to promises.
""",
        WF="""
Done: Disclosure affidavits; cash limit of ₹2,000; delisting drives against inactive parties.
Law Commission (1999, 2015): Statute on party constitution, internal elections, audited accounts by CAG-empanelled auditors.
Second ARC and Indrajit Gupta Committee: Partial State funding in kind for recognised parties.
Election Commission: Power to deregister; lower disclosure threshold; cap on anonymous receipts at 20% of income or ₹20 crore.
Proposal: Bring parties under RTI for finances and candidate selection.
Convention: Primaries or member ballots for candidate selection.
""",
        Q="\"Democracy within political parties is essential for democracy in the country.\" In this light, examine the need for a law regulating political parties in India. (15 marks)",
        STEPS="""
Intro: parties as the link between citizen and State; legal silence beyond Section 29A.
Deficits: internal elections, candidate selection, finance, criminal candidates.
Consequences: dynasty, weak accountability, policy capture.
Existing checks: Commission, disclosure, courts (2024 ruling).
Case for a law: Law Commission 170th and 255th; German model.
Cautions: State control of parties; autonomy of association under Article 19(1)(c).
Conclusion: minimal statutory standards with an independent regulator.
For 10 marks: three deficits, two proposals, one caution.
""",
        THESIS="Parties wield public power while governed as private clubs; a light statute on internal elections and audited finance would align them with the democracy they operate.",
        ASK="""
Examine: need for inner-party democracy; wants deficits and Law Commission proposals.
Critically analyse: political funding after the 2024 verdict; wants what changed and what did not.
Discuss: should parties be under the RTI Act; wants CIC order and both positions.
Evaluate: State funding of elections; wants Indrajit Gupta and Second ARC, with objections.
Comment: role of regional parties in a federal polity; wants representation and bargaining.
""",
        PRE="pre-pol-political-parties-and-anti-defection", ANGLE="Regulation and finance of parties; the Prelims note holds recognition criteria and the Tenth Schedule.",
        CONTESTED="Political finance; dynastic leadership; RTI and parties.",
        FIGS="""
p-national | Recognised national parties | Six: BJP, Indian National Congress, CPI(M), Bahujan Samaj Party, National People's Party, Aam Aadmi Party | 2023-04-10 | 2027-06-01 | Election Commission of India
"""))

    n.append(N("gov", "poverty-hunger-and-health-governance", "Poverty, hunger and health governance",
        "Governance of poverty, hunger and health: institutions and delivery",
        "Poverty, hunger and ill-health are governed through a split system: the Union designs and funds, States deliver. Outcomes improve where entitlements are legal, delivery is digital and the front line is staffed.",
        ["National Food Security Act, 2013", "National Health Policy, 2017", "National Multidimensional Poverty Index: A Progress Review 2023 (NITI Aayog)", "National Family Health Survey-5 (2019-21), Ministry of Health and Family Welfare"],
        R="""
lists | Where do health and food sit in the Seventh Schedule? | Public health and hospitals are State subjects (Entry 6, List II); food adulteration, drugs and population control are Concurrent; so Union schemes need State delivery. | core
nfsa | Whom does the NFSA cover and with what? | Up to 75% of rural and 50% of urban population; 5 kg of grain per person a month (35 kg per Antyodaya household); maternity benefit and school meals. | dimensions
onorc | What is One Nation One Ration Card? | Portability of ration entitlements across States through Aadhaar-seeded cards and e-POS machines; nationwide by 2022. | dimensions
nhp | What spending target does the National Health Policy 2017 set? | Public health expenditure of 2.5% of GDP by 2025, with two-thirds on primary care. | value-adds
mpi | What did NITI Aayog's 2023 MPI review find? | Multidimensional poverty fell from 24.85% (2015-16) to 14.96% (2019-21); about 13.5 crore people moved out. | value-adds
nfhs | What are the NFHS-5 child nutrition numbers? | Under-five stunting 35.5%, wasting 19.3%, underweight 32.1%. | value-adds
pmjay | What does Ayushman Bharat PM-JAY provide? | Hospital cover of ₹5 lakh per family a year for the bottom 40%; extended in 2024 to all aged 70 and above. | dimensions
""",
        CORE="""
¶ This sheet takes the **governance angle**: who is responsible, through which law and institution, and where delivery breaks. Concepts and measurement of poverty are in the Social Justice sheet 'Poverty and hunger'.
Constitutional duty: Articles 21, 39(a), 41, 47.
Food: Department of Food and Public Distribution, FCI, State civil supplies; NFSA grievance officers and State Food Commissions.
Nutrition: ICDS through anganwadis (Ministry of Women and Child Development); PM POSHAN school meals.
Health: National Health Mission, Ayushman Arogya Mandirs, PM-JAY through State Health Agencies; National Medical Commission (2019 Act).
Poverty: Rural development and urban affairs ministries; NITI Aayog for measurement.
""",
        DIM="""
Legal entitlement | Rights framed by statute and court orders | Right to food case (2001); NFSA 2013
Digital delivery | Aadhaar seeding and e-POS cut diversion; portability helps migrants | One Nation One Ration Card
Convergence | Nutrition needs health, sanitation, food and care together | POSHAN Abhiyaan 2018; Mission Poshan 2.0 (2021)
Financing | Low public health spending pushes costs onto households | National Health Accounts
Federal | Wide inter-State variation in capacity and outcomes | Kerala and Tamil Nadu against Bihar and Uttar Pradesh
Local | Health and nutrition funds through local bodies | Fifteenth Finance Commission health grants of about ₹70,000 crore
""",
        VAL="""
PUCL v. Union of India | 2001 | Right to food; court commissioners
National Rural Health Mission | 2005 | ASHA workers; flexible funds to States
Tendulkar Committee | 2009 | Poverty line; 21.9% poor in 2011-12
National Food Security Act | 2013 | Legal entitlement
Shanta Kumar Committee | 2015 | PDS leakages; FCI reform
National Health Policy | 2017 | 2.5% of GDP; assurance-based approach
Ayushman Bharat | 2018 | Primary care centres plus insurance
PMGKAY | 2024 | Free NFSA grain for five years from 1 January 2024
NFHS-5 | 2019-21 | Outcome data for States and districts
""",
        ISS="""
Outdated coverage: NFSA beneficiary numbers still rest on Census 2011, leaving out later population growth.
Cereal bias: PDS secures calories, not dietary diversity; anaemia among women stays high (57% in NFHS-5).
Front-line strain: Anganwadi and ASHA workers are honorary, overloaded and under-paid.
Out-of-pocket costs: Outpatient care and medicines are largely outside insurance.
Fragmentation: Several ministries, each with its own data and field staff.
Exclusion: Authentication failures and documentation gaps hit the poorest.
Measurement disputes: Global indices versus official data; no official consumption poverty line since 2011-12.
""",
        WF="""
Done: End-to-end computerisation of PDS; fortified rice; Poshan Tracker; Ayushman Bharat Digital Mission; health grants to local bodies.
National Health Policy: Raise public spending; strengthen primary care.
Shanta Kumar Committee: Decentralised procurement; cash option where markets work.
NITI Aayog: District-level nutrition and MPI monitoring; aspirational districts and blocks.
Proposal: Update NFSA coverage after the census; add pulses and millets.
Workforce: Regularise and train front-line workers; public health cadre in States.
""",
        Q="\"India's record on reducing poverty is better than its record on hunger and health.\" Examine from a governance perspective. (15 marks)",
        STEPS="""
Intro: MPI decline against NFHS-5 nutrition numbers.
Why poverty fell: growth, transfers, assets (housing, sanitation, accounts) captured in the MPI.
Why nutrition and health lag: cereal-centred PDS, sanitation and care practices, low public health spending, weak primary care.
Governance factors: split responsibilities, front-line capacity, data, State variation.
What works: legal entitlement, portability, convergence, local grants.
Conclusion: move from schemes to systems.
For 10 marks: two reasons each, two fixes.
""",
        THESIS="Income and asset poverty respond to transfers and growth; hunger and ill-health need working systems at the front line, which is where Indian governance is thinnest.",
        ASK="""
Examine: governance challenges in food security; wants NFSA design and delivery gaps.
Discuss: role of States in health governance; wants Schedule entries and variation.
Critically analyse: insurance-led versus primary-care-led health policy; wants PM-JAY and Arogya Mandirs.
Evaluate: convergence in nutrition programmes; wants POSHAN design and results.
Comment: reliability of poverty and hunger indices; wants official and global measures.
""",
        ANGLE="Institutions and delivery; the Social Justice sheets cover concepts, measurement and scheme detail.",
        FIGS="""
oope | Out-of-pocket share of total health expenditure (National Health Accounts 2021-22) | 39.4%; government health expenditure 1.84% of GDP | 2024-09-25 | 2027-06-01 | National Health Systems Resource Centre, Ministry of Health and Family Welfare
p-ghi | India in the Global Hunger Index 2026 | Rank 100 of 122; score 24.1 ('serious'); the Government disputes the method | 2026-10-14 | 2027-06-01 | Concern Worldwide and Welthungerhilfe (non-official)
"""))

    n.append(N("gov", "pressure-groups", "Pressure groups and formal/informal associations",
        "Pressure groups: types, methods and their place in Indian democracy",
        "Pressure groups seek to influence policy without contesting for office; they widen participation between elections, but unequal resources, party links and unregulated lobbying can skew policy towards the organised.",
        [CONST + ": Article 19(1)(a), (b) and (c)", "Trade Unions Act, 1926 (now the Industrial Relations Code, 2020)", "NCERT Class X, Democratic Politics II, chapter on popular struggles and movements", ARC + ", 9th Report: Social Capital, A Shared Destiny (2008)"],
        R="""
define | How does a pressure group differ from a political party? | It seeks to influence government, not to form it; it represents a specific interest or cause and does not contest elections in its own name. | core
almond | What are Almond's four types of interest groups? | Institutional, associational, non-associational and anomic. | core
business | Name the main business associations. | FICCI (1927), ASSOCHAM (1920), CII (1895 origin; present name 1992), NASSCOM (1988). | dimensions
unions | Name the major central trade unions and their affiliations. | INTUC (Congress), AITUC (CPI), CITU (CPI(M)), BMS (RSS-affiliated), HMS (independent socialist). | dimensions
farm | Which recent agitation shows pressure-group power? | The farmers' protest of 2020-21 led by the Samyukta Kisan Morcha; the three farm laws were repealed in November 2021. | value-adds
lobby | Is lobbying regulated in India? | No specific law; unlike the United States (Lobbying Disclosure Act, 1995), there is no registration or disclosure. | issues
methods | List their methods. | Lobbying ministers and officials, representations to committees, media campaigns, strikes and bandhs, litigation, funding parties. | core
""",
        CORE="""
¶ A pressure group is an organised body that tries to shape public policy in its members' interest or for a cause. **Formal associations** have membership and offices (chambers, unions); **informal** ones are caste, community or kinship networks and factions that act without formal structure.
Constitutional basis: Freedoms of speech, assembly and association, subject to reasonable restrictions.
Interest groups: Sectional (business, labour, farmers, professions).
Cause or promotional groups: Environment, civil liberties, consumer rights.
Movements: Looser, mass-based, may become groups or parties (Assam movement to AGP).
Role: Interest articulation; parties aggregate.
""",
        DIM="""
Business | Access to ministries and pre-budget consultation | FICCI, CII, ASSOCHAM
Labour | Party-affiliated federations; influence falling with informalisation | Joint strikes against labour codes
Agrarian | Regional unions with mobilising power | BKU, Shetkari Sanghatana, AIKS, SKM
Professional | Self-regulation plus lobbying | Indian Medical Association; Bar Council
Identity-based | Caste and community associations seek reservation and recognition | Jat, Maratha, Patidar agitations
Cause groups | Use courts and media | PUCL, CSE, Narmada Bachao Andolan
Anomic | Spontaneous, sometimes violent outbursts | Riots, blockades
""",
        VAL="""
Gabriel Almond | 1960 | Typology of interest groups
Rajni Kothari | 1960s | Groups operate within the dominant party as factions
Rudolph and Rudolph | 1987 | 'Demand groups' and the weak organised sector
Chipko | 1973 | Cause group to policy change
Mandal agitations | 1990 | Identity mobilisation for and against reservation
Vishaka petition | 1997 | Women's groups using litigation
Farm laws repeal | 2021 | Sustained agitation reversing legislation
Second ARC, 9th Report | 2008 | Self-regulatory authorities for professions
Niira Radia tapes | 2010 | Exposed informal lobbying; no law followed
""",
        ISS="""
Unequal voice: Organised business and salaried employees are heard; informal workers, tenants and consumers are not.
Party capture: Unions and student bodies act as party wings; group autonomy is low.
Opaque lobbying: No register of lobbyists or record of meetings; influence shades into corruption.
Coercive methods: Bandhs, rail and road blockades impose costs on the public; courts have held bandhs illegal (1997).
Identity pressure: Demands for quotas by dominant castes strain the reservation framework.
Narrow interest: Gains for a group may cost the wider public (subsidies, protection).
Fragmentation: Many small groups with overlapping claims.
""",
        WF="""
Done: Pre-budget and pre-legislative consultations; standing committees invite evidence.
Proposal: A lobbying disclosure law with a public register; a private member's Bill was introduced in 2013.
Second ARC: Statutory self-regulatory bodies with lay members for professions.
Parliament: Publish submissions to committees; declare interests.
Groups: Internal democracy and audited accounts.
Inclusion: Help organise informal workers and consumers (labour codes' social-security boards; consumer councils).
""",
        Q="\"Pressure groups are both a sign of democratic health and a source of democratic distortion.\" Discuss in the Indian context. (15 marks)",
        STEPS="""
Intro: define; distinguish from parties.
Health: participation between elections, information for policy, check on government; examples (RTI campaign, farm protest).
Distortion: unequal resources, opaque lobbying, coercion, sectional gains.
Indian features: party-affiliated unions, caste associations, weak consumer voice.
Remedies: lobbying disclosure, committee transparency, organising the unorganised.
Conclusion: regulate methods, not the right to associate.
For 10 marks: two examples each side, two remedies.
""",
        THESIS="Pressure groups make democracy continuous rather than episodic; transparency of access and help for the unorganised keep that influence from becoming privilege.",
        ASK="""
Discuss: role of pressure groups in policy-making; wants methods and examples.
Distinguish: pressure groups and political parties; wants aims, methods, accountability.
Critically examine: need to regulate lobbying; wants comparative practice and the transparency case.
Analyse: changing nature of farmers' and trade union movements; wants organisation and outcomes.
Comment: informal associations such as caste groups in politics; wants reservation agitations.
""",
        CONTESTED="Farm-law agitation; caste-based quota agitations; lobbying."))

    n.append(N("gov", "role-of-civil-services-in-a-democracy", "Role of civil services in a democracy",
        "Civil services in a democracy: neutrality, accountability and reform",
        "A permanent, neutral, merit-based civil service gives continuity and impartial advice to elected governments; its Indian form is criticised for generalism, politicised transfers and weak outcome accountability.",
        [CONST + ": Articles 309 to 312 and 323A", ARC + ", 10th Report: Refurbishing of Personnel Administration (2008)", "T. S. R. Subramanian v. Union of India (2013)", "All India Services (Conduct) Rules, 1968; National Programme for Civil Services Capacity Building (Mission Karmayogi), 2020"],
        R="""
a311 | What protection does Article 311 give? | No dismissal or removal by an authority subordinate to the appointing one, and only after an inquiry with a reasonable opportunity to be heard, subject to three exceptions. | core
a312 | How is a new All-India Service created? | By Parliament after a Rajya Sabha resolution passed by two-thirds of members present and voting (Article 312). | core
patel | What did Sardar Patel say of the All-India Services? | In the Constituent Assembly (October 1949): the Union will go if you do not have a good All-India Service free to speak its mind. | value-adds
tsr | What did the T. S. R. Subramanian judgment (2013) direct? | Civil Services Boards for postings, fixed minimum tenure, and recording of oral instructions in writing. | value-adds
values | What are the classic civil service values? | Neutrality, anonymity, integrity, impartiality, objectivity, dedication to public service; permanence of tenure. | core
weber | What is Weber's model of bureaucracy? | Hierarchy, written rules, recruitment by merit, career tenure, impersonality: 'legal-rational authority'. | core
lateral | When did lateral recruitment at Joint Secretary level begin? | Advertised in 2018; first appointments in 2019. | dimensions
""",
        CORE="""
¶ In a parliamentary democracy ministers decide and answer to the legislature; civil servants **advise without fear and implement without favour**. Their tenure does not depend on the party in power.
Anchor: Part XIV; Article 310 (pleasure doctrine) limited by 311.
Structure: All-India Services (IAS, IPS, IFoS), Central Services, State Services; recruitment through UPSC and State PSCs.
Functions: Policy advice, implementation, delegated legislation, quasi-judicial work, regulation, crisis management, continuity during political change.
District level: The Collector as coordinator of the State's presence.
Day: Civil Services Day, 21 April, marks Patel's 1947 address to probationers.
""",
        DIM="""
Political neutrality | Serve any elected government with equal commitment | Conduct Rules bar political activity
Minister-civil servant relation | Minister sets policy; Secretary advises and executes | Rules of Business; convention of anonymity
Federal | All-India Services serve both Union and States | Cadre and deputation disputes
Accountability | To the minister, to law, to audit and courts; weak to citizens | Performance appraisal and 360-degree review for empanelment
Expertise | Generalist rotation against specialist domains | Lateral entry; domain assignment proposal
Ethics | Integrity under pressure; protection of honest decisions | Section 17A, Prevention of Corruption Act
""",
        VAL="""
Northcote-Trevelyan Report (Britain) | 1854 | Merit recruitment by open examination
First ARC | 1966-70 | Specialisation; Department of Personnel
Hota Committee | 2004 | Fixed tenure; code of ethics; Civil Services Board
Prakash Singh v. Union of India | 2006 | Fixed tenure and insulation for police leadership
Second ARC, 10th Report | 2008 | Civil Services law; performance management; exit after 20 years if unfit
T. S. R. Subramanian v. Union of India | 2013 | Boards, tenure, written orders
Baswan Committee | 2016 | Review of the examination pattern and age limits
Mission Karmayogi | 2020 | Competency-based capacity building
Nolan Committee (Britain) | 1995 | Seven principles of public life
""",
        ISS="""
Politicisation: Transfers and postings used to reward or punish; 'committed bureaucracy' was openly argued in the 1970s.
Short tenures: Average posting in many States is well under two years.
Generalist dominance: Technical ministries led by officers without domain depth.
Risk aversion: Fear of audit, vigilance and courts slows decisions.
Weak performance culture: Promotions by seniority; few removed for non-performance.
Elitism and distance: Colonial ethos of control persists; citizen interface is poor.
Cadre conflicts: Union-State disputes over central deputation of All-India Service officers (2022 proposal).
""",
        WF="""
Done: Mission Karmayogi; lateral entry; 360-degree review; e-HRMS; compulsory retirement reviews under FR 56(j).
Second ARC: A Civil Services Act stating values, tenure and a Central Civil Services Authority.
Second ARC: Domain assignment after about 13 years; competition for senior posts.
Hota Committee and Supreme Court: Civil Services Boards with statutory backing.
Proposal: Outcome-linked performance agreements for Secretaries.
Ethics: Code of ethics alongside conduct rules; protection for bona fide decisions.
""",
        Q="\"Political neutrality of the civil service is essential for democracy, but it is under strain in India.\" Examine and suggest measures. (15 marks)",
        STEPS="""
Intro: role in parliamentary system; Patel's defence of an independent service.
Why neutrality matters: continuity, impartial implementation, trust across parties.
Strain: transfers, post-retirement rewards, alignment with parties, pressure on dissent.
Safeguards existing: Articles 311 and 312, conduct rules, T. S. R. Subramanian directions.
Measures: Civil Services Act, statutory boards, fixed tenure, cooling-off, ethics code.
Conclusion: neutrality needs both protection for officers and accountability for results.
For 10 marks: two strains, three measures.
""",
        THESIS="Neutrality is sustained by secure tenure and transparent postings; without them the permanent executive bends towards the political executive of the day.",
        ASK="""
Examine: role of civil services in a democracy; wants functions and values.
Discuss: relationship between ministers and civil servants; wants conventions and friction.
Critically analyse: lateral entry into senior positions; wants merits, objections, safeguards.
Evaluate: need for a Civil Services Act; wants Second ARC and court directions.
Comment: generalist versus specialist debate; wants First and Second ARC positions.
""",
        PRE="pre-pol-governance-transparency-and-accountability", ANGLE="Neutrality and reform of the services; the Prelims note holds service rules and RTI provisions."))

    n.append(N("gov", "vulnerable-sections-governance", "Vulnerable-sections governance",
        "Governance for vulnerable sections: laws, institutions and delivery gaps",
        "India protects vulnerable groups through constitutional safeguards, special laws, dedicated commissions and earmarked budgets; the weak links are enforcement, convictions, data and the overlap of disadvantages.",
        [CONST + ": Articles 15, 16, 17, 23, 24, 46, 338 to 342A", "Scheduled Castes and the Scheduled Tribes (Prevention of Atrocities) Act, 1989; Rights of Persons with Disabilities Act, 2016", "Maintenance and Welfare of Parents and Senior Citizens Act, 2007; Transgender Persons (Protection of Rights) Act, 2019", "National Legal Services Authority v. Union of India (2014)"],
        R="""
who | Who are 'vulnerable sections' in GS2? | Scheduled Castes, Scheduled Tribes, backward classes, minorities, women, children, the elderly, persons with disabilities, transgender persons, unorganised and migrant workers. | core
poa | What do the PoA Act and its amendments provide? | Listed atrocities, special courts, relief and rehabilitation; 2015 added offences and exclusive courts; 2018 inserted Section 18A (no preliminary inquiry, no anticipatory bail). | dimensions
rpwd | What does the RPwD Act, 2016 guarantee? | 21 specified disabilities; 4% reservation in government jobs and 5% in higher education for benchmark disabilities; accessibility duties. | dimensions
nalsa | What did NALSA (2014) decide? | Transgender persons are a 'third gender' with rights under Articles 14, 15, 16, 19 and 21, and the right to self-identify. | value-adds
elderly | What does the 2007 senior citizens law provide? | Maintenance tribunals, an obligation on children and heirs, and old-age homes; a monthly ceiling of ₹10,000 that an amendment Bill seeks to remove. | dimensions
budget | What are the earmarked budget plans called now? | Development Action Plan for Scheduled Castes (DAPSC) and for Scheduled Tribes (DAPST), earlier the SC Sub-Plan (1979) and Tribal Sub-Plan (1974). | dimensions
pvtg | How many Particularly Vulnerable Tribal Groups are there? | 75; PM-JANMAN (November 2023) targets their habitations with housing, roads, water and health. | value-adds
""",
        CORE="""
¶ The syllabus phrase is 'mechanisms, laws, institutions and bodies constituted for the protection and betterment of these vulnerable sections'. The architecture has four layers.
Constitutional: Equality and non-discrimination (14 to 17), protective discrimination (15(4), 16(4)), Directive Principles (39, 41, 46), special officers and commissions.
Statutory: Group-specific protective and rights-giving laws.
Institutional: National and State commissions, nodal ministries, special courts, legal services authorities.
Programmatic: Scholarships, livelihoods, pensions, earmarked budgets.
""",
        DIM="""
Scheduled Castes | Protection from untouchability and atrocities; manual scavenging ban | PCR Act 1955; PoA Act 1989; 2013 Act; NCSC
Scheduled Tribes | Land, forest and self-governance rights | Fifth and Sixth Schedules; PESA 1996; Forest Rights Act 2006; NCST
Women | Protection at home and work; property and representation | Domestic Violence Act 2005; POSH Act 2013; NCW
Children | Care, protection, education | JJ Act 2015; POCSO 2012; RTE 2009; NCPCR
Persons with disabilities | Rights-based law aligned to the UN Convention | RPwD Act 2016; Chief Commissioner
Elderly and transgender persons | Maintenance; identity and non-discrimination | 2007 Act; 2019 Act; National Council for Transgender Persons
Workers | Social security for the unorganised | Code on Social Security 2020; e-Shram (2021)
""",
        DIMCOLS=["Group", "What the framework secures", "Law and body"],
        VAL="""
Protection of Civil Rights Act | 1955 | Enforces Article 17
Bonded Labour System (Abolition) Act | 1976 | Article 23
PoA Act | 1989 | Atrocities law; amendments 2015, 2018
Sachar Committee | 2006 | Socio-economic status of Muslims
Forest Rights Act | 2006 | Individual and community forest rights
NALSA v. Union of India | 2014 | Third gender
Vikash Kumar v. UPSC | 2021 | Reasonable accommodation is a right, not charity
Prohibition of Employment as Manual Scavengers Act | 2013 | Rehabilitation; liability for sewer deaths
UN Convention on the Rights of Persons with Disabilities | 2007 | Ratified by India; basis of the 2016 Act
""",
        ISS="""
Enforcement: Low conviction rates and high pendency in atrocity and child-abuse cases.
Fund use: Earmarked allocations diverted or shown notionally; no statutory backing at the Union level.
Commission weakness: Recommendatory powers, vacancies, delayed reports.
Awareness and access: Beneficiaries do not know entitlements; documentation barriers.
Intersectionality: A Dalit woman with a disability faces layered exclusion that single-group schemes miss.
Data: Disability and transgender numbers rest on Census 2011; no current caste data until the next census.
Misuse debate: Some argue protective laws are misused; courts and Parliament have restored strict provisions while requiring fair procedure.
""",
        WF="""
Done: Exclusive special courts; e-Shram registry; SMILE scheme for transgender persons and persons in begging; Accessible India Campaign (2015); PM-JANMAN.
Parliamentary committees: Statutory status for DAPSC and DAPST with non-lapsable funds, as some States have legislated.
NCSC and NCST reports: Time-bound trial; victim and witness protection.
Supreme Court (2023): Eradicate manual scavenging in phases; higher compensation for sewer deaths.
Data: Use the 2027 census and administrative data for group-wise outcomes.
Convergence: Single registry so that a person's multiple entitlements reach together.
""",
        Q="\"India has no shortage of laws and institutions for vulnerable sections; the shortage is of enforcement.\" Analyse. (15 marks)",
        STEPS="""
Intro: four-layer architecture in one line.
Breadth: sample of laws and bodies across groups.
Enforcement gaps: convictions, fund utilisation, toothless commissions, awareness.
Structural reasons: social power, police and prosecution capacity, fragmented delivery, poor data.
What has worked: special courts, scholarships, FRA titles where Gram Sabhas are active, digital registries.
Measures: binding timelines, statutory budgeting, intersectional design.
Conclusion: from protection on paper to capability in practice.
For 10 marks: three gaps, three measures.
""",
        THESIS="The framework is comprehensive in text; outcomes depend on policing, prosecution, budgets and local institutions that treat the vulnerable as rights-holders.",
        ASK="""
Analyse: effectiveness of laws for vulnerable sections; wants enforcement evidence.
Discuss: mechanisms for protection of SCs and STs; wants Acts, commissions, budgets.
Critically examine: Transgender Persons Act, 2019; wants NALSA standard against the Act's certificate process.
Evaluate: RPwD Act, 2016; wants shift to rights model and accessibility gaps.
Comment: intersectionality in welfare design; wants an illustration and a fix.
""",
        ANGLE="Architecture across all groups; the Social Justice sheets take each group's schemes and the commissions in detail.",
        CONTESTED="Alleged misuse of protective laws; adequacy of the 2019 transgender law."))
    return n
