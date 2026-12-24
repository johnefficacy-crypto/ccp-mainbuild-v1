"""QRE-TRA-A part 3: Information and Communication Technology (20); People, Development and Environment (30); Higher Education System (20)."""
ST = "Which of the statements given above is/are correct?"


def add_all(k):
    # ───────── Information and Communication Technology (6/8/6) ─────────
    k.mt("tra-ict-general")
    k.e("What does the abbreviation URL stand for?", "Uniform Resource Locator", ["Universal Record Link :: has the wrong words for all three letters", "Unified Retrieval Language :: a URL is an address, not a language", "User Resource Login :: a URL does not identify a user"],
        "A URL is the address of a resource on the web. It names the protocol, the host and usually the path of the resource.")
    k.e("What does the abbreviation LAN stand for?", "Local Area Network", ["Large Access Network :: a LAN covers a small area", "Logical Address Number :: describes an address, not a network", "Linked Application Node :: describes a single device or program"],
        "A LAN connects computers within a small area such as an office or a campus. A WAN covers a much wider area.")
    k.m("How many bytes are there in one kilobyte when memory is measured in powers of two?", "1,024", ["1,000 :: is the decimal value", "1,012 :: is not a power of two", "8,192 :: is the number of bits"],
        "In binary measurement a kilobyte is 2¹⁰ = 1,024 bytes. Each byte has 8 bits, which makes 8,192 bits.", c="{:,}".format(2**10))
    k.m("Which of these is an example of open-source software?", "LibreOffice", ["Microsoft Excel :: is proprietary software", "Adobe Photoshop :: is proprietary software", "macOS :: is sold as a proprietary operating system"],
        "Open-source software makes its source code available to use, study and change under its licence. LibreOffice is an office suite of this kind.")
    k.h("Consider the following statements:\n1. RAM loses its contents when the power is switched off.\n2. ROM is normally used to store the user's working files.\n3. Cache memory is faster than main memory.\n" + ST, "1 and 3 only", ["1 only :: misses that cache is faster than main memory", "2 and 3 only :: ROM holds permanent start-up instructions", "1, 2 and 3 :: wrongly accepts statement 2"],
        "RAM is volatile, and cache is a small, very fast memory close to the processor. ROM keeps permanent instructions, and working files are saved on secondary storage.")

    k.mt("tra-basics-of-internet")
    k.e("A private network that uses internet technology but is open only to the members of an organisation is called:", "An intranet", ["An extranet :: also gives limited access to selected outsiders", "The internet :: is open to the public worldwide", "A search engine :: is a service for finding web pages"],
        "An intranet uses the same protocols as the internet within an organisation. Outsiders cannot normally reach it.")
    k.m("In an e-mail, what does the 'Bcc' field do?", "Hides the recipients listed in it from the others", ["Sends the message at a time fixed by the sender :: is done by scheduled sending", "Marks the message as urgent for the recipients :: is done by a priority flag", "Asks the recipients for a delivery report :: is done by a receipt request"],
        "Bcc stands for blind carbon copy. People listed there receive the message, but the other recipients cannot see their addresses.")
    k.m("Which protocol is used to send e-mail from a client to a mail server and between servers?", "SMTP", ["POP3 :: is used to download mail from a server", "IMAP :: is used to read mail kept on a server", "HTTP :: is used to transfer web pages"],
        "SMTP stands for Simple Mail Transfer Protocol. POP3 and IMAP are used for receiving mail.")
    k.h("How many bits long are the addresses used in IPv4 and in IPv6?", "32 and 128", ["32 and 64 :: gives half the length of an IPv6 address", "64 and 128 :: gives twice the length of an IPv4 address", "128 and 32 :: reverses the two"],
        "An IPv4 address has 32 bits, written as four decimal numbers. An IPv6 address has 128 bits, written in hexadecimal groups, which gives a far larger number of addresses.",
        c="{} and {}".format(__import__("ipaddress").IPv4Address(0).max_prefixlen, __import__("ipaddress").IPv6Address(0).max_prefixlen))
    k.h("Which statement about video conferencing is correct?", "It needs both an audio and a video link between the sites", ["It works only when all participants are in one building :: it links people at a distance", "It is an asynchronous form of communication :: it takes place in real time", "It can link no more than two sites at a time :: multipoint conferences link many sites"],
        "Video conferencing lets people at different places see and hear one another at the same time. A multipoint conference can connect several sites.",
        doubt=(1, "Key is a general description; the distractors are clearly wrong rather than subtle"))

    k.mt("tra-digital-initiatives")
    k.e("What is SWAYAM?", "A national platform for online courses", ["A repository of doctoral theses :: describes Shodhganga", "A digital store of academic awards :: describes the National Academic Depository", "A group of educational television channels :: describes SWAYAM Prabha"],
        "SWAYAM hosts free online courses from the school level to the postgraduate level. Learners can earn credits after a proctored examination.", basis="Ministry of Education (SWAYAM)")
    k.m("SWAYAM Prabha delivers educational programmes mainly through:", "Television channels", ["Community radio stations :: SWAYAM Prabha is a television service", "Printed study material :: is typical of correspondence courses", "Mobile text messages :: are not used to deliver its programmes"],
        "SWAYAM Prabha is a group of DTH channels that telecast educational content by satellite. It helps learners who have little or no internet access.", basis="Ministry of Education (SWAYAM Prabha)")
    k.m("Which institution developed the National Digital Library of India?", "IIT Kharagpur", ["IIT Bombay :: is known for Spoken Tutorial and e-Yantra", "INFLIBNET Centre :: maintains Shodhganga", "IGNOU :: is the national open university"],
        "The National Digital Library of India gives a single search window to learning resources from many sources. IIT Kharagpur developed it under a project of the education ministry.", basis="National Digital Library of India, IIT Kharagpur")
    k.h("Match the initiative with its purpose:\n(a) e-PG Pathshala — (i) Remote experiments\n(b) Virtual Labs — (ii) Postgraduate e-content\n(c) National Academic Depository — (iii) Digital store of academic awards", "(a)–(ii), (b)–(i), (c)–(iii)",
        ["(a)–(i), (b)–(ii), (c)–(iii) :: interchanges e-PG Pathshala and Virtual Labs", "(a)–(iii), (b)–(i), (c)–(ii) :: interchanges e-PG Pathshala and the depository", "(a)–(ii), (b)–(iii), (c)–(i) :: interchanges Virtual Labs and the depository"],
        "e-PG Pathshala offers e-content for postgraduate subjects, and Virtual Labs offers experiments on the web. The National Academic Depository keeps degrees and mark sheets in digital form.", basis="Ministry of Education / UGC digital initiatives")
    k.h("What does the Academic Bank of Credits allow a student to do?", "Store and transfer credits earned at recognised institutions", ["Borrow money at a low rate to pay for higher education :: describes an education loan", "Keep digital copies of school certificates for employers :: describes a document store", "Buy extra credits to complete a degree more quickly :: credits are earned, not bought"],
        "The Academic Bank of Credits is a digital store of credits. Credits from different institutions can be accumulated and redeemed towards an award.", basis="NEP 2020, para 11.9")

    k.mt("tra-ict-and-governance")
    k.e("In e-governance, services such as online payment of property tax are an example of which model?", "G2C", ["G2B :: links government with business", "G2G :: links government departments with one another", "G2E :: links government with its employees"],
        "G2C stands for government to citizen. The citizen deals directly with a government body through an online service.")
    k.m("What is the main purpose of DigiLocker?", "To issue and store documents in digital form", ["To transfer money between bank accounts :: is done by payment systems", "To file complaints against public officials :: is done through grievance portals", "To register voters for elections :: is done by the Election Commission"],
        "DigiLocker lets citizens keep and share digital documents that are issued directly by the authorities. It reduces the use of physical papers.", basis="Digital India programme (DigiLocker)")
    k.m("Which law gives legal recognition to electronic records and electronic signatures in India?", "Information Technology Act, 2000", ["Right to Information Act, 2005 :: gives access to information held by public authorities", "Copyright Act, 1957 :: protects creative works", "Indian Telegraph Act, 1885 :: dealt with telegraphs and similar communication"],
        "The Information Technology Act, 2000 gives legal recognition to electronic records and signatures. It also deals with several cyber offences.", basis="Information Technology Act, 2000, ss. 4–5")
    k.e("What is meant by the 'digital divide'?", "Unequal access to digital technology", ["The split of a hard disk into partitions :: is a technical operation", "The difference between analogue and digital signals :: is a matter of electronics", "The division of work among software engineers :: is a matter of project management"],
        "The digital divide is the gap between those who can use ICT and those who cannot. Income, location, gender, age and skills all affect it.")
    k.ar("h", "Moving a public service entirely online may exclude some citizens.", "Not all citizens have the devices, connectivity or skills to use online services.", (1, 1, 1),
         "People without devices, a connection or digital skills cannot reach a service that exists only online. R gives the reason for A, so it explains A.")

    # ───────── People, Development and Environment (9/12/9) ─────────
    k.mt("tra-development-and-environment")
    k.e("How many Sustainable Development Goals are there in the 2030 Agenda?", "17", ["8 :: is the number of Millennium Development Goals", "15 :: is not the number adopted", "169 :: is the number of targets"],
        "The 2030 Agenda, adopted by the United Nations in 2015, has 17 goals and 169 targets. It followed the eight Millennium Development Goals.", basis="UN General Assembly resolution 70/1 (2015)")
    k.m("Which Sustainable Development Goal deals with quality education?", "Goal 4", ["Goal 3 :: deals with good health and well-being", "Goal 5 :: deals with gender equality", "Goal 6 :: deals with clean water and sanitation"],
        "Goal 4 aims at inclusive and equitable quality education and lifelong learning opportunities for all.", basis="UN General Assembly resolution 70/1 (2015), Goal 4")
    k.m("The definition of sustainable development as meeting present needs 'without compromising the ability of future generations to meet their own needs' comes from:", "The Brundtland Report", ["The Limits to Growth report :: was a 1972 study for the Club of Rome", "The Kyoto Protocol :: sets limits on greenhouse gas emissions", "The Stockholm Declaration :: came from the 1972 UN conference"],
        "The World Commission on Environment and Development, chaired by Gro Harlem Brundtland, gave this definition in 'Our Common Future' (1987).", basis="Our Common Future (Brundtland Report), 1987")
    k.h("Which statement correctly compares the MDGs with the SDGs?", "The SDGs apply to all countries, not mainly to developing ones", ["The MDGs had more goals than the SDGs, though fewer targets :: there were 8 MDGs and there are 17 SDGs", "The SDGs came to an end in 2015, when the MDGs began :: reverses the order of the two", "The MDGs had a separate goal on climate action, unlike the SDGs :: climate action is SDG 13"],
        "The MDGs (2000 to 2015) were aimed mainly at poverty in developing countries. The SDGs (2015 to 2030) are universal and cover social, economic and environmental aims.", basis="UN Millennium Declaration (2000); UNGA resolution 70/1 (2015)")

    k.mt("tra-human-and-environment")
    k.e("Environmental changes caused by human activities are described as:", "Anthropogenic", ["Biogenic :: means produced by living organisms in general", "Geogenic :: means produced by geological processes", "Autogenic :: means arising from within a system itself"],
        "The word 'anthropogenic' means of human origin. Emissions from vehicles and factories are examples.")
    k.m("What is the most direct effect of large-scale deforestation on a hill slope?", "Greater soil erosion", ["Greater recharge of groundwater :: falls, as more water runs off", "Greater variety of forest species :: falls as habitat is lost", "Greater stability of the slope :: falls as roots no longer bind the soil"],
        "Roots hold the soil and the canopy breaks the force of rain. Without them, rain washes away the topsoil more easily.")
    k.m("Excess nutrients from fertilisers enter a lake and cause dense algal growth followed by loss of dissolved oxygen. What is this process called?", "Eutrophication", ["Biomagnification :: is the rise in concentration of a toxin along a food chain", "Salinisation :: is the build-up of salts in soil or water", "Desertification :: is the degradation of dry lands"],
        "Nitrates and phosphates feed the algae. When the algae die, their decay uses up oxygen, and fish and other organisms may die.")
    k.h("A persistent pesticide is present in small amounts in water but in large amounts in fish-eating birds. Which process explains this?", "Biomagnification", ["Bioremediation :: is the use of organisms to clean up pollution", "Biodegradation :: is the breakdown of a substance by organisms", "Eutrophication :: is nutrient enrichment of water"],
        "A persistent substance is stored in the body and is not broken down. Its concentration therefore rises at each higher level of the food chain.")

    k.mt("tra-environmental-issues")
    k.e("Which of these gases is a greenhouse gas?", "Methane", ["Oxygen :: does not absorb infrared radiation appreciably", "Nitrogen :: does not absorb infrared radiation appreciably", "Argon :: does not absorb infrared radiation"],
        "Greenhouse gases absorb outgoing infrared radiation. Methane, carbon dioxide, nitrous oxide and water vapour are the main examples.")
    k.m("Acid rain is caused mainly by which pair of pollutants?", "Sulphur dioxide and nitrogen oxides", ["Carbon monoxide and hydrocarbons :: do not form strong acids in rain", "Ozone and chlorofluorocarbons :: are linked with the ozone layer", "Ammonia and carbon dioxide :: are not the main cause of acid rain"],
        "Sulphur dioxide and nitrogen oxides form sulphuric and nitric acids in the atmosphere. Burning of coal and oil is a major source.")
    k.m("In which colour-coded bag are anatomical wastes from hospitals to be placed under the Bio-medical Waste Management Rules, 2016?", "Yellow", ["Red :: is for contaminated recyclable plastic waste", "Blue :: is the category for glassware", "White :: is the puncture-proof container for sharps"],
        "Human anatomical waste goes in yellow non-chlorinated plastic bags and is usually incinerated. Red is used for contaminated recyclable plastics.",
        basis="Bio-medical Waste Management Rules, 2016, Schedule I", doubt=(1, "Rests on Schedule I of the 2016 Rules; check for later amendment"))
    k.h("Water sample X has a much higher biochemical oxygen demand (BOD) than sample Y. What does this suggest?", "X contains more biodegradable organic matter", ["X contains more dissolved oxygen available to fish :: a high BOD tends to lower dissolved oxygen", "X is safer than Y for drinking :: a high BOD points to pollution", "X contains less organic waste than Y :: reverses the meaning of BOD"],
        "BOD is the oxygen that microorganisms need to break down the organic matter in water. A high value therefore indicates more organic pollution.")
    k.h("Consider the following statements:\n1. Ozone in the stratosphere protects life from ultraviolet radiation.\n2. Ozone near the ground is a harmful pollutant.\n3. Ground-level ozone is released directly from vehicle exhausts.\n" + ST, "1 and 2 only", ["1 only :: misses that ground-level ozone harms health and crops", "2 and 3 only :: ground-level ozone is a secondary pollutant", "1, 2 and 3 :: wrongly accepts statement 3"],
        "Ozone is protective in the stratosphere but harmful near the ground. Ground-level ozone forms when nitrogen oxides and volatile organic compounds react in sunlight, so it is not emitted directly.")

    k.mt("tra-impacts-of-pollutants")
    k.e("Minamata disease is caused by poisoning with which metal?", "Mercury", ["Cadmium :: causes itai-itai disease", "Lead :: harms the nervous system and blood but does not cause this disease", "Arsenic :: causes arsenicosis, with skin lesions"],
        "The disease was first identified at Minamata in Japan, where people ate fish contaminated with methylmercury from factory waste.")
    k.m("Excess nitrate in drinking water can cause 'blue baby syndrome'. What does nitrate affect in the infant's body?", "The oxygen-carrying capacity of the blood", ["The hardness of the bones and teeth :: is affected by excess fluoride", "The filtering of waste by the kidneys :: is affected by metals such as cadmium", "The clotting of the blood after injury :: is not the effect of nitrate"],
        "Nitrate is changed to nitrite, which converts haemoglobin to methaemoglobin. This form cannot carry oxygen, so the skin turns bluish.")
    k.m("Why is PM2.5 considered more harmful to health than PM10?", "It can reach deeper into the lungs", ["It is made only of toxic metals :: its composition varies with the source", "It is visible to the naked eye :: such fine particles are not seen singly", "It settles quickly on the ground :: finer particles stay longer in the air"],
        "PM2.5 particles are 2.5 micrometres or less across. They pass into the smallest air spaces of the lungs, and some enter the blood.")
    k.h("Which pairing of pollutant and health effect is correct?", "Fluoride — mottled teeth and bone deformity", ["Asbestos — softening of the bones :: asbestos causes asbestosis and mesothelioma", "Carbon monoxide — mottled teeth and brittle bones :: carbon monoxide reduces oxygen transport in the blood", "Cadmium — blue baby syndrome :: cadmium causes itai-itai disease and kidney damage"],
        "Long exposure to excess fluoride in drinking water causes dental and skeletal fluorosis. The other pairs match a pollutant with an effect of a different one.")

    k.mt("tra-natural-and-energy")
    k.e("Which of these is a non-renewable source of energy?", "Natural gas", ["Biomass :: can be replaced by new growth", "Wind :: is renewed by natural processes", "Tidal energy :: is renewed by the motion of the Moon and the Earth"],
        "Natural gas is a fossil fuel formed over millions of years. It is used far faster than it can be formed.")
    k.m("Which form of energy uses heat from the interior of the Earth?", "Geothermal energy", ["Tidal energy :: uses the rise and fall of sea water", "Solar thermal energy :: uses heat from the Sun", "Hydroelectric energy :: uses falling water"],
        "Geothermal plants use steam or hot water from below the surface to run turbines. Hot springs are a sign of such heat.")
    k.m("Solar photovoltaic cells convert sunlight directly into:", "Electrical energy", ["Mechanical energy :: is produced by a turbine or a motor", "Chemical energy :: is stored by plants in photosynthesis", "Nuclear energy :: is released from atomic nuclei"],
        "When light falls on a semiconductor such as silicon, it frees electrons and produces an electric current. No turbine or moving part is needed.")
    k.e("What do nuclear fission reactors and coal-fired power stations have in common?", "Both use heat to make steam that drives a turbine", ["Both release large amounts of carbon dioxide while running :: a fission reactor does not burn fuel", "Both use a renewable source of energy :: uranium and coal are both finite", "Both leave behind long-lived radioactive spent fuel :: this is special to nuclear reactors"],
        "The source of heat differs: fission in one case and combustion in the other. In both, steam drives a turbine connected to a generator.")

    k.mt("tra-natural-hazards")
    k.e("Which instrument records earthquake waves?", "Seismograph", ["Barograph :: records atmospheric pressure", "Anemometer :: measures wind speed", "Hygrometer :: measures humidity"],
        "A seismograph records the vibrations of the ground. The record it produces is called a seismogram.")
    k.m("Which of the following is a mitigation measure, taken well before a flood occurs?", "Restricting building on the flood plain", ["Setting up relief camps for displaced families :: is part of the response", "Rescuing people by boat from flooded houses :: is part of the response", "Paying compensation for damaged crops :: is part of the recovery"],
        "Mitigation reduces the risk or the severity of a future disaster. Land-use control keeps people and property out of the danger zone.")
    k.m("Who is the ex officio Chairperson of India's National Disaster Management Authority?", "The Prime Minister", ["The President :: is not a member of the Authority", "The Union Home Minister :: does not chair the Authority", "The Cabinet Secretary :: heads the National Crisis Management Committee"],
        "The Disaster Management Act, 2005 makes the Prime Minister the ex officio Chairperson. State authorities are headed by the Chief Ministers.", basis="Disaster Management Act, 2005, s. 3")
    k.h("A strong cyclone strikes an uninhabited island and causes no loss of life or property. In disaster studies, how is this event best described?", "A hazard that did not become a disaster", ["A disaster that did not become a hazard :: reverses the two terms", "A disaster, because the cyclone was strong :: strength alone does not make a disaster", "Neither a hazard nor a natural event :: a cyclone is both"],
        "A hazard is an event with the potential to cause harm. It becomes a disaster when it strikes a vulnerable population and causes serious loss.")

    k.mt("tra-environmental-protection")
    k.e("In which year was the Environment (Protection) Act passed in India?", "1986", ["1972 :: is the year of the Wild Life (Protection) Act", "1974 :: is the year of the Water Act", "1981 :: is the year of the Air Act"],
        "The Act was passed in 1986, after the Bhopal gas disaster of 1984. It is an umbrella law for protecting and improving the environment.", basis="Environment (Protection) Act, 1986")
    k.e("The Montreal Protocol is an international agreement to protect:", "The ozone layer", ["Endangered species in trade :: is the subject of CITES", "Wetlands of international importance :: is the subject of the Ramsar Convention", "The high seas from oil pollution :: is the subject of MARPOL"],
        "The Montreal Protocol of 1987 phases out substances such as chlorofluorocarbons that deplete stratospheric ozone.", basis="Montreal Protocol on Substances that Deplete the Ozone Layer, 1987")
    k.h("Which of these is one of the eight missions of the National Action Plan on Climate Change (2008)?", "National Mission for a Green India", ["National Mission for Clean Ganga :: is a separate programme for the river", "National Mission on Cultural Mapping :: is a cultural programme", "National Rural Health Mission :: is a health programme"],
        "The eight missions cover solar energy, energy efficiency, sustainable habitat, water, the Himalayan ecosystem, a Green India, sustainable agriculture and strategic knowledge.", basis="National Action Plan on Climate Change, 2008")
    k.h("What is a key difference between the Kyoto Protocol and the Paris Agreement?", "Paris asks all parties for nationally determined contributions", ["Kyoto set binding emission targets for developing countries :: its targets applied to developed countries", "Paris covers only the substances that deplete the ozone layer :: that is the Montreal Protocol", "Kyoto was adopted after Paris in order to strengthen it :: Kyoto was adopted in 1997 and Paris in 2015"],
        "Kyoto set binding targets for developed countries only. Under Paris, every party prepares its own contribution and reports on its progress.", basis="Kyoto Protocol (1997); Paris Agreement (2015), art. 4")
    k.h("Arrange these events in the order in which they took place:\n(a) Adoption of the Kyoto Protocol\n(b) Rio Earth Summit\n(c) Adoption of the Montreal Protocol\n(d) Adoption of the Paris Agreement", "(c), (b), (a), (d)", ["(b), (c), (a), (d) :: places Rio before Montreal", "(c), (a), (b), (d) :: places Kyoto before Rio", "(b), (a), (c), (d) :: places Montreal after Kyoto"],
        "The Montreal Protocol was adopted in 1987 and the Rio Earth Summit was held in 1992. The Kyoto Protocol followed in 1997 and the Paris Agreement in 2015.",
        c="({}), ({}), ({}), ({})".format(*[e for _, e in sorted([(1997, "a"), (1992, "b"), (1987, "c"), (2015, "d")])]), basis="Montreal Protocol 1987; UNCED 1992; Kyoto Protocol 1997; Paris Agreement 2015")

    # ───────── Higher Education System (6/8/6) ─────────
    k.mt("tra-institutions-of-higher")
    k.e("In which present-day Indian state are the ruins of the ancient university of Nalanda?", "Bihar", ["Gujarat :: was the home of Valabhi", "Odisha :: is known for sites such as Ratnagiri", "Uttar Pradesh :: has Sarnath and Kashi, but not Nalanda"],
        "Nalanda was a great Buddhist centre of learning that flourished from about the fifth to the twelfth century. Its ruins are in Bihar.", basis="UNESCO World Heritage List (Nalanda Mahavihara)")
    k.m("Which ancient centre of learning was located at a site now in Pakistan?", "Takshashila", ["Vikramashila :: was in present-day Bihar", "Valabhi :: was in present-day Gujarat", "Odantapuri :: was in present-day Bihar"],
        "Takshashila (Taxila) lies near Rawalpindi in Pakistan. It was known for teaching subjects such as medicine, statecraft and the Vedas.", basis="UNESCO World Heritage List (Taxila)")
    k.h("Who is traditionally credited with founding the Vikramashila mahavihara?", "Dharmapala", ["Kumaragupta I :: is associated with the founding of Nalanda", "Gopala :: is associated with Odantapuri", "Harshavardhana :: was a patron of Nalanda"],
        "Dharmapala, a ruler of the Pala dynasty, founded Vikramashila in the late eighth or early ninth century. It became a leading centre of Tantric Buddhism.", basis="Standard history of ancient India (Pala period)", doubt=(1, "Attribution rests on tradition and later Tibetan sources"))

    k.mt("tra-evolution-of-higher")
    k.e("Which commission, appointed in 1948, dealt with university education in independent India?", "Radhakrishnan Commission", ["Mudaliar Commission :: dealt with secondary education (1952–53)", "Kothari Commission :: dealt with all levels of education (1964–66)", "Hunter Commission :: belongs to the colonial period (1882)"],
        "The University Education Commission of 1948–49 was chaired by Dr S. Radhakrishnan. Its report led to the setting up of the University Grants Commission.", basis="Report of the University Education Commission, 1948–49")
    k.m("In which year did the University Grants Commission become a statutory body by an Act of Parliament?", "1956", ["1948 :: is the year the University Education Commission was appointed", "1953 :: is the year the UGC was inaugurated", "1964 :: is the year the Kothari Commission was appointed"],
        "The UGC was inaugurated in 1953 and became statutory under the University Grants Commission Act, 1956. Its tasks include coordinating and maintaining standards.", basis="University Grants Commission Act, 1956")
    k.m("The Kothari Commission recommended that public expenditure on education should reach what share of national income?", "6%", ["3% :: is half of the recommended share", "10% :: is above the recommended share", "2% :: is well below the recommended share"],
        "The Education Commission of 1964–66 recommended that spending on education should rise to 6% of national income. Later policies repeated this goal.", basis="Report of the Education Commission, 1964–66", doubt=(1, "Later policy documents express the 6% as a share of GDP"))
    k.h("Arrange these in the order in which they were established:\n(a) NAAC\n(b) IGNOU\n(c) IIT Kharagpur\n(d) INFLIBNET as an independent inter-university centre", "(c), (b), (a), (d)", ["(b), (c), (a), (d) :: places IGNOU before IIT Kharagpur", "(c), (a), (b), (d) :: places NAAC before IGNOU", "(c), (b), (d), (a) :: places INFLIBNET's independent status before NAAC"],
        "IIT Kharagpur was set up in 1951, IGNOU in 1985 and NAAC in 1994. INFLIBNET began as a UGC project in 1991 and became an independent centre in 1996.",
        c="({}), ({}), ({}), ({})".format(*[e for _, e in sorted([(1994, "a"), (1985, "b"), (1951, "c"), (1996, "d")])]), basis="Founding years of IIT Kharagpur (1951), IGNOU (1985), NAAC (1994), INFLIBNET (1996)",
        doubt=(3, "INFLIBNET's 1996 date is close to NAAC's 1994; confirm both on the official sites"))

    k.mt("tra-oriental")
    k.e("IGNOU mainly offers education through which mode?", "Open and distance learning", ["Full-time residential teaching :: is the conventional mode", "Apprenticeship in industry :: is workplace training", "Correspondence limited to one state :: IGNOU serves the whole country"],
        "The Indira Gandhi National Open University was set up by an Act of 1985 to widen access through distance education. It has flexible entry rules and a network of study centres.", basis="Indira Gandhi National Open University Act, 1985")
    k.m("Which of the following is a non-conventional learning programme?", "A self-paced course completed online", ["A full-time BA taught in college classrooms :: is conventional", "A full-time MSc with daily laboratory work :: is conventional", "A regular PhD with course work on the campus :: is conventional"],
        "Conventional programmes need regular attendance at an institution. Non-conventional programmes, such as open, distance and online learning, free the learner from fixed place and time.")
    k.h("Institutions of oriental learning in India are mainly concerned with:", "Classical languages and traditional systems of knowledge", ["Modern engineering and applied technology for industry :: is technical education", "Commerce, banking and business administration :: is professional education", "Physical training and competitive sports :: is physical education"],
        "Oriental learning covers classical languages such as Sanskrit, Arabic, Persian and Pali, with their literature, philosophy and sciences. Sanskrit universities are an example.")

    k.mt("tra-professional")
    k.e("Which statutory body is responsible for the planning and coordinated development of technical education in India?", "AICTE", ["NCTE :: deals with teacher education", "NAAC :: assesses and accredits institutions", "ICSSR :: promotes research in the social sciences"],
        "The All India Council for Technical Education was set up in 1945 as an advisory body and became statutory under an Act of 1987.", basis="All India Council for Technical Education Act, 1987")
    k.m("Which body regulates teacher education in India under an Act of 1993?", "National Council for Teacher Education", ["National Council of Educational Research and Training :: advises on school education and is not a regulator", "National Assessment and Accreditation Council :: accredits institutions of higher education", "National Institute of Educational Planning and Administration :: trains planners and administrators"],
        "The NCTE Act, 1993 gave the Council statutory status. It lays down norms for teacher education programmes and recognises institutions.", basis="National Council for Teacher Education Act, 1993")
    k.m("What does NEP 2020 recommend about vocational education?", "Integrating it with mainstream education in a phased manner", ["Offering it only in separate vocational institutions :: the policy wants to end this separation", "Limiting it to those who leave school early :: the policy wants to end its low status", "Starting it only after the first degree :: the policy wants early exposure"],
        "NEP 2020 says that vocational education should be integrated into mainstream education in all institutions in a phased manner. It aims to remove the lower status given to vocational streams.", basis="NEP 2020, paras 16.4–16.5")

    k.mt("tra-value-education")
    k.e("What is the main aim of value education?", "To develop ethical conduct", ["To raise marks in examinations :: is a matter of academic coaching", "To train learners for one trade :: is the aim of vocational training", "To teach the rules of grammar :: is the aim of language teaching"],
        "Value education helps learners to reflect on values such as honesty, respect and responsibility. It seeks to influence conduct, not only knowledge.")
    k.m("In M. C. Mehta v. Union of India (1991), what did the Supreme Court direct regarding education?", "That environment be a compulsory subject", ["That moral science be removed from schools :: was not the subject of the case", "That school fees be abolished everywhere :: was not the subject of the case", "That every college set up a law department :: was not the subject of the case"],
        "The Court directed that steps be taken to spread awareness and to make environment a compulsory subject at different levels. The UGC later framed a common course for undergraduates.",
        basis="M. C. Mehta v. Union of India, Supreme Court (22 November 1991)", doubt=(2, "Paraphrases the directions; check the wording for universities (graded, 'compulsory subject')"))
    k.h("According to the Tbilisi Conference of 1977, environmental education should be:", "Interdisciplinary and lifelong", ["Confined to science classes :: the conference called for an interdisciplinary approach", "Limited to formal schooling :: the conference included non-formal education", "Meant only for specialists :: the conference addressed all groups of people"],
        "The Tbilisi Declaration stated that environmental education should consider the environment as a whole and be a continuous lifelong process, inside and outside school.", basis="Tbilisi Declaration (UNESCO–UNEP), 1977")

    k.mt("tra-policies")
    k.e("In which list of the Seventh Schedule to the Constitution does 'education, including technical education, medical education and universities' appear?", "Concurrent List", ["Union List :: covers only certain matters such as standards and institutions of national importance", "State List :: held education before the 42nd Amendment", "Residuary list :: there is no such list in the Seventh Schedule"],
        "The 42nd Amendment of 1976 moved education from the State List to the Concurrent List, as entry 25. Both Parliament and the state legislatures can make laws on it.", basis="Constitution of India, Seventh Schedule, List III, entry 25")
    k.m("NEP 2020 proposes a single overarching body for higher education, excluding medical and legal education. What is it called?", "Higher Education Commission of India", ["National Research Foundation :: is proposed for funding research", "National Testing Agency :: conducts entrance examinations", "Central Advisory Board of Education :: is an older advisory body"],
        "The policy proposes the Higher Education Commission of India with four verticals: regulation, accreditation, funding and academic standard setting.", basis="NEP 2020, paras 18.2–18.6",
        doubt=(2, "Tests what the 2020 policy proposed; legislation may give the body another name"))
    k.h("What target does NEP 2020 set for the gross enrolment ratio in higher education, including vocational education?", "50% by 2035", ["30% by 2030 :: is not the target in the policy", "50% by 2025 :: is the policy's target for exposure of learners to vocational education", "100% by 2030 :: is the policy's target for school education"],
        "The policy aims to raise the ratio from 26.3% in 2018 to 50% by 2035. The 100% target by 2030 applies to school education.", basis="NEP 2020, para 10.8")
    k.h("Which article of the Constitution protects the right of minorities to establish and administer educational institutions of their choice?", "Article 30", ["Article 21A :: gives the right to free and compulsory education from 6 to 14 years", "Article 45 :: is a directive on early childhood care and education", "Article 29 :: protects the language, script and culture of citizens"],
        "Article 30(1) gives all religious and linguistic minorities this right. Article 29 deals with the conservation of culture and with admission to aided institutions.", basis="Constitution of India, article 30(1)")
