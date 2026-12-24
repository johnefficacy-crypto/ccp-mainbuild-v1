"""UPSC Mains GS2 notes, part 1: Indian Constitution (12 notes)."""
from part0_helpers import *

NCERT11 = "NCERT Class XI, Indian Constitution at Work"


def build():
    n = []

    n.append(N("con", "historical-evolution", "Historical evolution",
        "Historical evolution of the Constitution: colonial Acts to the Constituent Assembly",
        "The Constitution grew out of 175 years of colonial statutes and a nationalist counter-tradition; it kept the 1935 administrative frame but changed its source of authority to the people.",
        [CONST + ": Preamble; Articles 393 to 395", "Government of India Acts, 1919 and 1935; Indian Independence Act, 1947", "Constituent Assembly Debates (Lok Sabha Secretariat), especially 13 December 1946 and 25 November 1949", NCERT11 + ", chapter 1"],
        R="""
first-central | Which Act first created a central executive and a Supreme Court in British India? | The Regulating Act, 1773: Governor-General of Bengal with a council of four; Supreme Court at Calcutta, 1774. | core
separate-electorate | Which Act introduced separate electorates? | The Indian Councils Act, 1909 (Morley-Minto), for Muslims; extended to other groups in 1919 and 1935. | dimensions
dyarchy | Where did dyarchy operate under the 1919 and 1935 Acts? | 1919: in the provinces (reserved and transferred subjects). 1935: proposed at the Centre, never implemented; provinces got autonomy. | dimensions
objectives | Who moved the Objectives Resolution and when? | Jawaharlal Nehru on 13 December 1946; adopted 22 January 1947; it became the basis of the Preamble. | core
time-taken | How long did the Constituent Assembly take? | 2 years, 11 months and 18 days: 9 December 1946 to 26 November 1949; in force 26 January 1950. | core
austin | How did Granville Austin describe the Constitution? | As 'first and foremost a social document', made through consensus and accommodation. | value-adds
borrowed | What did the Constitution take from the 1935 Act? | Federal scheme with three lists, office of Governor, emergency provisions, public service commissions, much administrative detail. | dimensions
""",
        CORE="""
¶ Two streams meet in the Constitution: **British statutes** that built the institutions (legislatures, federation, courts, services) and the **national movement** that supplied the values (adult franchise, rights, social justice, secular citizenship).
Company phase (1773-1857): Regulating Act 1773, Pitt's India Act 1784, Charter Acts 1813, 1833 and 1853: centralisation and the first legislative council.
Crown phase (1858-1947): Government of India Act 1858; Councils Acts 1861, 1892, 1909; Government of India Acts 1919 and 1935.
Demand for an assembly: M. N. Roy (1934); Congress (1935); conceded in the August Offer 1940 and the Cabinet Mission Plan 1946.
Making: first sitting **9 December 1946**; Drafting Committee under B. R. Ambedkar (29 August 1947); adopted **26 November 1949**.
Original text: 395 Articles, 22 Parts, 8 Schedules.
""",
        DIM="""
Regulating Act 1773 | First parliamentary control over the Company; Governor-General of Bengal | Supreme Court at Calcutta (1774)
Charter Act 1833 | Governor-General of India; legislative centralisation; Law Member | Macaulay's Law Commission followed
Charter Act 1853 | Legislative council separated from the executive; open competition for the civil service | Seed of a parliament and a merit service
Councils Act 1861 | Indians nominated as non-officials; portfolio system; ordinance power | Ordinance power survives in Article 123
Act of 1909 | Elected element enlarged; separate electorates | Communal representation entered the law
Act of 1919 | Provincial dyarchy; bicameral Centre; direct elections on a narrow franchise | Preamble promised 'responsible government'
Act of 1935 | Federation, provincial autonomy, three lists, Federal Court (1937) | Largest single source of the 1950 text
Independence Act 1947 | Ended British paramountcy; Assembly became sovereign and also the legislature | Section 8
""",
        DIMCOLS=["Milestone", "What it added", "Legacy"],
        VAL="""
Nehru Report | 1928 | First Indian draft: dominion status, fundamental rights, joint electorates
Karachi Resolution | 1931 | Rights and economic programme; ancestor of Parts III and IV
Objectives Resolution | 1946 | Sovereignty of the people, justice, safeguards for minorities
B. N. Rau | 1946-49 | Constitutional Adviser; prepared the first draft from comparative study
Ambedkar's closing speech | 25 Nov 1949 | 'Grammar of anarchy'; political democracy needs social democracy
Granville Austin | 1966 | 'Social document'; consensus and accommodation as method
Ivor Jennings | 1953 | Criticism: too long, too rigid, a 'lawyers' paradise'
Kesavananda Bharati v. State of Kerala | 1973 | Court read the founding values as unamendable basic structure
""",
        ISS="""
Colonial continuity: Much of the 1935 Act's administrative scheme was carried over, including emergency and ordinance powers.
Representativeness: The Assembly was elected indirectly by provincial legislatures chosen on a restricted franchise, not by adult suffrage.
Dominance: Critics noted one-party dominance and the weight of lawyers; defenders point to committees that included opponents.
Borrowing: Called a 'bag of borrowings'; Ambedkar replied that fundamental ideas of constitutions are no one's patent.
Length and detail: Administrative provisions were written in because democratic conventions were untested.
Partition's shadow: Fear of disintegration produced a strong Centre and single citizenship.
""",
        WF="""
Done, franchise: Article 326 gave universal adult suffrage at one stroke, a break from every colonial Act.
Done, source of authority: Article 395 repealed the 1947 and 1935 Acts so that the Constitution rests on 'We, the people'.
Done, living document: Article 368 and judicial review allow adaptation; over a hundred amendments since 1951.
Ambedkar (1949): Hold to constitutional methods, avoid hero-worship, and build social democracy.
NCRWC (2002): Recommended reforms within the existing framework, not a new constitution.
Second ARC: Shed colonial administrative habits through citizen-centric rules.
""",
        Q="\"The Constitution of India is a product of both colonial constitutional development and the national movement.\" Discuss. (15 marks)",
        STEPS="""
Intro: adopted 26 November 1949 after nearly three years; two inheritances.
Colonial stream: 1861 to 1935; federation, lists, Governor, services, ordinance power.
Nationalist stream: Nehru Report 1928, Karachi 1931, Objectives Resolution 1946: franchise, rights, welfare.
Where the break lies: popular sovereignty (Article 395), adult suffrage (Article 326), justiciable rights, abolition of separate electorates.
Criticism and reply: 'borrowed' and 'unrepresentative' versus Ambedkar and Austin.
Conclusion: institutions inherited, purpose transformed.
For 10 marks: merge criticism into the conclusion; keep three Acts only.
""",
        THESIS="The machinery is largely that of 1935, but its authority, franchise and goals come from the freedom struggle, which is why continuity of form did not mean continuity of purpose.",
        ASK="""
Discuss: colonial legacy in the Constitution; wants specific provisions traced to specific Acts.
Critically examine: 'the Constituent Assembly was not representative'; wants the franchise fact and the counter-argument.
Analyse: influence of the Government of India Act, 1935; wants federal scheme and emergency powers, plus what was rejected.
Comment: Ambedkar's three warnings of 25 November 1949; wants present-day relevance.
Evaluate: the Constitution as a 'living document'; wants amendment and interpretation as the two routes.
""",
        PRE="pre-pol-making-of-the-constitution", ANGLE="Legacy and critique of the making; the Prelims note holds committees, dates and membership."))

    n.append(N("con", "preamble", "Preamble",
        "Preamble: status, values and its use in interpretation",
        "The Preamble is part of the Constitution, amendable short of its basic features, not a source of power or enforceable rights, but the key courts use to read every other provision.",
        [CONST + ": Preamble (as amended by the Forty-second Amendment Act, 1976)", "Kesavananda Bharati v. State of Kerala (1973); S. R. Bommai v. Union of India (1994)", "Constituent Assembly Debates: Objectives Resolution, 13 December 1946", NCERT11 + ", chapter 10"],
        R="""
source | What is the Preamble based on? | The Objectives Resolution moved by Nehru on 13 December 1946 and adopted on 22 January 1947. | core
date | Which date does the Preamble carry? | 26 November 1949, the date of adoption, not 26 January 1950. | core
amended | How often has the Preamble been amended, and what was added? | Once, by the 42nd Amendment, 1976: 'socialist', 'secular' and 'integrity'. | core
berubari | What did the Berubari opinion (1960) hold? | The Preamble is a key to the makers' minds but not a part of the Constitution. | value-adds
kesavananda | How did Kesavananda Bharati (1973) change that? | The Preamble is part of the Constitution and can be amended, but not its basic features. | value-adds
enforce | Is the Preamble enforceable in court? | No. It confers no power and no right; it guides interpretation where the text is ambiguous. | core
order | In what order does the Preamble list its aims? | Justice (social, economic, political), Liberty, Equality, Fraternity. | dimensions
""",
        CORE="""
¶ The Preamble states the **source of authority** (the people), the **nature of the State** (sovereign, socialist, secular, democratic, republic), its **objectives** (justice, liberty, equality, fraternity) and the **date of adoption**.
Status: Part of the Constitution (Kesavananda, 1973; LIC of India, 1995).
Amendability: Under Article 368, subject to the basic structure; amended once, in 1976.
Legal force: Neither a source of power nor a limit on it; non-justiciable.
Use: Aid to interpretation; the values it names recur in the list of basic features.
Borrowed language: Form from the United States; liberty, equality, fraternity from France; justice (social, economic, political) from the Russian Revolution.
""",
        DIM="""
Sovereign | No external authority; free to cede or acquire territory | Membership of the Commonwealth (1949) does not qualify it
Socialist | Democratic socialism: mixed economy, reduction of inequality | Articles 38, 39(b) and (c)
Secular | No State religion; equal respect and equal distance | Articles 25 to 28; Bommai (1994)
Democratic republic | Elected head of State; political equality | Articles 54, 326
Justice | Social, economic, political: the order signals priority | Parts III and IV together
Fraternity | Dignity of the individual; unity and integrity of the Nation | Article 51A(e); Ambedkar's 'social democracy'
""",
        DIMCOLS=["Term", "Meaning accepted by courts", "Anchor"],
        VAL="""
Objectives Resolution | 1946 | Origin of the text
In re Berubari Union | 1960 | Preamble not part of the Constitution; cannot override clear provisions
Kesavananda Bharati v. State of Kerala | 1973 | Part of the Constitution; basic structure drawn from it
Forty-second Amendment | 1976 | Added socialist, secular, integrity
S. R. Bommai v. Union of India | 1994 | Secularism is a basic feature
LIC of India v. Consumer Education and Research Centre | 1995 | Reaffirmed: integral part of the Constitution
Balram Singh v. Union of India | 2024 | Challenge to the 1976 insertions dismissed
Ambedkar, 25 November 1949 | 1949 | Liberty, equality and fraternity as a 'union of trinity'
""",
        ISS="""
Insertion during the Emergency: 'Socialist' and 'secular' were added in 1976 when the opposition was in detention; critics question the process, defenders say the values were always implicit.
Meaning of socialist: Liberalisation since 1991 raises the question of what the word now requires; the Court reads it as welfare and equality of opportunity, not State ownership.
Meaning of secular: Equal respect for all religions versus strict separation; both readings appear in judgments.
Retrospective date: The amended text still carries the 1949 date, which some call an anomaly.
Non-enforceability: Aspirations such as economic justice depend on Part IV and legislation.
Fraternity neglected: The least litigated value, though social division is the commonest threat to the others.
""",
        WF="""
Supreme Court (2024): Declined to reopen the 1976 insertions; Parliament's amending power extends to the Preamble.
Supreme Court (1994): States acting against secularism may face action under Article 356.
NCRWC (2002): No change to the Preamble recommended.
Constitutional morality: Use the Preamble's values as the test in rights cases, as in recent equality and privacy rulings.
Civic education: Reading of the Preamble in schools and on Constitution Day (26 November, observed since 2015).
Legislative practice: Statements of objects of welfare laws can cite the Preamble's aims to guide interpretation.
""",
        Q="\"The Preamble is the identity card of the Constitution.\" Discuss its significance and legal status. (15 marks)",
        STEPS="""
Intro: quote the phrase (N. A. Palkhivala); source in the Objectives Resolution.
What it contains: authority, nature of State, objectives, date.
Legal status: Berubari (1960) to Kesavananda (1973) to LIC (1995).
Significance: interpretive key; source of basic features such as secularism (Bommai).
Limits: no power, no enforceable right; depends on Parts III and IV.
Debate: the 1976 insertions and the 2024 ruling.
Conclusion: a statement of purpose that disciplines interpretation.
For 10 marks: drop the debate head.
""",
        THESIS="The Preamble binds no one directly, yet it shapes everything, because courts treat its values as the purpose against which laws and amendments are measured.",
        ASK="""
Discuss: significance of the Preamble; wants content, status and use, each with a case.
Examine: whether the Preamble can be amended; wants Kesavananda and the 42nd Amendment.
Critically analyse: relevance of 'socialist' after 1991; wants the judicial reading and both views.
Explain: fraternity as a constitutional value; wants Ambedkar and dignity jurisprudence.
Comment: 'secular' was implicit before 1976; wants Articles 25 to 28 and Bommai.
""",
        PRE="pre-pol-philosophy-of-the-constitution", ANGLE="Legal status and debates; the Prelims note holds the salient features list.",
        CONTESTED="Insertion of 'socialist' and 'secular' in 1976; meaning of secularism."))

    n.append(N("con", "fundamental-rights", "Fundamental Rights",
        "Fundamental Rights: scope, restrictions and expanding interpretation",
        "Part III limits State power through six groups of justiciable rights; since 1978 the Court has read Articles 14, 19 and 21 together, widening rights while Parliament keeps power to restrict them reasonably.",
        [CONST + ": Part III, Articles 12 to 35", "Maneka Gandhi v. Union of India (1978); K. S. Puttaswamy v. Union of India (2017)", NCERT11 + ", chapter 2", "National Commission to Review the Working of the Constitution, Report (2002), chapter 3"],
        R="""
groups | Name the six groups of Fundamental Rights. | Equality (14-18), freedom (19-22), against exploitation (23-24), religion (25-28), cultural and educational (29-30), constitutional remedies (32). | core
state | Against whom do Fundamental Rights run? | Mainly the 'State' under Article 12; Articles 15(2), 17, 23 and 24 also bind private persons. | core
art13 | What does Article 13 do? | Makes laws inconsistent with Part III void to that extent: the textual basis of judicial review. | core
golden | What is the 'golden triangle'? | Articles 14, 19 and 21 read together: a law restricting liberty must be just, fair and reasonable (Maneka Gandhi, 1978). | value-adds
suspend | Which rights cannot be suspended during an Emergency? | Articles 20 and 21, after the 44th Amendment, 1978 (Article 359). | dimensions
privacy | Which case made privacy a fundamental right? | K. S. Puttaswamy (2017), nine judges, unanimous; tests of legality, legitimate aim and proportionality. | value-adds
citizens | Which rights are for citizens only? | Articles 15, 16, 19, 29 and 30. | core
""",
        CORE="""
¶ Fundamental Rights are **justiciable limits on the State**, enforceable directly in the Supreme Court under **Article 32**, which Ambedkar called the 'heart and soul' of the Constitution.
Anchor: Part III, Articles 12 to 35; inspired by the US Bill of Rights.
Not absolute: Each freedom in Article 19(1) has listed grounds of reasonable restriction in 19(2) to (6).
Amendable: Under Article 368, but not so as to damage the basic structure (1973).
Property: Removed from Part III by the 44th Amendment, 1978; now Article 300A.
Added: Article 21A, education for ages 6 to 14 (86th Amendment, 2002).
""",
        DIM="""
Equality | Article 14 forbids arbitrariness, not only discrimination | E. P. Royappa (1974); reservation within Articles 15 and 16
Liberty | 'Procedure established by law' now means fair procedure | Maneka Gandhi (1978)
Dignity | Article 21 covers livelihood, health, shelter, privacy, environment | Puttaswamy (2017)
Expression | Vague or overbroad curbs on speech are void | Shreya Singhal (2015), Section 66A struck down
Religion | Individual freedom subject to public order, morality, health and other rights | Articles 25 and 26
Emergency | Article 19 suspended automatically in war emergencies; 20 and 21 never | Articles 358, 359
Horizontal reach | Some rights bind private actors | Articles 15(2), 17, 23, 24
""",
        VAL="""
A. K. Gopalan v. State of Madras | 1950 | Early view: each right a separate code; later overruled
Maneka Gandhi v. Union of India | 1978 | Golden triangle; due process read into Article 21
Kesavananda Bharati v. State of Kerala | 1973 | Rights amendable, basic structure not
K. S. Puttaswamy v. Union of India | 2017 | Privacy; proportionality test
Navtej Singh Johar v. Union of India | 2018 | Constitutional morality over social morality; Section 377 read down
Forty-fourth Amendment | 1978 | Property out of Part III; Articles 20 and 21 made non-suspendable
Eighty-sixth Amendment | 2002 | Article 21A; RTE Act 2009
103rd Amendment | 2019 | 10% reservation for economically weaker sections; upheld in 2022
Digital Personal Data Protection Act | 2023 | Statutory follow-up to the privacy ruling
""",
        ISS="""
Preventive detention: Article 22 permits detention without trial; a peacetime power rare in democracies.
Broad restrictions: Grounds such as 'public order' and 'sovereignty and integrity' support sedition-type and internet-shutdown laws.
Undertrials: Long pre-trial custody under special statutes tests Article 21's promise of speedy trial.
Rights in conflict: Free speech versus reputation, religion versus gender equality, privacy versus transparency.
Access: Enforcement depends on reaching a constitutional court; pendency blunts the remedy.
Non-State power: Platforms and employers affect speech and privacy but are mostly outside Article 12.
Socio-economic gap: Formal equality coexists with caste and gender disadvantage.
""",
        WF="""
Supreme Court (2020): Indefinite internet suspension is impermissible; orders must be published and proportionate (Anuradha Bhasin).
Supreme Court (2022): Sedition proceedings under Section 124A kept in abeyance pending review.
Law Commission, 267th Report (2017): Define and penalise hate speech narrowly.
NCRWC (2002): Add explicit rights against torture and to privacy, and narrow preventive detention.
Legislature: Rights-giving statutes (RTE 2009, Rights of Persons with Disabilities Act 2016, Transgender Persons Act 2019).
Proportionality: Apply the four-part test consistently to every restriction.
""",
        Q="\"The scope of Article 21 has been widened to make it a reservoir of rights.\" Examine, and assess the limits of this approach. (15 marks)",
        STEPS="""
Intro: text of Article 21; Gopalan's narrow reading.
Turn: Maneka Gandhi (1978), fair procedure, link with Articles 14 and 19.
Expansion: livelihood, health, education (now 21A), environment, privacy (2017), dignity (2018).
Effect: Directive Principles made enforceable through Article 21.
Limits: unenforced declarations, judicial policy-making, resource constraints, continuing preventive detention.
Conclusion: expansion needs legislation and budgets to become real.
For 10 marks: give three expansions and two limits.
""",
        THESIS="Reading liberty with equality and dignity turned Article 21 into the main vehicle for unenumerated rights, but declarations bite only where statutes and budgets follow.",
        ASK="""
Examine: expansion of Article 21; wants the cases in sequence and a limit.
Discuss: reasonable restrictions on free speech; wants Article 19(2) grounds and the proportionality test.
Critically analyse: preventive detention in a democracy; wants Article 22 safeguards and misuse data sparingly.
Comment: constitutional morality; wants Navtej Johar and the objection that it is undefined.
Analyse: privacy after Puttaswamy; wants the three tests and the 2023 data law.
""",
        PRE=["pre-pol-fundamental-rights", "pre-pol-right-to-life-and-personal-liberty"], ANGLE="Interpretive trends and conflicts; the Prelims notes hold the article-by-article list."))

    n.append(N("con", "directive-principles", "Directive Principles of State Policy",
        "Directive Principles: the welfare agenda, its implementation and limits",
        "Part IV is non-justiciable but 'fundamental in the governance of the country'; it has been implemented through legislation and through Article 21, yet uneven State capacity keeps many directives unmet.",
        [CONST + ": Part IV, Articles 36 to 51", "Constituent Assembly Debates, November 1948 (Ambedkar on Directive Principles)", "National Commission to Review the Working of the Constitution, Report (2002)", NCERT11 + ", chapter 2"],
        R="""
art37 | What does Article 37 say? | Directive Principles are not enforceable by any court but are fundamental in governance, and the State has a duty to apply them in making laws. | core
source | Where were the Directive Principles borrowed from? | The Irish Constitution of 1937; the form also follows the 'Instrument of Instructions' of the 1935 Act. | core
added42 | Which directives did the 42nd Amendment add? | Articles 39A (legal aid), 43A (workers' participation), 48A (environment), and a recast 39(f) on children. | value-adds
art45 | How did the 86th Amendment change Article 45? | It now covers early childhood care and education up to age six; ages 6 to 14 moved to Article 21A. | value-adds
art43b | Which directive is the newest? | Article 43B on cooperative societies, added by the 97th Amendment, 2011. | value-adds
art44 | What does Article 44 direct? | The State shall endeavour to secure a uniform civil code throughout the territory of India. | issues
art40 | Which directive led to the 73rd Amendment? | Article 40: organisation of village panchayats as units of self-government. | dimensions
""",
        CORE="""
¶ Directive Principles are **instructions to the State** on social and economic policy. Ambedkar called them a 'novel feature': governments answer for them **to the electorate**, not to courts.
Anchor: Part IV, Articles 36 to 51; 'State' has the Article 12 meaning.
Common grouping: Socialistic (38, 39, 39A, 41, 42, 43, 43A, 47), Gandhian (40, 43, 43B, 46, 47, 48), liberal-intellectual (44, 45, 48, 48A, 49, 50, 51).
Outside Part IV: Article 335 (claims of SCs and STs to services), 350A (mother-tongue instruction), 351 (Hindi).
Protected laws: Article 31C shields laws giving effect to Article 39(b) and (c) from challenge under Articles 14 and 19.
""",
        DIM="""
Welfare State | Minimise inequalities in income, status and opportunity | Article 38(2), added by the 44th Amendment
Economic democracy | Ownership of material resources to serve the common good | Article 39(b), (c); bank nationalisation, land reform
Labour | Living wage, humane conditions, maternity relief | Articles 42, 43; Code on Wages 2019
Local democracy | Village panchayats | Article 40; 73rd Amendment 1992
Health and nutrition | Raise nutrition and public health as a primary duty | Article 47; National Food Security Act 2013
Justice system | Free legal aid; judiciary separate from executive | Articles 39A, 50; Legal Services Authorities Act 1987
Foreign policy | International peace, respect for treaty obligations | Article 51
""",
        VAL="""
Irish Constitution | 1937 | Source; originally from the Spanish Republic's constitution
B. N. Rau | 1947 | Proposed dividing rights into justiciable and non-justiciable
State of Madras v. Champakam Dorairajan | 1951 | Directives subordinate to Fundamental Rights
Kesavananda Bharati v. State of Kerala | 1973 | Parts III and IV are complementary
Minerva Mills v. Union of India | 1980 | Balance between the two Parts is a basic feature
Unni Krishnan v. State of Andhra Pradesh | 1993 | Article 45 read into Article 21: education up to 14
MGNREGA | 2005 | Article 41, right to work, given statutory form
Ninety-seventh Amendment | 2011 | Article 43B, cooperatives
Uttarakhand Uniform Civil Code Act | 2024 | First State law made under the Article 44 direction since the Constitution began
""",
        ISS="""
No sanction: Non-implementation has no legal consequence; K. T. Shah called them 'a cheque payable when able'.
Resource constraint: Most directives need money; States with weak revenue lag.
Vagueness: Terms like 'living wage' and 'common good' leave wide discretion.
Federal strain: Many subjects are in the State List but Central schemes drive spending.
Uniform civil code: Supporters cite gender justice and national integration; opponents cite Article 25, minority and tribal customary law; the 21st Law Commission (2018) called it 'neither necessary nor desirable at this stage'.
Prohibition and cow protection: Articles 47 and 48 raise livelihood and personal-liberty objections.
Outdated balance: Critics from both left and right question the mix of Gandhian and socialist aims.
""",
        WF="""
Done, by statute: RTE 2009, NFSA 2013, MGNREGA 2005 and its 2025 successor, Maternity Benefit (Amendment) Act 2017, Legal Services Authorities Act 1987.
Done, by amendment: 73rd and 74th (Article 40), 86th (Articles 21A and 45), 97th (Article 43B).
Done, by courts: Directives used to give content to Article 21 and to judge reasonableness of restrictions.
NCRWC (2002): A body to review implementation periodically; rename Part IV 'Directive Principles of State Policy and Action'.
NCRWC (2002): Report to Parliament on progress towards the right to work, health, food, education.
Fiscal: Outcome budgeting linked to specific directives.
""",
        Q="\"Directive Principles are not mere pious declarations.\" Evaluate with reference to their implementation since 1950. (15 marks)",
        STEPS="""
Intro: Article 37; Ambedkar's 'instrument of instructions'.
Legislative record: land reform, panchayats, legal aid, MGNREGA, NFSA, RTE.
Constitutional record: amendments adding 39A, 43A, 43B, 48A, 21A.
Judicial record: read into Article 21; balance as basic structure (Minerva Mills).
Gaps: Article 44, Article 47 nutrition outcomes, living wage, equal pay.
Conclusion: political and judicial enforcement has made them operative, though unevenly.
For 10 marks: one example per record, two gaps.
""",
        THESIS="Though unenforceable, the Directive Principles have set the agenda of legislation and constitutional interpretation, and their real weakness is fiscal and administrative, not legal.",
        ASK="""
Evaluate: implementation of Directive Principles; wants laws matched to articles.
Discuss: relevance in a liberalised economy; wants Article 39 versus market reforms.
Critically examine: uniform civil code; wants Article 44, Law Commission 2018 and both sides.
Analyse: should some directives be made justiciable; wants RTE as precedent and the capacity objection.
Comment: Gandhian principles today; wants panchayats, cooperatives, cottage industry.
""",
        PRE="pre-pol-directive-principles-and-fundamental-duties", ANGLE="Implementation record and debates; the Prelims note lists each article.",
        CONTESTED="Uniform civil code (Article 44); prohibition and cow protection.",
        FIGS="""
p-mgnrega | Statute now giving effect to the Article 41 work guarantee | VB-G RAM G Act, 2025 (125 days), which replaced MGNREGA, 2005; in force 1 July 2026 | 2026-07-01 | 2027-06-01 | Ministry of Rural Development
"""))

    n.append(N("con", "fundamental-duties", "Fundamental Duties",
        "Fundamental Duties: Article 51A, enforceability and relevance",
        "The eleven duties in Article 51A are non-justiciable reminders to citizens; courts use them to interpret laws and uphold restrictions, and Parliament may enforce them only through ordinary legislation.",
        [CONST + ": Part IVA, Article 51A (Forty-second and Eighty-sixth Amendment Acts)", "Report of the Sardar Swaran Singh Committee (1976)", "Report of the Justice J. S. Verma Committee on Operationalisation of Fundamental Duties (1999)", "AIIMS Students' Union v. AIIMS (2001)"],
        R="""
added | When and how were the Fundamental Duties added? | By the 42nd Amendment, 1976, inserting Part IVA and Article 51A, on the Swaran Singh Committee's recommendation. | core
count | How many duties are there? | Eleven: ten from 1976 and one, 51A(k), added by the 86th Amendment, 2002. | core
eleventh | What is the eleventh duty? | A parent or guardian must provide opportunities for education to a child between six and fourteen years. | core
source | Which constitution inspired them? | That of the former USSR. | core
who | To whom do the duties apply? | Citizens only; they do not extend to foreigners. | core
verma | What did the Verma Committee (1999) find? | Laws already exist to enforce several duties; the need is awareness and operationalisation, not new law. | value-adds
dropped | Which Swaran Singh proposals were rejected? | Penalty for non-observance, a bar on challenging such penalty, and a duty to pay taxes. | value-adds
""",
        CORE="""
¶ Fundamental Duties are **moral and civic obligations of citizens** placed in the Constitution during the Emergency to balance the emphasis on rights. The original Constitution had none.
Anchor: Part IVA, Article 51A (a) to (k).
Nature: Non-justiciable; no direct sanction; some are also legal duties under statutes.
Content: Respect the Constitution, flag and anthem; cherish the freedom struggle; uphold sovereignty and unity; defend the country; promote harmony and renounce practices derogatory to women; value composite culture; protect the environment; develop scientific temper; safeguard public property; strive for excellence; educate children.
Enforcement route: Parliament may legislate; a law giving effect to a duty is likely to pass the reasonableness test.
""",
        DIM="""
Constitutional | Complement to Part III: rights and duties are correlative | Gandhi's view that rights flow from duties well performed
Legal | Used as an interpretive aid and to uphold restrictions | AIIMS Students' Union (2001)
Environmental | Article 51A(g) read with 48A and 21 | Basis of much environmental jurisprudence
Civic | Scientific temper and spirit of inquiry | Article 51A(h); unique among constitutions
Social | Harmony beyond religious, linguistic, regional diversities; dignity of women | Article 51A(e)
Educational | Parental duty mirrors Article 21A | 86th Amendment 2002
""",
        VAL="""
Swaran Singh Committee | 1976 | Recommended eight duties; ten enacted
Forty-second Amendment | 1976 | Part IVA inserted
Bijoe Emmanuel v. State of Kerala | 1986 | Standing respectfully without singing the anthem does not violate the duty
AIIMS Students' Union v. AIIMS | 2001 | Duties are as important as rights; guide interpretation
Verma Committee | 1999 | Listed existing laws; urged school curricula and public campaigns
Ranganath Mishra v. Union of India | 2003 | Court asked the Centre to act on the Verma report
Eighty-sixth Amendment | 2002 | Added 51A(k)
Prevention of Insults to National Honour Act | 1971 | Statutory enforcement of 51A(a)
Prevention of Damage to Public Property Act | 1984 | Statutory enforcement of 51A(i)
NCRWC | 2002 | Proposed duties to vote, pay taxes and foster a spirit of family values
""",
        ISS="""
Vagueness: 'Noble ideals', 'composite culture' and 'scientific temper' resist legal definition.
Incomplete list: No duty to vote, pay taxes or practise family planning, though the committee considered some.
Origin: Inserted during the Emergency without wide debate; critics saw a move to discipline citizens.
Placement: Appended after Part IV, which some argue reduced their stature compared with rights.
Risk of misuse: Enforcement by vigilantes or through coercive rules can cut into Articles 19 and 21.
Low awareness: Few citizens can name the duties; curricular coverage is thin.
""",
        WF="""
Done: Statutes on national honour, public property, wildlife (1972), forests (1980) and civil rights (1955) enforce particular duties.
Done: Constitution Day (26 November) and citizens' duties campaigns since 2015 and 2019.
Verma Committee: Teach duties in schools and teacher training; sensitise public servants.
NCRWC (2002): Add duties to vote and pay taxes; create a watchdog for implementation.
Courts: Continue to use duties as a guide, not as a ground to curtail rights without a law.
Principle: Persuasion and example before compulsion; the State must itself observe the duties.
""",
        Q="\"Rights and duties are two sides of the same coin.\" In this light, examine the significance of Fundamental Duties and the case for making them enforceable. (15 marks)",
        STEPS="""
Intro: Article 51A, 1976; eleven duties; Soviet inspiration.
Significance: balance to rights, interpretive aid (AIIMS 2001), environment and scientific temper.
Existing enforcement: named statutes of 1971, 1972, 1984.
Case for enforceability: civic discipline, public property, environment.
Case against: vagueness, coercion, Bijoe Emmanuel on conscience, Emergency origin.
Way forward: Verma Committee's operationalisation through education.
Conclusion: internalised duties sustain rights better than penalised ones.
For 10 marks: merge the two 'case' heads.
""",
        THESIS="Duties matter as the civic culture that makes rights workable; selective statutory enforcement and education serve that end better than blanket justiciability.",
        ASK="""
Examine: significance of Fundamental Duties; wants interpretive use with a case.
Discuss: should the duties be made legally enforceable; wants both sides and the Verma Committee.
Comment: scientific temper as a constitutional duty; wants 51A(h) and present relevance.
Analyse: relation between Fundamental Rights and Duties; wants correlativity without subordinating rights.
Evaluate: adequacy of the list; wants the NCRWC additions and the Swaran Singh omissions.
""",
        PRE="pre-pol-directive-principles-and-fundamental-duties", ANGLE="Enforceability debate; the Prelims note lists the eleven duties."))

    n.append(N("con", "fundamental-rights-vs-dpsps", "Fundamental Rights vs DPSPs",
        "Fundamental Rights versus Directive Principles: from conflict to harmony",
        "The Court first ranked Fundamental Rights above Directive Principles, Parliament reversed that by amendment, and since Minerva Mills (1980) the balance between Parts III and IV is itself a basic feature.",
        [CONST + ": Articles 13, 31C, 37 and 368", "State of Madras v. Champakam Dorairajan (1951); Kesavananda Bharati v. State of Kerala (1973)", "Minerva Mills v. Union of India (1980)", "Property Owners Association v. State of Maharashtra (2024)"],
        R="""
champakam | What did Champakam Dorairajan (1951) hold? | Directive Principles must conform to and run subsidiary to Fundamental Rights; a communal quota order was struck down. | dimensions
first-am | What was Parliament's response in 1951? | The First Amendment added Article 15(4) for backward classes and Articles 31A and 31B with the Ninth Schedule. | dimensions
art31c | What did the 25th Amendment (1971) insert? | Article 31C: laws giving effect to Article 39(b) and (c) cannot be challenged under Articles 14, 19 and 31. | dimensions
kesav | What happened to Article 31C in Kesavananda Bharati? | The protection was upheld; the clause barring judicial review of whether a law serves the directive was struck down. | dimensions
minerva | What did Minerva Mills (1980) decide? | Extending Article 31C to all Directive Principles (42nd Amendment) was void; harmony between Parts III and IV is basic structure. | dimensions
doctrine | Which doctrine governs conflicts today? | Harmonious construction: read both so that each has effect; rights prevail only if conflict is irreconcilable, except under Article 31C. | core
property | What did the nine-judge bench hold in 2024 on Article 39(b)? | Not every private property is a 'material resource of the community'; it depends on the resource's nature and scarcity. | value-adds
""",
        CORE="""
¶ Part III restrains the State; Part IV directs it. Conflict arises when a law made to pursue a directive (land reform, reservation, nationalisation) restricts a right (equality, property, trade).
Textual tilt: Article 13 voids laws against Part III; Article 37 makes Part IV unenforceable.
Present position: Rights prevail over directives generally, but laws under **Article 39(b) and (c)** are immune from Articles 14 and 19 by **Article 31C**.
Method: Harmonious construction; directives define what restrictions are 'reasonable'.
Granville Austin: The two Parts are together the 'conscience of the Constitution'.
""",
        DIM="""
1951 | Champakam Dorairajan: rights supreme | First Amendment: Articles 15(4), 31A, 31B
1967 | Golaknath: Parliament cannot amend Part III | 24th and 25th Amendments, 1971
1973 | Kesavananda Bharati: amendable short of basic structure; first part of 31C valid | Judicial review preserved
1976 | 42nd Amendment: Article 31C widened to all directives | Directives placed above Articles 14 and 19
1980 | Minerva Mills: widening struck down; balance is a basic feature | Back to the 1973 position
1993 onward | Directives read into Article 21 | Unni Krishnan; Article 21A in 2002
2024 | Property Owners Association: limits on Article 39(b) | Article 31C as upheld in 1973 remains in force
""",
        DIMCOLS=["Year", "What happened", "Result"],
        VAL="""
Champakam Dorairajan | 1951 | Starting point: directives subsidiary
Golaknath v. State of Punjab | 1967 | High-water mark of rights supremacy
Kesavananda Bharati | 1973 | Complementarity; basic structure
Minerva Mills | 1980 | 'Harmony and balance' as basic feature
Property Owners Association v. State of Maharashtra | 2024 | Reading of 'material resources of the community'
Ninth Schedule | 1951 | Device to shield land-reform laws; open to basic-structure review for laws added after 24 April 1973
Forty-fourth Amendment | 1978 | Removed property from Part III, easing the main conflict
Justice Chandrachud in Minerva Mills | 1980 | Parts III and IV are 'two wheels of a chariot'
""",
        ISS="""
Residual hierarchy: Two directives enjoy Article 31C's shield while the rest do not; the basis for the distinction is historical.
Judicial legislation: Reading directives into Article 21 lets courts order spending priorities.
Label abuse: A law may claim to serve Article 39(b) to escape equality review; courts check only the nexus.
Property after 2024: The earlier wide reading (Justice Krishna Iyer's view in Ranganatha Reddy) no longer holds; redistribution laws face closer scrutiny.
Reservation: Equality of opportunity versus Article 46 remains the most litigated interface.
Uneven enforcement: Civil-political rights have remedies; socio-economic directives depend on budgets.
""",
        WF="""
Settled law: Apply harmonious construction first; resort to hierarchy only on irreconcilable conflict.
Supreme Court (1980): Neither Part may be given absolute primacy.
Legislative route: Convert mature directives into statutory rights with grievance redress (RTE, NFSA).
Proportionality: Test restrictions on rights for a legitimate directive aim, necessity and balance.
NCRWC (2002): Periodic review of directive implementation to reduce reliance on litigation.
Fiscal backing: Finance Commission and State budgets to fund justiciable social rights.
""",
        Q="Trace the changing relationship between Fundamental Rights and Directive Principles, and state the present constitutional position. (15 marks)",
        STEPS="""
Intro: Articles 13 and 37; source of tension.
Phase 1, rights supreme: Champakam (1951), Golaknath (1967).
Phase 2, Parliament's assertion: 25th Amendment and Article 31C; 42nd Amendment.
Phase 3, balance: Kesavananda (1973), Minerva Mills (1980).
Phase 4, integration: directives read into Article 21; 2024 ruling on Article 39(b).
Present position in two lines.
Conclusion: 'two wheels of a chariot'.
For 10 marks: one case per phase; drop phase 4 detail.
""",
        THESIS="What began as hierarchy has become balance: rights are the means and directives the ends, and neither can be amended or interpreted so as to destroy the other.",
        ASK="""
Trace: evolution of the relationship; wants cases and amendments in order.
Critically examine: primacy of Directive Principles under the 42nd Amendment; wants Minerva Mills reasoning.
Discuss: Article 31C today; wants what survives and the 2024 ruling.
Analyse: harmonious construction; wants an example where a directive justified a restriction.
Comment: 'conscience of the Constitution'; wants Austin and the complementarity thesis.
""",
        PRE="pre-pol-judicial-review-and-basic-structure", ANGLE="Only the rights-directives line of cases; basic structure doctrine itself is in the Prelims note.",
        SVGB=flow("phases", [("1951", "rights first"), ("1971-76", "directives raised"), ("1973", "basic structure"), ("1980", "balance"), ("1993-", "read together")],
                  "Five boxes in sequence showing the phases of the relationship from 1951 to the present.",
                  "Draw this timeline in the answer: hierarchy, reversal by amendment, then balance.")))

    n.append(N("con", "amendment-process", "Amendment process",
        "Amendment of the Constitution: Article 368 and the limits on it",
        "Article 368 lets Parliament amend any provision by special majority, with State ratification for federal provisions, but not so as to alter the basic structure identified by the Supreme Court in 1973.",
        [CONST + ": Article 368; Articles 4, 169 and 239A", "Kesavananda Bharati v. State of Kerala (1973); Minerva Mills v. Union of India (1980)", "Constitution (Twenty-fourth Amendment) Act, 1971", "National Commission to Review the Working of the Constitution, Report (2002)"],
        R="""
majority | What is the 'special majority' of Article 368? | A majority of the total membership of each House and two-thirds of members present and voting. | core
ratify | Which amendments need ratification by States? | Those touching the President's election, extent of executive power, higher judiciary, legislative lists, States' representation in Parliament and Article 368 itself: by half the State legislatures. | core
joint | Is a joint sitting possible on an amendment Bill? | No. Each House must pass it separately; Article 108 does not apply. | core
assent | Can the President withhold assent to an amendment Bill? | No. The 24th Amendment, 1971 made assent obligatory. | core
simple | Name changes made by simple majority outside Article 368. | New States and boundaries (Articles 2 to 4), Legislative Councils (169), Second, Fifth and Sixth Schedules, citizenship law. | dimensions
kesav | What limit did Kesavananda Bharati (1973) impose? | Parliament may amend any part but cannot damage the basic structure; decided 7 to 6 by thirteen judges. | value-adds
cutoff | What date did Waman Rao (1981) fix? | 24 April 1973: Ninth Schedule laws and amendments after that date are open to basic-structure review. | value-adds
""",
        CORE="""
¶ The procedure is **neither as rigid as the American nor as flexible as the British**: Nehru wanted a Constitution that could grow, Ambedkar one that a bare majority could not rewrite.
Anchor: Part XX, Article 368; power described as 'constituent power' since 1971.
Initiation: Only in Parliament, either House, by a minister or private member; no prior presidential recommendation.
States: Cannot initiate (except a resolution on a Legislative Council under Article 169); no time limit for ratification.
Assent: Mandatory; no veto, no return.
Limit: Basic structure, a judicial doctrine, not in the text.
""",
        DIM="""
Simple majority | Provisions the text itself says are not amendments under Article 368 | Articles 4(2), 169(3), 239A(2)
Special majority | Most provisions, including Parts III and IV | Article 368(2)
Special majority plus ratification | Federal provisions listed in the proviso | 101st Amendment (GST) was ratified by States
Substantive limit | Basic structure: supremacy of the Constitution, secularism, federalism, judicial review, free elections | Kesavananda (1973), Indira Gandhi v. Raj Narain (1975)
Procedural limit | Ratification is mandatory where the proviso applies | Kihoto Hollohan (1992); Union of India v. Rajendra Shah (2021)
Federal balance | Rajya Sabha's equal power protects States in the amending process | No joint sitting
""",
        VAL="""
Shankari Prasad v. Union of India | 1951 | Amendment is not 'law' under Article 13; Part III amendable
Golaknath v. State of Punjab | 1967 | Reversed that view prospectively
Twenty-fourth Amendment | 1971 | Restored Parliament's power; assent made compulsory
Kesavananda Bharati v. State of Kerala | 1973 | Basic structure doctrine
Minerva Mills v. Union of India | 1980 | Limited amending power is itself a basic feature; clauses (4) and (5) of Article 368 void
I. R. Coelho v. State of Tamil Nadu | 2007 | Ninth Schedule not immune from basic-structure review
Ninety-ninth Amendment (NJAC) | 2014 | Struck down in 2015 for damaging judicial independence
Forty-second Amendment | 1976 | The 'mini-Constitution': widest single revision
""",
        ISS="""
Undefined limit: The basic structure has no fixed list; critics say it transfers the last word from Parliament to unelected judges.
Counter-view: Supporters call it the safeguard that stopped permanent rule by amendment during 1975-77.
States' weak role: No power to initiate; ratification needed only for a narrow class; no special majority required in State legislatures.
No deliberation rule: No mandatory committee stage or waiting period; some amendments passed within days.
Frequency: Over a hundred amendments suggest ordinary policy is written into the Constitution.
Deadlock: With no joint sitting, a determined Rajya Sabha can block an amendment.
""",
        WF="""
Done: The 44th Amendment (1978) reversed the excesses of the 42nd and added safeguards on emergency.
Supreme Court: Review is confined to basic features; ordinary wisdom of an amendment is not examined.
NCRWC (2002): Amendment Bills should go to a parliamentary committee and be published for public debate.
Sarkaria Commission (1988): Consult States before amendments affecting them.
Proposals: Time limit for State ratification; referendum is not part of Indian practice.
""",
        Q="\"The amending power under Article 368 is wide but not unlimited.\" Examine with reference to the basic structure doctrine. (15 marks)",
        STEPS="""
Intro: Article 368; three procedures.
Width: any provision, including Part III (24th Amendment; Kesavananda).
Procedural limits: special majority, ratification (Kihoto Hollohan), no joint sitting.
Substantive limit: basic structure; Minerva Mills, Coelho, NJAC (2015).
Debate: democratic objection versus anti-majoritarian safeguard.
Conclusion: flexibility with an unamendable core.
For 10 marks: drop procedural detail; keep three cases.
""",
        THESIS="Parliament holds constituent power but as a creature of the Constitution: it can change the text extensively yet cannot use the amending power to destroy the document's identity.",
        ASK="""
Examine: limits on the amending power; wants procedural and substantive limits separately.
Critically analyse: basic structure as judicial overreach; wants both views with 1975-77 as evidence.
Discuss: role of States in amendment; wants the proviso and its narrowness.
Compare: amendment in India and the United States; wants rigidity, ratification by three-fourths of States there.
Comment: frequent amendments weaken constitutional stability; wants count, reasons and a counterpoint.
""",
        PRE="pre-pol-constitutional-amendment-procedure", ANGLE="Limits and critique; the Prelims note holds the list of provisions under each procedure.",
        CONTESTED="Whether the basic structure doctrine is legitimate judicial review or overreach.",
        FIGS="""
p-latest | Latest Constitution Amendment Act in force | 106th Amendment Act, 2023 (women's reservation) | 2023-09-28 | 2027-03-31 | Legislative Department, Ministry of Law and Justice
p-132 | Constitution (132nd Amendment) Bill, 2026 | Now the Constitution (107th Amendment) Act, 2026: ratified by 14 States; in force 12 December 2026 | 2026-12-12 | 2027-03-31 | Lok Sabha Secretariat
""",
        SVGB=flow("procedure", [("Introduce", "either House"), ("Each House", "special majority"), ("States", "half, if federal"), ("President", "must assent")],
                  "Four boxes in a row: introduction in either House, special majority in each House, ratification by half the States for federal provisions, compulsory assent.",
                  "The whole procedure in four steps; the third applies only to provisions in the proviso to Article 368(2).")))

    n.append(N("con", "citizenship", "Citizenship",
        "Citizenship: constitutional scheme, the 1955 Act and current debates",
        "The Constitution fixed citizenship only as on 26 January 1950 and left the rest to Parliament; the shift from birth to descent since 1986 and the 2019 amendment are the core of today's debate.",
        [CONST + ": Part II, Articles 5 to 11", "Citizenship Act, 1955, as amended in 1986, 2003, 2005, 2015 and 2019", "Sarbananda Sonowal v. Union of India (2005); In re Section 6A of the Citizenship Act (2024)", "Citizenship (Amendment) Rules, 2024 (Ministry of Home Affairs)"],
        R="""
art11 | Which Article empowers Parliament to regulate citizenship? | Article 11; the Citizenship Act, 1955 was made under it. | core
modes | What are the five modes of acquiring citizenship under the 1955 Act? | Birth, descent, registration, naturalisation and incorporation of territory. | core
loss | How is citizenship lost? | Renunciation, termination (on voluntarily acquiring another citizenship) and deprivation by the Government. | core
birth | How has citizenship by birth narrowed? | Unconditional until 1 July 1987; then one parent must be Indian; from 3 December 2004 the other must not be an illegal migrant. | dimensions
caa | What does the 2019 amendment provide? | Hindus, Sikhs, Buddhists, Jains, Parsis and Christians from Afghanistan, Bangladesh and Pakistan who entered by 31 December 2014 are not 'illegal migrants'; naturalisation in five years. | dimensions
s6a | What is Section 6A? | The Assam Accord provision (1985): cut-off dates of 1 January 1966 and 25 March 1971; upheld by the Supreme Court in 2024. | value-adds
oci | Is OCI dual citizenship? | No. Article 9 bars dual citizenship; an Overseas Citizen of India cardholder has no vote and cannot hold constitutional office. | core
""",
        CORE="""
¶ India has **single citizenship**. Part II dealt only with who was a citizen **at the commencement** (domicile, migrants from Pakistan, persons abroad); everything after is statutory.
Anchor: Articles 5 to 11; Citizenship Act, 1955.
Principle: Began as **jus soli** (birth on the soil); now largely **jus sanguinis** (descent).
Illegal migrant: Defined in 2003 as a foreigner who entered without valid documents or overstayed; barred from registration and naturalisation.
Citizens-only rights: Articles 15, 16, 19, 29, 30; the vote; eligibility for constitutional offices.
OCI: Sections 7A to 7D (2005; merged with PIO card in 2015).
""",
        DIM="""
Constitutional | Parliament has plenary power, but laws must satisfy Article 14 | Article 14 applies to 'any person'
Historical | Partition migration fixed the first rules; the Assam movement (1979-85) the next | Assam Accord, 15 August 1985
Legal change | Birthright narrowed in 1986 and 2003 | Sections 3 and 2(1)(b)
2019 amendment | Religion-and-country-based relaxation; Sixth Schedule and Inner Line areas excluded | Section 6B; rules notified 11 March 2024
Federal | Citizenship is a Union subject, but identification affects States unevenly | Entry 17, Union List
Humanitarian | India is not party to the 1951 Refugee Convention; no refugee law | Policy by executive order under foreigners law
Security and demography | Irregular migration in the North-East | Sarbananda Sonowal (2005) on Article 355
""",
        VAL="""
Citizenship Act | 1955 | Parent statute
Assam Accord and Section 6A | 1985 | Special regime for Assam
Citizenship (Amendment) Act | 2003 | 'Illegal migrant'; Section 14A on a National Register of Indian Citizens
Sarbananda Sonowal v. Union of India | 2005 | IMDT Act struck down; large-scale migration termed 'external aggression'
NRC in Assam | 2019 | Final list of 31 August 2019 excluded about 19 lakh applicants
Citizenship (Amendment) Act | 2019 | Six communities, three countries, cut-off 31 December 2014
In re Section 6A | 2024 | Upheld 4 to 1; fraternity cannot be read to exclude
Joint Parliamentary Committee on the 2016 Bill | 2019 | Background report to the 2019 Act
""",
        ISS="""
Article 14 challenge: Petitioners argue religion cannot be a basis of classification and that Ahmadiyyas, Rohingya and Sri Lankan Tamils are left out; the Government's stated position is that the Act addresses persecuted minorities of three theocratic neighbours and takes away no Indian's citizenship.
North-East: Concern that regularising migrants dilutes the Assam Accord and indigenous identity.
Documentation: The poor, women and the displaced struggle to prove birth and descent.
Statelessness: Persons declared foreigners whom no country accepts face indefinite detention.
No refugee framework: Ad hoc treatment of different groups.
NRC and NPR: Federal disagreement over a nationwide register.
""",
        WF="""
Pending: Challenges to the 2019 Act are before the Supreme Court; the rules have operated since March 2024.
Supreme Court (2024): Complete the identification process under Section 6A under its supervision.
Done: Online applications under the 2024 rules; long-term visas for specified groups.
Proposal: A refugee and asylum law with a non-discriminatory determination procedure.
Proposal: Strengthen civil registration (Registration of Births and Deaths (Amendment) Act, 2023) so that proof does not depend on old documents.
""",
        Q="Examine the constitutional issues raised by the Citizenship (Amendment) Act, 2019. (15 marks)",
        STEPS="""
Intro: Article 11 power; what the 2019 Act changes.
Arguments for validity: reasonable classification (persecuted minorities, three countries), Parliament's plenary power, no deprivation of existing citizens.
Arguments against: Article 14 and secularism, under-inclusion, link with a register.
Federal and regional angle: Assam Accord, Section 6A ruling (2024), exclusions for Sixth Schedule areas.
Status: rules of March 2024; matter sub judice.
Conclusion: the test is whether the classification bears a rational nexus with a legitimate object.
For 10 marks: two arguments per side and the status line.
""",
        THESIS="The 2019 Act turns on whether a religion-and-country classification meant to protect persecuted minorities satisfies Article 14, a question the Supreme Court has yet to answer.",
        ASK="""
Examine: constitutional validity of the 2019 amendment; wants both sides tied to Article 14 tests.
Discuss: shift from jus soli to jus sanguinis; wants the 1986 and 2003 dates and reasons.
Analyse: Section 6A and the Assam Accord; wants the cut-off dates and the 2024 ruling.
Comment: need for a refugee law; wants India's non-party status and present practice.
Evaluate: case for dual citizenship; wants Article 9, OCI as the compromise.
""",
        PRE="pre-pol-citizenship-and-domicile", ANGLE="Constitutional debate; the Prelims note holds Articles 5 to 11 and the modes in detail.",
        CONTESTED="Citizenship (Amendment) Act, 2019; NRC; Section 6A.",
        FIGS="""
p-caa | Status of challenges to the Citizenship (Amendment) Act, 2019 | Rules notified 11 March 2024; petitions pending in the Supreme Court | 2024-03-11 | 2027-06-01 | Ministry of Home Affairs; Supreme Court of India
p-ifa | Immigration and Foreigners Act, 2025 | In force 1 September 2025; replaces four older laws including the Foreigners Act, 1946 | 2025-09-01 | 2027-06-01 | Ministry of Home Affairs
"""))

    n.append(N("con", "separation-of-powers", "Separation of powers",
        "Separation of powers: functional separation with checks and balances",
        "India separates functions, not persons: the executive sits in the legislature, but each organ is barred from taking over another's essential function, a principle the Court treats as basic structure.",
        [CONST + ": Articles 50, 53, 121, 122, 123, 211, 212 and 361", "Rai Sahib Ram Jawaya Kapur v. State of Punjab (1955); Indira Nehru Gandhi v. Raj Narain (1975)", "Divisional Manager, Aravali Golf Club v. Chander Hass (2007)", NCERT11 + ", chapters 4 to 6"],
        R="""
art50 | Which Article expressly mentions separation? | Article 50, a Directive Principle: separate the judiciary from the executive in the public services of the State. | core
ramjawaya | What did Ram Jawaya Kapur (1955) hold? | The Constitution has not recognised the doctrine in its absolute rigidity, but no organ may assume functions that essentially belong to another. | value-adds
arts | Which Articles keep courts and legislatures out of each other's working? | Articles 121 and 211 bar legislative discussion of judges' conduct; Articles 122 and 212 bar courts from questioning legislative procedure. | core
basic | When was separation of powers called a basic feature? | Kesavananda Bharati (1973) and Indira Gandhi v. Raj Narain (1975), where Parliament's attempt to decide an election dispute was struck down. | value-adds
ordinance | Which executive power is legislative in nature? | Ordinances under Articles 123 and 213; D. C. Wadhwa (1986) called repeated re-promulgation a fraud on the Constitution. | dimensions
montesquieu | Who formulated the doctrine and where? | Montesquieu, in The Spirit of the Laws (1748). | core
aravali | What caution did Aravali Golf Club (2007) give? | Judges must know their limits and must not run the government; judicial restraint is the corollary of separation. | value-adds
""",
        CORE="""
¶ The doctrine holds that making, executing and adjudicating law should lie with different organs so that power checks power. India follows the **parliamentary model**: fusion of executive and legislature, an independent judiciary, and **checks and balances** throughout.
Legislature over executive: Collective responsibility (Article 75(3)), questions, budget, no-confidence.
Executive in legislation: Ordinances, delegated legislation, summoning and dissolving the House.
Judiciary over both: Judicial review (Articles 13, 32, 226); basic structure.
Others over judiciary: Appointment by the President; removal by Parliament (Article 124(4)); power to legislate to change the basis of a judgment.
""",
        DIM="""
Constitutional text | No general vesting clause for legislative or judicial power, unlike the United States | Only executive power is vested (Articles 53, 154)
Legislature and judiciary | Mutual non-interference | Articles 121, 122, 211, 212; privileges versus review (Raja Ram Pal, 2007)
Executive and judiciary | Appointments are the main friction | Collegium since 1993; NJAC struck down 2015
Executive and legislature | Fusion; the anti-defection law strengthens the executive | Tenth Schedule, 1985
Delegated legislation | Policy must be laid down by the legislature; essential functions cannot be delegated | In re Delhi Laws Act (1951)
Tribunalisation | Judicial functions moved to bodies under executive control | Madras Bar Association rulings, 2014 to 2021
Judicial activism | Public interest litigation extends courts into policy | Vishaka guidelines (1997)
""",
        VAL="""
Montesquieu | 1748 | Origin of the doctrine
In re Delhi Laws Act | 1951 | Limits of delegation
Ram Jawaya Kapur v. State of Punjab | 1955 | Functional, not rigid, separation
Indira Gandhi v. Raj Narain | 1975 | Legislature cannot adjudicate; basic structure
Aravali Golf Club v. Chander Hass | 2007 | Judicial restraint
Supreme Court Advocates-on-Record Association v. Union of India | 2015 | NJAC void; judicial primacy in appointments
Tribunals Reforms Act | 2021 | Re-enacted provisions earlier struck down: test case of legislative override
Law Commission, 14th Report | 1958 | Separation of judiciary from executive at the district level
""",
        ISS="""
Judicial overreach: Critics cite court-monitored investigations, policy directions and bans; defenders say courts act when the other organs default on rights.
Executive dominance: Party discipline and the anti-defection law reduce legislative scrutiny; fewer Bills go to committees.
Ordinance route: Re-promulgation bypasses the legislature (Krishna Kumar Singh, 2017).
Appointments stand-off: Delay in acting on collegium recommendations; opacity of the collegium.
Legislative override: Laws nullifying judgments without removing their basis.
Post-retirement posts: Appointment of judges to executive-controlled bodies raises independence concerns.
Governor and Speaker: Constitutional umpires acting on partisan lines blur the lines further.
""",
        WF="""
Supreme Court: Validating laws must cure the defect found, not merely declare the judgment void.
Supreme Court (2017): Re-promulgation without legislative approval is impermissible; ordinances must be laid before the House.
Second Judges case onward: A revised Memorandum of Procedure for appointments remains unsettled.
NCRWC (2002): A National Judicial Commission with a judicial majority.
Parliament: Refer Bills to committees; fixed minimum sittings.
Judiciary: Self-restraint, reasoned PIL admission standards, cooling-off for post-retirement posts.
""",
        Q="\"The Indian Constitution embodies separation of powers in spirit though not in form.\" Discuss, with reference to recent tensions between the organs. (15 marks)",
        STEPS="""
Intro: Montesquieu; Ram Jawaya Kapur (1955).
Form: fusion of executive and legislature; Articles 50, 121, 122.
Spirit: checks and balances; basic structure (1975).
Tensions: appointments (2015), tribunals law (2021), ordinances, PIL.
Both views on judicial activism and on executive dominance.
Way forward: restraint by each organ; committee scrutiny; settled appointments procedure.
Conclusion: comity, not competition.
For 10 marks: two tensions only.
""",
        THESIS="India rejects watertight compartments but protects each organ's essential function, so the working test is mutual restraint enforced by judicial review and legislative accountability.",
        ASK="""
Discuss: nature of separation of powers in India; wants articles and the 1955 ruling.
Critically examine: judicial activism versus overreach; wants examples on both sides and Aravali Golf Club.
Analyse: ordinance-making power and legislative supremacy; wants Wadhwa and Krishna Kumar Singh.
Comment: tribunals and judicial independence; wants the Madras Bar Association line.
Compare: India and the United States; wants fusion versus strict separation, and vesting clauses.
""",
        PRE="pre-pol-judicial-review-and-basic-structure", ANGLE="Inter-organ friction; the Prelims note covers judicial review doctrine.",
        CONTESTED="Judicial activism versus overreach; collegium versus NJAC."))

    n.append(N("con", "union-and-states", "Union and states",
        "Union and States: the federal design and its working",
        "India is an indestructible Union of destructible States with a federal distribution of powers and a unitary tilt; the working balance now turns on fiscal transfers, the Governor's role and cooperative institutions.",
        [CONST + ": Articles 1 to 4; Part XI (Articles 245 to 263); Part XII; Seventh Schedule", "Commission on Centre-State Relations (Sarkaria), Report (1988); Commission on Centre-State Relations (Punchhi), Report (2010)", "S. R. Bommai v. Union of India (1994)", "Finance Commission reports (Fifteenth, 2020; Sixteenth, 2025)"],
        R="""
art1 | How does Article 1 describe India? | 'India, that is Bharat, shall be a Union of States': not the result of an agreement, and no State may secede. | core
lists | How are legislative powers divided? | Three lists in the Seventh Schedule (Article 246); residuary power with Parliament (Article 248). | core
override | When can Parliament legislate on a State subject? | Rajya Sabha resolution (249), Emergency (250), consent of two or more States (252), treaties (253), President's Rule (356). | dimensions
bommai | What did S. R. Bommai (1994) settle? | Federalism is basic structure; Article 356 proclamations are reviewable; majority is tested on the floor of the House. | value-adds
sarkaria | What were the two Centre-State commissions? | Sarkaria (set up 1983, reported 1988) and Punchhi (set up 2007, reported 2010). | value-adds
isc | Under which Article is the Inter-State Council set up? | Article 263; established in 1990 on the Sarkaria Commission's recommendation. | way-forward
wheare | How did K. C. Wheare describe India? | 'Quasi-federal': a unitary State with subsidiary federal features. | core
""",
        CORE="""
¶ The Constitution never uses the word 'federation'. It creates a **dual polity** with a written division of powers and an independent judiciary, but equips the Union to act for unity and uniform standards.
Federal features: Two governments, written and supreme Constitution, three lists, bicameralism, independent courts.
Unitary tilt: Article 3, single citizenship, All-India Services, Governor appointed by the President, emergency powers, integrated judiciary and audit.
Labels: 'Quasi-federal' (Wheare); 'cooperative federalism' (Granville Austin); 'bargaining federalism' (Morris-Jones).
Asymmetry: Articles 371 to 371J; Fifth and Sixth Schedules; Union Territories with legislatures.
""",
        DIM="""
Legislative | Union law prevails on Concurrent subjects | Article 254; education, forests moved to the Concurrent List in 1976
Administrative | States must comply with Union laws and directions | Articles 256, 257, 365; All-India Services (312)
Financial | Vertical imbalance: States spend more than they raise | Articles 270, 275, 280, 293; GST Council (279A)
Emergency | Union can assume a State's government | Article 356, limited by Bommai (1994)
Governor | Reservation of Bills and discretion in government formation | Articles 163, 200, 201
Territorial | Parliament can redraw States by ordinary law after seeking the State's views | Article 3; Jammu and Kashmir reorganised 2019
Cooperative forums | Deliberation between governments | Inter-State Council, Zonal Councils (1956 Act), NITI Aayog Governing Council
""",
        VAL="""
State of West Bengal v. Union of India | 1963 | States are not sovereign; Union can acquire State property
Rajamannar Committee (Tamil Nadu) | 1971 | State's demand for autonomy; abolition of Article 356
Sarkaria Commission | 1988 | Article 356 as last resort; Governor to be a detached figure
S. R. Bommai v. Union of India | 1994 | Limits on President's Rule
Punchhi Commission | 2010 | Fixed tenure and impeachment-like removal for Governors; time limit on Bills
Government of NCT of Delhi v. Union of India | 2018, 2023 | Elected government's primacy outside reserved subjects
Fourteenth Finance Commission | 2015 | Devolution raised from 32% to 42%
Mineral Area Development Authority v. SAIL | 2024 | States' power to tax mineral rights upheld
NITI Aayog | 2015 | Replaced the Planning Commission; cooperative and competitive federalism
""",
        ISS="""
Fiscal squeeze: Cesses and surcharges are outside the divisible pool; GST reduced States' independent taxing power.
Governors: Delay in assent to Bills and in inviting leaders to form governments; States went to court in 2023 to 2025.
Central agencies: States withdrawing general consent to the CBI; disputes over jurisdiction.
Centrally sponsored schemes: Conditional funds in State subjects limit State priorities.
Delimitation: Southern States fear loss of relative weight if seats follow population.
Language and education: Friction over the three-language formula and common entrance tests.
Counter-view: The Union points to national markets, uniform standards and security as reasons for central coordination.
""",
        WF="""
Done: GST Council as a shared decision body; States' share in the divisible pool at 41%.
Sarkaria Commission: Use Article 356 sparingly; consult the Chief Minister on the Governor's appointment.
Punchhi Commission: Governor to decide on Bills within six months; localised emergency under Articles 355 and 356.
Supreme Court (2025): Governors cannot sit on Bills indefinitely; prolonged inaction is open to limited review.
Inter-State Council: Regular meetings and a permanent secretariat with real agenda.
Fiscal: Cap cesses and surcharges; review the Seventh Schedule, as the Fifteenth Finance Commission chairman suggested.
""",
        Q="\"Indian federalism is increasingly marked by both cooperation and confrontation.\" Analyse. (15 marks)",
        STEPS="""
Intro: Article 1; federal form, unitary tilt; Bommai on basic structure.
Cooperation: GST Council, NITI Aayog, Finance Commission devolution, pandemic coordination.
Confrontation: Governors and Bills, cesses, central agencies, delimitation fears.
Why: one-party dominance versus regional governments; fiscal centralisation.
Reform: Sarkaria and Punchhi on Governors and Article 356; Inter-State Council; fiscal fixes.
Conclusion: federalism as a continuing negotiation.
For 10 marks: two examples per side and two reforms.
""",
        THESIS="The constitutional design favours the Union, but its legitimacy depends on institutions of consultation; where those work federalism is cooperative, and where they are bypassed it becomes litigious.",
        ASK="""
Analyse: cooperative versus competitive federalism; wants institutions and an example of each.
Critically examine: the Governor as the Union's agent; wants Articles 163 and 200 and commission views.
Discuss: fiscal federalism after GST; wants cesses, compensation and Finance Commission.
Comment: 'indestructible Union of destructible States'; wants Article 3 and the 2019 reorganisation.
Evaluate: relevance of the Inter-State Council; wants Article 263 and frequency of meetings.
""",
        PRE=["pre-pol-federalism-in-india", "pre-pol-centre-state-relations"], ANGLE="Working of federalism and friction points; the Prelims notes hold the article lists.",
        CONTESTED="Centre-State friction: Governors, fiscal centralisation, delimitation.",
        FIGS="""
p-devolution | States' share in the divisible pool, 2026-27 to 2030-31 | 41% (Sixteenth Finance Commission, chaired by Arvind Panagariya) | 2026-02-01 | 2027-06-01 | Finance Commission of India; Ministry of Finance
p-assent | Supreme Court on timelines for assent under Articles 200 and 201 | No court-fixed timelines or deemed assent; prolonged inaction reviewable (Special Reference 1 of 2025) | 2025-11-20 | 2027-06-01 | Supreme Court of India
"""))

    n.append(N("con", "101st-amendment-gst", "101st Amendment (GST)",
        "101st Amendment: GST and the pooling of fiscal sovereignty",
        "The 101st Amendment gave the Union and States concurrent power to tax goods and services and created the GST Council, trading fiscal autonomy for a common market under shared decision-making.",
        ["Constitution (One Hundred and First Amendment) Act, 2016: Articles 246A, 269A, 279A, 366(12A)", "Central Goods and Services Tax Act, 2017; Goods and Services Tax (Compensation to States) Act, 2017", "Union of India v. Mohit Minerals (2022)", "Fifteenth Finance Commission, Report for 2021-26, chapter on GST"],
        R="""
dates | When was the 101st Amendment assented to and GST launched? | Assent on 8 September 2016; GST came into force on 1 July 2017. | core
art246a | What does Article 246A do? | Gives Parliament and every State legislature power to make GST laws; Parliament alone for inter-State supply. | core
art279a | Who sits on the GST Council? | Union Finance Minister (Chair), Union Minister of State for finance or revenue, and each State's finance or nominated minister. | core
voting | How does the Council decide? | Three-fourths of weighted votes of members present; the Centre has one-third weight, all States together two-thirds; quorum is half the members. | dimensions
outside | What lies outside GST? | Alcohol for human consumption; five petroleum products until the Council recommends a date; electricity. | dimensions
mohit | What did Mohit Minerals (2022) hold? | Council recommendations are not binding on Parliament or States; they have persuasive value in a system of cooperative federalism. | value-adds
compensation | What was the compensation promise? | Five years of compensation to States for revenue loss, assuming 14% annual growth over 2015-16; it ended on 30 June 2022. | dimensions
""",
        CORE="""
¶ GST is a **destination-based, multi-stage tax on supply** with input credit, replacing Central excise, service tax, State VAT, entry tax, octroi and others. It is a **dual GST**: CGST and SGST on intra-State supply, IGST on inter-State supply and imports.
Anchor: 101st Amendment; Articles 246A, 269A, 279A; Article 268A repealed.
Ratification: Needed and obtained from more than half the States, since legislative lists changed.
IGST: Levied and collected by the Union, apportioned on the Council's recommendation (Article 269A).
Council's remit: Rates, exemptions, thresholds, model laws, special provisions for hill and north-eastern States.
""",
        DIM="""
Federal | States gave up origin-based taxes; the Union gave up exclusive excise and service tax | Pooled sovereignty
Voting design | The Centre holds a veto (one-third); so do any group of States with over a quarter of votes | Article 279A(9)
Economic | One market: no check-posts, seamless credit, wider base | E-way bill; e-invoicing
Revenue | Buoyancy rose after 2021; producing States lose to consuming States | Destination principle
Compensation | Borrowing in 2020-21 and 2021-22 to pay States; cess extended to repay it | Compensation Act 2017
Local bodies | Octroi and entry tax subsumed; cities lost own revenue | No assured share for third tier
Dispute resolution | Council may set up a mechanism; none constituted so far | Article 279A(11)
""",
        VAL="""
Kelkar Task Force | 2003 | Recommended a national GST
Empowered Committee of State Finance Ministers | 2009 | First discussion paper; dual GST design
Constitution (122nd Amendment) Bill | 2014 | The Bill that became the 101st Amendment
Arvind Subramanian Committee | 2015 | Revenue-neutral rate about 15 to 15.5%
Union of India v. Mohit Minerals | 2022 | Recommendations persuasive, not binding
Fifteenth Finance Commission | 2020 | Flagged inverted duty, rate complexity, compensation dependence
GST Appellate Tribunal | 2024 | Notified and principal bench set up; long-delayed second appeal forum
Rate rationalisation | 2025 | Two main slabs of 5% and 18% with a 40% rate on select goods, from 22 September 2025
Anti-profiteering (Section 171, CGST Act) | 2017 | Duty to pass rate cuts on to consumers
""",
        ISS="""
Autonomy: A State cannot vary rates for local priorities; its remaining levers are fuel, alcohol, stamp duty.
Voting weights: No single State, however large, can block; the Centre alone can.
End of compensation: States with weak own revenue face a gap after June 2022.
Excluded items: Petroleum and electricity outside the chain break input credit.
Compliance: Frequent rate and form changes; fake invoicing and credit fraud.
Classification disputes: Multiple rates invite litigation.
Binding force: After Mohit Minerals, the legal basis of uniformity is consensus, not compulsion.
""",
        WF="""
Done: E-invoicing, e-way bills, tribunal benches, rate rationalisation in 2025.
Fifteenth Finance Commission: Fewer rates; fix inverted duty structures; reduce exemptions.
Proposal: Bring natural gas and aviation fuel into GST first, then petrol and diesel.
Proposal: Constitute the Article 279A(11) dispute mechanism.
Proposal: Share GST with local bodies through State Finance Commissions.
Convention: Preserve decision by consensus; voting was used rarely (lottery rates, 2019).
""",
        Q="\"GST is the best example of cooperative federalism, yet it has strained Centre-State fiscal relations.\" Critically examine. (15 marks)",
        STEPS="""
Intro: 101st Amendment, 2016; Articles 246A and 279A.
Cooperative side: pooled power, Council by consensus, common market.
Strains: loss of autonomy, voting weights, compensation dispute of 2020, cesses.
Legal position: Mohit Minerals (2022).
Reforms: rate rationalisation, petroleum inclusion, dispute body, share for local bodies.
Conclusion: a durable bargain if consensus is kept.
For 10 marks: three strains, two reforms.
""",
        THESIS="GST replaced separate tax powers with shared rule-making; it works as cooperative federalism only while the Council decides by consensus and States see predictable revenue.",
        ASK="""
Critically examine: GST and fiscal federalism; wants autonomy loss weighed against market gains.
Discuss: structure and voting of the GST Council; wants Article 279A numbers.
Analyse: implications of Mohit Minerals; wants persuasive value and contestation as part of federalism.
Evaluate: performance of GST since 2017; wants buoyancy, compliance, rate structure.
Comment: case for including petroleum; wants revenue dependence of States and cascading.
""",
        PRE="pre-pol-centre-state-relations", ANGLE="GST as a federal bargain; the Prelims note covers the whole Centre-State scheme.",
        FIGS="""
rates-2025 | GST rate structure after the Council's 56th meeting | 5% and 18% main slabs; 40% on select luxury and sin goods; effective 22 September 2025 | 2025-09-22 | 2027-06-01 | GST Council; Central Board of Indirect Taxes and Customs
gross-gst | Gross GST collection, 2024-25 | About ₹22.08 lakh crore | 2025-04-01 | 2027-04-30 | Ministry of Finance (monthly GST release)
"""))

    n.append(N("con", "comparative-constitutionalism", "Comparative constitutionalism",
        "Comparative constitutionalism: India against other constitutional models",
        "India blends British parliamentary government, American judicial review and rights, and Canadian-style strong-centre federalism; comparison shows which features are borrowed, which adapted and which are India's own.",
        [CONST + ": Articles 13, 21, 74, 75, 356 and 368", "Constitution of the United States; Basic Law for the Federal Republic of Germany (1949); Constitution of the Republic of South Africa (1996)", "Constituent Assembly Debates, 4 November 1948 (Ambedkar introducing the Draft)", "NCERT Class XI, Indian Constitution at Work, chapters 1 and 10"],
        R="""
uk | What did India take from Britain? | Parliamentary government, cabinet responsibility, rule of law, single citizenship, writs, legislative procedure and privileges. | dimensions
us | What did India take from the United States? | Fundamental rights, judicial review, independence of the judiciary, removal of judges, office of Vice-President, Preamble's form. | dimensions
canada | What is Canadian in Indian federalism? | A federation with a strong Centre, residuary powers with the Centre, appointment of Governors by the Centre, advisory jurisdiction. | dimensions
due | How does Article 21 differ from the US Fifth Amendment in text? | India wrote 'procedure established by law' (from Japan) instead of 'due process'; the Court read fairness into it in 1978. | core
sovereignty | Where does sovereignty lie in the UK, the US and India? | UK: Parliament. US: the Constitution, with judicial supremacy. India: the Constitution, with a limited amending power. | core
germany | Which German devices are often proposed for India? | The constructive vote of no-confidence (Article 67) and the eternity clause (Article 79(3)). | value-adds
safrica | What is distinctive about the South African Constitution? | Justiciable socio-economic rights and a Constitutional Court; Grootboom (2000) tested 'reasonableness' of housing policy. | value-adds
""",
        CORE="""
¶ Ambedkar's answer to the charge of borrowing: the makers **adapted** tested devices to Indian conditions. The Indian synthesis sits **between parliamentary sovereignty and judicial supremacy**.
Head of State: India's President is elected and nominal (Article 74); Britain's is hereditary; America's is the real executive.
Federalism: India's is 'holding together', the American 'coming together'; States have no right to secede and unequal Rajya Sabha seats.
Rights: India lists restrictions in the text; the US Bill of Rights is phrased absolutely.
Amendment: Easier than the United States (three-fourths of States there), harder than Britain.
Emergency: Suspension of rights drawn from Weimar Germany.
""",
        DIM="""
Britain | Unwritten, unitary, parliamentary sovereignty | India: written, federal, Parliament limited by judicial review
United States | Presidential, strict separation, dual citizenship, equal Senate seats | India: fused executive, single citizenship, population-based upper house
Canada | Strong Centre, residuary power | Closest model for the Union-State scheme
Ireland | Directive Principles, nomination to the upper house, President's election method | Part IV; Article 80(3)
Australia | Concurrent List, freedom of trade, joint sitting | Articles 301, 108
France | Semi-presidential; republic and the ideals of 1789 | India rejected a directly elected executive
Germany and South Africa | Later models: entrenched core, constitutional court, justiciable social rights | Compare basic structure and Article 21 expansion
""",
        DIMCOLS=["Country", "Its model", "Contrast or borrowing"],
        VAL="""
Marbury v. Madison (US) | 1803 | Judicial review by interpretation; India wrote it into Article 13
German Basic Law, Article 79(3) | 1949 | Textual 'eternity clause'; India's equivalent is judge-made
Kesavananda Bharati | 1973 | Basic structure; later adopted in Bangladesh (1989) and cited elsewhere
French Fifth Republic | 1958 | Dual executive; cohabitation as a caution for India
South African Constitution | 1996 | Transformative constitutionalism; Chapter 9 institutions
Government of India Act | 1935 | The domestic source for federal detail
NCRWC | 2002 | Considered and rejected a switch to the presidential system
Law Commission, 170th and 255th Reports | 1999, 2015 | Constructive no-confidence; electoral system comparisons
UK Supreme Court | 2009 | Even Britain separated its top court from Parliament
""",
        ISS="""
Presidential alternative: Advocates cite stability and separation; opponents cite risk of authoritarianism and loss of daily accountability.
Electoral system: First-past-the-post (Britain) versus proportional or mixed systems (Germany) for a diverse society.
Upper house: Unequal representation weakens the Rajya Sabha as a federal chamber compared with the US Senate.
Judicial appointments: India's collegium is unusual; the UK and South Africa use commissions.
Emergency powers: Wider than in most federations; Article 356 has no US counterpart.
Transplant risk: Institutions borrowed without their conventions work differently.
""",
        WF="""
Done: 44th Amendment narrowed emergency powers; anti-defection law added an Indian device with no British parallel.
Law Commission (1999): Constructive vote of no-confidence and a fixed term on the German pattern.
Law Commission, 170th Report: Examine a mixed electoral system with list seats.
NCRWC (2002): Keep the parliamentary system; reform it from within.
Judicial appointments: A commission model with safeguards for independence, as in the UK's Judicial Appointments Commission.
Learning outward: India's PIL, basic structure and election commission model are themselves studied abroad.
""",
        Q="Compare the Indian model of constitutionalism with the British and American models, bringing out what is distinctive about India's. (15 marks)",
        STEPS="""
Intro: Ambedkar on borrowing; a synthesis.
Executive: parliamentary like Britain, but with a written Constitution and elected head.
Judiciary: review like the United States, but integrated courts and an amendable Constitution.
Federalism: Union with a strong Centre; contrast with US dual sovereignty.
Distinctive: basic structure, Directive Principles with rights, asymmetric federalism, independent election commission.
Conclusion: neither parliamentary sovereignty nor judicial supremacy, but constitutional supremacy.
For 10 marks: one row per organ in a table.
""",
        THESIS="India combined responsible government with judicial review and a strong-centre federation, producing constitutional supremacy with a flexible text and an unamendable core.",
        ASK="""
Compare: Indian and American federalism; wants origin, Senate, residuary power, emergency.
Discuss: parliamentary versus presidential system for India; wants NCRWC and both sides.
Analyse: 'procedure established by law' versus 'due process'; wants Gopalan to Maneka.
Comment: the Constitution as a 'bag of borrowings'; wants Ambedkar's reply and Indian innovations.
Examine: lessons from Germany's constructive no-confidence vote; wants the Law Commission proposal.
""",
        PRE="pre-pol-comparative-government-and-constitutions", ANGLE="Comparison as argument; the Prelims note holds the borrowed-features list."))
    return n
