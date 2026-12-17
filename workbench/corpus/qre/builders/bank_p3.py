"""QRE-BANK-A part: Developments in Digital Payments; Role of Information Technology in Banking & Finance."""

PSS = "Payment and Settlement Systems Act, 2007"
PPI_MD = "RBI Master Direction on Prepaid Payment Instruments (PPIs), 2021"
CBDC_NOTE = "RBI Concept Note on Central Bank Digital Currency, 2022"


def add_all(k):
    # ================= Central Bank Digital Currency =================
    k.mt("bank-central-bank-digital-currency")
    k.f("The digital rupee (e₹) issued by the Reserve Bank of India is an example of which of the following?",
        "Central bank digital currency",
        ["Private cryptocurrency", "Privately issued stablecoin", "Prepaid payment instrument"],
        "The e₹ is a digital form of sovereign currency issued by the central bank itself. Cryptocurrencies and stablecoins are privately issued and are not legal tender.",
        basis=CBDC_NOTE, trap="A CBDC is not a cryptocurrency merely because it is digital.")
    k.f("A central bank digital currency appears as a liability on the balance sheet of:",
        "The issuing central bank",
        ["The distributing commercial bank", "The payment app provider", "The Union Government"],
        "Like banknotes, a CBDC is a direct claim on the central bank that issues it. Banks and apps only distribute and hold it on behalf of users.",
        basis=CBDC_NOTE)
    k.f("A CBDC meant for settling interbank transfers and transactions between financial institutions is called:",
        "Wholesale CBDC",
        ["Retail CBDC", "Token CBDC", "Offline CBDC"],
        "Wholesale CBDC is restricted to banks and financial institutions for settlement. Retail CBDC is meant for use by the general public and businesses.",
        basis=CBDC_NOTE)
    k.f("In RBI's pilots, the retail version of the digital rupee is denoted as:",
        "e₹-R",
        ["e₹-W", "e₹-G", "e₹-B"],
        "RBI labelled the retail digital rupee e₹-R and the wholesale version e₹-W. The other labels are not used for the digital rupee.",
        basis=CBDC_NOTE, lv="L2")
    k.f("A token-based CBDC most closely resembles which of the following?",
        "Physical banknotes",
        ["Fixed deposits", "Government bonds", "Demand drafts"],
        "A token-based CBDC works like a bearer instrument, so whoever holds the token is presumed to own it. This mirrors how a physical banknote functions.",
        basis=CBDC_NOTE, lv="L2")
    k.o("Consider the following statements about India's digital rupee (e₹):\n1. It is legal tender issued by RBI.\n"
        "2. It is shown as a liability on RBI's balance sheet.\n3. The retail e₹ pays interest to its holders.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct because e₹ is RBI's liability"),
         ("2 and 3 only", "the retail e₹ is designed to be non-interest-bearing"),
         ("1, 2 and 3", "statement 3 is false")],
        "The e₹ is sovereign currency and a liability of RBI, just like cash. RBI kept it non-interest-bearing so that it does not draw deposits away from banks.",
        basis=CBDC_NOTE, doubt=(1, "non-interest-bearing design is stated in the 2022 concept note; policy could evolve"))
    k.o("Which legal change enabled RBI to issue currency in digital form?",
        "Amendment of the RBI Act, 1934",
        [("Amendment of the Coinage Act, 2011", "the Coinage Act governs coins, not banknotes or CBDC"),
         ("Amendment of the BR Act, 1949", "the BR Act regulates banking companies, not note issue"),
         ("Amendment of the PSS Act, 2007", "the PSS Act regulates payment systems, not currency issue")],
        "The Finance Act, 2022 amended the RBI Act, 1934 so that the definition of a bank note covers notes in digital form. This gave RBI the legal basis to issue the e₹.",
        basis="Reserve Bank of India Act, 1934 (as amended by the Finance Act, 2022)",
        doubt=(2, "exact sections amended (definition of bank note, s. 22) not cited"))
    k.o("The first use case tested in RBI's wholesale digital rupee pilot was the settlement of:",
        "Secondary market trades in G-secs",
        [("Overnight call money borrowings", "call money was not the first wholesale pilot use case"),
         ("Retail merchant QR payments", "merchant payments belong to the retail pilot"),
         ("Spot foreign exchange deals", "forex was not the first wholesale use case")],
        "The wholesale pilot that began in November 2022 used e₹-W to settle secondary market transactions in government securities. Settling in central bank money aimed to cut settlement costs and risk.",
        basis=CBDC_NOTE, lv="L4", doubt=(2, "pilot use-case detail from RBI press release, not a statute"))
    k.o("Under the two-tier model used for India's retail digital rupee, what role do banks play?",
        "They distribute e₹ to users",
        [("They create e₹ against reserves", "only RBI issues e₹; banks cannot create it"),
         ("They set the e₹ exchange rate", "e₹ is exchanged one-to-one with cash and deposits"),
         ("They guarantee e₹ as liability", "e₹ is RBI's liability, not the bank's")],
        "RBI issues the e₹ and remains liable for it, while banks act as intermediaries that distribute it and manage customer wallets. This keeps the central bank out of retail customer servicing.",
        basis=CBDC_NOTE)
    k.o("What is the key difference between paying with retail e₹ and paying through UPI from a savings account?",
        "e₹ is central bank money; UPI moves bank deposits",
        [("e₹ is bank money; UPI moves central bank money", "this reverses the two"),
         ("e₹ is issued by NPCI; UPI is operated by RBI", "RBI issues e₹ and NPCI operates UPI"),
         ("e₹ earns interest; UPI-linked balances do not", "retail e₹ is non-interest-bearing")],
        "A UPI payment transfers commercial bank deposits, which are liabilities of banks. The e₹ itself is a direct liability of RBI, like cash.",
        basis="concept", lv="L4")
    k.o("Central banks usually keep retail CBDC non-interest-bearing mainly to:",
        "limit deposit flight from banks",
        [("avoid paying tax on CBDC", "central banks are not avoiding tax through this design"),
         ("keep CBDC outside legal tender", "CBDC is designed to be legal tender"),
         ("prevent offline use of CBDC", "interest has no bearing on offline use")],
        "If CBDC paid interest, households might shift deposits out of banks, weakening their ability to lend. This risk is called bank disintermediation.",
        basis=CBDC_NOTE)
    k.o("Consider the following statements:\n1. In an account-based CBDC, an intermediary verifies the identity of the account holder.\n"
        "2. In a token-based CBDC, the receiver verifies that the token is genuine.\n"
        "3. Bitcoin is a form of central bank digital currency.\nWhich of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 also describes token-based CBDC correctly"),
         ("2 and 3 only", "Bitcoin is privately created, not a CBDC"),
         ("1, 2 and 3", "statement 3 is false")],
        "Account-based systems rely on verifying who holds the account, while token-based systems rely on verifying the token itself. Bitcoin has no central bank issuer, so it is not a CBDC.",
        basis=CBDC_NOTE, doubt=(1, "verification distinction as framed in the RBI concept note"))

    # ================= IMPS, NEFT and RTGS =================
    k.mt("bank-imps-neft-and-rtgs")
    k.f("What is the full form of NEFT?",
        "National Electronic Funds Transfer",
        ["National Electronic Fund Transaction", "Net Electronic Funds Transfer", "National Exchange Funds Transfer"],
        "NEFT stands for National Electronic Funds Transfer. It is an RBI-run system for one-to-one fund transfers between bank accounts.",
        basis="concept")
    k.f("In RTGS, funds are settled on which basis?",
        "Gross, one by one, in real time",
        ["Deferred net, in batches", "Bilateral net, end of day", "Weekly net, by clearing house"],
        "RTGS settles each instruction individually and immediately, without netting. Once settled, the transfer is final and irrevocable.",
        basis="concept")
    k.f("Immediate Payment Service (IMPS) is operated by:",
        "NPCI",
        ["RBI", "SBI", "IDRBT"],
        "IMPS is run by the National Payments Corporation of India. RBI operates NEFT and RTGS, not IMPS.",
        basis="concept", trap="RBI runs NEFT and RTGS; NPCI runs IMPS and UPI.")
    k.f("NEFT and RTGS in India are owned and operated by:",
        "Reserve Bank of India",
        ["National Payments Corporation", "Indian Banks' Association", "State Bank of India"],
        "Both NEFT and RTGS are operated by RBI and settled in accounts that banks keep with RBI. NPCI runs retail systems such as IMPS and UPI.",
        basis="concept")
    k.f("How many characters make up an Indian Financial System Code (IFSC)?",
        "11",
        ["9", "10", "12"],
        "IFSC is an 11-character alphanumeric code: four letters for the bank, a zero, and six characters for the branch. The 9-digit code is the MICR code.",
        basis="concept", trap="The MICR code has 9 digits; the IFSC has 11 characters.")
    k.f("In IMPS, MMID stands for:",
        "Mobile Money Identifier",
        ["Mobile Merchant ID", "Money Message Indicator", "Mobile Member Index"],
        "MMID is the Mobile Money Identifier issued by a bank and linked to a customer's mobile number. It lets IMPS route a transfer using mobile number and MMID.",
        basis="concept", lv="L2")
    k.o("Consider the following statements:\n1. RTGS is primarily meant for large-value transfers.\n"
        "2. NEFT settles transactions on a gross basis.\n3. Both NEFT and RTGS are operated by RBI.\n"
        "Which of the statements given above is/are correct?",
        "1 and 3 only",
        [("1 only", "statement 3 is also correct"),
         ("2 and 3 only", "NEFT uses deferred net settlement"),
         ("1, 2 and 3", "statement 2 is false")],
        "NEFT settles in half-hourly batches on a deferred net basis, while RTGS settles each transfer gross in real time. Both systems are owned and run by RBI.",
        basis="concept", lv="L2")
    k.o("Compared with deferred net settlement, the main advantage of RTGS is that it:",
        "gives each payment immediate finality",
        [("needs less liquidity from member banks", "RTGS needs more liquidity because there is no netting"),
         ("lets banks net inflows and outflows", "netting is a feature of DNS, not RTGS"),
         ("allows reversal before the batch closes", "RTGS has no batches and settled payments are final")],
        "Because every RTGS payment settles individually and finally, a bank's failure cannot unwind payments already made. The trade-off is a higher liquidity need than in net systems.",
        basis="concept", trap="Gross settlement lowers settlement risk but raises liquidity needs.")
    k.o("To help banks meet payment obligations during the RTGS business day, RBI provides:",
        "collateralised intraday liquidity",
        [("Marginal Standing Facility at zero rate", "MSF is an overnight facility at a penal rate"),
         ("Unsecured overdrafts to all banks", "RBI's intraday liquidity is collateralised"),
         ("Daily waiver of the CRR requirement", "CRR is not waived to fund RTGS payments")],
        "RBI extends Intraday Liquidity (ILF) to RTGS participants against eligible securities. The facility must be reversed by the end of the day.",
        basis="concept", doubt=(1, "ILF terms (collateral, haircut, reversal) set by RBI and may be revised"))
    k.o("Consider the following statements about IMPS:\n1. The beneficiary is credited instantly, but interbank settlement is on a deferred net basis.\n"
        "2. IMPS is operated by RBI.\n3. IMPS is available round the clock.\n"
        "Which of the statements given above is/are correct?",
        "1 and 3 only",
        [("1 only", "statement 3 is also correct"),
         ("2 and 3 only", "NPCI, not RBI, operates IMPS"),
         ("1, 2 and 3", "statement 2 is false")],
        "IMPS credits the customer immediately while net positions between banks are settled later through RBI in cycles. It is run by NPCI and works 24x7.",
        basis="concept", doubt=(1, "IMPS settlement cycles are DNS; cycle count is not tested"))
    k.o("In NEFT, the message sent to the remitter confirming that the beneficiary's account has been credited is called:",
        "Positive confirmation",
        [("Pre-validation", "pre-validation checks details before sending"),
         ("Return-of-funds message", "a return is sent when credit fails"),
         ("Batch acknowledgement", "this is not the term for credit confirmation")],
        "NEFT provides a positive confirmation to the remitter once the beneficiary bank credits the account. It gives the sender assurance that the transfer is complete.",
        basis="concept", lv="L2")
    k.o("The secure messaging backbone used by banks for NEFT and RTGS messages in India is:",
        "SFMS",
        [("SWIFT gpi", "SWIFT is used for cross-border messages"),
         ("NFS", "NFS is NPCI's ATM switch network"),
         ("CTS", "CTS is the cheque imaging and clearing system")],
        "The Structured Financial Messaging System (SFMS), developed by IDRBT, carries NEFT and RTGS messages. It is a domestic secure messaging standard for banks.",
        basis="concept", doubt=(1, "SFMS role retained after NG-RTGS move to ISO 20022 messages"))

    # ================= Payment system oversight and the PSS Act =================
    k.mt("bank-payment-system-oversight")
    k.f("The Payment and Settlement Systems Act was enacted in which year?",
        "2007",
        ["2005", "2008", "1999"],
        "The PSS Act was passed in 2007 and brought into force in August 2008. It gives RBI the power to regulate and supervise payment systems.",
        basis=PSS, trap="The Act came into force in 2008, but it was enacted in 2007.")
    k.f("Which authority regulates and supervises payment systems in India under the PSS Act, 2007?",
        "Reserve Bank of India",
        ["Ministry of Finance", "NPCI", "SEBI"],
        "The PSS Act designates RBI as the authority for regulating and supervising payment systems. NPCI is itself a payment system operator authorised by RBI.",
        basis=f"{PSS}, s. 3")
    k.f("The Board for Regulation and Supervision of Payment and Settlement Systems (BPSS) is a committee of:",
        "RBI's Central Board",
        ["The Union Cabinet", "NPCI's Board", "Indian Banks' Association"],
        "BPSS is a committee of RBI's Central Board constituted under the PSS Act. It exercises RBI's powers over payment systems.",
        basis=f"{PSS}, s. 3", doubt=(1, "BPSS constitution provision assumed to be s. 3"))
    k.f("Under the PSS Act, a 'payment system' enables payment between a payer and a beneficiary through:",
        "clearing, payment or settlement",
        ["lending, deposit or investment", "insurance, pension or annuity", "broking, trading or custody"],
        "The Act defines a payment system as one that enables payment between a payer and a beneficiary, involving clearing, payment or settlement services. Card, wallet and money transfer systems fall within it.",
        basis=f"{PSS}, s. 2", lv="L2")
    k.f("Complaints against a non-bank payment system participant, such as a wallet issuer, are handled under:",
        "RBI Integrated Ombudsman Scheme",
        ["Banking Ombudsman Scheme, 1995", "SEBI SCORES grievance portal", "IRDAI Bima Bharosa portal"],
        "The RBI Integrated Ombudsman Scheme, 2021 covers banks, NBFCs and system participants under the PSS Act. It replaced the earlier separate ombudsman schemes.",
        basis="Reserve Bank – Integrated Ombudsman Scheme, 2021", lv="L2")
    k.o("Consider the following statements about the PSS Act, 2007:\n"
        "1. No person other than RBI may commence or operate a payment system without RBI's authorisation.\n"
        "2. Settlement effected under a payment system is final and irrevocable.\n"
        "3. The Act applies to stock exchanges and their clearing corporations.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"),
         ("2 and 3 only", "stock exchanges are excluded from the Act"),
         ("1, 2 and 3", "statement 3 is false")],
        "The Act requires RBI authorisation to operate a payment system and gives legal finality to settlement. Stock exchanges and their clearing corporations are kept outside its scope.",
        basis=f"{PSS}, ss. 4, 23 and 34", doubt=(2, "section numbers for authorisation, finality and the stock-exchange exclusion"))
    k.o("The settlement finality provision of the PSS Act chiefly protects completed settlements against:",
        "unwinding on a member's failure",
        [("sudden rises in interest rates", "finality is a legal, not a pricing, protection"),
         ("customer card chargeback claims", "finality concerns interbank settlement, not card disputes"),
         ("adverse exchange-rate changes", "currency movements are unrelated to settlement finality")],
        "Finality ensures that a settlement already done cannot be reversed even if a participant becomes insolvent afterwards. This prevents one failure from cascading through the system.",
        basis=f"{PSS}, s. 23", doubt=(1, "finality section number"))
    k.o("Which of the following requires RBI authorisation under the PSS Act, 2007?",
        "A non-bank wallet issuer",
        [("A retailer's own store card", "closed system PPIs are outside the Act"),
         ("A stock exchange's clearing house", "stock exchange clearing is excluded from the Act"),
         ("A bank's internal branch ledger", "an internal ledger is not a payment system")],
        "A non-bank issuing semi-closed wallets operates a payment system and needs RBI authorisation. Closed-loop store cards and stock exchange clearing are outside the Act's authorisation regime.",
        basis=f"{PSS}, s. 4")
    k.o("Consider the following statements:\n1. The PSS Act was enacted in 2007 and brought into force in 2008.\n"
        "2. NPCI operates retail payment systems under authorisation granted by RBI.\n"
        "3. RBI itself operates NEFT and RTGS.\nWhich of the statements given above is/are correct?",
        "1, 2 and 3",
        [("1 and 2 only", "statement 3 is also correct"),
         ("2 and 3 only", "statement 1 is also correct"),
         ("1 and 3 only", "statement 2 is also correct")],
        "The Act came into force on 12 August 2008, and NPCI runs systems such as UPI and IMPS under PSS Act authorisation. RBI directly operates the NEFT and RTGS systems.",
        basis=PSS, doubt=(1, "commencement date of 12 August 2008"))
    k.o("The international standards that RBI applies to systemically important financial market infrastructures such as RTGS are:",
        "CPMI-IOSCO PFMI",
        [("Basel III LCR norms", "LCR is a bank liquidity standard"),
         ("FATF Recommendations", "FATF sets AML/CFT standards"),
         ("IFRS 9 standards", "IFRS 9 is an accounting standard")],
        "The Principles for Financial Market Infrastructures, issued by CPMI and IOSCO in 2012, set standards for payment and settlement systems. RBI uses them in overseeing FMIs.",
        basis="CPMI-IOSCO Principles for Financial Market Infrastructures, 2012", doubt=(1, "scope of RBI's adoption of PFMI"))
    k.o("Under the PSS Act, RBI may revoke a payment system's authorisation mainly when the operator:",
        "breaches its authorisation terms",
        [("reports a loss in any single year", "a single year's loss is not a ground"),
         ("changes its statutory auditors", "auditor change is not a ground for revocation"),
         ("opens an office in a new city", "expansion does not trigger revocation")],
        "RBI can revoke an authorisation if the operator fails to comply with the Act, its directions or the conditions of authorisation. The operator is given a chance to be heard first.",
        basis=f"{PSS}, s. 8", doubt=(2, "revocation section number and exact grounds"))
    k.o("Payment system oversight by a central bank primarily aims to ensure that payment systems are:",
        "safe and efficient",
        [("profitable for operators", "profitability is not the oversight objective"),
         ("owned by government", "oversight applies regardless of ownership"),
         ("free for all users", "pricing is not the core objective of oversight")],
        "Oversight monitors payment systems against standards so that they remain safe, efficient and reliable. It protects users and the stability of the financial system.",
        basis="concept", lv="L2")

    # ================= Prepaid instruments and wallets =================
    k.mt("bank-prepaid-instruments-and-wallets")
    k.f("Prepaid payment instruments (PPIs) are instruments that:",
        "let users spend value stored in advance",
        ["let users borrow up to a set limit", "debit a linked bank account each time", "pay by a cheque on the issuer bank"],
        "A PPI holds value loaded in advance, which is then used to buy goods and services or send money. Credit cards involve borrowing and debit cards draw on a bank account.",
        basis=PPI_MD)
    k.f("A mobile wallet loaded from a bank account and used to pay merchants is an example of a:",
        "Prepaid payment instrument",
        ["Credit card instrument", "Demand deposit in a bank", "Debit card instrument"],
        "A mobile wallet stores pre-loaded value, so it is a PPI. It is not a bank deposit and does not give credit.",
        basis=PPI_MD)
    k.f("A PPI that can be used only to buy goods and services from the entity that issued it is called a:",
        "Closed system PPI",
        ["Full-KYC PPI", "Open system PPI", "Small PPI"],
        "Closed system PPIs, such as a retailer's own gift card, work only with the issuer. They do not allow cash withdrawal or payment to third parties.",
        basis=PPI_MD)
    k.f("Gift PPIs issued under RBI's PPI directions are:",
        "Not reloadable",
        ["Usable for cash withdrawal", "Interest-bearing", "Linked to overdrafts"],
        "Gift PPIs carry a fixed loaded value and cannot be reloaded. Cash withdrawal from them is not permitted.",
        basis=PPI_MD, lv="L2", doubt=(1, "gift PPI conditions may be revised in future directions"))
    k.f("A non-bank PPI issuer must keep the money collected from wallet holders in:",
        "an escrow account with a bank",
        ["its own operating current account", "a fixed deposit with NPCI", "a reserve account with SEBI"],
        "Non-bank PPI issuers must park customer funds in an escrow account with a scheduled commercial bank. This protects holders' money from the issuer's own business risks.",
        basis=PPI_MD, lv="L2")
    k.o("Consider the following statements about RBI's PPI directions of 2021:\n"
        "1. PPIs are classified into small PPIs and full-KYC PPIs.\n"
        "2. Closed system PPIs require RBI authorisation.\n"
        "3. Small PPIs cannot be used for cash withdrawal.\nWhich of the statements given above is/are correct?",
        "1 and 3 only",
        [("1 only", "statement 3 is also correct"),
         ("2 and 3 only", "closed system PPIs need no RBI authorisation"),
         ("1, 2 and 3", "statement 2 is false")],
        "The 2021 directions classify PPIs as small or full-KYC, replacing the older closed/semi-closed/open labels for regulated PPIs. Closed system PPIs are not payment systems and need no authorisation.",
        basis=PPI_MD, doubt=(1, "classification as framed in the 2021 Master Direction"))
    k.o("Under RBI's PPI framework, interoperability through card networks and UPI is mandatory for:",
        "Full-KYC PPIs",
        [("Gift PPIs", "gift PPIs are exempt from mandatory interoperability"),
         ("Closed system PPIs", "these are outside RBI's PPI regulation"),
         ("Small PPIs", "interoperability is not mandated for small PPIs")],
        "RBI mandated interoperability for full-KYC PPIs so that wallets work across networks and UPI. Gift and mass transit PPIs are exempt.",
        basis=PPI_MD, doubt=(2, "interoperability mandate details and exemptions"))
    k.o("Closed system PPIs are not treated as payment systems under the PSS Act because they:",
        "involve no third-party settlement",
        [("are always issued by scheduled banks", "closed PPIs are issued by merchants or entities"),
         ("are regulated by SEBI, not RBI", "SEBI does not regulate PPIs"),
         ("carry DICGC deposit insurance", "PPIs are not insured deposits")],
        "A closed system PPI is used only with the issuer, so no payment to a third party or settlement between institutions is involved. It therefore falls outside the PSS Act's authorisation regime.",
        basis=PSS)
    k.o("Consider the following statements:\n1. Banks may issue PPIs after obtaining RBI's approval.\n"
        "2. Non-bank entities need authorisation under the PSS Act to issue PPIs.\n"
        "3. Only NPCI can issue PPIs.\nWhich of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"),
         ("2 and 3 only", "NPCI does not have a monopoly on PPI issue"),
         ("1, 2 and 3", "statement 3 is false")],
        "Both banks and authorised non-bank entities can issue PPIs under RBI's framework. NPCI operates payment networks and is not the sole PPI issuer.",
        basis=PPI_MD)
    k.o("Which is a correct distinction between a non-bank wallet balance and a savings deposit?",
        "The wallet balance is not a bank deposit",
        [("Wallet balances earn savings interest", "PPI balances are non-interest-bearing"),
         ("Wallet balances are RBI liabilities", "only currency and CBDC are RBI liabilities"),
         ("Issuers may lend out wallet funds", "funds must be kept in escrow, not lent")],
        "Money in a non-bank wallet is pre-loaded value held in escrow, not a deposit of a bank. It does not earn interest the way a savings deposit does.",
        basis=PPI_MD, doubt=(2, "deposit insurance and interest treatment of PPI balances inferred from the framework"))
    k.o("The PPI-MTS category in RBI's PPI directions is meant for:",
        "mass transit system fares",
        [("merchant terminal settlement", "MTS here does not refer to merchant terminals"),
         ("mobile top-up services", "MTS here does not refer to telecom recharges"),
         ("monthly salary transfers", "salary payments are not the PPI-MTS purpose")],
        "PPI-MTS are PPIs issued by mass transit operators, such as metro cards, mainly to pay transit fares. They have relaxed KYC as they serve a narrow purpose.",
        basis=PPI_MD, doubt=(2, "PPI-MTS category details in the 2021 directions"))
    k.o("A small PPI holder wants to transfer wallet money to a bank account. What must happen first?",
        "The PPI is upgraded to full KYC",
        [("The issuer gets NPCI approval", "NPCI approval is not the requirement"),
         ("The wallet links an RTGS account", "no RTGS link is required"),
         ("The holder pays a GST deposit", "no such deposit exists")],
        "Small PPIs are issued on minimal customer details and do not allow fund transfer to bank accounts. Completing full KYC unlocks such transfers.",
        basis=PPI_MD, lv="L4", doubt=(2, "permitted uses of small PPIs could be revised"))

    # ================= UPI and its evolution =================
    k.mt("bank-upi-and-its-evolution")
    k.f("Unified Payments Interface (UPI) was developed by:",
        "NPCI",
        ["RBI", "IDRBT", "IBA"],
        "UPI was developed and is operated by the National Payments Corporation of India. RBI regulates it as a payment system under the PSS Act.",
        basis="concept")
    k.f("In UPI, the term VPA stands for:",
        "Virtual Payment Address",
        ["Verified Payee Account", "Virtual Personal Account", "Validated Payment Alias"],
        "A Virtual Payment Address, such as name@bank, identifies a UPI user without sharing account number and IFSC. It is often called the UPI ID.",
        basis="concept")
    k.f("BHIM, the UPI app launched by NPCI, stands for:",
        "Bharat Interface for Money",
        ["Bharat Instant Money", "Bharat Integrated Mobile", "Bank Help for Instant Money"],
        "BHIM means Bharat Interface for Money and was launched in December 2016. It works with any bank's account through UPI.",
        basis="concept")
    k.f("UPI 123PAY was introduced mainly to serve:",
        "Feature phone users",
        ["Smartwatch users", "Foreign tourists", "Corporate treasuries"],
        "UPI 123PAY allows payments from feature phones through IVR, missed calls, app-based and sound-based methods. It extends UPI to users without smartphones.",
        basis="concept")
    k.f("UPI was launched in India in which year?",
        "2016",
        ["2012", "2014", "2018"],
        "UPI was launched by NPCI in 2016. BHIM followed at the end of the same year.",
        basis="concept")
    k.o("Consider the following statements about UPI:\n1. A user can link more than one bank account in a single UPI app.\n"
        "2. UPI supports both pay (push) and collect (pull) requests.\n"
        "3. UPI transactions are settled between banks on a gross basis in RTGS.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"),
         ("2 and 3 only", "UPI uses deferred net settlement"),
         ("1, 2 and 3", "statement 3 is false")],
        "UPI lets one app access several bank accounts and supports both pay and collect flows. Interbank positions are settled on a deferred net basis, not one by one in RTGS.",
        basis="concept", lv="L2")
    k.o("UPI Lite is designed for small-value payments using:",
        "an on-device wallet balance",
        [("a credit line from NPCI", "NPCI does not extend credit"),
         ("the payer's RTGS account", "RTGS accounts are held only by banks"),
         ("a prepaid gift card", "UPI Lite is not a gift instrument")],
        "UPI Lite holds a small balance on the device so that low-value payments do not hit the bank's core system each time. This speeds up payments and reduces load on banks.",
        basis="concept", doubt=(1, "UPI Lite design features may be extended by NPCI"))
    k.o("The UPI feature that lets a customer set up recurring payments, such as subscriptions, is:",
        "UPI AutoPay",
        [("UPI Lite", "UPI Lite is for small-value payments"),
         ("UPI 123PAY", "UPI 123PAY serves feature phone users"),
         ("UPI Global", "this concerns cross-border use, not mandates")],
        "UPI AutoPay lets users create e-mandates for recurring debits. Each mandate is authorised once with the UPI PIN.",
        basis="concept", lv="L2")
    k.o("Consider the following statements about UPI 2.0, launched in 2018:\n"
        "1. It allowed overdraft accounts to be linked to UPI.\n2. It introduced one-time mandates.\n"
        "3. It removed the need for a UPI PIN.\nWhich of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"),
         ("2 and 3 only", "the UPI PIN was not removed"),
         ("1, 2 and 3", "statement 3 is false")],
        "UPI 2.0 added overdraft linking, one-time mandates, invoice in the inbox and signed intent and QR. Authorisation by UPI PIN remained essential.",
        basis="concept", doubt=(1, "feature list of UPI 2.0 as announced by NPCI in 2018"))
    k.o("When credit cards were first allowed to be linked to UPI, which cards were covered?",
        "RuPay credit cards",
        [("Visa credit cards", "Visa cards were not covered at the outset"),
         ("Mastercard cards", "Mastercard cards were not covered at the outset"),
         ("Corporate charge cards", "charge cards were not covered")],
        "RBI permitted linking of credit cards to UPI starting with RuPay credit cards in 2022. RuPay is NPCI's domestic card network.",
        basis="concept", doubt=(1, "scope may have widened to other networks later"))
    k.o("The international expansion of UPI and RuPay is handled by:",
        "NIPL, an NPCI subsidiary",
        [("EXIM Bank of India", "EXIM Bank finances trade, not payment networks"),
         ("IDRBT, a technology institute", "IDRBT is a banking technology institute"),
         ("SWIFT India, a messaging firm", "SWIFT India handles messaging, not UPI expansion")],
        "NPCI International Payments Limited (NIPL) is NPCI's subsidiary for taking UPI and RuPay abroad. It partners with foreign payment systems and central banks.",
        basis="concept", doubt=(1, "subsidiary name and remit"))
    k.o("UPI was built on top of which existing NPCI infrastructure?",
        "IMPS",
        [("NACH", "NACH handles bulk mandates"),
         ("CTS", "CTS clears cheque images"),
         ("AePS", "AePS uses Aadhaar biometrics at BC points")],
        "UPI uses the IMPS platform for instant interbank fund transfer. It adds a layer of virtual addresses, multiple accounts and collect requests.",
        basis="concept", lv="L2")

    # ================= Artificial intelligence and analytics in banking =================
    k.mt("bank-artificial-intelligence-and-analytics")
    k.f("Chatbots that answer customer queries in banking mainly rely on:",
        "Natural language processing",
        ["Blockchain consensus", "Optical fibre switching", "Magnetic ink recognition"],
        "Natural language processing lets software understand and respond to human language. It is the core technology behind banking chatbots and voice assistants.",
        basis="concept")
    k.f("Machine learning is best described as a branch of:",
        "Artificial intelligence",
        ["Cloud storage", "Cryptography", "Core banking"],
        "Machine learning is a branch of artificial intelligence in which systems learn patterns from data. They improve without being explicitly programmed for each case.",
        basis="concept")
    k.f("In banking technology, RPA stands for:",
        "Robotic Process Automation",
        ["Rapid Payment Authorisation", "Remote Process Access", "Risk Profile Analytics"],
        "Robotic Process Automation uses software bots to perform repetitive rule-based tasks, such as data entry and reconciliation. It does not involve physical robots.",
        basis="concept")
    k.f("The three classic 'Vs' that characterise big data are:",
        "Volume, velocity and variety",
        ["Value, vision and validity", "Volume, value and visibility", "Velocity, vault and verification"],
        "Big data is described by its large volume, high velocity of generation and wide variety of formats. Later frameworks add veracity and value.",
        basis="concept")
    k.f("Using a borrower's past repayment record to estimate the chance of default is an example of:",
        "Predictive analytics",
        ["Descriptive reporting", "Data encryption", "Batch processing"],
        "Predictive analytics uses historical data to forecast future outcomes such as default. Credit scoring models are a common banking example.",
        basis="concept", lv="L2")
    k.o("Consider the following statements:\n1. Supervised learning trains on labelled outcomes, such as past fraud tags.\n"
        "2. Grouping customers into segments without predefined labels is unsupervised learning.\n"
        "3. Reinforcement learning requires no feedback from the environment.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"),
         ("2 and 3 only", "reinforcement learning depends on rewards as feedback"),
         ("1, 2 and 3", "statement 3 is false")],
        "Supervised models learn from labelled examples, while clustering finds groups without labels. Reinforcement learning relies on reward feedback from its environment.",
        basis="concept")
    k.o("A bank's system flags a card used in two distant cities within minutes. This illustrates the use of:",
        "Anomaly detection",
        [("Data warehousing", "warehousing stores data but does not flag events"),
         ("Load balancing", "load balancing spreads traffic across servers"),
         ("Data mirroring", "mirroring copies data for resilience")],
        "Anomaly detection identifies transactions that deviate from a customer's normal pattern. It is widely used for real-time fraud monitoring.",
        basis="concept", lv="L2")
    k.o("A supervisor objects that a bank's AI credit model cannot show why a loan was rejected. This concern relates to:",
        "Model explainability",
        [("Data latency", "latency is about speed of data"),
         ("Network redundancy", "redundancy is about backup links"),
         ("Storage capacity", "capacity is unrelated to decision reasons")],
        "Explainability means the reasons behind a model's output can be understood and communicated. Lenders need it to justify decisions to customers and supervisors.",
        basis="concept")
    k.o("Training a lending model on historical data in which a group of borrowers was under-served is most likely to cause:",
        "Algorithmic bias",
        [("Settlement risk", "settlement risk arises in payment systems"),
         ("Overdraft creep", "this is not a model risk term"),
         ("Interest rate risk", "rate risk comes from rate movements")],
        "A model reproduces patterns in its training data, so past unfairness can be carried forward. Banks must test models for such bias before use.",
        basis="concept")
    k.o("Analytics that recommends the best action, such as which product to offer a customer, is called:",
        "Prescriptive analytics",
        [("Descriptive analytics", "it summarises what happened"),
         ("Diagnostic analytics", "it explains why something happened"),
         ("Predictive analytics", "it forecasts but does not recommend action")],
        "Prescriptive analytics goes beyond forecasting to suggest the action most likely to achieve a goal. It builds on descriptive and predictive analysis.",
        basis="concept")
    k.o("A generative AI assistant confidently cites an RBI circular number that does not exist. This is known as:",
        "Hallucination",
        [("Overfitting", "overfitting is poor generalisation from training data"),
         ("Phishing", "phishing is a deliberate fraud by a person"),
         ("Data leakage", "leakage is unintended exposure of data")],
        "Generative models can produce fluent but false content, which is called hallucination. Banks therefore need human review of AI-generated output.",
        basis="concept")
    k.o("Consider the following statements:\n1. Alternative data, such as utility bill payments, can help assess new-to-credit borrowers.\n"
        "2. Using AI removes the need for human oversight of credit decisions.\n"
        "3. AI models must be monitored because their accuracy can drift over time.\n"
        "Which of the statements given above is/are correct?",
        "1 and 3 only",
        [("1 only", "statement 3 is also correct"),
         ("2 and 3 only", "AI does not remove the need for oversight"),
         ("1, 2 and 3", "statement 2 is false")],
        "Alternative data widens credit access for thin-file borrowers, but model performance can drift as conditions change. Human oversight and periodic validation remain necessary.",
        basis="concept")

    # ================= Core banking and digital channels =================
    k.mt("bank-core-banking-and-digital-channels")
    k.f("In banking, CBS stands for:",
        "Core Banking Solution",
        ["Central Banking System", "Customer Branch Service", "Credit Bureau Software"],
        "A Core Banking Solution links all branches of a bank to a central database. Customers can then transact from any branch or channel.",
        basis="concept")
    k.f("The word CORE in core banking is expanded as:",
        "Centralised Online Real-time Exchange",
        ["Central Operations and Retail Exchange", "Customer Online Record Entry", "Centralised Office Reconciliation Engine"],
        "CORE stands for Centralised Online Real-time Exchange. All branches post to a central system in real time.",
        basis="concept", lv="L2")
    k.f("Under the Cheque Truncation System (CTS), what travels from the presenting bank to the drawee bank?",
        "An image of the cheque",
        ["The physical cheque", "A demand draft", "A paper photocopy"],
        "CTS stops the physical cheque at the presenting bank and sends an electronic image with data. This speeds up clearing and cuts the risk of loss in transit.",
        basis="concept")
    k.f("The code printed on cheques using magnetic ink is called the MICR code. MICR stands for:",
        "Magnetic Ink Character Recognition",
        ["Magnetic Imprint Character Reader", "Machine Ink Code Recognition", "Magnetic Ink Cheque Registration"],
        "MICR stands for Magnetic Ink Character Recognition. The code identifies the bank and branch for cheque processing.",
        basis="concept")
    k.f("A White Label ATM is owned and operated by:",
        "an authorised non-bank entity",
        ["a sponsor public sector bank", "RBI's currency chest", "NPCI directly"],
        "White Label ATMs are set up and run by non-bank entities authorised by RBI under the PSS Act. They carry the operator's own brand.",
        basis=PSS, lv="L2")
    k.o("Consider the following statements:\n1. In a Brown Label ATM, the hardware is owned by a service provider while cash management and connectivity come from a sponsor bank.\n"
        "2. White Label ATM operators are authorised by RBI under the PSS Act.\n"
        "3. White Label ATMs carry the logo of a sponsor bank.\nWhich of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"),
         ("2 and 3 only", "white label ATMs carry the operator's brand"),
         ("1, 2 and 3", "statement 3 is false")],
        "Brown Label ATMs are outsourced machines that carry the sponsor bank's brand, with the bank handling cash and network. White Label ATMs are run and branded by authorised non-banks.",
        basis=PSS, doubt=(1, "branding conventions of brown label ATMs"))
    k.o("The main operational change brought by Core Banking Solutions is that:",
        "accounts are bank-wide, not branch-bound",
        [("branches stop keeping any records", "branches still access and update records"),
         ("cheques are no longer accepted at all", "CBS does not abolish cheques"),
         ("interest rates are set by each branch", "CBS centralises product rules")],
        "With a single central database, a customer's account can be accessed from any branch or channel. This enabled anywhere banking.",
        basis="concept", lv="L2")
    k.o("In disaster recovery planning, the maximum acceptable time to restore a system after a disruption is called the:",
        "Recovery Time Objective",
        [("Recovery Point Objective", "RPO is the maximum acceptable data loss"),
         ("Mean Time Between Failures", "MTBF measures reliability, not restoration"),
         ("Service Level Agreement", "an SLA is a contract, not a restoration metric")],
        "RTO is the target time within which a system must be back after an outage. RPO, by contrast, sets how much data loss measured in time is acceptable.",
        basis="concept", trap="RTO is about downtime; RPO is about data loss.")
    k.o("The Aadhaar Enabled Payment System (AePS) lets a customer withdraw cash at a business correspondent point using:",
        "Aadhaar and biometrics",
        [("Debit card and PIN", "AePS does not need a card"),
         ("UPI ID and UPI PIN", "that is a UPI flow"),
         ("Cheque and signature", "cheques are not used in AePS")],
        "AePS, operated by NPCI, authenticates the customer through Aadhaar biometrics on a micro-ATM. It supports cash withdrawal, deposit and balance enquiry.",
        basis="concept", lv="L2")
    k.o("Bulk recurring transactions, such as salary credits and loan EMI debits, are mainly processed through:",
        "NACH",
        [("RTGS", "RTGS handles individual transfers in real time"),
         ("CTS", "CTS clears cheques"),
         ("AePS", "AePS serves biometric transactions at BC points")],
        "The National Automated Clearing House, operated by NPCI, handles high-volume repetitive credits and debits. It replaced the older ECS system.",
        basis="concept", lv="L2")
    k.o("At a card POS terminal, the fee the merchant's bank charges the merchant is known as the:",
        "Merchant Discount Rate",
        [("Interchange Settlement Fee", "interchange is paid between banks"),
         ("Point of Sale Levy", "this is not a standard term"),
         ("Card Acceptance Duty", "this is not a standard term")],
        "The Merchant Discount Rate is charged by the acquiring bank to the merchant on each card transaction. Part of it is passed on as interchange to the card-issuing bank.",
        basis="concept", lv="L2")
    k.o("Under RBI's framework, an Account Aggregator is registered as a type of:",
        "Non-banking financial company",
        [("Payments bank", "AAs are not banks"),
         ("Small finance bank", "AAs do not take deposits or lend"),
         ("Credit information company", "CICs are governed by a separate Act")],
        "Account Aggregators are NBFCs that move a customer's financial data between institutions with the customer's consent. They cannot see or store the data for their own use.",
        basis="RBI Master Direction – Non-Banking Financial Company – Account Aggregator (Reserve Bank) Directions, 2016",
        doubt=(1, "Master Direction title wording"))

    # ================= Cyber security in banking =================
    k.mt("bank-cyber-security-in-banking")
    k.f("Sending fake emails that pretend to come from a bank in order to steal login details is called:",
        "Phishing",
        ["Spoofing", "Hacking", "Spamming"],
        "Phishing uses deceptive emails or links to trick users into revealing passwords or card details. Banks never ask for such details by email.",
        basis="concept", trap="Spoofing is faking a sender identity; phishing is the overall fraud to steal data.")
    k.f("A fraudster phones a customer pretending to be a bank official and asks for the OTP. This is known as:",
        "Vishing",
        ["Smishing", "Phishing", "Pharming"],
        "Vishing is voice phishing carried out through phone calls. Smishing uses SMS, and pharming redirects users to fake websites.",
        basis="concept")
    k.f("Logging in with a password and then entering an OTP sent to the registered mobile is an example of:",
        "Two-factor authentication",
        ["Single sign-on access", "Biometric encryption", "Role-based access control"],
        "Two-factor authentication combines something the user knows, such as a password, with something the user has, such as a phone. This makes stolen passwords alone insufficient.",
        basis="concept")
    k.f("A padlock symbol and 'https' in the browser address bar indicate that data between the user and the site is:",
        "Encrypted in transit",
        ["Stored on the user's device", "Free from all malware", "Backed up daily"],
        "HTTPS uses TLS to encrypt data exchanged between the browser and the server. It does not guarantee that the site itself is genuine or virus-free.",
        basis="concept")
    k.f("India's national nodal agency for responding to cyber security incidents is:",
        "CERT-In",
        ["NCIIPC", "IDRBT", "NPCI"],
        "The Indian Computer Emergency Response Team is the national agency for incident response under the IT Act, 2000. NCIIPC protects critical information infrastructure.",
        basis="Information Technology Act, 2000, s. 70B", trap="NCIIPC (s. 70A) protects critical infrastructure; CERT-In (s. 70B) handles incident response.")
    k.o("Consider the following statements:\n1. Symmetric encryption uses the same key to encrypt and decrypt.\n"
        "2. Data encrypted with a recipient's public key is decrypted with the recipient's private key.\n"
        "3. A digital signature is created with the signer's public key.\nWhich of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"),
         ("2 and 3 only", "signatures use the signer's private key"),
         ("1, 2 and 3", "statement 3 is false")],
        "Symmetric systems share one secret key, while asymmetric systems use a public-private key pair. A digital signature is created with the signer's private key and verified with the public key.",
        basis="concept")
    k.o("Consider the following statements about RBI's Cyber Security Framework in Banks (2016):\n"
        "1. Banks must have a board-approved cyber security policy distinct from the broader IT policy.\n"
        "2. Banks are expected to set up a Security Operations Centre.\n"
        "3. Banks need not report cyber incidents to RBI.\nWhich of the statements given above is/are correct?",
        "1 and 2 only",
        [("1 only", "statement 2 is also correct"),
         ("2 and 3 only", "banks must report cyber incidents to RBI"),
         ("1, 2 and 3", "statement 3 is false")],
        "The 2016 framework asked banks to adopt a separate board-approved cyber security policy and set up a SOC for continuous monitoring. Cyber incidents must be reported to RBI.",
        basis="RBI circular – Cyber Security Framework in Banks, 2 June 2016", doubt=(1, "circular date and SOC wording"))
    k.o("A fraudster obtains a duplicate SIM for a customer's mobile number to receive banking OTPs. This is:",
        "SIM swap fraud",
        [("Card skimming", "skimming copies card data at terminals"),
         ("Pharming", "pharming redirects to fake websites"),
         ("Salami attack", "salami attacks skim tiny sums repeatedly")],
        "In SIM swap fraud, the criminal takes over the victim's number and intercepts OTPs. Sudden loss of mobile network is a common warning sign.",
        basis="concept", lv="L2")
    k.o("EMV chip cards mainly reduce which type of fraud compared with magnetic stripe cards?",
        "Counterfeiting via skimming",
        [("Phishing of one-time passwords", "chips do not stop users revealing OTPs"),
         ("SIM swap fraud", "SIM swaps target mobile numbers"),
         ("Vishing by phone calls", "chips do not stop social engineering")],
        "Magnetic stripe data is static and easily copied, whereas an EMV chip generates dynamic data for each transaction. This makes cloned cards far harder to use.",
        basis="concept")
    k.o("Card tokenisation protects customers mainly by:",
        "replacing card details with a token",
        [("encrypting the PIN on the chip", "tokenisation does not concern PIN storage"),
         ("blocking all online transactions", "tokenised cards are used online"),
         ("storing CVV with every merchant", "merchants may not store CVV")],
        "Tokenisation substitutes the actual card number with a unique token for a specific merchant or device. A breach at the merchant then does not expose real card details.",
        basis="RBI framework on tokenisation of card transactions", doubt=(1, "framework circular names and dates not cited"))
    k.o("Flooding a bank's internet banking servers with traffic from many compromised machines to make them unavailable is a:",
        "Distributed denial of service",
        [("Man-in-the-middle attack", "MITM intercepts communication"),
         ("SQL injection on databases", "SQL injection targets databases"),
         ("Ransomware attack", "ransomware encrypts files for ransom")],
        "A DDoS attack overwhelms servers with traffic from many sources, typically a botnet. The aim is to disrupt service rather than steal data.",
        basis="concept")
    k.o("The specialised cell set up by RBI in 2015 for cyber security and IT examination of banks is the:",
        "CSITE cell",
        [("CERT-Fin", "this is not RBI's examination cell"),
         ("NCIIPC", "NCIIPC is a national agency, not an RBI cell"),
         ("IDRBT", "IDRBT is a research institute")],
        "RBI created the Cyber Security and IT Examination (CSITE) cell within its supervision department in 2015. It examines banks' IT and cyber resilience.",
        basis="concept", doubt=(1, "year of CSITE set-up"))
