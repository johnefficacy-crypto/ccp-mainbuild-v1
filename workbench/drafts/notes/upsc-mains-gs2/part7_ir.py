"""UPSC Mains GS2 notes, part 7: international relations, static units (10 notes)."""
from part0_helpers import *

MEA = "Ministry of External Affairs, Annual Report 2024-25"
IRC = ["Head", "Point", "Date or fact"]


def build():
    n = []

    n.append(N("ir", "evolution-and-principles-of-foreign-policy", "Evolution and key principles of Indian foreign policy",
        "Indian foreign policy: evolution and guiding principles",
        "India's foreign policy has moved from non-alignment to multi-alignment while keeping one constant, strategic autonomy: the freedom to decide each issue on national interest.",
        [CONST + ": Article 51", "Agreement on Trade and Intercourse between the Tibet Region of China and India (29 April 1954): Panchsheel", "Treaty of Peace, Friendship and Cooperation between India and the USSR (9 August 1971)", MEA],
        R="""
art51 | What does Article 51 direct? | Promote international peace and security, just and honourable relations, respect for international law and treaty obligations, and settlement of disputes by arbitration. | core
panchsheel | What are the five principles of Panchsheel (1954)? | Mutual respect for territorial integrity and sovereignty, non-aggression, non-interference, equality and mutual benefit, peaceful coexistence. | core
nam | When and where was the Non-Aligned Movement founded? | Belgrade, 1961, after the Bandung Conference of 1955; Nehru, Nasser, Tito, Sukarno and Nkrumah were its founders. | dimensions
gujral | What is the Gujral Doctrine (1996)? | Five principles for the neighbourhood, chiefly non-reciprocity towards smaller neighbours and non-interference. | dimensions
nuclear | What are the pillars of India's nuclear doctrine (2003)? | Credible minimum deterrence, no first use, massive retaliation to a nuclear attack, civilian political control. | dimensions
acteast | When did Look East become Act East? | Look East began in 1992; it was upgraded to Act East in November 2014. | dimensions
autonomy | What is strategic autonomy? | Independent decision-making on foreign and security policy without binding alliance commitments; today practised as multi-alignment. | core
""",
        CORE="""
¶ Determinants: **geography** (Himalayan frontier, Indian Ocean), **history** (anti-colonialism), **economy** (energy, trade, technology needs), **domestic politics** and the **international system**.
Principles: Panchsheel, non-alignment, anti-colonialism and anti-racism, peaceful settlement of disputes, support for the UN, disarmament.
Constants: Strategic autonomy; primacy of the neighbourhood; development as the purpose of diplomacy.
Change: From idealism to pragmatism after 1962 and 1991; from 'balancing' to 'leading' power in official usage since 2015.
Recent official vocabulary: Neighbourhood First, Act East, Link West, SAGAR and MAHASAGAR, Vishwa Bandhu, Global South.
""",
        DIM="""
1947-62: idealist non-alignment | Panchsheel, Asian solidarity, UN activism | Ended by the 1962 war with China
1962-71: realism and recovery | Defence build-up; 1965 war; tilt towards the USSR | Indo-Soviet Treaty, 9 August 1971
1971-91: regional assertion | Bangladesh 1971; Pokhran-I 1974; IPKF in Sri Lanka 1987 | Simla Agreement 1972
1991-98: economic turn | Liberalisation; Look East; relations with Israel (1992) | Gujral Doctrine 1996
1998-2014: nuclear and strategic partnerships | Pokhran-II; Indo-US civil nuclear deal | NSG waiver, September 2008
2014 onward: multi-alignment | Quad and BRICS together; neighbourhood and Indo-Pacific focus | G20 presidency 2023
""",
        DIMCOLS=["Phase", "Features", "Marker"],
        VAL="""
Nehru's broadcast | 7 September 1946 | First statement of non-alignment: keep away from power blocs
Panchsheel Agreement | 1954 | Five principles
Bandung Conference | 1955 | Afro-Asian solidarity
Indo-Soviet Treaty | 1971 | Security hedge without alliance
Gujral Doctrine | 1996 | Neighbourhood generosity
Draft Nuclear Doctrine; Cabinet note | 1999; 2003 | No first use
Indo-US 123 Agreement | 2008 | End of nuclear isolation
SAGAR | 2015 | Security and Growth for All in the Region
S. Jaishankar, 'The India Way' | 2020 | Six phases; 'engage America, manage China, cultivate Europe, reassure Russia'
""",
        ISS="""
Autonomy under pressure: Sanctions regimes and tariff coercion test the Russia and Iran relationships.
China: Border stand-off since 2020 and a large trade deficit limit options.
Neighbourhood: Political change in Bangladesh, Nepal, Sri Lanka and Maldives requires constant recalibration.
Capacity: A small diplomatic corps for a rising power's agenda.
Values versus interests: Positions on Ukraine, Myanmar and West Asia draw criticism from both directions; India's stated line is dialogue and diplomacy.
Economic statecraft: Trade openness lags strategic ambition (exit from RCEP, 2019).
Terrorism: Cross-border attacks force crisis responses that interrupt diplomacy.
""",
        WF="""
Done: Network of strategic partnerships; free-trade agreements since 2021; Voice of Global South summits; first-responder role in disasters and evacuations.
Stated policy: Multi-alignment: issue-based coalitions without alliance.
Stated policy: Zero tolerance for terrorism; talks and terror cannot go together.
Parliamentary Standing Committee on External Affairs: Enlarge the foreign service and development-partnership budget.
Economic: Use trade pacts, connectivity and technology partnerships as tools.
Neighbourhood: Deliver projects on time; keep non-reciprocity.
""",
        Q="\"From non-alignment to multi-alignment, the means of Indian foreign policy have changed but its end, strategic autonomy, has not.\" Discuss. (15 marks)",
        STEPS="""
Intro: Article 51; define strategic autonomy.
Non-alignment: context of the Cold War; Panchsheel, NAM; limits shown in 1962 and 1971.
Transition: 1991 reforms, 1998 tests, 2008 nuclear deal.
Multi-alignment: Quad with BRICS and SCO; Russia ties alongside the US partnership.
Continuity: no alliances, independent positions (Ukraine), development focus.
Tests: China, sanctions, tariffs, neighbourhood.
Conclusion: autonomy now rests on capability more than on distance.
For 10 marks: three phases, two tests.
""",
        THESIS="Non-alignment kept India out of others' quarrels; multi-alignment brings India into many partnerships at once, and both serve the same aim of deciding independently.",
        ASK="""
Discuss: continuity and change in Indian foreign policy; wants phases and constants.
Examine: relevance of non-alignment today; wants NAM's decline and autonomy's survival.
Critically analyse: multi-alignment; wants benefits and the risk of being trusted by none.
Evaluate: Neighbourhood First; wants intent, record, constraints.
Comment: India as a 'leading power' and voice of the Global South; wants initiatives and limits.
""",
        CONTESTED="Assessment of current foreign policy; positions on Ukraine and West Asia.",
        FIGS="""
p-mahasagar | MAHASAGAR vision | Announced at Port Louis, March 2025: Mutual and Holistic Advancement for Security and Growth Across Regions | 2025-03-12 | 2027-06-01 | Ministry of External Affairs
"""))

    n.append(N("ir", "global-institutions", "Global institutions",
        "Global institutions: structure, mandate and the case for reform",
        "The UN, the Bretton Woods twins and the WTO still reflect the power balance of 1945; India backs them while pressing for a larger Security Council, fairer quotas and a working trade dispute system.",
        ["Charter of the United Nations (1945): Chapters V, VI, VII and Article 108", "Articles of Agreement of the International Monetary Fund; Marrakesh Agreement Establishing the World Trade Organization (1994)", "Pact for the Future (UN General Assembly resolution 79/1, September 2024)", MEA],
        R="""
unsc | How is the Security Council composed? | Fifteen members: five permanent with veto (China, France, Russia, UK, US) and ten elected for two years; expanded once, in 1965, from eleven. | core
amend | What does amending the UN Charter need? | Two-thirds of the General Assembly and ratification by two-thirds of members including all five permanent members (Article 108). | core
g4 | Who are the G4 and their opponents? | Brazil, Germany, India, Japan support one another for permanent seats; the Uniting for Consensus group (Italy, Pakistan and others) opposes new permanent members. | dimensions
imf | What is India's IMF quota share? | About 2.75%, eighth largest; an 85% majority for key decisions gives the US a veto. | dimensions
wto-ab | Why is the WTO Appellate Body not working? | The US has blocked appointments; it has lacked a quorum since December 2019. | dimensions
india-unsc | How often has India been a non-permanent member? | Eight terms, the latest in 2021-22. | value-adds
peace | Which WTO decision protects India's food stockholding? | The Bali 'peace clause' of 2013, made open-ended in 2014 until a permanent solution. | dimensions
""",
        CORE="""
¶ Global institutions supply **rules, forums and finance**. India's stated position: they are indispensable but **unrepresentative**, and must reform to stay legitimate.
UN system: Six principal organs; specialised agencies (WHO, FAO, ILO, UNESCO); funds and programmes.
Bretton Woods (1944): IMF for balance-of-payments stability; World Bank for development finance; weighted voting by quota or shares.
WTO (1995): Successor to GATT; consensus decisions; binding dispute settlement.
Others: ICJ (The Hague), IAEA, FATF, WIPO; newer banks: AIIB (2016), New Development Bank (2015).
India's claims: Founding UN member; among the largest troop contributors to peacekeeping; large and growing economy.
""",
        DIM="""
Cooperation | Peacekeeping, development finance, health and climate regimes | Over 2.9 lakh Indian peacekeepers have served since 1948
Cooperation | Coalition-building for the Global South | G77; L.69 group; African Union in the G20 (2023)
Friction | Security Council reform stalled in inter-governmental negotiations | Since 2009, without a negotiating text
Friction | Quota reform at the IMF lags economic weight | 16th review (2023) raised quotas 50% with no realignment
Friction | WTO: agriculture subsidies, fisheries, e-commerce moratorium, dispute system | Ministerial Conferences of 2022 and 2024
Milestone | UN at 75 and 80; Pact for the Future | September 2024
India's position | Reformed multilateralism; text-based negotiations; permanent seat with veto parity | Statements at the General Assembly
""",
        DIMCOLS=IRC,
        VAL="""
UN Charter | 1945 | Purposes; Chapter VII enforcement
Bretton Woods Conference | 1944 | IMF and World Bank
Uniting for Peace resolution | 1950 | Assembly may act when the Council is deadlocked
Razali Plan | 1997 | Early Council expansion formula
Inter-Governmental Negotiations | 2009 | Current reform track
Doha Development Agenda | 2001 | Unfinished trade round
Bali peace clause | 2013 | Public stockholding
G20 Expert Group on MDB reform (N. K. Singh and Lawrence Summers) | 2023 | 'Bigger, better, bolder' development banks
Pact for the Future | 2024 | Commitment to reform the Council and financial architecture
""",
        ISS="""
Veto paralysis: Council deadlock on Ukraine and Gaza.
Representation: No permanent seat for Africa, Latin America or India; Europe over-represented.
Funding: Arrears and withdrawals by major contributors squeeze budgets; earmarked funding distorts priorities.
Weighted voting: Bretton Woods institutions under-weight emerging economies.
Trade system: No appellate review; rise of unilateral tariffs and plurilateral deals.
Competing clubs: G7, G20, BRICS and regional banks pull work away from universal bodies.
Compliance: Rulings of courts and tribunals ignored by powerful States.
""",
        WF="""
India and the G4: Expand both permanent and non-permanent categories; begin text-based talks with a time frame.
L.69 and African common position: Permanent seats for Africa (Ezulwini Consensus).
G20 (2023): Capital adequacy reforms and more lending by development banks.
WTO: Restore two-tier dispute settlement; permanent solution on public stockholding.
Interim idea: Veto restraint in mass-atrocity cases, proposed by France and Mexico.
India's practice: Use the G20, BRICS and Voice of Global South summits to build reform coalitions.
""",
        Q="\"The United Nations Security Council in its present form reflects the world of 1945, not of today.\" Examine the case for reform and the obstacles to it. (15 marks)",
        STEPS="""
Intro: composition; last expanded in 1965.
Case for reform: representation, legitimacy, effectiveness; changed distribution of power and membership (51 to 193).
India's claim: population, economy, peacekeeping, democracy.
Proposals: G4, African position, Uniting for Consensus alternative.
Obstacles: Article 108 threshold, veto holders' reluctance, regional rivalries, veto question.
Way forward: text-based negotiation, interim models, veto restraint.
Conclusion: reform is slow because those who must agree are those who lose.
For 10 marks: three arguments, three obstacles.
""",
        THESIS="The case for Council reform is widely accepted and its procedure almost prohibitive; India's realistic path is to keep the coalition for expansion alive while widening its role in other forums.",
        ASK="""
Examine: Security Council reform; wants proposals, India's claim, obstacles.
Discuss: relevance of the WTO; wants dispute crisis, India's interests.
Critically analyse: governance of the IMF and World Bank; wants quotas and reform efforts.
Evaluate: India's contribution to UN peacekeeping; wants scale and its use as a credential.
Comment: 'reformed multilateralism'; wants what India means and how it pursues it.
""",
        PRE="pre-sci-ir-united-nations-system-and-principal-organs", ANGLE="Reform debate and India's position; the Prelims note holds organs, agencies and membership facts.",
        FIGS="""
p-sg | UN Secretary-General | No successor agreed; Security Council recommended Catherine Pollard as caretaker for January-February 2027 | 2026-12-21 | 2027-01-31 | United Nations
p-unsc | Members elected to the Security Council for 2027-28 | Austria, Kyrgyzstan, Portugal, Trinidad and Tobago, Zimbabwe | 2026-06-03 | 2027-06-01 | United Nations General Assembly
"""))

    n.append(N("ir", "important-key-concepts", "Important key concepts",
        "Key concepts in international relations: a working glossary for answers",
        "A foreign-policy answer is stronger when it uses concepts precisely: national interest, balance of power, strategic autonomy, soft power, deterrence, multipolarity and the Global South, each tied to an Indian example.",
        ["Charter of the United Nations (1945): Articles 2(1), 2(4), 2(7) and 51", "2005 World Summit Outcome (UN General Assembly resolution 60/1), paragraphs 138 and 139: responsibility to protect", "India's nuclear doctrine: Cabinet Committee on Security press release, 4 January 2003", "NCERT Class XII, Contemporary World Politics"],
        R="""
sovereignty | Which Charter provisions state sovereignty and non-intervention? | Article 2(1) (sovereign equality), 2(4) (no threat or use of force), 2(7) (no intervention in domestic jurisdiction); Article 51 preserves self-defence. | core
bop | What is balance of power? | A distribution in which no State dominates because others align to offset it; 'internal balancing' builds one's own strength, 'external balancing' uses partners. | dimensions
soft | Who coined 'soft power' and what does it mean? | Joseph Nye (1990): getting others to want what you want through attraction (culture, values, policies) and not coercion or payment. | dimensions
deterrence | What is deterrence? | Preventing an attack by threatening unacceptable cost; India's version is credible minimum deterrence with no first use. | dimensions
r2p | What is the responsibility to protect? | The 2005 principle that States must protect populations from genocide, war crimes, ethnic cleansing and crimes against humanity, with collective action through the Security Council if they fail. | dimensions
south | What is the 'Global South'? | A political term for developing countries of Asia, Africa, Latin America and Oceania with shared concerns on debt, development, climate and voice. | dimensions
dilemma | What is the security dilemma? | One State's defensive build-up makes others feel less secure and respond in kind, leaving all worse off. | dimensions
""",
        CORE="""
¶ Three lenses organise most concepts. **Realism**: States pursue power and security in an anarchic system. **Liberalism**: institutions, trade and democracy make cooperation possible. **Constructivism**: identities and norms shape interests.
National interest: Security, prosperity, status and values a State seeks to protect; core and secondary interests differ.
Power: Hard (military, economic coercion), soft (attraction), smart (the mix).
Polarity: Unipolar, bipolar, multipolar; India advocates a multipolar world and a multipolar Asia.
Order: 'Rules-based international order' rests on the UN Charter, UNCLOS and trade rules.
Use in answers: Define in one line, then give the Indian instance.
""",
        DIM="""
Strategic autonomy | Freedom to choose partners issue by issue | Buying Russian oil while deepening US defence ties
Multi-alignment | Simultaneous partnerships with rival groups | Quad and BRICS membership
Balance of power | Offsetting a stronger neighbour | Indo-Pacific partnerships in response to China's rise
Soft power | Attraction through culture and help | Yoga Day (2015), diaspora, Vaccine Maitri (2021)
Deterrence | Cost imposition to prevent attack | Nuclear triad; no first use
Net security provider and first responder | Supplying security and relief to the region | Evacuations; Operation Brahma in Myanmar (2025)
Minilateralism | Small, flexible groups for specific tasks | Quad, I2U2, India-France-Australia trilateral
Economic statecraft | Trade, finance and technology as instruments | De-risking, friend-shoring, export controls
""",
        DIMCOLS=["Concept", "Meaning in one line", "Indian illustration"],
        VAL="""
Kautilya, Arthashastra | c. 300 BCE | Mandala theory: neighbour as natural rival, neighbour's neighbour as ally
Treaty of Westphalia | 1648 | Origin of the sovereign State system
Hans Morgenthau | 1948 | Classical realism: interest defined as power
Kenneth Waltz | 1979 | Structural realism; balance of power
Joseph Nye | 1990 | Soft power
Robert Keohane and Joseph Nye | 1977 | Complex interdependence
Alexander Wendt | 1992 | 'Anarchy is what states make of it'
Graham Allison | 2017 | 'Thucydides trap': rising and ruling power
World Summit Outcome | 2005 | Responsibility to protect
""",
        ISS="""
Sovereignty versus intervention: Humanitarian action can mask regime change; India supports the principle of protection but is wary of force (Libya, 2011).
Autonomy versus alignment: Partners expect reciprocity; too much hedging may reduce trust.
Rules-based order: Selective observance by major powers weakens the norm India invokes.
Soft power limits: Attraction does not substitute for delivery capacity or economic weight.
Weaponised interdependence: Sanctions, chip controls and supply-chain chokepoints turn trade into leverage.
Global South: A diverse group; leadership claims by India and China compete.
Concept inflation: Labels such as 'Indo-Pacific' carry different meanings for different States.
""",
        WF="""
In answers: Pair every concept with a dated Indian example and the official phrase India uses.
India's stated preference: Multipolarity, reformed multilateralism, dialogue and diplomacy.
Balance: Internal balancing (defence indigenisation, economic growth) with external partnerships.
Norm-shaping: Contribute to rules on technology, oceans and development finance, as with the G20's work on digital public infrastructure.
Soft power: Back culture with scholarships, development projects and reliable delivery.
Caution: Use theory to explain, not to label countries or leaders.
""",
        Q="\"Strategic autonomy is not neutrality but the capacity to choose.\" Explain the concept and assess its practice in India's relations with the major powers. (15 marks)",
        STEPS="""
Intro: define strategic autonomy; distinguish from non-alignment and from neutrality.
Conceptual base: national interest, balance of power, multi-alignment.
Practice with the United States: defence and technology partnership without alliance.
Practice with Russia: energy and arms ties despite sanctions pressure.
Practice with China: competition, border management, trade dependence.
Constraints: capability gaps, coercive economics, expectations of partners.
Conclusion: autonomy grows with economic and military capacity.
For 10 marks: definition, two relationships, two constraints.
""",
        THESIS="Strategic autonomy is the ability to make independent choices; India sustains it by spreading its partnerships and will keep it only by building its own capabilities.",
        ASK="""
Explain: strategic autonomy and multi-alignment; wants definitions with current examples.
Discuss: soft power in India's foreign policy; wants instruments and limits.
Analyse: balance of power in the Indo-Pacific; wants actors and India's role.
Critically examine: responsibility to protect; wants the 2005 text and India's caution.
Comment: India as a voice of the Global South; wants initiatives and competing claims.
""",
        DEFECT="Unit name is generic; written as a glossary of IR concepts with Indian illustrations."))

    n.append(N("ir", "india-and-asian-nations", "India and Asian nations",
        "India and Asia beyond the neighbourhood: East, South-East, West and Central Asia",
        "Act East, Link West and Connect Central Asia extend India's reach across Asia for trade, energy, connectivity and maritime security; delivery of projects and trade imbalances are the recurring constraints.",
        [MEA, "ASEAN-India Joint Statement on Comprehensive Strategic Partnership (November 2022)", "India-UAE Comprehensive Economic Partnership Agreement (February 2022)", "Memorandum of Understanding on the India-Middle East-Europe Economic Corridor (New Delhi, 9 September 2023)"],
        R="""
asean | What are the milestones of India-ASEAN ties? | Sectoral dialogue partner 1992; summit partner 2002; strategic partnership 2012; comprehensive strategic partnership 2022. | dimensions
rcep | Why did India stay out of RCEP? | In November 2019 it cited unresolved concerns on trade deficits, import surges, rules of origin and services access. | dimensions
japan | What is the status of India-Japan ties? | 'Special Strategic and Global Partnership' since 2014; CEPA in force 2011; annual summits and 2+2 dialogue. | dimensions
uae | What did the India-UAE CEPA do? | In force from 1 May 2022: tariff cuts on most goods, aiming at $100 billion non-oil trade by 2030. | dimensions
imec | What is IMEC? | India-Middle East-Europe Economic Corridor, announced at the G20 in September 2023: ship-rail links through the Gulf to Europe, with energy and data cables. | dimensions
chabahar | What was signed on Chabahar in 2024? | A ten-year contract (May 2024) for India Ports Global to equip and operate the Shahid Beheshti terminal. | dimensions
central | What frames ties with Central Asia? | Connect Central Asia policy (2012); first India-Central Asia Summit (January 2022); INSTC and Chabahar for access. | dimensions
""",
        CORE="""
¶ Three sub-regions, three logics. **East and South-East Asia**: trade, supply chains and a free and open Indo-Pacific. **West Asia**: energy, about nine million Indian workers, remittances and now investment and technology. **Central Asia**: energy, counter-terrorism and overland access.
Policies: Look East (1992) to Act East (2014); Link West or Think West; Connect Central Asia (2012).
Principle: ASEAN centrality in the Indo-Pacific; Indo-Pacific Oceans Initiative (2019).
Balance in West Asia: Parallel ties with Israel, the Gulf Arab States and Iran.
Instruments: Comprehensive partnerships, trade pacts, defence exports, connectivity projects.
""",
        DIM="""
Cooperation | ASEAN: trade pact in goods (2010), maritime exercises, connectivity to the North-East | First ASEAN-India maritime exercise, 2023
Cooperation | Japan and Korea: investment, technology, infrastructure | Mumbai-Ahmedabad high-speed rail; Korea CEPA 2010
Cooperation | Gulf: energy, investment, food and health security, diaspora | I2U2 (2022); Saudi Strategic Partnership Council (2019)
Cooperation | Defence exports and security | BrahMos sale to the Philippines (contract 2022)
Friction | Trade deficit with ASEAN; review of the goods agreement drags on | Review agreed in 2022
Friction | Connectivity delays; conflict in Myanmar and West Asia | Trilateral Highway and Kaladan unfinished; Red Sea disruption
Friction | Sanctions on Iran complicate Chabahar and INSTC | US waiver uncertainty
India's position | ASEAN centrality; two-State solution for Palestine; dialogue on Iran | Stated at summits and the UN
""",
        DIMCOLS=IRC,
        VAL="""
Look East Policy | 1992 | Economic opening to South-East Asia
Full diplomatic relations with Israel | 1992 | Start of the West Asia balance
INSTC agreement | 2000 | India, Iran, Russia: multimodal route to Eurasia
India-ASEAN Trade in Goods Agreement | 2010 | Largest regional trade pact India has
Act East Policy | 2014 | Strategic and connectivity upgrade
India-UAE CEPA | 2022 | First full trade pact with a Gulf State
India-Central Asia Summit | 2022 | Leaders' level every two years
IMEC | 2023 | Corridor through the Gulf
India-Singapore and India-Vietnam partnerships | 2024; 2016 | Comprehensive strategic partnerships
""",
        ISS="""
Trade imbalance: Deficits with ASEAN, Korea, Japan and China-linked supply chains fuel caution on new pacts.
Delivery deficit: Projects announced faster than completed; China's financing is quicker.
China factor: ASEAN States hedge; South China Sea tensions affect India's shipping and energy interests.
West Asian volatility: Gaza war, Iran-Israel hostilities and Red Sea attacks threaten energy, diaspora and IMEC.
Access to Central Asia: No direct land route; dependence on Iran and on the situation in Afghanistan.
Labour welfare: Recruitment abuse and sponsorship systems in the Gulf.
Myanmar: Conflict blocks the land bridge to South-East Asia.
""",
        WF="""
Done: Upgraded partnerships; rupee and local-currency trade arrangements with the UAE; defence export breakthroughs; mobility agreements.
Trade: Conclude the ASEAN goods-agreement review; pursue Gulf Cooperation Council and bilateral pacts.
Connectivity: Finish the Trilateral Highway and Kaladan; operationalise Chabahar-INSTC; take IMEC forward as conditions allow.
Security: Maritime domain awareness and capacity-building with ASEAN partners.
Diaspora: Labour agreements, skill certification and e-Migrate safeguards.
Balance: Keep parallel ties across West Asian rivalries.
""",
        Q="\"Act East has given India strategic depth in South-East Asia, but its economic leg remains weak.\" Critically examine. (15 marks)",
        STEPS="""
Intro: Look East 1992 to Act East 2014; three Cs: commerce, connectivity, culture.
Strategic gains: comprehensive partnership with ASEAN, defence ties with Vietnam, Philippines, Indonesia, Indo-Pacific convergence.
Economic weakness: deficit under the goods agreement, RCEP exit, slow connectivity.
External constraints: Myanmar conflict, China's economic weight.
Way forward: trade-pact review, supply-chain integration, North-East infrastructure, digital and energy links.
Conclusion: security and economics must move together.
For 10 marks: two gains, two weaknesses, two measures.
""",
        THESIS="India is a welcome security partner in South-East Asia and an under-performing economic one; trade integration and finished corridors would close that gap.",
        ASK="""
Critically examine: Act East Policy; wants strategic and economic record.
Discuss: India's balancing act in West Asia; wants Israel, Gulf, Iran.
Evaluate: IMEC's prospects; wants design, partners, obstacles.
Analyse: significance of Chabahar and INSTC; wants access logic and sanctions risk.
Comment: India's decision to stay out of RCEP; wants reasons and costs.
""",
        PRE="pre-sci-ir-connectivity-and-development-partnerships", ANGLE="Sub-regional strategy and constraints; the Prelims note holds corridor routes and port facts.",
        FIGS="""
p-chabahar | US sanctions waiver for Chabahar | Revoked September 2025; a temporary waiver ran to April 2026 | 2026-04-26 | 2027-03-31 | Ministry of External Affairs
"""))
    visual("gs2-ir-india-and-asian-nations", "dimensions", "map", "Routes of the International North-South Transport Corridor (Mumbai-Bandar Abbas/Chabahar-Caspian-Russia) and the India-Middle East-Europe Economic Corridor (Indian west-coast ports-UAE-Saudi Arabia-Jordan-Haifa-Europe), with Chabahar, Bandar Abbas, Jebel Ali and Haifa marked", "Survey of India base map; Ministry of External Affairs and Ministry of Ports, Shipping and Waterways corridor descriptions", "The two westward corridors: INSTC through Iran to Eurasia and IMEC through the Gulf to Europe.")

    n.append(N("ir", "india-and-neighbours", "India and neighbours",
        "India and its neighbours: Neighbourhood First under strain",
        "India's neighbourhood policy combines generous connectivity, credit and crisis help with firm lines on terrorism and territory; political change next door, China's presence and unresolved water and border issues keep it under strain.",
        [MEA, "Indus Waters Treaty (1960); Simla Agreement (1972); Treaty on Sharing of the Ganga Waters at Farakka (1996)", "Constitution (One Hundredth Amendment) Act, 2015: India-Bangladesh Land Boundary Agreement", "India-Bhutan Friendship Treaty (2007); India-Nepal Treaty of Peace and Friendship (1950)"],
        R="""
policy | What is Neighbourhood First? | The policy, stressed since 2014, of giving priority to neighbours through connectivity, development partnership, people-to-people ties and consultative, non-reciprocal engagement. | core
iwt | How does the Indus Waters Treaty divide the rivers? | Eastern rivers (Ravi, Beas, Sutlej) to India; western rivers (Indus, Jhelum, Chenab) to Pakistan with limited Indian use; signed 1960 with World Bank mediation. | dimensions
lba | What did the 2015 Land Boundary Agreement do? | Exchanged enclaves and adverse possessions with Bangladesh, implemented through the 100th Constitutional Amendment. | dimensions
china-agreements | Name the main India-China border agreements. | 1993 (peace and tranquillity), 1996 (confidence-building), 2005 (political parameters), 2013 (border defence cooperation). | dimensions
galwan | What happened in 2020 and in October 2024? | Galwan clash of June 2020 during the eastern Ladakh stand-off; in October 2024 the two sides agreed patrolling arrangements at Depsang and Demchok. | dimensions
bhutan | What changed in the 2007 India-Bhutan treaty? | It replaced the 1949 treaty; Bhutan is no longer 'guided' by India in external relations; the two cooperate closely on national interests. | value-adds
lanka | How did India respond to Sri Lanka's 2022 crisis? | About $4 billion in credit lines, currency swaps and supplies; later support for debt restructuring at the IMF. | dimensions
""",
        CORE="""
¶ India shares land borders with **seven countries** (Pakistan, China, Nepal, Bhutan, Bangladesh, Myanmar, Afghanistan) and maritime boundaries with Sri Lanka and Maldives among others. Its size makes it both the natural partner and the object of suspicion.
Principles: Gujral Doctrine (1996) non-reciprocity; Neighbourhood First; SAGAR.
Instruments: Lines of credit, grants, power and rail links, capacity-building, disaster and financial rescue.
Regional forums: SAARC (1985; no summit since 2014) and BIMSTEC (charter in force 2024).
Firm lines: Terrorism, territorial integrity, security of the North-East and the Indian Ocean.
""",
        DIM="""
Cooperation | Bangladesh: land boundary settled, transit, power, rail links | 2015 agreement; Akhaura-Agartala rail (2023)
Cooperation | Nepal and Bhutan: open borders, hydropower, cross-border pipelines and rail | Motihari-Amlekhgunj pipeline (2019)
Cooperation | Sri Lanka and Maldives: crisis finance, maritime security | 2022 assistance; 2024 currency swap for Maldives
Friction | Pakistan: cross-border terrorism; no structured dialogue | Pahalgam attack and Operation Sindoor, 2025
Friction | China: undefined Line of Actual Control; trade deficit; presence in the neighbourhood | Doklam 2017; Galwan 2020
Friction | Rivers and borders: Teesta, Kalapani, fishermen in the Palk Bay | Nepal's 2020 map; Katchatheevu agreements of 1974 and 1976
Friction | Political transitions that reset ties | Bangladesh 2024; Maldives 2023; Nepal's frequent changes
India's position | Talks and terror cannot go together; borders to be settled bilaterally; no third-party mediation | Simla Agreement 1972
""",
        DIMCOLS=IRC,
        VAL="""
India-Nepal Treaty | 1950 | Open border and national treatment; Nepal seeks revision
Indus Waters Treaty | 1960 | River sharing with Pakistan
Simla Agreement | 1972 | Bilateralism; Line of Control
Indo-Sri Lanka Accord | 1987 | 13th Amendment and devolution
Ganga Water Treaty | 1996 | Thirty-year sharing at Farakka
Gujral Doctrine | 1996 | Non-reciprocity
India-Bhutan Friendship Treaty | 2007 | Updated relationship
Land Boundary Agreement | 2015 | Settled the Bangladesh border
BIMSTEC Charter | 2022 | Adopted at Colombo; in force May 2024
""",
        ISS="""
'Big brother' perception: Domestic politics in neighbours often runs on anti-India sentiment.
China's footprint: Ports, loans and arms across South Asia; neighbours use it for leverage.
Delivery: Indian projects are seen as slow compared with Chinese ones.
Security spill-overs: Refugees from Myanmar, drugs and arms, radicalisation, illegal migration.
Water: Treaties under stress from climate change, dams and politics.
Regionalism: SAARC is stalled by India-Pakistan hostility; intra-regional trade is about 5% of the region's trade.
Minority safety: Attacks on minorities in neighbouring States become an issue in India.
""",
        WF="""
Done: Connectivity (rail, road, inland waterways, pipelines, power grids); UPI and RuPay links; vaccine and disaster help; emergency finance.
Stated policy: Engage whoever is in government; keep projects insulated from politics.
Parliamentary Standing Committee on External Affairs (2023): Faster project execution and a joint monitoring mechanism for lines of credit.
Regional: Build BIMSTEC and sub-regional groups (BBIN) while SAARC is stalled.
Borders: Smart fencing with humane management; early harvest on river agreements.
Narrative: Scholarships, culture and media outreach to counter hostile perceptions.
""",
        Q="\"India's Neighbourhood First policy is constrained as much by the domestic politics of its neighbours as by China's growing presence.\" Analyse. (15 marks)",
        STEPS="""
Intro: Neighbourhood First; Gujral's non-reciprocity.
What India offers: connectivity, credit, crisis response; examples from Sri Lanka, Bhutan, Bangladesh.
Constraint one: domestic politics next door (Maldives 2023, Bangladesh 2024, Nepal's map of 2020).
Constraint two: China's finance, ports and arms.
Constraint three: India's own delivery and tone.
Response: insulated projects, engagement across parties, regional platforms, faster execution.
Conclusion: patience and delivery are the policy.
For 10 marks: two offers, three constraints, two responses.
""",
        THESIS="Proximity guarantees India influence in South Asia but not goodwill; that has to be earned through reliable delivery and restraint, whatever government is in office next door.",
        ASK="""
Analyse: challenges to Neighbourhood First; wants country examples and China.
Discuss: India-China border management; wants agreements, 2020, 2024 disengagement.
Critically examine: Indus Waters Treaty today; wants provisions, disputes, current status.
Evaluate: BIMSTEC as an alternative to SAARC; wants charter, projects, limits.
Comment: India's role as first responder in the region; wants instances and strategic value.
""",
        PRE="pre-sci-ir-relations-with-neighbouring-countries", ANGLE="Policy assessment; the Prelims note holds borders, treaties and rivers country by country.",
        CONTESTED="Pakistan and China policy; developments in Bangladesh; Katchatheevu.",
        FIGS="""
p-iwt | Indus Waters Treaty | Held 'in abeyance' by India since 23 April 2025 | 2026-08-31 | 2027-03-31 | Ministry of External Affairs; Ministry of Jal Shakti
p-ganga | Ganga Water Treaty of 1996 | Thirty-year term ended 12 December 2026; no successor announced by the expiry date | 2026-12-12 | 2027-03-31 | Ministry of External Affairs
p-bd | Government of Bangladesh | BNP government under Prime Minister Tarique Rahman since 17 February 2026 | 2026-02-17 | 2027-03-31 | Ministry of External Affairs
"""))
    visual("gs2-ir-india-and-neighbours", "dimensions", "map", "India and its seven land neighbours with the length of each border, the Line of Control and Line of Actual Control sectors (western, middle, eastern), and the Siliguri Corridor, Doklam, Kalapani and the Farakka Barrage marked", "Survey of India political map; Ministry of Home Affairs (Department of Border Management) border lengths", "Borders and friction points referred to in neighbourhood answers.")

    n.append(N("ir", "india-and-other-regions", "India and other regions",
        "India and other regions: Africa, Europe, Latin America and the Pacific",
        "Beyond Asia, India works with Africa as a development partner, Europe on trade and technology, Latin America on resources and Pacific islands on climate, presenting itself as a voice of the Global South.",
        [MEA, "Delhi Declaration and India-Africa Framework for Strategic Cooperation (Third India-Africa Forum Summit, October 2015)", "G20 New Delhi Leaders' Declaration (September 2023)", "India's Arctic Policy: Building a Partnership for Sustainable Development (Ministry of Earth Sciences, 2022)"],
        R="""
iafs | When were the India-Africa Forum Summits held? | 2008 (New Delhi), 2011 (Addis Ababa), 2015 (New Delhi, all 54 States invited); the fourth is pending. | dimensions
kampala | What are the Kampala Principles (2018)? | Ten guiding principles for India's Africa engagement: African priorities first, open markets, digital and agricultural support, peacekeeping, cooperation not competition. | value-adds
au-g20 | What did India's G20 presidency secure for Africa? | Permanent membership of the African Union in the G20, September 2023. | dimensions
eu | What frames India-EU ties? | Strategic partnership (2004), Roadmap to 2025, Trade and Technology Council (2023); free-trade talks relaunched in 2022. | dimensions
fipic | What is FIPIC? | Forum for India-Pacific Islands Cooperation with 14 island States: summits at Suva (2014), Jaipur (2015) and Port Moresby (2023). | dimensions
mercosur | What trade arrangement exists with Latin America? | Preferential trade agreements with MERCOSUR (in force 2009) and Chile; limited coverage. | dimensions
arctic | What is India's Arctic status? | Observer at the Arctic Council since 2013; Himadri station (2008) at Svalbard; Arctic Policy (2022) with six pillars. | value-adds
""",
        CORE="""
¶ These regions matter for **votes in multilateral bodies, critical minerals and energy, markets, diaspora and solidarity**. India's offer is 'development partnership': demand-driven, without conditionalities.
Tools: Lines of credit through EXIM Bank, grants, ITEC training (since 1964), scholarships, e-VidyaBharati and e-ArogyaBharati tele-links, capacity-building.
Africa: Historical anti-colonial bond; over three million people of Indian origin; peacekeeping.
Europe: Trade, investment, technology, mobility; France as closest strategic partner there.
Latin America and Caribbean: Energy, lithium and copper, pharmaceuticals; CARICOM summits.
Pacific and polar: Climate vulnerability; research stations; observer roles.
""",
        DIM="""
Cooperation | Africa: credit, training, health, digital | Duty-free tariff preference scheme for least developed countries (2008)
Cooperation | Europe: trade and technology councils; Nordic summits; mobility pacts | India-Nordic Summits 2018, 2022
Cooperation | Latin America: minerals and energy | Lithium exploration agreement in Argentina (2024)
Cooperation | Pacific: climate, health, solar | FIPIC 12-point plan (2023)
Friction | Africa: project delays; attacks on African students in India; competition with China's scale | China's trade with Africa is several times India's
Friction | Europe: carbon border tax, data and labour standards, positions on Russia | EU CBAM transition from 2023
Friction | Distance and thin diplomatic presence in Latin America and the Pacific | New missions being opened
India's position | South-South cooperation is a partnership, not aid; reform of global governance with Africa's voice | Kampala Principles
""",
        DIMCOLS=IRC,
        VAL="""
ITEC programme | 1964 | Oldest capacity-building instrument
Pan-African e-Network | 2009 | Tele-education and tele-medicine; successor e-VBAB (2019)
India-Africa Forum Summit III | 2015 | $10 billion concessional credit pledged
Asia-Africa Growth Corridor | 2017 | India-Japan vision document
Kampala Principles | 2018 | Policy statement to Uganda's Parliament
International Solar Alliance | 2015 | India-France initiative; many African and island members
African Union in the G20 | 2023 | Global South credential
India-CARICOM Summit | 2024 | Second summit, Georgetown
India-EFTA TEPA | 2024 | Signed March 2024; investment commitment of $100 billion
""",
        ISS="""
Scale gap: India cannot match China's lending or speed; it competes on training, health and trust.
Implementation: Lines of credit under-used or delayed by procedures on both sides.
Debt and coups: Instability in the Sahel and debt distress affect projects and Indian companies.
Trade concentration: Energy and minerals dominate imports; value-added exports are limited.
European regulation: Standards and carbon measures act as trade barriers for Indian exporters.
Attention deficit: Summits with Africa lapsed after 2015.
Security: Piracy and terrorism off East and West Africa affect Indian seafarers and trade.
""",
        WF="""
Done: Eighteen new missions in Africa approved from 2018; AU in G20; vaccine and medicine supplies; defence dialogue with African States (2020, 2022).
Kampala Principles: Keep African priorities at the centre; build local capacity.
Trade: Conclude and implement pacts with the EU and others; use AfCFTA for regional value chains.
Minerals: Government-to-government deals through KABIL for lithium, cobalt, copper.
Triangular cooperation: Work with Japan, France, the UAE and others on third-country projects.
Regularity: Hold the fourth Africa summit; institutionalise FIPIC and CARICOM follow-up.
""",
        Q="\"India's engagement with Africa is a partnership of equals, but it needs to move from goodwill to delivery.\" Discuss. (15 marks)",
        STEPS="""
Intro: historical solidarity; Kampala Principles.
Pillars: development partnership (credit, ITEC), trade and investment, health and digital, security and peacekeeping, multilateral voice (AU in G20).
Strengths of the Indian model: demand-driven, capacity-building, private sector, diaspora.
Shortfalls: project execution, summit gap, scale against China, trade composition.
Way forward: fourth summit, faster credit, minerals and manufacturing partnerships, AfCFTA linkages.
Conclusion: reliability is India's comparative advantage if it delivers.
For 10 marks: three pillars, three shortfalls.
""",
        THESIS="India's Africa policy rests on shared history and a non-prescriptive model; converting that goodwill into finished projects and broader trade is the test.",
        ASK="""
Discuss: India-Africa relations; wants pillars, model, gaps.
Evaluate: India-EU relations; wants trade talks, technology, friction.
Analyse: importance of Latin America for India's resource security; wants minerals and energy.
Comment: India's outreach to Pacific island States; wants FIPIC and strategic logic.
Examine: India's Arctic policy; wants interests and pillars.
""",
        FIGS="""
p-eu-fta | India-EU Free Trade Agreement | Concluded 27 January 2026; signed at Brussels on 16 December 2026; entry into force awaited | 2026-12-16 | 2027-03-31 | Ministry of Commerce and Industry
p-uk | India-UK Comprehensive Economic and Trade Agreement | Signed 24 July 2025; in force from July 2026 | 2026-07-15 | 2027-03-31 | Ministry of Commerce and Industry
"""))

    n.append(N("ir", "indian-diaspora", "Indian diaspora",
        "Indian diaspora: asset, obligation and policy",
        "The world's largest diaspora sends record remittances and adds to India's influence; policy has moved from distance to active engagement, with protection of workers and the limits of diaspora politics as live issues.",
        ["Report of the High Level Committee on the Indian Diaspora (L. M. Singhvi Committee, 2002)", "Emigration Act, 1983; Citizenship Act, 1955, Sections 7A to 7D (Overseas Citizen of India)", MEA, "Reserve Bank of India: India's remittances survey and balance of payments data"],
        R="""
terms | Distinguish NRI, PIO and OCI. | NRI: Indian citizen living abroad. PIO: foreign citizen of Indian origin. OCI: a registered status for PIOs under the Citizenship Act with lifelong visa and limited rights; PIO card merged into OCI in 2015. | core
singhvi | What did the Singhvi Committee (2002) recommend? | Pravasi Bharatiya Divas, Pravasi Bharatiya Samman awards, dual-citizenship-like status (became OCI), a dedicated ministry and welfare fund. | value-adds
pbd | Why is Pravasi Bharatiya Divas on 9 January? | It marks Gandhi's return from South Africa in 1915; held since 2003, every two years since 2015. | value-adds
waves | What are the main waves of emigration? | Indentured labour (girmitiyas) in the colonial era; post-1947 professionals to the West; Gulf labour migration after the 1970s oil boom; recent students and technology workers. | core
law | Which law governs emigration for work? | The Emigration Act, 1983: emigration clearance for specified countries, Protector of Emigrants, licensed recruiting agents; e-Migrate portal since 2014. | core
vote | Can NRIs vote? | Yes, since 2010 (Section 20A, RPA 1950), but only in person in their constituency; postal or proxy voting is not yet allowed. | issues
evac | Name four evacuation operations. | Rahat (Yemen, 2015), Vande Bharat (pandemic, 2020), Ganga (Ukraine, 2022), Kaveri (Sudan, 2023). | dimensions
""",
        CORE="""
¶ 'Diaspora' covers NRIs and PIOs together. It is an economic resource (remittances, investment, knowledge), a **soft-power bridge**, and a responsibility (welfare, consular protection, evacuation).
Policy evolution: Nehru's distance ('they are citizens of their countries'); post-1991 courtship of capital and skills; since 2014 high-visibility outreach.
Institutions: Ministry of Overseas Indian Affairs (2004), merged with the Ministry of External Affairs in 2016; Indian Community Welfare Fund (2009).
Programmes: Know India Programme; scholarships for diaspora children; Bharat Ko Janiye quiz.
Geography: Largest communities in the United States, UAE, Saudi Arabia, Malaysia, UK, Canada, South Africa.
""",
        DIM="""
Cooperation | Remittances support the balance of payments | India is the top recipient globally
Cooperation | Lobbying and bridge-building | Indian-American role in the 2008 civil nuclear deal
Cooperation | Knowledge and investment | Technology entrepreneurs; philanthropy
Cooperation | Protection and evacuation | Operations in Yemen, Ukraine, Sudan, Israel
Friction | Gulf workers: sponsorship system, wage theft, recruitment fraud | Emigration clearance for 18 countries
Friction | Host-country politics: visa curbs, racism, and extremism among fringe groups | Strains with Canada since 2023
Friction | Dual loyalties and interference concerns | Host governments wary of diaspora mobilisation
India's position | Diaspora are 'rashtradoots'; no dual citizenship; extremism abroad is a bilateral concern | OCI as the middle path
""",
        DIMCOLS=IRC,
        VAL="""
Emigration Act | 1983 | Regulates labour migration
Singhvi Committee | 2002 | Blueprint for engagement
Pravasi Bharatiya Divas | 2003 | Annual, then biennial, convention
OCI scheme | 2005 | Lifelong visa status
Indian Community Welfare Fund | 2009 | Emergency help through missions
e-Migrate | 2014 | Online clearance and employer registration
Merger of PIO and OCI cards | 2015 | Single category
Migration and mobility agreements | 2018 onward | France, UK, Germany, Italy, Australia and others
Vande Bharat Mission | 2020 | Largest repatriation exercise
""",
        ISS="""
Worker protection: Low-skilled migrants face abuse; women domestic workers are most at risk.
Outdated law: The 1983 Act predates digital recruitment and student migration; a replacement Bill is awaited.
Brain drain or gain: Loss of doctors and engineers against remittances, networks and return.
OCI limits: 2021 rules class OCIs as foreign nationals for several purposes; cancellations for 'anti-India' activity are contested.
Voting: No remote voting for NRIs.
Host politics: Immigration restrictions in the West; nationalisation of jobs in the Gulf.
Over-reliance: Diaspora cannot substitute for State-to-State diplomacy and may complicate it.
""",
        WF="""
Done: Madad portal; Pravasi Bharatiya Bima Yojana; pre-departure orientation; labour agreements with Gulf States; mobility partnerships.
Singhvi Committee: Welfare of Gulf workers and a single window for diaspora investors.
Parliamentary Standing Committee on External Affairs: Enact a modern emigration law covering students and recruiters.
Election Commission proposal: Electronically transmitted postal ballot for overseas electors.
Skills: Certification aligned to destination standards; social-security agreements to avoid double contribution.
Return: Schemes to use returning talent (VAJRA faculty scheme, 2017).
""",
        Q="\"The Indian diaspora is a strategic asset, but engaging it carries responsibilities and risks.\" Discuss. (15 marks)",
        STEPS="""
Intro: scale; NRI and PIO; policy shift from distance to engagement.
Asset: remittances, investment and knowledge, political influence, soft power.
Responsibilities: Gulf workers' welfare, consular protection, evacuations, modern emigration law.
Risks: host-country sensitivities, extremism in fringe groups, expectations India cannot meet, brain drain.
Policy: OCI, PBD, mobility agreements, welfare fund.
Way forward: new emigration law, remote voting, skills and social-security pacts.
Conclusion: engage as partners, protect as citizens.
For 10 marks: two points per head.
""",
        THESIS="The diaspora multiplies India's economic and diplomatic reach, and the State's credibility with it depends on protecting the most vulnerable migrants, not only celebrating the most successful.",
        ASK="""
Discuss: role of the diaspora in India's development and diplomacy; wants remittances, lobbying, soft power.
Examine: problems of Indian workers in the Gulf; wants sponsorship system and safeguards.
Critically analyse: brain drain versus brain gain; wants evidence both ways.
Evaluate: OCI scheme against the demand for dual citizenship; wants rights and limits.
Comment: voting rights for overseas Indians; wants law and proposals.
""",
        PRE="pre-sci-ir-diaspora-consular-and-migration-policy", ANGLE="Policy debates; the Prelims note holds definitions, law and operations.",
        FIGS="""
p-size | Overseas Indians | About 35.4 million: roughly 15.9 million NRIs and 19.6 million persons of Indian origin | 2025-01-01 | 2027-06-01 | Ministry of External Affairs
p-remit | Remittances to India, 2024-25 | About USD 135 billion (gross private transfers), a record | 2025-06-30 | 2027-06-01 | Reserve Bank of India
p-bill | Overseas Mobility (Facilitation and Welfare) Bill | Draft published October 2025 to replace the Emigration Act, 1983; not enacted by November 2026 | 2026-11-30 | 2027-03-31 | Ministry of External Affairs
"""))

    n.append(N("ir", "major-powers", "Major powers",
        "India and the major powers: United States, Russia, China, Europe and Japan",
        "India pursues a technology and defence partnership with the United States, legacy and energy ties with Russia, managed rivalry with China and growing trade and strategic links with Europe and Japan, without joining any alliance.",
        [MEA, "India-US Joint Leaders' Statements (June 2023; February 2025)", "Declaration on the India-Russia Strategic Partnership (2000) and Joint Statement on Special and Privileged Strategic Partnership (2010)", "India-France Horizon 2047 Roadmap (July 2023)"],
        R="""
us-agreements | Name the India-US foundational defence agreements. | GSOMIA (2002), LEMOA (2016), COMCASA (2018), BECA (2020). | dimensions
us-status | What labels describe India-US ties? | Major Defence Partner (2016); Strategic Trade Authorisation Tier 1 (2018); Comprehensive Global Strategic Partnership (2020). | dimensions
russia | How are India-Russia ties designated? | Strategic Partnership (2000), raised to 'Special and Privileged Strategic Partnership' (2010); annual summits. | dimensions
quad | Who are the Quad members and when was it revived? | Australia, India, Japan, United States; begun 2007, revived 2017, leaders' summits since 2021. | value-adds
france | What is Horizon 2047? | The 2023 roadmap for India-France ties to the centenary of independence: defence co-development, space, nuclear energy, Indo-Pacific. | dimensions
japan | What is the India-Japan partnership called? | Special Strategic and Global Partnership (2014). | dimensions
nuclear | What ended India's nuclear isolation? | The 2008 civil nuclear agreement with the United States and the NSG waiver of September 2008. | value-adds
""",
        CORE="""
¶ India's approach to great powers is **multi-alignment**: maximise gains from each relationship and avoid being drawn into their rivalries. The External Affairs Minister's formulation: engage America, manage China, cultivate Europe, reassure Russia, bring Japan into play.
United States: Largest trading partner in goods and services combined; defence, technology, diaspora.
Russia: Defence inventory, nuclear power (Kudankulam), discounted crude since 2022.
China: Largest source of imports; unresolved border; competition in the neighbourhood and Indian Ocean.
Europe: France as defence and space partner; Germany and the EU for trade, green technology; the UK trade pact.
Japan: Investment, infrastructure, Quad.
""",
        DIM="""
Cooperation | US: defence co-production, critical technology, space | iCET (2023), renamed TRUST in 2025; GE engine deal
Cooperation | Russia: S-400, BrahMos, nuclear plants, energy | Summit-level dialogue; rupee-rouble settlement efforts
Cooperation | France and Europe: Rafale, submarines, Trade and Technology Council | 26 Rafale-Marine jets contracted in 2025
Cooperation | Japan: official development assistance, high-speed rail, supply-chain resilience | 2+2 dialogue since 2019
Friction | US: tariffs, H-1B curbs, pressure over Russian oil, Pakistan policy | Additional tariffs imposed in August 2025
Friction | Russia: closeness to China; payment problems; delayed deliveries | Trade heavily tilted to oil imports
Friction | China: border, trade deficit, export curbs on rare earths, stance on Pakistan | Stand-off 2020-24
India's position | 'This is not an era of war'; sovereignty in energy choices; no alliance commitments | Statement at Samarkand, 2022
""",
        DIMCOLS=IRC,
        VAL="""
Indo-Soviet Treaty | 1971 | Historical base of Russia ties
Strategic partnership with France | 1998 | India's first; held after the nuclear tests
Next Steps in Strategic Partnership (US) | 2004 | Path to the nuclear deal
123 Agreement | 2008 | Civil nuclear cooperation
Wuhan and Mamallapuram informal summits | 2018; 2019 | Leader-level management of China ties
Quad Leaders' Summit | 2021 | Vaccines, technology, maritime awareness
iCET | 2023 | Semiconductors, AI, jet engines
India-EU Trade and Technology Council | 2023 | Second such council for the EU
Kazan meeting | 2024 | First formal Modi-Xi talks in five years, after the patrolling arrangement
""",
        ISS="""
Tariff and visa shocks: Trade coercion from Washington tests a partnership built on strategic convergence.
Russia dilemma: Energy and arms dependence against Western pressure and Moscow's tilt to Beijing.
China asymmetry: Economy five times India's; deficit near $100 billion; leverage in critical inputs.
Two-front concern: China-Pakistan military collaboration.
Europe's rules: Carbon border measure and standards; divergent view of the Ukraine war.
Trust: Each power asks whether India will stand with it in a crisis; India's answer is issue-based.
Technology denial: Export controls and data rules limit transfers.
""",
        WF="""
Done: Defence industrial roadmaps; trade pacts with the UK, EFTA and the EU; disengagement and resumed mechanisms with China; diversified arms and oil sources.
Stated policy: Independent choices guided by national interest; dialogue and diplomacy on Ukraine.
Economic: Trade agreements and supply-chain partnerships to reduce single-country dependence.
Defence: Co-development over purchase; indigenisation to lower dependence on any supplier.
China: Peace on the border as the basis of normal ties; 'three mutuals': respect, sensitivity, interest.
Capacity: Faster growth and technology depth as the foundation of autonomy.
""",
        Q="\"India's ties with the United States and Russia show both the value and the limits of multi-alignment.\" Critically examine. (15 marks)",
        STEPS="""
Intro: multi-alignment; no alliances.
US track: foundational agreements, technology, Quad; convergence on the Indo-Pacific.
Russia track: defence legacy, energy since 2022, summit continuity.
Value: diversified options, bargaining space, autonomy on Ukraine.
Limits: tariffs and secondary-sanction pressure, Russia-China closeness, credibility questions.
Managing it: diversification, indigenisation, clear red lines, economic strength.
Conclusion: multi-alignment works while India is useful to all and dependent on none.
For 10 marks: two points per track, two limits.
""",
        THESIS="Multi-alignment has let India draw technology from one power and energy from another; its limit appears when either demands exclusivity, which only greater self-reliance can withstand.",
        ASK="""
Critically examine: India-US relations; wants convergence and recent friction.
Discuss: relevance of Russia for India; wants defence, energy, geopolitics.
Analyse: India-China relations since 2020; wants border, trade, normalisation steps.
Evaluate: India-EU or India-France partnership; wants trade, defence, technology.
Comment: Quad and India's strategic autonomy; wants what Quad is and is not.
""",
        PRE="pre-sci-ir-india-and-major-powers", ANGLE="Assessment of each relationship; the Prelims note holds agreements, designations and trade figures.",
        CONTESTED="India-US trade dispute; Russia policy; China policy.",
        FIGS="""
p-us-trade | India-US trade arrangement | Interim framework February 2026 (US tariff 18%); interim agreement concluded December 2026 (17%) | 2026-12-15 | 2027-03-31 | Ministry of Commerce and Industry
p-russia | India-Russia annual summit | 23rd summit, New Delhi, 4-5 December 2025; trade target USD 100 billion by 2030 | 2025-12-05 | 2027-03-31 | Ministry of External Affairs
p-china | India-China leader-level contact in 2026 | President Xi Jinping attended the BRICS summit in New Delhi, September 2026 | 2026-09-13 | 2027-03-31 | Ministry of External Affairs
"""))

    n.append(N("ir", "multilateral-relations", "Multilateral relations",
        "India in multilateral and plurilateral groupings",
        "India sits in overlapping groups with different purposes: G20 for economic governance, BRICS and SCO for a multipolar voice, Quad for the Indo-Pacific, BIMSTEC and IORA for the region, plus coalitions it founded.",
        [MEA, "G20 New Delhi Leaders' Declaration (September 2023)", "Kazan Declaration of the XVI BRICS Summit (October 2024)", "Framework Agreement on the establishment of the International Solar Alliance (2015)"],
        R="""
g20 | What were the main outcomes of India's G20 presidency? | A consensus New Delhi Declaration, African Union membership, the DPI framework, Global Biofuels Alliance and the IMEC announcement (September 2023). | dimensions
brics | How has BRICS expanded? | Brazil, Russia, India, China (2009), South Africa (2010); Egypt, Ethiopia, Iran, the UAE and Saudi Arabia were added from 2024 and Indonesia in 2025; a 'partner country' tier was created at Kazan. | dimensions
sco | When did India join the SCO? | Full member in 2017 with Pakistan; India chaired it in 2023. | dimensions
india-led | Name India-initiated global coalitions. | International Solar Alliance (2015), Coalition for Disaster Resilient Infrastructure (2019), Global Biofuels Alliance (2023), International Big Cat Alliance (2023). | dimensions
ipef | What is India's position in IPEF? | Joined the supply-chain, clean-economy and fair-economy pillars; observer in the trade pillar. | dimensions
voice | What are the Voice of Global South Summits? | Virtual summits hosted by India (January and November 2023, August 2024) to gather developing countries' priorities. | value-adds
saarc | Why is SAARC dormant? | The 2016 Islamabad summit was cancelled after the Uri attack; no summit since Kathmandu, 2014. | issues
""",
        CORE="""
¶ **Multilateral** bodies are universal or near-universal and rule-based (UN, WTO). **Plurilateral or minilateral** groups are smaller, issue-based and flexible (Quad, I2U2). India uses both, and membership in rival-seeming groups is deliberate.
Why groups matter: Agenda-setting, coalition for reform, finance (New Development Bank), technology and standards, crisis coordination.
India's method: Consensus-builder between North and South, East and West, as in the 2023 G20 text on Ukraine.
Regional layer: SAARC, BIMSTEC, IORA, Mekong-Ganga Cooperation.
Not a member: RCEP, CPTPP, APEC, NSG (application pending since 2016).
""",
        DIM="""
Cooperation | G20: debt, development banks, digital public infrastructure, climate finance | Presidency 1 December 2022 to 30 November 2023
Cooperation | BRICS: New Development Bank, local-currency trade, Global South voice | NDB set up 2015, headquartered in Shanghai
Cooperation | Quad: maritime domain awareness, critical technology, health, infrastructure | IPMDA launched 2022
Cooperation | SCO: counter-terrorism structure, Central Asia access | RATS at Tashkent
Friction | BRICS expansion and de-dollarisation talk; China's weight | India: no policy to replace the dollar
Friction | SCO: Belt and Road endorsement, Pakistan's presence | India declines to endorse BRI
Friction | Quad: differing views on Russia; summit scheduling affected by India-US trade tension | No security treaty
India's position | Reformed multilateralism; issue-based coalitions; Global South priorities | Stated at each summit
""",
        DIMCOLS=IRC,
        VAL="""
Non-Aligned Movement; G77 | 1961; 1964 | Older Global South platforms
SAARC | 1985 | South Asian regionalism
BIMSTEC | 1997 | Bay of Bengal bridge between South and South-East Asia
IBSA | 2003 | Democracies of three continents
BRICS | 2009 | First summit at Yekaterinburg
East Asia Summit | 2005 | India a founding member
International Solar Alliance | 2015 | First treaty-based body headquartered in India
G20 New Delhi Declaration | 2023 | Consensus under strain
I2U2 | 2022 | India, Israel, UAE, United States: food and energy projects
""",
        ISS="""
Balancing act: Membership of Quad and of BRICS and SCO invites questions from each side.
China factor: Largest economy in BRICS and SCO; shapes agendas.
Regional paralysis: SAARC stalled; BIMSTEC slow; low intra-regional trade.
Trade outsider: Staying out of mega-regional pacts limits integration with Asian supply chains.
Delivery: India-led coalitions need finance and secretariat strength to last.
Great-power retreat: US scepticism of multilateral bodies and tariff unilateralism weaken the G20 and WTO.
Proliferation: Too many summits with overlapping agendas.
""",
        WF="""
Done: G20 presidency outcomes; BIMSTEC charter; ISA and CDRI membership growth; IORA chairmanship.
Stated policy: No bloc politics; BRICS is non-Western, not anti-Western.
Regional: Invest in BIMSTEC projects (connectivity master plan, coastal shipping) and BBIN.
Trade: Selective pacts with high-standard partners in place of RCEP.
Institutions: Fund secretariats and project pipelines of India-led alliances.
Global South: Turn summit inputs into G20 and UN proposals on debt and development finance.
""",
        Q="\"India's simultaneous membership of the Quad and BRICS is not a contradiction but a strategy.\" Examine. (15 marks)",
        STEPS="""
Intro: multi-alignment; nature of each group.
Quad: purpose, deliverables, what it is not (an alliance).
BRICS: purpose, expansion, New Development Bank; India's stance on currency and membership criteria.
Why both: hedge, voice in both conversations, China management inside and outside.
Tensions: Russia, de-dollarisation, China's dominance, partners' expectations.
Test of strategy: ability to shape agendas (G20 2023 as proof).
Conclusion: bridge role is sustainable while India adds value to each.
For 10 marks: one line on each group, two reasons, two tensions.
""",
        THESIS="India joins different groups for different purposes and resists turning any of them into a bloc, which keeps its options open and makes it a bridge between divided camps.",
        ASK="""
Examine: Quad and BRICS in India's strategy; wants purposes and tensions.
Evaluate: India's G20 presidency; wants outcomes and their follow-through.
Discuss: BIMSTEC versus SAARC; wants reasons for the shift and limits.
Critically analyse: SCO's utility for India; wants gains against China-Pakistan presence.
Comment: India-led coalitions such as ISA and CDRI; wants purpose and effectiveness.
""",
        PRE=["pre-sci-ir-plurilateral-and-strategic-groupings", "pre-sci-ir-regional-groupings-and-economic-blocs"], ANGLE="India's strategy across groups; the Prelims notes hold membership, founding dates and summits.",
        FIGS="""
p-brics-2026 | 18th BRICS summit | New Delhi, 12-13 September 2026, under India's chairship; no new members announced | 2026-09-13 | 2027-03-31 | Ministry of External Affairs
p-g20-2026 | G20 presidency for 2026 | United States; Miami summit, 14-15 December 2026, adopted the Doral Declaration; UK presides in 2027 | 2026-12-15 | 2027-03-31 | G20; Ministry of External Affairs
p-iora | IORA chair | India, 2025-27 | 2025-11-01 | 2027-06-01 | Indian Ocean Rim Association
"""))

    n.append(N("ir", "security-challenges-indian-ocean-region", "Security challenges in the Indian Ocean Region",
        "Indian Ocean Region: security challenges and India's response",
        "The Indian Ocean carries most of India's trade and energy; threats range from great-power naval competition and chokepoint disruption to piracy, trafficking and climate. India's answer is SAGAR: capacity, partnerships and presence.",
        ["United Nations Convention on the Law of the Sea (1982)", "Ensuring Secure Seas: Indian Maritime Security Strategy (Integrated Headquarters, Ministry of Defence (Navy), 2015)", "Maritime Anti-Piracy Act, 2022", MEA],
        R="""
trade | How dependent is India on the sea? | About 95% of trade by volume and nearly 70% by value moves by sea; most crude oil imports arrive through the Indian Ocean. | core
choke | Name the main chokepoints of the Indian Ocean. | Strait of Hormuz, Bab-el-Mandeb, Strait of Malacca, Mozambique Channel, and the Sunda and Lombok Straits. | core
sagar | What is SAGAR? | 'Security and Growth for All in the Region', set out in Mauritius in March 2015; extended as MAHASAGAR in 2025. | dimensions
ifc | What is IFC-IOR? | Information Fusion Centre-Indian Ocean Region at Gurugram (2018): shares white-shipping and maritime-security information with partner countries. | dimensions
china | What are China's key footholds in the region? | Military base at Djibouti (2017), 99-year lease of Hambantota (2017), Gwadar port in Pakistan, frequent research-vessel and submarine visits. | dimensions
piracy-law | Which Indian law covers piracy on the high seas? | The Maritime Anti-Piracy Act, 2022, giving effect to UNCLOS. | value-adds
ions | What are IONS and the Colombo Security Conclave? | Indian Ocean Naval Symposium (2008): navies' forum. Colombo Security Conclave: India, Sri Lanka, Maldives, Mauritius, Bangladesh on maritime and security cooperation. | dimensions
""",
        CORE="""
¶ The Indian Ocean is the only ocean named after a country and is ringed by developing littorals. India's central position gives it reach and exposure: a 7,500-kilometre coastline, island territories astride sea lanes and an exclusive economic zone of about two million square kilometres.
Traditional threats: Naval build-up and basing by extra-regional powers; State-backed attacks on shipping.
Non-traditional threats: Piracy, terrorism from the sea (Mumbai, 2008), drug and arms trafficking, illegal fishing, cable sabotage, disasters, sea-level rise.
India's self-description: Preferred security partner and first responder.
Legal base: UNCLOS zones; freedom of navigation.
""",
        DIM="""
Cooperation | Mission-based deployments; coordinated patrols; white-shipping agreements | Continuous naval presence at chokepoints since 2017
Cooperation | Capacity-building for island States: patrol vessels, radars, hydrography | Coastal radar chain in Mauritius, Seychelles, Sri Lanka, Maldives
Cooperation | Regional architecture: IORA, IONS, Colombo Security Conclave, Quad's maritime awareness initiative | IPMDA (2022)
Cooperation | Anti-piracy and humanitarian relief | Rescue of MV Ruen's crew, March 2024; 2004 tsunami response
Friction | China's dual-use ports and research vessels; submarine sales to neighbours | Hambantota dockings disputed
Friction | Red Sea and Hormuz crises raise freight and insurance costs | Attacks on shipping since late 2023
Friction | Basing and island projects face local politics | Assumption Island (Seychelles) stalled; Agalega airstrip opened 2024
India's position | Free, open, inclusive Indo-Pacific; respect for UNCLOS; ASEAN centrality | Shangri-La Dialogue speech, 2018
""",
        DIMCOLS=IRC,
        VAL="""
Andaman and Nicobar Command | 2001 | India's first tri-service command, near Malacca
Indian Ocean Naval Symposium | 2008 | Naval cooperation forum
Coastal security overhaul | 2009 | After 26/11: Navy made responsible for overall maritime security
SAGAR | 2015 | Policy doctrine
Indian Maritime Security Strategy | 2015 | 'Ensuring Secure Seas'
IFC-IOR | 2018 | Information sharing hub
Indo-Pacific Oceans Initiative | 2019 | Seven pillars, open to partners
Maritime Anti-Piracy Act | 2022 | Domestic law for high-seas piracy
INS Jatayu, Minicoy | 2024 | New naval base in Lakshadweep
""",
        ISS="""
Capability gap: Fleet size and submarine numbers lag stated goals; China's navy is the world's largest by ships.
Island States' hedging: Sri Lanka and Maldives balance India and China.
Chokepoint exposure: Energy and container trade depend on Hormuz, Bab-el-Mandeb and Malacca.
Grey-zone activity: Survey ships, fishing militias and seabed mapping below the threshold of conflict.
Coordination: Many agencies share coastal security; fishermen's identification still patchy.
Undersea infrastructure: Data cables and pipelines are vulnerable.
Climate: Cyclones, erosion and sea-level rise threaten island partners and India's own coast.
Diego Garcia and Chagos: Sovereignty change and the base's future affect the balance.
""",
        WF="""
Done: Mission-based deployments; logistics agreements with the US, France, Australia, Japan and others; access to Duqm and Sabang; island development in the Andamans and Lakshadweep.
Maritime Security Strategy: Shape a favourable environment; build maritime domain awareness.
Naval plan: Indigenous carriers, submarines and patrol aircraft; target of a larger fleet by 2035.
Regional: Strengthen IORA and the Colombo Security Conclave secretariat; HADR readiness.
Blue economy: Deep Ocean Mission; fisheries and port-led development with partners.
Law: Uphold UNCLOS; support capacity of small States to police their zones.
""",
        Q="\"The Indian Ocean is central to India's security and prosperity, yet it is increasingly contested.\" Examine the challenges and India's response. (15 marks)",
        STEPS="""
Intro: trade and energy dependence; geography.
Traditional challenges: China's bases and presence, militarisation, chokepoint coercion.
Non-traditional challenges: piracy, trafficking, illegal fishing, climate, cables.
India's response: SAGAR and MAHASAGAR, mission-based deployments, IFC-IOR, capacity-building, regional forums, partnerships.
Gaps: fleet strength, delivery to island States, coordination.
Way forward: capability, information sharing, blue-economy partnerships.
Conclusion: security through presence and partnership.
For 10 marks: two challenges of each kind, three responses.
""",
        THESIS="India cannot secure the Indian Ocean alone or leave it to others; its strategy is to be the partner of first choice for littoral States while building the navy that role requires.",
        ASK="""
Examine: security challenges in the Indian Ocean; wants traditional and non-traditional.
Discuss: SAGAR as a maritime doctrine; wants elements and implementation.
Critically analyse: China's presence in the Indian Ocean; wants facilities and India's counter-measures.
Evaluate: India as net security provider; wants instances and capacity limits.
Comment: importance of the Andaman and Nicobar Islands; wants geography and development plans.
""",
        PRE="pre-sci-ir-international-maritime-and-polar-governance", ANGLE="Threats and India's maritime strategy; the Prelims note holds UNCLOS zones and governance bodies.",
        FIGS="""
p-chagos | UK-Mauritius treaty on the Chagos Archipelago | Signed 22 May 2025 with a 99-year lease of Diego Garcia; ratification stalled in 2026 | 2026-06-30 | 2027-03-31 | Ministry of External Affairs
"""))
    visual("gs2-ir-security-challenges-indian-ocean-region", "dimensions", "map", "Indian Ocean with the Strait of Hormuz, Bab-el-Mandeb, Strait of Malacca, Mozambique Channel, Sunda and Lombok Straits; ports at Gwadar, Hambantota, Djibouti, Chabahar, Duqm, Sabang; Diego Garcia, Agalega, Andaman and Nicobar Islands and Lakshadweep marked", "Survey of India and National Hydrographic Office base map; Indian Navy maritime security strategy document", "Chokepoints and footholds that structure Indian Ocean security answers.")
    return n
