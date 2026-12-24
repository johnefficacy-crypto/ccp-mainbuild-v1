"""MAINS-GS1-GEO part 6: 'Recent developments' units of World Physical Geography (3) and the first three of the India topic.
Standing background first; every dated development sits in a figures block (guide 9.4)."""
from part0_common import *

IMD = "India Meteorological Department"
WMO = "World Meteorological Organization"
USGS = "United States Geological Survey; National Centre for Seismology"


def build():
    notes = []

    # ---- Recent developments: atmospheric & coastal phenomena -----------------
    notes.append(N("gs1-wg-recent-atmospheric-and-coastal-phenomena", "Recent developments: atmospheric and coastal phenomena", "2071ecc9",
     "Warmer seas and air are producing cyclones that intensify faster, longer heatwaves and higher coastal water levels; recent events are best used as dated illustrations of that standing mechanism.",
     ["IPCC Sixth Assessment Report, Working Group I (2021), Chapters 11 and 12", WMO + ", State of the Global Climate 2024", IMD + ", Regional Specialised Meteorological Centre reports on cyclonic disturbances",
      "National Centre for Coastal Research, National Assessment of Shoreline Changes along the Indian Coast (2018 and updates)"],
     """ri | What is rapid intensification of a cyclone? | A rise in maximum sustained wind of about 30 knots (55 km per hour) or more within 24 hours. | core
      ar | What is an atmospheric river? | A long, narrow band of concentrated water vapour in the lower atmosphere that produces extreme rain or snow where it meets high ground. | core
      dome | What is a heat dome? | A stalled high-pressure ridge that traps and compresses hot air beneath it for days. | core
      burst | How does IMD define a cloudburst? | Rainfall of 10 cm or more in one hour over a small area of about 20 to 30 sq km. | core
      erosion | How much of India's coastline is eroding? | About 33.6 per cent over 1990 to 2018; about 26.9 per cent is accreting and the rest is stable (NCCR). | dimensions
      kalla | What is 'kallakkadal'? | Coastal flooding by swell waves from distant southern-ocean storms, without local wind; reported on the Kerala coast and forecast by INCOIS. | dimensions
      slr | How fast is global mean sea level rising? | About 4.7 mm a year in 2015 to 2024, double the rate of 1993 to 2002 (WMO). | dimensions""",
     """Scope: Short-lived, high-impact events in the atmosphere and at the land-sea margin: cyclones, storm surges, heatwaves, cloudbursts, swell surges, erosion.
      Standing mechanism: A warmer atmosphere holds about **7 per cent more moisture per degree**; warmer seas supply more energy to storms.
      IPCC AR6: Heat extremes and heavy precipitation have become more frequent and intense; the share of intense tropical cyclones is likely rising.
      Terms to define: **Rapid intensification**, **atmospheric river**, **heat dome**, **cloudburst**, **marine heatwave**, **compound event**.
      How to use events: Name, date, place and one number; then link to mechanism and to preparedness.""",
     """Tropical cyclones | Faster intensification; more Arabian Sea activity | Biparjoy (2023) lasted about 13 days; Otis (2023) strengthened to category 5 in a day
      Heatwaves | Longer spells under blocking highs | North and east India, April to June 2024; Pacific North-West, 2021
      Extreme rain | Cloudbursts and atmospheric rivers | Himalayan cloudbursts in the 2023 and 2025 monsoons
      Sea-level rise | Rate has doubled in three decades | About 4.7 mm a year in 2015 to 2024
      Coastal erosion | Sediment starvation plus higher water levels | About one-third of India's coast eroding; West Bengal worst affected
      Swell and surge | Remote swells and storm surges flood low coasts | Kallakkadal on the Kerala coast; surge with Amphan (2020)""",
     """IPCC AR6, Working Group I | 2021 | Attribution of extremes to warming
      Sendai Framework | 2015 | Multi-hazard early warning
      Coastal Regulation Zone Notification | 2019 | Hazard line; no-development zones
      NDMA heat-wave guidelines | 2019 | Heat Action Plans
      Early Warnings for All (UN) | 2022 | Universal coverage by 2027
      MISHTI | 2023 | Mangrove plantation along the coast as a bio-shield
      Mission Mausam | 2024 | Radars and forecasting upgrade
      Fifteenth Finance Commission | 2021 to 2026 | Mitigation funds; allocation for coastal and river erosion""",
     """Shrinking lead time: Rapid intensification near the coast leaves less time to evacuate.
      Compound events: Surge, high tide and river flood together; heat with humidity.
      Exposure: Ports, power plants and cities concentrate on low coasts.
      Hard defences: Seawalls and groynes move erosion down-drift and remove beaches.
      Displacement: Erosion victims have had no settled rehabilitation policy.""",
     """Done: IMD impact-based cyclone and heat warnings; INCOIS swell-surge and high-wave alerts; Doppler radar network on both coasts.
      Done: National Cyclone Risk Mitigation Project shelters; mangrove restoration under MISHTI.
      NDMA: Heat Action Plans with local thresholds; policy for mitigation and rehabilitation of people displaced by coastal and river erosion.
      NCCR: Shoreline management plans by sediment cell; soft measures such as beach nourishment before seawalls.
      Fifteenth Finance Commission: Dedicated funds for erosion mitigation and resettlement.""",
     "\"Recent cyclones and heatwaves reflect a changing baseline rather than isolated events.\" Discuss with examples, and assess India's preparedness. (15 marks)",
     """Intro: warmer air and sea shift the odds of extremes (IPCC AR6); define rapid intensification and heat dome.
      Cyclones: Arabian Sea trend, Biparjoy 2023; Bay of Bengal storms of 2024; short lead time.
      Heat and rain: long heat spells of 2024; cloudbursts; more moisture per degree of warming.
      Coast: sea-level rise at 4.7 mm a year; one-third of coastline eroding; swell surges.
      Preparedness: IMD and INCOIS warnings, shelters, Heat Action Plans, CRZ 2019, MISHTI.
      Gaps: livelihoods, erosion displacement, urban heat, last-mile alerts.
      Conclusion: plan for the new baseline, not the old averages. For 10 marks: two phenomena with one example each, then preparedness.""",
     "Recent cyclones, heatwaves and coastal flooding fit the pattern expected from warming; India's warning systems have matured, while protection of coasts, cities and livelihoods lags.",
     """Discuss: recent extreme events as evidence of change; wants mechanism first, events as illustration.
      Explain: a term in the news (heat dome, atmospheric river, cloudburst, rapid intensification); wants definition and one case.
      Examine: causes and consequences of coastal erosion in India; wants NCCR data and human causes.
      Assess: preparedness for cyclones or heatwaves; wants agencies, plans, gaps.
      Suggest measures: protecting coastal communities; wants soft and hard options, resettlement.""",
     extra={"dimensions": [FIG(
         F("biparjoy", "Cyclone Biparjoy", "Landfall near Jakhau Port, Kachchh, 15 June 2023, as a very severe cyclonic storm", "2023-06-15", IMD),
         F("remal", "Cyclone Remal", "Landfall between Sagar Island and Khepupara (West Bengal-Bangladesh coast), 26 May 2024", "2024-05-26", IMD),
         F("dana-fengal", "Cyclones Dana and Fengal", "Dana: Odisha coast near Bhitarkanika, 24-25 October 2024; Fengal: near Puducherry, 30 November 2024", "2024-11-30", IMD),
         F("melissa", "Hurricane Melissa", "Category 5 landfall in Jamaica, 28 October 2025", "2025-10-28", "United States National Hurricane Center; " + WMO),
         F("gmsl", "Rate of global mean sea-level rise", "About 4.7 mm a year in 2015 to 2024 (2.1 mm a year in 1993 to 2002)", "2025-03-19", WMO))]},
     pre=("pre-geo-atmospheric-circulation-and-weather-systems", "Weather systems: air masses, fronts, cyclones, jet streams and ENSO", "the standing definitions and scales",
          "Mains: recent events as dated illustrations; preparedness")))

    # ---- Recent developments: ocean & climate-system dynamics -------------------
    notes.append(N("gs1-wg-recent-ocean-and-climate-system-dynamics", "Recent developments: ocean and climate-system dynamics", "b31c1e99",
     "The ocean stores most of the excess heat of global warming; record ocean heat, a strong El Niño, mass coral bleaching and low sea ice in 2023 to 2025 show the coupled system shifting.",
     ["IPCC Sixth Assessment Report, Working Group I (2021), Chapter 9 (Ocean, Cryosphere and Sea Level Change)", WMO + ", State of the Global Climate 2024; El Niño/La Niña Updates",
      "IPCC Special Report on the Ocean and Cryosphere in a Changing Climate (2019)", "Ministry of Earth Sciences, Assessment of Climate Change over the Indian Region (2020), Chapter 10 (Indian Ocean warming)"],
     """heat | How much of the excess heat does the ocean absorb? | About 90 per cent of the heat trapped by greenhouse gases; ocean heat content reached a record in 2024. | core
      amoc | What is the AMOC? | The Atlantic Meridional Overturning Circulation: warm surface water flows north, sinks near Greenland and returns south at depth. | core
      amoc-ipcc | What does IPCC AR6 say about the AMOC? | Very likely to weaken this century; medium confidence that it will not collapse abruptly before 2100. | dimensions
      mhw | What is a marine heatwave? | A period of at least five days with sea surface temperature above the 90th percentile for that place and season. | core
      bleach | What causes coral bleaching? | Heat stress makes corals expel their symbiotic algae (zooxanthellae); prolonged stress kills the coral. | dimensions
      y2024 | How warm was 2024? | The warmest year on record, about 1.55°C above the 1850 to 1900 average (WMO); a single year does not breach the Paris goal. | dimensions
      io | Why does Indian Ocean warming matter for India? | It is among the fastest-warming basins; it affects monsoon rainfall, cyclone intensity, fisheries and sea level. | dimensions""",
     """Coupled system: Atmosphere, ocean, cryosphere, land and biosphere exchange heat, water and carbon; the ocean is the slow, high-capacity store.
      Ocean's role: Absorbs about **90 per cent** of excess heat and about a quarter of emitted carbon dioxide; redistributes heat by currents.
      Modes of variability: **ENSO** (Pacific), **Indian Ocean Dipole**, Madden-Julian Oscillation; they sit on top of the warming trend.
      Overturning: The **thermohaline circulation**, of which the **AMOC** is the Atlantic limb, depends on cold, salty water sinking at high latitudes.""",
     """Ocean heat content | Record highs year after year | Drives sea-level rise by thermal expansion and fuels cyclones
      ENSO | Strong El Niño of 2023-24 on a warm background | 2023 monsoon at 94 per cent of average; record global temperature in 2024
      Marine heatwaves | More frequent, longer, more intense | Mass coral bleaching; fish kills; Lakshadweep reefs affected in 2024
      AMOC | Freshwater from melting ice weakens sinking | Would cool north-west Europe and shift tropical rain belts
      Sea ice | Arctic decline; Antarctic record lows since 2023 | Less reflection, more absorption of heat
      Indian Ocean | Rapid warming, stronger dipole events | Monsoon variability; Arabian Sea cyclones; lower productivity""",
     """Broecker, 'great ocean conveyor' | 1987 | Global overturning circulation
      Gilbert Walker, Southern Oscillation | 1920s | Origin of ENSO science
      Argo float programme | 2000 | Ocean heat measured to 2,000 m
      IPCC ocean and cryosphere report | 2019 | Marine heatwaves doubled in frequency since 1982
      UN Decade of Ocean Science | 2021 to 2030 | Observation and capacity
      Deep Ocean Mission | 2021 | Indian ocean-climate advisory services among six themes
      High Seas (BBNJ) Agreement | 2023 | Marine protected areas beyond national waters
      INCOIS marine heatwave advisory service | 2023 | Daily monitoring for Indian seas""",
     """Committed change: Ocean heat already stored will raise sea level for centuries even if emissions stop.
      Threshold uncertainty: The timing of an AMOC slowdown or ice-sheet loss cannot be fixed; studies differ widely.
      Monsoon predictability: A warming Indian Ocean alters the land-sea contrast that drives the monsoon.
      Reef loss: Repeated bleaching leaves too little time to recover; fisheries and coastal protection suffer.
      Misreading single years: One year above 1.5°C is variability plus trend, not a breach of the Paris goal.""",
     """Done: INCOIS ocean state forecasts, coral bleaching alerts and marine heatwave advisories; moored buoy network in the Indian Ocean.
      Done: Deep Ocean Mission; India's participation in Argo and the Indian Ocean Observing System.
      IPCC AR6: Rapid emission cuts lower the risk of crossing thresholds; every tenth of a degree matters.
      Reef management: Cut local stress (pollution, overfishing) to give corals a chance to recover; protect refuge reefs.
      Forecasting: Use both Pacific and Indian Ocean states in monsoon and cyclone outlooks.""",
     "Why is the ocean called the memory of the climate system? Discuss recent changes in ocean dynamics and their implications for India. (15 marks)",
     """Intro: the ocean stores about 90 per cent of excess heat and releases it slowly.
      Recent signals: record ocean heat, El Niño of 2023-24, 2024 at about 1.55°C, global coral bleaching, low Antarctic sea ice.
      Circulation: thermohaline conveyor; AMOC weakening (IPCC: very likely this century, no abrupt collapse expected before 2100).
      Indian Ocean: fast warming, marine heatwaves, dipole events.
      Implications for India: monsoon variability, stronger cyclones, sea-level rise, reef and fishery loss.
      Response: observation (Argo, buoys), INCOIS services, emission cuts, reef protection.
      Conclusion: ocean change is slow to start and slow to stop. For 10 marks: three signals, three implications.""",
     "Because the ocean absorbs and slowly releases heat, recent records in ocean temperature, bleaching and sea ice signal long-lasting change, with direct effects on India's monsoon, cyclones and coasts.",
     """Explain: role of oceans in regulating climate; wants heat and carbon uptake, currents.
      Discuss: a recent El Niño or marine heatwave and its effects; wants mechanism plus dated impact.
      Examine: AMOC slowdown and its possible consequences; wants IPCC confidence language, not alarm.
      Analyse: effects of Indian Ocean warming on India; wants monsoon, cyclones, fisheries.
      Comment: mass coral bleaching; wants cause, extent, measures.""",
     extra={"dimensions": [FIG(
         F("elnino-2023", "El Niño of 2023-24", "Onset declared in July 2023; ended by mid-2024; among the five strongest on record", "2024-06-03", WMO),
         F("warmest-2024", "Global mean temperature, 2024", "About 1.55°C above 1850 to 1900; warmest year in the record", "2025-01-10", WMO),
         F("bleaching", "Fourth global coral bleaching event", "Confirmed on 15 April 2024 by NOAA and the International Coral Reef Initiative; the most extensive on record", "2024-04-15", "NOAA Coral Reef Watch; International Coral Reef Initiative"),
         F("antarctic-ice", "Antarctic sea-ice minimum", "Record low of about 1.8 million sq km in February 2023", "2023-02-21", "United States National Snow and Ice Data Center; " + WMO))]},
     pre=("pre-geo-oceans-temperature-and-salinity", "Oceans: relief of the floor, temperature and salinity", "the standing facts on ocean temperature and salinity",
          "Mains: recent signals in the coupled system and implications for India")))

    # ---- Recent developments: volcanism & tectonic phenomena ---------------------
    notes.append(N("gs1-wg-recent-volcanism-and-tectonic-phenomena", "Recent developments: volcanism and tectonic phenomena", "dff19fcc",
     "Recent great earthquakes and eruptions sit exactly where plate theory predicts; what varies is the toll, which follows building quality, warning and preparedness more than magnitude.",
     ["United States Geological Survey, Earthquake Hazards Program: significant earthquake summaries", "National Centre for Seismology, Ministry of Earth Sciences: earthquake reports",
      "Smithsonian Institution Global Volcanism Program, Weekly Volcanic Activity Reports", "National Disaster Management Authority, Guidelines on Management of Earthquakes (2007)"],
     """turkiye | Which fault ruptured in the February 2023 Türkiye-Syria earthquakes? | The East Anatolian Fault, a transform boundary between the Anatolian and Arabian plates; magnitudes 7.8 and 7.5 on the same day. | dimensions
      sagaing | Which fault caused the March 2025 Myanmar earthquake? | The Sagaing Fault, a strike-slip boundary between the India and Sunda (Burma) plates; magnitude 7.7 near Mandalay. | dimensions
      kamchatka | What kind of event was the July 2025 Kamchatka earthquake? | A magnitude 8.8 megathrust rupture where the Pacific plate subducts; it set off Pacific-wide tsunami alerts. | dimensions
      hayli | Why was the Hayli Gubbi eruption notable? | The Ethiopian shield volcano in the Afar rift erupted in November 2025 with no confirmed eruption in the Holocene; its ash drifted across Arabia toward India. | dimensions
      iceland | Why does Iceland erupt so often? | It sits on the Mid-Atlantic Ridge over a hotspot; fissure eruptions on the Reykjanes peninsula have recurred since 2021. | dimensions
      supershear | What is a supershear rupture? | A rupture that travels faster than the shear waves it generates, concentrating damage along the fault; inferred for Myanmar, 2025. | core
      toll | What decides the death toll of an earthquake? | Depth, time of day, building quality and preparedness; magnitude alone does not. | issues""",
     """Standing frame: Earthquakes and volcanoes cluster on **plate boundaries**: subduction zones (largest events, explosive volcanoes), transforms (shallow strike-slip), ridges and rifts (basaltic eruptions).
      Reading an event: Plate setting, fault type, magnitude and depth, secondary hazards (tsunami, landslide, liquefaction), toll, lesson.
      India's stake: The Himalayan thrust, the Andaman-Sumatra subduction zone, the Sagaing Fault next door, and intraplate faults.
      Terms: **Megathrust**, **strike-slip**, **supershear rupture**, **aftershock sequence**, **fissure eruption**, **volcanic ash advisory**.
      Limit: No method predicts the time of an earthquake; eruptions usually give days to weeks of precursors.""",
     """Transform boundary | Long shallow strike-slip ruptures through populated valleys | Türkiye-Syria, 2023; Myanmar, 2025
      Subduction megathrust | Greatest magnitudes; tsunami | Kamchatka, 2025 (8.8); earlier Sumatra 2004, Tohoku 2011
      Collision zone | Thrust and normal faulting in and around Tibet | Tingri, Tibet, January 2025; Nepal, November 2023
      Rift and ridge volcanism | Fissure eruptions; ash from rare explosive phases | Reykjanes, Iceland, since 2021; Hayli Gubbi, Afar, 2025
      Arc volcanism | Explosive eruptions, lahars, tsunami risk | Ruang and Lewotobi, Indonesia, 2024; Hunga Tonga, 2022""",
     """Plate tectonics | 1967 | Why events lie where they do
      Indian Ocean tsunami | 2004 | Led to the Indian warning centre (2007)
      NDMA earthquake guidelines | 2007 | Codes, retrofitting, awareness
      Sendai Framework | 2015 | Build back better
      Operation Dost | 2023 | Indian relief and NDRF teams to Türkiye and Syria
      Operation Brahma | 2025 | Indian relief to Myanmar after the Mandalay earthquake
      IS 1893 seismic design code | 2016 | Zone factors for design; revision under way
      Volcanic Ash Advisory Centres | 1990s | Route aircraft away from ash, as after Hayli Gubbi""",
     """Buildings: Collapse of non-compliant buildings caused most deaths in Türkiye; enforcement, not the code, failed.
      Distant damage: Long-period waves and soft soil brought down a tower in Bangkok, about 1,000 km from the Myanmar rupture.
      Access: Conflict and sanctions slowed relief in Syria, Myanmar and Afghanistan.
      Himalayan strain: The central seismic gap remains unruptured beneath growing hill towns and dams.
      Monitoring gaps: Remote volcanoes such as Hayli Gubbi had no ground instruments.""",
     """Done: National Centre for Seismology network; microzonation of major cities; Indian Tsunami Early Warning Centre alerts after Kamchatka-type events.
      Done: NDRF deployments abroad under Operation Dost and Operation Brahma; India as first responder in the neighbourhood.
      NDMA (2007): Enforce codes through municipal by-laws; retrofit schools and hospitals; train masons and engineers.
      BIS: Periodic revision of the zoning map and design code with new hazard data.
      Lessons to cite: Soft-soil amplification in the Ganga plain and Kolkata; building audits in Zone IV and V cities.""",
     "\"Recent earthquakes confirm that hazard is geological but disaster is man-made.\" Discuss with examples from 2023 to 2025, and draw lessons for India. (15 marks)",
     """Intro: plate boundaries fix where earthquakes occur; the toll varies with human factors.
      Türkiye-Syria 2023: East Anatolian transform; 7.8 and 7.5; tens of thousands dead; code enforcement failure.
      Myanmar 2025: Sagaing Fault; 7.7; supershear rupture; distant collapse in Bangkok.
      Kamchatka 2025: 8.8 megathrust; low toll through remoteness, warning and evacuation.
      Lessons for India: Himalayan gap; soft-soil cities; enforcement of IS 1893 and the National Building Code; retrofitting.
      Response capacity: NCS, NDRF, tsunami centre; regional relief operations.
      Conclusion: invest in compliance before the event. For 10 marks: two contrasting events and three lessons.""",
     "The 2023 to 2025 earthquakes occurred on known plate boundaries; their very different tolls show that enforcement of building codes and warning systems, not magnitude, decides the outcome.",
     """Discuss: a recent earthquake or eruption in its tectonic setting; wants plate boundary, fault type, effects.
      Explain: why some great earthquakes cause few deaths; wants depth, location, preparedness.
      Draw lessons: for India from foreign disasters; wants code enforcement, retrofitting, soft-soil risk.
      Examine: transboundary effects of eruptions; wants ash, aviation, climate.
      Comment: India as first responder; wants operations and capacity, in a line or two.""",
     extra={"dimensions": [FIG(
         F("turkiye", "Türkiye-Syria earthquakes", "6 February 2023; magnitudes 7.8 and 7.5 on the East Anatolian Fault; more than 50,000 deaths", "2023-02-06", USGS),
         F("myanmar", "Myanmar (Mandalay) earthquake", "28 March 2025; magnitude 7.7 on the Sagaing Fault", "2025-03-28", USGS),
         F("kamchatka", "Kamchatka earthquake", "29 July 2025 (UTC); magnitude 8.8; Pacific-wide tsunami alerts", "2025-07-29", USGS),
         F("tingri", "Tingri (Dingri), Tibet earthquake", "7 January 2025; magnitude 7.1; felt across Nepal and north India", "2025-01-07", USGS),
         F("hayli", "Hayli Gubbi, Ethiopia", "Explosive eruption on 23 November 2025; ash cloud crossed the Arabian Sea", "2025-11-23", "Smithsonian Institution Global Volcanism Program; Toulouse Volcanic Ash Advisory Centre"))]},
     pre=("pre-geo-volcanism", "Volcanism: volcano types, intrusive forms and world distribution", "the standing classification; the Prelims plate tectonics note holds the boundary types",
          "Mains: recent events read through plate setting; lessons for India")))

    # ---- Recent developments: connectivity & port-led development ----------------
    visual("gs1-ig-recent-connectivity-and-port-led-development", "dimensions", "map", "Major ports with Vadhavan, Vizhinjam and Galathea Bay marked, the two dedicated freight corridors, and the external corridors: Chabahar and the International North-South Transport Corridor, the India-Middle East-Europe Economic Corridor, and Sittwe with the Kaladan route",
           "Ministry of Ports, Shipping and Waterways (Sagarmala); Ministry of External Affairs", "New deep-water ports sit close to the main east-west shipping lane; external corridors reach Central Asia, Europe and the North-East.")
    notes.append(N("gs1-ig-recent-connectivity-and-port-led-development", "Recent developments: connectivity and port-led development", "d0cbe1a6",
     "India is adding deep-draft and transhipment ports, new maritime laws and overseas corridors so that its long coastline and location on the Indian Ocean sea lanes lower logistics cost and anchor coastal industry.",
     ["Ministry of Ports, Shipping and Waterways: Sagarmala National Perspective Plan (2016); Maritime India Vision 2030 (2021); Maritime Amrit Kaal Vision 2047 (2023)",
      "Indian Ports Act, 2025; Merchant Shipping Act, 2025; Coastal Shipping Act, 2025; Major Port Authorities Act, 2021", "PM Gati Shakti National Master Plan (2021); National Logistics Policy (2022)",
      "G20 New Delhi Leaders' Summit, Memorandum of Understanding on the India-Middle East-Europe Economic Corridor (9 September 2023)"],
     """sagarmala | What are the pillars of Sagarmala? | Port modernisation, port connectivity, port-led industrialisation, coastal community development, and coastal shipping and inland waterways. | core
      tranship | Why does India want its own transhipment port? | A large share of its transhipped containers has been handled at Colombo, Singapore and Port Klang, adding cost and time. | core
      vadhavan | What is Vadhavan? | A deep-draft, all-weather greenfield major port near Dahanu, Maharashtra, approved in June 2024 at about ₹76,220 crore. | dimensions
      vizhinjam | What is distinctive about Vizhinjam? | A natural deep-water port in Kerala about ten nautical miles from the main east-west shipping route; commissioned in May 2025. | dimensions
      imec | What is IMEC? | The India-Middle East-Europe Economic Corridor announced at the G20 summit in New Delhi in 2023: ship-rail links from India through the Gulf to Europe. | dimensions
      chabahar | What did India sign on Chabahar in 2024? | A ten-year contract to equip and operate the Shahid Beheshti terminal, for access to Afghanistan and Central Asia. | dimensions
      law | Which colonial port law was replaced in 2025? | The Indian Ports Act, 1908, by the Indian Ports Act, 2025. | value-adds""",
     """Geographical base: A long coastline on both seas, astride the **east-west shipping lane** through the Indian Ocean; about **95 per cent** of trade by volume moves by sea.
      Port system: **12 major ports** under the Union and about 200 non-major ports under the States; the Major Port Authorities Act, 2021 gave boards autonomy.
      Port-led development: Use ports as growth poles with coastal economic zones, industrial clusters and efficient hinterland links.
      Programmes: **Sagarmala (2015)**, Bharatmala, dedicated freight corridors, **PM Gati Shakti (2021)**, Maritime India Vision 2030.
      External connectivity: Corridors to Central Asia, Europe, South-East Asia and the North-East through neighbours.""",
     """Deep-draft ports | Handle the largest container ships directly | Vadhavan (west coast); Vizhinjam (south)
      Transhipment | Capture cargo now moved through foreign hubs | Vizhinjam; proposed Galathea Bay, Great Nicobar
      Hinterland links | Rail and road evacuation decide port efficiency | Western freight corridor to Jawaharlal Nehru Port; Atal Setu, 2024
      Coastal and inland shipping | Cheaper, cleaner bulk movement | Coastal Shipping Act, 2025; National Waterway 1
      External corridors | Bypass chokepoints and hostile territory | Chabahar and the North-South corridor; IMEC; Sittwe and the Kaladan route
      Frontier connectivity | All-weather access for border regions | Sela Tunnel (2024); Sonamarg Tunnel and the Kashmir rail link (2025); Sairang, Mizoram rail line (2025)""",
     """Sagarmala | 2015 | Port-led development programme
      Major Port Authorities Act | 2021 | Landlord model; board autonomy
      Maritime India Vision 2030 | 2021 | Ten themes; port capacity and green shipping
      PM Gati Shakti | 2021 | Integrated infrastructure planning
      Maritime Amrit Kaal Vision 2047 | 2023 | Long-term port and shipbuilding goals
      IMEC memorandum | 2023 | Corridor to Europe through the Gulf
      Vadhavan approval | 2024 | New major port on the west coast
      Indian Ports Act and shipping laws | 2025 | Colonial statutes replaced""",
     """Ecology and livelihoods: Vadhavan lies near the Dahanu eco-sensitive area and fishing villages; Galathea Bay adjoins leatherback turtle nesting beaches and tribal reserves.
      Federal friction: Coastal States see central port laws as reducing their role over non-major ports; the Union cites uniform standards.
      Hinterland bottlenecks: Last-mile rail and road links lag behind berth capacity.
      Competition: Colombo and Singapore have scale and established networks.
      Geopolitical exposure: IMEC depends on West Asian stability; Chabahar on sanctions policy; Kaladan on conditions in Myanmar.""",
     """Done: New port laws of 2025; Major Port Authorities Act, 2021; digital port community system; Harit Sagar green port guidelines.
      Done: Western and Eastern freight corridors largely operational; multimodal logistics parks.
      Sagarmala: Coastal economic zones and port-linked industrial clusters; coastal community skilling.
      Maritime India Vision 2030: Raise port capacity and the share of coastal shipping and inland water transport.
      Environmental safeguards: Cumulative impact assessment and shoreline monitoring conditions in port clearances.""",
     "What is port-led development? Examine recent initiatives to improve India's maritime connectivity and the concerns they raise. (15 marks)",
     """Intro: define port-led development; coastline on the main sea lane; 95 per cent of trade by volume by sea.
      Domestic initiatives: Sagarmala pillars; Vadhavan (2024) and Vizhinjam (2025); freight corridors; coastal shipping; new port laws (2025).
      External initiatives: Chabahar contract (2024), IMEC (2023), Sittwe-Kaladan.
      Expected gains: lower logistics cost, transhipment at home, coastal manufacturing, jobs.
      Concerns: ecology and fishers (Dahanu, Great Nicobar), federal role, hinterland links, geopolitical risk.
      Way forward: cumulative impact assessment, State participation, rail evacuation, diversified corridors.
      Conclusion: ports create growth only with hinterland and safeguards. For 10 marks: three initiatives, two gains, two concerns.""",
     "Deep-water ports, freight corridors and overseas routes can turn India's location into lower trade cost and coastal industry, provided ecological, federal and hinterland constraints are addressed.",
     """Examine: port-led development and Sagarmala; wants pillars, progress, constraints.
      Discuss: significance of a new port (Vadhavan, Vizhinjam, Galathea Bay); wants location advantage and concerns.
      Analyse: IMEC or Chabahar in India's connectivity strategy; wants geography of the route and risks.
      Evaluate: recent maritime legislation; wants what changed and the federal objection.
      Comment: connectivity for border and island regions; wants strategic and developmental value with ecological cost.""",
     extra={"dimensions": [FIG(
         F("vadhavan", "Vadhavan Port, Maharashtra", "Cabinet approval on 19 June 2024; about ₹76,220 crore; to be the 13th major port", "2024-06-19", "Ministry of Ports, Shipping and Waterways"),
         F("vizhinjam", "Vizhinjam International Seaport, Kerala", "Commissioned on 2 May 2025 as a deep-water transhipment port (non-major, State-owned)", "2025-05-02", "Government of Kerala; Ministry of Ports, Shipping and Waterways"),
         F("chabahar", "Chabahar, Shahid Beheshti terminal", "Ten-year operation contract signed on 13 May 2024 by India Ports Global Ltd", "2024-05-13", "Ministry of Ports, Shipping and Waterways; Ministry of External Affairs"),
         F("port-laws", "Maritime laws enacted in 2025", "Indian Ports Act, Merchant Shipping Act, Coastal Shipping Act, Carriage of Goods by Sea Act, Bills of Lading Act", "2025-08-31", "Ministry of Ports, Shipping and Waterways; Gazette of India"))]},
     pre=("pre-geo-ports-and-inland-waterways", "Ports and inland waterways of India", "the port-by-port and waterway facts",
          "Mains: port-led development as strategy; recent projects with concerns"),
     contested="Great Nicobar and Vadhavan projects; central port laws and States' role: positions stated."))

    # ---- Recent developments: demographic structure & population dynamics ----------
    notes.append(N("gs1-ig-recent-demographic-structure-and-population", "Recent developments: demographic structure and population dynamics", "a2940973",
     "India became the most populous country in 2023 just as its fertility fell below replacement; the live questions are the dividend, ageing, regional divergence and what Census 2027 will show.",
     ["United Nations, World Population Prospects 2024", "Office of the Registrar General, Sample Registration System Statistical Report 2023", "International Institute for Population Sciences, National Family Health Survey 5 (2019-21)",
      "Ministry of Home Affairs, Gazette notification of 16 June 2025 (Census 2027); Constitution of India, Articles 81, 82 and 170"],
     """overtake | When did India become the most populous country? | In April 2023, on United Nations estimates, overtaking China. | core
      peak | When is India's population projected to peak? | In the early 2060s at about 1.7 billion, then decline slowly (World Population Prospects 2024). | core
      tfr | What is India's current total fertility rate? | 1.9 in SRS 2023, below the replacement level of 2.1; 2.0 in NFHS-5. | core
      momentum | Why does population still grow with fertility below replacement? | Population momentum: a large cohort is in the reproductive ages because of past high fertility. | core
      freeze | What froze the inter-State allocation of Lok Sabha seats? | The 42nd Amendment (1976) fixed it on the 1971 census; the 84th Amendment (2001) extended the freeze until the first census after 2026. | dimensions
      caste | What is new in Census 2027? | It is digital, allows self-enumeration and will record caste for the first time since 1931 for all groups. | dimensions
      old | What is the old-age dependency ratio? | People aged 60 and above per 100 persons of working age (15 to 59). | dimensions""",
     """Standing background: India is late in Stage 3 of the demographic transition; fertility has fallen in every State, at different speeds.
      Structure: A broad working-age band (15 to 59), a narrowing child base, and a rising elderly share.
      Divergence: Southern and western States are below replacement and ageing; Bihar and Uttar Pradesh are still above replacement.
      Data sources: Census (decennial), **Sample Registration System** (annual), **NFHS** (periodic), UN projections.
      Constitutional links: Seat allocation (**Articles 81, 82, 170**), Finance Commission weights, and reservation depend on census counts.""",
     """Size | Largest population; growth slowing | Overtook China in 2023; peak projected in the early 2060s
      Fertility | Below replacement nationally | SRS 2023: 1.9; rural about 2.1, urban about 1.5
      Age structure | Working-age share near its peak | Dividend window to about mid-century
      Ageing | Elderly share rising fastest in the south | Kerala and Tamil Nadu lead; pension and care demand
      Regional divergence | Population shares shifting northward | Debate on delimitation and devolution formulas
      Sex ratio | Improving but uneven | NFHS-5: 929 at birth
      Data | Sixteen years since the last census | Census 2027 with caste enumeration""",
     """42nd and 84th Amendments | 1976, 2001 | Freeze on seat allocation by population
      National Population Policy | 2000 | Stable population by 2045
      NFHS-5 | 2019-21 | First national TFR below replacement
      India Ageing Report (UNFPA, IIPS) | 2023 | Elderly about one-fifth by 2050
      UN estimate | 2023 | India the most populous country
      106th Amendment | 2023 | Women's reservation tied to census and delimitation
      World Population Prospects | 2024 | Peak in the early 2060s
      Census notification | 2025 | Reference date 1 March 2027""",
     """Dividend at risk: Job creation and female work participation must keep pace with the working-age bulge.
      Ageing unevenly: States that aged first carry higher health and pension costs with a slower-growing workforce.
      Delimitation: States with lower fertility fear losing relative representation; others stress equal population per seat. Both rely on constitutional principles.
      Pro-natalist turn: Some southern leaders have urged larger families and removed two-child norms for local elections; demographers note fertility rarely rebounds through exhortation.
      Migration: Movement from young to ageing States fills labour gaps but raises questions of integration and portability.
      Stale data: Projections stand in for counts until the census is complete.""",
     """Done: Census 2027 notified; SRS and NFHS continue; civil registration strengthened by the 2023 amendment.
      Done: Skill, health and education missions aimed at the working-age cohort.
      National Population Policy (2000): Voluntary and rights-based; focus on unmet need and women's education.
      India Ageing Report (2023): Geriatric care, social pension, 'silver economy' and ageing in place.
      Finance Commissions: The Fifteenth used the 2011 population with a weight for demographic performance.
      Delimitation options discussed: Extending the freeze, expanding the House, or weighted formulas; the decision lies with Parliament.""",
     "\"India's demographic challenge is shifting from numbers to structure.\" Discuss in the light of recent data. (15 marks)",
     """Intro: most populous country since 2023, yet TFR 1.9 (SRS 2023); momentum, not fertility, drives growth.
      Structure: working-age bulge now; ageing ahead; peak population in the early 2060s.
      Regional divergence: south and west ageing, north still young; migration links them.
      Consequences: jobs and skills; elder care; fiscal transfers; delimitation after the census (both views).
      Data: Census 2027 and its new features.
      Policy: human capital, women's work, social security, rights-based family welfare.
      Conclusion: manage composition and distribution, not headcount. For 10 marks: three structural shifts and their policy needs.""",
     "With fertility below replacement, India's population questions now concern age structure and regional balance: jobs for the young, care for the old and fair representation across States.",
     """Discuss: shift from population size to structure; wants fertility, age bands, projections.
      Examine: implications of regional demographic divergence; wants fiscal and political representation, both sides.
      Analyse: prospects of the demographic dividend; wants conditions and risks.
      Comment: significance of Census 2027; wants new features and uses.
      Critically examine: calls to raise fertility in low-fertility States; wants demographic evidence and policy alternatives.""",
     extra={"dimensions": [FIG(
         F("overtake", "India becomes the most populous country", "April 2023, at about 1.426 billion (UN estimate)", "2023-04-24", "United Nations Department of Economic and Social Affairs"),
         F("wpp", "India's population and projected peak", "About 1.45 billion in 2024; peak of about 1.7 billion in the early 2060s", "2024-07-11", "United Nations, World Population Prospects 2024"),
         F("srs", "Sample Registration System 2023", "TFR 1.9; crude birth rate 18.4; crude death rate 6.4; infant mortality rate 25", "2025-09-03", "Office of the Registrar General of India"),
         F("census", "Census 2027 schedule and features", "House-listing April to September 2026; enumeration February 2027; digital, with caste enumeration", "2026-01-07", "Office of the Registrar General and Census Commissioner"),
         F("nfhs6", "NFHS-6 (2023-24)", "Fact sheets released on 29 May 2026", "2026-05-29", "Ministry of Health and Family Welfare; International Institute for Population Sciences"))]},
     pre=("pre-eco-population-and-demography", "Population: Census facts, vital rates and demographic transition", "indicator definitions and values",
          "Mains: recent data read as structural change; delimitation and ageing debates"),
     contested="Delimitation after the census, caste enumeration, pro-natalist appeals: positions of each side stated."))

    # ---- Recent developments: himalayan geomorphology & hazards --------------------
    visual("gs1-ig-recent-himalayan-geomorphology-and-hazards", "dimensions", "map", "Himalayan arc with the sites of recent events marked: Chamoli (2021), Joshimath (2023), South Lhonak Lake and Chungthang (2023), Silkyara (2023), Dharali (2025), Kishtwar (2025), over a landslide-susceptibility base",
           "National Remote Sensing Centre (ISRO), Landslide Atlas of India; National Disaster Management Authority", "Events cluster where steep relief, the Main Central Thrust zone, intense rain and construction coincide.")
    notes.append(N("gs1-ig-recent-himalayan-geomorphology-and-hazards", "Recent developments: Himalayan geomorphology and hazards", "97de0712",
     "The Himalaya is young, steep, seismically active and warming faster than the plains; recent subsidence, glacial lake floods and debris flows show hazards compounding where construction ignores those limits.",
     ["International Centre for Integrated Mountain Development, Water, Ice, Society and Ecosystems in the Hindu Kush Himalaya (2023)", "National Disaster Management Authority, Guidelines on Management of Glacial Lake Outburst Floods (2020)",
      "National Remote Sensing Centre (ISRO), Landslide Atlas of India (2023)", "NDMA and Geological Survey of India reports on Joshimath subsidence (2023)"],
     """glof | What is a GLOF? | A glacial lake outburst flood: sudden release of water from a lake dammed by moraine or ice, triggered by avalanche, heavy rain or dam failure. | core
      lhonak | What happened at South Lhonak Lake? | On 3-4 October 2023 the lake in north Sikkim burst, sending a flood down the Teesta that destroyed the Chungthang dam of Teesta III. | dimensions
      joshimath | Why did Joshimath sink? | The town stands on old landslide debris; unregulated building, poor drainage and loss of toe support are cited; ISRO measured rapid subsidence in early January 2023. | dimensions
      chamoli | What caused the Chamoli flood of February 2021? | A rock and ice avalanche from Ronti peak, not a lake burst; it hit the Rishiganga and Tapovan projects. | dimensions
      icimod | What did ICIMOD report in 2023? | Glaciers of the Hindu Kush Himalaya lost ice 65 per cent faster in 2011 to 2020 than in the decade before. | value-adds
      ngrmp | What is the National GLOF Risk Mitigation Programme? | A programme approved in 2024 for Arunachal Pradesh, Himachal Pradesh, Sikkim and Uttarakhand: lake surveys, early warning and lake-lowering works. | way-forward""",
     """Why hazard-prone: Continuing plate convergence and uplift; steep slopes; sheared rock in thrust zones; intense monsoon and western-disturbance rain; retreating glaciers.
      Process chain: Glacier retreat forms moraine-dammed lakes; slopes lose ice support (**paraglacial** adjustment); extreme rain mobilises debris; rivers undercut terraces on which towns stand.
      Hazards: Landslides, debris flows, **GLOFs**, flash floods, cloudbursts, subsidence, earthquakes, avalanches.
      Human layer: Roads, tunnels, hydropower and tourism towns concentrate in valleys and on old debris.
      Institutions: NDMA, Geological Survey of India (landslides), Central Water Commission (lakes), National Centre for Seismology.""",
     """Glacial lakes | More and larger lakes as glaciers retreat | South Lhonak, 2023; CWC monitors lakes by satellite
      Rock-ice avalanches | Failure of hanging ice and rock | Chamoli, 2021
      Subsidence | Towns on old debris with poor drainage | Joshimath, 2023
      Debris flows and flash floods | Cloudburst or temporary dam breach in steep streams | Himachal Pradesh, 2023; Dharali and Kishtwar, 2025
      Tunnelling and roads | Weak rock, shear zones, muck dumping | Silkyara tunnel collapse, 2023; Char Dham road debate""",
     """Kedarnath disaster | 2013 | Chorabari lake breach and cloudburst; Ravi Chopra committee on hydropower
      Mishra Committee on Joshimath | 1976 | Warned against heavy construction on the slope
      NDMA GLOF guidelines | 2020 | Lake inventory, early warning, safe siting
      Supreme Court on the Char Dham road | 2021 | Wider road allowed on defence grounds with safeguards
      ICIMOD assessment | 2023 | Accelerating ice loss
      Landslide Atlas of India | 2023 | Rudraprayag and Tehri most exposed
      Supreme Court on carrying capacity | 2023 | Expert panel sought for Himalayan States
      National GLOF programme | 2024 | Four States; high-risk lakes surveyed""",
     """Cumulative impact ignored: Projects are cleared one by one; valley-scale effects on slopes and rivers are not assessed.
      Carrying capacity: Pilgrim and tourist numbers exceed what narrow valleys can hold.
      Warning gaps: Few lakes have sensors; cloudburst nowcasting is weak in complex terrain.
      Hydropower risk: Dams sit below unstable lakes and slopes.
      Development and security: Roads and tunnels are needed for border access and local economies; ecologists seek smaller footprints.""",
     """Done: National GLOF Risk Mitigation Programme (2024); expeditions to lower high-risk lakes in Sikkim; landslide forecasting centre of the Geological Survey of India.
      NDMA (2020): Restrict building in GLOF and flash-flood paths; early warning with community drills.
      Ravi Chopra Committee (2014): No new hydropower projects above the Main Central Thrust in the upper Ganga without strict review.
      Supreme Court (2023): Carrying-capacity studies for hill stations.
      National Mission for Sustaining the Himalayan Ecosystem: Glacier and spring monitoring; hill-specific building by-laws and slope drainage.""",
     "\"Recent disasters in the Himalaya are as much a product of development choices as of natural processes.\" Examine. (15 marks)",
     """Intro: young, rising, seismically active range; warming cryosphere (ICIMOD 2023).
      Natural processes: glacier retreat and lakes, sheared thrust zones, extreme rain; Chamoli 2021 and South Lhonak 2023.
      Development choices: building on debris (Joshimath 2023), slope cutting and tunnels (Silkyara 2023), projects below unstable lakes (Teesta III).
      The other side: roads, power and tourism bring security and livelihoods to remote districts.
      Governance gaps: piecemeal clearances, no carrying-capacity limits, thin warning network.
      Way forward: GLOF programme, cumulative assessment, hill by-laws, early warning.
      Conclusion: development that works with the terrain. For 10 marks: two natural and two human factors with one event each.""",
     "Himalayan hazards arise from geology and a warming cryosphere, and turn into disasters where towns, roads and dams are sited without regard to slope stability and carrying capacity.",
     """Examine: natural and human causes of recent Himalayan disasters; wants named events tied to processes.
      Explain: GLOFs and why their risk is rising; wants mechanism, example, mitigation.
      Discuss: land subsidence in Himalayan towns; wants Joshimath causes and lessons.
      Critically examine: infrastructure development in the Himalaya; wants strategic and ecological arguments.
      Suggest measures: for a hazard-resilient Himalaya; wants NDMA guidelines and committee recommendations.""",
     extra={"dimensions": [FIG(
         F("lhonak", "South Lhonak Lake outburst, Sikkim", "Night of 3-4 October 2023; Teesta III dam at Chungthang destroyed", "2023-10-04", "National Disaster Management Authority; Central Water Commission"),
         F("joshimath", "Joshimath subsidence", "About 5.4 cm in twelve days, 27 December 2022 to 8 January 2023", "2023-01-08", "National Remote Sensing Centre, ISRO"),
         F("silkyara", "Silkyara tunnel collapse, Uttarkashi", "12 November 2023; 41 workers rescued on 28 November after 17 days", "2023-11-28", "National Disaster Management Authority"),
         F("dharali", "Dharali flash flood, Uttarkashi", "5 August 2025; debris flow down the Kheer Ganga stream buried part of the village", "2025-08-05", "National Disaster Management Authority; " + IMD),
         F("ngrmp", "National GLOF Risk Mitigation Programme", "Approved in July 2024 with an outlay of ₹150 crore for four States", "2024-07-25", "National Disaster Management Authority"))]},
     pre=("pre-geo-physiography-of-india", "Physiography of India: mountains, plains, plateau, coasts and islands", "ranges and structure of the Himalaya",
          "Mains: recent hazard events as process plus development choice"),
     contested="Himalayan roads, tunnels and hydropower: strategic and livelihood case and the ecological case both stated."))
    return notes
