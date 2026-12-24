"""UPSC Mains GS2 notes, part 2: Union and State executive, legislature, judiciary and bodies (8 notes)."""
from part0_helpers import *

SARK = "Commission on Centre-State Relations (Sarkaria), Report (1988)"
PUNCHHI = "Commission on Centre-State Relations (Punchhi), Report (2010)"
NCRWC = "National Commission to Review the Working of the Constitution, Report (2002)"


def build():
    n = []

    n.append(N("inst", "the-president", "The President",
        "The President: nominal head, real discretion and the limits of both",
        "The President acts on ministerial advice under Article 74, but retains a narrow, situational discretion in hung Parliaments, in returning advice or Bills once, and as a constitutional conscience-keeper.",
        [CONST + ": Articles 52 to 62, 72, 74, 111, 123 and 143", "Shamsher Singh v. State of Punjab (1974); S. R. Bommai v. Union of India (1994)", "Constitution (Forty-second and Forty-fourth Amendment) Acts, 1976 and 1978", SARK],
        R="""
art74 | What do the 42nd and 44th Amendments say on ministerial advice? | 42nd (1976): the President 'shall' act on advice. 44th (1978): may ask for reconsideration once, then must act. | core
college | Who elects the President? | Elected members of both Houses and of State Assemblies, including Delhi and Puducherry (70th Amendment, 1992); proportional representation by single transferable vote. | core
impeach | How is the President removed? | Impeachment under Article 61 for 'violation of the Constitution': two-thirds of total membership of each House; 14 days' notice by one-fourth of members. | core
veto | What are the President's vetoes over ordinary Bills? | Absolute, suspensive (return once) and pocket; no veto over constitutional amendments; Money Bills cannot be returned. | dimensions
pocket | Which is the classic pocket veto? | Zail Singh kept the Indian Post Office (Amendment) Bill, 1986 pending; it was withdrawn in 1989. | value-adds
shamsher | What did Shamsher Singh (1974) hold? | The President and Governors are formal heads who act on ministerial advice, save in well-known exceptional situations. | value-adds
pardon | Is the pardoning power reviewable? | Yes, on limited grounds: non-application of mind, mala fides, irrelevant considerations (Kehar Singh, 1989; Epuru Sudhakar, 2006). | dimensions
""",
        CORE="""
¶ The Constituent Assembly chose a President who is the **head of State, not of the executive**: Ambedkar compared the office to the British Crown. Executive power vests in the President (Article 53) and is exercised **on the advice of the Council of Ministers**.
Anchor: Part V, Chapter I; oath to 'preserve, protect and defend the Constitution' (Article 60).
Indirect election: Keeps the office above party and reflects both Union and States.
Powers: Executive, legislative (Articles 85, 111, 123), financial, judicial (72), diplomatic, military, emergency (352, 356, 360).
Situational discretion: Choosing a Prime Minister when no party has a majority; dissolving the Lok Sabha on a defeated ministry's advice; seeking reconsideration.
""",
        DIM="""
Constitutional head | Bound by advice; personal satisfaction is not required | Shamsher Singh (1974)
Discretion | Arises where advice is absent or the ministry's majority is in doubt | 1979, 1989, 1996, 1998 hung Houses
Legislative | Ordinances are executive law-making subject to legislative approval | Article 123; Krishna Kumar Singh (2017)
Veto | A delaying, not blocking, power | Article 111; Post Office Bill 1986
Clemency | Exercised on advice; delay can itself be ground for commutation | Article 72; Shatrughan Chauhan (2014)
Federal | Acts on State Bills reserved by Governors; President's Rule | Articles 201, 356; Bommai (1994)
Moral authority | Can caution, advise and return | K. R. Narayanan returned Article 356 advice in 1997 and 1998
""",
        VAL="""
Ambedkar in the Constituent Assembly | 1948 | President 'represents the nation but does not rule'
Shamsher Singh v. State of Punjab | 1974 | Formal head
Maru Ram v. Union of India | 1980 | Pardon is exercised on ministerial advice
S. R. Bommai v. Union of India | 1994 | Article 356 proclamation reviewable
Rameshwar Prasad v. Union of India | 2006 | Dissolution of the Bihar Assembly held unconstitutional
Kehar Singh v. Union of India | 1989 | Scope and limited review of clemency
Forty-fourth Amendment | 1978 | Right to return advice; written Cabinet advice for Article 352
Sarkaria Commission | 1988 | Conventions for inviting a leader to form government
Seventieth Amendment | 1992 | Delhi and Puducherry in the electoral college
""",
        ISS="""
Rubber stamp or guardian: One view sees the office as ceremonial; another expects the President to check unconstitutional advice. The text supports only a limited check.
Ordinances: Signing ordinances close to sessions invites the charge of bypassing Parliament.
Hung Parliament: No codified order of preference; choices in 1979 and 1996 were criticised.
Mercy petitions: No time limit; long pendency.
Reserved State Bills: Article 201 sets no time limit for the President either.
Article 356: Proclamations signed at night or on thin reports damaged the office's standing.
Election value: Vote values still use the 1971 census (84th Amendment), until after 2026.
""",
        WF="""
Done: 44th Amendment safeguards; Bommai guidelines on Article 356.
Sarkaria Commission: Invite, in order, a pre-poll alliance, the largest party, a post-poll coalition, then others.
Punchhi Commission: Codify these conventions; time limits for decisions on reserved Bills.
Supreme Court (2014): Decide mercy petitions within a reasonable time; undue delay is ground for commutation.
Convention: Use the power to return advice sparingly but visibly, with reasons.
NCRWC (2002): No change to the method of election or to Article 74.
""",
        Q="\"The President of India is neither a rubber stamp nor a rival centre of power.\" Examine. (15 marks)",
        STEPS="""
Intro: Articles 53 and 74; Ambedkar's description.
Bound by advice: 42nd and 44th Amendments; Shamsher Singh.
Real discretion: hung House, dissolution, return of advice and Bills, pocket veto.
Illustrations: 1986 Post Office Bill; 1997 and 1998 returns of Article 356 advice.
Limits and checks: impeachment, judicial review (Bommai, Rameshwar Prasad).
Conclusion: influence through advice and delay, not command.
For 10 marks: one illustration per head.
""",
        THESIS="The office is nominal in routine government and consequential in constitutional doubt, where the power to ask, delay and return gives the President influence without rule.",
        ASK="""
Examine: discretionary powers of the President; wants situations, not a list of all powers.
Discuss: ordinance-making power and its misuse; wants Article 123 safeguards and cases.
Critically analyse: pardoning power and judicial review; wants Maru Ram, Kehar Singh, delay.
Compare: President of India and of the United States; wants election, tenure, executive role, veto.
Comment: role in a hung Parliament; wants Sarkaria order of preference.
""",
        PRE="pre-pol-president-and-union-executive", ANGLE="Discretion and its limits; the Prelims note holds the articles and election arithmetic.",
        FIGS="""
p-president | President of India | Droupadi Murmu, 15th President, in office since 25 July 2022; term ends July 2027 | 2022-07-25 | 2027-06-01 | President's Secretariat
"""))

    n.append(N("inst", "vice-president-and-prime-minister", "Vice-President and Prime Minister",
        "Vice-President and Prime Minister: presiding officer and head of government",
        "The Vice-President matters mainly as Chairman of the Rajya Sabha; the Prime Minister, 'first among equals' in text, is the keystone of the Cabinet whose dominance varies with majority and coalition.",
        [CONST + ": Articles 63 to 71, 74, 75, 77 and 78", "Constitution (Ninety-first Amendment) Act, 2003", "Second Administrative Reforms Commission, 13th Report: Organisational Structure of Government of India (2009)", NCRWC],
        R="""
vp-elect | Who elects the Vice-President? | Members of both Houses of Parliament, including nominated members; proportional representation by single transferable vote (Article 66). | core
vp-remove | How is the Vice-President removed? | A Rajya Sabha resolution passed by a majority of all its then members and agreed to by the Lok Sabha; 14 days' notice; no grounds stated (Article 67). | core
vp-act | For how long can the Vice-President act as President? | Until a new President is elected, which must be within six months of the vacancy (Articles 62, 65). | core
art75 | How is the Prime Minister appointed? | By the President under Article 75(1); other ministers on the Prime Minister's advice. | core
art78 | What does Article 78 require of the Prime Minister? | To communicate Cabinet decisions to the President and furnish information the President calls for. | dimensions
size | What cap did the 91st Amendment impose? | The Council of Ministers, including the Prime Minister, cannot exceed 15% of the Lok Sabha's strength (Article 75(1A)). | dimensions
nonmember | Can a non-member become Prime Minister? | Yes, for six months (Article 75(5)); upheld in S. P. Anand v. H. D. Deve Gowda (1996). | value-adds
""",
        CORE="""
¶ Two offices of unequal weight. The **Vice-President** is modelled on the American office: second in precedence, ex officio Chairman of the Rajya Sabha (Article 64). The **Prime Minister** is the real executive: Article 74 places the office 'at the head' of the Council of Ministers.
Vice-President, term: Five years; holds over until a successor enters office.
Vice-President, role in the House: Rulings, admissibility of motions, reference of Bills to committees, casting vote only.
Prime Minister, sources of power: Majority in the Lok Sabha, leadership of the party, control of the Cabinet agenda, the PMO and Cabinet Secretariat.
Prime Minister, link: Channel between President and Cabinet (Article 78).
""",
        DIM="""
Presiding role | Chairman decides points of order; rulings are final | Rules of Procedure of the Rajya Sabha
Impartiality | Chairman is usually a party nominee; neutrality rests on convention | First notice to remove a Chairman given in December 2024, rejected on procedure
Cabinet government | Prime Minister selects, shuffles and can drop ministers | Resignation of the Prime Minister dissolves the Council
Collective responsibility | The ministry stands or falls together | Article 75(3)
Prime-ministerial dominance | Single-party majorities concentrate power in the PMO | 1971-77; 1984-89; since 2014
Coalition constraint | Allies, coordination committees and groups of ministers diluted control | 1989-2014
Federal role | Chairs NITI Aayog Governing Council, Inter-State Council, National Integration Council | Cooperative federalism
""",
        VAL="""
Ivor Jennings | 1936 | Prime Minister as 'the sun around which planets revolve'
R. H. S. Crossman | 1963 | 'Prime ministerial government' thesis; applied to India after 1971
Prime Minister's Secretariat renamed PMO | 1977 | Institutional base of the office
Ninety-first Amendment | 2003 | 15% cap on ministry size
S. P. Anand v. H. D. Deve Gowda | 1996 | Non-member as Prime Minister
Second ARC, 13th Report | 2009 | Fewer ministries; clearer Cabinet and PMO roles
NCRWC | 2002 | Leader to be elected by the Lok Sabha when no party has a majority
Sarkaria Commission | 1988 | Order of preference in a hung House
Article 71 | 1950 | Election disputes of President and Vice-President go only to the Supreme Court
""",
        ISS="""
Chairman's neutrality: Opposition complaints of unequal time and frequent suspensions; the Chair cites disorder.
Removal clause: Article 67 states no grounds and has never succeeded.
Vacancy: The Constitution has no acting Vice-President; the Deputy Chairman presides.
Centralisation: A strong PMO can sideline Cabinet deliberation and ministries.
Weak collective responsibility: Decisions announced before Cabinet discussion.
Coalition instability: The opposite risk: policy paralysis and bargaining.
Accountability gap: Low attendance in debates; no fixed Prime Minister's question time.
""",
        WF="""
Done: 91st Amendment capped ministry size and barred defectors from office.
NCRWC (2002): Constructive vote of no-confidence; Lok Sabha to elect the leader in a hung House.
Second ARC: PMO to coordinate, not substitute for ministries; revive Cabinet committees.
Rajya Sabha: Committee on Rules to review suspension practice; more reference of Bills to committees.
Convention: Presiding officers to distance themselves from party activity, as in Britain.
Proposal: A weekly Prime Minister's question hour.
""",
        Q="\"The Prime Minister's pre-eminence depends less on the Constitution than on political circumstances.\" Discuss. (15 marks)",
        STEPS="""
Intro: Articles 74, 75, 78: sparse text.
Constitutional position: head of the Council; adviser to the President; collective responsibility.
Sources of dominance: majority, party, PMO, media.
Variation: Nehru era, 1971-77, coalition years 1989-2014, since 2014.
Checks: Cabinet, Parliament, courts, federal partners, coalition allies.
Conclusion: a flexible office; institutional checks matter most when majorities are large.
For 10 marks: two phases, two checks.
""",
        THESIS="The Constitution gives the Prime Minister leadership, not supremacy; how far the office dominates is set by party majority and the vitality of Cabinet and Parliament.",
        ASK="""
Discuss: role of the Prime Minister in a coalition government; wants 1989-2014 practice.
Critically examine: rise of the PMO; wants history from 1964 and the effect on ministries.
Comment: the Vice-President as Chairman of the Rajya Sabha; wants powers and the neutrality debate.
Compare: removal of President and Vice-President; wants Articles 61 and 67.
Analyse: collective responsibility today; wants Article 75(3) and signs of erosion.
""",
        PRE=["pre-pol-president-and-union-executive", "pre-pol-prime-minister-and-council-of-ministers"], ANGLE="Working of the two offices; the Prelims notes hold the articles.",
        FIGS="""
p-vp | Vice-President of India | C. P. Radhakrishnan, in office since 12 September 2025 | 2025-09-12 | 2027-06-01 | Vice-President's Secretariat
p-130 | Constitution (130th Amendment) Bill, 2025 (ministers in custody for 30 days on serious charges lose office) | Before a Joint Parliamentary Committee; not passed | 2026-07-17 | 2027-03-31 | Lok Sabha Secretariat
"""))

    n.append(N("inst", "council-of-ministers-ag-parliament", "Council of Ministers, Attorney General of India, and Parliament",
        "Council of Ministers, Attorney General and Parliament: accountability in practice",
        "Parliament makes law, controls the purse and holds the Council of Ministers collectively responsible; fewer sittings, thin committee scrutiny and party discipline have weakened that control.",
        [CONST + ": Articles 74 to 78, 79 to 122 and the Tenth Schedule", "Rules of Procedure and Conduct of Business in Lok Sabha", NCRWC, "Kihoto Hollohan v. Zachillhu (1992); Sita Soren v. Union of India (2024)"],
        R="""
collective | Where is collective responsibility stated? | Article 75(3): the Council of Ministers is collectively responsible to the House of the People. | core
ag | What are the Attorney General's rights in Parliament? | May speak and take part in either House and its committees but cannot vote (Articles 76, 88); holds office during the President's pleasure. | core
money | Who decides whether a Bill is a Money Bill? | The Speaker, whose certificate is final (Article 110(3)); the Rajya Sabha can only recommend changes within 14 days. | dimensions
joint | When is a joint sitting held? | On deadlock over an ordinary Bill (Article 108); not for Money Bills or constitutional amendments. Held three times: 1961, 1978, 2002. | dimensions
drsc | When were departmentally related standing committees created? | 1993; there are 24, each with members from both Houses. | value-adds
sittings | What minimum sittings did the NCRWC recommend? | 120 days a year for the Lok Sabha and 100 for the Rajya Sabha. | way-forward
sita | What did Sita Soren (2024) decide? | Legislators have no immunity under Articles 105 and 194 for taking bribes to vote or speak; P. V. Narasimha Rao (1998) overruled. | value-adds
""",
        CORE="""
¶ The executive is **drawn from and answerable to** the legislature. The Council of Ministers (Cabinet, Ministers of State, Deputy Ministers) advises the President; the **Attorney General** (Article 76) is the Union's first law officer, not a minister.
Parliament: President, Rajya Sabha and Lok Sabha (Article 79).
Functions: Legislation, financial control (Articles 112 to 117), accountability, constituent power, electoral functions, deliberation.
Tools of control: Question Hour, Zero Hour, adjournment and no-confidence motions, cut motions, committees.
Rajya Sabha's special powers: Articles 249 and 312; equal in amendments; no control over the ministry's survival.
""",
        DIM="""
Legislative | Government Bills dominate; private members' Bills rarely pass | Only 14 private members' Bills enacted, the last in 1970
Financial | No tax or spending without law; demands often passed without discussion ('guillotine') | Articles 265, 266
Accountability | Committees work across party lines away from cameras | PAC (1921), Estimates, DRSCs
Bicameral balance | Money Bill route can bypass the Rajya Sabha | Aadhaar ruling 2018; issue referred to a larger bench in Rojer Mathew (2019)
Party discipline | Whip plus anti-defection law removes back-bench dissent | Tenth Schedule; Kihoto Hollohan (1992)
Presiding officers | Speaker decides disqualification, Money Bill certification, suspensions | Articles 93, 110
Law officer | Attorney General advises government and may appear privately unless barred | Article 76; Law Officers (Conditions of Service) Rules, 1987
""",
        VAL="""
Kihoto Hollohan v. Zachillhu | 1992 | Tenth Schedule valid; Speaker's decision reviewable
Raja Ram Pal v. Speaker, Lok Sabha | 2007 | Parliament may expel members; privilege subject to review
Sita Soren v. Union of India | 2024 | No immunity for bribery
Keisham Meghachandra Singh v. Speaker, Manipur | 2020 | Decide defection petitions within three months
Ninety-first Amendment | 2003 | Ministry capped at 15%; split provision deleted
NCRWC | 2002 | Minimum sittings; stronger committees
Second ARC, 4th Report: Ethics in Governance | 2007 | Code of conduct for ministers and legislators; tribunal for defection
Law Commission, 170th Report | 1999 | Electoral and anti-defection reform
106th Amendment | 2023 | One-third seats for women after delimitation
""",
        ISS="""
Fewer sittings: Sessions cut short; Bills passed with little debate.
Committee bypass: A falling share of Bills is referred to standing committees.
Disruption: Lost hours on both sides' strategies; mass suspensions in December 2023.
Ordinances and delegated legislation: Law made outside the House with weak scrutiny of rules.
Money Bill label: Used for laws with non-fiscal content, limiting the Rajya Sabha.
Vacant office: No Deputy Speaker elected in the Lok Sabha since 2019 despite Article 93.
Attorney General: Law officer of the government of the day; critics want a more independent, full-time office.
""",
        WF="""
Done: Digital Sansad, televised proceedings, DRSC system.
NCRWC (2002): Fixed minimum sittings; all Bills to committees; scrutiny of treaties.
Second ARC: Decide defection cases on Election Commission advice through the President or Governor.
Supreme Court (2020): Parliament should consider an independent tribunal for disqualification.
Proposal: Annual legislative calendar; opposition days; Prime Minister's questions.
Proposal: Limit whips to confidence and money votes.
""",
        Q="\"Parliament's role as an institution of accountability has declined.\" Critically examine and suggest remedies. (15 marks)",
        STEPS="""
Intro: Article 75(3); Parliament's three core functions.
Evidence of decline: sittings, committee referrals, guillotine, ordinances, disruption.
Structural causes: anti-defection law, executive control of the agenda, Speaker's partisanship debate.
Counterpoints: committees, Question Hour, RTI-aided scrutiny, live telecast.
Remedies: NCRWC sittings norm, compulsory committee stage, narrower whip, tribunal for defection.
Conclusion: procedure, not new powers, will restore oversight.
For 10 marks: three evidences, three remedies.
""",
        THESIS="Parliament retains every constitutional power of control; what has eroded is the time, independence and committee work needed to use them.",
        ASK="""
Critically examine: decline of Parliament; wants data-backed symptoms and causes.
Discuss: role of parliamentary committees; wants DRSCs, PAC and limits.
Analyse: anti-defection law and legislative dissent; wants Kihoto Hollohan and reform options.
Comment: Money Bill controversy; wants Article 110, the Speaker's certificate, pending reference.
Examine: relevance of the Rajya Sabha; wants federal role, revision, special powers.
""",
        PRE=["pre-pol-parliament-composition-and-procedure", "pre-pol-parliamentary-committees"], ANGLE="Accountability deficit; the Prelims notes hold procedure and committee lists.",
        FIGS="""
p-dy-speaker | Deputy Speaker of the Lok Sabha | Office vacant since June 2019 | 2026-06-01 | 2027-06-01 | Lok Sabha Secretariat
p-ag | Attorney General for India | R. Venkataramani | 2025-10-01 | 2027-06-01 | Ministry of Law and Justice
"""))

    n.append(N("inst", "governor-cm-state-legislature", "The Governor, Chief Minister, Advocate-General, and State Legislature",
        "Governor, Chief Minister and State Legislature: discretion and its abuse",
        "The Governor is a constitutional head bound by the State Cabinet's advice except in narrow areas of discretion; disputes over government formation and assent to Bills have made the office the main federal flashpoint.",
        [CONST + ": Articles 153 to 167, 168 to 213, and 356", "Shamsher Singh v. State of Punjab (1974); Nabam Rebia v. Deputy Speaker (2016); B. P. Singhal v. Union of India (2010)", SARK, PUNCHHI],
        R="""
appoint | How is the Governor appointed and for how long? | By the President (Article 155); five-year term but holds office during the President's pleasure (Article 156). | core
art163 | What does Article 163 say on discretion? | The Governor acts on ministerial advice except where the Constitution requires discretion; the Governor's decision on whether a matter is discretionary is final. | core
art200 | What options does Article 200 give on a Bill? | Assent, withhold, return (if not a Money Bill) for reconsideration, or reserve for the President; a returned Bill passed again must be assented to. | dimensions
singhal | What did B. P. Singhal (2010) hold? | A Governor cannot be removed for being out of sync with the Union government's ideology; removal must not be arbitrary or mala fide. | value-adds
rebia | What did Nabam Rebia (2016) hold? | The Governor cannot summon, prorogue or dissolve the House without ministerial advice; discretion is limited to what the Constitution specifies. | value-adds
councils | How is a Legislative Council created or abolished? | Parliament by ordinary law after the Assembly passes a resolution by special majority (Article 169). | core
advgen | What is the Advocate-General's position? | Appointed by the Governor (Article 165); qualified to be a High Court judge; may speak in the legislature without a vote (Article 177). | core
""",
        CORE="""
¶ The State executive mirrors the Union's: a **nominal Governor**, a **Chief Minister** who commands the Assembly's majority (Article 164), and a Council collectively responsible to it. The difference is that the Governor is **appointed by the Union** and has **stated discretion**.
Discretion in text: Reserving Bills (200), reporting failure of constitutional machinery (356), Sixth Schedule and Article 371 functions.
Situational discretion: Inviting a Chief Minister in a hung Assembly; testing majority; dissolution.
State legislature: Unicameral in most States; Council has only delaying power.
Ordinances: Article 213.
""",
        DIM="""
Dual role | Constitutional head of the State and link with the Union | Sarkaria: must be a 'detached figure'
Government formation | Choice of whom to invite decides outcomes | Goa and Manipur 2017; Karnataka 2018; Maharashtra 2019
Floor test | Majority is tested in the House, not in Raj Bhavan | S. R. Bommai (1994); Shivraj Singh Chouhan (2020)
Assent to Bills | No time limit in the text; 'as soon as possible' for return | Articles 200, 201
Removal | Pleasure doctrine limited by non-arbitrariness | B. P. Singhal (2010)
Chancellor | Governor as university Chancellor under State laws; States legislating to change it | Statutory, not constitutional, role
Second chamber | Councils seen as either revising bodies or parking places | Six States have one
""",
        VAL="""
Shamsher Singh v. State of Punjab | 1974 | Governor acts on advice
S. R. Bommai v. Union of India | 1994 | Floor test; review of Article 356
B. P. Singhal v. Union of India | 2010 | Limits on removal
Nabam Rebia v. Deputy Speaker | 2016 | Limits on discretion over the House
State of Tamil Nadu v. Governor of Tamil Nadu | 2025 | Governor cannot withhold assent indefinitely or reserve a re-passed Bill
First ARC | 1969 | Guidelines for Governors' discretion
Rajamannar Committee | 1971 | Consult the State on appointment
Sarkaria Commission | 1988 | Eminent outsider, not recently active in politics
Punchhi Commission | 2010 | Fixed five-year tenure; removal by Assembly resolution; six-month limit on Bills
""",
        ISS="""
Appointment: Retired politicians of the ruling party at the Centre are often chosen; no consultation with the Chief Minister is required.
Partisan discretion: Inviting the smaller formation, delaying floor tests, or recommending President's Rule.
Bills kept pending: Tamil Nadu, Kerala, Punjab and Telangana approached the Supreme Court between 2023 and 2025.
Other view: Governors and the Union argue that the office must guard against unconstitutional State laws and report honestly.
Weak legislatures: Assemblies sit for few days; budgets pass with little debate; ordinances are frequent.
Speaker's role: Delay in defection petitions decides government survival.
""",
        WF="""
Supreme Court (2023, 2025): A Governor cannot veto by inaction; a Bill returned and re-passed must receive assent.
Supreme Court advisory opinion (2025): Courts cannot prescribe timelines or deem assent, though prolonged inaction is reviewable.
Sarkaria Commission: Appoint a person from outside the State after consulting its Chief Minister.
Punchhi Commission: Six months to decide on a Bill; impeachment-style removal.
NCRWC (2002): A committee of the Prime Minister, Home Minister, Speaker and Chief Minister to select Governors.
State legislatures: Minimum sittings; committee systems on the central pattern.
""",
        Q="\"The office of Governor has become the weakest link in Indian federalism.\" Critically examine in the light of recent judicial pronouncements. (15 marks)",
        STEPS="""
Intro: Articles 153, 155, 163; design as a link.
Areas of controversy: appointment and removal, government formation, Article 356, assent to Bills.
Judicial correction: Bommai, Singhal, Nabam Rebia, 2023 and 2025 rulings.
Other side: constitutional sentinel role; reservation of Bills as federal check.
Reforms: Sarkaria, Punchhi, NCRWC.
Conclusion: bind discretion by convention and timelines, keep the office.
For 10 marks: two controversies, two cases, two reforms.
""",
        THESIS="The Governor's office strains federalism when discretion substitutes for ministerial advice; the cure lies in appointment conventions and time-bound decisions, not abolition.",
        ASK="""
Critically examine: discretionary powers of the Governor; wants Article 163 and case limits.
Discuss: Governor's power over Bills; wants Article 200 options and the 2023-25 rulings.
Analyse: need for Legislative Councils; wants Article 169 and both views.
Comment: Sarkaria and Punchhi on appointment and removal; wants specific recommendations.
Evaluate: Chief Minister's position relative to the Prime Minister's; wants similarities and the Governor factor.
""",
        PRE="pre-pol-governor-and-the-state-executive", ANGLE="Controversies and reform; the Prelims note holds Articles 153 to 167, 200 and 213.",
        CONTESTED="Governor's discretion, assent to Bills and Centre-State conflict.",
        FIGS="""
p-reference | Advisory opinion on timelines for assent (Special Reference No. 1 of 2025) | No judicially fixed timelines and no deemed assent; prolonged unexplained inaction open to limited review | 2025-11-20 | 2027-06-01 | Supreme Court of India
p-councils | States with a Legislative Council | Six: Andhra Pradesh, Bihar, Karnataka, Maharashtra, Telangana, Uttar Pradesh | 2019-10-31 | 2027-06-01 | Legislative Department
"""))

    n.append(N("inst", "the-judiciary", "The Judiciary",
        "The Judiciary: independence, appointments, pendency and reform",
        "An integrated, independent judiciary guards the Constitution through review under Articles 32 and 226; its authority is strained by pendency, vacancies and an appointments process contested between collegium and executive.",
        [CONST + ": Articles 32, 124 to 147, 214 to 237", "Supreme Court Advocates-on-Record Association v. Union of India (1993 and 2015)", "Law Commission of India: 120th Report (1987), 229th Report (2009), 245th Report (2014)", "National Judicial Data Grid (e-Committee, Supreme Court of India)"],
        R="""
collegium | What is the collegium? | The Chief Justice of India and four senior-most Supreme Court judges, whose recommendation on appointments binds the executive after reiteration (1993, 1998 rulings). | core
njac | What happened to the NJAC? | The 99th Amendment and NJAC Act, 2014 were struck down in 2015 (4 to 1) for damaging judicial independence, a basic feature. | value-adds
removal | How is a Supreme Court judge removed? | Presidential order after each House passes an address by special majority for proved misbehaviour or incapacity (Article 124(4)); Judges (Inquiry) Act, 1968. | core
art142 | What does Article 142 allow? | The Supreme Court may pass any order necessary for 'complete justice' in a matter before it. | dimensions
ratio | What judge strength did the Law Commission's 120th Report recommend? | 50 judges per million population, against about 10 then. | value-adds
aijs | Which Article provides for an All India Judicial Service? | Article 312, as amended in 1976; not yet created. | way-forward
pil | Which cases opened public interest litigation? | Hussainara Khatoon (1979) on undertrials and S. P. Gupta (1981) relaxing locus standi. | value-adds
""",
        CORE="""
¶ India has a **single hierarchy**: Supreme Court, High Courts, district courts, applying both Union and State law. Independence is secured by fixed tenure, charged salaries, a difficult removal process and a bar on discussing judges' conduct in legislatures.
Jurisdiction of the Supreme Court: Original (131), writ (32), appellate (132 to 136), advisory (143), review (137).
Law declared: Binding on all courts (Article 141).
High Courts: Wider writ power under Article 226; superintendence under Article 227.
Subordinate courts: Appointment and control with the High Court (Articles 233 to 235).
""",
        DIM="""
Independence | Insulation from executive influence in appointment, transfer, tenure | Second Judges case (1993)
Accountability | Only impeachment and an in-house procedure; no statutory complaints body | In-house procedure adopted 1999
Judicial review | Extends to amendments and to tribunals' decisions | L. Chandra Kumar (1997)
Access | PIL widened standing; legal aid under Article 39A | Legal Services Authorities Act 1987
Capacity | Pendency concentrated in district courts; government is the largest litigant | National Judicial Data Grid
Technology | e-filing, virtual hearings, live-streaming of Constitution Bench hearings | e-Courts Phase III, 2023-27
Diversity | Few women and members of disadvantaged groups on the higher bench | No woman has yet been Chief Justice of India
""",
        VAL="""
S. P. Gupta v. Union of India | 1981 | First Judges case: executive primacy; PIL standing
SCAORA v. Union of India | 1993 | Second Judges case: collegium, judicial primacy
In re Special Reference 1 of 1998 | 1998 | Collegium of the CJI plus four
L. Chandra Kumar v. Union of India | 1997 | Judicial review by High Courts is basic structure
SCAORA v. Union of India (NJAC) | 2015 | 99th Amendment void
Law Commission, 120th Report | 1987 | 50 judges per million
Law Commission, 229th Report | 2009 | Constitution Bench at Delhi and four regional cassation benches
Law Commission, 245th Report | 2014 | Rate-of-disposal method to compute judge strength
Malimath Committee | 2003 | Criminal justice reform; arrears
""",
        ISS="""
Pendency: Over five crore cases across all courts; long trials defeat Article 21.
Vacancies: A large share of sanctioned High Court posts stays unfilled; delays on both collegium and government sides.
Collegium opacity: No published criteria or reasons; critics call it 'judges appointing judges'; defenders say it shields courts from the executive.
Overreach charge: Policy directions through PIL and Article 142.
Post-retirement jobs: Tribunal and commission posts in the executive's gift.
Infrastructure: Courtrooms, staff and digital access uneven across States.
Undertrials: About three-quarters of prisoners are awaiting trial.
Master of the roster: Allocation of benches by the Chief Justice questioned in 2018.
""",
        WF="""
Done: e-Courts project; National Judicial Infrastructure proposals; Mediation Act, 2023; commercial courts; Supreme Court strength raised.
Supreme Court (2015): Improve the collegium through a revised Memorandum of Procedure; still not finalised.
Law Commission: More judges by disposal-rate method; regional benches of the Supreme Court.
Article 312: All India Judicial Service to draw talent and widen diversity; several States and High Courts object.
National Litigation Policy: Government to cut its own appeals.
Proposal: A judicial standards and accountability law; cooling-off period after retirement.
""",
        Q="\"Judicial independence and judicial accountability are complementary, not contradictory.\" Discuss in the context of appointments to the higher judiciary. (15 marks)",
        STEPS="""
Intro: independence as basic structure; Articles 124, 217.
Evolution: three Judges cases; NJAC verdict (2015).
Case for the collegium: insulation from the executive.
Case against: opacity, nepotism charge, no diversity mandate, delay.
Accountability tools: reasons for selection, secretariat, in-house procedure, standards law.
Conclusion: a transparent, judge-led process with outside voice but no veto.
For 10 marks: skip evolution detail.
""",
        THESIS="Independence protects judges from the executive and accountability protects citizens from judges; a transparent, criteria-based appointment process can serve both.",
        ASK="""
Discuss: collegium versus NJAC; wants both views and the 2015 reasoning.
Examine: causes of judicial pendency; wants supply and demand side with data.
Critically analyse: judicial activism under Article 142; wants examples and limits.
Evaluate: All India Judicial Service; wants Article 312 and federal objections.
Comment: regional benches of the Supreme Court; wants Article 130 and the 229th Report.
""",
        PRE=["pre-pol-supreme-court-jurisdiction-and-composition", "pre-pol-high-courts-and-subordinate-judiciary"], ANGLE="Reform debates; the Prelims notes hold composition and jurisdiction.",
        CONTESTED="Collegium versus NJAC; judicial activism.",
        FIGS="""
p-sc-strength | Sanctioned strength of the Supreme Court, including the Chief Justice | 38, raised from 34 in 2026 | 2026-10-01 | 2027-06-01 | Department of Justice
p-cji | Chief Justice of India | Justice Surya Kant, 53rd Chief Justice, since 24 November 2025 | 2025-11-24 | 2027-02-15 | Supreme Court of India
pendency | Cases pending in all courts | More than 5 crore, about 85% of them in district and subordinate courts | 2025-01-01 | 2027-04-30 | National Judicial Data Grid
"""))

    n.append(N("inst", "constitutional-bodies-ec-upsc-fc", "Constitutional bodies",
        "Constitutional bodies I: Election Commission, Public Service Commissions, Finance Commission",
        "The Election Commission, the Public Service Commissions and the Finance Commission are insulated by the Constitution so that elections, recruitment and fiscal transfers stay outside day-to-day executive control.",
        [CONST + ": Articles 324 to 329; 315 to 323; 280 and 281", "Chief Election Commissioner and Other Election Commissioners (Appointment, Conditions of Service and Term of Office) Act, 2023", "Anoop Baranwal v. Union of India (2023); T. N. Seshan v. Union of India (1995)", "Report of the Fifteenth Finance Commission (2020)"],
        R="""
art324 | What does Article 324 vest in the Election Commission? | Superintendence, direction and control of elections to Parliament, State legislatures and the offices of President and Vice-President. | core
cec-remove | How are the CEC and other Commissioners removed? | CEC: like a Supreme Court judge. Others: only on the CEC's recommendation (Article 324(5)). | core
act2023 | Who selects Election Commissioners under the 2023 Act? | A committee of the Prime Minister, a Union Cabinet Minister and the Leader of the Opposition in the Lok Sabha. | dimensions
baranwal | What did Anoop Baranwal (2023) direct? | Until Parliament legislated, selection by the Prime Minister, Leader of the Opposition and the Chief Justice of India. | value-adds
upsc | How independent is the UPSC? | Members removable only on the Supreme Court's finding (Article 317); expenses charged; Chairman ineligible for further government employment (319). Its advice is not binding. | dimensions
fc | What does the Finance Commission recommend? | Tax devolution, grants-in-aid under Article 275, and measures to augment State funds for panchayats and municipalities (Article 280). | core
fc-term | How often is a Finance Commission constituted? | Every five years or earlier, by the President; a Chairman and four members. | core
""",
        CORE="""
¶ These bodies draw authority **directly from the Constitution**, so their powers cannot be reduced by ordinary law. Per guide 9.7 this sheet covers three; the second sheet covers the CAG, law officers, the three National Commissions and the GST Council.
Election Commission: Article 324; multi-member since 1993; decisions by majority.
UPSC and State PSCs: Articles 315 to 323; recruitment to services, consultation on promotions and discipline (320).
Finance Commission: Articles 280 and 281; quasi-judicial 'balancing wheel of fiscal federalism'.
Reports: UPSC and Finance Commission reports are laid before Parliament with an action-taken memorandum.
""",
        DIM="""
Appointment | Executive-dominated selection is the main independence concern | 2023 Act replaced the Chief Justice with a Cabinet Minister
Security of tenure | Unequal protection within the Election Commission | Article 324(5) proviso
Powers of the EC | Plenary where law is silent, but subject to valid law | Mohinder Singh Gill (1978)
Model Code of Conduct | Consensus-based, no statutory force, enforced through Article 324 | In use since 1960s; consolidated 1991
UPSC | Merit recruitment; advisory only; government must explain non-acceptance to Parliament | Article 323
State PSCs | Paper leaks, vacancies and litigation erode trust | Members appointed by Governor, removed by President
Finance Commission | Vertical and horizontal sharing; terms of reference set by the Union | 15th FC used 2011 population with a demographic-performance offset
""",
        VAL="""
T. N. Seshan v. Union of India | 1995 | Multi-member Commission upheld; CEC is first among equals
Mohinder Singh Gill v. CEC | 1978 | Article 324 is a reservoir of power where law is silent
Anoop Baranwal v. Union of India | 2023 | Independent selection committee until a law is made
Association for Democratic Reforms v. ECI | 2024 | Plea for full VVPAT count rejected; safeguards added
Dinesh Goswami Committee | 1990 | Electoral reform; appointment of Commissioners
Law Commission, 255th Report | 2015 | Collegium for appointments; equal protection for all Commissioners
Fourteenth Finance Commission | 2015 | Devolution raised to 42%
Fifteenth Finance Commission | 2020 | 41% after Jammu and Kashmir's reorganisation; performance grants
Second ARC, 10th Report | 2008 | Limit PSC role to recruitment; reform State PSCs
""",
        ISS="""
Selection of Commissioners: Critics say a 2:1 government majority weakens perceived neutrality; the Government says Parliament has now legislated as Article 324(2) envisaged. A challenge is pending.
Enforcement asymmetry: Complaints of uneven action on Model Code violations.
Electoral rolls and EVMs: Recurrent trust deficits despite court-endorsed safeguards.
No bar on post-retirement office: For Election Commissioners.
UPSC: Advice ignored without consequence; lateral entry outside the Commission's normal route.
Finance Commission: No permanent secretariat; Union-set terms of reference; cesses shrink the pool it divides.
State Finance Commissions: Irregular and weak, so the local-body mandate of Article 280(3)(bb) and (c) suffers.
""",
        WF="""
Law Commission (2015): Same removal protection for all Election Commissioners; an independent secretariat.
Goswami Committee: Statutory backing for parts of the Model Code.
Second ARC: Collegium headed by the Prime Minister with the Speaker, Leader of the Opposition, Law Minister and Deputy Chairman of the Rajya Sabha.
Finance Commission: Permanent secretariat; coordination with the GST Council.
State PSCs: National standards for selection of members; technology against leaks; Public Examinations (Prevention of Unfair Means) Act, 2024.
Parliament: Debate UPSC and Finance Commission reports on the floor.
""",
        Q="\"The independence of constitutional bodies depends as much on the manner of appointment as on security of tenure.\" Discuss with reference to the Election Commission of India. (15 marks)",
        STEPS="""
Intro: Article 324; why insulation matters.
Tenure safeguards: removal of CEC; charged expenditure; gaps for other Commissioners.
Appointment: executive practice, Anoop Baranwal (2023), the 2023 Act.
Debate: government's legislative competence versus perceived neutrality.
Functional independence: Model Code, rolls, EVM-VVPAT, own secretariat.
Reforms: Law Commission 255th Report, Goswami.
Conclusion: process that inspires cross-party confidence.
For 10 marks: drop functional detail.
""",
        THESIS="Tenure protects a Commissioner once appointed, but public trust is decided earlier, by who selects and how; both need cross-party credibility.",
        ASK="""
Discuss: independence of the Election Commission; wants appointment, removal, finances.
Critically examine: the 2023 appointment law; wants Baranwal and both positions.
Evaluate: role of the Finance Commission in fiscal federalism; wants Article 280 and recent criteria.
Analyse: UPSC as guardian of merit; wants Articles 317 to 320 and limits.
Comment: statutory status for the Model Code; wants ECI's own reservation about delay.
""",
        PRE=["pre-pol-constitutional-bodies", "pre-pol-election-and-representation"], ANGLE="Independence debates for three bodies; the Prelims note tabulates appointment, tenure and removal for all.",
        CONTESTED="Appointment of Election Commissioners; conduct of the Commission.",
        DEFECT="Catalogue has two units with the same name; this one (a2c93b38) covers the Election Commission, UPSC and State PSCs, and the Finance Commission.",
        FIGS="""
p-cec | Chief Election Commissioner | Gyanesh Kumar, in office since 19 February 2025 | 2025-02-19 | 2027-06-01 | Election Commission of India
p-fc16 | Finance Commission whose award is in force | Sixteenth (Chairman Arvind Panagariya); 2026-27 to 2030-31; devolution 41% | 2026-04-01 | 2027-06-01 | Finance Commission of India
"""))

    n.append(N("inst", "constitutional-bodies-cag-ag-commissions", "Constitutional Bodies",
        "Constitutional bodies II: CAG, law officers, National Commissions and the GST Council",
        "The CAG secures financial accountability, the law officers advise governments, the three National Commissions watch safeguards for SCs, STs and backward classes, and the GST Council shares tax policy; most have recommendatory, not coercive, power.",
        [CONST + ": Articles 148 to 151; 76 and 165; 338, 338A, 338B; 279A", "Comptroller and Auditor-General's (Duties, Powers and Conditions of Service) Act, 1971", "Constitution (Eighty-ninth, One Hundred and Second and One Hundred and Fifth Amendment) Acts", "Union of India v. Mohit Minerals (2022)"],
        R="""
cag-tenure | What is the CAG's tenure and removal? | Six years or age 65, whichever is earlier; removed like a Supreme Court judge; no further office under government (Article 148). | core
cag-report | To whom does the CAG report? | To the President or Governor, who lays the reports before the legislature (Article 151); the PAC examines them. | core
audits | What kinds of audit does the CAG do? | Compliance, financial and performance audit; the 1976 separation removed accounts work for the Union. | dimensions
ncst | When was the separate National Commission for Scheduled Tribes created? | By the 89th Amendment, 2003 (Article 338A), effective 2004, splitting the combined Commission. | core
ncbc | What did the 102nd and 105th Amendments do? | 102nd (2018): constitutional status for the NCBC (338B) and Article 342A. 105th (2021): restored States' power to keep their own SEBC lists. | core
powers | What powers do the three Commissions have while inquiring? | Powers of a civil court: summoning, documents, evidence on affidavit. Recommendations are not binding. | dimensions
ag-ethics | What can the Attorney General not do? | Advise or appear against the Government of India, or defend an accused in a criminal case without permission. | dimensions
""",
        CORE="""
¶ Second sheet on constitutional bodies (guide 9.7): the audit institution, the law officers, the safeguard commissions and the GST Council.
CAG: Ambedkar called the office 'probably the most important officer under the Constitution'; audits Union, States and bodies substantially financed by them.
Attorney General and Advocate-General: Articles 76 and 165; legal advice, appearance in court, duties under law; hold office at pleasure.
National Commissions: Investigate and monitor safeguards, inquire into complaints, advise on development, report annually to the President.
GST Council: Article 279A; recommends rates and rules; treated fully in the 101st Amendment sheet.
""",
        DIM="""
CAG, reach | Audits receipts and expenditure, including public-private partnerships where public money flows | 2G spectrum (2010) and coal block (2012) reports
CAG, limits | Post-facto audit; no control over issue of money; delays in tabling | Unlike Britain's Comptroller function
Law officers | Not full-time; part of the executive's team, yet officers of the court | Article 76(4)
NCSC and NCST | Watchdogs with consultative role: the Union and States shall consult them on major policy | Articles 338(9), 338A(9)
NCBC | Advises on inclusion in the Central List through Article 342A | Jaishri Patil (2021) led to the 105th Amendment
GST Council | Federal executive body with weighted voting | Mohit Minerals (2022)
Common weakness | Reports lie unread; action-taken notes delayed | Parliamentary time for discussion is scarce
""",
        VAL="""
CAG (DPC) Act | 1971 | Statutory duties and powers
Arvind Gupta v. Union of India | 2013 | Performance audit is within the CAG's mandate
Association of Unified Tele Services Providers v. Union of India | 2014 | CAG may audit private telecom firms' revenue-share accounts
Eighty-ninth Amendment | 2003 | Separate NCST
One Hundred and Second Amendment | 2018 | NCBC under Article 338B
Jaishri Laxmanrao Patil v. Chief Minister, Maharashtra | 2021 | Read 342A as centralising SEBC identification; reversed by the 105th Amendment
Shunglu Committee | 2011 | Proposed a multi-member audit board
Vinod Rai's proposals as CAG | 2009-13 | Audit of PPPs, panchayats and societies receiving public funds
B. P. Singhal v. Union of India | 2010 | Limits of the pleasure doctrine, relevant to law officers
""",
        ISS="""
CAG appointment: Made by the executive alone, with no selection committee or stated criteria.
Audit scope: Disputes over auditing policy choices and 'presumptive loss' figures; supporters say performance audit is the heart of accountability.
Timeliness: Fewer reports tabled and long lags reduce the PAC's relevance.
Commissions: Vacancies, thin staff, non-binding findings, annual reports laid years late.
Overlap: NCSC, NCST, NHRC and State commissions handle the same complaints.
Law officers: Appear for government and are expected to give independent opinions; private practice raises conflict questions.
GST Council: No dispute-resolution body constituted.
""",
        WF="""
Done: 105th Amendment clarified State power on backward-class lists; audit reports are published online once tabled.
Second ARC, 14th Report (2009): Strengthen external audit; time limits for responses to audit paras.
Proposal: A collegium (Prime Minister, Speaker, Leader of the Opposition, PAC chair) to select the CAG.
Proposal: Amend the 1971 Act to cover PPPs, panchayats and government-funded societies explicitly.
Commissions: Fixed timelines for laying reports with action-taken memoranda; filling vacancies; data on atrocity cases.
Law officers: Clear conflict-of-interest rules.
""",
        Q="\"The CAG is the guardian of the public purse, but its effectiveness is limited by design and practice.\" Examine. (15 marks)",
        STEPS="""
Intro: Articles 148 to 151; Ambedkar's description.
Role: compliance, financial and performance audit; friend, philosopher and guide of the PAC.
Design limits: post-facto, executive appointment, no enforcement power, gaps in the 1971 Act.
Practice limits: delays, low follow-up, debate over audit of policy.
Reforms: selection collegium, amended Act, time-bound replies, stronger PAC.
Conclusion: audit works when the legislature acts on it.
For 10 marks: two limits of each kind.
""",
        THESIS="The CAG's independence is well protected after appointment, but its impact depends on timely reports and a legislature willing to pursue them.",
        ASK="""
Examine: role and limits of the CAG; wants Articles, the 1971 Act and reform.
Discuss: performance audit and policy; wants the 2013 ruling and the executive's objection.
Evaluate: National Commissions for SCs and STs; wants powers, consultative role, weak enforcement.
Analyse: 102nd and 105th Amendments; wants Article 342A and the federal issue.
Comment: role of the Attorney General; wants duties, limits, independence.
""",
        PRE="pre-pol-constitutional-bodies", ANGLE="Effectiveness of audit, law officers and safeguard commissions; the Prelims note tabulates all bodies.",
        DEFECT="Second of the two same-named units (e957f7b7): CAG, Attorney General and Advocate-General, National Commissions for SCs, STs and Backward Classes, GST Council.",
        FIGS="""
p-cag | Comptroller and Auditor General of India | K. Sanjay Murthy, in office since 21 November 2024 | 2024-11-21 | 2027-06-01 | Office of the CAG
"""))

    n.append(N("inst", "statutory-regulatory-quasi-judicial-bodies", "Statutory/regulatory/quasi-judicial bodies",
        "Statutory, regulatory and quasi-judicial bodies: the fourth branch and its accountability",
        "Parliament has created watchdogs, sectoral regulators and tribunals to bring expertise and speed; their value depends on independence in appointment and funding, and on accountability to Parliament and courts.",
        ["Protection of Human Rights Act, 1993; Right to Information Act, 2005; Lokpal and Lokayuktas Act, 2013; Central Vigilance Commission Act, 2003", CONST + ": Articles 323A and 323B", "L. Chandra Kumar v. Union of India (1997); Madras Bar Association v. Union of India (2021)", "Second Administrative Reforms Commission, 13th Report (2009)"],
        R="""
types | Distinguish statutory, regulatory and quasi-judicial bodies. | Statutory: created by an Act. Regulatory: makes and enforces rules for a sector. Quasi-judicial: decides disputes with court-like powers. One body can be all three. | core
nhrc | Who heads the NHRC after the 2019 amendment? | A former Chief Justice of India or a former judge of the Supreme Court. | dimensions
tribunals | Which Articles provide for tribunals? | Articles 323A (administrative) and 323B (other matters), added by the 42nd Amendment, 1976. | core
chandra | What did L. Chandra Kumar (1997) hold? | Tribunal decisions are subject to High Court review under Articles 226 and 227; judicial review is basic structure. | value-adds
cvc | What gave the CVC statutory status? | Vineet Narain (1997) directions, followed by the Central Vigilance Commission Act, 2003; first set up in 1964 on the Santhanam Committee's advice. | value-adds
lokpal | When was the Lokpal law passed and the first Lokpal appointed? | Lokpal and Lokayuktas Act, 2013; first Lokpal in March 2019. | value-adds
rti2019 | What did the RTI (Amendment) Act, 2019 change? | Tenure and salary of Information Commissioners are now prescribed by the Central Government instead of fixed in the Act. | dimensions
""",
        CORE="""
¶ As the State moved from owner to regulator after 1991, **arm's-length bodies** multiplied. They combine rule-making, licensing, enforcement and adjudication, which is why they are called a **fourth branch**.
Watchdogs: NHRC, CIC, CVC, Lokpal, NCW (1990 Act), NCPCR (2005 Act), National Commission for Minorities (1992 Act).
Economic regulators: SEBI (1992), TRAI (1997), IRDAI (1999), CCI (2002), CERC (1998 law, now Electricity Act 2003), PFRDA (2013), FSSAI (2006).
Tribunals: CAT (1985), NGT (2010), NCLT and NCLAT (2016), TDSAT, Armed Forces Tribunal.
Not constitutional: They can be altered or abolished by ordinary law.
""",
        DIM="""
Independence | Selection committees dominated by the executive; rules on tenure changed by amendment | RTI Amendment 2019; Tribunals Reforms Act 2021
Powers | Watchdogs recommend; regulators can penalise | NHRC cannot enforce; SEBI and CCI can
Fusion of powers | Regulator as legislator, prosecutor and judge | Separate appellate tribunals (SAT, TDSAT) as the check
Accountability | Annual reports to Parliament; appeals to tribunals and courts | Committee scrutiny is occasional
Federal | Parallel State bodies (SHRC, SIC, Lokayukta, SERC) vary in strength | Lokayuktas predate the Lokpal in many States
Capacity | Vacancies and pendency | Information Commissions' backlog of appeals
Coordination | Overlapping mandates | CCI and sector regulators; SEBI and IRDAI over ULIPs (2010)
""",
        VAL="""
Santhanam Committee | 1964 | Origin of the CVC
Vineet Narain v. Union of India | 1997 | Insulating the CBI and CVC
L. Chandra Kumar v. Union of India | 1997 | Tribunals supplement, not supplant, High Courts
Madras Bar Association v. Union of India | 2021 | Tenure and selection norms for tribunal members
Rojer Mathew v. South Indian Bank | 2019 | Struck down 2017 tribunal rules; judicial impact assessment
Paris Principles | 1993 | UN standard for national human rights institutions
Second ARC, 13th Report | 2009 | Uniform framework for regulators; parliamentary oversight
Financial Sector Legislative Reforms Commission | 2013 | Regulatory governance: reasons, consultation, appeals
Law Commission, 272nd Report | 2017 | Assessment of statutory tribunal framework
""",
        ISS="""
Appointments: Retired civil servants and judges dominate; the 'post-retirement parking' charge.
Toothless watchdogs: NHRC recommendations are not binding and it cannot inquire into armed forces directly or into matters over a year old.
Executive override: Tenure and service conditions moved from statute to rules.
Tribunalisation: Critics see dilution of High Court jurisdiction; supporters see speed and expertise.
Regulatory capture and over-regulation: Both risks exist; consultation is uneven.
Vacancies: Benches non-functional for want of members.
Proliferation: Many bodies, thin budgets, overlapping complaints.
""",
        WF="""
Supreme Court (2020, 2021): A National Tribunals Commission for appointments and administration.
Supreme Court (1997): Tribunal administration under the Law Ministry, not the parent ministry.
Second ARC: A regulators' statute with common norms on appointment, removal and reporting; departmental committees to review them.
NHRC: A duty on governments to respond to recommendations within a fixed time; the 2019 amendment widened membership.
FSLRC: Publish draft regulations with cost-benefit analysis.
Rationalise: Merge overlapping tribunals, as the Finance Act 2017 and the 2021 Act started.
""",
        Q="\"The proliferation of regulatory and quasi-judicial bodies has not been matched by their independence and accountability.\" Analyse. (15 marks)",
        STEPS="""
Intro: fourth branch; reasons for growth after 1991.
Value: expertise, speed, arm's length from politics.
Independence deficits: selection, tenure by rules, funding, vacancies.
Accountability deficits: fused powers, thin parliamentary review, opaque rule-making.
Judicial response: L. Chandra Kumar, Madras Bar Association.
Reforms: tribunals commission, regulators' framework law, FSLRC process norms.
Conclusion: independence from the executive, answerability to Parliament.
For 10 marks: one example per deficit.
""",
        THESIS="These bodies add expertise and reach to governance, but without insulated appointments and regular legislative scrutiny they become either extensions of the executive or unaccountable islands.",
        ASK="""
Analyse: independence of regulators; wants appointment, tenure, finance.
Critically examine: tribunalisation of justice; wants Articles 323A and 323B and the case line.
Evaluate: NHRC's effectiveness; wants powers, limits, Paris Principles.
Discuss: Lokpal's working since 2019; wants structure and reasons for low impact.
Comment: RTI amendment 2019 and Information Commissions; wants the autonomy argument on both sides.
""",
        PRE="pre-pol-statutory-and-regulatory-bodies", ANGLE="Independence and accountability; the Prelims note lists each body's Act and composition.",
        FIGS="""
p-lokpal | Chairperson of the Lokpal | Justice A. M. Khanwilkar, in office since 10 March 2024 | 2024-03-10 | 2027-06-01 | Lokpal of India
p-nhrc | Chairperson of the NHRC | Justice V. Ramasubramanian, appointed December 2024 | 2024-12-23 | 2027-06-01 | National Human Rights Commission
"""))
    return n
