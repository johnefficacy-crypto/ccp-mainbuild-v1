"""MAINS-GS1-GEO part 5: India physical, human and economic geography, static units M to W (7 notes)."""
from part0_common import *


def build():
    notes = []

    # ---- Migration and settlements -------------------------------------------
    d = D(580, 150, "Lee's push-pull model")
    d.box(20, 40, 150, 70, "Origin", "push: few jobs, drought", fill=LO)
    d.box(410, 40, 150, 70, "Destination", "pull: wages, services", fill=LB)
    d.arr(172, 75, 408, 75, GREY, w=2)
    d.rect(255, 50, 70, 50, fill=LG, stroke=GREY).t(290, 72, "Intervening", 10).t(290, 85, "obstacles", 10)
    d.t(290, 28, "distance, cost, language, laws", 10, fill=GREY)
    d.path("M485,112 L485,135 L95,135 L95,114", dash=True, arrow=GREY).t(290, 147, "remittances and return migration", 10, fill=GREY)
    lee = d.fig("lee", "Origin box with push factors and destination box with pull factors joined by an arrow that crosses a block of intervening obstacles; a dashed arrow returns remittances.",
                "Lee (1966): migration is the net result of pushes, pulls and obstacles in between; remittances flow back.")
    notes.append(N("gs1-ig-migration-and-settlements", "Migration and settlements: streams, causes, consequences and settlement types", "93668a0a",
     "Migration in India is mostly short-distance and female for marriage, but work-led male movement to cities drives urban growth; migrants remain poorly counted and weakly covered by portable entitlements.",
     [E12 + ", Chapter 2 (Migration: Types, Causes and Consequences) and Chapter 4 (Human Settlements)", "Census of India 2011, D-Series migration tables",
      "Ministry of Housing and Urban Affairs, Report of the Working Group on Migration (2017)", "Ministry of Statistics and Programme Implementation, Migration in India 2020-21 (PLFS)"],
     """count | How many migrants did Census 2011 record? | 45.6 crore by place of last residence, about 37 per cent of the population. | core
      reason | What are the main reasons for migration by sex? | Marriage for women (about two-thirds of female migrants); work and employment for men. | core
      stream | Which of the four streams is largest? | Rural to rural; rural to urban is the most significant for male workers and for city growth. | dimensions
      lee | What does Lee's model say? | Migration results from push factors at origin, pull factors at destination, intervening obstacles and personal factors (1966). | core
      town | How does the census define a census town? | Population of at least 5,000, at least 75 per cent of male main workers outside agriculture, and density of at least 400 per sq km. | dimensions
      rural | Name the four types of rural settlement. | Clustered, semi-clustered (fragmented), hamleted and dispersed. | dimensions
      onorc | What does One Nation One Ration Card do? | Lets a beneficiary draw subsidised foodgrain from any fair price shop in the country; all States joined by 2022. | way-forward""",
     """Definitions: Census counts a migrant by **place of birth** or **place of last residence**; flows are intra-State or inter-State, and rural or urban at each end.
      Theories: **Ravenstein's laws (1885)**: most moves are short-distance, by steps, with a counter-stream; **Lee (1966)**; Todaro's expected-income model.
      Scale: **45.6 crore** migrants in 2011; PLFS 2020-21 puts the migration rate at 28.9 per cent.
      Settlements: Rural (primary activities; four types) and urban (statutory towns and census towns; classes I to VI by size).
      Constitutional anchor: **Article 19(1)(d) and (e)**: free movement and residence anywhere in India.""",
     """Streams | Rural-rural, rural-urban, urban-urban, urban-rural | Women dominate rural-rural; men dominate rural-urban
      Corridors | From Uttar Pradesh, Bihar, Odisha to Maharashtra, Delhi, Gujarat, Kerala | Railway-data estimate of about 9 million inter-State movers a year (Economic Survey 2016-17)
      Economic effects | Remittances; labour for construction and industry | India is the largest recipient of international remittances
      Social effects | 'Left-behind' women and elderly; new ideas flow back | Feminisation of agriculture in source regions
      Rural settlement types | Shaped by water, relief, security, caste | Clustered in the Ganga plain; dispersed in Meghalaya and the Himalaya
      Urban system | Size classes; million-plus cities | 53 million-plus urban agglomerations in 2011; three above 10 million
      Models | Central place (Christaller, 1933); primate city (Jefferson, 1939) | Kolkata's primacy in the east; even hierarchy in the south""",
     """Ravenstein's laws | 1885 | Distance decay; step migration
      Inter-State Migrant Workmen Act | 1979 | Registration and allowances; now part of the OSH Code, 2020
      Census migration tables | 2011 | 45.6 crore migrants
      Economic Survey | 2016-17 | Mobility is higher than census figures suggest
      Working Group on Migration | 2017 | Portability of benefits; migrant-inclusive city planning
      One Nation One Ration Card | 2019 | Food security made portable
      Lockdown return migration | 2020 | Exposed lack of records, housing and social security
      e-Shram portal | 2021 | National database of unorganised workers
      Shyama Prasad Mukherji Rurban Mission | 2016 | Urban amenities in village clusters""",
     """Invisible workers: Seasonal and circular migrants are missed by the census and by welfare lists.
      Portability gaps: Housing, health, schooling and voting are tied to the home address.
      Working conditions: Contractor-led recruitment, wage theft and unsafe sites in construction and brick kilns.
      Source-area effects: Loss of young workers; dependence on remittances.
      Local preference: Some States reserve private jobs for locals, citing unemployment; opponents cite Article 19 and a single labour market. The Punjab and Haryana High Court struck down Haryana's law in 2023.
      Unplanned settlements: Slums and census towns grow without services or municipal status.""",
     """Done: One Nation One Ration Card; e-Shram; Affordable Rental Housing Complexes (2020); four labour codes with a wider definition of migrant worker.
      Done: Rurban Mission and PM Gram Sadak Yojana to build amenities and connectivity at source.
      Working Group (2017): Remove domicile conditions for benefits; rental housing; migrant helplines.
      NITI Aayog draft policy on migrant labour (2021): Rights-based approach; inter-State coordination.
      Election Commission: Remote voting for domestic migrants, proposed in 2022 and under consultation.
      Planning: Count seasonal migrants in Census 2027; regional plans that link villages, census towns and cities.""",
     "Discuss the causes and consequences of rural-to-urban migration in India. How can the vulnerabilities of migrant workers be reduced? (15 marks)",
     """Intro: 45.6 crore migrants (2011); work-led male movement to cities; draw Lee's model.
      Causes: push (small holdings, drought, low wages), pull (jobs, services), networks; corridors from north and east to west and south.
      Consequences at destination: labour supply, urban growth; slums and pressure on services.
      Consequences at source: remittances, changed gender roles, ageing villages.
      Vulnerabilities: no portable entitlements, informal work, housing; shown in 2020.
      Measures: ONORC, e-Shram, rental housing, labour codes; Working Group 2017 recommendations.
      Conclusion: treat mobility as a right and a development strategy. For 10 marks: causes and consequences in a table, three measures.""",
     "Rural-urban migration moves labour to where it is productive and sends income home; making entitlements portable and cities inclusive turns it from distress into opportunity.",
     """Discuss: causes and consequences of internal migration; wants push-pull, streams, data.
      Examine: vulnerabilities of migrant workers; wants portability, housing, labour protection.
      Critically examine: local reservation in private jobs; wants both sides and the constitutional position.
      Describe: types and patterns of rural settlements; wants physical and cultural factors with regions.
      Analyse: growth of census towns and urban sprawl; wants definition and governance gap.""",
     extra={"core": [lee]},
     pre=("pre-eco-population-and-demography", "Population: Census facts, vital rates and demographic transition", "census definitions and headline numbers",
          "Mains: streams, consequences at both ends, migrant vulnerability, settlement types"),
     contested="Local reservation in private jobs and 'sons of the soil' claims: both positions and the court ruling stated."))

    # ---- Mineral and energy resources -------------------------------------------
    visual("gs1-ig-mineral-and-energy-resources", "dimensions", "map", "Mineral belts of India: north-eastern plateau (Chotanagpur-Odisha: coal, iron ore, bauxite, mica), south-western plateau (Karnataka-Goa: iron ore, manganese), north-western belt (Rajasthan-Gujarat: copper, zinc, petroleum), with major coalfields, oilfields, and uranium sites at Jaduguda and Tummalapalle",
           "Geological Survey of India; Indian Bureau of Mines, Indian Minerals Yearbook", "Metallic minerals and coal lie in the old peninsular plateau; oil and gas in the young sedimentary basins of the margins.")
    notes.append(N("gs1-ig-mineral-and-energy-resources", "Mineral and energy resources of India: distribution, issues and transition", "607ade39",
     "India's minerals and coal are concentrated in the forested, tribal plateau of the east, while oil and gas are largely imported; energy security now rests on domestic coal, fast renewable growth and critical minerals.",
     [E12 + ", Chapter 7 (Mineral and Energy Resources)", "Mines and Minerals (Development and Regulation) Act, 1957, as amended in 2015, 2021 and 2023",
      "Indian Bureau of Mines, Indian Minerals Yearbook; Ministry of Coal and Central Electricity Authority statistics", "National Mineral Policy, 2019; Ministry of Mines, Critical Minerals for India (2023)"],
     """belts | Name the three main mineral belts. | North-eastern plateau (Chotanagpur-Odisha-Chhattisgarh), south-western plateau (Karnataka-Goa-Tamil Nadu), and north-western belt (Rajasthan-Gujarat). | core
      coal | Where is most of India's coal? | In Gondwana fields of Jharkhand, Odisha, Chhattisgarh, West Bengal and Madhya Pradesh; Tertiary coal in the North-East; lignite at Neyveli. | dimensions
      oil | Name the main oil-producing areas. | Mumbai High offshore, Gujarat (Ankleshwar), Assam (Digboi, Naharkatiya), Rajasthan (Barmer) and the Krishna-Godavari basin. | dimensions
      nuclear | Where are uranium and thorium found? | Uranium at Jaduguda (Jharkhand) and Tummalapalle (Andhra Pradesh); thorium in monazite sands of Kerala, Tamil Nadu and Odisha. | dimensions
      dmf | What is the District Mineral Foundation? | A trust in each mining district, funded by a share of royalty under the 2015 amendment, for the benefit of affected people and areas. | way-forward
      royalty | What did the Supreme Court hold on mineral royalty in 2024? | Royalty is not a tax; States have power to tax mineral rights and mineral-bearing land (Mineral Area Development Authority v. SAIL, nine judges). | value-adds
      target | What are India's 2030 energy pledges? | 500 GW of non-fossil capacity and 50 per cent of installed power capacity from non-fossil sources. | way-forward""",
     """Geological rule: Metallic minerals in old crystalline (Dharwar) rocks; coal in **Gondwana** basins; petroleum in **Tertiary** sedimentary basins.
      Ownership: Minerals vest in the States on land; the Union regulates through the **MMDR Act, 1957** (List I, Entry 54); offshore minerals are with the Union.
      Allocation: **Auction** of mineral blocks since the 2015 amendment; commercial coal mining opened in 2020.
      Energy mix: Coal supplies about three-quarters of electricity generated, though non-fossil sources are now about half of installed capacity.
      Classification: Conventional (coal, oil, gas, nuclear) and non-conventional (solar, wind, hydro, biomass, tidal, geothermal).""",
     """Iron ore | Hematite in the plateau shields | Odisha, Chhattisgarh, Karnataka, Jharkhand, Goa
      Bauxite and manganese | Lateritic cappings; Dharwar rocks | Odisha (Koraput, Kalahandi); Madhya Pradesh, Maharashtra
      Copper, lead, zinc | Aravalli belt and Singhbhum | Khetri, Zawar (Rajasthan); Malanjkhand (Madhya Pradesh)
      Coal | Damodar, Son, Mahanadi, Godavari valleys | Jharia, Raniganj, Korba, Talcher, Singareni
      Oil and gas | Offshore and marginal basins | Mumbai High, Cambay, Upper Assam, Barmer, Krishna-Godavari
      Nuclear minerals | Uranium mines; beach sands for thorium | Three-stage programme designed around thorium
      Renewables | Sun in the west and south; wind on coasts and plateaus | Rajasthan and Gujarat solar parks; Tamil Nadu wind""",
     """MMDR Act | 1957 | Central law for mining leases
      Samatha judgment | 1997 | Limits on leasing tribal land in Scheduled Areas to private miners
      MMDR Amendment | 2015 | Auctions; District Mineral Foundation; exploration trust
      National Mineral Policy | 2019 | Inter-generational equity; exclusive mining zones
      Commercial coal mining | 2020 | End of captive-use restriction
      MMDR Amendment | 2023 | Exploration licence; Union auctions critical-mineral blocks
      Critical minerals list | 2023 | Thirty minerals
      Royalty judgment | 2024 | States may tax mineral rights
      National Critical Mineral Mission | 2025 | Exploration, overseas assets, recycling""",
     """Overlap with forests and tribes: The richest belts are Fifth Schedule areas with dense forest; displacement and consent are recurring disputes.
      Import dependence: Most crude oil, half of natural gas, coking coal and nearly all lithium and cobalt are imported.
      Coal lock-in: Power demand keeps coal central even as its emissions and local pollution rise.
      Under-exploration: Deep-seated and critical minerals are barely surveyed.
      Illegal mining: Loss of revenue and ecological damage, recorded by the Shah Commission in Odisha and Goa.
      Renewable siting: Sun and wind are far from demand centres; transmission, storage and land are constraints.""",
     """Done: Auctions and DMF with PM Khanij Kshetra Kalyan Yojana; star rating of mines; coal gasification targets.
      Done: Rapid solar and wind additions; green hydrogen mission (2023); nuclear target of 100 GW by 2047.
      National Mineral Policy (2019): Mine with a long-term view; mining tenement registry; sustainable development framework.
      Critical minerals committee (2023): Domestic exploration, overseas acquisition through KABIL, and recycling.
      PESA and Forest Rights Act: Gram sabha consent and recognition of rights before diversion of land.
      Just transition: Plan for workers and revenues of coal districts as older mines close (NITI Aayog task force).""",
     "\"India's mineral wealth lies beneath its forests and its tribal population.\" Discuss the distribution of mineral resources and the challenges of exploiting them. (15 marks)",
     """Intro: minerals tied to old peninsular rocks; three belts; the Union regulates, States own.
      Distribution: iron ore, bauxite, coal in Odisha, Jharkhand, Chhattisgarh; south-western and north-western belts; oil at the margins.
      The overlap: Fifth Schedule areas, dense forest, river catchments; Niyamgiri and Hasdeo Arand as cases.
      Challenges: displacement and consent, forest loss, pollution, illegal mining, low local benefit.
      Legal frame: MMDR Act amendments, DMF, PESA 1996, Forest Rights Act 2006, Samatha 1997.
      Way forward: fair benefit-sharing, exploration of new areas, recycling, just transition.
      Conclusion: mining with consent and restoration. For 10 marks: distribution in one table, three challenges, two remedies.""",
     "Geology has placed India's minerals in its forested tribal plateau; using them requires consent, benefit-sharing and restoration, alongside a shift to renewables and critical minerals.",
     """Discuss: distribution of a mineral or energy resource; wants belts, States and geological reason.
      Examine: mining and tribal rights; wants statutes, judgments and cases, with both development and rights arguments.
      Analyse: India's energy security; wants import dependence, coal, renewables, nuclear.
      Evaluate: potential and limits of solar and wind energy; wants regions, storage, transmission.
      Comment: critical minerals as a new priority; wants the 2023 list and the 2025 mission.""",
     dim_cols="Resource | Occurrence | Main areas",
     extra={"core": [FIG(F("nonfossil", "Non-fossil share of installed power capacity", "300.5 GW of about 552 GW on 31 July 2026 (over 54 per cent); 50 per cent was crossed in June 2025", "2026-07-31", "Central Electricity Authority; Ministry of New and Renewable Energy"),
                         F("coal", "Annual coal production", "Crossed 1 billion tonnes for the first time in 2024-25", "2025-03-20", "Ministry of Coal"))]},
     pre=("pre-geo-mineral-and-energy-resources", "Mineral and energy resources of India: belts, mines and fuels", "mine-by-mine and field-by-field lists",
          "Mains: geology-forest-tribe overlap, energy security, legal frame"),
     contested="Mining in Scheduled Areas and forests: development and rights arguments both stated."))

    # ---- Physiography of India ---------------------------------------------------
    d = D(600, 190, "South to north section across the Himalaya")
    d.path("M20,160 L130,160 L165,138 L200,150 L260,105 L300,120 L370,35 L410,70 L450,85 L580,80 L580,175 L20,175 Z", fill=LO, stroke=GREY)
    for x, nm in ((135, "HFT"), (215, "MBT"), (320, "MCT"), (455, "ITSZ")):
        d.line(x, 172, x + 28, 120 if nm != "ITSZ" else 96, color=ORG, dash=True).t(x + 2, 186, nm, 10, fill=ORG)
    d.t(70, 150, "Northern Plains", 10).t(165, 128, "Shiwalik", 10).t(255, 95, "Lesser Himalaya", 10)
    d.t(370, 26, "Greater Himalaya", 11, bold=True).t(520, 70, "Trans-Himalaya, Tibet", 10)
    d.t(25, 20, "South", 11, anchor="start", fill=GREY).t(575, 20, "North", 11, anchor="end", fill=GREY)
    hs = d.fig("himalaya", "Profile rising from the Northern Plains through the Shiwalik, Lesser and Greater Himalaya to the Trans-Himalaya, with four thrust zones marked between them.",
               "Three parallel ranges separated by thrusts: Himalayan Frontal, Main Boundary and Main Central; the Indus-Tsangpo Suture marks the plate junction.")
    visual("gs1-ig-physiography-of-india", "dimensions", "map", "Six physiographic divisions of India: Northern Mountains, Northern Plains, Peninsular Plateau, Indian Desert, Coastal Plains and Islands, with the Aravalli, Vindhya, Satpura, Western and Eastern Ghats and the main passes labelled",
           "Survey of India, Physical Map of India; National Atlas and Thematic Mapping Organisation", "A young mountain wall, an alluvial trough and an old plateau block, fringed by coasts and two island groups.")
    notes.append(N("gs1-ig-physiography-of-india", "Physiography of India: six divisions and their significance", "8200f61d",
     "India joins a young fold mountain arc, an alluvial trough and an ancient plateau; each division offers a distinct resource base and a distinct hazard, which is why regional planning must differ.",
     [I11 + ", Chapter 2 (Structure and Physiography)", "NCERT Class IX, Contemporary India I, Chapter 2 (Physical Features of India)",
      "Geological Survey of India, Seismotectonic Atlas of India and its Environs", "Survey of India and National Hydrographic Office (coastline measurement)"],
     """six | Name the six physiographic divisions. | Northern and north-eastern mountains, Northern Plains, Peninsular Plateau, Indian Desert, Coastal Plains and the Islands. | core
      ranges | Name the three parallel ranges of the Himalaya. | Greater Himalaya (Himadri), Lesser Himalaya (Himachal) and the Shiwalik; the Trans-Himalaya (Karakoram, Ladakh, Zaskar) lies to the north. | dimensions
      plain | What are bhabar, terai, bhangar and khadar? | Pebble belt at the foothills; marshy belt where streams re-emerge; old alluvium above flood level; new alluvium of the floodplain. | dimensions
      ghats | How do the Western and Eastern Ghats differ? | Western: continuous, higher (900 to 1,600 m), source of peninsular rivers. Eastern: broken by rivers, lower; they meet at the Nilgiris. | dimensions
      coasts | How do the two coasts differ? | West: narrow, submergent in parts, estuaries and backwaters. East: broad, emergent, with large deltas. | dimensions
      islands | What is the origin of the two island groups? | Andaman and Nicobar: summits of a submerged fold range with volcanoes. Lakshadweep: coral atolls. | dimensions
      peak | Which are the highest peaks of the peninsula? | Anamudi (2,695 m) in the Western Ghats; Mahendragiri and Jindhagada in the Eastern Ghats. | dimensions""",
     """Three geological units: Peninsular block (old, stable), Himalaya (young, weak, flexible), Indo-Ganga-Brahmaputra plain (alluvial fill of a foredeep).
      Six divisions: Mountains, plains, plateau, desert, coasts, islands.
      Himalaya: About **2,400 km** long arc from the Indus gorge to the Brahmaputra bend; three parallel ranges plus the Trans-Himalaya; Purvanchal hills in the east.
      Plateau: Central Highlands (Malwa, Bundelkhand, Chotanagpur) and the Deccan, tilted east; rift valleys of the Narmada and Tapi.
      Islands and coast: Two island groups; a long coastline that gives India a large exclusive economic zone.""",
     """Northern mountains | Climatic barrier; source of perennial rivers; forests, hydropower | Earthquakes, landslides, glacial lake floods; fragile slopes
      Northern Plains | Deep alluvium, flat land, groundwater; densest settlement | Floods in the east, waterlogging and salinity in the west
      Peninsular Plateau | Minerals, black soil, hydropower sites | Hard-rock aquifers, drought in the rain shadow
      Indian Desert | Solar and wind potential; Indira Gandhi Canal farming | Aridity, dune movement, salinity
      Coastal Plains | Ports, fisheries, deltas, backwaters | Cyclones on the east coast; erosion and sea-level rise
      Islands | Strategic location near the Malacca Strait and sea lanes; coral reefs | Tsunami, limited fresh water, ecological sensitivity""",
     """Burrard's regional division of the Himalaya | 1907 | Punjab, Kumaon, Nepal and Assam Himalaya by river gorges
      Indian plate collision | 40 to 50 million years ago | Origin of the Himalaya; continuing uplift
      Western Ghats | 2012 | UNESCO World Heritage (39 sites)
      Gadgil and Kasturirangan reports | 2011, 2013 | Ecologically sensitive areas in the Western Ghats
      Sagarmala | 2015 | Port-led use of the coastline
      NITI Aayog island development | 2017 onward | Holistic development of selected islands
      Great Nicobar project | 2022 | Environmental clearance for a port, airport and township; challenged before the National Green Tribunal
      Majuli | 2016 | River island made a district; erosion by the Brahmaputra""",
     """Himalayan fragility: Road widening, tunnels and hydropower on young, sheared rock; Joshimath subsidence in 2023.
      Plains under stress: Falling water tables in the west, floods and arsenic in the east, loss of farmland to cities.
      Plateau degradation: Mining, deforestation and soil erosion in Chotanagpur and the Western Ghats.
      Coastal squeeze: About a third of the coastline is eroding; ports and seawalls shift erosion.
      Island trade-off: Strategic and economic projects against forest, coral and tribal protection; the Great Nicobar project is supported on strategic grounds and opposed on ecological and tribal-rights grounds.""",
     """Done: National Mission for Sustaining the Himalayan Ecosystem (2010); Coastal Regulation Zone and Island Protection Zone notifications (2019).
      Done: Desert Development Programme and Indira Gandhi Canal; Green Wall proposal along the Aravalli.
      Gadgil and Kasturirangan panels: Graded regulation of the Western Ghats.
      NDMA and Supreme Court (2023): Carrying-capacity assessment of Himalayan towns.
      Regional planning: Hill-area, desert, coastal and island plans with separate norms, as the Planning Commission's area programmes did.
      Integrated coastal zone management: Shoreline management plans based on sediment cells (National Centre for Coastal Research).""",
     "Bring out the significance of the physiographic divisions of India for its economy and for its exposure to natural hazards. (15 marks)",
     """Intro: three geological units, six divisions; draw the Himalayan section or a sketch map.
      Mountains: rivers, climate barrier, hydropower, tourism; earthquakes and landslides.
      Plains: agriculture, groundwater, dense networks; floods and waterlogging.
      Plateau and desert: minerals, black soil, solar; drought and hard-rock water scarcity.
      Coasts and islands: ports, fisheries, EEZ, strategic reach; cyclones, erosion, tsunami.
      Interdependence: Himalayan silt builds the plains; plateau minerals feed coastal industry.
      Conclusion: region-specific planning that respects carrying capacity. For 10 marks: a three-column table (division, resource, hazard).""",
     "Each physiographic division pairs a resource with a hazard, mountains with water and landslides, plains with soil and floods, coasts with ports and cyclones, so development norms must be region-specific.",
     """Discuss: significance of the Himalaya or the Northern Plains; wants climatic, economic and strategic roles.
      Compare: Western and Eastern Ghats, or the two coastal plains; wants a table with consequences.
      Examine: ecological fragility of the Himalaya or Western Ghats; wants geology, development pressure, panel views.
      Analyse: strategic and ecological significance of the island territories; wants both, without verdict.
      Account for: mineral wealth of the plateau or fertility of the plains; wants geological origin.""",
     dim_cols="Division | Resource base | Hazard and constraint",
     extra={"core": [hs, FIG(F("coast", "Length of India's coastline, mainland and islands", "11,098.81 km on the revised measurement; earlier figure 7,516.6 km", "2024-12-31", "Ministry of Home Affairs Annual Report; National Hydrographic Office"))]},
     pre=("pre-geo-physiography-of-india", "Physiography of India: mountains, plains, plateau, coasts and islands", "ranges, passes, peaks and sub-divisions",
          "Mains: each division as resource base and hazard zone"),
     contested="Great Nicobar project and Western Ghats regulation: strategic, developmental and ecological positions stated."))

    # ---- Soils and natural vegetation ----------------------------------------------
    visual("gs1-ig-soils-and-natural-vegetation-of-india", "dimensions", "map", "Major soil types of India (alluvial, black, red and yellow, laterite, arid, saline, peaty, forest) on the ICAR classification",
           "ICAR National Bureau of Soil Survey and Land Use Planning", "Alluvium in the plains and deltas, black soil on the Deccan lava, red soil on the crystalline south and east, laterite on wet plateau tops.")
    visual("gs1-ig-soils-and-natural-vegetation-of-india", "dimensions", "map", "Forest types of India (tropical evergreen, moist deciduous, dry deciduous, thorn, montane, mangrove) with forest cover density classes from the India State of Forest Report",
           "Forest Survey of India, India State of Forest Report 2023", "Forest type follows rainfall: evergreen above 200 cm, deciduous at 70 to 200 cm, thorn below 70 cm; altitude adds the montane belts.")
    notes.append(N("gs1-ig-soils-and-natural-vegetation-of-india", "Soils and natural vegetation of India: types, degradation and conservation", "3c4cd1e1",
     "Soil and forest types follow parent rock and rainfall; nearly 30 per cent of India's land is degrading and forest gains are mostly outside natural forest, so quality, not just area, is the test.",
     [I11 + ", Chapters 5 and 6 (Natural Vegetation; Soils)", "Forest Survey of India, India State of Forest Report 2023", "Space Applications Centre (ISRO), Desertification and Land Degradation Atlas of India (2021)",
      "National Forest Policy, 1988; Forest (Conservation) Act, 1980 as amended in 2023"],
     """icar | How many soil types does ICAR recognise, and which is most extensive? | Eight; alluvial soil covers about 40 per cent of the area. | core
      black | Where is black soil found and what are its traits? | On the Deccan lava of Maharashtra, Malwa and Gujarat; clayey, moisture-retentive, self-ploughing, rich in lime and potash; suits cotton. | dimensions
      laterite | Where does laterite occur? | On high-rainfall plateau tops of the Western Ghats, Kerala, Odisha and Meghalaya; leached, acidic, used for tea, coffee, cashew. | dimensions
      groups | Name the five vegetation groups in NCERT. | Tropical evergreen, tropical deciduous, tropical thorn, montane, and littoral and swamp forests. | core
      policy | What cover does the National Forest Policy, 1988 aim at? | One-third of the country under forest or tree cover: two-thirds in hills, one-fifth in plains. | way-forward
      degraded | How much land is degrading? | 97.85 million hectares, 29.77 per cent of the area, in 2018-19 (ISRO atlas, 2021). | issues
      cs | Who classified India's forests into sixteen type groups? | Champion and Seth, in 1968. | core""",
     """Soil: Product of parent rock, climate, relief, organisms and time; **ICAR's eight types**: alluvial, black, red and yellow, laterite, arid, saline, peaty, forest.
      Vegetation: **Champion and Seth (1968)**, sixteen type groups; NCERT's five broad groups by rainfall and altitude.
      Link: Rainfall above 200 cm gives evergreen forest and leached soils; 70 to 200 cm gives deciduous forest; below 70 cm thorn scrub on arid soils.
      Legal anchors: Forests on the Concurrent List since the **42nd Amendment (1976)**; Indian Forest Act, 1927; Forest (Conservation) Act, 1980; Forest Rights Act, 2006.
      Terms: **Forest cover** is canopy of 10 per cent or more on a hectare, whatever the ownership; **recorded forest area** is a legal category.""",
     """Alluvial | Khadar and bhangar; rich in potash, poor in nitrogen | Northern Plains, deltas | Moist deciduous forest largely cleared; rice, wheat, sugarcane
      Black (regur) | Weathered basalt; swells and cracks | Deccan Trap region | Dry deciduous; cotton, soybean, jowar
      Red and yellow | Crystalline rocks; iron oxides; poor in nitrogen and humus | Tamil Nadu, Karnataka, Odisha, Chhattisgarh | Dry deciduous; millets, pulses, groundnut
      Laterite | Intense leaching | Western Ghats, Kerala, Odisha, North-East hills | Evergreen and semi-evergreen; plantations
      Arid and saline | Sandy, low humus; salt crusts | Rajasthan, Kachchh; coastal and canal tracts | Thorn scrub; bajra; halophytes and mangroves on coasts
      Forest and mountain | Thin, acidic, humus-rich under conifers | Himalaya, Western and Eastern Ghats | Montane: sal, oak, deodar, alpine meadow""",
     """Forest (Conservation) Act | 1980 | Central approval to divert forest land; amended 2023
      National Forest Policy | 1988 | One-third cover; ecological security first; Joint Forest Management followed in 1990
      T. N. Godavarman judgment | 1996 | 'Forest' by dictionary meaning, whatever the ownership
      Forest Rights Act | 2006 | Individual and community rights of forest dwellers
      Soil Health Card scheme | 2015 | Plot-level nutrient advice
      Compensatory Afforestation Fund Act | 2016 | Funds from diversion ploughed into afforestation
      Bonn Challenge pledge | 2019 | Restore 26 million hectares by 2030
      Desertification Atlas | 2021 | 29.77 per cent of land degrading; water erosion the main process""",
     """Erosion: Water erosion is the largest cause of degradation; gullies and ravines along the Chambal and Yamuna.
      Nutrient imbalance: Urea-heavy fertiliser use and low organic carbon in the Green Revolution belt.
      Salinity and waterlogging: Canal commands of Punjab, Haryana and Rajasthan.
      Forest quality: Gains come largely from plantations and trees outside forests; dense natural forest is lost in the North-East and mineral belts.
      Rights and conservation: Diversion for projects, and recognition of forest rights, are both contested in implementation.""",
     """Done: Green India Mission (2014); CAMPA funds; National Agroforestry Policy (2014); MISHTI for mangroves (2023).
      Done: Soil Health Cards; neem-coated urea; watershed component of PM Krishi Sinchayee Yojana.
      National Forest Policy (1988): People's participation; forest-based needs of tribal communities first.
      India's NDC: Additional carbon sink of 2.5 to 3 billion tonnes of carbon dioxide equivalent by 2030.
      UNCCD (COP14, New Delhi, 2019): Land degradation neutrality; restoration of 26 million hectares.
      Practice: Contour bunds, shelterbelts and cover crops by soil type; assisted natural regeneration in place of monoculture plantations.""",
     "Discuss the relationship between rainfall, soil and natural vegetation in India. Examine the extent and causes of land degradation and the response to it. (15 marks)",
     """Intro: soil and vegetation as joint products of climate and parent rock.
      Relationship: over 200 cm, evergreen forest on laterite; 70 to 200 cm, deciduous on alluvial, black and red soils; under 70 cm, thorn on arid soil; altitude zoning in the Himalaya.
      Regional examples: Western Ghats, Deccan Trap, Thar, Sundarbans.
      Degradation: 29.77 per cent of land (ISRO 2021); water erosion, vegetation loss, salinity, wind erosion.
      Causes: deforestation, overgrazing, faulty irrigation, mining, fertiliser imbalance.
      Response: Forest Policy 1988, Green India Mission, Soil Health Cards, 26 million hectare pledge.
      Conclusion: restore by soil type and native vegetation. For 10 marks: one table for the relationship, three causes, two responses.""",
     "Rainfall sorts India's forests and, with parent rock, its soils; degradation of both now affects nearly a third of the land, and recovery depends on restoring natural cover and soil health.",
     """Discuss: link between climate, soil and vegetation; wants rainfall classes mapped to types and regions.
      Describe: characteristics and distribution of a soil (black, laterite, alluvial); wants origin, properties, crops.
      Examine: causes and extent of land degradation or desertification; wants atlas data and processes.
      Critically examine: forest cover statistics; wants the cover-versus-recorded-area distinction and quality.
      Evaluate: forest policy and forest rights; wants conservation and livelihood arguments.""",
     dim_cols="Soil | Character | Where | Vegetation and crops",
     extra={"value-adds": [FIG(F("isfr", "Forest and tree cover of India (ISFR 2023)", "8,27,357 sq km, 25.17 per cent of area: forest cover 21.76, tree cover 3.41 per cent", "2024-12-21", "Forest Survey of India"))]},
     pre=("pre-geo-soils-of-india", "Soils of India: ICAR types, properties and conservation", "soil properties in full; the natural vegetation note holds the forest tables",
          "Mains: rainfall-soil-forest link, degradation data, policy")))

    # ---- Transport and communication ------------------------------------------------
    visual("gs1-ig-transport-and-communication", "dimensions", "map", "Golden Quadrilateral and North-South and East-West corridors, the Eastern and Western Dedicated Freight Corridors, National Waterways 1, 2 and 3, and the twelve major ports",
           "Ministry of Road Transport and Highways; Ministry of Railways; Inland Waterways Authority of India", "Trunk routes link the four metros and the ports; the North-East and the Himalaya are thinly served.")
    notes.append(N("gs1-ig-transport-and-communication", "Transport and communication in India: networks, modal mix and logistics", "ca01391b",
     "India moves most of its freight by road though rail and water are cheaper and cleaner; relief and history shaped the networks, and policy now aims at multimodal integration and lower logistics cost.",
     [E12 + ", Chapter 10 (Transport and Communication)", "PM Gati Shakti National Master Plan (2021); National Logistics Policy (2022)", "Ministry of Railways, National Rail Plan (2020)",
      "National Waterways Act, 2016; Ministry of Road Transport and Highways, Annual Report"],
     """gq | What is the Golden Quadrilateral? | The 5,846 km highway network linking Delhi, Mumbai, Chennai and Kolkata, begun in 1999 under the National Highways Development Project. | dimensions
      nh | What share of roads and traffic do National Highways carry? | About 2 per cent of road length and about 40 per cent of road traffic. | dimensions
      first | When did the first train run in India? | In 1853, from Bombay to Thane. | value-adds
      dfc | Name the two dedicated freight corridors. | Eastern, Ludhiana to Sonnagar; Western, Dadri to Jawaharlal Nehru Port. | dimensions
      nw1 | Which is National Waterway 1? | The Ganga-Bhagirathi-Hugli from Prayagraj to Haldia, 1,620 km. | dimensions
      share | What modal shift does the National Rail Plan seek? | To raise rail's share of freight to 45 per cent by 2030, from about a quarter. | way-forward
      sea | What share of India's foreign trade moves by sea? | About 95 per cent by volume and about 70 per cent by value. | dimensions""",
     """Role: Transport and communication are the arteries of the space economy; they integrate markets, regions and the nation.
      Modes: Land (road, rail, pipeline), water (inland, coastal, ocean), air; communication (personal and mass; now digital).
      Controls: Relief (dense in the plains, sparse in the Himalaya and North-East), economic activity, and colonial port-oriented alignment.
      Constitutional division: Railways, national highways, major ports, airways and national waterways on the Union List; other roads with the States.
      Present policy: **PM Gati Shakti (2021)** for integrated planning; **National Logistics Policy (2022)**.""",
     """Roads | Second-largest network in the world; door-to-door; carries most freight and passengers | Golden Quadrilateral; Bharatmala (2017); PM Gram Sadak Yojana (2000)
      Railways | Bulk and long-distance; energy-efficient | Dedicated freight corridors; near-complete broad-gauge electrification; Kavach
      Inland water | Cheapest per tonne-km; needs depth and terminals | 111 national waterways; Jal Marg Vikas on National Waterway 1
      Ports and shipping | Gateway for foreign trade | 12 major ports; Sagarmala (2015); coastal shipping
      Air | Speed for high-value cargo and remote areas | UDAN regional connectivity (2016)
      Pipelines | Oil and gas over long distances | Hazira-Vijaipur-Jagdishpur; Urja Ganga to the east
      Digital | Telecom and broadband as the new network | BharatNet; 5G launch in 2022; Telecommunications Act, 2023""",
     """First railway | 1853 | Colonial network oriented to ports
      Nagpur Plan | 1943 | First long-term road plan
      National Highways Development Project | 1999 | Golden Quadrilateral and corridors
      PM Gram Sadak Yojana | 2000 | All-weather rural roads
      National Waterways Act | 2016 | 111 waterways
      Bharatmala Pariyojana | 2017 | Economic corridors, border and coastal roads
      National Rail Plan | 2020 | 45 per cent freight share by 2030
      PM Gati Shakti | 2021 | GIS-based master plan across ministries
      National Logistics Policy | 2022 | Unified logistics interface; cost reduction""",
     """Modal imbalance: Roads carry roughly two-thirds of freight; costlier, more polluting and congested.
      Logistics cost: Higher than in peer economies; multiple handling, slow freight trains, port dwell time.
      Safety: About 1.7 lakh road deaths a year, among the highest in the world.
      Regional gaps: The North-East, Himalaya, central tribal belt and islands are thinly connected; terrain and cost limit works.
      Waterway limits: Seasonal depth, siltation and few terminals keep the inland water share at about 2 per cent.
      Environment: Hill highways and tunnels trigger slope failure; transport is a growing source of emissions.""",
     """Done: Dedicated freight corridors; Bharatmala and Sagarmala; UDAN; FASTag; multimodal logistics parks.
      Done: Motor Vehicles (Amendment) Act, 2019 for road safety; Kavach train protection.
      National Rail Plan: Capacity ahead of demand; freight share of 45 per cent.
      National Logistics Policy: Bring cost toward global benchmarks; digital integration of modes.
      Rakesh Mohan Committee (2014): Integrated transport policy; pricing that reflects social cost.
      Frontier connectivity: Roads, rail and air links for border and island areas; ropeways under Parvatmala (2022).""",
     "\"An efficient transport system requires the right modal mix.\" Examine India's dependence on road transport and the steps taken to correct it. (15 marks)",
     """Intro: transport as integrator; roads dominate freight though rail and water cost less per tonne-km.
      Why roads dominate: door-to-door reach, flexible, heavy highway investment; rail capacity shared with passengers; waterways undeveloped.
      Costs of imbalance: logistics cost, fuel imports, emissions, accidents (about 1.7 lakh deaths a year).
      Correctives: dedicated freight corridors, National Rail Plan (45 per cent), 111 waterways, coastal shipping under Sagarmala.
      Integration: PM Gati Shakti, National Logistics Policy, multimodal parks.
      Limits: terrain, siltation, first and last mile.
      Conclusion: each mode where it is most efficient, linked seamlessly. For 10 marks: causes, costs and three correctives.""",
     "Road dominance raises India's logistics cost, emissions and accidents; freight corridors, waterways and integrated planning aim to shift bulk traffic to rail and water.",
     """Examine: modal imbalance in freight; wants shares, reasons, policy targets.
      Discuss: role of transport in regional development and national integration; wants corridors and frontier areas.
      Evaluate: potential and constraints of inland waterways; wants cost advantage against depth and terminals.
      Analyse: PM Gati Shakti or the National Logistics Policy; wants aims and what they change.
      Account for: sparse networks in the Himalaya and North-East; wants relief, cost, strategic response.""",
     dim_cols="Mode | Strength | Programmes",
     extra={"issues": [FIG(F("nh", "Length of National Highways", "About 1.46 lakh km", "2025-03-31", "Ministry of Road Transport and Highways"),
                           F("deaths", "Road accident deaths in 2023", "About 1.73 lakh", "2025-08-31", "Ministry of Road Transport and Highways, Road Accidents in India 2023"))]},
     pre=("pre-geo-transport-and-communication", "Transport and communication: roads, railways, pipelines and world routes", "route, zone and waterway lists",
          "Mains: modal mix, logistics cost, integration and regional gaps")))

    # ---- Urbanization in India ---------------------------------------------------------
    notes.append(N("gs1-ig-urbanization-in-india", "Urbanisation in India: pattern, problems and remedies", "9a0d8ac5",
     "India is urbanising slowly but in large numbers: 31 per cent urban in 2011, concentrated in big cities and unrecognised census towns, with planning, finance and governance lagging behind growth.",
     ["Census of India 2011, Primary Census Abstract (rural-urban)", "Constitution (Seventy-fourth Amendment) Act, 1992: Articles 243P to 243ZG and the Twelfth Schedule",
      "High Powered Expert Committee (Isher Judge Ahluwalia), Report on Indian Urban Infrastructure and Services (2011)", "NITI Aayog, Reforms in Urban Planning Capacity in India (2021)"],
     """level | What was the level of urbanisation in 2011? | 31.2 per cent, 37.7 crore people, up from 27.8 per cent in 2001. | core
      towns | How many towns did Census 2011 record? | 7,935: 4,041 statutory towns and 3,894 census towns; census towns nearly trebled in a decade. | core
      million | How many million-plus cities were there in 2011? | 53 urban agglomerations, holding over 40 per cent of the urban population. | dimensions
      caa | What did the 74th Amendment provide? | Constitutional status for municipalities, a Twelfth Schedule of 18 functions, State Finance Commissions, and district and metropolitan planning committees. | core
      hpec | What investment did the Ahluwalia Committee estimate? | ₹39.2 lakh crore over twenty years (2012 to 2031) for urban infrastructure. | value-adds
      plan | What did NITI Aayog find about master plans in 2021? | About 65 per cent of the 7,933 urban settlements had no master plan. | issues
      slum | How large was the slum population in 2011? | About 6.5 crore people; roughly 17 per cent of urban households. | issues""",
     """Definition: Urbanisation is the rising share of population in urban areas; the census counts **statutory towns** and **census towns**.
      Level and pace: **31.2 per cent** in 2011; in 2001 to 2011 the urban population grew by more than the rural for the first time.
      Pattern: Top-heavy: Class I cities hold about 70 per cent of urban people; high in the west and south, low in Bihar, Assam, Odisha and Himachal Pradesh.
      Drivers: Natural increase, rural-urban migration, and reclassification of villages.
      Constitutional anchor: **74th Amendment, 1992**; urban development is a State subject.""",
     """Economic | Cities generate most output | About 60 per cent of GDP from urban areas
      Spatial | Metropolitan concentration and sprawl | Delhi, Mumbai, Bengaluru regions; peri-urban growth outside city limits
      Hidden urbanisation | Census towns governed as villages | 3,894 in 2011; no urban services or planning
      Housing | Slums and informal settlements | 6.5 crore slum residents; Dharavi
      Environment | Heat islands, flooding, air pollution, waste | Chennai 2015 and Bengaluru 2022 floods; Delhi's winter smog
      Governance | Many agencies, weak municipalities | Parastatals hold functions listed in the Twelfth Schedule
      Finance | Low own revenue | Municipal revenue about 1 per cent of GDP (RBI, 2022)""",
     """74th Constitutional Amendment | 1992 | Third tier for cities
      JNNURM | 2005 | First national urban mission; reform-linked grants
      Ahluwalia Committee | 2011 | Investment need; empower urban local bodies
      Smart Cities Mission | 2015 | 100 cities; area-based development and command centres
      AMRUT | 2015 | Water, sewerage and green spaces in 500 cities; AMRUT 2.0 in 2021
      PM Awas Yojana (Urban) | 2015 | Housing for all; second phase in 2024
      Real Estate (Regulation and Development) Act | 2016 | Regulator for housing projects
      NITI Aayog planning report | 2021 | Planner shortage; 500 Healthy Cities programme
      RBI report on municipal finances | 2022 | Dependence on transfers; case for municipal bonds""",
     """Planning deficit: Most towns lack a master plan; plans that exist are outdated and unenforced.
      Weak municipalities: Functions, funds and functionaries are not devolved as the 74th Amendment intended.
      Infrastructure gap: Water, sewerage, drainage and public transport trail population.
      Housing and slums: High land prices push the poor to hazardous sites.
      Environmental risk: Lakes and floodplains built over; heat and flood extremes rise.
      Peri-urban and census towns: Growth outside municipal limits escapes regulation.""",
     """Done: Smart Cities, AMRUT, Swachh Bharat (Urban), PMAY (Urban), metro rail in over twenty cities under the 2017 policy.
      Done: Urban Challenge Fund of ₹1 lakh crore announced in the Union Budget 2025-26.
      Ahluwalia Committee (2011): Assign revenue sources to cities; unified metropolitan authorities; user charges.
      NITI Aayog (2021): Statutory town planners, updated planning Acts, and citizen-readable plans.
      Fifteenth Finance Commission: Grants tied to property-tax reform and published accounts.
      National Urban Policy Framework (2018): City-specific strategies; compact, transit-oriented growth.""",
     "\"Urbanisation in India has outpaced urban planning and governance.\" Examine, and suggest measures. (15 marks)",
     """Intro: 31.2 per cent urban (2011); 7,935 towns; fastest growth in census towns and peripheries.
      Evidence of the gap: 65 per cent of settlements without a master plan (NITI 2021); slums; floods in Chennai and Bengaluru.
      Governance: incomplete devolution under the 74th Amendment; parastatals; weak mayors.
      Finance: municipal revenue about 1 per cent of GDP; ₹39.2 lakh crore need (Ahluwalia).
      What has been done: JNNURM, Smart Cities, AMRUT, PMAY; results uneven across cities.
      Measures: empower and finance municipalities, plan regions not just cities, protect water bodies, public transport.
      Conclusion: cities can drive growth only if governed as a third tier in fact. For 10 marks: evidence, two causes, three measures.""",
     "Indian cities grow faster than their plans, finances and powers; real devolution under the 74th Amendment, with planning and municipal revenue reform, is the core remedy.",
     """Examine: problems of urbanisation; wants planning, governance, finance, environment with data.
      Discuss: growth of census towns and peri-urban areas; wants definition and consequences.
      Evaluate: Smart Cities Mission or AMRUT; wants aims, outcomes, criticisms.
      Analyse: urban floods or heat islands as planning failures; wants land use and drainage.
      Suggest measures: strengthening urban local bodies; wants 74th Amendment gaps and committee recommendations.""",
     pre=("pre-eco-population-and-demography", "Population: Census facts, vital rates and demographic transition", "census definitions of urban areas",
          "Mains: pattern, planning and governance deficit, committee remedies")))

    # ---- Water resources ------------------------------------------------------------------
    visual("gs1-ig-water-resources", "dimensions", "map", "Stage of groundwater extraction by assessment unit (safe, semi-critical, critical, over-exploited), showing the over-exploited cluster in Punjab, Haryana, Rajasthan, Delhi and parts of Tamil Nadu and Karnataka",
           "Central Ground Water Board, National Compilation on Dynamic Ground Water Resources of India (2024)", "Over-exploitation is concentrated in the north-west, where recharge is low and irrigated paddy and wheat dominate.")
    notes.append(N("gs1-ig-water-resources", "Water resources of India: availability, use and management", "a1983b76",
     "India has about 4 per cent of the world's fresh water for about 18 per cent of its people; the stress comes less from absolute shortage than from uneven distribution and inefficient, groundwater-heavy use.",
     [E12 + ", Chapter 6 (Water Resources)", "National Water Policy, 2012", "Central Ground Water Board, Dynamic Ground Water Resources of India (2024); Central Water Commission, Reassessment of Water Availability (2019)",
      "Committee on Restructuring the CWC and CGWB (Mihir Shah), A 21st Century Institutional Architecture for India's Water Reforms (2016)"],
     """share | What is India's share of world fresh water and population? | About 4 per cent of the water for about 18 per cent of the people. | core
      avail | How much water is available and usable each year? | About 1,999 billion cubic metres (BCM) of average annual availability; about 1,123 BCM is utilisable: 690 surface and 433 ground. | core
      stress | What per-capita levels mark water stress and scarcity? | Below 1,700 cubic metres a year is stress; below 1,000 is scarcity (Falkenmark index). | core
      use | Which sector uses most water? | Agriculture, at about 80 per cent or more; nearly 90 per cent of extracted groundwater goes to irrigation. | dimensions
      gw | What is India's position in groundwater use? | The largest user in the world, drawing about a quarter of global groundwater extraction. | dimensions
      list | Where does water sit in the Constitution? | State List, Entry 17, subject to Union List, Entry 56 (inter-State rivers) and Article 262. | core
      shah | What did the Mihir Shah Committee recommend? | Merge the CWC and CGWB into a National Water Commission; manage surface and groundwater together by river basin. | way-forward""",
     """Endowment: Rainfall of about 4,000 BCM a year; **1,999 BCM** average availability; **1,123 BCM** utilisable.
      Distribution: Ganga-Brahmaputra-Meghna basins hold about 60 per cent of the water; the west and south are short.
      Per capita: Falling with population; national average is in the **stress** band and moving toward scarcity.
      Sources: Surface (rivers, reservoirs, tanks) and groundwater, which supplies most irrigation and most rural drinking water.
      Policy anchor: **National Water Policy, 2012**: water as a common pool resource held in public trust.""",
     """Irrigation | Canals in the north, tanks in the south, wells and tubewells everywhere | Over 60 per cent of irrigated area is groundwater-fed
      Groundwater | Alluvial aquifers rich, hard-rock aquifers poor | Over-exploited blocks in Punjab, Haryana, Rajasthan, Tamil Nadu
      Crops and water | Paddy and sugarcane dominate use | Virtual-water export through rice and sugar
      Quality | Arsenic, fluoride, nitrate, salinity | Arsenic in the Ganga-Brahmaputra plain; fluoride in Rajasthan and Telangana
      Urban supply | Distant sources and leakage | Chennai's 'Day Zero' in 2019; Bengaluru shortage in 2024
      Traditional systems | Local storage suited to region | Johads and tankas (Rajasthan), eris (Tamil Nadu), ahar-pyne (Bihar), zabo (Nagaland)
      Disputes | Inter-State and transboundary sharing | Cauvery, Krishna; Indus Waters Treaty""",
     """National Water Policy | 1987, 2002, 2012 | Priorities: drinking, irrigation, hydropower, ecology
      Mihir Shah Committee | 2016 | Basin-level, participatory management
      Model Groundwater Bill | 2017 | Groundwater as a common resource, not tied to land
      NITI Aayog Composite Water Management Index | 2018 | About 600 million people face high to extreme water stress
      Ministry of Jal Shakti | 2019 | Merger of water resources and drinking water ministries
      Jal Jeevan Mission | 2019 | Tap connection to every rural household
      Atal Bhujal Yojana | 2019 | Community groundwater management in seven States
      Catch the Rain | 2021 | Rainwater harvesting before the monsoon
      Dynamic groundwater assessment | 2024 | National stage of extraction about 60 per cent""",
     """Groundwater depletion: Free or cheap power and assured paddy procurement drive over-extraction.
      Low efficiency: Flood irrigation; canal systems deliver well under half of what they divert.
      Pollution: Untreated sewage and industrial effluent make surface water unusable.
      Fragmented governance: Surface and groundwater, quantity and quality sit with different agencies.
      Climate variability: Fewer rainy days and more intense spells reduce recharge and raise flood loss.
      Legal gap: Groundwater rights follow land ownership under the Easements Act, 1882, which favours large landholders.""",
     """Done: Jal Jeevan Mission; Atal Bhujal Yojana; PM Krishi Sinchayee Yojana ('per drop more crop'); Namami Gange; Amrit Sarovar (2022).
      Done: Aquifer mapping (NAQUIM) by the Central Ground Water Board.
      National Water Policy (2012): Basin as the unit of planning; pricing that reflects scarcity; a framework law.
      Mihir Shah Committee (2016): National Water Commission; participatory irrigation and groundwater management.
      Crop and power reform: Shift paddy from over-exploited blocks; metered or solar-feeder supply (PM-KUSUM).
      Demand side: Reuse of treated wastewater in cities; revive tanks and traditional harvesting structures.""",
     "\"India's water crisis is more a crisis of management than of availability.\" Discuss. (15 marks)",
     """Intro: 4 per cent of water, 18 per cent of people; 1,123 BCM utilisable against rising demand.
      Availability side: monsoon concentration, uneven basins, falling per-capita figure.
      Management side: agriculture uses about 80 per cent; groundwater mining; flood irrigation; pollution; leakage.
      Institutional side: State subject, split agencies, land-linked groundwater rights.
      Evidence: over-exploited north-west (CGWB 2024); 600 million under stress (NITI 2018); urban 'Day Zero' episodes.
      Reforms: National Water Policy 2012, Mihir Shah 2016, Atal Bhujal, micro-irrigation, wastewater reuse.
      Conclusion: manage demand and aquifers, not only supply. For 10 marks: merge the first two heads and give three reforms.""",
     "India's water is unevenly spread but broadly sufficient; over-extraction, inefficient irrigation, pollution and split institutions create the crisis, so the remedy is demand and aquifer management.",
     """Discuss: water crisis as a management problem; wants availability data against use and institutions.
      Examine: groundwater depletion in north-west India; wants crops, power, procurement, law.
      Evaluate: Jal Jeevan Mission or Atal Bhujal Yojana; wants coverage and sustainability of source.
      Describe: traditional water-harvesting systems and their relevance; wants region-wise examples.
      Analyse: need for a national framework law on water; wants federal objections and the case for it.""",
     extra={"value-adds": [FIG(F("gw", "Groundwater: annual recharge, extraction and stage of extraction (2024 assessment)", "Recharge about 447 BCM; extraction about 246 BCM; stage about 60.5 per cent", "2024-12-31", "Central Ground Water Board"),
                               F("jjm", "Jal Jeevan Mission period", "Extended to 2028 in the Union Budget 2025-26", "2025-02-01", "Ministry of Jal Shakti"))]},
     pre=("pre-geo-drainage-system-of-india", "Drainage system of India: Himalayan and peninsular rivers", "the river and basin facts",
          "Mains: availability against management; groundwater, institutions and reform")))
    return notes
