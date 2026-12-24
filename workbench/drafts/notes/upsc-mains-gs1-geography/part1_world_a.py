"""MAINS-GS1-GEO part 1: World physical geography, static units A to L (10 notes)."""
from part0_common import *


def build():
    notes = []

    # ---- Biogeography ----------------------------------------------------
    notes.append(N("gs1-wg-biogeography", "Biogeography: realms, biomes, hotspots and India's zones", "783a870d",
     "Climate, relief and isolation decide where life occurs; India holds 7 to 8 per cent of recorded species on 2.4 per cent of land, so habitat loss here has global cost.",
     [P11 + ", Chapter 16 (Biodiversity and Conservation)", "Rodgers and Panwar, Planning a Wildlife Protected Area Network in India (Wildlife Institute of India, 1988)",
      "Forest Survey of India, India State of Forest Report 2023", "Convention on Biological Diversity: Kunming-Montreal Global Biodiversity Framework (2022)"],
     """realms | Who divided the land into six zoogeographic realms?  | Alfred Russel Wallace (1876), building on Sclater (1858): Palaearctic, Nearctic, Neotropical, Ethiopian, Oriental, Australian. | core
      zones | How many biogeographic zones does India have, and who classified them? | Ten zones, by Rodgers and Panwar (Wildlife Institute of India, 1988). | core
      hotspot | What are the two criteria for a biodiversity hotspot? | At least 1,500 endemic vascular plant species, and at least 70 per cent of original habitat lost (Norman Myers). | value-adds
      india-hot | Which four global hotspots touch India? | Himalaya, Indo-Burma, Western Ghats and Sri Lanka, and Sundaland (Nicobar Islands). | value-adds
      gradient | What is the latitudinal diversity gradient? | Species richness falls from the tropics to the poles: more solar energy, stable climate and longer evolutionary time near the equator. | dimensions
      island | What does island biogeography theory predict? | Species number on an island balances immigration and extinction; larger and nearer islands hold more species (MacArthur and Wilson, 1967). | value-adds
      gbf | What is the 30 by 30 target? | Kunming-Montreal Framework (2022), Target 3: conserve 30 per cent of land, inland waters and seas by 2030. | way-forward""",
     """Definition: Biogeography studies the distribution of plants (phytogeography) and animals (zoogeography) over space and time, and the reasons for it.
      Controls: Temperature and moisture set the biome; altitude repeats latitude; barriers (oceans, mountains) and plate movement explain isolation and endemism.
      World frame: **Six realms** (Wallace, 1876); **Wallace's Line** between Bali and Lombok separates Oriental from Australian fauna.
      India frame: **Ten biogeographic zones** (Rodgers and Panwar, 1988); one of **17 megadiverse countries**; four of **36** global hotspots.
      Legal anchor: Wild Life (Protection) Act, 1972; Biological Diversity Act, 2002 (amended 2023); Article 48A and Article 51A(g).""",
     """Latitude | Richness falls poleward | Tropical rainforest covers about 6 per cent of land but holds over half of known species
      Altitude | Zonation on a mountain mirrors latitude | Himalaya: sal forest, oak, conifer, alpine meadow, snow within 6 km of height
      Moisture | Rainfall gradient sorts forest into grassland and desert | West to east across the Deccan: thorn scrub to moist deciduous
      Isolation | Islands and old plateaus breed endemics | Western Ghats amphibians; Andaman and Nicobar endemic birds
      Plate history | Gondwana origin explains shared taxa | Indian links with Madagascar and Africa; Himalayan mixing of Palaearctic and Oriental forms
      Human | Land-use change now outweighs climate as the control | IPBES (2019): about one million species face extinction""",
     """Wallace, The Geographical Distribution of Animals | 1876 | Six realms; Wallace's Line
      MacArthur and Wilson, island biogeography | 1967 | Why small, isolated reserves lose species; case for corridors
      Champion and Seth forest classification | 1968 | Sixteen forest type groups of India
      Rodgers and Panwar (WII) | 1988 | Ten zones, from Trans-Himalaya to Islands; basis of the protected-area network
      Myers, biodiversity hotspots | 1988 | 1,500 endemics and 70 per cent loss; 36 hotspots today
      Gadgil panel (WGEEP) | 2011 | Whole Western Ghats as ecologically sensitive, in three grades
      Kasturirangan group | 2013 | About 37 per cent of the Western Ghats as ecologically sensitive area
      IPBES Global Assessment | 2019 | One million species at risk; five direct drivers of loss
      Kunming-Montreal Framework | 2022 | 23 targets for 2030, including 30 by 30""",
     """Habitat loss: Conversion and fragmentation of forest, grassland and wetland is the first driver named by IPBES.
      Range shifts: Warming pushes species upslope and poleward; alpine and island species have nowhere to go.
      Invasive species: Lantana, Prosopis juliflora and water hyacinth displace native flora across zones.
      Neglected biomes: Grasslands, deserts and wetlands are recorded as 'wasteland' and carry little protection.
      Islands of protection: Reserves are small and unconnected, which island biogeography predicts will lose species.
      Data gaps: Many taxa, especially invertebrates and marine life, are poorly surveyed.""",
     """Done: About 5 per cent of India's area is under national parks and sanctuaries; 18 biosphere reserves; Project Tiger (1973) and Project Elephant (1992).
      Done: Biological Diversity Act, 2002: National Biodiversity Authority, State boards, Biodiversity Management Committees and People's Biodiversity Registers.
      Gadgil and Kasturirangan panels: Notify ecologically sensitive areas in the Western Ghats with graded land-use limits.
      National Wildlife Action Plan 2017-2031: Landscape-level planning and climate change built into wildlife management.
      Kunming-Montreal Framework: Count other effective area-based conservation measures and community reserves toward 30 by 30.
      Corridors: Secure elephant and tiger corridors so that reserves work as a network, not as islands.""",
     "\"The distribution of biodiversity in India is a product of its geography.\" Elaborate, and examine the threats to this pattern. (15 marks)",
     """Intro: 2.4 per cent of world land, 7 to 8 per cent of recorded species; ten biogeographic zones (Rodgers and Panwar, 1988).
      Geography as cause: latitude and monsoon gradient; Himalayan altitude zonation; peninsular isolation; islands; Gondwana history.
      Pattern: four hotspots; endemism in Western Ghats, North-East and the islands; desert and Trans-Himalaya low in number but distinct.
      Threats: habitat fragmentation, invasives, range shifts with warming, neglect of grassland and wetland.
      Response: protected-area network, Biological Diversity Act 2002, ecologically sensitive areas, corridors, 30 by 30.
      Conclusion: conservation planned by zone and landscape protects the pattern, not just single species.
      For 10 marks: merge 'cause' and 'pattern' into one table-style head and give three threats.""",
     "India's relief, climate gradients and isolation created its zones and hotspots; fragmentation and warming now threaten that pattern, so conservation must work at landscape scale.",
     """Elaborate: how physical geography explains biodiversity distribution; wants controls matched to Indian regions.
      Examine: why hotspots are concentrated in the tropics and on mountains; wants gradient, endemism, Myers' criteria.
      Discuss: impact of climate change on biomes and species ranges; wants upslope shift, coral and alpine examples.
      Compare: Gadgil and Kasturirangan approaches to the Western Ghats; wants both positions stated without verdict.
      Suggest measures: conserving beyond protected areas; wants corridors, community reserves, 30 by 30.""",
     pre=("pre-geo-env-world-fauna-and-biogeography", "World fauna and biogeography", "the realms, biome lists and species tables",
          "Mains: geography as cause of the pattern, threats, panel recommendations")))

    # ---- Climatology -----------------------------------------------------
    d = D(580, 200, "Tri-cellular circulation")
    d.line(40, 150, 545, 150, w=2)
    for cx, nm, col in ((130, "Hadley cell", ORG), (290, "Ferrel cell", GREY), (450, "Polar cell", BLUE)):
        d.ell(cx, 95, 68, 38, stroke=col).t(cx, 99, nm, 12)
    d.arr(50, 145, 50, 58, ORG, w=2).arr(210, 58, 210, 145, BLUE, w=2).arr(370, 145, 370, 58, ORG, w=2).arr(530, 58, 530, 145, BLUE, w=2)
    d.t(50, 168, "Equatorial low", 10).t(210, 168, "Subtropical high 30°", 10).t(370, 168, "Subpolar low 60°", 10).t(525, 168, "Polar high", 10)
    d.t(130, 188, "Trade winds", 10, fill=GREY).t(290, 188, "Westerlies", 10, fill=GREY).t(450, 188, "Polar easterlies", 10, fill=GREY)
    tri = d.fig("tricell", "Cross-section from equator to pole with three circulation cells, rising air at the equator and 60 degrees, sinking air at 30 degrees and the pole.",
                "Draw this for any question on pressure belts or planetary winds: air rises at lows, sinks at highs; deserts sit under the 30° high.")
    notes.append(N("gs1-wg-climatology", "Climatology: heat budget, pressure belts and general circulation", "35fbd86b",
     "Unequal heating plus rotation produces three circulation cells, pressure belts and planetary winds; their seasonal shift and long-term warming explain most climate questions.",
     [P11 + ", Chapters 8 to 10 (Solar Radiation, Atmospheric Circulation, Water in the Atmosphere)", "IPCC Sixth Assessment Report, Working Group I (2021) and Synthesis Report (2023)",
      "World Meteorological Organization, State of the Global Climate 2024", "India Meteorological Department, glossary and climatological normals"],
     """budget | In the heat budget, how many units of incoming radiation are reflected back? | 35 of 100 units (the albedo of the earth); 65 are absorbed and later re-radiated. | core
      lapse | What is the normal lapse rate? | Temperature falls about 6.5°C per kilometre of ascent in the troposphere. | core
      cells | Name the three cells of the general circulation. | Hadley (0 to 30°), Ferrel (30 to 60°) and Polar (60 to 90°). | dimensions
      coriolis | What does the Coriolis force do? | Deflects winds to the right in the northern hemisphere and to the left in the southern; zero at the equator, maximum at the poles. | dimensions
      itcz | What is the ITCZ? | The Inter-Tropical Convergence Zone: the low-pressure belt where trade winds meet; it shifts north and south with the sun. | dimensions
      inversion | Where does temperature inversion commonly occur? | In valleys and on calm, clear winter nights; it traps fog and pollutants near the ground. | issues
      ar6 | By how much has the world warmed, per IPCC AR6? | About 1.1°C in 2011 to 2020 over 1850 to 1900. | value-adds""",
     """Definition: Climatology studies the long-term state of the atmosphere, conventionally averaged over **30 years** (WMO normal).
      Heat budget: Of 100 units of insolation, **35** are reflected (albedo) and **65** absorbed; outgoing terrestrial radiation balances the account.
      Latitudinal imbalance: Surplus between about 40°N and 40°S, deficit poleward; winds and ocean currents carry the surplus.
      Vertical structure: Troposphere (weather; lapse rate **6.5°C per km**), stratosphere (ozone), mesosphere, thermosphere.
      Controls of temperature: Latitude, altitude, distance from sea, ocean currents, prevailing winds, cloud and slope aspect.""",
     """Pressure belts | Seven belts: equatorial low, two subtropical highs, two subpolar lows, two polar highs | Thermal at equator and poles; dynamic at 30° and 60°
      Planetary winds | Trades, westerlies, polar easterlies blow from highs to lows, deflected by Coriolis | Roaring Forties in the southern ocean, where land is scarce
      Tri-cellular model | Hadley, Ferrel and Polar cells move heat poleward | Descending Hadley limb explains the Sahara, Arabian and Thar deserts
      Seasonal shift | Belts move about 5 to 10° with the sun | Mediterranean climate: westerlies in winter, subtropical high in summer
      Air masses and fronts | Contrasting air masses meet at the polar front | Temperate cyclones form along it
      Moisture | Convectional, orographic and cyclonic rainfall | Mawsynram (orographic); equatorial 4 p.m. showers (convectional)""",
     """Ferrel, mid-latitude cell | 1856 | Completes the three-cell scheme
      Koeppen classification | 1918 | Climate types from temperature and rainfall (see the world climate types sheet)
      National Action Plan on Climate Change | 2008 | Eight national missions
      Paris Agreement | 2015 | Hold warming well below 2°C, pursue 1.5°C
      IPCC AR6 | 2021-23 | 1.1°C warming; each increment raises extremes
      India's updated NDC | 2022 | 45 per cent cut in emissions intensity by 2030 over 2005; 50 per cent non-fossil power capacity
      WMO State of the Global Climate | 2024 | 2024 the warmest year on record, about 1.55°C above 1850 to 1900
      Mission Mausam | 2024 | ₹2,000 crore for radars, profilers and better forecasts""",
     """Warming trend: Each of the last four decades has been warmer than the one before it (IPCC AR6).
      Hadley cell widening: The subtropical dry zone is observed to be moving poleward, with drying risk for Mediterranean-type regions.
      Extremes: Heatwaves, intense rainfall and drought are rising in frequency and intensity with every increment of warming.
      Urban heat island: Concrete, waste heat and loss of green cover raise city night temperatures by several degrees.
      Inversion and smog: Winter inversion over the Indo-Gangetic Plain traps particulates; a climatology cause behind an air-quality problem.""",
     """Done: National Monsoon Mission (2012) and Mission Mausam (2024) for coupled models, Doppler radars and supercomputing.
      Done: NAPCC (2008) with State Action Plans; net zero by 2070 announced at Glasgow (2021).
      IPCC AR6: Deep, rapid and sustained emission cuts this decade; adaptation limits are being reached in some ecosystems.
      NDMA heat guidelines (2019): Heat Action Plans with thresholds, early warning and cool roofs, on the Ahmedabad model (2013).
      WMO Early Warnings for All (2022): Multi-hazard early warning for every person by 2027.""",
     "Explain the tri-cellular model of atmospheric circulation and show how it accounts for the world distribution of deserts and rainfall belts. (15 marks)",
     """Intro: unequal heating and rotation; the atmosphere moves surplus heat poleward through three cells.
      Model: Hadley, Ferrel, Polar cells; rising at 0° and 60°, sinking at 30° and 90°; draw the cross-section.
      Rainfall belts: equatorial low gives convectional rain all year; subpolar low gives frontal rain.
      Deserts: descending Hadley limb at 20 to 30° on western margins, reinforced by cold currents (Atacama, Namib).
      Seasonal shift: monsoon lands, Mediterranean winters, savanna summers.
      Limits: model ignores land-sea contrast, jet streams and Walker circulation; observed poleward widening.
      Conclusion: a first-order frame that links pressure, wind and rain. For 10 marks: drop the limits head.""",
     "Three cells create alternating lows and highs; lows bring rain, highs bring deserts, and their seasonal shift explains the transitional climates.",
     """Explain: tri-cellular circulation or heat budget; wants a labelled diagram and cause-effect chain.
      Account for: location of hot deserts on western margins at 20 to 30°; wants subsidence, offshore trades, cold currents.
      Discuss: temperature inversion and its effects; wants fog, frost, pollution trapping, with Indian winter example.
      Examine: evidence and consequences of a shifting general circulation; wants Hadley widening and extremes from AR6.
      Differentiate: weather and climate, or thermal and dynamic pressure belts; wants crisp contrast with examples.""",
     extra={"dimensions": [tri]},
     pre=("pre-geo-planetary-winds-and-coriolis-effect", "Planetary winds, pressure belts and the Coriolis effect", "the belt-by-belt facts and local winds",
          "Mains: circulation as explanation of deserts and rain belts; change under warming")))

    # ---- Continental drift -----------------------------------------------
    visual("gs1-wg-continental-drift-and-its-evidence", "dimensions", "map",
           "Pangaea reconstruction: South America fitted against Africa, with matching belts of old rocks, Gondwana tillite and the fossil ranges of Mesosaurus and Glossopteris marked",
           "Geological Survey of India; United States Geological Survey (This Dynamic Earth)", "The same rocks, ice deposits and fossils line up across oceans once the continents are refitted.")
    notes.append(N("gs1-wg-continental-drift-and-its-evidence", "Continental drift: Wegener's theory, evidence and limits", "eda9628d",
     "Wegener (1912) showed from fit, rocks, fossils and old climates that continents were once joined as Pangaea; he could not explain the force, which plate tectonics later supplied.",
     [P11 + ", Chapter 4 (Distribution of Oceans and Continents)", "Alfred Wegener, The Origin of Continents and Oceans (1915; English edition 1924)",
      "United States Geological Survey, This Dynamic Earth: The Story of Plate Tectonics", "Geological Survey of India, Gondwana Supergroup publications"],
     """year | When did Wegener put forward continental drift? | In 1912; the book The Origin of Continents and Oceans followed in 1915. | core
      pangaea | Name the supercontinent and the ocean around it. | Pangaea, surrounded by Panthalassa; it split into Laurasia (north) and Gondwanaland (south) with the Tethys between. | core
      fit | Who tested the jigsaw fit by computer, and at what depth? | Bullard (1964), fitting the Atlantic margins at the 1,000-fathom line. | dimensions
      tillite | What does Gondwana tillite prove? | Glacial deposits at the base of Gondwana sediments in India match those of six southern landmasses: one ice sheet, one landmass. | dimensions
      fossils | Which fossils are cited as evidence? | Mesosaurus (South Africa and Brazil), Glossopteris flora across Gondwana, and lemurs in India, Madagascar and Africa. | dimensions
      forces | Which two forces did Wegener propose? | Pole-fleeing force (from rotation) and tidal force (sun and moon); both far too weak. | issues
      holmes | Who suggested mantle convection as the driver? | Arthur Holmes, in the 1930s. | way-forward""",
     """Statement: All continents formed one landmass, **Pangaea**, in one ocean, **Panthalassa**; it began to split about **200 million years ago**.
      Split: First into **Laurasia** and **Gondwanaland** across the Tethys Sea, then into the present continents.
      Proposer: Alfred Wegener, German meteorologist, **1912**; earlier hints from Abraham Ortelius (1596) and Antonio Pellegrini (1858).
      Mechanism claimed: Continents (sial) plough through the ocean floor (sima), driven by pole-fleeing and tidal forces.
      Status today: The drift is accepted; the mechanism is replaced by sea-floor spreading and plate tectonics.""",
     """Jigsaw fit | Coasts of Africa and South America match | Best fit at the 1,000-fathom line (Bullard, 1964)
      Rocks of same age | Ancient belts continue across the Atlantic | A 2,000-million-year belt in Brazil matches West Africa
      Tillite | Glacial deposits show a shared ice age | Gondwana sediments in India, Africa, Falklands, Madagascar, Antarctica, Australia
      Placer deposits | Ore found far from any source rock | Ghana's gold placers; the gold-bearing veins lie in Brazil
      Fossils | Identical land and freshwater species on separate continents | Mesosaurus in South Africa and Brazil; Glossopteris; Lystrosaurus
      Palaeoclimate | Coal in polar lands, ice marks in the tropics | Coal seams in Antarctica; glacial striations in peninsular India""",
     """Ortelius | 1596 | First noted the matching Atlantic coasts
      Wegener | 1912 | Continental drift; Pangaea and Panthalassa
      Holmes, convection currents | 1930s | A workable driving force in the mantle
      Mapping of the ocean floor | 1950s | Mid-ocean ridges and trenches found after the Second World War
      Hess, sea-floor spreading | 1961 | New crust forms at ridges and is consumed at trenches
      Vine and Matthews | 1963 | Symmetric magnetic stripes on either side of ridges
      Bullard fit | 1964 | Computer test of the jigsaw fit
      McKenzie, Parker, Morgan | 1967 | Plate tectonics: lithospheric plates, not continents, move
      India's drift | 140 to 40 million years ago | From about 50°S to collision with Asia; Deccan Traps erupted about 60 million years ago""",
     """Weak forces: Pole-fleeing and tidal forces are too small to move continents; a tide that strong would stop the earth's rotation.
      Wrong mechanics: Rigid sial cannot plough through rigid sima without breaking up.
      Imperfect fit: Coastlines change with erosion and deposition; the fit is exact only at the continental slope.
      Time gap: The theory deals only with drift after Pangaea and is silent on earlier movement.
      Oceans ignored: It explained continents but not ocean-floor relief, which was unmapped in 1912.
      Mountain building: Fold mountains as 'wrinkles' at the leading edge does not explain the Himalaya's position.""",
     """Convection (Holmes): Radioactive heat drives slow mantle currents that carry the crust; this removed the main objection.
      Sea-floor spreading (Hess, 1961): Ridges create crust and trenches destroy it, so the ocean floor itself moves.
      Palaeomagnetism: Magnetic stripes (1963) and polar-wandering curves give dates and rates of movement.
      Plate tectonics (1967): The unit of motion is the plate, carrying both continent and ocean floor.
      Direct measurement: Satellite geodesy now records plate motion; the Indian plate moves north-east at about 5 cm a year.
      Use in India: Gondwana correlation guides coal exploration; drift history explains the Himalaya, the Deccan Traps and seismicity.""",
     "Discuss the evidence in support of continental drift. Why was the theory rejected in its time, and what revived it? (15 marks)",
     """Intro: Wegener, 1912; Pangaea, Panthalassa, Laurasia and Gondwanaland.
      Evidence 1, shape and rocks: jigsaw fit at 1,000 fathoms; matching 2,000-million-year belts; Ghana placers.
      Evidence 2, life and climate: Mesosaurus, Glossopteris; Gondwana tillite; coal in Antarctica.
      Rejection: forces too weak; sial through sima impossible; no account of the ocean floor.
      Revival: Holmes' convection, Hess (1961), magnetic stripes (1963), plate tectonics (1967).
      Conclusion: the observation was right and the mechanism wrong; plate tectonics kept the first and replaced the second.
      For 10 marks: give four evidences in a table and two lines each on rejection and revival.""",
     "Wegener's evidence for drift was sound, his driving forces were not; sea-floor spreading and plate tectonics supplied the mechanism and confirmed the movement.",
     """Discuss: evidence for drift; wants each evidence with a named example, not a list of headings.
      Critically examine: Wegener's theory; wants strengths, then the force and mechanism objections.
      Compare: continental drift with plate tectonics; wants unit of motion, force, role of ocean floor.
      Explain: how India's drift shaped its geology; wants Gondwana coal, Deccan Traps, Himalaya.
      Trace: from drift to plate tectonics; wants Holmes, Hess, Vine and Matthews in order.""",
     pre=("pre-geo-plate-tectonics", "Plate tectonics: drift, sea-floor spreading and plate boundaries", "the plates, boundary types and rates",
          "Mains: evidence, criticism and the route from drift to plate tectonics")))

    # ---- Earthquakes -----------------------------------------------------
    d = D(560, 210, "Focus and epicentre")
    d.rect(20, 60, 520, 135, fill=LO).line(20, 60, 540, 60, w=2)
    d.line(180, 60, 330, 195, color=ORG, w=2, dash=True)
    for r in (22, 44, 66):
        d.ell(258, 130, r, r * 0.8, stroke=BLUE, dash=True)
    d.circ(258, 130, 6, fill=ORG).line(258, 124, 258, 60, dash=True)
    d.circ(258, 60, 5, fill=BLUE)
    d.t(258, 48, "Epicentre", 12).t(290, 150, "Focus", 12, anchor="start").t(352, 190, "Fault plane", 11, anchor="start", fill=ORG)
    d.t(120, 125, "P and S waves", 11, fill=BLUE).t(120, 140, "travel through the body", 10, fill=GREY)
    d.arr(275, 52, 420, 52, BLUE).t(430, 48, "Surface waves:", 11, anchor="start").t(430, 76, "most damage", 10, anchor="start", fill=GREY)
    d.t(268, 95, "focal depth", 10, anchor="start", fill=GREY)
    eq = d.fig("focus", "Cross-section of the crust with a fault, the focus at depth, the epicentre above it and waves spreading out.",
               "Draw this with any earthquake answer: shallow focus means stronger shaking at the surface.")
    visual("gs1-wg-earthquakes", "dimensions", "map", "Seismic zones of India (Zones II to V) with the Himalayan arc, North-East, Kachchh and Andaman and Nicobar Islands in the highest zone, and the epicentres of 1897, 1905, 1934, 1950, 2001 marked",
           "Bureau of Indian Standards (IS 1893); National Centre for Seismology; NDMA", "The highest hazard follows the plate boundary; Kachchh and Latur show that the plate interior is not immune.")
    notes.append(N("gs1-wg-earthquakes", "Earthquakes: causes, waves, distribution and India's risk", "210b47e0",
     "Earthquakes release strain stored along faults, mostly at plate boundaries; in India hazard is high along the Himalaya, and the death toll depends on buildings more than on magnitude.",
     [P11 + ", Chapter 3 (Interior of the Earth)", "Bureau of Indian Standards, IS 1893 (Part 1): Criteria for Earthquake Resistant Design of Structures",
      "National Disaster Management Authority, Guidelines on Management of Earthquakes (2007)", "National Centre for Seismology, Ministry of Earth Sciences"],
     """rebound | Which theory explains how earthquakes occur? | Elastic rebound theory (H. F. Reid, 1910): rocks bend under strain, rupture, and snap back. | core
      waves | Which seismic wave arrives first, and which does the most damage? | P-waves arrive first; surface waves arrive last and do the most damage. | core
      shadow | Where is the P-wave shadow zone? | Between 105° and 145° from the epicentre; S-waves are not recorded beyond 105°. | core
      scales | How do magnitude and intensity differ? | Magnitude (Richter, moment magnitude) measures energy released; intensity (Modified Mercalli, I to XII) measures observed effects at a place. | dimensions
      zones | How many seismic zones did IS 1893 (2002) mark in India? | Four, Zones II to V; about 59 per cent of the land is prone to moderate or severe shaking. | value-adds
      gap | What is the central Himalayan seismic gap? | The stretch between the 1905 Kangra and 1934 Bihar-Nepal ruptures that has not had a great earthquake in centuries. | issues
      ris | What is reservoir-induced seismicity? | Tremors triggered by the load and seepage of a large reservoir; Koyna, 1967, magnitude 6.3. | dimensions""",
     """Definition: Sudden release of energy along a fault that sends out seismic waves from the **focus (hypocentre)**; the point above it is the **epicentre**.
      Cause: **Elastic rebound** (Reid, 1910) along plate boundaries; also volcanic, collapse, explosion and reservoir-induced events.
      Waves: Body waves, **P** (fastest, through all media) and **S** (solids only); surface waves (Love, Rayleigh) are slowest and most destructive.
      Depth: Shallow (0 to 70 km), intermediate (70 to 300 km), deep (300 to 700 km, only in subduction zones).
      World belts: Circum-Pacific belt (about two-thirds of events), Alpine-Himalayan belt, mid-oceanic ridges.""",
     """Convergent boundary | Largest and deepest events | Sumatra 2004 (9.1); Tohoku 2011 (9.0)
      Collision zone | Shallow, destructive thrust events | Nepal 2015 (7.8); Kashmir 2005 (7.6)
      Transform boundary | Shallow strike-slip | San Andreas; Türkiye-Syria, February 2023 (7.8)
      Intraplate | Old rifts and faults reactivated | Bhuj 2001 (7.7); Latur 1993 (6.2)
      Induced | Reservoirs, mining, fluid injection | Koyna 1967 (6.3)
      Measurement | Magnitude for energy, intensity for effect | One unit of magnitude is about 32 times more energy
      Secondary hazards | Liquefaction, landslides, tsunami, fire | Assam 1950 (8.6) dammed rivers by landslides""",
     """Shillong earthquake | 1897 | Great plateau event; early scientific study by R. D. Oldham
      Kangra and Bihar-Nepal | 1905, 1934 | Bracket the central seismic gap
      Assam-Tibet | 1950 | Magnitude 8.6, largest recorded on land in the region
      Koyna | 1967 | Reservoir-induced seismicity in the stable shield
      Latur | 1993 | Intraplate event; stone-and-mud houses caused most deaths
      Bhuj | 2001 | Led to the Gujarat authority and then the Disaster Management Act, 2005
      NDMA earthquake guidelines | 2007 | Six pillars, including retrofitting of lifeline buildings
      Sendai Framework | 2015 | Build back better; reduce mortality by 2030
      National Building Code | 2016 | Earthquake-resistant design norms for all construction""",
     """No prediction: Time, place and size cannot be predicted; only probabilistic hazard and seconds of early warning are possible.
      Seismic gap: Strain is accumulating in the central Himalaya under dense hill towns.
      Unsafe stock: Most houses are non-engineered; codes apply to new formal buildings and are weakly enforced.
      Urban exposure: Delhi (Zone IV), Guwahati and Srinagar (Zone V) combine soft soil, density and old buildings.
      Infrastructure in hazard zones: Dams, tunnels and roads in the Himalaya raise the stakes of a large event.
      Preparedness: Drills, microzonation and hospital safety remain uneven across States.""",
     """Done: National Centre for Seismology runs the national network; microzonation completed for cities including Delhi and Guwahati.
      Done: Disaster Management Act, 2005 with NDMA, NDRF; earthquake early warning pilot in Uttarakhand.
      NDMA guidelines (2007): Mandatory compliance for new structures; phased retrofitting of schools and hospitals.
      BIS codes: IS 1893 for design, IS 4326 and IS 13920 for construction and ductile detailing; enforce through municipal by-laws.
      Sendai Framework: Risk-informed land use and 'build back better' after every event.
      Community level: Mason training, school drills and insurance on the model used after Bhuj.""",
     "\"Earthquakes do not kill people, buildings do.\" Discuss with reference to India's seismic vulnerability and preparedness. (15 marks)",
     """Intro: elastic rebound; about 59 per cent of India prone to moderate or severe shaking (IS 1893 zones II to V).
      Why India is exposed: Indian plate pushing under Eurasia; Himalayan arc, North-East, Kachchh; intraplate Latur and Koyna.
      Why buildings decide the toll: Latur 1993 and Bhuj 2001, non-engineered masonry; compare Japan and Chile at similar magnitudes.
      Gaps: no prediction, seismic gap, weak code enforcement, unplanned hill and city growth.
      Preparedness: NDMA 2007 guidelines, BIS codes, National Building Code 2016, NCS network, early warning.
      Conclusion: hazard is fixed by geology, risk by construction; enforcement and retrofitting are the real mitigation.
      For 10 marks: one head on exposure, one on buildings and codes, a two-line conclusion.""",
     "India cannot change its seismic hazard, but code-compliant construction, retrofitting and land-use control can cut the risk that turns an earthquake into a disaster.",
     """Discuss: vulnerability of India to earthquakes; wants zones, causes by region, recent examples.
      Explain: why earthquakes occur in the stable peninsula; wants intraplate stress, old rifts, reservoir loading.
      Examine: Himalayan seismic gap and its implications; wants hill-town exposure and infrastructure.
      Differentiate: magnitude and intensity, or P and S waves; wants a short table.
      Evaluate: India's earthquake preparedness; wants NDMA guidelines, codes, and the enforcement gap.""",
     extra={"core": [eq], "value-adds": [FIG(F("zones", "Seismic zones in the national zoning map used for design", "Four zones, II to V, under IS 1893 (Part 1): 2002 and 2016", "2016-12-01", "Bureau of Indian Standards"))]},
     pre=("pre-geo-interior-of-the-earth", "Interior of the earth: layers, discontinuities and seismic waves", "wave behaviour and shadow zones in detail",
          "Mains: distribution by boundary type, India's vulnerability and preparedness")))

    # ---- Geology ---------------------------------------------------------
    d = D(520, 220, "Rock cycle")
    d.box(200, 14, 120, 40, "Igneous", "from magma", fill=LO)
    d.box(380, 150, 126, 40, "Sedimentary", "layered", fill=LB)
    d.box(14, 150, 126, 40, "Metamorphic", "recrystallised", fill=LG)
    d.box(210, 100, 100, 34, "Magma", fill=LO)
    d.arr(320, 40, 440, 148, BLUE).t(448, 90, "weathering, erosion,", 10).t(448, 103, "lithification", 10)
    d.arr(378, 172, 144, 172, GREY).t(260, 190, "heat and pressure", 10)
    d.arr(80, 148, 208, 122, ORG).t(92, 118, "melting", 10)
    d.arr(260, 100, 260, 56, ORG).t(232, 82, "cooling", 10, anchor="end")
    rc = d.fig("rockcycle", "Igneous, sedimentary and metamorphic rock boxes linked by arrows through weathering, heat and pressure, melting and cooling.",
               "Any rock can become any other; draw the cycle when asked how rocks or minerals form.")
    notes.append(N("gs1-wg-geology", "Geology: rocks, the geological time scale and India's rock systems", "40521038",
     "Rock type and age decide relief, soil and minerals: India's Dharwar rocks hold metals, Gondwana holds coal, the Deccan Traps give black soil and the Tertiary holds oil.",
     [P11 + ", Chapter 5 (Minerals and Rocks) and Chapter 2 (Origin and Evolution of the Earth)", I11 + ", Chapter 2 (Structure and Physiography)",
      "Geological Survey of India, Geology and Mineral Resources of India", "International Commission on Stratigraphy, International Chronostratigraphic Chart"],
     """families | Name the three rock families by origin. | Igneous (cooled magma), sedimentary (deposited and lithified) and metamorphic (changed by heat and pressure). | core
      dharwar | Which rock system holds most of India's metallic minerals? | The Dharwar system (iron ore, manganese, gold, copper), with the Archaean gneisses. | dimensions
      gondwana | Which system holds about 98 per cent of India's coal? | The Gondwana system, in the Damodar, Son, Mahanadi and Godavari valleys. | dimensions
      deccan | When did the Deccan Traps form, and what soil do they give? | Fissure eruptions at the end of the Cretaceous, about 66 million years ago; basalt weathers to black cotton soil (regur). | dimensions
      tertiary | Where is India's petroleum found, geologically? | In Tertiary sedimentary basins: Assam, Gujarat, Mumbai offshore, Krishna-Godavari and Cauvery. | dimensions
      meghalayan | What is the Meghalayan Age? | The latest age of the Holocene, from 4,200 years ago, defined in a stalagmite from Mawmluh Cave, Meghalaya (ratified 2018). | value-adds
      gsi | When was the Geological Survey of India founded? | In 1851, first to find coal for the railways. | value-adds""",
     """Rocks: **Igneous** (intrusive granite, extrusive basalt), **sedimentary** (sandstone, limestone, coal) and **metamorphic** (gneiss, schist, marble, slate).
      Rock cycle: Each family converts to the others through weathering, burial, heat, pressure and melting.
      Time scale: Eons, eras, periods, epochs; earth about **4.6 billion** years old; we live in the Holocene epoch of the Quaternary.
      Indian classification: Archaean, Purana (Cuddapah, Vindhyan), Dravidian (Palaeozoic) and Aryan (Gondwana to Recent) groups.
      Three units: Old stable Peninsular block, young folded Himalaya, and the Indo-Ganga-Brahmaputra alluvial trough between them.""",
     """Archaean gneiss | Oldest basement, the 'fundamental complex' | Bundelkhand and Bengal gneiss; foundation of the shield | Building stone
      Dharwar | First metamorphosed sediments | Karnataka, Jharkhand, Odisha, Aravalli | Iron ore, manganese, gold, copper
      Cuddapah and Vindhyan | Unfossiliferous to early-fossil sediments | Andhra Pradesh; Malwa to Bihar | Limestone, sandstone, Panna diamonds
      Gondwana | River deposits in rift troughs | Damodar, Mahanadi, Godavari valleys | About 98 per cent of coal
      Deccan Traps | Flood basalt, stepped plateau | Maharashtra, Malwa, Kathiawar | Black soil; basalt for construction
      Tertiary | Himalayan uplift and marine basins | Assam, Gujarat, offshore basins | Petroleum, natural gas, lignite
      Quaternary | Alluvium and recent deposits | Northern Plains, deltas, Thar | Fertile soil, groundwater, placer sands""",
     """Geological Survey of India | 1851 | Second oldest survey organisation in the country; national mapping agency for geology
      Mines and Minerals (Development and Regulation) Act | 1957 | Legal frame; amended 2015 (auctions) and 2023 (critical minerals)
      Deccan Traps eruption | about 66 million years ago | Link to the end-Cretaceous extinction debate; Réunion hotspot
      Lonar crater | about 50,000 years old | Meteorite impact in basalt; Ramsar site since 2020
      National Mineral Exploration Policy | 2016 | Baseline geoscience data and private exploration
      Meghalayan Age | 2018 | Indian site in the global time scale; marks a 4,200-year drought event
      National Geoscience Data Repository | 2023 | Single portal for exploration data
      Anthropocene proposal | 2024 | Formal epoch status not approved by the International Union of Geological Sciences""",
     """Mineral-forest overlap: Dharwar and Gondwana belts coincide with dense forest and Scheduled Areas, so mining meets ecological and social limits.
      Uneven endowment: The alluvial plains and the Himalaya are poor in metallic minerals; the eastern plateau holds most.
      Exploration deficit: Only a part of the obvious geological potential area has been explored in detail, mostly to shallow depth.
      Fragile young rocks: Himalayan sedimentary and metamorphic rocks are sheared and landslide-prone; projects often ignore this.
      Geoheritage at risk: Fossil parks, columnar basalts and caves lack a specific protection law.""",
     """Done: GSI baseline mapping at 1:50,000 scale; National Mineral Exploration Trust funded by a levy on royalty (2015).
      Done: MMDR Amendment Act, 2023 opened exploration licences for deep-seated and critical minerals.
      National Mineral Policy (2019): Exclusive mining zones, inter-generational equity and a long-term export-import policy for minerals.
      Draft Geo-heritage Sites and Geo-relics Bill (2022): Statutory protection for geological monuments; yet to be enacted.
      Hazard-informed planning: Use geological and slope maps before siting Himalayan roads, tunnels and dams.
      District Mineral Foundation (2015): Share of royalty for mining-affected people and areas.""",
     "Explain how the geological structure of India has influenced the distribution of its mineral resources and soils. (15 marks)",
     """Intro: three geological units; rock systems from Archaean to Quaternary.
      Metallic minerals: Dharwar and Archaean rocks of the Chotanagpur, Odisha and Karnataka plateaus (iron ore, manganese, gold).
      Fuel minerals: Gondwana troughs, about 98 per cent of coal; Tertiary basins, petroleum and lignite.
      Soils: Deccan basalt to black soil; old crystalline rocks to red soil; Quaternary alluvium in the plains; laterite on leached plateaus.
      Consequences: mineral-rich east and poor plains; industry follows the mineral belt; overlap with forest and tribal areas.
      Conclusion: geology sets the resource map; policy decides how fairly and sustainably it is used.
      For 10 marks: one table of rock system, region and resource, then two lines of consequence.""",
     "India's old peninsular rocks carry its metals and coal, its young basins carry oil and its alluvium carries farming, so geology underlies the regional pattern of resources.",
     """Explain: link between rock systems and minerals; wants system, region, mineral in order.
      Discuss: significance of the Gondwana system or the Deccan Traps; wants origin, extent, economic value.
      Account for: mineral poverty of the Northern Plains and Himalaya; wants alluvial cover and young, disturbed rocks.
      Examine: need to protect geoheritage; wants named sites and the pending Bill.
      Comment: geology and hazard in the Himalaya; wants fragile lithology linked to landslides.""",
     dim_cols="Rock system | Nature | Where | Resource", extra={"core": [rc]},
     pre=("pre-geo-minerals-and-rocks", "Minerals and rocks: rock families, the rock cycle and India's rock systems", "rock and mineral properties and the full system table",
          "Mains: geology as the cause of the resource and soil map; exploration and geoheritage policy")))

    # ---- Geomorphic processes --------------------------------------------
    notes.append(N("gs1-wg-geomorphic-processes", "Geomorphic processes: endogenic and exogenic forces and mass movements", "cee46f59",
     "Endogenic forces build relief and exogenic forces wear it down; mass movements are where this contest turns into hazard, as on the Himalayan and Western Ghats slopes.",
     [P11 + ", Chapter 6 (Geomorphic Processes)", "National Disaster Management Authority, Guidelines on Management of Landslides and Snow Avalanches (2009)",
      "NDMA, National Landslide Risk Management Strategy (2019)", "National Remote Sensing Centre (ISRO), Landslide Atlas of India (2023)"],
     """two | What are the two groups of geomorphic processes? | Endogenic (diastrophism and volcanism, from internal heat) and exogenic (weathering, mass wasting, erosion and deposition, driven by the sun and gravity). | core
      diastrophism | What does diastrophism include? | Orogenic (mountain building), epeirogenic (continental uplift), earthquakes and plate tectonics. | core
      denudation | What is denudation? | The combined stripping of the surface by weathering, mass wasting, erosion and transportation. | core
      agents | What separates an agent from a process? | A process is the force at work; an agent is the mobile medium (running water, glacier, wind, waves, groundwater) that removes and deposits material. | dimensions
      mass | What defines a mass movement? | Downslope transfer of debris under gravity alone; no agent carries it, though water lubricates it. | dimensions
      area | How much of India is landslide-prone? | About 0.42 million sq km, 12.6 per cent of the land area excluding snow cover (Geological Survey of India). | value-adds
      atlas | Which district tops ISRO's landslide exposure ranking? | Rudraprayag, Uttarakhand, followed by Tehri Garhwal (Landslide Atlas of India, 2023). | value-adds""",
     """Definition: Geomorphic processes are the physical and chemical actions, from inside and outside the earth, that change the configuration of its surface.
      Endogenic: Driven by radioactivity, primordial heat and tidal friction; **diastrophism** and **volcanism**; they create unevenness.
      Exogenic: Driven by solar energy and gravity; **weathering, mass wasting, erosion, deposition**; together called **denudation**; they level.
      Gradation: Wearing down of relief is degradation; filling of basins is aggradation; the surface is always between the two.
      Rule to state: Relief at any place is the net result of both sets of forces acting at different rates.""",
     """Orogenic | Folding and faulting along narrow belts | Himalaya, Alps, Andes
      Epeirogenic | Broad vertical uplift or warping | Raised beaches of the Kathiawar and Coromandel coasts
      Weathering | In-place breakdown; prepares material | Deep red soils on peninsular granite
      Slow mass movement | Creep and solifluction, imperceptible | Tilted poles and fences on hill slopes
      Rapid mass movement | Earthflow, mudflow, debris avalanche, landslide, rockfall | Wayanad, July 2024; Malin, Pune, 2014
      Erosion and deposition | Agents with kinetic energy carry debris | Kosi fan; Sundarbans delta; Thar dunes
      Soil formation | Parent material, relief, climate, organisms, time | Laterite under alternate wet and dry tropics""",
     """Davis, geographical cycle | 1899 | Landform as a function of structure, process and stage
      Penck, slope development | 1924 | Uplift and erosion act together, not in sequence
      Malpa landslide, Pithoragarh | 1998 | Early case for hazard zonation on pilgrim routes
      NDMA landslide guidelines | 2009 | Zonation maps, early warning, slope-safe construction
      Kedarnath disaster | 2013 | Cloudburst, lake breach and debris flow together
      Malin, Pune | 2014 | Slope cutting and land-use change on the Western Ghats
      National Landslide Risk Management Strategy | 2019 | Mapping, monitoring, awareness, mountain-zone regulations
      Landslide Atlas of India (ISRO) | 2023 | About 80,000 landslides mapped for 1998 to 2022; 147 districts ranked
      Wayanad, Kerala | 2024 | Debris flow at Mundakkai and Chooralmala after extreme rain""",
     """Young, steep terrain: The Himalaya is still rising; sheared rock and steep gradients make slopes inherently unstable.
      Rainfall extremes: Short, intense spells trigger debris flows; their frequency is increasing with warming.
      Slope cutting: Roads, tunnels and hydropower works remove toe support and dump muck on slopes.
      Land-use change: Plantations, quarrying and building on old slide debris, as in the Western Ghats.
      Erosion losses: Deforested catchments silt reservoirs and raise river beds downstream.
      Warning gap: Rainfall-threshold landslide forecasts are operational in only a few districts.""",
     """Done: Geological Survey of India is the nodal agency; national landslide susceptibility mapping at 1:50,000 completed for hill States.
      Done: Experimental regional landslide forecasts in the Nilgiris and Darjeeling; National Landslide Forecasting Centre at Kolkata (2024).
      NDMA guidelines (2009): Hazard zonation at macro and site scale before any hill project.
      National strategy (2019): Mountain-zone regulations, carrying-capacity studies for hill towns.
      Gadgil panel (2011): No new quarrying or construction in the most sensitive Western Ghats zones.
      Bio-engineering: Vetiver, drainage and retaining structures on cut slopes; catchment treatment to slow erosion.""",
     "\"The earth's surface is a product of the interplay between endogenic and exogenic forces.\" Explain, and show how human action alters exogenic processes. (15 marks)",
     """Intro: define both sets; internal heat builds, solar energy and gravity level.
      Endogenic: diastrophism (Himalaya), volcanism (Deccan Traps); creates relief and potential energy.
      Exogenic: weathering, mass wasting, erosion, deposition; denudation and gradation with Indian landforms.
      Interplay: rising Himalaya against rapid erosion feeds the Northern Plains and Bengal fan.
      Human alteration: slope cutting, deforestation, dams and sand mining speed up or starve natural processes; Malin 2014, Wayanad 2024.
      Conclusion: landscapes are in dynamic balance; development must respect process rates.
      For 10 marks: drop the fourth head and give two examples of human alteration.""",
     "Relief is the running balance between uplift and denudation; where humans steepen, strip or load slopes, natural processes turn into disasters.",
     """Explain: endogenic and exogenic forces; wants classification with landform examples.
      Differentiate: weathering, mass wasting and erosion; wants the role of gravity and of an agent.
      Examine: causes of rising landslides in the Himalaya and Western Ghats; wants natural and human triggers apart.
      Discuss: mass movements as hazards; wants types, examples and NDMA framework.
      Suggest measures: landslide risk reduction; wants zonation, warning, mountain-zone regulation.""",
     pre=("pre-geo-geomorphic-processes-and-landforms", "Geomorphic processes and landforms: agents, erosional and depositional features", "the landform lists by agent",
          "Mains: the two sets of forces, mass movement as hazard, policy response")))

    # ---- Industrial localization parameters -------------------------------
    d = D(560, 200, "Weber's locational triangle")
    d.poly("90,165 400,165 245,25", fill=LB)
    d.circ(90, 165, 6, fill=ORG).circ(400, 165, 6, fill=ORG).circ(245, 25, 6, fill=BLUE).circ(225, 125, 6, fill="#222")
    d.line(225, 125, 90, 165, dash=True).line(225, 125, 400, 165, dash=True).line(225, 125, 245, 25, dash=True)
    d.t(90, 185, "Raw material 1", 11).t(400, 185, "Raw material 2", 11).t(258, 22, "Market", 11, anchor="start")
    d.t(236, 118, "P: least total transport cost", 10, anchor="start")
    d.t(420, 70, "Material index above 1:", 10, anchor="start", fill=GREY).t(420, 84, "P moves to raw material", 10, anchor="start", fill=GREY)
    d.t(420, 108, "Index below 1:", 10, anchor="start", fill=GREY).t(420, 122, "P moves to market", 10, anchor="start", fill=GREY)
    web = d.fig("weber", "A triangle with two raw-material corners and a market corner; the plant sits at the point of least total transport cost inside it.",
                 "Weber's triangle: weight-losing materials pull the plant to the source; weight-gaining products pull it to the market.")
    notes.append(N("gs1-wg-industrial-localization-parameters", "Industrial location: factors, theory and shifting patterns", "fb2ac120",
     "Industry locates where total cost is least; the pull has moved from raw material and coal to ports, markets, skills and policy, which explains coastal steel and footloose technology clusters.",
     [H12 + ", Chapter 6 (Secondary Activities)", E12 + ", Chapter 8 (Manufacturing Industries)", "Alfred Weber, Theory of the Location of Industries (1909)",
      "Department for Promotion of Industry and Internal Trade: National Industrial Corridor Development Programme; Production Linked Incentive scheme documents"],
     """weber | What is Weber's material index? | Weight of localised raw material divided by weight of the finished product; above 1 pulls the plant to the raw material. | core
      factors | List the classical location factors. | Raw material, power, labour, market, transport, capital, water, and government policy; agglomeration economies add to them. | core
      footloose | What is a footloose industry? | One not tied to raw material or market by weight: light, high-value products, small plants, skilled labour; electronics and software. | dimensions
      freight | What was the Freight Equalisation Policy? | From 1952 to 1993 it equalised rail freight for coal, steel and cement nationwide, cancelling the location advantage of mineral-rich eastern States. | issues
      sugar | Why has the sugar industry shifted to peninsular India? | Higher sucrose content, longer crushing season, cooperatives and port access in Maharashtra, Karnataka and Tamil Nadu. | dimensions
      coastal | Why are new steel plants built on coasts? | Imported coking coal, export markets and cheap sea transport: Visakhapatnam, Paradip belt, Hazira; Japan and South Korea did the same. | dimensions
      pli | When was the Production Linked Incentive scheme launched and for how many sectors? | In 2020, extended to 14 sectors with an outlay of about ₹1.97 lakh crore. | way-forward""",
     """Principle: A plant seeks the site of **least cost and highest profit**; location factors change with technology and policy.
      Weber (1909): Least-cost theory; transport cost first, then labour and agglomeration; **material index** above 1 means raw-material orientation.
      Other theories: Lösch (1940), profit-maximising market areas; Marshall, agglomeration and industrial districts.
      Geographical factors: Raw material, power, water, labour, market, transport, site and climate.
      Non-geographical factors: Capital, government policy, banking, industrial inertia and, now, logistics and regulatory ease.""",
     """Raw material | Weight-losing, bulky or perishable inputs | Sugar mills in cane belts; cement near limestone; steel at Jamshedpur and Bhilai
      Power | Energy-intensive processes | Aluminium at Hirakud and Renukoot; Canada and Norway on hydropower
      Market | Weight-gaining, fragile or custom goods | Soft drinks, bakeries, automobiles near Delhi and Chennai
      Port and break of bulk | Imported inputs, export output | Jamnagar refineries; coastal steel in Japan; Visakhapatnam
      Labour and skill | Cheap or skilled workers | Garments in Tiruppur and Bangladesh; software in Bengaluru and Hyderabad
      Agglomeration | Shared suppliers, services, knowledge | Pune and Chennai auto clusters; Silicon Valley
      Policy | Incentives, corridors, public investment | Public-sector steel plants; SEZs; Delhi-Mumbai Industrial Corridor""",
     """Weber's least-cost theory | 1909 | Material index; locational triangle
      Lösch's market-area theory | 1940 | Demand side; hexagonal market areas
      Freight Equalisation Policy | 1952 to 1993 | Why eastern mineral States did not industrialise in proportion
      Bombay Plan and Second Five Year Plan | 1944, 1956 | Heavy industry in the mineral belt by State choice
      Special Economic Zones Act | 2005 | Export enclaves near ports and metros
      PM Gati Shakti National Master Plan | 2021 | Infrastructure planned around economic zones
      National Logistics Policy | 2022 | Cut logistics cost to global benchmarks
      India Semiconductor Mission | 2021 | Fabs at Dholera and Sanand, a test unit at Jagiroad: water, power and policy led
      Twelve industrial smart cities | 2024 | ₹28,602 crore under the National Industrial Corridor Development Programme""",
     """Regional concentration: A few western and southern States hold most factory output; the mineral-rich east lags.
      Legacy of policy: Freight equalisation and licensing weakened natural location advantage for four decades.
      Logistics cost: High inland freight and port dwell time blunt the competitiveness of interior sites.
      Land and water: Acquisition delay and water stress now decide feasibility as much as raw material.
      Environmental load: Clusters in river basins and on coasts concentrate pollution; 'critically polluted areas' recur.""",
     """Done: Eleven industrial corridors under the national programme; dedicated freight corridors; Sagarmala port-led industrial clusters.
      Done: PLI (2020) for 14 sectors; PM MITRA textile parks; India Semiconductor Mission.
      National Manufacturing Policy (2011): National Investment and Manufacturing Zones; raise manufacturing share of GDP to 25 per cent.
      North East Industrial Development Scheme and UNNATI (2024): Incentives for industrially backward regions.
      NITI Aayog: Coastal Economic Zones and plug-and-play parks to lower entry cost.
      Cleaner siting: Zoning atlases, common effluent plants and circular-economy parks so clusters stay within carrying capacity.""",
     "Account for the changing locational pattern of the iron and steel industry in the world, and comment on the growing importance of non-raw-material factors in industrial location. (15 marks)",
     """Intro: Weber's least-cost logic; steel is weight-losing, so it first sat on coalfields and ore fields.
      Classical pattern: Ruhr, Pittsburgh, Donbas, Jamshedpur; coal-ore-limestone triangle of Chotanagpur.
      Shift: coastal sites on imported ore and coal (Japan, South Korea, Visakhapatnam, Hazira); scrap-based mini mills near markets.
      Why: bulk shipping, falling coal use per tonne, export orientation, scrap and electric-arc furnaces.
      Wider trend: market, skill, agglomeration, logistics and policy now outweigh raw material; electronics, autos, software.
      Conclusion: location is dynamic; policy should build logistics and skills where natural advantage exists.
      For 10 marks: drop the theory in the intro and merge the last two body heads.""",
     "Steel moved from coalfields to coasts as transport and technology changed; across industry, markets, skills, logistics and policy now outweigh raw material.",
     """Account for: shift of an industry (steel, sugar, cotton textile); wants old factors, new factors, examples.
      Discuss: factors behind location of footloose or high-technology industry; wants skill, agglomeration, amenities.
      Examine: why mineral-rich eastern India is industrially backward; wants freight equalisation, infrastructure, governance views.
      Analyse: role of policy in industrial location; wants corridors, SEZs, PLI with what evaluations say.
      Compare: location of an industry in India with another country; wants same factor frame applied twice.""",
     extra={"core": [web]},
     pre=("pre-geo-manufacturing-industries", "Manufacturing industries: location factors, steel plants and industrial regions", "the plant-by-plant and region lists",
          "Mains: theory, shifting world patterns, policy-led location")))

    # ---- Interior of the Earth -------------------------------------------
    d = D(540, 220, "Layers of the earth")
    for y, h, nm, sub, f in ((14, 26, "Crust", "5 to 70 km thick; sial over sima", LG), (40, 62, "Mantle", "to 2,900 km; asthenosphere in upper part", LB),
                             (102, 56, "Outer core (liquid)", "to about 5,150 km; nickel-iron", LO), (158, 48, "Inner core (solid)", "to 6,371 km", LG)):
        d.rect(20, y, 330, h, fill=f, stroke=GREY).t(185, y + h / 2 - 1, nm, 12).t(185, y + h / 2 + 13, sub, 10, fill=GREY)
    d.line(350, 40, 370, 40).t(375, 44, "Moho", 11, anchor="start")
    d.line(350, 102, 370, 102).t(375, 100, "Gutenberg, 2,900 km:", 11, anchor="start").t(375, 114, "S-waves stop", 10, anchor="start", fill=ORG)
    d.line(350, 158, 370, 158).t(375, 162, "Lehmann", 11, anchor="start")
    lay = d.fig("layers", "Four stacked bands for crust, mantle, liquid outer core and solid inner core, with the Moho, Gutenberg and Lehmann discontinuities marked.",
                "Three boundaries to label in any sketch; the S-wave stop at 2,900 km is the proof of a liquid outer core.")
    notes.append(N("gs1-wg-interior-of-the-earth", "Interior of the earth: evidence, layers and why it matters", "0d347d2a",
     "The interior is known almost entirely from seismic waves; its layered heat engine drives plate motion, volcanism and the magnetic field that makes the surface habitable.",
     [P11 + ", Chapter 3 (Interior of the Earth)", "United States Geological Survey, The Interior of the Earth (general interest publication)",
      "Ministry of Earth Sciences, Scientific Deep Drilling in the Koyna Intraplate Seismic Zone", "Indian Space Research Organisation, Chandrayaan-3 ILSA results (2023)"],
     """direct | How deep has drilling reached? | About 12 km, at the Kola Superdeep Borehole (Russia); the earth's radius is 6,371 km. | core
      moho | What does the Moho separate? | Crust from mantle (Mohorovicic, 1909). | dimensions
      gutenberg | What lies at 2,900 km? | The Gutenberg discontinuity, between the mantle and the liquid outer core. | dimensions
      lehmann | Who showed that the inner core is solid? | Inge Lehmann, in 1936, from P-waves reflected within the core. | dimensions
      shadow | What do the shadow zones prove? | S-waves vanish beyond 105° and P-waves between 105° and 145°: the outer core is liquid and bends P-waves. | core
      astheno | What is the asthenosphere? | The weak, partly molten upper-mantle layer down to about 400 km on which lithospheric plates move; source of magma. | dimensions
      dynamo | What generates the earth's magnetic field? | Convection of liquid iron in the outer core (the geodynamo). | dimensions""",
     """Direct sources: Mining (to about 3 to 4 km in South Africa), deep drilling (**Kola, about 12 km**), and volcanic material.
      Indirect sources: **Seismic waves** (chief source), gravity anomalies, the magnetic field, meteorites, and the rise of temperature, pressure and density with depth.
      Seismic logic: Wave speed changes with density; **S-waves do not pass through liquid**; sudden changes mark discontinuities.
      Shadow zones: P-waves absent at **105° to 145°**; S-waves absent beyond **105°**, over 40 per cent of the surface.
      Chemical layers: Crust (sial, sima), mantle, core (nife); mechanical layers: lithosphere, asthenosphere, mesosphere, outer and inner core.""",
     """Crust | Oceanic about 5 km (basalt), continental about 30 km (granite), up to 70 km under the Himalaya | Density 2.7 to 3.0 g per cubic cm
      Mantle | From the Moho to 2,900 km; about 83 per cent of volume | Asthenosphere to 400 km feeds volcanoes
      Outer core | Liquid nickel-iron, 2,900 to about 5,150 km | No S-waves; geodynamo
      Inner core | Solid under pressure, to 6,371 km | Lehmann, 1936; density about 13 g per cubic cm at the centre
      Heat | Primordial heat and radioactive decay | Gradient about 25 to 30°C per km near the surface
      Magnetism | Field shields the surface from the solar wind; it reverses over geological time | Magnetic stripes on the ocean floor record reversals""",
     """Mohorovicic | 1909 | Crust-mantle boundary from a Croatian earthquake
      Gutenberg | 1913 | Core-mantle boundary at 2,900 km
      Lehmann | 1936 | Solid inner core
      Holmes | 1930s | Mantle convection as the driver of drift
      Kola Superdeep Borehole | 1970 to 1989 | 12,262 m; limit of direct observation
      Koyna deep drilling (MoES) | 2017 | 3 km pilot borehole to study reservoir-triggered earthquakes
      Puga Valley, Ladakh | 2021 | ONGC pilot for geothermal power
      Chandrayaan-3 ILSA | 2023 | First seismometer recordings at the lunar south polar region
      Seismic tomography | since 1980s | Three-dimensional images of slabs and plumes in the mantle""",
     """Inaccessible: Direct sampling covers under 0.2 per cent of the radius; everything deeper is inferred.
      Model dependence: Composition and temperature of the core rest on laboratory analogues and meteorites.
      Uneven stations: Few seismometers on the ocean floor and in the southern hemisphere blur the image.
      Open questions: The source of mantle plumes and the timing of field reversals are debated.
      Hazard link: Poor knowledge of local crustal structure limits earthquake hazard maps and early warning.
      Untapped heat: India's geothermal provinces (Himalaya, Cambay, Son-Narmada) remain at pilot stage.""",
     """Done: National seismological network under the National Centre for Seismology; borehole observatory at Koyna.
      Done: Deep Ocean Mission (2021) for ocean-floor survey and exploration.
      Ministry of Earth Sciences: Dense broadband and ocean-bottom seismometers to image the Indian plate and Himalayan thrusts.
      Geothermal: Scale up Puga and Cambay pilots within a renewable-energy policy for geothermal power.
      Planetary comparison: Use lunar and Martian seismology to test models of the earth's formation.
      Application: Feed crustal-structure maps into microzonation, mineral exploration and tunnel design.""",
     "How do we know the interior of the earth when we cannot observe it directly? Discuss the significance of this knowledge. (15 marks)",
     """Intro: radius 6,371 km, deepest hole about 12 km; knowledge is inferential.
      Direct sources and limits: mines, Kola, volcanic material.
      Indirect sources: seismic waves and shadow zones (draw the layers), gravity, magnetism, meteorites.
      The model: crust, mantle, liquid outer core, solid inner core; Moho, Gutenberg, Lehmann.
      Significance: plate tectonics and hazards; geodynamo and habitability; minerals and geothermal energy.
      Conclusion: seismology turned earthquakes into a probe; better networks mean better hazard science.
      For 10 marks: keep sources and the model; give significance in three bullets.""",
     "Seismic waves reveal a layered earth with a liquid outer core; that structure drives tectonics and the magnetic field, so it bears directly on hazard and resources.",
     """Explain: sources of information about the interior; wants direct and indirect, with seismic evidence central.
      Discuss: how shadow zones reveal the core; wants P and S behaviour with a sketch.
      Describe: structure of the earth; wants layers, thickness, state, discontinuities.
      Examine: significance of the earth's magnetic field or internal heat; wants geodynamo, shielding, geothermal use.
      Link: interior and surface processes; wants asthenosphere, convection, plates.""",
     extra={"dimensions": [lay]},
     pre=("pre-geo-interior-of-the-earth", "Interior of the earth: layers, discontinuities and seismic waves", "densities, depths and wave properties in full",
          "Mains: how the interior is known and why it matters for hazard, energy and habitability")))

    # ---- Jet streams -----------------------------------------------------
    d = D(580, 200, "Jet streams in cross-section")
    d.line(40, 170, 545, 170, w=2)
    d.path("M40,40 L200,40 M215,70 L370,70 M385,105 L545,105", stroke=BLUE, w=2)
    d.circ(207, 55, 11, fill=LO, stroke=ORG).circ(377, 88, 11, fill=LO, stroke=ORG)
    d.t(207, 30, "Subtropical jet", 11).t(377, 60, "Polar front jet", 11)
    d.t(120, 34, "Tropopause, about 16 km", 10, fill=BLUE).t(470, 99, "about 9 km", 10, fill=BLUE)
    d.line(377, 100, 420, 170, color=GREY, dash=True).t(432, 150, "polar front", 10, anchor="start", fill=GREY)
    d.t(120, 120, "Warm tropical air", 11, fill=ORG).t(490, 140, "Cold polar air", 11, fill=BLUE)
    d.t(40, 188, "Equator", 10, anchor="start").t(207, 188, "30°", 10).t(377, 188, "60°", 10).t(545, 188, "Pole", 10, anchor="end")
    js = d.fig("jets", "Section from equator to pole showing the tropopause stepping down and the subtropical and polar front jets at the two breaks.",
               "Jets sit at tropopause breaks where the temperature contrast is sharpest; both blow from the west, into the page.")
    notes.append(N("gs1-wg-jet-streams", "Jet streams: types, causes and influence on weather and the monsoon", "21e1e052",
     "Jet streams are fast upper-air westerlies born of temperature contrast; their position steers mid-latitude storms and, over India, times the western disturbances and the monsoon burst.",
     [P11 + ", Chapter 9 (Atmospheric Circulation and Weather Systems)", I11 + ", Chapter 4 (Climate)", "World Meteorological Organization, International Meteorological Vocabulary (jet stream)",
      "India Meteorological Department, Monsoon FAQ and Western Disturbances terminology"],
     """define | What is a jet stream? | A narrow, meandering band of very fast winds near the tropopause, generally westerly, with core speeds above about 120 km per hour. | core
      cause | What causes jet streams? | Sharp horizontal temperature contrast (thermal wind) plus the Coriolis force acting on poleward-moving air. | core
      two | Name the two permanent jets of each hemisphere. | The polar front jet (about 40 to 60°) and the subtropical westerly jet (about 25 to 35°). | dimensions
      tej | Which jet appears only in the northern summer over India and Africa? | The Tropical Easterly Jet, at about 14 to 16 km, from the heated Tibetan Plateau. | dimensions
      somali | What is the Somali jet? | A low-level cross-equatorial jet off East Africa at about 1.5 km that feeds moisture to the south-west monsoon. | dimensions
      wd | Which jet steers western disturbances into India? | The southern branch of the subtropical westerly jet, south of the Himalaya in winter. | dimensions
      rossby | What are Rossby waves? | Large meanders of the polar front jet; ridges bring warm, settled weather and troughs bring cold, stormy weather. | dimensions""",
     """Definition: Narrow bands of strong, mostly **westerly** wind in the upper troposphere, thousands of km long, a few hundred km wide, a few km deep.
      Cause: **Temperature gradient** between air masses creates a pressure gradient aloft; **Coriolis** turns the flow eastward.
      Seasonality: Stronger and nearer the equator in **winter**, when the pole-equator contrast is greatest.
      Path: They meander as **Rossby waves**; the index cycle runs from a straight zonal flow to deep loops and cut-off lows.
      History: Observed by Wasaburo Oishi over Japan in the 1920s and by high-altitude bomber crews in the Second World War.""",
     """Polar front jet | At the polar front, 9 to 12 km; most variable | Steers temperate cyclones across North America and Europe
      Subtropical westerly jet | Poleward edge of the Hadley cell, 10 to 16 km; steadier | Winter rain in north-west India through western disturbances
      Tropical Easterly Jet | June to September, Tibet to Africa | Strong jet goes with an active monsoon over India
      Somali low-level jet | Cross-equatorial flow along East Africa | Moisture supply to the Arabian Sea branch
      Polar night jet | Stratospheric, in the winter hemisphere | Encloses the polar vortex; sudden warming sends cold outbreaks
      Rossby waves | Ridges and troughs; blocking when they stall | Heat domes, cold waves, prolonged rain""",
     """Oishi's pilot-balloon observations | 1920s | First record of the jet over Japan
      Rossby, long waves in the westerlies | 1939 | Theory of jet meanders
      Koteswaram, Tropical Easterly Jet | 1958 | Tibetan heating and the Indian monsoon
      Flohn, thermal role of Tibet | 1950s to 1960s | Elevated heat source; shift of the westerly jet north of the plateau
      Findlater, Somali jet | 1969 | Low-level jet and monsoon rainfall over western India
      Russia heatwave and Pakistan floods | 2010 | One stalled Rossby wave, two disasters
      Pacific North-West heat dome | 2021 | Blocking ridge; Lytton, Canada, reached 49.6°C
      IPCC AR6, Working Group I | 2021 | Low confidence that Arctic warming is already changing mid-latitude jets
      Western disturbances and 2013 Kedarnath | 2013 | Trough in the westerlies met the monsoon current""",
     """Wavier jet debate: Some studies link Arctic amplification to slower, wavier jets and longer extremes; IPCC AR6 rates confidence as low.
      Blocking events: Stalled ridges and troughs cause multi-week heatwaves and floods that forecasts catch late.
      Monsoon timing: Delayed northward shift of the subtropical jet delays the onset over north India.
      Changing western disturbances: Fewer strong winter systems cut snowfall and rabi-season rain; summer incursions raise flood risk.
      Aviation: Clear-air turbulence near jets is projected to increase; routes and fuel use depend on jet position.
      Data gaps: Upper-air soundings over oceans and the Tibetan Plateau are sparse.""",
     """Done: IMD's radiosonde network, wind profilers and INSAT-3D/3DR soundings track upper-air flow.
      Done: Extended-range forecasts (two to four weeks) from the National Monsoon Mission models.
      Mission Mausam (2024): More radars, profilers and radiometers to observe the upper troposphere.
      WMO: Shared global observing system and aircraft-based observations to fill ocean gaps.
      Sector use: Impact-based forecasts for heatwave and cold wave; aviation turbulence advisories.
      Research: Joint work on the Tibetan Plateau and Arctic links to the Indian monsoon under the Ministry of Earth Sciences.""",
     "What are jet streams? Discuss their role in the Indian monsoon and in the winter weather of north India. (15 marks)",
     """Intro: define; temperature contrast plus Coriolis; draw the cross-section with two jets.
      Winter: subtropical westerly jet splits around Tibet; southern branch along about 25°N brings western disturbances, snow and rabi rain.
      Onset: in June the jet shifts north of Tibet; the monsoon trough and south-westerlies advance, the 'burst'.
      Monsoon season: Tropical Easterly Jet from Tibetan heating; Somali low-level jet feeds moisture.
      Breaks and extremes: jet troughs meeting monsoon air (Kedarnath 2013); blocking and heatwaves.
      Conclusion: upper-air flow is the control behind surface seasons; observing it improves forecasts.
      For 10 marks: three heads only, winter, onset, monsoon season.""",
     "The seasonal migration of the subtropical westerly jet and the rise of the easterly jet frame India's year: western disturbances in winter, the monsoon in summer.",
     """Explain: origin and characteristics of jet streams; wants thermal wind, tropopause breaks, a sketch.
      Discuss: jet streams and the mechanism of the Indian monsoon; wants westerly jet shift, easterly jet, Somali jet.
      Examine: jet stream behaviour and extreme weather; wants Rossby waves, blocking, the confidence caveat.
      Account for: winter rainfall in north-west India; wants western disturbances steered by the subtropical jet.
      Comment: significance for aviation; wants tailwinds, turbulence, route planning.""",
     extra={"core": [js]},
     pre=("pre-geo-atmospheric-circulation-and-weather-systems", "Weather systems: air masses, fronts, cyclones, jet streams and ENSO", "heights, latitudes and definitions",
          "Mains: jets as the control of India's seasons and of mid-latitude extremes")))

    # ---- Landform evolution by agent --------------------------------------
    d = D(580, 200, "Long profile of a river")
    d.path("M30,30 C120,120 260,150 550,160 L550,175 L30,175 Z", fill=LO, stroke=GREY)
    d.line(215, 20, 215, 175, dash=True).line(385, 20, 385, 175, dash=True)
    d.t(120, 18, "Upper course", 12).t(300, 18, "Middle course", 12).t(470, 18, "Lower course", 12)
    d.t(128, 40, "V-valley, gorge,", 10, fill=GREY).t(128, 53, "waterfall, rapids", 10, fill=GREY)
    d.t(300, 80, "meanders, fans,", 10, fill=GREY).t(300, 93, "terraces", 10, fill=GREY)
    d.t(470, 110, "floodplain, levee,", 10, fill=GREY).t(470, 123, "oxbow lake, delta", 10, fill=GREY)
    d.arr(60, 192, 520, 192, BLUE).t(290, 188, "erosion dominant            deposition dominant", 10, fill=BLUE)
    d.t(34, 28, "Source", 10, anchor="start").t(552, 152, "Base level", 10, anchor="end")
    rp = d.fig("profile", "Concave long profile of a river from source to mouth divided into upper, middle and lower courses with the landforms of each.",
               "A graded river: vertical erosion upstream, lateral erosion mid-way, deposition near base level.")
    notes.append(N("gs1-wg-landform-evolution-by-agent", "Landform evolution by agent: rivers, glaciers, wind, waves and groundwater", "bcaa8337",
     "Each agent of erosion leaves a signature set of erosional and depositional landforms; reading them explains floodplains, deltas, karst and coasts, and the hazards of living on them.",
     [P11 + ", Chapter 7 (Landforms and their Evolution)", "W. M. Davis, The Geographical Cycle (Geographical Journal, 1899)",
      "Ministry of Environment, Forest and Climate Change: Coastal Regulation Zone Notification (2019); Sustainable Sand Mining Management Guidelines (2016)",
      "National Disaster Management Authority, Guidelines on Management of Glacial Lake Outburst Floods (2020)"],
     """davis | What three controls did Davis give for landforms? | Structure, process and stage (youth, maturity, old age), ending in a peneplain. | core
      river-e | Name three erosional landforms of a river's upper course. | V-shaped valley, gorge or canyon, and waterfall with plunge pool; potholes too. | dimensions
      glacier | Which glacial landforms mark erosion and which deposition? | Erosion: cirque, arete, horn, U-valley, hanging valley, fjord. Deposition: moraines, drumlins, eskers, outwash plain. | dimensions
      karst | What are the typical karst features? | Sinkholes, lapies, uvalas, poljes and caves with stalactites, stalagmites and pillars, formed in limestone by solution. | dimensions
      wind | Name two dune types and their wind setting. | Barchan, crescent-shaped with horns downwind under one steady wind; seif, a long ridge parallel to the wind. | dimensions
      coast | Which features show an emergent and a submergent coast? | Emergent: raised beaches, wave-cut platforms above sea level. Submergent: rias, fjords, drowned valleys. | dimensions
      king | Who proposed pediplanation? | L. C. King (1953): slopes retreat parallel to themselves, leaving pediments and inselbergs. | value-adds""",
     """Idea: A landform is the product of an **agent** working on a rock **structure** over **time**; each agent both erodes and deposits.
      Agents: Running water (humid regions), groundwater (limestone), glaciers (high latitude and altitude), wind (arid), waves and currents (coasts).
      Davis (1899): Cycle of erosion through **youth, maturity and old age** to a **peneplain**; uplift first, erosion after.
      Alternatives: Penck (1924), uplift and erosion together; King (1953), parallel slope retreat; Hack (1960), dynamic equilibrium.
      Base level: Sea level is the ultimate limit of river erosion; a fall in base level causes **rejuvenation** (terraces, incised meanders).""",
     """Running water | V-valley, gorge, waterfall, pothole, incised meander | Alluvial fan, floodplain, levee, oxbow lake, delta | Marble Rocks gorge on the Narmada; Kosi fan; Sundarbans delta
      Groundwater | Sinkhole, lapies, uvala, polje, cave | Stalactite, stalagmite, pillar | Meghalaya caves; Borra Caves, Andhra Pradesh
      Glacier | Cirque, arete, horn, U-valley, hanging valley | Moraine, drumlin, esker, outwash plain | Gangotri and Siachen valleys; moraine-dammed lakes in Sikkim
      Wind | Deflation hollow, mushroom rock, yardang, inselberg, pediment | Barchan, seif, loess | Thar dunes near Jaisalmer; loess of northern China
      Waves | Cliff, wave-cut platform, cave, arch, stack | Beach, spit, bar, lagoon, tombolo | Chilika and Pulicat lagoons; Kerala backwaters
      Rejuvenation | Knick point, terraces, entrenched meanders | Paired terraces | Chambal ravines; Himalayan river terraces""",
     """Davis, cycle of erosion | 1899 | Structure, process, stage; peneplain
      Penck, Die Morphologische Analyse | 1924 | Slope form reflects the rate of uplift
      King, pediplanation | 1953 | Semi-arid landscapes; inselbergs of the Deccan and Africa
      Hack, dynamic equilibrium | 1960 | Landforms adjust to process, with no fixed stages
      Model Flood Plain Zoning Bill | 1975 | Regulate building on active floodplains; few States have enacted it
      Sand mining guidelines | 2016, 2020 | District survey reports; monitoring of riverbed mining
      Coastal Regulation Zone Notification | 2019 | No-development zones based on the hazard line and tidal influence
      NDMA GLOF guidelines | 2020 | Inventory and monitoring of moraine-dammed lakes
      Majuli, Assam | 2016 | River-island district shrinking through bank erosion by the Brahmaputra""",
     """Floodplain occupation: Levees and encroachment put people on land the river periodically reclaims.
      Sinking deltas: Upstream dams trap sediment; the Ganga-Brahmaputra, Krishna and Godavari deltas are subsiding and eroding.
      Sand mining: Excess riverbed mining lowers beds, undermines bridges and starves beaches.
      Glacial retreat: Growing moraine-dammed lakes raise outburst-flood risk in Sikkim, Uttarakhand and Ladakh.
      Coastal erosion: Ports, seawalls and groynes interrupt longshore drift and shift erosion down-coast.
      Ravines and desertification: Gully erosion along the Chambal and Yamuna and dune advance degrade farmland.""",
     """Done: National Centre for Coastal Research shoreline-change atlas; CRZ 2019; MISHTI mangrove plantation (2023).
      Done: NDMA inventory and monitoring of high-risk glacial lakes under the national GLOF mitigation programme.
      Floodplain zoning: Enact the 1975 Model Bill; map and keep the active floodplain free of permanent building.
      Sediment management: Environmental flows and sediment passes at dams so deltas receive silt.
      Sand: District survey reports, manufactured sand and satellite monitoring under the 2020 enforcement guidelines.
      Ravine reclamation: Check dams, afforestation and levelling on a watershed basis in the Chambal belt.""",
     "Describe the landforms produced by running water in its erosional and depositional phases, and explain why river-built landforms are both the most productive and the most hazardous. (15 marks)",
     """Intro: rivers are the dominant agent in humid lands; draw the long profile with three courses.
      Erosional: V-valley, gorge, waterfall, potholes, incised meanders, terraces; Narmada at Bhedaghat.
      Depositional: alluvial fan, floodplain, levee, oxbow, delta; Kosi fan, Ganga plain, Sundarbans.
      Productive: fresh silt, flat land, groundwater; the Northern Plains feed a large share of India.
      Hazardous: floods, channel shifts (Kosi), bank erosion (Majuli), delta subsidence.
      Conclusion: live with the river through zoning and sediment continuity. For 10 marks: one table of landforms, then productive and hazardous in two lines each.
      Diagram tip: label at least six landforms on the profile.""",
     "Rivers cut valleys upstream and build fans, plains and deltas downstream; the same deposition that makes these lands fertile keeps them flood-prone.",
     """Describe: landforms of an agent (river, glacier, wind, waves, karst); wants erosional and depositional sets with examples and a sketch.
      Compare: Davis and Penck, or humid and arid landscape evolution; wants assumptions and outcomes.
      Explain: formation of deltas or karst topography; wants conditions required and Indian cases.
      Examine: human interference with fluvial or coastal processes; wants dams, sand mining, seawalls.
      Account for: ravines of the Chambal or lagoons of the east coast; wants process and consequence.""",
     dim_cols="Agent | Erosional forms | Depositional forms | Example", extra={"core": [rp]},
     pre=("pre-geo-geomorphic-processes-and-landforms", "Geomorphic processes and landforms: agents, erosional and depositional features", "definitions of each landform",
          "Mains: models of evolution, Indian examples, landform as resource and hazard")))
    return notes
