"""QRE-FIN-A part: Central Government Schemes in the Financial Sector; Union Budget (concepts, documents and process); Economic Survey (structure)."""

ST = ["1 only", "2 only", "1 and 2 only", "1, 2 and 3"]
ST13 = ["1 only", "1 and 3 only", "2 and 3 only", "1, 2 and 3"]


def st(correct, pool=ST):
    return correct, [x for x in pool if x != correct]


def add_all(k):
    # ================= Credit guarantee and MSME schemes =================
    k.mt("fawa-credit-guarantee")
    k.f("Shishu, Kishore and Tarun are loan categories under which scheme?",
        "Pradhan Mantri MUDRA Yojana", ["Stand-Up India Scheme", "PM Street Vendor's AtmaNirbhar Nidhi",
        "Prime Minister's Employment Generation Programme"],
        "Pradhan Mantri MUDRA Yojana, launched in April 2015, groups loans to non-corporate, non-farm micro enterprises by stage of growth. The loans are given by banks, NBFCs and MFIs, not by MUDRA itself.",
        basis="concept", trap="Stand-Up India has no Shishu/Kishore/Tarun tiers.")
    k.f("Stand-Up India facilitates bank loans for greenfield enterprises set up by which groups?",
        "SC/ST and women entrepreneurs", ["Ex-servicemen and their widows", "Minority community artisans",
        "Rural youth below 35 years"],
        "Stand-Up India was launched in April 2016 to support SC/ST and women entrepreneurs starting a first-time (greenfield) enterprise. It is run by the Department of Financial Services through scheduled commercial banks.",
        basis="concept")
    k.f("What does CGTMSE stand for?",
        "Credit Guarantee Fund Trust for Micro and Small Enterprises", [
        "Credit Guarantee Fund Trust for Medium and Small Enterprises",
        "Central Guarantee Fund Trust for Micro and Small Enterprises",
        "Credit Guarantee Fund Trust for Manufacturing and Service Enterprises"],
        "CGTMSE is the Credit Guarantee Fund Trust for Micro and Small Enterprises. It covers micro and small units, not medium enterprises.",
        basis="concept", trap="The 'M' is Micro, not Medium.")
    k.f("PM SVANidhi, launched in 2020, provides collateral-free working capital loans to:",
        "Urban street vendors", ["Handloom weavers", "Marginal farmers", "Inland fishermen"],
        "PM SVANidhi (PM Street Vendor's AtmaNirbhar Nidhi) was launched in June 2020 by the Ministry of Housing and Urban Affairs. It helped street vendors restart their businesses after the Covid-19 lockdown.",
        basis="concept")
    k.f("Which body is the national-level nodal agency for the Prime Minister's Employment Generation Programme (PMEGP)?",
        "Khadi and Village Industries Commission", ["Small Industries Development Bank of India",
        "National Small Industries Corporation", "National Bank for Agriculture and Rural Development"],
        "PMEGP is a credit-linked subsidy programme of the Ministry of MSME. KVIC is its nodal agency at the national level, with state KVIBs and District Industries Centres implementing it locally.",
        basis="concept", lv="L2")
    k.f("PM Vishwakarma, announced in the Union Budget for 2023-24, is aimed at:",
        "Traditional artisans and craftspeople", ["Street vendors in urban areas", "Startups in deep technology fields",
        "Exporters of engineering goods"],
        "The Budget for 2023-24 announced the scheme for traditional artisans and craftspeople who work with their hands using tools. Its components include financial support, skill training, brand promotion and market linkage.",
        basis="concept", lv="L2")
    k.o("Consider the following statements about Stand-Up India:\n"
        "1. It supports greenfield enterprises.\n"
        "2. Each bank branch is expected to finance at least one SC/ST borrower and at least one woman borrower.\n"
        "3. It is implemented by the Ministry of Social Justice and Empowerment.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 2 only"),
        "Stand-Up India funds first-time ventures and sets a per-branch expectation of one SC/ST and one woman borrower. It is administered by the Department of Financial Services, Ministry of Finance.",
        basis="concept")
    k.o("Which entity manages the Credit Guarantee Fund for Micro Units (CGFMU), which guarantees loans given under PMMY?",
        "NCGTC", [("CGTMSE", "CGTMSE runs its own trust for MSE loans"),
        ("DICGC", "DICGC insures bank deposits"), ("ECGC", "ECGC covers export credit risk")],
        "The National Credit Guarantee Trustee Company, wholly owned by the Government of India, acts as trustee for several credit guarantee funds, including CGFMU. CGTMSE is a separate trust that guarantees loans to micro and small enterprises.",
        basis="concept", lv="L4")
    k.o("The Emergency Credit Line Guarantee Scheme (ECLGS) of 2020 was announced as part of:",
        "The Aatmanirbhar Bharat package", [("The PM Garib Kalyan Package", "PMGKP gave food and cash support to the poor"),
        ("The Union Budget for 2019-20", "ECLGS followed the 2020 lockdown"),
        ("The National Infrastructure Pipeline", "NIP is an infrastructure investment plan")],
        "ECLGS was announced in May 2020 as part of the Aatmanirbhar Bharat package. It gave a government guarantee on additional credit extended to businesses hit by the pandemic.",
        basis="concept")
    k.o("PMEGP was formed by merging which two earlier schemes?",
        "PMRY and REGP", [("SGSY and SJSRY", "these were self-employment schemes later restructured into livelihood missions"),
        ("IRDP and TRYSEM", "these were merged into SGSY in 1999"), ("PMRY and SGSY", "SGSY was not part of the merger")],
        "PMEGP was created by merging the Prime Minister's Rozgar Yojana and the Rural Employment Generation Programme. It is a credit-linked subsidy programme of the Ministry of MSME.",
        basis="concept")
    k.o("Which of the following borrowers falls outside the target group of Pradhan Mantri MUDRA Yojana?",
        "A large corporate manufacturer", [("A proprietor running a tailoring shop", "a non-corporate micro unit"),
        ("A small partnership running a bakery", "a non-corporate small unit"),
        ("A self-employed auto-repair mechanic", "a non-farm income-generating activity")],
        "PMMY serves non-corporate, non-farm small and micro enterprises in manufacturing, trading and services. Large corporate borrowers are outside it.",
        basis="concept", lv="L2")
    k.o("Under the classification notified under the MSMED Act, enterprises are graded micro, small or medium on the basis of:",
        "Investment and turnover combined", [("Investment in plant and machinery only", "the earlier test rested on investment alone"),
        ("Number of employees only", "employment is not the statutory test"),
        ("Annual turnover only", "turnover is one of two criteria")],
        "An enterprise is classified on a composite test of investment in plant and machinery or equipment and annual turnover. The numerical limits are set by notification and revised from time to time.",
        basis="Master Direction – Lending to Micro, Small & Medium Enterprises (MSME) Sector")

    # ================= Financial inclusion schemes =================
    k.mt("fawa-financial-inclusion")
    k.f("Pradhan Mantri Jan Dhan Yojana (PMJDY) was launched in which year?",
        "2014", ["2012", "2015", "2016"],
        "PMJDY was announced on 15 August 2014 and launched on 28 August 2014 as a national mission for financial inclusion.",
        basis="concept")
    k.f("Accounts under PMJDY can be opened with:",
        "Zero initial balance", ["A fixed minimum deposit", "An employer's certificate", "A guarantor's signature"],
        "PMJDY accounts are basic savings bank deposit accounts with no minimum balance requirement. This removes a key barrier for low-income households.",
        basis="concept")
    k.f("Which department of the Ministry of Finance implements PMJDY?",
        "Department of Financial Services", ["Department of Economic Affairs", "Department of Expenditure",
        "Department of Revenue"],
        "PMJDY is run by the Department of Financial Services, which oversees banks, insurance and financial inclusion schemes.",
        basis="concept")
    k.f("Direct Benefit Transfer (DBT) in India was launched on:",
        "1 January 2013", ["1 April 2010", "15 August 2014", "1 July 2017"],
        "DBT began on 1 January 2013 to route benefits directly to beneficiaries' bank accounts. It was later scaled up with the JAM trinity.",
        basis="concept", lv="L2")
    k.f("Sukanya Samriddhi Yojana is a small savings scheme meant for:",
        "A girl child", ["Senior citizens", "Women entrepreneurs", "Unorganised workers"],
        "Sukanya Samriddhi Yojana was launched in January 2015 under the Beti Bachao Beti Padhao campaign. A parent or guardian opens the account in a girl child's name.",
        basis="concept")
    k.f("The Committee on Financial Inclusion that submitted its report in 2008 was chaired by:",
        "C. Rangarajan", ["Nachiket Mor", "Raghuram Rajan", "Deepak Mohanty"],
        "The Rangarajan committee defined financial inclusion as access to financial services and timely, adequate credit for vulnerable groups at affordable cost. The Nachiket Mor committee later dealt with comprehensive financial services for small businesses and low-income households.",
        basis="concept", lv="L2")
    k.o("Consider the following statements about PMJDY accounts:\n"
        "1. A RuPay debit card is issued to account holders.\n"
        "2. An overdraft facility is available to eligible account holders.\n"
        "3. Accounts can be opened only at bank branches and not through business correspondents.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 2 only"),
        "PMJDY accounts come with a RuPay debit card and, for eligible holders, an overdraft facility. Business correspondents (Bank Mitras) are central to opening accounts in unbanked areas.",
        basis="concept", lv="L2")
    k.o("RBI's Financial Inclusion Index (FI-Index) is built from which three sub-indices?",
        "Access, Usage and Quality", [("Access, Cost and Coverage", "cost is not a separate sub-index"),
        ("Usage, Literacy and Penetration", "literacy is part of Quality"),
        ("Availability, Depth and Efficiency", "these are not the FI-Index parameters")],
        "The FI-Index expresses the extent of financial inclusion as a single value between 0 and 100. It is built from Access, Usage and Quality sub-indices, with Quality capturing aspects such as financial literacy and consumer protection.",
        basis="concept")
    k.o("The National Strategy for Financial Inclusion 2019-24 was prepared by:",
        "Reserve Bank of India", [("NITI Aayog", "NITI Aayog was not the author"),
        ("Department of Financial Services", "DFS gave inputs but did not prepare it"),
        ("NABARD", "NABARD focuses on rural credit")],
        "The NSFI 2019-24 was prepared by the Reserve Bank of India, with inputs from the Government and other financial sector regulators. It set out a five-year roadmap for financial inclusion.",
        basis="concept")
    k.o("A business correspondent engaged by a bank to serve an unbanked village mishandles a customer's cash deposit. Under RBI's business correspondent model, who is responsible to the customer?",
        "The bank that engaged the BC", [("The BC in its own capacity alone", "the bank cannot shift its liability to its agent"),
        ("The Reserve Bank of India", "RBI regulates banks but is not liable for their agents"),
        ("The village Gram Panchayat", "the Panchayat has no role in the banking relationship")],
        "A business correspondent acts as the agent of the bank that engages it. The bank therefore remains fully responsible to customers for the acts and omissions of its BCs.",
        basis="concept", lv="L4")
    k.o("Consider the following statements about PMJDY:\n"
        "1. Its initial aim was at least one basic bank account per household.\n"
        "2. It supplies the Jan Dhan leg of the JAM trinity of Jan Dhan, Aadhaar and mobile.\n"
        "3. It is a scheme of the Reserve Bank of India rather than of the Government of India.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 2 only"),
        "PMJDY began with the goal of at least one basic account for every household and forms the Jan Dhan leg of the JAM trinity. It is a financial inclusion mission of the Government of India, not an RBI scheme.",
        basis="concept")
    k.o("Direct Benefit Transfer seeks to reduce leakages mainly by:",
        "Crediting benefits straight to bank accounts", [("Raising the issue price of subsidised goods", "pricing does not target leakages"),
        ("Routing benefits through state treasuries", "this adds intermediaries"),
        ("Replacing cash subsidies with in-kind ones", "DBT moves the other way")],
        "DBT credits subsidies and benefits directly into beneficiaries' (often Aadhaar-seeded) bank accounts. This removes intermediaries and weeds out duplicate or fake beneficiaries.",
        basis="concept")

    # ================= Insurance and pension schemes =================
    k.mt("fawa-insurance-and-pension")
    k.f("Pradhan Mantri Suraksha Bima Yojana (PMSBY) provides which type of cover?",
        "Accidental death and disability", ["Life cover for death from any cause", "Hospitalisation expenses",
        "Crop loss from natural calamities"],
        "PMSBY is an accident insurance scheme covering accidental death and disability. Life cover for death from any cause is offered by PMJJBY.",
        basis="concept", trap="PMJJBY, not PMSBY, is the life cover scheme.")
    k.f("Pradhan Mantri Jeevan Jyoti Bima Yojana (PMJJBY) is a:",
        "One-year renewable term life cover", ["One-year renewable accident cover", "Defined-benefit pension scheme",
        "Health cover for hospitalisation"],
        "PMJJBY offers term life insurance renewable every year and covers death from any cause. It was launched in 2015 with PMSBY and Atal Pension Yojana.",
        basis="concept")
    k.f("Atal Pension Yojana is administered by:",
        "PFRDA", ["IRDAI", "LIC", "EPFO"],
        "Atal Pension Yojana is administered by the Pension Fund Regulatory and Development Authority through the NPS architecture. It targets workers in the unorganised sector.",
        basis="concept")
    k.f("In the National Pension System, PRAN stands for:",
        "Permanent Retirement Account Number", ["Personal Retirement Account Number",
        "Permanent Registered Annuity Number", "Pension Retirement Allocation Number"],
        "Each NPS subscriber gets a unique Permanent Retirement Account Number. It stays with the subscriber across jobs and locations.",
        basis="concept")
    k.f("Pradhan Mantri Fasal Bima Yojana replaced which earlier crop insurance schemes?",
        "NAIS and Modified NAIS", ["PMSBY and PMJJBY", "Kisan Credit Card and RIDF", "RKVY and NFSM"],
        "PMFBY replaced the National Agricultural Insurance Scheme and the Modified NAIS. It is run by the Ministry of Agriculture and Farmers Welfare.",
        basis="concept", lv="L2")
    k.f("Which body implements Ayushman Bharat – Pradhan Mantri Jan Arogya Yojana (AB PM-JAY)?",
        "National Health Authority", ["Employees' State Insurance Corporation", "General Insurance Corporation of India",
        "Insurance Regulatory and Development Authority"],
        "AB PM-JAY was launched in September 2018 under the Ministry of Health and Family Welfare. The National Health Authority is its apex implementing body.",
        basis="concept", lv="L2")
    k.o("Consider the following statements:\n"
        "1. PMSBY and PMJJBY were both launched in 2015.\n"
        "2. Both are offered on a one-year renewable basis linked to a bank or post office account.\n"
        "3. PMJJBY covers only death due to accident.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 2 only"),
        "Both Jan Suraksha schemes were launched in May 2015 and are renewed each year through auto-debit from the subscriber's account. PMJJBY covers death from any cause, whereas PMSBY covers accidents only.",
        basis="concept")
    k.o("The National Pension System was made mandatory for new entrants to central government service (other than the armed forces) joining on or after:",
        "1 January 2004", [("1 April 2003", "too early; the cut-off was January 2004"),
        ("1 May 2009", "NPS was opened to all citizens from 2009"),
        ("1 April 2005", "not the central government cut-off")],
        "NPS replaced the defined-benefit pension for central government recruits joining from 1 January 2004. It was opened to all citizens on a voluntary basis in 2009.",
        basis="concept", lv="L2")
    k.o("Atal Pension Yojana, launched in 2015, replaced which earlier co-contributory pension scheme?",
        "Swavalamban (NPS Lite)", [("Varishtha Pension Bima Yojana", "an annuity scheme for senior citizens"),
        ("National Old Age Pension Scheme", "a non-contributory social assistance pension"),
        ("PM Vaya Vandana Yojana", "an LIC pension plan for senior citizens")],
        "Atal Pension Yojana took the place of the Swavalamban (NPS Lite) scheme for unorganised-sector workers. Both run on the NPS architecture under PFRDA.",
        basis="concept")
    k.o("Consider the following statements about NPS accounts:\n"
        "1. Tier I is the pension account with restrictions on withdrawal.\n"
        "2. Tier II is a voluntary account with flexible withdrawals.\n"
        "3. A Tier II account can be opened without an active Tier I account.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 2 only"),
        "Tier I is the core retirement account with withdrawal limits, while Tier II is an optional savings facility. Tier II is available only to holders of an active Tier I account.",
        basis="concept")
    k.o("Which feature distinguishes Atal Pension Yojana from the regular National Pension System?",
        "Guaranteed minimum monthly pension", [("Regulation by the PFRDA", "both are regulated by PFRDA"),
        ("Investment through pension fund managers", "both use pension fund managers"),
        ("Allotment of a PRAN to each subscriber", "both allot a PRAN")],
        "Atal Pension Yojana guarantees a fixed minimum pension chosen at entry, with the government meeting any shortfall in returns. Pension under the regular NPS depends on market returns.",
        basis="concept")
    k.o("Pradhan Mantri Shram Yogi Maan-dhan (PM-SYM) is best described as:",
        "A voluntary contributory pension for unorganised workers", [
        ("A health insurance scheme for organised-sector workers", "PM-SYM is a pension scheme"),
        ("A wage-guarantee scheme for rural households", "that describes the rural employment guarantee under the VB-G RAM G Act, 2025"),
        ("A credit guarantee scheme for micro enterprises", "that describes CGTMSE or CGFMU")],
        "PM-SYM is a contributory pension scheme that unorganised-sector workers choose to join, with the Government depositing an equal matching share every month. It provides an assured monthly pension from the age of 60.",
        basis="concept")

    # ================= Budget concepts and approach =================
    k.mt("fawa-budget-concepts")
    k.f("Revenue deficit is the excess of:",
        "Revenue expenditure over revenue receipts", ["Total expenditure over total receipts",
        "Capital expenditure over capital receipts", "Revenue receipts over revenue expenditure"],
        "Revenue deficit arises when revenue expenditure exceeds revenue receipts. It shows the government borrowing to meet day-to-day spending.",
        basis="concept")
    k.f("Fiscal deficit indicates the government's total:",
        "Borrowing requirement for the year", ["Outstanding stock of public debt", "Shortfall in tax collections",
        "Excess of imports over exports"],
        "Fiscal deficit is the gap between total expenditure and receipts other than borrowings. It therefore measures how much the government must borrow in the year.",
        basis="concept", trap="Fiscal deficit is a flow for the year, not the stock of debt.")
    k.f("Primary deficit equals fiscal deficit minus:",
        "Interest payments", ["Capital expenditure", "Grants to states", "Revenue deficit"],
        "Primary deficit removes interest payments on past borrowing from the fiscal deficit. It shows the borrowing needed for the year's own non-interest spending.",
        basis="concept")
    k.f("Proceeds from disinvestment of government shares in public sector enterprises are classified as:",
        "Non-debt capital receipts", ["Non-tax revenue receipts", "Debt capital receipts", "Tax revenue receipts"],
        "Disinvestment reduces government assets and creates no repayment liability, so it is a non-debt capital receipt. Recovery of loans falls in the same category.",
        basis="concept", lv="L2")
    k.f("Interest paid by the Union government on its debt is classified as:",
        "Revenue expenditure", ["Capital expenditure", "Revenue receipt", "Capital receipt"],
        "Interest payments neither create assets nor reduce liabilities, so they are revenue expenditure. Repayment of the loan principal is capital expenditure.",
        basis="concept")
    k.f("In zero-based budgeting, each item of expenditure is:",
        "Justified afresh from zero", ["Raised by a fixed percentage", "Carried over from the previous year",
        "Approved without a vote"],
        "Zero-based budgeting requires every activity to justify its entire allocation in each cycle. It contrasts with incremental budgeting, which adjusts the previous year's figures.",
        basis="concept", lv="L2")
    k.o("Effective revenue deficit is obtained by deducting from the revenue deficit:",
        "Grants for creation of capital assets", [("Interest payments on the public debt", "that yields primary revenue deficit"),
        ("Recoveries of loans and advances", "these are capital receipts"),
        ("Proceeds from PSU disinvestment", "these are capital receipts")],
        "Effective revenue deficit recognises that some revenue grants, such as those to states, finance the creation of capital assets. It is therefore the revenue deficit less grants for creation of capital assets.",
        basis="concept")
    k.o("Consider the following transactions of the Union government:\n"
        "1. A loan given to a state government is capital expenditure.\n"
        "2. Recovery of a loan earlier given to a public sector enterprise is a capital receipt.\n"
        "3. A dividend received from a public sector enterprise is a capital receipt.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 2 only"),
        "Lending creates a financial asset and recovery of a loan reduces one, so both are capital transactions. Dividends are non-tax revenue receipts.",
        basis="concept")
    k.o("Which expression correctly gives the fiscal deficit?",
        "Total expenditure - (revenue receipts + non-debt capital receipts)", [
        ("Total expenditure - (revenue receipts + all capital receipts)", "all capital receipts include borrowings, so the gap would vanish"),
        ("Revenue expenditure - (revenue receipts + non-debt capital receipts)", "capital expenditure must be included"),
        ("Total expenditure - revenue receipts - interest payments", "subtracting interest gives a different measure")],
        "Fiscal deficit is total expenditure less revenue receipts and non-debt capital receipts such as loan recoveries and disinvestment. Including borrowings would always close the gap to zero.",
        basis="concept")
    k.o("Monetised deficit refers to:",
        "The rise in RBI's net credit to government", [
        ("The rise in banks' holdings of G-secs", "that is market borrowing, not monetisation"),
        ("Fiscal deficit financed by external borrowing", "foreign loans are not monetisation"),
        ("Revenue deficit minus interest payments", "this is not a standard deficit measure")],
        "Monetised deficit is the part of the deficit financed by an increase in the central bank's net credit to the government. It adds directly to reserve money.",
        basis="concept", lv="L4")
    k.o("Consider the following statements about the FRBM Act:\n"
        "1. It was enacted in 2003.\n"
        "2. It requires the Union government to lay fiscal policy statements before Parliament with the Budget.\n"
        "3. It prohibits the Union government from borrowing in the market.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 2 only"),
        "The Fiscal Responsibility and Budget Management Act, 2003 requires fiscal policy statements to be laid with the annual Budget. It sets fiscal discipline rules but does not bar market borrowing.",
        basis="Fiscal Responsibility and Budget Management Act, 2003")
    k.o("The FRBM Review Committee recommended which variable as the principal anchor of fiscal policy?",
        "Debt-to-GDP ratio", [("Revenue deficit", "it was not proposed as the anchor"),
        ("Primary deficit", "not the recommended anchor"), ("Inflation rate", "inflation is the RBI's target")],
        "The committee recommended a sustainable debt path, expressed as a debt-to-GDP ratio, as the principal anchor of fiscal policy. The Government later adopted a debt rule with the fiscal deficit as the key operational parameter.",
        basis="concept")

    # ================= Budget documents and the budget process =================
    k.mt("fawa-budget-documents")
    k.f("Under which Article of the Constitution is the Union Budget laid as the 'Annual Financial Statement'?",
        "Article 112", ["Article 110", "Article 114", "Article 266"],
        "Article 112 requires the President to cause a statement of estimated receipts and expenditure to be laid before both Houses each year. The Constitution does not use the word 'budget'.",
        basis="Constitution of India, Article 112")
    k.f("The Appropriation Bill is provided for under which Article?",
        "Article 114", ["Article 113", "Article 116", "Article 117"],
        "Article 114 provides for the Appropriation Bill, without which no money can be withdrawn from the Consolidated Fund of India. Article 113 deals with demands for grants.",
        basis="Constitution of India, Article 114")
    k.f("The Contingency Fund of India is placed at the disposal of:",
        "The President", ["The Finance Minister", "The Speaker", "The CAG"],
        "Article 267 places the Contingency Fund at the President's disposal for advances to meet unforeseen expenditure pending authorisation by Parliament. It was created by the Contingency Fund of India Act, 1950.",
        basis="Constitution of India, Article 267")
    k.f("Which unit of the Ministry of Finance prepares the Union Budget?",
        "Budget Division of the DEA", ["Economic Division of the DEA", "Department of Revenue", "NITI Aayog"],
        "The Budget Division of the Department of Economic Affairs prepares the Union Budget. The Economic Division prepares the Economic Survey.",
        basis="concept", lv="L2")
    k.f("Which Article provides that no tax shall be levied or collected except by authority of law?",
        "Article 265", ["Article 266", "Article 112", "Article 280"],
        "Article 265 bars any tax not backed by law. Article 266 deals with the Consolidated Fund and Public Accounts.",
        basis="Constitution of India, Article 265")
    k.f("The Finance Bill containing the Union government's tax proposals is ordinarily passed as a:",
        "Money Bill", ["Ordinary Bill", "Constitution Amendment Bill", "Private Member's Bill"],
        "The annual Finance Bill is ordinarily certified as a Money Bill under Article 110. The Rajya Sabha can only make recommendations on it within 14 days.",
        basis="Constitution of India, Article 110", lv="L2")
    k.o("Consider the following statements:\n"
        "1. Expenditure charged on the Consolidated Fund of India is not submitted to the vote of Parliament.\n"
        "2. Demands for grants are voted only by the Lok Sabha.\n"
        "3. A demand for a grant may be made without the recommendation of the President.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 2 only"),
        "Under Article 113, charged expenditure may be discussed but is not voted, and demands for grants go to the Lok Sabha. No demand can be made except on the President's recommendation.",
        basis="Constitution of India, Article 113")
    k.o("Which Article allows the Lok Sabha to make a grant in advance for part of a financial year, pending completion of the budget procedure?",
        "Article 116", [("Article 114", "deals with the Appropriation Bill"),
        ("Article 115", "deals with supplementary, additional and excess grants"),
        ("Article 117", "deals with Financial Bills")],
        "Article 116 provides for votes on account, votes of credit and exceptional grants. A vote on account is common in general election years.",
        basis="Constitution of India, Article 116")
    k.o("Which of the following is expenditure charged on the Consolidated Fund of India?",
        "Salaries of Supreme Court judges", [("Salaries of Union ministers", "these are voted"),
        ("Pay of central government staff", "this is voted"), ("Grants to autonomous bodies", "these are voted")],
        "Article 112(3) lists charged items such as the emoluments of the President, salaries of Supreme Court judges, the CAG's salary and debt charges. Ministers' salaries are voted expenditure.",
        basis="Constitution of India, Article 112(3)", lv="L2")
    k.o("Consider the following statements:\n"
        "1. All revenues received by the Government of India form part of the Consolidated Fund of India.\n"
        "2. Withdrawals from the Public Account of India require an appropriation by Parliament.\n"
        "3. Provident fund deposits and small savings collected by the government are credited to the Public Account.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 3 only", ST13),
        "Article 266 places revenues, loans raised and loan recoveries in the Consolidated Fund and other public moneys in the Public Account. Public Account money belongs largely to others, so its withdrawals need no appropriation.",
        basis="Constitution of India, Article 266")
    k.o("A provision in a Bill that imposes or increases a duty of customs or excise can take effect before the Bill is passed, by virtue of the:",
        "Provisional Collection of Taxes Act, 2023", [
        ("Fiscal Responsibility and Budget Management Act, 2003", "that Act deals with fiscal targets"),
        ("Article 117 of the Constitution", "that Article deals with Financial Bills"),
        ("Contingency Fund of India Act, 1950", "that Act deals with unforeseen expenditure")],
        "The 2023 Act, which repealed the Provisional Collection of Taxes Act, 1931, gives a declared provision the force of law once the day of the Bill's introduction ends. It lapses on the seventy-fifth day after introduction unless enacted earlier.",
        basis="Provisional Collection of Taxes Act, 2023, ss. 3-4", lv="L4")
    k.o("A cut motion that seeks to reduce a demand by Rs 100 to ventilate a specific grievance is a:",
        "Token cut", [("Policy cut", "reduces the demand to Re 1 to disapprove a policy"),
        ("Economy cut", "reduces the demand by a specified amount for economy"),
        ("Guillotine", "this closes discussion on pending demands")],
        "A token cut reduces a demand by Rs 100 to raise a specific grievance. A policy cut reduces it to Re 1, and an economy cut reduces it by a stated amount.",
        basis="concept")

    # ================= Structure of the Economic Survey =================
    k.mt("fawa-structure-of-the-economic-survey")
    k.f("The Economic Survey of India is prepared by the:",
        "Economic Division of the DEA", ["Budget Division of the DEA", "Department of Expenditure", "NITI Aayog"],
        "The Economic Division of the Department of Economic Affairs prepares the Survey under the guidance of the Chief Economic Adviser.",
        basis="concept")
    k.f("When is the Economic Survey ordinarily presented in Parliament?",
        "Before the Union Budget", ["After the Budget is passed", "With the RBI Annual Report",
        "At the monsoon session's end"],
        "The Survey is ordinarily tabled a day before the Union Budget. It reviews the economy and sets the context for budget proposals.",
        basis="concept")
    k.f("Under which Article of the Constitution is the Economic Survey presented?",
        "No Article requires it", ["Article 112", "Article 113", "Article 280"],
        "The Economic Survey is not a constitutional requirement. The Annual Financial Statement under Article 112 is the mandated document.",
        basis="concept", trap="Article 112 is the Budget, not the Survey.")
    k.f("Which official guides the team that drafts the Economic Survey?",
        "Chief Economic Adviser", ["Comptroller and Auditor General", "Governor of the RBI",
        "Chief Statistician of India"],
        "The Chief Economic Adviser in the Ministry of Finance guides the Economic Division in drafting the Survey.",
        basis="concept")
    k.f("The detailed data tables that accompany the Economic Survey are published as its:",
        "Statistical Appendix", ["Budget at a Glance", "Outcome Budget", "Annual Financial Statement"],
        "The Economic Survey carries a Statistical Appendix of data tables on the economy. Budget at a Glance, the Outcome Budget and the Annual Financial Statement are budget documents.",
        basis="concept", lv="L2")
    k.f("The Economic Survey mainly reviews:",
        "Economic performance in the past year", ["Tax proposals for the coming year",
        "Audit findings on government accounts", "The RBI's monetary policy stance"],
        "The Survey reviews the economy's performance over the past year and gives an outlook and policy suggestions. Tax proposals are in the Budget and the Finance Bill.",
        basis="concept")
    k.o("Consider the following statements about the Economic Survey:\n"
        "1. It is presented in Parliament by the Finance Minister.\n"
        "2. Its recommendations are binding on the Budget proposals.\n"
        "3. It is not required by the Constitution.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 3 only", ST13),
        "The Finance Minister tables the Survey, but it is advisory and the government need not follow it. No constitutional provision requires it.",
        basis="concept")
    k.o("A member argues that the Union Budget cannot be presented until Parliament has approved the Economic Survey by a vote. Why is the argument wrong?",
        "The Survey is laid, not voted on", [("Only the Rajya Sabha votes on it", "neither House votes on the Survey"),
        ("The President approves it instead", "the Survey needs no approval from the President"),
        ("The RBI board approves it instead", "the RBI has no role in approving the Survey")],
        "The Economic Survey is a review document laid before Parliament, and there is no vote to approve it. Parliament votes on demands for grants and passes the Appropriation and Finance Bills, not the Survey.",
        basis="concept")
    k.o("Consider the following statements about the contents of the Economic Survey:\n"
        "1. It reviews developments in sectors such as agriculture, industry, services and the external sector.\n"
        "2. It carries the Budget estimates of receipts and expenditure for the coming year.\n"
        "3. It reviews trends in prices and inflation over the year.\n"
        "Which of the statements given above is/are correct?",
        *st("1 and 3 only", ST13),
        "The Survey reviews the economy sector by sector, including prices and inflation. The Budget estimates for the coming year are set out in the Annual Financial Statement, not in the Survey.",
        basis="concept", lv="L4")
    k.o("Why does an Economic Survey tabled in late January give an estimate, rather than a final figure, for growth in the financial year then ending?",
        "The financial year is not yet over", [("The NSO does not publish GDP data", "the NSO compiles India's national accounts"),
        ("The CAG must first audit the GDP figure", "the CAG audits government accounts, not GDP"),
        ("GDP is measured only once in five years", "GDP is estimated every year and every quarter")],
        "India's financial year runs from April to March, so a Survey tabled before the Budget reviews a year still in progress. Its figures for that year therefore rest on advance estimates of national income.",
        basis="concept")
    k.o("Which of the following is a constitutionally mandated budget document, unlike the Economic Survey?",
        "Annual Financial Statement", [("Budget at a Glance", "an explanatory document"),
        ("Mid-Year Economic Analysis", "a Ministry of Finance review"),
        ("Key to Budget Documents", "a guide to the documents")],
        "Article 112 mandates the Annual Financial Statement. The Survey and explanatory documents such as Budget at a Glance have no constitutional basis.",
        basis="Constitution of India, Article 112")
    k.o("An analyst wants the government's own assessment of the economy's growth outlook and policy rationale, released ahead of the Budget. Which document should she consult?",
        "Economic Survey", [("Annual Financial Statement", "it gives receipt and expenditure estimates"),
        ("Demands for Grants", "these seek funds ministry by ministry"),
        ("Appropriation Act", "it authorises withdrawals")],
        "The Economic Survey gives the government's review of the economy and outlook. The other documents are part of the formal budget process.",
        basis="concept", lv="L2")
