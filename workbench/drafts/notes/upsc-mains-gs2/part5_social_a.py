"""UPSC Mains GS2 notes, part 5: social justice, first half (9 notes)."""
from part0_helpers import *

ARC = "Second Administrative Reforms Commission"
SCH = ["Scheme", "What it provides", "Fact to quote"]


def build():
    n = []

    n.append(N("sj", "health-for-all-vs-infrastructure-gaps", "'Health for All' target vs structural health-infrastructure gaps",
        "'Health for All' against structural gaps in health infrastructure",
        "India has adopted universal health coverage as its goal, but low public spending, shortages of specialists and beds, and weak primary care keep 'Health for All' a target, not yet a guarantee.",
        ["National Health Policy, 2017 (Ministry of Health and Family Welfare)", "National Health Accounts Estimates for India 2021-22", "High Level Expert Group Report on Universal Health Coverage for India (Planning Commission, 2011)", "Rural Health Statistics and Indian Public Health Standards (Ministry of Health and Family Welfare)"],
        R="""
alma | Where does 'Health for All' come from? | The Alma-Ata Declaration, 1978 (primary health care; 'Health for All by 2000'), reaffirmed at Astana in 2018. | core
bhore | What did the Bhore Committee (1946) recommend? | A three-tier public health system integrating preventive and curative care, with no one denied care for inability to pay. | value-adds
norms | What are the population norms for rural health facilities? | Sub-centre 5,000, PHC 30,000, CHC 1,20,000 in plains; 3,000, 20,000 and 80,000 in hilly and tribal areas. | core
nhp | What are the NHP 2017 headline targets? | Public health spending 2.5% of GDP by 2025; States to spend over 8% of their budgets on health; two-thirds of resources to primary care. | dimensions
uhc | Which SDG target covers universal health coverage? | SDG 3.8: financial risk protection, access to quality essential services, medicines and vaccines for all. | core
hleg | What did the HLEG (2011) propose? | Tax-financed universal coverage through a National Health Package, cashless at the point of service, with public spending rising to 3% of GDP. | value-adds
abhim | What is PM-ABHIM? | Ayushman Bharat Health Infrastructure Mission (2021): about ₹64,000 crore for critical-care blocks, labs and surveillance over five years. | way-forward
""",
        CORE="""
¶ 'Health for All' today means **universal health coverage**: everyone gets needed services of quality without financial hardship. The Supreme Court reads the right to health into **Article 21**; Article 47 makes public health a primary duty of the State.
Division of power: Public health and hospitals are a State subject; the Union funds through the National Health Mission and insurance.
Three-tier design: Sub-centre, Primary Health Centre, Community Health Centre, then district hospital.
Primary-care upgrade: Ayushman Arogya Mandirs (earlier Health and Wellness Centres) with twelve service packages.
Standards: Indian Public Health Standards, revised 2022.
""",
        DIM="""
Financing | Public spending under 2% of GDP; households pay a large share directly | National Health Accounts
Workforce | Specialists scarce at CHCs; doctors concentrated in cities | Rural Health Statistics: about four-fifths of specialist posts unfilled
Infrastructure | Beds, labs and critical care thin outside metros | PM-ABHIM after the pandemic
Primary care | Curative bias; referral chain weak | NHP 2017: two-thirds to primary care
Regional equity | Southern and Himalayan States far ahead of the Empowered Action Group States | NITI Aayog State Health Index
Private sector | Provides most outpatient and much inpatient care, lightly regulated | Clinical Establishments Act 2010 adopted by few States
Disease burden | Unfinished infections plus rising non-communicable diseases | Over 60% of deaths are from NCDs
""",
        VAL="""
Bhore Committee | 1946 | Blueprint for public health services
Alma-Ata Declaration | 1978 | Primary health care
National Rural Health Mission | 2005 | ASHAs; untied funds; revival of public facilities
HLEG on Universal Health Coverage | 2011 | Tax-financed UHC
Paschim Banga Khet Mazdoor Samity v. State of West Bengal | 1996 | Timely emergency care is part of Article 21
National Health Policy | 2017 | Assurance-based approach; 2.5% of GDP
National Medical Commission Act | 2019 | Replaced the Medical Council of India
Fifteenth Finance Commission | 2020 | Health grants; a High Level Group suggested moving health to the Concurrent List
PM-ABHIM | 2021 | Infrastructure mission
""",
        ISS="""
Low priority in budgets: The 2.5% target year has passed without being met.
Human resources: Vacancies, absenteeism, contractual staff; too few public-health specialists and nurses.
Insurance without supply: Cover is of little use where empanelled hospitals are distant.
Outpatient costs: Medicines and diagnostics drive out-of-pocket spending and are outside PM-JAY.
Urban poor: Primary care in cities is weaker than in villages.
Quality and regulation: Uneven standards in both public and private facilities.
Federal capacity: Poorer States have the greatest need and the least fiscal room.
""",
        WF="""
Done: Ayushman Arogya Mandirs; PM-JAY; more medical colleges and seats; Jan Aushadhi stores; eSanjeevani teleconsultation; digital health IDs.
NHP 2017: Free drugs, diagnostics and emergency care in public facilities; public health management cadre in every State.
HLEG: Strengthen public provision first; purchase from private providers under contract.
Fifteenth Finance Commission: States to raise health spending above 8% of budgets; grants through local bodies.
Workforce: District residency for postgraduate students; mid-level providers at sub-centres.
Regulation: Adopt and enforce clinical establishment standards and standard treatment guidelines.
""",
        Q="\"Universal health coverage in India is constrained less by intent than by structural gaps in the health system.\" Examine. (15 marks)",
        STEPS="""
Intro: Alma-Ata to SDG 3.8; NHP 2017 goal.
Intent shown: NHM, Ayushman Bharat's two arms, PM-ABHIM.
Structural gaps: public spending and out-of-pocket share; specialist and nurse shortages; bed and lab density; regional inequality.
Why they persist: State subject with unequal capacity; curative and insurance tilt; weak regulation.
Way forward: primary care first, spending path, workforce measures, regulation.
Conclusion: coverage is built from the facility upward.
For 10 marks: three gaps with one figure each, three measures.
""",
        THESIS="Schemes have widened entitlement faster than the system's capacity to serve it; 'Health for All' now depends on public financing, staff and primary care.",
        ASK="""
Examine: obstacles to universal health coverage; wants finance, workforce, infrastructure.
Discuss: primary health care as the foundation of 'Health for All'; wants Alma-Ata and Arogya Mandirs.
Critically analyse: insurance-based approach to UHC; wants PM-JAY's reach and limits.
Evaluate: National Health Policy 2017 targets; wants progress against each.
Comment: health as a Concurrent subject; wants federal arguments both ways.
""",
        ANGLE="System capacity against the UHC goal; 'Flagship schemes: health' lists schemes and 'Health, education and human-resource services' covers management issues.",
        FIGS="""
nha | Health financing (National Health Accounts 2021-22) | Government health expenditure 1.84% of GDP; out-of-pocket 39.4% of total health expenditure | 2024-09-25 | 2027-06-01 | National Health Systems Resource Centre
mmr | Maternal mortality ratio (Sample Registration System, 2018-20) | 97 per lakh live births | 2022-11-30 | 2027-06-01 | Office of the Registrar General of India
"""))

    n.append(N("sj", "citizens-charter-and-rti-act", "Citizen's Charter and RTI Act",
        "RTI Act and Citizens' Charters as tools of social justice",
        "The RTI Act gives every citizen an enforceable right to government information within 30 days; with charters and social audit it lets the poor claim entitlements, though vacancies and widened exemptions have blunted it.",
        ["Right to Information Act, 2005 (Sections 2, 4, 6, 7, 8, 19, 20, 24)", "Right to Information (Amendment) Act, 2019; Digital Personal Data Protection Act, 2023, Section 44(3)", "Central Public Information Officer, Supreme Court v. Subhash Chandra Agarwal (2019)", ARC + ", 1st Report: Right to Information, Master Key to Good Governance (2006)"],
        R="""
time | What are the time limits under Section 7? | 30 days ordinarily; 48 hours where life or liberty is involved; 35 days if routed through an Assistant PIO; 40 days where third-party interests are involved. | core
reason | Must an applicant give reasons? | No. Section 6(2): no reason or personal detail beyond contact particulars may be demanded. | core
penalty | What is the penalty on a defaulting PIO? | ₹250 a day up to ₹25,000 under Section 20, imposed by the Information Commission. | core
override | What does Section 8(2) do? | Allows disclosure of exempt information where public interest outweighs the harm to protected interests; Section 22 overrides the Official Secrets Act. | dimensions
s24 | Are intelligence agencies covered? | Second Schedule bodies are exempt under Section 24, except for allegations of corruption and human-rights violations. | dimensions
cji | Is the Chief Justice of India's office under RTI? | Yes: a public authority, subject to judicial independence and privacy balancing (2019, five judges). | value-adds
am2019 | What did the 2019 amendment change? | Term and salaries of Information Commissioners are prescribed by the Central Government; earlier a fixed five-year term and parity with Election Commissioners. | dimensions
""",
        CORE="""
¶ The RTI Act turns the **right to know under Article 19(1)(a)** into a procedure: ask any public authority, get a reply within a deadline, appeal twice, with penalty for default. Citizens' Charters state service standards but are not enforceable; the Governance sheet 'Citizens' Charters' covers them in full.
Public authority: Bodies set up by the Constitution or law, or substantially financed by government (Section 2(h)).
Proactive disclosure: Section 4(1)(b), seventeen categories.
Appeals: First to a senior officer, second to the Central or State Information Commission (Section 19).
Fee: ₹10; free for persons below the poverty line.
Origin: Sweden, 1766; in India, the MKSS campaign and State Acts from 1997.
""",
        DIM="""
Social justice | The poor use RTI to trace rations, pensions, wages and housing lists | MKSS public hearings; ration-card cases in Delhi
Anti-corruption | Exposed irregularities in allotments and contracts | Adarsh housing society disclosures
Charter linkage | A charter sets the standard; RTI reveals whether it was met | Sevottam (2006)
Limits by law | Ten exemptions in Section 8; cabinet papers, privacy, security | Section 8(1)(j) widened in 2023
Institutional | Commissions decide appeals but cannot enforce beyond penalty | Vacancies and backlog
Judicial reading | Balance of transparency with fiduciary duty and privacy | CBSE v. Aditya Bandopadhyay (2011)
""",
        VAL="""
State of Uttar Pradesh v. Raj Narain | 1975 | Right to know
Tamil Nadu and Goa RTI Acts | 1997 | First State laws
Freedom of Information Act | 2002 | Central precursor; never notified
RTI Act | 2005 | In force 12 October 2005
Second ARC, 1st Report | 2006 | Repeal the Official Secrets Act; strengthen Section 4
CBSE v. Aditya Bandopadhyay | 2011 | Evaluated answer sheets are information; warned against indiscriminate demands
Thalappalam Service Cooperative Bank v. State of Kerala | 2013 | Cooperatives are not public authorities unless substantially financed
Anjali Bhardwaj v. Union of India | 2019 | Fill Commission vacancies transparently and in time
Subhash Chandra Agarwal case | 2019 | Office of the CJI covered
""",
        ISS="""
Vacancies and pendency: Several Commissions have worked without a chief or at reduced strength; appeals wait for a year or more.
Autonomy: Critics say the 2019 amendment makes Commissioners dependent on the executive; the Government says a statutory body need not equal a constitutional one.
Privacy exemption: After the 2023 change, personal information is exempt without the earlier public-interest proviso in that clause; Section 8(2) remains.
Poor proactive disclosure: Section 4 compliance is weak, forcing applications.
Threats: Attacks on information seekers; whistle-blower law not in force.
Penalties rare: Commissions seldom fine defaulting officers.
Excluded bodies: Political parties and many PPPs remain outside in practice.
""",
        WF="""
Done: RTI online portal; hybrid hearings; State service-guarantee Acts with penalties.
Second ARC: Single-window agencies at district level; indexing of records; public-records offices.
Supreme Court (2019): Advertise vacancies early; publish selection criteria.
DoPT guidelines: Third-party audit of proactive disclosure.
Proposal: Operationalise whistle-blower protection; statutory time limit for appeals.
Charters: Give them statutory force with RTI-linked monitoring of service standards.
""",
        Q="\"The RTI Act has empowered citizens, but recent changes and institutional neglect have weakened it.\" Critically examine. (15 marks)",
        STEPS="""
Intro: Article 19(1)(a); Act of 2005.
Empowerment: entitlement tracking, exposure of corruption, culture of questioning; one example each.
Design strengths: deadlines, penalty, override clause, independent appeal.
Weakening: 2019 amendment, 2023 privacy change, vacancies, weak Section 4, threats.
Government's position on each change.
Way forward: appointments, proactive disclosure, whistle-blower law.
Conclusion: the law is intact; its institutions need repair.
For 10 marks: two gains, three weaknesses, two fixes.
""",
        THESIS="RTI changed the citizen from supplicant to auditor; keeping that requires independent, fully staffed Commissions and disclosure as the default.",
        ASK="""
Critically examine: working of the RTI Act; wants gains and erosion with provisions.
Discuss: RTI as a tool for the poor; wants entitlement examples and social audit.
Analyse: transparency versus privacy after the data protection law; wants Section 8(1)(j) and 8(2).
Evaluate: independence of Information Commissions; wants the 2019 amendment and court directions.
Compare: Citizens' Charter and RTI; wants enforceability and how they complement.
""",
        PRE="pre-pol-governance-transparency-and-accountability", ANGLE="RTI as an instrument for claiming entitlements; the Prelims note holds provisions; charters are in 'gs2-gov-citizens-charters'.",
        FIGS="""
p-cic | Chief Information Commissioner | Raj Kumar Goyal, sworn in on 15 December 2025 | 2025-12-15 | 2027-06-01 | Central Information Commission
p-dpdp-rti | Amendment of Section 8(1)(j) by the DPDP Act, 2023 | In force with the Rules notified in November 2025 | 2025-11-14 | 2027-06-01 | Ministry of Electronics and Information Technology
"""))

    n.append(N("sj", "commissions-for-vulnerable-groups", "Commissions for vulnerable groups",
        "Commissions for vulnerable groups: mandate, powers and effectiveness",
        "India has a commission for nearly every vulnerable group, some constitutional and most statutory; they investigate, advise and report with civil-court powers, but their findings do not bind governments.",
        [CONST + ": Articles 338, 338A, 338B, 350B", "National Commission for Women Act, 1990; Commissions for Protection of Child Rights Act, 2005; National Commission for Minorities Act, 1992", "Protection of Human Rights Act, 1993 (as amended in 2019)", "Rights of Persons with Disabilities Act, 2016 (Sections 74 to 83)"],
        R="""
const | Which commissions for vulnerable groups are constitutional? | NCSC (Article 338), NCST (338A), NCBC (338B); also the Special Officer for Linguistic Minorities (350B). | core
ncw | When was the NCW set up? | January 1992, under the National Commission for Women Act, 1990. | core
ncpcr | What is the NCPCR's legal base and special role? | CPCR Act, 2005 (set up 2007); monitors the RTE Act, POCSO Act and Juvenile Justice Act. | dimensions
ncm | Which communities are notified minorities under the 1992 Act? | Muslims, Christians, Sikhs, Buddhists, Parsis and, since 2014, Jains. | dimensions
powers | What powers do these commissions have? | Civil-court powers to summon, call for records and take evidence; they recommend, they cannot punish or enforce. | core
ccpd | Who watches disability rights? | Chief Commissioner for Persons with Disabilities (Union) and State Commissioners under the RPwD Act, 2016. | dimensions
ncsk | What is the status of the National Commission for Safai Karamcharis? | Statutory from 1994 under a 1993 Act that lapsed in 2004; since then a non-statutory body whose tenure is extended periodically. | dimensions
""",
        CORE="""
¶ Commissions are **watchdogs and advisers**: they inquire into complaints of rights violations, review safeguards, recommend policy and report to Parliament through the President or the ministry.
Constitutional bodies: Hard to abolish; must be consulted on major policy (Articles 338(9), 338A(9), 338B(9)).
Statutory bodies: NCW, NCPCR, NCM, NHRC; State counterparts exist for most.
Executive bodies: National Council for Transgender Persons (2020 rules under the 2019 Act); Development and Welfare Board for Denotified and Nomadic Tribes (2019).
Method: Suo motu inquiry, field visits, summons, annual and special reports.
""",
        DIM="""
NCSC and NCST | Investigate safeguards and atrocities; advise on planning | Split by the 89th Amendment, 2003
NCBC | Examines inclusion and safeguards for socially and educationally backward classes | Constitutional status in 2018
NCW | Reviews laws, takes up complaints, holds Parivarik Mahila Lok Adalats, visits custodial homes | Chairperson and five members
NCPCR | Child rights within a rights-based frame; age up to 18 | Section 13, CPCR Act
NCM | Evaluates safeguards; looks into deprivation of minority rights | No definition of 'minority' in the Constitution
NHRC | Custodial deaths, bonded labour, health and prison conditions | 2019 amendment made chairpersons of other commissions deemed members
Disability and safai karamchari bodies | Monitor accessibility, reservation, rehabilitation | Recommendatory with follow-up reports
""",
        DIMCOLS=["Commission", "Main work", "Fact to quote"],
        VAL="""
Kaka Kalelkar Commission | 1955 | First Backward Classes Commission
Mandal Commission | 1980 | 27% reservation; led to the statutory NCBC of 1993
Indra Sawhney v. Union of India | 1992 | Directed a permanent body for backward-class lists
Sixty-fifth Amendment | 1990 | Multi-member SC and ST Commission in place of a Special Officer
Eighty-ninth Amendment | 2003 | Separate NCST
102nd Amendment | 2018 | NCBC under Article 338B
Renke Commission; Idate Commission | 2008; 2017 | Denotified and nomadic tribes
Paris Principles | 1993 | Benchmark for independence of rights institutions
Justice Verma Committee | 2013 | Criminal-law reform after December 2012; stressed accountability of institutions
""",
        ISS="""
Non-binding: Governments may ignore recommendations; action-taken reports are late.
Appointments: Made by the executive; members often from the ruling party, affecting perceived independence.
Vacancies: Commissions run for months without chairpersons or full membership.
Overlap: A single incident can attract four commissions with no coordination.
Resources: Small investigation wings; reliance on State police.
Reporting lag: Annual reports are tabled years late, reducing parliamentary scrutiny.
Uneven State bodies: Many State commissions are defunct or unfunded.
""",
        WF="""
Done: 2019 amendment linking NHRC with other commissions; online complaint portals; NCPCR's monitoring of child-care institutions.
Parliamentary committees: Time limit for tabling reports with action taken.
Proposal: Selection committees with opposition and judicial members for all commissions.
Proposal: Power to approach courts directly and to award interim relief.
Second ARC: Avoid proliferation; common standards and coordination through the NHRC.
States: Functional State commissions with fixed budgets.
""",
        Q="\"Commissions for vulnerable sections have remained recommendatory bodies with limited impact.\" Critically evaluate and suggest how they can be made effective. (15 marks)",
        STEPS="""
Intro: range of commissions; constitutional and statutory.
Contribution: visibility to violations, policy inputs, monitoring of laws (RTE, POCSO, PoA).
Limits: non-binding findings, executive appointments, vacancies, overlap, late reports.
Structural cause: designed as advisers, not adjudicators.
Reforms: independent selection, timelines, enforcement route through courts, coordination.
Conclusion: fewer, stronger, independent bodies.
For 10 marks: two contributions, three limits, two reforms.
""",
        THESIS="The commissions give vulnerable groups an institutional voice, but without independent appointments and a duty on governments to respond they inform more than they remedy.",
        ASK="""
Critically evaluate: effectiveness of the NCSC and NCST; wants powers, record, reform.
Discuss: role of the NCW in protecting women's rights; wants functions and criticism.
Examine: NCPCR's monitoring role; wants the three Acts it oversees.
Analyse: multiplicity of commissions; wants overlap and the case for coordination.
Comment: constitutional status for the NCBC; wants 102nd and 105th Amendments.
""",
        ANGLE="Each commission's mandate and record; the institutional sheet covers Articles 338 to 338B within constitutional bodies and the Governance sheet gives the overall architecture."))

    n.append(N("sj", "flagship-schemes-disability-welfare", "Flagship schemes: disability welfare",
        "Disability welfare: the 2016 Act, schemes and the accessibility gap",
        "The Rights of Persons with Disabilities Act, 2016 moved India from charity to rights; schemes for aids, accessibility, education and identity exist, but access to buildings, transport, jobs and data remains limited.",
        ["Rights of Persons with Disabilities Act, 2016 and Rules, 2017", "United Nations Convention on the Rights of Persons with Disabilities (2006), ratified by India in 2007", "Vikash Kumar v. Union Public Service Commission (2021); Rajive Raturi v. Union of India (2017, 2024)", "Department of Empowerment of Persons with Disabilities: Accessible India Campaign and scheme guidelines"],
        R="""
act | What are the headline provisions of the RPwD Act, 2016? | 21 disabilities (7 earlier); benchmark disability at 40%; 4% reservation in government jobs; 5% in higher education; free education for ages 6 to 18. | core
models | What is the shift from the medical to the social model? | Disability arises from barriers in society interacting with impairment, so the duty is to remove barriers, not only to treat the person. | core
census | How many persons with disabilities did Census 2011 count? | 2.68 crore, 2.21% of the population. | value-adds
aic | What is the Accessible India Campaign? | Sugamya Bharat Abhiyan, launched 3 December 2015: accessibility of built environment, transport and information technology. | dimensions
udid | What is the UDID project? | Unique Disability ID card and national database, so that one certificate works across States and schemes. | dimensions
vikash | What did Vikash Kumar (2021) hold? | Reasonable accommodation is a right for every person with a disability, not only those with benchmark disability; a scribe cannot be denied. | value-adds
trust | What does the National Trust Act, 1999 cover? | Autism, cerebral palsy, intellectual disability and multiple disabilities: legal guardianship and schemes such as Niramaya health insurance. | dimensions
""",
        CORE="""
¶ Disability policy rests on **Article 41** (public assistance in disablement), on equality under Articles 14 and 21, and on the UN Convention, which India ratified in 2007. The 2016 Act replaced the Persons with Disabilities Act, 1995.
Nodal department: Department of Empowerment of Persons with Disabilities (2012), Ministry of Social Justice and Empowerment.
Principles: Dignity, non-discrimination, accessibility, reasonable accommodation, full participation.
Institutions: Chief Commissioner and State Commissioners; Central and State Advisory Boards; special courts.
Allied laws: Mental Healthcare Act 2017; Rehabilitation Council of India Act 1992; National Trust Act 1999.
""",
        DIM="""
ADIP | Aids and appliances, including cochlear implants, free or subsidised | Running since 1981; camps through ALIMCO
Accessible India Campaign | Audits and retrofitting of public buildings, transport, websites | Launched 2015; deadlines extended repeatedly
SIPDA | Umbrella scheme to implement the Act: accessibility, skilling, awareness | Funds States and institutions
Deendayal Divyangjan Rehabilitation Scheme | Grants to NGOs for special schools and rehabilitation | Voluntary-sector delivery
UDID | Single identity and certificate | Online assessment and card
Scholarships and skilling | Pre-matric to overseas scholarships; PM-DAKSH portal | National Action Plan for skill development
Disability pension | Central assistance under the National Social Assistance Programme | ₹300 a month for severe disability, topped up by States
""",
        DIMCOLS=SCH,
        VAL="""
Persons with Disabilities Act | 1995 | Earlier law; seven disabilities, 3% reservation
National Policy for Persons with Disabilities | 2006 | Prevention, rehabilitation, barrier-free environment
UN Convention (UNCRPD) | 2006 | Rights model; basis of the 2016 Act
Jeeja Ghosh v. Union of India | 2016 | Dignity of passengers with disabilities; compensation against an airline
Rajive Raturi v. Union of India | 2017 | Time-bound accessibility of public buildings and transport
Vikash Kumar v. UPSC | 2021 | Reasonable accommodation
Rajive Raturi v. Union of India | 2024 | Accessibility standards must be mandatory, not guidelines
Mental Healthcare Act | 2017 | Right to mental health care; decriminalised attempt to suicide
Incheon Strategy | 2012 | Asia-Pacific goals to 'make the right real'
""",
        ISS="""
Accessibility: Most public buildings, buses and websites remain non-compliant; targets missed.
Data: Census 2011 figure is widely seen as an undercount; newer categories were not counted.
Employment: Reserved posts unfilled; private sector has incentives, not obligations.
Education: Shortage of special educators; inclusive schooling uneven.
Certification: Long waits and travel for disability certificates.
Pension adequacy: Central contribution unchanged for years.
Intersection: Women and rural persons with disabilities face compounded exclusion.
""",
        WF="""
Done: Harmonised accessibility guidelines; sign-language centre (2015); UDID; reservation rosters; higher education quota.
Supreme Court (2024): Frame mandatory accessibility rules with consultation.
Act, Section 47: Human-resource development plans; train teachers and officials.
Parliamentary Standing Committee: Fill backlog vacancies; raise pension; disaggregated data in the census.
Procurement: Accessibility as a condition in public purchase of buses, software and buildings.
Private sector: Equal-opportunity policies as the Act requires; incentives for hiring.
""",
        Q="\"The Rights of Persons with Disabilities Act, 2016 changed the law from welfare to rights, but implementation has not kept pace.\" Discuss. (15 marks)",
        STEPS="""
Intro: UNCRPD; social model; Act of 2016.
What changed: 21 categories, higher quotas, accessibility duty, reasonable accommodation, penalties.
Schemes that carry it: ADIP, Accessible India, UDID, scholarships.
Implementation gaps: accessibility deadlines, unfilled posts, data, certification, pensions.
Judicial push: Vikash Kumar (2021), Rajive Raturi (2024).
Way forward: mandatory standards, procurement, teachers, data.
Conclusion: rights need infrastructure.
For 10 marks: three changes, three gaps.
""",
        THESIS="The 2016 Act recognises persons with disabilities as rights-holders; the unfinished task is to make buildings, transport, schools and workplaces comply.",
        ASK="""
Discuss: salient features of the RPwD Act, 2016; wants the rights shift, not a list.
Critically examine: Accessible India Campaign; wants targets against outcomes.
Analyse: reasonable accommodation as a right; wants Vikash Kumar.
Evaluate: employment of persons with disabilities; wants reservation, backlog, private sector.
Comment: medical versus social model of disability; wants policy implications.
""",
        FIGS="""
census-pwd | Persons with disabilities in India (Census 2011) | 2.68 crore; 2.21% of the population; next count in Census 2027 | 2011-03-01 | 2027-06-01 | Registrar General and Census Commissioner
"""))

    n.append(N("sj", "flagship-schemes-education", "Flagship schemes: education",
        "Education: RTE, NEP 2020 and the flagship schemes",
        "India has near-universal enrolment under the RTE Act and Samagra Shiksha; the NEP 2020 shifts the goal to foundational learning, a flexible 5+3+3+4 structure and 50% higher-education enrolment by 2035.",
        ["Right of Children to Free and Compulsory Education Act, 2009; " + CONST + ": Articles 21A, 45, 51A(k)", "National Education Policy, 2020 (Ministry of Education)", "Samagra Shiksha and PM POSHAN scheme guidelines; UDISE+ and All India Survey on Higher Education reports", "Society for Unaided Private Schools of Rajasthan v. Union of India (2012)"],
        R="""
rte | What does the RTE Act guarantee? | Free and compulsory education for ages 6 to 14 in a neighbourhood school; norms for teachers and infrastructure; 25% seats in private unaided schools for disadvantaged children (Section 12(1)(c)). | core
structure | What structure does NEP 2020 propose? | 5+3+3+4: foundational (ages 3 to 8), preparatory (8 to 11), middle (11 to 14), secondary (14 to 18). | core
targets | What are the NEP's enrolment and spending targets? | 100% gross enrolment in school by 2030; 50% in higher education by 2035; public spending of 6% of GDP. | core
nipun | What is NIPUN Bharat? | The 2021 mission for foundational literacy and numeracy by Grade 3, with a 2026-27 target. | dimensions
samagra | What did Samagra Shiksha merge? | Sarva Shiksha Abhiyan, Rashtriya Madhyamik Shiksha Abhiyan and Teacher Education, in 2018; pre-school to Class 12. | dimensions
detention | What happened to the no-detention policy? | The 2019 amendment let States hold examinations in Classes 5 and 8 and detain after a re-test. | value-adds
kothari | Who first recommended 6% of national income for education? | The Kothari Commission (1964-66). | value-adds
""",
        CORE="""
¶ Education is in the **Concurrent List** since the 42nd Amendment (1976). **Article 21A** (86th Amendment, 2002) made elementary education a Fundamental Right; the RTE Act, in force from 1 April 2010, gives it content.
School schemes: Samagra Shiksha, PM POSHAN (school meals), PM SHRI model schools, Kasturba Gandhi Balika Vidyalayas.
Higher education: PM-USHA (earlier RUSA), National Research Foundation (2023 Act), scholarships and PM Vidyalaxmi loans (2024).
Digital: DIKSHA, SWAYAM, PM e-Vidya.
Assessment: National Achievement Survey; PARAKH as the standard-setting body.
""",
        DIM="""
Samagra Shiksha | Integrated funding for school education; infrastructure, teachers, inclusion | Centre-State sharing 60:40 for most States
PM POSHAN | Hot cooked meal for pre-primary to Class 8 in government and aided schools | Renamed from Mid-Day Meal in 2021
NIPUN Bharat | Foundational literacy and numeracy | Target year 2026-27
PM SHRI | Upgrading about 14,500 schools as NEP exemplars | Launched 2022
PM-USHA | Funds State universities and colleges for quality and equity | Successor to RUSA (2013)
Beti Bachao Beti Padhao; KGBVs | Girls' enrolment and retention | Residential schools in educationally backward blocks
National Means-cum-Merit and post-matric scholarships | Financial support to stay in school and college | Direct transfer
""",
        DIMCOLS=SCH,
        VAL="""
Kothari Commission | 1964-66 | Common school system; 6% of national income
National Policy on Education | 1986 (revised 1992) | Operation Blackboard; Navodaya schools
Unni Krishnan v. State of Andhra Pradesh | 1993 | Education up to 14 as part of Article 21
RTE Act | 2009 | Rights-based elementary education
Society for Unaided Private Schools v. Union of India | 2012 | 25% quota upheld; unaided minority schools exempt
Pramati Educational and Cultural Trust v. Union of India | 2014 | RTE does not apply to minority institutions
T. S. R. Subramanian Committee; Kasturirangan Committee | 2016; 2019 | Reports behind the NEP
NEP | 2020 | Structure, multilingualism, multidisciplinary higher education
National Research Foundation Act | 2023 | Research funding body (Anusandhan)
""",
        ISS="""
Learning crisis: Enrolment is high but many children in Class 5 cannot read a Class 2 text; surveys show recovery after the pandemic but low levels.
Teachers: Vacancies, single-teacher schools, non-teaching duties, weak training.
Spending: Combined public expenditure remains well short of 6% of GDP.
Equity: Dropout at secondary level, especially among girls, SC, ST and Muslim children; digital divide.
Federal friction: Disputes over the three-language formula and conditions attached to scheme funds.
Private growth: Low-fee private schools of uncertain quality; the 25% quota unevenly applied.
Higher education: Many small colleges, faculty shortages, thin research output.
""",
        WF="""
Done: NIPUN Bharat; National Curriculum Framework 2023; Academic Bank of Credits; four-year undergraduate option; Vidya Samiksha Kendras.
NEP 2020: Early childhood education for all; school complexes; teacher career ladders; board exam reform.
NEP 2020: Single higher-education regulator with separate verticals for regulation, accreditation, funding and standards.
Kothari and NEP: Raise public spending to 6% of GDP.
Proposal: Extend RTE to ages 3 to 18.
Assessment: Regular, comparable learning data at school level, shared with parents.
""",
        Q="\"The Right to Education Act secured schooling but not learning.\" In this context, examine how the National Education Policy 2020 seeks to address the gap. (15 marks)",
        STEPS="""
Intro: Article 21A; RTE's input norms; near-universal enrolment.
The gap: learning levels, teacher issues, dropout after Class 8.
NEP response: foundational literacy mission, 5+3+3+4 with early childhood, assessment reform, teacher development, multilingual teaching.
Schemes carrying it: Samagra Shiksha, NIPUN Bharat, PM SHRI.
Constraints: finance, federal consensus, capacity of States.
Conclusion: from access to outcomes, if funded and co-owned by States.
For 10 marks: three NEP measures, two constraints.
""",
        THESIS="RTE built schools and filled them; the NEP's test is whether funding, teachers and assessment can turn attendance into learning.",
        ASK="""
Examine: RTE Act's achievements and shortcomings; wants enrolment, norms, learning.
Discuss: key features of NEP 2020; wants structure, language, higher education.
Critically analyse: the three-language formula; wants policy text and States' objections.
Evaluate: foundational literacy and numeracy mission; wants target and evidence.
Comment: public spending on education; wants the 6% norm and actuals.
""",
        CONTESTED="Three-language formula; conditions on central education funds; common entrance tests.",
        FIGS="""
ger-he | Gross enrolment ratio in higher education (AISHE 2021-22) | 28.4%; NEP target 50% by 2035 | 2024-01-25 | 2027-06-01 | Ministry of Education (All India Survey on Higher Education)
literacy | Literacy rate (Census 2011) | 74.04%: male 82.14%, female 65.46% | 2011-03-01 | 2027-06-01 | Registrar General and Census Commissioner
"""))

    n.append(N("sj", "flagship-schemes-health", "Flagship schemes: health",
        "Health: National Health Mission, Ayushman Bharat and disease programmes",
        "The National Health Mission strengthens public facilities and Ayushman Bharat adds primary-care centres and hospital insurance; together with immunisation and disease-elimination programmes they form India's route to universal coverage.",
        ["National Health Mission framework for implementation (Ministry of Health and Family Welfare)", "Ayushman Bharat Pradhan Mantri Jan Arogya Yojana guidelines (National Health Authority)", "National Health Policy, 2017", "Comptroller and Auditor General of India: Performance Audit of Ayushman Bharat PM-JAY (Report 11 of 2023)"],
        R="""
nhm | What are the two sub-missions of the NHM? | National Rural Health Mission (2005) and National Urban Health Mission (2013). | core
four | What are the four pillars of Ayushman Bharat? | Ayushman Arogya Mandirs (primary care), PM-JAY (insurance), Ayushman Bharat Digital Mission (2021), PM-ABHIM (infrastructure, 2021). | core
pmjay | What does PM-JAY cover? | ₹5 lakh per family a year for secondary and tertiary hospital care; cashless and portable; launched 23 September 2018; all citizens aged 70 and above since 2024. | dimensions
asha | Who is an ASHA? | Accredited Social Health Activist: a woman community health volunteer, one per about 1,000 population, paid task-based incentives. | dimensions
jsy | What are JSY and JSSK? | Janani Suraksha Yojana (2005): cash for institutional delivery. Janani Shishu Suraksha Karyakram (2011): free delivery, drugs, diagnostics and transport. | dimensions
indradhanush | What is Mission Indradhanush? | A 2014 drive to reach unvaccinated and partly vaccinated children and pregnant women; intensified rounds since 2017. | dimensions
cag | What did the CAG's 2023 audit of PM-JAY flag? | Invalid and duplicate beneficiary records, claims for patients shown as deceased, uneven empanelment. | value-adds
""",
        CORE="""
¶ Central health schemes work through States because health is a State subject. The design has moved from **vertical disease programmes** to **system strengthening** (NHM) and then to **comprehensive primary care plus purchased hospital care** (Ayushman Bharat).
Funding pattern: 60:40 for most States; 90:10 for north-eastern and Himalayan States.
Delivery chain: ASHA, auxiliary nurse-midwife, community health officer, medical officer.
Purchaser: National Health Authority and State Health Agencies run PM-JAY through trust, insurance or mixed models.
Supply side: New AIIMS under PMSSY; district hospitals upgraded to medical colleges.
""",
        DIM="""
Ayushman Arogya Mandirs | Twelve packages including non-communicable disease screening, at sub-centres and PHCs | Over 1.5 lakh centres operational
PM-JAY | Hospitalisation cover for poor and vulnerable families | Beneficiaries from the 2011 socio-economic census, expanded by States
Reproductive and child health | JSY, JSSK, PMSMA antenatal checks, home-based newborn care | Institutional births 88.6% in NFHS-5
Universal Immunisation Programme | Free vaccines against twelve diseases; U-WIN digital record | Mission Indradhanush
TB elimination | Free diagnosis and drugs; nutrition support by direct transfer | Ni-kshay Poshan Yojana; target year 2025
Jan Aushadhi | Generic medicines at low prices through dedicated stores | Scheme relaunched 2016
Digital and mental health | Health IDs and records; tele-counselling | ABDM (2021); Tele-MANAS (2022)
""",
        DIMCOLS=SCH,
        VAL="""
National Rural Health Mission | 2005 | Architectural correction of rural health
Rashtriya Swasthya Bima Yojana | 2008 | Earlier insurance of ₹30,000; subsumed into PM-JAY
National Health Policy | 2017 | Basis of Ayushman Bharat
PM-JAY | 2018 | Insurance pillar
National Medical Commission Act | 2019 | Regulation of medical education
PM-ABHIM | 2021 | Critical-care blocks and laboratories
National Sickle Cell Anaemia Elimination Mission | 2023 | Screening in tribal areas; target 2047
CAG Report 11 of 2023 | 2023 | Audit findings on PM-JAY
WHO Global TB Report | annual | Source for incidence trend
""",
        ISS="""
Hospital bias: Insurance covers inpatient care while most household spending is on outpatient care and medicines.
Fraud and data quality: Audit found beneficiary and claim irregularities; controls have since been tightened.
Uneven uptake: Some States run their own schemes and joined late or not at all; empanelled hospitals cluster in better-off districts.
Front-line workers: ASHAs lack fixed wages and social security.
Missed elimination dates: TB by 2025 was not achieved; malaria and kala-azar targets continue.
Fragmentation: Many vertical programmes report separately.
Private sector: Package rates disputed; denial of treatment reported.
""",
        WF="""
Done: Extension to the elderly; U-WIN; community health officers; free drugs and diagnostics initiative; anti-fraud analytics.
NHP 2017: Strategic purchasing; primary care as the base.
CAG (2023): Clean beneficiary database; audit claims; grievance redress.
NITI Aayog (2021): Cover the 'missing middle' without any insurance.
Proposal: Bring outpatient care and medicines into the package.
Workforce: Fixed honorarium and benefits for ASHAs; public health cadres.
""",
        Q="Evaluate the contribution of Ayushman Bharat towards universal health coverage in India. (15 marks)",
        STEPS="""
Intro: UHC goal; Ayushman Bharat's four pillars.
Primary-care arm: Arogya Mandirs, screening, continuum of care.
Insurance arm: cover, portability, reduction in catastrophic spending for users.
Gaps: outpatient costs, supply in poor districts, fraud control, missing middle, State participation.
Complementary needs: NHM funding, workforce, regulation.
Conclusion: necessary but not sufficient; primary care decides success.
For 10 marks: one line per pillar, three gaps.
""",
        THESIS="Ayushman Bharat has given poor families hospital cover and a wider primary-care offer; universal coverage still needs outpatient protection and public capacity where the poor live.",
        ASK="""
Evaluate: Ayushman Bharat; wants both arms, evidence and gaps.
Discuss: role of the National Health Mission; wants ASHAs, flexible funds, outcomes.
Critically examine: India's TB elimination strategy; wants target, tools and why it was missed.
Analyse: maternal health schemes and the fall in maternal mortality; wants JSY, JSSK and data.
Comment: role of ASHA workers; wants contribution and conditions of work.
""",
        ANGLE="Scheme design and evaluation; the 'Health for All' sheet covers system gaps.",
        FIGS="""
aam | Ayushman Arogya Mandirs operational | More than 1.7 lakh | 2024-12-31 | 2027-04-30 | Ministry of Health and Family Welfare
tb | TB incidence trend in India | Down about 18% between 2015 and 2023, to roughly 195 per lakh population | 2024-10-29 | 2027-03-31 | WHO Global Tuberculosis Report; Central TB Division
"""))

    n.append(N("sj", "flagship-schemes-minorities-welfare", "Flagship schemes: minorities welfare",
        "Minorities welfare: safeguards, schemes and the equity debate",
        "Minorities have constitutional rights to religion, culture and their own institutions; welfare policy since the Sachar report adds area development, scholarships and skilling, with debate over targeting and recent scheme closures.",
        [CONST + ": Articles 25 to 30, 350A and 350B", "National Commission for Minorities Act, 1992", "Social, Economic and Educational Status of the Muslim Community of India (Sachar Committee Report, 2006)", "Ministry of Minority Affairs: Pradhan Mantri Jan Vikas Karyakram and PM VIKAS guidelines"],
        R="""
arts | Which Articles protect minorities' cultural and educational rights? | Article 29 (conserve language, script, culture) and Article 30 (establish and administer educational institutions). | core
notified | Which are the six notified minority communities? | Muslims, Christians, Sikhs, Buddhists, Parsis (1993) and Jains (2014), under the NCM Act, 1992. | core
sachar | What did the Sachar Committee (2006) find? | Muslims lag on education, formal employment, credit and public services; it proposed an Equal Opportunity Commission and a diversity index. | value-adds
misra | What did the Ranganath Misra Commission (2007) recommend? | 15% of government jobs and educational seats for minorities (10% for Muslims), and delinking Scheduled Caste status from religion. | value-adds
pmjvk | What is PMJVK? | Pradhan Mantri Jan Vikas Karyakram (2018), successor to the 2008 Multi-sectoral Development Programme: schools, hostels, health centres in minority-concentration areas. | dimensions
pai | How is 'minority' determined for Article 30? | State-wise, by population in the State concerned (T. M. A. Pai Foundation, 2002). | value-adds
vikas | What is PM VIKAS? | Pradhan Mantri Virasat Ka Samvardhan: merges Seekho aur Kamao, USTTAD, Nai Manzil, Nai Roshni and Hamari Dharohar for skilling, artisans, women's leadership and education of dropouts. | dimensions
""",
        CORE="""
¶ The Constitution does not define 'minority' but protects **religious and linguistic minorities**. Welfare policy is led by the **Ministry of Minority Affairs** (created 2006).
Rights: Freedom of religion (25 to 28); culture and institutions (29, 30); mother-tongue instruction (350A); Special Officer for Linguistic Minorities (350B).
Institutions: National Commission for Minorities; National Minorities Development and Finance Corporation (1994); Central Waqf Council; Haj Committee.
Policy frame: Prime Minister's New 15-Point Programme (2006): education, employment, living conditions, prevention of communal violence.
Population: About 19% of India in Census 2011.
""",
        DIM="""
PMJVK | Community infrastructure in identified areas | Covers minority-concentration blocks, towns and clusters
Scholarships | Post-matric and merit-cum-means support by direct transfer | Pre-matric limited to Classes 9 and 10 since 2022
PM VIKAS | Skilling, artisan support, women's leadership, education | Converged scheme
NMDFC | Concessional loans for self-employment and education | Through State channelising agencies
Jiyo Parsi | Arresting the decline of the Parsi population | Since 2013-14
Waqf administration | Registration and management of waqf property | Waqf Act 1995, amended and renamed in 2025
Education outreach | Modernisation support to madrasas; minority-institution status body | NCMEI Act 2004
""",
        DIMCOLS=SCH,
        VAL="""
National Commission for Minorities Act | 1992 | Statutory commission
T. M. A. Pai Foundation v. State of Karnataka | 2002 | Minority status State-wise; regulation of aided institutions
Bal Patil v. Union of India | 2005 | Caution against multiplying minority claims
Sachar Committee | 2006 | Evidence base for policy
Ranganath Misra Commission | 2007 | Reservation recommendations
Amitabh Kundu Committee | 2014 | Post-Sachar evaluation: gains modest; diversity index urged
Aligarh Muslim University v. Naresh Agarwal | 2024 | Seven judges: test for minority character; 1967 Azeez Basha ruling overruled
Prime Minister's New 15-Point Programme | 2006 | Earmarking in mainstream schemes
Census | 2011 | Muslims 14.2%, Christians 2.3%, Sikhs 1.7%, Buddhists 0.7%, Jains 0.4%
""",
        ISS="""
Targeting debate: One view holds that deprivation, not religion, should guide welfare and that universal schemes already reach minorities; another cites Sachar's evidence of group-specific gaps.
Scheme closures: Discontinuation of the Maulana Azad National Fellowship and narrowing of pre-matric scholarships in 2022 drew criticism; the Government cited overlap with other schemes and the RTE Act.
Fund use: Under-spending and slow projects in PMJVK.
Data: No recent community-wise socio-economic data.
Representation: Low share in public employment and security forces noted by Sachar.
Waqf reform: The 2025 changes are defended as transparency measures and challenged as interference with Article 26.
Intra-minority inequality: Pasmanda Muslims and Dalit Christians lack Scheduled Caste status.
""",
        WF="""
Done: Direct transfer of scholarships; geo-tagging of PMJVK assets; convergence under PM VIKAS; digitisation of waqf records.
Sachar Committee: Equal Opportunity Commission; diversity index; better access to credit and schools in Muslim-concentration areas.
Kundu Committee: Anti-discrimination law; focus on girls' secondary education.
Proposal: Community-disaggregated data in surveys to target need.
Commission of inquiry (2022): Examine Scheduled Caste status for converts; its report will bear on policy.
Principle: Combine universal schemes with area-based top-ups where gaps persist.
""",
        Q="\"Welfare of minorities in India requires both protection of identity and promotion of equity.\" Discuss with reference to constitutional safeguards and government schemes. (15 marks)",
        STEPS="""
Intro: Articles 29 and 30; no definition of minority; six notified groups.
Identity protection: religion, institutions (T. M. A. Pai; AMU 2024), language.
Equity promotion: Sachar findings; 15-Point Programme; PMJVK, scholarships, PM VIKAS, NMDFC.
Assessment: Kundu review; fund use; scheme closures; data gap.
Debate: targeted versus universal welfare, stated neutrally.
Way forward: Equal Opportunity Commission, data, area approach.
Conclusion: equal citizenship needs both recognition and opportunity.
For 10 marks: two safeguards, three schemes, two issues.
""",
        THESIS="The constitutional scheme protects minority identity; schemes address measurable gaps in education and livelihoods, and their design should follow evidence of deprivation.",
        ASK="""
Discuss: constitutional safeguards for minorities; wants Articles and leading cases.
Evaluate: follow-up to the Sachar Committee; wants schemes and the Kundu review.
Critically examine: area-based development for minorities; wants PMJVK's logic and performance.
Analyse: rights of minority educational institutions; wants Article 30 and regulation limits.
Comment: targeted versus universal welfare; wants both positions and evidence.
""",
        CONTESTED="Targeted welfare for religious minorities; Waqf (Amendment) Act, 2025; scheme closures; Scheduled Caste status for converts.",
        FIGS="""
waqf | Waqf (Amendment) Act, 2025 | In force from April 2025; Supreme Court interim order of September 2025 stayed some provisions | 2025-09-15 | 2027-03-31 | Ministry of Minority Affairs; Supreme Court of India
"""))

    n.append(N("sj", "flagship-schemes-rural-urban-development", "Flagship schemes: rural/urban development",
        "Rural and urban development: the flagship missions",
        "Rural schemes guarantee work, housing, roads, water and sanitation; urban missions fund housing, basic services and city infrastructure. The common tests are saturation, quality of assets and the role given to local bodies.",
        ["Mahatma Gandhi National Rural Employment Guarantee Act, 2005 and the Viksit Bharat-Guarantee for Rozgar and Ajeevika Mission (Gramin) Act, 2025", "Ministry of Rural Development: PMAY-G, PMGSY and DAY-NRLM guidelines", "Ministry of Housing and Urban Affairs: Smart Cities Mission, AMRUT 2.0, PMAY-U 2.0 and SBM-U 2.0 guidelines", "Jal Jeevan Mission operational guidelines (Ministry of Jal Shakti, 2019)"],
        R="""
mgnrega | What did MGNREGA guarantee? | 100 days of unskilled wage work a year to every rural household on demand, within 15 days, or an unemployment allowance; one-third of workers to be women. | dimensions
pmayg | What does PMAY-G provide? | Assistance of ₹1.2 lakh (plains) or ₹1.3 lakh (hilly and difficult areas) for a pucca house with basic amenities; launched 2016. | dimensions
pmgsy | What is PMGSY? | Pradhan Mantri Gram Sadak Yojana (2000): all-weather road connectivity to unconnected habitations; later phases upgrade through routes. | dimensions
jjm | What is the Jal Jeevan Mission's aim? | A functional household tap connection to every rural home at 55 litres per person a day; launched 15 August 2019. | dimensions
sbm | What did Swachh Bharat Mission achieve by 2019? | Rural India declared open-defecation free on 2 October 2019; Phase II aims at 'ODF Plus' with solid and liquid waste management. | dimensions
smart | What was the Smart Cities Mission? | 2015 mission for 100 cities: area-based development and pan-city solutions through special purpose vehicles. | dimensions
svanidhi | What does PM SVANidhi give? | Collateral-free working-capital loans to street vendors in rising tranches, with interest subsidy and digital-payment rewards; launched 2020. | dimensions
""",
        CORE="""
¶ Rural development is largely a **State subject** delivered through panchayats; urban development works through municipalities and State agencies. Union ministries set norms and share costs.
Rural pillars: Wage employment, housing, roads, livelihoods (DAY-NRLM), water and sanitation, social assistance.
Urban pillars: Housing (PMAY-U), basic services (AMRUT), sanitation (SBM-U), mobility (metro, PM-eBus Sewa), livelihoods (DAY-NULM, PM SVANidhi).
Approach: 'Saturation': reach every eligible household.
Settlement pattern: 68.8% rural and 31.2% urban in Census 2011.
""",
        DIM="""
Rural employment guarantee | Demand-driven wage work creating durable assets | MGNREGA 2005; replaced by the 2025 Act with 125 days
PMAY-G | Pucca house with toilet, power, gas through convergence | Beneficiaries from SECC 2011 and Awaas+ lists
PMGSY | Rural roads | Since 25 December 2000
Jal Jeevan Mission | Household tap water; village water committees | Coverage rose from about 17% in 2019
Swachh Bharat Mission | Toilets, behaviour change, waste management | Rural and urban arms
AMRUT and AMRUT 2.0 | Water supply, sewerage, green spaces; water-secure cities | 2015; 2021
PMAY-Urban | Housing for the urban poor and middle class through four verticals | 2015; version 2.0 in 2024
Smart Cities and PM SVANidhi | City projects through SPVs; credit to vendors | 100 cities; vendors under the 2014 Act
""",
        DIMCOLS=SCH,
        VAL="""
Jawaharlal Nehru National Urban Renewal Mission | 2005 | Reform-linked urban funding
MGNREGA | 2005 | Rights-based employment
Socio-Economic and Caste Census | 2011 | Beneficiary base for rural housing
Swachh Bharat Mission | 2014 | Sanitation as a mass movement
Street Vendors Act | 2014 | Legal base for vending rights
Shyama Prasad Mukherji Rurban Mission | 2016 | Urban amenities in rural clusters
Jal Jeevan Mission | 2019 | Tap water
NITI Aayog and CAG evaluations | various | Evidence on asset quality and delays
Rural employment law of 2025 | 2025 | New funding pattern and 125-day guarantee
""",
        ISS="""
Wage delays and budgets: Payments late; allocations run out mid-year; technology-linked attendance and payment exclusions.
Asset quality: Toilets, houses and pipelines built but not always used or functional.
Beneficiary lists: Based on 2011 data; exclusion of newly poor and migrants.
Urban governance: Mission SPVs bypass elected councils; projects concentrated in small areas of cities.
Water sustainability: Taps without reliable source or quality testing.
State share: Higher matching burden strains poorer States; disputes over release of funds.
Rural-urban continuum: Census towns and peri-urban areas fall between schemes.
""",
        WF="""
Done: Geo-tagging of assets; direct wage transfer; social audit units; Swachh Survekshan rankings; Awaas+ survey.
Parliamentary Standing Committee on Rural Development: Timely wages, revision of wage rates, adequate budget.
CAG: Source sustainability and functionality tests for water schemes.
Second ARC and Finance Commissions: Route urban missions through empowered municipalities.
Proposal: An urban employment programme, piloted by several States.
Convergence: Plan housing, water, sanitation and roads together at gram panchayat and ward level.
""",
        Q="\"India's rural and urban development missions have improved access to assets, but sustainability and local ownership remain weak.\" Discuss. (15 marks)",
        STEPS="""
Intro: mission mode and saturation since 2014.
Access gains: toilets, houses, taps, roads, vendor credit, with one figure each.
Sustainability: functionality, source of water, maintenance funds, usage.
Local ownership: panchayats as implementers of central designs; SPVs in cities.
Reforms: untied funds, social audit, source sustainability, empowered local bodies.
Conclusion: assets need institutions to last.
For 10 marks: three gains, three weaknesses.
""",
        THESIS="The missions have closed much of the asset gap; keeping those assets working is a governance task that belongs to funded and accountable local bodies.",
        ASK="""
Discuss: performance of rural employment guarantee; wants entitlements, results, problems.
Evaluate: Jal Jeevan Mission; wants coverage and sustainability.
Critically examine: Smart Cities Mission; wants area-based model and governance critique.
Analyse: housing for all; wants PMAY rural and urban design and gaps.
Comment: Swachh Bharat's shift from ODF to ODF Plus; wants behaviour and waste management.
""",
        FIGS="""
p-vbgramg | Rural employment guarantee now in force | VB-G RAM G Act, 2025: 125 days; replaced MGNREGA from 1 July 2026 | 2026-07-01 | 2027-06-01 | Ministry of Rural Development
jjm-cov | Rural households with tap water under Jal Jeevan Mission | About 15.6 crore of 19.4 crore (around 80%); mission period extended to 2028 | 2025-03-31 | 2027-03-31 | Ministry of Jal Shakti (JJM dashboard)
""",
        ANGLE="Scheme features and evaluation; the Governance sheet 'Local government and governance' covers the role of local bodies."))

    n.append(N("sj", "flagship-schemes-sc-st-welfare", "Flagship schemes: SC/ST welfare",
        "Scheduled Castes and Scheduled Tribes: safeguards, schemes and reservation law",
        "SC and ST welfare combines constitutional protection, reservation, earmarked budgets and targeted schemes for education, livelihoods and habitations; current debates concern sub-classification, creamy layer and delivery in tribal areas.",
        [CONST + ": Articles 15(4), 16(4), 16(4A), 17, 46, 330, 332, 335, 341, 342", "Scheduled Castes and the Scheduled Tribes (Prevention of Atrocities) Act, 1989; Scheduled Tribes and Other Traditional Forest Dwellers (Recognition of Forest Rights) Act, 2006", "State of Punjab v. Davinder Singh (2024); Jarnail Singh v. Lachhmi Narain Gupta (2018)", "Ministry of Social Justice and Empowerment and Ministry of Tribal Affairs: scheme guidelines (PM-AJAY, PM-JANMAN, EMRS)"],
        R="""
lists | Who specifies Scheduled Castes and Scheduled Tribes? | The President by order for each State (Articles 341, 342); only Parliament can add or remove entries. | core
share | What are the SC and ST population shares? | 16.6% and 8.6% in Census 2011. | core
subclass | What did Davinder Singh (2024) hold? | By 6 to 1, States may sub-classify Scheduled Castes for reservation on the basis of data; E. V. Chinnaiah (2004) overruled. | value-adds
promotion | What is the law on reservation in promotion? | Article 16(4A) (77th Amendment); Nagaraj (2006) and Jarnail Singh (2018) require data on inadequate representation and apply the creamy-layer test. | value-adds
pmajay | What is PM-AJAY? | Pradhan Mantri Anusuchit Jaati Abhyuday Yojana (2021-22): merges the Adarsh Gram scheme, special central assistance and hostels for SC-majority villages and households. | dimensions
janman | What is PM-JANMAN? | A 2023 mission of about ₹24,000 crore for 75 Particularly Vulnerable Tribal Groups: housing, roads, water, health, education, livelihoods. | dimensions
emrs | What are EMRS? | Eklavya Model Residential Schools for ST students in Classes 6 to 12, one in every block with over 50% ST population and at least 20,000 tribal persons. | dimensions
""",
        CORE="""
¶ The Constitution treats caste disability and tribal isolation as **historic injustices** to be remedied by protection, representation and development (Article 46).
Protection: Article 17; Protection of Civil Rights Act 1955; Atrocities Act 1989.
Representation: Reserved seats in legislatures (330, 332); posts and promotions (16(4), 16(4A)); education (15(4), 15(5)).
Development: Earmarked plan funds (DAPSC, DAPST); scholarships; finance corporations.
Tribal-specific: Fifth and Sixth Schedules; PESA 1996; Forest Rights Act 2006.
Ministries: Social Justice and Empowerment; Tribal Affairs (1999).
""",
        DIM="""
Post-matric scholarship for SCs | Tuition and maintenance through direct transfer | Funding pattern revised to 60:40 in 2020
PM-AJAY | Infrastructure and income schemes in SC-majority villages | Converged scheme
Stand-Up India | Bank loans of ₹10 lakh to ₹1 crore for SC, ST and women entrepreneurs | Launched 2016
NAMASTE | Mechanised sanitation and rehabilitation of sewer and septic-tank workers | 2023
EMRS | Quality residential schooling for tribal children | Target of 740 schools
Van Dhan and MSP for minor forest produce | Value addition and price support through TRIFED | 2018; 2013
PM-JANMAN and Dharti Aaba Abhiyan | Saturation of services in PVTG and tribal-majority villages | 2023; 2024
""",
        DIMCOLS=SCH,
        VAL="""
Poona Pact | 1932 | Reserved seats in place of separate electorates
Indra Sawhney v. Union of India | 1992 | 50% ceiling; no reservation in promotion (reversed by the 77th Amendment)
M. Nagaraj v. Union of India | 2006 | Conditions for reservation in promotion
Jarnail Singh v. Lachhmi Narain Gupta | 2018 | Creamy layer applies to SC and ST in promotion; no need to prove backwardness again
State of Punjab v. Davinder Singh | 2024 | Sub-classification allowed
Forest Rights Act | 2006 | Recognises individual and community rights
Xaxa Committee | 2014 | Tribal socio-economic status; land alienation and displacement
Atrocities Act amendment (Section 18A) | 2018 | Restored immediate arrest after the 2018 ruling; upheld in 2020
Janjatiya Gaurav Divas | 2021 | 15 November, Birsa Munda's birth anniversary
""",
        ISS="""
Sub-classification: Supporters say benefits are cornered by a few castes; opponents say it fragments a constitutional category and needs caste data.
Creamy layer for SC and ST: Four judges in 2024 favoured it; the Union Government has said it will not apply it to SC and ST reservation.
Atrocities: Rising reported cases, low conviction, pressure on victims.
Fund diversion: Earmarked funds shown under general schemes.
Tribal displacement: Mining and dams; slow recognition of community forest rights.
Education quality: Hostels and residential schools short of teachers.
Backlog: Reserved posts unfilled, especially in higher grades and faculty positions.
""",
        WF="""
Done: Scholarship reforms; venture capital fund for SC entrepreneurs; tribal health and sickle-cell mission; exclusive special courts.
Supreme Court (2024): Sub-classification must rest on quantifiable data and cannot reserve all seats for one sub-group.
Xaxa Committee: Gram Sabha consent for land acquisition; stop alienation; strengthen Tribes Advisory Councils.
Parliamentary committees: Statutory backing for earmarked budgets; fill backlog posts.
NCSC and NCST: Speedy trial and relief under the Atrocities Act.
Census 2027: Caste enumeration to inform classification and targeting.
""",
        Q="Discuss the implications of the Supreme Court's 2024 ruling permitting sub-classification of Scheduled Castes for reservation policy. (15 marks)",
        STEPS="""
Intro: Article 341 lists; Chinnaiah (2004) to Davinder Singh (2024).
Holding: SCs are not a homogeneous class; States may sub-classify with data; limits set by the Court.
Arguments for: substantive equality within the group; evidence from State commissions.
Arguments against: unity of the category, political misuse, data gaps, Article 341's presidential list.
Creamy-layer observations and the Government's response.
Implications: State commissions, caste data from the census, litigation.
Conclusion: equality within equality, if evidence-led.
For 10 marks: holding, two arguments each side, one implication.
""",
        THESIS="Sub-classification extends the logic of reservation to inequality within the beneficiary group; its legitimacy will rest on sound data and restraint in use.",
        ASK="""
Discuss: sub-classification of Scheduled Castes; wants the ruling, both views, next steps.
Critically examine: reservation in promotion; wants Articles and the Nagaraj-Jarnail Singh tests.
Evaluate: schemes for PVTGs; wants PM-JANMAN's design and challenges.
Analyse: implementation of the Forest Rights Act; wants community rights and rejection rates.
Comment: earmarked budgeting for SCs and STs; wants history and diversion problem.
""",
        PRE="pre-pol-reservation-of-seats-and-representation", ANGLE="Welfare schemes and reservation debates; the Prelims note covers reserved seats in legislatures.",
        CONTESTED="Sub-classification and creamy layer for SCs and STs; reservation policy."))
    return n
