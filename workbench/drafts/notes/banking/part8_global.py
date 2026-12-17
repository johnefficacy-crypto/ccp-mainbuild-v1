"""Banking notes, part 8: Global Financial System Developments (2 notes)."""
from notes_lib import *

SOON = '2027-06-15'
YEAR = '2027-12-15'
VERIFY, OVERLAP, _notes = [], [], []


def N(code, title, mid, one, refs, rem, secs, verify=(), overlap=()):
    assert len(code) <= 60, code
    _notes.append(note(code, title, mid, one, refs, rem, secs))
    VERIFY.extend((code, f, w) for f, w in verify)
    OVERLAP.extend((code, n, a) for n, a in overlap)


def HA(*angles):
    assert len(angles) == 5
    return S("how-asked", "How it is asked", MCQ(*angles))


# 1 ── Impact on India ─────────────────────────────────────────────────────
N("bnk-gfs-global-impact-on-indian-finance", "How global financial developments reach India",
  "9525570d-d1e1-4cb9-970c-d4fceb98513b",
  "Global shocks reach India through capital flows, the rupee, interest rates, oil prices and confidence; India's buffers are forex reserves, a flexible rupee, RBI liquidity tools and well-capitalised banks.",
  ["RBI Financial Stability Report (June and December issues)", "RBI Annual Report and Weekly Statistical Supplement (foreign exchange reserves)",
   "RBI Report on Currency and Finance 2008-09 and Annual Report 2013-14 (global crisis and taper tantrum responses)",
   "RBI circular on the Fully Accessible Route for non-resident investment in government securities, 30 March 2020"],
  [("channels", "Name four channels through which global shocks reach India.", "Capital flows, the exchange rate, global interest rates and commodity prices (also trade and confidence).", "channels"),
   ("gfc", "How far did RBI cut the repo rate after the 2008 crisis?", "From 9% in October 2008 to 4.75% by April 2009; CRR came down from 9% to 5%.", "episodes"),
   ("taper", "What was the 'taper tantrum'?", "The market sell-off after the US Federal Reserve hinted in May 2013 at slowing bond purchases; the rupee fell sharply that summer.", "episodes"),
   ("fcnr", "Which RBI step in 2013 drew in foreign currency deposits?", "A concessional swap window for banks' fresh FCNR(B) deposits, which raised about US$ 34 billion.", "episodes"),
   ("far", "What is the Fully Accessible Route?", "A route, from 30 March 2020, letting non-residents invest without limit in specified government securities.", "integration"),
   ("jpm", "When did Indian G-secs enter JP Morgan's GBI-EM index?", "From 28 June 2024, phased in over ten months to a 10% weight.", "integration"),
   ("dsib", "Which Indian banks are domestic systemically important banks?", "SBI, HDFC Bank and ICICI Bank.", "buffers")],
  [S("channels", "How shocks travel",
     T(["Channel", "How it hits India"], [
        ["**Capital flows**", "Foreign portfolio investors sell Indian shares and bonds when global risk rises"],
        ["**Exchange rate**", "Outflows weaken the rupee, raising import costs and inflation"],
        ["**Global interest rates**", "Higher US rates pull money out of emerging markets and raise Indian borrowing costs abroad"],
        ["**Commodity prices**", "India imports most of its crude oil; price spikes widen the current account deficit"],
        ["**Trade**", "Slower world demand or higher tariffs hurt exports"],
        ["**Confidence and funding**", "Banks and companies find foreign loans costlier or unavailable"]])),
   S("episodes", "Three episodes",
     T(["Episode", "What happened", "India's response"], [
        ["**Global Financial Crisis** (2008)", "Lehman Brothers failed on 15 September 2008; credit froze worldwide", "Repo cut from **9% to 4.75%**, CRR from **9% to 5%**; special liquidity for NBFCs and mutual funds; fiscal stimulus"],
        ["**Taper tantrum** (2013)", "US Fed signalled slower bond buying in **May 2013**; money left emerging markets", "Concessional swap for **FCNR(B)** deposits drew about **US$ 34 billion**; curbs on gold imports"],
        ["**COVID-19** (2020)", "Global sell-off; dollar shortage", "Rate cuts, targeted long-term repos, moratorium on loan repayments, dollar swaps"]]),
     P("The 2022 Russia–Ukraine war and US rate rises of 2022–23 tested the same channels: oil prices, a weaker rupee and outflows. RBI drew on reserves and raised the repo rate.")),
   S("buffers", "Buffers",
     B(("Forex reserves", "RBI holds foreign currency assets, gold, SDRs and the IMF reserve tranche to calm the rupee."),
       ("Flexible rupee", "A market-determined rate absorbs part of a shock; RBI intervenes only to curb volatility."),
       ("Bank regulation", "Basel III capital and liquidity rules; three **D-SIBs** (**SBI, HDFC Bank, ICICI Bank**) hold extra capital."),
       ("Monitoring", "RBI's half-yearly **Financial Stability Report** runs stress tests on banks for global and domestic shocks.")),
     FIG(fig("fx-peak", "India's foreign exchange reserves, record high", "US$ 704.89 billion in the week ended 27 September 2024", as_of="2024-09-27", stale_by=SOON, inst="Reserve Bank of India"))),
   S("integration", "Deeper integration since 2020",
     B(("Fully Accessible Route", "From **30 March 2020**, non-residents may invest without limit in specified government securities."),
       ("Index inclusion", "Indian G-secs entered **JP Morgan's GBI-EM** index from **28 June 2024** (10% weight over ten months), followed by Bloomberg and FTSE Russell emerging market bond indices."),
       ("Rupee trade", "Since **July 2022** banks may settle trade in rupees through **Special Rupee Vostro Accounts**."),
       ("Benchmarks", "When **LIBOR** ended in **2023**, Indian contracts moved to alternative rates; FBIL publishes the Modified MIFOR.")),
     P("More foreign money in Indian bonds lowers borrowing costs but makes them more sensitive to global sentiment.")),
   S("apply", "Applying it",
     WE("The US Fed raises rates sharply and crude oil jumps by 20%. Trace the likely effects on India.",
        ["Foreign investors sell Indian bonds and shares: **capital outflow**.",
         "Outflows and a costlier oil import bill weaken the **rupee**.",
         "A weaker rupee and dearer oil push up **inflation**.",
         "RBI may sell dollars from reserves and tighten policy; the current account deficit widens."],
        "Outflows, weaker rupee, higher inflation; RBI uses reserves and rates."),
     CP("Current account deficit", "Imports of goods and services exceed exports plus net income and transfers.",
        "Capital outflow", "Foreign or domestic investors move money out of Indian assets.",
        "One is trade-side, the other investment-side.",
        "Oil bills hit the current account; FPI selling is capital account.",
        "Saying FPI selling widens the current account deficit.")),
   HA("Lehman Brothers collapse: 15 September 2008; RBI cut repo to 4.75%.",
      "Taper tantrum year: 2013 (distractors: 2008, 2016).",
      "Indian G-secs in JP Morgan GBI-EM from June 2024 (distractors: 2020, 2022).",
      "Which is not part of forex reserves: FPI holdings of Indian shares.",
      "D-SIBs in India: SBI, HDFC Bank, ICICI Bank.")],
  verify=[("Latest forex reserves level (record US$ 704.89 billion, September 2024; later weeks may exceed it)", "RBI Weekly Statistical Supplement (latest)"),
          ("Index inclusions: Bloomberg EM local currency index (January 2025) and FTSE Russell EMGBI (September 2025) dates and weights", "Index providers' announcements; RBI Annual Report"),
          ("FCNR(B) swap window inflow of about US$ 34 billion (2013)", "RBI Annual Report 2013-14")],
  overlap=[("economics: External sector notes (eco-ext-*) and IMF note (eco-ifi-imf-quota-sdr-facilities); financial-awareness: Current events — international (fa-current-events-international)",
            "Those notes explain balance of payments and institutions; this one traces global shocks to Indian banking and markets.")])

# 2 ── Recent developments ─────────────────────────────────────────────────
N("bnk-gfs-recent-global-financial-developments", "Recent developments in the global financial system",
  "d8d86a60-b013-4575-a0ed-14c0dee15923",
  "Recent global developments include the 2023 bank failures (SVB, Credit Suisse), Basel III finalisation, new stablecoin laws in the EU and US, cross-border payment links and climate risk rules.",
  ["Financial Stability Board, list of global systemically important banks (annual, November)", "Basel Committee on Banking Supervision, Basel III: Finalising post-crisis reforms (December 2017)",
   "EU Markets in Crypto-Assets Regulation (MiCA), 2023; US GENIUS Act, 2025", "Bank for International Settlements, Annual Economic Report; RBI Financial Stability Report"],
  [("svb", "When did Silicon Valley Bank fail?", "10 March 2023; Signature Bank followed on 12 March.", "banks"),
   ("cs", "What happened to Credit Suisse?", "UBS agreed to take it over on 19 March 2023, in a deal arranged by Swiss authorities.", "banks"),
   ("basel", "When did the Basel Committee finalise Basel III reforms?", "December 2017; often called 'Basel III endgame' or 'Basel IV'.", "rules"),
   ("mica", "Which law regulates crypto-assets across the EU?", "MiCA, the Markets in Crypto-Assets Regulation, fully applicable from 30 December 2024.", "digital"),
   ("genius", "Which US law set rules for payment stablecoins?", "The GENIUS Act, signed on 18 July 2025.", "digital"),
   ("nexus", "Which multilateral fast-payments project did RBI join in 2024?", "Project Nexus, with Malaysia, the Philippines, Singapore and Thailand, to link instant payment systems.", "digital"),
   ("ngfs", "When did RBI join the Network for Greening the Financial System?", "April 2021.", "rules")],
  [S("context", "Why these matter for a bank exam",
     P("Global events shape RBI policy and appear in banking-awareness questions as 'which bank failed', 'which law', 'which project India joined'. This note gives the standing background first: the bodies that set global rules (the **Basel Committee**, the **Financial Stability Board**, the **BIS**) and then the developments of 2023 to 2025. The companion note in this subject traces how such shocks reach India.")),
   S("bodies", "Who sets global rules",
     T(["Body", "Role"], [
        ["**BIS** (1930, Basel)", "Central banks' bank; hosts the Basel Committee and the Innovation Hub"],
        ["**Basel Committee** (1974)", "Bank capital and liquidity standards (Basel I 1988, II 2004, III 2010)"],
        ["**Financial Stability Board** (2009)", "Successor to the Financial Stability Forum; names **global systemically important banks** each November"],
        ["**IMF** and **World Bank**", "Surveillance, crisis lending and development finance"],
        ["**FATF** (1989)", "Anti-money-laundering standards; India a member since 2010"]])),
   S("banks", "Bank failures of 2023",
     T(["Date", "Event"], [
        ["10 March 2023", "**Silicon Valley Bank** (US) fails after deposit flight and bond losses"],
        ["12 March 2023", "**Signature Bank** (US) closed"],
        ["19 March 2023", "**UBS** agrees to take over **Credit Suisse**; Additional Tier 1 bonds written off"],
        ["1 May 2023", "**First Republic Bank** fails; sold to **JPMorgan Chase**"]]),
     P("Lessons drawn by regulators, including the RBI: uninsured deposits can run in hours through mobile banking; banks must account for interest-rate risk on bond holdings; and concentration in one depositor group is dangerous.")),
   S("rules", "Rules, standards and climate risk",
     B(("Basel III finalisation", "Standards of **December 2017** revise credit, market and operational risk calculations and set an **output floor**; jurisdictions are implementing them on different timetables."),
       ("LIBOR's end", "The last US dollar LIBOR settings ended on **30 June 2023**; markets moved to SOFR and other risk-free rates."),
       ("IMF quotas", "The 16th General Review approved a **50%** quota increase in **December 2023**, without changing shares."),
       ("Climate risk", "The **Network for Greening the Financial System** (2017) groups central banks and supervisors; **RBI joined in April 2021**. The **ISSB** issued its first sustainability disclosure standards in **June 2023**. India has issued sovereign green bonds since **January 2023**, and RBI has issued draft disclosure rules on climate-related financial risks for banks."))),
   S("digital", "Digital money and payments",
     B(("Stablecoins", "The EU's **MiCA** applies fully from **30 December 2024**; the US **GENIUS Act** (**18 July 2025**) requires payment stablecoins to be fully backed by safe, liquid assets."),
       ("CBDCs", "The Bahamas (Sand Dollar, 2020), Nigeria (eNaira, 2021) and Jamaica (JAM-DEX, 2022) launched retail CBDCs; China and India run large pilots."),
       ("Cross-border links", "The BIS-designed **Project Nexus** links national fast-payment systems; **RBI joined in June 2024** with Malaysia, the Philippines, Singapore and Thailand.")),
     FIG(fig("genius", "US federal law on payment stablecoins", "GENIUS Act signed 18 July 2025", as_of="2025-07-18", stale_by=SOON, inst="United States Congress"),
         fig("nexus-ind", "India's participation in Project Nexus", "RBI a founding member since June 2024, with Malaysia, Philippines, Singapore, Thailand", as_of="2024-06-30", stale_by=SOON, inst="Bank for International Settlements; Reserve Bank of India"))),
   S("apply", "Applying it",
     WE("A question asks which of these failed in March 2023: (a) Lehman Brothers, (b) Silicon Valley Bank, (c) Credit Suisse, (d) First Republic Bank.",
        ["Lehman Brothers failed in September 2008: wrong period.",
         "Silicon Valley Bank failed on 10 March 2023: correct.",
         "Credit Suisse was rescued by UBS on 19 March 2023: correct.",
         "First Republic failed on 1 May 2023: not March."],
        "(b) and (c)."),
     CP("Basel Committee", "Sets global standards for bank capital and liquidity; housed at the BIS.",
        "Financial Stability Board", "Co-ordinates financial regulation for the G20; names G-SIBs.",
        "Basel writes bank rules; FSB co-ordinates across sectors.",
        "A list of G-SIBs points to the FSB.",
        "Saying the IMF publishes the G-SIB list.")),
   HA("Bank that failed on 10 March 2023: Silicon Valley Bank (distractors: Lehman, Deutsche Bank).",
      "Credit Suisse was taken over by UBS (distractors: JPMorgan, HSBC).",
      "EU crypto law: MiCA; US stablecoin law: GENIUS Act (2025).",
      "Payments project India joined in 2024: Project Nexus (distractors: mBridge, Dunbar).",
      "G-SIB list published by: Financial Stability Board.")],
  verify=[("Developments after June 2026 not covered (Basel III implementation timetables, stablecoin rules, any new bank failures)", "BIS, FSB and RBI Financial Stability Report, December 2026"),
          ("RBI's Project Nexus membership and Nexus Global Payments launch status", "BIS press release of 30 June 2024; RBI press releases"),
          ("RBI draft disclosure framework on climate-related financial risks — status (draft of February 2024)", "RBI draft directions and any final version")],
  overlap=[("financial-awareness: Current events — international (fa-current-events-international); finance: CBDC, stablecoins and crypto policy (fin-pay-cbdc-stablecoins-crypto-policy); finance: Basel norms (fin-risk-basel-norms-capital-adequacy)",
            "Those notes hold office-holders, India's crypto stance and Basel ratios; this one covers global bodies, the 2023 bank failures and new global rules.")])


def build():
    return _notes
