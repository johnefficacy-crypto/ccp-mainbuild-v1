"""MAINS-GS1-GEO part 4: India physical, human and economic geography, static units A to I (7 notes)."""
from part0_common import *

YEAR = "2027-06-20"


def build():
    notes = []

    # ---- Agricultural geography ---------------------------------------------
    visual("gs1-ig-agricultural-geography", "dimensions", "map", "Fifteen agro-climatic zones of India (Planning Commission, 1989) with the leading crop of each: wheat-rice in the Trans-Gangetic Plains, rice in the Lower Gangetic and East Coast zones, cotton on the Western Plateau, millets and pulses on the Southern Plateau, plantation crops on the West Coast and North-East",
           "Indian Council of Agricultural Research; Department of Agriculture and Farmers Welfare (Agricultural Statistics at a Glance)", "Crop regions follow rainfall and soil; irrigation explains the wheat-rice exception in the dry north-west.")
    notes.append(N("gs1-ig-agricultural-geography", "Agricultural geography of India: regions, cropping patterns and change", "c5a88fcd",
     "India's cropping pattern follows rainfall, soil and irrigation, but price support and assured procurement have pulled rice and wheat into water-short regions; diversification by agro-climatic zone is the standing remedy.",
     [E12 + ", Chapter 5 (Land Resources and Agriculture)", "Planning Commission, Agro-Climatic Regional Planning: An Overview (1989)",
      "Department of Agriculture and Farmers Welfare, Agricultural Statistics at a Glance; Agriculture Census 2015-16",
      "National Commission on Farmers (M. S. Swaminathan), Fifth Report (2006); Committee on Doubling Farmers' Income (Ashok Dalwai), 2018"],
     """seasons | Name the three cropping seasons with one crop each. | Kharif (June to September: rice, cotton), rabi (October to March: wheat, gram, mustard), zaid (April to June: fodder, melons). | core
      zones | How many agro-climatic zones did the Planning Commission identify? | Fifteen, in 1989; ICAR's National Bureau of Soil Survey maps twenty agro-ecological regions. | core
      holding | What is the average size of an operational holding? | 1.08 hectares (Agriculture Census 2015-16); about 86 per cent of holdings are small and marginal, under 2 hectares. | issues
      gr | Where and when did the Green Revolution begin? | In 1966-67 with high-yielding wheat, then rice, in Punjab, Haryana and western Uttar Pradesh, on assured irrigation. | dimensions
      intensity | What is cropping intensity? | Gross cropped area divided by net sown area, times 100; about 155 per cent for India. | core
      msp | What did the Swaminathan Commission recommend on prices? | A minimum support price at least 50 per cent above the weighted average cost of production (C2). | way-forward
      rainfed | How much of the net sown area is rain-fed? | Roughly half; it grows most of the country's pulses, oilseeds and coarse cereals. | issues""",
     """Scope: Agricultural geography explains what is grown where, and why, from physical factors (rain, temperature, soil, relief) and human ones (irrigation, holdings, prices, markets).
      Land: Net sown area about **140 million hectares**, close to its limit; growth must come from yield and cropping intensity.
      Types of farming: Subsistence and commercial; wet and dry; intensive, extensive, plantation, mixed and shifting (jhum).
      Regionalisation: **Fifteen agro-climatic zones** (1989) for planning; crop regions by the first-ranking crop.
      Models: Von Thuenen's rings (distance from market) and Whittlesey's thirteen world agricultural regions (1936).""",
     """Rice | Over 100 cm rain or irrigation; alluvial and deltaic soils | West Bengal, Uttar Pradesh, Punjab, Andhra Pradesh, Tamil Nadu deltas
      Wheat | Cool winter, 50 to 75 cm or irrigation | Uttar Pradesh, Madhya Pradesh, Punjab, Haryana, Rajasthan
      Millets and pulses | Dry farming under 75 cm; red and black soils | Rajasthan (bajra), Karnataka (ragi), Madhya Pradesh and Maharashtra (pulses)
      Cotton | Black soil, 50 to 100 cm, 210 frost-free days | Gujarat, Maharashtra, Telangana
      Sugarcane | Hot, irrigated; long season | Uttar Pradesh by area; Maharashtra and Karnataka by yield and recovery
      Plantation crops | Hill slopes, heavy rain | Tea in Assam and Darjeeling; coffee in Karnataka; rubber in Kerala
      Oilseeds | Rain-fed, mostly rabi and kharif margins | Mustard in Rajasthan; soybean in Madhya Pradesh; groundnut in Gujarat""",
     """Green Revolution | 1966-67 | Yield gains concentrated in irrigated north-west
      Agro-climatic regional planning | 1989 | Fifteen zones; plan by resource base, not State line
      National Commission on Farmers | 2004 to 2006 | C2 plus 50 per cent; farmer-centred policy
      Bringing Green Revolution to Eastern India | 2010 | Rice in the water-rich east
      Shanta Kumar Committee | 2015 | Only about 6 per cent of farmers sold to procurement agencies
      Dalwai Committee | 2018 | Diversify to horticulture, livestock; post-harvest value
      International Year of Millets | 2023 | 'Shree Anna'; climate-resilient cereals for dry zones
      National Mission on Natural Farming | 2024 | Chemical-free clusters with ₹2,481 crore outlay""",
     """Crop-water mismatch: Paddy in Punjab and sugarcane in Maharashtra draw down aquifers; price and procurement signals outweigh ecology.
      Small holdings: Fragmentation limits mechanisation and bargaining power.
      Rain dependence: Half the sown area has no assured irrigation; yields swing with the monsoon.
      Regional imbalance: Eastern India has water and fertile soil but low productivity; the north-west has plateaued.
      Import gaps: India imports over half of its edible oil and some pulses despite large area under both.""",
     """Done: PM Krishi Sinchayee Yojana (2015) for micro-irrigation; Soil Health Cards (2015); e-NAM (2016); PM Fasal Bima Yojana (2016).
      Done: National Mission on Edible Oils (oil palm 2021, oilseeds 2024) and higher support prices for pulses and millets.
      Swaminathan Commission: Assured remunerative price, credit and insurance; conserve prime farmland.
      Dalwai Committee: Shift from production to income: diversification, farmer producer organisations, storage and processing.
      Agro-climatic planning: Move water-intensive crops to the east; millets, pulses and oilseeds in dry zones.
      NITI Aayog: Direct benefit transfer for crop diversification in over-exploited blocks; reform of power and water pricing.""",
     "\"The cropping pattern of India is shaped less by agro-climatic suitability than by policy.\" Examine. (15 marks)",
     """Intro: cropping pattern defined; fifteen agro-climatic zones as the natural template.
      Physical basis: rainfall, soil and temperature explain rice in the east, millets on the plateau, cotton on black soil.
      Policy pull: Green Revolution inputs, support prices, procurement, free power; rice-wheat in Punjab, sugarcane in Maharashtra.
      Costs: falling water tables, stubble burning, neglect of pulses and oilseeds, eastern under-use (Shanta Kumar 2015).
      Counter-view: policy secured food self-sufficiency; farmers respond rationally to assured markets.
      Way forward: price and procurement signals aligned to zones; millets, natural farming, micro-irrigation (Dalwai 2018).
      Conclusion: realign incentives with ecology. For 10 marks: merge the cost and counter-view heads.""",
     "Nature sets the broad crop map, but input subsidy and procurement have redrawn it in the north-west and west; aligning incentives with agro-climatic zones would restore the fit.",
     """Examine: role of policy against physical factors in cropping patterns; wants both, with regional cases.
      Discuss: impact of the Green Revolution on regions and ecology; wants gains and costs with data.
      Account for: shift of rice to Punjab or of sugar mills to the south; wants irrigation, price, recovery.
      Suggest measures: crop diversification; wants committee recommendations and schemes.
      Explain: agro-climatic regional planning and its relevance; wants the 1989 zones and present use.""",
     dim_cols="Crop | Conditions | Leading regions",
     extra={"core": [FIG(F("foodgrain", "Total foodgrain production, 2024-25", "About 354 million tonnes (third advance estimate), a record", "2025-05-28", "Department of Agriculture and Farmers Welfare"),
                         F("agri-work", "Share of workers in agriculture (usual status)", "About 46 per cent in 2023-24", "2024-09-23", "Periodic Labour Force Survey, Ministry of Statistics and Programme Implementation"))]},
     pre=("pre-geo-land-resources-and-agriculture", "Land resources and agriculture: land use, seasons and crops", "land-use categories and crop-by-crop conditions",
          "Mains: policy against agro-climatic suitability; committee remedies")))

    # ---- Census themes -------------------------------------------------------
    notes.append(N("gs1-ig-census-themes", "Census themes: what the count shows and why it matters", "c44426e6",
     "The decennial census under the Census Act, 1948 is the only village-level count of India's people; its themes of growth, density, sex ratio, literacy and urbanisation drive planning, delimitation and reservation.",
     ["Census Act, 1948; Constitution of India, Seventh Schedule, Union List, Entry 69; Articles 82, 170 and 330",
      "Office of the Registrar General and Census Commissioner: Census of India 2011, Primary Census Abstract",
      "Ministry of Home Affairs, Gazette notification of 16 June 2025 on Census 2027", E12 + ", Chapter 1 (Population: Distribution, Density, Growth and Composition)"],
     """law | Under which law and list entry is the census taken? | The Census Act, 1948; Entry 69 of the Union List. The Registrar General and Census Commissioner works under the Ministry of Home Affairs. | core
      first | When were the first censuses held? | A non-synchronous count in 1872 under Lord Mayo; the first synchronous census in 1881; every ten years until 2011. | core
      total | What was India's population in 2011? | 121.09 crore, with decadal growth of 17.7 per cent, down from 21.5 per cent in 1991 to 2001. | dimensions
      density | What was the density in 2011, and which States were extremes? | 382 persons per sq km; Bihar highest (1,106), Arunachal Pradesh lowest (17). | dimensions
      sex | Give the overall and child sex ratios of 2011. | 943 females per 1,000 males overall; 919 for ages 0 to 6, the lowest since Independence. | dimensions
      literacy | What was the literacy rate in 2011? | 73.0 per cent: male 80.9, female 64.6; Kerala highest, Bihar lowest. | dimensions
      divide | Which year is the 'great divide' in India's population history? | 1921: the only census decade (1911 to 1921) with a fall in population; steady growth followed. | value-adds""",
     """Legal basis: **Census Act, 1948**; a Union subject; individual returns are confidential and cannot be used as evidence.
      Method: Two phases: **house-listing** and housing census, then **population enumeration** with a reference date.
      2011: The **15th** census and the seventh after Independence.
      Next: The census due in 2021 was postponed; **Census 2027** is notified with reference date **1 March 2027**.
      Constitutional uses: Delimitation of seats (**Articles 82 and 170**), reservation for Scheduled Castes and Tribes (**Articles 330 and 332**), and Finance Commission formulas.""",
     """Size and growth | 121.09 crore; growth 17.7 per cent | First decade since 1921 to add fewer people than the one before
      Distribution | Density 382 per sq km | Uttar Pradesh most populous; Sikkim least among States
      Sex composition | 943 overall; 919 child | Kerala 1,084; Haryana 879, lowest among States
      Literacy | 73.0 per cent; gender gap about 16 points | Kerala 94.0; Bihar 61.8
      Urbanisation | 31.2 per cent urban; 7,935 towns | Urban increase exceeded rural increase for the first time
      Social groups | Scheduled Castes 16.6 per cent; Scheduled Tribes 8.6 per cent | Basis of reserved seats and sub-plans
      Work and migration | Work participation 39.8 per cent; 45.6 crore migrants by last residence | Marriage the main reason for women, work for men""",
     """Census under Mayo | 1872 | First count, not simultaneous
      First synchronous census | 1881 | Start of the decennial series
      Caste tables | 1931 | Last census to publish caste-wise population beyond SC and ST
      Census Act | 1948 | Statutory basis; penalties for refusal
      84th Constitutional Amendment | 2001 | Froze inter-State seat shares until the first census after 2026
      Socio Economic and Caste Census | 2011 | Separate exercise; caste data not released
      106th Constitutional Amendment | 2023 | Women's reservation to follow the next census and delimitation
      Cabinet decision on caste enumeration | 2025 | Caste to be recorded in the coming census""",
     """Sixteen-year gap: Policies still rely on 2011 numbers; welfare coverage under food-security law is tied to old counts.
      Delimitation debate: Southern States argue that seat shares by population would penalise success in lowering fertility; northern States cite equal value of each vote.
      Caste enumeration: Supporters see data for targeted policy; critics fear hardening of identities and classification disputes.
      Urban definition: Census towns without municipal status hide the true extent of urbanisation.
      Data quality: Undercount of migrants and homeless people; language and religion returns are contested.
      Digital risks: A mobile-based count raises questions of connectivity, enumerator training and data security.""",
     """Done: Census 2027 notified in June 2025 as a digital census with self-enumeration and caste enumeration.
      Done: Civil Registration System amendments (2023) allow a national database of births and deaths.
      Registrar General: Post-enumeration survey to measure coverage error; faster release of tables.
      Sachar Committee (2006): Community-wise data in the public domain to inform policy.
      Delimitation: The Constitution requires readjustment after the census; formulas that balance population and other criteria are under public discussion.
      Between censuses: Use SRS, NFHS and PLFS, and link administrative data, so planning does not wait a decade.""",
     "Why is the decennial census important for governance in India? Discuss the implications of the delay in conducting it. (15 marks)",
     """Intro: Census Act, 1948; Union List Entry 69; unbroken series from 1881 until 2011.
      What it gives: village and ward data on population, sex ratio, literacy, workers, migration, SC and ST numbers.
      Uses: delimitation (Articles 82, 170), reservation (330, 332), Finance Commission devolution, sampling frame for all surveys.
      Effects of delay: outdated beneficiary lists, old urban and migration picture, surveys on a 2011 frame.
      Linked decisions: women's reservation (106th Amendment) and the post-2026 delimitation wait on it.
      Census 2027: digital, two phases, caste enumeration; opportunities and cautions.
      Conclusion: timely, credible data is public infrastructure. For 10 marks: uses and effects of delay only.""",
     "The census is the base layer of Indian governance; its delay has left welfare, representation and surveys running on 2011 data, which the 2027 count must correct credibly.",
     """Discuss: significance of the census for planning and representation; wants constitutional articles and concrete uses.
      Examine: implications of the delayed census; wants welfare, surveys, delimitation.
      Analyse: spatial pattern of sex ratio or literacy from 2011; wants regional contrast and reasons.
      Critically examine: caste enumeration in the census; wants arguments of both sides and the 1931 baseline.
      Comment: delimitation after the next census; wants Article 82, the freeze and each side's case.""",
     extra={"core": [FIG(F("census-2027", "Census 2027 schedule", "House-listing April to September 2026; enumeration February 2027; reference date 1 March 2027", "2026-01-07", "Office of the Registrar General and Census Commissioner"))]},
     pre=("pre-eco-population-and-demography", "Population: Census facts, vital rates and demographic transition", "the 2011 tables and SRS indicators",
          "Mains: the census as a governance instrument; delay, delimitation, caste enumeration"),
     contested="Caste enumeration and post-census delimitation (north-south seat shares): both positions stated."))

    # ---- Climate of India ----------------------------------------------------
    d = D(600, 210, "Mechanism of the south-west monsoon")
    d.line(20, 170, 580, 170, w=2)
    d.poly("430,170 455,95 475,120 500,80 560,80 560,170", fill=LG)
    d.t(505, 72, "Tibetan Plateau: heat source", 10).t(442, 88, "Himalaya", 10, anchor="end")
    d.circ(70, 150, 16, fill=LB, stroke=BLUE).t(70, 154, "H", 12, bold=True).t(70, 190, "Mascarene High, 30°S", 10)
    d.circ(390, 150, 16, fill=LO, stroke=ORG).t(390, 154, "L", 12, bold=True).t(385, 190, "Monsoon trough (ITCZ)", 10)
    d.line(215, 60, 215, 170, dash=True).t(215, 200, "Equator", 10)
    d.arr(90, 140, 205, 110, BLUE, w=2).t(140, 106, "SE trades", 10)
    d.arr(225, 108, 368, 140, ORG, w=2).t(300, 106, "turn right: SW monsoon", 10)
    d.arr(540, 40, 250, 40, GREY, w=2).t(390, 30, "Tropical Easterly Jet aloft", 10)
    mm = d.fig("monsoon", "Section from the southern Indian Ocean to Tibet: winds leave the Mascarene High, cross the equator, turn south-westerly and flow into the monsoon trough, with an easterly jet aloft.",
               "Draw high to low: trades cross the equator, Coriolis turns them south-westerly, the trough and the heated plateau draw them in.")
    visual("gs1-ig-climate-of-india", "dimensions", "map", "Annual rainfall of India in four classes (above 200 cm, 100 to 200 cm, 50 to 100 cm, below 50 cm) with normal onset dates of the south-west monsoon as isolines from 1 June (Kerala) to 8 July (west Rajasthan)",
           "India Meteorological Department, Climatological Atlas and normal onset dates (2020)", "Rainfall falls from east to west across the plain and from the coast to the lee of the Western Ghats.")
    notes.append(N("gs1-ig-climate-of-india", "Climate of India: monsoon mechanism, variability and change", "8e336c8b",
     "India's climate is monsoonal: about three-quarters of annual rain falls from June to September, and its uneven spread in space and time governs farming, water and disaster risk.",
     [I11 + ", Chapter 4 (Climate)", "India Meteorological Department, Monsoon FAQ; revised onset and withdrawal dates (2020); long period average (2022)",
      "Ministry of Earth Sciences, Assessment of Climate Change over the Indian Region (2020)", "National Disaster Management Authority, Guidelines for Preparation of Action Plan: Prevention and Management of Heat Wave (2019)"],
     """share | What share of annual rain comes from the south-west monsoon? | About 75 per cent, in June to September. | core
      lpa | What is the long period average of monsoon rainfall? | 87 cm for 1971 to 2020; 96 to 104 per cent of it is 'normal'. | core
      onset | What are the normal onset and withdrawal dates? | Onset over Kerala 1 June; whole country by 8 July; withdrawal from north-west India begins 17 September. | dimensions
      branches | Name the two branches of the monsoon. | The Arabian Sea branch and the Bay of Bengal branch; they meet over the Ganga plain. | dimensions
      break | What is a break in the monsoon? | A dry spell when the trough shifts to the Himalayan foothills; rain there and in Tamil Nadu, none over the plains. | dimensions
      ne | Which region gets most of its rain from the north-east monsoon? | Coastal Tamil Nadu, in October to December; nearly half of the State's annual rain. | dimensions
      warming | How much has India warmed? | About 0.7°C between 1901 and 2018 (Ministry of Earth Sciences, 2020). | value-adds""",
     """Type: Tropical monsoon climate, unified by the seasonal reversal of winds but with large regional contrast.
      Controls: Latitude (Tropic of Cancer), the **Himalaya** as a barrier, distance from the sea, altitude, relief, and upper-air circulation.
      Four seasons (IMD): Cold weather, hot weather, south-west monsoon, retreating monsoon.
      Mechanism: Shift of the **ITCZ** to the Ganga plain; heating of **Tibet**; withdrawal of the westerly jet; **Tropical Easterly Jet**; Mascarene High and Somali jet; ENSO and IOD as modulators.
      Theories: Thermal (Halley, 1686), dynamic or ITCZ shift (Flohn), and the modern jet-stream and coupled ocean-atmosphere view.""",
     """Onset and advance | Burst over Kerala, then two branches | 1 June to 8 July; delay shortens the sowing window
      Spatial spread | Orographic control | Over 250 cm on the Western Ghats and Meghalaya; under 25 cm in west Rajasthan and Ladakh
      Breaks and active spells | Position of the monsoon trough | Long breaks in July or August cause drought even in a 'normal' year
      Hot-weather storms | Local convective rain before the monsoon | Kalbaisakhi in Bengal; mango showers in Kerala; loo in the north
      Winter | Western disturbances; north-east monsoon | Rabi rain in Punjab; snow in the Himalaya; rain on the Coromandel coast
      Variability | Highest where rain is least | Coefficient of variation above 50 per cent in west Rajasthan""",
     """Halley's thermal theory | 1686 | Differential heating of land and sea
      Koeppen's types for India | 1918 | Amw, Aw, As, BShw, BWhw, Cwg, Dfc, E
      National Monsoon Mission | 2012 | Dynamical seasonal and extended-range forecasts
      Revised monsoon dates | 2020 | Onset in Kerala unchanged; withdrawal starts 17 September, not 1 September
      Assessment of Climate Change over the Indian Region | 2020 | Monsoon rain fell about 6 per cent from 1951 to 2015; extremes increased
      NDMA heat-wave guidelines | 2019 | Heat Action Plans at State and city level
      Record year | 2024 | Warmest year for India in IMD's series since 1901
      Mission Mausam | 2024 | ₹2,000 crore for observation and modelling""",
     """Concentration: Most rain falls in about a hundred hours spread over a few weeks; run-off is lost without storage.
      Changing character: Fewer moderate rain days and more very heavy events, especially over central India.
      Heat: Longer and more intense heatwaves in the north-west, centre and east coast; humid heat is rising.
      Agricultural exposure: About half of sown area is rain-fed; onset delay and breaks cut kharif output.
      Regional shifts: Wetter west Rajasthan and Gujarat, drier parts of the North-East and Ganga plain in recent decades.
      Forecast use: Block-level forecasts exist but do not always reach farmers in usable form.""",
     """Done: IMD's two-stage seasonal forecast, block-level agromet advisories and impact-based warnings.
      Done: NAPCC (2008) and State plans; National Innovations in Climate Resilient Agriculture (2011).
      Mission Mausam (2024): Denser radar and upper-air network; better nowcasts of extreme rain.
      NDMA (2019): Heat Action Plans with local thresholds, on the Ahmedabad model of 2013.
      Water: Catch the Rain campaign (2021) and watershed works to store concentrated rainfall.
      Agriculture: Contingency crop plans, short-duration varieties and insurance tied to weather triggers.""",
     "Explain the mechanism of the south-west monsoon and account for the spatial and temporal variability of rainfall in India. (15 marks)",
     """Intro: monsoon as seasonal wind reversal; 75 per cent of rain in four months; average 87 cm.
      Mechanism: ITCZ shift, Tibetan heating, jet withdrawal, easterly jet, cross-equatorial flow; draw the section.
      Spatial variability: two branches; orography (Western Ghats, Meghalaya); rain shadow; decline up the Ganga plain; Thar.
      Temporal variability: onset and withdrawal dates, breaks, depressions; ENSO and IOD between years.
      Change: fewer rain days, more extremes, 0.7°C warming (MoES 2020).
      Consequences: kharif risk, floods and droughts in the same season.
      Conclusion: manage variability through forecasts and storage. For 10 marks: drop the change head.""",
     "The monsoon results from the seasonal shift of pressure and wind systems; relief and the monsoon trough spread its rain unevenly, and warming is making that rain more erratic.",
     """Explain: monsoon mechanism; wants classical and modern factors with a diagram.
      Account for: rainfall distribution or a regional anomaly (Tamil Nadu winter rain, Thar aridity); wants specific causes.
      Discuss: breaks in the monsoon and their effect on agriculture; wants trough position and examples.
      Examine: changing rainfall and temperature patterns; wants MoES 2020 findings.
      Evaluate: heat-wave preparedness; wants NDMA guidelines and gaps.""",
     extra={"core": [mm]},
     pre=("pre-geo-climate-of-india", "Climate of India: monsoon mechanism, seasons and rainfall", "season-wise facts, local winds and IMD terms",
          "Mains: mechanism as explanation of variability; observed change and response")))

    # ---- Demography ----------------------------------------------------------
    d = D(580, 200, "Demographic transition model")
    for i, x in enumerate((20, 155, 290, 425)):
        d.rect(x, 30, 135, 130, fill=LB if i % 2 == 0 else LG)
        d.t(x + 67, 180, f"Stage {i + 1}", 11)
    d.path("M20,55 L155,55 L290,60 C340,65 380,120 425,128 L560,132", stroke=BLUE, w=2.5)
    d.path("M20,62 L155,64 C200,70 240,120 290,130 L425,138 L560,138", stroke=ORG, w=2.5)
    d.t(90, 46, "Birth rate", 11, fill=BLUE).t(240, 148, "Death rate", 11, fill=ORG)
    d.t(290, 98, "widest gap:", 10).t(290, 111, "population explosion", 10)
    d.t(425, 22, "India: late Stage 3", 11, bold=True)
    dt = d.fig("dtm", "Birth-rate and death-rate curves across four stages: both high, then deaths fall first, then births fall, then both low.",
               "Growth is the gap between the curves; it peaks in Stage 2 and closes in Stage 4.")
    notes.append(N("gs1-ig-demography", "Demography of India: transition, dividend and ageing", "c78bf170",
     "India is late in the demographic transition: fertility is at or below replacement nationally, the working-age share is near its peak, and the dividend depends on jobs, skills and health before ageing sets in.",
     ["National Population Policy, 2000", "International Institute for Population Sciences, National Family Health Survey 5 (2019-21)",
      "Office of the Registrar General, Sample Registration System Statistical Report 2023", "UNFPA and IIPS, India Ageing Report 2023; United Nations, World Population Prospects 2024"],
     """dtt | Who proposed demographic transition theory? | Warren Thompson (1929), developed by Frank Notestein (1945): societies move from high birth and death rates to low ones. | core
      tfr | What is replacement-level fertility, and where is India? | A total fertility rate of 2.1; NFHS-5 (2019-21) recorded 2.0 for India. | core
      high | Which States remain above replacement in NFHS-5? | Bihar (3.0), Meghalaya (2.9), Uttar Pradesh (2.4), Jharkhand (2.3) and Manipur (2.2). | dimensions
      npp | What did the National Population Policy, 2000 aim at? | Replacement fertility by 2010 and a stable population by 2045, through voluntary, target-free reproductive health services. | way-forward
      dividend | What is the demographic dividend? | Growth potential when the working-age share rises and the dependency ratio falls; India's window is put at about 2005 to 2055. | dimensions
      ageing | How fast is India ageing? | People aged 60 and above were 8.6 per cent in 2011; the India Ageing Report projects about 20 per cent by 2050. | dimensions
      first | When did India launch its family planning programme? | In 1952, the first national programme of its kind in the world. | value-adds""",
     """Definition: Demography is the statistical study of population: size, structure, distribution and change through births, deaths and migration.
      Theories: **Malthus (1798)**, population outruns food; **demographic transition** (Thompson, Notestein); optimum population.
      India's phases: Stagnant (1901 to 1921), steady growth (1921 to 1951), rapid growth (1951 to 1981), high growth with definite slowing (after 1981).
      Position now: **TFR 2.0** (NFHS-5); late third stage; momentum keeps numbers rising because of a young age structure.
      Policy anchor: **National Population Policy, 2000**; Concurrent List Entry 20A, population control and family planning.""",
     """Fertility | At replacement nationally; wide State gap | Bihar 3.0 against Sikkim 1.1 (NFHS-5)
      Mortality | Infant and maternal deaths falling | Institutional births 89 per cent in NFHS-5
      Age structure | Median age about 28; working-age bulge | Dividend window to about 2055
      Regional divergence | South and west ageing; north and east still young | Internal migration links the two
      Sex ratio | 1,020 females per 1,000 males in NFHS-5; 929 at birth | Son preference persists
      Ageing | Share of elderly doubling by 2050 | Feminisation of old age; pension and care gaps
      World position | Most populous country since 2023 | Projected to peak in the early 2060s at about 1.7 billion (UN, 2024)""",
     """Malthus, Essay on Population | 1798 | Checks on population; critique by later data
      Family planning programme | 1952 | First national programme
      National Population Policy | 1976 | Targets; excesses of the Emergency years discredited coercion
      Cairo Conference (ICPD) | 1994 | Shift to reproductive rights and choice
      National Population Policy | 2000 | Voluntary, target-free approach
      PCPNDT Act | 1994 | Bans sex determination
      NFHS-5 | 2019-21 | TFR 2.0; contraceptive prevalence 67 per cent; unmet need 9 per cent
      India Ageing Report | 2023 | Elderly about 20 per cent by 2050
      World Population Prospects | 2024 | Peak in the early 2060s""",
     """Jobs for the bulge: The dividend turns into a liability without enough productive, formal work; female labour participation is low.
      Human capital: Stunting, learning gaps and skill shortages lower the quality of the workforce.
      Regional imbalance: Fertility differences shift population shares between States, with fiscal and political consequences.
      Ageing before affluence: Southern States face rising old-age dependency with thin pension coverage.
      Son preference: Skewed sex ratio at birth in parts of the north and west.
      Coercion debate: Some States tie benefits or local-body eligibility to a two-child norm; critics cite NFHS data and Cairo principles against it.""",
     """Done: Mission Parivar Vikas (2016) in high-fertility districts; expanded contraceptive basket; Beti Bachao Beti Padhao (2015).
      Done: Skill India, National Education Policy 2020, Ayushman Bharat; Maintenance and Welfare of Parents and Senior Citizens Act, 2007.
      NPP 2000: Meet unmet need, raise age at marriage, keep girls in school; no coercion.
      Economic Survey 2018-19: Plan for ageing: merge schools where child numbers fall, raise retirement age over time.
      India Ageing Report 2023: Community-based elder care, social pension, age-friendly health services.
      Finance Commissions: Weight for demographic performance alongside population in devolution.""",
     "\"India's demographic dividend is a window, not a guarantee.\" Discuss with reference to regional variation in the demographic transition. (15 marks)",
     """Intro: dividend defined; TFR 2.0; median age about 28; draw the transition curves and place India.
      Regional variation: south and west below replacement and ageing; Bihar and Uttar Pradesh still young.
      Opportunity: large workforce, savings, consumption; migration from young to ageing States.
      Conditions: jobs, skills, women's work participation, health and nutrition.
      Risks: jobless growth, ageing before affluence, sex-ratio imbalance.
      Policy: NPP 2000, skilling, health, elder care; avoid coercive norms.
      Conclusion: the window closes around mid-century; investment in people decides the outcome. For 10 marks: merge opportunity and conditions.""",
     "With fertility at replacement and a working-age bulge, India has about three decades to convert numbers into income through jobs, skills and health, before ageing reverses the ratio.",
     """Discuss: demographic dividend and conditions for realising it; wants data, regional contrast, policy.
      Examine: regional variation in fertility and its implications; wants NFHS-5 State figures.
      Critically examine: need for a population control law; wants both positions and the NPP 2000 approach.
      Analyse: challenges of an ageing population; wants numbers, care, pensions.
      Explain: demographic transition theory and India's stage; wants the diagram and evidence.""",
     extra={"core": [dt], "dimensions": [FIG(F("srs", "Sample Registration System 2023", "TFR 1.9; crude birth rate 18.4; crude death rate 6.4; infant mortality rate 25", "2025-09-03", "Office of the Registrar General of India"),
                                              F("wpp", "India's population, mid-2024", "About 1.45 billion", "2024-07-11", "United Nations, World Population Prospects 2024"))]},
     pre=("pre-eco-population-and-demography", "Population: Census facts, vital rates and demographic transition", "indicator definitions and the latest SRS values",
          "Mains: transition, dividend, ageing and the coercion debate"),
     contested="Population-control law and two-child norms: both positions stated."))

    # ---- Drainage system of India ---------------------------------------------
    visual("gs1-ig-drainage-system-of-india", "dimensions", "map", "River basins of India: Indus, Ganga, Brahmaputra, Mahanadi, Godavari, Krishna, Cauvery, Narmada and Tapi, with the main water divides (Aravalli-Delhi ridge, Western Ghats, Vindhya-Satpura) and the east-flowing and west-flowing groups in two colours",
           "Central Water Commission and ISRO, River Basin Atlas of India (2012)", "Most peninsular rivers flow east from the Western Ghats; the Narmada and Tapi flow west in rift troughs.")
    notes.append(N("gs1-ig-drainage-system-of-india", "Drainage system of India: Himalayan and peninsular rivers and their management", "e8b0714d",
     "Himalayan rivers are young, perennial and flood-prone; peninsular rivers are old, seasonal and stable. That contrast underlies India's floods, water disputes, pollution and the river-linking debate.",
     [I11 + ", Chapter 3 (Drainage System)", "Central Water Commission and ISRO, River Basin Atlas of India (2012)",
      "Constitution of India, Article 262; Inter-State River Water Disputes Act, 1956; River Boards Act, 1956", "National Water Development Agency, National Perspective Plan (1980)"],
     """contrast | Give three contrasts between Himalayan and peninsular rivers. | Himalayan: antecedent, perennial (snow and rain), long with gorges and shifting courses. Peninsular: consequent, rain-fed and seasonal, in shallow fixed valleys. | core
      west | Which large peninsular rivers flow west, and why? | The Narmada and Tapi, in rift valleys between the Vindhya and Satpura; they form estuaries, not deltas. | dimensions
      ganga | How large is the Ganga basin? | About 26 per cent of India's area, the largest basin, home to over 40 per cent of the population. | dimensions
      a262 | What does Article 262 provide? | Parliament may provide for adjudication of inter-State river disputes and bar the jurisdiction of courts. | core
      ilr | How many links does the National Perspective Plan propose? | Thirty: 14 Himalayan and 16 peninsular; Ken-Betwa is the first under implementation. | value-adds
      flood | How much of India is flood-prone? | About 40 million hectares (Rashtriya Barh Ayog, 1980). | issues
      nw | How many national waterways are declared? | 111, under the National Waterways Act, 2016; National Waterway 1 runs from Prayagraj to Haldia. | value-adds""",
     """Two systems: **Himalayan** (Indus, Ganga, Brahmaputra) and **Peninsular** (east-flowing Mahanadi, Godavari, Krishna, Cauvery; west-flowing Narmada, Tapi).
      Water divides: Delhi ridge and Aravalli between the Indus and Ganga; the **Western Ghats**, the main peninsular divide.
      Evolution: Himalayan rivers predate the ranges (antecedent) and cut gorges; peninsular drainage reflects the eastward tilt of the old block.
      Patterns: Dendritic (Ganga plain), trellis (folded hills), radial (Amarkantak), centripetal (Loktak).
      Law: Water is a **State subject** (List II, Entry 17), subject to Union power over inter-State rivers (List I, Entry 56) and **Article 262**.""",
     """Regime | Himalayan rivers peak in summer and monsoon; peninsular rivers shrink after October | Hydropower and irrigation need storage in the peninsula
      Floods | Aggrading, shifting channels in the plains | Kosi ('sorrow of Bihar') shifted over 100 km in two centuries; Brahmaputra in Assam
      Deltas and estuaries | East coast deltas; west coast estuaries | Sundarbans, Godavari-Krishna deltas; Narmada estuary
      Inter-State disputes | Peninsular rivers are fully allocated | Cauvery (Supreme Court, 2018), Krishna, Mahadayi, Ravi-Beas
      Transboundary | Upper or lower riparian by basin | Indus Waters Treaty, 1960; Ganga Treaty, 1996; no treaty on the Brahmaputra
      Pollution | Sewage and industrial load in middle reaches | CPCB (2022) lists 311 polluted stretches on 279 rivers""",
     """Rashtriya Barh Ayog | 1980 | 40 million hectares flood-prone
      National Perspective Plan | 1980 | Inter-basin transfer; National Water Development Agency set up in 1982
      Ganga Action Plan | 1985 | First river-cleaning programme
      Cauvery judgment | 2018 | Drinking water first; river is a national asset
      Namami Gange | 2014 | Integrated mission; sewage treatment, riverfront, biodiversity
      National Waterways Act | 2016 | 111 waterways
      Dam Safety Act | 2021 | National and State dam safety bodies
      Ken-Betwa Link | 2021 | Cabinet approval; first project of the Perspective Plan
      Mihir Shah Committee | 2016 | River-basin approach; a National Water Commission""",
     """Flood-drought duality: North-eastern and Ganga basins flood while peninsular basins run short in the same year.
      Sediment and embankments: Embankments raise river beds and worsen breaches, as on the Kosi in 2008.
      Slow tribunals: Awards take decades and are contested; no permanent mechanism exists.
      Pollution and low flow: Abstraction leaves too little water to dilute waste; environmental flows are not secured.
      River-linking concerns: Critics cite displacement, forest loss and doubtful surplus; supporters cite flood moderation and irrigation.
      Data secrecy: Hydrological data of Himalayan rivers is classified, limiting basin planning.""",
     """Done: Namami Gange; National River Conservation Plan; flood forecasting by the Central Water Commission at over 300 stations.
      Done: Jal Marg Vikas on National Waterway 1; Ken-Betwa Link under construction.
      Inter-State River Water Disputes (Amendment) Bill, 2019: A single permanent tribunal with fixed timelines; pending.
      Mihir Shah Committee (2016): Manage by river basin; merge surface and groundwater agencies.
      Flood management: Floodplain zoning, wetland storage and embankment review in place of structural works alone.
      Draft River Basin Management Bill (2018): Basin authorities for inter-State rivers.""",
     "Compare the Himalayan and peninsular river systems. Critically examine the proposal to link them. (15 marks)",
     """Intro: two systems defined by origin and regime.
      Comparison (table): origin, regime, course, valley, basin size, deltas, navigability.
      Why link: 'surplus' Ganga-Brahmaputra and 'deficit' peninsula; National Perspective Plan of 1980 with 30 links.
      For: irrigation of about 35 million hectares, flood moderation, hydropower, navigation (NWDA).
      Against: cost, displacement, forests (Panna in Ken-Betwa), changing monsoon patterns, inter-State and neighbour consent.
      Alternatives: demand management, local storage, intra-basin efficiency (Mihir Shah).
      Conclusion: proceed link by link on hydrological and ecological evidence. For 10 marks: comparison table plus for and against in two lines each.""",
     "Himalayan and peninsular rivers differ in age, regime and behaviour; linking them promises irrigation and flood relief but carries ecological, social and federal costs that require case-by-case appraisal.",
     """Compare: Himalayan and peninsular rivers; wants a table and a sketch map.
      Critically examine: interlinking of rivers; wants benefits claimed, objections, alternatives.
      Account for: west-flowing rivers forming estuaries, or the shifting Kosi; wants structure and sediment.
      Discuss: inter-State river disputes and their resolution; wants Article 262, the 1956 Act, tribunal delays.
      Evaluate: river-cleaning programmes; wants Ganga Action Plan against Namami Gange.""",
     pre=("pre-geo-drainage-system-of-india", "Drainage system of India: Himalayan and peninsular rivers", "river lengths, tributaries and origins",
          "Mains: contrast as cause of floods, disputes and the linking debate"),
     contested="River interlinking and inter-State water sharing: claims of both sides stated."))

    # ---- Global physical-geography case studies --------------------------------
    cs = chain("frame", "Case-study frame", [("Driver", "diversion, warming"), ("Change in feature", "area, volume, timing"), ("Effects", "ecology, livelihoods"), ("Response", "law, restoration")],
               "Four boxes in sequence: driver, change in the feature, effects and response, with a feedback arrow from response to driver.",
               "Use the same four heads for every case study; the response should act on the driver.", loop="response must act on the driver")
    notes.append(N("gs1-ig-global-physical-geography-case-studies", "Changing geographical features: world and Indian case studies", "a236b22c",
     "Water bodies, ice caps, coasts and forests are changing within a lifetime; each case shows a driver, a measurable change and effects on people, which is how the GS1 syllabus asks it.",
     ["UPSC Civil Services Mains syllabus, General Studies I: changes in critical geographical features (including water bodies and ice-caps) and in flora and fauna and the effects of such changes",
      "IPCC Sixth Assessment Report (2021-23) and Special Report on the Ocean and Cryosphere (2019)", "International Centre for Integrated Mountain Development, Water, Ice, Society and Ecosystems in the Hindu Kush Himalaya (2023)",
      "United Nations Environment Programme, The Future of the Aral Sea Lies in Transboundary Co-operation (2014)"],
     """aral | Why did the Aral Sea shrink? | From the 1960s the Amu Darya and Syr Darya were diverted to irrigate cotton; the lake lost about 90 per cent of its volume. | dimensions
      chad | What has happened to Lake Chad? | Its area fell by about 90 per cent from the 1960s through drought and irrigation withdrawals; four countries share it. | dimensions
      arctic | How fast is Arctic summer sea ice declining? | September extent has fallen by about 13 per cent per decade against the 1981 to 2010 average. | dimensions
      hkh | What did ICIMOD report in 2023 on Himalayan glaciers? | Ice loss in 2011 to 2020 was 65 per cent faster than in the previous decade; up to 80 per cent of volume could go by 2100 under high warming. | dimensions
      sea | How much has global mean sea level risen? | About 0.20 m between 1901 and 2018; the rate has more than doubled, to 3.7 mm a year in 2006 to 2018 (IPCC AR6). | value-adds
      wall | What is the Great Green Wall? | An African Union initiative (2007) to restore a belt of degraded land across the Sahel from Senegal to Djibouti. | way-forward
      kokaral | Which measure revived the North Aral Sea? | The Kok-Aral dam in Kazakhstan (2005), which raised the level and brought back fisheries. | way-forward""",
     """Syllabus line: 'Changes in critical geographical features (including water bodies and ice-caps) and in flora and fauna and the effects of such changes.'
      Two kinds of driver: **Direct human action** (diversion, drainage, deforestation, mining) and **climate change**; most cases combine both.
      How to write a case: Location, driver, measured change, effects (ecological, economic, social), response.
      Scale: Local change can have regional effects (dust, migration, conflict) and global ones (sea level, carbon release).
      Indian cases to pair: Himalayan glaciers, Sundarbans islands, Loktak and Wular lakes, Chilika, Majuli.""",
     """Aral Sea, Central Asia | River diversion for cotton since the 1960s | Salt and dust storms, lost fishery, harsher local climate
      Lake Chad, Sahel | Drought and irrigation | Livelihood loss, displacement and conflict in the basin
      Arctic sea ice and Greenland | Warming two to four times the global rate | New sea routes; sea-level rise; less reflected sunlight
      Hindu Kush Himalaya glaciers | Warming; black carbon | More glacial lakes, then falling dry-season flow for major rivers
      Great Barrier Reef | Marine heatwaves | Mass bleaching in 2016, 2017, 2020, 2022 and 2024
      Amazon forest | Clearing for cattle and soy; drought and fire | Lower rainfall recycling; risk of dieback to savanna
      Sundarbans and atoll States | Sea-level rise, subsidence, cyclones | Ghoramara shrinking, Lohachara submerged; Maldives and Tuvalu at risk""",
     """Aral Sea diversion | 1960s | Textbook case of a human-made ecological disaster
      UN Convention to Combat Desertification | 1994 | Legal frame for Sahel-type degradation
      Kok-Aral dam | 2005 | Partial recovery is possible with targeted works
      Great Green Wall | 2007 | Restoration across eleven Sahel countries
      IPCC ocean and cryosphere report | 2019 | Glaciers, ice sheets and sea level
      IPCC AR6 | 2021 | Sea level up 0.20 m since 1901; some changes irreversible for centuries
      ICIMOD assessment | 2023 | Hindu Kush Himalaya ice loss accelerating
      Chilika Lake | 2000 | New mouth cut; removed from the Montreux Record in 2002""",
     """Irreversibility: Ice sheets, coral reefs and extinct species do not return on human time scales.
      Transboundary cause and effect: Those who divert or emit are often not those who suffer; cooperation is weak.
      Livelihood collapse: Fishing, herding and delta farming communities lose their base and migrate.
      Feedbacks: Less ice and forest means more warming, which speeds the change.
      Displacement without status: People displaced by environmental change have no protection under the 1951 Refugee Convention.""",
     """Done: National Mission for Sustaining the Himalayan Ecosystem (2010); glacier monitoring by ISRO and the Geological Survey of India.
      Done: Chilika restoration; MISHTI mangrove programme (2023); India's pledge to restore 26 million hectares of degraded land by 2030.
      Kok-Aral model: Targeted engineering plus basin water-sharing can recover part of a lost water body.
      Paris Agreement (2015): Limit warming to slow ice and reef loss; loss and damage fund agreed in 2022.
      UNCCD: Land degradation neutrality by 2030; the Great Green Wall as a regional effort.
      Basin institutions: Joint commissions for shared lakes and rivers, with agreed minimum flows.""",
     "\"Changes in critical geographical features are increasingly driven by human action.\" Illustrate with examples of water bodies and ice caps, and discuss their effects. (15 marks)",
     """Intro: quote the syllabus line; features now change within decades; give the four-head frame.
      Water bodies: Aral Sea (diversion), Lake Chad (drought and withdrawal); Indian parallel in Loktak or Wular.
      Ice: Arctic sea ice, Greenland, Hindu Kush Himalaya glaciers (ICIMOD 2023).
      Effects: local climate and dust, sea level (0.20 m since 1901), river flow, fisheries, migration and conflict.
      Flora and fauna: coral bleaching, range shifts, Amazon dieback risk.
      Response: Kok-Aral, Chilika, Great Green Wall, Paris Agreement; limits of restoration.
      Conclusion: act on drivers, not only symptoms. For 10 marks: two water bodies, one ice case, three effects.""",
     "From the Aral Sea to Himalayan glaciers, diversion and warming are altering geographical features within decades, with effects on water, livelihoods and security that only action on the drivers can limit.",
     """Illustrate: human-induced change in a geographical feature; wants named case, driver, effect.
      Discuss: effects of melting ice caps and glaciers; wants sea level, rivers, routes, feedbacks.
      Examine: shrinking of inland water bodies; wants Aral, Chad and an Indian lake compared.
      Analyse: effects of such changes on flora and fauna; wants coral, polar and mountain species.
      Suggest measures: restoring degraded features; wants cases where recovery worked and why.""",
     dim_cols="Feature | Driver | Effects", extra={"core": [cs]}))

    # ---- Industry and industrial geography --------------------------------------
    visual("gs1-ig-industry-and-industrial-geography", "dimensions", "map", "Eight major industrial regions of India (Mumbai-Pune, Hugli, Bengaluru-Tamil Nadu, Gujarat, Chotanagpur, Visakhapatnam-Guntur, Gurugram-Delhi-Meerut, Kollam-Thiruvananthapuram), the integrated steel plants, and the Delhi-Mumbai and Amritsar-Kolkata industrial corridors",
           "Department for Promotion of Industry and Internal Trade; National Industrial Corridor Development Corporation", "Old regions grew around ports and minerals; new growth follows corridors and metropolitan markets.")
    notes.append(N("gs1-ig-industry-and-industrial-geography", "Industry in India: industrial regions, major industries and regional imbalance", "da722bcf",
     "Indian industry is clustered in eight regions shaped by ports, minerals and policy; manufacturing has stayed near one-sixth of output, and its spread across States remains uneven.",
     [E12 + ", Chapter 8 (Manufacturing Industries)", "Industrial Policy Resolution, 1956; Statement on Industrial Policy, 1991", "National Manufacturing Policy, 2011; National Steel Policy, 2017",
      "Ministry of Statistics and Programme Implementation, Annual Survey of Industries"],
     """regions | Name the eight major industrial regions. | Mumbai-Pune, Hugli, Bengaluru-Tamil Nadu, Gujarat, Chotanagpur, Visakhapatnam-Guntur, Gurugram-Delhi-Meerut and Kollam-Thiruvananthapuram. | core
      tisco | Where and when was India's first modern steel plant set up? | TISCO at Jamshedpur, 1907, near Jharia coal, Noamundi and Gurumahisani ore and the Subarnarekha. | dimensions
      plan2 | Which public steel plants came up in the Second Plan? | Bhilai (Soviet aid), Rourkela (German) and Durgapur (British); Bokaro followed with Soviet aid. | value-adds
      cotton | Where did the cotton mill industry begin? | Mumbai, 1854; port, humid climate, Parsi capital and cotton from the Deccan hinterland. | dimensions
      jute | Why is jute concentrated on the Hugli? | Raw jute from the delta, cheap water transport, Kolkata port, and labour from Bihar and Odisha. | dimensions
      share | What is manufacturing's share in gross value added? | About 17 per cent, against the 25 per cent target of the National Manufacturing Policy, 2011. | issues
      msme | Why do MSMEs matter? | They contribute about 30 per cent of GDP and about 45 per cent of exports, and are the largest employer after agriculture. | dimensions""",
     """Classification: By raw material (agro-based, mineral-based), by ownership (public, private, joint, cooperative), by size (large, MSME).
      Policy phases: **1956** Resolution, public sector on the commanding heights; **1991**, de-licensing and liberalisation; since 2014, Make in India and incentive schemes.
      Industrial regions: **Eight major regions**, plus minor regions and districts, identified by workers, power use and output.
      Location logic: Colonial ports (Mumbai, Kolkata, Chennai), then mineral belt steel, then market and skill-led clusters.
      Present structure: Services lead output; manufacturing is about **17 per cent** of gross value added.""",
     """Iron and steel | Coal-ore-limestone triangle; now ports | Jamshedpur, Bhilai, Rourkela, Bokaro; Visakhapatnam, Hazira | Second-largest producer of crude steel
      Cotton textile | Raw cotton, port, market; mills and powerlooms dispersed | Mumbai, Ahmedabad, Coimbatore, Bhiwandi | Largest industrial employer
      Jute | Delta raw material; Hugli banks | Kolkata belt | Competes with synthetics; Jute Packaging Materials Act, 1987
      Sugar | Cane loses weight and sucrose quickly | Uttar Pradesh, Maharashtra, Karnataka | Shift to the south; ethanol blending
      Petrochemicals and pharma | Refineries at ports; skill clusters | Jamnagar, Vadodara; Hyderabad, Baddi | 'Pharmacy of the world' for generics
      Automobiles and electronics | Market, suppliers, ports | Chennai, Pune, Gurugram-Manesar; Noida, Sriperumbudur | Mobile phone assembly under PLI
      Information technology | Skilled labour, institutes, policy | Bengaluru, Hyderabad, Pune, NCR | Footloose; export-led""",
     """TISCO, Jamshedpur | 1907 | Private enterprise in the mineral belt
      Industrial Policy Resolution | 1956 | Public-sector steel towns; regional dispersal aim
      Freight Equalisation Policy | 1952 to 1993 | Removed the east's cost advantage
      New Industrial Policy | 1991 | End of licensing for most industries
      Special Economic Zones Act | 2005 | Export enclaves
      National Manufacturing Policy | 2011 | 25 per cent share and 100 million jobs
      Make in India | 2014 | Investment facilitation in 25 sectors
      Production Linked Incentive | 2020 | 14 sectors; electronics and pharma lead
      National Manufacturing Mission | 2025 | Announced in the Union Budget 2025-26""",
     """Regional concentration: Maharashtra, Gujarat, Tamil Nadu and Karnataka dominate factory output; the east and North-East lag.
      Stagnant share: Manufacturing's share of output has stayed in the mid-teens for three decades.
      Small scale: Most units are tiny and informal; they lack credit, technology and scale.
      Input costs: Power, logistics and land cost more than in competing Asian economies.
      Sick traditional industries: Jute and old textile mills face obsolete machinery and substitution.
      Environment: Clusters such as Vapi, Ankleshwar and Singrauli have figured among critically polluted areas.""",
     """Done: Industrial corridors and twelve new industrial smart cities (2024); PM MITRA textile parks; PLI; GST (2017).
      Done: Insolvency and Bankruptcy Code, 2016; MSME definition by investment and turnover (2020); Udyam registration.
      National Manufacturing Policy (2011): National Investment and Manufacturing Zones with simpler land and labour compliance.
      National Steel Policy (2017): 300 million tonnes of capacity by 2030-31; coastal and green steel.
      Balanced growth: Incentives for the North-East (UNNATI, 2024) and for clusters in tier-2 cities.
      Cleaner production: Zero liquid discharge, common effluent plants and a move from linear to circular use of materials.""",
     "Examine the factors behind the concentration of industries in a few regions of India. What steps have been taken to spread industrial growth? (15 marks)",
     """Intro: eight major regions; a handful of States hold most factory output.
      Historical factors: colonial ports and railways (Mumbai, Kolkata, Chennai); mineral belt steel after 1907 and 1956.
      Economic factors: agglomeration, markets, skilled labour, finance, power and logistics.
      Policy factors: freight equalisation hurt the east; liberalisation favoured coastal and metropolitan States.
      Consequences: migration, congestion, pollution in clusters; job scarcity in lagging States.
      Steps: corridors, industrial smart cities, PLI, PM MITRA, North-East schemes, Gati Shakti.
      Conclusion: infrastructure and governance in lagging regions, not incentives alone, will spread industry. For 10 marks: factors in four bullets, steps in three.""",
     "History, agglomeration and policy concentrated Indian industry in a few port and metropolitan regions; corridors and incentive schemes aim to widen the base, and their success depends on infrastructure in lagging States.",
     """Examine: causes of industrial concentration and regional imbalance; wants historical, economic and policy factors.
      Account for: location of a named industry (steel, cotton, jute, sugar); wants raw material, market, transport.
      Discuss: problems of traditional industries such as jute or sugar; wants causes and remedies.
      Evaluate: industrial corridors or PLI as tools for manufacturing growth; wants aims and evidence so far.
      Analyse: why manufacturing's share has stagnated; wants scale, costs, skills, trade.""",
     dim_cols="Industry | Location factors | Centres | Note",
     pre=("pre-geo-manufacturing-industries", "Manufacturing industries: location factors, steel plants and industrial regions", "plant locations and region lists",
          "Mains: causes of concentration, problems of each industry, dispersal policy")))
    return notes
