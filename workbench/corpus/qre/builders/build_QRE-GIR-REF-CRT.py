"""QRE-GIR-REF-CRT builder (QR-REF-1): Critical reasoning — 6 microtopics × 40 (16 · 16 · 8).

Every stimulus below is original (civic, school, business and environment situations written for this
bank). Item shapes follow the usual exam patterns, calibrated (pattern / difficulty only) against the
reasoning and critical-reasoning reference books; option wording is this bank's own.

* two-statement items (courses of action, arguments, assumptions, two inferences): each statement
  carries its own verdict and reason; the key is read off the two verdicts and every wrong option is
  explained by the statement it misjudges;
* three-statement items: the options are the key subset and its three neighbours (one statement
  flipped), so each distractor is exactly one misjudged statement;
* graded inferences: five grades from "must be true" to "must be false"; the key and its three nearest
  grades are offered;
* single-best items (cause, effect, best step, assumption, inference, strengthen / weaken, EXCEPT):
  each distractor carries an error code naming why it fails.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from qrref_common import GirBatch  # noqa: E402

X = GirBatch("CRT")
CAE = "reas-cause-and-effect-645e5e25"
COA = "reas-course-of-action-3f7e5981"
ARG = "reas-statement-and-argument-strong-or-weak-c34d0b36"
ASM = "reas-statement-and-assumption-f8aa8582"
INF = "reas-statement-and-inference-65cdc759"
SWK = "reas-strengthening-and-weakening-an-argument-d884876b"

CODE = {
    "IRR": "does not bear on the situation at all",
    "REV": "is a result of the event, not its cause",
    "BG": "is a standing background fact, so it cannot explain a sudden change",
    "EXT": "goes too far: nothing in the situation supports so sweeping an outcome",
    "OLD": "happened long before and cannot explain the change now",
    "OPP": "would push things the other way",
    "PART": "could explain only one of the two statements",
    "CON": "contradicts what is stated",
    "UNS": "is not supported by the information given",
    "OVR": "claims more than the passage says",
    "WK": "weakens rather than supports the argument",
    "STR": "supports rather than weakens the argument",
    "NEU": "is on the topic but does not touch the link between evidence and conclusion",
    "HELP": "would ease the problem, not worsen it",
    "ASSUMED": "is in fact taken for granted by the statement",
    "INFER": "does follow from the passage",
    "TRIV": "is a trivial or superficial point, not a reason of weight",
    "PREC": "only notes that it is done elsewhere, which is not a reason of weight",
    "FOR": "is a point in favour, not against",
    "AGAINST": "is a point against, not in favour",
    "DELAY": "postpones action while the danger continues",
    "DOESWK": "does weaken the argument, so it is not the exception",
    "DOESSTR": "does support the argument, so it is not the exception",
}

FORMULA = {
    CAE: "Check the order of events and whether one could produce the other; if neither could, look for a shared cause",
    COA: "A step is worth pursuing if it is practical, deals with the problem and is in proportion to it",
    ARG: "An argument holds up if it is relevant and important and rests on a real consequence",
    ASM: "An assumption is what the speaker must take for granted for the statement to make sense",
    INF: "Accept only what the passage states or what must follow from it",
    SWK: "Support closes a gap between evidence and conclusion (for example by ruling out another cause); doubt opens one",
}
TRAP = {
    CAE: "Two events that happen together need not cause each other.",
    COA: "Blanket bans and closures seldom count as practical steps.",
    ARG: "Opinions, trivial facts and 'others do it' are weak.",
    ASM: "Words such as all, only, always and never usually take a statement beyond what is assumed.",
    INF: "Do not bring in outside facts or turn a one-way rule around.",
    SWK: "A fact on the same topic is not support unless it bears on the reasoning.",
}


def roman(k):
    return ["I", "II", "III"][k]


def single(micro, band, level, stem, key, reason, wrongs, rule):
    steps = [reason] + [f"Not “{w}”: it {CODE[c]}." for w, c in wrongs]
    X.mcq(micro, band, level, stem, key, [(w, CODE[c]) for w, c in wrongs], steps, FORMULA[micro], TRAP[micro], rule=rule)


# ---------- two- and three-statement verdict items ----------
TWO = {
    COA: ("worth pursuing", "not worth pursuing", {(1, 0): "Only I is worth pursuing", (0, 1): "Only II is worth pursuing",
                                                   (1, 1): "Both are worth pursuing", (0, 0): "Neither is worth pursuing"}),
    ARG: ("holds up", "does not hold up", {(1, 0): "Only I holds up", (0, 1): "Only II holds up",
                                           (1, 1): "Both hold up", (0, 0): "Neither holds up"}),
    ASM: ("taken for granted", "not taken for granted", {(1, 0): "Only I is taken for granted", (0, 1): "Only II is taken for granted",
                                                         (1, 1): "Both are taken for granted", (0, 0): "Neither is taken for granted"}),
    INF: ("can be drawn", "cannot be drawn", {(1, 0): "Only I can be drawn", (0, 1): "Only II can be drawn",
                                              (1, 1): "Both can be drawn", (0, 0): "Neither can be drawn"}),
}


def two(micro, band, level, stem, items, rule):
    """items = [(verdict, reason)] for I and II."""
    pos, neg, labels = TWO[micro]
    v = tuple(int(x[0]) for x in items)
    key = labels[v]
    wrongs = []
    for w, lab in labels.items():
        if w == v:
            continue
        err = []
        for i in range(2):
            if w[i] != v[i]:
                err.append((f"accepts {roman(i)}" if w[i] else f"rejects {roman(i)}") + f", but {items[i][1]}")
        wrongs.append((lab, "; ".join(err)))
    steps = [f"{roman(i)} — {pos if x[0] else neg}: {x[1]}." for i, x in enumerate(items)] + [f"Answer: {key}."]
    X.mcq(micro, band, level, stem, key, wrongs, steps, FORMULA[micro], TRAP[micro], rule=rule)


SUBSET = {(1, 0, 0): "I only", (0, 1, 0): "II only", (0, 0, 1): "III only", (1, 1, 0): "I and II only",
          (1, 0, 1): "I and III only", (0, 1, 1): "II and III only", (1, 1, 1): "All of I, II and III", (0, 0, 0): "None of them"}


def three(micro, band, level, stem, items, rule):
    pos, neg, _ = TWO[micro]
    v = tuple(int(x[0]) for x in items)
    key = SUBSET[v]
    wrongs = []
    for i in range(3):
        w = list(v)
        w[i] = 1 - w[i]
        wrongs.append((SUBSET[tuple(w)], (f"adds {roman(i)}" if w[i] else f"leaves out {roman(i)}") + f", but {items[i][1]}"))
    steps = [f"{roman(i)} — {pos if x[0] else neg}: {x[1]}." for i, x in enumerate(items)] + [f"Answer: {key}."]
    X.mcq(micro, band, level, stem, key, wrongs, steps, FORMULA[micro], TRAP[micro], rule=rule)


def listed(items):
    return "\n".join(f"{roman(i)}. {t}" for i, (t, *_rest) in enumerate(items))


# ═══════════════════════ cause and effect ═══════════════════════
REL = {"C12": "I brought about II", "C21": "II brought about I", "COM": "A shared cause lies behind both",
       "IND": "Each has its own, separate cause"}
RELERR = {"C12": "takes I as the cause of II", "C21": "takes II as the cause of I", "COM": "puts both down to one shared cause",
          "IND": "treats the two as unconnected"}

CAE_PAIR_1 = [
    ("Heavy rain fell without a break for three days over the hill district.", "Several roads in the hill district were blocked by landslides.", "C12",
     "prolonged rain loosens slopes, and the landslides follow from it"),
    ("The city's bus fares were raised by twenty per cent.", "The cost of diesel for the city's buses rose sharply last quarter.", "C21",
     "a sharp rise in fuel cost is a direct reason to raise fares"),
    ("Many students in the town scored poorly in mathematics this year.", "A new shopping mall opened in the town this year.", "IND",
     "a mall opening has no bearing on mathematics scores, and neither event explains the other"),
    ("Vegetable prices in the local market have doubled.", "Farmers in the region report that most of their crop was destroyed.", "C21",
     "a destroyed crop cuts supply, which pushes prices up"),
    ("The school fitted water purifiers in every classroom block.", "Cases of stomach infection among the pupils fell over the next term.", "C12",
     "cleaner drinking water lowers water-borne infection, and the fall came after the purifiers"),
    ("Ticket sales at the town's cinema halls fell sharply during the week.", "Restaurants in the town reported very few diners during the same week.", "COM",
     "neither can produce the other; both point to one cause that kept people at home, such as a curfew or a storm"),
    ("The government cut the import duty on edible oils.", "Retail prices of cooking oil came down within a month.", "C12",
     "a lower duty lowers the landed cost of oil, and the price fall followed"),
    ("The number of bird species seen in the wetland has fallen.", "A factory upstream began releasing untreated waste into the river feeding the wetland.", "C21",
     "polluted inflow degrades the wetland habitat that the birds depend on"),
]
CAE_PAIR_2 = [
    ("The state government announced free bus travel for women on city routes.", "The number of women riding city buses rose by a third within two months.", "C12",
     "removing the fare lowers the cost of travel, and the rise followed the announcement"),
    ("Several private coaching centres in the city have shut down.", "The admission board replaced its written entrance test with selection based on school marks.", "C21",
     "with no entrance test to prepare for, demand for coaching falls"),
    ("Schools in the district remained closed on Monday.", "Government offices in the district remained closed on Monday.", "COM",
     "school closure does not close offices or the reverse; both follow from one order, such as a declared holiday"),
    ("The bank raised the interest rate it pays on fixed deposits.", "The bank's deposits had been falling for three quarters in a row.", "C21",
     "falling deposits give the bank a reason to offer a better rate, and the fall came first"),
    ("Rail traffic on the coastal line was suspended on Tuesday.", "A cyclone crossed the coast near the port town on Tuesday.", "C21",
     "a cyclone makes running trains on a coastal line unsafe"),
    ("The software firm moved its support staff to working from home.", "The electricity bill for the firm's office fell by half.", "C12",
     "an emptier office uses less power, so the bill falls after the move"),
    ("Attendance in the city's parks was unusually low on Sunday.", "Hospitals in the city treated many patients for heat stroke on Sunday.", "COM",
     "heat-stroke cases do not empty parks or the reverse; both point to an intense heatwave"),
    ("Two crops in a row failed in the region's villages.", "Many young people from those villages left for jobs in the cities.", "C12",
     "lost farm income pushes young people to look for work elsewhere"),
]
CAE_CAUSE = [
    ("Long queues formed at the petrol pumps of a city on Friday evening.", "A rumour spread that fuel supply would stop over the weekend.",
     "A feared shortage makes people rush to fill up at once, which produces sudden queues.",
     [("Many motorists reached work late the next morning.", "REV"), ("Petrol pump staff were issued new uniforms that week.", "IRR"),
      ("The city has always had a large number of petrol pumps.", "BG")]),
    ("Attendance at the village primary school rose sharply this year.", "The school began serving a free cooked midday meal.",
     "A free meal gives families a direct reason to send children every day.",
     [("The school will need more teachers next year.", "REV"), ("A few pupils won prizes at the district sports meet.", "IRR"),
      ("The school building was painted in bright colours.", "IRR")]),
    ("A large number of trains on the northern route ran late this week.", "Dense fog cut visibility along the route.",
     "Poor visibility forces trains to run slowly, which delays them across the route.",
     [("Passengers complained about the delays on social media.", "REV"), ("The railway printed a new timetable some years ago.", "OLD"),
      ("Many travellers on the route prefer trains to buses.", "BG")]),
    ("The town's only cold-storage unit lost its entire stock of potatoes.", "A power failure at the unit lasted four days.",
     "Without power the unit cannot keep produce cold, so the stock rots.",
     [("Potato prices in the town rose the following month.", "REV"), ("Potatoes are grown widely in the area around the town.", "BG"),
      ("The unit has been in use for about twenty years.", "BG")]),
    ("Sales of umbrellas in the city's shops tripled in a single week.", "The monsoon arrived early, with heavy showers.",
     "Sudden rain creates sudden demand for umbrellas.",
     [("Shopkeepers placed larger umbrella orders for the next week.", "REV"), ("Umbrella makers launched new colours a year earlier.", "OLD"),
      ("The city has a large student population.", "BG")]),
    ("The district's hospitals ran short of anti-snake-venom serum.", "Floods drove snakes into villages, and snake-bite cases rose.",
     "More bites mean more serum used, which exhausts the stock.",
     [("The health department ordered extra serum for the next month.", "REV"), ("The serum has to be stored at a low temperature.", "BG"),
      ("Doctors in the district attended a training course.", "IRR")]),
    ("Fewer tourists visited the hill town this summer than last summer.", "The only highway to the town was shut for repairs for two months.",
     "Closing the only road access stops visitors from reaching the town.",
     [("Hotel owners in the town cut their room rates sharply in August.", "REV"), ("The town has a pleasant climate in the summer months.", "OPP"),
      ("Tourists in general prefer to travel in groups.", "IRR")]),
    ("Milk supply to the city fell by a quarter last week.", "Dairy farmers held a strike over procurement prices.",
     "A strike by producers cuts supply at once.",
     [("Tea stalls in the city raised the price of tea.", "REV"), ("Milk is rich in calcium and protein.", "IRR"),
      ("The city's population has grown steadily over a decade.", "BG")]),
]
CAE_EFFECT = [
    ("The state raised the minimum age for a two-wheeler licence from 16 to 18.", "Fewer 16- and 17-year-olds will ride two-wheelers legally.",
     "Those under 18 can no longer get a licence, so legal riding in that age group falls.",
     [("Road accidents in the state will stop altogether.", "EXT"), ("More 16-year-olds will apply for two-wheeler licences.", "OPP"),
      ("Two-wheeler makers will close all their factories.", "EXT")]),
    ("A city doubled parking charges in its central market area.", "Some shoppers will switch to public transport to reach the market.",
     "Dearer parking raises the cost of driving there, nudging some people to other modes.",
     [("Every shop in the market will close down.", "EXT"), ("Parking in the central market will become free of charge on weekends.", "CON"),
      ("Car sales across the whole country will collapse.", "EXT")]),
    ("The board announced that the Class 10 examination would be held a month earlier than usual.", "Schools will try to finish the syllabus sooner.",
     "With less time before the examination, schools will speed up teaching.",
     [("The examination will be cancelled this year.", "CON"), ("Students will stop attending school altogether.", "EXT"),
      ("The board will lengthen the syllabus for this year.", "OPP")]),
    ("The central bank cut the rate at which it lends to commercial banks.", "Commercial banks may lower the interest rates on their loans.",
     "Cheaper funds for banks are usually passed on, at least in part, as cheaper loans.",
     [("Inflation will vanish within a week.", "EXT"), ("Banks will stop giving loans to anyone.", "OPP"),
      ("All savers in the country will close their bank accounts at once.", "EXT")]),
    ("The government banned the export of a staple grain.", "More of the grain will stay in the domestic market.",
     "Grain that would have gone abroad must now be sold at home.",
     [("Farmers will stop growing the grain entirely.", "EXT"), ("The grain will become unavailable within the country.", "OPP"),
      ("World demand for the grain will disappear.", "EXT")]),
    ("A hill state made a permit compulsory for vehicles entering a fragile valley.", "The number of vehicles entering the valley will fall.",
     "A permit adds a hurdle and a cap, so fewer vehicles get in.",
     [("Tourism in the whole state will come to an end.", "EXT"), ("The valley will be closed to every visitor.", "CON"),
      ("Vehicle prices across the state will rise.", "UNS")]),
    ("A company announced that it would close its only plant in a small town.", "Many workers in the town will have to look for new jobs.",
     "The plant's workers lose their jobs when it closes.",
     [("The town's population will double.", "OPP"), ("The company's products will become free.", "UNS"),
      ("All shops in the country will lose their business.", "EXT")]),
    ("A railway added an extra overnight train between two busy cities.", "Some travellers who could not get tickets before will now get berths.",
     "More seats on the route ease the shortage of tickets.",
     [("Air travel between the two cities will end.", "EXT"), ("Trains on every other route will be cancelled.", "UNS"),
      ("Buses running between the two cities will be fuller than before.", "OPP")]),
]
CAE_COMMON = [
    ("Schools across the coastal district stayed closed on Thursday.", "Fishermen in the district did not take their boats out on Thursday.",
     "A severe cyclone warning was issued for the coast.", "A storm warning would both close schools and keep boats ashore.",
     [("The fishermen's union called a strike for Thursday.", "PART"), ("Thursday was the last day of the school term.", "PART"),
      ("Fish prices in the district rose on Friday.", "REV")]),
    ("Sales of air coolers rose sharply in the city.", "Daily demand for electricity in the city reached a record.",
     "The city recorded its hottest spell in many years.", "Extreme heat drives both cooler purchases and power demand.",
     [("Cooler makers offered heavy discounts.", "PART"), ("The power utility added a new substation in the city that month.", "IRR"),
      ("The regulator cut electricity tariffs.", "PART")]),
    ("Vegetable prices rose in the city's markets.", "Several petrol pumps in the city ran dry.",
     "A transporters' strike halted trucks across the state.", "Stopped trucks hold up both farm produce and fuel tankers.",
     [("Farmers in the region harvested a smaller crop.", "PART"), ("Oil companies raised the price of petrol.", "PART"),
      ("More people in the city bought cars.", "IRR")]),
    ("Several flights at the airport were diverted on Monday morning.", "Traffic on the city's expressway crawled on Monday morning.",
     "Dense fog covered the city on Monday morning.", "Fog stops planes landing and slows drivers at the same time.",
     [("A new passenger terminal opened at the airport that week.", "IRR"), ("The expressway toll was raised.", "PART"),
      ("Airlines cut their fares on Monday.", "IRR")]),
    ("Enrolment in the town's government schools rose.", "Admissions to the town's private schools fell.",
     "Many families in the town suffered a sharp loss of income.", "Lower incomes push families away from fee-charging schools and towards free ones.",
     [("The government school appointed a new and popular headmaster.", "PART"), ("The town's population fell sharply.", "OPP"),
      ("Private schools opened extra sections.", "OPP")]),
    ("Many households in the colony stored water in drums.", "Water tankers came to the colony every morning.",
     "The colony's piped water supply was disrupted.", "Without piped water, residents store water and depend on tankers.",
     [("Water drums went on sale at a discount.", "PART"), ("A new tanker company registered in the city.", "PART"),
      ("Residents of the colony planted more gardens.", "IRR")]),
    ("Several wells in the village have run dry.", "Farmers in the village have switched from paddy to millet.",
     "Rainfall in the area has been scanty for two years.", "Poor rain lowers wells and favours a crop that needs little water.",
     [("Millet seed was handed out free in the village.", "PART"), ("A well-digging machine was brought to the village.", "IRR"),
      ("Paddy fetched higher prices in the market.", "OPP")]),
    ("Share prices of airline companies fell.", "Bus operators on long routes raised their fares.",
     "The price of fuel rose sharply.", "Costlier fuel squeezes airline profits and pushes bus fares up.",
     [("Airlines launched several new routes.", "IRR"), ("Bus drivers asked for higher pay.", "PART"),
      ("Passenger traffic at airports rose.", "OPP")]),
]


def cae_items():
    def pair(band, level, data, rule):
        for a, b, rel, why in data:
            stem = f"I. {a}\nII. {b}\n\nHow are the two events most likely connected?"
            wrongs = [(REL[r], f"{RELERR[r]}, but {why}") for r in ("C12", "C21", "COM", "IND") if r != rel]
            X.mcq(CAE, band, level, stem, REL[rel], wrongs, [f"{why[0].upper()}{why[1:]}.", f"Answer: {REL[rel]}."],
                  FORMULA[CAE], TRAP[CAE], rule=rule)
    pair(1, "L1", CAE_PAIR_1, "cae-pair")
    for ev, key, why, wr in CAE_CAUSE:
        single(CAE, 1, "L2", f"{ev}\n\nWhat most likely brought this about?", key, why, wr, "cae-cause-of")
    pair(2, "L2", CAE_PAIR_2, "cae-pair-close")
    for ev, key, why, wr in CAE_EFFECT:
        single(CAE, 2, "L3", f"{ev}\n\nWhat is the most likely result, at least in the short run?", key, why, wr, "cae-effect-of")
    for a, b, key, why, wr in CAE_COMMON:
        single(CAE, 3, "L3", f"I. {a}\nII. {b}\n\nBoth events most likely stem from which single cause?", key, why, wr, "cae-common-cause")


# ═══════════════════════ course of action ═══════════════════════
COA_TWO = [
    ("Many passengers fall while boarding crowded suburban trains at the city's busiest station in peak hours.",
     [("The railway should post staff on the platforms at peak hours to regulate boarding.", 1, "it directly tackles unsafe boarding at little cost"),
      ("All suburban trains should be stopped during peak hours.", 0, "halting the service would strand lakhs of commuters, far out of proportion to the problem")]),
    ("Water supply in several wards has been contaminated after a pipeline burst near a drain.",
     [("The civic body should repair the pipeline immediately.", 1, "it removes the source of contamination"),
      ("Residents should be told to boil drinking water until the repaired line is tested.", 1, "it protects health while the repair is completed")]),
    ("A survey found that many shopkeepers in the market do not issue bills to customers.",
     [("Every shop in the market should be closed permanently.", 0, "closing all shops is a blanket penalty that does not fix billing"),
      ("Customers should be made aware of their right to ask for a bill.", 1, "informed customers create pressure for bills to be issued")]),
    ("The number of students choosing science after Class 10 in the district has fallen this year.",
     [("Science should be made compulsory for every student up to graduation.", 0, "forcing one stream on all students is extreme and ignores their choices"),
      ("The arts stream should be abolished in the district.", 0, "removing another stream is drastic and does not address why science is less chosen")]),
    ("A stretch of the national highway has seen several night-time accidents because of poor lighting.",
     [("Street lights and reflective markers should be installed on that stretch.", 1, "it fixes the stated cause, poor visibility"),
      ("Night driving on the stretch should be banned permanently.", 0, "a permanent ban on a national highway is out of proportion when lighting can be fixed")]),
    ("Patients at a government hospital complain that medicines prescribed to them are not available in its pharmacy.",
     [("The hospital should review its medicine stock and restock the shortfall.", 1, "it removes the shortage at its source"),
      ("Patients should be told where else they can get the medicine until stock arrives.", 1, "it helps patients in the meantime at no real cost")]),
    ("Some private buses in the city are running without valid fitness certificates.",
     [("The transport department should inspect these buses and act against those without certificates.", 1, "it enforces the existing rule on the offending buses"),
      ("All private buses in the city should be banned.", 0, "banning every private bus punishes compliant operators and cripples transport")]),
    ("Farmers in a district get very low prices for tomatoes at harvest time.",
     [("Tomato cultivation in the district should be banned.", 0, "a ban destroys farmers' livelihoods instead of improving prices"),
      ("Cold storage and processing units should be encouraged in the district.", 1, "storage and processing reduce distress sales at harvest")]),
    ("A large number of fake currency notes have been found circulating in a border district.",
     [("The police should step up checks to trace the source of the notes.", 1, "it targets the origin of the fake notes"),
      ("Banks and shopkeepers should be shown how to spot fake notes.", 1, "it stops fake notes from passing from hand to hand")]),
    ("Students of a college complain that the library is closed during their free hours.",
     [("The library's timings should be revised in consultation with students.", 1, "it matches opening hours to when students can use the library"),
      ("The college should stop buying new books for the library.", 0, "it has nothing to do with timings and harms students")]),
    ("A few spectators threw bottles onto the field during a cricket match at the city stadium.",
     [("Cricket matches should no longer be played at the stadium.", 0, "punishing the whole sport for a few offenders is out of proportion"),
      ("Spectators should be barred from every sports event in the country.", 0, "a nationwide ban on spectators is wildly excessive")]),
    ("Many children in a village were found to be anaemic.",
     [("Iron supplements and nutrition advice should be given through the village health centre.", 1, "it treats the condition and prevents more cases"),
      ("Children in the village should be kept out of school until they recover.", 0, "stopping school does not treat anaemia and harms learning")]),
    ("Monsoon rain has caused waterlogging in the low-lying parts of the city.",
     [("The civic body should pump out the water and clear blocked drains.", 1, "it gives relief from the present waterlogging"),
      ("Better drainage for low-lying areas should be planned before the next monsoon.", 1, "it prevents the problem from recurring")]),
    ("Many candidates complained that the online application form for a recruitment examination kept crashing on the last day.",
     [("The recruitment examination should be scrapped.", 0, "cancelling the examination is far out of proportion to a website fault"),
      ("The last date for applying should be extended by a few days.", 1, "it gives affected candidates a fair chance to apply")]),
    ("Elephants from a nearby forest have been damaging crops in villages on its edge.",
     [("All the elephants should be shifted to a zoo.", 0, "removing wild elephants wholesale is impractical and harmful"),
      ("Villagers should be compensated for crop losses and warned when herds approach.", 1, "it reduces losses and helps villagers protect their crops")]),
    ("A popular children's toy has been found to contain lead paint.",
     [("Sale of the toy should be stopped and existing stock recalled.", 1, "it removes a toxic product from children's hands"),
      ("Other toys from the same maker should be tested.", 1, "the same paint may have been used in other products")]),
]
COA_BEST = [
    ("A school bus carrying 30 pupils broke down on a busy highway in the afternoon heat.",
     "Arrange another vehicle to take the pupils home and inform their parents.",
     "The pupils' safety on the highway comes first; a replacement vehicle and word to parents deal with it at once.",
     [("Complain to the bus manufacturer and wait for its formal written reply.", "DELAY"), ("Order the school to sell all its buses at once.", "EXT"),
      ("Write to the highway authority about the condition of the road.", "IRR")]),
    ("Smoke is seen coming out of a transformer in a crowded residential lane.",
     "Cut the power to the transformer and call the fire service.",
     "Isolating the power and calling firefighters prevents a fire from spreading.",
     [("Wait to see whether the smoke stops on its own by evening.", "DELAY"), ("Ask the residents to leave the city for a week.", "EXT"),
      ("Plan to replace every transformer in the city within five years.", "DELAY")]),
    ("An examination centre finds that the question papers for one subject arrived with a broken seal.",
     "Report the breach to the board and use the reserve set of papers.",
     "A broken seal may mean a leak; the board must know, and a sealed reserve set keeps the test fair.",
     [("Hold the examination with the opened papers and tell nobody.", "UNS"), ("Cancel the examination at every centre in the state for the year.", "EXT"),
      ("Ask the candidates whether they would like to write the paper.", "IRR")]),
    ("A large crowd has gathered at a temple fair, and the main exit gate is jammed.",
     "Open the other gates and guide people out in batches.",
     "More exits and controlled movement relieve the crush at the jammed gate.",
     [("Ask the police to disperse the crowd by force.", "EXT"), ("Announce that the fair will never be held again.", "EXT"),
      ("Switch off the fair's loudspeakers to save electricity.", "IRR")]),
    ("A housing society's water tank has tested positive for harmful bacteria.",
     "Stop supplying drinking water from the tank, then clean and disinfect it.",
     "Stopping the supply protects residents now; cleaning removes the contamination.",
     [("Ignore the report, since nobody has fallen ill so far.", "DELAY"), ("Ask all the residents to move to another housing society at their own cost.", "EXT"),
      ("Order a fresh survey of every water tank in the country.", "IRR")]),
    ("A hiker has gone missing on a mountain trail, and night is falling.",
     "Alert the local rescue team with the hiker's last known location.",
     "A trained team with a starting point gives the best chance of finding the hiker before conditions worsen.",
     [("Wait until next week to see whether the hiker comes back.", "DELAY"), ("Close the trail to all hikers for the next ten years.", "EXT"),
      ("Publish an article on the dangers of hiking alone.", "IRR")]),
    ("A bank's ATM in a busy market is dispensing torn notes.",
     "Stop the ATM, replace the notes and settle customers' complaints.",
     "Halting the machine stops more torn notes going out; replacing them and settling claims fixes the harm.",
     [("Leave the machine running until the cash in it runs out on its own.", "DELAY"), ("Shut every ATM of the bank across the country.", "EXT"),
      ("Advise customers to stop using cash altogether.", "EXT")]),
    ("The roof of a government school classroom has developed large cracks just before the rains.",
     "Move classes out of that room and get the roof inspected and repaired.",
     "Pupils must not sit under a damaged roof; inspection and repair fix the fault.",
     [("Wait for the rains to see whether the roof leaks.", "DELAY"), ("Close the school until a new building is ready in five years.", "EXT"),
      ("Ask the pupils to bring umbrellas to class.", "IRR")]),
]
COA_THREE = [
    ("Cases of food poisoning have been reported from a hostel mess.",
     [("Samples of the food should be tested by health officials.", 1, "testing finds what caused the poisoning"),
      ("The mess contractor's licence should be reviewed if lapses are found.", 1, "it holds the contractor to account on evidence"),
      ("All hostels in the state should be closed.", 0, "closing every hostel is out of proportion to one mess")]),
    ("A heritage building in the old city shows new cracks after heavy rain.",
     [("Experts should inspect the building's structure.", 1, "an inspection shows how serious the damage is"),
      ("Visitors should be kept out until it is declared safe.", 1, "it protects visitors from a possible collapse"),
      ("Repairs should be carried out by conservation specialists.", 1, "specialists can repair it without destroying its heritage value")]),
    ("Fishermen report that catches near the coast have dropped because trawlers are fishing in the shallow zone.",
     [("Trawlers should be kept out of the shallow coastal zone.", 1, "it removes the stated cause of the drop"),
      ("Patrolling of the coastal zone should be stepped up.", 1, "patrols enforce the restriction"),
      ("Fishing should be banned along the entire coastline.", 0, "a total ban would hurt the very fishermen who complained")]),
    ("Many senior citizens in a city find it hard to use online forms to claim their pensions.",
     [("Help desks should be set up at pension offices.", 1, "it gives direct help with the forms"),
      ("Senior citizens should be told to learn computers before claiming.", 0, "it shifts the burden onto them and delays their pensions"),
      ("Volunteers could be trained to help them fill in the forms at home.", 1, "it reaches those who cannot travel to an office")]),
    ("Chain-snatching incidents have risen in a residential area.",
     [("Police patrols in the area should be increased.", 1, "visible patrols deter snatchers"),
      ("Residents should be told to stay indoors after dusk permanently.", 0, "it curbs residents' freedom instead of dealing with the crime"),
      ("Working street lights and CCTV cameras should be put up at vulnerable spots.", 1, "lighting and cameras deter crime and help identify offenders")]),
    ("Large quantities of grain stored in the open at a procurement centre were damaged by unseasonal rain.",
     [("Covered storage should be built at the procurement centre.", 1, "it protects grain from rain"),
      ("Grain should be moved more quickly from the centre to warehouses.", 1, "it shortens the time grain lies in the open"),
      ("Procurement of grain from farmers should be stopped.", 0, "stopping procurement harms farmers and does not protect stored grain")]),
    ("Students of a university allege that their answer sheets were evaluated carelessly.",
     [("Students should be able to ask for re-evaluation.", 1, "it gives a remedy for careless marking"),
      ("The university should be derecognised.", 0, "derecognition is far out of proportion and harms all students"),
      ("Evaluators should be given clearer marking guidelines.", 1, "clearer guidelines reduce careless marking in future")]),
    ("A sudden surge in fever cases has stretched a district hospital.",
     [("Extra beds and staff should be sent to the hospital for the time being.", 1, "it meets the immediate load"),
      ("The cause of the fever should be investigated.", 1, "finding the cause is needed to stop the surge"),
      ("Residents should be told about simple preventive steps.", 1, "prevention reduces new cases")]),
]
COA_WORSE = [
    ("A city faces severe traffic congestion on its main roads during office hours.",
     "Removing the bus lanes so that more cars can use the full road width.",
     "Taking road space from buses pushes commuters into cars, adding vehicles to the congestion.",
     [("Staggering office start and finish times across sectors of the city.", "HELP"), ("Running city buses more often on the main roads.", "HELP"),
      ("Linking the traffic signals along the main roads.", "HELP")]),
    ("A town's groundwater level has been falling steadily.",
     "Offering free electricity for unlimited pumping of groundwater.",
     "Free power removes any cost of pumping, so more water is drawn and the level falls faster.",
     [("Promoting drip irrigation among the town's farmers.", "HELP"), ("Making rainwater harvesting compulsory in new buildings.", "HELP"),
      ("Restoring old ponds so that they recharge the aquifer.", "HELP")]),
    ("A school wants its pupils to read more books outside the syllabus.",
     "Dropping library periods and giving marks only for syllabus tests.",
     "It takes away the time and the reason to read beyond the syllabus.",
     [("Setting up reading corners in classrooms with varied books.", "HELP"), ("Holding a monthly book-talk session for each class.", "HELP"),
      ("Letting pupils borrow books over the holidays.", "HELP")]),
    ("A hospital's emergency ward is crowded with patients who have only minor ailments.",
     "Closing the hospital's outpatient clinic in the evenings.",
     "With the clinic shut, people with minor ailments have nowhere to go but the emergency ward.",
     [("Placing a triage desk at the emergency entrance.", "HELP"), ("Opening an evening clinic for minor ailments.", "HELP"),
      ("Telling people about nearby primary health centres.", "HELP")]),
    ("A river flowing through a city is polluted by untreated sewage.",
     "Putting off the sewage treatment plant to save money this year.",
     "Delaying treatment means more raw sewage keeps flowing into the river.",
     [("Connecting open drains to the existing treatment plants.", "HELP"), ("Fining industries that discharge waste into the river.", "HELP"),
      ("Monitoring the river's water quality at several points.", "HELP")]),
    ("A company is losing skilled employees to its competitors.",
     "Cutting the training budget and freezing all promotions.",
     "Fewer chances to grow give skilled staff another reason to leave.",
     [("Comparing its pay with the market rate and adjusting it.", "HELP"), ("Setting out clear career paths for employees.", "HELP"),
      ("Holding exit interviews to learn why people leave.", "HELP")]),
    ("A village has repeated outbreaks of diarrhoea during the monsoon.",
     "Moving the drinking-water source to an open pond beside the drains.",
     "An unprotected pond near drains is easily contaminated, spreading infection further.",
     [("Chlorinating the village wells before the rains.", "HELP"), ("Stocking oral rehydration salts at the health centre.", "HELP"),
      ("Building household toilets to end open defecation in the village.", "HELP")]),
    ("Young people in a town have few chances to find jobs locally.",
     "Closing the town's industrial training institute to cut costs.",
     "Removing local skill training leaves young people even less employable.",
     [("Offering short skill courses linked to the needs of local industries.", "HELP"), ("Making loans easier for small local businesses.", "HELP"),
      ("Setting up a job placement cell in the town.", "HELP")]),
]


def coa_items():
    for k, (s, items) in enumerate(COA_TWO):
        stem = f"Situation: {s}\n\nProposed steps:\n{listed(items)}\n\nWhich of the proposed steps are worth pursuing?"
        two(COA, 1, "L1" if k < 8 else "L2", stem, [(v, r) for _, v, r in items], "coa-two" if k < 8 else "coa-two-b")
    for s, key, why, wr in COA_BEST:
        single(COA, 2, "L2", f"Situation: {s}\n\nWhat should be done first?", key, why, wr, "coa-first-step")
    for s, items in COA_THREE:
        stem = f"Situation: {s}\n\nProposed steps:\n{listed(items)}\n\nWhich of the proposed steps are worth pursuing?"
        three(COA, 2, "L3", stem, [(v, r) for _, v, r in items], "coa-three")
    for s, key, why, wr in COA_WORSE:
        single(COA, 3, "L3", f"Situation: {s}\n\nWhich proposed step would most likely make matters worse?", key, why, wr, "coa-worse")


# ═══════════════════════ arguments ═══════════════════════
ARG_TWO = [
    ("Should helmets be compulsory for pillion riders on two-wheelers?",
     [("Yes. Head injuries are a leading cause of death among pillion riders in road accidents.", 1, "it rests on a serious and direct consequence for safety"),
      ("No. Wearing a helmet spoils one's hairstyle.", 0, "a matter of appearance is trivial against safety")]),
    ("Should mobile phones be banned in school classrooms?",
     [("Yes. They distract pupils during lessons.", 1, "distraction directly affects learning in class"),
      ("No. Under a teacher's guidance, pupils can use them to look up useful information during lessons.", 1, "it points to a real educational use that a ban would lose")]),
    ("Should all shops in the city be required to close by 8 p.m.?",
     [("Yes. Shops in some other countries close early.", 0, "what is done elsewhere is not a reason of weight here"),
      ("No. Many working people can shop only after office hours, and shops would lose trade.", 1, "it shows a real cost to shoppers and shopkeepers")]),
    ("Should the government give free electricity to all households?",
     [("Yes. Everyone likes getting things free.", 0, "liking free things is a matter of taste, not a reason of public weight"),
      ("No. Electricity is a modern invention.", 0, "the age of an invention has nothing to do with the question")]),
    ("Should voting in elections be made compulsory?",
     [("Yes. The result would then reflect the views of all citizens more fully.", 1, "it bears directly on how representative elections are"),
      ("No. Compulsion would take away the freedom to abstain, and enforcing it would be costly.", 1, "it raises a real concern about liberty and cost")]),
    ("Should loudspeakers be banned at night in residential areas?",
     [("Yes. Noise at night disturbs sleep, especially for the sick and the elderly.", 1, "it rests on a real harm to residents' health"),
      ("No. Many companies make loudspeakers.", 0, "who makes loudspeakers has no bearing on night-time use")]),
    ("Should students be allowed to choose their subjects from Class 9?",
     [("Yes. Students in some schools already wear casual clothes.", 0, "dress rules have nothing to do with subject choice"),
      ("No. Most students that age lack the information to make choices that shape their careers.", 1, "it raises a real risk of poor early choices")]),
    ("Should plastic bottles be banned on trekking routes in the hills?",
     [("Yes. Discarded bottles pile up along the routes and harm the fragile environment.", 1, "it rests on a real and lasting harm"),
      ("No. Trekkers need water during the trek.", 0, "a ban on plastic bottles does not deny water; refillable bottles can be carried")]),
    ("Should the retirement age of government employees be raised to 65?",
     [("Yes. People now stay healthy and productive longer, and their experience would be kept.", 1, "it points to a real gain in capacity"),
      ("No. It would delay openings for young job-seekers.", 1, "it points to a real cost to new entrants")]),
    ("Should cities have separate lanes for cyclists?",
     [("Yes. Cycling would be safer, and more people might cycle instead of driving.", 1, "it rests on safety and a real benefit to traffic"),
      ("No. Cycles are slower than cars.", 0, "being slower is the very reason a separate lane helps")]),
    ("Should television advertisements for junk food be banned during children's programmes?",
     [("Yes. Such advertising encourages unhealthy eating habits among children.", 1, "it rests on a real harm to children's health"),
      ("No. Advertisements are part of television.", 0, "it merely describes television and gives no reason")]),
    ("Should examinations be abolished at the primary level?",
     [("Yes. Examinations make young children anxious and reduce learning to memorisation.", 1, "it raises real harms to young learners"),
      ("No. Without some assessment, teachers and parents cannot tell whether a child is learning.", 1, "it raises a real need that abolition would leave unmet")]),
    ("Should private vehicles be banned in the old city's narrow lanes?",
     [("Yes. Congestion in the lanes blocks ambulances and fire engines.", 1, "it rests on a serious safety consequence"),
      ("No. Lanes in some other cities are wide.", 0, "the width of other cities' lanes is irrelevant here")]),
    ("Should a city build a second airport now that its existing airport is full?",
     [("Yes. Airports look modern.", 0, "appearance is a superficial reason"),
      ("No. Building an airport takes time.", 0, "the time taken is no reason to avoid meeting a real need")]),
    ("Should the town hold its annual fair during the monsoon instead of in winter?",
     [("Yes. The monsoon is a beautiful season.", 0, "a matter of taste is not a reason of weight"),
      ("No. Rain would wash out stalls and make the fairground muddy and unsafe, cutting attendance.", 1, "it rests on real practical harm to the fair")]),
    ("Should the city rename all its streets after famous scientists?",
     [("Yes. Scientists are clever people.", 0, "admiration for scientists does not justify renaming every street"),
      ("No. Some new names might be hard to pronounce.", 0, "difficulty in pronouncing names is a trivial objection")]),
]
ARG_FOR = [
    ("making first-aid training compulsory for school teachers",
     "Teachers are often the first adults present when a pupil is hurt at school.",
     "It ties the training to a real and frequent need: fast help for injured pupils.",
     [("First-aid kits are cheap to buy for schools.", "IRR"), ("Some teachers enjoy learning new things.", "TRIV"),
      ("First aid was taught as a subject in some of the country's schools decades ago.", "PREC")]),
    ("rainwater harvesting in all new buildings of a water-scarce city",
     "It would recharge the groundwater the city depends on in summer.",
     "It addresses the city's real problem, water scarcity, through recharge.",
     [("Rainwater costs nothing to collect.", "TRIV"), ("Some architects like the look of harvesting pits in a building's courtyard.", "TRIV"),
      ("It rains in many cities around the world.", "IRR")]),
    ("a fixed weekly holiday for delivery workers",
     "Workers who get no rest are more prone to road accidents and illness.",
     "It rests on a serious consequence for the workers and for road safety.",
     [("Many delivery workers are young.", "IRR"), ("Other workers in the city would also like to have more holidays each month.", "TRIV"),
      ("Delivery apps use bright colour schemes.", "IRR")]),
    ("planting trees along the state's highways",
     "Trees cut dust and noise and give shade to travellers.",
     "It names direct benefits to people using the highways.",
     [("Trees planted along highways take several years to grow to full height.", "AGAINST"), ("Some trees flower in the spring.", "TRIV"),
      ("Highways run for long distances.", "IRR")]),
    ("publishing the government's spending on each public project online",
     "It lets citizens check whether money is being used as intended.",
     "It names the core public benefit: accountability for public money.",
     [("Many people now own smartphones.", "IRR"), ("Websites are cheap to set up.", "TRIV"),
      ("Some other countries publish many government documents on their websites.", "PREC")]),
    ("requiring food-delivery packaging to be recyclable",
     "Single-use packaging is a growing share of the city's landfill waste.",
     "It ties the rule to a real and growing environmental cost.",
     [("Recyclable packaging comes in many colours, shapes and sizes these days.", "TRIV"), ("Food tastes the same in any packaging.", "IRR"),
      ("Customers often order food late at night.", "IRR")]),
    ("free health check-ups for everyone above 60",
     "Catching illness early lowers treatment costs and saves lives.",
     "It names a serious health and cost benefit.",
     [("Older people have more free time.", "TRIV"), ("Hospitals in most cities now have comfortable waiting rooms for patients.", "IRR"),
      ("A check-up takes only a few hours.", "TRIV")]),
    ("reserving a coach for women on overnight trains",
     "It would make women safer on long overnight journeys.",
     "It rests on the safety of passengers, a reason of real weight.",
     [("Overnight trains run at fixed times.", "IRR"), ("Coaches have their numbers painted on them.", "IRR"),
      ("Some metro lines in the country already have coaches reserved for women.", "PREC")]),
]
ARG_THREE = [
    ("Should heavy trucks be kept out of the city in the daytime?",
     [("Yes. It would ease daytime congestion and cut accidents.", 1, "it rests on real traffic and safety gains"),
      ("No. Trucks are painted in bright colours.", 0, "the colour of trucks is irrelevant"),
      ("Yes. Air in crowded areas would be cleaner during the day.", 1, "cleaner air is a real health benefit")]),
    ("Should pupils who score high marks be given cash rewards?",
     [("Yes. It may encourage pupils to work harder.", 1, "motivation bears directly on learning"),
      ("No. It may lead pupils to value marks above understanding.", 1, "it raises a real risk to how pupils learn"),
      ("Yes. Cash is easy to count.", 0, "ease of counting is trivial")]),
    ("Should old trees along a city road be cut down to widen it?",
     [("No. The trees give shade and clean air that cannot be replaced quickly.", 1, "it rests on a real and lasting loss"),
      ("Yes. A wider road would ease traffic and cut travel time for thousands each day.", 1, "it rests on a real benefit to many people"),
      ("No. The trees were planted by a famous person.", 0, "who planted the trees is not a reason of weight")]),
    ("Should online classes replace classroom teaching in colleges?",
     [("Yes. Online classes are new.", 0, "newness alone is not a reason"),
      ("No. Many students lack a reliable internet connection.", 1, "it shows that many students would be shut out"),
      ("No. Laboratory and practical work cannot be done fully online.", 1, "it shows a real gap in what online classes can deliver")]),
    ("Should a tax be placed on sugary drinks?",
     [("Yes. It would discourage overconsumption linked to obesity and diabetes.", 1, "it rests on a real health benefit"),
      ("Yes. The money raised could fund public health programmes.", 1, "it points to a real use of the revenue"),
      ("No. Sugary drinks taste good.", 0, "taste is a matter of preference")]),
    ("Should government jobs be filled only through written examinations?",
     [("Yes. Written tests are a fair way to compare large numbers of candidates.", 1, "objectivity in selection is a real benefit"),
      ("No. Some posts need skills, such as driving or nursing, that a written test cannot measure.", 1, "it shows a real limit of written tests"),
      ("No. Examinations are held in large halls.", 0, "where examinations are held is irrelevant")]),
    ("Should the night curfew in a town be lifted soon after a riot?",
     [("No. Peace may not yet be fully restored, and violence could flare up again.", 1, "it rests on a real risk to life"),
      ("Yes. A long curfew hurts daily-wage earners and essential services.", 1, "it rests on a real hardship"),
      ("Yes. Hospitals report that patients cannot reach them at night.", 1, "it rests on a serious health consequence")]),
    ("Should all government offices move to a five-day week?",
     [("Yes. Employees would get more rest and might work better.", 1, "rest and productivity bear on the question"),
      ("Yes. Other offices have computers too.", 0, "having computers has nothing to do with working days"),
      ("No. Citizens may find it harder to get work done if offices close an extra day.", 1, "it rests on a real cost to the public")]),
]
ARG_AGAINST = [
    ("replacing all government school textbooks every year",
     "Frequent changes waste money and confuse teachers part-way through a course.",
     "It names real costs: waste of money and disruption to teaching.",
     [("Textbooks have colourful covers.", "TRIV"), ("Some pupils prefer old books.", "TRIV"),
      ("Textbooks are printed in many languages and in large numbers every year.", "IRR")]),
    ("allowing shops to stay open 24 hours",
     "Workers may be pushed into long night shifts without proper safeguards.",
     "It names a real harm to workers' welfare and safety.",
     [("Most people in the city sleep at night and would not shop then anyway.", "TRIV"), ("Shops have bright lights.", "IRR"),
      ("Some shops are quite small.", "IRR")]),
    ("banning all private tuition",
     "Pupils who struggle in large classes rely on help that schools do not give.",
     "It shows that a ban would hurt pupils who need extra support.",
     [("Tutors enjoy teaching.", "TRIV"), ("Tuition centres are found in most towns.", "IRR"),
      ("Some tuition centres in the city have air-conditioned classrooms and smart boards.", "TRIV")]),
    ("building a dam in an earthquake-prone valley",
     "A quake could damage the dam and flood the villages downstream.",
     "It names a serious danger to life.",
     [("Dams are costly to paint.", "TRIV"), ("The valley has a fine view.", "TRIV"),
      ("Some dams in the country are named after the rivers on which they stand.", "IRR")]),
    ("using a single language for all official communication in a multilingual country",
     "Citizens who do not know that language would be shut out of public services.",
     "It names a real exclusion of citizens from services meant for them.",
     [("Every language has its own alphabet or script, and some share one with others.", "IRR"), ("One language may have more words than another.", "IRR"),
      ("Dictionaries are costly to buy.", "TRIV")]),
    ("removing speed limits on expressways",
     "Higher speeds raise both the number and the severity of crashes.",
     "It names a serious consequence for road safety.",
     [("Speedometers in some cars can be slightly inaccurate at very high speeds.", "TRIV"), ("Some cars are faster than others.", "IRR"),
      ("Expressways have toll plazas.", "IRR")]),
    ("closing village schools with fewer than 20 pupils and merging them",
     "Young children may have to travel long distances, and some may drop out.",
     "It names a real risk to children's access to schooling.",
     [("School buildings in villages need repainting and repair from time to time.", "TRIV"), ("Some villages lie near rivers.", "IRR"),
      ("Merged schools will need new name boards.", "TRIV")]),
    ("allowing construction on a city's lake beds",
     "Built-over lake beds cannot absorb rain, which worsens flooding in the city.",
     "It names a serious and lasting harm to the city.",
     [("Lakes look pretty at sunset.", "TRIV"), ("Construction on the lake beds would be noisy for nearby residents for a few months.", "TRIV"),
      ("Some of the buildings would be tall.", "IRR")]),
]


def arg_items():
    for k, (q, items) in enumerate(ARG_TWO):
        stem = f"Question: {q}\n\nArguments:\n{listed(items)}\n\nWhich of the arguments hold up?"
        two(ARG, 1, "L1" if k < 8 else "L2", stem, [(v, r) for _, v, r in items], "arg-two" if k < 8 else "arg-two-b")
    for p, key, why, wr in ARG_FOR:
        single(ARG, 2, "L2", f"Proposal: {p}.\n\nWhich of these is the most forceful point in favour of the proposal?", key, why, wr, "arg-for")
    for q, items in ARG_THREE:
        stem = f"Question: {q}\n\nArguments:\n{listed(items)}\n\nWhich of the arguments hold up?"
        three(ARG, 2, "L3", stem, [(v, r) for _, v, r in items], "arg-three")
    for p, key, why, wr in ARG_AGAINST:
        single(ARG, 3, "L3", f"Proposal: {p}.\n\nWhich of these is the most forceful point against the proposal?", key, why, wr, "arg-against")


# ═══════════════════════ assumptions ═══════════════════════
ASM_TWO = [
    ("“Book your train tickets early to avoid the festival rush.” — a railway notice",
     [("Many people travel during the festival season.", 1, "the notice speaks of a festival rush, which presumes heavy travel"),
      ("Tickets will be free during the festival.", 0, "nothing in the notice concerns fares")]),
    ("The principal told the class, “Revise the first three chapters; the test will be based on them.”",
     [("Pupils are likely to act on the principal's advice.", 1, "advice is given on the belief that it will be followed"),
      ("Revising those chapters will help pupils do better in the test.", 1, "that is the point of the advice")]),
    ("The municipality has decided to plant 10,000 saplings along the city's roads this monsoon.",
     [("The monsoon is a suitable time for saplings to take root.", 1, "the timing chosen presumes it"),
      ("The city has no trees at present.", 0, "planting more trees does not imply there are none")]),
    ("“Use our toothpaste for stronger teeth.” — an advertisement",
     [("People want stronger teeth.", 1, "the appeal presumes that buyers value it"),
      ("People will believe the advertisement to some extent.", 1, "an advertisement is run on the belief that it influences people")]),
    ("The company has announced a bonus for employees who meet their targets.",
     [("A bonus may encourage employees to meet their targets.", 1, "that is the purpose of tying the bonus to targets"),
      ("Every employee has already met the target.", 0, "the announcement would then be pointless")]),
    ("A notice at a bank reads: “Please count your cash before leaving the counter.”",
     [("Mistakes can occur when cash is counted out.", 1, "the request presumes that errors are possible"),
      ("Claims made after leaving the counter may be hard to settle.", 1, "that is why counting at the counter is urged")]),
    ("“Carry an umbrella; it may rain this afternoon,” Ravi told his sister.",
     [("It will certainly rain this afternoon.", 0, "Ravi says only that it may rain"),
      ("An umbrella would be useful if it rains.", 1, "the advice presumes it")]),
    ("The state will offer free coaching for competitive examinations to students from low-income families.",
     [("Coaching can improve students' chances in such examinations.", 1, "the scheme presumes coaching helps"),
      ("Students from low-income families cannot pass without coaching.", 0, "the scheme needs only that coaching helps, not that it is essential")]),
    ("The hospital has started an online appointment system to cut waiting time.",
     [("Many patients will be able to use the online system.", 1, "the system can cut waiting only if it is used"),
      ("The hospital will stop seeing patients who walk in.", 0, "nothing says walk-in patients will be refused")]),
    ("“Do not lean out of the window.” — a sign in a train coach",
     [("Passengers in this coach never travel by bus.", 0, "how passengers travel otherwise is irrelevant"),
      ("All windows in the coach are kept shut.", 0, "the sign presumes the windows can be opened, which contradicts this")]),
    ("The city will add 200 buses to its fleet next year.",
     [("The city's population will fall next year.", 0, "adding buses suggests the opposite"),
      ("There will be enough demand for bus travel to use the new buses.", 1, "a city adds buses only if they will be used")]),
    ("A shopkeeper put up a sign: “Prices cut by 20% — this week only.”",
     [("The shopkeeper will lose money on every sale this week.", 0, "a price cut need not mean selling at a loss"),
      ("Customers are drawn by price cuts.", 1, "the sign is meant to attract buyers through lower prices")]),
    ("The college has extended its library hours to 10 p.m. during the examination weeks.",
     [("Every student will study in the library until 10 p.m.", 0, "the extension needs only that some students use it"),
      ("The library is never used during the rest of the year.", 0, "nothing suggests that")]),
    ("“Switch off the lights when you leave the room.” — a poster in an office",
     [("Saving electricity matters to the organisation.", 1, "the poster exists because it does"),
      ("People sometimes forget to switch off the lights.", 1, "a reminder presumes that people forget")]),
    ("The government has launched a mobile app for reporting potholes on city roads.",
     [("Many citizens have smartphones and can use the app.", 1, "an app works only if people can use it"),
      ("Reported potholes will be acted on.", 1, "reporting is pointless unless it leads to repairs")]),
    ("Ravi decided to take the metro rather than a taxi to reach the airport on time.",
     [("The metro will be quicker than a taxi at that hour.", 1, "his choice presumes it"),
      ("Taxis are never available in the city.", 0, "he chose the metro for time, not because taxis are unavailable")]),
]
ASM_WHICH = [
    ("To reduce dropouts, the state will give free bicycles to girls who enter Class 9.",
     "Distance to school is one reason some girls stop studying.",
     "A bicycle helps only if travel to school is part of the problem.",
     [("Every girl who gets a bicycle will go on to finish college.", "OVR"), ("All girls in the state already own bicycles.", "CON"),
      ("Boys in the state do not need to attend school.", "UNS")]),
    ("The airline will add a second daily flight between the two cities from next month.",
     "There is enough demand on the route for an extra flight.",
     "An airline adds a flight only if it expects passengers for it.",
     [("Every seat on both flights will be sold every day.", "OVR"), ("Trains between the two cities will be stopped.", "UNS"),
      ("The existing flight always takes off late.", "UNS")]),
    ("“Learn a new language in 30 days with our app.” — an advertisement",
     "Some people want to learn a new language quickly.",
     "The advertisement appeals to people who want quick results.",
     [("Everyone in the country already speaks several languages.", "CON"), ("Only apps can teach languages well.", "OVR"),
      ("Language teachers will lose their jobs.", "UNS")]),
    ("The doctor advised the patient to walk for 30 minutes every day.",
     "Regular walking will help the patient's health.",
     "Advice is given because the doctor expects it to help.",
     [("The patient will stop taking all medicines from today.", "UNS"), ("Walking cures every illness.", "OVR"),
      ("The patient lives next to a park.", "UNS")]),
    ("The library will fine readers who return books after the due date.",
     "A fine may encourage readers to return books on time.",
     "A fine is imposed to change behaviour.",
     [("Every reader returns books late.", "OVR"), ("The library wants to stop lending books.", "CON"),
      ("Fines are the library's main and most reliable source of income.", "UNS")]),
    ("The city will close a busy shopping street to cars on Sundays.",
     "Shoppers can reach the street by other means on Sundays.",
     "Closing it to cars makes sense only if people can still get there.",
     [("Nobody uses the street on weekdays.", "UNS"), ("Shops on the street will close on Sundays.", "CON"),
      ("Cars will be banned from every street in the city permanently.", "OVR")]),
    ("The factory has fitted a filter to its chimney to meet the new emission norms.",
     "The filter will help reduce the factory's emissions.",
     "Fitting it to meet the norms presumes that it cuts emissions.",
     [("The factory had no chimney before.", "CON"), ("All the other factories in the area already meet the norms.", "UNS"),
      ("The norms will be withdrawn next year.", "UNS")]),
    ("A teacher divided her class into small groups for a science project.",
     "Pupils can learn from working together on a project.",
     "Group work is chosen because it is expected to help learning.",
     [("Pupils cannot learn anything on their own.", "OVR"), ("The class has only one pupil.", "CON"),
      ("The law requires science projects to be done in groups.", "UNS")]),
]
ASM_THREE = [
    ("The state will hold its board examinations online from next year so that results come out faster.",
     [("Online answers can be evaluated faster.", 1, "faster results depend on it"),
      ("Students will have access to computers at examination centres.", 1, "an online examination needs it"),
      ("Paper will be unavailable next year.", 0, "the stated reason is speed, not a paper shortage")]),
    ("“Our new phone's battery lasts two days — buy it today.” — an advertisement",
     [("Battery life matters to buyers.", 1, "the advertisement leads with it"),
      ("Every rival phone's battery lasts less than a day.", 0, "no comparison with rivals is made"),
      ("Some buyers may act on the advertisement soon.", 1, "“buy it today” presumes a prompt response")]),
    ("The municipality will charge households for garbage collection by the weight of their unsorted waste.",
     [("A charge may encourage households to sort their waste.", 1, "that is the purpose of charging for unsorted waste"),
      ("Waste can be weighed at the time of collection.", 1, "the scheme cannot work otherwise"),
      ("Households produce no waste at present.", 0, "the scheme presumes the opposite")]),
    ("To cut accidents, the highway police will install speed cameras on accident-prone stretches.",
     [("Speeding contributes to accidents on those stretches.", 1, "the cameras target speeding"),
      ("Drivers will slow down where they know cameras are present.", 1, "that is how cameras would reduce accidents"),
      ("The cameras can record vehicle speeds accurately.", 1, "cameras that cannot measure speed would be useless")]),
    ("Rina chose to study medicine because she wants to work in rural health care.",
     [("A medical degree will help her work in rural health care.", 1, "her choice presumes it"),
      ("Rina's parents are doctors.", 0, "nothing in the statement concerns her parents"),
      ("Rina dislikes living in cities.", 0, "she chose for the work, not out of dislike for cities")]),
    ("The bank has asked customers to update their mobile numbers so that they receive transaction alerts.",
     [("Customers want to know about transactions in their accounts.", 1, "alerts serve that need"),
      ("Some customers' registered numbers may be out of date.", 1, "otherwise there is nothing to update"),
      ("Alerts can be sent to mobile numbers.", 1, "the request depends on it")]),
    ("The zoo has banned visitors from feeding the animals.",
     [("Food from visitors may harm the animals.", 1, "that is the reason for the ban"),
      ("Visitors may try to feed the animals unless told not to.", 1, "a ban is needed only if they might"),
      ("The zoo has no food for its animals.", 0, "the zoo is presumed to feed them itself")]),
    ("A company has moved its customer service to a 24-hour helpline.",
     [("Customers may need help at any hour.", 1, "a round-the-clock line presumes it"),
      ("The company can staff the helpline round the clock.", 1, "the plan depends on it"),
      ("Customers dislike talking on the phone.", 0, "the company would hardly choose a phone line if so")]),
]
ASM_NOT = [
    ("The city has made solar water heaters compulsory in all new buildings.",
     "Solar heaters will meet all of the city's energy needs.",
     "The rule needs only that solar heaters save some energy, not that they meet every need.",
     [("Solar water heaters can work in the city's climate.", "ASSUMED"), ("Builders can obtain and fit the heaters.", "ASSUMED"),
      ("Using solar heat saves some conventional energy.", "ASSUMED")]),
    ("The railway will run special trains during the festival week.",
     "Regular trains will be cancelled during the festival week.",
     "Special trains are added to regular ones; nothing suggests cancellations.",
     [("More people travel during the festival week.", "ASSUMED"), ("The railway has coaches and crews for the extra trains.", "ASSUMED"),
      ("Passengers will use the special trains.", "ASSUMED")]),
    ("The school has started yoga classes before the first period.",
     "Pupils who do yoga will top every examination.",
     "The school needs only to expect some benefit, not top marks for all.",
     [("Yoga may benefit pupils' health or focus.", "ASSUMED"), ("Pupils can reach school early enough for the class.", "ASSUMED"),
      ("There is space in the school for the class.", "ASSUMED")]),
    ("A publisher is releasing its new novel in both print and e-book form.",
     "Printed books will disappear within a year.",
     "Releasing a print edition presumes that printed books still sell.",
     [("Some readers prefer e-books.", "ASSUMED"), ("Some readers still buy printed books.", "ASSUMED"),
      ("The novel can be formatted as an e-book.", "ASSUMED")]),
    ("The government will pay farmers in a dry district to switch from paddy to crops that need less water.",
     "Paddy cannot be grown anywhere in the country.",
     "The scheme concerns one dry district; nothing is presumed about the whole country.",
     [("Paddy uses more water than the alternative crops.", "ASSUMED"), ("Payment can influence which crop a farmer grows.", "ASSUMED"),
      ("Water is scarce in the district.", "ASSUMED")]),
    ("The museum will stay open until 9 p.m. on Fridays.",
     "The museum gets no visitors on other days.",
     "Late opening on Fridays says nothing about visitors on other days.",
     [("Some people can visit only in the evening.", "ASSUMED"), ("Staff can be arranged for the extra hours.", "ASSUMED"),
      ("Longer hours may bring in more visitors.", "ASSUMED")]),
    ("“Install our water purifier for safe drinking water.” — an advertisement",
     "All tap water in the country is poisonous.",
     "The advertisement needs only that some water may be unsafe, not all of it.",
     [("People want safe drinking water.", "ASSUMED"), ("Some drinking water may be unsafe untreated.", "ASSUMED"),
      ("The purifier can remove harmful impurities.", "ASSUMED")]),
    ("To shorten queues, the hospital has added two registration counters.",
     "Patients prefer to wait in long queues.",
     "The step presumes the opposite: that shorter queues are wanted.",
     [("Queues are partly caused by too few counters.", "ASSUMED"), ("Staff are available for the new counters.", "ASSUMED"),
      ("More counters can serve patients faster.", "ASSUMED")]),
]


def asm_items():
    for k, (s, items) in enumerate(ASM_TWO):
        stem = f"Statement: {s}\n\nPossible assumptions:\n{listed(items)}\n\nWhich of these does the statement take for granted?"
        two(ASM, 1, "L1" if k < 8 else "L2", stem, [(v, r) for _, v, r in items], "asm-two" if k < 8 else "asm-two-b")
    for s, key, why, wr in ASM_WHICH:
        single(ASM, 2, "L2", f"Statement: {s}\n\nWhich of these does the statement take for granted?", key, why, wr, "asm-which")
    for s, items in ASM_THREE:
        stem = f"Statement: {s}\n\nPossible assumptions:\n{listed(items)}\n\nWhich of these does the statement take for granted?"
        three(ASM, 2, "L3", stem, [(v, r) for _, v, r in items], "asm-three")
    for s, key, why, wr in ASM_NOT:
        single(ASM, 3, "L3", f"Statement: {s}\n\nThe statement relies on each of these EXCEPT:", key, why, wr, "asm-not")


# ═══════════════════════ inferences ═══════════════════════
GRADE = ["Must be true, given the passage", "Probably true, given the passage", "The passage gives no basis to judge",
         "Probably false, given the passage", "Must be false, given the passage"]


def grade_err(g, k):
    if g == 0:
        return "the passage does not guarantee it"
    if g == 4:
        return "nothing in the passage rules it out"
    if g == 2:
        return "the passage does bear on it"
    if g == 1:
        return "it follows outright, so it is more than probable" if k == 0 else "the passage gives no reason to expect it"
    return "it is contradicted outright, not merely unlikely" if k == 4 else "the passage gives no reason to doubt it"


INF_GRADED = [
    ("The district received 40% less rain than normal this monsoon. The level in its main reservoir is the lowest in a decade, and the administration is sending drinking water by tanker to 60 villages.",
     ("Farmers in the district are likely to face crop losses this year.", 1, "a large rain shortfall usually hurts crops, though the passage does not say so outright"),
     ("Crop yields in the district this year will be higher than last year's.", 3, "with far less rain, higher yields are unlikely, though not ruled out")),
    ("A survey of 2,000 commuters in the city found that 70% use public transport every day. More than half of these said they would switch to their own vehicles if bus fares rose again.",
     ("Most of the commuters surveyed use public transport daily.", 0, "70% is stated directly"),
     ("The city plans to raise bus fares next month.", 2, "the passage speaks of a possible rise, not of any plan")),
    ("The museum had 1.2 lakh visitors last year, its highest ever. In January it opened a new gallery of tribal art and extended its weekend opening hours.",
     ("The museum had fewer than 1.2 lakh visitors in every earlier year.", 0, "last year's figure is described as its highest ever"),
     ("The new gallery contributed to the rise in visitors.", 1, "a new attraction in the same year makes this likely, but it is not stated")),
    ("All trains on the hill section have been cancelled for a week because a landslide damaged the track. The highway, which is open, has extra buses.",
     ("The hill section can be reached by road this week.", 0, "the highway is stated to be open, with buses running"),
     ("Trains on the hill section will run again tomorrow.", 4, "the trains are stated to be cancelled for a week")),
    ("The company's sales revenue rose 15% this year, but its profit fell because raw-material prices rose sharply.",
     ("The company's costs rose this year.", 0, "the profit fell because raw-material prices rose, so costs went up"),
     ("The company sold fewer units this year than last year.", 3, "revenue rose, which makes lower volume unlikely, though higher prices could explain it")),
    ("In the village, every household with a daughter attending school receives a monthly grant. Meena's household receives the grant.",
     ("Meena's household has a daughter attending school.", 1, "the rule runs one way: such households get the grant, but others might get it too"),
     ("The grant is paid once a year.", 4, "the grant is stated to be monthly")),
    ("In a class of 50 students, 30 play cricket and 25 play football. Every student plays at least one of the two games.",
     ("At least five students play both games.", 0, "30 + 25 − 50 = 5 students must play both"),
     ("More students play football than cricket.", 4, "30 play cricket and only 25 play football")),
    ("The city's air quality index stayed in the 'severe' range for most of November. Schools were closed for five days, and construction was halted.",
     ("The city's air was badly polluted for much of November.", 0, "a 'severe' index for most of the month says so"),
     ("The city's air was clean throughout December.", 2, "the passage says nothing about December")),
]
INF_CAN = [
    ("Only students who passed the entrance test were admitted to the course. Arjun was admitted to the course.",
     "Arjun passed the entrance test.", "Admission was open only to those who passed, so Arjun must have passed.",
     [("Arjun came first in the entrance test.", "OVR"), ("Everyone who passed the test was admitted.", "OVR"),
      ("Arjun did not take the entrance test.", "CON")]),
    ("The bakery bakes 500 loaves a day and sells out by 9 a.m. every morning.",
     "At least 500 loaves are bought from the bakery each day.", "Selling out means all 500 loaves are bought.",
     [("The bakery bakes 1,000 loaves a day.", "CON"), ("The bakery's bread is the cheapest and freshest in town.", "UNS"),
      ("No one in town buys bread after 9 a.m.", "OVR")]),
    ("No member of the chess club is under 12. Some members of the chess club play in state tournaments.",
     "Some players in state tournaments are 12 or older.", "The club members who play in state tournaments are all at least 12.",
     [("Every state-tournament player is a club member.", "OVR"), ("Every club member plays in state tournaments.", "OVR"),
      ("Some club members are under 12.", "CON")]),
    ("Since the toll road opened, the journey between the two towns has fallen from three hours to ninety minutes.",
     "The journey between the towns is quicker now than before the toll road.", "The time fell from three hours to ninety minutes.",
     [("The toll is too high for most travellers.", "UNS"), ("Every traveller between the two towns now uses the new toll road.", "OVR"),
      ("The journey took ninety minutes before the toll road.", "CON")]),
    ("The store gives a free bag with every purchase above ₹500. Sunita did not get a free bag.",
     "If the rule was followed, Sunita spent no more than ₹500.", "Any purchase above ₹500 earns a bag, so hers was not above ₹500 unless the rule was broken.",
     [("Sunita spent more than ₹500 at the store on that visit.", "CON"), ("The store has run out of bags for good.", "UNS"),
      ("Sunita bought only one item.", "UNS")]),
    ("In the factory, every machine is serviced once a month. Machine M was serviced on 3 June.",
     "Machine M is due for its next service in July.", "Monthly servicing after 3 June puts the next one in July.",
     [("Machine M broke down in May.", "UNS"), ("Every machine was serviced on 3 June.", "OVR"),
      ("Machine M is the newest machine in the factory.", "UNS")]),
    ("All of the hotel's sea-facing rooms are booked for December. Room 204 faces the sea.",
     "Room 204 is booked for December.", "Room 204 is one of the sea-facing rooms, all of which are booked.",
     [("Room 204 is the hotel's largest room.", "UNS"), ("Every room in the hotel is booked for December.", "OVR"),
      ("Rooms that do not face the sea are empty in December.", "UNS")]),
    ("The metro carried more passengers in March than in any earlier month. In March it opened two new stations.",
     "The metro carried more passengers in March than in February.", "March beat every earlier month, February included.",
     [("The two new stations caused the whole rise in passengers.", "OVR"), ("The metro will carry even more passengers in April.", "UNS"),
      ("The metro opens two new stations every month.", "UNS")]),
]
INF_TWO = [
    ("The country's tea exports fell by 10% this year, while tea drunk at home rose by 8%.",
     [("Less tea was sent abroad this year than last year.", 1, "exports are stated to have fallen"),
      ("Tea production in the country fell this year.", 0, "falling exports and rising home use say nothing certain about production")]),
    ("Every bus on route 12 stops at the railway station. Bus 47 does not stop at the railway station.",
     [("Bus 47 is not on route 12.", 1, "a route-12 bus would stop at the station"),
      ("Bus 47 runs only at night.", 0, "nothing is said about when bus 47 runs")]),
    ("All 300 seats in the auditorium were taken, and 40 people stood at the back during the lecture.",
     [("More than 300 people attended the lecture.", 1, "300 seated plus 40 standing makes 340"),
      ("Some people at the lecture did not get a seat.", 1, "40 people stood")]),
    ("The library has only two books on astronomy, and both were borrowed on Monday morning.",
     [("No astronomy book was left on the library's shelves on Monday afternoon.", 1, "both of its only two astronomy books were out"),
      ("Astronomy is the least popular subject in the library.", 0, "two borrowings say nothing about relative popularity")]),
    ("The price of a kilogram of rice rose from ₹40 to ₹50 over the year.",
     [("Rice became 25% dearer over the year.", 1, "a rise of ₹10 on ₹40 is 25%"),
      ("A kilogram of rice costs ₹10 more than it did a year ago.", 1, "₹50 − ₹40 = ₹10")]),
    ("Some of the town's doctors teach at the medical college. Every teacher at the medical college has at least ten years' experience.",
     [("Some of the town's doctors have at least ten years' experience.", 1, "the doctors who teach there have that experience"),
      ("Some teachers at the medical college are doctors from the town.", 1, "'some doctors are teachers' turns round to 'some teachers are doctors'")]),
    ("Rahul is taller than Sohan but shorter than Ajay. Mohit is shorter than Sohan.",
     [("Ajay is shorter than Mohit.", 0, "the order is Ajay, Rahul, Sohan, Mohit from tallest, so Ajay is taller"),
      ("Rahul is taller than Mohit.", 1, "Rahul is taller than Sohan, who is taller than Mohit")]),
    ("The shop sold 200 umbrellas in June, more than in any other month of the year.",
     [("It rained every day in June.", 0, "high sales do not show daily rain"),
      ("The shop sold no umbrellas in December.", 0, "the passage gives no figure for December")]),
]
INF_EXCEPT = [
    ("In a class of 40, every pupil studies Hindi, Sanskrit or both. 32 study Hindi and 20 study Sanskrit.",
     "More pupils study only Sanskrit than only Hindi.", "Both = 32 + 20 − 40 = 12; only Sanskrit = 8 and only Hindi = 20, so this is false.",
     [("12 pupils study both languages.", "INFER"), ("8 pupils in the class study Sanskrit but not Hindi.", "INFER"), ("20 pupils study only Hindi.", "INFER")]),
    ("A train leaves Station A at 6:00 a.m. and reaches Station B at 9:30 a.m., stopping on the way only at Station C, for 10 minutes.",
     "Station C lies exactly halfway between A and B.", "Nothing is said about where C lies on the route.",
     [("The train is moving for 3 hours 20 minutes in all.", "INFER"), ("The train halts at only one station between A and B.", "INFER"),
      ("The train reaches Station B after 9 a.m.", "INFER")]),
    ("A company's revenue doubled over two years, while its number of customers stayed the same.",
     "The company raised its prices in both years.", "Revenue per customer doubled, but that could come from buying more, not from higher prices.",
     [("Average revenue per customer doubled.", "INFER"), ("The company's revenue rose over the two years.", "INFER"),
      ("The company gained no customers on balance.", "INFER")]),
    ("All members of the hiking club can swim. Some members of the hiking club are teachers. No teacher in the town owns a car.",
     "No member of the hiking club owns a car.", "Only the members who are teachers are known to own no car; the others may own cars.",
     [("Some teachers in the town can swim.", "INFER"), ("Some members of the hiking club own no car.", "INFER"),
      ("Some people who can swim are teachers.", "INFER")]),
    ("Over ten years, the district's literacy rate rose from 60% to 72%, while its population grew by 20%.",
     "The number of people who cannot read doubled.", "Non-literate people went from 40% of the population to 28% of 1.2 times it, or 33.6% of the old figure — a fall.",
     [("The share of literate people in the district rose.", "INFER"), ("The district had more people at the end of the decade.", "INFER"),
      ("The number of literate people rose over the decade.", "INFER")]),
    ("Five runners finished a race. P finished before Q but after R. S finished last, and T finished just after Q.",
     "Q finished just ahead of P.", "The order is R, P, Q, T, S, so P finished just ahead of Q, not behind.",
     [("R won the race.", "INFER"), ("P finished second in the race.", "INFER"), ("T finished fourth.", "INFER")]),
    ("The shop's offer on shirts priced at ₹600 each is “buy two, get one free”.",
     "A single shirt costs ₹400 on its own.", "The offer applies to sets of three; one shirt alone still costs ₹600.",
     [("Three shirts can be had for ₹1,200.", "INFER"), ("Under the offer, each shirt works out to ₹400.", "INFER"),
      ("A buyer pays for two shirts out of every three.", "INFER")]),
    ("Every employee who completed the safety course received a certificate. Ravi did not receive a certificate.",
     "Everyone with a certificate completed the safety course.", "The rule runs one way; others may have got certificates for other reasons.",
     [("Ravi did not complete the safety course.", "INFER"), ("If Anita completed the course, she received a certificate.", "INFER"),
      ("Completing the course is enough to earn a certificate.", "INFER")]),
]


def inf_items():
    for i in (0, 1):
        for p, *pair in INF_GRADED:
            text, g, why = pair[i]
            near = sorted((x for x in range(5) if x != g), key=lambda x: (abs(x - g), x))[:3]
            stem = f"Passage: {p}\n\nProposed inference: {text}\n\nJudge the inference on the basis of the passage alone."
            X.mcq(INF, 1, "L1" if i == 0 else "L2", stem, GRADE[g], [(GRADE[x], grade_err(x, g)) for x in near],
                  [f"{why[0].upper()}{why[1:]}.", f"Answer: {GRADE[g]}."], FORMULA[INF], TRAP[INF],
                  rule="inf-graded" if i == 0 else "inf-graded-b")
    for p, key, why, wr in INF_CAN:
        single(INF, 2, "L2", f"Passage: {p}\n\nWhich of these follows from the passage?", key, why, wr, "inf-follows")
    for p, items in INF_TWO:
        stem = f"Passage: {p}\n\nProposed inferences:\n{listed(items)}\n\nWhich of these can be drawn from the passage alone?"
        two(INF, 2, "L3", stem, [(v, r) for _, v, r in items], "inf-two")
    for p, key, why, wr in INF_EXCEPT:
        single(INF, 3, "L3", f"Passage: {p}\n\nEach of these follows from the passage EXCEPT:", key, why, wr, "inf-except")


# ═══════════════════════ strengthening and weakening ═══════════════════════
STR_1 = [
    ("The town's new evening bus service is a success: since it began, fewer people drive to the market after dark.",
     "A count of evening shoppers shows that many now arrive by bus.", "It links the drop in driving to people actually using the buses.",
     [("Petrol prices rose sharply in the town just as the service began.", "WK"), ("The bus company has bought three new buses.", "NEU"),
      ("Most shops in the market close by 6 p.m.", "WK")]),
    ("Reading to children at bedtime improves their vocabulary: children read to at bedtime know more words at age six than those who are not.",
     "The two groups of children had parents with similar education and income.", "It rules out home background as the real reason for the gap.",
     [("Many parents read to their children at bedtime.", "NEU"), ("Some bedtime stories have pictures in them.", "NEU"),
      ("Parents who read at bedtime also talk with their children far more.", "WK")]),
    ("The new fertiliser raised yields: farms that used it this year grew 20% more wheat than last year.",
     "Rainfall and other growing conditions were much the same in both years.", "It rules out better weather as the cause of the rise.",
     [("Farms that did not use the fertiliser also grew 20% more wheat.", "WK"), ("The fertiliser is made in a large factory.", "NEU"),
      ("Wheat prices fell this year.", "NEU")]),
    ("Fitting CCTV cameras in the market has cut theft: reported thefts halved in the six months after they were installed.",
     "Police patrols and lighting in the market did not change in that period.", "It rules out other changes as the cause of the fall.",
     [("Many victims stopped reporting thefts, feeling it was pointless.", "WK"), ("The cameras were bought from an overseas supplier.", "NEU"),
      ("Thefts also halved in markets without cameras.", "WK")]),
    ("The school's switch to shorter lessons has improved pupils' attention, since teachers report fewer pupils losing focus.",
     "Outside observers sitting in on lessons also recorded fewer lapses.", "Independent observation confirms what the teachers report.",
     [("Teachers prefer shorter lessons because they finish earlier.", "WK"), ("The school painted its classrooms last term.", "NEU"),
      ("Attention spans vary from child to child.", "NEU")]),
    ("Cycling to work improves health: employees who cycle to work take fewer sick days than those who drive.",
     "Before they took up cycling, the cyclists took as many sick days as the drivers.", "It shows the gap opened after the cycling began.",
     [("The employees who cycle are younger, on average, than those who drive.", "WK"), ("Cycles cost less to maintain than cars.", "NEU"),
      ("Some drivers live far from the office.", "NEU")]),
    ("The city's ban on firecrackers improved air quality during the festival, since this year's festival pollution readings were much lower than last year's.",
     "Wind and temperature during the two festivals were much the same.", "It rules out weather as the reason for the lower readings.",
     [("Heavy rain fell over the city on the festival night this year.", "WK"), ("Firecracker sellers opposed the ban.", "NEU"),
      ("Air pollution is harmful to health.", "NEU")]),
    ("The online application system has cut the time taken to issue licences: the average wait fell from 30 days to 12 after it began.",
     "The number of applications did not fall after the system began.", "It rules out a lighter workload as the cause of the shorter wait.",
     [("Extra staff were hired at the licence office when the system was introduced.", "WK"), ("Many applicants own computers.", "NEU"),
      ("Licences are printed on special paper.", "NEU")]),
]
WK_1 = [
    ("The new highway has made the district's roads safer: accidents fell by 30% in the year after it opened.",
     "A strict drink-driving drive ran across the district in the same year.", "Another change in that year could explain the fall.",
     [("Accidents on the old road fell after traffic moved to the highway.", "STR"), ("The highway has four lanes in each direction.", "NEU"),
      ("The highway was built ahead of schedule.", "NEU")]),
    ("Students who attend the coaching centre score higher in the entrance test, so the centre improves scores.",
     "The centre admits only students who already did well in a screening test.", "Its students were strong to begin with, so the centre may add little.",
     [("Students scored higher in the test after joining than they had before joining.", "STR"), ("The centre has air-conditioned classrooms.", "NEU"),
      ("The centre charges a high fee.", "NEU")]),
    ("Since the café began playing slow music, customers have stayed longer, so slow music keeps customers longer.",
     "At the same time, the café added free Wi-Fi and comfortable sofas.", "Other changes at the same time could explain the longer stays.",
     [("Customers stay longer on slow-music days than on fast-music days.", "STR"), ("Slow music is popular among young people.", "NEU"),
      ("The café is near a college.", "NEU")]),
    ("The town should build more parking, because jams in the market are caused by cars circling to find a space.",
     "Studies show most market jams occur at a narrow bridge, not near parking.", "It points to a different cause of the jams.",
     [("Drivers in the market report spending a long time looking for parking.", "STR"), ("Building a parking lot takes about a year.", "NEU"),
      ("Cars have become more fuel-efficient.", "NEU")]),
    ("The village's new water filters have cut diarrhoea, since cases fell after the filters were installed.",
     "Cases fell just as much in nearby villages without filters.", "If villages without filters saw the same fall, the filters may not be the cause.",
     [("The village doctor confirms that the number of cases has fallen.", "STR"), ("The filters remove germs from the water.", "STR"),
      ("The filters are cleaned once a week.", "NEU")]),
    ("Working from home has made the firm's staff more productive: output rose after they began working from home.",
     "That month the firm also bought faster machines and hired extra staff.", "Other changes could explain the higher output.",
     [("Most of the firm's employees have a quiet place to work at home.", "STR"), ("Working from home saves the firm office rent.", "NEU"),
      ("Employees enjoy not having to commute.", "NEU")]),
    ("The anti-litter poster campaign worked: litter on the beach fell after the posters went up.",
     "Visitor numbers at the beach halved over the same period.", "Fewer visitors would mean less litter, posters or not.",
     [("Litter did not fall on nearby beaches that had no posters.", "STR"), ("The posters were printed in three languages.", "NEU"),
      ("Litter harms marine life.", "NEU")]),
    ("The newspaper's new layout has won it readers, since its circulation rose after the redesign.",
     "A rival newspaper closed in the week the redesign was launched.", "The rival's readers could explain the rise.",
     [("Readers in a survey said they liked the new layout better than the old one.", "STR"), ("The new layout uses larger photographs.", "NEU"),
      ("The newspaper is printed every day.", "NEU")]),
]
STR_2 = [
    ("Planting trees along the city's main road will make it cooler in summer, since tree-lined roads in the old city are cooler than bare ones.",
     "The tree-lined and bare roads in the old city have similar traffic and buildings.", "It rules out traffic and buildings as the reason for the difference.",
     [("The main road carries far more traffic than any road in the old city does.", "WK"), ("Many residents like trees.", "NEU"),
      ("Trees take years to grow to full size.", "WK")]),
    ("Raising the fine for jumping red lights will cut violations, because drivers respond to the cost of breaking rules.",
     "When the parking fine was raised last year, illegal parking fell sharply.", "It shows drivers in the city responding to a higher fine.",
     [("Most violations happen late at night, when no police are present.", "WK"), ("Fines can be paid in cash or online.", "NEU"),
      ("Traffic signals were installed decades ago.", "NEU")]),
    ("The fall in sparrow numbers in the city is due to the loss of nesting space in modern buildings.",
     "Sparrows have held steady where old buildings with crevices remain.", "Where nesting spaces survive, the sparrows survive too.",
     [("Insects that sparrows eat have declined sharply because of pesticides.", "WK"), ("Sparrows eat grains and insects.", "NEU"),
      ("Sparrows are found in many countries.", "NEU")]),
    ("The district's mobile health vans have raised vaccination rates among children in remote villages.",
     "Rates rose most in villages the vans visited and stayed flat elsewhere.", "The rise follows the vans' route, which points to the vans.",
     [("A national radio campaign on vaccination ran during the same period.", "WK"), ("The vans are painted white with a red cross.", "NEU"),
      ("Some parents are afraid of injections.", "NEU")]),
    ("A four-day school week would improve results, since a pilot school that adopted it saw its results improve.",
     "Several pilot schools of different sizes and regions saw similar gains.", "It shows the gain was not peculiar to one school.",
     [("The pilot school also hired five new teachers in the same year.", "WK"), ("Pupils like having a longer weekend.", "NEU"),
      ("The pilot school is in a small town.", "NEU")]),
    ("The rise in the city's bird population is due to the lake restoration project.",
     "Most of the extra birds counted are water birds that feed and nest at the lake.", "It ties the extra birds to the restored lake.",
     [("Bird numbers rose across the whole region that year, even far from any lake.", "WK"), ("Volunteers did the bird counts.", "NEU"),
      ("The project cost several crore rupees.", "NEU")]),
    ("Free bus passes for students will cut the number who drop out of college.",
     "In a survey, many students who dropped out named travel costs as a main reason.", "It shows travel cost is a real cause of dropping out.",
     [("Most of the college's students live within walking distance of the college.", "WK"), ("Buses in the city run every ten minutes.", "NEU"),
      ("The passes are made of plastic.", "NEU")]),
    ("The factory's new shift schedule has cut injuries, since injuries fell after the change.",
     "The fall came mainly in the late-night hours the new schedule removed.", "It ties the fall to the very hours the schedule changed.",
     [("The factory also replaced its oldest machines in the same month.", "WK"), ("Workers were consulted before the change.", "NEU"),
      ("Injury report forms were simplified.", "NEU")]),
]
WK_2 = [
    ("The new metro line has cut traffic on the parallel highway, since fewer vehicles were counted on the highway after it opened.",
     "Half the highway was shut for repairs while the counts were taken.", "The repairs alone could explain the lower counts.",
     [("Ridership on the new metro line has grown in every month since it opened.", "STR"), ("The metro is faster than buses on the route.", "STR"),
      ("The line is elevated for most of its length.", "NEU")]),
    ("Pupils do better when school starts later: a school that moved its start from 7 to 9 a.m. saw grades rise.",
     "The school switched to a more lenient grading scheme that year.", "Easier grading could explain the higher grades.",
     [("Teenagers tend to fall asleep late at night and struggle to wake early.", "STR"), ("Attendance also rose after the change.", "STR"),
      ("The school has a large playground.", "NEU")]),
    ("The new tax on plastic bags has cut their use, since shops report selling far fewer bags.",
     "Street vendors now hand out plastic bags free to the same customers.", "Bags may simply come from elsewhere, so use need not have fallen.",
     [("Customers now bring cloth bags more often.", "STR"), ("The tax on each bag is collected at the shop's billing counter.", "NEU"),
      ("Plastic bags take centuries to break down.", "NEU")]),
    ("Since the bank launched its mobile app, complaints have fallen, so the app has made customers happier.",
     "The bank shut its complaints helpline when it launched the app.", "Complaints may have fallen because complaining became harder.",
     [("Surveys show that customers rate the bank's new app highly.", "STR"), ("The app is available in several languages.", "NEU"),
      ("Mobile phone use is growing.", "NEU")]),
    ("Eating breakfast improves concentration: pupils who eat breakfast do better in morning tests.",
     "Pupils who eat breakfast also sleep longer, on average, than those who skip it.", "Sleep, not breakfast, could explain the better scores.",
     [("Pupils who began eating breakfast saw their morning test scores rise.", "STR"), ("Breakfast is the first meal of the day.", "NEU"),
      ("Morning tests are held at 10 a.m.", "NEU")]),
    ("The new traffic signals have cut journey times on the main road, since average times fell after they were installed.",
     "Schools along the road were on vacation while the times were measured.", "Lighter holiday traffic could explain the faster journeys.",
     [("The new signals use sensors to detect traffic waiting at each junction.", "STR"), ("Drivers say the signals now change more smoothly.", "STR"),
      ("The road is ten kilometres long.", "NEU")]),
    ("The radio advertisements raised sales of the brand's soap, since sales rose in the month they ran.",
     "The brand cut its soap price by a third in the same month.", "The price cut could explain the higher sales.",
     [("Sales rose most in towns where the advertisements were aired.", "STR"), ("The advertisements ran in the morning.", "NEU"),
      ("Soap is used every day.", "NEU")]),
    ("The library's visitor numbers rose because of the new reading room it opened last year.",
     "Visits rose as much at the town's two other libraries, which added no rooms.", "The same rise without a new room points to another cause.",
     [("Most visitors now spend nearly all their time in the new reading room.", "STR"), ("The reading room has comfortable chairs.", "STR"),
      ("The library was built fifty years ago.", "NEU")]),
]
SWK_EXCEPT = [
    ("doubt", "The new irrigation canal has raised farm incomes in the district, since average farm income rose 25% after it opened.",
     "Incomes rose most on farms closest to the canal.", "This supports the argument, so it is the exception.",
     [("Crop prices rose sharply across the country that year.", "DOESWK"), ("Farms far from the canal saw the same rise.", "DOESWK"),
      ("A new subsidy was paid to every farmer that year.", "DOESWK")]),
    ("doubt", "The city's ban on old diesel vehicles improved its air quality.",
     "Pollution fell most along roads where old diesel vehicles were common.", "This supports the argument, so it is the exception.",
     [("Air quality also improved in nearby cities that had no such ban.", "DOESWK"), ("A large coal plant near the city shut down at the same time.", "DOESWK"),
      ("Heavy rain in that period washed pollutants out of the air.", "DOESWK")]),
    ("doubt", "The coaching programme raised the pass rate of the district's students.",
     "Students in the programme improved more than similar students outside it.", "This supports the argument, so it is the exception.",
     [("The examination was made easier this year.", "DOESWK"), ("Only the strongest students joined the programme.", "DOESWK"),
      ("The pass rate rose as much among students outside the programme.", "DOESWK")]),
    ("doubt", "Shorter working hours made the factory's staff more productive.",
     "Workers reported less fatigue and made fewer errors after the change.", "This supports the argument, so it is the exception.",
     [("The factory installed faster machines at the same time.", "DOESWK"), ("Output per worker rose equally at a sister plant with unchanged hours.", "DOESWK"),
      ("Many of the least productive workers left that year.", "DOESWK")]),
    ("support", "Free school meals have raised attendance in the district's schools.",
     "Many new schools opened in the district in the same year.", "This offers another cause for the rise, so it does not support the argument.",
     [("Attendance rose most in schools that began the meals first.", "DOESSTR"), ("Attendance did not rise in nearby districts without the scheme.", "DOESSTR"),
      ("Parents say the meals are a reason they send their children.", "DOESSTR")]),
    ("support", "The new helpline has helped the police solve more cases.",
     "The police also began using new forensic tools that year.", "This offers another cause for the rise, so it does not support the argument.",
     [("Many solved cases began with tips received on the helpline.", "DOESSTR"), ("The number of officers did not change after the helpline began.", "DOESSTR"),
      ("Solved cases rose only after the helpline was publicised.", "DOESSTR")]),
    ("support", "Planting mangroves along the coast has reduced storm damage in the villages.",
     "The villages also rebuilt many houses in concrete in that period.", "This offers another cause for the lower damage, so it does not support the argument.",
     [("Villages behind mangroves suffered less damage than others in the same storm.", "DOESSTR"),
      ("Storms before and after the planting were of similar strength.", "DOESSTR"), ("Mangroves are known to absorb wave energy.", "DOESSTR")]),
    ("support", "The reading programme improved pupils' reading skills.",
     "The reading test was replaced with an easier one that year.", "This offers another cause for the higher scores, so it does not support the argument.",
     [("Pupils in the programme improved more than similar pupils outside it.", "DOESSTR"),
      ("Gains were largest for pupils who attended the most sessions.", "DOESSTR"), ("Reading scores had been flat for years before the programme.", "DOESSTR")]),
]


def swk_items():
    for a, key, why, wr in STR_1:
        single(SWK, 1, "L1", f"Argument: {a}\n\nWhich of these, if true, gives the most support to the argument?", key, why, wr, "swk-support")
    for a, key, why, wr in WK_1:
        single(SWK, 1, "L2", f"Argument: {a}\n\nWhich of these, if true, casts the most doubt on the argument?", key, why, wr, "swk-doubt")
    for a, key, why, wr in STR_2:
        single(SWK, 2, "L2", f"Argument: {a}\n\nWhich of these, if true, gives the most support to the argument?", key, why, wr, "swk-support-b")
    for a, key, why, wr in WK_2:
        single(SWK, 2, "L3", f"Argument: {a}\n\nWhich of these, if true, casts the most doubt on the argument?", key, why, wr, "swk-doubt-b")
    for kind, a, key, why, wr in SWK_EXCEPT:
        q = "casts doubt on the argument" if kind == "doubt" else "supports the argument"
        single(SWK, 3, "L3", f"Argument: {a}\n\nEach of these, if true, {q} EXCEPT:", key, why, wr, "swk-except")


cae_items()
coa_items()
arg_items()
asm_items()
inf_items()
swk_items()
X.finish()
