"""QRE-ENG-REF-RC builder (EN-REF-1): Reading Comprehension — 7 microtopics × 40 (16 · 16 · 8).

56 original passages of 250–450 words, 5 questions each. Each question is tagged to its own RC-skill
microtopic and the five share a ``stimulus_group`` (family = the passage, ENR-c / ENR-d). Passage p
leaves out skills p mod 7 and (p + 3) mod 7, so every skill appears exactly 40 times. Within a skill,
appearances 1–16 are band 1 (L1 ×8, L2 ×8), 17–32 band 2 (L2 ×8, L3 ×8), 33–40 band 3 (L3 ×4, L4 ×4;
L4 only inside these sets). Vocabulary questions carry ``target=`` so novelty rule (iv) applies.

Calibrated (pattern / difficulty only) against the coaching reference set; every passage is original.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from enref_common import EnBatch  # noqa: E402

X = EnBatch("RC")

SKILLS = ["MI", "ED", "IN", "TA", "AE", "PS", "VC"]
SLUG = {
    "MI": "eng-main-idea-and-central-theme-59263450",
    "ED": "eng-explicit-detail-retrieval-5825931a",
    "IN": "eng-inference-and-implied-meaning-a005bcd3",
    "TA": "eng-author-tone-attitude-and-purpose-87729e1a",
    "AE": "eng-argument-evaluation-in-a-passage-3f8c21ba",
    "PS": "eng-passage-based-synonym-and-antonym-b6b1d1e6",
    "VC": "eng-vocabulary-from-context-within-a-passage-b55df114",
}
RULE = {
    "MI": ("The main idea covers the whole passage; a title must fit every paragraph, not one detail", "An option true of one paragraph only, or one more extreme than the passage."),
    "ED": ("Locate the sentence that answers the question; the right option restates it", "An option that is true in general or plausible, but not what the passage says."),
    "IN": ("An inference must follow from what the passage states, without outside assumptions", "An option that goes beyond the passage or contradicts it."),
    "TA": ("Judge tone from word choice and from how the author weighs both sides", "An extreme label (hostile, ecstatic) where the author is measured."),
    "AE": ("Identify the claim and its support; a strengthener adds support, a weakener breaks the link", "An option that is relevant to the topic but not to the specific claim."),
    "PS": ("Read the word in its sentence first, then find the option with the same (or opposite) sense there", "The dictionary sense of the word that does not fit the passage."),
    "VC": ("Replace the word with each option in the sentence; keep the one that preserves the meaning", "A common meaning of the word that does not fit this context."),
}
LEAD = "Read the passage and answer the question that follows."
PASSAGES = []


def q(stem, key, wrongs, why, target=None):
    return (stem, key, wrongs, why, target)


def P(text, **qs):
    PASSAGES.append((text, qs))


SAME = "Which word is most nearly the SAME in meaning to '{}' as used in the passage?"
OPP = "Which word is most nearly OPPOSITE in meaning to '{}' as used in the passage?"
MEANS = "As used in the passage, '{}' most nearly means"

# ─────────────── P1 (ED IN AE PS VC) ───────────────
P("For most of the last century, farmers in the northern plains drew water from shallow wells that refilled every "
  "monsoon. The arrival of cheap electric pumps changed that balance. Because power for farms was supplied free or at a "
  "nominal rate, a farmer paid almost nothing for each extra hour of pumping, and the water table began to fall. In some "
  "districts it now drops by close to a metre a year, and wells that once struck water at thirty feet must be sunk to "
  "three hundred.\n\nThe usual response has been to drill deeper. This works for a season or two, but each new borewell "
  "is more expensive than the last, and small farmers, who cannot afford the deeper rigs, are the first to lose access. "
  "Many end up buying water from wealthier neighbours, which adds a new cost to an already thin margin.\n\nEconomists "
  "argue that the root of the problem is the price signal. When water and the power to lift it are free, there is no "
  "reason to save either. They propose metering electricity for farms and paying farmers a fixed cash amount in return, "
  "so that a farmer who pumps less can keep the difference. Pilot schemes along these lines have reported falls in "
  "pumping without any loss of yield, largely because farmers stopped running pumps out of habit and repaired leaking "
  "channels.\n\nCritics reply that metering is politically difficult and that farmers distrust promises of compensation, "
  "having seen earlier schemes withdrawn. Both sides agree, however, that the present path cannot last. An aquifer that "
  "took thousands of years to fill can be emptied in a few decades, and once the deeper layers are exhausted, no amount "
  "of drilling will bring the water back.",
  ED=q("According to the passage, why did the water table begin to fall?",
       "Farmers paid almost nothing for each extra hour of pumping.",
       [("The monsoon rains failed for several years in a row.", "the passage never mentions failed rains"),
        ("Wealthy farmers began selling water to their neighbours.", "this is a later consequence, not the cause"),
        ("Leaking channels wasted most of the water that was pumped.", "leaks are mentioned only as something repaired in the pilots")],
       "The first paragraph links free power to the falling water table."),
  IN=q("It can be inferred from the passage that small farmers suffer more than large ones because they",
       "cannot keep up with the rising cost of deeper borewells",
       [("use far more water per acre than the large farmers do", "the passage says nothing about water use per acre"),
        ("refuse to take part in any of the metering schemes", "the passage does not say this"),
        ("grow only those crops that need no irrigation at all", "they buy water, so they do irrigate")],
       "Each borewell is dearer than the last, and small farmers 'cannot afford the deeper rigs'."),
  AE=q("Which of the following, if true, would most strengthen the economists' proposal?",
       "Farmers in the pilot areas were still pumping less after five years.",
       [("Many farmers say they would not trust a promise of compensation.", "this supports the critics"),
        ("Deeper borewells can reach water for another two seasons.", "this does not bear on metering"),
        ("Most farmers in the region grow two crops in a single year.", "this is irrelevant to the proposal")],
       "Lasting savings show the price signal works beyond a short trial."),
  PS=q(OPP.format("nominal"), "Substantial",
       [("Token", "a synonym of 'nominal'"), ("Small", "a synonym of 'nominal'"), ("Symbolic", "close to 'nominal'")],
       "nominal (rate) = very small; its opposite is substantial.", target="nominal"),
  VC=q(MEANS.format("thin") + " (in 'an already thin margin')", "Meagre",
       [("Narrow in width", "a physical sense that does not fit a margin of profit"), ("Diluted", "used of liquids"), ("Lightly built", "used of people")],
       "A thin margin is a small profit.", target="thin"),
  )

# ─────────────── P2 (MI IN TA PS VC) ───────────────
P("In many Indian towns, the public library was once a quiet room of locked glass cases, where a clerk guarded books "
  "that few people were allowed to touch. Over the past decade, a number of these libraries have quietly reinvented "
  "themselves. In one district in Kerala, the reading room now opens at six in the morning so that labourers can read "
  "the newspaper before work. In a Maharashtra town, the library lends board games, runs coding classes for "
  "schoolchildren and hosts a weekly session where retired teachers help students fill in scholarship forms.\n\nThese "
  "changes have not come from large budgets. Most were started by librarians who noticed that the old model was "
  "failing. Membership had fallen year after year, and the young saw the library as a place for exams, not for "
  "pleasure. Rather than wait for new buildings or grants, the librarians opened the shelves, let readers browse freely "
  "and invited local groups to use the space.\n\nThe results are striking. Visitor numbers in several of these "
  "libraries have doubled, and children who first came for the games often stay to borrow books. A library, it turns "
  "out, need not compete with the phone on its own terms. It succeeds when it offers what a screen cannot: a calm place "
  "to sit, the company of neighbours and the help of a person who knows where to look.\n\nNone of this means that the "
  "problems are solved. Many libraries still lack trained staff, and funding remains uncertain. But the experiments "
  "show that the decline of the public library is not inevitable. With imagination and very modest resources, an "
  "institution many had written off can become the most lively room in town.",
  MI=q("What is the passage mainly about?",
       "How some public libraries revived by becoming community hubs",
       [("Why libraries cannot survive without large new budgets", "the passage says the changes came without large budgets"),
        ("How mobile phones made public libraries unnecessary", "the passage argues the opposite"),
        ("Why retired teachers now run most public libraries", "a distorted detail, not the main idea")],
       "Every paragraph concerns how libraries reinvented themselves and what that shows."),
  IN=q("It can be inferred that the librarians mentioned in the passage",
       "did not wait for official support before making changes",
       [("were ordered by the state government to modernise", "the passage says they acted on their own"),
        ("opposed letting readers browse the shelves freely", "they opened the shelves"),
        ("had trained in large libraries in the big cities", "nothing is said about their training")],
       "'Rather than wait for new buildings or grants, the librarians opened the shelves …'."),
  TA=q("The author's attitude towards the library experiments is best described as",
       "appreciative but realistic",
       [("dismissive and scornful", "the author calls the results striking"), ("openly hostile", "the author praises the experiments"), ("blindly enthusiastic", "the author notes that problems remain")],
       "Praise in paragraph three, caution in paragraph four."),
  PS=q(SAME.format("striking"), "Remarkable",
       [("Aggressive", "the 'hitting' sense does not fit results"), ("Hitting", "the literal sense does not fit"), ("Ordinary", "an antonym")],
       "striking results = remarkable results.", target="striking"),
  VC=q(MEANS.format("written off"), "given up as a failure",
       [("recorded in writing", "a literal reading"), ("removed from the accounts as a debt", "an accounting sense that does not fit an institution here"), ("described in a book", "a literal reading")],
       "An institution 'written off' is one people had given up on.", target="written off"),
  )

# ─────────────── P3 (MI ED TA AE VC) ───────────────
P("Millets were once the staple grain of much of rural India. Jowar, bajra and ragi grew on dry land that could not "
  "support rice or wheat, and they formed the base of meals in large parts of the Deccan and the west. During the Green "
  "Revolution, however, government support flowed mainly to rice and wheat. High-yielding seeds, assured purchase at "
  "fixed prices and cheap grain through ration shops made the two crops more profitable to grow and easier to buy. "
  "Millets slowly retreated to the margins, eaten mainly by the poor and often looked down upon as coarse food.\n\nIn "
  "recent years the tide has begun to turn. Nutritionists point out that millets are rich in fibre, iron and calcium and "
  "release their sugar slowly, which matters in a country with rising rates of diabetes. Agronomists add that they need "
  "far less water than rice and can survive erratic rainfall, an advantage as the climate grows less predictable. "
  "Several states now buy millets at a minimum price and include them in school meals and ration supplies.\n\nYet a "
  "revival on paper is not the same as a revival on the plate. Urban consumers who have grown up on polished rice and "
  "refined flour often find millet dishes heavy or unfamiliar, and processing millets is more laborious. Unless the "
  "grain becomes convenient to cook and pleasant to eat, the gains in the fields may not last. The early signs, from "
  "millet noodles to ready-to-cook mixes, suggest that food companies have seen the opportunity. Whether these products "
  "reach beyond health-conscious buyers in the cities is the question that will decide the millet's future.",
  MI=q("Which of the following would be the most suitable title for the passage?",
       "The Millet's Return: Promise and Obstacles",
       [("How the Green Revolution Ended Hunger", "the Green Revolution is background only"),
        ("Why Rice Is Healthier than Millets", "the passage argues the reverse"),
        ("The Decline of Indian Agriculture", "the passage is about one grain's revival")],
       "The passage traces the decline, revival and remaining hurdles of millets."),
  ED=q("According to the passage, which of the following helped rice and wheat displace millets?",
       "Assured purchase of rice and wheat at fixed prices",
       [("A sharp fall in rainfall across the Deccan", "not mentioned"),
        ("A ban on selling millets through ration shops", "not mentioned"),
        ("The high price of millet seeds for farmers", "not mentioned")],
       "Paragraph one lists high-yielding seeds, assured purchase and cheap ration grain."),
  TA=q("The tone of the last paragraph is best described as",
       "cautiously hopeful",
       [("deeply pessimistic", "it notes encouraging early signs"), ("openly sarcastic", "there is no mockery"), ("wholly celebratory", "it stresses that the outcome is uncertain")],
       "It names obstacles yet sees 'early signs' of progress."),
  AE=q("Which of the following, if true, would most weaken the author's doubt that the millet revival will last?",
       "Ready-to-cook millet products are selling fastest in small towns.",
       [("Many urban consumers still find millet dishes heavy to eat.", "this supports the doubt"),
        ("Millets need much less water to grow than rice does.", "this concerns farming, not eating"),
        ("Processing millets takes more labour than processing rice.", "this supports the doubt")],
       "The doubt is whether demand reaches beyond health-conscious city buyers; wider sales answer it."),
  VC=q(MEANS.format("margins"), "The fringes",
       [("Profits on sales", "a business sense that does not fit"), ("Blank edges of a page", "a literal sense"), ("Differences in votes", "an election sense")],
       "Millets 'retreated to the margins' = moved to the fringes of the diet.", target="margins"),
  )

# ─────────────── P4 (MI ED IN AE PS) ───────────────
P("Most of us think of light at night as harmless, even comforting. Street lamps make roads safer and lit shop fronts "
  "make cities feel alive. Yet biologists increasingly regard artificial light as a pollutant, one whose effects reach "
  "far beyond the stars it hides from view.\n\nMany creatures rely on darkness. Moths and other night-flying insects "
  "navigate by the moon and are drawn into the glare of lamps, where they circle until they die of exhaustion or are "
  "eaten. Since these insects pollinate plants and feed birds and bats, their loss ripples through the food chain. "
  "Migratory birds, which travel at night and use the stars to find their way, can be confused by brightly lit towers "
  "and collide with them in large numbers. Turtle hatchlings on beaches crawl towards the brightest horizon, which once "
  "meant the sea; near a lit promenade, it now means the road.\n\nHumans are not spared either. Our bodies keep time "
  "using the daily cycle of light and dark, and bright light late in the evening suppresses melatonin, a hormone that "
  "helps us sleep. Studies have linked long exposure to light at night with poor sleep and, more tentatively, with other "
  "health problems.\n\nThe encouraging news is that light pollution is among the easiest forms of pollution to reduce. "
  "Unlike smoke or plastic, it disappears the moment the switch is turned off. Shielding lamps so that they point "
  "downwards, using warmer colours and dimming lights after midnight can cut the damage sharply without making streets "
  "unsafe. A few towns have already done so and saved money on electricity in the process.",
  MI=q("Which of the following best states the central idea of the passage?",
       "Artificial light at night harms wildlife and people, but it is easy to reduce.",
       [("Street lamps should be removed altogether to protect migrating birds.", "too extreme; the passage proposes shielding and dimming"),
        ("Light pollution is far more dangerous to health than smoke or plastic.", "the passage compares how easy they are to reduce, not their danger"),
        ("Melatonin is the main reason why people in cities sleep badly.", "a detail, and a distorted one")],
       "Harm (paragraphs 2–3) plus easy remedies (paragraph 4)."),
  ED=q("According to the passage, turtle hatchlings crawl towards",
       "the brightest horizon",
       [("the sound of the waves", "not mentioned"), ("the darkest part of the beach", "the opposite"), ("the warmest patch of sand", "not mentioned")],
       "'crawl towards the brightest horizon'."),
  IN=q("It can be inferred from the passage that a sharp fall in moth numbers would most likely",
       "reduce the food available to some birds and bats",
       [("increase the pollination of wild plants nearby", "moths pollinate, so pollination would fall"),
        ("make street lamps shine more brightly", "unrelated"),
        ("help migratory birds find their way", "unrelated")],
       "Moths 'feed birds and bats'."),
  AE=q("The author's claim that light pollution is among the easiest pollution to reduce rests mainly on the point that",
       "its effects stop as soon as the light is switched off",
       [("it costs far less to measure than smoke or dust does", "not stated"),
        ("most people do not notice it at all", "not offered as support"),
        ("very few animals are harmed by it", "contradicts the passage")],
       "'it disappears the moment the switch is turned off'."),
  PS=q(OPP.format("tentatively"), "Confidently",
       [("Hesitantly", "a synonym"), ("Cautiously", "a synonym"), ("Provisionally", "close to the word")],
       "more tentatively = with less certainty; opposite: confidently.", target="tentatively"),
  )

# ─────────────── P5 (ED IN TA PS VC) ───────────────
P("Ten years ago, a weaver in Varanasi could expect his son to join him at the loom by the age of fourteen. Today, in "
  "many weaving families, the loom stands idle after the father retires. The young people have gone to work in shops, "
  "call centres and construction sites, where the pay is steadier and the work less exhausting.\n\nThe reasons are not "
  "hard to find. A silk saree of fine quality can take a weaver two or three weeks to complete, yet the price he "
  "receives from the trader who supplies the yarn is often barely enough to cover a month's household expenses. Power "
  "looms produce cheaper imitations in a fraction of the time, and buyers who cannot tell the difference see no reason "
  "to pay more for the real thing. Every year a few more families sell their looms for scrap.\n\nSome designers and "
  "cooperatives are trying to change this. They sell directly to customers through exhibitions and websites, cutting "
  "out several middlemen, and they attach labels that tell the buyer who wove the piece and how long it took. Where this "
  "has been done, weavers' incomes have risen noticeably, and a few young people have returned to the craft.\n\nThese "
  "efforts are welcome, but they remain small beside the scale of the problem. A label means little if the buyer cannot "
  "verify it, and many imitations already carry false claims of being handwoven. Without a reliable system of "
  "certification and a public willing to pay for the difference, knowledge built up over centuries may vanish within a "
  "generation, not because anyone decided to abandon it but because no one could afford to keep it.",
  ED=q("According to the passage, why do many buyers refuse to pay more for handwoven sarees?",
       "They cannot tell them apart from power-loom imitations.",
       [("They prefer the brighter colours of power-loom sarees.", "not stated"),
        ("Handwoven sarees wear out more quickly.", "not stated"),
        ("Handwoven sarees are sold only at exhibitions.", "not stated")],
       "'buyers who cannot tell the difference see no reason to pay more'."),
  IN=q("It can be inferred that cutting out middlemen",
       "lets weavers keep a larger share of the price",
       [("makes sarees cheaper to produce on the loom", "production cost is not discussed"),
        ("shortens the time needed to weave a saree", "weaving time is not affected"),
        ("solves the problem of false handwoven labels", "the last paragraph says that problem remains")],
       "Direct sales raised weavers' incomes."),
  TA=q("The author's tone in the final paragraph is best described as",
       "concerned",
       [("indifferent", "the author fears the loss of the craft"), ("jubilant", "the paragraph warns of loss"), ("mocking", "there is no ridicule")],
       "It warns the craft may vanish within a generation."),
  PS=q(SAME.format("verify"), "Confirm",
       [("Invent", "unrelated"), ("Doubt", "close to the opposite"), ("Ignore", "unrelated")],
       "verify a label = confirm that it is true.", target="verify"),
  VC=q(MEANS.format("idle"), "Unused",
       [("Lazy", "used of people, not looms"), ("Pointless", "as in 'idle talk'; does not fit"), ("Unemployed", "used of people")],
       "A loom that 'stands idle' is not being used.", target="idle"),
  )

# ─────────────── P6 (MI IN TA AE VC) ───────────────
P("In the last few years, a number of companies around the world have experimented with a four-day working week, "
  "keeping pay the same while cutting hours by a fifth. The results reported by many of these firms have been "
  "surprisingly positive. Output held steady or even rose, staff took fewer sick days, and fewer people resigned. "
  "Managers found that meetings shrank and that employees, knowing they had less time, wasted less of it.\n\nSupporters "
  "see in these trials the start of a broader change. Just as the six-day week gave way to the five-day week in the last "
  "century, they argue, the five-day week may now be giving way to something shorter. Rising productivity, they say, "
  "should be shared not only through higher wages but also through more free time.\n\nSceptics urge caution. The firms "
  "that volunteered for the trials were mostly offices in software, marketing and similar fields, where work can be "
  "reorganised fairly easily and output is hard to measure precisely. A hospital, a bus depot or a factory cannot simply "
  "close one day a week, and hiring extra staff to cover the gap would raise costs. Some sceptics also suspect that "
  "employees in the trials worked harder simply because they knew they were being watched and wanted the experiment to "
  "succeed.\n\nBoth sides make fair points. The trials show that, in some kinds of work, long hours are not the same as "
  "productive hours. They do not yet show that a shorter week can work everywhere. The sensible course may be to let "
  "sectors that can adopt it do so, and to study carefully what happens before extending it further.",
  MI=q("The passage is mainly concerned with",
       "the promise and the limits of four-day week trials",
       [("the failure of the four-day week in most firms", "the results were positive"),
        ("the case for an immediate four-day week everywhere", "the author advises caution"),
        ("the gains made by hospitals and factories", "they were not in the trials")],
       "Positive trials, fair doubts, and a measured conclusion."),
  IN=q("It can be inferred that the sceptics think the trial results may be",
       "skewed by the kind of firms that took part",
       [("too negative about the shorter week", "the sceptics doubt the positive results"),
        ("drawn mainly from hospitals and factories", "the trials were in offices"),
        ("deliberately invented by the managers", "no one alleges fraud")],
       "Volunteers were mostly offices where work is easy to reorganise."),
  TA=q("The author's attitude towards the four-day week is best described as",
       "balanced and measured",
       [("strongly opposed", "the author grants the trials' success"), ("uncritically enthusiastic", "the author stresses limits"), ("completely indifferent", "the author recommends a course of action")],
       "'Both sides make fair points.'"),
  AE=q("Which of the following, if true, would most strengthen the sceptics' suspicion that staff worked harder because they were watched?",
       "Output fell in trial firms once researchers stopped monitoring them.",
       [("Most of the firms that volunteered for the trials were software and marketing offices.", "this supports a different doubt"),
        ("Staff in the trial firms took fewer sick days than staff in comparable firms.", "this does not bear on being watched"),
        ("Meetings in the trial firms became shorter and were attended by fewer people.", "this does not bear on being watched")],
       "If output drops when observation ends, observation, not the shorter week, drove it."),
  VC=q(MEANS.format("gave way to"), "Was replaced by",
       [("Collapsed under", "a physical sense that does not fit"), ("Made room for traffic", "a road sense"), ("Surrendered to an enemy", "a military sense")],
       "The six-day week was replaced by the five-day week.", target="gave way to"),
  )

# ─────────────── P7 (MI ED TA AE PS) ───────────────
P("For centuries, stepwells were among the most important buildings in the dry regions of western India. These deep, "
  "stone-lined wells, reached by long flights of steps, stored rainwater and groundwater for the hot months. Many were "
  "richly carved, and they served as cool meeting places as well as sources of water. When piped water arrived in the "
  "last century, most stepwells were abandoned. Some were filled with rubbish; others were simply forgotten behind new "
  "buildings.\n\nIn recent years, several cities have begun to restore them. Volunteers and municipal workers have "
  "removed tonnes of waste, repaired broken steps and cleared the channels that once fed rainwater into the wells. In a "
  "few cases the results have exceeded expectations. Wells that had been dry for decades now hold water through much of "
  "the summer, and the water table in the surrounding neighbourhood has risen.\n\nThe restorations have also revived "
  "public interest in the heritage. Schools bring children to see the wells, and some host music performances on the "
  "steps. For residents who had walked past without a second glance, the wells have become a source of local "
  "pride.\n\nRestoration alone, however, is not enough. A stepwell fills only if rain can reach it, and in neighbourhoods "
  "where every surface has been paved, the water runs off into drains instead of soaking into the ground. Without "
  "protecting the catchment around each well, even a beautifully repaired structure may stand empty. The lesson of the "
  "stepwells is that old solutions can still work, but only if the conditions that made them work are restored as well.",
  MI=q("Which of the following would be the most suitable title for the passage?",
       "Reviving Stepwells: Heritage That Still Holds Water",
       [("Why Piped Water Failed in the Cities of Western India", "piped water is mentioned only as a cause of neglect"),
        ("The Architecture of Ancient Temples", "the passage is about wells"),
        ("Paving Cities to Prevent Floods", "paving is presented as a problem")],
       "Restoration, its benefits and its conditions."),
  ED=q("According to the passage, which of the following happened after some stepwells were restored?",
       "The water table in nearby areas rose.",
       [("Piped water supply to the city was stopped.", "not stated"),
        ("The wells were turned into museums.", "not stated"),
        ("Rubbish was dumped in them once again.", "not stated")],
       "'the water table in the surrounding neighbourhood has risen'."),
  TA=q("The author's attitude towards stepwell restoration is best described as",
       "supportive but aware of its limits",
       [("dismissive of its value", "the author reports real benefits"), ("nostalgic and uncritical", "the author points out a limitation"), ("hostile to modern water supply", "no hostility is shown")],
       "Praise, then 'Restoration alone, however, is not enough'."),
  AE=q("The author's claim that 'restoration alone is not enough' is supported mainly by the point that",
       "paved surfaces stop rain from reaching the wells",
       [("piped water costs less than well water", "not stated"),
        ("schools rarely bring children to the wells", "contradicts the passage"),
        ("the carvings on the wells are fragile", "not stated")],
       "A well fills only if rain can soak into its catchment."),
  PS=q(SAME.format("abandoned"), "Deserted",
       [("Restored", "the opposite"), ("Decorated", "unrelated"), ("Occupied", "the opposite")],
       "abandoned = deserted.", target="abandoned"),
  )

# ─────────────── P8 (ED IN AE PS VC) ───────────────
P("Across India, millions of farmers still lift water with diesel pumps. Diesel is expensive, its price swings with the "
  "world oil market, and a pump that breaks down in the middle of the sowing season can ruin a crop. Solar pumps offer an "
  "obvious alternative. Once installed, they run on free sunlight, need little maintenance and produce no smoke.\n\nThe "
  "difficulty has always been the upfront cost. A solar pump can cost several times as much as a diesel one, a sum far "
  "beyond the reach of a small farmer. Governments have therefore offered large subsidies, sometimes covering most of the "
  "price, and the number of solar pumps has grown quickly as a result.\n\nThis success has raised a new worry. Because a "
  "solar pump costs almost nothing to run, a farmer has every reason to keep it going all day, even when the field does "
  "not need more water. In regions where groundwater is already scarce, cheap solar power could speed up the very "
  "depletion that free electricity caused in the past.\n\nOne answer being tried in some villages is to connect solar "
  "pumps to the electricity grid. When the farmer does not need to irrigate, the pump's panels feed power into the grid, "
  "and the farmer is paid for every unit sold. Water left in the ground then becomes a source of income rather than a "
  "waste. Early results suggest that farmers respond to this offer and pump less, though the scheme depends on "
  "electricity companies paying on time, which has not always happened.\n\nThe lesson is that clean energy alone does not "
  "guarantee sensible use of water. The incentives around it matter just as much.",
  ED=q("According to the passage, why have solar pumps spread quickly?",
       "Governments have paid a large share of their cost.",
       [("Diesel pumps have been banned in many states.", "not stated"),
        ("Solar pumps are cheaper to buy than diesel pumps.", "they cost several times more"),
        ("Electricity companies give them to farmers free.", "not stated")],
       "'Governments have therefore offered large subsidies … and the number of solar pumps has grown quickly'."),
  IN=q("It can be inferred that, without a grid connection, a farmer with a solar pump",
       "has little reason to limit how long the pump runs",
       [("will pay more for power than a diesel user does", "solar power costs almost nothing to run"),
        ("will be unable to irrigate during the sowing season", "nothing suggests this"),
        ("must sell the panels' power to the local company", "selling needs a grid connection")],
       "'a farmer has every reason to keep it going all day'."),
  AE=q("Which of the following, if true, would most weaken the claim that a grid connection makes farmers pump less?",
       "Connected farmers pumped as much as before because payments were often delayed.",
       [("Solar panels produce less power on cloudy days than on clear ones in summer.", "this does not bear on pumping choices"),
        ("Diesel prices rose sharply in the same year that the scheme was introduced.", "this concerns diesel users"),
        ("Many villages in the region still have no connection to the electricity grid.", "this concerns unconnected farmers")],
       "If connected farmers did not cut pumping, the claim fails."),
  PS=q(SAME.format("scarce"), "Limited",
       [("Plentiful", "the opposite"), ("Polluted", "unrelated"), ("Expensive", "unrelated")],
       "scarce groundwater = limited groundwater.", target="scarce"),
  VC=q(MEANS.format("swings") + " (in 'its price swings with the world oil market')", "Changes up and down",
       [("Moves to and fro on a seat", "a literal sense"), ("Hits out with a weapon", "a literal sense"), ("Dances to music", "a different sense")],
       "The price fluctuates with the oil market.", target="swings"),
  )

# ─────────────── P9 (MI IN TA PS VC) ───────────────
P("When heavy rain floods the streets of an Indian city, the usual explanation is that the drains could not cope. That "
  "is true, but it is only part of the story. Many of our cities were once dotted with lakes and tanks, linked by "
  "channels that carried excess water from one to the next and finally out of the city. Over the past fifty years, large "
  "numbers of these water bodies have been filled in and built upon. Housing colonies, bus stands and even government "
  "offices now stand on what were once lake beds.\n\nThe consequences are predictable. Rainwater that once spread into a "
  "lake now has nowhere to go but the roads. Channels that connected the lakes have been narrowed or covered, so water "
  "cannot move from one basin to another. When a downpour arrives, the low-lying neighbourhoods built on old lake beds are "
  "the first to flood, and they flood most deeply.\n\nEngineers can, of course, build bigger drains, and cities spend "
  "heavily on doing so every year. But drains only move water faster to somewhere else, often flooding the next "
  "neighbourhood downstream. A city that restores its lakes gains storage that no drain can provide, along with cooler "
  "air, groundwater recharge and open space.\n\nRestoring lakes is not easy. Encroachments are hard to remove, and "
  "families who bought homes in good faith cannot simply be evicted. Yet some cities have made a start by protecting the "
  "lakes that remain, clearing the channels between them and refusing new construction in flood-prone areas. It is slow "
  "and unglamorous work, but it treats the cause of urban flooding rather than its symptoms.",
  MI=q("Which title best suits the passage?",
       "Lost Lakes and the Flooded City",
       [("How Bigger Drains Can End Floods", "the passage says drains only move water elsewhere"),
        ("The Rising Cost of Urban Housing", "housing is incidental"),
        ("Why Monsoon Rains Are Growing Heavier", "rainfall trends are not discussed")],
       "The passage blames lost lakes for urban floods and urges their restoration."),
  IN=q("It can be inferred that the author regards bigger drains as",
       "a partial measure that may shift the problem elsewhere",
       [("the most effective long-term answer to city floods", "the author prefers restoring lakes"),
        ("a waste of money that should be stopped at once", "the author does not call for stopping them"),
        ("the only option once lakes have been built over", "the author describes other steps")],
       "'drains only move water faster to somewhere else'."),
  TA=q("The author's tone in the last paragraph is best described as",
       "pragmatic and quietly hopeful",
       [("angry and openly accusatory", "no one is blamed angrily"), ("resigned and despairing", "the author notes that some cities have made a start"), ("light-hearted and playful", "the tone is serious")],
       "It admits difficulty yet reports progress."),
  PS=q(OPP.format("excess"), "Shortfall",
       [("Surplus", "a synonym"), ("Overflow", "close to a synonym"), ("Extra", "a synonym")],
       "excess water = surplus; opposite: shortfall.", target="excess"),
  VC=q(MEANS.format("in good faith"), "Honestly",
       [("Out of religious belief", "a literal reading of 'faith'"), ("On a loan from a bank", "unrelated"), ("With a written guarantee", "unrelated")],
       "They bought honestly, not knowing of the encroachment.", target="in good faith"),
  )

# ─────────────── P10 (MI ED TA AE VC) ───────────────
P("Research from many countries suggests that children learn best when they are first taught in the language they speak "
  "at home. A child who understands the teacher can concentrate on the idea being taught, rather than on decoding "
  "unfamiliar words. Children taught in their mother tongue in the early years tend to read sooner, and the reading "
  "skills they gain carry over when they later learn a second language.\n\nYet in many parts of India, parents are eager "
  "to send even very young children to English-medium schools. Their reasoning is understandable. English is the language "
  "of higher education, of well-paid jobs and of social status, and parents who did not have the chance to learn it want "
  "their children to have it. For them, the research on mother-tongue teaching can sound like an argument for keeping "
  "their children out of the race.\n\nThe two positions are less opposed than they seem. Mother-tongue teaching in the "
  "early years does not mean neglecting English. In well-designed programmes, children learn to read and write first in "
  "their home language and then add English step by step, often becoming more fluent in it than children who were "
  "plunged into English from the start and understood little of what was said in class.\n\nThe real difficulty lies in "
  "practice. Many states have dozens of home languages, and few teachers are trained to teach in more than one or two of "
  "them. Textbooks in smaller languages are scarce. Unless these gaps are filled, the debate will remain a choice between "
  "two poor options: teaching in a language the child does not understand, or teaching in a home language without the "
  "materials to do it well.",
  MI=q("The central point of the passage is that",
       "early mother-tongue teaching and good English can go together",
       [("English should replace home languages in all primary schools", "the author argues for home languages first"),
        ("parents are wrong to want their children to learn English", "the author calls their reasoning understandable"),
        ("research on language learning in schools is unreliable", "the author relies on that research")],
       "'The two positions are less opposed than they seem.'"),
  ED=q("According to the passage, children taught first in their mother tongue tend to",
       "learn to read sooner",
       [("avoid learning English", "they add English later"), ("score lower in mathematics", "not stated"), ("leave school earlier", "not stated")],
       "'tend to read sooner'."),
  TA=q("The author's attitude towards parents who prefer English-medium schools is",
       "sympathetic",
       [("contemptuous", "the author calls their reasoning understandable"), ("indifferent", "the author engages with their view"), ("mocking", "there is no ridicule")],
       "'Their reasoning is understandable.'"),
  AE=q("Which of the following, if true, would most strengthen the view that the two positions are 'less opposed than they seem'?",
       "Pupils taught first in their home language later scored higher in English tests.",
       [("Many parents believe that English-medium schools offer better facilities.", "this concerns parents' beliefs, not outcomes"),
        ("Textbooks in smaller Indian languages are scarce in most states.", "this concerns practical gaps"),
        ("Few teachers can teach in more than one or two home languages.", "this concerns practical gaps")],
       "Better English after home-language teaching shows the goals are compatible."),
  VC=q(MEANS.format("plunged into"), "Put suddenly into",
       [("Dived into water", "a literal sense"), ("Stabbed with", "a different sense"), ("Pushed down a slope", "a literal sense")],
       "Children 'plunged into English' were put into it suddenly.", target="plunged into"),
  )

# ─────────────── P11 (MI ED IN AE PS) ───────────────
P("Antibiotics are among the greatest achievements of modern medicine. Infections that once killed millions, from "
  "pneumonia to infected wounds, became curable within a few decades of their discovery. Yet every time an antibiotic is "
  "used, it gives an advantage to the few bacteria that happen to resist it. These survivors multiply, and over time the "
  "drug loses its power. This process, known as antimicrobial resistance, is now one of the most serious threats to "
  "public health.\n\nMisuse speeds it up. Antibiotics are often taken for colds and other viral illnesses, against which "
  "they are useless. Patients stop a course as soon as they feel better, leaving the hardiest bacteria alive. In many "
  "places the drugs can be bought without a prescription, and large quantities are fed to poultry and other farm animals "
  "to make them grow faster.\n\nThe danger is not that a single drug will fail but that many will fail together. Surgery, "
  "cancer treatment and the care of premature babies all depend on antibiotics to prevent infection. If the drugs stop "
  "working, routine operations could once again become life-threatening.\n\nNew antibiotics would help, but few are being "
  "developed. A new drug takes years to bring to market, and because doctors are rightly told to keep the newest "
  "antibiotics in reserve, sales are low and companies see little profit. Some experts have proposed that governments pay "
  "drug makers a fixed sum for each new antibiotic, regardless of how much is sold, so that research becomes worthwhile "
  "without encouraging overuse. Meanwhile, the most effective defence remains the simplest: using the drugs we already "
  "have only when they are truly needed.",
  MI=q("Which of the following best states the central idea of the passage?",
       "Misuse is making antibiotics fail, and protecting them needs care and new incentives.",
       [("Antibiotics have been overrated ever since they were first discovered decades ago.", "the passage calls them a great achievement"),
        ("Viral illnesses are now the main cause of deaths among premature babies.", "a distortion of one detail"),
        ("Drug companies are developing too many new antibiotics for doctors to use.", "the passage says few are developed")],
       "Resistance, its causes and the remedies."),
  ED=q("According to the passage, why do companies see little profit in new antibiotics?",
       "Doctors keep the newest drugs in reserve, so sales stay low.",
       [("Governments fix the price of every antibiotic far below cost.", "not stated"),
        ("Patients prefer older antibiotics because they are cheaper.", "not stated"),
        ("Farm owners buy most of the antibiotics that are produced.", "not stated as the reason")],
       "'because doctors are rightly told to keep the newest antibiotics in reserve, sales are low'."),
  IN=q("It can be inferred that stopping a course of antibiotics early",
       "helps the toughest bacteria survive and spread",
       [("prevents the drug from harming the patient's liver", "not discussed"),
        ("makes the antibiotic work faster on viral illnesses", "antibiotics do not work on viruses"),
        ("has no effect on the bacteria left in the body", "it leaves the hardiest bacteria alive")],
       "'leaving the hardiest bacteria alive' + 'These survivors multiply'."),
  AE=q("The proposal that governments pay a fixed sum for each new antibiotic is meant mainly to",
       "reward research without encouraging companies to push sales",
       [("lower the price of antibiotics sold in rural chemist shops", "price is not the aim"),
        ("stop farmers from feeding antibiotics to poultry and cattle", "farm use is a separate issue"),
        ("ensure that every patient finishes the full course of treatment", "patient behaviour is a separate issue")],
       "'so that research becomes worthwhile without encouraging overuse'."),
  PS=q(OPP.format("hardiest"), "Weakest",
       [("Toughest", "a synonym"), ("Sturdiest", "a synonym"), ("Strongest", "a synonym")],
       "hardiest = toughest; opposite: weakest.", target="hardiest"),
  )

# ─────────────── P12 (ED IN TA PS VC) ───────────────
P("Before the dairy cooperative came to the village, a farmer who owned two buffaloes had few choices. He sold his milk "
  "to a local trader who set the price, tested the quality by eye and paid when it suited him. In the lean season the "
  "trader paid less; in the flush season, when milk was plentiful, he sometimes refused to buy at all.\n\nThe cooperative "
  "changed the terms of trade. Farmers became members and owners. Milk was collected twice a day at a village centre, "
  "measured, and tested for fat content in front of the farmer, who received a slip showing the quantity and the price. "
  "Payment came every ten days, directly and in full. Profits that once went to traders were returned to members as "
  "bonuses at the end of the year.\n\nThe model spread across the country and helped make India the world's largest "
  "producer of milk. Its success rested on a simple idea: small producers, each too weak to bargain alone, could gain "
  "power by pooling their output. The cooperative also brought services that no single farmer could afford, such as "
  "veterinary care, cattle feed at fair prices and training in better animal husbandry.\n\nNot every cooperative has lived "
  "up to this promise. Some have been captured by local politicians, who use them to reward supporters, and others have "
  "been weakened by poor management and delayed payments. Where members remain active, however, attending meetings and "
  "electing their own leaders, the cooperatives continue to give small farmers a fair deal. The lesson is that the "
  "structure matters, but so do the people who run it.",
  ED=q("According to the passage, how did the cooperative test the quality of milk?",
       "It measured the fat content in front of the farmer.",
       [("It relied on the trader's judgement of the milk by eye.", "that was the trader's method"),
        ("It sent samples to a laboratory in the nearest city.", "not stated"),
        ("It paid more for milk from buffaloes than from cows.", "not stated")],
       "'tested for fat content in front of the farmer'."),
  IN=q("It can be inferred that, before the cooperative, farmers were weak mainly because",
       "each farmer was too small to bargain with the trader alone",
       [("their buffaloes produced milk of very poor quality", "quality is not blamed"),
        ("the government had banned all private milk traders in villages", "traders were active"),
        ("they could not afford to keep more than two animals", "herd size is not the stated reason")],
       "'small producers, each too weak to bargain alone'."),
  TA=q("The author's view of dairy cooperatives is best described as",
       "favourable, with reservations",
       [("wholly critical and dismissive", "the author credits their success"), ("neutral and purely descriptive", "the author draws a lesson"), ("uncritically admiring", "the author notes failures")],
       "Praise, then 'Not every cooperative has lived up to this promise'."),
  PS=q(SAME.format("pooling"), "Combining",
       [("Dividing", "the opposite"), ("Selling", "unrelated"), ("Wasting", "unrelated")],
       "pooling output = combining it.", target="pooling"),
  VC=q(MEANS.format("flush season"), "Time of plentiful supply",
       [("Time of heavy rainfall", "the passage defines it by milk supply"), ("Time of cleaning drains", "another sense of 'flush'"), ("Time of blushing faces", "another sense of 'flush'")],
       "'the flush season, when milk was plentiful'.", target="flush"),
  )

# ─────────────── P13 (MI IN TA AE VC) ───────────────
P("A false story can now travel around the world before the truth has even got out of bed, as an old saying almost "
  "puts it. On messaging apps, rumours about kidnappers, miracle cures or communal incidents spread from phone to phone "
  "within hours, and in some cases they have led to real violence. Because messages are encrypted and forwarded in closed "
  "groups, it is hard to trace where a rumour began or how far it has gone.\n\nOne response has been the rise of "
  "fact-checking organisations, which investigate viral claims and publish corrections. Their work is valuable, but it "
  "faces an obvious problem. A correction is usually less exciting than the rumour it corrects, and it rarely reaches all "
  "the people who saw the original. Studies also suggest that repeating a false claim, even in order to deny it, can make "
  "it feel more familiar and therefore more believable.\n\nFor this reason, some researchers argue for a different "
  "approach, often called prebunking. Instead of chasing each rumour after it spreads, they try to teach people in "
  "advance how misinformation works: the use of emotional language, fake experts, doctored photographs and urgent appeals "
  "to forward a message. Short games and videos that expose these tricks seem to make people better at spotting them "
  "later, much as a vaccine prepares the body for a disease it has not yet met.\n\nNeither approach is enough on its own. "
  "Fact-checks remain necessary for claims that are already circulating, and prebunking cannot anticipate every new "
  "falsehood. Together, however, they offer a better chance than either alone of slowing the spread of lies.",
  MI=q("The passage is mainly concerned with",
       "two complementary ways of fighting the spread of rumours",
       [("the history of an old saying about truth and falsehood", "the saying is only an opening"),
        ("the technical design of encrypted messaging apps", "encryption is mentioned in passing"),
        ("the reasons why fact-checking should be abandoned", "the author calls fact-checks necessary")],
       "Fact-checking and prebunking, and why both are needed."),
  IN=q("It can be inferred that a fact-check which repeats a false claim in its headline",
       "may make some readers more likely to believe it",
       [("will always reach more people than the rumour did", "corrections rarely reach everyone"),
        ("is the most effective form of prebunking available", "prebunking happens before a rumour spreads"),
        ("cannot be read by people who use messaging apps", "nothing suggests this")],
       "Repetition 'can make it feel more familiar and therefore more believable'."),
  TA=q("The author's attitude towards fact-checking is best described as",
       "appreciative of it but aware of its limits",
       [("contemptuous of it as a waste of effort", "the author calls the work valuable"),
        ("convinced it can end misinformation alone", "the author says neither approach is enough alone"),
        ("uninterested in whether it works at all", "the author discusses its effectiveness")],
       "'Their work is valuable, but it faces an obvious problem.'"),
  AE=q("The comparison between prebunking and a vaccine suggests that prebunking",
       "prepares people before they meet a false claim",
       [("can cure people who already believe a rumour", "a vaccine prevents rather than cures"),
        ("works only for rumours about health and disease", "the comparison is not about topic"),
        ("must be repeated every year to stay effective", "nothing is said about repetition")],
       "A vaccine readies the body for a disease 'it has not yet met'."),
  VC=q(MEANS.format("doctored"), "Falsely altered",
       [("Treated by a physician", "a literal reading"), ("Awarded a degree", "another sense of 'doctor'"), ("Carefully restored", "the change is deceptive, not restorative")],
       "Doctored photographs are faked or tampered with.", target="doctored"),
  )

# ─────────────── P14 (MI ED TA AE PS) ───────────────
P("For much of India's sporting history, international athletes came mainly from big cities, where coaches, stadiums and "
  "sponsors were concentrated. That pattern has been changing. Many of the country's recent medal winners in wrestling, "
  "boxing, hockey and athletics grew up in small towns and villages, often in families with modest incomes.\n\nSeveral "
  "factors explain the shift. Talent-scouting programmes now hold trials in district towns, and promising young athletes "
  "can win places at residential academies where training, food and education are provided free. Private foundations "
  "have begun to sponsor athletes from poor backgrounds, paying for equipment, travel to competitions and foreign "
  "coaching. Television and social media have also changed aspirations: a child in a village who watches a neighbour's "
  "daughter win a medal on screen can believe that the path is open to her as well.\n\nThe change is not only about "
  "opportunity. Coaches often say that athletes from rural backgrounds bring a hardiness and hunger that are difficult to "
  "teach. Many have done physical work from an early age and are used to discomfort. For them, sport is not a hobby but a "
  "route out of hardship, and they train accordingly.\n\nThere are risks in romanticising this story. For every athlete "
  "who reaches the top, hundreds drop out, often injured or without the education that would help them find other work. "
  "Academies that focus only on winning may neglect schooling and leave those who fail with little to fall back on. A "
  "system that draws talent from the villages has a duty to look after all the young people it recruits, not only the "
  "few who return with medals.",
  MI=q("Which title best suits the passage?",
       "From Villages to the Podium, and the Cost Along the Way",
       [("Why Big Cities Still Produce Most Indian Champions", "the passage describes the opposite trend"),
        ("How Television Has Ruined Sport for Young People", "television is said to raise aspirations"),
        ("The Decline of Hockey in Indian Villages", "hockey is one sport among several")],
       "Rural athletes' rise, its causes and its risks."),
  ED=q("According to the passage, residential academies provide young athletes with",
       "free training, food and education",
       [("foreign coaches and paid jobs", "foundations pay for foreign coaching; jobs are not mentioned"),
        ("private sponsors and prize money", "sponsors are separate foundations"),
        ("television contracts and housing", "not stated")],
       "'where training, food and education are provided free'."),
  TA=q("In the last paragraph, the author's tone is best described as",
       "cautionary",
       [("celebratory", "the paragraph warns of risks"), ("sarcastic", "there is no mockery"), ("indifferent", "the author argues for a duty of care")],
       "'There are risks in romanticising this story.'"),
  AE=q("The author warns against 'romanticising' the story mainly because",
       "most young recruits never win and may be left with little",
       [("rural athletes are less talented than those from cities", "the passage praises their hunger"),
        ("television exaggerates the success of village athletes", "not argued"),
        ("foundations sponsor only athletes who are already famous", "they sponsor athletes from poor backgrounds")],
       "'For every athlete who reaches the top, hundreds drop out …'."),
  PS=q(SAME.format("modest"), "Limited",
       [("Shy", "describes manner, not income"), ("Boastful", "describes manner"), ("Large", "the opposite")],
       "modest incomes = limited incomes.", target="modest"),
  )

# ─────────────── P15 (ED IN AE PS VC) ───────────────
P("Every year, Indian households throw away a mountain of electronic goods: old phones, broken chargers, worn-out "
  "laptops and television sets that no one will repair. This electronic waste contains valuable metals such as copper, "
  "silver and small amounts of gold. It also contains lead, mercury and other substances that are harmful if they leak "
  "into soil or water.\n\nMost of this waste does not reach licensed recycling plants. It is bought by scrap dealers and "
  "taken to informal workshops, often in crowded urban neighbourhoods. There, workers, some of them children, break open "
  "devices by hand, burn cables to recover copper and soak circuit boards in acid to extract gold. The methods are cheap "
  "and recover some metal, but they release toxic fumes and leave poisoned residues behind.\n\nThe law now requires "
  "producers of electronic goods to take responsibility for collecting and recycling a share of what they sell. In "
  "principle, this should channel waste towards safe facilities. In practice, many companies meet their targets on paper "
  "by buying certificates, while the actual waste continues to flow to the informal sector, which can pay households more "
  "for an old phone than a formal recycler can.\n\nSome experts argue that the informal sector should be improved rather "
  "than replaced. Its collectors already reach every street and know how to dismantle devices efficiently. If they were "
  "given safety equipment, training and a guaranteed price for passing the most dangerous parts to licensed plants, the "
  "system could combine the reach of the informal sector with the safety of the formal one. Such schemes have been tried "
  "in a few cities with encouraging results, though they remain small.",
  ED=q("According to the passage, why does much electronic waste go to informal workshops?",
       "Informal dealers can pay households more for old devices.",
       [("Licensed plants refuse to accept old phones and chargers.", "not stated"),
        ("The law forbids formal recyclers from buying from homes.", "not stated"),
        ("Households are unaware that devices contain any metal.", "not stated")],
       "'which can pay households more for an old phone than a formal recycler can'."),
  IN=q("It can be inferred that, when companies meet their targets 'on paper', the waste itself",
       "may still end up being processed unsafely",
       [("is always recycled in licensed plants abroad", "not suggested"),
        ("is returned to the households that sold it", "not suggested"),
        ("contains no harmful substances at all", "the passage says it does")],
       "The certificates are bought 'while the actual waste continues to flow to the informal sector'."),
  AE=q("Which of the following, if true, would most support the experts' proposal in the last paragraph?",
       "Trained informal collectors in a pilot city sent most toxic parts to licensed plants.",
       [("Licensed recycling plants recover more gold from circuit boards than workshops do.", "this favours replacing the informal sector"),
        ("Households in large cities own more electronic devices than those in villages.", "irrelevant to the proposal"),
        ("Copper prices have risen sharply on world markets during the last few years.", "irrelevant to safety or reach")],
       "Evidence that the hybrid scheme works supports the proposal."),
  PS=q(SAME.format("residues"), "Remains",
       [("Profits", "unrelated"), ("Fumes", "fumes are released separately"), ("Workers", "unrelated")],
       "Poisoned residues = what remains behind.", target="residues"),
  VC=q(MEANS.format("channel") + " (in 'this should channel waste towards safe facilities')", "Direct",
       [("Broadcast", "the television sense"), ("Dig", "the waterway sense"), ("Block", "the opposite")],
       "To channel waste is to direct it.", target="channel"),
  )

# ─────────────── P16 (MI IN TA PS VC) ───────────────
P("The village had never had a reliable doctor. The nearest primary health centre was twenty kilometres away, and its "
  "single medical officer was often absent. So when a mobile phone tower went up on the hill and a telemedicine kiosk "
  "opened in the panchayat building, many villagers were sceptical. How could a doctor on a screen, hundreds of "
  "kilometres away, examine a sick child?\n\nThe answer turned out to be: better than nothing, and in some cases much "
  "better. A trained health worker at the kiosk measured blood pressure, temperature and blood sugar, and a simple "
  "camera allowed the distant doctor to see a rash or a wound. For common illnesses, follow-up visits and the management "
  "of diabetes and blood pressure, the consultations worked well. Patients saved a day's wages and the cost of travel, and "
  "many who had ignored their symptoms began to seek advice early.\n\nThere were limits, however. A doctor cannot feel a "
  "swollen abdomen or listen to a chest through a screen, and emergencies still required a long journey to a hospital. "
  "Poor connections sometimes cut calls short. Some older patients, especially women, were uncomfortable describing their "
  "problems to a stranger through a machine.\n\nThe experience suggests that telemedicine is best seen not as a "
  "replacement for doctors on the ground but as a way of stretching scarce medical skills further. It works best when "
  "it is backed by a well-trained local health worker whom patients trust, and by a referral system that ensures serious "
  "cases reach a hospital quickly. Without these, a screen alone can offer little more than reassurance.",
  MI=q("Which of the following best states the central idea of the passage?",
       "Telemedicine extends scarce medical skill but needs local support to work well.",
       [("Telemedicine has made rural primary health centres completely unnecessary.", "the author says it is not a replacement"),
        ("Village patients refuse to consult doctors whom they cannot meet in person.", "many patients used the kiosk"),
        ("Mobile phone towers are the main cause of better health in rural areas.", "a distortion of the setting")],
       "The last paragraph states the thesis."),
  IN=q("It can be inferred that, before the kiosk opened, some villagers",
       "delayed seeking advice until their illness grew worse",
       [("visited the medical officer every week without fail", "he was often absent"),
        ("travelled abroad for treatment of common illnesses", "nothing suggests this"),
        ("preferred telemedicine to meeting doctors in person", "the kiosk did not exist yet")],
       "'many who had ignored their symptoms began to seek advice early'."),
  TA=q("The author's attitude towards telemedicine is best described as",
       "balanced and practical",
       [("wildly enthusiastic", "the author lists limits"), ("deeply hostile", "the author lists benefits"), ("bitterly ironic", "there is no irony")],
       "Benefits and limits are both weighed."),
  PS=q(OPP.format("sceptical"), "Trusting",
       [("Doubtful", "a synonym"), ("Suspicious", "a synonym"), ("Wary", "a synonym")],
       "sceptical = doubtful; opposite: trusting.", target="sceptical"),
  VC=q(MEANS.format("stretching") + " (in 'stretching scarce medical skills further')", "Making go further",
       [("Pulling to a greater length", "a literal sense"), ("Exercising the body", "a literal sense"), ("Exaggerating the truth", "a different sense")],
       "Telemedicine makes few doctors serve more patients.", target="stretching"),
  )

# ─────────────── P17 (MI ED TA AE VC) ───────────────
P("When an elderly mason in a hill town retired last year, he took with him a skill that no one else in the district "
  "possessed. For half a century he had built houses using dry stone walls, fitting each stone so precisely that the "
  "walls stood without mortar and survived earthquakes that cracked newer concrete buildings. He had trained no "
  "apprentices. Young people in the town had chosen other work, and builders preferred concrete, which was faster and "
  "required less skill.\n\nHis story is repeated across the country. Traditional knowledge of building, farming, healing "
  "and crafts is held mostly by older people and passed on informally, by working alongside a master for years. When "
  "young people leave for cities or for better-paid jobs, the chain breaks. Much of this knowledge was never written down "
  "because it lived in the hands rather than in words.\n\nSome of it deserves to fade. Not every old practice was wise, "
  "and some were harmful. But a great deal was the result of generations of trial and error in a particular landscape. "
  "Stone walls that breathe in a damp climate, crops suited to unreliable rain and houses that stay cool without fans "
  "are not curiosities; they may be exactly what a warming world needs.\n\nRecording this knowledge is a start. Films, "
  "manuals and interviews can preserve a good deal. Yet skills like the mason's are learned only by doing. The surest way "
  "to keep them alive is to make them worth learning, by creating demand for the buildings and products they produce and "
  "by paying the masters to teach.",
  MI=q("What is the passage mainly about?",
       "The loss of traditional skills and how they might be kept alive",
       [("The superiority of concrete over stone in every kind of building", "the passage praises stone walls"),
        ("The life and career of one particular mason in the hills", "his story is only an example"),
        ("Why all traditional practices should be revived at once", "the author says some deserve to fade")],
       "The mason introduces the wider theme of disappearing knowledge."),
  ED=q("According to the passage, why did builders in the town prefer concrete?",
       "It was quicker to use and needed less skill.",
       [("It survived earthquakes better than stone walls did.", "the stone walls survived better"),
        ("The government had banned the use of dry stone walls.", "not stated"),
        ("Stone had become too expensive to quarry in the hills.", "not stated")],
       "'builders preferred concrete, which was faster and required less skill'."),
  TA=q("The author's attitude towards traditional knowledge is best described as",
       "appreciative but discerning",
       [("uncritically worshipful", "the author admits some practices were harmful"), ("dismissive", "the author values it"), ("nostalgic and despairing", "the author proposes remedies")],
       "'Some of it deserves to fade … But a great deal was …'."),
  AE=q("The author argues that recording knowledge on film is not enough because",
       "skills such as dry stone walling are learned only by practice",
       [("films of craftsmen are too expensive for most districts to make", "cost is not the reason given"),
        ("young people in cities do not watch documentary films any more", "not argued"),
        ("most traditional practices were harmful and should be forgotten", "the author says only some were")],
       "'Yet skills like the mason's are learned only by doing.'"),
  VC=q(MEANS.format("lived in the hands"), "Existed as practical skill rather than words",
       [("Was carried around by hand for many years", "a literal reading"),
        ("Belonged to manual labourers alone", "the point is about the form of knowledge"),
        ("Was written in personal notebooks", "the passage says it was never written down")],
       "The phrase contrasts hands with words.", target="lived in the hands"),
  )

# ─────────────── P18 (MI ED IN AE PS) ───────────────
P("Cities across the world are learning that a wide road does not always solve a traffic problem. When a congested road "
  "is widened, traffic flows more freely for a while. But faster journeys attract new trips: people who once took the bus "
  "start to drive, and others make journeys they had previously avoided. Within a few years the wider road is as "
  "crowded as the old one. Transport planners call this effect induced demand.\n\nThe reverse has also been observed. When "
  "roads have been closed or narrowed, for repairs or to create pedestrian streets, the expected chaos has often failed to "
  "appear. Some traffic shifts to other routes, but a share of it simply disappears, as people change the time, route or "
  "mode of their journey, or decide not to travel at all.\n\nNone of this means that roads are useless. A town with no "
  "decent road links will struggle to grow. The lesson is rather that road space behaves somewhat like any free good: "
  "the more there is, the more of it will be used. Building ever wider roads in a growing city is therefore a race that "
  "cannot be won.\n\nThe alternatives are less dramatic but more lasting. Frequent buses on dedicated lanes, safe "
  "footpaths, cycle tracks and metro lines move far more people in the same space than private cars do. Charging drivers "
  "for using the busiest roads at peak hours, as a few cities have done, makes them weigh the cost they impose on others. "
  "Planning homes, jobs and shops close together reduces the need to travel at all. Such measures demand patience and "
  "political courage, but they offer a way out of the traffic jam.",
  MI=q("The passage is mainly concerned with",
       "why widening roads fails and what works better",
       [("the history of road building in large world cities", "no history is traced"),
        ("the cost of repairing roads after heavy traffic", "repairs are incidental"),
        ("the benefits of driving at off-peak hours", "a minor detail")],
       "Induced demand and its alternatives."),
  ED=q("According to the passage, what has often happened when roads were closed or narrowed?",
       "Part of the traffic disappeared as people changed their travel.",
       [("All of the traffic moved onto the nearest parallel road.", "only some traffic shifted"),
        ("Traffic jams became far worse than planners had feared.", "the expected chaos often failed to appear"),
        ("Local shops lost most of their customers within a year.", "not stated")],
       "'a share of it simply disappears'."),
  IN=q("It can be inferred that, after a road is widened, some bus passengers",
       "switch to driving because the road is quicker",
       [("stop travelling altogether to avoid the crowds", "the passage links widening with more trips"),
        ("demand that the road be narrowed once again", "not suggested"),
        ("start walking because footpaths become safer", "not suggested")],
       "'people who once took the bus start to drive'."),
  AE=q("The phrase 'a race that cannot be won' suggests that",
       "new road space keeps being filled by new traffic",
       [("cities should stop building any roads at all", "the author says roads are not useless"),
        ("drivers in growing cities are too competitive", "a literal misreading of 'race'"),
        ("road widening is always too slow to finish", "speed of construction is not the point")],
       "Induced demand fills each widening."),
  PS=q(OPP.format("congested"), "Clear",
       [("Crowded", "a synonym"), ("Jammed", "a synonym"), ("Choked", "a synonym")],
       "congested = crowded; opposite: clear.", target="congested"),
  )

# ─────────────── P19 (ED IN TA PS VC) ───────────────
P("A mangrove forest looks, at first sight, like an untidy tangle of roots standing in mud. For a long time it was treated "
  "as wasteland, to be cleared for shrimp farms, ports and housing. We now know how valuable these forests are. Their "
  "dense roots slow the force of waves and storm surges, protecting the villages behind them. Coastal communities that "
  "kept their mangroves have often suffered less damage during cyclones than those that cleared them.\n\nMangroves are "
  "also nurseries of the sea. Many fish, crabs and prawns lay their eggs among the roots, where the young are sheltered "
  "from predators. The catch of fishermen far out at sea depends, more than they may realise, on the health of the "
  "forests along the shore. In addition, mangrove soils store large amounts of carbon, locking it away for centuries if "
  "the forest is left undisturbed.\n\nReplanting mangroves has become popular, and governments announce ambitious targets. "
  "But planting is not the same as restoring. Seedlings have often been placed in the wrong spots, such as mudflats where "
  "the tide covers them too long, and most have died. Others have been planted as a single species, producing a "
  "plantation rather than a forest.\n\nThe most successful projects begin by asking why the mangroves disappeared. Often "
  "the cause is a blocked creek or a road embankment that has cut off the tidal flow. Once the water returns, mangroves "
  "frequently regrow on their own, seeded naturally by surviving trees nearby. Such restoration is cheaper than mass "
  "planting and far more likely to last.",
  ED=q("According to the passage, why have many replanted mangrove seedlings died?",
       "They were planted where the tide covered them too long.",
       [("They were attacked by crabs and prawns living in the mud.", "the roots shelter these creatures"),
        ("They were cut down for shrimp farms soon after planting.", "not stated"),
        ("They received too little seawater during the dry season.", "the problem was too much tide")],
       "'mudflats where the tide covers them too long, and most have died'."),
  IN=q("It can be inferred that fishermen who work far out at sea",
       "may lose catch when coastal mangroves are cleared",
       [("have no interest in what happens along the shore", "their catch depends on it"),
        ("are responsible for most of the clearing of mangroves", "not suggested"),
        ("catch more fish where mangroves have been replaced", "the opposite is implied")],
       "Mangroves are 'nurseries of the sea' on which the catch depends."),
  TA=q("The author's attitude towards mass planting campaigns is",
       "critical of how they have often been carried out",
       [("wholly approving of their ambitious targets", "the author points to failures"),
        ("indifferent to whether the seedlings survive", "survival is the author's concern"),
        ("angry that any mangroves were planted at all", "the author favours restoration")],
       "'But planting is not the same as restoring.'"),
  PS=q(SAME.format("dense"), "Thick",
       [("Sparse", "the opposite"), ("Foolish", "another sense of 'dense'"), ("Dry", "unrelated")],
       "dense roots = thick roots.", target="dense"),
  VC=q(MEANS.format("nurseries") + " (in 'Mangroves are also nurseries of the sea')", "Places where young creatures grow",
       [("Shops that sell young garden plants", "a literal sense"),
        ("Schools for very young children", "a literal sense"),
        ("Hospitals that care for the old", "unrelated")],
       "Young fish and prawns are sheltered among the roots.", target="nurseries"),
  )

# ─────────────── P20 (MI IN TA AE VC) ───────────────
P("Each year, as hundreds of thousands of students sit for engineering and medical entrance tests, newspapers carry "
  "stories about coaching towns where teenagers live in small rooms, study for fourteen hours a day and see their "
  "families only on holidays. The coaching industry has grown enormous because the stakes are high. A good rank can mean "
  "a seat in a prestigious institute and a secure career; a poor one can feel like failure at seventeen.\n\nDefenders of "
  "coaching say it simply helps students prepare for a difficult test, and that many successful professionals owe their "
  "start to it. Critics reply that the system rewards those who can afford expensive classes, narrows learning to "
  "tricks for solving test questions and places unbearable pressure on young people, some of whom break under it.\n\nBoth "
  "sides have a point, but they often miss the deeper cause. Coaching flourishes because there are far more applicants "
  "than good seats, and because the entrance test is treated as the only door to a respected career. As long as a few "
  "institutes remain islands of quality in a sea of weaker colleges, families will spend heavily to secure a place in "
  "them.\n\nRegulating coaching centres, limiting hours and offering counselling may reduce the harm, and these steps are "
  "worth taking. But the pressure will ease only when there are many more good colleges, when school examinations count "
  "for something, and when careers outside engineering and medicine are valued as highly. That is a long project, and it "
  "will not make headlines. It is, however, the only one likely to work.",
  MI=q("Which title best suits the passage?",
       "Why Coaching Thrives, and What Would Ease the Pressure",
       [("How Families Should Choose the Best Coaching Centre", "the passage gives no such advice"),
        ("The Daily Routine of a Teenage Coaching Student", "the routine is only an opening image"),
        ("Why All Coaching Centres Should Be Closed Down", "the author does not propose this")],
       "Causes of the coaching boom and the long-term remedy."),
  IN=q("It can be inferred that the author believes regulating coaching centres",
       "would help somewhat but not remove the root cause",
       [("is pointless and should not be attempted by states", "the author says these steps are worth taking"),
        ("is the only measure that is likely to work well", "the author says the long project is the only one"),
        ("would immediately do away with the entrance test", "nothing suggests this")],
       "'may reduce the harm … But the pressure will ease only when …'."),
  TA=q("The author's tone in the final paragraph is",
       "sober and realistic",
       [("excited and triumphant", "the author calls it a long project"), ("mocking and flippant", "the tone is serious"), ("hopeless and bitter", "a remedy is offered")],
       "It admits the remedy is slow but insists it is the only one."),
  AE=q("According to the author, what do both defenders and critics of coaching often overlook?",
       "That few good seats and one narrow route drive the demand",
       [("That coaching centres charge students too little money", "fees are not said to be low"),
        ("That most students enjoy studying for fourteen hours a day", "not stated"),
        ("That school examinations are harder than entrance tests", "not stated")],
       "'Coaching flourishes because there are far more applicants than good seats …'."),
  VC=q(MEANS.format("islands of quality in a sea of weaker colleges"), "Rare good institutes among many weak ones",
       [("Colleges built on islands near the coast", "a literal reading"),
        ("Institutes that refuse to admit outsiders", "not the sense"),
        ("Colleges that are slowly sinking in standards", "not the sense")],
       "The metaphor stresses scarcity of quality.", target="islands"),
  )

# ─────────────── P21 (MI ED TA AE PS) ───────────────
P("Around the corner from almost every Indian home there is a small shop that sells rice, soap, biscuits and a hundred "
  "other things. The shopkeeper knows his customers by name, lets regular buyers take goods on credit until the end of "
  "the month and will send a boy with a packet of milk at seven in the morning. For decades these shops have been the "
  "backbone of retail in the country.\n\nTheir end has been predicted many times. First supermarkets were expected to "
  "replace them, then online stores, and most recently apps that promise to deliver groceries within minutes. Each wave "
  "has taken some business, especially among richer city households. Yet the corner shop has proved surprisingly "
  "durable.\n\nPart of the reason is that it adapts. Many shopkeepers now accept digital payments, take orders on "
  "messaging apps and stock products that customers ask for. Some have joined networks that supply them with goods at "
  "lower prices and give them software for managing stock. The quick-delivery apps themselves have found that they need "
  "small storerooms close to customers, which is exactly what a neighbourhood shop already is.\n\nThe shop's other "
  "advantage is harder to copy: trust built over years. An app cannot know that a family is short of money this month "
  "and will pay later, or that an old man living alone has not come in for two days. That said, shopkeepers face real "
  "pressure from deep discounts that rivals backed by large investors can offer for a time. Whether the corner shop "
  "survives may depend on whether those discounts last.",
  MI=q("Which of the following best states the central idea of the passage?",
       "Corner shops have survived new rivals by adapting and through trust.",
       [("Supermarkets have already driven most corner shops out of business.", "the shops have proved durable"),
        ("Quick-delivery apps will certainly replace corner shops within years.", "the outcome is left open"),
        ("Corner shopkeepers refuse to accept digital payments from customers.", "many now accept them")],
       "Durability through adaptation and trust is the theme."),
  ED=q("According to the passage, what have quick-delivery apps found they need?",
       "Small storerooms near their customers",
       [("Large warehouses outside the city", "the passage says close to customers"),
        ("More boys to carry milk at dawn", "that describes the shopkeeper"),
        ("Permission to give goods on credit", "not stated")],
       "'they need small storerooms close to customers'."),
  TA=q("The author's view of the future of corner shops is best described as",
       "cautiously uncertain",
       [("confidently gloomy", "the author describes their durability"), ("blindly optimistic", "the author notes real pressure"), ("completely uninterested", "the author weighs the question")],
       "'Whether the corner shop survives may depend on …'."),
  AE=q("Which of the following, if true, would most weaken the author's claim that trust is hard for apps to copy?",
       "App records let it give credit to loyal households as well as a shopkeeper does.",
       [("Many corner shops now take orders from their regular customers on messaging apps.", "this supports adaptation, not the claim about trust"),
        ("Richer city households increasingly order their groceries online.", "this concerns market share"),
        ("Large investors fund deep discounts on quick-delivery platforms.", "this concerns price")],
       "If apps can replicate credit based on knowledge of customers, trust is copyable."),
  PS=q(SAME.format("durable"), "Lasting",
       [("Fragile", "the opposite"), ("Profitable", "unrelated"), ("Crowded", "unrelated")],
       "durable = lasting.", target="durable"),
  )

# ─────────────── P22 (ED IN AE PS VC) ───────────────
P("The Indian monsoon has always been uneven, but farmers say it has become harder to read. Rain that once arrived in "
  "steady spells over several weeks now tends to come in short, violent bursts separated by long dry gaps. A district may "
  "receive its normal total for the season and still suffer, because half of that rain fell in three days and ran off "
  "the land before the crops could use it.\n\nScientists broadly agree with what farmers observe. Records show that "
  "extremely heavy rainfall events have become more frequent over much of central India, while the number of moderate "
  "rainy days has fallen. A warmer atmosphere holds more moisture, and when it is released, it tends to come down all "
  "at once.\n\nThis pattern poses a particular problem for planning. Official statements often describe a monsoon as "
  "'normal' if total rainfall is close to the long-term average. For a farmer, however, the timing of the rain matters "
  "as much as the amount. A dry spell of three weeks just after sowing can destroy a crop that a later downpour cannot "
  "save.\n\nAdapting will require changes at several levels. Farm ponds and check dams can capture water from heavy "
  "bursts for use during dry gaps. Crop varieties that tolerate both drought and waterlogging are being developed. "
  "Weather forecasts that warn of dry spells a week or two ahead, delivered by phone in the local language, could help "
  "farmers decide when to sow. Perhaps most simply, officials could report not only how much rain has fallen but how it "
  "was distributed, so that a district with a 'normal' total but a disastrous pattern is not overlooked.",
  ED=q("According to the passage, why does a warmer atmosphere produce heavier bursts of rain?",
       "It holds more moisture, which tends to be released all at once.",
       [("It blows the rain clouds away from central India for weeks.", "not stated"),
        ("It reduces the total amount of rainfall during each season.", "the total may stay normal"),
        ("It delays the start of the monsoon by about three weeks.", "not stated")],
       "'A warmer atmosphere holds more moisture, and … it tends to come down all at once.'"),
  IN=q("It can be inferred that a district declared to have had a 'normal' monsoon",
       "may still have suffered serious crop losses",
       [("cannot have experienced any long dry spells", "the passage says it can"),
        ("must have received rain on most days of the season", "a normal total says nothing of the pattern"),
        ("will receive extra government relief automatically", "not suggested")],
       "Half the rain may have fallen in three days and run off."),
  AE=q("The author's proposal to report how rain 'was distributed' rests on the assumption that",
       "the pattern of rain affects crops as much as the total does",
       [("farmers cannot understand reports given in their local languages", "the opposite is assumed elsewhere"),
        ("heavy rain is always more useful to crops than light rain is", "the passage says heavy bursts run off"),
        ("officials already report rainfall distribution in every district", "then the proposal would be needless")],
       "'For a farmer, however, the timing of the rain matters as much as the amount.'"),
  PS=q(OPP.format("violent") + " (in 'short, violent bursts')", "Gentle",
       [("Fierce", "a synonym"), ("Intense", "a synonym"), ("Sudden", "close to the sense of the passage")],
       "violent bursts are fierce; opposite: gentle.", target="violent"),
  VC=q(MEANS.format("overlooked"), "Ignored",
       [("Viewed from above", "a literal sense"), ("Supervised", "another sense of 'overlook'"), ("Forgiven", "a different sense")],
       "A district with a bad pattern should not be missed.", target="overlooked"),
  )

# ─────────────── P23 (MI IN TA PS VC) ───────────────
P("In many Indian cities, the most efficient recycling system is not run by the municipality. It is run by waste pickers, "
  "mostly women, who walk the streets at dawn collecting paper, plastic, glass and metal from bins and dumps, then sort "
  "it by hand and sell it to scrap dealers. Their work keeps a large share of recyclable material out of landfills and "
  "saves cities a great deal of money in collection costs. Yet for most of their history, waste pickers have been "
  "treated as a nuisance, chased away by the police and denied access to the waste they depend on.\n\nThis has begun to "
  "change in some places. In a few cities, waste pickers have formed cooperatives and been given identity cards, the "
  "right to collect dry waste door to door and space to sort it. Households pay a small monthly fee, and the pickers "
  "keep the income from selling what they recover. Their earnings have risen, their working conditions have improved, "
  "and the city's recycling rates are among the highest in the country.\n\nThe arrangement is fragile, however. When "
  "cities hand waste collection to large private contractors, the contracts often say nothing about the pickers, who "
  "suddenly find their work taken over by trucks. New 'waste-to-energy' plants, which burn rubbish to produce power, "
  "compete for the same material, especially plastic and paper.\n\nRecognising waste pickers is not charity. It is "
  "sound policy that uses an existing, skilled workforce to do a job the city needs done. The question is whether "
  "cities will write them into their plans or plan around them.",
  MI=q("What is the passage mainly about?",
       "Waste pickers' role in recycling and the need to recognise them",
       [("The technology of waste-to-energy plants in large cities", "these are mentioned as a threat"),
        ("Why municipal recycling is better than private recycling", "not the argument"),
        ("The daily earnings of women who sort plastic by hand", "a detail, not the theme")],
       "The passage argues that cities should include waste pickers."),
  IN=q("It can be inferred that, under many private collection contracts, waste pickers",
       "lose access to the material they earn their living from",
       [("are hired as drivers of the new collection trucks", "not suggested"),
        ("receive identity cards and space to sort waste", "that is under the cooperative model"),
        ("are paid a monthly fee by every household", "that is under the cooperative model")],
       "'the pickers … suddenly find their work taken over by trucks'."),
  TA=q("The author's attitude towards the recognition of waste pickers is",
       "strongly supportive",
       [("mildly disapproving", "the author calls it sound policy"), ("neutral", "the author argues a position"), ("sarcastic", "there is no sarcasm")],
       "'It is sound policy …'."),
  PS=q(SAME.format("fragile"), "Delicate",
       [("Sturdy", "the opposite"), ("Profitable", "unrelated"), ("Illegal", "unrelated")],
       "A fragile arrangement can easily break.", target="fragile"),
  VC=q(MEANS.format("plan around them"), "Make plans that leave them out",
       [("Make plans that are built on them", "the opposite"), ("Walk in circles around their homes", "a literal reading"), ("Plan their working hours for them", "not the sense")],
       "Contrasted with 'write them into their plans'.", target="plan around"),
  )

# ─────────────── P24 (MI ED TA AE VC) ───────────────
P("Some museums still behave as if visitors were pupils who must be lectured. Objects stand in rows behind glass, each "
  "with a small label giving a date, a place and a catalogue number. Visitors shuffle past, read a few labels and leave "
  "with little idea of why any of it mattered. Such museums are guardians of the past, but they are not good at sharing "
  "it.\n\nOther museums have taken a different path. They tell stories rather than list facts. A single pot might be "
  "displayed with the tools used to make it, a photograph of a potter in the same village today and a recording of her "
  "describing her craft. Children are allowed to handle copies of fragile objects. Labels are written in the languages "
  "visitors actually speak, and in words a twelve-year-old can follow.\n\nCritics worry that this approach can turn a "
  "museum into an amusement park, where the object becomes a prop for entertainment and scholarship is sacrificed. The "
  "worry is not baseless. A museum that chases visitor numbers with gimmicks may lose sight of its duty to preserve and "
  "study its collection.\n\nYet the choice is a false one. The best museums combine careful research with lively "
  "presentation. They keep their storerooms in good order and their records accurate, while recognising that a "
  "collection no one understands is of limited value to the public who pay for it. A museum exists not only to keep "
  "things safe but to help people see why they are worth keeping.",
  MI=q("The central idea of the passage is that museums should",
       "combine sound scholarship with engaging presentation",
       [("abandon research and focus only on entertaining visitors", "the author warns against gimmicks"),
        ("keep their objects behind glass with short catalogue labels", "the author criticises this"),
        ("charge visitors more so that they can afford new displays", "fees are not discussed")],
       "'The best museums combine careful research with lively presentation.'"),
  ED=q("According to the passage, how have some museums made their labels more useful?",
       "By writing them in visitors' languages and simple words",
       [("By adding catalogue numbers and exact dates to each", "that is the old style"),
        ("By removing them entirely from all displays of pots", "not stated"),
        ("By printing them only for children under twelve", "not stated")],
       "'written in the languages visitors actually speak, and in words a twelve-year-old can follow'."),
  TA=q("The author's attitude towards the critics' worry is that it is",
       "partly justified but overstated",
       [("entirely without foundation", "the author says it is not baseless"), ("completely convincing", "the author calls the choice false"), ("too silly to discuss", "the author discusses it")],
       "'The worry is not baseless … Yet the choice is a false one.'"),
  AE=q("By calling the choice 'a false one', the author means that",
       "museums need not pick between scholarship and engagement",
       [("critics have invented their facts about amusement parks", "not the sense"),
        ("visitors are lying when they say they enjoy museums", "not the sense"),
        ("museums have never had to make any choices at all", "too sweeping")],
       "Both can be done together."),
  VC=q(MEANS.format("guardians"), "Protectors",
       [("Legal parents", "a legal sense"), ("Prison warders", "a different sense"), ("Teachers", "not the sense")],
       "Museums keep the past safe.", target="guardians"),
  )

# ─────────────── P25 (MI ED IN AE PS) ───────────────
P("Over the past few decades, insect numbers appear to have fallen sharply in many parts of the world. Studies in "
  "several countries have recorded steep declines in the total weight of flying insects caught in traps, and farmers "
  "and naturalists report fewer butterflies, bees and beetles than they remember from their youth. The data are patchy, "
  "especially in tropical countries such as India, but the pattern is worrying.\n\nInsects matter far more than their "
  "size suggests. Many crops depend on bees and other insects for pollination. Insects break down dead plants and "
  "animals, returning nutrients to the soil. They are food for birds, frogs, fish and bats. A serious fall in insect "
  "numbers would ripple through food chains and harvests alike.\n\nThe causes are several and overlapping. Forests, "
  "grasslands and wetlands have been converted to farms and towns. Heavy use of pesticides kills not only pests but "
  "useful insects too. Artificial light at night draws moths and other insects to their deaths. A changing climate "
  "shifts the timing of flowering, so that insects may emerge when their food plants are not yet in bloom.\n\nBecause "
  "the causes are many, no single measure will reverse the decline. But some steps are known to help: leaving strips of "
  "wild flowers along field edges, cutting unnecessary pesticide use, protecting remaining patches of natural habitat and "
  "reducing needless outdoor lighting. Even a small garden planted with native flowers can make a difference. Better monitoring would also help, so that we know how fast the decline is "
  "happening and whether our efforts are working.",
  MI=q("Which title best suits the passage?",
       "Fewer Insects: Why It Matters and What Can Help",
       [("How Bees Make Honey in Indian Forests", "honey is not discussed"),
        ("The Rapid Growth of Insect Numbers Worldwide", "the passage reports a decline"),
        ("Pesticides: The Only Cause of Insect Loss", "the passage lists several causes")],
       "Decline, importance, causes and remedies."),
  ED=q("According to the passage, how can a changing climate harm insects?",
       "By shifting flowering times away from when insects emerge",
       [("By making artificial lights brighter during the night", "light is a separate cause"),
        ("By converting grasslands and wetlands into new towns", "that is habitat loss"),
        ("By forcing farmers to use more pesticides on crops", "not stated")],
       "'insects may emerge when their food plants are not yet in bloom'."),
  IN=q("It can be inferred that the author regards current evidence on insect decline in India as",
       "limited but still cause for concern",
       [("complete and beyond any doubt", "the data are called patchy"),
        ("worthless and best ignored", "the pattern is called worrying"),
        ("proof that insects are increasing", "nothing suggests this")],
       "'The data are patchy … but the pattern is worrying.'"),
  AE=q("The author calls for better monitoring mainly in order to",
       "measure the decline and judge whether remedies work",
       [("count the number of birds that feed on insects in fields", "not the stated aim"),
        ("prove that pesticides are harmless to useful insects", "the author says they harm them"),
        ("decide which crops no longer need any pollination", "not stated")],
       "'so that we know how fast the decline is happening and whether our efforts are working'."),
  PS=q(SAME.format("patchy"), "Incomplete",
       [("Thorough", "the opposite"), ("Colourful", "unrelated"), ("Recent", "unrelated")],
       "Patchy data have gaps.", target="patchy"),
  )

# ─────────────── P26 (ED IN TA PS VC) ───────────────
P("For most of the year, a migrant construction worker in a large city lives on the site where he works, in a shed of "
  "corrugated iron. He sends most of his earnings home to a village several hundred kilometres away. His children may "
  "stay with grandparents, or they may come with him and spend their days among sand heaps and cement bags while their "
  "parents work.\n\nSuch workers build the cities' flats, flyovers and metro lines, yet they are largely invisible in "
  "official records. Because they move frequently, they often fall outside schemes tied to a fixed address. A ration "
  "card issued in the home village was, until recently, of no use in the city. Children who move with their parents "
  "drop out of school because each move means a new language of instruction or a lost admission.\n\nThe sudden "
  "lockdown of 2020, when many thousands of migrant workers walked home along the highways, made this invisibility "
  "impossible to ignore. Since then, some measures have followed. Ration cards can now be used across states, and "
  "registration drives have tried to enrol informal workers in a national database so that they can receive benefits.\n\n"
  "These are real gains, but they reach only part of the problem. Many workers remain unregistered, either because they "
  "do not know about the database or because their employers discourage it. Housing near work sites is still scarce and "
  "costly, and seasonal hostels for children of migrant families exist in only a handful of districts. A city that "
  "depends on migrant labour owes those workers more than gratitude in a crisis.",
  ED=q("According to the passage, why do children who move with their parents often drop out of school?",
       "Each move can mean a new language or a lost admission.",
       [("Their parents need them to work on the building sites.", "not stated as the reason"),
        ("City schools refuse to admit children from other states.", "not stated"),
        ("They prefer to stay with grandparents in the village.", "some stay, but this is not why movers drop out")],
       "'each move means a new language of instruction or a lost admission'."),
  IN=q("It can be inferred that, before ration cards became usable across states, a migrant worker in the city",
       "could not draw subsidised food there with a card from home",
       [("received double rations in both the city and the village", "the card was useless in the city"),
        ("had no need of subsidised food grains at all", "not suggested"),
        ("was forced to return home every month for food", "too strong")],
       "'A ration card issued in the home village was, until recently, of no use in the city.'"),
  TA=q("The tone of the last sentence of the passage is",
       "reproachful",
       [("congratulatory", "it criticises cities"), ("humorous", "it is serious"), ("apologetic", "it is not an apology")],
       "It rebukes cities for limited care."),
  PS=q(OPP.format("scarce"), "Abundant",
       [("Rare", "a synonym"), ("Limited", "a synonym"), ("Costly", "a related idea, not an antonym")],
       "scarce housing = rare; opposite: abundant.", target="scarce"),
  VC=q(MEANS.format("invisible") + " (in 'largely invisible in official records')", "Unrecorded and overlooked",
       [("Impossible to see with the eyes", "a literal sense"), ("Hiding from the police", "not the sense"), ("Working only at night", "not the sense")],
       "They fall outside official records.", target="invisible"),
  )

# ─────────────── P27 (MI IN TA AE VC) ───────────────
P("A generation ago, a young graduate who joined a bank or a government office could expect to stay there until "
  "retirement. Today many young people move from job to job, and a growing number work on short contracts or as "
  "freelancers, delivering food, writing software or designing logos for clients they may never meet. Supporters of "
  "this new world of work praise its freedom. A freelancer chooses her hours, her clients and the kind of work she "
  "takes on.\n\nThe freedom is real, but so is the risk. Freelance and platform workers usually have no paid leave, no "
  "health insurance through an employer and no pension. Their income can swing sharply from month to month. When the "
  "platform changes its rules or its rates, the worker has little power to object, since she is not, legally speaking, "
  "an employee at all.\n\nSome governments have begun to respond. New laws in a few places require platforms to "
  "contribute to social security funds for the workers who use them, and courts in some countries have ruled that "
  "drivers and delivery riders are entitled to certain employee rights. Workers themselves have formed associations to "
  "bargain collectively, despite the difficulty of organising people who rarely meet.\n\nThe challenge is to protect "
  "workers without destroying the flexibility that many of them value. Social security that follows the worker from one "
  "job or platform to the next, rather than being tied to a single employer, may be part of the answer. The old model "
  "of a job for life will not return for most people. The question is what kind of security will replace it.",
  MI=q("The passage is mainly concerned with",
       "balancing freelance freedom against workers' need for security",
       [("the reasons why bank jobs are no longer offered to graduates", "a contrast, not the subject"),
        ("the skills needed to design logos for overseas clients", "a passing example"),
        ("the legal history of employment law in various countries", "only a few rulings are mentioned")],
       "Freedom versus security in new forms of work."),
  IN=q("It can be inferred that platform workers find it hard to resist changes in rates partly because",
       "they lack the legal standing of employees",
       [("they earn far more than salaried employees do", "their income swings"),
        ("they have signed lifelong contracts with platforms", "the opposite is true"),
        ("they are forbidden by law from meeting each other", "they rarely meet, but no ban is stated")],
       "'she is not, legally speaking, an employee at all'."),
  TA=q("The author's attitude towards the new world of work is",
       "even-handed, acknowledging gains and risks",
       [("nostalgic for jobs that lasted a whole working life", "the author says that model will not return"),
        ("contemptuous of anyone who chooses to be a freelancer", "the author acknowledges real freedom"),
        ("uncritically enthusiastic about its many freedoms", "the author stresses the risks")],
       "'The freedom is real, but so is the risk.'"),
  AE=q("The author suggests social security 'that follows the worker' because",
       "freelancers move between platforms and have no single employer",
       [("employers prefer to pay pensions only to long-serving staff", "not argued"),
        ("courts have ruled that every freelancer is an employee", "only some courts, for some workers"),
        ("platforms already pay generous pensions to their riders", "they usually pay none")],
       "Benefits tied to one employer do not fit people who move between platforms."),
  VC=q(MEANS.format("swing") + " (in 'Their income can swing sharply')", "Vary",
       [("Hang", "a literal sense"), ("Dance", "another sense"), ("Hit", "another sense")],
       "Income rises and falls.", target="swing"),
  )

# ─────────────── P28 (MI ED TA AE PS) ───────────────
P("Few things irritate city residents more than the sight of food going to waste. Yet a large share of the food "
  "produced in India never reaches a plate. Some is lost on the farm or in storage, eaten by rats or spoiled by damp. "
  "Fruit and vegetables bruise and rot on the long journey to market in open trucks. More is thrown away by hotels, "
  "wedding caterers and households.\n\nThe losses before the food reaches the shop are largely a problem of "
  "infrastructure. Cold storage is scarce outside large cities, so perishable produce must be sold quickly at whatever "
  "price is offered. Better roads, refrigerated transport and storage near farms would save much of it, and some "
  "farmer groups have begun to build small solar-powered cold rooms for this purpose.\n\nWaste at the other end of the "
  "chain is a question of habits. Large weddings and buffets routinely prepare far more food than guests can eat, partly "
  "because running short is seen as a disgrace to the host. Households buy more than they need and forget what is at "
  "the back of the refrigerator.\n\nVolunteer groups in several cities now collect surplus cooked food from events and "
  "restaurants and deliver it to shelters before it spoils. Their work is admirable, but it treats the symptom. The more "
  "useful step is to cook less in the first place. Some hosts have begun to plan menus more carefully and to tell "
  "caterers the real number of guests. Changing the belief that generosity is measured by leftovers may do more to "
  "reduce waste than any collection drive.",
  MI=q("What is the passage mainly about?",
       "Where food is wasted in India and how it could be reduced",
       [("The rising price of fruit and vegetables in city markets", "prices are incidental"),
        ("The work of volunteers who feed people living in shelters", "one example among others"),
        ("Why weddings in India have become larger in recent years", "not discussed")],
       "Losses along the chain and their remedies."),
  ED=q("According to the passage, why must perishable produce often be sold quickly?",
       "Cold storage is scarce outside large cities.",
       [("Traders refuse to buy fruit after the harvest season.", "not stated"),
        ("Farmers have to repay loans soon after harvesting.", "not stated"),
        ("Government rules fix the date by which it is sold.", "not stated")],
       "'Cold storage is scarce outside large cities, so perishable produce must be sold quickly'."),
  TA=q("The author's attitude towards volunteer food-collection groups is",
       "respectful but convinced more is needed",
       [("dismissive of their work as entirely pointless", "the author calls it admirable"),
        ("certain that they have solved the problem of waste", "the author says they treat the symptom"),
        ("suspicious that they sell the food they collect", "nothing suggests this")],
       "'Their work is admirable, but it treats the symptom.'"),
  AE=q("Which assumption underlies the author's claim that changing beliefs about generosity would reduce waste?",
       "Hosts overcook partly to avoid being seen as stingy",
       [("Guests at weddings prefer to eat at home afterwards", "not assumed"),
        ("Caterers always know the real number of guests", "hosts often do not tell them"),
        ("Rats and damp cause most of the waste at weddings", "these affect storage, not events")],
       "'running short is seen as a disgrace to the host'."),
  PS=q(SAME.format("surplus"), "Excess",
       [("Shortage", "the opposite"), ("Stale", "not the meaning"), ("Costly", "unrelated")],
       "surplus food = excess food.", target="surplus"),
  )

# ─────────────── P29 (ED IN AE PS VC) ───────────────
P("Public libraries were once judged by the number of books on their shelves. A good library was a large one, and "
  "librarians spent much of their effort on acquiring, cataloguing and guarding a collection. Readers came, borrowed "
  "quietly and left. The role of the library seemed settled.\n\nThe internet unsettled it. When information of every "
  "kind became available on a phone, many people concluded that libraries had become obsolete, and some local "
  "governments cut their budgets accordingly. Visitor numbers in many places did fall at first.\n\nYet the libraries "
  "that have thrived since then are not those that tried to compete with the internet as stores of information. They "
  "are those that recognised what the internet does not supply. A library offers a quiet, safe and free place to sit, "
  "which matters enormously to a student who shares one room with five relatives. It offers help from a person who knows "
  "how to find reliable sources among millions of unreliable ones. It offers computers and connections to those who "
  "cannot afford their own, and classes in using them.\n\nIn some Indian towns, community libraries run by volunteers "
  "have become crowded study halls where aspirants prepare for competitive examinations late into the evening. Others "
  "host storytelling sessions for children who have no books at home, or help elderly residents fill in online forms "
  "for pensions.\n\nThe measure of a library, then, is no longer the size of its collection but the difference it makes "
  "to the people who use it. Judged that way, a small, busy reading room may be worth more than a grand building full "
  "of books that no one opens.",
  ED=q("According to the passage, which service is offered by some community libraries in Indian towns?",
       "Help for elderly residents filling in online pension forms",
       [("Paid coaching classes for competitive examinations", "aspirants study there; no paid coaching is mentioned"),
        ("Free phones for students who share a crowded room", "not stated"),
        ("Grants to local governments that cut library budgets", "not stated")],
       "'help elderly residents fill in online forms for pensions'."),
  IN=q("It can be inferred that local governments which cut library budgets after the internet spread",
       "assumed a library's value lay chiefly in its information",
       [("wanted libraries to become quiet study halls for aspirants", "that came later and from volunteers"),
        ("believed librarians were better than search engines", "they believed the opposite"),
        ("had found that visitor numbers at libraries had grown sharply", "numbers fell")],
       "They concluded libraries were obsolete because information was online."),
  AE=q("Which of the following, if true, would most weaken the author's conclusion about small, busy reading rooms?",
       "Users of busy reading rooms did no better in study or work than similar non-users.",
       [("Many large libraries have more books than readers can ever open in a lifetime.", "this supports the author"),
        ("Most aspirants in small towns share their living space with several relatives.", "this supports the need for space"),
        ("Some local governments restored library budgets after protests by users.", "irrelevant to the measure of value")],
       "If use made no difference, 'the difference it makes' would be nil."),
  PS=q(OPP.format("obsolete"), "Current",
       [("Outdated", "a synonym"), ("Antiquated", "a synonym"), ("Redundant", "close to a synonym")],
       "obsolete = outdated; opposite: current.", target="obsolete"),
  VC=q(MEANS.format("unsettled") + " (in 'The internet unsettled it')", "Threw into doubt",
       [("Moved to a new house", "a literal sense"), ("Made anxious", "describes a person, not a role"), ("Left unpaid", "the sense of an unsettled bill")],
       "The internet disturbed the library's settled role.", target="unsettled"),
  )

# ─────────────── P30 (MI IN TA PS VC) ───────────────
P("Advertisements for skin-whitening creams have long promised Indian consumers better marriages, better jobs and "
  "greater confidence, all through a lighter complexion. In one familiar storyline, a young woman is ignored at an "
  "interview, uses the cream for a few weeks and returns transformed, to be hired at once. The message is not subtle: "
  "dark skin is a problem, and the product is the solution.\n\nCritics have pointed out for years that such "
  "advertisements reinforce a prejudice that already causes real harm. Studies of matrimonial advertisements show how "
  "often 'fair' is listed as a desirable quality. Children with darker skin report being teased at school, and some "
  "adults describe being passed over at work in ways they attribute to colour.\n\nUnder public pressure, several "
  "companies have renamed their products, dropping words such as 'fair' and 'white' in favour of vaguer terms such as "
  "'glow' and 'radiance'. Advertising regulators have also tightened rules against claims that link complexion to "
  "success.\n\nSome campaigners welcome these changes; others are unimpressed. A cream sold with the same formula and a "
  "new name, they argue, still promises the same thing, and the customers who buy it know exactly what is meant. "
  "Advertising may follow prejudice as much as it creates it, and the deeper task is to change what families, schools "
  "and employers value. Still, it is not nothing when a large company publicly concedes that the old language was "
  "wrong. Shifts in what can be said openly have often preceded shifts in what people believe, even if the second shift takes a generation.",
  MI=q("Which of the following best captures the central concern of the passage?",
       "Whether renaming whitening creams can dent colour prejudice",
       [("How whitening creams chemically lighten the skin over weeks", "chemistry is not discussed"),
        ("Why matrimonial advertisements have moved onto the internet", "not discussed"),
        ("How regulators decide which advertisements to ban each year", "a passing detail")],
       "The passage weighs the significance of rebranding against deep-rooted prejudice."),
  IN=q("The campaigners who are 'unimpressed' would most likely agree that",
       "a change of label without a change of promise is cosmetic",
       [("companies should be forced to raise the prices of creams", "not suggested"),
        ("advertising is the sole source of prejudice about colour", "the passage suggests otherwise"),
        ("the new names have ended teasing in schools completely", "too strong and contrary")],
       "'same formula and a new name … still promises the same thing'."),
  TA=q("In the final two sentences, the author's stance is best described as",
       "qualified acknowledgement of a modest gain",
       [("unreserved celebration of a decisive victory", "the author calls it 'not nothing'"),
        ("outright rejection of the renaming as worthless", "the author sees some value"),
        ("studied indifference to the whole controversy", "the author takes a position")],
       "'it is not nothing' is a deliberately limited concession."),
  PS=q(SAME.format("concedes"), "Admits",
       [("Denies", "the opposite"), ("Advertises", "unrelated"), ("Demands", "unrelated")],
       "A company that concedes admits it was wrong.", target="concedes"),
  VC=q(MEANS.format("passed over"), "Not chosen in favour of others",
       [("Handed across a table", "a literal sense"), ("Died", "a euphemistic sense not meant here"), ("Ignored when crossing a road", "not the sense")],
       "Passed over at work = denied promotion or recognition.", target="passed over"),
  )

# ─────────────── P31 (MI ED TA AE VC) ───────────────
P("A city's trees are usually counted, if they are counted at all, as decoration. When a road needs widening or a "
  "metro station needs space, old trees are among the first things to go, often with a promise that saplings will be "
  "planted elsewhere. On paper the account balances: one tree cut, ten planted.\n\nThe arithmetic is misleading. A "
  "mature banyan or neem with a broad canopy shades a stretch of road, cools the air around it by several degrees, "
  "absorbs rainwater, filters dust and shelters birds and insects. A sapling does almost none of this, and will not do "
  "so for decades, if it survives at all. Surveys of compensatory planting in several cities have found that a large "
  "share of saplings died within a few years, often because no one was responsible for watering them, or because they "
  "were planted on land later used for construction.\n\nThere is also the question of where the new trees go. A tree "
  "felled on a busy street in a crowded neighbourhood may be 'replaced' by saplings on the edge of the city, far from "
  "the people who lost the shade. The total may look healthy while the places that need trees most become barer and "
  "hotter.\n\nSome cities have begun to value urban trees differently, estimating the services each provides and "
  "requiring that projects be redesigned to save large trees wherever possible. Transplanting mature trees, though "
  "costly, has sometimes succeeded. The principle behind such efforts is simple. A grown tree is not an obstacle to be "
  "cleared but a piece of public infrastructure, as worthy of protection as a water main or a bridge.",
  MI=q("The main argument of the passage is that",
       "a felled mature tree is not truly replaced by saplings",
       [("cities should stop all road widening and metro work", "the author asks for redesign, not a halt"),
        ("saplings grow faster in the city than outside it", "not argued"),
        ("banyans and neems should be the only trees planted", "not argued")],
       "'The arithmetic is misleading.'"),
  ED=q("According to the passage, why have many compensatory saplings died?",
       "Often no one was responsible for watering them.",
       [("They were planted in shade too deep for growth.", "not stated"),
        ("Insects sheltering in them ate their young leaves.", "not stated"),
        ("Residents uprooted them to make room for parking.", "not stated")],
       "'often because no one was responsible for watering them'."),
  TA=q("The phrase 'On paper the account balances' is used by the author",
       "ironically, to expose a misleading calculation",
       [("approvingly, to praise careful record-keeping", "the author goes on to reject it"),
        ("neutrally, to report a figure from a survey", "it is set up for criticism"),
        ("humorously, to make fun of the trees themselves", "the trees are not mocked")],
       "The next sentence: 'The arithmetic is misleading.'"),
  AE=q("The comparison of a tree to 'a water main or a bridge' is meant to suggest that trees",
       "deliver public services and deserve similar protection",
       [("should be maintained by the city's engineering staff", "too literal"),
        ("are expensive to build and slow to repair after storms", "not the point"),
        ("carry water and traffic across the crowded city", "too literal")],
       "Trees are framed as infrastructure."),
  VC=q(MEANS.format("barer"), "With less covering",
       [("More honest", "not the sense"), ("Hungrier", "not the sense"), ("Louder", "unrelated")],
       "Neighbourhoods lose their tree cover.", target="barer"),
  )

# ─────────────── P32 (MI ED IN AE PS) ───────────────
P("When an earthquake, flood or cyclone strikes, the first people to reach the victims are almost never professional "
  "rescuers. They are neighbours, shopkeepers and passers-by, who pull people from rubble or carry them through "
  "floodwater long before official teams arrive. Studies of disasters around the world find that most people rescued "
  "alive in the first hours are saved by ordinary members of the public.\n\nDisaster planning has not always reflected "
  "this. Plans have tended to focus on equipment and specialist teams, which are essential but take time to deploy. "
  "Meanwhile the people on the spot act without training, sometimes heroically and sometimes in ways that put "
  "themselves or the injured at greater risk, for instance by moving someone with a spinal injury or entering an unsafe "
  "building.\n\nSome states have begun to train community volunteers in basic first aid, safe search techniques and "
  "the organisation of shelters. In coastal villages that have been through cyclone drills, residents know which "
  "families need help to evacuate and where the shelter keys are kept. The difference this makes can be striking: in "
  "several recent cyclones, deaths fell sharply compared with storms of similar strength decades earlier, thanks largely "
  "to early warnings and orderly evacuation.\n\nTraining volunteers is inexpensive compared with buying equipment, but it "
  "has to be repeated. Knowledge fades, people move away, and a drill carried out once in ten years is soon forgotten. "
  "The aim is not to turn every citizen into a rescuer but to ensure that, in the first critical hours, those who are "
  "bound to act do so wisely.",
  MI=q("Which title best suits the passage?",
       "The First Responders Are Our Neighbours",
       [("Why Disaster Equipment Is a Waste of Money", "the author calls it essential"),
        ("How Cyclones Form over Warm Coastal Seas", "formation is not discussed"),
        ("The History of Earthquakes in Coastal India", "not discussed")],
       "Ordinary people as first rescuers, and the case for training them."),
  ED=q("According to the passage, why must volunteer training be repeated?",
       "Knowledge fades and trained people move away.",
       [("Equipment changes every year and must be relearned.", "not stated"),
        ("Official teams demand it before they will deploy.", "not stated"),
        ("Each cyclone brings an entirely new kind of danger.", "not stated")],
       "'Knowledge fades, people move away …'."),
  IN=q("It can be inferred that an untrained helper who moves a person with a spinal injury",
       "may unintentionally worsen that person's condition",
       [("is following the standard practice of trained rescuers", "the passage calls it risky"),
        ("will be punished by the official rescue team", "not suggested"),
        ("cannot be a neighbour of the injured person", "irrelevant")],
       "Such actions 'put … the injured at greater risk'."),
  AE=q("The author's evidence that cyclone deaths fell sharply is used mainly to show that",
       "preparation and warning can save many lives",
       [("cyclones today are weaker than those of earlier decades", "the comparison is with storms of similar strength"),
        ("specialist teams now arrive faster than neighbours do", "not claimed"),
        ("expensive equipment is the key to fewer deaths", "early warning and evacuation are credited")],
       "Deaths fell 'thanks largely to early warnings and orderly evacuation'."),
  PS=q(SAME.format("deploy"), "Send into action",
       [("Withdraw", "the opposite"), ("Purchase", "not the meaning"), ("Repair", "unrelated")],
       "To deploy teams is to send them into action.", target="deploy"),
  )

# ─────────────── P33 (ED IN TA PS VC) ───────────────
P("For most of the last century, the bicycle was the vehicle of the Indian worker. Mill hands, postmen, milkmen and "
  "clerks rode to work on heavy black cycles, and owning one was a mark of modest prosperity. As incomes rose, the "
  "bicycle came to be seen as the vehicle of those who could not afford anything better. Families saved for a scooter, "
  "then a motorcycle, then a car, and the cycle was left to rust.\n\nIn the past decade the bicycle has returned, but in "
  "a different guise. In large cities, lightweight cycles with gears are bought by professionals who ride for fitness on "
  "weekend mornings. Cycling clubs organise long rides, and some city governments have painted cycle lanes and launched "
  "bicycle-sharing schemes.\n\nThe revival is welcome, yet it has an odd feature. The people who most need safe cycling "
  "are not the weekend riders but the workers who still cycle every day out of necessity: construction labourers, "
  "delivery boys, vendors carrying goods to market. They ride in heavy traffic, often in the dark, without lights or "
  "helmets, and they are among the most frequent victims of road accidents. Cycle lanes built along leisure routes or "
  "through prosperous neighbourhoods do little for them.\n\nIf cities are serious about cycling, they will plan lanes "
  "along the routes that working cyclists actually use, between dense settlements and industrial areas, markets and "
  "construction sites. They will also need to protect those lanes from being taken over by parked cars and two-wheelers. "
  "A cycle lane is only as good as the space it reliably keeps clear.",
  ED=q("According to the passage, who are among the most frequent victims of road accidents?",
       "Workers who cycle every day out of necessity",
       [("Professionals who ride on weekend mornings", "they are contrasted with daily riders"),
        ("Members of cycling clubs on long rides", "not stated"),
        ("Users of city bicycle-sharing schemes", "not stated")],
       "'they are among the most frequent victims of road accidents'."),
  IN=q("It can be inferred that, in the author's view, many existing cycle lanes",
       "were planned for leisure riders, not for workers",
       [("are used mainly by construction labourers at night", "the lanes do little for them"),
        ("have been built between markets and building sites", "the author wants such lanes built"),
        ("are kept clear of parked cars by strict enforcement", "the author calls for such protection")],
       "'Cycle lanes built along leisure routes … do little for them.'"),
  TA=q("The author's attitude to the cycling revival is",
       "welcoming but critical of whom it serves",
       [("hostile, since cycling is unsafe for everyone", "the author calls it welcome"),
        ("indifferent, since bicycles are now rarely used", "many still cycle daily"),
        ("unreservedly enthusiastic about every new lane", "the author points out an odd feature")],
       "'The revival is welcome, yet it has an odd feature.'"),
  PS=q(SAME.format("guise"), "Form",
       [("Speed", "unrelated"), ("Price", "unrelated"), ("Disguise for a crime", "a narrower, unintended sense")],
       "in a different guise = in a different form.", target="guise"),
  VC=q(MEANS.format("is only as good as") + " (in the last sentence)", "Is useful only as far as",
       [("Is always better than", "not the sense"), ("Costs about the same as", "unrelated"), ("Is exactly identical to", "not the sense")],
       "A lane's value depends on the clear space it keeps.", target="only as good as"),
  )

# ─────────────── P34 (MI IN TA AE VC) ───────────────
P("For a farmer who grows tomatoes, the price at harvest can mean the difference between profit and ruin. In some "
  "seasons, tomatoes fetch so little at the wholesale market that farmers dump them by the roadside rather than pay to "
  "transport them. A few months later, the same city consumers who could have bought them cheaply find prices several "
  "times higher.\n\nThese wild swings follow a predictable pattern. When prices are high one season, many farmers plant "
  "the crop the next, hoping for similar returns. The result is a glut, prices crash, and farmers switch to something "
  "else, which produces a shortage and high prices again. Because tomatoes spoil quickly and few farmers have storage, "
  "they cannot wait for a better price.\n\nSeveral remedies have been proposed. Processing units that turn surplus "
  "tomatoes into paste or puree can absorb gluts, though they need a steady supply to run profitably throughout the "
  "year. Better market information, sent to farmers before they decide what to plant, could help them avoid crowding "
  "into the same crop. Contract farming, in which a company agrees in advance to buy at a set price, offers security "
  "but can leave farmers dependent on a single buyer.\n\nNone of these is a cure on its own, and each brings its own "
  "risks. But the cost of doing nothing is borne almost entirely by the farmer, who has the least power to bear it. "
  "Consumers grumble about expensive tomatoes for a few weeks; a farmer whose crop is worthless may fall into debt that "
  "lasts for years.",
  MI=q("The passage is mainly concerned with",
       "the boom-and-bust cycle in tomato prices and possible remedies",
       [("the nutritional value of tomatoes compared with other crops", "not discussed"),
        ("how city consumers can avoid paying high prices for food", "consumers are a minor point"),
        ("why contract farming should be made compulsory for all farmers", "the author notes its risks")],
       "Cause of price swings and responses."),
  IN=q("It can be inferred that a farmer with access to cold storage would",
       "be better able to hold back produce when prices are low",
       [("be legally obliged to sell the crop on harvest day", "not suggested"),
        ("have no reason to grow tomatoes at any time", "not suggested"),
        ("be forced to sign a contract with a processor", "not suggested")],
       "Without storage, farmers 'cannot wait for a better price'."),
  TA=q("In the final paragraph, the author's tone is best described as",
       "measured, with an undercurrent of concern for farmers",
       [("flippant, treating price swings as a minor joke", "the tone is serious"),
        ("triumphant, as the problem has now been solved", "no cure is claimed"),
        ("hostile, blaming consumers for farmers' debts", "consumers are not blamed")],
       "It weighs remedies calmly but stresses the farmer's burden."),
  AE=q("The author's point about the farmer having 'the least power to bear it' serves to",
       "argue that the cost of inaction falls unfairly",
       [("prove that processing units always make losses", "not argued"),
        ("show that consumers are the real victims of gluts", "the reverse is argued"),
        ("explain how tomatoes spoil quickly after harvest", "a separate point")],
       "It contrasts the consumer's mild inconvenience with the farmer's lasting debt."),
  VC=q(MEANS.format("glut"), "Oversupply",
       [("Greed", "the related word 'glutton'"), ("Blockage", "not the sense"), ("Failure", "the opposite outcome")],
       "Too many farmers plant, producing a glut.", target="glut"),
  )

# ─────────────── P35 (MI ED TA AE PS) ───────────────
P("Every few years a new study announces that some everyday food either causes or prevents a serious disease. Coffee, "
  "eggs, red meat and chocolate have all been praised and condemned in turn. Readers who try to follow the news end up "
  "confused and often decide that nutrition science is hopeless.\n\nThe confusion has several sources. Many such studies "
  "are observational: they compare people who eat a lot of a food with people who eat little, and look at their health. "
  "But people who drink a lot of coffee, say, may also differ in other ways, in how much they smoke, sleep or exercise, "
  "and it is hard to separate the effect of the coffee from everything else. A link found in such a study is a reason "
  "to look further, not proof of cause.\n\nHeadlines add to the problem. A modest finding that a food is associated with "
  "a slightly higher risk becomes 'Food X causes cancer', and a single study is reported as if it settled the question. "
  "Later studies that find no effect rarely make the news, and so the public remembers only the alarm.\n\nNone of this means that nothing is known. Over decades, "
  "many studies of different kinds have pointed in the same direction on some questions: diets rich in vegetables, "
  "fruit, pulses and whole grains are associated with better health, while heavy consumption of sugary drinks and "
  "highly processed foods is associated with worse. The sensible reader learns to wait for the weight of evidence rather "
  "than leaping at each new result, and to ask, of any dramatic claim, how the study was done and whether it has been "
  "repeated.",
  MI=q("Which statement best expresses the author's main point?",
       "Single food studies mislead, but the overall evidence is useful.",
       [("Nutrition science has proved that coffee causes serious disease.", "the author warns against such claims"),
        ("Readers should ignore all research on diet and health entirely.", "the author says much is known"),
        ("Observational studies are always worthless and should be stopped.", "they are 'a reason to look further'")],
       "Wait for the weight of evidence."),
  ED=q("According to the passage, why is it hard to draw conclusions from observational studies?",
       "People who eat a food may differ in other habits too.",
       [("They rely on laboratory tests on animals, not people.", "they compare people"),
        ("They are carried out only in a few rich countries.", "not stated"),
        ("Their results are never published in newspapers.", "they are often reported")],
       "'it is hard to separate the effect of the coffee from everything else'."),
  TA=q("The author's attitude towards dramatic headlines about food is",
       "critical of their exaggeration",
       [("admiring of their clarity", "the author faults them"), ("indifferent to their effect", "the author says they add to the problem"), ("grateful for their warnings", "they distort findings")],
       "Modest findings become 'Food X causes cancer'."),
  AE=q("Which of the following would the author most likely regard as the strongest evidence that a food causes harm?",
       "Many varied studies, repeated over years, agree.",
       [("A single large survey reported widely in newspapers.", "a single study is not enough"),
        ("A striking headline quoting an excited researcher.", "headlines exaggerate"),
        ("A link found among heavy coffee drinkers who smoke.", "confounded by smoking")],
       "The author trusts 'the weight of evidence' from repeated, varied studies."),
  PS=q(OPP.format("condemned"), "Praised",
       [("Denounced", "a synonym"), ("Criticised", "a synonym"), ("Blamed", "a synonym")],
       "The passage itself pairs 'praised and condemned'.", target="condemned"),
  )

# ─────────────── P36 (ED IN AE PS VC) ───────────────
P("For centuries, the people of the high deserts of the north-west have known how to live with very little water. "
  "Rooftops were shaped to channel every drop of rain into underground tanks, village ponds were protected by custom, "
  "and the catchment areas around them were kept free of grazing and digging. A family might use in a day less water "
  "than a city household wastes in an hour.\n\nWhen piped water arrived in many of these villages, the old systems "
  "were abandoned. Tanks were filled with rubbish, ponds silted up, and the knowledge of how to maintain them faded. "
  "For a while this seemed to be progress. Then the pipes began to fail. The distant reservoirs that fed them ran low in "
  "dry years, pumps broke down and waited weeks for repair, and the villages found themselves with neither the new "
  "system nor the old.\n\nIn recent years, some villages have revived their tanks and ponds, often with help from local "
  "organisations. The work involves not just digging out silt but restoring the rules that once protected the water: "
  "who may draw from the pond and when, how the catchment is to be kept clean, and who pays for repairs. Without these "
  "rules, a restored pond soon decays again.\n\nThe lesson is not that pipes are bad or that the past was perfect. Piped "
  "water has spared many women hours of carrying pots each day. It is rather that a single source, however modern, is "
  "a fragile thing in a dry land. The villages that have fared best are those that kept the old system alive alongside "
  "the new.",
  ED=q("According to the passage, what does reviving a village pond involve besides removing silt?",
       "Restoring the rules about its use and upkeep",
       [("Building a new pipeline from a distant reservoir", "not stated"),
        ("Training women to repair broken water pumps", "not stated"),
        ("Allowing animals to graze in the catchment", "the rules forbid grazing")],
       "'not just digging out silt but restoring the rules that once protected the water'."),
  IN=q("It can be inferred that the villages which 'fared best' during pipe failures",
       "could fall back on their traditional tanks and ponds",
       [("had refused to accept piped water from the outset", "they kept both systems"),
        ("received new pumps faster than other villages did", "not suggested"),
        ("had larger reservoirs than the cities nearby", "not suggested")],
       "They 'kept the old system alive alongside the new'."),
  AE=q("Which of the following, if true, would most strengthen the claim that a single source is 'fragile' in a dry land?",
       "Villages relying only on pipes went without water in most drought years.",
       [("Piped water has saved village women many hours of carrying pots.", "this praises pipes, not fragility"),
        ("Traditional rooftops in the region were shaped to channel rainfall.", "background, not about fragility"),
        ("Local organisations have helped some villages to dig out their ponds.", "about revival, not fragility")],
       "Failure of a sole source in droughts shows fragility."),
  PS=q(SAME.format("decays"), "Deteriorates",
       [("Flourishes", "the opposite"), ("Overflows", "unrelated"), ("Freezes", "unrelated")],
       "A neglected pond decays = deteriorates.", target="decays"),
  VC=q(MEANS.format("fared") + " (in 'The villages that have fared best')", "Managed",
       [("Travelled", "an archaic sense"), ("Paid", "the sense of 'fare'"), ("Eaten", "the sense of 'fare' as food")],
       "Fared best = managed best.", target="fared"),
  )

# ─────────────── P37 (MI IN TA PS VC) ───────────────
P("Translators are often praised when they are invisible. A good translation, it is said, reads as if it had been "
  "written in the reader's own language, with no trace of the original's strangeness. The translator's name appears in "
  "small print, if at all, and readers seldom think about the choices that were made on their behalf.\n\nYet every "
  "translation is full of choices. A word in Tamil or Bengali may carry associations that no English word quite "
  "matches. A joke may depend on a pun that cannot survive the crossing. Forms of address that mark respect, intimacy "
  "or contempt may have no equivalent. The translator must decide, again and again, whether to bring the text closer to "
  "the reader or to bring the reader closer to the text.\n\nSome translators choose smoothness, replacing unfamiliar "
  "references with familiar ones. Others deliberately keep words untranslated, explaining them through context or "
  "notes, so that the reader feels the distance between two worlds. Neither approach is simply right. Smoothness can "
  "erase what was distinctive; strangeness can make a book hard going.\n\nWhat is changing is the attention paid to these "
  "choices. Translated Indian fiction has won major prizes in recent years, and translators' names now sometimes appear "
  "on covers alongside those of authors. Readers are beginning to see that a translated novel is in some sense the work "
  "of two people. That recognition is overdue. Without translators, most readers would never meet most of the world's "
  "literature, and the quality of that meeting depends on judgements most readers never see.",
  MI=q("Which of the following best captures the passage's central claim?",
       "Translators make constant, weighty choices that deserve recognition.",
       [("Translations should always read as if first written in English.", "the author questions this ideal"),
        ("Untranslated words make every translated novel too hard to read.", "the author says neither approach is simply right"),
        ("Indian fiction wins prizes chiefly because of skilled translators.", "a distortion of one detail")],
       "Choices, and the overdue recognition of translators."),
  IN=q("It can be inferred that a translator who keeps many words untranslated is chiefly trying to",
       "preserve the reader's sense of a different culture",
       [("avoid the work of finding English equivalents", "the passage presents it as a deliberate choice"),
        ("make the book as smooth as possible to read", "that is the opposite approach"),
        ("hide the original author's name from readers", "not suggested")],
       "'so that the reader feels the distance between two worlds'."),
  TA=q("The author's attitude towards the growing recognition of translators is",
       "approving, with a hint that it came late",
       [("doubtful, fearing that it will spoil translations", "the author welcomes it"),
        ("neutral, merely recording a change in book covers", "the author calls it overdue"),
        ("resentful, since authors are now overshadowed", "not suggested")],
       "'That recognition is overdue.'"),
  PS=q(OPP.format("distinctive"), "Ordinary",
       [("Characteristic", "a synonym"), ("Peculiar", "a synonym"), ("Individual", "close to a synonym")],
       "distinctive = characteristic; opposite: ordinary.", target="distinctive"),
  VC=q(MEANS.format("hard going"), "Difficult to get through",
       [("Firm underfoot", "a literal reading"), ("Moving quickly", "not the sense"), ("Strict in tone", "not the sense")],
       "A book that is hard going is tiring to read.", target="hard going"),
  )

# ─────────────── P38 (MI ED TA AE VC) ───────────────
P("A generation of Indian children has grown up with screens. Phones are handed to toddlers to keep them quiet during "
  "meals, schoolwork moved online during the pandemic, and many teenagers now spend more waking hours looking at a "
  "screen than at a person. Parents, teachers and doctors have voiced concern about the effects on sleep, attention and "
  "eyesight.\n\nSome of these concerns rest on solid evidence. Children who use screens late at night tend to sleep "
  "less, and the light and stimulation make it harder to fall asleep. The rise in short-sightedness among children has "
  "been linked partly to time spent indoors on close work and too little time outdoors.\n\nOther claims are less well "
  "supported. It is often said that screens are 'rewiring' children's brains or causing a collapse in attention, but the "
  "research is mixed, and much depends on what children are doing. A child video-calling a grandparent, learning to code "
  "or reading an e-book is not in the same position as one scrolling endlessly through short clips. Counting hours "
  "alone misses this difference.\n\nThe most useful advice, then, is less about strict limits than about balance and "
  "content. Screens should stay out of bedrooms at night. Children need daily time outdoors, in daylight, and time spent "
  "with people in person. Parents can ask what their children are watching or playing and join in sometimes. They "
  "might also examine their own habits, since children copy what they see far more than what they are told. A family "
  "that eats dinner with every phone on the table should not be surprised when its children do the same.",
  MI=q("The author's main purpose in the passage is to",
       "sort sound worries about screens from weak ones and urge balance",
       [("argue that children should be banned from using screens of any kind", "the author advises balance, not a ban"),
        ("show that screens have no effect at all on children's health", "some effects rest on solid evidence"),
        ("explain how short video clips are produced and distributed", "not discussed")],
       "Evidence is sorted, then balanced advice is given."),
  ED=q("According to the passage, the rise in short-sightedness has been linked partly to",
       "close work indoors and little time outdoors",
       [("video calls with grandparents and relatives", "not stated"),
        ("reading printed books in poor lamplight", "not stated"),
        ("a lack of sleep caused by late homework", "sleep is a separate effect")],
       "'linked partly to time spent indoors on close work and too little time outdoors'."),
  TA=q("The last sentence of the passage is best described as",
       "a gently pointed remark to parents",
       [("a harsh condemnation of children", "it targets parents"), ("an expression of open admiration", "it is critical"), ("a neutral statement of scientific fact", "it is a moral observation")],
       "It suggests parents model the behaviour they criticise."),
  AE=q("The author's objection to 'counting hours alone' depends on the assumption that",
       "the effect of screen time varies with what the child is doing",
       [("children always underreport how long they spend on screens", "not assumed"),
        ("all screen activities are equally harmful to children", "the author assumes the opposite"),
        ("parents cannot measure the hours their children spend online", "not assumed")],
       "Different activities are 'not in the same position'."),
  VC=q(MEANS.format("rewiring"), "Fundamentally changing",
       [("Repairing electrical cables", "a literal sense"), ("Making stronger", "not the sense"), ("Connecting to the internet", "not the sense")],
       "The claim is that screens fundamentally alter brains.", target="rewiring"),
  )

# ─────────────── P39 (MI ED IN AE PS) ───────────────
P("In the middle of the last century, many Indian villages lay hours from the nearest road. During the monsoon, a sick "
  "person might have to be carried on a cot across flooded fields to reach a bus stop. Farmers sold their produce to "
  "whoever came to the village, at whatever price was offered, because carrying it to a distant market was too costly.\n\n"
  "Rural road programmes have changed this for a large share of villages. All-weather roads now link many settlements "
  "to towns. Studies of their effects suggest that they have brought clear benefits: children, especially girls, are "
  "more likely to attend secondary school when a road makes the journey safe, and farmers can reach more buyers and "
  "obtain better prices. Health workers and ambulances arrive faster.\n\nThe effects are not all as expected, however. "
  "Researchers studying one large programme found that roads did lead people to move out of farming into other work, "
  "but that the rise in household incomes was smaller than many had hoped, at least in the first few years. A road, it "
  "seems, opens a door, but people need skills, credit and nearby jobs to walk through it.\n\nRoads also need upkeep. "
  "A road built with great ceremony can, within a few monsoons, become so potholed that buses stop running. Funds for "
  "construction have been easier to find than funds for maintenance, which brings no ribbon-cutting. A village that "
  "loses its road after a few years may be worse off in some ways than one that never had it, having reorganised its "
  "life around a connection that has disappeared.",
  MI=q("Which title best suits the passage?",
       "Rural Roads: Real Gains, Modest Incomes, Poor Upkeep",
       [("How Monsoon Floods Damage Crops in Indian Villages", "floods are background"),
        ("Why Rural Road Programmes Have Failed Completely Everywhere", "the passage reports clear benefits"),
        ("The Social Life of Bus Stops in Rural India", "not discussed")],
       "Benefits, limits and maintenance."),
  ED=q("According to the passage, which group is more likely to attend secondary school once a road is built?",
       "Children, and girls in particular",
       [("Farmers who have moved out of agriculture", "not stated"),
        ("Health workers who arrive faster", "they do not attend school"),
        ("Bus drivers serving the new routes", "not stated")],
       "'children, especially girls, are more likely to attend secondary school'."),
  IN=q("The author's remark that maintenance 'brings no ribbon-cutting' implies that",
       "politicians prefer projects that offer public credit",
       [("maintenance work is always cheaper than new roads", "cost is not the point"),
        ("ribbons are no longer used at official ceremonies", "too literal"),
        ("villagers refuse to attend the opening of repairs", "not suggested")],
       "New construction brings ceremonies and credit; upkeep does not."),
  AE=q("The claim that a village that loses its road 'may be worse off' than one that never had it rests on the idea that",
       "the village has come to depend on the connection",
       [("roads always reduce farm incomes in the long run", "not claimed"),
        ("potholes cause more accidents than flooded fields", "not argued"),
        ("villages without roads receive more government aid", "not stated")],
       "'having reorganised its life around a connection that has disappeared'."),
  PS=q(SAME.format("reorganised"), "Rearranged",
       [("Abandoned", "not the meaning"), ("Celebrated", "unrelated"), ("Repaired", "unrelated")],
       "Reorganised its life = rearranged it.", target="reorganised"),
  )

# ─────────────── P40 (ED IN TA PS VC) ───────────────
P("It is tempting to think that the solution to a shortage of teachers is simply to hire more of them. In many states, "
  "schools in remote areas have one or two teachers for several classes, while some urban schools have more than they "
  "need. Hiring has been held back by tight budgets and by long legal battles over recruitment. When hiring does happen, "
  "it often produces contract teachers on low pay and short terms, who may leave as soon as something better turns up.\n\n"
  "But numbers alone do not make good teaching. Surveys of learning have found that many children in the middle years "
  "of primary school cannot read a simple paragraph meant for younger pupils, even in schools that have enough "
  "teachers. The problem lies partly in what teachers are asked to do. Many spend much of their time on duties that have "
  "little to do with teaching: collecting data, supervising meals, conducting surveys and filling in forms for several "
  "departments.\n\nThe curriculum adds to the difficulty. Teachers are expected to complete the textbook by the end of "
  "the year, whether or not the children have understood it. A child who falls behind in the second year may never catch "
  "up, as each new chapter assumes skills she has not acquired.\n\nProgrammes that have improved learning share some "
  "common features. They group children by what they can actually do rather than by age, focus on basic reading and "
  "arithmetic until these are secure, and give teachers simple, practical materials and regular support. Such reforms "
  "require fewer resources than one might expect. What they demand above all is a willingness to measure success by what "
  "children learn rather than by what has been covered.",
  ED=q("According to the passage, what do many teachers spend time on that has little to do with teaching?",
       "Collecting data and filling forms",
       [("Grouping the children by ability", "this is a teaching reform"),
        ("Writing new school textbooks", "not stated"),
        ("Training new contract teachers", "not stated")],
       "'collecting data, supervising meals, conducting surveys and filling in forms'."),
  IN=q("It can be inferred that, in the author's view, finishing the textbook on time",
       "can leave weaker pupils further behind",
       [("guarantees that every pupil has mastered the basics", "the author says otherwise"),
        ("is the best measure of a teacher's success", "the author rejects this measure"),
        ("is not required of teachers in most states", "they are expected to complete it")],
       "Chapters assume skills a struggling child has not acquired."),
  TA=q("The author's attitude towards hiring more teachers as the sole remedy is",
       "sceptical",
       [("enthusiastic", "the author says numbers alone do not suffice"), ("indifferent", "the author argues the point"), ("contemptuous", "hiring is not scorned")],
       "'But numbers alone do not make good teaching.'"),
  PS=q(OPP.format("secure") + " (in 'until these are secure')", "Shaky",
       [("Firm", "a synonym"), ("Solid", "a synonym"), ("Safe", "a synonym in another context")],
       "secure skills = firm; opposite: shaky.", target="secure"),
  VC=q(MEANS.format("turns up") + " (in 'as soon as something better turns up')", "Becomes available",
       [("Increases in volume", "the sense of turning up sound"), ("Folds upwards", "a literal sense"), ("Arrives late", "not the sense")],
       "Something better turns up = appears or becomes available.", target="turns up"),
  )

# ─────────────── P41 (MI IN TA AE VC) ───────────────
P("When a new species is described by scientists, it usually receives a Latin name, often honouring its discoverer or "
  "a patron. Yet the plant or animal in question has frequently been known for centuries to the people who live "
  "alongside it. Forest communities may have names for it, know where it grows, what eats it and how it can be used. "
  "This knowledge rarely appears in the scientific record, and the people who hold it are seldom credited.\n\nIn recent "
  "years, the relationship between scientists and local communities has begun to shift. Researchers studying forests or "
  "grasslands increasingly work with local guides and record local names and uses alongside their own observations. "
  "Some projects have found that villagers can identify more species of birds or medicinal plants than visiting "
  "experts, and can notice changes over time that short field visits miss.\n\nThis collaboration raises difficult "
  "questions. When a plant used for generations by a community turns out to contain a valuable medicinal compound, who "
  "should benefit if a company develops a drug from it? International agreements now require that communities share in "
  "such benefits, but enforcing them is hard, and the sums that reach villages are often small.\n\nThere is also a risk of "
  "romanticism. Local knowledge is not infallible; it can be mistaken or incomplete, just as scientific knowledge can. "
  "The point is not to replace one with the other but to treat both as sources of evidence, tested against each other. "
  "A science that ignores those who know a landscape best is poorer for it, and so is a community whose knowledge is "
  "taken without acknowledgement.",
  MI=q("The central idea of the passage is that",
       "local and scientific knowledge should be combined fairly",
       [("local names should replace Latin names in all scientific work", "not proposed"),
        ("scientists have always credited forest communities generously", "the passage says they seldom do"),
        ("drug companies have no interest in traditional medicinal plants", "the passage implies they do")],
       "Treat both as evidence, and credit and benefit communities."),
  IN=q("It can be inferred that long-term residents may notice ecological changes that visiting experts miss because",
       "they observe the same landscape continuously over years",
       [("they are trained in Latin taxonomy from childhood", "not suggested"),
        ("experts are forbidden from entering community forests", "not suggested"),
        ("they use better equipment than scientists do", "not suggested")],
       "Short field visits are contrasted with residents' long familiarity."),
  TA=q("In the final paragraph, the author guards against",
       "an uncritical idealisation of local knowledge",
       [("an excessive reliance on laboratory equipment", "not discussed"),
        ("a decline in the use of Latin names in science", "not discussed"),
        ("a growing distrust of international agreements", "not discussed")],
       "'There is also a risk of romanticism.'"),
  AE=q("The example of a plant yielding a valuable drug is used mainly to illustrate",
       "a problem of fair benefit-sharing with communities",
       [("the superiority of laboratory science over local knowledge", "not the point"),
        ("the ease of enforcing international agreements in villages", "the author says enforcement is hard"),
        ("the reason scientists give species Latin names", "unrelated")],
       "'who should benefit if a company develops a drug from it?'"),
  VC=q(MEANS.format("infallible"), "Incapable of error",
       [("Unable to fall over", "a literal misreading"), ("Widely respected", "not the meaning"), ("Kept secret", "unrelated")],
       "Local knowledge 'can be mistaken'; it is not infallible.", target="infallible"),
  )

# ─────────────── P42 (MI ED TA AE PS) ───────────────
P("Cricket in India is far more than a sport. Matches between national sides draw television audiences larger than "
  "almost any other event, and star players are among the most recognisable people in the country. Children play it in "
  "lanes and on rooftops with taped tennis balls, and conversations at tea stalls turn to it as readily as to the "
  "weather.\n\nThis enthusiasm has brought enormous wealth into the game. Broadcasting rights and sponsorships fund "
  "excellent facilities at many grounds, generous pay for players and a professional league that attracts talent from around the "
  "world. Young cricketers from small towns can become wealthy almost overnight.\n\nOther sports have long complained "
  "that cricket's dominance leaves them in its shadow. Sponsors follow audiences, and audiences follow cricket. Athletes "
  "in other disciplines have trained with inadequate facilities and little public attention, even when they won "
  "international medals. Some argue that cricket's success has crowded out investment in other sports.\n\nThe picture "
  "is more complicated than that. In recent years, leagues modelled on cricket's professional league have been launched "
  "in kabaddi, football and badminton, and some have built loyal audiences. Success at international events has drawn "
  "new attention to wrestling, boxing and athletics. Cricket may have shown other sports a model, even as it competed "
  "with them for attention. What remains true is that a sport cannot prosper on money alone. It needs trained coaches in schools, "
  "playing fields in towns and competitions at every level, through which talent can be found and nurtured long before "
  "it reaches a television screen.",
  MI=q("Which statement best expresses the author's view?",
       "Cricket overshadowed yet helped other sports, which need grassroots support.",
       [("Cricket's wealth has destroyed every other sport in India completely.", "the author calls the picture more complicated"),
        ("Other sports need no help since their new leagues already earn far more.", "not claimed"),
        ("Television should stop broadcasting cricket to help other sports.", "not proposed")],
       "Dominance, imitation and the need for grassroots structures."),
  ED=q("According to the passage, which sports have had leagues modelled on cricket's professional league?",
       "Kabaddi, football and badminton",
       [("Wrestling, boxing and athletics", "these drew attention from international success"),
        ("Tennis, hockey and swimming", "not mentioned"),
        ("Chess, archery and shooting", "not mentioned")],
       "'leagues … have been launched in kabaddi, football and badminton'."),
  TA=q("The author's treatment of the claim that cricket has 'crowded out' other sports is",
       "nuanced, granting some truth but adding complications",
       [("dismissive, rejecting the claim as entirely false", "the author grants the shadow"),
        ("wholehearted, accepting the claim without question", "'The picture is more complicated'"),
        ("evasive, refusing to discuss the issue at all", "the author discusses it")],
       "'The picture is more complicated than that.'"),
  AE=q("The final sentences of the passage imply that money from broadcasting",
       "cannot by itself develop talent at the grassroots",
       [("is the only thing a sport needs in order to prosper", "the author denies this"),
        ("should be shared equally among all sports by law", "not proposed"),
        ("has harmed the quality of cricket played in lanes", "not suggested")],
       "'a sport cannot prosper on money alone'."),
  PS=q(SAME.format("nurtured"), "Fostered",
       [("Neglected", "the opposite"), ("Exported", "unrelated"), ("Punished", "unrelated")],
       "Talent nurtured = fostered.", target="nurtured"),
  )

# ─────────────── P43 (ED IN AE PS VC) ───────────────
P("Economists like to say that there is no such thing as a free lunch. Every choice has a cost, even if it is hidden. "
  "Consider the decision of a state government to give free electricity to farmers. On its face, it is a gift to a "
  "group that often struggles to earn a living. Yet someone must pay for the power. Usually the cost falls on the "
  "electricity companies, which recover part of it by charging higher rates to industries and to city households, and "
  "pass the rest on as losses that the state must eventually cover from its budget.\n\nThe hidden costs do not end "
  "there. Because power is free, farmers have little reason to use it carefully, and pumps run for hours drawing water "
  "from ever-deeper wells. Since the electricity companies earn nothing from farm supply, they have little reason to "
  "improve it; supply to villages is often erratic, arriving at night for a few hours. Farmers therefore receive a "
  "service that is free but unreliable, and many end up buying diesel generators anyway.\n\nNone of this means that "
  "farmers should simply be charged the full price overnight. Many could not afford it, and the political backlash would "
  "be fierce. Some states have experimented with alternatives, such as giving farmers a fixed cash payment and charging "
  "for metered power, so that a farmer who uses less keeps the difference. Early evidence suggests that such schemes can "
  "reduce waste without leaving farmers worse off, provided the payments arrive reliably.\n\nThe broader lesson is that "
  "the true price of a policy often lies far from where it is announced, in places that no one sees at the moment of the "
  "announcement.",
  ED=q("According to the passage, how do electricity companies recover part of the cost of free farm power?",
       "By charging industries and city households higher rates",
       [("By cutting the hours of supply to city households", "it is village supply that is erratic"),
        ("By selling diesel generators to farmers at a profit", "not stated"),
        ("By metering the pumps of the largest farms", "metering is a proposed alternative")],
       "'charging higher rates to industries and to city households'."),
  IN=q("It can be inferred that, under the cash-payment scheme, a farmer who pumps less water",
       "would be financially better off than one who pumps more",
       [("would lose the cash payment entirely for that season", "the payment is fixed"),
        ("would receive free electricity only at night", "not suggested"),
        ("would be required to buy a diesel generator", "not suggested")],
       "'a farmer who uses less keeps the difference'."),
  AE=q("The author's claim that free power leads to 'unreliable' supply depends on which link?",
       "Companies earning nothing from a service have little motive to improve it.",
       [("Farmers who receive free power always run their pumps all day long.", "this explains waste, not unreliability"),
        ("Industries refuse to pay higher rates for electricity in most states.", "not stated"),
        ("Diesel generators produce more power than the grid does in villages.", "not argued")],
       "'they have little reason to improve it'."),
  PS=q(OPP.format("erratic"), "Steady",
       [("Irregular", "a synonym"), ("Unpredictable", "a synonym"), ("Fitful", "a synonym")],
       "erratic supply = irregular; opposite: steady.", target="erratic"),
  VC=q(MEANS.format("backlash"), "Strong hostile reaction",
       [("Whipping punishment", "a literal reading of 'lash'"), ("Backward movement of gears", "a technical sense"), ("Sudden power cut", "unrelated")],
       "Charging full price would provoke a fierce political reaction.", target="backlash"),
  )

# ─────────────── P44 (MI IN TA PS VC) ───────────────
P("There is a particular kind of silence that falls over a family when an elderly member begins to forget. At first "
  "the lapses are small and easily explained: a misplaced key, a name that will not come, a story told twice in an hour. "
  "Relatives tease gently or pretend not to notice. Only when the old man gets lost on the way back from the temple he "
  "has visited every morning for forty years does the household admit that something is wrong.\n\nDementia is becoming "
  "more common in India as people live longer, yet it remains poorly understood. Many families regard memory loss as a "
  "normal part of ageing, or as a matter of shame to be kept within the home. Few doctors outside large cities are "
  "trained to diagnose it, and fewer services exist to support those who care for people with the condition.\n\nThe "
  "burden of care falls overwhelmingly on families, and within families mostly on women: daughters, daughters-in-law and "
  "wives who may give up paid work to look after a parent or spouse around the clock. Caring for someone who no longer "
  "recognises you is exhausting in ways that are hard to explain to those who have not done it.\n\nSmall measures can "
  "ease the load. Day-care centres where people with dementia can spend a few hours give carers time to rest. Support "
  "groups allow them to share practical tips and, just as importantly, to feel less alone. Training for local health "
  "workers could bring earlier diagnosis. None of this requires vast sums. It does require that dementia be spoken about "
  "openly, so that the silence in which families struggle is finally broken.",
  MI=q("Which of the following best captures the passage's purpose?",
       "To draw attention to dementia and the hidden strain on carers",
       [("To explain the medical causes of memory loss in old age", "causes are not explained"),
        ("To criticise families who tease their elderly relatives", "the teasing is described gently, not condemned"),
        ("To argue that dementia care requires vast public spending", "'None of this requires vast sums'")],
       "Awareness, the burden on carers and modest remedies."),
  IN=q("The account of the old man getting lost suggests that families often",
       "admit dementia only once it cannot be ignored",
       [("seek medical help at the very first lapse of memory", "they explain the lapses away"),
        ("move elderly relatives to care homes without delay", "not suggested"),
        ("blame temples for the confusion of their elders", "a misreading of the detail")],
       "'Only when … does the household admit that something is wrong.'"),
  TA=q("The tone of the passage is best described as",
       "compassionate and urgent",
       [("clinical and coldly detached", "the writing is personal and feeling"), ("angry and accusatory", "no one is attacked"), ("light and humorous", "the subject is treated seriously")],
       "Empathy for families, with a call to break the silence."),
  PS=q(SAME.format("lapses"), "Slips",
       [("Leaps", "a different word"), ("Recoveries", "the opposite idea"), ("Habits", "unrelated")],
       "Small lapses of memory = small slips.", target="lapses"),
  VC=q(MEANS.format("around the clock"), "Constantly, day and night",
       [("Only in the early mornings", "the opposite"), ("Punctually, on time", "a misreading of 'clock'"), ("In a circular route", "a literal reading")],
       "Carers look after a parent round the clock.", target="around the clock"),
  )

# ─────────────── P45 (MI ED TA AE VC) ───────────────
P("Every advance in technology brings predictions that machines will soon do all the work and leave people idle. "
  "Spinning machines, tractors, computers and robots have each been expected to throw millions out of work. In the "
  "short run, such fears have often been justified: weavers, farm labourers and typists did lose their livelihoods. In "
  "the long run, however, economies have created new kinds of jobs that no one had foreseen, and total employment has "
  "tended to grow.\n\nThe question today is whether artificial intelligence will follow the same pattern. Optimists argue "
  "that it will. Software that drafts letters or analyses images will free people from routine tasks and allow them to "
  "do more valuable work, much as spreadsheets freed accountants from adding columns by hand. Pessimists reply that this "
  "time is different, because the new machines can perform not only physical and routine tasks but also many that "
  "require judgement and language, which were once thought safely human.\n\nBoth sides may be overconfident. History "
  "offers comfort about the long run, but the long run can take decades, and the people who lose their jobs are rarely "
  "the ones who get the new ones. A clerk of fifty whose work is automated does not easily become a software engineer. "
  "What matters most is how the transition is managed: whether workers are given time and help to retrain, whether "
  "income support cushions the fall, and whether the gains from higher productivity are widely shared or captured by a "
  "few.\n\nTechnology does not decide these questions. People do, through the choices of governments, companies and "
  "voters.",
  MI=q("The author's central argument is that",
       "AI's effect on work hinges on how the transition is managed",
       [("AI will certainly create more jobs than it destroys", "the author calls both sides overconfident"),
        ("AI will soon leave most people permanently unemployed", "the author calls both sides overconfident"),
        ("history proves technology has never cost anyone a job", "the passage says weavers lost theirs")],
       "'What matters most is how the transition is managed.'"),
  ED=q("According to the pessimists in the passage, why might this time be different?",
       "New machines can do tasks needing judgement and language.",
       [("New machines cost far less than spinning machines did.", "cost is not their argument"),
        ("Spreadsheets have already replaced most accountants.", "spreadsheets are the optimists' example"),
        ("Economies no longer create jobs of any kind at all.", "not their claim")],
       "'can perform … many that require judgement and language'."),
  TA=q("The author's attitude towards both optimists and pessimists is",
       "sceptical of the certainty each side shows",
       [("fully persuaded by the optimists' account", "both are called overconfident"),
        ("fully persuaded by the pessimists' account", "both are called overconfident"),
        ("uninterested in what either side claims", "the author engages both")],
       "'Both sides may be overconfident.'"),
  AE=q("The example of the 'clerk of fifty' is used to weaken which assumption?",
       "That displaced workers will themselves fill the new jobs",
       [("That spreadsheets made accountants' work more valuable", "not targeted"),
        ("That governments can manage economic transitions well", "not targeted"),
        ("That economies create new jobs over the long run", "the author accepts this")],
       "'the people who lose their jobs are rarely the ones who get the new ones'."),
  VC=q(MEANS.format("cushions") + " (in 'income support cushions the fall')", "Softens the impact of",
       [("Fills with soft stuffing", "a literal sense"), ("Speeds up", "the opposite effect"), ("Hides from view", "not the sense")],
       "Income support lessens the hardship of losing work.", target="cushions"),
  )

# ─────────────── P46 (MI ED IN AE PS) ───────────────
P("When a historian sits down with an old document, the temptation is to read it as a window onto the past: a "
  "straightforward record of what happened. Experienced historians know better. A document is less a window than a "
  "voice, and every voice has a speaker with interests, fears and blind spots. A tax register tells us what the state "
  "wanted to know, not necessarily what was true; a traveller's account reveals as much about the traveller's prejudices "
  "as about the land he visited.\n\nThis does not make documents useless. It means they must be questioned. Who wrote "
  "this, and for whom? What did the writer stand to gain? What might he have left out, or been unable to see? A "
  "petition from villagers complaining of a landlord's cruelty may exaggerate in order to win sympathy, yet it can still "
  "tell us what kinds of cruelty seemed plausible enough to be believed.\n\nThe silences in the record matter as much as "
  "its contents. For much of history, those who could write were a small minority, mostly men of property. The lives of "
  "women, labourers and the poor appear in documents chiefly when they came into contact with authority, as taxpayers, "
  "litigants or criminals. Historians have therefore turned to other sources, such as songs, proverbs, oral memories and "
  "material objects, to recover what the written record ignores.\n\nThe result is not a single, certain account of the "
  "past but a reasoned argument about it, built from evidence whose limits are openly acknowledged. That may seem less "
  "satisfying than certainty. It is, however, more honest.",
  MI=q("Which title best captures the passage?",
       "Reading the Past Critically: Bias and Silence",
       [("Why Tax Registers Are the Best Historical Source", "the passage questions them"),
        ("The Lives of Landlords in Pre-Modern Villages", "a passing example"),
        ("How Proverbs Replaced Written History Altogether", "they supplement, not replace")],
       "Documents as interested voices, and the gaps in the record."),
  ED=q("According to the passage, when do the lives of the poor chiefly appear in written records?",
       "When they came into contact with authority",
       [("When they wrote songs and proverbs about themselves", "these are separate sources"),
        ("When travellers described the lands they visited", "not stated"),
        ("When they bought property from wealthy landlords", "not stated")],
       "'chiefly when they came into contact with authority'."),
  IN=q("The example of the villagers' petition suggests that even an exaggerated document",
       "can reveal what contemporaries found believable",
       [("should be discarded as entirely worthless evidence", "the author says it can still tell us much"),
        ("proves that every landlord of the period was cruel", "too sweeping"),
        ("was written by the landlord to win sympathy", "it was written by villagers")],
       "'it can still tell us what kinds of cruelty seemed plausible enough to be believed'."),
  AE=q("The author's preference for 'a reasoned argument' over certainty rests on the view that",
       "honesty about the limits of evidence beats false assurance",
       [("historians are paid to produce arguments rather than accounts", "not argued"),
        ("certainty about the past is easy to reach with enough documents", "the author implies it is unattainable"),
        ("oral memories are always more accurate than written records", "not claimed")],
       "'That may seem less satisfying than certainty. It is, however, more honest.'"),
  PS=q(SAME.format("plausible"), "Credible",
       [("Absurd", "the opposite"), ("Legal", "unrelated"), ("Common", "not the meaning")],
       "plausible = credible.", target="plausible"),
  )

# ─────────────── P47 (ED IN TA PS VC) ───────────────
P("Few public buildings attract as much criticism as the government hospital. Queues stretch out of the door, wards "
  "are crowded, and patients sometimes share beds. Visitors complain of dirt, delays and rude staff. Those who can afford "
  "it go elsewhere, and the hospital comes to be seen as the place of last resort.\n\nThe criticism is often deserved, but "
  "it can obscure a striking fact. In many districts, the government hospital treats more patients than all private "
  "facilities combined, performs the most complicated surgeries and handles nearly every serious accident and "
  "poisoning case, often at little or no cost to the patient. Its doctors may see a hundred or more patients a day. The "
  "crowding that visitors deplore is a sign of how much people depend on it.\n\nThe hospital's failings usually have "
  "identifiable causes. Posts for doctors and nurses remain vacant for years. Budgets for medicines run short before the "
  "year ends, so patients are told to buy them outside. Primary health centres in villages, which ought to treat minor "
  "illnesses, are often poorly staffed, so patients with a simple fever travel to the district hospital and add to the "
  "crowd.\n\nWhere states have filled vacancies, guaranteed free medicines and strengthened village clinics, government "
  "hospitals have improved markedly, and some now attract patients who once went private. The lesson is that public "
  "hospitals are not doomed to be bad. They are bad when they are neglected, and they improve when they are not, a fact "
  "that should give hope to those who depend on them and pause to those who would give up on them.",
  ED=q("According to the passage, why do patients with simple fevers travel to the district hospital?",
       "Village health centres are often poorly staffed.",
       [("District hospitals give free meals to all patients.", "not stated"),
        ("Private clinics refuse to treat common fevers.", "not stated"),
        ("Doctors at the district hospital ask them to come.", "not stated")],
       "'Primary health centres … are often poorly staffed, so patients … travel to the district hospital'."),
  IN=q("The author's remark that crowding is 'a sign of how much people depend on it' implies that",
       "the crowds show the hospital's value as well as its strain",
       [("crowding proves the hospital is the best in the district", "too strong"),
        ("visitors exaggerate the size of the queues they see", "not suggested"),
        ("private hospitals in the district are usually even more crowded", "not stated")],
       "Crowding is reinterpreted as evidence of reliance."),
  TA=q("The author's attitude towards critics of government hospitals is",
       "partly sympathetic but keen to correct their emphasis",
       [("wholly dismissive of their complaints as baseless", "'The criticism is often deserved'"),
        ("in complete agreement that the hospitals are hopeless", "'not doomed to be bad'"),
        ("angry that they dare to speak at all", "no anger at speech is expressed")],
       "Granted, then 'it can obscure a striking fact'."),
  PS=q(OPP.format("deplore"), "Applaud",
       [("Lament", "a synonym"), ("Condemn", "a synonym"), ("Regret", "a synonym")],
       "deplore = condemn; opposite: applaud.", target="deplore"),
  VC=q(MEANS.format("give pause to"), "Make hesitate",
       [("Give a holiday to", "a literal misreading"), ("Make angry", "not the sense"), ("Reward", "unrelated")],
       "It should make those who would give up hesitate.", target="give pause"),
  )

# ─────────────── P48 (MI IN TA AE VC) ───────────────
P("It is a curious feature of modern life that people who have never been busier report feeling that they never get "
  "anything done. The working day is broken into fragments by messages, calls and meetings, each of which seems urgent "
  "at the moment it arrives. By evening, many have replied to dozens of requests yet made little progress on the task "
  "that actually mattered.\n\nPart of the problem is that interruptions have a cost beyond the minutes they take. "
  "Returning to a demanding task after a distraction requires rebuilding one's train of thought, and studies suggest "
  "that this can take considerably longer than the interruption itself. A person interrupted every few minutes may never "
  "reach the state of deep concentration in which difficult work gets done.\n\nOrganisations often make matters worse. "
  "A culture in which everyone is expected to reply instantly rewards responsiveness over results. An employee who "
  "answers every message within minutes looks diligent, even if her most important project is months behind. Open-plan "
  "offices, designed to encourage collaboration, can make it almost impossible to think without being overheard or "
  "interrupted.\n\nSome individuals and firms have pushed back. They set aside blocks of time without email, agree that "
  "messages need not be answered outside working hours or keep certain days free of meetings. Such measures are simple, "
  "but they run against strong habits and require leaders to set an example. The goal is not to stop communicating, "
  "which is essential to any shared enterprise, but to recover the conditions in which people can do their best work. "
  "Being busy, after all, is not the same thing as being productive.",
  MI=q("The passage is chiefly concerned with",
       "how constant interruptions undermine meaningful work",
       [("the history of open-plan offices since their invention", "they are one example"),
        ("the best software for managing a busy email inbox", "not discussed"),
        ("why employees should never communicate at work", "the author calls communication essential")],
       "Fragmented days and the cost of interruptions."),
  IN=q("It can be inferred that, in an 'instant reply' culture, an employee may be judged",
       "more by visible responsiveness than by actual output",
       [("strictly by the quality of her completed projects", "the opposite"),
        ("by how rarely she attends meetings in the office", "not suggested"),
        ("by the number of days she works from home", "not suggested")],
       "'rewards responsiveness over results'."),
  TA=q("The final sentence of the passage carries a tone of",
       "wry correction of a common confusion",
       [("bitter despair about modern working life", "remedies have been offered"),
        ("lavish praise for hard-working employees", "it questions busyness"),
        ("detached indifference to the problem", "the author has argued a case")],
       "It neatly distinguishes busyness from productivity."),
  AE=q("Which of the following, if true, would most strengthen the claim about the cost of interruptions?",
       "Workers took about twenty minutes to refocus after brief interruptions.",
       [("Workers in open-plan offices reported making more friends at work.", "this concerns collaboration"),
        ("Most employees receive more messages each year than before.", "this shows volume, not cost"),
        ("Leaders who set an example are admired by their staff.", "irrelevant to the cost")],
       "A long refocusing time shows the cost exceeds the interruption."),
  VC=q(MEANS.format("pushed back"), "Resisted",
       [("Postponed", "another sense of 'push back'"), ("Moved backwards physically", "a literal sense"), ("Surrendered", "the opposite")],
       "They resisted the culture of constant interruption.", target="pushed back"),
  )

# ─────────────── P49 (MI ED TA AE PS) ───────────────
P("A city skyline of glass towers has become a symbol of modernity, and builders in hot countries have copied it "
  "eagerly. Yet a glass box in a tropical climate is in many ways a poor design. Large windows let in the sun, turning "
  "offices into greenhouses that must be cooled by air conditioners running from morning to night. The buildings look "
  "modern but behave wastefully, and the heat their air conditioners expel warms the streets outside.\n\nTraditional "
  "architecture in much of India solved the same problem differently. Thick walls of stone or earth absorbed heat during "
  "the day and released it slowly at night. Courtyards drew air through the house; deep verandas and latticed screens "
  "kept direct sun off the walls while letting in breezes and soft light. These buildings were not perfectly comfortable "
  "in every season, but they used little or no energy to stay liveable.\n\nSome contemporary architects have begun to "
  "combine such principles with modern materials. They orient buildings to avoid the harsh afternoon sun, shade windows "
  "with fins or screens, use courtyards and high ceilings to move air, and choose materials that store heat rather than "
  "admitting it. Buildings designed in this way can need far less air conditioning without looking old-fashioned.\n\n"
  "The obstacles are partly practical, since such design requires thought about each site, and partly cultural. Clients "
  "often equate glass with prestige. Changing that perception may matter as much as any technical advance. A building "
  "that keeps cool by its design, rather than by consuming power, deserves to be seen as more modern, not less.",
  MI=q("Which statement best expresses the author's main argument?",
       "Climate-wise design, not glass, should define modern buildings in hot countries.",
       [("Air conditioning is the most efficient way to cool tropical buildings.", "the author calls this wasteful"),
        ("Traditional houses were perfectly comfortable in every season of the year.", "the author denies this"),
        ("Glass towers should be banned by law in all tropical cities at once.", "no ban is proposed")],
       "Design that stays cool should be seen as modern."),
  ED=q("According to the passage, how did thick walls help traditional buildings?",
       "They absorbed heat by day and released it slowly at night.",
       [("They reflected all sunlight back into the street outside.", "not stated"),
        ("They allowed breezes to blow through the house freely.", "courtyards did this"),
        ("They kept out light so that the rooms stayed dark.", "screens let in soft light")],
       "'absorbed heat during the day and released it slowly at night'."),
  TA=q("The author's attitude towards glass towers in hot climates is",
       "critical of their practicality despite prestige",
       [("admiring of them as triumphs of design", "'a poor design'"),
        ("neutral about their various merits and faults", "the author takes a clear stance"),
        ("hostile to all modern building materials", "the author welcomes modern materials")],
       "'The buildings look modern but behave wastefully.'"),
  AE=q("The author's final sentence seeks mainly to",
       "redefine what should count as 'modern' in architecture",
       [("argue that old buildings should be preserved as museums", "not the point"),
        ("prove that glass is cheaper than stone or earth", "not argued"),
        ("show that air conditioners are becoming more efficient", "not argued")],
       "A building that cools by design 'deserves to be seen as more modern'."),
  PS=q(SAME.format("orient") + " (in 'They orient buildings')", "Position",
       [("Decorate", "not the meaning"), ("Demolish", "unrelated"), ("Insure", "unrelated")],
       "To orient a building is to position it in relation to the sun.", target="orient"),
  )

# ─────────────── P50 (ED IN AE PS VC) ───────────────
P("Statistics have a reputation for coldness. A number seems to strip away the particular face and story and leave "
  "only a count. Yet the history of public health suggests that counting can be an act of care. Deaths that are not "
  "recorded cannot be prevented, because no one knows they are happening. A rise in infant deaths in one district, "
  "visible only when births and deaths are reliably registered, can prompt an investigation that saves many lives.\n\n"
  "For this reason, the quality of a country's basic data matters more than it might seem. If many deaths are never "
  "registered, or registered without a cause, officials may misjudge which diseases are most deadly and spend money in "
  "the wrong places. If a survey of household spending is badly designed, estimates of poverty may be far off, and "
  "families who need help may be left out of welfare schemes. The errors are invisible in a single figure, but they "
  "shape decisions affecting millions.\n\nData can also be misused. A government that wishes to appear successful may "
  "delay or suppress unwelcome numbers, revise methods to produce better results, or present only those figures that "
  "flatter it. Once citizens suspect that statistics are manipulated, they cease to trust even honest figures, and "
  "public debate loses a common basis of fact.\n\nProtecting statistics therefore requires more than technical skill. It "
  "requires independent statistical offices, the publication of methods and raw data so that others can check them, "
  "and a political culture in which bad news is not shot as the messenger. A trustworthy number is a public good, built "
  "slowly and destroyed quickly.",
  ED=q("According to the passage, what can follow when many deaths are registered without a cause?",
       "Officials may misjudge which diseases are most deadly.",
       [("Families may be wrongly added to welfare schemes.", "that follows from poor spending surveys"),
        ("Infant deaths in the district will automatically fall.", "not stated"),
        ("Statistical offices will lose their independence.", "not stated")],
       "'officials may misjudge which diseases are most deadly and spend money in the wrong places'."),
  IN=q("The author's phrase 'bad news is not shot as the messenger' most likely implies that",
       "unwelcome figures should not bring punishment on those who report them",
       [("statisticians should avoid reporting unwelcome findings at all", "the opposite is urged"),
        ("governments should employ more messengers to spread data", "a literal misreading"),
        ("bad news is generally less accurate than good news is", "not suggested")],
       "An inversion of 'shooting the messenger': those who bring bad news should not be blamed."),
  AE=q("The claim that a trustworthy number is 'built slowly and destroyed quickly' suggests that",
       "credibility lost through manipulation is hard to regain",
       [("statistical offices take many years to construct physically", "too literal"),
        ("honest figures are usually published more slowly than false ones", "not the point"),
        ("raw data are deleted soon after they have been published", "not suggested")],
       "Once citizens suspect manipulation, 'they cease to trust even honest figures'."),
  PS=q(OPP.format("suppress") + " (in 'delay or suppress unwelcome numbers')", "Disclose",
       [("Conceal", "a synonym"), ("Withhold", "a synonym"), ("Stifle", "a synonym")],
       "To suppress figures is to conceal them; opposite: disclose.", target="suppress"),
  VC=q(MEANS.format("flatter") + " (in 'figures that flatter it')", "Show it in an unduly favourable light",
       [("Make it physically smaller and level", "the adjective 'flat'"), ("Praise it insincerely to its face", "a personal sense, not about figures"), ("Reduce its spending on surveys", "unrelated")],
       "Flattering figures make the government look better than it is.", target="flatter"),
  )

# ─────────────── P51 (MI IN TA PS VC) ───────────────
P("Most of us assume that we see the world as it is. Light enters the eye, the brain registers what is there, and we "
  "perceive it. Research on perception suggests a more surprising picture. The brain does not passively record; it "
  "constantly predicts. Using past experience, it forms expectations about what it is likely to see and hear, and it "
  "attends mainly to the gap between those expectations and what arrives. What we perceive is, to a considerable degree, "
  "the brain's best guess.\n\nThis explains why we can read a sentence with a missing letter without noticing, or "
  "recognise a friend's voice on a crackling phone line. It also explains some of our errors. A witness to a sudden "
  "event may 'see' what he expected to see rather than what occurred. A proofreader reading her own work may miss a "
  "repeated word, because she knows what she meant to write and her brain supplies it.\n\nThe idea has implications "
  "beyond the laboratory. If perception is shaped by expectation, then two people with different experiences may "
  "genuinely perceive the same scene differently, each sincerely convinced that they are simply seeing what is there. "
  "Disagreements that look like stubbornness may sometimes reflect different predictions rather than bad faith.\n\nNone "
  "of this means that reality is merely a matter of opinion. Predictions are constantly corrected by evidence, and a "
  "brain whose guesses were often wrong would not keep its owner alive for long. But it does suggest a certain humility. "
  "What feels like direct observation is already an interpretation, and it is worth asking, now and then, what one "
  "expected to find.",
  MI=q("Which of the following best states the main idea of the passage?",
       "Perception is shaped by the brain's predictions, which calls for humility.",
       [("Perception is a passive, faithful record of whatever reaches the eye.", "the passage rejects this"),
        ("Reality is merely a matter of personal opinion and expectation.", "the author denies this"),
        ("Eyewitnesses are always unreliable and should never be believed.", "too sweeping")],
       "The brain predicts; humility follows."),
  IN=q("It can be inferred that a proofreader would more easily catch errors in a stranger's text because",
       "she has weaker expectations of what the text should say",
       [("strangers make far more spelling mistakes than she does", "not suggested"),
        ("her eyes register more light when the text is unfamiliar", "not the mechanism"),
        ("her brain stops making predictions while she is working", "the brain always predicts")],
       "With her own work, 'she knows what she meant to write and her brain supplies it'."),
  TA=q("The author's closing recommendation is offered in a tone of",
       "gentle intellectual modesty",
       [("stern moral condemnation", "no one is condemned"), ("playful mockery of scientists", "scientists are not mocked"), ("anxious alarm about the senses", "the tone is calm")],
       "'it does suggest a certain humility'."),
  PS=q(SAME.format("sincerely"), "Genuinely",
       [("Deceitfully", "the opposite"), ("Loudly", "unrelated"), ("Briefly", "unrelated")],
       "Sincerely convinced = genuinely convinced.", target="sincerely"),
  VC=q(MEANS.format("bad faith"), "Deliberate dishonesty",
       [("Weak religious belief", "a literal misreading of 'faith'"), ("Poor eyesight", "unrelated"), ("Simple ignorance", "ignorance is not dishonesty")],
       "Disagreement may reflect different predictions, not intent to deceive.", target="bad faith"),
  )

# ─────────────── P52 (MI ED TA AE VC) ───────────────
P("Few policies sound as uncontroversial as encouraging people to save. Savings fund investment, protect households "
  "against shocks and provide for old age. Yet the paradox of thrift, an idea associated with economists of the last "
  "century, warns that what is sensible for one household can be harmful when everyone does it at once.\n\nThe "
  "reasoning runs as follows. If a single family spends less and saves more, it becomes more secure, and the rest of "
  "the economy barely notices. But if, during a downturn, millions of families cut their spending at the same time, "
  "shops sell less, factories reduce output and workers lose their jobs. Incomes fall, and families may end up unable to "
  "save as much as they intended. The attempt to save collectively can thus reduce total saving, deepening the downturn "
  "it was meant to guard against.\n\nThe paradox does not imply that saving is bad. In normal times, savings channelled "
  "through banks into productive investment help an economy grow. The danger arises in particular circumstances: when "
  "demand is already weak and businesses, fearful of the future, will not borrow and invest the money that households "
  "set aside. It is in such periods that many economists argue governments should spend more, to make up for the "
  "shortfall in private demand.\n\nCritics object that such spending can leave governments with heavy debts and that "
  "households may save even more if they expect higher taxes later. The debate remains lively. What the paradox teaches "
  "beyond dispute is a broader lesson: in an economy, as in a crowded theatre, an action that is rational for one person "
  "may produce chaos when everyone takes it.",
  MI=q("The passage is primarily concerned with",
       "how sensible saving by each can harm an economy in a slump",
       [("urging households to stop saving money altogether", "'The paradox does not imply that saving is bad'"),
        ("proving that government spending never leads to debt", "critics' objection is acknowledged"),
        ("describing the history of banking in the last century", "not described")],
       "The paradox of thrift and its conditions."),
  ED=q("According to the passage, when does the danger described by the paradox chiefly arise?",
       "When demand is weak and firms will not borrow to invest",
       [("When banks channel savings into productive investment", "that is normal times"),
        ("When households expect taxes to fall in the future", "the critics mention higher taxes"),
        ("When a single family decides to save more of its income", "one family barely matters")],
       "'when demand is already weak and businesses … will not borrow and invest'."),
  TA=q("The author's treatment of the critics' objection is best described as",
       "fair, presenting it without settling the dispute",
       [("scornful, dismissing it as plainly foolish", "the author says the debate remains lively"),
        ("enthusiastic, adopting it as the author's own view", "the author does not adopt it"),
        ("evasive, mentioning it only to change the subject", "it is stated clearly")],
       "'The debate remains lively.'"),
  AE=q("The analogy of a 'crowded theatre' is used to illustrate that",
       "an act rational for one can cause chaos when all do it",
       [("economies collapse whenever people visit theatres together", "too literal"),
        ("theatres should be designed with more emergency exits", "not the point"),
        ("governments must control where people may gather", "not argued")],
       "Everyone rushing for the exit at once is the collective-action point."),
  VC=q(MEANS.format("make up for"), "Compensate for",
       [("Invent an excuse for", "the sense of 'make up' a story"), ("Apply cosmetics to", "another sense of 'make-up'"), ("Reconcile after a quarrel", "another sense of 'make up'")],
       "Government spending compensates for weak private demand.", target="make up for"),
  )

# ─────────────── P53 (MI ED IN AE PS) ───────────────
P("When a dam is proposed on a river, the debate usually turns on numbers: megawatts of power, hectares to be "
  "irrigated, villages to be submerged. These figures matter, but they rarely capture everything at stake. A river is "
  "not merely a volume of water to be stored and released. It carries sediment that builds up deltas and fertilises "
  "floodplains, supports fish whose life cycles depend on seasonal floods, and sustains communities whose livelihoods "
  "and rituals are bound up with its flow.\n\nDams interrupt these processes in ways that may not appear for decades. "
  "Sediment trapped behind a dam no longer reaches the delta, which may begin to shrink as the sea eats away at its edges. "
  "Fish that migrated upstream to breed find their path blocked. Farmers downstream who relied on annual floods to "
  "renew their soil must buy fertiliser instead. These costs are borne largely by people far from the dam, who seldom "
  "have a voice in the decision.\n\nNone of this means that dams should never be built. Many have brought power, "
  "irrigation and flood control on which millions now depend. The argument is rather that their full costs should be "
  "counted before the decision is taken, and that those who will bear them should be heard. In some countries, rules "
  "now require that a minimum 'environmental flow' be released throughout the year, mimicking the river's natural "
  "rhythm to some extent.\n\nSuch measures are imperfect, and enforcing them is difficult when water is scarce and demand "
  "is high. But they reflect a shift in thinking: from treating a river as a pipeline to recognising it as a living "
  "system whose health affects everyone along its course.",
  MI=q("Which of the following best captures the author's position?",
       "A dam's full downstream costs should be weighed before it is approved.",
       [("Dams should never be built on rivers that support fisheries.", "the author does not oppose all dams"),
        ("Environmental flow rules have solved the problems caused by dams.", "they are called imperfect"),
        ("Power and irrigation matter more than any downstream effect.", "the author argues for counting both")],
       "Count the full costs and hear those who bear them."),
  ED=q("According to the passage, why may a delta begin to shrink after a dam is built?",
       "Sediment trapped behind the dam no longer reaches it.",
       [("Fish migrating upstream erode the banks of the delta.", "not stated"),
        ("Farmers downstream divert floodwater into their fields.", "not stated"),
        ("Environmental flows release too much water to the sea.", "not stated")],
       "'Sediment trapped behind a dam no longer reaches the delta'."),
  IN=q("The contrast between a 'pipeline' and a 'living system' suggests that the older view of rivers",
       "saw them chiefly as channels carrying water to users",
       [("ignored the electricity that dams generate from water", "power was central to the old view"),
        ("was based on a detailed study of fish and sediment", "the reverse"),
        ("treated rivers as sacred and untouchable by engineers", "not suggested")],
       "A pipeline merely conveys water; a living system has its own health."),
  AE=q("The author's statement that downstream people 'seldom have a voice' supports the argument that",
       "costs fall on those excluded from the decision",
       [("dams provide little power to cities near the river", "not argued"),
        ("downstream farmers are unwilling to buy fertiliser", "not argued"),
        ("environmental flows are easy to enforce in dry years", "the author says they are hard to enforce")],
       "The burden and the decision-making are separated."),
  PS=q(SAME.format("mimicking"), "Imitating",
       [("Opposing", "not the meaning"), ("Measuring", "unrelated"), ("Mocking cruelly", "a narrower, hostile sense")],
       "The flow imitates the natural rhythm.", target="mimicking"),
  )

# ─────────────── P54 (ED IN TA PS VC) ───────────────
P("Writers on success are fond of stories about people who persisted against the odds: the inventor who failed a "
  "thousand times before his light bulb worked, the author rejected by every publisher until the last one said yes. "
  "The moral is that persistence pays. What such stories leave out are the far more numerous people who persisted just "
  "as hard and never succeeded. Their stories are not told, because there is no triumph to report.\n\nThis selective "
  "telling is a form of what statisticians call survivorship bias: drawing conclusions from the cases that survived some "
  "process while ignoring those that did not. A famous example comes from wartime. Analysts studying bombers returning "
  "from missions noticed where they had been hit and proposed adding armour to those areas. A sharper observer pointed "
  "out that the planes which mattered were the ones that had not returned. The places where returning planes had no "
  "holes were precisely the places where a hit was fatal.\n\nThe bias appears wherever failures quietly disappear. Mutual "
  "funds that perform badly are closed or merged, so the funds still advertised look better than the average fund "
  "really was. Old buildings seem better built than new ones partly because the badly built old ones have long since "
  "fallen down.\n\nThe remedy is not to stop admiring persistence but to ask, of any story of success, what happened to "
  "those who tried the same thing and failed. Without that question, we risk learning the wrong lessons, and copying "
  "habits that may have had little to do with the outcome we envy.",
  ED=q("According to the passage, why did the 'sharper observer' disagree with the analysts?",
       "The bombers that were lost mattered more than those that returned.",
       [("Armour made the bombers too heavy to complete missions.", "not stated"),
        ("Returning bombers had been hit in too many places to study.", "not stated"),
        ("Analysts had counted the holes in the planes incorrectly.", "the counting is not faulted")],
       "'the planes which mattered were the ones that had not returned'."),
  IN=q("It can be inferred that, on the sharper observer's reasoning, armour should be added to",
       "the areas where returning bombers showed no damage",
       [("the areas where returning bombers were hit most often", "that was the analysts' mistaken proposal"),
        ("every part of the bomber in equal thickness", "not suggested"),
        ("only the bombers that had already been lost", "lost planes cannot be armoured")],
       "Hits there were fatal, so those planes never returned."),
  TA=q("The author's attitude towards stories of persistence is",
       "appreciative of persistence but wary of the lessons drawn",
       [("contemptuous of anyone who admires a persistent inventor", "'not to stop admiring persistence'"),
        ("entirely convinced that persistence guarantees success", "the author highlights failures"),
        ("uninterested in why some people succeed and others fail", "the passage examines exactly this")],
       "The remedy keeps admiration but adds a question."),
  PS=q(OPP.format("fatal"), "Harmless",
       [("Deadly", "a synonym"), ("Lethal", "a synonym"), ("Mortal", "a synonym")],
       "A fatal hit is deadly; opposite: harmless.", target="fatal"),
  VC=q(MEANS.format("against the odds"), "Despite a small chance of success",
       [("In opposition to strange people", "a misreading of 'odds'"), ("By gambling with money", "a betting sense"), ("With unequal numbers", "not the sense")],
       "They persisted although success was unlikely.", target="against the odds"),
  )

# ─────────────── P55 (MI IN TA AE VC) ───────────────
P("A language, it is often said, dies with its last speaker. More often, it fades long before that. Parents who speak "
  "a minority language stop using it with their children, hoping to spare them the disadvantage of a tongue that brings "
  "no jobs and invites mockery at school. The children understand their grandparents but answer in the dominant "
  "language. Within two generations, the language survives only in songs half remembered and a few words used at "
  "festivals.\n\nIndia is home to hundreds of languages, many spoken by small communities, and a number of them are "
  "considered endangered. Each carries knowledge that exists nowhere else: names for plants and their uses, ways of "
  "describing kinship, oral histories and a particular way of carving up experience. When such a language disappears, "
  "that knowledge is not usually translated into another tongue; it simply ceases to be passed on.\n\nEfforts to "
  "preserve endangered languages take several forms. Linguists record speakers and compile dictionaries and grammars. "
  "Some schools teach young children in their home language in the early years. Community radio and online videos give "
  "the language a modern presence. Such efforts can succeed, but only if the community itself wants the language to "
  "live. Recording a language preserves it as a specimen; only use preserves it as a living thing.\n\nThe decision of a "
  "parent to speak the dominant language at home is not foolish. It reflects real pressures. The task for policy is to "
  "change those pressures, by ensuring that knowing a minority language is a source of pride and opportunity rather "
  "than of disadvantage, so that bilingual children need not choose between their grandparents and their future.",
  MI=q("The author's central argument is that",
       "endangered languages live only if speaking them is no handicap",
       [("parents who abandon minority languages are acting foolishly", "the author says they are not foolish"),
        ("recording and dictionaries are enough to save a language", "'only use preserves it as a living thing'"),
        ("children should be taught only in the dominant language", "the opposite is implied")],
       "Change the pressures so that use continues."),
  IN=q("The contrast between a 'specimen' and a 'living thing' implies that a language preserved only in recordings",
       "can be studied but no longer grows through everyday use",
       [("will soon be spoken again by large numbers of children", "not implied"),
        ("is more accurate than the language as people speak it", "not the point"),
        ("must be translated into the dominant language at once", "not suggested")],
       "A specimen is preserved but inert."),
  TA=q("The author's attitude towards parents who stop using a minority language at home is",
       "understanding of the pressures that drive them",
       [("harshly judgemental of their misplaced priorities", "'not foolish'"),
        ("indifferent to the reasons behind their choice", "the author explains the reasons"),
        ("admiring of them as champions of their culture", "they are abandoning it")],
       "'It reflects real pressures.'"),
  AE=q("Which of the following, if true, would most support the author's proposed policy?",
       "Where a minority language helped in jobs, more parents kept speaking it at home.",
       [("Linguists in several states have compiled dictionaries of minority languages.", "this concerns recording, not pressures"),
        ("Many endangered languages have names for plants unknown to other languages.", "this shows value, not the effect of policy"),
        ("Community radio stations broadcast mostly in the dominant regional language.", "irrelevant to pressures on parents")],
       "Changing incentives altered parents' choices."),
  VC=q(MEANS.format("carving up experience"), "Dividing up the world",
       [("Sculpting wood or stone", "a literal sense"), ("Sharing out food at feasts", "a literal sense"), ("Forgetting one's own past", "unrelated")],
       "Each language categorises experience in its own way.", target="carving up"),
  )

# ─────────────── P56 (MI ED TA AE PS) ───────────────
P("It is easy to mistake the absence of complaint for the presence of satisfaction. A company that receives few "
  "complaints about a product may conclude that customers are happy, when in fact many have simply stopped buying it "
  "without saying why. A government office that receives few grievances may believe its services work well, when people "
  "have learned that complaining achieves nothing. Silence, in such cases, is not approval but resignation.\n\nThis is "
  "why well-designed feedback systems do more than wait for complaints. They seek out the views of those who have "
  "stopped using a service, make it easy and safe to report problems, and show that reports lead to action. When people "
  "see that a complaint produces a response, they are more likely to complain again, and the number of recorded "
  "grievances may rise even as the service improves. A manager who judged performance only by complaint numbers would "
  "be misled in both directions.\n\nThe same logic applies in schools, workplaces and families. A child who has stopped "
  "asking questions in class may not have understood everything; she may have concluded that asking is pointless or "
  "embarrassing. An employee who no longer raises concerns may be content, or may already be looking for another job.\n\n"
  "Listening well therefore requires more than being available. It requires noticing who has fallen silent, asking "
  "questions that invite honest answers and responding in ways that show the answers mattered. Organisations that do "
  "this sometimes find, uncomfortably, that their quiet was hiding problems. But a problem that is heard can be fixed; "
  "one that is hidden behind silence only grows.",
  MI=q("Which statement best captures the main point of the passage?",
       "Silence often signals resignation, so listening must be active and responsive.",
       [("A rise in complaints always shows that a service has become worse.", "the passage says it may rise as service improves"),
        ("Customers who stop buying a product have usually found it satisfactory.", "the opposite is implied"),
        ("Organisations should discourage complaints to protect staff morale.", "the passage urges inviting them")],
       "Absence of complaint is not satisfaction."),
  ED=q("According to the passage, what may happen to recorded grievances when a service starts responding to them?",
       "They may rise even as the service improves.",
       [("They will fall at once to almost nothing.", "the passage says they may rise"),
        ("They will be ignored by the office managers.", "not stated"),
        ("They will be replaced by online surveys.", "not stated")],
       "'the number of recorded grievances may rise even as the service improves'."),
  TA=q("The word 'uncomfortably' in the last paragraph conveys",
       "candid recognition that honest feedback can be unwelcome",
       [("strong disapproval of organisations that seek any feedback", "the author favours seeking feedback"),
        ("amusement at the discomfort felt by managers and staff", "there is no amusement"),
        ("doubt that problems revealed by feedback can be fixed", "'a problem that is heard can be fixed'")],
       "The author admits the cost of listening honestly."),
  AE=q("The author's claim that a manager judging by complaint numbers 'would be misled in both directions' means that",
       "low counts may hide problems; high ones may follow gains",
       [("complaint numbers are always too high and too low at once", "a literal misreading"),
        ("managers misread complaints from customers and from staff", "not the two directions meant"),
        ("complaints rise in winter and fall in summer every year", "unrelated")],
       "Silence hides problems; responsiveness raises recorded complaints."),
  PS=q(SAME.format("resignation") + " (in 'not approval but resignation')", "Acceptance of the inevitable",
       [("Leaving one's job formally", "another sense of 'resignation'"), ("Strong anger and protest", "the opposite attitude"), ("Signing a document again", "a misreading")],
       "People have given up expecting change.", target="resignation"),
  )

# ─────────────── assembly ───────────────
COUNT = {s: 0 for s in SKILLS}


def band_level(n):
    """n = 1-based appearance of a skill: 1–8 B1·L1, 9–16 B1·L2, 17–24 B2·L2, 25–32 B2·L3, 33–36 B3·L3, 37–40 B3·L4."""
    for top, bl in ((8, (1, "L1")), (16, (1, "L2")), (24, (2, "L2")), (32, (2, "L3")), (36, (3, "L3")), (40, (3, "L4"))):
        if n <= top:
            return bl
    raise AssertionError(n)


GIDS = []
for p, (text, qs) in enumerate(PASSAGES):
    need = [s for i, s in enumerate(SKILLS) if i not in (p % 7, (p + 3) % 7)]
    assert sorted(qs) == sorted(need), (p + 1, sorted(qs), need)
    gid = f"ENRRC-P{p + 1:02d}"
    X.passage(gid, text)
    GIDS.append(gid)
    for s in need:
        stem, key, wrongs, why, target = qs[s]
        COUNT[s] += 1
        band, level = band_level(COUNT[s])
        X.mcq(SLUG[s], band, level, f"{LEAD}\n\n{text}\n\n{stem}", key, wrongs, why, RULE[s][0], RULE[s][1],
              target=target, group=gid)
assert len(PASSAGES) == 56 and all(v == 40 for v in COUNT.values()), (len(PASSAGES), COUNT)
X.finish(rc_groups=GIDS)
