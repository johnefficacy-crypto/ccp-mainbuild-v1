"""UPSC Mains GS2 notes, part 8b: 'Recent developments' units, social justice and IR (8 notes).

Guide 9.4: background first; every development sits in a figures block with stale_by within six months.
"""
from part0_helpers import *

BG = ["Background", "Standing position", "Source"]
IRC = ["Head", "Point", "Date or fact"]
S = "2027-03-31"
MEA = "Ministry of External Affairs, Annual Report 2024-25"


def build():
    n = []

    n.append(N("sj", "recent-digital-economy-platform-regulation", "Recent developments: digital-economy & platform regulation",
        "Recent developments: digital economy and platform regulation as social justice",
        "Platforms now mediate work, shopping, payments and play; regulation is catching up through social security for gig workers, a ban on online money games, child data safeguards, and competition and consumer rules.",
        ["Code on Social Security, 2020, Sections 2(35), 2(61) and 109 to 114", "Promotion and Regulation of Online Gaming Act, 2025", "Consumer Protection Act, 2019 and Guidelines for Prevention and Regulation of Dark Patterns, 2023", "Report of the Committee on Digital Competition Law (Ministry of Corporate Affairs, March 2024)"],
        R="""
gig | How does the Code on Social Security define a gig worker? | A person who works and earns outside a traditional employer-employee relationship; a platform worker does so through an online platform. | core
fund | How are gig-worker schemes to be funded under the Code? | Aggregators contribute 1% to 2% of annual turnover, capped at 5% of the amount paid to workers, into a social security fund. | dimensions
gaming | What does the Online Gaming Act, 2025 do? | Bans online money games, their advertising and payment processing; promotes e-sports and social games; sets up an authority. | dimensions
dark | What are dark patterns? | Deceptive interface designs such as false urgency, basket sneaking, confirm shaming and subscription traps; 13 types were listed in the 2023 guidelines. | dimensions
child | What does the DPDP Act require for children's data? | Verifiable consent of a parent for users under 18; no tracking, behavioural monitoring or targeted advertising at children. | dimensions
exante | What is ex-ante competition regulation? | Rules set in advance for large 'systemically significant' digital firms (no self-preferencing, no anti-steering), as proposed by the 2024 committee. | dimensions
""",
        CORE="""
¶ The social-justice question: who bears the risks of the platform economy? **Workers** without employee status, **consumers** facing opaque design, **children** and the indebted exposed to addictive products, and **small sellers** dependent on a few gatekeepers.
Scale: NITI Aayog (2022) estimated 77 lakh gig workers in 2020-21, rising to 2.35 crore by 2029-30.
Legal tools: Labour codes, consumer law, competition law, data protection law, IT Rules, State laws.
State role: Labour and betting are State or Concurrent subjects, so States legislate alongside the Union.
Public alternatives: ONDC (2022) for open commerce; UPI for payments.
""",
        DIM="""
Gig and platform work | Recognised in law; schemes to be notified; no minimum wage or employee status | Code on Social Security, 2020
State laws | Welfare boards funded by a fee on transactions | Rajasthan (2023); Karnataka (2025)
Online gaming | Money games prohibited nationwide | 2025 Act
E-commerce and consumers | Liability of marketplaces; ban on unfair trade practices and dark patterns | Consumer Protection (E-Commerce) Rules, 2020
Competition | Ex-post enforcement by the Competition Commission; draft ex-ante Bill | Competition Act, 2002; 2024 committee
Children online | Parental consent and no targeted advertising | DPDP Act, Section 9
""",
        DIMCOLS=BG,
        VAL="""
NITI Aayog, India's Booming Gig and Platform Economy | 2022 | Size and recommendations
Code on Social Security | 2020 | First legal recognition of gig workers
Rajasthan Platform Based Gig Workers Act | 2023 | First State law
Karnataka Platform Based Gig Workers Act | 2025 | Welfare fee of 1% to 5% per transaction
Consumer Protection Act | 2019 | Central Consumer Protection Authority
Dark Patterns Guidelines | 2023 | Thirteen listed practices
Committee on Digital Competition Law | 2024 | Draft Digital Competition Bill
Parliamentary Standing Committee on Finance, 53rd Report | 2022 | Anti-competitive practices by Big Tech
""",
        ISS="""
Worker status: Platforms call workers partners; unions seek employee rights, minimum earnings and transparency in algorithms and deactivation.
Gaming ban: The Government cites addiction, debt and suicides; industry cites job and revenue loss and a shift to offshore sites. Challenges are before the courts.
Speed versus safety: Very fast delivery models are criticised for pressure on riders.
Ex-ante rules: Supporters point to gatekeeper power; industry and some start-ups fear over-regulation.
Enforcement: Consumer and competition cases take years; penalties are small against turnover.
""",
        WF="""
NITI Aayog (2022): Paid sick leave, insurance, pensions and skilling for platform workers through a 'RAISE' framework.
Code on Social Security: Notify schemes; collect the aggregator contribution; use e-Shram IDs.
Competition committee: Thresholds for systemically significant enterprises with proportionate duties.
Consumer authority: Audits for dark patterns; class actions.
Gaming: Support e-sports and skilling of affected workers; block offshore operators.
Voice: Recognise platform workers' unions and grievance panels.
""",
        Q="\"The platform economy has created work and convenience but shifted risk onto workers and consumers.\" Examine recent regulatory responses in India. (15 marks)",
        STEPS="""
Intro: scale of platform economy; Articles 38, 39 and 43.
Risks: for workers, consumers, children, small sellers.
Responses for workers: Code on Social Security in force, State laws, e-Shram and health cover.
Responses for users: gaming law, dark-pattern rules, DPDP child safeguards, competition proposals.
Assessment: recognition without enforceable minimums; contested bans; slow enforcement.
Way forward: NITI's RAISE, ex-ante regulation calibrated by size, worker voice.
Conclusion: innovation with a floor of protection.
For 10 marks: three risks, three responses, two gaps.
""",
        THESIS="India has moved from ignoring platform risks to legislating on them; the next step is to turn recognition into enforceable entitlements without choking a sector that employs millions.",
        ASK="""
Examine: social security for gig and platform workers; wants Code, State laws, gaps.
Critically analyse: ban on online money games; wants rationale and objections.
Discuss: dark patterns and consumer protection online; wants guidelines and enforcement.
Evaluate: need for a digital competition law; wants committee proposal and critique.
Comment: protecting children online; wants DPDP provisions and practical limits.
""",
        CONTESTED="Online money gaming ban; employee status of gig workers; ex-ante digital competition regulation.",
        FIGS=f"""
p-codes | Code on Social Security, 2020 | In force from 21 November 2025; central rules finalised 8 May 2026 | 2026-05-08 | {S} | Ministry of Labour and Employment
gig-cover | Budget 2025-26 announcement for platform workers | Identity cards, e-Shram registration and PM-JAY health cover for about 1 crore gig workers | 2025-02-01 | {S} | Ministry of Finance
gaming | Promotion and Regulation of Online Gaming Act, 2025 | Passed August 2025; in force from 1 October 2025; challenges pending in the Supreme Court | 2025-10-01 | {S} | Ministry of Electronics and Information Technology
karnataka | Karnataka Platform Based Gig Workers (Social Security and Welfare) Act, 2025 | Enacted 2025; welfare fee of 1% to 5% on each transaction | 2025-09-12 | {S} | Government of Karnataka
dcb | Draft Digital Competition Bill, 2024 | Not introduced in Parliament; Government has said it needs further study | 2025-08-31 | {S} | Ministry of Corporate Affairs
p-dpdp | DPDP Rules, 2025 (including verifiable parental consent) | Notified 14 November 2025; phased over 18 months | 2025-11-14 | {S} | Ministry of Electronics and Information Technology
"""))

    n.append(N("sj", "recent-governance-infrastructure-consumer-welfare", "Recent developments: governance, infrastructure & consumer welfare",
        "Recent developments: basic infrastructure and consumer welfare",
        "Welfare is increasingly delivered as household infrastructure (water, housing, power, transport) and as consumer protection in markets; recent steps extend the big missions and strengthen the consumer regime, while quality and redress still lag.",
        ["Consumer Protection Act, 2019", "Jal Jeevan Mission: Operational Guidelines (Ministry of Jal Shakti, 2019)", "Pradhan Mantri Awas Yojana-Urban 2.0 guidelines (Ministry of Housing and Urban Affairs, 2024)", "Union Budget speech 2025-26 (Ministry of Finance)"],
        R="""
rights | Which consumer rights does the 2019 Act list? | Protection from hazardous goods, information, access to competitive prices, to be heard, redress, and consumer awareness: six rights in Section 2(9). | core
ccpa | What is the CCPA? | Central Consumer Protection Authority (2020): a regulator that can investigate, recall products, penalise misleading advertisements and file class actions. | core
tiers | What are the pecuniary limits of consumer commissions? | District up to ₹50 lakh, State up to ₹2 crore, National above ₹2 crore, by value of consideration paid (2021 Rules). | dimensions
liability | What is product liability under the Act? | Manufacturers, service providers and sellers are liable for harm from defective products or deficient services (Chapter VI). | dimensions
jjm | What does Jal Jeevan Mission promise? | A functional tap delivering 55 litres per person a day of prescribed quality to every rural household. | dimensions
smart | When did the Smart Cities Mission close? | Launched June 2015 for 100 cities; it ended on 31 March 2025. | dimensions
""",
        CORE="""
¶ Two meanings of welfare meet here. **Infrastructure as entitlement**: Article 21 has been read to include shelter, water and a clean environment. **Consumer welfare**: the citizen as buyer of goods and public services needs information, choice and redress.
Consumer regime: Three-tier commissions, CCPA, mediation cells, e-filing, product liability.
Sector regulators: TRAI, electricity commissions, RERA (2016), FSSAI, DGCA.
Urban missions: AMRUT 2.0 (water and sewerage), Swachh Bharat-Urban 2.0, PMAY-Urban 2.0.
Rural missions: Jal Jeevan, PMAY-Gramin, PMGSY, Saubhagya (household electrification).
""",
        DIM="""
Drinking water | Tap connections for all rural households | Jal Jeevan Mission (2019)
Housing | Pucca houses with basic amenities; 3 crore more houses approved in 2024 | PMAY-Gramin and PMAY-Urban 2.0
Urban services | Water, sewerage, mobility; city projects under special purpose vehicles | AMRUT 2.0 (2021); Smart Cities (2015-2025)
Household energy | Rooftop solar with up to 300 free units a month | PM Surya Ghar (2024)
Home buyers | Project registration, escrow of 70% of funds, tribunals | RERA, 2016
Consumer redress | Commissions, CCPA, National Consumer Helpline 1915 | 2019 Act
Online markets | Rules for marketplaces; dark-pattern and greenwashing guidelines | 2020 Rules; 2023 and 2024 guidelines
""",
        DIMCOLS=BG,
        VAL="""
UN Guidelines for Consumer Protection | 1985 | Basis of the 1986 Act
Consumer Protection Act | 1986 | First law; replaced in 2019
Indian Medical Association v. V. P. Shantha | 1995 | Medical services under consumer law
Real Estate (Regulation and Development) Act | 2016 | Home-buyer protection
Consumer Protection Act | 2019 | CCPA, product liability, e-commerce
Electricity (Rights of Consumers) Rules | 2020 | Service standards and compensation
Guidelines on coaching-sector advertisements | 2024 | Curbs on misleading claims
Right to Repair portal | 2022 | Repair information for consumers
National Consumer Day | 24 December | Marks the 1986 Act
""",
        ISS="""
Functionality: Connections and houses are counted; regular supply, water quality and maintenance are weaker.
Pendency: Several lakh consumer cases pending; vacancies in State and district commissions.
Urban finance: Municipal bodies lack own revenue to maintain assets created by missions.
Information asymmetry: Misleading advertising, hidden charges and health claims online.
Service failures: Large disruptions in aviation, telecom or banking show weak compensation norms.
Tax pass-through: Consumers gain from indirect-tax cuts only if firms pass them on.
""",
        WF="""
Jal Jeevan (extended phase): Focus on source sustainability, quality testing and operation by village water committees.
Fifteenth Finance Commission: Tied grants to local bodies for water and sanitation.
Consumer commissions: Fill vacancies; e-hearings; mediation first.
CCPA: Faster penalties and recalls; class actions for mass harm.
Regulators: Automatic compensation for service failures, as in the electricity rules.
Cities: Property-tax reform and municipal bonds to sustain assets.
""",
        Q="\"Creating infrastructure is not the same as assuring service.\" Examine with reference to household infrastructure missions and consumer redress in India. (15 marks)",
        STEPS="""
Intro: Article 21 and basic amenities; citizen as rights-holder and consumer.
Infrastructure push: water, housing, energy, urban missions and their coverage.
Service gap: functionality, quality, maintenance, municipal capacity.
Consumer regime: 2019 Act, CCPA, sector regulators.
Redress gap: pendency, vacancies, weak compensation.
Way forward: local operation and finance, service standards, faster redress.
Conclusion: entitlement is complete when service is reliable.
For 10 marks: two missions, two gaps, two reforms.
""",
        THESIS="The state has built assets at speed; welfare now depends on service standards that households can enforce, whether against a utility or a seller.",
        ASK="""
Examine: Consumer Protection Act, 2019; wants new features and working.
Discuss: Jal Jeevan Mission's progress and challenges; wants coverage and functionality.
Evaluate: Smart Cities Mission; wants design, outcomes, lessons.
Analyse: housing for all; wants PMAY phases and gaps.
Comment: role of the CCPA; wants powers and recent guidelines.
""",
        FIGS=f"""
jjm | Jal Jeevan Mission | Extended to 2028 in the 2025-26 Budget; about 81% of rural households with tap connections | 2025-12-31 | {S} | Ministry of Jal Shakti
ucf | Urban Challenge Fund | ₹1 lakh crore announced in the 2025-26 Budget for cities as growth hubs and redevelopment | 2025-02-01 | {S} | Ministry of Housing and Urban Affairs
p-gst | GST rate changes | Two main slabs of 5% and 18% from 22 September 2025; individual health and life insurance exempt | 2025-09-22 | {S} | GST Council
ejagriti | e-Jagriti platform | Launched January 2025 as the single portal for filing and hearing consumer cases | 2025-01-01 | {S} | Department of Consumer Affairs
surya | PM Surya Ghar: Muft Bijli Yojana | Target of 1 crore households; 10 lakh installations crossed in March 2025 | 2025-03-10 | {S} | Ministry of New and Renewable Energy
legal | Jan Vishwas (Amendment of Provisions) Bill, 2025 | Introduced August 2025 to decriminalise minor offences in 16 Central Acts; referred to a Select Committee | 2025-08-18 | {S} | Ministry of Commerce and Industry
"""))

    n.append(N("sj", "recent-health-nutrition-welfare", "Recent developments: health & nutrition welfare",
        "Recent developments: health and nutrition welfare",
        "Health cover has widened to all elderly citizens, new survey data show slow gains in child nutrition, and disease-elimination deadlines are arriving; the latest numbers and their limits are what an answer needs.",
        ["National Health Policy, 2017", "National Food Security Act, 2013", "National Family Health Survey-5 (2019-21) and NFHS-6 fact sheets (Ministry of Health and Family Welfare)", "Sample Registration System bulletins (Office of the Registrar General of India)"],
        R="""
vay | What is Ayushman Vay Vandana? | PM-JAY cover of ₹5 lakh a year for every citizen aged 70 and above regardless of income, from 29 October 2024. | dimensions
targets | State three National Health Policy 2017 targets. | Public health spending of 2.5% of GDP by 2025; under-five mortality 23 by 2025; maternal mortality ratio 100 by 2020. | core
nfsa | What does the NFSA guarantee and until when is grain free? | 5 kg per person a month for priority households, 35 kg per Antyodaya household; free under PMGKAY for five years from 1 January 2024. | dimensions
tb | What was India's TB target? | End TB by 2025, five years ahead of the SDG date of 2030; incidence has fallen but the target was not met. | dimensions
poshan | What is Poshan Tracker? | The app-based monitoring system of Saksham Anganwadi and Poshan 2.0 for growth measurement and take-home ration delivery. | dimensions
fort | What is the rice fortification programme? | Rice enriched with iron, folic acid and vitamin B12 supplied through all food schemes; continued to December 2028. | dimensions
""",
        CORE="""
¶ Health is a State subject delivered largely through Centrally Sponsored Schemes. Nutrition rests on three statutory channels (PDS, ICDS, school meals) under the NFSA.
Health architecture: National Health Mission; Ayushman Bharat's four parts (Arogya Mandirs, PM-JAY, Digital Mission, infrastructure mission).
Financing trend: Government share of health spending has risen and out-of-pocket share fallen over a decade, on National Health Accounts estimates.
Demographic turn: Fertility below replacement; ageing and non-communicable diseases rising.
Data sources: NFHS, SRS, National Health Accounts, Poshan Tracker, WHO reports.
""",
        DIM="""
Insurance cover | Bottom 40% of households, plus all aged 70 and above | PM-JAY (2018; 2024 extension)
Primary care | Over 1.7 lakh Ayushman Arogya Mandirs | Ayushman Bharat
Maternal and child health | Sharp fall in maternal and infant mortality over two decades | SRS
Child nutrition | Stunting and wasting falling slowly; anaemia high | NFHS
Food security | Free grain to about 81 crore people | NFSA; PMGKAY
Disease elimination | Polio (2014), maternal and neonatal tetanus (2015), trachoma (2024) achieved | WHO certifications
Mental health | Rights-based law; national tele-counselling service | Mental Healthcare Act, 2017; Tele-MANAS (2022)
""",
        DIMCOLS=BG,
        VAL="""
Bhore Committee | 1946 | Primary care blueprint
National Health Policy | 2017 | Targets
High Level Expert Group (K. Srinath Reddy) | 2011 | Universal health coverage
NFSA | 2013 | Legal right to food
Ayushman Bharat | 2018 | Insurance and primary care
National Medical Commission Act | 2019 | Medical education regulator
Fifteenth Finance Commission | 2020 | Health grants; 8% of State budgets for health
WHO Pandemic Agreement | 2025 | Adopted by the World Health Assembly, 20 May 2025
Sukdeb Saha v. State of Andhra Pradesh | 2025 | Supreme Court guidelines on student mental health
""",
        ISS="""
Spending target: Public health expenditure remains short of 2.5% of GDP.
Insurance limits: Hospital cover does not pay for outpatient care and medicines, the bulk of household spending; hospital dues and audit flags persist.
Nutrition: A fifth of children are wasted; diets are cereal-heavy.
Technology in delivery: Face-recognition and app-based verification in anganwadis are defended as plugging leakage and criticised for excluding beneficiaries where networks fail.
Data disputes: Survey methods and global estimates (TB, hunger) are debated between the Government and publishers.
Missed deadlines: TB by 2025 and measles-rubella by 2026.
""",
        WF="""
National Health Policy: Two-thirds of resources to primary care.
High Level Expert Group: Free essential medicines and diagnostics.
Fifteenth Finance Commission: States to raise health spending to 8% of their budgets.
NITI Aayog (2021): Cover the 'missing middle' with affordable insurance.
Nutrition: Diversify the food basket; focus on the first 1,000 days; test and treat anaemia.
Elderly: Geriatric care in primary centres to match the new insurance cover.
""",
        Q="\"Recent health initiatives have expanded financial protection, but nutrition outcomes continue to lag.\" Discuss with recent data. (15 marks)",
        STEPS="""
Intro: National Health Policy goal; two tracks of health and nutrition.
Financial protection: PM-JAY, cover for the elderly, fall in out-of-pocket share, insurance tax relief.
Service gains: mortality decline, institutional deliveries, elimination milestones.
Nutrition lag: NFHS figures on stunting, wasting, anaemia; reasons.
Delivery concerns: technology exclusions, primary-care gaps, missed disease deadlines.
Way forward: primary care, medicines, diversified food basket, convergence.
Conclusion: cover must translate into healthier lives.
For 10 marks: three gains, three lags.
""",
        THESIS="Insurance and transfers have reduced the cost of illness and hunger; improving nutrition and primary care needs investment that shows up more slowly in the data.",
        ASK="""
Discuss: extension of PM-JAY to all citizens above 70; wants design and system readiness.
Critically examine: India's TB elimination effort; wants target, progress, gaps.
Analyse: NFHS trends in child nutrition; wants data and causes.
Evaluate: free foodgrain under PMGKAY; wants coverage, cost, nutrition critique.
Comment: mental health as a public-health priority; wants law and services.
""",
        ANGLE="Latest data and scheme changes; static design is in the flagship health and 'Health for All' sheets.",
        FIGS=f"""
p-nfhs6 | NFHS-6 (2023-24), children under five | Stunted 29.3%; wasted 19.0%; institutional deliveries 90.6% (fact sheets, May 2026) | 2026-05-29 | {S} | Ministry of Health and Family Welfare
p-tb | TB incidence in India | 187 per lakh in 2024, a 21% fall from 237 in 2015; the 2026 WHO report withheld India's estimate | 2026-11-12 | {S} | World Health Organization
mmr | Maternal mortality ratio (SRS 2021-23) | 88 per lakh live births (97 in 2018-20) | 2025-09-30 | {S} | Office of the Registrar General of India
p-oope | Out-of-pocket share of total health expenditure | 39.4% in 2021-22 (64.2% in 2013-14); check the 2022-23 National Health Accounts | 2026-05-27 | {S} | Ministry of Health and Family Welfare
p-mr | Measles and rubella elimination target | 2026; WHO assessments in 2026 indicated it would be missed | 2026-11-30 | {S} | World Health Organization
p-ins | GST on individual health and life insurance premiums | Exempt from 22 September 2025 (18% earlier) | 2025-09-22 | {S} | GST Council
fort | Fortified rice supply | Continued to December 2028 with full Central funding of about ₹17,082 crore | 2024-10-09 | {S} | Department of Food and Public Distribution
"""))

    n.append(N("sj", "recent-marginalised-community-rights-based-welfare", "Recent developments: marginalised-community & rights-based welfare",
        "Recent developments: marginalised communities and rights-based welfare",
        "Recent years have seen sub-classification of Scheduled Castes allowed, caste enumeration ordered, tribal saturation schemes launched, court directions on disability access and manual scavenging, and contested changes to waqf law and rural employment.",
        [CONST + ": Articles 14, 15, 16, 17, 21, 25 to 30, 46, 338 to 342A", "State of Punjab v. Davinder Singh (2024); Rajive Raturi v. Union of India (2024); Dr. Balram Singh v. Union of India (2023)", "Rights of Persons with Disabilities Act, 2016; Transgender Persons (Protection of Rights) Act, 2019; Prohibition of Employment as Manual Scavengers and their Rehabilitation Act, 2013", "PM-JANMAN and Dharti Aaba Janjatiya Gram Utkarsh Abhiyan guidelines (Ministry of Tribal Affairs)"],
        R="""
davinder | What did Davinder Singh (2024) allow? | Sub-classification of Scheduled Castes by States on quantifiable data, 6:1; four judges also favoured a creamy-layer test for SCs and STs. | dimensions
raturi | What did Rajive Raturi (2024) direct? | Accessibility standards must be mandatory, not guidelines; Rule 15 of the 2017 Rules was held inconsistent with the Act. | dimensions
balram | What did Balram Singh (2023) order? | Complete eradication of manual scavenging; compensation of ₹30 lakh for sewer deaths; rehabilitation of families. | dimensions
janman | What is PM-JANMAN? | A November 2023 mission of ₹24,104 crore for 75 Particularly Vulnerable Tribal Groups: housing, roads, water, health, education, livelihoods. | dimensions
nalsa | What did NALSA (2014) recognise? | Transgender persons as a third gender with rights to self-identification and affirmative action. | value-adds
rights | What is a rights-based welfare law? | One that gives a justiciable entitlement with a duty-holder and redress: RTI 2005, MGNREGA 2005, Forest Rights Act 2006, RTE 2009, NFSA 2013. | core
""",
        CORE="""
¶ 'Marginalised' covers groups disadvantaged by **caste, tribe, religion, gender, disability, age or occupation**. The Constitution answers with equality (Articles 14 to 17), special provisions (15(4), 16(4), 46) and watchdog bodies (Articles 338 to 338B).
Two approaches: Rights-based laws of 2005-13 and the more recent saturation-and-transfer approach.
Data base: Census 2011 and SECC 2011 are dated; a new census with caste enumeration is under way.
Courts: Directions under Articles 32 and 142 often set the pace on disability, sanitation workers and queer rights.
Federal role: States implement reservation, sub-classification and most welfare laws.
""",
        DIM="""
Scheduled Castes | Sub-classification now permissible; States appointing commissions and legislating | Davinder Singh (2024)
Scheduled Tribes | Saturation of basic services in tribal villages | PM-JANMAN (2023); Dharti Aaba Abhiyan (2024)
Persons with disabilities | Mandatory accessibility; digital access part of Article 21 | Rajive Raturi (2024); Amar Jain (2025)
Sanitation workers | Mechanisation; ban on hazardous cleaning | 2013 Act; NAMASTE scheme (2023)
Minorities | Waqf administration changed by amendment | Waqf Act, 1995
Queer persons | No right to marry; State to remove discrimination | Supriyo v. Union of India (2023)
Elderly | Health cover and maintenance law | Maintenance and Welfare of Parents and Senior Citizens Act, 2007
""",
        DIMCOLS=BG,
        VAL="""
Indra Sawhney v. Union of India | 1992 | 50% ceiling; creamy layer for OBCs
NALSA v. Union of India | 2014 | Transgender rights
Navtej Singh Johar v. Union of India | 2018 | Decriminalised same-sex relations
Dr. Balram Singh v. Union of India | 2023 | Manual scavenging
State of Punjab v. Davinder Singh | 2024 | Sub-classification
Rajive Raturi v. Union of India | 2024 | Accessibility
Sachar Committee | 2006 | Status of Muslims
Xaxa Committee | 2014 | Status of tribal communities
Uniform Civil Code of Uttarakhand Act | 2024 | First State code after independence; Scheduled Tribes exempt
""",
        ISS="""
Sub-classification: Supporters say benefits have clustered in a few castes; opponents say it fragments a constitutionally single class and that a creamy layer has no place where untouchability is the basis.
Caste enumeration: Evidence for policy against the risk of sharper identity politics.
Waqf amendments: The Government says they bring transparency and gender inclusion; Muslim bodies and opposition parties say they intrude on Article 26 autonomy. The matter is before the Supreme Court.
Rights to schemes: Replacing the rural employment law is seen by critics as a retreat from justiciable entitlements; the Government points to more days and assets.
Implementation: Sewer deaths continue; accessibility deadlines missed; forest-rights claims rejected in bulk.
Uniform civil codes: Gender equality argument against minority and tribal autonomy concerns.
""",
        WF="""
Supreme Court (2024): Sub-classification only on empirical data, open to judicial review.
Supreme Court (2023): Mechanise sewer cleaning; fix responsibility on employers and local bodies.
Xaxa Committee: Protect land and Gram Sabha consent in tribal areas.
Disability: Notify mandatory accessibility rules; budget for retrofitting.
Data: Use the census to update beneficiary lists and budgets.
Dialogue: Consult affected communities before personal-law or religious-endowment reform.
""",
        Q="\"Recent judicial and policy developments have shifted the focus from who is marginalised to who among the marginalised is left behind.\" Discuss. (15 marks)",
        STEPS="""
Intro: constitutional promise of substantive equality.
Within-group equity: Davinder Singh; PVTG focus; creamy-layer debate.
Data turn: caste enumeration; need for evidence.
Court-led inclusion: disability access, sanitation workers, transgender persons.
Contested measures: waqf law, civil codes, rural employment change; both positions.
Gaps: implementation and dated data.
Conclusion: targeting the last person needs data, consultation and enforcement.
For 10 marks: two developments on within-group equity, two contested issues, two gaps.
""",
        THESIS="Policy is moving toward finer targeting within disadvantaged groups; that is consistent with substantive equality if it rests on data and on consultation with those affected.",
        ASK="""
Discuss: sub-classification among Scheduled Castes; wants judgment and arguments.
Critically examine: caste census; wants case for and against.
Evaluate: PM-JANMAN and tribal saturation schemes; wants design and limits.
Analyse: persistence of manual scavenging; wants law, judgment, gaps.
Comment: rights-based versus scheme-based welfare; wants examples and trade-offs.
""",
        CONTESTED="Sub-classification and creamy layer; caste enumeration; Waqf (Amendment) Act, 2025; uniform civil code; VB-G RAM G Act.",
        FIGS=f"""
p-census | Caste enumeration | To be done in the population phase of Census 2027 (reference date 1 March 2027) | 2026-01-07 | {S} | Office of the Registrar General of India
waqf | Waqf (Amendment) Act, 2025 | In force April 2025; Supreme Court interim order of 15 September 2025 stayed some provisions | 2025-09-15 | {S} | Supreme Court of India
ucc | Uniform Civil Code, Uttarakhand | In force from 27 January 2025 | 2025-01-27 | {S} | Government of Uttarakhand
dharti | Dharti Aaba Janjatiya Gram Utkarsh Abhiyan | Launched 2 October 2024; ₹79,156 crore; about 63,000 tribal-majority villages | 2024-10-02 | {S} | Ministry of Tribal Affairs
p-vbg | Rural employment guarantee | VB-G RAM G Act, 2025 replaced MGNREGA from 1 July 2026; 125 days | 2026-07-01 | {S} | Ministry of Rural Development
p-132 | Women's reservation | 132nd Amendment Bill (passed December 2026) links it to the first delimitation under it; ratification awaited | 2026-12-03 | {S} | Ministry of Law and Justice
"""))

    n.append(N("ir", "recent-connectivity-security-new-frontier-diplomacy", "Recent developments: connectivity, security & new-frontier diplomacy",
        "Recent developments: connectivity, security and new-frontier diplomacy",
        "India's diplomacy now covers corridors, critical minerals, AI, space and the seabed alongside older security concerns; recent shocks include war in West Asia, the end of US-Russia arms control and sanctions pressure on connectivity projects.",
        [MEA, "Memorandum of Understanding on the India-Middle East-Europe Economic Corridor (September 2023)", "Agreement under UNCLOS on Marine Biological Diversity of Areas beyond National Jurisdiction (2023)", "Artemis Accords (signed by India, June 2023)"],
        R="""
imec | Who signed the IMEC memorandum? | India, the United States, Saudi Arabia, the UAE, France, Germany, Italy and the European Union, at New Delhi in September 2023. | dimensions
instc | What is the INSTC? | A 7,200-kilometre ship, rail and road route from India through Iran to Russia and Europe, under a 2000 agreement. | dimensions
sindoor | What was Operation Sindoor? | India's strikes of 7 May 2025 on terror infrastructure in Pakistan and Pakistan-occupied territory after the Pahalgam attack of 22 April; hostilities stopped on 10 May. | dimensions
bbnj | What does the BBNJ ('High Seas') treaty cover? | Marine genetic resources and benefit-sharing, area-based tools such as protected areas, environmental impact assessment and capacity-building beyond national jurisdiction. | dimensions
artemis | What are the Artemis Accords? | Non-binding US-led principles for civil exploration of the Moon and beyond; India signed in June 2023. | dimensions
nofirst | What are India's long-standing disarmament positions? | No first use; outside the NPT and CTBT as discriminatory; supports a universal, verifiable nuclear weapons convention and a fissile-material treaty. | core
""",
        CORE="""
¶ 'New frontiers' are domains where rules are still being written: **critical and emerging technology, outer space, cyberspace, the deep seabed, polar regions and critical minerals**. Connectivity is their physical counterpart.
Connectivity doctrine: Projects must respect sovereignty, be transparent and financially sustainable (India's stated objection to the Belt and Road Initiative since 2017).
Security doctrine: Zero tolerance for terrorism; no distinction between terrorists and their sponsors.
Technology diplomacy: Bilateral tracks (US, EU, Japan), Quad working groups, Global Partnership on AI.
Resource diplomacy: KABIL (2019) for overseas mineral assets; Minerals Security Partnership (joined 2023).
""",
        DIM="""
Cooperation | Westward corridors: IMEC and INSTC-Chabahar | Ten-year Chabahar contract, May 2024
Cooperation | Eastward links: Kaladan project and Trilateral Highway | Sittwe port operational 2023
Cooperation | Technology: semiconductors, AI, telecom with trusted partners | India-US iCET (2023), renamed TRUST (2025)
Cooperation | Space: human spaceflight and joint missions | Axiom-4 and NISAR, 2025
Friction | Sanctions on Iran and war in West Asia disrupt routes | Red Sea attacks from 2023; Hormuz risk
Friction | Arms-control decay and nuclear signalling | Treaties lapsing without successors
Friction | Cross-border terrorism and its escalation risks | Pahalgam and Operation Sindoor, 2025
India's position | Rules for new domains should be inclusive and development-oriented | Statements at the UN and G20
""",
        DIMCOLS=IRC,
        VAL="""
Outer Space Treaty | 1967 | Basic space law
UNCLOS | 1982 | Oceans and seabed
INSTC agreement | 2000 | North-South route
KABIL | 2019 | Overseas critical minerals
Artemis Accords | 2023 | India joined
IMEC | 2023 | Announced at the G20
BBNJ Agreement | 2023 | Adopted June 2023
India-EFTA TEPA | 2024 | Investment-linked trade pact
National Critical Mineral Mission | 2025 | Domestic and overseas sourcing
""",
        ISS="""
Corridors on hold: IMEC depends on stability between Israel and the Gulf; Chabahar on US sanctions policy.
China's lead: Belt and Road projects, rare-earth processing and port presence outpace alternatives.
Response to terrorism: India states that strikes were measured and non-escalatory and that terror and talks cannot go together; Pakistan disputes India's account. Third-party mediation claims are rejected by India.
Technology access: Export controls and tariffs complicate trusted-partner arrangements.
Rule gaps: No binding rules on military AI, space debris or seabed mining exploitation.
Nuclear order: Lapse of bilateral limits raises arms-race risks in Asia.
""",
        WF="""
Stated policy: Diversify routes; keep Chabahar and INSTC alive through engagement with Iran, Russia and Central Asia.
Minerals: Overseas acquisitions, recycling and processing capacity under the national mission.
Norms: Shape AI, space and seabed rules through the G20, Quad, BRICS and the UN.
Deterrence: Stronger intelligence, air defence and indigenous capability.
Maritime: Ratify and implement ocean agreements; build domain awareness.
Partnerships: Co-development over purchase in defence and technology.
""",
        Q="\"Connectivity and technology have become the new instruments of India's foreign policy, but both remain hostage to geopolitics.\" Examine. (15 marks)",
        STEPS="""
Intro: from territory to corridors, chips and minerals.
Connectivity initiatives: IMEC, INSTC-Chabahar, eastward projects.
Technology and frontier tracks: AI summit, space cooperation, critical minerals, ocean treaty.
Geopolitical constraints: West Asian conflict, sanctions, tariffs and export controls, China's lead.
Security backdrop: terrorism and the 2025 crisis; arms-control decay.
Way forward: diversification, capability, norm-shaping.
Conclusion: resilience through multiple routes and partners.
For 10 marks: two initiatives each, three constraints.
""",
        THESIS="India is investing in corridors and technology partnerships to reduce dependence; their pay-off depends on conflicts and sanctions it does not control, which argues for redundancy.",
        ASK="""
Examine: prospects of IMEC and INSTC; wants routes and obstacles.
Discuss: critical minerals in India's diplomacy; wants mission and partnerships.
Analyse: India's response to cross-border terrorism since 2025; wants doctrine and diplomacy.
Evaluate: India's role in global AI governance; wants summit and positions.
Comment: collapse of arms control and India's interests; wants treaties and doctrine.
""",
        PRE="pre-sci-ir-connectivity-and-development-partnerships", ANGLE="Developments of 2025-26; the Prelims note holds routes and project facts.",
        CONTESTED="Operation Sindoor and India-Pakistan hostilities; Iran sanctions.",
        FIGS=f"""
p-iwt | Indus Waters Treaty | Held in abeyance by India since 23 April 2025; India did not accept the August 2026 Court of Arbitration award | 2026-08-31 | {S} | Ministry of External Affairs
p-chabahar | US sanctions waiver for Chabahar | Revoked September 2025; a temporary waiver ran to April 2026; later position to be checked | 2026-04-26 | {S} | Ministry of External Affairs
p-iran | Conflict involving Iran, 2026 | Strikes from 28 February; ceasefire on 8 April 2026; shipping through Hormuz disrupted | 2026-04-08 | {S} | Ministry of External Affairs
p-start | New START (US-Russia) | Expired 5 February 2026 with no successor | 2026-02-05 | {S} | United Nations Office for Disarmament Affairs
p-npt | NPT Review Conference, 2026 | Ended 22 May 2026 without a consensus document | 2026-05-22 | {S} | United Nations
p-bbnj | BBNJ Agreement | In force from 17 January 2026 | 2026-01-17 | {S} | United Nations
p-ai | India AI Impact Summit | New Delhi, 16-20 February 2026; declaration endorsed by about 88 countries and bodies | 2026-02-21 | {S} | Ministry of Electronics and Information Technology
"""))

    n.append(N("ir", "recent-global-governance-multilateral-institutions", "Recent developments: global governance & multilateral institutions",
        "Recent developments: global governance and multilateral institutions",
        "Multilateral bodies face a funding squeeze, great-power withdrawal and deadlock just as leadership changes fall due; India, chairing BRICS in 2026, presents itself as a bridge and presses for reform.",
        ["Charter of the United Nations (1945)", "Pact for the Future (UN General Assembly resolution 79/1, September 2024)", "G20 New Delhi Leaders' Declaration (September 2023)", MEA],
        R="""
sg | How is the UN Secretary-General chosen? | Appointed by the General Assembly on the Security Council's recommendation (Article 97); any permanent member can veto; five-year term by convention. | core
pact | What did the Pact for the Future contain? | Commitments on Security Council reform, financial-architecture reform, a Global Digital Compact and a Declaration on Future Generations. | dimensions
icj | What did the ICJ say on climate in 2025? | Advisory opinion of 23 July 2025: States have legal obligations to protect the climate system, and breach can entail responsibility. | dimensions
moratorium | What is the WTO e-commerce moratorium? | A practice since 1998 of not levying customs duties on electronic transmissions, renewed at each Ministerial Conference; India has questioned its revenue cost. | dimensions
troika | What is the G20 troika for 2026? | South Africa (2025), the United States (2026) and the United Kingdom (2027). | dimensions
ffd | What was FfD4? | The Fourth International Conference on Financing for Development at Seville, mid-2025, which adopted the 'Compromiso de Sevilla'. | value-adds
""",
        CORE="""
¶ Global governance is the set of institutions and rules through which States manage shared problems. Its present strain has three sources: **rivalry among major powers, unilateral action by the largest funder, and under-representation of the Global South**.
India's position: 'Reformed multilateralism'; permanent Security Council seat; development-first agenda.
India's platforms: G20 (presidency 2023), BRICS (chair 2026), Voice of Global South summits, G4, L.69.
Funding model: Assessed contributions for the regular budget; voluntary funds for agencies.
Rule-making shift: From universal treaties to clubs and coalitions.
""",
        DIM="""
Cooperation | Development and debt: G20 common framework, bank reform | New Delhi (2023) and Johannesburg (2025) declarations
Cooperation | Health: first pandemic treaty text | World Health Assembly, May 2025
Cooperation | Oceans and climate law | High-seas treaty; ICJ advisory opinion (2025)
Friction | US withdrawal from bodies and agreements; unpaid dues | WHO, Paris Agreement, UNESCO notices in 2025
Friction | Security Council deadlock on major wars | Repeated vetoes on Ukraine and Gaza
Friction | Trade system without appellate review | Since December 2019
Milestone | UN at 80; 'UN80' restructuring to cut costs | Launched March 2025
India's position | Text-based negotiations on Council reform; Global South voice in finance | General Assembly statements
""",
        DIMCOLS=IRC,
        VAL="""
UN Charter | 1945 | Article 108 amendment bar
Inter-Governmental Negotiations | 2009 | Council reform track
Paris Agreement | 2015 | Climate regime
African Union in the G20 | 2023 | India's presidency
Pact for the Future | 2024 | Reform commitments
COP29 finance goal | 2024 | At least $300 billion a year by 2035 for developing countries
WHO Pandemic Agreement | 2025 | Adopted 20 May 2025
ICJ advisory opinion on climate | 2025 | Legal obligations of States
COP30, Belem | 2025 | Tenth anniversary of Paris
""",
        ISS="""
Funding crisis: Arrears and aid cuts force job and programme reductions across the UN system.
Withdrawal: The United States calls several bodies wasteful or biased; others see a retreat that weakens common action and opens space for rivals.
Legitimacy: The Council's composition and veto; quota shares at the IMF.
Fragmentation: G7, BRICS and regional blocs set competing norms.
Climate finance: Developing countries, India among them, call pledged sums inadequate.
Leadership: Selection of the next Secretary-General tests whether the permanent members can agree.
""",
        WF="""
G4 and L.69: Time-bound, text-based talks on expanding both categories of Council seats.
G20 expert group (2023): Bigger and better development banks.
India: Use BRICS and G20 roles for consensus on debt, digital public infrastructure and climate finance.
WTO: Restore dispute settlement; settle public stockholding.
Funding: Wider base of contributors; predictable core funding.
Secretary-General: Transparent selection with regional rotation and gender balance.
""",
        Q="\"Multilateralism is in crisis, yet no country can do without it.\" Examine the recent stresses on global institutions and India's response. (15 marks)",
        STEPS="""
Intro: UN at 80; why multilateralism matters to a developing power.
Stresses: funding, withdrawals, veto deadlock, trade-system paralysis, weak climate outcomes.
What still works: pandemic agreement, oceans treaty, ICJ opinion, G20 declarations.
India's response: reformed multilateralism, Global South voice, BRICS chair, issue coalitions.
Limits: Charter amendment bar; rival blocs.
Way forward: reform coalitions, bank reform, restored dispute settlement.
Conclusion: reform, not replacement.
For 10 marks: three stresses, three responses.
""",
        THESIS="Institutions are weakened but still produce rules no club can; India's interest lies in keeping them working while widening who decides.",
        ASK="""
Examine: crisis of multilateralism; wants causes and examples.
Discuss: India's BRICS chairship; wants priorities and constraints.
Critically analyse: UN funding and reform; wants UN80 and Council reform.
Evaluate: outcomes of recent climate conferences for developing countries; wants finance and equity.
Comment: selection of the UN Secretary-General; wants process and reform demands.
""",
        PRE=["pre-sci-ir-united-nations-system-and-principal-organs", "pre-sci-ir-global-summits-declarations-and-compacts"], ANGLE="Developments of 2025-26; static structure is in the Prelims notes and the 'Global institutions' sheet.",
        FIGS=f"""
p-sg | UN Secretary-General | António Guterres's term ends 31 December 2026; successor not appointed as of early December 2026 | 2026-12-04 | 2027-01-31 | United Nations
p-unsc | Elected to the Security Council for 2027-28 | Austria, Kyrgyzstan, Portugal, Trinidad and Tobago, Zimbabwe | 2026-06-03 | {S} | United Nations General Assembly
p-brics | 18th BRICS summit | New Delhi, 12-13 September 2026, India in the chair; no new members announced; China chairs in 2027 | 2026-09-13 | {S} | Ministry of External Affairs
p-g20 | G20, 2026 | United States presidency; summit scheduled at Miami, 14-15 December 2026; outcome to be checked | 2026-12-13 | {S} | G20
p-mc14 | WTO 14th Ministerial Conference | E-commerce customs-duty moratorium lapsed on 30 March 2026, the first lapse since 1998 | 2026-03-30 | {S} | World Trade Organization
p-cop31 | COP31 | Antalya, November 2026, with Australia leading negotiations; ended without a cover decision | 2026-11-22 | {S} | UNFCCC
p-who | WHO Pandemic Agreement | Adopted 20 May 2025; not open for signature until the pathogen access and benefit-sharing annex is agreed | 2026-05-31 | {S} | World Health Organization
"""))

    n.append(N("ir", "recent-neighbourhood-regional-diplomacy", "Recent developments: india's neighbourhood & regional diplomacy",
        "Recent developments: India's neighbourhood and regional diplomacy",
        "Governments have changed in Bangladesh, Nepal, Sri Lanka and Myanmar since 2024, ties with Pakistan are frozen after the 2025 crisis, and relations with China are being repaired step by step.",
        [MEA, "Indus Waters Treaty (1960); Treaty on Sharing of the Ganga Waters at Farakka (1996)", "BIMSTEC Charter (2022) and Bangkok Vision 2030 (Sixth BIMSTEC Summit, April 2025)", "India-China Agreement on Political Parameters and Guiding Principles for the Settlement of the Boundary Question (2005)"],
        R="""
pahalgam | What triggered the 2025 India-Pakistan crisis? | The terror attack at Pahalgam on 22 April 2025 that killed 26 people; India responded with diplomatic steps and Operation Sindoor on 7 May. | dimensions
steps | What steps did India announce on 23 April 2025? | Indus Waters Treaty held in abeyance, Attari check-post closed, visas cancelled, mission strength cut. | dimensions
china | What marked the India-China thaw? | Patrolling arrangement (October 2024), leaders' meetings at Kazan and Tianjin, resumed Kailash Manasarovar Yatra and direct flights in 2025. | dimensions
nepal | What happened in Nepal in September 2025? | Youth-led protests brought down the Oli government; former Chief Justice Sushila Karki headed an interim government until elections. | dimensions
lanka | What help did India give Sri Lanka in late 2025? | Operation Sagar Bandhu after Cyclone Ditwah: relief, engineers and a reconstruction package. | dimensions
bimstec | What did the Sixth BIMSTEC Summit adopt? | Bangkok Vision 2030 and a maritime transport cooperation agreement, April 2025. | dimensions
""",
        CORE="""
¶ Standing frame: **Neighbourhood First**, non-reciprocity, connectivity and crisis response, with firm lines on terrorism and territorial integrity. Smaller neighbours balance India and China; domestic politics there often turns on the India question.
Instruments: Lines of credit, grants, power trade, rail and port links, currency swaps, disaster relief.
Regional forums: BIMSTEC active; SAARC without a summit since 2014.
Water: Treaties with Pakistan (1960) and Bangladesh (1996) are both at inflection points.
Security: Border management, insurgent sanctuaries, refugee flows from Myanmar, maritime presence of extra-regional navies.
""",
        DIM="""
Cooperation | Bhutan: hydropower and rail links; Gelephu project support | Punatsangchhu-II commissioned 2025
Cooperation | Sri Lanka and Maldives: finance, defence cooperation, disaster relief | Prime Minister's visits in April and July 2025
Cooperation | Afghanistan: humanitarian aid and upgraded mission | Taliban Foreign Minister's visit, October 2025
Friction | Pakistan: no dialogue; treaty in abeyance; airspace and trade closed | Since April-May 2025
Friction | Bangladesh: extradition request for Sheikh Hasina; minority safety; trade curbs | After August 2024
Friction | China: border de-escalation incomplete; dams on the Yarlung Tsangpo; export curbs | Mega-dam work began July 2025
Friction | Myanmar: conflict on the border; fencing and movement regime | Military-run elections, 2025-26
India's position | Engage the government of the day; terrorism and talks cannot go together; borders settled bilaterally | MEA statements
""",
        DIMCOLS=IRC,
        VAL="""
Indus Waters Treaty | 1960 | River sharing
Simla Agreement | 1972 | Bilateralism
Ganga Water Treaty | 1996 | Thirty-year term
Political Parameters Agreement with China | 2005 | Boundary settlement principles
Land Boundary Agreement | 2015 | Bangladesh border
BIMSTEC Charter | 2022 | Legal personality from 2024
India-Maldives vision document | 2024 | Economic and maritime security partnership
India-Sri Lanka defence cooperation MoU | 2025 | First such umbrella pact
Bangkok Vision 2030 | 2025 | BIMSTEC road map
""",
        ISS="""
Pakistan: India holds that Pakistan must end support for terrorism before talks; Pakistan denies involvement and has taken the water issue to international forums.
Bangladesh: Reset with a new elected government while concerns on minorities, border killings and river sharing persist on both sides.
China: Trade dependence and the unsettled boundary limit normalisation.
Regime change next door: Rapid shifts in Nepal, Bangladesh and Sri Lanka test India's links across parties.
Water treaties: Climate stress and upstream projects sharpen disputes.
Regional void: No working South Asian forum for crisis management.
""",
        WF="""
Stated policy: Keep projects and people-to-people ties insulated from political change.
Water: Negotiate modernised arrangements that reflect climate data and basin management.
China: Complete de-escalation; early harvest on boundary delimitation; trade diversification.
BIMSTEC: Implement the connectivity master plan and maritime agreement.
Security: Smart border management with humane treatment of civilians.
Capacity: Faster project delivery and a rapid-response disaster and finance window for neighbours.
""",
        Q="\"Political transitions across South Asia have made India's neighbourhood policy a test of adaptability.\" Discuss with recent examples. (15 marks)",
        STEPS="""
Intro: Neighbourhood First; the scale of change since 2024.
Transitions: Bangladesh, Nepal, Sri Lanka, Myanmar; what each changed for India.
Hard cases: Pakistan after 2025; China's managed thaw.
What worked: crisis finance, disaster relief, engagement across parties, Bhutan and Maldives resets.
What is strained: water treaties, trade access, perception.
Way forward: insulated projects, modernised treaties, BIMSTEC.
Conclusion: steadiness and delivery over personalities.
For 10 marks: three transitions, two hard cases, two measures.
""",
        THESIS="India cannot choose its neighbours' governments; its policy works when cooperation is institutional enough to survive their changes.",
        ASK="""
Discuss: India-Bangladesh relations after 2024; wants reset and irritants.
Analyse: India-Pakistan relations after Operation Sindoor; wants doctrine and treaty status.
Examine: normalisation with China; wants steps taken and limits.
Evaluate: future of water-sharing treaties in South Asia; wants Indus and Ganga.
Comment: BIMSTEC's revival; wants summit outcomes and gaps.
""",
        PRE=["pre-sci-ir-relations-with-neighbouring-countries", "pre-sci-ir-political-instability-coups-and-transitions"], ANGLE="Developments of 2024-26; the static assessment is in 'India and neighbours'.",
        CONTESTED="India-Pakistan hostilities of 2025; Indus Waters Treaty; Bangladesh developments.",
        FIGS=f"""
p-bd | Bangladesh | BNP won the election of 12 February 2026; Tarique Rahman Prime Minister from 17 February | 2026-02-17 | {S} | Ministry of External Affairs
p-np | Nepal | Rastriya Swatantra Party won the election of 5 March 2026; Balendra Shah Prime Minister from 27 March | 2026-03-27 | {S} | Ministry of External Affairs
p-mm | Myanmar | Min Aung Hlaing became President on 3 April 2026 after military-run elections | 2026-04-03 | {S} | Ministry of External Affairs
p-iwt | Indus Waters Treaty | In abeyance since 23 April 2025; India did not accept the August 2026 Court of Arbitration award | 2026-08-31 | {S} | Ministry of External Affairs
p-ganga | Ganga Water Treaty | Thirty-year term ended 12 December 2026; no successor arrangement reported | 2026-12-12 | {S} | Ministry of External Affairs
p-pakafg | Pakistan and Afghanistan | Clashes in October 2025; open fighting from late February 2026; truces short-lived | 2026-05-03 | {S} | Ministry of External Affairs
p-china | India-China leader-level contact | President Xi Jinping attended the BRICS summit in New Delhi, September 2026, and met the Prime Minister | 2026-09-13 | {S} | Ministry of External Affairs
"""))

    n.append(N("ir", "recent-strategic-partnerships-major-power-relations", "Recent developments: strategic partnerships & major-power relations",
        "Recent developments: strategic partnerships and major-power relations",
        "A tariff dispute tested the India-US partnership, ties with Russia held, relations with China thawed cautiously and long-pending trade pacts with the UK and the EU were concluded; together they show multi-alignment under pressure.",
        [MEA, "India-US Joint Leaders' Statement (13 February 2025)", "India-UK Comprehensive Economic and Trade Agreement (signed 24 July 2025)", "India-Russia Joint Statement, 23rd Annual Summit (December 2025)"],
        R="""
compact | What did the February 2025 India-US statement launch? | The COMPACT initiative, the TRUST technology track, a target of $500 billion trade by 2030 and talks on a bilateral trade agreement. | dimensions
tariff | What tariffs did the US impose on India in August 2025? | A 25% 'reciprocal' tariff plus a 25% penalty linked to purchases of Russian oil: 50% on many goods. | dimensions
ceta | What does the India-UK CETA provide? | Duty-free access for about 99% of Indian exports by tariff line, phased cuts on whisky and cars, and a social-security contributions convention. | dimensions
eu | What accompanies the India-EU trade deal? | A security and defence partnership and a strategic agenda adopted around the January 2026 summit. | dimensions
japan | What did the August 2025 India-Japan summit set? | A joint vision for the next decade, a security cooperation declaration and a ten-trillion-yen private investment target. | dimensions
defence | What frames India-US defence ties now? | A ten-year framework for the Major Defence Partnership signed in October 2025, successor to the 2015 framework. | dimensions
""",
        CORE="""
¶ A 'strategic partnership' is a long-term, multi-sector relationship without a mutual-defence obligation. India has more than thirty, at graded levels: 'comprehensive', 'special', 'global'.
Method: Multi-alignment; decisions by national interest; no alliances.
Economic turn: Trade agreements as strategic tools after leaving RCEP in 2019: UAE and Australia (2022), EFTA (2024), UK (2025), EU (2026).
Defence turn: Co-production and diversification away from single-supplier dependence.
Energy: Russian crude became the largest source after 2022, drawing Western pressure.
""",
        DIM="""
Cooperation | United States: defence framework, technology, energy purchases | February and October 2025 documents
Cooperation | Russia: annual summit resumed in India; trade and mobility programme | December 2025
Cooperation | Europe: trade pacts with the UK and EU; defence industrial ties with France and Germany | 2025-26
Cooperation | Japan and Australia: investment, critical minerals, defence exercises | 2025 summits
Friction | United States: tariffs, visa fees, remarks on mediation with Pakistan | From mid-2025
Friction | Russia: sanctions on oil majors; payment and delivery issues | Late 2025
Friction | China: deficit, export restrictions, boundary | Thaw remains partial
India's position | Energy choices are sovereign; trade deals must protect farmers and small producers; disputes with Pakistan are bilateral | Official statements
""",
        DIMCOLS=IRC,
        VAL="""
India-Russia Strategic Partnership | 2000 | Annual summits
India-US 123 Agreement | 2008 | Turning point
India-Japan Special Strategic and Global Partnership | 2014 | Investment and Indo-Pacific
India-France Horizon 2047 | 2023 | Defence and space roadmap
India-EFTA TEPA | 2024 | In force 1 October 2025
India-US COMPACT | 2025 | Reset of the agenda
India-UK Vision 2035 | 2025 | Adopted with CETA
India-Philippines Strategic Partnership | 2025 | Indo-Pacific defence ties
India-Canada reset | 2025 | High Commissioners restored
""",
        ISS="""
Tariff episode: Washington linked duties to trade imbalances and Russian oil; India called them unjustified and pointed to others' larger purchases. An interim deal followed; durability is uncertain.
Russia balance: Cheap energy and legacy arms against sanctions exposure.
China: Economic interdependence without strategic trust.
Trade-pact trade-offs: Market access gains against competition for domestic agriculture, dairy and small firms, and carbon-border costs.
Quad momentum: Summit timing slipped amid bilateral strains.
Credibility: Partners on each side question how far India will align in a crisis.
""",
        WF="""
Stated policy: Diversify partners; conclude a balanced trade agreement with the United States.
Economy: Use new trade pacts to plug into supply chains; raise competitiveness at home.
Energy: Wider sourcing to reduce sanction risk.
Defence: Joint development with the US, France, Japan and Russia while indigenising.
China: Step-by-step normalisation tied to border peace.
Institutional depth: 2+2 dialogues and technology councils to steady ties through political swings.
""",
        Q="\"The events of 2025-26 show that strategic partnerships do not shield a country from economic coercion.\" Discuss in the context of India's relations with the major powers. (15 marks)",
        STEPS="""
Intro: meaning of strategic partnership; multi-alignment.
The US case: convergence in defence and technology; tariff shock; interim framework.
Hedging responses: trade pacts with the UK, EU and others; Russia summit; cautious China thaw.
Assessment: partnerships gave options but not immunity; costs to exporters.
Lessons: diversification, domestic competitiveness, institutional ties.
Way forward: balanced US deal, supply-chain integration, energy diversification.
Conclusion: autonomy rests on economic resilience.
For 10 marks: US case, two hedges, two lessons.
""",
        THESIS="Partnerships widen India's choices; they do not remove the need for a competitive economy and diversified trade, which are what blunt coercion.",
        ASK="""
Discuss: India-US ties after the tariff dispute; wants convergence and friction.
Evaluate: India-EU free trade agreement; wants gains and sensitivities.
Analyse: India-Russia relations under sanctions pressure; wants energy, defence, summit.
Critically examine: trade agreements as strategic tools; wants recent pacts and trade-offs.
Comment: cautious normalisation with China; wants steps and limits.
""",
        PRE="pre-sci-ir-india-and-major-powers", ANGLE="Developments of 2025-26; static assessment is in 'Major powers'.",
        CONTESTED="India-US tariff dispute; purchases of Russian oil; China normalisation.",
        FIGS=f"""
p-us | India-US trade arrangement | Interim framework announced February 2026, US tariff cut to 18%; later changes after a US court ruling to be checked | 2026-02-20 | {S} | Ministry of Commerce and Industry
p-ru | India-Russia 23rd annual summit | New Delhi, 4-5 December 2025; trade target of USD 100 billion by 2030 | 2025-12-05 | {S} | Ministry of External Affairs
p-eu | India-EU Free Trade Agreement | Negotiations concluded 27 January 2026; signature and entry into force to be confirmed | 2026-12-01 | {S} | Ministry of Commerce and Industry
p-uk | India-UK CETA | Signed 24 July 2025; in force from July 2026 | 2026-07-15 | {S} | Ministry of Commerce and Industry
p-quad | Quad Leaders' Summit | Reported held at Manila in November 2026; India had been due to host in 2025; venue and date to be checked | 2026-11-17 | {S} | Ministry of External Affairs
p-h1b | US H-1B visa | September 2025 proclamation set a USD 100,000 payment for new petitions; Indians hold about 70% of these visas | 2025-09-21 | {S} | Ministry of External Affairs
p-partners | Largest trading partners, 2024-25 | United States about USD 132 billion; China about USD 128 billion | 2025-04-15 | {S} | Ministry of Commerce and Industry
"""))
    return n
