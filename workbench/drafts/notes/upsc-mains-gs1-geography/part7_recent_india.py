"""MAINS-GS1-GEO part 7: remaining 'Recent developments' units of the India topic (6 notes).
Standing background first; every dated development sits in a figures block (guide 9.4)."""
from part0_common import *

IMD = "India Meteorological Department"
NDMA = "National Disaster Management Authority"


def build():
    notes = []

    # ---- Recent developments: human development & regional disparity ------------
    notes.append(N("gs1-ig-recent-human-development-and-regional-disparity", "Recent developments: human development and regional disparity", "e639b66e",
     "India's human development and multidimensional poverty numbers have improved steadily, but the gap between a southern-western group of States and the central-eastern belt persists and shapes fiscal debates.",
     ["United Nations Development Programme, Human Development Report 2025", "NITI Aayog, National Multidimensional Poverty Index: A Progress Review 2023; SDG India Index 2023-24",
      "Ministry of Statistics and Programme Implementation, Household Consumption Expenditure Survey 2023-24", E12 + ", Chapter 3 (Human Development)"],
     """hdi | What are the three dimensions of the HDI? | A long and healthy life (life expectancy), knowledge (mean and expected years of schooling) and a decent standard of living (GNI per capita, PPP). | core
      mpi | What does the national MPI measure? | Deprivation in health, education and standard of living across twelve indicators, using NFHS data. | core
      fall | How far did multidimensional poverty fall between NFHS-4 and NFHS-5? | From 24.85 per cent (2015-16) to 14.96 per cent (2019-21); about 13.5 crore people moved out. | dimensions
      states | Which States are at the two ends of the national MPI? | Bihar has the highest headcount ratio; Kerala the lowest. | dimensions
      sdg | Which States lead and trail the SDG India Index 2023-24? | Kerala and Uttarakhand lead with 79; Bihar is lowest with 57; India's composite score is 71. | dimensions
      adp | What is the Aspirational Districts Programme? | Launched in 2018 for 112 districts: convergence, collaboration and competition on 49 indicators; extended to 500 blocks in 2023. | way-forward
      sen | Who framed development as expansion of capabilities? | Amartya Sen; Mahbub ul Haq built the HDI on it for the first Human Development Report in 1990. | core""",
     """Concept: Human development is the enlargement of people's choices and capabilities (**Sen; Mahbub ul Haq, 1990**), not income growth alone.
      Measures: **HDI** (UNDP), inequality-adjusted HDI, Gender Inequality Index, **Multidimensional Poverty Index** (national version by NITI Aayog), SDG India Index.
      Four pillars (NCERT): Equity, sustainability, productivity, empowerment.
      Regional pattern: Kerala, Tamil Nadu, Himachal Pradesh, Goa and the small north-eastern and hill States rank high; Bihar, Uttar Pradesh, Jharkhand, Madhya Pradesh and Odisha lag on several indicators.
      Roots of disparity: Colonial land systems, social-sector spending, female literacy, urbanisation, governance and geography.""",
     """Health | Life expectancy and infant survival vary widely | Kerala's infant mortality is in single digits; Madhya Pradesh and Uttar Pradesh are highest (SRS)
      Education | Female literacy and schooling years | Kerala 94 per cent literate against Bihar 61.8 per cent (Census 2011)
      Income | Per-capita State income differs several-fold | Goa, Sikkim, Delhi at the top; Bihar at the bottom
      Poverty | Multidimensional poverty concentrated in the centre and east | Bihar, Jharkhand, Uttar Pradesh, Madhya Pradesh, Meghalaya
      Rural-urban | Consumption gap narrowing | HCES 2023-24: rural ₹4,122, urban ₹6,996 a month""",
     """First Human Development Report | 1990 | HDI by Mahbub ul Haq with Amartya Sen
      Raghuram Rajan Committee | 2013 | Composite index of backwardness of States
      Fourteenth and Fifteenth Finance Commissions | 2015, 2020 | Income distance as the largest devolution criterion
      Aspirational Districts Programme | 2018 | 112 districts; delta ranking
      National MPI baseline and progress review | 2021, 2023 | District-level deprivation
      Aspirational Blocks Programme | 2023 | 500 blocks
      SDG India Index | 2023-24 | State ranking on 16 goals
      NITI Aayog discussion paper | 2024 | 24.82 crore people out of multidimensional poverty in nine years""",
     """Persistent gap: The lagging States improve fastest in MPI terms but remain far below the leaders in health and schooling outcomes.
      Quality: Enrolment and institutional births have risen; learning levels and nutrition lag.
      Fiscal tension: Richer States say devolution by income distance penalises performance; poorer States cite need and constitutional equalisation.
      Jobs: Human-capital gains do not translate into income without local employment; out-migration follows.
      Measurement: MPI and HDI use different data and years; projections between surveys are debated by economists.""",
     """Done: Aspirational Districts and Blocks; National Health Mission; Samagra Shiksha; POSHAN Abhiyaan; Jal Jeevan Mission.
      Done: Finance Commission equalisation through income distance; special packages for the North-East and Himalayan States.
      Rajan Committee (2013): Allocate by a multi-dimensional index of need, with a reward for improvement.
      NITI Aayog: District-level MPI and SDG dashboards to target lagging indicators.
      National Education Policy 2020 and National Health Policy 2017: Raise public spending on education to 6 per cent and on health to 2.5 per cent of GDP.""",
     "\"Inter-State disparities in human development have proved more persistent than income poverty.\" Examine with recent evidence, and suggest a strategy. (15 marks)",
     """Intro: human development as capabilities; HDI and national MPI as measures.
      Progress: MPI fell from 24.85 to 14.96 per cent (2015-16 to 2019-21); rural-urban consumption gap narrowing.
      Persistence: Kerala against Bihar on literacy, infant mortality, SDG score; same States at the bottom for decades.
      Causes: history of land and social reform, public spending, female education, urbanisation, governance.
      Debate: devolution by need against reward for performance.
      Strategy: Aspirational Districts model, health and education spending, jobs in lagging regions.
      Conclusion: convergence needs both transfers and local capacity. For 10 marks: evidence in a three-row table, two causes, two measures.""",
     "Deprivation has fallen fastest in the poorest States, yet the regional ranking in health and education has hardly changed; closing it needs sustained social spending and local jobs.",
     """Examine: regional disparities in human development; wants State-wise indicators and causes.
      Discuss: decline in multidimensional poverty; wants NITI Aayog data, indicators, caveats.
      Critically examine: Finance Commission criteria and regional equity; wants both groups' arguments.
      Evaluate: Aspirational Districts Programme; wants design, results, limits.
      Compare: the Kerala path with that of a lagging State; wants history and policy, not stereotype.""",
     extra={"dimensions": [FIG(
         F("hdr2025", "India in the Human Development Report 2025", "Rank 130 of 193; HDI 0.685 (medium category), for 2023", "2025-05-06", "United Nations Development Programme"),
         F("hdr2026", "India in the Human Development Report 2026", "Rank 127 of 193; HDI 0.700, entering the 'high' category", "2026-12-01", "United Nations Development Programme"),
         F("mpi", "National MPI headcount ratio", "14.96 per cent in 2019-21 against 24.85 per cent in 2015-16", "2023-07-17", "NITI Aayog"),
         F("sdg", "SDG India Index 2023-24", "Composite score 71 (66 in 2020-21); Kerala and Uttarakhand 79; Bihar 57", "2024-07-12", "NITI Aayog"),
         F("hces", "Average monthly per-capita consumption expenditure, 2023-24", "₹4,122 rural and ₹6,996 urban", "2024-12-27", "Ministry of Statistics and Programme Implementation"))]},
     pre=("pre-eco-poverty-and-its-estimation", "Poverty estimation: committees, poverty lines and the MPI", "poverty lines, MPI indicators and index values",
          "Mains: regional pattern, causes of persistence, fiscal equity debate"),
     contested="Devolution formulas and 'performance against need' between States: both positions stated."))

    # ---- Recent developments: monsoon, climate & extreme-weather geography -------
    notes.append(N("gs1-ig-recent-monsoon-climate-and-extreme-weather", "Recent developments: monsoon, climate and extreme-weather geography", "f9271b6e",
     "Recent monsoons have been near or above normal in total but more uneven in space and time, with record heat, cloudbursts and landslides; forecasting capacity is being scaled up in response.",
     [IMD + ", End of Season Reports on the Southwest Monsoon (2023, 2024, 2025); Statement on Climate of India 2024", "Ministry of Earth Sciences, Assessment of Climate Change over the Indian Region (2020); Mission Mausam (2024)",
      NDMA + ", Guidelines for Preparation of Action Plan: Prevention and Management of Heat Wave (2019)", "IPCC Sixth Assessment Report, Working Group I (2021), Regional Fact Sheet: Asia"],
     """lpa | What is 'normal' monsoon rainfall? | 96 to 104 per cent of the long period average of 87 cm (1971 to 2020). | core
      y2023 | How did the 2023 monsoon end? | At 94 per cent of the average, below normal, in an El Niño year. | dimensions
      y2024 | How did the 2024 monsoon end? | At 108 per cent of the average, above normal. | dimensions
      onset25 | What was notable about the 2025 onset? | The monsoon reached Kerala on 24 May, the earliest since 2009, and covered the country well before 8 July. | dimensions
      mausam | What is Mission Mausam? | A ₹2,000 crore programme approved in September 2024 to expand radars, profilers, supercomputing and weather-management research. | way-forward
      bfs | What is the Bharat Forecast System? | A global model run by IMD at about 6 km resolution, launched in May 2025, for finer rainfall forecasts. | way-forward""",
     """Standing background: About **75 per cent** of India's rain comes in June to September; its total is modulated by ENSO and the Indian Ocean Dipole, its distribution by the monsoon trough, lows and orography.
      Observed trend (MoES, 2020): Warming of about **0.7°C** since 1901; fewer moderate rain days; more very heavy rain events; more frequent and longer heatwaves.
      Geography of extremes: Heat in the north-west, centre and east coast; cloudbursts in the Himalaya; floods in the Brahmaputra and Ganga plains and in cities; drought in the peninsular interior.
      Terms: Long period average, break and active spells, heatwave, cloudburst, urban flood, flash drought.
      Framework: IMD forecasts and warnings; NDMA guidelines; State and district disaster authorities.""",
     """Seasonal total | Two above-normal years after an El Niño deficit | 2023: 94; 2024: 108; 2025: 108 per cent of average
      Spatial skew | Excess in the west and centre, deficit in parts of the east and North-East | Rajasthan and Gujarat wetter; Bihar and Assam-Meghalaya drier in recent seasons
      Intensity | Short, extreme spells | Wayanad, 30 July 2024: landslides after very heavy rain
      Heat | Record warmth and long heatwaves | 2024 the warmest year in IMD's record; long spells in April to June 2024
      Himalayan cloudbursts | Monsoon surges meeting westerly troughs | Himachal Pradesh 2023; Uttarakhand and Jammu and Kashmir 2025""",
     """National Monsoon Mission | 2012 | Dynamical forecasting
      NDMA heat-wave guidelines | 2019 | Heat Action Plans
      MoES climate assessment | 2020 | Observed and projected change for India
      IPCC AR6 | 2021 | South Asian monsoon rain projected to increase, with more variability
      Revised long period average | 2022 | 87 cm on 1971 to 2020
      Mission Mausam | 2024 | 'Weather-ready, climate-smart' goal
      Bharat Forecast System | 2025 | 6 km global model
      Fifteenth Finance Commission | 2021 to 2026 | Mitigation funds; States may notify local disasters such as heatwave""",
     """Averages mislead: A 'normal' season can hide district droughts and floods; planning needs sub-seasonal and local information.
      Heat as a disaster: Heatwave is not on the national list of notified disasters; States use a limited share of their funds for it.
      Compound events: Heat with humidity; flood after drought; landslide with flood.
      Farm risk: Unseasonal rain and heat at grain-filling, as with wheat in 2022, cut yields.
      Warning to action: Forecasts are improving faster than the capacity of local bodies to act on them.""",
     """Done: Mission Mausam; Bharat Forecast System; more Doppler radars; impact-based and colour-coded warnings; mobile alerts through the Common Alerting Protocol.
      Done: Heat Action Plans in most heat-prone States; district agro-met advisories.
      NDMA (2019): Local temperature thresholds, cooling shelters, changed work hours, long-term cool-roof and greening measures.
      MoES assessment (2020): Build climate projections into water, agriculture and infrastructure planning.
      NDMA urban flood guidelines (2010): Stormwater master plans, protection of water bodies, urban flood cells.""",
     "\"The Indian monsoon is becoming less a question of how much and more of where and when.\" Discuss with reference to recent seasons. (15 marks)",
     """Intro: 75 per cent of rain in four months; average 87 cm; recent totals of 94, 108 and 108 per cent.
      Where: regional skew, wetter west, drier east and North-East; rain shadow persists.
      When: early or delayed onset (24 May 2025), long breaks, extreme spells (Wayanad 2024, Himalayan cloudbursts).
      Why: warmer air and seas, ENSO and dipole phases, changes in lows and troughs (MoES 2020; IPCC AR6).
      Effects: kharif sowing, reservoir filling, urban floods, landslides; heat before the rains.
      Response: Mission Mausam, 6 km forecasts, Heat Action Plans, urban drainage, contingency crop plans.
      Conclusion: manage distribution, not just the seasonal figure. For 10 marks: where, when, response.""",
     "Seasonal totals have stayed near normal, but rainfall is arriving in fewer, heavier spells and unevenly across regions, so forecasting and planning must work at district and weekly scale.",
     """Discuss: changing pattern of monsoon rainfall; wants data on totals, distribution, extremes.
      Examine: rising heatwaves and their management; wants IMD criteria, Heat Action Plans, the notified-disaster question.
      Explain: cloudbursts and landslides in a recent season; wants meteorology and terrain.
      Evaluate: India's weather forecasting upgrades; wants Mission Mausam and model resolution, with limits.
      Analyse: effect of extreme weather on agriculture or cities; wants specific events and adaptation.""",
     extra={"dimensions": [FIG(
         F("m2023", "South-west monsoon 2023", "94 per cent of the long period average (below normal)", "2023-09-30", IMD),
         F("m2024", "South-west monsoon 2024", "108 per cent of the long period average (above normal)", "2024-09-30", IMD),
         F("m2025", "South-west monsoon 2025", "Onset over Kerala on 24 May; season ended at 108 per cent of the long period average", "2025-09-30", IMD),
         F("warm2024", "Annual mean temperature of India, 2024", "Warmest year since 1901, about 0.65°C above the 1991 to 2020 average", "2025-01-15", IMD),
         F("wayanad", "Wayanad landslides, Kerala", "30 July 2024 at Mundakkai and Chooralmala; more than 250 deaths", "2024-07-30", NDMA + "; Government of Kerala"))]},
     pre=("pre-geo-climate-of-india", "Climate of India: monsoon mechanism, seasons and rainfall", "the mechanism, seasons and IMD terms",
          "Mains: recent seasons as evidence of changing distribution; response")))

    # ---- Recent developments: ocean & seabed mineral geography ---------------------
    notes.append(N("gs1-ig-recent-ocean-and-seabed-mineral-geography", "Recent developments: ocean and seabed mineral geography", "3cd771d3",
     "Seabed minerals lie in three settings: nodules on abyssal plains, sulphides on ridges and crusts on seamounts; India holds exploration contracts in the Indian Ocean while global mining rules remain unsettled.",
     ["United Nations Convention on the Law of the Sea (1982), Part XI; 1994 Implementation Agreement", "International Seabed Authority, exploration contracts and draft exploitation regulations",
      "Offshore Areas Mineral (Development and Regulation) Act, 2002, as amended in 2023", "Ministry of Earth Sciences, Deep Ocean Mission (2021)"],
     """three | Name the three types of deep-sea mineral deposit. | Polymetallic nodules (abyssal plains), polymetallic sulphides (hydrothermal vents on ridges) and cobalt-rich ferromanganese crusts (seamounts). | core
      area | What is 'the Area' under UNCLOS? | The seabed beyond national jurisdiction, the 'common heritage of mankind', administered by the International Seabed Authority at Kingston, Jamaica. | core
      nodules | Where does India hold a nodule exploration contract? | In the Central Indian Ocean Basin, over 75,000 sq km, as a 'pioneer investor' since 1987 and under contract since 2002. | dimensions
      sulphides | Where does India explore polymetallic sulphides? | On the Central and South-West Indian Ridges (contract of 2016) and on the Carlsberg Ridge (contract of 2025). | dimensions
      matsya | What is Matsya 6000? | The crewed submersible of the Samudrayaan project, designed to carry three people to 6,000 m. | dimensions
      bbnj | What is the BBNJ Agreement? | The 2023 treaty under UNCLOS on marine biodiversity beyond national jurisdiction: protected areas, impact assessment, benefit sharing. | value-adds""",
     """Geography of deposits: **Nodules** (manganese, nickel, cobalt, copper) on abyssal plains at 4,000 to 6,000 m; **sulphides** (copper, zinc, gold) at ridge vents; **crusts** (cobalt, rare earths) on seamount flanks.
      Legal zones: Within 200 nautical miles and the continental shelf the coastal State has rights; beyond lies **the Area**, governed by the **International Seabed Authority** under UNCLOS Part XI.
      Status: The Authority has issued exploration contracts only; exploitation regulations (the 'mining code') are still under negotiation.
      India: Exploration contractor, large exclusive economic zone, and the **Deep Ocean Mission (2021)** with six themes.
      Shallow-water resources: Lime mud, construction sand, heavy-mineral placers and gas hydrates on India's own shelf.""",
     """Abyssal plains | Polymetallic nodules | Clarion-Clipperton Zone (Pacific); Central Indian Ocean Basin | India's 75,000 sq km contract
      Mid-ocean ridges | Polymetallic sulphides at vents | Carlsberg, Central and South-West Indian Ridges | India's 2016 and 2025 contracts
      Seamounts | Cobalt-rich crusts | West Pacific; Afanasy Nikitin Seamount | Indian application pending; overlapping shelf claim by Sri Lanka
      India's shelf and EEZ | Lime mud, sand, placers, nodules off Nicobar | Gujarat, Kerala, Great Nicobar | First offshore block auction, 2024
      Energy | Gas hydrates; offshore oil and gas | Krishna-Godavari, Andaman basins | National Gas Hydrate Programme
      Technology | Crewed and robotic deep-sea vehicles | Matsya 6000; integrated mining system trials | Deep Ocean Mission""",
     """UNCLOS | 1982 | Common heritage principle
      International Seabed Authority | 1994 | Regulator for the Area
      India as pioneer investor | 1987 | First country given a nodule site
      Offshore Areas Mineral Act | 2002 | Law for minerals in India's maritime zones; amended 2023
      Deep Ocean Mission | 2021 | About ₹4,077 crore over five years
      BBNJ Agreement | 2023 | In force from January 2026
      Critical minerals list | 2023 | Nickel and cobalt among the thirty
      Moratorium calls | 2022 onward | Over thirty States seek a pause or precaution on deep-sea mining""",
     """Unknown ecology: Abyssal and vent communities are slow-growing and little studied; sediment plumes and noise may spread far.
      No mining code: Without agreed exploitation rules, legal certainty and royalty sharing are absent.
      Unilateral moves: Steps by some States to license mining under national law, outside the Authority, are disputed.
      Cost and technology: Lifting ore from 5,000 m is unproven at commercial scale; processing capacity is concentrated in few countries.
      Coastal livelihoods: Offshore sand mining off Kerala is opposed by fishing communities and the State government; the Union cites resource need and safeguards.""",
     """Done: Deep Ocean Mission; Samudrayaan trials; survey of India's exclusive economic zone and shelf.
      Done: Offshore minerals law amended (2023) and first auction launched (2024); new exploration contract on the Carlsberg Ridge (2025).
      International Seabed Authority: Finish exploitation regulations with environmental thresholds and benefit sharing before any mining.
      BBNJ Agreement: Environmental impact assessment and marine protected areas on the high seas.
      Precaution: Baseline studies, test mining with monitoring, and no-mining reference zones in each contract area.""",
     "Describe the distribution of deep-sea mineral resources and examine the opportunities and concerns for India in exploring them. (15 marks)",
     """Intro: three deposit types tied to ocean-floor relief; sketch shelf, abyssal plain, ridge and seamount.
      Distribution: nodules (Clarion-Clipperton, Central Indian Ocean Basin), sulphides (ridges), crusts (seamounts).
      Legal frame: UNCLOS Part XI, the Area, International Seabed Authority; exploration only so far.
      India's opportunities: contracts for nodules and sulphides; critical minerals (nickel, cobalt); Deep Ocean Mission; offshore blocks.
      Concerns: fragile ecosystems, no mining code, cost, overlapping claims, fishers' livelihoods.
      Way forward: precaution, regulations first, technology, recycling.
      Conclusion: secure rights and knowledge now; mine only with rules and evidence. For 10 marks: a three-row distribution table, two opportunities, two concerns.""",
     "Deep-sea minerals offer India a possible source of nickel, cobalt and copper, but ecological uncertainty and unfinished international rules argue for exploration and technology building before extraction.",
     """Describe: types and distribution of seabed minerals; wants deposit, setting, region.
      Examine: India's Deep Ocean Mission; wants themes, vehicles, aims.
      Critically examine: deep-sea mining; wants resource case, ecological case, legal position.
      Discuss: role of the International Seabed Authority; wants mandate and the pending mining code.
      Comment: offshore mineral auctions in India's own waters; wants law, blocks, objections.""",
     dim_cols="Setting | Resource | Where | India's position",
     extra={"dimensions": [FIG(
         F("carlsberg", "Carlsberg Ridge polymetallic sulphides", "Exploration contract signed with the International Seabed Authority in September 2025; 10,000 sq km", "2025-09-15", "Ministry of Earth Sciences; International Seabed Authority"),
         F("auction", "First offshore mineral block auction", "Launched on 28 November 2024: 13 blocks off Gujarat, Kerala and Great Nicobar", "2024-11-28", "Ministry of Mines"),
         F("bbnj", "BBNJ Agreement", "Adopted June 2023; India signed in September 2024; in force from 17 January 2026", "2026-01-17", "United Nations; Ministry of Earth Sciences"),
         F("matsya", "Matsya 6000 sea trials", "Uncrewed open-ocean trial to about 500 m in December 2026; crewed deep dive still to come", "2026-12-11", "National Institute of Ocean Technology, Ministry of Earth Sciences"))]},
     pre=("pre-geo-oceans-temperature-and-salinity", "Oceans: relief of the floor, temperature and salinity", "the ocean-floor relief features",
          "Mains: deposits by setting, legal regime, India's contracts and the mining debate"),
     contested="Deep-sea mining and offshore sand mining off Kerala: resource and ecological positions stated."))

    # ---- Recent developments: resource & energy geography ---------------------------
    notes.append(N("gs1-ig-recent-resource-and-energy-geography", "Recent developments: resource and energy geography", "612af828",
     "India's energy map is shifting from the eastern coal belt toward the sunny, windy west and south, while a new search for critical minerals at home and abroad reshapes its resource geography.",
     ["Central Electricity Authority, Installed Capacity Reports; National Electricity Plan (2023)", "Ministry of Mines, Critical Minerals for India (2023); National Critical Mineral Mission (2025)",
      "Mines and Minerals (Development and Regulation) Amendment Act, 2023", "Ministry of New and Renewable Energy, National Green Hydrogen Mission (2023)"],
     """half | When did non-fossil sources cross half of installed power capacity? | In mid-2025, five years ahead of the 2030 pledge; coal still generates most electricity. | dimensions
      thirty | How many minerals are on India's critical list? | Thirty, including lithium, cobalt, nickel, graphite and rare earths (June 2023). | core
      reasi | Where was lithium reported in 2023? | At Salal-Haimana, Reasi district, Jammu and Kashmir: 5.9 million tonnes of inferred resources, at a preliminary stage. | dimensions
      ncmm | What does the National Critical Mineral Mission do? | Funds exploration, overseas acquisition, processing parks, recycling and a stockpile; approved in January 2025. | way-forward
      h2 | What is the green hydrogen target? | At least 5 million tonnes a year by 2030 under the National Green Hydrogen Mission (2023), with an outlay of ₹19,744 crore. | way-forward
      nuclear | What is the nuclear target? | 100 GW by 2047, with a Nuclear Energy Mission for small modular reactors announced in the Union Budget 2025-26. | way-forward""",
     """Standing background: Coal in the Gondwana east; oil and gas in western and offshore basins; hydropower in the Himalaya and Western Ghats; solar and wind in Rajasthan, Gujarat, Tamil Nadu, Karnataka and Ladakh.
      Shift under way: Generation capacity is growing fastest where sun and wind are, far from the coal belt and from some demand centres; transmission corridors follow.
      Critical minerals: **Thirty** identified in 2023; the Union may auction blocks after the **2023 MMDR amendment**; exploration licences opened for deep minerals.
      Pledges: **500 GW** non-fossil capacity and 50 per cent non-fossil share by 2030; net zero by 2070.
      Geography of supply chains: Mining, refining and manufacturing of transition metals are concentrated in a few countries.""",
     """Renewables | Capacity concentrated in the west and south | Rajasthan, Gujarat, Tamil Nadu, Karnataka; Khavda and Bhadla parks
      Coal | Record output; still the base of generation | Odisha, Chhattisgarh, Jharkhand; commercial mining since 2020
      Critical minerals at home | New finds and auctions | Reasi lithium; Katghora, Chhattisgarh lithium block; graphite and rare-earth blocks
      Critical minerals abroad | Assets through KABIL | Lithium brine blocks in Catamarca, Argentina (2024)
      Nuclear | Fleet-mode 700 MW reactors; small modular reactors planned | Kakrapar, Rawatbhata; sites at Gorakhpur (Haryana), Mahi Banswara""",
     """Panchamrit pledges at Glasgow | 2021 | 500 GW, net zero 2070
      National Green Hydrogen Mission | 2023 | 5 million tonnes a year
      MMDR Amendment Act | 2023 | Union auctions critical minerals
      PM Surya Ghar | 2024 | Rooftop solar for one crore households
      National Critical Mineral Mission | 2025 | Exploration to recycling
      Nuclear Energy Mission | 2025 | Small modular reactors; 100 GW by 2047
      Ethanol blending | 2025 | About 20 per cent average blending in petrol
      Rare-earth magnet scheme | 2025 | Incentive to make sintered permanent magnets at home""",
     """Capacity is not generation: Solar and wind run part of the day; coal still supplies about three-quarters of electricity.
      Grid and storage: Evacuation lines and storage lag behind renewable additions; curtailment occurs in rich-resource States.
      Land and ecology: Large parks need land used by pastoralists and wildlife; the bustard habitat case shows the conflict.
      Mineral gaps: Indian finds are at an early stage; the Reasi block drew no bids in early auctions; processing capacity is missing.
      Coal regions: Eastern States depend on coal revenue and jobs; transition plans are thin.""",
     """Done: Production-linked incentives for solar modules and battery cells; green energy corridors; viability funding for battery storage.
      Done: Critical-mineral auctions; KABIL agreements; customs-duty relief on critical minerals and scrap.
      National Electricity Plan (2023): Storage, pumped hydro and flexible coal to integrate renewables.
      National Critical Mineral Mission (2025): Geological Survey of India exploration projects, overseas assets, recycling incentives, stockpile.
      Just transition (NITI Aayog; Ministry of Coal): Repurpose closed mines; diversify coal-district economies.""",
     "\"India's energy transition is also a geographical transition.\" Examine with reference to recent developments in renewable energy and critical minerals. (15 marks)",
     """Intro: energy geography so far, coal in the east, demand in the west and south; pledges of 500 GW and net zero 2070.
      Renewable shift: capacity in Rajasthan, Gujarat, Tamil Nadu, Karnataka; non-fossil share above half of capacity in 2025.
      Continuing coal: one billion tonnes in 2024-25; still most generation.
      Critical minerals: thirty listed; Reasi and Katghora; KABIL in Argentina; National Critical Mineral Mission.
      Consequences: new transmission corridors, land and wildlife conflicts, fiscal stress in coal States, new import dependence.
      Way forward: storage, grid, processing capacity, just transition.
      Conclusion: plan regions, not only megawatts. For 10 marks: shift, minerals, two consequences.""",
     "Renewable growth is moving India's energy base west and south and creating demand for imported critical minerals; grids, storage, mineral processing and a plan for coal regions must follow.",
     """Examine: changing geography of energy production; wants regions, data, consequences.
      Discuss: critical minerals and India's strategy; wants list, finds, overseas assets, mission.
      Analyse: constraints on renewable energy expansion; wants storage, grid, land, ecology.
      Comment: future of coal regions in the transition; wants jobs, revenue, just transition.
      Evaluate: nuclear or green hydrogen as part of the mix; wants targets, sites, challenges.""",
     extra={"dimensions": [FIG(
         F("nonfossil", "Non-fossil installed capacity", "300.5 GW of about 552 GW on 31 July 2026 (over 54 per cent); 50 per cent crossed in June 2025", "2026-07-31", "Central Electricity Authority; Ministry of New and Renewable Energy"),
         F("coal", "Annual coal production", "Crossed 1 billion tonnes for the first time in 2024-25", "2025-03-20", "Ministry of Coal"),
         F("ncmm", "National Critical Mineral Mission", "Approved in January 2025; ₹16,300 crore outlay over seven years, plus expected investment by public undertakings", "2025-01-29", "Ministry of Mines"),
         F("kabil", "KABIL in Argentina", "Agreement of January 2024 for five lithium brine blocks in Catamarca province", "2024-01-15", "Ministry of Mines"),
         F("nuclear", "Installed nuclear capacity", "8,780 MW from 24 operating reactors", "2026-11-30", "Department of Atomic Energy; Nuclear Power Corporation of India Ltd"))]},
     pre=("pre-geo-mineral-and-energy-resources", "Mineral and energy resources of India: belts, mines and fuels", "the standing distribution of minerals and fuels",
          "Mains: recent shifts in the energy map and the critical-minerals push")))

    # ---- Recent developments: river-basin & water-resource management ---------------
    notes.append(N("gs1-ig-recent-river-basin-and-water-management", "Recent developments: river-basin and water-resource management", "d2d2fda1",
     "River management in India is moving on three fronts at once: inter-basin links at home, strained treaties with neighbours, and groundwater regulation; each tests the basin as the unit of planning.",
     ["Indus Waters Treaty, 1960; Ganga Water Sharing Treaty, 1996", "Constitution of India, Article 262 and Seventh Schedule entries; Inter-State River Water Disputes Act, 1956; Dam Safety Act, 2021",
      "National Water Development Agency, Ken-Betwa Link Project documents", "Central Ground Water Board, Dynamic Ground Water Resources of India (2024)"],
     """iwt | How does the Indus Waters Treaty divide the rivers? | Eastern rivers (Ravi, Beas, Sutlej) to India; western rivers (Indus, Jhelum, Chenab) to Pakistan, with limited Indian use for run-of-river power, navigation and specified irrigation. | core
      abeyance | What is the present status of the Indus Waters Treaty? | India has held it 'in abeyance' since 23 April 2025. | dimensions
      ganga | What did the 1996 Ganga Treaty provide? | Sharing of lean-season flow at Farakka (January to May) for thirty years, by a formula based on availability. | core
      ken | What is the Ken-Betwa Link? | The first link under the National Perspective Plan: surplus from the Ken (Daudhan dam, in Panna) to the Betwa, for Bundelkhand in Madhya Pradesh and Uttar Pradesh. | dimensions
      medog | What is China building on the Yarlung Tsangpo? | A very large hydropower project at the Great Bend in Medog county, close to Arunachal Pradesh; work began in 2025. | dimensions
      basin | What does 'integrated river-basin management' mean? | Planning surface water, groundwater, land use and ecology together for the whole basin, across State and national boundaries. | core""",
     """Standing background: Water is a State subject; inter-State rivers fall under Union List Entry 56 and **Article 262**; no river-basin organisation has been set up under the River Boards Act, 1956.
      Transboundary frame: **Indus Waters Treaty (1960)** with Pakistan; **Ganga Treaty (1996)** with Bangladesh; expert-level data arrangements with China; none on the Teesta.
      India's position: Upper riparian on the Indus system and the Ganga; lower riparian on the Brahmaputra and Sutlej.
      Domestic agenda: Interlinking under the National Perspective Plan (1980), dam safety, river cleaning, groundwater regulation, drinking water coverage.
      Idea to carry: The **basin**, not the State or project, as the unit of management.""",
     """Indus system | Treaty in abeyance since April 2025; India accelerating projects on western rivers | Kishanganga, Ratle, Tulbul; Pakistan disputes the step; India does not accept the arbitral court's jurisdiction
      Ganga | Thirty-year treaty term ended in December 2026 | Lean-season sharing at Farakka; West Bengal and Bihar seek a say
      Brahmaputra | Chinese mega-dam upstream | Concerns over flow, sediment and safety in a seismic gorge; India plans the Upper Siang project
      Inter-basin links | First links move to construction | Ken-Betwa; modified Parbati-Kalisindh-Chambal
      Inter-State disputes | Tribunals and courts continue | Cauvery and Mekedatu; Krishna; Mahadayi; Polavaram backwater""",
     """Indus Waters Treaty | 1960 | World Bank-brokered; survived three wars
      National Perspective Plan | 1980 | Thirty links
      Ganga Treaty | 1996 | Farakka sharing formula
      Mihir Shah Committee | 2016 | Basin-level governance
      Inter-State River Water Disputes (Amendment) Bill | 2019 | Single tribunal; not enacted
      Dam Safety Act | 2021 | Statutory safety regime
      Ken-Betwa foundation stone | 2024 | Construction phase begins
      India's notices to modify the Indus Treaty | 2023, 2024 | Sought review citing changed circumstances""",
     """Treaty uncertainty: Suspension or lapse leaves data sharing and dispute settlement without an agreed frame.
      Upstream control: Dams above India on the Brahmaputra and Sutlej raise flood, flow and sediment concerns; hydrological data sharing is intermittent.
      Federal strain: States contest links, tribunal awards and dam operations; consent is slow.
      Ecology: Forest submergence in Panna; reduced freshwater to deltas and the Sundarbans.
      Climate: Glacier retreat and erratic monsoon change the 'surplus' and 'deficit' on which links were planned.""",
     """Done: Ken-Betwa under construction; Dam Safety Act and Dam Rehabilitation and Improvement Project; national aquifer mapping.
      Done: Jal Jeevan Mission extended to 2028; Atal Bhujal Yojana in seven States.
      Government position on the Indus: Use India's full entitlement; treaty to stay in abeyance until Pakistan credibly ends support for cross-border terrorism. Pakistan's position: the treaty has no provision for unilateral suspension.
      Mihir Shah Committee (2016): River-basin organisations with States as partners.
      Draft River Basin Management Bill (2018): Basin master plans; pending.""",
     "Examine the recent developments in India's transboundary and inter-State river management. Do they strengthen the case for basin-level planning? (15 marks)",
     """Intro: India is both upper and lower riparian; water is a State subject with Union power over inter-State rivers.
      Transboundary: Indus Treaty in abeyance (2025); Ganga Treaty term over (2026); Chinese project on the Yarlung Tsangpo.
      Domestic: Ken-Betwa and Parbati-Kalisindh-Chambal links; continuing Cauvery, Krishna and Mahadayi disputes.
      What they show: project-by-project and State-by-State decisions; contested data; ecology and climate left out.
      Case for basin planning: joint data, agreed flows, shared benefits (Mihir Shah 2016; draft 2018 Bill).
      Limits: federal consent, sovereignty in transboundary basins.
      Conclusion: basin institutions with States and, where possible, neighbours. For 10 marks: two transboundary, two domestic, the basin argument.""",
     "Treaty strain abroad and disputes over links at home both stem from managing rivers by project and boundary; basin-level institutions with shared data offer a steadier frame.",
     """Examine: recent developments in river-water sharing with neighbours; wants treaty terms and each side's stated position.
      Discuss: interlinking after Ken-Betwa; wants benefits claimed, objections, safeguards.
      Analyse: implications of upstream dams on the Brahmaputra; wants hydrology, sediment, seismic risk, response.
      Evaluate: Dam Safety Act or the tribunal system; wants design and gaps.
      Suggest: an institutional design for river-basin management; wants committee and draft-law proposals.""",
     extra={"dimensions": [FIG(
         F("iwt", "Indus Waters Treaty", "Held 'in abeyance' by India since 23 April 2025; an arbitral award of August 2026 is not accepted by India", "2026-08-31", "Ministry of External Affairs; Ministry of Jal Shakti"),
         F("ganga", "Ganga Water Sharing Treaty", "Thirty-year term ended on 12 December 2026; no successor agreement announced", "2026-12-12", "Ministry of External Affairs; Ministry of Jal Shakti"),
         F("kenbetwa", "Ken-Betwa Link Project", "Foundation stone laid on 25 December 2024; approved cost about ₹44,605 crore", "2024-12-25", "Ministry of Jal Shakti; National Water Development Agency"),
         F("medog", "Hydropower project on the lower Yarlung Tsangpo", "Approved by China in December 2024; construction began in July 2025", "2025-07-19", "Ministry of External Affairs (statements on the project)"))]},
     pre=("pre-geo-drainage-system-of-india", "Drainage system of India: Himalayan and peninsular rivers", "the rivers and basins themselves",
          "Mains: treaties, links and disputes as a case for basin planning"),
     contested="Indus Waters Treaty abeyance, Ganga Treaty renewal, river interlinking: India's and other parties' stated positions given."))

    # ---- Recent developments: settlement geography & disaster vulnerability ----------
    notes.append(N("gs1-ig-recent-settlement-geography-and-disaster-risk", "Recent developments: settlement geography and disaster vulnerability", "409dc207",
     "Disaster risk is the product of hazard, exposure and vulnerability; recent urban floods, hill-town subsidence and coastal erosion show settlements expanding into hazard zones faster than regulation.",
     ["Disaster Management Act, 2005 and Disaster Management (Amendment) Act, 2025", NDMA + ", Guidelines on Management of Urban Flooding (2010)", "Sendai Framework for Disaster Risk Reduction 2015-2030",
      "Fifteenth Finance Commission, Report for 2021-26, Chapter 8 (Disaster Risk Management)"],
     """risk | How is disaster risk expressed? | Risk is a function of hazard, exposure and vulnerability, reduced by capacity. | core
      site | What is the difference between site and situation of a settlement? | Site is the actual ground it occupies (slope, floodplain, terrace); situation is its position relative to surrounding areas and routes. | core
      udma | What urban body did the 2025 amendment create? | Urban Disaster Management Authorities for State capitals and cities with municipal corporations, other than Delhi and Chandigarh. | way-forward
      ffc | What did the Fifteenth Finance Commission provide for urban floods? | ₹2,500 crore for flood management in seven large cities, within the national mitigation fund. | way-forward
      yamuna | What record did the Yamuna set in Delhi in July 2023? | A level of 208.66 m at the Old Railway Bridge, above the 1978 record; low-lying colonies on the floodplain were flooded. | dimensions
      sendai | What is priority four of the Sendai Framework? | Enhancing preparedness for response and to 'build back better' in recovery, rehabilitation and reconstruction. | value-adds
      cdri | What is the CDRI? | The Coalition for Disaster Resilient Infrastructure, launched by India in 2019, with its secretariat in New Delhi. | value-adds""",
     """Frame: **Risk = hazard x exposure x vulnerability**; settlement geography decides the last two through **site**, density, building quality and services.
      Where settlements are exposed: Floodplains and lake beds in cities; old landslide debris and river terraces in the hills; low deltas and eroding coasts; seismic zones IV and V.
      Who is vulnerable: Informal settlements on marginal land; census towns and peri-urban areas outside planning control.
      Legal frame: **Disaster Management Act, 2005** (NDMA, State and district authorities, NDRF), amended in 2025.
      Global frame: **Sendai Framework (2015 to 2030)**: understand risk, strengthen governance, invest in resilience, build back better.""",
     """Urban floods | Drains and wetlands built over; intense rain | Chennai (2015, 2023), Bengaluru (2022), Delhi (2023), Vijayawada (2024)
      Hill towns | Building on debris slopes beyond carrying capacity | Joshimath subsidence, 2023; Shimla and Mussoorie under study
      Landslide-prone villages | Settlements below unstable slopes and plantations | Wayanad, 2024
      Coasts and deltas | Erosion and surge on low shores | Satabhaya villages relocated in Odisha; Sundarbans islands
      Heat | Dense, low-green neighbourhoods are hottest | Urban heat islands in Delhi and Ahmedabad""",
     """Disaster Management Act | 2005 | Institutional structure
      NDMA urban flooding guidelines | 2010 | Urban flooding as a distinct hazard from riverine floods
      Sendai Framework | 2015 | Four priorities, seven targets
      Prime Minister's ten-point agenda on disaster risk reduction | 2016 | Risk mapping; women's leadership; local capacity
      Coalition for Disaster Resilient Infrastructure | 2019 | Global partnership led by India
      Fifteenth Finance Commission | 2021 | Mitigation funds at national and State level
      Supreme Court on carrying capacity | 2023 | Hill-station studies
      Disaster Management (Amendment) Act | 2025 | Urban authorities; national and State disaster databases""",
     """Planning blind spots: Master plans seldom carry hazard zoning; where they do, enforcement is weak.
      Encroached drainage: Lakes, tanks and natural channels are converted to real estate; floods follow the old water lines.
      Informality: The poor settle on the cheapest and riskiest land and lack tenure, so they are missed by mitigation and relief.
      Hill carrying capacity: Tourist and pilgrim towns exceed safe building loads and water supply.
      Relocation: Moving coastal and slide-prone villages raises livelihood and consent issues; no national policy has been finalised.""",
     """Done: Disaster Management (Amendment) Act, 2025; urban flood projects in seven cities; early-warning systems for city floods (Mumbai, Chennai).
      Done: National Landslide Risk Mitigation and GLOF programmes; Amrit Sarovar and lake rejuvenation under AMRUT 2.0.
      NDMA (2010): Stormwater drainage master plans; protect water bodies; integrate flood risk in land-use plans.
      Fifteenth Finance Commission: Mitigation funds, with windows for urban floods, erosion-displaced people and resilient reconstruction.
      Sendai Framework: Risk-informed development; disaggregated loss data.
      Settlement planning: Hazard zoning in master plans, building by-laws by seismic and slope zone, tenure security and in-situ upgrading of informal settlements.""",
     "\"Disasters in Indian cities and hill towns are increasingly a failure of settlement planning.\" Examine with recent examples. (15 marks)",
     """Intro: risk as hazard, exposure and vulnerability; site of settlement decides exposure.
      Cities: lost lakes and drains; Chennai 2015 and 2023, Bengaluru 2022, Delhi's Yamuna record 2023.
      Hills: debris slopes and overloaded towns; Joshimath 2023; Wayanad 2024 for slope settlements.
      Coasts: erosion and surge; relocation of Satabhaya.
      Why planning fails: no hazard zoning, informality, fragmented agencies, weak municipalities.
      Response: 2025 amendment and urban authorities, Finance Commission funds, NDMA guidelines, Sendai priorities.
      Conclusion: the hazard is natural, the exposure is planned or unplanned. For 10 marks: one city, one hill, one coast example with causes and two measures.""",
     "Recent floods, subsidence and erosion disasters trace back to where and how settlements were built; hazard zoning, empowered urban disaster bodies and secure tenure reduce risk at source.",
     """Examine: urban flooding as a planning failure; wants land use, drainage, governance, examples.
      Discuss: vulnerability of hill settlements; wants carrying capacity, geology, regulation.
      Analyse: disaster vulnerability of informal settlements; wants site, tenure, services.
      Evaluate: the Disaster Management (Amendment) Act, 2025; wants new bodies and criticisms of centralisation.
      Suggest measures: risk-informed settlement planning; wants zoning, by-laws, finance.""",
     extra={"dimensions": [FIG(
         F("dm2025", "Disaster Management (Amendment) Act, 2025", "Passed by Parliament in March 2025; creates Urban Disaster Management Authorities and disaster databases", "2025-03-25", "Ministry of Home Affairs; Gazette of India"),
         F("yamuna", "Yamuna level at Delhi", "Record 208.66 m on 13 July 2023 (earlier record 207.49 m in 1978)", "2023-07-13", "Central Water Commission"),
         F("joshimath", "Joshimath subsidence", "About 5.4 cm in twelve days to 8 January 2023; hundreds of buildings cracked", "2023-01-08", "National Remote Sensing Centre, ISRO; " + NDMA),
         F("wayanad", "Wayanad landslides", "30 July 2024; Mundakkai and Chooralmala settlements destroyed; more than 250 deaths", "2024-07-30", NDMA + "; Government of Kerala"))]},
     pre=("pre-eco-population-and-demography", "Population: Census facts, vital rates and demographic transition", "definitions of urban settlements",
          "Mains: settlement site and planning as the source of exposure; legal and fiscal response")))
    return notes
