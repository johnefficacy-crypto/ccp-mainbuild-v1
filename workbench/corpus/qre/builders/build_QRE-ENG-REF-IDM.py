"""QRE-ENG-REF-IDM builder (EN-REF-1): Idioms and phrasal verbs — 2 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every sentence here is
original. Each item is built with ``target=`` (the idiom or phrasal verb), so it is its own variant
family (ENR-d) and is checked by novelty rule (iv).
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from enref_common import EnBatch  # noqa: E402

X = EnBatch("IDM")

ID = "eng-meaning-of-an-idiom-in-context-afcdf0c3"
PV = "eng-phrasal-verbs-00cf2c93"
ID_LEAD = "Choose the meaning of the idiom in bold as used in the sentence:"
PV_LEAD = "Choose the meaning of the phrasal verb in bold:"


def idm(target, sent, key, wrongs, why):
    return ("V", target, f"{ID_LEAD}\n\n{sent}", key, wrongs, why)


def pv(target, sent, key, wrongs, why):
    return ("V", target, f"{PV_LEAD}\n\n'{sent}'", key, wrongs, why)


R_ID = {"*": ("Read the idiom as a whole in its sentence; the literal meaning of its words is a trap", "Taking the idiom's words literally.")}
ROWS_ID = [
    # B1 · L1
    idm("over the moon", "Ravi was **over the moon** when he got his first salary.", "extremely happy",
        [("very tired", "the salary is good news"), ("slightly confused", "the idiom shows great joy"), ("deeply worried", "the idiom shows great joy")], "over the moon = delighted."),
    idm("crying over spilt milk", "Stop **crying over spilt milk**; the result cannot change now.", "regretting what cannot be undone",
        [("cleaning up after a careless meal", "literal reading"), ("worrying about the cost of food", "literal reading"), ("blaming others for one's mistakes", "the idiom is about useless regret")], "Clue: 'the result cannot change now'."),
    idm("as fit as a fiddle", "My grandmother is **as fit as a fiddle** at eighty.", "very healthy",
        [("very thin", "the idiom is about health"), ("fond of music", "literal reading of 'fiddle'"), ("forgetful", "unrelated")], "as fit as a fiddle = in excellent health."),
    idm("see eye to eye", "The two friends **see eye to eye** on most matters.", "agree with each other",
        [("look at each other", "literal reading"), ("argue constantly", "the opposite"), ("meet every day", "unrelated")], "see eye to eye = agree."),
    idm("let the cat out of the bag", "Don't **let the cat out of the bag** about the surprise party.", "reveal the secret",
        [("free the pet", "literal reading"), ("buy a gift", "unrelated"), ("cancel the plan", "unrelated")], "Clue: 'surprise party'."),
    idm("raining cats and dogs", "It's **raining cats and dogs**; take an umbrella.", "raining very heavily",
        [("raining lightly", "the opposite"), ("animals are fighting", "literal reading"), ("the weather is clearing", "contradicts taking an umbrella")], "raining cats and dogs = heavy rain."),
    idm("an arm and a leg", "The new shopkeeper charged us **an arm and a leg** for a simple lamp.", "a very high price",
        [("a fair price", "the idiom signals excess"), ("a small discount", "the opposite"), ("nothing at all", "the opposite")], "Clue: 'for a simple lamp'."),
    idm("all ears", "She is **all ears**; tell her your story.", "listening eagerly",
        [("hard of hearing", "the opposite"), ("very talkative", "unrelated"), ("not interested", "the opposite")], "all ears = fully attentive."),
    # B1 · L2
    idm("keep one's fingers crossed", "He **kept his fingers crossed** before the results were announced.", "hoped for good luck",
        [("hid his hands", "literal reading"), ("felt angry", "unrelated"), ("gave up hope", "the opposite")], "Crossing fingers = hoping for luck."),
    idm("caught red-handed", "The thief was **caught red-handed** stealing a bicycle.", "caught in the act",
        [("caught with paint", "literal reading"), ("injured while running", "unrelated"), ("caught after weeks", "the idiom means at the moment of the crime")], "red-handed = in the act."),
    idm("a hard nut to crack", "Learning to drive was **a hard nut to crack** for him.", "a difficult task",
        [("a tasty snack", "literal reading"), ("an easy job", "the opposite"), ("a broken promise", "unrelated")], "a hard nut to crack = a difficult problem."),
    idm("give someone the cold shoulder", "The boss **gave him the cold shoulder** after the argument.", "ignored him deliberately",
        [("gave him a cold drink", "literal reading"), ("hurt his shoulder", "literal reading"), ("praised him openly", "the opposite")], "cold shoulder = deliberate coldness."),
    idm("call it a day", "We should **call it a day**; it is already nine o'clock.", "stop working for now",
        [("start a new day", "the opposite"), ("name the day", "literal reading"), ("work all night", "the opposite")], "Clue: 'already nine o'clock'."),
    idm("on its last legs", "The old car is **on its last legs**.", "about to stop working",
        [("newly repaired", "the opposite"), ("very fast", "unrelated"), ("for sale cheaply", "unrelated")], "on its last legs = near the end."),
    idm("turn a deaf ear", "She **turned a deaf ear** to their complaints.", "paid no attention",
        [("listened carefully", "the opposite"), ("became deaf", "literal reading"), ("answered politely", "unrelated")], "turn a deaf ear = refuse to listen."),
    idm("throw in the towel", "After failing twice, he decided to **throw in the towel**.", "give up",
        [("try again", "the opposite"), ("take a bath", "literal reading"), ("start a fight", "unrelated")], "From boxing: concede defeat."),
    # B2 · L2
    idm("a drop in the ocean", "The minister's promise was just **a drop in the ocean** compared with what the flood victims needed.", "far too small to matter",
        [("a generous gift", "the opposite"), ("a wasted effort", "the idiom is about size, not waste"), ("a clever trick", "unrelated")], "Clue: 'compared with what … needed'."),
    idm("ruffle a few feathers", "The new manager **ruffled a few feathers** with his blunt comments.", "annoyed some people",
        [("pleased everyone", "the opposite"), ("cleaned the office", "literal reading"), ("won an award", "unrelated")], "Clue: 'blunt comments'."),
    idm("burn the midnight oil", "With the deadline tomorrow, we are **burning the midnight oil**.", "working late at night",
        [("wasting electricity", "literal reading"), ("cooking dinner late", "literal reading"), ("sitting idle at night", "the opposite")], "Clue: 'deadline tomorrow'."),
    idm("sit on the fence", "Stop **sitting on the fence** and tell us which plan you support.", "avoiding taking a side",
        [("resting outdoors", "literal reading"), ("guarding the boundary", "literal reading"), ("making a firm choice", "the opposite")], "Clue: 'tell us which plan you support'."),
    idm("go down the drain", "The deal **went down the drain** when the investor pulled out.", "was wasted completely",
        [("was signed quickly", "the opposite"), ("went to court", "unrelated"), ("improved greatly", "the opposite")], "Clue: 'the investor pulled out'."),
    idm("turn a blind eye", "The officer **turned a blind eye** to the minor offences.", "deliberately ignored them",
        [("investigated them closely", "the opposite"), ("lost his sight", "literal reading"), ("reported them at once", "the opposite")], "turn a blind eye = pretend not to see."),
    idm("in the pipeline", "The scheme is still **in the pipeline**.", "being prepared",
        [("already finished", "'still' shows it is not finished"), ("completely abandoned", "the opposite"), ("under water", "literal reading")], "in the pipeline = in preparation."),
    idm("steal the show", "Her speech **stole the show** at the conference.", "attracted the most praise",
        [("was cut short", "the opposite"), ("was copied from others", "literal reading of 'stole'"), ("caused a theft", "literal reading")], "steal the show = outshine everyone."),
    # B2 · L3
    idm("bring to light", "The audit **brought to light** several irregularities.", "revealed",
        [("hid", "the opposite"), ("corrected", "the audit found them, not fixed them"), ("ignored", "the opposite")], "bring to light = reveal."),
    idm("up in arms", "The opposition is **up in arms** over the new tax.", "strongly protesting",
        [("preparing for war", "literal reading"), ("quietly accepting", "the opposite"), ("celebrating loudly", "the opposite")], "up in arms = angrily protesting."),
    idm("hang fire", "The project has been **hanging fire** for months.", "delayed and undecided",
        [("burning slowly", "literal reading"), ("moving fast", "the opposite"), ("finished early", "the opposite")], "Clue: 'for months'."),
    idm("take the bull by the horns", "He **took the bull by the horns** and confronted the problem.", "faced it boldly",
        [("avoided the issue", "the opposite"), ("fought an animal", "literal reading"), ("asked for help", "unrelated")], "Clue: 'confronted the problem'."),
    idm("poles apart", "The two parties are **poles apart** on this issue.", "totally opposed",
        [("in full agreement", "the opposite"), ("living far away", "literal reading"), ("slightly different", "the idiom means completely")], "poles apart = totally opposed."),
    idm("lip service", "Many promises made at the rally were **mere lip service**.", "support only in words",
        [("sincere commitments", "the opposite"), ("speeches about health", "literal reading"), ("secret deals", "unrelated")], "lip service = empty words."),
    idm("open the floodgates", "The new law **opened the floodgates** to a wave of petitions.", "let in a sudden rush",
        [("stopped all petitions", "the opposite"), ("caused a flood", "literal reading"), ("closed the courts", "unrelated")], "Clue: 'a wave of petitions'."),
    idm("add fuel to the fire", "His remarks **added fuel to the fire**.", "made the situation worse",
        [("calmed everyone down", "the opposite"), ("started a real fire", "literal reading"), ("ended the debate", "the opposite")], "add fuel to the fire = worsen a conflict."),
    # B3 · L3
    idm("blow hot and cold", "The witness **blew hot and cold** about what he had seen.", "kept changing his story",
        [("was feverish", "literal reading"), ("was very angry", "unrelated"), ("stayed consistent", "the opposite")], "blow hot and cold = vacillate."),
    idm("skate on thin ice", "The company has been **skating on thin ice** with its lenders.", "taking a risky course",
        [("having fun", "literal reading"), ("winning contracts", "unrelated"), ("behaving cautiously", "the opposite")], "skate on thin ice = take risks."),
    idm("the writing on the wall", "The minister's resignation was **the writing on the wall** for the government.", "a sign of coming trouble",
        [("a formal notice", "literal reading"), ("a painted slogan", "literal reading"), ("a sign of success", "the opposite")], "the writing on the wall = an omen of doom."),
    idm("waiting in the wings", "The firm's rivals were **waiting in the wings**.", "ready to step in",
        [("hiding from view", "too literal"), ("flying away", "literal reading"), ("already defeated", "unrelated")], "From the theatre: ready to come on stage."),
    idm("damn with faint praise", "The critic **damned the film with faint praise**.", "criticised it through weak praise",
        [("praised it warmly and generously", "the opposite"), ("condemned it in very harsh words", "the criticism is indirect"), ("ignored it completely", "the critic did comment")], "Weak praise that implies criticism."),
    idm("a white elephant", "The scheme turned out to be **a white elephant**.", "costly but useless",
        [("a rare gift", "literal reading"), ("a great success", "the opposite"), ("a wildlife project", "literal reading")], "white elephant = expensive and useless."),
    idm("take the wind out of someone's sails", "The government's sudden policy shift **took the wind out of the opposition's sails**.", "took away their edge",
        [("helped their campaign", "the opposite"), ("stopped a boat", "literal reading"), ("encouraged them", "the opposite")], "Removes the force behind their argument."),
    idm("a red herring", "The inquiry was **a red herring**, drawing attention away from the real fraud.", "a misleading distraction",
        [("a key clue", "the opposite"), ("a costly dish", "literal reading"), ("an official warning", "unrelated")], "Clue: 'drawing attention away'."),
]

R_PV = {"*": ("A phrasal verb's meaning comes from verb + particle together; test the meaning in the sentence", "Reading the verb alone, or taking the particle literally.")}
ROWS_PV = [
    # B1 · L1
    pv("turn down", "Please **turn down** the volume of the radio.", "lower", [("raise", "the opposite"), ("switch off", "turning down only reduces it"), ("repair", "unrelated")], "turn down = reduce."),
    pv("set off", "We **set off** for the village at dawn.", "started a journey", [("returned home", "the opposite"), ("slept late", "unrelated"), ("cancelled the trip", "the opposite")], "set off = begin a journey."),
    pv("grow up", "She **grew up** in a small town near Pune.", "spent her childhood", [("was born", "birth is not growing up"), ("became tall", "literal reading"), ("built a house", "unrelated")], "grow up = develop from child to adult."),
    pv("pick up", "Can you **pick me up** from the station at six?", "collect me", [("drop me", "the opposite"), ("call me", "unrelated"), ("meet me by chance", "the meeting is arranged")], "pick up = collect in a vehicle."),
    pv("get along", "The children **get along** well with their new neighbours.", "are on friendly terms", [("move away", "unrelated"), ("argue often", "the opposite"), ("walk together", "literal reading")], "get along = be friendly."),
    pv("hold on", "Please **hold on** a minute; I will check.", "wait", [("hang up", "the opposite"), ("hurry", "the opposite"), ("leave", "the opposite")], "hold on = wait."),
    pv("look up", "He **looked up** the word in a dictionary.", "searched for", [("admired", "'look up to' means admire"), ("ignored", "the opposite"), ("copied", "unrelated")], "look up = search in a reference."),
    pv("go off", "The milk has **gone off**.", "turned sour", [("boiled over", "unrelated"), ("been delivered", "unrelated"), ("been finished", "unrelated")], "go off (food) = spoil."),
    # B1 · L2
    pv("hand out", "The teacher asked us to **hand out** the books.", "distribute", [("collect", "the opposite"), ("return", "unrelated"), ("hide", "unrelated")], "hand out = distribute."),
    pv("pick up", "Sales **picked up** after the festival.", "improved", [("fell", "the opposite"), ("stopped", "the opposite"), ("were counted", "literal reading")], "pick up (trend) = improve."),
    pv("take after", "She **takes after** her mother.", "resembles", [("follows", "literal reading"), ("looks after", "means takes care of"), ("dislikes", "unrelated")], "take after = resemble a parent."),
    pv("drag on", "The meeting **dragged on** for four hours.", "continued tediously", [("ended early", "the opposite"), ("was cancelled", "the opposite"), ("moved fast", "the opposite")], "drag on = go on too long."),
    pv("make up", "He **made up** a story to explain his absence.", "invented", [("told truthfully", "the opposite"), ("forgot", "unrelated"), ("wrote down", "literal reading")], "make up = invent."),
    pv("go up", "The prices of vegetables have **gone up**.", "increased", [("fallen", "the opposite"), ("stayed the same", "the opposite"), ("been fixed", "unrelated")], "go up = increase."),
    pv("drop in", "I'll **drop in** on you this evening.", "visit briefly", [("fall down", "literal reading"), ("phone", "a visit, not a call"), ("ignore", "the opposite")], "drop in = pay a short visit."),
    pv("set up", "The scheme was **set up** to help small traders.", "established", [("closed", "the opposite"), ("sold", "unrelated"), ("delayed", "unrelated")], "set up = establish."),
    # B2 · L2
    pv("back out", "The minister **backed out** of the deal at the last minute.", "withdrew", [("agreed", "the opposite"), ("signed", "the opposite"), ("reversed a vehicle", "literal reading")], "back out = withdraw from a commitment."),
    pv("take over", "The new manager quickly **took over** the department.", "assumed control of", [("left", "the opposite"), ("ignored", "unrelated"), ("inspected", "unrelated")], "take over = assume control."),
    pv("die down", "The rumours **died down** after a week.", "became less", [("grew louder", "the opposite"), ("spread", "the opposite"), ("were confirmed", "unrelated")], "die down = subside."),
    pv("bring about", "The strike **brought about** major changes in working hours.", "caused", [("prevented", "the opposite"), ("reported", "unrelated"), ("delayed", "unrelated")], "bring about = cause."),
    pv("come up with", "She **came up with** a clever solution.", "thought of", [("rejected", "the opposite"), ("copied", "unrelated"), ("forgot", "unrelated")], "come up with = produce an idea."),
    pv("go through", "The accountant **went through** the bills carefully.", "examined", [("lost", "unrelated"), ("signed", "unrelated"), ("threw away", "unrelated")], "go through = examine."),
    pv("turn up", "Only ten members **turned up** for the meeting.", "attended", [("left early", "the opposite"), ("complained", "unrelated"), ("voted", "unrelated")], "turn up = arrive, appear."),
    pv("fall out", "The two partners **fell out** over money.", "quarrelled", [("agreed", "the opposite"), ("fell down", "literal reading"), ("saved", "unrelated")], "fall out = quarrel."),
    # B2 · L3
    pv("crack down on", "The government **cracked down on** tax evaders.", "acted firmly against", [("ignored", "the opposite"), ("helped", "the opposite"), ("praised", "the opposite")], "crack down on = act severely against."),
    pv("set aside", "The High Court **set aside** the lower court's order.", "annulled", [("confirmed", "the opposite"), ("copied", "unrelated"), ("enforced", "the opposite")], "set aside (legal) = annul."),
    pv("call in", "The bank **called in** the loan.", "demanded repayment of", [("granted", "the opposite"), ("waived", "the opposite"), ("extended", "the opposite")], "call in a loan = demand repayment."),
    pv("eat into", "The new tax will **eat into** our savings.", "reduce gradually", [("increase", "the opposite"), ("protect", "the opposite"), ("double", "the opposite")], "eat into = use up gradually."),
    pv("play down", "The minister **played down** the seriousness of the crisis.", "minimised it", [("exaggerated it", "the opposite"), ("explained it", "unrelated"), ("solved it", "unrelated")], "play down = minimise."),
    pv("wind up", "The firm **wound up** its operations in India.", "closed down", [("expanded", "the opposite"), ("began", "the opposite"), ("restarted", "the opposite")], "wind up = bring to an end."),
    pv("piece together", "Investigators are trying to **piece together** what happened.", "reconstruct", [("hide", "unrelated"), ("forget", "unrelated"), ("break up", "the opposite")], "piece together = reconstruct from parts."),
    pv("hold out", "The rebels **held out** for three weeks.", "resisted", [("surrendered", "the opposite"), ("fled", "unrelated"), ("celebrated", "unrelated")], "hold out = keep resisting."),
    # B3 · L3
    pv("pick holes in", "The defence lawyer tried to **pick holes in** the witness's story.", "find faults in", [("support", "the opposite"), ("repeat", "unrelated"), ("admire", "the opposite")], "pick holes in = find flaws."),
    pv("press ahead with", "The government has **pressed ahead with** the reform despite protests.", "pushed on with", [("abandoned", "the opposite"), ("paused", "the opposite"), ("reversed", "the opposite")], "Clue: 'despite protests'."),
    pv("seize on", "The opposition **seized on** the minister's slip.", "exploited it", [("ignored it", "the opposite"), ("forgave it", "the opposite"), ("corrected it", "unrelated")], "seize on = exploit eagerly."),
    pv("zero in on", "The auditors **zeroed in on** three suspicious payments.", "focused closely on", [("overlooked", "the opposite"), ("approved", "unrelated"), ("cancelled", "unrelated")], "zero in on = focus on."),
    pv("fob off", "The minister **fobbed off** the reporters with vague answers.", "put them off with excuses", [("satisfied them fully", "the opposite"), ("insulted them", "unrelated"), ("answered them honestly", "the opposite")], "Clue: 'vague answers'."),
    pv("weed out", "The new rules are meant to **weed out** fake applicants.", "remove", [("attract", "the opposite"), ("train", "unrelated"), ("register", "the opposite")], "weed out = remove the unwanted."),
    pv("blow over", "The scandal will eventually **blow over**.", "fade away", [("explode", "literal reading"), ("get worse", "the opposite"), ("reach court", "unrelated")], "blow over = die away."),
    pv("hammer out", "The two firms **hammered out** an agreement after long talks.", "worked it out", [("broke off talks", "the opposite"), ("signed it without talks", "contradicts 'after long talks'"), ("rejected it", "the opposite")], "hammer out = work out with effort."),
]

X.run(ID, ROWS_ID, R_ID)
X.run(PV, ROWS_PV, R_PV)
X.finish()
