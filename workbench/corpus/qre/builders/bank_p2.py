"""QRE-BANK-A part: Development Financial Institutions; Global Financial System Developments."""

ST = ["1 only", "2 only", "1 and 2 only", "1, 2 and 3"]


def s3(correct):
    return correct, [x for x in ST if x != correct]


def add_all(k):
    # ================= EXIM Bank =================
    k.mt("bank-exim-bank")
    k.f("Under which Act was the Export-Import Bank of India set up?",
        "Export-Import Bank of India Act, 1981", ["Foreign Exchange Management Act, 1999",
        "Foreign Trade (Development and Regulation) Act, 1992", "Banking Regulation Act, 1949"],
        "EXIM Bank is a statutory body created by the Export-Import Bank of India Act, 1981. It began operations in 1982.",
        basis="Export-Import Bank of India Act, 1981", trap="FEMA governs foreign exchange; it did not create EXIM Bank.")
    k.f("Where is the head office of the Export-Import Bank of India located?",
        "Mumbai", ["New Delhi", "Kolkata", "Chennai"],
        "EXIM Bank has its head office in Mumbai. It operates through regional offices in India and representative offices abroad.",
        basis="concept")
    k.f("EXIM Bank was set up mainly to finance, facilitate and promote which of the following?",
        "India's international trade", ["Rural infrastructure projects", "Housing finance companies",
        "Small industrial units"],
        "EXIM Bank is the apex institution for financing, facilitating and promoting India's foreign trade. Rural credit lies with NABARD and housing finance with NHB.",
        basis="Export-Import Bank of India Act, 1981")
    k.f("Who owns the entire share capital of the Export-Import Bank of India?",
        "Government of India", ["Reserve Bank of India", "State Bank of India", "Life Insurance Corporation of India"],
        "EXIM Bank is wholly owned by the Government of India. It is not a subsidiary of the RBI or of any commercial bank.",
        basis="Export-Import Bank of India Act, 1981")
    k.f("A credit extended by EXIM Bank to an overseas buyer so that it can pay for Indian goods is called a:",
        "Buyer's credit", ["Supplier's credit", "Packing credit", "Cash credit"],
        "In buyer's credit the loan goes to the foreign importer, who pays the Indian exporter. Supplier's credit is given to the Indian exporter instead.",
        basis="concept", lv="L2", trap="Supplier's credit is given to the Indian exporter, not the overseas buyer.")
    k.f("When EXIM Bank extends a Line of Credit (LOC) to a foreign government, the funds are mainly meant to:",
        "Buy goods and services from India", ["Repay that country's IMF loans",
        "Support that country's currency peg", "Build that country's forex reserves"],
        "An LOC lets the borrowing country import Indian goods, projects and services on deferred terms. It thus promotes Indian exports while supporting development abroad.",
        basis="concept", lv="L2")
    k.o("Consider the following statements about the Export-Import Bank of India:\n"
        "1. It was created by a statute passed in 1981.\n"
        "2. It is regulated by the Reserve Bank of India as an all-India financial institution.\n"
        "3. It accepts savings deposits from the general public.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "EXIM Bank was set up under the 1981 Act and is supervised by the RBI as an all-India financial institution. It raises funds through bonds and borrowings, not retail savings deposits.",
        basis="Export-Import Bank of India Act, 1981", doubt=(1, "Retail deposit point rests on EXIM's funding model rather than an express bar in the Act."))
    k.o("An Indian engineering firm wins a contract abroad and asks EXIM Bank for a loan to the firm itself so that it can allow deferred payment to its foreign client. This facility is best described as:",
        "Supplier's credit", [("Buyer's credit", "buyer's credit is lent to the foreign importer"),
        ("Line of Credit", "an LOC is extended to a foreign government or institution"),
        ("Export credit insurance", "insurance is ECGC's function, not a loan")],
        "Supplier's credit finances the Indian exporter, who in turn extends deferred credit to the buyer. Buyer's credit is lent directly to the overseas importer.",
        basis="concept", lv="L3")
    k.o("An exporter wants protection against the risk that a foreign buyer will not pay, and separately wants term finance for an overseas project. Which pair of institutions matches these two needs?",
        "ECGC for cover, EXIM Bank for finance", [("EXIM Bank for cover, ECGC for finance", "the roles are reversed"),
        ("SIDBI for cover, NABARD for finance", "neither deals with export credit risk"),
        ("NHB for cover, SIDBI for finance", "NHB is a housing finance institution")],
        "ECGC provides export credit insurance and guarantees against buyer and country risk. EXIM Bank provides the actual project and trade finance.",
        basis="concept", lv="L3")
    k.o("Government of India-supported Lines of Credit extended by EXIM Bank to developing countries are associated with which scheme?",
        "Indian Development and Economic Assistance Scheme", [
        ("Market Access Initiative Scheme", "MAI supports export marketing, not concessional LOCs"),
        ("Remission of Duties and Taxes on Export Products", "RoDTEP refunds embedded taxes to exporters"),
        ("Interest Equalisation Scheme", "this subsidises interest on pre- and post-shipment credit")],
        "Under IDEAS the Government supports concessional LOCs channelled through EXIM Bank to partner countries. The other schemes are export incentives, not development assistance.",
        basis="concept", lv="L3", doubt=(2, "IDEAS remains the umbrella for GoI-supported LOCs; check it has not been renamed or restructured."))
    k.o("Which of the following is NOT a normal source of funds for the Export-Import Bank of India?",
        "Demand deposits from retail customers", [("Bonds issued in the domestic market", "EXIM routinely issues domestic bonds"),
        ("Borrowings in international markets", "EXIM raises foreign currency loans and bonds abroad"),
        ("Capital contributed by the Government", "the Government is its sole shareholder")],
        "EXIM Bank funds itself through capital, domestic and overseas bonds and borrowings. It does not run retail demand deposit accounts like a commercial bank.",
        basis="concept", lv="L3")
    k.o("At its inception EXIM Bank took over the operations of which earlier entity?",
        "International Finance Wing of IDBI", [("Export Promotion Council of India", "export promotion councils are trade bodies, not lenders"),
        ("Foreign Department of the RBI", "the RBI's foreign exchange functions stayed with the RBI"),
        ("Export Credit Guarantee Corporation", "ECGC continues as a separate insurer")],
        "EXIM Bank was formed to take over the export finance operations of IDBI's International Finance Wing. This created a dedicated institution for foreign trade finance.",
        basis="Export-Import Bank of India Act, 1981", lv="L4", doubt=(2, "Exact name of the IDBI division taken over should be confirmed."))

    # ================= NABARD =================
    k.mt("bank-nabard")
    k.f("What does NABARD stand for?",
        "National Bank for Agriculture and Rural Development", ["National Bank for Agricultural and Regional Development",
        "National Board for Agriculture and Rural Development", "National Bank for Agro and Rural Deposits"],
        "NABARD is the National Bank for Agriculture and Rural Development. It is the apex development bank for agriculture and rural credit.",
        basis="National Bank for Agriculture and Rural Development Act, 1981")
    k.f("In which year was NABARD established?",
        "1982", ["1969", "1975", "1990"],
        "NABARD was set up on 12 July 1982 under the NABARD Act, 1981. It took over agricultural credit functions from the RBI.",
        basis="National Bank for Agriculture and Rural Development Act, 1981")
    k.f("NABARD was set up on the recommendation of which committee?",
        "CRAFICARD", ["Narasimham Committee", "Rangarajan Committee", "Tandon Committee"],
        "The Committee to Review Arrangements for Institutional Credit for Agriculture and Rural Development (CRAFICARD), chaired by B. Sivaraman, recommended NABARD. The Narasimham committees dealt with banking sector reform.",
        basis="concept", lv="L2")
    k.f("Where is NABARD's head office?",
        "Mumbai", ["New Delhi", "Lucknow", "Hyderabad"],
        "NABARD is headquartered in Mumbai. Lucknow is the head office of SIDBI.",
        basis="concept", trap="Lucknow is SIDBI's head office, not NABARD's.")
    k.f("Which fund, created in 1995-96, is maintained by NABARD to finance rural infrastructure projects of state governments?",
        "Rural Infrastructure Development Fund", ["National Investment and Infrastructure Fund",
        "Rural Housing Fund", "Watershed Development Fund"],
        "RIDF is maintained by NABARD and lends to state governments for rural roads, irrigation and similar projects. Banks' priority sector shortfalls are deposited into it.",
        basis="concept", lv="L2", doubt=(1, "Year of RIDF creation (1995-96) is widely cited; confirm."))
    k.f("The Self-Help Group-Bank Linkage Programme was launched as a pilot in 1992 by:",
        "NABARD", ["SIDBI", "RBI", "NHB"],
        "NABARD launched the SHG-Bank Linkage Programme in 1992 to connect informal groups of the rural poor with formal banks. It grew into one of the largest microfinance programmes.",
        basis="concept")
    k.o("Consider the following statements about NABARD:\n"
        "1. It took over the functions of the Agricultural Refinance and Development Corporation.\n"
        "2. It conducts statutory inspection of Regional Rural Banks and cooperative banks.\n"
        "3. It accepts deposits from the general public like a commercial bank.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "NABARD absorbed ARDC and the RBI's agricultural credit functions, and inspects RRBs and state and district cooperative banks. It does not take public deposits.",
        basis="National Bank for Agriculture and Rural Development Act, 1981")
    k.o("Under which law is NABARD empowered to inspect Regional Rural Banks and cooperative banks on behalf of the RBI?",
        "Banking Regulation Act, 1949", [("Regional Rural Banks Act, 1976", "this Act sets up RRBs but is not the inspection power"),
        ("Deposit Insurance and Credit Guarantee Corporation Act, 1961", "DICGC Act deals with deposit insurance"),
        ("Reserve Bank of India Act, 1934", "the RBI Act does not delegate inspection to NABARD")],
        "The Banking Regulation Act, 1949 lets the RBI authorise NABARD to inspect RRBs and state and central cooperative banks. NABARD thus acts as the supervisor of these banks.",
        basis="Banking Regulation Act, 1949", lv="L4", doubt=(2, "Inspection power is usually traced to s. 35(6) of the BR Act; section deliberately not cited."))
    k.o("A farmer approaches NABARD's regional office for a crop loan. What is the most accurate response?",
        "Borrow from a bank, which NABARD refinances", [
        ("NABARD will sanction the crop loan itself directly", "NABARD does not normally lend to individual farmers"),
        ("NABARD will issue him a Kisan Credit Card", "KCCs are issued by banks, not by NABARD"),
        ("NABARD will refer the farmer to SIDBI", "SIDBI serves the MSME sector, not crop loans")],
        "NABARD mainly provides refinance to cooperative banks, RRBs and commercial banks, which lend to farmers. It is a wholesale development institution, not a retail lender.",
        basis="concept", lv="L3")
    k.o("Which NABARD subsidiary provides consultancy services in agriculture and rural development?",
        "NABCONS", [("NABKISAN", "NABKISAN provides credit to farmer producer organisations"),
        ("NABFINS", "NABFINS is a microfinance NBFC"),
        ("NABVENTURES", "NABVENTURES manages venture capital funds")],
        "NABARD Consultancy Services (NABCONS) offers consultancy in agriculture, rural development and allied areas. The other subsidiaries are financing entities.",
        basis="concept", lv="L3", doubt=(1, "Subsidiary list can grow; the NABCONS identification itself is stable."))
    k.o("Consider the following statements:\n"
        "1. The Kisan Credit Card scheme was introduced in 1998.\n"
        "2. The model KCC scheme was prepared by NABARD.\n"
        "3. KCCs are issued to farmers by NABARD directly.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "The KCC scheme was introduced in 1998 and NABARD prepared the model scheme. The cards are issued by commercial banks, RRBs and cooperative banks, not by NABARD.",
        basis="concept", lv="L3", doubt=(1, "KCC model scheme authorship attributed to NABARD (R.V. Gupta Committee); confirm."))
    k.o("A commercial bank falls short of its priority sector lending target. Into which NABARD-managed fund is it commonly required to deposit the shortfall?",
        "Rural Infrastructure Development Fund", [("Credit Guarantee Fund Trust for MSEs", "CGTMSE is a guarantee trust run with SIDBI"),
        ("Deposit Education and Awareness Fund", "DEA Fund holds unclaimed deposits with the RBI"),
        ("National Investment Fund", "this fund holds disinvestment proceeds")],
        "Priority sector shortfalls are allocated by the RBI to RIDF and similar funds. RIDF is administered by NABARD and lends to states for rural infrastructure.",
        basis="concept", lv="L3")

    # ================= NaBFID =================
    k.mt("bank-nabfid")
    k.f("What does NaBFID stand for?",
        "National Bank for Financing Infrastructure and Development", [
        "National Board for Funding Infrastructure and Defence",
        "National Bank for Financial Inclusion and Development",
        "National Bureau for Financing Industry and Development"],
        "NaBFID is the National Bank for Financing Infrastructure and Development. It is a development financial institution for infrastructure.",
        basis="National Bank for Financing Infrastructure and Development Act, 2021")
    k.f("NaBFID was set up under an Act passed in which year?",
        "2021", ["2016", "2019", "2023"],
        "Parliament passed the National Bank for Financing Infrastructure and Development Act in 2021. It created NaBFID as a statutory DFI.",
        basis="National Bank for Financing Infrastructure and Development Act, 2021")
    k.f("NaBFID is primarily meant to provide long-term finance to which sector?",
        "Infrastructure", ["Agriculture", "Housing", "Micro enterprises"],
        "NaBFID finances long-gestation infrastructure projects. Agriculture, housing and micro enterprises are served by NABARD, NHB and SIDBI respectively.",
        basis="National Bank for Financing Infrastructure and Development Act, 2021")
    k.f("NaBFID is best classified as a:",
        "Development financial institution", ["Small finance bank in the private sector", "Payments bank for retail users", "Housing finance company"],
        "NaBFID is a statutory development financial institution. It does not take retail deposits or provide payment services like small finance or payments banks.",
        basis="concept")
    k.f("Where is NaBFID headquartered?",
        "Mumbai", ["New Delhi", "Bengaluru", "Gandhinagar"],
        "NaBFID has its head office in Mumbai. Gandhinagar hosts the GIFT City IFSC, not NaBFID.",
        basis="concept", doubt=(1, "Head office location taken as Mumbai; confirm against the Act/website."))
    k.f("Which body regulates and supervises NaBFID?",
        "Reserve Bank of India", ["Securities and Exchange Board of India", "Ministry of Road Transport", "NITI Aayog"],
        "NaBFID is regulated and supervised by the RBI as an all-India financial institution. SEBI regulates securities markets, not DFIs.",
        basis="National Bank for Financing Infrastructure and Development Act, 2021",
        doubt=(1, "RBI's role is under the Act and RBI's AIFI notification; confirm wording."))
    k.o("Consider the following statements about NaBFID:\n"
        "1. It has both financial and developmental objectives.\n"
        "2. The Act requires the Government of India's shareholding not to fall below 26 per cent.\n"
        "3. It was set up as a payments bank to serve infrastructure firms.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "The Act gives NaBFID financial and developmental objectives and keeps Government shareholding at no less than 26 per cent. It is a DFI, not a payments bank.",
        basis="National Bank for Financing Infrastructure and Development Act, 2021",
        doubt=(2, "26 per cent floor on GoI shareholding is from the Act; section not cited."))
    k.o("Which of the following falls under NaBFID's developmental objective rather than its financial objective?",
        "Building the market for infrastructure bonds", [("Lending directly to an infrastructure project", "direct lending is a financial objective"),
        ("Refinancing an existing project loan", "refinance is a financial objective"),
        ("Taking equity in an infrastructure company", "investment is part of the financial objective")],
        "The developmental objective covers developing bond and derivatives markets for infrastructure financing. Lending, refinancing and investing serve the financial objective.",
        basis="National Bank for Financing Infrastructure and Development Act, 2021", lv="L4",
        doubt=(1, "Split of objectives paraphrased from the Act."))
    k.o("Why is a dedicated DFI such as NaBFID considered necessary for infrastructure lending in India?",
        "Banks face asset-liability mismatch on long loans", [
        ("Banks are legally barred from infrastructure loans", "banks may lend to infrastructure"),
        ("Infrastructure projects need no long-term funds", "they need very long-tenor funds"),
        ("The RBI cannot regulate infrastructure lenders", "the RBI regulates both banks and DFIs")],
        "Banks fund themselves mostly with short-term deposits, so long-gestation project loans create maturity mismatch. A DFI raising long-term funds can carry such assets more safely.",
        basis="concept", lv="L3")
    k.o("Besides creating NaBFID, the NaBFID Act, 2021 also provides that:",
        "Others may seek an RBI licence to set up DFIs", [
        ("NABARD must merge with NaBFID", "NABARD remains a separate institution"),
        ("Banks may no longer finance infrastructure", "banks continue to lend to infrastructure"),
        ("SEBI will license all future DFIs", "licensing of DFIs rests with the RBI")],
        "The Act allows any person to apply to the RBI for a licence to set up a development financial institution. This opens the field to private DFIs alongside NaBFID.",
        basis="National Bank for Financing Infrastructure and Development Act, 2021", lv="L4",
        doubt=(2, "Private DFI licensing provision recalled from the Act; section not cited."))
    k.o("Consider the following statements on India's earlier DFIs:\n"
        "1. IDBI was set up as a development bank and later became a commercial bank.\n"
        "2. ICICI Ltd merged with ICICI Bank in 2002.\n"
        "3. IFCI was converted into a payments bank.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "IDBI was converted into a bank and ICICI Ltd merged with ICICI Bank in 2002, leaving a gap in long-term finance that NaBFID is meant to fill. IFCI never became a payments bank.",
        basis="concept", lv="L3")
    k.o("An infrastructure project built on a fresh site with no existing assets is termed a:",
        "Greenfield project", [("Brownfield project", "brownfield refers to expanding or upgrading existing assets"),
        ("Bluefield project", "not a standard project-finance category"),
        ("Turnkey project", "turnkey describes the contract form, not site status")],
        "Greenfield projects start from scratch and carry higher construction risk. Long-term DFI finance is especially relevant for such projects.",
        basis="concept", lv="L2")

    # ================= National Housing Bank =================
    k.mt("bank-national-housing-bank")
    k.f("In which year was the National Housing Bank established?",
        "1988", ["1982", "1990", "1994"],
        "NHB was set up on 9 July 1988 under the National Housing Bank Act, 1987. 1982 is NABARD's year and 1990 is SIDBI's.",
        basis="National Housing Bank Act, 1987")
    k.f("Under which Act was the National Housing Bank established?",
        "National Housing Bank Act, 1987", ["Housing Finance Companies Act, 1990",
        "Real Estate (Regulation and Development) Act, 2016", "Banking Regulation Act, 1949"],
        "NHB is a statutory body created by the National Housing Bank Act, 1987. RERA regulates real estate projects, not housing finance institutions.",
        basis="National Housing Bank Act, 1987")
    k.f("Where is the head office of the National Housing Bank?",
        "New Delhi", ["Mumbai", "Lucknow", "Chennai"],
        "NHB is headquartered in New Delhi. Mumbai hosts NABARD and EXIM Bank, and Lucknow hosts SIDBI.",
        basis="concept", trap="Unlike NABARD and EXIM Bank, NHB is not in Mumbai.")
    k.f("RESIDEX, an index of residential property prices in Indian cities, is published by:",
        "National Housing Bank", ["Reserve Bank of India", "National Statistical Office", "SIDBI"],
        "RESIDEX is NHB's residential housing price index. It tracks movements in residential prices across cities.",
        basis="concept")
    k.f("The National Housing Bank is the apex institution for:",
        "Housing finance", ["Export finance", "Small industry finance", "Rural infrastructure"],
        "NHB promotes housing finance institutions and provides them refinance. Export finance is EXIM Bank's area and small industry finance is SIDBI's.",
        basis="National Housing Bank Act, 1987")
    k.f("NHB mainly supports housing loans by providing which facility to banks and housing finance companies?",
        "Refinance", ["Deposit insurance", "Credit rating", "Currency chests"],
        "NHB refinances eligible housing loans made by banks and HFCs. Deposit insurance is DICGC's role and currency chests are run by banks for the RBI.",
        basis="concept", lv="L2")
    k.o("Consider the following statements:\n"
        "1. In 2019 the regulation of housing finance companies was moved from NHB to the RBI.\n"
        "2. NHB continues to supervise housing finance companies.\n"
        "3. NHB issues banking licences to housing finance companies.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "The Finance (No. 2) Act, 2019 shifted regulation of HFCs to the RBI while NHB retained supervision. HFCs are NBFCs and receive registration, not banking licences.",
        basis="National Housing Bank Act, 1987", lv="L3", doubt=(2, "Supervisory role of NHB over HFCs after 2019 should be confirmed as unchanged."))
    k.o("Who holds the entire share capital of the National Housing Bank?",
        "Government of India", [("Reserve Bank of India", "the RBI's holding was transferred to the Government in 2019"),
        ("State Bank of India", "SBI has never owned NHB"),
        ("Housing and Urban Development Corporation", "HUDCO is a separate Government enterprise")],
        "NHB was originally wholly owned by the RBI. Its shareholding was transferred to the Government of India in 2019.",
        basis="National Housing Bank Act, 1987", lv="L3", doubt=(2, "Transfer of RBI's stake completed in 2019; confirm."))
    k.o("Under the NHB Act, 1987, a housing finance company that wishes to take public deposits must first obtain:",
        "A certificate of registration", [("A universal banking licence", "HFCs are not banks"),
        ("A SEBI registration certificate", "SEBI does not register HFCs"),
        ("A DICGC deposit insurance cover", "DICGC insures bank deposits, not HFC deposits")],
        "The NHB Act requires a housing finance institution to hold a certificate of registration. Since 2019 such registration is granted by the RBI.",
        basis="National Housing Bank Act, 1987", lv="L4", doubt=(2, "Registration requirement is s. 29A of the NHB Act; section not cited."))
    k.o("Consider the following statements about RESIDEX:\n"
        "1. It is compiled by the National Housing Bank.\n"
        "2. It tracks residential property prices across Indian cities.\n"
        "3. It is a stock market index of real estate companies.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "RESIDEX is NHB's index of residential prices across cities. It is not a stock market index of listed realty firms.",
        basis="concept", lv="L2")
    k.o("Which statement correctly distinguishes NHB from HUDCO?",
        "NHB is a statutory apex body; HUDCO is a company", [
        ("HUDCO regulates the housing loans made by NHB", "HUDCO has no regulatory role over NHB"),
        ("NHB lends only for urban infrastructure works", "NHB's focus is housing finance"),
        ("Both were created by the same 1987 statute", "HUDCO is a company formed in 1970")],
        "NHB is a statutory apex institution for housing finance, created by the 1987 Act. HUDCO is a Government company that finances housing and urban infrastructure.",
        basis="concept", lv="L3")
    k.o("A small housing finance company wants long-term funds to expand its affordable housing loans. The most suitable NHB support is:",
        "Refinance against its housing loans", [("Issuing it a full banking licence", "NHB cannot license banks"),
        ("Insuring all of its public depositors", "NHB does not insure deposits"),
        ("Buying its equity as a lead promoter", "NHB is not a promoter of private HFCs")],
        "NHB provides refinance to eligible HFCs and banks for housing loans already made. This lets them recycle funds into fresh lending.",
        basis="concept", lv="L2")

    # ================= SIDBI =================
    k.mt("bank-sidbi")
    k.f("What does SIDBI stand for?",
        "Small Industries Development Bank of India", ["Small Investment Development Bank of India",
        "State Industrial Development Bank of India", "Small Industries Deposit Bank of India"],
        "SIDBI is the Small Industries Development Bank of India. It is the principal financial institution for the MSME sector.",
        basis="Small Industries Development Bank of India Act, 1989")
    k.f("In which year did SIDBI begin operations?",
        "1990", ["1982", "1988", "2000"],
        "SIDBI was established on 2 April 1990 under the SIDBI Act, 1989. In 2000 it was delinked from IDBI.",
        basis="Small Industries Development Bank of India Act, 1989")
    k.f("Where is SIDBI's head office?",
        "Lucknow", ["Mumbai", "New Delhi", "Pune"],
        "SIDBI is headquartered in Lucknow. NABARD and EXIM Bank are in Mumbai.",
        basis="concept")
    k.f("SIDBI primarily serves which sector?",
        "Micro, small and medium enterprises", ["Agriculture and allied activities",
        "Housing finance companies", "Export-oriented large firms"],
        "SIDBI promotes, finances and develops MSMEs. Agriculture is NABARD's domain and housing finance is NHB's.",
        basis="Small Industries Development Bank of India Act, 1989")
    k.f("MUDRA (Micro Units Development and Refinance Agency) is a wholly owned subsidiary of:",
        "SIDBI", ["NABARD", "RBI", "SBI"],
        "MUDRA was set up in 2015 as a wholly owned subsidiary of SIDBI. It refinances lenders for loans to micro units.",
        basis="concept", lv="L2")
    k.f("The Credit Guarantee Fund Trust for Micro and Small Enterprises (CGTMSE) was set up jointly by the Government of India and:",
        "SIDBI", ["NABARD", "DICGC", "EXIM Bank"],
        "CGTMSE was established in 2000 by the Government of India and SIDBI. It guarantees collateral-free loans to micro and small enterprises.",
        basis="concept", lv="L2")
    k.o("Consider the following statements about SIDBI:\n"
        "1. It was originally set up as a wholly owned subsidiary of IDBI.\n"
        "2. It was delinked from IDBI in 2000.\n"
        "3. Its head office is in Mumbai.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "SIDBI began as a wholly owned subsidiary of IDBI and was delinked by an amendment in 2000. Its head office is in Lucknow.",
        basis="Small Industries Development Bank of India Act, 1989", doubt=(1, "Delinking year 2000 via SIDBI (Amendment) Act; confirm."))
    k.o("Besides financing small industry, the SIDBI Act gives SIDBI which additional role?",
        "Coordinating institutions in small industry", [
        ("Regulating all NBFCs that lend to MSMEs", "NBFC regulation lies with the RBI"),
        ("Registering MSMEs under the Udyam portal", "Udyam registration is handled by the MSME Ministry"),
        ("Supervising all Regional Rural Banks", "RRB supervision is NABARD's role")],
        "The SIDBI Act makes it the principal institution for promotion, financing and development of small industry and for coordinating institutions engaged in similar activities. Regulatory and registration functions sit elsewhere.",
        basis="Small Industries Development Bank of India Act, 1989", lv="L3")
    k.o("The Fund of Funds for Startups, which invests in SEBI-registered alternative investment funds rather than directly in startups, is managed by:",
        "SIDBI", [("NABARD", "NABARD's venture arm focuses on agriculture and rural ventures"),
        ("EXIM Bank", "EXIM finances foreign trade"),
        ("NaBFID", "NaBFID finances infrastructure")],
        "SIDBI manages the Fund of Funds for Startups. The fund invests in AIFs, which in turn invest in startups.",
        basis="concept", lv="L3", doubt=(1, "Manager of FFS assumed unchanged since inception."))
    k.o("Receivables Exchange of India Ltd (RXIL), a TReDS platform, was promoted by SIDBI together with:",
        "National Stock Exchange", [("Bombay Stock Exchange", "BSE is not RXIL's co-promoter"),
        ("National Payments Corporation of India", "NPCI runs retail payment systems"),
        ("Clearing Corporation of India", "CCIL clears money market and G-Sec trades")],
        "RXIL was promoted by SIDBI and NSE as a platform for discounting MSME invoices. TReDS speeds up payment of MSME receivables.",
        basis="concept", lv="L4", doubt=(1, "Promoter pair recalled; other institutions also hold stakes."))
    k.o("A micro enterprise has a viable project but no collateral, and a bank is hesitant to lend. Which arrangement most directly addresses the bank's concern?",
        "A guarantee cover from CGTMSE", [("A refinance line from NHB", "NHB refinances housing loans"),
        ("Deposit insurance from DICGC", "DICGC protects depositors, not lenders"),
        ("A Line of Credit from EXIM Bank", "EXIM LOCs go to foreign governments")],
        "CGTMSE guarantees a share of the bank's loss on collateral-free loans to micro and small enterprises. This reduces the lender's credit risk.",
        basis="concept", lv="L3")
    k.o("Consider the following statements:\n"
        "1. SIDBI provides refinance to banks and other lenders for MSME loans.\n"
        "2. SIDBI also lends directly to MSMEs.\n"
        "3. SIDBI is the regulator of microfinance institutions.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "SIDBI works both through refinance to lenders and through direct credit to enterprises. Microfinance institutions are regulated by the RBI.",
        basis="concept", lv="L3")

    # ================= Impact on the Indian financial system =================
    k.mt("bank-impact-on-the-indian-financial-system")
    k.f("The 2013 episode in which emerging-market currencies fell sharply after the US Federal Reserve signalled a slowdown of its bond purchases is known as the:",
        "Taper tantrum", ["Nixon shock", "Tequila crisis", "Black Wednesday"],
        "The taper tantrum followed the Federal Reserve's hint that it would taper quantitative easing. The rupee depreciated sharply as foreign portfolio money left India.",
        basis="concept")
    k.f("The spread of financial distress from one country or market to others is called:",
        "Contagion", ["Arbitrage", "Hedging", "Sterilisation"],
        "Contagion is the transmission of a shock across markets or economies. Sterilisation is a central bank operation to neutralise liquidity effects of forex intervention.",
        basis="concept")
    k.f("According to the 'impossible trinity', a country cannot simultaneously have a fixed exchange rate, free capital movement and:",
        "Independent monetary policy", ["A balanced fiscal budget", "A merchandise trade surplus", "Full employment of labour"],
        "The trilemma says a country can achieve only two of the three at once. India manages the trade-off with a managed float and partial capital account controls.",
        basis="concept", lv="L2")
    k.f("A sudden, sharp halt in foreign capital inflows into an economy is termed a:",
        "Sudden stop", ["Capital flight tax", "Crawling peg", "Credit freeze"],
        "A sudden stop is an abrupt reversal or halt of capital inflows. It can force sharp currency depreciation and economic adjustment.",
        basis="concept", lv="L2")
    k.f("During the 1991 balance of payments crisis, India raised foreign exchange by pledging which asset?",
        "Gold", ["Government bonds", "Oil reserves", "Rupee notes"],
        "India pledged gold with the Bank of England and the Bank of Japan to raise funds in 1991. The crisis led to wide-ranging economic reforms.",
        basis="concept", doubt=(1, "Pledgee banks stated from standard accounts of 1991."))
    k.f("India's First International Financial Services Centre is located in:",
        "GIFT City, Gandhinagar", ["BKC, Mumbai", "Cyber City, Gurugram", "HITEC City, Hyderabad"],
        "GIFT City in Gandhinagar, Gujarat, hosts India's first IFSC. It allows financial services to be offered in foreign currency to non-residents and residents.",
        basis="concept")
    k.o("Consider the following statements on the 2008 global financial crisis and India:\n"
        "1. Indian banks had limited direct exposure to US subprime assets.\n"
        "2. The RBI responded by reducing the cash reserve ratio and policy rates.\n"
        "3. India's real GDP contracted in 2008-09.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "Indian banks had little direct subprime exposure, and the RBI eased liquidity by cutting CRR and policy rates. Growth slowed in 2008-09 but did not turn negative.",
        basis="concept", lv="L3")
    k.o("If the US Federal Reserve raises interest rates sharply, which effect on India is most likely?",
        "Portfolio outflows and rupee depreciation pressure", [
        ("Higher foreign inflows into Indian bonds", "higher US yields pull money away from India"),
        ("Appreciation of the rupee against the dollar", "outflows weaken the rupee"),
        ("An automatic cut in India's policy rate", "the MPC sets rates independently")],
        "Higher US rates raise returns on dollar assets, so foreign portfolio investors pull money from emerging markets. This puts downward pressure on the rupee and may prompt RBI forex intervention.",
        basis="concept", lv="L3")
    k.o("After LIBOR was discontinued, India's MIFOR benchmark, which depended on USD LIBOR, was replaced by:",
        "Modified MIFOR based on SOFR", [("A rate based on SONIA", "SONIA is the sterling benchmark"),
        ("The RBI's repo rate", "the repo rate is a policy rate, not a swap benchmark"),
        ("The Mumbai Interbank Bid Rate", "MIBID is a deposit bid rate, not a MIFOR replacement")],
        "MIFOR was built on USD LIBOR, so FBIL introduced a modified MIFOR that uses SOFR. This let Indian derivative contracts move off LIBOR.",
        basis="concept", lv="L4", doubt=(2, "MMIFOR/SOFR transition detail recalled; confirm FBIL methodology."))
    k.o("Consider the following statements:\n"
        "1. Entities set up in an IFSC are treated as persons resident outside India for foreign exchange purposes.\n"
        "2. The IFSC Authority is a unified regulator created under a 2019 Act.\n"
        "3. Transactions in an IFSC must be carried out only in Indian rupees.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "IFSC units are treated as non-residents under FEMA and are regulated by the IFSCA, set up under the IFSCA Act, 2019. IFSC business is conducted in foreign currency, not rupees.",
        basis="International Financial Services Centres Authority Act, 2019", lv="L4",
        doubt=(2, "Non-resident treatment rests on FEMA notifications; confirm wording."))
    k.o("Which feature is most often credited with India's relative insulation during the 1997 Asian financial crisis?",
        "Calibrated controls on the capital account", [
        ("A fully convertible capital account", "full convertibility would have increased exposure"),
        ("A currency board pegged to the dollar", "India did not have a currency board"),
        ("Heavy short-term foreign debt", "short-term debt increases vulnerability")],
        "India's gradual, controlled opening of the capital account and low short-term external debt limited contagion in 1997. The crisis hit economies with large short-term dollar debt hardest.",
        basis="concept", lv="L3")
    k.o("The RBI's framework for Domestic Systemically Important Banks (D-SIBs) draws mainly on post-2008 work by:",
        "BCBS and the FSB", [
        ("The IMF's Article IV process", "Article IV is country surveillance"),
        ("The World Trade Organization", "the WTO deals with trade rules"),
        ("The Financial Action Task Force", "FATF deals with money laundering")],
        "After the 2008 crisis the BCBS and FSB set out frameworks for systemically important banks to address too-big-to-fail. The RBI adapted these to identify D-SIBs that hold extra capital.",
        basis="concept", lv="L3")

    # ================= Developments in the global financial system =================
    k.mt("bank-recent-developments-in-the-global-financial-system")
    k.f("The Basel Committee on Banking Supervision is hosted by the:",
        "Bank for International Settlements", ["International Monetary Fund", "International Finance Corporation", "Financial Action Task Force"],
        "The BCBS has its secretariat at the BIS in Basel, Switzerland. The BIS is often called the bank for central banks.",
        basis="concept")
    k.f("Which of the following is NOT one of the three pillars of Basel II?",
        "Deposit insurance", ["Minimum capital requirements", "Supervisory review process", "Market discipline"],
        "Basel II rests on minimum capital, supervisory review and market discipline. Deposit insurance is a separate safety-net element.",
        basis="concept")
    k.f("Special Drawing Rights (SDRs) are an international reserve asset created by:",
        "International Monetary Fund", ["World Bank", "Bank for International Settlements", "Asian Development Bank"],
        "The IMF created the SDR in 1969 to supplement members' official reserves. Its value is based on a basket of major currencies.",
        basis="concept")
    k.f("Which reference rate replaced USD LIBOR in US dollar markets?",
        "SOFR", ["SONIA", "EURIBOR", "MIBOR"],
        "The Secured Overnight Financing Rate replaced USD LIBOR. SONIA is the sterling benchmark.",
        basis="concept")
    k.f("The Financial Action Task Force mainly sets standards to combat:",
        "Money laundering and terror financing", ["Tax evasion by wealthy individuals",
        "Capital shortfalls in large banks", "Exchange rate manipulation by states"],
        "FATF, set up in 1989, issues recommendations on anti-money laundering and countering the financing of terrorism. Bank capital standards come from the BCBS.",
        basis="concept")
    k.f("The 1944 Bretton Woods conference led to the creation of the IMF and the:",
        "IBRD", ["WTO", "BIS", "ADB"],
        "The International Bank for Reconstruction and Development, the core of the World Bank, was created with the IMF at Bretton Woods. The WTO came only in 1995.",
        basis="concept", lv="L2")
    k.o("Under Basel III, the capital conservation buffer is set at:",
        "2.5% of RWAs in common equity", [("1% of RWAs in Tier 2 capital", "the buffer must be met with CET1"),
        ("5% of total exposures in Tier 1", "this mixes it with the leverage ratio"),
        ("8% of RWAs in total capital", "8% is the overall minimum capital ratio")],
        "Basel III requires a 2.5 per cent capital conservation buffer of common equity Tier 1 above the minimum. Banks that dip into it face limits on dividends and bonuses.",
        basis="concept", lv="L3")
    k.o("Consider the following statements:\n"
        "1. The Liquidity Coverage Ratio requires enough high-quality liquid assets to cover net outflows over a 30-day stress period.\n"
        "2. The Net Stable Funding Ratio looks at a one-year horizon.\n"
        "3. Both ratios are risk-weighted capital ratios.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "LCR addresses short-term liquidity over 30 days and NSFR addresses funding stability over one year. They are liquidity standards, not capital ratios.",
        basis="concept", lv="L3")
    k.o("Which currency is NOT part of the SDR valuation basket?",
        "Swiss franc", [("Chinese renminbi", "the renminbi was added in 2016"),
        ("Japanese yen", "the yen is in the basket"),
        ("Pound sterling", "sterling is in the basket")],
        "The SDR basket consists of the US dollar, euro, renminbi, yen and pound sterling. The Swiss franc is not included.",
        basis="concept", lv="L3", doubt=(1, "Basket composition is reviewed every five years; settled since 2016."))
    k.o("Consider the following statements about the Financial Stability Board:\n"
        "1. It was established in 2009 after the G20 London summit.\n"
        "2. It succeeded the Financial Stability Forum.\n"
        "3. It lends to member countries facing balance of payments problems.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "The FSB replaced the Financial Stability Forum in 2009 to coordinate financial regulation internationally. Balance of payments lending is the IMF's function.",
        basis="concept", lv="L3")
    k.o("Consider the following statements on the 2008 global financial crisis:\n"
        "1. Defaults on US subprime mortgages were a key trigger.\n"
        "2. Securitised products such as CDOs spread the losses across institutions.\n"
        "3. Lehman Brothers was rescued by a government takeover.\n"
        "Which of the statements given above is/are correct?",
        *s3("1 and 2 only"),
        "Subprime mortgage defaults spread through securitised products held across the financial system. Lehman Brothers filed for bankruptcy in September 2008 rather than being rescued.",
        basis="concept", lv="L3")
    k.o("The Basel III leverage ratio is best described as:",
        "A backstop that ignores risk weights", [
        ("A liquidity measure over a 30-day stress", "that describes the LCR"),
        ("A ratio of total loans to total deposits", "that is the credit-deposit ratio"),
        ("A risk-weighted capital requirement", "it deliberately ignores risk weights")],
        "The leverage ratio compares Tier 1 capital with total exposure without risk weights, with a Basel minimum of 3 per cent. It limits build-up of leverage that risk weights may understate.",
        basis="concept", lv="L4")
