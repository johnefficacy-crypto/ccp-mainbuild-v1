"""QRE-ENG-REF-VOC builder (EN-REF-1): Vocabulary — 5 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every sentence and option set
here is original. Every item is built with ``target=`` so it is its own variant family (ENR-d) and is
checked by novelty rule (iv) (target word + answer pairing).
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from enref_common import EnBatch  # noqa: E402

X = EnBatch("VOC")

AN = "eng-antonyms-af017948"
CF = "eng-commonly-confused-word-pairs-f6bc9a52"
RG = "eng-formal-and-business-register-f2975b74"
OW = "eng-one-word-substitution-13964bb4"
SY = "eng-synonyms-6113204e"


def cap(w):
    return w[0].upper() + w[1:]


def syn(word, key, wrongs, why):
    return ("V", word, f"Choose the word most similar in meaning to **{word}**.", cap(key),
            [(cap(w), e) for w, e in wrongs], why)


def ant(word, key, wrongs, why):
    return ("V", word, f"Choose the word most nearly OPPOSITE in meaning to **{word}**.", cap(key),
            [(cap(w), e) for w, e in wrongs], why)


def ows(defn, key, wrongs, why):
    return ("V", key, f"Choose the one word for: '{defn}'.", key, wrongs, why)


def cf(key, sent, wrongs, why):
    return ("V", key, f"Choose the word that correctly fills the blank:\n\n'{sent}'", key, wrongs, why)


RGQ = "Choose the most formal replacement for the part in bold, suitable for official correspondence."


def rg(target, sent, key, wrongs, why):
    return ("V", target, f"{RGQ}\n\n'{sent}'", key, wrongs, why)


def rgq(target, stem, key, wrongs, why):
    return ("V", target, stem, key, wrongs, why)


# ════════════════════════ Synonyms ════════════════════════
R_SY = {"*": ("Find the option that can replace the word in a sentence without changing its meaning", "An antonym or a look-alike word placed among the options.")}
ROWS_SY = [
    syn("brave", "courageous", [("timid", "the opposite"), ("lazy", "unrelated"), ("clever", "unrelated")], "brave = courageous."),
    syn("begin", "start", [("finish", "the opposite"), ("stop", "the opposite"), ("delay", "postpone, not begin")], "begin = start."),
    syn("huge", "enormous", [("tiny", "the opposite"), ("narrow", "describes width only"), ("brief", "describes time")], "huge = enormous."),
    syn("rich", "wealthy", [("poor", "the opposite"), ("healthy", "unrelated"), ("polite", "unrelated")], "rich = wealthy."),
    syn("silent", "quiet", [("noisy", "the opposite"), ("angry", "unrelated"), ("busy", "unrelated")], "silent = quiet."),
    syn("happy", "joyful", [("sad", "the opposite"), ("tired", "unrelated"), ("hungry", "unrelated")], "happy = joyful."),
    syn("quick", "fast", [("slow", "the opposite"), ("late", "unrelated to speed of action"), ("heavy", "unrelated")], "quick = fast."),
    syn("easy", "simple", [("difficult", "the opposite"), ("costly", "unrelated"), ("rough", "unrelated")], "easy = simple."),
    syn("assist", "help", [("hinder", "the opposite"), ("follow", "unrelated"), ("refuse", "the opposite")], "assist = help."),
    syn("fragile", "delicate", [("sturdy", "the opposite"), ("heavy", "unrelated"), ("rigid", "stiff, not easily broken")], "fragile = easily broken, delicate."),
    syn("vacant", "empty", [("occupied", "the opposite"), ("crowded", "the opposite"), ("locked", "a locked room may be full")], "vacant = empty."),
    syn("accurate", "correct", [("faulty", "the opposite"), ("rough", "approximate, the opposite"), ("quick", "unrelated")], "accurate = correct."),
    syn("obtain", "get", [("lose", "the opposite"), ("give", "the opposite"), ("sell", "the opposite direction")], "obtain = get."),
    syn("conceal", "hide", [("reveal", "the opposite"), ("display", "the opposite"), ("show", "the opposite")], "conceal = hide."),
    syn("rapid", "swift", [("sluggish", "the opposite"), ("steady", "even, not fast"), ("gentle", "unrelated")], "rapid = swift."),
    syn("courteous", "polite", [("rude", "the opposite"), ("shy", "unrelated"), ("proud", "unrelated")], "courteous = polite."),
    syn("abundant", "plentiful", [("scarce", "the opposite"), ("costly", "unrelated"), ("rare", "the opposite")], "abundant = plentiful."),
    syn("hostile", "unfriendly", [("friendly", "the opposite"), ("timid", "unrelated"), ("eager", "unrelated")], "hostile = unfriendly."),
    syn("genuine", "authentic", [("fake", "the opposite"), ("rare", "unrelated"), ("costly", "unrelated")], "genuine = authentic."),
    syn("diminish", "decrease", [("increase", "the opposite"), ("maintain", "keep the same"), ("improve", "unrelated")], "diminish = decrease."),
    syn("obstinate", "stubborn", [("flexible", "the opposite"), ("obedient", "the opposite"), ("shy", "unrelated")], "obstinate = stubborn."),
    syn("trivial", "insignificant", [("crucial", "the opposite"), ("serious", "the opposite"), ("costly", "unrelated")], "trivial = unimportant."),
    syn("vigilant", "watchful", [("careless", "the opposite"), ("sleepy", "the opposite"), ("idle", "unrelated")], "vigilant = watchful."),
    syn("reluctant", "unwilling", [("eager", "the opposite"), ("ready", "the opposite"), ("keen", "the opposite")], "reluctant = unwilling."),
    syn("frugal", "economical", [("lavish", "the opposite"), ("wasteful", "the opposite"), ("greedy", "wanting more, not spending less")], "frugal = sparing, economical."),
    syn("benevolent", "kind", [("cruel", "the opposite"), ("mean", "the opposite"), ("selfish", "the opposite")], "benevolent = kind, well-meaning."),
    syn("eloquent", "articulate", [("inarticulate", "the opposite"), ("silent", "unrelated"), ("clumsy", "unrelated")], "eloquent = fluent and persuasive."),
    syn("tranquil", "calm", [("turbulent", "the opposite"), ("noisy", "the opposite"), ("busy", "the opposite")], "tranquil = calm."),
    syn("lethargic", "sluggish", [("energetic", "the opposite"), ("lively", "the opposite"), ("alert", "the opposite")], "lethargic = sluggish."),
    syn("audacious", "bold", [("timid", "the opposite"), ("cautious", "the opposite"), ("meek", "the opposite")], "audacious = daringly bold."),
    syn("inevitable", "unavoidable", [("uncertain", "the opposite"), ("unlikely", "the opposite"), ("optional", "the opposite")], "inevitable = unavoidable."),
    syn("scrutinise", "examine", [("ignore", "the opposite"), ("overlook", "the opposite"), ("skim", "to look at quickly, not closely")], "scrutinise = examine closely."),
    syn("ubiquitous", "pervasive", [("rare", "the opposite"), ("scarce", "the opposite"), ("hidden", "unrelated")], "ubiquitous = found everywhere."),
    syn("recalcitrant", "defiant", [("obedient", "the opposite"), ("docile", "the opposite"), ("compliant", "the opposite")], "recalcitrant = stubbornly defiant."),
    syn("pragmatic", "practical", [("idealistic", "the opposite"), ("theoretical", "the opposite"), ("impractical", "the opposite")], "pragmatic = practical."),
    syn("ostracise", "exclude", [("welcome", "the opposite"), ("embrace", "the opposite"), ("include", "the opposite")], "ostracise = shut out from a group."),
    syn("innocuous", "harmless", [("harmful", "the opposite"), ("toxic", "the opposite"), ("offensive", "the opposite")], "innocuous = harmless."),
    syn("parsimonious", "stingy", [("lavish", "the opposite"), ("generous", "the opposite"), ("prodigal", "the opposite")], "parsimonious = very mean with money."),
    syn("equivocal", "ambiguous", [("clear", "the opposite"), ("explicit", "the opposite"), ("definite", "the opposite")], "equivocal = open to more than one reading."),
    syn("vindicate", "exonerate", [("accuse", "the opposite"), ("condemn", "the opposite"), ("blame", "the opposite")], "vindicate = clear of blame."),
]

# ════════════════════════ Antonyms ════════════════════════
R_AN = {"*": ("Fix the word's meaning first, then find the option that means its reverse; synonyms are planted among the options", "Choosing a synonym because it looks familiar.")}
ROWS_AN = [
    ant("early", "late", [("soon", "close in meaning"), ("quick", "unrelated"), ("first", "close in meaning")], "early ↔ late."),
    ant("strong", "weak", [("powerful", "a synonym"), ("tall", "unrelated"), ("sturdy", "a synonym")], "strong ↔ weak."),
    ant("accept", "reject", [("receive", "a synonym"), ("take", "a synonym"), ("agree", "close in meaning")], "accept ↔ reject."),
    ant("cheap", "expensive", [("inexpensive", "a synonym"), ("low", "close in meaning"), ("small", "unrelated")], "cheap ↔ expensive."),
    ant("friend", "enemy", [("companion", "a synonym"), ("partner", "close in meaning"), ("neighbour", "unrelated")], "friend ↔ enemy."),
    ant("inside", "outside", [("within", "a synonym"), ("indoor", "close in meaning"), ("inner", "close in meaning")], "inside ↔ outside."),
    ant("increase", "decrease", [("raise", "a synonym"), ("grow", "a synonym"), ("expand", "a synonym")], "increase ↔ decrease."),
    ant("polite", "rude", [("courteous", "a synonym"), ("gentle", "close in meaning"), ("kind", "close in meaning")], "polite ↔ rude."),
    ant("arrive", "depart", [("reach", "a synonym"), ("come", "a synonym"), ("enter", "close in meaning")], "arrive ↔ depart."),
    ant("permanent", "temporary", [("lasting", "a synonym"), ("fixed", "close in meaning"), ("stable", "close in meaning")], "permanent ↔ temporary."),
    ant("expand", "contract", [("enlarge", "a synonym"), ("widen", "a synonym"), ("extend", "a synonym")], "expand ↔ contract."),
    ant("maximum", "minimum", [("highest", "a synonym"), ("utmost", "a synonym"), ("greatest", "a synonym")], "maximum ↔ minimum."),
    ant("import", "export", [("purchase", "buying, not the reverse of importing"), ("bring", "close in meaning"), ("receive", "close in meaning")], "import ↔ export."),
    ant("humble", "arrogant", [("modest", "a synonym"), ("meek", "close in meaning"), ("simple", "close in meaning")], "humble ↔ arrogant."),
    ant("optimist", "pessimist", [("hopeful", "close in meaning"), ("dreamer", "close in meaning"), ("believer", "unrelated")], "optimist ↔ pessimist."),
    ant("visible", "invisible", [("clear", "close in meaning"), ("obvious", "close in meaning"), ("apparent", "a synonym")], "visible ↔ invisible."),
    ant("praise", "criticise", [("applaud", "a synonym"), ("admire", "close in meaning"), ("commend", "a synonym")], "praise ↔ criticise."),
    ant("scarce", "abundant", [("rare", "a synonym"), ("meagre", "close in meaning"), ("sparse", "close in meaning")], "scarce ↔ abundant."),
    ant("reveal", "conceal", [("disclose", "a synonym"), ("expose", "a synonym"), ("show", "a synonym")], "reveal ↔ conceal."),
    ant("voluntary", "compulsory", [("optional", "a synonym"), ("willing", "close in meaning"), ("free", "close in meaning")], "voluntary ↔ compulsory."),
    ant("artificial", "natural", [("synthetic", "a synonym"), ("man-made", "a synonym"), ("fake", "close in meaning")], "artificial ↔ natural."),
    ant("shallow", "deep", [("superficial", "a synonym"), ("thin", "close in meaning"), ("low", "close in meaning")], "shallow ↔ deep."),
    ant("timid", "bold", [("shy", "a synonym"), ("fearful", "a synonym"), ("meek", "close in meaning")], "timid ↔ bold."),
    ant("tedious", "interesting", [("boring", "a synonym"), ("dull", "a synonym"), ("tiresome", "a synonym")], "tedious ↔ interesting."),
    ant("frugal", "extravagant", [("thrifty", "a synonym"), ("sparing", "a synonym"), ("careful", "close in meaning")], "frugal ↔ extravagant."),
    ant("obscure", "renowned", [("unknown", "a synonym"), ("vague", "a synonym"), ("hidden", "close in meaning")], "obscure (little known) ↔ renowned."),
    ant("prolong", "curtail", [("extend", "a synonym"), ("lengthen", "a synonym"), ("delay", "close in meaning")], "prolong ↔ curtail."),
    ant("hostile", "amicable", [("aggressive", "close in meaning"), ("unfriendly", "a synonym"), ("bitter", "close in meaning")], "hostile ↔ amicable."),
    ant("lenient", "strict", [("mild", "a synonym"), ("tolerant", "a synonym"), ("gentle", "close in meaning")], "lenient ↔ strict."),
    ant("affluent", "impoverished", [("wealthy", "a synonym"), ("prosperous", "a synonym"), ("rich", "a synonym")], "affluent ↔ impoverished."),
    ant("commend", "condemn", [("praise", "a synonym"), ("applaud", "a synonym"), ("approve", "close in meaning")], "commend ↔ condemn."),
    ant("transient", "enduring", [("fleeting", "a synonym"), ("brief", "a synonym"), ("passing", "a synonym")], "transient ↔ enduring."),
    ant("loquacious", "reticent", [("talkative", "a synonym"), ("chatty", "a synonym"), ("voluble", "a synonym")], "loquacious ↔ reticent."),
    ant("benign", "malignant", [("harmless", "a synonym"), ("gentle", "close in meaning"), ("kindly", "close in meaning")], "benign ↔ malignant."),
    ant("frivolous", "serious", [("silly", "a synonym"), ("trivial", "a synonym"), ("playful", "close in meaning")], "frivolous ↔ serious."),
    ant("mitigate", "aggravate", [("alleviate", "a synonym"), ("ease", "a synonym"), ("lessen", "a synonym")], "mitigate ↔ aggravate."),
    ant("cogent", "unconvincing", [("persuasive", "a synonym"), ("compelling", "a synonym"), ("forceful", "close in meaning")], "cogent ↔ unconvincing."),
    ant("diffident", "confident", [("shy", "a synonym"), ("timid", "a synonym"), ("modest", "close in meaning")], "diffident ↔ confident."),
    ant("nebulous", "distinct", [("vague", "a synonym"), ("hazy", "a synonym"), ("unclear", "a synonym")], "nebulous ↔ distinct."),
    ant("laudable", "reprehensible", [("praiseworthy", "a synonym"), ("admirable", "a synonym"), ("creditable", "a synonym")], "laudable ↔ reprehensible."),
]

# ════════════════════════ One-word substitution ════════════════════════
R_OW = {"*": ("Break the definition into its parts (who / what / where + action) and match the word's root", "Words that share a prefix or suffix (apiary / aviary, -cide, -phobia).")}
ROWS_OW = [
    ows("A person who writes poems", "Poet", [("Painter", "paints pictures"), ("Novelist", "writes novels"), ("Singer", "sings songs")], "Poet."),
    ows("A place where books are kept for reading", "Library", [("Laboratory", "a place for experiments"), ("Museum", "a place for exhibits"), ("Gallery", "a place for art")], "Library."),
    ows("One who flies an aircraft", "Pilot", [("Driver", "drives a vehicle on land"), ("Sailor", "works on a ship"), ("Engineer", "designs or maintains machines")], "Pilot."),
    ows("A place where bees are kept", "Apiary", [("Aviary", "a place for birds"), ("Aquarium", "a place for fish"), ("Kennel", "a place for dogs")], "apis = bee."),
    ows("A person who sells flowers", "Florist", [("Grocer", "sells food items"), ("Tailor", "makes clothes"), ("Jeweller", "sells jewellery")], "flora = flowers."),
    ows("A group of ships", "Fleet", [("Herd", "a group of cattle"), ("Flock", "a group of birds or sheep"), ("Swarm", "a group of insects")], "Fleet."),
    ows("One who repairs shoes", "Cobbler", [("Tailor", "makes clothes"), ("Carpenter", "works with wood"), ("Barber", "cuts hair")], "Cobbler."),
    ows("A period of ten years", "Decade", [("Century", "a hundred years"), ("Fortnight", "two weeks"), ("Millennium", "a thousand years")], "deca = ten."),
    ows("A place where birds are kept", "Aviary", [("Apiary", "a place for bees"), ("Kennel", "a place for dogs"), ("Stable", "a place for horses")], "avis = bird."),
    ows("That which cannot be seen", "Invisible", [("Illegible", "cannot be read"), ("Inaudible", "cannot be heard"), ("Invincible", "cannot be defeated")], "in- + visible."),
    ows("A doctor who treats skin diseases", "Dermatologist", [("Cardiologist", "treats the heart"), ("Neurologist", "treats the nervous system"), ("Ophthalmologist", "treats the eyes")], "derma = skin."),
    ows("A person who looks on the bright side of things", "Optimist", [("Pessimist", "expects the worst"), ("Realist", "sees things as they are"), ("Cynic", "doubts people's motives")], "Optimist."),
    ows("Animals that eat only plants", "Herbivores", [("Carnivores", "eat meat"), ("Omnivores", "eat both plants and meat"), ("Insectivores", "eat insects")], "herba = plant."),
    ows("Fear of heights", "Acrophobia", [("Claustrophobia", "fear of closed spaces"), ("Hydrophobia", "fear of water"), ("Agoraphobia", "fear of open or crowded places")], "acro = height."),
    ows("A speech made by an actor alone on stage, voicing thoughts", "Soliloquy", [("Dialogue", "a conversation between people"), ("Prologue", "an opening section"), ("Chorus", "a group speaking or singing together")], "solus = alone."),
    ows("A person who travels on foot", "Pedestrian", [("Passenger", "travels in a vehicle"), ("Commuter", "travels regularly to work"), ("Tourist", "travels for pleasure")], "pedes = feet."),
    ows("One who knows everything", "Omniscient", [("Omnipotent", "all-powerful"), ("Omnipresent", "present everywhere"), ("Optimistic", "hopeful")], "omni + scient (knowing)."),
    ows("That which cannot be avoided", "Inevitable", [("Invincible", "cannot be defeated"), ("Indelible", "cannot be erased"), ("Infallible", "cannot be wrong")], "Inevitable."),
    ows("A person who hates mankind", "Misanthrope", [("Philanthropist", "loves and helps mankind"), ("Misogynist", "hates women"), ("Atheist", "does not believe in God")], "mis (hate) + anthropos (man)."),
    ows("The killing of a king", "Regicide", [("Homicide", "killing of a person"), ("Genocide", "killing of a people"), ("Patricide", "killing of one's father")], "rex = king."),
    ows("Government by the people", "Democracy", [("Autocracy", "rule by one person"), ("Monarchy", "rule by a king or queen"), ("Oligarchy", "rule by a few")], "demos = people."),
    ows("Fit to be eaten", "Edible", [("Audible", "can be heard"), ("Eligible", "qualified"), ("Legible", "can be read")], "Edible."),
    ows("A person who is new to an activity", "Novice", [("Veteran", "has long experience"), ("Expert", "highly skilled"), ("Mentor", "guides others")], "Novice."),
    ows("One who does not believe in God", "Atheist", [("Theist", "believes in God"), ("Agnostic", "holds that God's existence cannot be known"), ("Pagan", "follows a polytheistic faith")], "a- (without) + theos (god)."),
    ows("A word opposite in meaning to another", "Antonym", [("Synonym", "same meaning"), ("Homonym", "same spelling or sound, different meaning"), ("Acronym", "word formed from initials")], "anti + onym."),
    ows("Words inscribed on a tomb", "Epitaph", [("Epigram", "a short witty saying"), ("Epilogue", "a closing section"), ("Epithet", "a descriptive name")], "Epitaph."),
    ows("A medicine that counteracts a poison", "Antidote", [("Antibiotic", "acts against bacteria"), ("Antiseptic", "prevents infection on skin or surfaces"), ("Anaesthetic", "removes sensation")], "Antidote."),
    ows("Rule by a small group of powerful people", "Oligarchy", [("Anarchy", "absence of government"), ("Democracy", "rule by the people"), ("Monarchy", "rule by a king or queen")], "oligos = few."),
    ows("Easily deceived or tricked", "Gullible", [("Cynical", "distrustful"), ("Shrewd", "hard to fool"), ("Sceptical", "doubting")], "Gullible."),
    ows("Incapable of being defeated", "Invincible", [("Invisible", "cannot be seen"), ("Inevitable", "cannot be avoided"), ("Indelible", "cannot be erased")], "Invincible."),
    ows("The art of beautiful handwriting", "Calligraphy", [("Cartography", "map-making"), ("Typography", "the design of printed type"), ("Stenography", "shorthand writing")], "kalli (beauty) + graphy."),
    ows("A list of books and sources used in a piece of work", "Bibliography", [("Biography", "an account of a person's life"), ("Glossary", "a list of terms and meanings"), ("Index", "an alphabetical list of topics with pages")], "Bibliography."),
    ows("A person who falsely claims to be someone else", "Impostor", [("Imbecile", "a foolish person"), ("Introvert", "a reserved person"), ("Informer", "one who gives information to the police")], "Impostor."),
    ows("Fear of closed spaces", "Claustrophobia", [("Acrophobia", "fear of heights"), ("Xenophobia", "fear of foreigners"), ("Hydrophobia", "fear of water")], "claustrum = closed place."),
    ows("One who collects coins", "Numismatist", [("Philatelist", "collects stamps"), ("Archaeologist", "studies ancient remains"), ("Lexicographer", "compiles dictionaries")], "Numismatist."),
    ows("Belief in many gods", "Polytheism", [("Monotheism", "belief in one God"), ("Atheism", "belief in no God"), ("Pantheism", "belief that God is identical with the universe")], "poly + theos."),
    ows("A medicine that relieves pain", "Analgesic", [("Antiseptic", "prevents infection"), ("Sedative", "calms or induces sleep"), ("Antibiotic", "acts against bacteria")], "an- (without) + algos (pain)."),
    ows("The study of the origin and history of words", "Etymology", [("Entomology", "study of insects"), ("Ethnology", "study of peoples and cultures"), ("Epistemology", "study of knowledge")], "etymon = true sense."),
    ows("Government by priests or religious leaders", "Theocracy", [("Bureaucracy", "rule by officials"), ("Aristocracy", "rule by nobles"), ("Plutocracy", "rule by the wealthy")], "theos = god."),
    ows("A person who speaks many languages", "Polyglot", [("Bilingual", "speaks two languages"), ("Polymath", "knows many subjects"), ("Monoglot", "speaks only one language")], "poly + glotta (tongue)."),
]

# ════════════════════════ Commonly confused word pairs ════════════════════════
R_CF = {"*": ("Decide the part of speech and meaning the blank needs, then pick the look-alike that matches", "Words that sound or look alike.")}
ROWS_CF = [
    cf("dessert", "We had ice cream for ___ after dinner.", [("desert", "a dry, sandy region"), ("dissent", "disagreement"), ("descent", "a downward movement")], "dessert = sweet course."),
    cf("whether", "I don't know ___ it will rain today.", [("weather", "the state of the atmosphere"), ("wether", "a castrated ram"), ("whither", "to what place")], "whether introduces alternatives."),
    cf("its", "The dog wagged ___ tail.", [("it's", "means 'it is'"), ("it is", "not a possessive"), ("it was", "not a possessive")], "its = possessive."),
    cf("than", "She is taller ___ her brother.", [("then", "a time word"), ("that", "not a comparison word"), ("as", "'as' does not follow a comparative")], "comparative + than."),
    cf("there", "Please put the books over ___.", [("their", "a possessive"), ("they're", "means 'they are'"), ("theirs", "a possessive pronoun")], "there = in that place."),
    cf("personnel", "The company's ___ department handles hiring.", [("personal", "private, individual"), ("personally", "an adverb"), ("persona", "a public image")], "personnel = staff."),
    cf("envelope", "He sent the letter in a sealed ___.", [("envelop", "a verb: to wrap"), ("enveloped", "a past verb form"), ("envelopment", "the act of wrapping")], "envelope = a paper cover."),
    cf("fare", "The ___ for the bus ride was twenty rupees.", [("fair", "just, or an exhibition"), ("fairy", "a mythical being"), ("fear", "an emotion")], "fare = price of travel."),
    cf("proceed", "The meeting will ___ after lunch.", [("precede", "to come before"), ("proceeds", "wrong form after 'will'"), ("process", "to treat or handle")], "proceed = continue."),
    cf("storey", "Our office is on the third ___ of the building.", [("story", "a tale"), ("stores", "shops or supplies"), ("storage", "a place for keeping things")], "storey = a floor of a building."),
    cf("vain", "She tried in ___ to open the jammed door.", [("vein", "a blood vessel"), ("vane", "a blade turned by wind"), ("vanity", "pride in oneself")], "in vain = without success."),
    cf("breath", "He took a deep ___ before diving.", [("breathe", "a verb"), ("breadth", "width"), ("birth", "being born")], "breath (noun)."),
    cf("morale", "The ___ of the team was high after the win.", [("moral", "a lesson or principle"), ("mortal", "subject to death"), ("morals", "principles of conduct")], "morale = spirit, confidence."),
    cf("latter", "Of the two plans, I prefer the ___.", [("later", "afterwards"), ("ladder", "a climbing frame"), ("letter", "a written message")], "the latter = the second of two."),
    cf("adapt", "The workers had to ___ to the new machines.", [("adopt", "to take up as one's own"), ("adept", "skilled (adjective)"), ("adopted", "wrong form after 'to'")], "adapt = adjust."),
    cf("waived", "The college ___ the fee for poor students.", [("waved", "moved a hand"), ("wavered", "hesitated"), ("weaved", "moved in and out")], "waive = give up a right or charge."),
    cf("cite", "The judge will ___ the earlier ruling in her order.", [("site", "a place"), ("sight", "vision"), ("sighted", "wrong form after 'will'")], "cite = quote as authority."),
    cf("canvass", "The candidates went from door to door to ___ votes.", [("canvas", "a heavy cloth"), ("convince", "one convinces people, not votes"), ("canvassing", "wrong form after 'to'")], "canvass = seek votes."),
    cf("horde", "A ___ of locusts destroyed the crops.", [("hoard", "a hidden store"), ("herd", "a group of cattle"), ("heard", "past of 'hear'")], "horde = a large crowd."),
    cf("formerly", "She was ___ a member of the board; now she has retired.", [("formally", "in a formal manner"), ("formula", "a rule or recipe"), ("former", "an adjective, not an adverb")], "formerly = in the past."),
    cf("duel", "The two knights fought a ___ at dawn.", [("dual", "double"), ("dull", "boring"), ("dwell", "to live")], "duel = a fight between two."),
    cf("devise", "The engineers will ___ a new method to test the bridge.", [("device", "a noun: a gadget"), ("divide", "to split"), ("revise", "to change something existing")], "devise (verb) = invent."),
    cf("bridal", "The ___ party arrived in decorated cars.", [("bridle", "a horse's headgear"), ("bridge", "a structure over water"), ("brittle", "easily broken")], "bridal = of a bride."),
    cf("lightning", "The ___ struck the tall tree during the storm.", [("lightening", "making lighter"), ("lighting", "illumination"), ("lightness", "being light")], "lightning = electric flash."),
    cf("conscious", "The thief was ___ of the guard's presence.", [("conscience", "sense of right and wrong"), ("consensus", "general agreement"), ("conscientious", "careful and dutiful")], "conscious = aware."),
    cf("deference", "In ___ to his age, they let him speak first.", [("difference", "unlikeness"), ("defiance", "open resistance"), ("diffidence", "shyness")], "deference = respect."),
    cf("tortuous", "The road up the hill was long and ___, full of sharp bends.", [("torturous", "causing torture"), ("tortious", "relating to a legal wrong"), ("torrential", "pouring heavily")], "tortuous = winding."),
    cf("exceeded", "The demand for tickets far ___ the supply.", [("acceded", "agreed"), ("accessed", "entered or reached"), ("excised", "cut out")], "exceed = go beyond."),
    cf("flair", "She has a ___ for choosing the right words.", [("flare", "a sudden flame"), ("fair", "just"), ("flame", "fire")], "flair = natural talent."),
    cf("palette", "The artist mixed the colours on her ___.", [("palate", "the roof of the mouth"), ("pallet", "a wooden platform"), ("pellet", "a small ball")], "palette = an artist's board."),
    cf("loath", "The guide was ___ to take us into the forest after dark.", [("loathe", "a verb: to hate"), ("loaf", "a shaped mass of bread"), ("lathe", "a turning machine")], "loath (adjective) = unwilling."),
    cf("acceded", "The minister ___ to the demands of the protesters.", [("exceeded", "went beyond"), ("accessed", "entered or reached"), ("excelled", "did very well")], "accede to = agree to."),
    cf("canon", "The novel is now part of the literary ___.", [("cannon", "a large gun"), ("canyon", "a deep valley"), ("canine", "relating to dogs")], "canon = an accepted body of works."),
    cf("prostrate", "He lay ___ on the floor before the deity.", [("prostate", "a gland"), ("prosecute", "to bring legal action"), ("protest", "to object")], "prostrate = lying face down."),
    cf("discomfit", "The manager tried to ___ his rivals with surprise questions.", [("discomfort", "a noun: unease"), ("discount", "a price reduction"), ("discover", "to find")], "discomfit = unsettle."),
    cf("septic", "The wound turned ___ because it was not cleaned.", [("sceptic", "a doubter"), ("sceptical", "doubtful"), ("static", "not moving")], "septic = infected."),
    cf("borne", "The burden of the debt was ___ by the whole family.", [("born", "given birth to"), ("bourne", "an old word for a boundary"), ("barren", "unable to produce")], "borne = carried."),
    cf("repeal", "The council voted to ___ the old rule.", [("repel", "to drive back"), ("rebel", "to rise against"), ("compel", "to force")], "repeal = cancel a law."),
    cf("oral", "The ___ examination tests how well candidates speak.", [("aural", "relating to hearing"), ("moral", "relating to right and wrong"), ("oracle", "a prophet")], "oral = spoken."),
    cf("peddle", "The farmers ___ their produce at the weekly market.", [("pedal", "to work a pedal"), ("paddle", "to row"), ("puddle", "a small pool")], "peddle = sell."),
]

# ════════════════════════ Formal and business register ════════════════════════
R_RG = {"*": ("Official writing uses standard, precise, unemotional words; slang, phrasal verbs and chatty openers are avoided", "A word that is clear but too casual for the context.")}
ROWS_RG = [
    rg("send back", "Please **send back** the form by Friday.", "return", [("shoot back", "slang"), ("toss back", "too casual"), ("fling back", "too casual")], "return = formal 'send back'."),
    rg("let you know", "We will **let you know** the result soon.", "inform you of", [("tell ya", "slang spelling"), ("give you a shout about", "slang"), ("ping you about", "chat slang")], "inform you of."),
    rg("put off", "The meeting has been **put off**.", "postponed", [("pushed back a bit", "conversational"), ("binned", "slang, and means cancelled"), ("ditched", "slang, and means abandoned")], "postponed."),
    rg("go over", "Please **go over** the report before the meeting.", "review", [("flip through", "casual and implies haste"), ("eyeball", "slang"), ("skim through", "casual and implies haste")], "review."),
    rg("got", "We **got** your letter yesterday.", "received", [("grabbed", "slang"), ("nabbed", "slang"), ("snagged", "slang")], "received."),
    rg("mix-up", "We apologise for the **mix-up** in your bill.", "error", [("goof-up", "slang"), ("slip-up", "informal"), ("muddle", "informal")], "error."),
    rgq("Dr Meena Kapoor", "Which greeting is most suitable for a formal email to a client named Dr Meena Kapoor?", "Dear Dr Kapoor,",
        [("Hey Meena!", "too familiar for a client"), ("Hi Doc,", "too casual"), ("Yo Dr K,", "slang")], "Title + surname for a formal email."),
    rg("hand in", "Please **hand in** your application at the front desk.", "submit", [("chuck in", "slang"), ("drop off quick", "casual and ungrammatical"), ("throw in", "casual")], "submit."),
    rg("take on", "The firm will **take on** fifty new staff.", "recruit", [("pick up", "casual"), ("grab", "slang"), ("rope in", "informal")], "recruit."),
    rg("want to know", "We **want to know** whether you can attend.", "would like to confirm", [("wanna know", "slang spelling"), ("gotta check", "slang"), ("are dying to know", "informal exaggeration")], "would like to confirm."),
    rgq("delay apology", "Which sentence is most suitable for a formal email to a customer?", "We regret the delay in delivering your order.",
        [("Sorry, your stuff is late, these things happen!", "casual and dismissive"), ("Your order's stuck somewhere, so just hang on.", "casual"), ("Oops, we really messed up your delivery this time.", "too casual for a customer")], "Formal, apologetic and precise."),
    rg("turned down", "The manager **turned down** the request.", "declined", [("nixed", "slang"), ("shot down", "informal"), ("binned", "slang")], "declined."),
    rg("fill in", "Please **fill in** the attached form.", "complete", [("knock out", "slang"), ("jot down", "informal and inexact"), ("scribble", "informal")], "complete."),
    rg("cut", "We have **cut** prices by ten per cent.", "reduced", [("chopped", "informal"), ("knocked down", "informal"), ("hacked", "slang")], "reduced."),
    rg("get back to", "Please **get back to** me by Monday.", "reply to", [("holler at", "slang"), ("buzz", "slang"), ("text back", "informal")], "reply to."),
    rg("shut", "The office will be **shut** on Monday.", "closed", [("locked up tight", "conversational"), ("shuttered up", "informal"), ("off", "too vague and casual")], "closed."),
    rg("are sorry for any trouble", "We **are sorry for any trouble** caused.", "regret any inconvenience", [("feel bad about the hassle", "informal"), ("are gutted about the mess", "slang"), ("are bummed about the bother", "slang")], "regret any inconvenience."),
    rg("tell", "Kindly **tell** us your account number.", "furnish", [("spill", "slang"), ("cough up", "slang"), ("blurt out", "informal")], "furnish = provide."),
    rg("okayed", "The board **okayed** the plan.", "approved", [("greenlit", "jargon"), ("thumbs-upped", "slang"), ("signed off quick", "informal and ungrammatical")], "approved."),
    rg("check", "We would like to **check** whether the payment has reached you.", "verify", [("eyeball", "slang"), ("suss out", "slang"), ("poke at", "informal")], "verify."),
    rgq("complaint opening", "Which line is most suitable to open a formal letter of complaint?", "I wish to complain about the service I received on 4 May.",
        [("Listen, the service I got from you lot on 4 May was rubbish.", "rude and informal"), ("You people really messed up my visit to your branch on 4 May!", "rude and informal"), ("Hey, so my trip to your branch on 4 May was a total joke.", "chatty and informal")], "A formal complaint states the issue plainly."),
    rg("will look at", "We **will look at** your request soon.", "shall consider", [("will eyeball", "slang"), ("will have a squiz at", "slang"), ("will give it a once-over", "informal")], "shall consider."),
    rg("a must", "Attendance at the training is **a must**.", "mandatory", [("a no-brainer", "slang"), ("a big deal", "informal"), ("super important", "informal")], "mandatory."),
    rg("a flop", "The project was **a flop**.", "unsuccessful", [("a bust", "slang"), ("a dud", "slang"), ("a washout", "informal")], "unsuccessful."),
    rg("want", "We **want** you to pay the amount by 31 March.", "request", [("wanna get", "slang"), ("need ya to", "slang"), ("are begging", "inappropriate")], "We request you to pay."),
    rg("think about", "Please **think about** our proposal.", "consider", [("chew on", "informal"), ("sleep on", "informal"), ("kick around", "informal")], "consider."),
    rgq("lights notice", "Which sentence best suits a formal notice to staff?", "Employees are requested to switch off all lights before leaving.",
        [("Hey guys, please remember to turn off all the lights when you split.", "slang"), ("Folks, lights off before you bounce out of here at the end of the day!", "slang"), ("Don't you dare leave the lights on, people, or there'll be trouble!", "threatening and informal")], "Impersonal and polite."),
    rg("kick in", "The new rules **kick in** from April.", "take effect", [("get going", "informal"), ("fire up", "slang"), ("roll in", "informal")], "take effect."),
    rg("Thanks a lot", "**Thanks a lot** for your help with the audit.", "We are grateful", [("Cheers big time", "slang"), ("Ta muchly", "slang"), ("Thanks a bunch", "informal")], "We are grateful for …"),
    rg("broke", "The firm is **broke**.", "insolvent", [("strapped", "slang"), ("skint", "slang"), ("busted", "slang")], "insolvent."),
    rg("don't add up", "The figures **don't add up**.", "are inconsistent", [("are off", "informal"), ("are dodgy", "slang"), ("are fishy", "informal")], "are inconsistent."),
    rgq("application closing", "Which is the most appropriate closing line for a formal job application?", "I look forward to hearing from you.",
        [("Hit me up when you can!", "slang"), ("Catch you later, hopefully at work!", "too casual"), ("Waiting for your call, don't keep me hanging!", "pushy and informal")], "Standard formal closing line."),
    rg("sort out", "Please **sort out** the billing problem.", "resolve", [("fix up", "informal"), ("patch up", "informal"), ("square away", "slang")], "resolve."),
    rg("found out", "We **found out** that the invoice was paid twice.", "discovered", [("figured out", "informal"), ("sussed out", "slang"), ("caught on", "informal")], "discovered."),
    rg("threw up", "The audit **threw up** several errors.", "revealed", [("coughed up", "slang"), ("spat out", "informal"), ("dug out", "informal")], "revealed."),
    rg("slammed", "The minister **slammed** the report.", "criticised", [("trashed", "slang"), ("ripped into", "slang"), ("bashed", "slang")], "criticised."),
    rg("teamed up", "The two firms have **teamed up**.", "collaborated", [("buddied up", "slang"), ("ganged up", "negative slang"), ("hooked up", "slang")], "collaborated."),
    rg("pretty sure", "We are **pretty sure** the payment was made.", "reasonably certain", [("dead sure", "informal"), ("kinda sure", "slang spelling"), ("sure as anything", "informal")], "reasonably certain."),
    rgq("file reminder", "Which is the most appropriate way to remind a senior officer about a pending file?", "May I remind you that file 214 awaits your approval?",
        [("Hey, you forgot file 214 again!", "rude and informal"), ("File 214 is still sitting on your desk, you know.", "impolite to a senior"), ("Any chance you'll get round to file 214 this year?", "sarcastic")], "A polite, formal reminder."),
    rg("can't", "We **can't** accept late entries.", "are unable to", [("ain't able to", "non-standard"), ("cannot be bothered to", "rude"), ("won't ever", "informal and blunt")], "are unable to."),
]

X.run(AN, ROWS_AN, R_AN)
X.run(CF, ROWS_CF, R_CF)
X.run(RG, ROWS_RG, R_RG)
X.run(OW, ROWS_OW, R_OW)
X.run(SY, ROWS_SY, R_SY)
X.finish()
