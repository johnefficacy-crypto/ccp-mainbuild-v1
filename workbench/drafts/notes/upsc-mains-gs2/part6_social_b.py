"""UPSC Mains GS2 notes, part 6: social justice, second half (9 notes)."""
from part0_helpers import *

SCH = ["Scheme", "What it provides", "Fact to quote"]


def build():
    n = []

    n.append(N("sj", "flagship-schemes-social-security", "Flagship schemes: social security",
        "Social security: pensions, insurance and the unorganised worker",
        "India's social security is strong for the organised tenth of the workforce and thin for the rest; contributory pensions, low-premium insurance, social assistance and the Code on Social Security, 2020 try to extend the floor.",
        [CONST + ": Articles 38, 39(e), 41, 42, 43 and 47", "Code on Social Security, 2020", "National Social Assistance Programme guidelines (Ministry of Rural Development)", "Report on Conditions of Work and Promotion of Livelihoods in the Unorganised Sector (National Commission for Enterprises in the Unorganised Sector, 2007)"],
        R="""
art41 | Which Directive Principle grounds social security? | Article 41: public assistance in unemployment, old age, sickness and disablement, within the State's economic capacity. | core
code | What does the Code on Social Security, 2020 do? | Merges nine laws (EPF, ESI, maternity benefit, gratuity and others); defines gig and platform workers; provides for schemes and a social security fund for unorganised workers. | core
apy | What does Atal Pension Yojana offer? | A guaranteed pension of ₹1,000 to ₹5,000 a month from age 60 for subscribers who join between 18 and 40; launched 2015. | dimensions
insurance | What are PMJJBY and PMSBY? | Life cover of ₹2 lakh for ₹436 a year, and accident cover of ₹2 lakh for ₹20 a year, auto-debited from bank accounts; launched 2015. | dimensions
nsap | What does the National Social Assistance Programme (1995) include? | Old-age, widow and disability pensions, a family benefit on the breadwinner's death and Annapurna; non-contributory, for below-poverty-line households. | dimensions
eshram | What is e-Shram? | A national database of unorganised workers launched in August 2021, giving each a universal account number. | dimensions
ups | What is the Unified Pension Scheme? | From 1 April 2025, Central employees under NPS may opt for an assured pension of 50% of average basic pay after 25 years' service, with a ₹10,000 minimum. | value-adds
""",
        CORE="""
¶ Social security protects against **life-cycle risks**: old age, sickness, maternity, injury, unemployment, death of the earner. The ILO groups it as **social insurance** (contributory) and **social assistance** (tax-funded).
Organised sector: Provident fund and pension (EPFO), health and cash benefits (ESIC), gratuity, maternity benefit of 26 weeks.
Unorganised sector: About nine in ten workers; covered through voluntary pensions, insurance, welfare boards and assistance.
Legal frame: Labour is in the Concurrent List; the 2020 Code replaced the Unorganised Workers' Social Security Act, 2008.
Delivery base: Jan Dhan accounts, Aadhaar, direct benefit transfer.
""",
        DIM="""
Atal Pension Yojana | Co-contributory guaranteed pension for informal workers | Administered by PFRDA
PM Shram Yogi Maandhan | ₹3,000 monthly pension at 60 for unorganised workers earning up to ₹15,000 | Launched 2019; matching Central contribution
PMJJBY and PMSBY | Low-cost life and accident insurance | Jan Suraksha schemes of 2015
NSAP | Pensions for elderly, widows, persons with disabilities among the poor | Central share ₹200 to ₹500 a month; States add
PM Matru Vandana Yojana | Maternity cash benefit | ₹5,000 for the first child
e-Shram and welfare boards | Registration and portability of benefits | Building and construction workers' cess funds
EPFO and ESIC | Mandatory contributory cover in establishments above size thresholds | Code allows extension to smaller units and gig workers
""",
        DIMCOLS=SCH,
        VAL="""
Employees' State Insurance Act | 1948 | First social insurance law
Employees' Provident Funds Act | 1952 | Retirement savings in the organised sector
National Social Assistance Programme | 1995 | Tax-funded floor
National Pension System | 2004 | Defined-contribution pensions
NCEUS (Arjun Sengupta) | 2007 | Scale of informality; proposed a national minimum social security
Unorganised Workers' Social Security Act | 2008 | First law for informal workers
Code on Social Security | 2020 | Consolidation; gig workers
Rajasthan Platform Based Gig Workers Act | 2023 | First State law with a welfare board and fee
ILO Social Protection Floors Recommendation (No. 202) | 2012 | Benchmark for a basic floor
""",
        ISS="""
Coverage gap: Most informal workers have no pension or sickness cover; voluntary schemes see low persistence.
Adequacy: Central old-age pension of ₹200 a month is unchanged since 2007.
Fragmentation: Many schemes across ministries and States; no single window.
Portability: Migrants lose benefits when they cross State lines.
Gig workers: Classified as partners, not employees; no assured minimum.
Fiscal space: Universal cover needs sustained funding from Union and States.
Awareness and claims: Low claim ratios in insurance because families do not know of cover.
Ageing: The elderly population is rising fast while family support weakens.
""",
        WF="""
Done: Labour codes brought into force; e-Shram linked to schemes; Unified Pension Scheme; health cover for the elderly and for platform workers announced.
NCEUS: A statutory national minimum package of life, health and old-age cover.
Code, Sections 109 to 114: Frame schemes for unorganised, gig and platform workers funded partly by aggregators.
ILO: Build a rights-based social protection floor.
Proposal: Raise and index the Central pension under NSAP.
Proposal: One registry and one account so that benefits follow the worker.
""",
        Q="\"Social security in India remains a privilege of the organised workforce.\" Examine, and assess recent efforts to universalise it. (15 marks)",
        STEPS="""
Intro: Article 41; share of unorganised workers.
Dual structure: EPF and ESI against voluntary and assistance schemes.
Recent efforts: Jan Suraksha schemes, APY, PM-SYM, e-Shram, Code on Social Security, State gig-worker laws.
Assessment: enrolment against persistence and adequacy; NSAP amounts; fragmentation.
What universalisation needs: floor, portability, financing, single registry.
Conclusion: from schemes to a system.
For 10 marks: three efforts, three limits.
""",
        THESIS="India has built the pipes for universal social security (accounts, identity, registry); what is missing is an adequate, portable minimum that every worker gets by right.",
        ASK="""
Examine: social security for unorganised workers; wants schemes, coverage, gaps.
Discuss: Code on Social Security, 2020; wants what it consolidates and adds.
Critically analyse: adequacy of old-age pensions; wants NSAP amounts and ageing.
Evaluate: protection for gig and platform workers; wants Code provisions and State laws.
Comment: contributory versus tax-funded social security; wants trade-offs.
""",
        FIGS="""
p-codes | Commencement of the four labour codes, including the Code on Social Security, 2020 | Brought into force in November 2025 | 2025-11-21 | 2027-06-01 | Ministry of Labour and Employment
eshram | Workers registered on e-Shram | More than 30 crore | 2024-12-31 | 2027-04-30 | Ministry of Labour and Employment
"""))

    n.append(N("sj", "flagship-schemes-start-up-skill-development", "Flagship schemes: start-up & skill development",
        "Start-ups and skill development: the schemes and the employability gap",
        "Skill India and Startup India aim to turn a young population into a demographic dividend by raising employability and enterprise; results are large in enrolment and recognition, weaker in placement, quality and regional spread.",
        ["National Policy for Skill Development and Entrepreneurship, 2015 (Ministry of Skill Development and Entrepreneurship)", "Startup India Action Plan (Department for Promotion of Industry and Internal Trade, January 2016)", "Report of the Committee for Rationalisation and Optimisation of the Functioning of the Sector Skill Councils (Sharada Prasad Committee, 2016)", "Periodic Labour Force Survey annual reports (Ministry of Statistics and Programme Implementation)"],
        R="""
startup | When was Startup India launched and who recognises start-ups? | 16 January 2016, now National Startup Day; recognition by DPIIT. | core
benefits | What do recognised start-ups get? | Self-certification under labour and environment laws, tax holiday for three years out of ten (Section 80-IAC), Fund of Funds, credit guarantee, faster patents and exit. | dimensions
skill | When was Skill India launched? | 15 July 2015, with the National Skill Development Mission and the 2015 national policy. | core
pmkvy | What is PMKVY? | Pradhan Mantri Kaushal Vikas Yojana (2015): free short-term training and recognition of prior learning; version 4.0 runs from 2023. | dimensions
mudra | What are MUDRA loan categories? | Shishu (up to ₹50,000), Kishore (up to ₹5 lakh), Tarun (up to ₹10 lakh), Tarun Plus (up to ₹20 lakh, added 2024). | dimensions
vishwakarma | What is PM Vishwakarma? | A 2023 scheme for artisans in 18 traditional trades: recognition, training with stipend, toolkit grant, and collateral-free loans at 5% interest. | dimensions
nsqf | What is the NSQF? | National Skills Qualification Framework (2013): levels that align vocational qualifications with general education and allow credit transfer. | core
""",
        CORE="""
¶ Two linked goals: make young people **employable** and make it easier to **create enterprises**. Skill development is delivered through ITIs, short courses and apprenticeships; entrepreneurship through recognition, finance and incubation.
Institutions for skills: Ministry of Skill Development (2014), National Skill Development Corporation (2008, a PPP), Sector Skill Councils, National Council for Vocational Education and Training (2018).
Institutions for start-ups: DPIIT, SIDBI (Fund of Funds), Atal Innovation Mission (2016).
Demographic context: Median age about 28; the working-age bulge lasts into the 2040s.
Link to justice: Schemes for women, SC, ST and rural youth (Stand-Up India, DDU-GKY).
""",
        DIM="""
PMKVY | Short-term training and certification | Since 2015; placement-linked in early phases
Apprenticeship (NAPS) | Stipend support to firms taking apprentices | 2016; Apprentices Act amended 2014
DDU-GKY | Placement-linked skilling of rural poor youth | Part of the rural livelihoods mission
PM Vishwakarma | Support to traditional artisans | Launched 17 September 2023
Startup India | Recognition, tax and compliance relief, funding | Fund of Funds corpus ₹10,000 crore
MUDRA and Stand-Up India | Collateral-free micro loans; loans to SC, ST and women entrepreneurs | 2015; 2016
PM Internship Scheme | Internships in large companies with a monthly allowance | Announced in the 2024 Budget
""",
        DIMCOLS=SCH,
        VAL="""
National Skill Development Corporation | 2008 | PPP funding body
National Skills Qualification Framework | 2013 | Common levels
National Policy for Skill Development and Entrepreneurship | 2015 | Target-driven mission
Sharada Prasad Committee | 2016 | Too many Sector Skill Councils; conflict of interest; weak outcomes
Atal Innovation Mission | 2016 | Tinkering labs and incubators
Startup India Seed Fund | 2021 | Early-stage capital through incubators
NEP | 2020 | Vocational exposure for at least half of learners by 2025
Abolition of 'angel tax' | 2024 | Removed Section 56(2)(viib) levy on share premium
PLFS | annual | Source for youth unemployment and training data
""",
        ISS="""
Low formal training: Only a small fraction of the workforce has formal vocational training, far below East Asian levels.
Placement: Certification has outrun jobs; many trainees are not placed or leave within months.
Quality and relevance: Short courses, weak trainers, little industry role in design.
Stigma: Vocational routes seen as second-best; limited mobility into degrees.
Start-up concentration: Most funding and recognised firms cluster in a few metros and sectors; women-led firms are few.
Funding cycles: Dependence on foreign venture capital; lay-offs in downturns.
MUDRA: Small ticket sizes create self-employment more than growing firms; repayment stress in some segments.
""",
        WF="""
Done: Skill India Digital platform; credit framework linking skills with degrees; upgraded ITIs; start-up rankings of States; credit guarantee for start-ups.
Sharada Prasad Committee: Fewer councils; a national vocational system led by industry; funding tied to outcomes.
NEP 2020: Vocational education from Class 6 with internships.
Apprenticeship: Scale up as the main route, as in Germany's dual system.
Start-ups: Domestic capital pools; deep-technology funds; support beyond metros.
Data: Track placement and wages, not enrolment.
""",
        Q="\"India's demographic dividend depends on skilling, but skill programmes have delivered certificates more than jobs.\" Critically examine. (15 marks)",
        STEPS="""
Intro: young population; Skill India 2015.
Architecture: PMKVY, ITIs, apprenticeships, NSQF, councils.
Achievements: scale of training, recognition of prior learning, common framework.
Shortfalls: placement, quality, industry linkage, formal training share (Sharada Prasad findings).
Link with enterprise: Startup India, MUDRA, PM Vishwakarma as demand-side complements.
Way forward: apprenticeship-led model, outcome funding, school-level vocational education.
Conclusion: employability is measured in wages and work.
For 10 marks: two achievements, three shortfalls, two measures.
""",
        THESIS="The skilling system has built scale and standards; converting them into employment needs industry-led apprenticeships and funding tied to placement.",
        ASK="""
Critically examine: Skill India's performance; wants architecture, outcomes, reform.
Evaluate: Startup India; wants benefits, results, concentration.
Discuss: role of apprenticeships in employability; wants NAPS and comparative practice.
Analyse: MUDRA and Stand-Up India as inclusion tools; wants reach among women, SC, ST.
Comment: demographic dividend or liability; wants conditions for realising it.
""",
        FIGS="""
startups | Start-ups recognised by DPIIT | More than 1.5 lakh | 2025-01-16 | 2027-03-31 | Department for Promotion of Industry and Internal Trade
"""))

    n.append(N("sj", "flagship-schemes-women-and-child-welfare", "Flagship schemes: women-and-child welfare",
        "Women and child welfare: Mission Shakti, Poshan 2.0 and Mission Vatsalya",
        "Women and child schemes are now grouped into three missions for safety and empowerment, nutrition, and child protection; laws are strong on paper, while workforce participation, anaemia and violence show the distance still to cover.",
        [CONST + ": Articles 15(3), 21A, 24, 39(e) and (f), 42, 45, 47, 243D", "Ministry of Women and Child Development: Mission Shakti, Saksham Anganwadi and Poshan 2.0, and Mission Vatsalya guidelines (2021-22)", "National Family Health Survey-5 (2019-21)", "Report of the Committee on Amendments to Criminal Law (Justice J. S. Verma Committee, 2013)"],
        R="""
missions | What are the three umbrella missions? | Mission Shakti (safety and empowerment), Saksham Anganwadi and Poshan 2.0 (nutrition and early care), Mission Vatsalya (child protection). | core
shakti | What are Mission Shakti's two parts? | Sambal (safety: One Stop Centres, helpline 181, Beti Bachao Beti Padhao, Nari Adalat) and Samarthya (empowerment: PMMVY, hostels, creches, shelter homes). | dimensions
icds | What are the six ICDS services? | Supplementary nutrition, pre-school education, nutrition and health education, immunisation, health check-up, referral; begun 2 October 1975. | dimensions
pmmvy | What does PMMVY pay? | ₹5,000 for the first child and ₹6,000 for a second child if a girl, under Section 4 of the National Food Security Act. | dimensions
bbbp | What is Beti Bachao Beti Padhao? | A 2015 campaign against sex-selective elimination and for girls' education, launched at Panipat, Haryana. | dimensions
nfhs | Quote three NFHS-5 gender indicators. | Sex ratio at birth 929; women aged 15 to 49 with anaemia 57.0%; women aged 20 to 24 married before 18, 23.3%. | value-adds
amend106 | What does the 106th Amendment (2023) promise? | One-third of seats for women in the Lok Sabha and State Assemblies after a delimitation. | value-adds
""",
        CORE="""
¶ Article 15(3) permits special provision for women and children. Policy has moved from **welfare** to **empowerment** to 'women-led development', and for children from needs to **rights** (UN Convention on the Rights of the Child, ratified 1992).
Laws for women: Domestic Violence Act 2005; Sexual Harassment at Workplace Act 2013; Maternity Benefit (Amendment) Act 2017; Dowry Prohibition Act 1961.
Laws for children: Juvenile Justice Act 2015; POCSO Act 2012; Prohibition of Child Marriage Act 2006; RTE Act 2009.
Front line: About 14 lakh anganwadi centres.
Budgeting: Gender budget statement since 2005-06.
""",
        DIM="""
Poshan 2.0 | Supplementary nutrition, early childhood care, Poshan Tracker | Merged ICDS and POSHAN Abhiyaan in 2021
PM Matru Vandana Yojana | Maternity cash transfer | Since 2017
One Stop Centres and helplines | Integrated support for women facing violence | Funded from the Nirbhaya Fund (2013)
Beti Bachao Beti Padhao | Sex ratio at birth and girls' schooling | Multi-ministry campaign
Ujjwala and Sukanya Samriddhi | Clean cooking fuel; savings for the girl child | 2016; 2015
Mission Vatsalya | Child-care institutions, sponsorship, foster care, child helpline | Implements the JJ Act
SHG-based livelihoods | Credit and enterprise through women's collectives | 'Lakhpati Didi' target
""",
        DIMCOLS=SCH,
        VAL="""
Towards Equality report | 1974 | First national status-of-women report
Vishaka v. State of Rajasthan | 1997 | Workplace harassment guidelines; law in 2013
National Policy for Empowerment of Women | 2001 | Policy frame; draft revision 2016
Justice Verma Committee | 2013 | Basis of the Criminal Law (Amendment) Act, 2013
Shayara Bano v. Union of India | 2017 | Instant triple talaq invalid
Independent Thought v. Union of India | 2017 | Marital exception read down for wives under 18
Joseph Shine v. Union of India | 2018 | Adultery law struck down; autonomy
NFHS-5 | 2019-21 | Outcome data
PLFS | 2023-24 | Female labour force participation 41.7% (age 15 and above)
""",
        ISS="""
Nutrition: Anaemia and child stunting remain high despite decades of ICDS.
Violence: About three in ten ever-married women report spousal violence (NFHS-5); low reporting and conviction.
Work: Participation has risen but mostly as unpaid helpers and self-employed; unpaid care burden.
Front-line workers: Anganwadi workers and helpers are honorary workers with low pay.
Fund use: Nirbhaya Fund and Beti Bachao spending skewed to publicity in early years, as a parliamentary committee noted.
Child protection: Child marriage, trafficking and online abuse; overburdened Child Welfare Committees.
Son preference: Sex ratio at birth improved but uneven across States.
Marital rape: The exception for adult wives remains; the question is before the Supreme Court.
""",
        WF="""
Done: Three-mission structure; Poshan Tracker; maternity leave of 26 weeks; women's reservation amendment; new criminal laws with a chapter on offences against women and children.
Verma Committee: Police reform, gender-sensitive trials, review of the marital exception.
NITI Aayog: Care economy investment; creches at worksites to raise participation.
Parliamentary committee: Spend scheme funds on services, not advertising.
Proposal: Regular pay and social security for anganwadi workers.
Local: Mahila Sabhas and gender budgeting in panchayats.
""",
        Q="\"Schemes for women have multiplied, but empowerment requires changes in work, safety and voice.\" Discuss with reference to recent initiatives. (15 marks)",
        STEPS="""
Intro: Article 15(3); shift to women-led development.
Schemes: Mission Shakti, Poshan 2.0, PMMVY, Ujjwala, SHGs.
Work: PLFS trend, nature of jobs, care burden; creches and maternity law.
Safety: laws of 2005, 2012, 2013; One Stop Centres; conviction gap.
Voice: panchayat quotas, 106th Amendment.
Gaps and reforms: front-line workers, fund use, norms change.
Conclusion: agency, not only assistance.
For 10 marks: one initiative and one gap under each of work, safety, voice.
""",
        THESIS="Transfers and services have improved women's survival and schooling; equal standing now depends on paid work, freedom from violence and a share in decisions.",
        ASK="""
Discuss: Mission Shakti; wants its two components and gaps.
Critically examine: ICDS and Poshan 2.0; wants design, outcomes, workforce.
Analyse: low but rising female labour force participation; wants data and causes.
Evaluate: laws on violence against women; wants enforcement record.
Comment: child protection architecture; wants JJ Act, POCSO, Mission Vatsalya.
""",
        CONTESTED="Marital rape exception; personal-law reform.",
        FIGS="""
flfpr | Female labour force participation rate, age 15 and above (PLFS 2023-24, usual status) | 41.7%, up from 23.3% in 2017-18 | 2024-09-23 | 2027-03-31 | Ministry of Statistics and Programme Implementation
"""))

    n.append(N("sj", "health-education-and-human-resource-services", "Health, education and human-resource services",
        "Social sector management: health, education and human resources",
        "Human capital is India's main development asset and its weakest link: public spending is low, regulation is uneven and outcomes vary by State. Managing the social sector means fixing finance, people, regulation and accountability together.",
        ["Economic Survey 2023-24, chapter on social sector", "National Education Policy, 2020; National Health Policy, 2017", "Human Development Report (United Nations Development Programme)", "NITI Aayog: State Health Index and School Education Quality Index"],
        R="""
syllabus | What does the syllabus line say? | 'Issues relating to development and management of Social Sector/Services relating to Health, Education, Human Resources.' | core
hc | What is human capital? | The stock of knowledge, skills and health that makes people productive; Schultz and Becker treated spending on it as investment. | core
targets | What are the two spending norms? | Education: 6% of GDP (Kothari Commission; NEP 2020). Health: 2.5% of GDP (National Health Policy 2017). | dimensions
hci | What does the World Bank's Human Capital Index measure? | The productivity of a child born today relative to full health and complete education; India scored 0.49 in 2020. | value-adds
dividend | When is India's demographic dividend window? | Roughly 2005 to 2055, when the working-age share is high; it differs across States. | dimensions
regulators | Who regulates medical and technical education? | National Medical Commission (2019 Act); UGC and AICTE, which the NEP would fold into one higher-education regulator. | dimensions
sen | What is the capability approach? | Amartya Sen: development is the expansion of people's real freedoms to be healthy, educated and to participate. | core
""",
        CORE="""
¶ 'Development and management' has four parts: **financing** (how much, who pays), **provision** (public, private, mixed), **regulation** (standards, fees, quality) and **human resources** (teachers, doctors, front-line workers).
Constitutional split: Health is a State subject; education and labour are Concurrent.
Mixed provision: Private providers dominate outpatient care and are growing in schooling and higher education.
Human resources: Covers both the workers who deliver services and the population's skills and employability.
Measurement: Human Development Index; NFHS; UDISE+; AISHE; PLFS.
""",
        DIM="""
Financing | Public spending below policy norms; households fill the gap | Health and education targets unmet
Equity | Outcomes differ by State, caste, gender, rural-urban | NITI State indices
Quality | Access improved faster than learning or quality of care | Learning surveys; hospital accreditation gaps
Regulation | Old inspector-style regulators; fee and quality disputes with private providers | NMC Act 2019; proposed higher-education commission
Workforce | Shortages and uneven distribution of teachers, doctors, nurses | Vacancies in rural postings
Employability | Degrees without skills; educated unemployment | Youth unemployment highest among graduates
Demography | Young north, ageing south | Different service needs by State
""",
        VAL="""
Theodore Schultz | 1961 | 'Investment in Human Capital'
Mahbub ul Haq and Amartya Sen | 1990 | Human Development Index
Kothari Commission | 1964-66 | 6% norm
National Health Policy | 2017 | 2.5% norm
World Bank Human Capital Index | 2020 | India 0.49
NEP | 2020 | Structural reform of education and regulation
Fifteenth Finance Commission | 2020 | Sector grants for health; performance grants for education
National Commission for Allied and Healthcare Professions Act | 2021 | Standards for allied health workers
Mission Karmayogi | 2020 | Human-resource reform inside government
""",
        ISS="""
Under-investment: Spending targets set decades ago are still unmet.
Centralised design: Uniform schemes for States at very different stages.
Weak accountability: Teacher and doctor absence; inputs monitored, outcomes not.
Commercialisation: High fees in private medical and professional education; debate between access through private expansion and equity.
Migration: Doctors, nurses and graduates move abroad or to cities.
Data gaps: Delayed census; irregular outcome surveys.
Silos: Health, nutrition, education and skilling planned separately though they act on the same child.
""",
        WF="""
Done: Increase in medical seats; NEP implementation; digital platforms (DIKSHA, ABDM); outcome indices for States.
NHP and NEP: Reach the spending norms with a medium-term path shared by Union and States.
NITI Aayog: Outcome-based transfers; competitive ranking with support for laggards.
Regulation: Light but tight: disclosure, accreditation and graded autonomy.
Workforce: Rural service incentives; teacher and health cadres with career paths.
Convergence: Plan around the life cycle, from early childhood to skills.
""",
        Q="\"India's demographic dividend will be realised only if the management of health and education improves.\" Analyse. (15 marks)",
        STEPS="""
Intro: human capital; demographic window.
State of play: HDI and Human Capital Index position; spending against norms.
Management problems: finance, workforce, regulation, accountability, each with one fact.
Why it matters for the dividend: employability, female participation, productivity.
Reforms: spending path, outcome focus, regulatory change, convergence, State-specific strategy.
Conclusion: a dividend is earned, not inherited.
For 10 marks: three problems, three reforms.
""",
        THESIS="Numbers alone do not yield a dividend; health, learning and skills do, and they depend on how well the social sector is financed, staffed and held to outcomes.",
        ASK="""
Analyse: issues in management of the social sector; wants the four-part frame.
Discuss: human capital and the demographic dividend; wants window, risks, measures.
Critically examine: private sector in health and education; wants role, regulation, equity.
Evaluate: public expenditure on health and education; wants norms and actuals.
Comment: regional variation in human development; wants data and policy response.
""",
        ANGLE="Cross-cutting management issues; scheme detail is in the two flagship sheets and system gaps in the 'Health for All' sheet.",
        FIGS="""
p-hdi | India in the Human Development Report 2026 | Rank 127 of 193; HDI 0.700 | 2026-12-01 | 2027-06-01 | United Nations Development Programme
"""))

    n.append(N("sj", "inclusive-growth", "Inclusive growth",
        "Inclusive growth: meaning, record and the social-justice test",
        "Inclusive growth is growth that creates opportunity broadly and shares its gains; India has cut poverty sharply while facing unequal access to quality jobs, health, education and regional opportunity.",
        ["Eleventh Five Year Plan (2007-12): Inclusive Growth, Volume I (Planning Commission)", "Twelfth Five Year Plan (2012-17): Faster, More Inclusive and Sustainable Growth", "Household Consumption Expenditure Survey 2022-23 (Ministry of Statistics and Programme Implementation)", "National Multidimensional Poverty Index: A Progress Review 2023 (NITI Aayog)"],
        R="""
define | How did the Eleventh Plan define inclusive growth? | Growth that reduces poverty, creates employment, gives access to health, education and skills, and equalises opportunity, with good governance. | core
plans | Which Plans made inclusion their theme? | Eleventh (2007-12): 'faster and more inclusive growth'; Twelfth (2012-17): 'faster, more inclusive and sustainable growth'. | core
elements | Name the elements of inclusion. | Poverty reduction, employment, social and financial inclusion, regional balance, gender equity, environmental sustainability, participation. | core
kuznets | What is the Kuznets hypothesis? | Inequality first rises and then falls as an economy develops: an inverted U. | value-adds
jdy | What is PM Jan Dhan Yojana? | The 2014 financial-inclusion mission: basic accounts with RuPay card, insurance and overdraft; the base of direct benefit transfer. | dimensions
sdg | Which SDGs speak to inclusion? | SDG 8 (decent work and growth) and SDG 10 (reduced inequalities); the pledge to 'leave no one behind'. | value-adds
mpi | How far has multidimensional poverty fallen? | From 24.85% in 2015-16 to 14.96% in 2019-21 (NITI Aayog, 2023). | value-adds
""",
        CORE="""
¶ Inclusion has two sides: **participation** in growth (jobs, credit, skills, markets) and **sharing** of its results (services, transfers, security). In GS2 it is a social-justice idea; GS3 treats its economics.
Constitutional root: Articles 38 and 39: minimise inequalities; prevent concentration of wealth.
Approaches: 'Trickle-down' (growth first) versus direct attack on poverty; current policy mixes growth with targeted delivery.
Process and outcome: Equal opportunity matters as well as reduced poverty.
Measures: Poverty ratios, Gini coefficient, employment quality, access indicators, regional gaps.
""",
        DIM="""
Poverty | Sharp decline on consumption and multidimensional measures | NITI MPI; consumption surveys
Inequality | Consumption inequality modest and falling in surveys; income and wealth concentration high in other studies | Different data give different pictures
Employment | Growth has created fewer quality jobs than needed; informality persists | PLFS
Financial inclusion | Near-universal bank accounts; credit and insurance lag | Jan Dhan; UPI
Social groups | SC, ST, minorities and women trail on most indicators | NFHS; PLFS
Regions | Southern and western States far ahead of the central and eastern belt | Aspirational Districts Programme
Gender | Rising participation, large wage and asset gaps | Time Use Survey
""",
        VAL="""
Eleventh Five Year Plan | 2007 | Adopted the term
Rangarajan Committee on Financial Inclusion | 2008 | Definition and road map
Socio-Economic and Caste Census | 2011 | Deprivation-based targeting
Jan Dhan Yojana | 2014 | Financial inclusion at scale
Aspirational Districts Programme | 2018 | Regional inclusion
Household Consumption Expenditure Survey | 2022-23 | Rural-urban consumption gap narrowed to about 71%
NITI Aayog MPI | 2023 | 13.5 crore exited multidimensional poverty in five years
Amartya Sen and Jean Dreze | 2013 | 'An Uncertain Glory': growth without social investment
Economic Survey 2023-24 | 2024 | Jobs, skills and care economy as priorities
""",
        ISS="""
Jobless or low-quality job growth: Self-employment and unpaid family work have risen.
Inequality debate: Some studies report record top-income shares; official consumption data and the Government point to falling inequality. Data sources and methods differ.
Regional divergence: Richer States grow faster; migration is the adjustment.
Human capital: Poor learning and health limit who can use opportunities.
Informality: Little social security or bargaining power.
Digital divide: Technology-led delivery can exclude those without access.
Fiscal trade-off: Transfers versus investment in public goods.
Urban poor and migrants: Fall between rural schemes and city services.
""",
        WF="""
Done: JAM and direct transfers; housing, water, sanitation and energy access; food security; health insurance; credit for micro-enterprise.
Twelfth Plan: Inclusion needs sustainable growth plus better delivery.
Economic Survey: Labour-intensive manufacturing, skilling, women's participation.
Finance Commissions: Equalising transfers to poorer States.
Proposal: Universal basic services (health, education, social security floor).
Data: Regular income and consumption surveys to settle the inequality question.
""",
        Q="\"Inclusive growth requires not only that the poor benefit from growth but that they participate in it.\" Examine India's record in this light. (15 marks)",
        STEPS="""
Intro: Eleventh Plan definition; two sides of inclusion.
Benefit side: poverty decline, asset and service access, transfers.
Participation side: jobs, skills, credit, women's work, regional spread.
Where India lags: quality employment, human capital, regional and group gaps.
The inequality debate, stated with both data views.
Way forward: jobs strategy, human capital, social security floor, regional equalisation.
Conclusion: from entitlement to opportunity.
For 10 marks: two points per side, three measures.
""",
        THESIS="India has made the poor beneficiaries of growth through transfers and basic assets; making them participants needs productive jobs and stronger human capital.",
        ASK="""
Examine: inclusiveness of India's growth; wants benefit and participation evidence.
Discuss: financial inclusion as a pillar; wants JAM and what remains.
Critically analyse: has inequality risen; wants both data sets and their limits.
Evaluate: regional imbalance and policy response; wants Finance Commission and aspirational districts.
Comment: social justice and economic growth are complementary; wants Articles 38 and 39 and examples.
""",
        CONTESTED="Whether inequality has risen or fallen; trickle-down versus redistribution.",
        ANGLE="Social-justice reading of inclusion; the GS3 run covers the economics."))

    n.append(N("sj", "performance-of-major-welfare-programmes", "Performance of major welfare programmes",
        "Performance of major welfare programmes: an evaluation sheet",
        "India's big welfare programmes have widened access to work, food, housing, sanitation and health cover; evaluations repeatedly find the same weak points: targeting, timeliness, quality and sustained use.",
        ["Comptroller and Auditor General of India: performance audits of MGNREGA, PMUY (Report 14 of 2019) and PM-JAY (Report 11 of 2023)", "Report of the High Level Committee on Restructuring of Food Corporation of India (Shanta Kumar Committee, 2015)", "National Family Health Survey-5 (2019-21)", "NITI Aayog, Development Monitoring and Evaluation Office: sector evaluations of Centrally Sponsored Schemes (2021)"],
        R="""
criteria | By what criteria is a welfare programme judged? | Coverage, targeting accuracy, adequacy of benefit, timeliness, cost-effectiveness, outcomes, sustainability, grievance redress. | core
errors | What are Type I and Type II targeting errors? | Exclusion of the eligible and inclusion of the ineligible. | core
pds | What did the Shanta Kumar Committee (2015) say about the PDS? | Large leakages (about 47% in 2011-12 data); only a small share of farmers benefit from MSP procurement; suggested cash transfers and lower coverage. | value-adds
ujjwala | What did the CAG find on Ujjwala in 2019? | Connections expanded fast but refill rates among beneficiaries were low, pointing to affordability and sustained-use problems. | value-adds
mgnrega | What is MGNREGA's record on inclusion? | Women have done more than half of person-days; SC and ST households are over-represented; average days per household stay near 50, not 100. | dimensions
dmeo | Who evaluates Centrally Sponsored Schemes? | NITI Aayog's DMEO, the CAG, parliamentary standing committees, and third-party studies commissioned by ministries. | core
dbt | What does direct benefit transfer change? | The delivery channel: money goes to Aadhaar-linked accounts, removing intermediaries and duplicates; it does not by itself fix exclusion. | dimensions
""",
        CORE="""
¶ A GS2 answer on performance needs a **frame, evidence and a balanced verdict**. Use outputs (assets, enrolment), outcomes (health, learning, income) and process (leakage, delay) separately.
Sources of evidence: CAG audits, DMEO evaluations, NFHS, PLFS, consumption surveys, parliamentary committee reports, social audits.
Design families: Rights-based laws (work, food, education), mission-mode asset schemes (housing, toilets, taps), insurance (PM-JAY), cash transfers (PM-KISAN).
Common enablers: Political priority, simple entitlement, digital payments, community monitoring.
Common failures: Outdated beneficiary lists, fund delays, weak maintenance, low awareness.
""",
        DIM="""
Rural employment guarantee | Safety net in droughts and the pandemic; women's participation | Delayed wages; days well under the guarantee
PDS under NFSA | Wide coverage, lower leakage after computerisation, portability | Census 2011 base; cereal-only basket
ICDS and school meals | Near-universal reach; improved attendance | Stunting and anaemia fall slowly
Swachh Bharat | Household toilet coverage rose steeply | Usage and waste management lag
PMAY and Jal Jeevan | Crores of houses and tap connections | Quality, functionality, source sustainability
PM-JAY | Cashless hospital care for poor families | Audit flags; outpatient costs uncovered
Ujjwala and PM-KISAN | Clean-fuel access; income support by direct transfer | Refill affordability; tenant farmers left out
""",
        DIMCOLS=["Programme", "What worked", "What evaluations flag"],
        VAL="""
PEO evaluation tradition | 1952 | Programme Evaluation Organisation; replaced by DMEO in 2015
Shanta Kumar Committee | 2015 | PDS and FCI
CAG Report 14 of 2019 | 2019 | Ujjwala refills and safety
NARSS | 2019-20 | National Annual Rural Sanitation Survey on toilet use
DMEO sector evaluations | 2021 | Review of Centrally Sponsored Schemes before the Fifteenth Finance Commission cycle
CAG Report 11 of 2023 | 2023 | PM-JAY database and claims
NFHS-5 | 2019-21 | Outcome check on nutrition, sanitation, clean fuel
Economic Survey 2020-21 | 2021 | 'Bare necessities index': access improved across States
Parliamentary Standing Committee on Rural Development | annual | Wage delays and budget adequacy
""",
        ISS="""
Targeting data: Lists based on 2011 surveys miss new households and migrants.
Output bias: Counting toilets, houses and cards hides whether they are used and working.
Payment and supply delays: Wages, scholarships and nutrition supplies arrive late.
Technology exclusions: Authentication and app-based attendance failures.
Capacity: Too few front-line staff for too many schemes.
Federal friction: Fund releases withheld over branding or compliance disputes.
Evaluation gaps: Few rigorous, public, independent impact studies; findings rarely change design.
""",
        WF="""
Done: DBT and Single Nodal Agency accounts; saturation drives (Viksit Bharat Sankalp Yatra); real-time dashboards; social audit units.
CAG: Clean databases; verify before payment; publish action taken.
DMEO: Third-party evaluation as a condition for continuing a scheme.
Shanta Kumar Committee: Choice between grain and cash; decentralised procurement.
Proposal: Dynamic social registry updated from administrative data.
Community: Social audit and grievance redress with statutory timelines across schemes.
""",
        Q="Critically evaluate the performance of India's major welfare programmes, identifying the common factors behind their successes and failures. (15 marks)",
        STEPS="""
Intro: scale of welfare architecture; criteria of evaluation.
Successes: access gains in food, work, sanitation, housing, health cover, with evidence.
Shortfalls: outcomes (nutrition, learning), sustained use, exclusions, delays.
Common success factors: legal entitlement, simple design, DBT, political priority, community oversight.
Common failure factors: stale data, capacity, output focus, weak evaluation.
Reform: registry, outcome budgeting, independent evaluation, front-line investment.
Conclusion: next gains lie in quality and outcomes.
For 10 marks: three programmes, two factors each way.
""",
        THESIS="Welfare programmes have largely solved first-order access; their performance now turns on accurate beneficiary data, timely delivery and measuring results instead of assets.",
        ASK="""
Critically evaluate: any one flagship programme; wants criteria, evidence, verdict.
Discuss: role of evaluation in welfare policy; wants CAG, DMEO, social audit.
Analyse: targeting errors in welfare schemes; wants causes and the registry idea.
Examine: DBT's impact on welfare delivery; wants savings claims and exclusion evidence.
Comment: universal versus targeted programmes; wants cost, leakage, exclusion trade-offs.
""",
        ANGLE="Cross-programme evaluation; individual scheme features are in the flagship sheets."))

    n.append(N("sj", "poverty-and-hunger", "Poverty and hunger",
        "Poverty and hunger: concepts, measurement and causes",
        "Poverty in India is now measured mainly as multidimensional deprivation, which has fallen fast, while hunger persists as undernutrition and anaemia; measurement choices drive much of the public debate.",
        ["Report of the Expert Group to Review the Methodology for Estimation of Poverty (Tendulkar Committee, 2009); Report of the Expert Group on Measurement of Poverty (Rangarajan Committee, 2014)", "National Multidimensional Poverty Index: A Progress Review 2023 (NITI Aayog)", "National Family Health Survey-5 (2019-21)", "National Food Security Act, 2013"],
        R="""
tendulkar | What did the Tendulkar Committee (2009) change? | Moved from calorie norms to a broader consumption basket including health and education; poverty at 21.9% in 2011-12. | value-adds
rangarajan | What was the Rangarajan estimate (2014)? | 29.5% in 2011-12, using lines of ₹32 a day in rural and ₹47 in urban areas. | value-adds
mpi | What does the national MPI measure? | Twelve indicators across health, education and standard of living; a person deprived in a third or more of the weighted indicators is poor. | core
mpi-fall | What is the latest NITI Aayog MPI finding? | 24.85% (2015-16) to 14.96% (2019-21); a 2024 discussion paper estimates 11.28% for 2022-23. | value-adds
sen | What is Sen's entitlement approach? | Famines and hunger arise from failure of people's command over food, not only from lack of food supply ('Poverty and Famines', 1981). | core
forms | What are the forms of undernutrition? | Stunting (low height for age), wasting (low weight for height), underweight, and micronutrient deficiency or 'hidden hunger'. | core
ghi | What are the four Global Hunger Index indicators? | Undernourishment, child stunting, child wasting and child mortality. | dimensions
""",
        CORE="""
¶ **Poverty** is deprivation of basic capabilities; **absolute** poverty uses a fixed line, **relative** poverty a share of the median. **Hunger** ranges from calorie shortfall to chronic undernutrition.
Lines in India: Calorie-based (Alagh, 1979: 2,400 rural and 2,100 urban kilocalories), Lakdawala (1993), Tendulkar (2009), Rangarajan (2014).
Present position: No official consumption poverty line has been adopted since 2011-12; policy uses the MPI and deprivation lists.
Global: SDG 1 (no poverty) and SDG 2 (zero hunger) by 2030; the World Bank's international line.
Rights frame: Article 21 read with Articles 39(a) and 47; National Food Security Act 2013.
""",
        DIM="""
Income and consumption | Extreme poverty at the international line is now in single digits | World Bank estimates from the 2022-23 survey
Multidimensional | Fastest gains in sanitation, cooking fuel, bank accounts, housing | NITI MPI
Regional | Bihar, Jharkhand, Uttar Pradesh, Madhya Pradesh, Meghalaya have the highest headcounts | State MPI tables
Social | Higher among STs, SCs, female-headed and landless households | NFHS-based analysis
Nutrition | Child stunting 35.5%, wasting 19.3%; anaemia among women 57% | NFHS-5
Paradox | Food surplus and large public stocks alongside undernutrition | Diet quality, sanitation, women's status
Urban | Informal work, housing and migration vulnerabilities | Pandemic reverse migration, 2020
""",
        VAL="""
Dadabhai Naoroji | 1901 | 'Poverty and Un-British Rule in India': early poverty line
Dandekar and Rath | 1971 | Calorie-based estimate
Lakdawala Committee | 1993 | State-specific lines
Tendulkar Committee | 2009 | 21.9% in 2011-12
Rangarajan Committee | 2014 | 29.5% in 2011-12
Amartya Sen | 1981 | Entitlement approach
Alkire-Foster method | 2010 | Basis of the global and national MPI
NITI Aayog MPI | 2023 | 14.96%; 13.5 crore exits
PUCL v. Union of India | 2001 | Right to food
""",
        ISS="""
Measurement dispute: Old line, new surveys with changed methods, and competing estimates; comparability is contested.
Global indices: The Government rejects the Global Hunger Index's method (small-sample undernourishment data, child indicators); its authors defend it.
Vulnerability: Many households sit just above any line and fall back with illness or crop loss.
Hidden hunger: Cereal-heavy diets; low protein and micronutrients.
Non-food causes: Poor sanitation, early marriage, maternal anaemia, weak child care.
Jobs: Poverty reduction through transfers without productive employment is fragile.
Climate: Heat and erratic rain threaten incomes and food prices.
""",
        WF="""
Done: NFSA with free grain to 2028; rice fortification; Poshan 2.0; rural employment guarantee; housing, water, sanitation and clean-fuel missions; direct transfers.
Rangarajan Committee: Update the line periodically; delink entitlements from the line.
NITI Aayog: Monitor MPI at district level to target lagging areas.
Nutrition: Diversify the food basket with pulses, millets, eggs; focus on the first 1,000 days.
Data: Adopt an official poverty line from the new consumption surveys.
Livelihoods: Labour-intensive growth and social security floor.
""",
        Q="\"Poverty has declined in India, yet hunger and malnutrition remain stubborn.\" Explain the paradox and suggest remedies. (15 marks)",
        STEPS="""
Intro: MPI decline; NFHS-5 nutrition figures.
Why poverty fell: growth, transfers, basic assets and services.
Why undernutrition persists: diet quality, sanitation and disease, maternal health and women's status, care practices, inter-generational effect.
Policy mismatch: calorie security through cereals; fragmented nutrition governance.
Measurement note: indices differ; use official survey data.
Remedies: diversified PDS, first 1,000 days, sanitation, women's education, convergence.
Conclusion: nutrition needs more than income.
For 10 marks: three causes, three remedies.
""",
        THESIS="Income poverty responds to growth and transfers; nutrition depends on diet, disease environment and women's status, so it improves more slowly and needs its own strategy.",
        ASK="""
Explain: poverty-malnutrition paradox; wants causes beyond income.
Discuss: evolution of poverty measurement in India; wants committees and the MPI.
Critically examine: multidimensional poverty index as a policy tool; wants strengths and limits.
Evaluate: India's performance on SDG 1 and 2; wants data and gaps.
Comment: Global Hunger Index and India's objections; wants indicators and both positions.
""",
        ANGLE="Concepts, measurement and causes; the Governance sheet 'Poverty, hunger and health governance' covers institutions and delivery.",
        CONTESTED="Poverty and hunger measurement; Global Hunger Index.",
        FIGS="""
wb-poverty | Extreme poverty in India at the World Bank's $3-a-day line (2021 PPP), 2022-23 | 5.3%, down from 27.1% in 2011-12 | 2025-06-07 | 2027-03-31 | World Bank, Poverty and Inequality Platform
p-ghi | India in the Global Hunger Index 2026 | Rank 100 of 122; score 24.1 ('serious') | 2026-10-14 | 2027-06-01 | Concern Worldwide and Welthungerhilfe (non-official)
"""))

    n.append(N("sj", "the-scheduled-and-tribal-areas", "The Scheduled and Tribal Areas",
        "Scheduled and Tribal Areas: Fifth and Sixth Schedules and PESA",
        "The Fifth Schedule protects tribal areas in ten States through the Governor and Tribes Advisory Councils; the Sixth gives four north-eastern States autonomous councils with law-making power. Both are weakened by under-use and poor implementation of PESA.",
        [CONST + ": Article 244; Fifth and Sixth Schedules; Article 275(1); Article 339", "Panchayats (Extension to Scheduled Areas) Act, 1996", "Samatha v. State of Andhra Pradesh (1997); Orissa Mining Corporation v. Ministry of Environment and Forests (2013)", "Report of the High Level Committee on Socio-Economic, Health and Educational Status of Tribal Communities (Xaxa Committee, 2014)"],
        R="""
art244 | What does Article 244 provide? | 244(1): Fifth Schedule for Scheduled Areas and Scheduled Tribes in States other than Assam, Meghalaya, Tripura and Mizoram. 244(2): Sixth Schedule for tribal areas in those four. | core
ten | Which States have Fifth Schedule areas? | Andhra Pradesh, Telangana, Chhattisgarh, Gujarat, Himachal Pradesh, Jharkhand, Madhya Pradesh, Maharashtra, Odisha, Rajasthan. | core
tac | What is a Tribes Advisory Council? | Up to 20 members, three-fourths of them ST legislators of the State; advises on welfare and advancement of Scheduled Tribes. | dimensions
governor | What special powers does the Governor have in Scheduled Areas? | Direct that a law shall not apply or apply with changes; make regulations on land transfer, allotment and money-lending; report annually to the President. | dimensions
adc | What powers do Autonomous District Councils have? | Make laws on land, forests (other than reserved), shifting cultivation, village administration, inheritance, marriage and customs; set up village courts; levy certain taxes. | dimensions
pesa | What does PESA (1996) give the Gram Sabha? | Consultation before land acquisition; ownership of minor forest produce; control over money-lending, local markets, liquor, and minor minerals; power to prevent land alienation. | dimensions
samatha | What did Samatha (1997) hold? | Government land in Scheduled Areas cannot be leased to non-tribals or private companies for mining; a share of profits should go to tribal welfare. | value-adds
""",
        CORE="""
¶ The Constitution treats tribal regions differently to protect **land, custom and self-rule** while integrating them. The Fifth Schedule is **protective and executive-led**; the Sixth is **self-governing and legislative**.
Declaration: The President notifies Scheduled Areas; criteria (tribal preponderance, compactness, backwardness) come from the Dhebar Commission (1961), not the text.
Union's role: Executive directions to States (Fifth Schedule, paragraph 3); grants under Article 275(1).
Amendment: Parliament can amend both Schedules by ordinary law.
Excluded heritage: Successor to the 'excluded' and 'partially excluded' areas of the 1935 Act.
""",
        DIM="""
Fifth Schedule | Governor's regulation-making and Tribes Advisory Council | Ten States
Sixth Schedule | Autonomous District and Regional Councils with legislative, judicial and fiscal powers | Assam, Meghalaya, Tripura, Mizoram
PESA | Extends Part IX to Fifth Schedule areas with Gram Sabha primacy | State rules delayed or diluted
Forest rights | Individual and community rights; Gram Sabha consent for diversion | Forest Rights Act 2006; Niyamgiri (2013)
Land | Bar on transfer of tribal land to non-tribals | State land-transfer regulations; Samatha (1997)
Finance | Councils depend on State grants; no direct Finance Commission route | Demand for Article 280 coverage
Demands | Extension of Sixth Schedule or similar autonomy | Ladakh; parts of Arunachal Pradesh and Manipur
""",
        VAL="""
Bordoloi Sub-Committee | 1947 | Designed the Sixth Schedule
Dhebar Commission | 1961 | Criteria for Scheduled Areas
Bhuria Committee | 1995 | Recommended PESA
Samatha v. State of Andhra Pradesh | 1997 | Mining leases in Scheduled Areas
Orissa Mining Corporation v. MoEF | 2013 | Gram Sabhas decide on religious and cultural rights over Niyamgiri
Chebrolu Leela Prasad Rao v. State of Andhra Pradesh | 2020 | 100% reservation for ST teachers in Scheduled Areas struck down
Xaxa Committee | 2014 | Land alienation, displacement, weak Governors' reports
Constitution (125th Amendment) Bill | 2019 | More powers and funds for Sixth Schedule councils; pending
Second ARC, 7th Report | 2008 | Conflict resolution in the North-East; council reform
""",
        ISS="""
Dormant Governors: Regulation-making and annual reports are routine; powers used on ministerial advice.
Advisory councils: Tribes Advisory Councils meet rarely and are chaired by Chief Ministers.
PESA dilution: State rules give final say to officials; 'consultation' treated as formality.
Displacement: Mining, dams and industry concentrated in Scheduled Areas; rehabilitation poor.
Council weaknesses: Fund dependence, delayed elections, overlap with State departments, minority tribes within council areas.
Unscheduled tribal areas: Many tribal habitations lie outside notified areas.
Autonomy demands: Statehood and council demands test the framework; the Union weighs security and administrative concerns.
""",
        WF="""
Done: PESA rules notified in most States; community forest rights titles; PM-JANMAN; Dharti Aaba village saturation.
Xaxa Committee: Gram Sabha consent, not consultation; independent Governor's cell; stop land alienation and return alienated land.
125th Amendment Bill: Finance Commission devolution to councils; village and municipal councils; more seats.
Second ARC: Harmonise councils with State administration; capacity building.
Supreme Court (1997): Use part of mining profits for tribal development; District Mineral Foundations (2015) follow this logic.
Notify: Review and extend Scheduled Area boundaries.
""",
        Q="Compare the Fifth and Sixth Schedules of the Constitution and examine how far they have protected tribal interests. (15 marks)",
        STEPS="""
Intro: Article 244; rationale of special treatment.
Comparison: coverage, institutions, powers, role of Governor, finances (use a table).
Protection achieved: land-transfer bars, customary law, councils, PESA and FRA rights.
Shortfalls: dormant Fifth Schedule powers, weak PESA, displacement, council finance.
Judicial support: Samatha, Niyamgiri.
Reforms: Xaxa, 125th Amendment Bill, Gram Sabha consent.
Conclusion: autonomy on paper must become control over land and resources.
For 10 marks: four comparison rows, two shortfalls, two reforms.
""",
        THESIS="The Sixth Schedule gives self-rule and the Fifth only protection; in both, tribal interests are secure where Gram Sabhas and councils control land and funds.",
        ASK="""
Compare: Fifth and Sixth Schedules; wants institutions and powers side by side.
Critically examine: implementation of PESA; wants Gram Sabha powers and State rules.
Discuss: role of the Governor in Scheduled Areas; wants powers and their disuse.
Analyse: demand for Sixth Schedule status in Ladakh; wants grounds and concerns.
Evaluate: Autonomous District Councils; wants powers, finances, reform Bill.
""",
        PRE="pre-pol-special-provisions-for-states-and-areas", ANGLE="Working and reform of the two Schedules; the Prelims note holds the provisions and Article 371 series.",
        CONTESTED="Autonomy and statehood demands (Ladakh and the North-East); mining in Scheduled Areas.",
        FIGS="""
p-adc | Autonomous councils under the Sixth Schedule | Ten: three each in Assam, Meghalaya and Mizoram, one in Tripura | 2003-02-10 | 2027-06-01 | Ministry of Home Affairs
p-ladakh | Ladakh's demand for Sixth Schedule status or statehood | Not granted; talks with the Union continuing | 2026-10-31 | 2027-03-31 | Ministry of Home Affairs
"""))

    n.append(N("sj", "welfare-schemes-by-constitutional-arrangement", "Welfare schemes by constitutional arrangement",
        "Welfare schemes and the Constitution: who may do what, and under which provision",
        "Welfare flows from the Directive Principles, but which government designs, funds and delivers it depends on the Seventh Schedule, Article 282 grants and scheme type; this arrangement explains most Centre-State disputes over welfare.",
        [CONST + ": Articles 38 to 47, 245 to 246, 275, 282 and the Seventh Schedule", "Report of the Sub-Group of Chief Ministers on Rationalisation of Centrally Sponsored Schemes (NITI Aayog, 2015)", "Bhim Singh v. Union of India (2010)", "Report of the Fifteenth Finance Commission (2020), chapter on Union transfers"],
        R="""
types | Distinguish Central Sector and Centrally Sponsored Schemes. | Central Sector: fully funded and run by the Union on Union List subjects or by choice (PM-KISAN). Centrally Sponsored: cost shared, implemented by States, mostly on State or Concurrent subjects. | core
art282 | What is Article 282? | The Union or a State may make grants for any public purpose even if outside its legislative competence: the legal base of most scheme transfers. | core
core | What are 'core of the core' schemes? | Six umbrella schemes with protected funding: rural employment guarantee, NSAP, and umbrella schemes for SCs, STs, minorities and other vulnerable groups. | dimensions
ratios | What are the usual sharing ratios? | Core schemes: 60:40; 90:10 for north-eastern and Himalayan States; 100% for Union Territories without legislatures. | dimensions
bhim | What did Bhim Singh (2010) decide? | MPLADS is valid; Article 282 can support Union spending on a public purpose, and separation of powers is not breached. | value-adds
lists | Which welfare subjects are in which List? | State: public health, agriculture, land, water. Concurrent: education, social security, labour welfare, economic and social planning. Union: none of the main welfare heads. | core
rights | Name four welfare entitlements made statutory. | Work (2005), education (2009), food (2013), forest rights (2006). | dimensions
""",
        CORE="""
¶ The unit asks how welfare maps onto the **constitutional scheme**. Three layers decide it.
Mandate: Directive Principles tell 'the State' (Union and States alike, Article 36) what to pursue; Fundamental Rights (21, 21A) make part of it enforceable.
Competence: The Seventh Schedule places most welfare subjects with States or both.
Money: The Union has the buoyant taxes; it funds welfare in State subjects through Finance Commission transfers (Articles 270, 275) and scheme grants (Article 282).
Result: A system where the Union designs and co-funds, and States and local bodies deliver.
Special provisions: Articles 15(3), 15(4), 46, 243G and 243W tie welfare to particular groups and tiers.
""",
        DIM="""
Article 39(a), 41 | Livelihood and right to work | Rural employment guarantee; livelihoods missions
Article 39(e), (f), 45 | Children's health, early care and education | ICDS and Poshan 2.0; RTE under Article 21A
Article 42 | Maternity relief; humane work conditions | Maternity Benefit Act; PMMVY
Article 43, 43B | Living wage; cooperatives | Code on Wages; cooperative schemes
Article 46 | Educational and economic interests of SCs, STs, weaker sections | Scholarships; earmarked budgets
Article 47 | Nutrition and public health | NFSA; National Health Mission
Article 39A, 40 | Legal aid; panchayats | Legal Services Authorities Act; 73rd Amendment
""",
        DIMCOLS=["Provision", "Directive", "Scheme or law giving effect"],
        VAL="""
Article 282 | 1950 | Discretionary grants; meant as residual, now the main channel
B. K. Chaturvedi Committee | 2011 | Restructuring Centrally Sponsored Schemes
Fourteenth Finance Commission | 2015 | Higher untied devolution; fewer tied grants intended
Sub-Group of Chief Ministers | 2015 | Core of the core, core, optional
Bhim Singh v. Union of India | 2010 | Scope of Article 282
Sarkaria Commission | 1988 | Keep Centrally Sponsored Schemes to a minimum; consult States
Punchhi Commission | 2010 | Flexibility and State-specific design
Fifteenth Finance Commission | 2020 | Threshold funding; evaluate and prune schemes
Single Nodal Agency system | 2021 | Just-in-time release of scheme funds to States
""",
        ISS="""
Design by the tier that does not deliver: Union norms for State subjects reduce flexibility.
Matching burden: Poorer States struggle to put up their share and lose central funds.
Article 282 as main road: A discretionary provision carries large transfers outside Finance Commission formulae.
Branding and conditions: Disputes over naming, logos and compliance have delayed releases.
Cesses and surcharges: Fund Union schemes but are not shared with States.
Local bodies bypassed: Functions in the Eleventh and Twelfth Schedules are run by line departments.
Rights without resources: Statutory entitlements impose costs on States that did not legislate them.
""",
        WF="""
Done: Rationalisation of schemes with each Finance Commission cycle; flexi-funds within schemes; Single Nodal Agency.
Sarkaria and Punchhi Commissions: Fewer schemes, more consultation, State-specific flexibility.
Sub-Group of Chief Ministers: At least a quarter of scheme funds as flexi-fund.
Fifteenth Finance Commission: Stable financing and independent evaluation.
Inter-State Council and NITI Governing Council: Decide scheme architecture jointly.
Proposal: Route more welfare money as untied transfers with outcome reporting.
""",
        Q="\"Welfare in India is constitutionally a shared responsibility, but fiscally and administratively it is Union-led.\" Examine the implications for federalism. (15 marks)",
        STEPS="""
Intro: Directive Principles bind both levels; Seventh Schedule placement.
How the Union leads: taxes, Article 282 grants, Centrally Sponsored Schemes, statutory entitlements.
Benefits: national minimum standards, equalisation, scale.
Costs: reduced State flexibility, matching burden, disputes over conditions, local bodies bypassed.
Commission views: Sarkaria, Punchhi, Chief Ministers' sub-group, Finance Commissions.
Way forward: fewer schemes, flexi-funds, untied transfers, joint design.
Conclusion: national floor, State-level choice above it.
For 10 marks: two benefits, three costs, two reforms.
""",
        THESIS="The Constitution lets both levels pursue welfare; cooperative design with a national floor and State flexibility fits that scheme better than uniform central templates.",
        ASK="""
Examine: Centrally Sponsored Schemes and federalism; wants Article 282, sharing ratios, critique.
Discuss: Directive Principles as the basis of welfare legislation; wants article-to-law mapping.
Analyse: rights-based welfare laws and State finances; wants cost-sharing issues.
Evaluate: rationalisation of schemes since 2015; wants classification and effect.
Comment: role of local bodies in welfare delivery; wants Schedules XI and XII and practice.
""",
        ANGLE="Constitutional and fiscal arrangement behind schemes; scheme content is in the flagship sheets."))
    return n
