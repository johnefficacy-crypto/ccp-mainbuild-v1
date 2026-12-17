"""QRE-BANK-A part: Functions of the Reserve Bank of India; Non-Banking System."""

S = ["1 only", "2 only", "1 and 3 only", "1, 2 and 3"]
S2 = ["1 only", "2 only", "1 and 2 only", "1, 2 and 3"]


def stm(key, base):
    return key, [x for x in base if x != key]


def add_all(k):
    # ================= Banker to government and to banks =================
    k.mt("bank-banker-to-government-and-to-banks")
    k.f("When the Reserve Bank of India holds the cash reserves of commercial banks, it is performing its role as:",
        "Banker to banks", ["Issuer of currency", "Debt manager", "Controller of foreign exchange"],
        "Scheduled banks keep their cash reserve balances with RBI and settle inter-bank obligations through accounts held with it. This is the core of RBI's role as banker to banks.",
        basis="concept", trap="Holding bank reserves is a banker-to-banks function, not a currency-issue function.")
    k.f("Temporary advances given by RBI to the government to bridge short gaps between receipts and payments are called:",
        "Ways and Means Advances", ["Marginal Standing Facility", "Treasury Deposit Receipts", "Term Repo Advances"],
        "Ways and Means Advances are short-term accommodation that RBI provides to governments to cover temporary mismatches in cash flows. They are not meant to finance a permanent deficit.",
        basis="Reserve Bank of India Act, 1934, s. 17(5)", trap="The Marginal Standing Facility is for banks, not for governments.")
    k.f("RBI's role as 'lender of last resort' forms part of which of its functions?",
        "Banker to banks", ["Issuer of currency", "Banker to government", "Manager of foreign exchange"],
        "As banker to banks, RBI can provide emergency liquidity to banks facing temporary shortages when other sources dry up. This lender-of-last-resort support protects the stability of the banking system.",
        basis="concept")
    k.f("Who manages the public debt of the Central Government of India?",
        "Reserve Bank of India", ["Comptroller and Auditor General", "Securities and Exchange Board", "State Bank of India"],
        "As banker to the government, RBI manages the public debt of the Central Government, including issuing government securities. The CAG audits accounts but does not manage debt.",
        basis="Reserve Bank of India Act, 1934, s. 21")
    k.f("Treasury bills in India are issued by RBI on behalf of:",
        "Government of India", ["Commercial banks", "State Bank of India", "Ministry of Corporate Affairs"],
        "Treasury bills are short-term money market instruments of the Government of India that RBI auctions on its behalf. They are issued at a discount and redeemed at face value.",
        basis="concept")
    k.f("Commercial banks appointed by RBI to collect taxes and make payments on behalf of the government are known as:",
        "Agency banks", ["Lead banks", "Nodal banks", "Sponsor banks"],
        "RBI appoints certain banks as its agents to handle government receipts and payments at their branches. Such banks are called agency banks.",
        basis="concept", trap="Lead banks coordinate district credit plans; they are not the term for banks doing government business as RBI's agents.")
    k.o("Which section of the Reserve Bank of India Act, 1934 obliges RBI to transact the banking business of the Central Government?",
        "Section 20", [("Section 22", "deals with the sole right to issue bank notes"),
                       ("Section 42", "deals with cash reserves of scheduled banks"),
                       ("Section 49", "defines the bank rate")],
        "Section 20 places an obligation on RBI to accept money for, make payments for and carry out exchange and remittance operations of the Central Government. Section 21 then gives RBI the right to transact government business in India.",
        basis="Reserve Bank of India Act, 1934, s. 20", lv="L3",
        doubt=(1, "Section numbering for government-business provisions (s. 20 obligation vs s. 21 right) should be confirmed against the bare Act."))
    k.o("Under the Reserve Bank of India Act, 1934, Ways and Means Advances to the Central and State Governments must be repaid within what maximum period from the date of the advance?",
        "Three months", ["Six months", "One year", "Ninety-one days"],
        "Section 17(5) permits RBI to make advances to governments repayable not later than three months from the date of making the advance. This keeps them a temporary cash-management tool.",
        basis="Reserve Bank of India Act, 1934, s. 17(5)", lv="L3",
        doubt=(2, "Confirm the clause is s. 17(5) and that 'three months' is the statutory wording."))
    k.o("The system of Ways and Means Advances for the Central Government, which replaced the issue of ad hoc treasury bills, came into effect in:",
        "1997", ["1991", "1994", "2003"],
        "Automatic monetisation of the deficit through ad hoc treasury bills was ended and replaced by Ways and Means Advances from April 1997. The 1994 agreement between RBI and the government set the phase-out in motion.",
        basis="concept", lv="L3",
        doubt=(1, "Year 1997 (effective 1 April 1997) is standard; 1994 is the year of the first supplemental agreement."))
    key, w = stm("1 and 3 only", S)
    k.o("Consider the following statements:\n1. RBI transacts the business of a State Government on the basis of an agreement with that State.\n2. RBI automatically becomes banker to every State Government by statute, without any agreement.\n3. Scheduled banks maintain their cash reserve balances with RBI.\nWhich of the statements given above is/are correct?",
        key, w,
        "Section 21A of the RBI Act allows RBI to act as banker to a State Government by agreement, so statement 2 is wrong. Statement 3 reflects the banker-to-banks function under Section 42.",
        basis="Reserve Bank of India Act, 1934, s. 21A and s. 42", lv="L3")
    k.o("A State Government has used up its Ways and Means Advance limit but its account with RBI still shows a shortfall. The excess drawal is treated as:",
        "An overdraft", [("A term loan", "WMA and overdraft are short-term, not term loans"),
                          ("A market borrowing", "market borrowing is raised through securities auctions"),
                          ("A treasury bill", "treasury bills are instruments, not account drawals")],
        "When a government draws beyond its Ways and Means Advance limit, the excess is classified as an overdraft. RBI limits how long and how often such overdrafts may run.",
        basis="concept", lv="L3")
    k.o("Which description best fits RBI's role as lender of last resort?",
        "Liquidity to solvent banks under stress", [("Fresh capital to banks that have failed", "LoLR is liquidity support, not recapitalisation of insolvent banks"),
                                                    ("Direct loans to firms refused by banks", "RBI does not lend to the general public"),
                                                    ("A guarantee covering every bank deposit", "deposit insurance is DICGC's role")],
        "The lender of last resort provides temporary liquidity, usually against collateral, to banks that are fundamentally solvent but face a liquidity squeeze. It is not a bail-out of insolvent banks.",
        basis="concept", lv="L3")

    # ================= Issuer of currency and note issue =================
    k.mt("bank-issuer-of-currency-and-note-issue")
    k.f("Which section of the Reserve Bank of India Act, 1934 gives RBI the sole right to issue bank notes in India?",
        "Section 22", ["Section 17", "Section 42", "Section 45"],
        "Section 22 grants RBI the sole right to issue bank notes in India. This monopoly of note issue is a defining feature of a central bank.",
        basis="Reserve Bank of India Act, 1934, s. 22")
    k.f("Coins in India are issued by:",
        "Government of India", ["Reserve Bank of India", "State Bank of India", "Securities and Exchange Board"],
        "Coins are minted and issued by the Government of India under the Coinage Act, 2011. RBI only puts them into circulation.",
        basis="Coinage Act, 2011", trap="RBI distributes coins but the issuing authority is the Government of India.")
    k.f("The one-rupee note in India bears the signature of the:",
        "Finance Secretary", ["Governor of RBI", "Finance Minister", "Deputy Governor of RBI"],
        "The one-rupee note is issued by the Government of India and is signed by the Finance Secretary. Notes of other denominations are issued by RBI and signed by the Governor.",
        basis="concept")
    k.f("The system of note issue adopted by RBI in 1956 is known as the:",
        "Minimum Reserve System", ["Proportional Reserve System", "Fixed Fiduciary System", "Gold Standard System"],
        "An amendment in 1956 replaced the proportional reserve method with the Minimum Reserve System. Under it RBI must hold a fixed minimum of gold and foreign assets against notes issued.",
        basis="concept")
    k.f("Storehouses at bank branches where RBI keeps its stock of notes and coins for distribution are called:",
        "Currency chests", ["Treasury vaults", "Cash depots", "Note banks"],
        "Currency chests are maintained by banks on behalf of RBI to stock notes and coins. They help distribute currency efficiently across the country.",
        basis="concept")
    k.f("Which note-printing company is a wholly owned subsidiary of RBI?",
        "Bharatiya Reserve Bank Note Mudran", ["Security Printing and Minting Corp.", "India Security Press", "Currency Note Press Ltd"],
        "Bharatiya Reserve Bank Note Mudran Private Limited is wholly owned by RBI and runs presses at Mysuru and Salboni. The Security Printing and Minting Corporation of India is owned by the Government of India.",
        basis="concept", lv="L2")
    k.o("Under the Minimum Reserve System, RBI must hold reserves of at least ₹200 crore. What is the minimum gold component within this?",
        "₹115 crore", ["₹85 crore", "₹100 crore", "₹150 crore"],
        "The minimum reserve of ₹200 crore must include gold coin and bullion worth at least ₹115 crore. The balance can be held in foreign securities.",
        basis="Reserve Bank of India Act, 1934, s. 33", lv="L3",
        doubt=(1, "Figures are from the 1956 amendment; confirm the section (s. 33 vs s. 37) holding these limits."))
    k.o("Under the Reserve Bank of India Act, 1934, the issue of bank notes is conducted by which separate department of RBI?",
        "Issue Department", [("Banking Department", "kept separate from note issue by statute"),
                              ("Currency Management Department", "an administrative department, not the statutory one"),
                              ("Department of Government and Bank Accounts", "handles government and bank accounts")],
        "Section 23 requires the issue of bank notes to be conducted in an Issue Department kept wholly separate from the Banking Department. The assets of the Issue Department back the notes issued.",
        basis="Reserve Bank of India Act, 1934, s. 23", lv="L3",
        doubt=(1, "Confirm section 23 is the provision separating the Issue and Banking Departments."))
    key, w = stm("1 and 3 only", S)
    k.o("Consider the following statements:\n1. Denominations of bank notes are specified by the Central Government on the recommendation of RBI's Central Board.\n2. Coins in circulation are a liability of RBI.\n3. A series of bank notes can cease to be legal tender by a Central Government notification made on the recommendation of RBI's Central Board.\nWhich of the statements given above is/are correct?",
        key, w,
        "Section 24 links denominations to the Central Board's recommendation and Section 26(2) provides the demonetisation route. Coins are issued by, and are a liability of, the Government of India, so statement 2 is wrong.",
        basis="Reserve Bank of India Act, 1934, ss. 24 and 26(2)", lv="L3",
        doubt=(1, "Confirm demonetisation power sits in s. 26(2)."))
    k.o("Before the 1956 amendment, RBI's note issue was backed under which system?",
        "Proportional Reserve System", [("Minimum Reserve System", "introduced only in 1956"),
                                        ("Fixed Fiduciary System", "used in Britain, not by RBI"),
                                        ("Maximum Fiduciary System", "never adopted in India")],
        "From 1934 RBI followed a proportional reserve method that required gold and sterling to back a fixed share of notes issued. It was replaced by the Minimum Reserve System in 1956.",
        basis="concept", lv="L3",
        doubt=(1, "Standard textbook account; the original ratio (40 per cent) is deliberately not tested."))
    k.o("Under Section 24 of the Reserve Bank of India Act, 1934, the highest denomination of bank note that may be specified is:",
        "₹10,000", ["₹2,000", "₹5,000", "₹1,000"],
        "Section 24 allows notes of denominations specified by the Central Government, not exceeding ten thousand rupees. The ₹2,000 note was within, not at, this ceiling.",
        basis="Reserve Bank of India Act, 1934, s. 24", lv="L4",
        doubt=(2, "Statutory ceiling believed to be ten thousand rupees; confirm it has not been amended."))
    k.o("Which statement about RBI bank notes under Section 26 of the Reserve Bank of India Act, 1934 is correct?",
        "They are legal tender and guaranteed by the Centre", [("They are legal tender only in metro cities", "legal tender throughout India"),
                                                                 ("They are guaranteed by the State Governments", "the guarantee is by the Central Government"),
                                                                 ("They are not legal tender for taxes", "they are legal tender for all payments")],
        "Section 26(1) makes every RBI bank note legal tender at any place in India for the amount expressed on it. The note is also guaranteed by the Central Government.",
        basis="Reserve Bank of India Act, 1934, s. 26(1)", lv="L3",
        doubt=(1, "Wording of the guarantee clause should be checked against s. 26(1)."))

    # ================= RBI as monetary authority =================
    k.mt("bank-rbi-as-monetary-authority")
    k.f("If RBI sells government securities in the open market, the effect on liquidity in the banking system is that it is:",
        "Absorbed", ["Injected", "Left unchanged", "Doubled"],
        "When RBI sells securities, banks pay RBI and their reserves fall, so liquidity is absorbed. Buying securities has the opposite effect.",
        basis="concept")
    k.f("Which of the following is a qualitative (selective) instrument of monetary policy?",
        "Moral suasion", ["Cash reserve ratio", "Open market operations", "Bank rate"],
        "Moral suasion is persuasion of banks to follow a desired lending behaviour, so it is a qualitative tool. CRR, OMOs and bank rate act on the overall quantity of credit.",
        basis="concept")
    k.f("Who chairs the Monetary Policy Committee of India?",
        "Governor of RBI", ["Finance Minister", "Chief Economic Adviser", "Finance Secretary"],
        "The Governor of RBI is the ex officio chairperson of the Monetary Policy Committee. The government is represented only through the members it appoints.",
        basis="Reserve Bank of India Act, 1934, s. 45ZB")
    k.f("The repo rate is the rate at which:",
        "RBI lends to banks against securities", ["Banks lend to RBI overnight", "Banks lend to their borrowers", "RBI rediscounts bills of exchange"],
        "Under a repo, RBI provides short-term funds to banks against government securities with an agreement to repurchase them. Rediscounting of bills relates to the bank rate.",
        basis="concept")
    k.f("How many members does the Monetary Policy Committee have?",
        "Six", ["Five", "Seven", "Nine"],
        "The Monetary Policy Committee has six members: three from RBI and three appointed by the Central Government. Decisions are taken by majority vote.",
        basis="Reserve Bank of India Act, 1934, s. 45ZB")
    k.f("To curb inflation, which of the following actions by RBI would be appropriate?",
        "Raising the cash reserve ratio", ["Buying government securities", "Lowering the repo rate", "Cutting the bank rate"],
        "A higher cash reserve ratio locks up more bank funds with RBI and reduces lending capacity. The other actions expand liquidity and would add to inflationary pressure.",
        basis="concept", lv="L2")
    k.o("Under Section 45ZA of the Reserve Bank of India Act, 1934, the inflation target is determined by:",
        "Centre, in consultation with RBI", [("RBI's Central Board acting alone", "the Board has no role in fixing the target"),
                                              ("The Monetary Policy Committee", "the MPC sets the policy rate to meet the target"),
                                              ("Parliament by a joint resolution", "the target is notified by the government")],
        "Section 45ZA empowers the Central Government, in consultation with RBI, to determine the inflation target once in every five years. The MPC then sets the policy rate to achieve it.",
        basis="Reserve Bank of India Act, 1934, s. 45ZA", lv="L3")
    key, w = stm("1 and 2 only", S2)
    k.o("Consider the following statements about the Monetary Policy Committee:\n1. Three of its members are appointed by the Central Government.\n2. One member is an officer of RBI nominated by the Central Board.\n3. Members appointed by the Central Government are eligible for re-appointment.\nWhich of the statements given above is/are correct?",
        key, w,
        "The MPC comprises the Governor, the Deputy Governor in charge of monetary policy, one RBI officer nominated by the Central Board and three persons appointed by the Central Government. External members hold office for four years and are not eligible for re-appointment.",
        basis="Reserve Bank of India Act, 1934, s. 45ZB", lv="L3",
        doubt=(1, "Non-re-appointment of external members is in the tenure provision following s. 45ZB; confirm it is unchanged."))
    k.o("If RBI fails to meet the inflation target for three consecutive quarters, the RBI Act requires it to:",
        "Report reasons and remedies to Centre", [("Seek a fresh approval from Parliament", "the report goes to the Central Government"),
                                                      ("Dissolve and reconstitute the MPC", "no such consequence exists"),
                                                      ("Revise the inflation target itself", "only the Centre sets the target")],
        "Failure is defined by the framework as missing the target band for three consecutive quarters. RBI must then report to the Central Government the reasons, the remedial actions and the estimated time to return to target.",
        basis="Reserve Bank of India Act, 1934, Chapter IIIF", lv="L4",
        doubt=(2, "Failure provision believed to be s. 45ZN; section not cited in the stem for that reason."))
    k.o("Section 49 of the Reserve Bank of India Act, 1934 defines the bank rate as the standard rate at which RBI:",
        "Buys or rediscounts bills of exchange", [("Lends overnight to banks under repo", "that is the repo rate"),
                                                  ("Absorbs surplus liquidity from banks", "that is the reverse repo or SDF rate"),
                                                  ("Pays interest on banks' CRR balances", "no interest is paid on CRR balances")],
        "Section 49 requires RBI to publish the standard rate at which it is prepared to buy or rediscount bills of exchange or other eligible commercial paper. This is the bank rate.",
        basis="Reserve Bank of India Act, 1934, s. 49", lv="L3",
        doubt=(1, "Statutory definition paraphrased; check exact wording of s. 49."))
    k.o("Following the 2016 amendment, the Preamble of the Reserve Bank of India Act, 1934 describes the primary objective of monetary policy as:",
        "Price stability with growth in mind", [("Full employment for all workers", "not the stated objective"),
                                                ("Stability of the exchange rate", "not the stated objective"),
                                                ("Maximum economic growth rate", "growth is to be kept in mind, not maximised")],
        "The amended Preamble states that the primary objective of monetary policy is to maintain price stability while keeping in mind the objective of growth. This gave statutory backing to flexible inflation targeting.",
        basis="Reserve Bank of India Act, 1934, Preamble (as amended by the Finance Act, 2016)", lv="L3",
        doubt=(1, "Amendment vehicle (Finance Act, 2016) should be confirmed."))
    k.o("In a meeting of the Monetary Policy Committee, if the votes are equally divided, the outcome is decided by:",
        "The Governor's casting vote", [("The Finance Ministry", "the government has no vote in the MPC"),
                                        ("The Central Board of RBI", "the Board does not vote on policy rates"),
                                        ("Re-voting until a majority", "the Act provides a casting vote")],
        "MPC decisions are taken by majority of members present and voting. In a tie, the Governor, or in his absence the Deputy Governor member, has a second or casting vote.",
        basis="Reserve Bank of India Act, 1934, Chapter IIIF", lv="L3",
        doubt=(1, "Casting-vote provision believed to be s. 45ZI; section deliberately not cited."))

    # ================= Regulator and supervisor of the banking system =================
    k.mt("bank-regulator-and-supervisor-of-the-banking-system")
    k.f("Under the Banking Regulation Act, 1949, a company needs a licence from which body to carry on banking business in India?",
        "Reserve Bank of India", ["Ministry of Finance", "Registrar of Companies", "Indian Banks' Association"],
        "Section 22 of the Banking Regulation Act requires every banking company to hold a licence issued by RBI. Without it a company cannot carry on banking business in India.",
        basis="Banking Regulation Act, 1949, s. 22")
    k.f("The Board for Financial Supervision was set up under RBI in:",
        "1994", ["1991", "1998", "2004"],
        "The Board for Financial Supervision was constituted in 1994 to give undivided attention to supervision of banks and financial institutions. It functions under the Central Board of RBI.",
        basis="concept", lv="L2", doubt=(1, "Year 1994 is standard; confirm month (November 1994)."))
    k.f("The principal Act under which RBI regulates commercial banks in India is the:",
        "Banking Regulation Act, 1949", ["Companies Act, 2013", "Negotiable Instruments Act, 1881", "SARFAESI Act, 2002"],
        "The Banking Regulation Act, 1949 contains the core provisions on licensing, management, inspection and directions to banks. The RBI Act deals mainly with RBI's own constitution and functions.",
        basis="Banking Regulation Act, 1949")
    k.f("Banks maintain the Statutory Liquidity Ratio under which provision?",
        "Section 24, Banking Regulation Act", ["Section 42, RBI Act", "Section 22, RBI Act", "Section 35, Banking Regulation Act"],
        "Section 24 of the Banking Regulation Act requires banks to maintain a specified share of liabilities in liquid assets such as government securities. Section 42 of the RBI Act deals with CRR instead.",
        basis="Banking Regulation Act, 1949, s. 24", lv="L2")
    k.f("RBI's Prompt Corrective Action framework is mainly meant to:",
        "Intervene early in weak banks", ["Fix deposit interest rates", "Issue bank licences", "Raise capital for banks"],
        "Prompt Corrective Action sets trigger points on capital, asset quality and leverage. Breaching them leads to corrective restrictions before a bank's position worsens.",
        basis="concept")
    k.f("Which body is the regulator of payment systems under the Payment and Settlement Systems Act, 2007?",
        "Reserve Bank of India", ["National Payments Corporation", "Ministry of Finance", "Securities and Exchange Board"],
        "The Payment and Settlement Systems Act, 2007 designates RBI as the authority to regulate and supervise payment systems. NPCI is an operator authorised by RBI.",
        basis="Payment and Settlement Systems Act, 2007", trap="NPCI runs payment systems; RBI regulates them.")
    k.o("Which section of the Banking Regulation Act, 1949 empowers RBI to carry out inspection of a banking company?",
        "Section 35", [("Section 22", "deals with licensing"),
                       ("Section 24", "deals with the SLR"),
                       ("Section 5", "contains definitions")],
        "Section 35 empowers RBI to inspect any banking company and its books and accounts. Its findings can lead to directions or other supervisory action.",
        basis="Banking Regulation Act, 1949, s. 35", lv="L3",
        doubt=(1, "Section number standard in exam material; confirm."))
    k.o("Under which section of the Banking Regulation Act, 1949 can RBI issue directions to banking companies in the public interest or in the interest of depositors?",
        "Section 35A", [("Section 36AA", "deals with removal of managerial persons"),
                        ("Section 22", "deals with licensing"),
                        ("Section 45", "deals with moratorium and reconstruction")],
        "Section 35A lets RBI issue binding directions to banks in the public interest, in the interest of banking policy or to protect depositors. Banks are bound to comply.",
        basis="Banking Regulation Act, 1949, s. 35A", lv="L3",
        doubt=(1, "Confirm s. 36AA is removal of managerial persons (used as distractor)."))
    key, w = stm("1 and 2 only", S2)
    k.o("Consider the following elements of 'banking' as defined in Section 5(b) of the Banking Regulation Act, 1949:\n1. Accepting deposits of money from the public for lending or investment.\n2. Deposits being repayable on demand or otherwise and withdrawable by cheque, draft, order or otherwise.\n3. Deposits being accepted only from members of the company.\nWhich of the above form part of the definition?",
        key, w,
        "Section 5(b) defines banking as accepting public deposits for lending or investment, repayable on demand or otherwise and withdrawable by cheque, draft, order or otherwise. Accepting deposits only from members is the opposite of a public deposit.",
        basis="Banking Regulation Act, 1949, s. 5(b)", lv="L3")
    k.o("The Banking Regulation (Amendment) Act, 2020 mainly strengthened RBI's regulatory powers over:",
        "Co-operative banks", [("Regional rural banks", "RRBs were not the focus of the amendment"),
                               ("Payment banks", "governed by licensing guidelines"),
                               ("Housing finance companies", "regulation moved to RBI through the 2019 Finance Act")],
        "The 2020 amendment extended more provisions of the Banking Regulation Act to co-operative banks, covering management, capital and audit. It reduced the effects of dual control by RBI and State Registrars.",
        basis="Banking Regulation (Amendment) Act, 2020", lv="L3",
        doubt=(1, "Scope of the amendment summarised; details of co-operative bank provisions not tested."))
    k.o("Under Section 45 of the Banking Regulation Act, 1949, an order of moratorium on a banking company is made by:",
        "The Centre, on RBI's application", [("RBI acting entirely on its own", "RBI applies; the Central Government orders"),
                                              ("The High Court on a petition", "court-ordered moratorium was replaced"),
                                              ("The DICGC on a depositor claim", "DICGC insures deposits only")],
        "Section 45 lets the Central Government, on an application by RBI, place a banking company under moratorium for a limited period. During this time RBI may prepare a scheme of reconstruction or amalgamation.",
        basis="Banking Regulation Act, 1949, s. 45", lv="L4",
        doubt=(2, "Moratorium mechanics paraphrased; confirm the applicant/ordering authority wording in s. 45(1)."))
    k.o("In the CAMELS supervisory rating used for banks, the letter 'L' stands for:",
        "Liquidity", ["Leverage", "Lending", "Legal risk"],
        "CAMELS rates Capital adequacy, Asset quality, Management, Earnings, Liquidity and Systems and controls. Leverage is captured indirectly through capital adequacy.",
        basis="concept", lv="L2",
        doubt=(1, "The 'S' is read as 'Systems and controls' in Indian usage and 'Sensitivity to market risk' elsewhere; only 'L' is tested."))

    # ================= Housing finance companies =================
    k.mt("bank-housing-finance-companies")
    k.f("The National Housing Bank was established in:",
        "1988", ["1982", "1992", "1999"],
        "The National Housing Bank was set up in July 1988 under the National Housing Bank Act, 1987. It is the apex institution for housing finance.",
        basis="National Housing Bank Act, 1987")
    k.f("Regulation of housing finance companies was transferred from the National Housing Bank to RBI in:",
        "2019", ["2014", "2016", "2021"],
        "The Finance (No. 2) Act, 2019 moved regulatory powers over housing finance companies from NHB to RBI. NHB kept the supervisory role.",
        basis="Finance (No. 2) Act, 2019")
    k.f("After regulation moved to RBI, which body continued to supervise housing finance companies?",
        "National Housing Bank", ["SEBI", "NABARD", "SIDBI"],
        "RBI regulates housing finance companies, while NHB continues to carry out their supervision. NABARD and SIDBI serve agriculture and small industry.",
        basis="concept")
    k.f("Housing finance companies are treated by RBI as a category of:",
        "Non-banking financial companies", ["Scheduled commercial banks", "Co-operative banks", "Development financial institutions"],
        "Housing finance companies are NBFCs whose principal business is providing finance for housing. They are not banks and cannot accept demand deposits.",
        basis="concept")
    k.f("The National Housing Bank was set up under the:",
        "National Housing Bank Act, 1987", ["Housing Finance Act, 1988", "Reserve Bank of India Act, 1934", "Companies Act, 1956"],
        "NHB is a statutory body created by the National Housing Bank Act, 1987. It began operations in 1988.",
        basis="National Housing Bank Act, 1987", lv="L2")
    k.f("Which support does the National Housing Bank mainly provide to housing finance companies and banks?",
        "Refinance", ["Deposit insurance", "Note issue", "Credit rating"],
        "NHB provides refinance to housing finance companies and banks for their housing loans. Deposit insurance is DICGC's role.",
        basis="concept")
    key, w = stm("1 and 2 only", S2)
    k.o("Consider the following statements about the 2019 change in the housing finance framework:\n1. Regulation of housing finance companies passed from NHB to RBI.\n2. NHB continues to supervise housing finance companies.\n3. Housing finance companies ceased to be NBFCs.\nWhich of the statements given above is/are correct?",
        key, w,
        "From 2019 RBI regulates housing finance companies while NHB supervises them. They remain a category of NBFC, so statement 3 is wrong.",
        basis="Finance (No. 2) Act, 2019", lv="L3")
    k.o("The transfer of regulatory powers over housing finance companies from NHB to RBI was effected through amendments made by the:",
        "Finance (No. 2) Act, 2019", [("Banking Regulation (Amendment) Act, 2020", "dealt with co-operative banks"),
                                      ("Insolvency and Bankruptcy Code, 2016", "deals with insolvency resolution"),
                                      ("Finance Act, 2016", "amended the RBI Act for monetary policy")],
        "The Finance (No. 2) Act, 2019 amended the National Housing Bank Act, 1987 to vest regulation of housing finance companies in RBI. This took effect in August 2019.",
        basis="Finance (No. 2) Act, 2019", lv="L3",
        doubt=(1, "Effective date (9 August 2019) quoted from memory; only the Act is tested."))
    k.o("Under RBI's scale-based regulatory framework for NBFCs, housing finance companies are placed in the:",
        "Middle layer or above", [("Base layer only", "HFCs are excluded from the base layer"),
                                  ("Top layer only", "the top layer is ideally empty"),
                                  ("Outside the framework", "HFCs are covered by the framework")],
        "The framework places all housing finance companies in at least the middle layer, irrespective of size. Larger ones may be identified for the upper layer.",
        basis="RBI Circular – Scale Based Regulation (SBR): A Revised Regulatory Framework for NBFCs, 22 October 2021", lv="L3",
        doubt=(1, "Middle-layer placement of HFCs as per the 2021 SBR circular."))
    k.o("The share capital of the National Housing Bank, earlier held by RBI, is held by:",
        "Government of India", [("SBI", "never the owner of NHB"),
                                ("RBI jointly with NABARD", "RBI's stake was transferred out"),
                                ("Listed shareholders", "NHB is not listed")],
        "RBI's entire stake in NHB was transferred to the Government of India under the 2019 amendments. NHB is wholly owned by the Government of India.",
        basis="Finance (No. 2) Act, 2019", lv="L3",
        doubt=(2, "Ownership transfer believed completed in 2019; confirm no subsequent change."))
    k.o("Which statement about deposit acceptance by housing finance companies is correct?",
        "Only HFCs permitted by RBI take deposits", [("No HFC may accept any public deposits", "deposit-taking HFCs exist"),
                                                            ("Every HFC may freely accept demand deposits", "demand deposits are barred for NBFCs"),
                                                            ("HFC deposits carry DICGC insurance", "DICGC covers bank deposits only")],
        "A housing finance company can accept public deposits only if its certificate of registration permits it. Even then it cannot accept demand deposits, and such deposits carry no DICGC cover.",
        basis="concept", lv="L3",
        doubt=(1, "Deposit-taking permission now granted by RBI as regulator; legacy NHB permissions continue."))
    k.o("A new company wishes to start business as a housing finance institution. From which body must it obtain its certificate of registration?",
        "Reserve Bank of India", [("National Housing Bank", "granted registration before 2019"),
                                  ("Ministry of Housing", "has no registration role"),
                                  ("SEBI", "regulates securities markets")],
        "Since the 2019 transfer, the certificate of registration required under the National Housing Bank Act is issued by RBI. NHB issued it before that change.",
        basis="National Housing Bank Act, 1987, s. 29A", lv="L4",
        doubt=(2, "Registration provision believed to be s. 29A of the NHB Act, with powers now exercised by RBI."))

    # ================= NBFC categories and classification =================
    k.mt("bank-nbfc-categories-and-classification")
    k.f("In 2019, RBI merged Asset Finance Companies, Loan Companies and Investment Companies into a single category called:",
        "Investment and Credit Company", ["Core Investment Company", "Infrastructure Finance Company", "Mortgage Guarantee Company"],
        "To simplify classification, RBI merged the three categories into Investment and Credit Companies in 2019. Their regulatory treatment was harmonised.",
        basis="concept", lv="L2")
    k.f("Which NBFC category enables consent-based sharing of a customer's financial information between institutions?",
        "Account Aggregator", ["Peer to Peer Lender", "Core Investment Company", "Factor"],
        "An NBFC-Account Aggregator collects and transfers financial data only with the customer's explicit consent. It does not use the data for its own business.",
        basis="RBI Master Direction – NBFC – Account Aggregator (Reserve Bank) Directions, 2016")
    k.f("An NBFC that provides an online platform bringing lenders and borrowers together is called:",
        "NBFC-P2P", ["NBFC-MFI", "NBFC-AA", "NBFC-IFC"],
        "NBFC-P2P is a peer to peer lending platform that matches lenders and borrowers. It acts as an intermediary and does not lend on its own balance sheet.",
        basis="RBI Master Direction – NBFC – Peer to Peer Lending Platform (Reserve Bank) Directions, 2017")
    k.f("Chit fund companies in India are regulated by:",
        "State Governments", ["RBI", "SEBI", "IRDAI"],
        "Chit funds are governed by the Chit Funds Act, 1982, administered by State Governments. They are therefore exempt from RBI registration as NBFCs.",
        basis="Chit Funds Act, 1982")
    k.f("NBFCs whose principal business is factoring are governed by the:",
        "Factoring Regulation Act, 2011", ["SARFAESI Act, 2002", "Companies Act, 2013", "Banking Regulation Act, 1949"],
        "The Factoring Regulation Act, 2011 provides the legal framework for factoring and the registration of factors. NBFC-Factors are registered with RBI under it.",
        basis="Factoring Regulation Act, 2011", lv="L2")
    k.f("On the basis of liabilities, NBFCs are broadly classified as:",
        "Deposit-taking and non-deposit-taking", ["Scheduled and non-scheduled", "Public sector and private sector", "Urban-based and rural-based NBFCs"],
        "NBFCs are classified by whether they accept public deposits (NBFC-D) or not (NBFC-ND). The scheduled and non-scheduled split applies to banks.",
        basis="concept")
    k.o("Under RBI's principal business criteria, a company is treated as an NBFC when:",
        "Financial assets and income each exceed 50%", [("Its loans alone exceed half its total assets", "both the asset and the income tests apply"),
                                                        ("It holds a banking licence from RBI", "a bank is not an NBFC"),
                                                        ("Its public deposits exceed its capital", "deposits are not the test")],
        "A company is treated as carrying on financial business as its principal business when financial assets exceed 50 per cent of total assets and income from them exceeds 50 per cent of gross income. Both conditions must hold.",
        basis="concept", lv="L3",
        doubt=(1, "The '50-50' principal business test is long-standing RBI practice; confirm it has not been revised."))
    key, w = stm("1 and 3 only", S)
    k.o("Consider the following statements about NBFC-Account Aggregators:\n1. They transfer financial information only with the customer's explicit consent.\n2. They may use the data received to support their own lending business.\n3. They are registered with and regulated by RBI.\nWhich of the statements given above is/are correct?",
        key, w,
        "Account Aggregators move data only on the customer's consent and are barred from using it for their own business. They are a category of NBFC regulated by RBI.",
        basis="RBI Master Direction – NBFC – Account Aggregator (Reserve Bank) Directions, 2016", lv="L3",
        doubt=(1, "Restriction on using customer data for own purposes paraphrased from the 2016 Directions."))
    k.o("Which of the following entities engaged in financial activity is NOT required to register with RBI as an NBFC because it is regulated elsewhere?",
        "Nidhi company", [("Investment and Credit Company", "must register with RBI"),
                          ("Infrastructure Finance Company", "must register with RBI"),
                          ("NBFC-Micro Finance Institution", "must register with RBI")],
        "Nidhi companies are regulated by the Ministry of Corporate Affairs under the Companies Act, so they are exempt from RBI registration. The other categories are RBI-registered NBFCs.",
        basis="concept", lv="L3",
        doubt=(1, "Exemption of Nidhi companies from s. 45-IA registration is by RBI notification."))
    k.o("A Core Investment Company is an NBFC whose business is mainly:",
        "Holding shares of group companies", [("Financing infrastructure projects", "that is an IFC"),
                                              ("Lending to low-income households", "that is an NBFC-MFI"),
                                              ("Buying trade receivables", "that is a factor")],
        "A Core Investment Company carries on the business of acquiring shares and securities, mostly in its own group companies. It does not trade in these investments.",
        basis="concept", lv="L3")
    k.o("Which section of the Reserve Bank of India Act, 1934 requires an NBFC to obtain a certificate of registration before commencing business?",
        "Section 45-IA", [("Section 45-IB", "deals with liquid assets"),
                          ("Section 45-IC", "deals with the reserve fund"),
                          ("Section 45ZB", "deals with the MPC")],
        "Section 45-IA bars an NBFC from commencing or carrying on business without a certificate of registration from RBI and a minimum net owned fund. Sections 45-IB and 45-IC deal with liquid assets and the reserve fund.",
        basis="Reserve Bank of India Act, 1934, s. 45-IA", lv="L3")
    k.o("The term 'non-banking financial company' is defined in which provision of the Reserve Bank of India Act, 1934?",
        "Section 45-I(f)", [("Section 45-IA", "deals with registration"),
                            ("Section 17", "deals with RBI's business"),
                            ("Section 42", "deals with cash reserves")],
        "Chapter IIIB of the RBI Act contains the definitions, with Section 45-I(f) defining a non-banking financial company. Section 45-IA then deals with registration.",
        basis="Reserve Bank of India Act, 1934, s. 45-I(f)", lv="L4",
        doubt=(1, "Clause letter (f) of s. 45-I should be confirmed."))

    # ================= NBFC vs bank — distinction =================
    k.mt("bank-nbfc-vs-bank-distinction")
    k.f("Which type of deposit is an NBFC NOT allowed to accept?",
        "Demand deposits", ["Term deposits", "Recurring deposits", "Fixed deposits"],
        "NBFCs cannot accept demand deposits, which only banks may accept. Deposit-taking NBFCs may accept term deposits subject to RBI norms.",
        basis="concept")
    k.f("Are deposits with an NBFC covered by deposit insurance from DICGC?",
        "No, they are not covered", ["Yes, fully covered", "Yes, up to a fixed limit", "Only for senior citizens"],
        "DICGC insurance is available only for bank deposits. Depositors of NBFCs have no such cover.",
        basis="concept")
    k.f("An NBFC cannot issue cheques drawn on itself because it:",
        "Is outside the payment system", ["Has no registration with RBI", "Pays no income tax at all", "Is not allowed to make loans"],
        "NBFCs do not form part of the payment and settlement system, so they cannot issue cheques drawn on themselves. Banks can.",
        basis="concept")
    k.f("RBI regulates NBFCs mainly under which statute?",
        "RBI Act, 1934", ["Banking Regulation Act, 1949", "Companies Act, 2013", "SEBI Act, 1992"],
        "NBFCs are regulated under Chapter IIIB of the Reserve Bank of India Act, 1934. Banks are regulated mainly under the Banking Regulation Act, 1949.",
        basis="Reserve Bank of India Act, 1934, Chapter IIIB")
    k.f("The cash reserve ratio requirement applies to:",
        "Scheduled banks", ["Deposit-taking NBFCs", "Housing finance companies", "Microfinance NBFCs"],
        "Scheduled banks must keep the cash reserve ratio with RBI under Section 42 of the RBI Act. NBFCs are not subject to it.",
        basis="Reserve Bank of India Act, 1934, s. 42")
    k.f("Which of the following can be offered by a bank but not by an NBFC?",
        "Savings bank account", ["Vehicle loan", "Gold loan", "Fixed deposit"],
        "A savings bank account is a demand deposit with cheque or withdrawal facility, which only banks may offer. NBFCs can give loans and some may accept term deposits.",
        basis="concept")
    key, w = stm("1 and 3 only", S)
    k.o("Consider the following statements:\n1. An NBFC cannot accept demand deposits.\n2. Deposits with a deposit-taking NBFC are insured by DICGC.\n3. An NBFC does not form part of the payment and settlement system.\nWhich of the statements given above is/are correct?",
        key, w,
        "NBFCs cannot accept demand deposits and are outside the payment and settlement system. DICGC insurance does not extend to NBFC deposits, so statement 2 is wrong.",
        basis="concept", lv="L3")
    k.o("Section 45-IC of the Reserve Bank of India Act, 1934 requires every NBFC to transfer to a reserve fund, before declaring dividend, at least what share of its net profit each year?",
        "20 per cent", ["10 per cent", "25 per cent", "15 per cent"],
        "Section 45-IC requires an NBFC to create a reserve fund and transfer not less than twenty per cent of its net profit each year before any dividend. Withdrawal from the fund needs RBI's approval.",
        basis="Reserve Bank of India Act, 1934, s. 45-IC", lv="L4",
        doubt=(1, "Statutory 20 per cent transfer believed unchanged since insertion in 1997."))
    k.o("Under Section 45-IB of the Reserve Bank of India Act, 1934, a deposit-taking NBFC must maintain:",
        "A share of deposits in liquid assets", [("Cash reserves with RBI under CRR", "CRR applies to scheduled banks"),
                                                 ("A banking licence under the BR Act", "NBFCs register, they are not licensed as banks"),
                                                 ("Deposit insurance cover from DICGC", "no DICGC cover for NBFCs")],
        "Section 45-IB requires NBFCs to invest a specified percentage of their deposits in unencumbered approved securities and other liquid assets. It works somewhat like SLR for banks.",
        basis="Reserve Bank of India Act, 1934, s. 45-IB", lv="L3",
        doubt=(1, "The percentage is notified by RBI and may change; only the obligation is tested."))
    k.o("A deposit-taking NBFC fails and cannot repay its depositors. What protection do the depositors have?",
        "None from DICGC; they are creditors", [("DICGC pays them up to its limit", "DICGC covers bank deposits only"),
                                                ("RBI repays all deposits in full", "RBI does not guarantee NBFC deposits"),
                                                ("The Centre guarantees repayment", "no such guarantee exists")],
        "NBFC deposits are not insured, so depositors must recover through the company's resolution or winding up as creditors. This is a key difference from bank deposits.",
        basis="concept", lv="L3")
    k.o("As per the definition in the Reserve Bank of India Act, 1934, an NBFC must be organised as:",
        "A company", [("A co-operative society", "co-operatives are not NBFCs under this definition"),
                      ("A partnership firm", "unincorporated bodies cannot be NBFCs"),
                      ("A statutory corporation", "statutory corporations are outside the definition")],
        "Section 45-I(f) defines an NBFC as a financial institution which is a company, or a non-banking institution which is a company with prescribed principal business. Banks, by contrast, may be companies, statutory bodies or co-operatives.",
        basis="Reserve Bank of India Act, 1934, s. 45-I(f)", lv="L4",
        doubt=(2, "Definition paraphrased; s. 45-I(f)(iii) also lets RBI notify other non-banking institutions."))
    k.o("Which of the following applies to a commercial bank but NOT to a deposit-taking NBFC?",
        "Keeping CRR balances with RBI", [("Registration or licence from RBI", "both need RBI authorisation"),
                                          ("Capital adequacy norms", "NBFCs also follow capital norms"),
                                          ("Know Your Customer rules", "KYC applies to both")],
        "Only scheduled banks must hold cash reserves with RBI under Section 42 of the RBI Act. NBFCs are subject to registration, capital adequacy and KYC requirements too.",
        basis="Reserve Bank of India Act, 1934, s. 42", lv="L3")

    # ================= Scale-based regulation =================
    k.mt("bank-scale-based-regulation")
    SBR = "RBI Circular – Scale Based Regulation (SBR): A Revised Regulatory Framework for NBFCs, 22 October 2021"
    k.f("How many layers does RBI's scale-based regulatory framework for NBFCs have?",
        "Four", ["Three", "Five", "Two"],
        "The framework has four layers: base, middle, upper and top. Regulation becomes stricter as an NBFC moves up the layers.",
        basis=SBR)
    k.f("Which layer of the scale-based regulatory framework is expected to remain empty under normal conditions?",
        "Top layer", ["Upper layer", "Middle layer", "Base layer"],
        "The top layer is meant only for NBFCs whose systemic risk rises sharply in RBI's assessment. RBI expects it to remain empty.",
        basis=SBR)
    k.f("The lowest layer in the scale-based regulatory framework for NBFCs is the:",
        "Base layer", ["Middle layer", "Upper layer", "Ground layer"],
        "Smaller and lower-risk NBFCs are placed in the base layer, which has the lightest regulation. Requirements rise in the middle and upper layers.",
        basis=SBR)
    k.f("Under scale-based regulation, deposit-taking NBFCs are placed, irrespective of size, at least in the:",
        "Middle layer", ["Base layer", "Top layer", "Lowest tier"],
        "All deposit-taking NBFCs are placed at least in the middle layer whatever their asset size. Protecting public deposits justifies the higher oversight.",
        basis=SBR, lv="L2")
    k.f("The guiding idea behind scale-based regulation of NBFCs is that regulation should be:",
        "Proportionate to size and risk", ["Uniform for all NBFCs alike", "Lighter for larger NBFCs", "Set by each NBFC's own board"],
        "Scale-based regulation applies proportionality: the larger and more systemically important an NBFC, the stricter its regulation. Small, low-risk NBFCs face lighter rules.",
        basis=SBR)
    k.f("NBFC-Peer to Peer platforms and NBFC-Account Aggregators are placed in which layer?",
        "Base layer", ["Middle layer", "Upper layer", "Top layer"],
        "The framework places NBFC-P2P platforms and NBFC-Account Aggregators in the base layer. They do not lend from their own balance sheets.",
        basis=SBR, lv="L2", doubt=(1, "Base-layer placement as per the 2021 SBR circular."))
    k.o("An NBFC identified for the upper layer must get its shares listed within what period of being so identified?",
        "Three years", ["One year", "Five years", "Six months"],
        "The framework requires upper-layer NBFCs to list mandatorily within three years of identification. Listing improves disclosure and market discipline.",
        basis=SBR, lv="L3", doubt=(2, "Three-year listing window as per the 2021 circular; confirm not modified."))
    k.o("Once an NBFC is classified in the upper layer, for how long does it remain subject to enhanced regulation even if it no longer meets the criteria?",
        "At least five years", ["At least one year", "At least three years", "At least ten years"],
        "An NBFC classified in the upper layer stays under enhanced requirements for at least five years from its last classification there. This avoids frequent movement in and out of the layer.",
        basis=SBR, lv="L4", doubt=(2, "Five-year rule as per the 2021 circular; confirm."))
    k.o("Where are government-owned NBFCs placed under the scale-based regulatory framework?",
        "Only in the base or middle layer", [("Always in the upper layer alone", "excluded from the upper layer"),
                                             ("Always in the top layer alone", "top layer is for heightened systemic risk"),
                                             ("Wholly outside the framework", "they are covered")],
        "Government-owned NBFCs are placed in the base or middle layer as applicable. They are not placed in the upper layer.",
        basis=SBR, lv="L3", doubt=(1, "Placement of government NBFCs as per the 2021 circular."))
    key, w = stm("1 and 3 only", S)
    k.o("Consider the following statements about scale-based regulation of NBFCs:\n1. Core Investment Companies are placed at least in the middle layer.\n2. The top layer is populated by default with all large NBFCs.\n3. Upper-layer NBFCs are identified by RBI using set parameters and a scoring method.\nWhich of the statements given above is/are correct?",
        key, w,
        "Core Investment Companies sit at least in the middle layer and the upper layer is identified through a parametric scoring method. The top layer is ideally empty and filled only on a rise in systemic risk, so statement 2 is wrong.",
        basis=SBR, lv="L3")
    k.o("Which capital requirement was introduced specifically for upper-layer NBFCs under scale-based regulation?",
        "Common Equity Tier 1 capital", [("Cash reserve ratio", "applies to scheduled banks"),
                                         ("Statutory liquidity ratio", "applies to banks under the BR Act"),
                                         ("Priority sector target", "a bank lending obligation")],
        "Upper-layer NBFCs must maintain a minimum Common Equity Tier 1 ratio in addition to overall capital adequacy. This brings their capital quality closer to bank standards.",
        basis=SBR, lv="L4", doubt=(1, "CET1 requirement for upper layer per 2021 circular; the ratio value is deliberately not tested."))
    k.o("Under scale-based regulation, an upper-layer NBFC moves to the top layer when:",
        "RBI sees a sharp rise in systemic risk", [("Its total assets double within one year", "size alone is not the trigger"),
                                                        ("It begins to accept public deposits", "deposit-taking places it in the middle layer"),
                                                        ("It lists its shares on an exchange", "listing is a requirement, not a trigger")],
        "The top layer is reserved for upper-layer NBFCs where RBI perceives a substantial increase in potential systemic risk. Such NBFCs face higher capital, liquidity and supervisory requirements.",
        basis=SBR, lv="L3", doubt=(1, "Trigger paraphrased from the 2021 circular."))
