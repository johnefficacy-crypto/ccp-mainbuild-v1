"""MAINS-GS1-GEO part 3: World physical geography, static units T to W (6 notes)."""
from part0_common import *


def build():
    notes = []

    # ---- Tropical cyclones -------------------------------------------------
    d = D(580, 200, "Structure of a tropical cyclone")
    d.rect(20, 160, 540, 24, fill=LB).line(20, 160, 560, 160, color=BLUE, w=2)
    d.rect(225, 30, 40, 130, fill=LG, stroke=GREY).rect(315, 30, 40, 130, fill=LG, stroke=GREY)
    d.rect(110, 90, 50, 70, fill=LG, stroke=GREY).rect(420, 90, 50, 70, fill=LG, stroke=GREY)
    d.arr(290, 45, 290, 150, BLUE, w=2).t(290, 22, "Eye: calm, sinking air", 11)
    d.t(200, 60, "Eyewall:", 11, anchor="end").t(200, 74, "strongest wind and rain", 10, anchor="end", fill=GREY)
    d.arr(40, 150, 215, 150, ORG, w=2).arr(540, 150, 365, 150, ORG, w=2).t(70, 140, "warm moist inflow", 10, anchor="start", fill=ORG)
    d.arr(225, 26, 120, 26, GREY).arr(355, 26, 460, 26, GREY).t(470, 22, "outflow aloft", 10, anchor="start", fill=GREY)
    d.t(445, 82, "Spiral rain bands", 11).t(290, 177, "Sea above 27°C: latent heat", 11)
    tc = d.fig("structure", "Cross-section of a tropical cyclone with a clear central eye, tall eyewall clouds, outer rain bands, inflow at the surface and outflow at the top.",
               "Label eye, eyewall and rain bands; the surge under the eyewall, not the wind, causes most deaths.")
    visual("gs1-wg-tropical-cyclones", "dimensions", "map", "Tracks of tropical cyclones over the Bay of Bengal and the Arabian Sea by season, with landfall points of the 1999 Odisha super cyclone, Phailin (2013), Fani (2019), Amphan (2020), Tauktae (2021) and Biparjoy (2023) marked",
           "India Meteorological Department, Cyclone eAtlas; Regional Specialised Meteorological Centre, New Delhi", "Most storms form in the Bay of Bengal and recurve toward Odisha, West Bengal and Bangladesh; Arabian Sea storms are fewer but increasing.")
    notes.append(N("gs1-wg-tropical-cyclones", "Tropical cyclones: formation, structure, distribution and India's response", "445b315b",
     "Tropical cyclones are heat engines fed by warm seas; India's east coast is the most exposed, and early warning with evacuation has cut deaths from thousands to dozens since 1999.",
     [P11 + ", Chapter 9 (Atmospheric Circulation and Weather Systems)", "India Meteorological Department, Cyclone Warning Services: Standard Operating Procedure and FAQ on tropical cyclones",
      "National Disaster Management Authority, Guidelines on Management of Cyclones (2008)", "World Meteorological Organization, Tropical Cyclone Programme and the WMO/ESCAP Panel on Tropical Cyclones"],
     """conditions | List the conditions for a tropical cyclone to form. | Sea surface above 27°C, Coriolis force (so not within about 5° of the equator), low vertical wind shear, a pre-existing low and upper-level divergence. | core
      energy | What is the energy source? | Latent heat released when moist air rising over a warm sea condenses in cumulonimbus towers. | core
      eye | Where are the strongest winds? | In the eyewall around the calm, clear eye. | core
      names | What are these storms called elsewhere? | Hurricanes (Atlantic, north-east Pacific), typhoons (north-west Pacific), willy-willies (Australia). | dimensions
      ratio | How do the Bay of Bengal and Arabian Sea compare? | Roughly four storms form in the Bay for every one in the Arabian Sea. | dimensions
      season | When do cyclones strike India? | Pre-monsoon (April to June) and post-monsoon (October to December), with a peak in November. | dimensions
      super | At what wind speed does IMD call a storm 'cyclonic' and 'super cyclonic'? | Cyclonic storm from 62 km per hour; super cyclonic storm at 222 km per hour and above. | value-adds""",
     """Definition: Intense low-pressure system over tropical oceans with closed isobars, violent winds spiralling inward (anticlockwise in the north) and heavy rain.
      Conditions: Warm sea (**above 27°C**) to depth, **Coriolis force**, weak vertical wind shear, an initial disturbance, divergence aloft.
      Structure: **Eye** (calm, 30 to 60 km), **eyewall** (maximum wind and rain), spiral **rain bands**.
      Life: Forms over sea, moves west then recurves poleward, and decays on landfall when the moisture supply is cut.
      Three hazards: Storm surge, wind, and flood from rain.""",
     """Bay of Bengal | Warm, fresh surface layer; receives remnants of Pacific typhoons | 1999 Odisha super cyclone; Amphan, 2020
      Arabian Sea | Cooler, more wind shear; now warming | Tauktae, 2021; Biparjoy, 2023, at Jakhau
      Season | Absent in the monsoon months, when shear is strong | Two peaks: May and November
      Storm surge | Shallow shelf and funnel-shaped coast amplify it | Head of the Bay: Sundarbans, Bangladesh; Bhola, 1970
      World regions | Western margins of tropical oceans, 8° to 20° latitude | Caribbean, Philippines, Madagascar; none in the South Atlantic as a rule
      Contrast with temperate cyclone | Thermal origin, no fronts, smaller, moves east to west | Winds far stronger; life about a week""",
     """Bhola cyclone, East Pakistan | 1970 | Deadliest on record; surge at the head of the Bay
      Odisha super cyclone | 1999 | About 10,000 deaths; led to Odisha's disaster authority, the first in a State
      NDMA cyclone guidelines | 2008 | Early warning, shelters, coastal zone management
      National Cyclone Risk Mitigation Project | 2011 | World Bank-aided shelters, evacuation roads, embankments
      Cyclone Phailin | 2013 | About one million evacuated; deaths held to double digits
      Cyclone Fani | 2019 | Rare April storm; UN praised Odisha's 'zero casualty' approach
      Naming list | 2020 | 169 names from 13 member countries; RSMC New Delhi assigns
      Cyclone Amphan | 2020 | Super cyclone; heavy damage in the Sundarbans and Kolkata
      IPCC AR6 | 2021 | Share of intense (category 4 to 5) storms is likely rising""",
     """Rapid intensification: Storms strengthen faster over warmer seas, shortening warning time; Arabian Sea activity is rising.
      Surge exposure: Dense population on low deltas; embankments and mangroves are degraded.
      Compound events: Landfall with high tide and river flood, as in the Sundarbans, multiplies damage.
      Livelihood loss: Deaths have fallen but losses to crops, boats, housing and power networks keep rising.
      Last-mile gaps: Warnings do not always reach fishers at sea or migrant workers in their language.
      Shelter upkeep: Multi-purpose shelters and saline embankments need maintenance budgets.""",
     """Done: IMD's four-stage warning with track and intensity forecasts five days ahead; Doppler radars along both coasts.
      Done: NCRMP shelters and underground cabling; Odisha model of community evacuation.
      NDMA (2008): Coastal bio-shields of mangrove and shelterbelt; cyclone-resistant housing codes.
      Coastal Regulation Zone, 2019: Keep the hazard line and no-development zones free of new building.
      Fifteenth Finance Commission: Mitigation funds at national and State level for resilient infrastructure.
      Sendai Framework: Impact-based forecasts, risk insurance for fishers, 'build back better' in housing.""",
     "Why is the eastern coast of India more prone to tropical cyclones than the western coast? Assess the country's cyclone preparedness. (15 marks)",
     """Intro: define; conditions of formation; four-to-one ratio between the two seas.
      Why the Bay: higher sea temperature and humidity, fresh stratified surface from rivers, Pacific remnants, low shear; draw the structure.
      Why more damage: shallow shelf and funnel shape raise the surge; low, crowded deltas.
      Arabian Sea trend: warming, more intense storms (Tauktae, Biparjoy).
      Preparedness: IMD forecasts, NDMA 2008, NCRMP, Odisha model; 1999 against 2013 and 2019.
      Gaps: livelihood and infrastructure loss, last-mile warning, mangrove loss.
      Conclusion: from saving lives to saving livelihoods. For 10 marks: drop the trend head.""",
     "The Bay of Bengal's warm, stratified water and funnel-shaped coast explain the east coast's exposure; forecasting and evacuation now save lives, and the next task is to protect livelihoods.",
     """Account for: greater frequency in the Bay of Bengal; wants oceanic and atmospheric reasons.
      Explain: formation and structure; wants conditions, energy source, labelled section.
      Differentiate: tropical and temperate cyclones; wants origin, fronts, size, track.
      Assess: disaster preparedness for cyclones; wants Odisha's record, NDMA, remaining gaps.
      Examine: effect of ocean warming on cyclones; wants intensity and rapid intensification, with IPCC confidence.""",
     extra={"core": [tc]},
     pre=("pre-geo-atmospheric-circulation-and-weather-systems", "Weather systems: air masses, fronts, cyclones, jet streams and ENSO", "the IMD scale and naming rules",
          "Mains: why the east coast, hazard anatomy, preparedness record")))

    # ---- Tsunami -----------------------------------------------------------
    d = D(580, 190, "Tsunami shoaling")
    d.path("M20,60 Q60,52 100,60 T180,60 T260,60 Q330,58 380,52 Q430,30 470,20 Q500,40 510,86 L250,150 L20,150 Z", fill=LB, stroke="none")
    d.path("M20,150 L250,150 L560,70 L560,186 L20,186 Z", fill=LO, stroke=GREY)
    d.path("M20,60 Q60,52 100,60 T180,60 T260,60 Q330,58 380,52 Q430,30 470,20 Q500,40 510,86", stroke=BLUE, w=2.5)
    d.line(110, 150, 150, 136, color=ORG, w=2).arr(130, 138, 130, 108, ORG, w=2)
    d.t(135, 174, "Sea bed displaced by thrust fault", 10)
    d.t(140, 30, "Open sea: under 1 m high,", 10).t(140, 44, "700 to 800 km per hour", 10)
    d.t(440, 160, "Shelf slows the wave", 10).t(400, 14, "Coast: wave piles up", 11, anchor="end")
    d.arr(200, 100, 330, 100, BLUE).t(265, 92, "long wavelength, 100 to 200 km", 10)
    ts = d.fig("shoaling", "A sea-floor fault lifts the water column; the wave is low and fast in deep water and rises steeply as the sea bed shallows near the coast.",
               "Speed depends on depth: as the wave slows on the shelf its height multiplies.")
    notes.append(N("gs1-wg-tsunami", "Tsunami: causes, behaviour and India's warning system", "e2e59dbf",
     "A tsunami is a train of long waves set off by sudden displacement of the sea floor; warning within minutes and evacuation to high ground are the only effective defence.",
     [P11 + ", Chapter 3 (Interior of the Earth)", "National Disaster Management Authority, Guidelines on Management of Tsunamis (2010)",
      "Indian National Centre for Ocean Information Services, Indian Tsunami Early Warning Centre", "UNESCO Intergovernmental Oceanographic Commission, Indian Ocean Tsunami Warning and Mitigation System"],
     """word | What does 'tsunami' mean? | 'Harbour wave' in Japanese; a series of long-period waves, not a tidal wave. | core
      cause | What causes most tsunamis? | Shallow undersea thrust earthquakes at subduction zones; also submarine landslides, volcanic eruptions and, rarely, impacts. | core
      speed | How fast does a tsunami travel in the deep ocean? | About 700 to 800 km per hour in 4,000 m of water; speed equals the square root of gravity times depth. | core
      y2004 | What happened on 26 December 2004? | A magnitude 9.1 earthquake off Sumatra sent a tsunami across the Indian Ocean; about 2,30,000 died in 14 countries. | value-adds
      itewc | Where is India's tsunami warning centre? | At INCOIS, Hyderabad; the Indian Tsunami Early Warning Centre has operated since October 2007. | way-forward
      zones | Which two subduction zones threaten India? | Andaman-Sumatra in the east and Makran, off Pakistan and Iran, in the west (tsunami of 1945). | dimensions
      ready | Which Indian villages were first recognised as 'Tsunami Ready'? | Venkatraipur and Noliasahi in Odisha, by UNESCO-IOC in 2020. | way-forward""",
     """Definition: A series of ocean waves of very long wavelength caused by sudden vertical displacement of a large volume of water.
      Causes: Undersea **thrust earthquakes** (usually magnitude 7.5 or more, shallow focus), submarine landslides, volcanic collapse, meteorite impact.
      Behaviour: In deep water, low (**under 1 m**) and fast (**700 to 800 km per hour**); on the shelf it slows and its height rises (shoaling).
      Warning sign: The sea may first withdraw far from the shore (drawback) before the crest arrives; several waves follow over hours.
      Belt: About four-fifths occur around the Pacific 'Ring of Fire'.""",
     """Subduction earthquake | Sea floor lifted along a long rupture | Sumatra-Andaman, 2004 (9.1); Tohoku, 2011 (9.0)
      Volcanic | Eruption, caldera collapse or flank slide | Krakatoa, 1883; Anak Krakatau, 2018; Hunga Tonga, 2022
      Landslide | Local but extremely high waves | Lituya Bay, Alaska, 1958
      India, east | Andaman-Sumatra zone; minutes to the islands, about two hours to the mainland | 2004: Nicobar, Nagapattinam, Kerala coast
      India, west | Makran zone | 1945 tsunami reached the Gujarat and Mumbai coasts
      Cascading risk | Coastal industry and nuclear plants | Fukushima Daiichi, 2011; Kalpakkam was shut safely in 2004""",
     """Krakatoa | 1883 | Volcanic tsunami; about 36,000 deaths
      Makran earthquake | 1945 | Proof that the Arabian Sea coast is exposed
      Indian Ocean tsunami | 2004 | Over 10,000 deaths in India; no warning system existed in the ocean
      Disaster Management Act | 2005 | Passed in the following year; NDMA and NDRF
      Indian Tsunami Early Warning Centre | 2007 | Bulletins within about ten minutes of an earthquake
      NDMA tsunami guidelines | 2010 | Risk assessment, coastal land use, awareness
      Tohoku, Japan | 2011 | Sea walls overtopped; nuclear accident
      World Tsunami Awareness Day | 2015 | 5 November, by UN General Assembly resolution
      Pichavaram and Muthupet mangroves | 2004 | Villages behind mangroves suffered less (M. S. Swaminathan Research Foundation study)""",
     """Short lead time: The Andaman and Nicobar Islands lie minutes from the source; warning must reach people almost instantly.
      Rare event: Long gaps between tsunamis erode awareness and drills.
      Coastal build-up: Ports, tourism and housing crowd the low shore; natural buffers of dunes and mangroves are removed.
      Non-seismic sources: Volcanic and landslide tsunamis give little or no seismic warning, as in 2018 and 2022.
      Last mile: Fishers at sea, tourists and remote hamlets may not receive or understand alerts.
      Instrument upkeep: Deep-ocean buoys and tide gauges are costly to maintain and prone to damage.""",
     """Done: ITEWC with seismic stations, bottom-pressure recorders and tide gauges; it is a Tsunami Service Provider for 25 Indian Ocean countries.
      Done: Regular IOWave mock drills; 'Tsunami Ready' recognition for Odisha villages (2020).
      NDMA (2010): Vulnerability maps, vertical evacuation shelters, and tsunami-safe siting of lifeline buildings.
      Coastal Regulation Zone, 2019: Protect mangroves, dunes and the no-development zone as bio-shields.
      Swaminathan Committee (2005): Coastal zone management based on vulnerability, with mangrove and shelterbelt restoration.
      Community: Signage, sirens, school drills and the rule 'strong shaking or receding sea, move uphill'.""",
     "Discuss the causes and characteristics of tsunamis. How far has India's preparedness improved since 2004? (15 marks)",
     """Intro: define; long waves from sudden displacement of water; 26 December 2004.
      Causes: subduction earthquakes, volcanic collapse, landslides; Andaman-Sumatra and Makran zones for India.
      Characteristics: speed and wavelength in deep water, shoaling and drawback at the coast; draw the profile.
      Impact in 2004: over 10,000 deaths in India; Nicobar and Tamil Nadu; saline farmland, lost boats.
      Since then: Disaster Management Act 2005, ITEWC 2007, NDMA 2010 guidelines, drills, 'Tsunami Ready'.
      Gaps: minutes of lead time in the islands, non-seismic sources, coastal construction.
      Conclusion: detection is solved; dissemination and land use are the unfinished part. For 10 marks: merge impact into the intro.""",
     "India moved from no warning in 2004 to a regional warning provider; the remaining risk lies in last-mile communication and construction on exposed coasts.",
     """Discuss: causes and effects of tsunamis; wants mechanism, wave behaviour, examples.
      Explain: why tsunami waves grow near the coast; wants depth-speed relation and shoaling.
      Evaluate: India's tsunami early warning system; wants ITEWC, service-provider role, gaps.
      Examine: role of mangroves and coastal regulation in mitigation; wants evidence and limits.
      Compare: tsunami and storm surge; wants cause, warning time, area affected.""",
     extra={"core": [ts]},
     pre=("pre-geo-movements-of-ocean-water", "Movements of ocean water: waves, tides and currents", "wave terminology and tide types",
          "Mains: causes, coastal behaviour, India's exposure and warning system")))

    # ---- Volcanism ---------------------------------------------------------
    d = D(580, 220, "Volcano and intrusive forms")
    d.rect(20, 110, 540, 100, fill=LO).line(20, 110, 560, 110, w=2)
    d.poly("200,110 280,30 300,30 380,110", fill=LG)
    d.path("M400,210 Q420,165 480,170 Q540,172 555,210 Z", fill=ORG, stroke=GREY, op=0.7)
    d.ell(290, 185, 90, 20, fill=ORG, stroke=GREY).line(290, 165, 290, 32, color=ORG, w=4)
    d.rect(400, 140, 120, 8, fill=ORG, stroke=GREY).rect(150, 112, 8, 70, fill=ORG, stroke=GREY)
    d.path("M60,160 Q100,125 140,160 Z", fill=ORG, stroke=GREY)
    d.t(290, 22, "Crater", 11).t(395, 70, "Cone of lava and ash", 11, anchor="start").t(302, 90, "Vent", 10, anchor="start")
    d.t(290, 189, "Magma chamber", 11).t(460, 134, "Sill (horizontal)", 10).t(165, 200, "Dyke (vertical)", 10)
    d.t(100, 176, "Laccolith (dome)", 10).t(478, 198, "Batholith: large, deep mass", 10)
    vo = d.fig("volcano", "Section through a volcano showing crater, vent and magma chamber, with a sill, a dyke and a laccolith intruded in the surrounding rock.",
               "Extrusive forms above the surface, intrusive forms below; sills lie along beds, dykes cut across them.")
    visual("gs1-wg-volcanism", "dimensions", "map", "World distribution of active volcanoes showing the Pacific Ring of Fire, the Mid-Atlantic Ridge and Iceland, the Mediterranean volcanoes, the East African Rift and the Hawaii and Réunion hotspots; Barren Island and Narcondam marked",
           "Geological Survey of India; Smithsonian Institution Global Volcanism Program", "Volcanoes follow plate boundaries; hotspots are the exception.")
    notes.append(N("gs1-wg-volcanism", "Volcanism: types, landforms, distribution and effects", "2a7ac40c",
     "Magma chemistry decides whether a volcano flows or explodes; volcanoes cluster on plate boundaries, and they both endanger and enrich the regions around them.",
     [P11 + ", Chapter 3 (Interior of the Earth: volcanoes and volcanic landforms)", "United States Geological Survey, Volcano Hazards Program: types of volcanic hazards",
      "Geological Survey of India, reports on Barren Island and Narcondam", "World Meteorological Organization and International Civil Aviation Organization, International Airways Volcano Watch"],
     """magma | How does magma type control eruption style? | Basaltic magma is fluid and low in silica, so it flows quietly; andesitic and rhyolitic magma is viscous and gas-rich, so it explodes. | core
      shield | Give an example of a shield volcano and a composite volcano. | Shield: Mauna Loa, Hawaii. Composite: Fuji, Vesuvius, Mayon. | dimensions
      flood | What are flood basalt provinces? | Vast sheets of fluid lava from fissures; the Deccan Traps are India's example. | dimensions
      intrusive | Name the intrusive forms. | Batholith, laccolith, lopolith, phacolith, sill and dyke. | core
      ring | Where are most active volcanoes? | On the Pacific Ring of Fire, with about three-quarters of the world's active and dormant volcanoes. | dimensions
      india | Which is India's only active volcano? | Barren Island in the Andaman Sea, active again since 1991; Narcondam nearby is dormant. | dimensions
      tambora | Which eruption caused the 'year without a summer'? | Tambora, Indonesia, in 1815; global cooling and crop failure followed in 1816. | value-adds""",
     """Definition: Volcanism covers the movement of magma toward the surface and its eruption as lava, ash, gas and pyroclasts.
      Source: Magma from the **asthenosphere**; melting is caused by pressure release (ridges), water from subducting slabs, or plumes.
      Magma types: **Basaltic** (fluid, effusive) and **andesitic to rhyolitic** (viscous, explosive).
      Extrusive landforms: Shield, composite cone, cinder cone, caldera, lava plateau.
      Intrusive landforms: **Batholith, laccolith, lopolith, phacolith, sill, dyke**.
      Status: Active, dormant, extinct; a long repose does not mean safety.""",
     """Divergent boundary | Basaltic fissure eruptions build ridges | Iceland; Mid-Atlantic Ridge
      Subduction zone | Explosive composite cones in arcs | Andes, Japan, Indonesia, Cascades; Barren Island
      Hotspot | Shield volcanoes in a chain | Hawaii; Réunion and the Deccan Traps
      Continental rift | Mixed styles in a widening rift | Kilimanjaro, Nyiragongo in the East African Rift
      Hazards | Lava, pyroclastic flow, lahar, ash, gas, tsunami | Nevado del Ruiz lahar, 1985, about 23,000 deaths
      Benefits | Fertile soil, geothermal power, minerals, new land, tourism | Java's rice terraces; Iceland's heating; Deccan regur
      Climate | Sulphate aerosols cool the surface for one to three years | Pinatubo, 1991, cooled the globe by about 0.5°C""",
     """Deccan Traps | about 66 million years ago | Flood basalt; black soil; mass-extinction debate
      Tambora | 1815 | Largest eruption in recorded history; 1816 famine
      Krakatoa | 1883 | Caldera collapse and tsunami
      Nevado del Ruiz | 1985 | Lahars; failure to act on warnings
      Pinatubo | 1991 | Successful evacuation; global cooling measured
      Barren Island | 1991 | Renewed activity after about two centuries
      Eyjafjallajokull, Iceland | 2010 | Ash closed European airspace for days
      Hunga Tonga-Hunga Ha'apai | 2022 | Submarine blast; tsunami and stratospheric water vapour
      Volcanic Explosivity Index | 1982 | Scale 0 to 8 for comparing eruptions""",
     """Dense settlement: Fertile slopes attract farmers; cities such as Naples lie beside active cones.
      Uncertain forecasts: Eruptions can be anticipated from tremors, swelling and gas, but timing and size remain uncertain.
      Cascading hazards: Lahars, tsunamis and ash travel far beyond the volcano.
      Aviation: Ash damages jet engines; closures disrupt global travel and trade.
      Monitoring gaps: Many volcanoes in developing countries and under the sea have no instruments.
      India: Low direct risk, but Indonesian eruptions can send tsunami and ash toward the Andaman and Nicobar Islands.""",
     """Done: Geological Survey of India and the Navy observe Barren Island; INCOIS watches for volcanic tsunamis.
      Done: Volcanic Ash Advisory Centres under the International Airways Volcano Watch route aircraft away from plumes.
      USGS practice: Hazard-zone maps and alert levels around each volcano, with rehearsed evacuation, as at Pinatubo.
      Sendai Framework: Multi-hazard early warning that includes volcanic and cascading events.
      Use of benefits: Geothermal energy from volcanic and rift regions; India is studying Puga and the Andaman arc.
      Research: Satellite radar and gas sensing to watch unmonitored volcanoes.""",
     "Discuss the global distribution of volcanoes in relation to plate boundaries, and examine the effects of volcanic eruptions on regional environment and economy. (15 marks)",
     """Intro: volcanism defined; magma type decides eruption style.
      Distribution: Ring of Fire at subduction zones; ridges and Iceland; East African Rift; hotspots as the intraplate exception.
      Landforms: shield, composite cone, caldera, flood basalt; intrusive forms; draw the section.
      Harmful effects: lava, pyroclastic flows, lahars, ash, tsunami; Nevado del Ruiz 1985, Hunga Tonga 2022.
      Climate and economy: Tambora 1815, Pinatubo 1991; aviation shutdown of 2010.
      Benefits: soils of Java and the Deccan, geothermal power, minerals, tourism.
      Conclusion: living with volcanoes needs monitoring and zoning. For 10 marks: distribution plus a two-column effects table.""",
     "Volcanoes trace plate boundaries and hotspots; their eruptions destroy locally and can cool the globe, yet their soils and heat sustain dense populations.",
     """Discuss: distribution of volcanoes; wants boundary types, belts, hotspot exception.
      Explain: types of volcanoes or intrusive landforms; wants magma viscosity as the organising idea.
      Examine: effects of eruptions on climate and economy; wants dated examples.
      Account for: fertility and dense population of volcanic regions; wants Java, Deccan, Italy.
      Comment: relevance of volcanism to India; wants Barren Island, Deccan Traps, tsunami link.""",
     extra={"core": [vo]},
     pre=("pre-geo-volcanism", "Volcanism: volcano types, intrusive forms and world distribution", "the type-by-type facts and volcano list",
          "Mains: link to plate boundaries, effects on environment and economy")))

    # ---- Weathering --------------------------------------------------------
    notes.append(N("gs1-wg-weathering", "Weathering: types, controls and significance", "28d9692e",
     "Weathering breaks rock where it stands, by physical, chemical and biological means set by climate and rock type; it makes soil and ore, and pollution now speeds it on monuments.",
     [P11 + ", Chapter 6 (Geomorphic Processes: weathering)", "Indian Council of Agricultural Research, National Bureau of Soil Survey and Land Use Planning: Soils of India",
      "M. C. Mehta v. Union of India (Taj Trapezium case), Supreme Court, 1996", "Archaeological Survey of India, Science Branch: conservation of monuments"],
     """define | How does weathering differ from erosion? | Weathering is in-situ breakdown with little or no movement of material; erosion involves removal by a mobile agent. | core
      physical | Name four physical weathering processes. | Unloading and exfoliation, thermal expansion and contraction, frost wedging (freeze-thaw), and salt crystal growth. | dimensions
      chemical | Name the main chemical weathering processes. | Solution, carbonation, hydration, hydrolysis, oxidation and reduction. | dimensions
      climate | Which climate favours which type? | Hot, wet climates favour deep chemical weathering; cold and dry climates favour physical weathering. | core
      laterite | How does laterite form? | Intense leaching under alternate wet and dry tropical conditions removes silica and bases, leaving iron and aluminium oxides. | dimensions
      enrich | What is enrichment by weathering? | Leaching removes some material and concentrates the valuable residue, as in bauxite and iron and manganese ores. | dimensions
      taj | Which case dealt with weathering of the Taj Mahal? | M. C. Mehta v. Union of India (1996): industries in the Taj Trapezium Zone to shift to cleaner fuel or relocate. | value-adds""",
     """Definition: Mechanical disintegration and chemical decomposition of rock **in situ** through the action of weather and climate.
      Three groups: **Physical** (no chemical change), **chemical** (new minerals form), **biological** (plants, animals, microbes, humans).
      Controls: Climate first; then rock composition and structure (joints, bedding), slope, vegetation and time.
      Product: **Regolith**, the weathered mantle that becomes soil; depth is greatest in the humid tropics.
      Place in denudation: Weathering prepares material; mass wasting and erosion remove it.""",
     """Exfoliation and unloading | Outer shells peel as pressure is released or as the surface heats and cools | Granite domes and tors of the Deccan; Hampi boulders
      Frost wedging | Water freezes in cracks and expands about 9 per cent | Scree slopes of the Himalaya and Ladakh
      Salt weathering | Crystals grow in pores | Honeycombed rock on coasts; Konark Sun Temple
      Carbonation and solution | Carbonic acid dissolves limestone | Karst caves of Meghalaya and Borra
      Oxidation and hydration | Iron minerals rust and swell | Red soils on peninsular crystalline rock
      Leaching (tropical) | Silica and bases removed; oxides remain | Laterite of Kerala and the Western Ghats; bauxite of Odisha
      Biological | Roots pry, organic acids dissolve | Lichens on bare rock; quarrying and acid rain by humans""",
     """Peltier's weathering regions | 1950 | Type and intensity from temperature and rainfall
      Laterite named by Buchanan | 1807 | From Malabar; cut as brick, hardens in air
      Taj Trapezium Zone | 1996 | About 10,400 sq km around Agra with emission curbs
      Mud-pack treatment (ASI) | since 1994 | Fuller's earth poultice to remove yellowing of Taj marble
      Soil formation rate | standing | Centuries to form a few centimetres; loss is far quicker
      Supergene enrichment | standing | Secondary concentration of copper and iron ores near the surface
      National Clean Air Programme | 2019 | Cuts in particulates and sulphur and nitrogen oxides that corrode stone
      Enhanced rock weathering | recent research | Crushed basalt on fields to draw down carbon dioxide
      Silicate weathering thermostat | long-term | Removes carbon dioxide over millions of years""",
     """Accelerated decay: Sulphur and nitrogen oxides form acids that attack marble and limestone monuments.
      Coastal heritage: Salt spray and rising humidity damage Konark, Mahabalipuram and Elephanta.
      Soil loss: Erosion strips in decades what weathering took centuries to make.
      Slope failure: Deeply weathered mantle on Western Ghats slopes fails in extreme rain.
      Climate shift: Warmer, wetter conditions change weathering rates in the Himalaya and permafrost zones.
      Leached soils: Lateritic soils are acidic and poor in nutrients; they need liming and organic matter.""",
     """Done: Taj Trapezium Zone curbs after the 1996 judgment; ASI chemical conservation and mud-pack cleaning.
      Done: Soil Health Card scheme (2015) to correct acidity and nutrient loss in weathered soils.
      Supreme Court (1996): Polluter pays and precautionary principles applied to protect heritage.
      ASI Science Branch: Monitor air quality and salts at coastal monuments; use breathable water repellents.
      Soil conservation: Contour bunding, cover crops and watershed development to hold the regolith.
      Hazard mapping: Record weathering depth in landslide zonation of the Western Ghats and Himalaya.""",
     "Distinguish between physical and chemical weathering and explain how climate controls them. Why is weathering significant for humans? (15 marks)",
     """Intro: weathering is in-situ breakdown; the first step of denudation.
      Physical: exfoliation, frost wedging, salt growth; rock breaks without change of composition; deserts and high mountains.
      Chemical: carbonation, hydrolysis, oxidation; new minerals; humid tropics; karst and laterite.
      Climate control: temperature and moisture set type and depth (Peltier); rock type and joints modify.
      Significance: soil, bauxite and ore enrichment, landforms, building stone; carbon dioxide drawdown.
      Concerns: monument decay (Taj, Konark), soil loss, slope failure.
      Conclusion: a slow natural process that underlies farming and mining. For 10 marks: a comparison table and three points of significance.""",
     "Climate decides whether rocks shatter or rot; either way weathering yields the soil, ores and landforms on which settlement depends, and pollution has made it a heritage concern.",
     """Distinguish: physical and chemical weathering; wants processes, climates, landforms in a table.
      Explain: role of climate in weathering; wants humid tropics against arid and cold regions.
      Discuss: economic significance of weathering; wants soil, bauxite, laterite, enrichment.
      Examine: weathering of monuments; wants acid deposition, salts, the Taj Trapezium judgment.
      Account for: formation of laterite or karst; wants conditions and Indian locations.""",
     pre=("pre-geo-geomorphic-processes-and-landforms", "Geomorphic processes and landforms: agents, erosional and depositional features", "process definitions",
          "Mains: climate control, economic significance and monument decay")))

    # ---- World climate types -----------------------------------------------
    visual("gs1-wg-world-climate-types", "dimensions", "map", "World map of Koeppen climate groups A, B, C, D, E and H with the Mediterranean (Cs) regions of California, central Chile, the Cape, south-west Australia and the Mediterranean basin highlighted",
           "India Meteorological Department; National Atlas and Thematic Mapping Organisation", "Climate belts run east to west, bent by continentality, currents and relief; the five Mediterranean regions all lie on western margins at 30° to 40°.")
    notes.append(N("gs1-wg-world-climate-types", "World climate types: Koeppen's scheme and the natural regions", "f717d1c6",
     "Koeppen sorts climates by temperature and rainfall into five groups that match vegetation; each natural region supports a typical economy, and the zones are shifting with warming.",
     [P11 + ", Chapter 11 (World Climate and Climate Change)", H12 + ", Chapters 4 and 5 (Primary Activities)", "IPCC Sixth Assessment Report, Working Group I (2021), Chapter 12 and Atlas",
      "India Meteorological Department, Climate of India (Koeppen classification of Indian stations)"],
     """groups | Name Koeppen's five main groups. | A tropical humid, B dry, C warm temperate, D cold snow-forest, E polar; H is added for highlands. | core
      basis | On what did Koeppen base his scheme? | Mean monthly and annual temperature and rainfall, with boundaries chosen to match vegetation limits (empirical). | core
      a18 | What temperature defines the A group? | Mean temperature of the coldest month is 18°C or higher. | core
      med | Where is Mediterranean climate found and what marks it? | Western margins at 30° to 40°; dry summer under the subtropical high, wet winter from the westerlies. | dimensions
      monsoon | How is monsoon climate coded? | Am: a short dry season with heavy seasonal rain; Cwa or Cwg on the Ganga plain. | dimensions
      thorn | How does Thornthwaite's scheme differ? | It uses potential evapotranspiration and a moisture index (1948), so it suits water-balance and crop studies. | value-adds
      taiga | Which climate carries the world's largest forest belt? | Subarctic or taiga (Dfc), across Canada and Siberia, with softwood lumbering. | dimensions""",
     """Schemes: **Empirical** (Koeppen, 1918, from observed data), **genetic** (by cause, such as air masses), **applied** (Thornthwaite, 1948, water balance).
      Koeppen groups: **A** coldest month at or above 18°C; **B** evaporation exceeds rainfall; **C** coldest month between minus 3°C and 18°C; **D** coldest month below minus 3°C; **E** all months below 10°C.
      Second and third letters: Rainfall season (f no dry season, m monsoon, w winter dry, s summer dry) and heat (h hot, k cold; a to d for summer warmth).
      Natural region: A climate type with its vegetation, soil and characteristic way of life.""",
     """Equatorial (Af) | Hot, wet all year; convectional rain | Amazon, Congo, Indonesia | Rainforest; plantations of rubber, oil palm
      Monsoon and savanna (Am, Aw) | Seasonal rain; dry winter | South Asia; Sudan, Llanos, Campos | Rice; tall grass, cattle
      Hot desert and steppe (BW, BS) | Under 25 cm to 50 cm rain | Sahara, Thar, Atacama; Prairie margins, Central Asia | Oasis farming; ranching, dry wheat
      Mediterranean (Cs) | Dry summer, wet winter | California, central Chile, Cape, south-west Australia | Citrus, olives, vineyards
      China and British types (Cfa, Cfb) | Rain all year; hot or cool summer | South-east China, south-east USA; north-west Europe | Rice and cotton; dairy and mixed farming
      Taiga and tundra (Df, ET) | Long severe winter; permafrost in the north | Siberia, Canada; Arctic coast | Lumbering, furs; reindeer herding""",
     """Koeppen | 1918 | Five groups; revised with Geiger, 1936
      Thornthwaite | 1948 | Potential evapotranspiration; moisture index
      Trewartha | 1968 | Modified Koeppen with a separate subtropical group
      India on Koeppen's map | standing | Amw west coast, Aw peninsula, As Coromandel, BWhw Thar, BShw rain shadow, Cwg Ganga plain, Dfc Arunachal, E high Himalaya
      UN Convention to Combat Desertification | 1994 | Drylands (B climates) cover about 40 per cent of land
      IPCC AR6 | 2021 | Climate zones shifting poleward and upslope; Arctic warming fastest
      Sahel drought | 1968 to 1980s | Southward shift of rain belts; famine and migration
      Paris Agreement | 2015 | Temperature goal that bounds future zone shifts""",
     """Shifting zones: Warming moves boundaries poleward; tundra shrinks and drylands expand at their margins.
      Fixed thresholds: Koeppen's limits are arbitrary and ignore causes such as air masses and pressure systems.
      Averages hide extremes: Two places with the same means can differ in rainfall intensity and variability.
      Highlands: Mountain climates change over short distances and fit no single class.
      Livelihood stress: Mediterranean regions face fire and drought; monsoon regions face erratic onset.
      Data: Sparse stations in deserts, oceans and polar areas weaken the maps.""",
     """Done: IMD and ICAR use agro-climatic and agro-ecological zoning, built on Thornthwaite-type water balance, for crop planning.
      Done: National Mission for Sustainable Agriculture (2014) under the NAPCC for dryland and rain-fed regions.
      IPCC AR6: Adaptation by region: heat-tolerant crops, water storage, fire management.
      UNCCD: Land degradation neutrality by 2030; India has pledged to restore 26 million hectares.
      Updating maps: Reclassify climate normals every decade (WMO) so plans track the moving zones.
      Planning use: Match cropping, building codes and disease surveillance to the projected, not the past, climate.""",
     "Describe the main features of Koeppen's classification of climate. How do the natural regions it identifies shape economic activity? (15 marks)",
     """Intro: empirical scheme of 1918 based on temperature and rainfall; boundaries tied to vegetation.
      Scheme: five groups A to E, plus H; second and third letters; give three codes with meaning.
      Regions and economy (table): equatorial plantations, savanna ranching, Mediterranean orchards, temperate grassland wheat, taiga lumbering.
      India: Amw, Aw, BWhw, Cwg on one map; monsoon as the dominant type.
      Merits and limits: simple and measurable; ignores causes, arbitrary limits, weak for highlands.
      Change: zones are moving poleward (IPCC AR6); economies built on them must adapt.
      Conclusion: a still-useful first map of the world's climates. For 10 marks: scheme plus a four-row region table.""",
     "Koeppen's temperature and rainfall classes map onto vegetation and farming systems, which is why each natural region has a typical economy; warming is redrawing the boundaries.",
     """Describe: Koeppen's scheme; wants groups, criteria, letter codes, merits and limits.
      Discuss: characteristics and economy of a natural region (Mediterranean, savanna, taiga); wants climate, vegetation, activity.
      Account for: Mediterranean regions lying on western margins; wants shifting pressure belts.
      Compare: Koeppen with Thornthwaite; wants basis and use.
      Examine: evidence of shifting climate zones; wants AR6 findings and consequences.""",
     dim_cols="Natural region | Climate | Where | Vegetation and economy",
     pre=("pre-geo-world-climate-and-climate-change", "World climate: Koeppen's types, natural regions and climate change", "the code table and region list",
          "Mains: scheme with merits and limits, region-economy link, shifting zones")))

    # ---- World physiographic divisions and wetlands -------------------------
    visual("gs1-wg-world-physiographic-divisions-and-wetlands", "dimensions", "map", "World map of major wetlands: Pantanal, Okavango Delta, the Sudd, Everglades, Sundarbans, Mesopotamian Marshes, West Siberian Lowland, Tonle Sap and Kakadu, over the physiographic divisions of each continent",
           "Ministry of Environment, Forest and Climate Change (Wetlands Division); Ramsar Sites Information Service", "The great wetlands lie in interior basins, deltas and floodplains of the lowland divisions.")
    notes.append(N("gs1-wg-world-physiographic-divisions-and-wetlands", "World physiographic divisions and the great wetlands", "c1d515a2",
     "Each continent repeats a pattern of young mountains, old shields and lowland basins; the lowlands hold the great wetlands, which buffer floods and store carbon but are vanishing fast.",
     ["Convention on Wetlands of International Importance (Ramsar, 1971), Articles 1 to 3", "Ramsar Convention Secretariat, Global Wetland Outlook (2018; special edition 2021)",
      "Wetlands (Conservation and Management) Rules, 2017", P11 + ", Chapter 4; NCERT Class VIII, Resources and Development (continents and landforms)"],
     """pattern | What three structural elements recur in every continent? | Young fold mountains on one margin, an old stable shield or plateau, and lowland plains or basins between or beside them. | core
      ramsar | When and where was the Ramsar Convention signed? | On 2 February 1971 at Ramsar, Iran; in force from 1975. 2 February is World Wetlands Day. | core
      define | How does Ramsar define a wetland? | Marsh, fen, peatland or water, natural or artificial, static or flowing, fresh to salt, including marine water not deeper than six metres at low tide. | core
      pantanal | Which is the largest tropical wetland? | The Pantanal, in Brazil, Bolivia and Paraguay, on the upper Paraguay River. | dimensions
      okavango | What is unusual about the Okavango? | It is an inland delta in Botswana: the river ends in the Kalahari and never reaches the sea. | dimensions
      loss | How fast are wetlands being lost? | About 35 per cent of natural wetlands were lost between 1970 and 2015, three times the rate of forest loss (Global Wetland Outlook, 2018). | issues
      montreux | What is the Montreux Record? | The register of Ramsar sites whose ecological character is changing; India's entries are Keoladeo and Loktak. | value-adds""",
     """Physiographic pattern: **Fold-mountain belt, shield or plateau, lowland basin** in each continent; coasts and island arcs complete it.
      Wetland: Land saturated or flooded long enough to develop hydric soil and water-loving vegetation; transitional between land and water.
      Legal anchor: **Ramsar Convention, 1971**; 'wise use' of all wetlands; three pillars: wise use, listing of sites, international cooperation.
      India: Party since **1982**; Wetlands (Conservation and Management) Rules, **2017**, with State wetland authorities.
      Why linked: Wetlands form where relief is low and drainage slow, that is in the lowland divisions, deltas and rift floors.""",
     """North America | Western Cordillera, Canadian Shield and Appalachians, Central Lowlands | Everglades; Mississippi delta; Hudson Bay Lowland peat
      South America | Andes, Guiana and Brazilian Highlands, Orinoco-Amazon-Parana basins | Pantanal; Amazon varzea; Llanos
      Africa | Atlas, plateau continent with the Great Rift, Congo and Chad basins | Okavango Delta; the Sudd on the White Nile; Lake Chad
      Europe | Alpine system, Scandinavian and central uplands, North European Plain | Danube Delta; Camargue; Wadden Sea
      Asia | Himalayan and central mountain knot, Deccan and Arabian plateaus, Siberian and river plains | West Siberian peatlands; Sundarbans; Tonle Sap; Mesopotamian Marshes
      Australia | Eastern Highlands, Western Plateau, Central Lowlands | Kakadu; Lake Eyre basin; Murray-Darling wetlands""",
     """Ramsar Convention | 1971 | Only global treaty for a single ecosystem
      Montreux Record | 1990 | Sites under threat; Chilika was removed in 2002 after restoration
      Sundarbans | 1987, 1997 | UNESCO World Heritage in India and Bangladesh; largest mangrove forest
      Okavango Delta | 2014 | Thousandth UNESCO World Heritage site
      National Wetland Inventory and Assessment (ISRO) | 2011 | About 15.26 million hectares, 4.6 per cent of India's area
      Wetlands Rules | 2017 | Prohibited activities; State authorities notify wetlands
      Global Wetland Outlook | 2018 | 35 per cent loss since 1970
      Amrit Dharohar | 2023 | Budget scheme for community-led care of Ramsar sites
      Wetland City Accreditation | 2025 | Indore and Udaipur, the first Indian cities listed""",
     """Conversion: Drainage for farms, cities and aquaculture is the largest cause of loss; urban lakes are filled or encroached.
      Altered flow: Dams and diversions starve floodplains and deltas, as in the Mesopotamian Marshes and the Indus delta.
      Pollution: Sewage and farm run-off cause eutrophication; Loktak and many urban lakes are affected.
      Climate: Peat dries and burns, releasing carbon; sea-level rise squeezes mangroves against embankments.
      Weak notification: Few of India's inventoried wetlands are legally notified under the 2017 Rules.
      Valuation gap: Flood storage, recharge and fisheries do not enter land-use decisions.""",
     """Done: National Plan for Conservation of Aquatic Ecosystems (2013); Amrit Dharohar and MISHTI (2023); wetland health cards.
      Done: Chilika restoration by opening a new mouth in 2000, cited by Ramsar as a model.
      Supreme Court (M. K. Balakrishnan v. Union of India, 2017): Protect the wetlands mapped in the national inventory.
      Wetlands Rules, 2017: Notify wetlands with zone of influence; integrated management plans by State authorities.
      Ramsar wise use: Manage at river-basin scale, with environmental flows for floodplains and deltas.
      Kunming-Montreal Framework (2022): Restore 30 per cent of degraded inland waters by 2030.""",
     "Wetlands are among the most productive yet most threatened ecosystems. Discuss their distribution in relation to physiography and the measures for their wise use. (15 marks)",
     """Intro: Ramsar definition; 35 per cent lost since 1970.
      Distribution and physiography: interior basins (Pantanal, Sudd, Okavango), deltas (Sundarbans, Danube), glaciated lowlands and peat (Siberia, Hudson Bay), coasts.
      Functions: flood buffer, recharge, water purification, carbon store, fisheries, bird flyways.
      Threats: drainage, dams, pollution, climate change; Mesopotamian Marshes, Loktak.
      Measures: Ramsar wise use and Montreux Record; India's 2017 Rules, Amrit Dharohar, Chilika model.
      Gaps: notification, basin-scale planning, valuation.
      Conclusion: treat wetlands as infrastructure, not wasteland. For 10 marks: drop the gaps head.""",
     "Wetlands occupy the low, slow-draining parts of every continent and provide flood control, water and carbon storage; wise use requires legal notification and basin-scale water management.",
     """Discuss: distribution and importance of wetlands; wants named world wetlands tied to relief.
      Describe: physiographic divisions of a continent; wants three or four units with one feature each.
      Examine: causes of wetland loss; wants conversion, flow change, pollution, climate.
      Evaluate: the Ramsar approach and India's Wetlands Rules; wants achievements and limits.
      Comment: wetlands as natural infrastructure for cities; wants floods of Chennai, Bengaluru, Srinagar.""",
     dim_cols="Continent | Physiographic divisions | Major wetlands",
     extra={"value-adds": [FIG(F("ramsar-count", "Ramsar sites in India", "100 by mid-2026 (26 in 2014); the largest number in Asia", "2026-07-01", "Ministry of Environment, Forest and Climate Change; Ramsar Sites Information Service"))]},
     pre=("pre-geo-env-wetlands-and-ramsar-sites", "Wetlands and Ramsar sites", "the Indian site list and the Rules in detail",
          "Mains: world wetlands tied to continental relief; loss and wise use")))
    return notes
