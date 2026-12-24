"""MAINS-GS1-GEO part 2: World physical geography, static units L to T (7 notes)."""
from part0_common import *


def build():
    notes = []

    # ---- Landforms across the world ---------------------------------------
    visual("gs1-wg-landforms-across-the-world", "dimensions", "map",
           "World relief map marking the young fold mountain belts (Rockies, Andes, Alps, Himalaya), old mountains (Appalachians, Urals), major plateaus (Tibet, Deccan, African, Brazilian, Colorado) and great plains (North American, Amazon, European, Indo-Gangetic, North China)",
           "Survey of India (world physical map); National Atlas and Thematic Mapping Organisation", "Young fold mountains trace plate margins; old shields form plateaus; plains lie where rivers have filled the gaps.")
    notes.append(N("gs1-wg-landforms-across-the-world", "Landforms across the world: mountains, plateaus and plains", "ed7ace53",
     "Mountains, plateaus and plains are second-order relief built by tectonics and reshaped by erosion; they decide where water, minerals, farming and people concentrate.",
     [P11 + ", Chapter 4 (Distribution of Oceans and Continents) and Chapter 7 (Landforms and their Evolution)", "NCERT Class VI, The Earth: Our Habitat, Chapter 6 (Major Landforms of the Earth)",
      "Food and Agriculture Organization, Mapping the Vulnerability of Mountain Peoples to Food Insecurity (2015)", "United Nations General Assembly resolution 76/129 (International Year of Sustainable Mountain Development, 2022)"],
     """orders | What are the three orders of relief? | First: continents and ocean basins. Second: mountains, plateaus, plains. Third: valleys, dunes, deltas carved by agents. | core
      fold | Name young and old fold mountains. | Young: Himalaya, Alps, Andes, Rockies (Tertiary). Old: Appalachians, Urals, Aravalli. | dimensions
      block | How do block mountains form? | By faulting: uplifted blocks are horsts (Vosges, Black Forest), sunken blocks are grabens or rift valleys (Rhine, East African Rift). | dimensions
      plateau | Give the types of plateau with examples. | Intermontane (Tibet, Altiplano), piedmont (Patagonia, Malwa), continental (Deccan, African), volcanic (Columbia-Snake, north-west Deccan). | dimensions
      plains | How are plains classified by origin? | Structural (Russian Platform), erosional (peneplains) and depositional (Indo-Gangetic, Hwang Ho, Mississippi). | dimensions
      share | What share of land and people do mountains hold? | Roughly a quarter of the land surface and about 15 per cent of the world's people (FAO). | value-adds
      tower | Why are mountains called water towers? | They store snow and ice and feed rivers on which about half of humanity depends. | value-adds""",
     """Orders of relief: Continents and oceans (first), mountains, plateaus and plains (second), agent-made features (third).
      Mountains: Fold (compression at convergent margins), block (faulting), volcanic (accumulation) and residual (erosion of old uplands).
      Plateaus: Elevated flat-topped land with at least one steep side; often old, stable shields rich in minerals.
      Plains: Low, level land; the depositional type carries the densest farming populations.
      Rule to state: Young fold mountains and volcanoes follow plate margins; plateaus and shields sit in plate interiors.""",
     """Young fold mountains | High, rugged, seismically active, snow-fed rivers | Himalaya, Andes, Alps, Rockies | Hydropower, tourism; earthquake and landslide risk
      Old mountains | Worn down, rounded, mineral-bearing | Appalachians (coal), Urals (iron), Aravalli | Mining; low relief eases transport
      Block mountains and rifts | Horst and graben | Vosges and Black Forest; East African Rift; Narmada and Tapi troughs | Lakes, routeways, geothermal heat
      Volcanic mountains | Cones on plate margins and hotspots | Fuji, Kilimanjaro, Cotopaxi, Mauna Loa | Fertile soil; eruption hazard
      Plateaus | Shields and lava tablelands | African, Brazilian, Western Australian, Deccan, Chotanagpur | Gold, diamonds, iron ore, coal; waterfalls for power
      Depositional plains | Alluvium, loess, glacial drift | Indo-Gangetic, North China, Mississippi, Prairies | Granaries; dense population; floods""",
     """Davis' cycle of erosion | 1899 | Mountains wear down to peneplains over time
      Plate tectonics | 1967 | Explains the belted pattern of fold mountains
      Rio Earth Summit, Agenda 21 Chapter 13 | 1992 | First global text on fragile mountain ecosystems
      International Year of Mountains | 2002 | International Mountain Day, 11 December, from 2003
      National Mission for Sustaining the Himalayan Ecosystem | 2010 | One of the eight NAPCC missions
      FAO mountain vulnerability study | 2015 | One in three mountain people in developing countries faces food insecurity
      International Year of Sustainable Mountain Development | 2022 | UN General Assembly focus on mountain livelihoods
      International Year of Glaciers' Preservation | 2025 | World Day for Glaciers, 21 March
      Chotanagpur Plateau | standing example | 'Ruhr of India': coal, iron ore, mica on an old plateau""",
     """Fragile mountains: Steep slopes, thin soils and seismicity; roads, dams and tourism exceed carrying capacity.
      Glacier loss: Retreat threatens dry-season flow of rivers that rise in the Hindu Kush Himalaya, Andes and Alps.
      Plateau mining: Mineral wealth lies under forest and tribal land; displacement and pollution follow extraction.
      Plain pressures: Floods, waterlogging, falling water tables and loss of farmland to cities.
      Remoteness: Mountain and plateau regions lag in income and services; out-migration empties villages.
      Border relief: Many high ranges are international frontiers, adding strategic pressure to ecological stress.""",
     """Done: National Mission for Sustaining the Himalayan Ecosystem (2010); Hill Area and Border Area development programmes; Vibrant Villages Programme (2023).
      Done: District Mineral Foundation (2015) for mining-affected plateau areas.
      Agenda 21, Chapter 13: Integrated watershed development and alternative livelihoods in mountains.
      NITI Aayog (2018): Reports on Himalayan springs, sustainable tourism and shifting cultivation; a Himalayan States Regional Council.
      Carrying capacity: Assess hill towns before new construction, as directed by the Supreme Court in 2023 proceedings.
      Plains: Floodplain zoning, conjunctive water use and protection of prime farmland in master plans.""",
     "\"Landforms set the stage for human activity.\" Discuss with reference to the major mountains, plateaus and plains of the world. (15 marks)",
     """Intro: three orders of relief; second-order landforms as the frame of settlement and economy.
      Mountains: water towers, hydropower, forests, tourism; barriers and climatic divides; hazards. Himalaya, Alps, Andes.
      Plateaus: mineral storehouses and waterfalls; African gold and copper, Western Australian iron, Chotanagpur coal.
      Plains: alluvial granaries, dense networks and cities; Indo-Gangetic, North China, Mississippi; floods.
      Limits of determinism: technology and trade (Swiss economy, Israeli drylands) loosen the control of relief.
      Conclusion: relief conditions, people decide; sustainability means working within each landform's limits.
      For 10 marks: one line of intro, a three-row table, and the caveat.""",
     "Mountains supply water and energy, plateaus minerals and plains food, so the world's economic geography follows its relief, modified by technology.",
     """Discuss: significance of a landform type for human activity; wants resources, constraints, examples from three continents.
      Classify: mountains or plateaus by origin; wants type, process, example.
      Account for: location of the world's fold mountains along continental margins; wants plate convergence.
      Examine: why mountain regions remain poor despite rich resources; wants access, fragility, governance.
      Compare: economic use of two plateaus or two plains; wants the same factor frame applied twice.""",
     dim_cols="Landform | Character | Examples | Human significance",
     pre=("pre-geo-world-physical-features-and-landmarks", "World physical features: peaks, ranges, deserts, plateaus and records", "the names, heights and records",
          "Mains: classification by origin and the human significance of each landform")))

    # ---- Oceanography ------------------------------------------------------
    d = D(580, 190, "Ocean floor profile")
    d.rect(20, 40, 545, 130, fill=LB)
    d.path("M20,40 L20,170 L565,170 L565,150 L520,150 L500,172 L480,150 L420,148 L380,95 L360,110 L340,95 L300,148 L200,148 L150,95 L60,52 L20,40 Z", fill=LO, stroke=GREY)
    d.line(20, 40, 565, 40, color=BLUE, w=2)
    d.t(40, 34, "Shelf", 11, anchor="start").t(118, 66, "Slope", 11).t(180, 130, "Rise", 10)
    d.t(250, 140, "Abyssal plain", 11).t(360, 84, "Mid-oceanic ridge", 11).t(500, 142, "Trench", 11)
    d.t(300, 34, "sea level", 10, fill=BLUE).t(35, 186, "0 to 200 m", 10, anchor="start", fill=GREY).t(250, 186, "3,000 to 6,000 m", 10, fill=GREY).t(500, 186, "below 6,000 m", 10, fill=GREY)
    of = d.fig("floor", "Profile of the ocean floor from the continental shelf through slope, rise, abyssal plain and mid-oceanic ridge to a trench.",
               "Shelf for fish and oil, abyssal plain for nodules, ridge for new crust, trench for subduction.")
    visual("gs1-wg-oceanography", "dimensions", "map", "World map of surface ocean currents with warm currents (Gulf Stream, Kuroshio, Brazil, Agulhas) and cold currents (Labrador, California, Humboldt, Benguela, Canary, Oyashio) in two colours, the five gyres, and the fishing grounds where they meet",
           "Indian National Centre for Ocean Information Services; National Atlas and Thematic Mapping Organisation", "Gyres turn clockwise in the north and anticlockwise in the south; cold currents wash the western margins of continents.")
    notes.append(N("gs1-wg-oceanography", "Oceanography: ocean relief, temperature, salinity, currents and tides", "8429938b",
     "Oceans move heat through currents, feed fisheries where waters mix or upwell, and hold seabed resources; warming, acidification and overuse now threaten each of these services.",
     [P11 + ", Chapters 12 and 13 (Water (Oceans); Movements of Ocean Water)", "United Nations Convention on the Law of the Sea (1982), Parts II, V and VI",
      "IPCC Special Report on the Ocean and Cryosphere in a Changing Climate (2019)", "Ministry of Earth Sciences, Deep Ocean Mission (2021) and Blue Economy policy framework (draft, 2021)"],
     """relief | Name the four major divisions of the ocean floor. | Continental shelf, continental slope, deep-sea (abyssal) plain and oceanic deeps or trenches. | core
      salinity | What is average ocean salinity, and where is it highest in the open ocean? | About 35 parts per thousand; highest near the tropics of Cancer and Capricorn, where evaporation is high and rain low. | dimensions
      thermocline | What is the thermocline? | The layer, roughly 100 to 1,000 m deep, where temperature falls rapidly; it separates warm surface water from cold deep water. | dimensions
      gyre | Which way do the ocean gyres turn? | Clockwise in the northern hemisphere, anticlockwise in the southern, because of the Coriolis force. | dimensions
      fish | Why are the Grand Banks and the seas off Japan rich fishing grounds? | Warm and cold currents meet there (Gulf Stream with Labrador; Kuroshio with Oyashio), mixing nutrients and feeding plankton. | dimensions
      tides | When do spring and neap tides occur? | Spring tides at new and full moon (sun, earth, moon in line); neap tides at the quarters. | dimensions
      eez | What limits does UNCLOS set? | Territorial sea 12 nautical miles, contiguous zone 24, exclusive economic zone 200, continental shelf up to 350 in defined cases. | value-adds""",
     """Extent: Oceans cover about **71 per cent** of the surface and hold about **97 per cent** of the earth's water.
      Relief: Shelf (to about 200 m), slope, abyssal plain (3,000 to 6,000 m), trenches; ridges, seamounts, guyots, canyons.
      Temperature: Falls from equator to pole and with depth; three layers with the **thermocline** in between.
      Salinity: Average **35 parts per thousand**; controlled by evaporation, rain, river inflow, ice and mixing.
      Movements: Waves (wind), tides (moon and sun), currents (wind, density, Coriolis, coast shape).
      Legal anchor: **UNCLOS, 1982**; in India, the Maritime Zones Act, 1976.""",
     """Currents and climate | Warm currents heat and moisten east coasts and high-latitude west coasts; cold currents dry western margins | North Atlantic Drift keeps north-west European ports ice-free; Humboldt and the Atacama
      Fisheries | Mixing zones and upwelling raise nutrients | Grand Banks; Peru coast; Japan
      Indian Ocean | Landlocked in the north; currents reverse with the monsoon | Somali Current flows north in summer, south in winter
      Tides | Navigation, fishing, tidal energy | Bay of Fundy has the highest range; Gulfs of Khambhat and Kachchh have India's highest
      Thermohaline circulation | Density-driven global conveyor | Deep water forms in the North Atlantic and around Antarctica
      Resources | Shelf oil and gas, placers, nodules, salt, energy | Mumbai High; polymetallic nodules of the Central Indian Ocean Basin""",
     """UNCLOS | 1982 | Maritime zones; 'common heritage of mankind' for the deep seabed
      International Seabed Authority | 1994 | Regulates mining in the Area beyond national jurisdiction
      INCOIS, Hyderabad | 1999 | Potential fishing zone advisories, ocean state forecasts, tsunami warning
      IPCC ocean and cryosphere report | 2019 | Ocean has taken up over 90 per cent of excess heat since 1970
      UN Decade of Ocean Science | 2021 to 2030 | Science for SDG 14
      Deep Ocean Mission | 2021 | About ₹4,077 crore over five years; Samudrayaan and Matsya 6000
      Kunming-Montreal Framework | 2022 | 30 per cent of marine areas protected by 2030
      High Seas (BBNJ) Agreement | 2023 | Marine protected areas and benefit sharing beyond national jurisdiction""",
     """Warming: Heat uptake raises sea level, fuels marine heatwaves and intensifies cyclones.
      Acidification: Absorbed carbon dioxide has lowered surface pH by about 0.1, weakening corals and shell-forming plankton.
      Overfishing: About a third of assessed stocks are fished beyond biologically sustainable levels (FAO).
      Governance gaps: The high seas have had weak conservation rules.
      Pollution: Plastic, oil and nutrient run-off concentrate in gyres and coastal seas.""",
     """Done: O-SMART scheme (2018) for ocean services and research; Deep Ocean Mission (2021); PM Matsya Sampada Yojana (2020) for fisheries.
      Done: Coastal Regulation Zone Notification, 2019; marine protected areas in the Gulf of Kachchh, Gulf of Mannar and the islands.
      Draft Blue Economy policy (2021): National accounting for ocean sectors, marine spatial planning, a national blue economy council.
      UNCLOS and BBNJ: Environmental impact assessment and protected areas on the high seas.
      SDG 14: End overfishing and harmful subsidies; cut marine pollution.""",
     "Explain the factors controlling the origin and direction of ocean currents. How do currents influence regional climate, fishing and navigation? (15 marks)",
     """Intro: currents as rivers in the sea; primary forces start them, secondary forces steer them.
      Causes: insolation and density, planetary winds, Coriolis, gravity; coast shape and bottom relief; monsoon reversal in the north Indian Ocean.
      Pattern: gyres clockwise in the north; warm on western sides of oceans, cold on eastern sides. Mark five on a sketch map.
      Climate: North Atlantic Drift and north-west Europe; cold currents and coastal deserts; fog off Newfoundland.
      Fishing and navigation: mixing zones and upwelling; fuel saved with currents; fog and icebergs as hazards.
      Change: slowing overturning circulation and marine heatwaves under warming (IPCC, 2019).
      Conclusion: currents redistribute heat and nutrients. For 10 marks: drop the 'change' head.""",
     "Winds, density and the Coriolis force organise currents into gyres that warm or dry adjoining coasts, feed the great fisheries and shape sea routes.",
     """Explain: factors behind ocean currents, salinity or temperature distribution; wants controls with a map or section.
      Discuss: influence of currents on climate and fisheries; wants named pairs of currents and regions.
      Account for: reversal of currents in the north Indian Ocean; wants monsoon winds and the landlocked north.
      Examine: ocean as a resource base for India; wants EEZ, nodules, energy, Deep Ocean Mission.
      Critically examine: threats to ocean health; wants warming, acidification, overfishing and governance.""",
     extra={"core": [of]},
     pre=("pre-geo-movements-of-ocean-water", "Movements of ocean water: waves, tides and currents", "the current-by-current lists and tide types",
          "Mains: causes, effects on climate and fisheries, resources and ocean health")))

    # ---- Origin and evolution of the Earth ---------------------------------
    d = D(580, 100, "Timeline of the earth")
    d.line(30, 60, 550, 60, w=2)
    for x, top, bot in ((40, "13.8", "Big Bang"), (150, "4.6", "Sun and planets"), (235, "4.4", "Moon forms"), (320, "4.0", "Oceans"),
                        (400, "3.8", "First life"), (480, "2.4", "Oxygen rises")):
        d.line(x, 52, x, 68).t(x, 44, top, 12, bold=True).t(x, 86, bot, 10, fill=GREY)
    tl = d.fig("timeline", "A time line with six ticks from the Big Bang 13.8 billion years ago to the rise of oxygen 2.4 billion years ago.",
               "Dates in billion years ago, not to scale. Six of them give an answer its spine: universe, solar system, moon, oceans, life, oxygen.")
    notes.append(N("gs1-wg-origin-and-evolution-of-the-earth", "Origin and evolution of the earth: theories, layers, atmosphere and life", "1823db67",
     "The earth formed about 4.6 billion years ago by accretion in a solar nebula, then differentiated into layers and built its atmosphere and oceans by degassing and photosynthesis.",
     [P11 + ", Chapter 2 (The Origin and Evolution of the Earth)", "NCERT Class XI, Physics Part I and Class XII Biology, Chapter 6 (Evolution), for the Big Bang and origin of life",
      "Indian Space Research Organisation: Chandrayaan-3 and Aditya-L1 mission pages", "NASA, Solar System Exploration: Earth and Moon formation overview"],
     """nebular | Who proposed the nebular hypothesis? | Immanuel Kant (1755), revised by Laplace (1796): planets formed from a rotating cloud around a young sun. | core
      bigbang | What is the evidence for an expanding universe? | Hubble (1929): galaxies are moving apart, with speed rising with distance; the cosmic microwave background (1965) supports the Big Bang. | core
      age | How old are the universe and the earth? | The universe about 13.8 billion years; the earth about 4.6 billion years. | core
      moon | How did the moon form? | Giant impact or 'big splat': a Mars-sized body struck the early earth about 4.4 billion years ago and the debris gathered into the moon. | dimensions
      differentiation | What is differentiation? | Heavier material (iron) sank to the centre and lighter material rose while the young earth was molten, giving crust, mantle and core. | dimensions
      atmos | What were the three stages of the atmosphere? | Loss of primordial hydrogen and helium to the solar wind; degassing from the interior; change of composition by photosynthesis. | dimensions
      life | When did life begin, and where? | About 3.8 billion years ago, in the oceans; photosynthesis later oxygenated the sea and then the air. | dimensions""",
     """Early theories: Nebular hypothesis (**Kant, 1755; Laplace, 1796**); planetesimal hypothesis (Chamberlin and Moulton, 1900); tidal theory (Jeans and Jeffreys).
      Revised nebular view: Otto Schmidt and Carl Weizsäcker: a solar nebula of hydrogen, helium and dust; **accretion** of planetesimals into planets.
      Universe: **Big Bang**, about **13.8 billion** years ago; expansion shown by Hubble (1929); Hoyle's steady-state idea is not supported by evidence.
      Planets: Inner (terrestrial) planets are rocky and dense, outer (Jovian) ones gaseous; the solar wind stripped gas near the sun.
      Earth: Formed about **4.6 billion** years ago; hot and molten at first, then layered by density.""",
     """Accretion | Dust to planetesimals to planet | Heat from impacts and radioactivity kept the early earth molten
      Moon | Giant impact about 4.4 billion years ago | Lunar samples resemble the earth's mantle
      Lithosphere | Differentiation by density during the molten phase | Crust, mantle, outer and inner core
      Atmosphere | Solar wind loss, then degassing of water vapour, nitrogen, carbon dioxide, methane, ammonia | Volcanoes still emit the same gases
      Hydrosphere | Cooling let water vapour condense; rain filled the basins | Oceans in place by about 4 billion years ago
      Biosphere | Life about 3.8 billion years ago; photosynthesis from 2.5 to 3 billion years ago | Oxygen saturated the oceans, then flooded the air by about 2 billion years ago""",
     """Kant and Laplace | 1755, 1796 | Nebular hypothesis
      Hubble | 1929 | Expanding universe
      Miller-Urey experiment | 1953 | Organic molecules from a simulated early atmosphere
      Cosmic microwave background | 1965 | Relic radiation of the Big Bang (Penzias and Wilson)
      Apollo lunar samples | 1969 to 1972 | Dating; giant-impact model
      James Webb Space Telescope | 2021 | Early galaxies and planet-forming discs observed in infrared
      Chandrayaan-3 | 2023 | Landing near the lunar south pole on 23 August; in-situ sulphur detection and a seismometer
      Aditya-L1 | 2023 | India's solar observatory at Lagrange point 1; studies the solar wind""",
     """No direct record: The first 500 million years left almost no rocks on earth; the story is read from meteorites and the moon.
      Competing models: Details of planet migration and of how water arrived (degassing or icy bodies) are still debated.
      Origin of life: The step from organic molecules to living cells is unexplained; vents and shallow pools are both proposed.
      Uniqueness: Liquid water, plate tectonics and a magnetic field make the earth habitable; none is guaranteed elsewhere.
      Reversal risk: Humans are now changing atmospheric composition in centuries, against natural change over millions of years.""",
     """Done: Chandrayaan-1 (2008) found water molecules on the moon; Chandrayaan-3 (2023) measured the south polar surface.
      Done: Aditya-L1 (2023) and AstroSat (2015) give India its own solar and space observatories.
      Planned by ISRO: Chandrayaan-4 lunar sample return and a Venus orbiter, both approved in 2024.
      International: Sample-return missions and the Webb telescope test models of accretion.
      Cooperation: Artemis Accords, signed by India in 2023, for shared lunar and planetary exploration.""",
     "Trace the evolution of the earth's atmosphere and hydrosphere, and explain how life altered the composition of the atmosphere. (15 marks)",
     """Intro: earth formed about 4.6 billion years ago, molten, with a thin hydrogen-helium envelope; draw the time line.
      Stage 1: primordial atmosphere stripped by the solar wind.
      Stage 2: degassing during differentiation and volcanism released water vapour, nitrogen, carbon dioxide, methane, ammonia.
      Hydrosphere: cooling, condensation, prolonged rain; oceans by about 4 billion years ago; carbon dioxide dissolved in them.
      Stage 3: life about 3.8 billion years ago; photosynthesis oxygenated oceans, then air, by about 2 billion years ago; ozone followed.
      Conclusion: the present nitrogen-oxygen air is a product of geology and biology; human emissions are the newest stage.
      For 10 marks: three stages in three bullets and one line on oceans.""",
     "The atmosphere evolved from a lost hydrogen envelope through volcanic degassing to an oxygen-rich mix made by photosynthesis, with oceans forming as the planet cooled.",
     """Trace: evolution of the atmosphere, lithosphere or life; wants stages in order with dates.
      Discuss: modern theories of the origin of the earth; wants nebular accretion and the Big Bang, not only early theories.
      Explain: differentiation and the layered structure; wants density sorting during the molten phase.
      Differentiate: terrestrial and Jovian planets; wants cause (distance, solar wind, gravity).
      Comment: how lunar and solar missions add to this knowledge; wants Chandrayaan-3, Aditya-L1.""",
     extra={"core": [tl]},
     pre=("pre-geo-motions-of-the-earth", "Motions of the earth: rotation, revolution, seasons and time", "the earth's place in the solar system and its motions",
          "Mains: theories of origin and the staged evolution of layers, air, water and life")))

    # ---- Plate tectonics ---------------------------------------------------
    d = D(600, 170, "Three plate boundaries")
    # divergent
    d.rect(20, 70, 70, 30, fill=LB, stroke=GREY).rect(110, 70, 70, 30, fill=LB, stroke=GREY)
    d.arr(60, 60, 25, 60, BLUE).arr(140, 60, 175, 60, BLUE).arr(100, 125, 100, 72, ORG, w=2)
    d.t(100, 22, "Divergent", 12, bold=True).t(100, 38, "new crust at ridge", 10, fill=GREY).t(100, 150, "Mid-Atlantic Ridge", 10)
    # convergent
    d.rect(300, 70, 80, 30, fill=LB, stroke=GREY).poly("220,74 300,74 345,130 330,140 290,100 220,100", fill=LO)
    d.arr(235, 60, 280, 60, BLUE).arr(370, 60, 325, 60, BLUE)
    d.poly("330,70 340,50 350,70", fill=ORG, stroke=GREY)
    d.t(300, 22, "Convergent", 12, bold=True).t(300, 38, "subduction; trench, volcano", 10, fill=GREY).t(300, 158, "Andes; Japan; Himalaya", 10)
    # transform
    d.rect(430, 55, 140, 26, fill=LB, stroke=GREY).rect(430, 85, 140, 26, fill=LO, stroke=GREY)
    d.arr(460, 68, 540, 68, BLUE).arr(540, 98, 460, 98, ORG)
    d.t(500, 22, "Transform", 12, bold=True).t(500, 38, "crust neither made nor lost", 10, fill=GREY).t(500, 135, "San Andreas Fault", 10)
    pb = d.fig("boundaries", "Three panels: plates moving apart with rising magma, one plate sinking beneath another with a volcano, and two plates sliding past each other.",
               "Draw all three in one row; write one landform and one example under each.")
    notes.append(N("gs1-wg-plate-tectonics", "Plate tectonics: plates, boundaries, forces and the Indian plate", "9b3782ad",
     "The lithosphere is broken into plates that move on the asthenosphere; almost all earthquakes, volcanoes and fold mountains, including the Himalaya, occur at their boundaries.",
     [P11 + ", Chapter 4 (Distribution of Oceans and Continents)", "United States Geological Survey, This Dynamic Earth: The Story of Plate Tectonics",
      "National Centre for Seismology and Geological Survey of India, Seismotectonic Atlas of India", I11 + ", Chapter 2 (Structure and Physiography)"],
     """who | Who put forward plate tectonics, and when? | McKenzie and Parker in 1967, and Morgan in 1968, building on Hess's sea-floor spreading (1961). | core
      plate | What is a plate? | A rigid slab of lithosphere, 5 to 100 km thick under oceans and about 200 km under continents, carrying both continental and oceanic crust. | core
      seven | Name the seven major plates. | Pacific, North American, South American, Eurasian, African, Indo-Australian and Antarctic. | core
      three | What are the three boundary types? | Divergent (crust created), convergent (crust destroyed or crumpled) and transform (crust conserved). | dimensions
      forces | What drives plates? | Mantle convection, with slab pull at trenches and ridge push at spreading centres. | core
      rates | How fast do plates move? | From under 2.5 cm a year at the Arctic Ridge to over 15 cm a year at the East Pacific Rise. | value-adds
      india | When did India collide with Asia? | About 40 to 50 million years ago, after drifting north from about 50°S; the Himalaya is still rising. | dimensions""",
     """Statement: The lithosphere is divided into **seven major** and several minor plates that move horizontally over the **asthenosphere**.
      Authors: **McKenzie and Parker (1967), Morgan (1968)**; it unites continental drift, convection (Holmes) and sea-floor spreading (Hess).
      Evidence: Mid-ocean ridges with young rock, symmetric magnetic stripes, thin sediment on the ocean floor, deep earthquakes along trenches.
      Forces: Convection in the mantle; **slab pull** is regarded as the strongest, with **ridge push** adding to it.
      Minor plates: Cocos, Nazca, Arabian, Philippine, Caroline, Fiji.""",
     """Divergent | Ridge, rift valley, shallow earthquakes, basaltic volcanism | Mid-Atlantic Ridge; East African Rift; Red Sea
      Ocean-continent convergence | Trench, volcanic arc, fold mountains | Nazca under South America: Peru-Chile Trench and the Andes
      Ocean-ocean convergence | Trench and island arc | Mariana Trench; Japan; Andaman-Nicobar arc with Barren Island
      Continent-continent convergence | No subduction of light crust; high fold mountains | India and Eurasia: Himalaya and Tibetan Plateau
      Transform | Strike-slip faults offsetting ridges | San Andreas Fault; North Anatolian Fault
      Hotspots | Plume under a moving plate makes a volcanic chain | Hawaii; Réunion hotspot and the Deccan Traps""",
     """Holmes, mantle convection | 1930s | Driving mechanism
      Hess, sea-floor spreading | 1961 | Ocean floor is created and consumed
      Vine and Matthews | 1963 | Magnetic stripes prove spreading
      Tuzo Wilson | 1965 | Transform faults; the Wilson cycle of opening and closing oceans
      McKenzie, Parker, Morgan | 1967-68 | Formal theory of plates
      Indian plate boundaries | standing fact | Himalaya (north), Arakan Yoma and Java Trench (east), Kirthar and Makran (west), spreading ridges (south)
      Deccan Traps | about 66 million years ago | Indian plate over the Réunion hotspot
      Sumatra-Andaman rupture | 2004 | About 1,300 km of the plate boundary slipped; magnitude 9.1
      Satellite geodesy | since 1990s | Direct measurement: India converges with Eurasia at about 4 to 5 cm a year""",
     """Driving force: The relative roles of slab pull, ridge push and mantle drag are not settled.
      Intraplate events: Earthquakes at Latur and Bhuj, and hotspot volcanoes, lie away from boundaries and need extra explanation.
      Start date: When plate tectonics began on the early earth is debated.
      Diffuse boundaries: Some zones, such as the Indian Ocean between India and Australia, deform over wide areas, not along one line.
      Hazard concentration: The Himalayan front, the Andaman arc and the Pacific rim put hundreds of millions of people on active boundaries.
      Prediction limit: Plate rates give long-term probability, not the date of the next rupture.""",
     """Done: National Centre for Seismology network and GPS stations measure strain across the Himalaya and the North-East.
      Done: Indian Tsunami Early Warning Centre (2007) watches the Andaman-Sumatra and Makran subduction zones.
      NDMA guidelines: Seismic zoning, building codes and microzonation follow the plate-boundary map.
      Ministry of Earth Sciences: Ocean-bottom seismometers and deep drilling (Koyna) to study boundary and intraplate faults.
      Resource use: Spreading ridges host polymetallic sulphides; India holds exploration contracts in the Indian Ocean.
      Planning: Site dams, tunnels and nuclear plants with active-fault mapping.""",
     "Explain the theory of plate tectonics. How does it account for the formation of the Himalaya and the distribution of earthquakes and volcanoes? (15 marks)",
     """Intro: McKenzie, Parker and Morgan (1967-68); rigid plates on a plastic asthenosphere; draw the three boundaries.
      Mechanism: convection, slab pull, ridge push; creation at ridges balanced by destruction at trenches.
      Himalaya: Tethys sediments squeezed as India moved north; collision 40 to 50 million years ago; still converging at about 5 cm a year.
      Earthquakes: shallow at ridges and transforms; shallow to deep along subduction zones; circum-Pacific and Alpine-Himalayan belts.
      Volcanoes: Pacific Ring of Fire at subduction zones; basaltic at ridges; hotspots as the exception.
      Conclusion: one theory explains mountains, hazards and ocean basins; intraplate events mark its limits.
      For 10 marks: mechanism in two lines, then Himalaya and the two belts.""",
     "Plate motion concentrates crust-building and crust-destroying activity at boundaries, which is why the Himalaya, the Ring of Fire and the great earthquake belts lie where they do.",
     """Explain: plate tectonics and the types of boundary; wants the sketch, a landform and an example for each.
      Account for: origin of the Himalaya or of island arcs; wants the specific convergence type.
      Discuss: distribution of earthquakes and volcanoes; wants belts tied to boundary types, with exceptions.
      Compare: plate tectonics with continental drift; wants unit, force and evidence.
      Examine: why the Indian plate interior is not free of earthquakes; wants intraplate stress and old rifts.""",
     extra={"dimensions": [pb]},
     pre=("pre-geo-plate-tectonics", "Plate tectonics: drift, sea-floor spreading and plate boundaries", "the plate list, rates and boundary facts",
          "Mains: the theory as explanation of the Himalaya and hazard belts; limits of the theory")))

    # ---- Resource geopolitics ----------------------------------------------
    visual("gs1-wg-resource-geopolitics", "dimensions", "map", "World map marking the oil and gas regions of the Persian Gulf, Russia and North America, the lithium triangle, the Central African copper-cobalt belt, and the chokepoints of Hormuz, Bab-el-Mandeb, Suez, Malacca and Panama",
           "National Atlas and Thematic Mapping Organisation; Ministry of External Affairs (world political map)", "Resources are concentrated in few regions and reach markets through a handful of narrow straits.")
    notes.append(N("gs1-wg-resource-geopolitics", "Resource geopolitics: uneven distribution of oil, minerals and water", "7fce5b51",
     "Key resources are concentrated in a few regions and move through a few chokepoints; that geography gives producers leverage and pushes importers such as India to diversify and stockpile.",
     [H12 + ", Chapters on Primary Activities and International Trade", E12 + ", Chapter 7 (Mineral and Energy Resources)",
      "Ministry of Mines, Critical Minerals for India: Report of the Committee on Identification of Critical Minerals (June 2023)",
      "International Energy Agency, Global Critical Minerals Outlook 2024; United Nations Convention on the Law of the Sea (1982)"],
     """opec | When was OPEC formed, and what is OPEC+? | OPEC in 1960 at Baghdad; OPEC+ (2016) adds Russia and other non-member producers for joint output decisions. | value-adds
      hormuz | Why does the Strait of Hormuz matter? | About one-fifth of the world's oil consumption passes through it, from the Persian Gulf to the Arabian Sea. | dimensions
      triangle | What is the lithium triangle? | The salt-flat region shared by Chile, Argentina and Bolivia, holding a large share of the world's lithium resources. | dimensions
      cobalt | Which country dominates cobalt mining? | The Democratic Republic of the Congo, with about 70 per cent of mine output. | dimensions
      china | Where is China's leverage in critical minerals? | In processing: it refines the majority of the world's rare earths, lithium, cobalt and graphite, whatever the country of mining. | dimensions
      list | How many critical minerals has India identified? | Thirty, in the Ministry of Mines list of June 2023. | way-forward
      curse | What is the resource curse? | The tendency of resource-rich countries to show slower growth, weaker institutions and more conflict than resource-poor ones. | issues""",
     """Idea: Resource geopolitics is the use of control over the location, supply and transit of natural resources to gain political or economic leverage.
      Basis in geography: Geology places resources unevenly; demand centres lie elsewhere; trade must cross narrow sea lanes.
      Legal anchors: Permanent sovereignty over natural resources (UN General Assembly resolution 1803 of **1962**); **UNCLOS, 1982** for the seabed.
      Shift under way: From fossil fuels (oil, gas) to the minerals of the energy transition (lithium, cobalt, nickel, copper, rare earths).
      India's position: A large importer of crude oil, gas, coking coal and most critical minerals; an exporter of iron ore and refined products.""",
     """Oil and gas | Reserves concentrated around the Persian Gulf, Russia and the Americas | OPEC members hold the bulk of proved crude reserves; oil shocks of 1973 and 1979
      Critical minerals | Mining is concentrated, processing more so | Congo for cobalt, Indonesia for nickel, Australia and Chile for lithium, China for refining
      Chokepoints | Narrow straits carry most seaborne energy | Hormuz, Malacca, Bab-el-Mandeb, Suez; Red Sea diversions from late 2023
      Water | Shared rivers give upstream States leverage | Nile and the Grand Ethiopian Renaissance Dam; Mekong; Indus; Brahmaputra
      Polar and seabed | Melting ice and deep-sea mining open new claims | Arctic Council (1996); International Seabed Authority contracts
      Food and fertiliser | Few exporters of wheat, potash and phosphate | Black Sea grain disruption in 2022; Morocco's phosphate
      South Asia | Complementary endowments, limited trade | Nepal and Bhutan hydropower; Bangladesh gas; Afghanistan's untapped minerals""",
     """UN resolution 1803 | 1962 | Sovereignty of States over their natural resources
      OPEC | 1960 | Producer cartel; oil embargo of 1973
      UNCLOS | 1982 | EEZ rights; seabed as common heritage
      Indian Strategic Petroleum Reserves | 2005 onward | 5.33 million tonnes at Visakhapatnam, Mangaluru and Padur
      KABIL (Khanij Bidesh India Ltd) | 2019 | Joint venture of three public-sector firms to acquire mineral assets abroad
      India's Arctic Policy | 2022 | Six pillars, including science, resources and connectivity
      Minerals Security Partnership | 2023 | India joined the group of consumer countries securing supply chains
      National Critical Mineral Mission | 2025 | Exploration, overseas acquisition, recycling and stockpiling""",
     """Import dependence: India imports most of its crude oil and nearly all its lithium, cobalt and nickel.
      Concentration risk: A single country's export control or a blocked strait can interrupt supply; chokepoints cannot be bypassed cheaply.
      Resource curse: Rent-seeking, conflict and 'Dutch disease' in producer States; Niger Delta and eastern Congo.
      Resource nationalism: Export bans and nationalisation (Indonesia's nickel ore ban, 2020) raise prices for importers.
      Environmental and social cost: Mining in water-scarce salt flats and conflict zones; child labour in artisanal cobalt.""",
     """Done: Diversified crude sourcing across West Asia, Russia, Africa and the Americas; strategic reserves; International Solar Alliance (2015).
      Done: MMDR Amendment Act, 2023 (auction of critical-mineral blocks); KABIL's lithium exploration agreement in Argentina (2024).
      Committee on critical minerals (2023): A centre of excellence, periodic review of the list, and recycling.
      National Critical Mineral Mission (2025): Domestic exploration by GSI, overseas assets, processing parks and a stockpile.
      Partnerships: Minerals Security Partnership, Quad and bilateral arrangements with Australia for supply-chain resilience.
      Demand side: Ethanol blending, electric mobility, renewables and urban mining reduce exposure to imports.""",
     "\"The geography of energy transition is replacing one set of resource dependencies with another.\" Discuss with reference to the world distribution of critical minerals. (15 marks)",
     """Intro: fossil-fuel geopolitics centred on the Persian Gulf and chokepoints; transition shifts demand to minerals.
      Distribution: lithium (Australia, lithium triangle), cobalt (Congo), nickel (Indonesia), rare earths (China); processing concentrated in China.
      New dependencies: concentration higher than oil; export controls; long mine lead times.
      What differs: minerals are stock, not flow; recycling and substitution can loosen the hold.
      India: thirty critical minerals (2023); KABIL, auctions, National Critical Mineral Mission, partnerships.
      Conclusion: security lies in diversification, processing capacity and circularity, not in self-sufficiency alone.
      For 10 marks: distribution in a table, two risks, two responses.""",
     "Critical minerals are more concentrated than oil, especially in processing, so the energy transition demands diversified sourcing, domestic exploration and recycling.",
     """Discuss: uneven distribution of a key resource and its consequences; wants regions, trade routes, leverage.
      Examine: resource-rich regions that remain poor or conflict-prone; wants the resource-curse argument and counter-examples such as Botswana and Norway.
      Analyse: India's vulnerabilities in energy and mineral supply; wants numbers, chokepoints, policy response.
      Comment: Arctic or seabed resources as a new frontier; wants law (UNCLOS), environment and India's stake.
      Evaluate: water as a geopolitical resource in South Asia; wants treaties and each side's stated position.""",
     extra={"issues": [FIG(F("crude-dep", "India's import dependence for crude oil (on consumption basis)", "About 88 per cent in 2024-25", "2025-03-31", "Petroleum Planning and Analysis Cell, Ministry of Petroleum and Natural Gas"))]},
     pre=("pre-geo-world-agricultural-and-mineral-producers", "World agricultural and mineral producers: leading countries and regions", "the producer rankings",
          "Mains: concentration, chokepoints, leverage and India's response"),
     contested="Foreign-policy framing: producer leverage, China's role in processing, shared-river disputes; positions are stated without verdict."))

    # ---- Temperate cyclones, ENSO, IOD --------------------------------------
    d = D(600, 190, "Walker circulation: normal and El Nino")
    for x0, ttl in ((15, "Normal year"), (315, "El Niño year")):
        d.rect(x0, 110, 270, 50, fill=LB, stroke=GREY).t(x0 + 135, 22, ttl, 12, bold=True)
        d.t(x0 + 5, 178, "Indonesia", 10, anchor="start").t(x0 + 265, 178, "Peru", 10, anchor="end")
    d.rect(15, 110, 90, 18, fill=ORG, op=0.55).arr(60, 105, 60, 50, ORG, w=2).arr(70, 45, 240, 45, GREY).arr(250, 50, 250, 105, BLUE, w=2)
    d.arr(240, 100, 80, 100, BLUE, w=2).t(160, 92, "strong trade winds", 10)
    d.arr(262, 155, 262, 118, BLUE).t(200, 148, "cold upwelling", 10)
    d.t(60, 142, "warm pool", 10)
    d.rect(415, 110, 170, 18, fill=ORG, op=0.55).arr(480, 105, 480, 50, ORG, w=2).arr(470, 45, 350, 45, GREY).arr(340, 50, 340, 105, BLUE, w=2)
    d.arr(560, 100, 520, 100, BLUE, dash=True).t(520, 92, "weak trades", 10)
    d.t(500, 142, "warm water spreads east", 10).t(480, 38, "rain shifts east", 10)
    en = d.fig("walker", "Two panels of the equatorial Pacific: in a normal year air rises over Indonesia and cold water upwells off Peru; in an El Nino year warm water and rain shift east.",
               "Draw the two cells side by side: El Niño weakens the trades, moves the rising limb east and leaves sinking air over Indonesia and India.")
    d = D(560, 170, "Fronts in a temperate cyclone")
    d.line(20, 140, 540, 140, w=2)
    d.path("M150,140 Q170,70 215,28", stroke=BLUE, w=2.5).path("M330,140 Q420,95 530,58", stroke=ORG, w=2.5)
    d.t(85, 95, "Cold air", 12, fill=BLUE).t(260, 110, "Warm sector", 12, fill=ORG).t(480, 120, "Cool air", 12, fill=BLUE)
    d.t(150, 158, "Cold front: steep", 11).t(150, 22, "cumulonimbus, short heavy rain", 10, fill=GREY)
    d.t(430, 158, "Warm front: gentle", 11).t(450, 45, "nimbostratus, long drizzle", 10, fill=GREY)
    d.arr(230, 80, 300, 80, GREY).t(265, 72, "moves east", 10, fill=GREY)
    fr = d.fig("fronts", "Cross-section of a temperate cyclone with a steep cold front on the left, a warm sector in the middle and a gently sloping warm front on the right.",
               "The cold front is steeper and faster; when it overtakes the warm front the cyclone occludes and dies.")
    notes.append(N("gs1-wg-temperate-cyclones-enso-and-iod", "Temperate cyclones, ENSO and the Indian Ocean Dipole", "86c6ec10",
     "Temperate cyclones are frontal storms of the westerlies; ENSO and the Indian Ocean Dipole are ocean-atmosphere seesaws whose phase strongly conditions, but does not decide, India's monsoon.",
     [P11 + ", Chapter 9 (Atmospheric Circulation and Weather Systems)", I11 + ", Chapter 4 (Climate)", "India Meteorological Department, ENSO and IOD bulletins and Monsoon FAQ",
      "World Meteorological Organization, El Niño/La Niña Update; NOAA Climate Prediction Center, Oceanic Niño Index definition"],
     """front | Which theory explains temperate cyclones? | The polar front theory of Bjerknes and the Bergen school (about 1918): waves develop where polar and tropical air masses meet. | core
      path | Where and in which direction do temperate cyclones move? | Between about 35° and 65° latitude, from west to east in the westerlies, over land and sea. | core
      elnino | What defines El Niño? | Abnormal warming of the central and eastern equatorial Pacific with weakened trade winds; NOAA uses a Niño 3.4 anomaly of +0.5°C sustained over five overlapping seasons. | core
      soi | What is the Southern Oscillation Index? | The pressure difference between Tahiti and Darwin; a sustained negative value goes with El Niño. | dimensions
      iod | What is a positive Indian Ocean Dipole? | Western equatorial Indian Ocean warmer than the east off Sumatra; it tends to favour Indian monsoon rainfall. | dimensions
      y1997 | Which year shows El Niño does not always bring drought to India? | 1997: a very strong El Niño, yet near-normal monsoon rain, helped by a positive IOD. | value-adds""",
     """Temperate cyclone: Low-pressure system of the mid-latitudes formed along the **polar front**; has warm and cold fronts and a warm sector; life cycle ends in **occlusion**.
      ENSO: El Niño-Southern Oscillation, a 2 to 7 year swing of sea temperature and pressure across the equatorial Pacific; warm phase **El Niño**, cold phase **La Niña**.
      IOD: Seesaw of sea temperature between the western and eastern Indian Ocean, described by Saji and others in **1999**.""",
     """Temperate cyclone | Frontal origin; large (over 1,000 km); moves west to east; weather changes in sequence | Winter storms of north-west Europe; western disturbances in India
      El Niño | Weak trades; warm water and rain shift east; upwelling off Peru stops | Droughts in India in 2002, 2009 and 2015; fishery collapse off Peru
      La Niña | Strong trades; warm pool pushed west | Often good Indian monsoon; floods in eastern Australia
      Positive IOD | Warm west, cool east Indian Ocean | 2019: strong positive IOD, excess late-season rain in India
      Other modulators | Madden-Julian Oscillation, Eurasian snow cover, El Niño Modoki | Explain years when ENSO alone fails""",
     """Bjerknes, polar front theory | 1918 | Life cycle of a temperate cyclone
      Gilbert Walker, Southern Oscillation | 1920s | Statistical link between Pacific pressure and Indian rainfall
      Jacob Bjerknes, ENSO coupling | 1969 | Ocean and atmosphere reinforce each other
      Tropical cyclone contrast | standing | Thermal origin, no fronts, moves east to west
      Strong El Niño events | 1982-83, 1997-98, 2015-16 | Global drought, flood and coral-bleaching years
      Saji and others, IOD | 1999 | Indian Ocean has its own dipole mode
      National Monsoon Mission | 2012 | Coupled ocean-atmosphere model for seasonal forecasts
      El Niño of 2023-24 | 2023 | Monsoon at 94 per cent of the long period average, with a positive IOD""",
     """Not one-to-one: Fewer than half of El Niño years since 1950 gave an all-India drought; the link varies by decade.
      Forecast barrier: ENSO forecasts made before the northern spring have low skill, the 'spring predictability barrier'.
      Farm exposure: About half of the net sown area is rain-fed; a 10 per cent rainfall deficit cuts kharif output and rural demand.
      Communication: Seasonal probabilities are read as certainties by markets and farmers.
      Warming oceans: The Indian Ocean is warming fast; models project more frequent extreme El Niño and positive IOD events.""",
     """Done: IMD issues monthly ENSO and IOD bulletins and two-stage monsoon forecasts with probabilities.
      Done: Ocean observing system of moored buoys and Argo floats in the Indian Ocean (INCOIS, NIOT).
      National Monsoon Mission: Higher-resolution coupled models; extended-range outlooks for agriculture.
      Risk cover: PM Fasal Bima Yojana (2016) and buffer stocks absorb a deficit year.
      Contingency planning: District agriculture contingency plans (ICAR-CRIDA) triggered by forecast and by delay in onset.""",
     "What are El Niño and the Indian Ocean Dipole? Examine their influence on the Indian monsoon. (15 marks)",
     """Intro: both are coupled ocean-atmosphere oscillations; define each in a line.
      El Niño mechanism: weak trades, warm water east, Walker cell shifts; draw normal and El Niño panels.
      Effect on India: subsidence over the region, weaker monsoon; 2002, 2009, 2015 droughts; La Niña usually opposite.
      IOD: positive phase strengthens monsoon flow; 1997 and 2019 show it offsetting or adding.
      Caveats: link is statistical; Modoki events, Madden-Julian Oscillation and snow cover matter; spring barrier.
      Conclusion: forecasts must use both oceans and be paired with farm contingency plans.
      For 10 marks: one head each on El Niño and IOD, one line of caveat.""",
     "El Niño tends to weaken and a positive IOD to strengthen the monsoon; neither is decisive alone, so forecasting must read the Pacific and Indian Oceans together.",
     """Explain: El Niño, La Niña or IOD and the monsoon; wants mechanism, years, caveats.
      Differentiate: temperate and tropical cyclones; wants origin, fronts, size, direction, season.
      Describe: life cycle and weather of a temperate cyclone; wants fronts, sequence of weather, occlusion.
      Discuss: global effects of ENSO; wants Peru, Australia, East Africa, India.
      Examine: why monsoon prediction remains difficult; wants multiple drivers and the spring barrier.""",
     extra={"core": [fr], "dimensions": [en]},
     pre=("pre-geo-atmospheric-circulation-and-weather-systems", "Weather systems: air masses, fronts, cyclones, jet streams and ENSO", "definitions, indices and front types",
          "Mains: mechanism and the conditional link of ENSO and IOD with the monsoon")))

    # ---- The earth's motions, time and the date line -------------------------
    d = D(560, 210, "Revolution and seasons")
    d.ell(280, 105, 200, 70, stroke=GREY, dash=True).circ(280, 105, 16, fill=ORG)
    for x, y in ((80, 105), (480, 105), (280, 35), (280, 175)):
        d.circ(x, y, 9, fill=LB, stroke=BLUE).line(x - 5, y + 13, x + 5, y - 13, color="#222")
    d.t(280, 109, "Sun", 10)
    d.t(80, 135, "21 June", 11).t(80, 149, "summer solstice", 10, fill=GREY)
    d.t(480, 135, "22 December", 11).t(480, 149, "winter solstice", 10, fill=GREY)
    d.t(280, 16, "23 September equinox", 11).t(280, 200, "21 March equinox", 11)
    d.t(400, 70, "perihelion, 3 January", 10, fill=GREY).t(160, 70, "aphelion, 4 July", 10, fill=GREY)
    d.t(30, 20, "Axis tilted 23.5°", 11, anchor="start", bold=True)
    se = d.fig("seasons", "The earth at four positions on its orbit around the sun with a tilted axis, marking the two solstices and two equinoxes.",
               "Seasons come from the constant tilt of the axis, not from distance: the earth is nearest the sun in January.")
    notes.append(N("gs1-wg-earths-motions-time-and-the-date-line", "The earth's motions, time and the International Date Line", "b0c64809",
     "Rotation gives day, night and time; revolution on a tilted axis gives seasons; India's single meridian of 82°30'E is a policy choice that is periodically questioned for the North-East.",
     ["NCERT Class VI, The Earth: Our Habitat, Chapters 2 and 3 (Latitudes and Longitudes; Motions of the Earth)", P11 + ", Chapter 8 (Solar Radiation, Heat Balance and Temperature)",
      "CSIR-National Physical Laboratory, study on two time zones for India (Current Science, 2018)", "International Meridian Conference, Washington (1884), Final Act"],
     """rotation | How long is one rotation, and in which direction? | 23 hours 56 minutes 4 seconds (sidereal day), from west to east. | core
      tilt | What is the tilt of the earth's axis? | 23.5° from the perpendicular to the orbital plane, that is 66.5° to the plane. | core
      dates | Give the dates of the solstices and equinoxes. | 21 June and 22 December (solstices); 21 March and 23 September (equinoxes). | dimensions
      hour | How much longitude equals one hour? | 15°; one degree equals four minutes. Places to the east are ahead. | dimensions
      ist | What is India's standard meridian? | 82°30'E, passing near Mirzapur; Indian Standard Time is UTC + 5:30. | dimensions
      idl | What happens on crossing the International Date Line? | Travelling west (America to Asia) a day is added; travelling east a day is repeated. The line follows about 180° with deviations. | dimensions
      npl | What did CSIR-NPL propose in 2018? | Two zones: IST-I (UTC + 5:30) and IST-II (UTC + 6:30) for the North-East and the islands, divided at about 89°52'E. | way-forward""",
     """Rotation: West to east on an axis tilted **23.5°**; causes day and night, the Coriolis force, tides twice a day and the flattening at the poles.
      Revolution: **365 days 5 hours 48 minutes 46 seconds** on an elliptical orbit; with the tilt, causes seasons and changing day length.
      Time: Local time from the sun's meridian passage; standard time from a chosen meridian; Prime Meridian fixed at Greenwich in **1884**.
      Date line: At about **180°**, bent around Bering Strait, Fiji, Tonga and Kiribati to keep island groups on one date.""",
     """Day and night | Circle of illumination divides the globe; tilt makes day length vary | Six months of day at the poles; equal day and night at the equinoxes
      Seasons | Vertical sun moves between the tropics | 21 June overhead at the Tropic of Cancer; summer in the north
      Longitude and time | 15° per hour; east is ahead | India spans about 30° of longitude, a sunrise gap of about two hours
      Standard time | One meridian for the country | IST adopted in 1906; 82°30'E; one zone since Independence
      Date line | Date changes by one day | Kiribati moved the line east in 1995; Samoa shifted west of it in 2011""",
     """International Meridian Conference | 1884 | Greenwich as Prime Meridian; 24 time zones
      Indian Standard Time | 1906 | Replaced Madras time; Calcutta and Bombay times lingered for decades
      Tea garden time ('Chai Bagaan time') | colonial practice | Assam estates run an hour ahead of IST
      High-level committee, Department of Science and Technology | 2002 | Recommended against two time zones
      Planning Commission energy report | 2006 | Suggested multiple zones could save energy
      Gauhati High Court | 2017 | Dismissed a petition seeking a separate time zone for the North-East
      CSIR-NPL study | 2018 | Technical feasibility of IST-I and IST-II
      Milankovitch cycles | 1920s | Orbital changes pace the ice ages""",
     """Daylight loss: In the North-East the sun rises as early as 4 a.m. in summer and sets by 4 to 5 p.m. in winter; offices open late in solar terms.
      Energy and productivity: Proponents of a second zone, including the NPL study, estimate savings in evening lighting demand.
      Safety and coordination: The official objection: risk of railway accidents at the zone boundary and confusion in banking and aviation schedules.
      Western edge: Gujarat sees late sunrises; one meridian suits the centre best.
      Integration concern: A separate clock for one region is viewed by some as symbolically divisive; others call that argument irrelevant to welfare.""",
     """Done: One standard time retained; States may set earlier office and school hours under existing laws, as Assam has considered.
      CSIR-NPL (2018): Two zones split near the West Bengal-Assam border, where few trains cross, to limit rail risk.
      Alternative view: Advance IST by half an hour for the whole country, as some researchers have proposed.
      Government position (Parliament replies): No second time zone, citing strategic and operational reasons.
      Middle path: Seasonal shift of working hours in the North-East without changing the clock.""",
     "Should India have more than one time zone? Examine the geographical basis of the demand and the arguments on both sides. (15 marks)",
     """Intro: 15° per hour; India spans about 30° (68°E to 97°E); one meridian at 82°30'E since 1906.
      Basis of demand: two-hour sunrise gap; early sunset in the North-East; tea garden time as precedent.
      For: daylight use, energy saving, health and productivity (NPL 2018; Planning Commission 2006).
      Against: railway safety, scheduling across a boundary, administrative unity (2002 committee; government replies).
      Options: two zones at 89°52'E; half-hour advance nationally; shifted working hours.
      Conclusion: a technical question of costs and benefits; any change needs rail signalling and legal-time readiness first.
      For 10 marks: basis in two lines, a for-and-against table, one option.""",
     "India's longitudinal spread gives a real daylight mismatch in the North-East; a second zone would save daylight but adds coordination risk, so the choice turns on evidence and readiness.",
     """Examine: demand for two time zones; wants both sides with sources, no verdict without reasons.
      Explain: how rotation and revolution cause day, night and seasons; wants the tilt, with a diagram.
      Calculate-and-explain: time difference between two longitudes; wants 4 minutes per degree and east-ahead rule.
      Discuss: significance of the International Date Line and why it is not straight; wants island examples.
      Comment: effects of the earth's tilt on climate zones; wants tropics, polar circles, day length.""",
     extra={"core": [se]},
     pre=("pre-geo-motions-of-the-earth", "Motions of the earth: rotation, revolution, seasons and time", "the dates, speeds and time calculations",
          "Mains: consequences of the motions and the two-time-zone debate"),
     contested="Second time zone for the North-East: both sides stated with their sources."))
    return notes
