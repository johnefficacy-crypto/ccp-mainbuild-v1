"""QRE-BANK-A part: Banking System in India; Structure & Functions of Financial Institutions."""


def add_all(k):
    # ================= Cooperative and regional rural banks =================
    k.mt("bank-cooperative")
    k.f("Regional Rural Banks (RRBs) in India derive their statutory basis from which Act?",
        "Regional Rural Banks Act, 1976",
        ["Banking Regulation Act, 1949", "NABARD Act, 1981", "Co-operative Societies Act, 1912"],
        "RRBs were first set up under an Ordinance in 1975, which was replaced by the Regional Rural Banks Act, 1976. "
        "The Act provides for their incorporation, sponsorship and share capital.",
        basis="Regional Rural Banks Act, 1976", lv="L1")
    k.f("Which institution carries out the statutory inspection of Regional Rural Banks and of state and district "
        "central co-operative banks?",
        "NABARD",
        ["SIDBI", "SEBI", "National Housing Bank"],
        "NABARD supervises RRBs, state co-operative banks and district central co-operative banks. "
        "RBI remains the regulator, but on-site inspection of these rural institutions is done by NABARD.",
        basis="NABARD Act, 1981", lv="L1",
        trap="RBI regulates RRBs, but the routine inspection is NABARD's job.")
    k.f("In the short-term co-operative credit structure, which tier works directly at the village level?",
        "Primary Agricultural Credit Societies",
        ["District Central Co-operative Banks", "State Co-operative Banks", "Urban Co-operative Banks"],
        "The short-term structure has State Co-operative Banks at the apex, District Central Co-operative Banks in "
        "the middle and Primary Agricultural Credit Societies (PACS) at the village level.",
        basis="concept", lv="L1")
    k.f("Under the Regional Rural Banks Act, 1976, what share of an RRB's issued capital is held by the Central "
        "Government?",
        "50 per cent",
        ["35 per cent", "15 per cent", "51 per cent"],
        "The Act splits RRB share capital among the Central Government (50%), the sponsor bank (35%) and the state "
        "government (15%).",
        basis="Regional Rural Banks Act, 1976, s. 6", lv="L2",
        trap="35% is the sponsor bank's share, not the Centre's.",
        doubt=(2, "The 2015 amendment allows shares to be issued to others, which can dilute the 50:35:15 split; section number to verify."))
    k.f("The first Regional Rural Banks began functioning on 2 October of which year?",
        "1975",
        ["1969", "1980", "1982"],
        "The first RRBs, including Prathama Bank at Moradabad, began operating on 2 October 1975 under the Regional "
        "Rural Banks Ordinance, 1975.",
        basis="Regional Rural Banks Ordinance, 1975", lv="L1")
    k.o("Consider the following statements about Regional Rural Banks:\n"
        "1. Each RRB is sponsored by a bank that subscribes to its share capital.\n"
        "2. RRBs are included in the Second Schedule to the RBI Act, 1934.\n"
        "3. RRBs are supervised by SEBI.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "RRBs are also scheduled banks"), ("2 and 3 only", "SEBI has no role in supervising RRBs"),
         ("1, 2 and 3", "statement 3 is false")],
        "Every RRB has a sponsor bank holding part of its capital, and RRBs are scheduled commercial banks. "
        "They are regulated by RBI and inspected by NABARD, not SEBI.",
        basis="Regional Rural Banks Act, 1976", lv="L3")
    k.o("Consider the following statements about Primary Agricultural Credit Societies (PACS):\n"
        "1. PACS are licensed by RBI under the Banking Regulation Act, 1949.\n"
        "2. Deposits with PACS are not covered by DICGC deposit insurance.\n"
        "3. PACS form the base tier of the short-term co-operative credit structure.\n"
        "Which of the statements given above is/are correct?",
        "2 and 3 only",
        [("2 only", "statement 3 is also true"), ("1 and 3 only", "PACS are kept outside the BR Act"),
         ("1, 2 and 3", "statement 1 is false")],
        "The Banking Regulation Act, 1949 expressly excludes primary agricultural credit societies from its scope, so "
        "they need no RBI banking licence and their deposits fall outside DICGC cover. They sit at the village level below DCCBs.",
        basis="Banking Regulation Act, 1949, s. 3", lv="L3",
        doubt=(1, "Confirm s. 3 text after the 2020 amendment still excludes PACS."))
    k.o("Which institutions make up the long-term co-operative credit structure that finances investment in "
        "agriculture?",
        "SCARDBs and PCARDBs",
        ["StCBs and DCCBs", "PACS and UCBs", "RRBs and LABs"],
        "Long-term co-operative credit flows through State and Primary Co-operative Agriculture and Rural "
        "Development Banks, formerly called land development banks. StCBs, DCCBs and PACS form the short-term structure.",
        basis="concept", lv="L3")
    k.o("Consider the following statements about the Banking Regulation (Amendment) Act, 2020:\n"
        "1. It widened RBI's powers over co-operative banks in matters of management, capital and audit.\n"
        "2. It brought Primary Agricultural Credit Societies under RBI banking licences.\n"
        "3. It transferred supervision of urban co-operative banks to NABARD.\n"
        "Which of the statements given above is/are correct?",
        "1 only",
        [("2 only", "PACS stay outside the BR Act"), ("1 and 3 only", "UCBs are supervised by RBI"),
         ("1, 2 and 3", "statements 2 and 3 are false")],
        "The 2020 amendment reduced the dual control over co-operative banks by giving RBI more say over their "
        "management, capital and audit. PACS remain outside the Act, and urban co-operative banks stay under RBI supervision.",
        basis="Banking Regulation (Amendment) Act, 2020", lv="L4",
        doubt=(2, "Exact scope of RBI powers under the 2020 amendment summarised; reviewer to confirm wording."))
    k.o("A co-operative bank operating in more than one state is registered under which law?",
        "Multi-State Co-op Societies Act, 2002",
        ["Companies Act, 2013 (public company)", "Regional Rural Banks Act, 1976", "Co-operative Societies Act, 1912"],
        "Co-operatives with members and operations in more than one state are registered with the Central Registrar "
        "under the Multi-State Co-operative Societies Act, 2002. Their banking business is still regulated by RBI.",
        basis="Multi-State Co-operative Societies Act, 2002", lv="L3")
    k.o("Under the Regional Rural Banks Act, 1976, which of the following best describes the role of a sponsor bank?",
        "Holds capital and aids the RRB",
        ["Regulates the RRB's interest rates", "Audits the RRB on behalf of SEBI", "Insures the RRB's deposits"],
        "A sponsor bank subscribes to the RRB's share capital and provides managerial and financial support, such "
        "as training staff. Regulation stays with RBI and deposit insurance with DICGC.",
        basis="Regional Rural Banks Act, 1976", lv="L3")
    k.o("The setting up of Regional Rural Banks followed the recommendation of which body?",
        "Narasimham Working Group, 1975",
        ["Nachiket Mor Committee, 2013", "Gadgil Study Group, 1969", "Khusro Committee, 1989"],
        "The Working Group on Rural Banks chaired by M. Narasimham in 1975 proposed RRBs to combine the local feel of "
        "co-operatives with the business skills of commercial banks.",
        basis="concept", lv="L2")

    # ================= Public sector, private and foreign banks =================
    k.mt("bank-public")
    k.f("The State Bank of India was created in 1955 by taking over which bank?",
        "Imperial Bank of India",
        ["Allahabad Bank", "Bank of Hindustan", "Presidency Bank of Bombay"],
        "The State Bank of India Act, 1955 transferred the undertaking of the Imperial Bank of India to the new "
        "State Bank of India from 1 July 1955.",
        basis="State Bank of India Act, 1955", lv="L1")
    k.f("How many commercial banks were nationalised on 19 July 1969?",
        "14",
        ["6", "12", "20"],
        "Fourteen large private banks were nationalised in 1969, an action later given effect by the Banking "
        "Companies (Acquisition and Transfer of Undertakings) Act, 1970.",
        basis="Banking Companies (Acquisition and Transfer of Undertakings) Act, 1970", lv="L1")
    k.f("In which year were six more private banks nationalised in India's second round of bank nationalisation?",
        "1980",
        ["1975", "1978", "1991"],
        "Six banks were nationalised on 15 April 1980 under the Banking Companies (Acquisition and Transfer of "
        "Undertakings) Act, 1980.",
        basis="Banking Companies (Acquisition and Transfer of Undertakings) Act, 1980", lv="L1")
    k.f("The Imperial Bank of India was formed in 1921 by amalgamating the presidency banks of which places?",
        "Bengal, Bombay and Madras",
        ["Calcutta, Delhi and Madras", "Bengal, Bombay and Delhi", "Bombay, Madras and Lahore"],
        "The three presidency banks of Bengal, Bombay and Madras merged in 1921 to form the Imperial Bank of India, "
        "the forerunner of SBI.",
        basis="concept", lv="L2")
    k.f("Under which section of the Banking Regulation Act, 1949 does a company need an RBI licence to carry on "
        "banking business in India?",
        "Section 22",
        ["Section 5", "Section 35A", "Section 49A"],
        "Section 22 bars any company from carrying on banking business in India without a licence from RBI. "
        "Section 5 contains definitions and Section 35A gives RBI the power to issue directions.",
        basis="Banking Regulation Act, 1949, s. 22", lv="L2")
    k.o("Consider the following statements about nationalised banks:\n"
        "1. Nationalised banks are companies registered under the Companies Act.\n"
        "2. The 1970 Acquisition Act requires the Central Government to hold at least 51% of a nationalised bank's "
        "paid-up capital.\n"
        "3. Six banks were nationalised in the 1980 round.\n"
        "Which of the statements given above is/are correct?",
        "2 and 3 only",
        [("2 only", "statement 3 is also true"), ("1 and 3 only", "they are 'corresponding new banks', not companies"),
         ("1, 2 and 3", "statement 1 is false")],
        "Nationalised banks are 'corresponding new banks' constituted under the Acquisition Acts of 1970 and 1980, "
        "not companies, and six banks were taken over in 1980. The 1970 Act obliges the Centre to hold not less than 51% of their paid-up capital.",
        basis="Banking Companies (Acquisition and Transfer of Undertakings) Act, 1970, s. 3(2B)", lv="L4",
        doubt=(2, "The 51% floor is statutory but has been proposed for amendment; sub-section reference to verify."))
    k.o("The 1969 nationalisation covered private banks whose deposits were at least how much?",
        "₹50 crore",
        ["₹25 crore", "₹100 crore", "₹200 crore"],
        "Banks with deposits of ₹50 crore or more were nationalised in 1969. The 1980 round used a higher cut-off of "
        "₹200 crore.",
        basis="Banking Companies (Acquisition and Transfer of Undertakings) Act, 1970", lv="L3",
        trap="₹200 crore was the cut-off for the 1980 round.",
        doubt=(1, "Historical cut-off widely cited in exam material; reviewer to confirm."))
    k.o("RBI's first guidelines for the entry of new private sector banks after the 1991 reforms were issued in "
        "which year?",
        "1993",
        ["1985", "2001", "2013"],
        "The January 1993 guidelines opened banking to new private players and led to banks such as HDFC Bank and "
        "ICICI Bank. Further rounds followed in 2001 and 2013.",
        basis="RBI Guidelines on Entry of New Private Sector Banks, 1993", lv="L3")
    k.o("What distinguished RBI's 2016 guidelines for licensing universal banks in the private sector from earlier "
        "licensing rounds?",
        "Applications accepted at any time",
        ["Only state-owned promoters eligible", "Licences issued by Finance Ministry",
         "No minimum capital requirement"],
        "The 2016 'on tap' guidelines let eligible applicants apply throughout the year instead of waiting for "
        "occasional licensing windows. RBI still grants the licence under the Banking Regulation Act, 1949.",
        basis="RBI Guidelines for 'on tap' Licensing of Universal Banks in the Private Sector, 2016", lv="L3",
        doubt=(1, "Year of the on-tap universal bank guidelines (August 2016) to verify."))
    k.o("Consider the following statements about foreign banks in India:\n"
        "1. RBI's 2013 framework allows foreign banks to operate through wholly owned subsidiaries (WOS).\n"
        "2. A WOS is treated nearly on par with domestic banks, including on branch expansion.\n"
        "3. Foreign banks are not permitted to operate in India through branches.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "near national treatment of WOS is also correct"), ("2 and 3 only", "branch mode is permitted"),
         ("1, 2 and 3", "statement 3 is false")],
        "Under the 2013 WOS framework, foreign banks can choose a subsidiary, which gets near national treatment. "
        "The branch mode of presence remains permitted.",
        basis="RBI Scheme for Setting up of Wholly Owned Subsidiaries by Foreign Banks in India, 2013", lv="L4",
        doubt=(2, "Framework date (November 2013) and extent of 'near national treatment' to verify."))
    k.o("Consider the following statements about the State Bank of India:\n"
        "1. SBI was constituted under the State Bank of India Act, 1955, not the Companies Act.\n"
        "2. RBI held the majority stake in SBI when it was created.\n"
        "3. SBI's associate banks were set up under the State Bank of India (Subsidiary Banks) Act, 1959.\n"
        "Which of the statements given above is/are correct?",
        "1, 2 and 3",
        [("1 only", "statements 2 and 3 are also true"), ("1 and 3 only", "RBI was the majority holder at first"),
         ("2 and 3 only", "SBI is a statutory body under its own Act")],
        "SBI is a statutory bank created by its own 1955 Act, and RBI held its controlling stake until it was "
        "transferred to the Government of India. Its associate banks were constituted under the Subsidiary Banks Act, 1959.",
        basis="State Bank of India Act, 1955", lv="L4",
        doubt=(2, "RBI majority holding at creation and the 1959 Act name are well known but reviewer should confirm."))
    k.o("A new private sector bank is first incorporated as a public limited company under which Act, before RBI "
        "licenses it under the Banking Regulation Act, 1949?",
        "Companies Act, 2013",
        ["State Bank of India Act, 1955", "Banking Companies Act, 1970", "Multi-State Co-operative Act, 2002"],
        "A private bank is a banking company: it is incorporated under company law and then needs an RBI licence. "
        "Statutory banks like SBI and nationalised banks are constituted under their own Acts instead.",
        basis="Banking Regulation Act, 1949, s. 22", lv="L2")

    # ================= Scheduled and non-scheduled banks =================
    k.mt("bank-scheduled")
    k.f("A 'scheduled bank' in India is a bank included in which schedule?",
        "Second Schedule, RBI Act, 1934",
        ["Second Schedule, BR Act, 1949", "First Schedule, RBI Act, 1934", "Third Schedule, BR Act, 1949"],
        "Scheduled banks are those listed in the Second Schedule to the Reserve Bank of India Act, 1934. "
        "The Banking Regulation Act does not hold this list.",
        basis="Reserve Bank of India Act, 1934, s. 42(6)", lv="L1",
        trap="The schedule is in the RBI Act, not the Banking Regulation Act.")
    k.f("Which of the following is counted among scheduled commercial banks?",
        "Regional Rural Banks",
        ["Primary agricultural societies", "Nidhi companies", "Chit fund companies"],
        "RRBs are included in the Second Schedule to the RBI Act and are classed as scheduled commercial banks. "
        "PACS, Nidhis and chit funds are not banks.",
        basis="Reserve Bank of India Act, 1934, s. 42(6)", lv="L1")
    k.f("A scheduled bank maintains its cash reserve ratio balance with RBI under which provision?",
        "Section 42, RBI Act, 1934",
        ["Section 24, BR Act, 1949", "Section 18, BR Act, 1949", "Section 17, RBI Act, 1934"],
        "Section 42 of the RBI Act requires every scheduled bank to keep an average daily balance with RBI as cash "
        "reserve. Section 24 of the BR Act deals with SLR.",
        basis="Reserve Bank of India Act, 1934, s. 42(1)", lv="L2")
    k.f("The statutory liquidity ratio, which applies to banks whether scheduled or not, is prescribed under which "
        "provision?",
        "Section 24, BR Act, 1949",
        ["Section 42, RBI Act, 1934", "Section 22, BR Act, 1949", "Section 7, RBI Act, 1934"],
        "Section 24 of the Banking Regulation Act requires banks to keep liquid assets such as cash, gold and "
        "approved securities as SLR.",
        basis="Banking Regulation Act, 1949, s. 24", lv="L2")
    k.f("A bank that is not included in the Second Schedule to the RBI Act, 1934 is called a",
        "non-scheduled bank",
        ["sponsor bank", "lead bank", "payments bank"],
        "Banks outside the Second Schedule are non-scheduled banks. They may still be licensed banks under the "
        "Banking Regulation Act, 1949.",
        basis="Reserve Bank of India Act, 1934, s. 42(6)", lv="L1")
    k.f("Which authority includes a bank in the Second Schedule to the RBI Act, 1934?",
        "Reserve Bank of India",
        ["Ministry of Finance", "NABARD", "Parliament by statute"],
        "RBI directs the inclusion of a bank in the Second Schedule once it meets the conditions in section 42(6)(a) "
        "of the RBI Act.",
        basis="Reserve Bank of India Act, 1934, s. 42(6)(a)", lv="L1")
    k.o("Consider the following conditions for inclusion in the Second Schedule under section 42(6)(a) of the RBI "
        "Act, 1934:\n"
        "1. Paid-up capital and reserves of an aggregate value of not less than ₹5 lakh.\n"
        "2. Affairs not conducted in a manner detrimental to the interests of depositors.\n"
        "3. Branches in at least three states.\n"
        "Which of the above is/are conditions under the Act?",
        "1 and 2 only",
        [("1 only", "the depositor-interest test is also a condition"), ("2 and 3 only", "there is no multi-state test"),
         ("1, 2 and 3", "statement 3 is not a condition")],
        "Section 42(6)(a) requires a minimum of ₹5 lakh in paid-up capital and reserves and that the bank's affairs "
        "are not run against depositors' interests. It sets no condition on the spread of branches.",
        basis="Reserve Bank of India Act, 1934, s. 42(6)(a)", lv="L3",
        doubt=(2, "₹5 lakh is the statutory figure in s. 42(6)(a); confirm it has not been amended."))
    k.o("A non-scheduled banking company maintains its cash reserve under which provision?",
        "Section 18, BR Act, 1949",
        ["Section 42, RBI Act, 1934", "Section 24, BR Act, 1949", "Section 45-IA, RBI Act, 1934"],
        "Section 18 of the Banking Regulation Act requires banks that are not scheduled to keep a cash reserve. "
        "Scheduled banks keep CRR under section 42 of the RBI Act.",
        basis="Banking Regulation Act, 1949, s. 18", lv="L3",
        doubt=(1, "Section 18 reference for non-scheduled banks' cash reserve to verify."))
    k.o("Consider the following statements:\n"
        "1. Scheduled banks are eligible for loans, advances and refinance from RBI.\n"
        "2. Scheduled banks are exempt from maintaining the statutory liquidity ratio.\n"
        "3. Scheduled banks must maintain CRR balances with RBI.\n"
        "Which of the statements given above is/are correct?",
        "1 and 3 only",
        [("1 only", "the CRR obligation is also correct"), ("2 and 3 only", "SLR applies to scheduled banks"),
         ("1, 2 and 3", "statement 2 is false")],
        "Scheduled status brings access to RBI credit and refinance along with the CRR obligation. It brings no exemption from SLR, "
        "which applies under section 24 of the Banking Regulation Act.",
        basis="Reserve Bank of India Act, 1934, s. 42", lv="L3")
    k.o("In which of the following situations may RBI exclude a bank from the Second Schedule?",
        "It goes into liquidation",
        ["It opens a rural branch", "It changes its auditor", "It lists its shares"],
        "Section 42(6)(b) lets RBI exclude a bank whose capital and reserves fall below the floor, whose affairs harm "
        "depositors, or which goes into liquidation or ceases banking.",
        basis="Reserve Bank of India Act, 1934, s. 42(6)(b)", lv="L3",
        doubt=(1, "Grounds in s. 42(6)(b) summarised; reviewer to confirm."))
    k.o("Consider the following statements:\n"
        "1. A state co-operative bank can be a scheduled bank.\n"
        "2. An urban co-operative bank can never be included in the Second Schedule.\n"
        "3. Scheduled status is available only to commercial banks.\n"
        "Which of the statements given above is/are correct?",
        "1 only",
        [("2 only", "UCBs meeting the criteria can be scheduled"), ("1 and 3 only", "co-operative banks can be scheduled"),
         ("1, 2 and 3", "statements 2 and 3 are false")],
        "State co-operative banks and urban co-operative banks that meet the section 42(6) criteria are scheduled "
        "co-operative banks. Scheduled status is not limited to commercial banks.",
        basis="Reserve Bank of India Act, 1934, s. 42(6)", lv="L3")
    k.o("Consider the following statements:\n"
        "1. Every bank holding a licence under the Banking Regulation Act, 1949 is automatically a scheduled bank.\n"
        "2. Scheduled status is conferred under the RBI Act, 1934, while the licence is granted under the BR Act, 1949.\n"
        "3. A licensed bank can remain a non-scheduled bank.\n"
        "Which of the statements given above is/are correct?",
        "2 and 3 only",
        [("2 only", "statement 3 is also true"), ("1 and 2 only", "licensing does not confer scheduled status"),
         ("1, 2 and 3", "statement 1 is false")],
        "A licence under section 22 of the BR Act lets a company do banking, but inclusion in the Second Schedule is "
        "a separate decision under section 42(6) of the RBI Act. Non-scheduled licensed banks exist.",
        basis="Reserve Bank of India Act, 1934, s. 42(6)", lv="L4")

    # ================= Small finance banks and payment banks =================
    k.mt("bank-small")
    k.f("Which of the following can a payments bank NOT do?",
        "Give loans",
        ["Accept savings deposits", "Issue debit cards", "Send remittances"],
        "Payments banks may accept demand deposits, issue debit cards and handle remittances, but they cannot lend.",
        basis="RBI Guidelines for Licensing of Payments Banks, 2014", lv="L1")
    k.f("Differentiated banks such as payments banks and small finance banks were recommended by which committee?",
        "Nachiket Mor Committee",
        ["Narasimham Committee", "Malegam Committee", "Damodaran Committee"],
        "The Committee on Comprehensive Financial Services for Small Businesses and Low Income Households (2013), "
        "chaired by Nachiket Mor, proposed specialised banks for financial inclusion.",
        basis="concept", lv="L1")
    k.f("RBI issued the final guidelines for licensing small finance banks and payments banks in the private sector "
        "in which year?",
        "2014",
        ["2005", "2010", "2017"],
        "RBI released both sets of guidelines in November 2014, and in-principle approvals followed in 2015.",
        basis="RBI Guidelines for Licensing of Small Finance Banks in the Private Sector, 2014", lv="L2")
    k.f("Which card can a payments bank issue to its customers?",
        "Debit card",
        ["Credit card", "Charge card", "Co-branded credit card"],
        "Payments banks may issue ATM and debit cards. As they cannot lend, they cannot issue credit cards.",
        basis="RBI Guidelines for Licensing of Payments Banks, 2014", lv="L1")
    k.f("What is the main objective of small finance banks?",
        "Financial inclusion of the underserved",
        ["Financing large infrastructure projects", "Funding India's foreign trade alone", "Underwriting public share issues"],
        "Small finance banks aim to extend savings and credit to small business units, small and marginal farmers, "
        "micro and small industries and the unorganised sector.",
        basis="RBI Guidelines for Licensing of Small Finance Banks in the Private Sector, 2014", lv="L1")
    k.f("India Post Payments Bank was set up under which department of the Government of India?",
        "Department of Posts",
        ["Department of Financial Services", "Department of Telecommunications", "Department of Revenue"],
        "India Post Payments Bank was set up under the Department of Posts with full Government of India ownership "
        "and uses the post office network to reach customers.",
        basis="concept", lv="L1",
        doubt=(1, "Ownership and departmental control could change; reviewer to confirm."))
    k.o("Consider the following statements about payments banks:\n"
        "1. They can accept demand deposits such as savings and current account deposits.\n"
        "2. They cannot accept deposits from Non-Resident Indians.\n"
        "3. They can act as business correspondents of other banks.\n"
        "Which of the statements given above is/are correct?",
        "1, 2 and 3",
        [("1 only", "statements 2 and 3 are also true"), ("1 and 3 only", "NRI deposits are not allowed"),
         ("2 and 3 only", "demand deposits are allowed")],
        "Payments banks take demand deposits from residents, are barred from NRI deposits and may work as business "
        "correspondents of other banks.",
        basis="RBI Guidelines for Licensing of Payments Banks, 2014", lv="L3",
        doubt=(2, "NRI deposit bar is in the 2014 guidelines; confirm not relaxed by later operating guidelines."))
    k.o("Which activity is permitted to a small finance bank but not to a payments bank?",
        "Lending to small businesses",
        ["Accepting savings deposits", "Issuing debit cards", "Selling mutual fund units"],
        "Both bank types can take deposits, issue debit cards and distribute third-party products, but only a small "
        "finance bank can lend.",
        basis="RBI Guidelines for Licensing of Small Finance Banks in the Private Sector, 2014", lv="L2")
    k.o("Under the 2014 guidelines, which existing entities were allowed to apply to convert into small finance banks?",
        "NBFCs, MFIs and local area banks",
        ["Public sector banks and RRBs only", "Foreign bank branches in India", "Nidhi companies and chit funds"],
        "The guidelines allowed NBFCs, microfinance institutions and local area banks, among others, to convert into "
        "small finance banks.",
        basis="RBI Guidelines for Licensing of Small Finance Banks in the Private Sector, 2014", lv="L3")
    k.o("Because it cannot lend, a payments bank must deploy most of its demand deposit balances in",
        "SLR-eligible government securities",
        ["unsecured loans to small businesses", "equity shares of listed companies", "sub-investment grade corporate bonds"],
        "The guidelines require payments banks to invest the bulk of their deposits in SLR-eligible Government "
        "securities and treasury bills, keeping the rest with other banks.",
        basis="RBI Guidelines for Licensing of Payments Banks, 2014", lv="L3",
        doubt=(1, "Deployment rule (75% in SLR securities) summarised without the percentage; confirm unchanged."))
    k.o("Consider the following statements:\n"
        "1. RBI issued guidelines in 2019 for 'on tap' licensing of small finance banks.\n"
        "2. Payments banks may set up subsidiaries to carry on NBFC business.\n"
        "3. Small finance banks may lend to small business units.\n"
        "Which of the statements given above is/are correct?",
        "1 and 3 only",
        [("1 only", "SFBs can lend"), ("2 and 3 only", "payments banks cannot run NBFC subsidiaries"),
         ("1, 2 and 3", "statement 2 is false")],
        "RBI moved small finance bank licensing to an on-tap basis in December 2019, and SFBs are full lenders to "
        "small units. Payments banks cannot set up subsidiaries to undertake NBFC business.",
        basis="RBI Guidelines for 'on tap' Licensing of Small Finance Banks in the Private Sector, 2019", lv="L4",
        doubt=(2, "Year of SFB on-tap guidelines (December 2019) and the NBFC-subsidiary bar to verify."))
    k.o("Small finance banks and payments banks are together described as",
        "differentiated banks",
        ["universal banks", "development banks", "co-operative banks"],
        "They are niche or differentiated banks with a limited range of activities, unlike universal banks that may "
        "offer the full range of banking services.",
        basis="concept", lv="L2")

    # ================= Financial intermediation =================
    k.mt("bank-financial-intermediation")
    k.f("Financial intermediation mainly refers to",
        "moving funds from savers to borrowers",
        ["printing currency for the economy", "collecting taxes for government", "fixing prices of commodities"],
        "Intermediaries such as banks pool savings from surplus units and lend them to deficit units that need funds.",
        basis="concept", lv="L1")
    k.f("Which of the following is a financial intermediary?",
        "A commercial bank",
        ["The Election Commission", "The CAG of India", "A district court"],
        "A commercial bank accepts deposits and lends them out, which is the core of financial intermediation.",
        basis="concept", lv="L1")
    k.f("When companies raise funds directly from investors by issuing bonds or commercial paper instead of "
        "borrowing from banks, it is called",
        "disintermediation",
        ["securitisation", "nationalisation", "monetisation"],
        "Disintermediation means borrowers bypass banks and tap savers directly through the market.",
        basis="concept", lv="L2")
    k.f("Banks accept short-term deposits and give long-term loans. This role is called",
        "maturity transformation",
        ["credit rationing", "disinvestment", "deficit financing"],
        "By funding long-term loans with short-term deposits, banks transform maturities to suit both savers and "
        "borrowers.",
        basis="concept", lv="L1")
    k.f("Which of the following is an example of direct finance?",
        "A household buying a firm's bonds",
        ["A household making a bank deposit", "A firm taking a bank term loan", "A farmer borrowing from an RRB"],
        "In direct finance the saver holds the borrower's own security. Bank deposits and loans are indirect finance "
        "through an intermediary.",
        basis="concept", lv="L2")
    k.o("Consider the following statements:\n"
        "1. Adverse selection arises before a loan is made.\n"
        "2. Moral hazard refers to a borrower taking extra risk after receiving funds.\n"
        "3. Financial intermediaries cannot reduce either problem.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"), ("2 and 3 only", "intermediaries do reduce these problems"),
         ("1, 2 and 3", "statement 3 is false")],
        "Adverse selection is a pre-contract information problem and moral hazard a post-contract one. "
        "Banks reduce both by screening, collateral and monitoring.",
        basis="concept", lv="L3")
    k.o("The idea that depositors let a bank screen and monitor borrowers on their behalf, avoiding duplicated "
        "effort, is called",
        "delegated monitoring",
        ["credit rationing", "crowding out", "window dressing"],
        "A bank acts as the depositors' agent in monitoring loans, which is cheaper than each saver checking every "
        "borrower.",
        basis="concept", lv="L3")
    k.o("Which risk arises directly from the maturity and liquidity transformation done by banks?",
        "A run on deposits",
        ["Exchange-rate pass-through", "Fiscal drag", "Base effect"],
        "Because deposits are payable on demand while loans are long term, mass withdrawals can leave a solvent bank "
        "illiquid. Deposit insurance and lender-of-last-resort support address this risk.",
        basis="concept", lv="L3")
    k.o("A bank lends small deposits from thousands of savers across many unrelated borrowers. Which function of "
        "intermediation does this mainly illustrate?",
        "Risk transformation",
        ["Maturity mismatch", "Price discovery", "Currency issue"],
        "Pooling deposits and spreading loans across many borrowers diversifies risk, so each saver bears far less "
        "risk than lending directly.",
        basis="concept", lv="L3")
    k.o("Consider the following statements:\n"
        "1. A stockbroker matches buyers and sellers without issuing claims on itself.\n"
        "2. A bank issues its own liabilities (deposits) to acquire assets (loans).\n"
        "3. A mutual fund guarantees a fixed return to its unit holders.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"), ("2 and 3 only", "mutual funds give no guaranteed return"),
         ("1, 2 and 3", "statement 3 is false")],
        "Brokers are pure go-betweens, while banks are asset-transforming intermediaries. Mutual fund returns depend "
        "on the market value of the portfolio.",
        basis="concept", lv="L3")
    k.o("Which feature lets intermediaries lower the cost of lending compared with individual savers lending "
        "directly?",
        "Economies of scale in screening",
        ["Tax exemption on all income", "Power to print currency", "Freedom from regulation"],
        "Handling many loans spreads the fixed costs of information gathering and contracting, lowering the cost per "
        "loan.",
        basis="concept", lv="L2")
    k.o("The difference between the interest rate a bank charges borrowers and the rate it pays depositors is "
        "known as",
        "the intermediation spread",
        ["the yield curve", "the statutory liquidity ratio", "the money multiplier"],
        "The spread compensates the bank for its costs and risks in intermediating funds.",
        basis="concept", lv="L2")

    # ================= Functions of financial institutions =================
    k.mt("bank-functions")
    k.f("The primary functions of a commercial bank are",
        "accepting deposits and lending",
        ["issuing currency notes and coins", "regulating the stock exchanges", "collecting income tax for the state"],
        "Commercial banks primarily take deposits from the public and lend them out. Currency issue is a function of "
        "the central bank.",
        basis="Banking Regulation Act, 1949, s. 5(b)", lv="L1")
    k.f("Which of the following is an agency function of a commercial bank?",
        "Collecting cheques for customers",
        ["Renting safe deposit lockers", "Accepting fixed deposits", "Sanctioning a term loan"],
        "Agency functions are done as the customer's agent, such as collecting cheques and paying bills. Lockers are "
        "a general utility service, while deposits and loans are primary functions.",
        basis="concept", lv="L1")
    k.f("Which was the first development finance institution set up in India, in 1948?",
        "IFCI",
        ["ICICI", "IDBI", "SIDBI"],
        "The Industrial Finance Corporation of India was set up in 1948 to provide long-term finance to industry.",
        basis="Industrial Finance Corporation Act, 1948", lv="L1")
    k.f("NABARD was established in which year?",
        "1982",
        ["1964", "1969", "1990"],
        "NABARD was set up on 12 July 1982 under the NABARD Act, 1981 as the apex institution for agriculture and "
        "rural development finance.",
        basis="NABARD Act, 1981", lv="L1")
    k.f("SIDBI is the principal financial institution for which sector?",
        "Micro, small and medium enterprises",
        ["Housing finance for urban households", "Export credit insurance for traders", "Large public infrastructure projects"],
        "SIDBI was set up under the SIDBI Act, 1989 to promote, finance and develop MSMEs.",
        basis="Small Industries Development Bank of India Act, 1989", lv="L1")
    k.f("The core function of an insurance company is",
        "pooling and sharing risk",
        ["creating bank credit", "issuing government bonds", "setting policy rates"],
        "Insurers collect premiums from many policyholders and pay the few who suffer losses, spreading risk.",
        basis="concept", lv="L1")
    k.o("Consider the following statements about NBFCs:\n"
        "1. An NBFC cannot accept demand deposits.\n"
        "2. An NBFC cannot issue cheques drawn on itself.\n"
        "3. Deposits with an NBFC are covered by DICGC insurance.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "the cheque bar also applies"), ("2 and 3 only", "NBFC deposits are not insured"),
         ("1, 2 and 3", "statement 3 is false")],
        "NBFCs are not part of the payment and settlement system, cannot take demand deposits or issue cheques on "
        "themselves, and their deposits are not insured by DICGC.",
        basis="Reserve Bank of India Act, 1934, Chapter III-B", lv="L3")
    k.o("Which institution was set up under an Act of 1981 to finance, facilitate and promote India's foreign trade?",
        "EXIM Bank",
        ["ECGC", "NABARD", "IFCI"],
        "The Export-Import Bank of India was created under the EXIM Bank Act, 1981. ECGC provides export credit "
        "insurance and NABARD focuses on rural finance.",
        basis="Export-Import Bank of India Act, 1981", lv="L3",
        trap="NABARD's Act is also of 1981, but its mandate is rural, not foreign trade.")
    k.o("Consider the following statements about NABARD:\n"
        "1. It provides refinance to co-operative banks and RRBs.\n"
        "2. It manages the Rural Infrastructure Development Fund.\n"
        "3. It regulates stockbrokers registered with SEBI.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "RIDF is also run by NABARD"), ("2 and 3 only", "NABARD has no role over brokers"),
         ("1, 2 and 3", "statement 3 is false")],
        "NABARD refinances rural lenders and operates the RIDF for state rural infrastructure projects. "
        "Stockbrokers are regulated by SEBI.",
        basis="NABARD Act, 1981", lv="L3")
    k.o("Which development finance institution was set up under a 2021 Act to fund long-term infrastructure?",
        "NaBFID",
        ["IIFCL", "IDFC", "NHB"],
        "The National Bank for Financing Infrastructure and Development was created under the NaBFID Act, 2021. "
        "IIFCL is a government company, not a statutory DFI of 2021.",
        basis="National Bank for Financing Infrastructure and Development Act, 2021", lv="L3",
        doubt=(1, "Description of IIFCL in the explanation to verify."))
    k.o("Which function of RBI involves providing emergency liquidity to a solvent bank facing a temporary "
        "shortage of funds?",
        "Lender of last resort",
        ["Banker to government", "Custodian of forex", "Issuer of currency"],
        "As lender of last resort, RBI supplies emergency liquidity to banks to prevent a liquidity problem from "
        "becoming a wider crisis.",
        basis="concept", lv="L2")
    k.o("The National Housing Bank, set up under the National Housing Bank Act, 1987, was principally meant to",
        "promote housing finance institutions",
        ["regulate real estate developers", "fix home-loan interest rates for banks", "build public housing directly"],
        "NHB was created as the principal agency to promote housing finance institutions and to give them financial "
        "support such as refinance.",
        basis="National Housing Bank Act, 1987", lv="L3",
        doubt=(1, "Regulation of HFCs moved to RBI in 2019; item only tests NHB's founding purpose."))

    # ================= Structure of the Indian financial system =================
    k.mt("bank-structure")
    k.f("Along with financial markets, instruments and services, which element makes up a financial system?",
        "Financial institutions",
        ["Fiscal deficit", "Tax revenue", "Trade balance"],
        "A financial system is commonly described as having four components: institutions, markets, instruments and "
        "services.",
        basis="concept", lv="L1")
    k.f("The money market deals in funds with a maturity of",
        "up to one year",
        ["more than one year", "five to ten years", "over twenty years"],
        "The money market handles short-term funds of up to one year, while the capital market handles longer-term "
        "funds.",
        basis="concept", lv="L1")
    k.f("SEBI was given statutory powers under an Act passed in which year?",
        "1992",
        ["1988", "1999", "1956"],
        "SEBI was set up in 1988 as a non-statutory body and received statutory powers under the SEBI Act, 1992.",
        basis="Securities and Exchange Board of India Act, 1992", lv="L1",
        trap="1988 is when SEBI was first set up, without statutory powers.")
    k.f("Which body regulates the insurance sector in India?",
        "IRDAI",
        ["PFRDA", "SEBI", "NABARD"],
        "The Insurance Regulatory and Development Authority of India regulates insurance under the IRDA Act, 1999.",
        basis="Insurance Regulatory and Development Authority Act, 1999", lv="L1")
    k.f("Which body is the unified regulator for International Financial Services Centres in India?",
        "IFSCA",
        ["SEBI", "RBI", "IRDAI"],
        "The International Financial Services Centres Authority, based at GIFT City in Gandhinagar, regulates "
        "financial products, services and institutions in IFSCs.",
        basis="International Financial Services Centres Authority Act, 2019", lv="L1")
    k.f("The Reserve Bank of India began operations on 1 April of which year?",
        "1935",
        ["1921", "1947", "1949"],
        "RBI was set up under the RBI Act, 1934 and began operations on 1 April 1935. It was nationalised in 1949.",
        basis="Reserve Bank of India Act, 1934", lv="L1",
        trap="1949 is the year RBI was nationalised.")
    k.o("Consider the following statements about the Indian financial system:\n"
        "1. Moneylenders and indigenous bankers form part of its unorganised segment.\n"
        "2. The primary market deals in new issues, the secondary market in existing securities.\n"
        "3. The capital market deals only in government securities.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"), ("2 and 3 only", "capital market is not limited to G-secs"),
         ("1, 2 and 3", "statement 3 is false")],
        "The unorganised segment includes moneylenders and indigenous bankers, and markets split into primary and "
        "secondary. The capital market covers equity, corporate debt and government securities.",
        basis="concept", lv="L3")
    k.o("PFRDA, which regulates the National Pension System, received statutory status under an Act of which year?",
        "2013",
        ["1999", "2003", "2019"],
        "PFRDA was set up by executive order in 2003 and became statutory under the PFRDA Act, 2013.",
        basis="Pension Fund Regulatory and Development Authority Act, 2013", lv="L3",
        trap="2003 is when PFRDA was set up without statutory backing.",
        doubt=(1, "Interim PFRDA date (2003) in the explanation to verify."))
    k.o("Consider the following statements about IFSCA:\n"
        "1. It was established under the International Financial Services Centres Authority Act, 2019.\n"
        "2. Within IFSCs, it exercises powers that otherwise lie with RBI, SEBI, IRDAI and PFRDA.\n"
        "3. Its jurisdiction extends to all domestic banks across India.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "unified powers within IFSCs are also correct"), ("2 and 3 only", "its remit is limited to IFSCs"),
         ("1, 2 and 3", "statement 3 is false")],
        "IFSCA was created under the 2019 Act as a unified regulator that consolidates the powers of the domestic "
        "financial regulators within IFSCs. It has no jurisdiction over banking outside IFSCs.",
        basis="International Financial Services Centres Authority Act, 2019", lv="L3",
        doubt=(1, "Exact list of regulators whose powers IFSCA exercises to verify."))
    k.o("Which body, set up in 2010 by an executive decision, coordinates among financial sector regulators and is "
        "chaired by the Union Finance Minister?",
        "FSDC",
        ["FSLRC", "FMC", "FSB"],
        "The Financial Stability and Development Council is a non-statutory apex forum for financial stability and "
        "inter-regulatory coordination. FSLRC was a law-reform commission and FMC the former commodity regulator.",
        basis="concept", lv="L3",
        doubt=(1, "Set-up year (December 2010) to verify."))
    k.o("Which of the following pairs of market segment and regulator is incorrectly matched?",
        "Housing finance companies – IRDAI",
        ["Commodity derivatives – SEBI", "Payment systems – RBI", "Pension funds under NPS – PFRDA"],
        "Housing finance companies are not regulated by the insurance regulator. Commodity derivatives moved to SEBI "
        "after the Forward Markets Commission merged with it in 2015.",
        basis="concept", lv="L3")
    k.o("Under which Act does RBI regulate and supervise payment systems in India?",
        "Payment and Settlement Systems Act, 2007",
        ["Foreign Exchange Management Act, 1999", "Banking Regulation Act, 1949", "SARFAESI Act, 2002"],
        "The Payment and Settlement Systems Act, 2007 designates RBI as the authority to regulate and supervise "
        "payment systems.",
        basis="Payment and Settlement Systems Act, 2007", lv="L3")
