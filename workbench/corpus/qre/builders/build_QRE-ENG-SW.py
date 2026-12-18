"""QRE-ENG-SW builder (EWP-SW-2, IPL-j): Sentence Workshop objective items.

Two exercise kinds, both authored as objective items in the practice runtime
with deterministic keys (no EWP gate, no LLM, no free-text grading):

* Precise word (SW2-a) — 120 four-option MCQs. A short exam-register sentence
  with one generic or imprecise word in bold; the options are context-fitting
  replacements and exactly one fits. Distractors fail on register, collocation
  or shade of meaning, never on spelling. ``formula_used`` carries the one-line
  register note. Precision over ornament: the key is the precise word, not the
  rarest. Microtopics "Single-word contextual fit" and "Formal and business
  register", 20 per band each.
* Combine (SW2-b) — 80 items. The learner reorders 3–5 chunks (simple-sentence
  clauses plus one connector chunk) into one correct complex sentence. Every
  item is also a valid 4-option MCQ whose options are candidate combined
  sentences; the MCQ key always wins. Each item carries a signed authored
  sequence record in ``metadata.correct_order`` (SW2-c), built by
  ``app/backend/app/study_os/sequence_order.py`` (loaded by path, as
  ``scripts/backfill_sequence_order.py`` does), so the digest has one
  implementation. Microtopics "Connector-based completion" and "Correlative
  conjunctions and parallelism", 16/16/8 per band each.

Bands follow QA-REF-1 QR-d: 1 = foundation L1–L2 · 2 = officer L2–L3 ·
3 = officer L3 + ``stretch``. Every item carries ``metadata.band`` and
``metadata.variant_family``: a Precise word item is its own family (its id);
a Combine family is its connector type.

All sentences are original; no reference books were read.

Gates: quota per microtopic and band, the BRIEF length-cue check (must be 0),
every Combine record re-validated through ``sequence_order``, and answer-key
positions (no position above 30 %).

Run: python3 builders/build_QRE-ENG-SW.py
"""
import importlib.util
import os as _os
import random
import sys
from collections import Counter

_HERE = _os.path.dirname(_os.path.abspath(__file__))
_REG = _os.path.dirname(_HERE)
sys.path.insert(0, _REG)
from reglib import Batch

_REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_REG)))
_SEQ_PATH = _os.path.join(_REPO, "app", "backend", "app", "study_os", "sequence_order.py")


def _load_sequence_order():
    spec = importlib.util.spec_from_file_location("sequence_order", _SEQ_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SEQ = _load_sequence_order()

SWF = "eng-single-word-contextual-fit-601cbc5c"
FBR = "eng-formal-and-business-register-f2975b74"
CBC = "eng-connector-based-completion-cbecd4db"
CCP = "eng-correlative-conjunctions-and-parallelism-ff6bd046"

BANDS = {1: ("foundation", ("L1", "L2")), 2: ("officer", ("L2", "L3")), 3: ("officer", ("L3",))}
PW_QUOTA = {1: 20, 2: 20, 3: 20}
CMB_QUOTA = {1: 16, 2: 16, 3: 8}
REF = ("EWP-SW-2 authored item: original sentence written for this corpus; "
       "no text reproduced from books, newspapers or exam papers.")
PW_STEM = "Choose the word that most precisely replaces the word in bold.\n\n"
CMB_LEAD = "Combine the parts into one correct sentence."
LABELS = "PQRST"

B = Batch("QRE-ENG-SW", "english-language", "SW", list_file=_os.path.join(_REG, "lists", "ENG-SW.tsv"))
SEQUENCE_PLAN: dict[str, dict] = {}


def _tag(band, family=None, stretch=None):
    q = B.Q[-1]
    q["metadata"] = {"band": band, "variant_family": family or q["id"],
                     **({"stretch": True} if band == 3 else {})}


def _tier(band, level):
    tier, levels = BANDS[band]
    assert level in levels, f"band {band} takes {levels}; got {level}"
    return tier


# ═══════════════════════════════ Precise word (SW2-a) ═══════════════════════════════

def pw(micro, band, level, sentence, key, wrongs, note, why, trap):
    """``sentence`` marks the generic word in **bold**; ``wrongs`` = [(word, reason)] x3."""
    assert sentence.count("**") == 2, sentence
    marked = sentence.split("**")[1]
    qid = B.add(micro=micro, level=level, stem=PW_STEM + sentence, correct=key, wrongs=wrongs,
                steps=[f"'{marked}' is too general here: {why}.",
                       f"'{key}' fits the sentence exactly; the other options fail on register, collocation or shade."],
                formula=note, trap=trap, kind="conceptual", ref=REF, tier=_tier(band, level))
    _tag(band)
    return qid


T_SHADE = "Picking a word that is close in meaning but carries the wrong shade for this context."
T_COLLOC = "Choosing a word that means the right thing but does not collocate with the noun in the sentence."
T_REG = "Choosing a word that is correct in conversation but too informal for an official or business text."
T_RARE = "Preferring the rarest or most impressive word over the one that fits precisely."
T_PATTERN = "Ignoring the grammar pattern the verb needs (its object, preposition or infinitive)."

PRECISE_WORD = [
    # ── Single-word contextual fit · band 1 (foundation) ──
    (SWF, 1, "L1", "The doctor **gave** a course of antibiotics for the chest infection.", "prescribed",
     [("donated", "shade: donate is to give freely to a cause, not to order treatment"),
      ("awarded", "collocation: one awards a prize or a contract, not medicine"),
      ("lent", "shade: lending expects the thing to be returned")],
     "neutral-formal; doctors prescribe medicine or treatment", "a doctor orders medicine by prescribing it", T_COLLOC),
    (SWF, 1, "L1", "Heavy rain **stopped** play for two hours, after which the match resumed.", "interrupted",
     [("cancelled", "shade: cancel calls the whole event off, but the match resumed"),
      ("ended", "shade: end is final, but the match resumed"),
      ("postponed", "shade: postpone moves an event before it starts; play had already begun")],
     "neutral; a break that ends — the match resumed", "play paused and then resumed, which is an interruption", T_SHADE),
    (SWF, 1, "L1", "The police **asked** the suspect for three hours before letting him go.", "questioned",
     [("requested", "shade: request means ask for something, not put questions to someone"),
      ("begged", "shade: beg means plead, not investigate"),
      ("demanded", "pattern: one demands something, not demands a person")],
     "neutral-formal; investigators question a person", "the sentence describes an interrogation, not a request", T_PATTERN),
    (SWF, 1, "L1", "The fire **damaged** the entire warehouse; not a single wall was left standing.", "destroyed",
     [("harmed", "collocation: harm is used of people, health or interests, not buildings"),
      ("injured", "collocation: injure is used of living beings"),
      ("spoiled", "shade: spoil means partly ruin food, plans or a mood")],
     "neutral; total loss — nothing was left standing", "'not a single wall was left standing' needs total ruin", T_SHADE),
    (SWF, 1, "L1", "The teacher **told** the class to hand in the essays by Friday.", "instructed",
     [("informed", "pattern: inform someone of or that, never inform someone to do"),
      ("narrated", "shade: narrate is to tell a story"),
      ("notified", "pattern: notify someone of something, not notify someone to do")],
     "neutral-formal; a direction to act (instruct + object + to-infinitive)", "the teacher gave a direction to act", T_PATTERN),
    (SWF, 1, "L2", "The ministry has **started** a scheme to train rural youth in repairing solar pumps.", "launched",
     [("founded", "shade: one founds an institution or a company, not a scheme"),
      ("invented", "shade: invent means create a new device or method"),
      ("opened", "collocation: one opens a shop, an account or an office, not a scheme")],
     "formal; collocates with a scheme, campaign or product", "a government scheme is launched", T_COLLOC),
    (SWF, 1, "L1", "After the floods, vegetable prices **changed** sharply, and many families cut back on greens.", "rose",
     [("raised", "usage: raise needs an object — sellers raise prices"),
      ("arose", "shade: arise means come into being, as a problem arises"),
      ("aroused", "shade: arouse is used of feelings and interest")],
     "intransitive; prices rise, sellers raise them", "'changed' gives no direction, and families cutting back shows a rise", T_PATTERN),
    (SWF, 1, "L1", "The judge **said** the accused not guilty and ordered his release.", "declared",
     [("told", "pattern: tell needs a listener as its object, not a verdict"),
      ("announced", "pattern: announce takes news or a statement, not 'someone + verdict'"),
      ("spoke", "pattern: speak does not take an object and a complement")],
     "formal; a court declares someone guilty or not guilty", "a verdict is declared (declare + person + complement)", T_PATTERN),
    (SWF, 1, "L1", "The minister **opened** the new district hospital on Monday by cutting a ribbon at the gate.", "inaugurated",
     [("launched", "collocation: one launches a scheme or a product, not a building"),
      ("established", "shade: establish means set up an institution over time, not hold a ceremony"),
      ("unlocked", "shade: unlock is literal — a key in a lock")],
     "formal; a ceremonial opening of a building or an event", "the ribbon-cutting makes this a ceremonial opening", T_COLLOC),
    (SWF, 1, "L1", "The flood **hurt** the crops in three villages, though some fields were saved.", "damaged",
     [("injured", "collocation: injure is used of living beings"),
      ("destroyed", "shade: destroy is total, but some fields were saved"),
      ("wounded", "collocation: wounds are to bodies")],
     "neutral; partial harm to things — some fields were saved", "crops are things, and the harm was partial", T_SHADE),
    (SWF, 1, "L1", "The guide **took** the tourists through the narrow lanes to the fort, walking ahead of them.", "led",
     [("carried", "shade: carry means bear the weight of someone"),
      ("sent", "shade: send means make someone go without going yourself, but he walked ahead"),
      ("drove", "shade: drive is in a vehicle or herding animals; they walked")],
     "neutral; to go in front and show the way", "he walked ahead and showed the way", T_SHADE),
    (SWF, 1, "L2", "The scientist **made** a vaccine that protects against three strains of the virus.", "developed",
     [("manufactured", "shade: manufacture means produce in quantity in a factory"),
      ("built", "collocation: one builds structures or machines"),
      ("composed", "shade: compose is used of music, poems or letters")],
     "neutral-formal; scientists develop a vaccine, factories manufacture it", "research work creates a vaccine by developing it", T_SHADE),
    (SWF, 1, "L1", "The river **covers** the low fields every monsoon.", "floods",
     [("irrigates", "shade: irrigate is deliberate watering by people"),
      ("washes", "shade: wash means clean with water"),
      ("drowns", "collocation: drown is used of people and animals")],
     "neutral; water spreading over land", "a river overflowing onto fields floods them", T_SHADE),
    (SWF, 1, "L1", "Please **tell** the office if your address changes.", "inform",
     [("say", "pattern: say takes the words spoken, not the listener"),
      ("speak", "pattern: speak takes 'to' before a listener"),
      ("talk", "pattern: talk takes 'to' before a listener")],
     "formal; inform + person (of a change)", "a notice asks people to pass on information", T_PATTERN),
    (SWF, 1, "L2", "The minister **said** that the scheme would be extended to all districts.", "announced",
     [("pronounced", "shade: pronounce gives a formal judgement or says a sound"),
      ("remarked", "shade: remark is a passing comment, not an official decision"),
      ("uttered", "shade: utter means simply produce a sound or a word")],
     "formal; public news of a decision is announced", "an official decision made public is announced", T_SHADE),
    (SWF, 1, "L1", "The students **did** an experiment to measure the boiling point of salt water.", "conducted",
     [("held", "collocation: one holds a meeting or an event, not an experiment"),
      ("made", "collocation: 'make an experiment' is not standard modern usage"),
      ("executed", "shade: execute is used of orders and plans, or of a killing")],
     "formal; collocates with an experiment, a survey or an inquiry", "experiments are conducted", T_COLLOC),
    (SWF, 1, "L1", "The train was **late** by two hours because of fog.", "delayed",
     [("postponed", "shade: postpone moves an event before it starts"),
      ("deferred", "shade: defer is used of decisions and payments"),
      ("suspended", "shade: suspend means stop a service for a time, not run behind time")],
     "neutral; transport running behind time is delayed", "a train running behind time is delayed", T_SHADE),
    (SWF, 1, "L1", "The old building was **removed** to make way for a metro station.", "demolished",
     [("dismissed", "collocation: one dismisses people or ideas"),
      ("abolished", "collocation: one abolishes laws or systems"),
      ("dissolved", "collocation: one dissolves a body such as a parliament, or a substance in liquid")],
     "neutral-formal; buildings are demolished, laws abolished", "a building is pulled down, which is demolition", T_COLLOC),
    (SWF, 1, "L2", "The court **stopped** the construction until the environmental clearance was produced.", "halted",
     [("arrested", "collocation: arrest is used of people"),
      ("banned", "shade: a ban is a lasting prohibition, but 'until' makes this temporary"),
      ("cancelled", "shade: cancel ends the project, but 'until' makes this temporary")],
     "neutral-formal; a temporary stop pending a condition", "the stop lasts only until a condition is met", T_SHADE),
    (SWF, 1, "L1", "The hotel **gave** the guests free breakfast as compensation for the delay.", "offered",
     [("presented", "pattern: present someone with something, not present someone something"),
      ("donated", "shade: donate is giving to a cause or charity"),
      ("awarded", "shade: award is given as a prize or by a formal decision")],
     "neutral; a hospitality gesture is offered", "the hotel made a goodwill gesture to guests", T_PATTERN),
    # ── Single-word contextual fit · band 2 (officer) ──
    (SWF, 2, "L2", "The opposition raised a **good** question about how the project would be funded.", "pertinent",
     [("virtuous", "shade: virtuous describes moral goodness in people"),
      ("wholesome", "shade: wholesome describes food or influences good for health"),
      ("benevolent", "shade: benevolent describes a kindly person")],
     "formal; relevant to the matter at hand — collocates with question, point", "the question was relevant to the matter", T_SHADE),
    (SWF, 2, "L2", "The accused gave a **weak** explanation that convinced no one.", "flimsy",
     [("frail", "collocation: frail is used of people or health"),
      ("fragile", "shade: fragile describes an object or situation easily broken"),
      ("brittle", "shade: brittle describes a hard material that snaps")],
     "neutral; collocates with excuse, explanation, evidence", "an unconvincing explanation is flimsy", T_COLLOC),
    (SWF, 2, "L2", "The government plans to **fix** the shortage of teachers in rural schools by 2027.", "address",
     [("repair", "collocation: one repairs machines, roads or buildings"),
      ("mend", "collocation: one mends clothes or fences"),
      ("cure", "collocation: one cures a disease or a patient")],
     "formal; collocates with a problem, shortage or concern", "a shortage is a problem to be dealt with, i.e. addressed", T_COLLOC),
    (SWF, 2, "L3", "The new policy will **change** the lives of millions of small farmers beyond recognition.", "transform",
     [("convert", "shade: convert means change the form, use or belief of something"),
      ("modify", "shade: modify is a small adjustment, but 'beyond recognition' is sweeping"),
      ("adjust", "shade: adjust is a small change to fit, but 'beyond recognition' is sweeping")],
     "formal; a complete, usually positive change", "'beyond recognition' needs a complete change", T_SHADE),
    (SWF, 2, "L2", "Several countries **cut** ties with the regime after the coup.", "severed",
     [("slashed", "collocation: one slashes prices or budgets"),
      ("trimmed", "shade: trim is a small reduction"),
      ("pruned", "shade: prune is cutting back plants or excess")],
     "formal; collocates with ties, links, relations", "ties are ended completely, i.e. severed", T_COLLOC),
    (SWF, 2, "L2", "The professor **gave** a lecture on the history of Indian banking.", "delivered",
     [("rendered", "collocation: one renders a service or a song, not a lecture"),
      ("awarded", "shade: award is given as a prize"),
      ("donated", "shade: donate is giving to a cause")],
     "formal; one delivers a lecture, a speech or a verdict", "lectures are delivered", T_COLLOC),
    (SWF, 2, "L2", "The strike **hit** rail services across the state for two days.", "disrupted",
     [("smashed", "shade: smash is violent physical breaking"),
      ("dented", "shade: dent is slight damage to a surface or to confidence"),
      ("crushed", "shade: crush means press flat or defeat completely")],
     "formal; collocates with services, supply, traffic", "services thrown into disorder for a time are disrupted", T_COLLOC),
    (SWF, 2, "L2", "The government will **give** subsidies only to farmers who own less than two hectares.", "extend",
     [("bestow", "pattern and shade: bestow takes 'on' and is used of honours"),
      ("donate", "shade: donate is giving to a cause or charity"),
      ("lend", "shade: lend expects repayment, but a subsidy is not repaid")],
     "formal; collocates with credit, subsidies, support", "the state makes subsidies available, i.e. extends them", T_SHADE),
    (SWF, 2, "L2", "The museum **keeps** coins from the Gupta period.", "houses",
     [("lodges", "shade: lodge is used of people staying for a time"),
      ("shelters", "shade: shelter protects people from danger or weather"),
      ("harbours", "shade: harbour means hide someone or hold a feeling")],
     "neutral-formal; a building houses a collection", "a museum holds its collection, i.e. houses it", T_SHADE),
    (SWF, 2, "L3", "The factory **puts** toxic waste into the river.", "discharges",
     [("spills", "shade: spill is accidental, but the sentence describes a practice"),
      ("sheds", "shade: shed means lose naturally — leaves, skin, jobs"),
      ("emits", "collocation: one emits gases, light or sound, not waste into water")],
     "formal; collocates with waste or effluent into water", "releasing effluent into water is discharging it", T_COLLOC),
    (SWF, 2, "L2", "The talks **ended** without any agreement, and both sides walked out.", "collapsed",
     [("expired", "shade: expire is used of a time limit or a document running out"),
      ("retired", "shade: retire is used of people who stop working"),
      ("lapsed", "shade: lapse is used of a membership or right not renewed")],
     "neutral; talks that fail suddenly collapse", "talks that break down suddenly have collapsed", T_SHADE),
    (SWF, 2, "L2", "The new law **stops** employers from hiring children under fourteen.", "prohibits",
     [("abstains", "pattern: abstain is intransitive — one abstains from something"),
      ("refrains", "pattern: refrain is intransitive — one refrains from something"),
      ("resists", "shade: resist means oppose or withstand")],
     "formal; a law prohibits someone from doing something", "a law forbids, i.e. prohibits, an act", T_PATTERN),
    (SWF, 2, "L2", "The minister **got** a lot of criticism for the delay in relief work.", "drew",
     [("pulled", "collocation: one pulls a load, not criticism"),
      ("dragged", "shade: drag is to pull along the ground"),
      ("gathered", "collocation: 'gather criticism' is not idiomatic")],
     "neutral; collocates with criticism, praise, attention", "criticism is drawn (attracted) by an act", T_COLLOC),
    (SWF, 2, "L3", "The firm **makes** about 40% of its revenue from exports.", "derives",
     [("extracts", "shade: extract means physically remove a substance"),
      ("deduces", "shade: deduce means reach a conclusion by reasoning"),
      ("deprives", "shade: deprive means take something away from someone")],
     "formal; derive + income or revenue + from", "revenue that comes from a source is derived from it", T_COLLOC),
    (SWF, 2, "L2", "The new manager quickly **got** the trust of his team.", "earned",
     [("deserved", "shade: deserve means be worthy of, not actually obtain"),
      ("merited", "shade: merit means be worthy of, not actually obtain"),
      ("rewarded", "shade: reward means give a reward to someone")],
     "neutral; trust is earned through conduct", "trust obtained through conduct is earned", T_SHADE),
    (SWF, 2, "L3", "The opposition **said** that the minister had misled Parliament.", "alleged",
     [("confessed", "shade: confess is admitting one's own wrongdoing"),
      ("assured", "pattern: assure takes a person as its object"),
      ("pronounced", "shade: pronounce is a formal judgement by an authority")],
     "formal; a claim of wrongdoing not yet proved", "an unproved accusation is an allegation", T_SHADE),
    (SWF, 2, "L2", "The flood waters **dropped** slowly over the next week.", "receded",
     [("retired", "shade: retire is used of people who stop working"),
      ("relented", "shade: relent means soften one's attitude"),
      ("recessed", "shade: recess means take a break from a session")],
     "neutral; water moving back from land recedes", "flood water going back recedes", T_SHADE),
    (SWF, 2, "L2", "The two companies **joined** to form the country's largest steel maker.", "merged",
     [("coupled", "shade: couple means link two things or vehicles together"),
      ("wedded", "shade: wed is used of marriage, or of being devoted to an idea"),
      ("knotted", "shade: knot is used of rope or thread")],
     "formal; companies merge", "two firms combining into one merge", T_COLLOC),
    (SWF, 2, "L3", "The minister's remarks **caused** a fierce debate in Parliament.", "sparked",
     [("lit", "shade: light is literal — a lamp or a fire"),
      ("burned", "shade: burn is literal destruction by fire"),
      ("struck", "collocation: one strikes a match or a deal, not a debate")],
     "neutral; collocates with debate, row, protest", "a debate suddenly set off is sparked", T_COLLOC),
    (SWF, 2, "L3", "The committee will **check** every bid for compliance before the contract is awarded.", "scrutinise",
     [("glance", "pattern and shade: glance takes 'at' and means a brief look"),
      ("peep", "shade: peep is a quick, secret look"),
      ("gaze", "pattern and shade: gaze takes 'at' and means a long look in wonder")],
     "formal; to examine closely — collocates with bids, accounts", "compliance needs close examination", T_SHADE),
    # ── Single-word contextual fit · band 3 (officer, stretch) ──
    (SWF, 3, "L3", "The accused **said** that he had been at home on the night of the theft, but offered no proof.", "claimed",
     [("confessed", "shade: confess is admitting guilt, the opposite of his statement"),
      ("conceded", "shade: concede means admit something reluctantly, against one's interest"),
      ("confided", "shade: confide means tell a secret to someone trusted")],
     "neutral; a statement not yet proved — 'claimed'", "an unproved assertion is a claim", T_SHADE),
    (SWF, 3, "L3", "The spokesperson tried to **lessen** the seriousness of the data breach, calling it 'a minor glitch'.", "downplay",
     [("deplete", "shade: deplete means use up a supply"),
      ("devalue", "shade: devalue means reduce the official value of a currency"),
      ("deprecate", "shade: deprecate means express disapproval of something")],
     "neutral; to make something seem less important than it is", "calling it 'a minor glitch' only made it seem smaller", T_SHADE),
    (SWF, 3, "L3", "The two witnesses gave **different** accounts of the accident, and the court could not reconcile them.", "conflicting",
     [("diverse", "shade: diverse means varied, usually in a positive sense"),
      ("assorted", "shade: assorted means a mixed collection of things"),
      ("eclectic", "shade: eclectic describes taste or style drawn from many sources")],
     "neutral; accounts that cannot both be true conflict", "accounts the court cannot reconcile conflict", T_SHADE),
    (SWF, 3, "L3", "The minister's reply was **unclear**, leaving reporters unsure whether the tax would be withdrawn.", "ambiguous",
     [("ambivalent", "shade: ambivalent describes a person's mixed feelings, not a statement"),
      ("anonymous", "shade: anonymous means without a name"),
      ("amorphous", "shade: amorphous means without a clear shape")],
     "formal; open to more than one meaning", "a reply that can be read two ways is ambiguous", T_SHADE),
    (SWF, 3, "L3", "The panel found the officer's conduct **bad**, though not criminal.", "improper",
     [("illicit", "shade: illicit means forbidden by law, but the conduct was not criminal"),
      ("impolite", "shade: impolite is about manners, not official conduct"),
      ("improvident", "shade: improvident means not saving for the future")],
     "formal; conduct that breaks rules or standards, short of crime", "conduct short of crime that breaks standards is improper", T_SHADE),
    (SWF, 3, "L3", "Rising costs have **reduced** the margins of small exporters to almost nothing.", "eroded",
     [("abraded", "shade: abrade means scrape a surface physically"),
      ("dissolved", "shade: dissolve is used of substances in liquid or of formal bodies"),
      ("corrupted", "shade: corrupt means make dishonest or damage data")],
     "neutral-formal; a gradual wearing away — 'eroded margins'", "margins worn away gradually are eroded", T_COLLOC),
    (SWF, 3, "L3", "The prime minister **sent** his condolences to the families of the victims.", "conveyed",
     [("dispatched", "shade: dispatch is used of goods, troops or messengers"),
      ("transmitted", "shade: transmit is used of signals or diseases"),
      ("posted", "shade: post means send by mail")],
     "formal; collocates with condolences, gratitude, a message", "sympathy is conveyed", T_COLLOC),
    (SWF, 3, "L3", "The new governor is expected to **follow** a cautious line on interest rates.", "adopt",
     [("chase", "shade: chase means pursue in order to catch"),
      ("trace", "shade: trace means follow a path back to its source"),
      ("shadow", "shade: shadow means follow someone secretly")],
     "formal; collocates with a line, stance, approach", "a policy stance is taken up, i.e. adopted", T_COLLOC),
    (SWF, 3, "L3", "The negotiators made a **small** concession on tariffs to keep the talks alive.", "token",
     [("petty", "shade: petty means trivial and mean-spirited"),
      ("puny", "shade: puny means weak and undersized"),
      ("minute", "shade: minute means tiny in physical size or detail")],
     "neutral; a small gesture made to show willingness", "a gesture made to keep talks alive is a token", T_SHADE),
    (SWF, 3, "L3", "The High Court **removed** the charges against the journalist after the key witness withdrew.", "quashed",
     [("squashed", "shade: squash means crush physically"),
      ("abolished", "collocation: one abolishes laws or systems"),
      ("demolished", "collocation: one demolishes buildings")],
     "legal; a court quashes charges, an order or a conviction", "a court setting charges aside quashes them", T_COLLOC),
    (SWF, 3, "L3", "The minister **avoided** the question about the missing funds by talking about rural roads instead.", "evaded",
     [("averted", "shade: avert means prevent a danger"),
      ("eluded", "shade: elude means escape a pursuer, or fail to be grasped"),
      ("shunned", "shade: shun means avoid a person socially")],
     "neutral; to dodge a question deliberately", "a question dodged on purpose is evaded", T_SHADE),
    (SWF, 3, "L3", "His argument rests on a **wrong** assumption that every borrower will repay on time.", "flawed",
     [("defective", "collocation: defective is used of goods or machines"),
      ("damaged", "shade: damaged means physically harmed"),
      ("broken", "collocation: broken is used of objects or promises, not assumptions")],
     "neutral; reasoning or assumptions are flawed, goods defective", "an assumption with a fault in its reasoning is flawed", T_COLLOC),
    (SWF, 3, "L3", "The company **put** ₹200 crore into the new plant over two years.", "invested",
     [("deposited", "shade: deposit means place money in a bank account"),
      ("donated", "shade: donate is giving to a cause, expecting no return"),
      ("lodged", "shade: lodge means submit a complaint or stay somewhere")],
     "formal; money committed to an asset for a return", "money put into a plant for a return is invested", T_SHADE),
    (SWF, 3, "L3", "The council took a **strong** stand against illegal sand mining.", "firm",
     [("potent", "shade: potent describes drugs, drinks or weapons with a powerful effect"),
      ("sturdy", "shade: sturdy describes a solidly built object or person"),
      ("hefty", "shade: hefty means heavy or large")],
     "neutral; collocates with stand, position, commitment", "an unwavering position is firm", T_COLLOC),
    (SWF, 3, "L3", "The economist gave a **dark** forecast of growth for the next two years.", "bleak",
     [("murky", "shade: murky means unclear, or dishonest"),
      ("shady", "shade: shady means dishonest"),
      ("dingy", "shade: dingy describes a dirty, poorly lit place")],
     "neutral; a forecast or outlook with little hope", "a hopeless outlook is bleak", T_SHADE),
    (SWF, 3, "L3", "The officer was **removed** from service for taking bribes.", "dismissed",
     [("deported", "shade: deport means send someone out of a country"),
      ("evicted", "shade: evict means force someone out of a home"),
      ("extracted", "shade: extract means pull something out physically")],
     "formal; an employer dismisses an employee", "an employee removed for misconduct is dismissed", T_COLLOC),
    (SWF, 3, "L3", "The new vaccine **gives** protection against all three strains.", "confers",
     [("consigns", "shade: consign means hand over goods or put something away"),
      ("confides", "shade: confide means tell a secret"),
      ("concedes", "shade: concede means admit or yield")],
     "formal; confer + protection, benefit or status", "protection granted is conferred", T_RARE),
    (SWF, 3, "L3", "The talks are at a **difficult** stage, and either side could walk out.", "delicate",
     [("dainty", "shade: dainty means small and pretty"),
      ("tender", "shade: tender means painful, young or loving"),
      ("flimsy", "shade: flimsy means weak and unconvincing")],
     "neutral; a situation needing careful handling", "a stage needing careful handling is delicate", T_SHADE),
    (SWF, 3, "L3", "The central bank **repeated** its commitment to keep inflation within the target band.", "reaffirmed",
     [("reproduced", "shade: reproduce means copy or breed"),
      ("recited", "shade: recite means say aloud from memory"),
      ("relayed", "shade: relay means pass on a message from someone else")],
     "formal; to state a commitment or position again", "a commitment stated again is reaffirmed", T_COLLOC),
    (SWF, 3, "L3", "The project has **stopped** for want of funds and may restart only next year.", "stalled",
     [("expired", "shade: expire is used of a time limit or a document"),
      ("perished", "shade: perish means die"),
      ("retired", "shade: retire is used of people who stop working")],
     "neutral; a project that stops making progress has stalled", "a project stuck but able to restart has stalled", T_SHADE),
    # ── Formal and business register · band 1 (foundation) ──
    (FBR, 1, "L1", "Kindly **send** the signed form to the branch by 15 March.", "submit",
     [("shoot", "register: slang ('shoot me a mail')"),
      ("transmit", "shade: transmit is used of signals or data"),
      ("chuck", "register: slang for throw")],
     "formal; forms and applications are submitted", "forms and applications are submitted", T_REG),
    (FBR, 1, "L1", "The meeting has been **moved** to next Tuesday because the director is travelling.", "rescheduled",
     [("relocated", "shade: relocate is a change of place, not time"),
      ("transported", "shade: transport means carry goods or people"),
      ("transferred", "shade: transfer means move a person or money")],
     "formal; a meeting's time is rescheduled, its venue relocated", "the change is of time, so it is rescheduled", T_SHADE),
    (FBR, 1, "L1", "We will **give** you a full refund within seven working days.", "issue",
     [("donate", "shade: donate is giving to a cause"),
      ("gift", "register: 'gift' as a verb is informal"),
      ("award", "shade: award is given as a prize")],
     "formal; refunds, notices and certificates are issued", "refunds are issued", T_REG),
    (FBR, 1, "L1", "The manager **okayed** the leave request.", "approved",
     [("blessed", "register and shade: religious or informal approval"),
      ("liked", "shade: like is a preference, not a decision"),
      ("admired", "shade: admire means regard with respect")],
     "formal; a request or proposal is approved ('okayed' is informal)", "a request granted is approved", T_REG),
    (FBR, 1, "L2", "The company will **sack** ten workers after the merger.", "retrench",
     [("fire", "register: informal"),
      ("dump", "register: slang"),
      ("boot", "register: slang")],
     "formal; to cut jobs for economic reasons (Indian and British business usage)", "jobs cut for business reasons are retrenched", T_REG),
    (FBR, 1, "L1", "Our team will **fix** the fault in your connection within 24 hours.", "rectify",
     [("patch", "register and shade: informal, a temporary repair"),
      ("mend", "collocation: one mends clothes or household items"),
      ("heal", "collocation: one heals wounds or people")],
     "formal; collocates with a fault, error or defect", "a fault is rectified", T_REG),
    (FBR, 1, "L1", "The new branch will **start** operations on 1 April.", "commence",
     [("kick off", "register: informal"),
      ("embark", "pattern: embark takes 'on'"),
      ("spark", "shade: spark means cause something to begin suddenly")],
     "formal; operations, proceedings and work commence", "operations formally begin, i.e. commence", T_REG),
    (FBR, 1, "L1", "We **need** your PAN details to process the claim.", "require",
     [("crave", "shade: crave is a strong physical desire"),
      ("covet", "shade: covet means desire something that belongs to another"),
      ("lack", "shade: lack means be without, the opposite of having")],
     "formal; documents or details are required", "documents a process needs are required", T_REG),
    (FBR, 1, "L1", "The bank has **upped** its fixed-deposit rates by 25 basis points.", "raised",
     [("hiked", "register: headline style"),
      ("jacked", "register: slang"),
      ("bumped", "register: informal")],
     "formal; rates are raised or increased", "rates going up are raised", T_REG),
    (FBR, 1, "L1", "The client was **unhappy** with the quality of the last shipment.", "dissatisfied",
     [("depressed", "shade: depressed means deeply sad or clinically ill"),
      ("heartbroken", "register: too emotional for business writing"),
      ("sulky", "register: childish mood")],
     "formal; collocates with quality or service ('unhappy' is conversational)", "a client displeased with quality is dissatisfied", T_REG),
    (FBR, 1, "L1", "We are **glad** to inform you that your application has been shortlisted.", "pleased",
     [("thrilled", "register: too emotional for an official letter"),
      ("tickled", "register: informal"),
      ("jolly", "register: informal")],
     "formal; 'We are pleased to inform you' is the set phrase", "official letters use the set phrase 'pleased to inform'", T_REG),
    (FBR, 1, "L1", "Kindly **tell** us your preferred date for the interview.", "indicate",
     [("narrate", "shade: narrate is to tell a story"),
      ("confess", "shade: confess means admit wrongdoing"),
      ("whisper", "shade: whisper means say very quietly")],
     "formal; to state a choice or preference", "stating a choice formally is indicating it", T_REG),
    (FBR, 1, "L1", "The office will be **shut** on Monday for the festival.", "closed",
     [("sealed", "shade: a sealed office was closed by the authorities after an offence"),
      ("jammed", "shade: jammed means stuck"),
      ("slammed", "shade: slam means shut with force")],
     "neutral-formal; offices are closed on holidays", "a holiday closure is 'closed'", T_SHADE),
    (FBR, 1, "L1", "The goods will be **sent** to your registered address within a week.", "dispatched",
     [("hurled", "shade: hurl means throw violently"),
      ("lobbed", "shade: lob means throw high"),
      ("smuggled", "shade: smuggle means move goods illegally")],
     "formal; goods are dispatched", "goods sent out by a firm are dispatched", T_REG),
    (FBR, 1, "L1", "The committee will **choose** the vendor after comparing all the quotations.", "select",
     [("elect", "shade: elect is choosing by vote, usually a person for office"),
      ("adopt", "shade: adopt means take up a plan or a child"),
      ("nominate", "shade: nominate means propose someone for a post")],
     "formal; a vendor or candidate is selected", "a vendor picked after comparison is selected", T_SHADE),
    (FBR, 1, "L1", "Please do not **bother** the staff during the audit.", "disturb",
     [("pester", "register: informal, repeated nagging"),
      ("bug", "register: slang"),
      ("harass", "shade: harass is a serious offence")],
     "formal; notices ask people not to disturb staff", "a formal notice says 'do not disturb'", T_REG),
    (FBR, 1, "L1", "The supplier **dropped** the order after the advance payment failed.", "cancelled",
     [("abolished", "collocation: one abolishes laws or systems"),
      ("deleted", "collocation: one deletes text or files"),
      ("dismissed", "collocation: one dismisses people or ideas")],
     "formal; orders, bookings and meetings are cancelled", "an order called off is cancelled", T_COLLOC),
    (FBR, 1, "L1", "We **think** the proposal will be ready by the end of the month.", "expect",
     [("dream", "shade: dream is imagining something hoped for"),
      ("guess", "register: informal and uncertain"),
      ("wonder", "pattern: wonder takes if or whether")],
     "formal; a confident forecast", "a confident forecast is an expectation", T_REG),
    (FBR, 1, "L2", "The bank **took** extra charges from customers by mistake and will refund them.", "levied",
     [("robbed", "pattern and shade: rob takes a person or place, and is theft"),
      ("snatched", "shade: snatch means grab quickly"),
      ("borrowed", "shade: borrow means take with permission to return")],
     "formal; charges, taxes and fees are levied", "charges imposed are levied", T_COLLOC),
    (FBR, 1, "L1", "Members are **asked** to switch off their phones during the meeting.", "requested",
     [("begged", "register: pleading, too emotional for a notice"),
      ("pleaded", "pattern: plead takes 'with' before a person"),
      ("craved", "shade: crave is a strong desire")],
     "formal; notices request members to do something", "a courteous notice requests", T_REG),
    # ── Formal and business register · band 2 (officer) ──
    (FBR, 2, "L2", "Sales **tanked** by 12% in the third quarter.", "declined",
     [("crashed", "register and shade: dramatic, and a 12% fall is not a crash"),
      ("perished", "shade: perish means die"),
      ("decayed", "shade: decay means rot")],
     "formal; a fall in figures ('tanked' is slang)", "figures falling are reported as declining", T_REG),
    (FBR, 2, "L2", "We **reckon** the project will cost about ₹5 crore.", "estimate",
     [("fancy", "register: informal British"),
      ("bet", "register: informal"),
      ("gamble", "shade: gamble means risk money on chance")],
     "formal; a figure is estimated ('reckon' is conversational)", "an approximate figure is an estimate", T_REG),
    (FBR, 2, "L2", "The company has **swallowed** two smaller rivals this year.", "acquired",
     [("devoured", "register: vivid animal image"),
      ("digested", "shade: digest is used of food or information"),
      ("ingested", "shade: ingest means take food into the body")],
     "formal; companies acquire or take over rivals", "a takeover is an acquisition", T_REG),
    (FBR, 2, "L2", "Kindly **check** the attached draft and send us your comments.", "review",
     [("patrol", "shade: patrol means guard an area"),
      ("survey", "shade: survey means look broadly or measure land"),
      ("frisk", "shade: frisk means search a person's body")],
     "formal; drafts and documents are reviewed", "a draft read for comments is reviewed", T_COLLOC),
    (FBR, 2, "L2", "The new policy will **hit** small exporters hardest.", "affect",
     [("batter", "register: violent headline style"),
      ("punch", "shade: punch is a physical blow"),
      ("smite", "register: archaic")],
     "formal; a policy affects people ('hit' is headline style)", "a policy's impact is how it affects people", T_REG),
    (FBR, 2, "L2", "We have **got** your letter dated 3 May.", "received",
     [("seized", "shade: seize means take by force or authority"),
      ("caught", "shade: catch is physical"),
      ("grabbed", "register: informal")],
     "formal; 'We have received your letter'", "correspondence is received", T_REG),
    (FBR, 2, "L2", "The firm's performance this year has been **awesome**.", "outstanding",
     [("terrific", "register: informal"),
      ("wicked", "register: slang"),
      ("divine", "register: gushing and religious")],
     "formal; reports use outstanding or exceptional ('awesome' is slang)", "a report praises performance as outstanding", T_REG),
    (FBR, 2, "L3", "We regret that we cannot **meet** your request for an extension.", "accommodate",
     [("encounter", "shade: encounter means meet by chance"),
      ("greet", "shade: greet means welcome a person"),
      ("confront", "shade: confront means face with hostility")],
     "formal; to agree to or make room for a request", "a request agreed to is accommodated", T_COLLOC),
    (FBR, 2, "L2", "All staff must **follow** the revised travel policy from 1 July.", "observe",
     [("chase", "shade: chase means pursue to catch"),
      ("trail", "shade: trail means follow behind or lag"),
      ("shadow", "shade: shadow means follow secretly")],
     "formal; rules and policies are observed", "obeying a policy is observing it", T_COLLOC),
    (FBR, 2, "L2", "The minutes were **written** by the company secretary.", "recorded",
     [("composed", "shade: compose is used of music or poetry"),
      ("scribbled", "register: hasty, informal"),
      ("penned", "register: literary")],
     "formal; minutes are recorded or taken", "minutes of a meeting are recorded", T_COLLOC),
    (FBR, 2, "L2", "We need to **cut** the travel budget by a fifth.", "reduce",
     [("chop", "register: informal"),
      ("axe", "register and shade: headline style, and it means scrap entirely"),
      ("carve", "shade: carve means cut into a shape")],
     "formal; budgets are reduced by a fraction", "a budget lowered by a fraction is reduced", T_REG),
    (FBR, 2, "L2", "Please **remember** that the office will remain closed on Saturday.", "note",
     [("memorise", "shade: memorise means learn by heart"),
      ("recollect", "shade: recollect means recall the past"),
      ("commemorate", "shade: commemorate means honour the memory of an event")],
     "formal; 'Please note that ...' draws attention to information", "notices say 'please note'", T_REG),
    (FBR, 2, "L2", "The vendor **wants** an advance of 30% before starting work.", "requires",
     [("desires", "register: too personal for a contract term"),
      ("fancies", "register: informal"),
      ("longs", "pattern: long takes 'for'")],
     "formal; contractual conditions — 'requires'", "a contract condition is a requirement", T_REG),
    (FBR, 2, "L2", "The firm has **dumped** the old billing software in favour of a cloud system.", "discontinued",
     [("trashed", "register: slang"),
      ("ditched", "register: informal"),
      ("junked", "register: informal")],
     "formal; a product or system is discontinued or phased out", "a system no longer used is discontinued", T_REG),
    (FBR, 2, "L2", "Thank you for your **quick** reply to our query.", "prompt",
     [("hasty", "shade: hasty means too fast and careless"),
      ("rash", "shade: rash means reckless"),
      ("nimble", "shade: nimble means physically quick and light")],
     "formal; a quick and timely reply is prompt", "letters thank people for a prompt reply", T_SHADE),
    (FBR, 2, "L2", "We would **love** to discuss the proposal with your team next week.", "like",
     [("adore", "register: emotional"),
      ("relish", "pattern: relish takes a noun or an -ing form"),
      ("crave", "shade: crave is a strong physical desire")],
     "formal; 'We would like to ...' ('love' is too familiar)", "business letters say 'would like to'", T_REG),
    (FBR, 2, "L2", "The auditors **spotted** several discrepancies in the stock register.", "identified",
     [("sighted", "shade: sight means see something far away"),
      ("glimpsed", "shade: glimpse means see briefly"),
      ("eyed", "shade: eye means look at with interest or suspicion")],
     "formal; discrepancies are identified or detected", "errors found in an audit are identified", T_REG),
    (FBR, 2, "L2", "The firm wants to **grow** its presence in tier-2 cities.", "expand",
     [("breed", "shade: breed is used of animals"),
      ("sprout", "shade: sprout is used of plants"),
      ("inflate", "shade: inflate means fill with air or exaggerate")],
     "formal; a business expands its presence or operations", "a wider presence is an expansion", T_COLLOC),
    (FBR, 2, "L3", "The company will **cover** your travel costs for the interview.", "reimburse",
     [("compensate", "pattern: compensate takes a person ('compensate you for')"),
      ("redeem", "shade: redeem means exchange coupons or pay off a debt"),
      ("remunerate", "shade: remunerate means pay for work done")],
     "formal; expenses are reimbursed", "costs paid back are reimbursed", T_PATTERN),
    (FBR, 2, "L2", "Profits this year are **way** higher than last year.", "considerably",
     [("miles", "register: informal"),
      ("loads", "register: informal"),
      ("heaps", "register: informal")],
     "formal; 'considerably higher' ('way higher' is conversational)", "reports qualify a comparison with considerably", T_REG),
    # ── Formal and business register · band 3 (officer, stretch) ──
    (FBR, 3, "L3", "The company **admitted** the error in its quarterly filing and issued a correction.", "acknowledged",
     [("confessed", "shade: confess is a personal admission of wrongdoing or sin"),
      ("avowed", "register: archaic or literary"),
      ("professed", "shade: profess means claim a belief or feeling")],
     "formal; firms acknowledge errors, people confess wrongdoing", "a firm formally accepting an error acknowledges it", T_SHADE),
    (FBR, 3, "L3", "Please **revert** with your comments by Friday.", "respond",
     [("retort", "shade: retort is a sharp or angry reply"),
      ("revoke", "shade: revoke means cancel"),
      ("recoil", "shade: recoil means spring back in fear")],
     "formal; 'respond' — 'revert' means return to an earlier state in standard usage", "the writer wants a reply, i.e. a response", T_REG),
    (FBR, 3, "L3", "The contract was **ended** by mutual consent.", "terminated",
     [("perished", "shade: perish means die"),
      ("expired", "shade: a contract expires on its own end date, not by consent"),
      ("executed", "shade: execute means sign a contract into effect — the opposite")],
     "formal/legal; contracts are terminated by the parties; they expire on their own", "ended by the parties' choice is terminated", T_COLLOC),
    (FBR, 3, "L3", "The company must **tell** material events to the stock exchange within 24 hours.", "disclose",
     [("divulge", "shade: divulge means reveal a secret, often improperly"),
      ("confide", "shade: confide means tell a secret in trust"),
      ("betray", "shade: betray means reveal disloyally")],
     "formal; listed companies disclose material events", "regulatory reporting is disclosure", T_COLLOC),
    (FBR, 3, "L3", "Our **guess** is that demand will recover by the third quarter.", "projection",
     [("hunch", "register: informal"),
      ("conjecture", "shade: conjecture is an opinion with little evidence"),
      ("prophecy", "shade: prophecy is a religious or supernatural prediction")],
     "formal; a forecast based on data", "a data-based forecast is a projection", T_REG),
    (FBR, 3, "L3", "Your complaint has been **passed** to the regional office for action.", "forwarded",
     [("transplanted", "shade: transplant is used of organs or plants"),
      ("transmitted", "shade: transmit is used of signals or diseases"),
      ("consigned", "shade: consign means hand over goods or put something away to be forgotten")],
     "formal; letters and complaints are forwarded", "a complaint sent on is forwarded", T_COLLOC),
    (FBR, 3, "L3", "The cashier was found to have **taken** ₹4 lakh from the branch over two years.", "embezzled",
     [("borrowed", "shade: borrow implies permission and return"),
      ("robbed", "pattern: rob takes a person or place, not the money"),
      ("plundered", "shade: plunder is violent looting, as in war")],
     "formal/legal; an employee who steals entrusted money embezzles it", "theft of entrusted funds is embezzlement", T_PATTERN),
    (FBR, 3, "L3", "Kindly **get** prior approval before booking international travel.", "obtain",
     [("purchase", "shade: purchase means buy"),
      ("capture", "shade: capture means take by force"),
      ("harvest", "shade: harvest is used of crops")],
     "formal; approvals and permissions are obtained", "approval is obtained", T_REG),
    (FBR, 3, "L3", "The meeting was **stopped** at 6 p.m. and will resume tomorrow at 10 a.m.", "adjourned",
     [("concluded", "shade: conclude means end finally, but the meeting resumes"),
      ("dissolved", "shade: dissolve ends a body such as a parliament"),
      ("deferred", "shade: defer means postpone before it starts")],
     "formal; a meeting suspended to resume later is adjourned", "a pause until a later sitting is an adjournment", T_SHADE),
    (FBR, 3, "L3", "Please **say** whether you will attend the board meeting.", "confirm",
     [("proclaim", "shade: proclaim means announce publicly"),
      ("utter", "shade: utter means produce a sound or word"),
      ("recite", "shade: recite means say aloud from memory")],
     "formal; 'Please confirm whether you will attend'", "the writer needs a definite answer, i.e. confirmation", T_REG),
    (FBR, 3, "L3", "The CFO **quit** last week, citing personal reasons.", "resigned",
     [("retired", "shade: retire is stopping work at the end of a career"),
      ("abdicated", "shade: abdicate is a monarch giving up the throne"),
      ("deserted", "shade: desert means abandon a post illegally")],
     "formal; an officer resigns ('quit' is informal)", "leaving a post by choice is resigning", T_REG),
    (FBR, 3, "L3", "The bank **gave** a loan of ₹50 lakh to the start-up.", "sanctioned",
     [("bestowed", "shade: bestow is used of honours"),
      ("donated", "shade: donate is a gift, not a loan"),
      ("endowed", "shade: endow means give a permanent fund to an institution")],
     "formal (Indian banking); a loan is sanctioned, then disbursed", "a bank approves a loan by sanctioning it", T_COLLOC),
    (FBR, 3, "L3", "The first instalment of the loan will be **released** after the property is registered.", "disbursed",
     [("liberated", "shade: liberate means set free"),
      ("discharged", "shade: a loan is discharged when it is repaid"),
      ("refunded", "shade: refund means return money already paid")],
     "formal (banking); loan money is disbursed", "loan money paid out is disbursed", T_COLLOC),
    (FBR, 3, "L3", "The firm **made** a loss of ₹12 crore in the last quarter.", "incurred",
     [("earned", "shade: earn is used of gains"),
      ("induced", "shade: induce means bring something on or persuade"),
      ("inflicted", "shade: inflict means cause harm to others")],
     "formal; collocates with a loss, expense or debt", "losses are incurred", T_COLLOC),
    (FBR, 3, "L3", "We hope you will find the arrangement **OK**.", "satisfactory",
     [("cool", "register: slang"),
      ("groovy", "register: slang"),
      ("so-so", "shade: so-so means mediocre")],
     "formal; 'satisfactory' or 'acceptable' ('OK' is conversational)", "business writing uses satisfactory", T_REG),
    (FBR, 3, "L3", "The offer is **good** until 31 March.", "valid",
     [("virtuous", "shade: virtuous describes moral goodness"),
      ("wholesome", "shade: wholesome means good for health"),
      ("kindly", "shade: kindly means gentle and friendly")],
     "formal; an offer or document is valid until a date", "an offer in force is valid", T_COLLOC),
    (FBR, 3, "L3", "The company **broke** the terms of the contract by delivering late.", "breached",
     [("fractured", "shade: fracture is used of bones"),
      ("shattered", "shade: shatter is used of glass or hopes"),
      ("ruptured", "shade: rupture is used of pipes or organs")],
     "formal/legal; one breaches a contract or its terms", "violating contract terms is a breach", T_COLLOC),
    (FBR, 3, "L3", "The regulator has **cancelled** the firm's licence after repeated violations.", "revoked",
     [("rebuked", "shade: rebuke means scold"),
      ("recanted", "shade: recant means withdraw a belief or statement"),
      ("relinquished", "shade: relinquish is the holder giving something up, not the regulator")],
     "formal; an authority revokes a licence, a holder relinquishes it", "an authority withdrawing a licence revokes it", T_COLLOC),
    (FBR, 3, "L3", "Despite the losses, the company remains **okay** financially and has no debt.", "sound",
     [("hearty", "shade: hearty means cheerful, or a large meal"),
      ("wholesome", "shade: wholesome means good for health"),
      ("sane", "shade: sane describes a mind")],
     "formal; a financially sound company is stable and solvent", "a stable, solvent firm is financially sound", T_COLLOC),
    (FBR, 3, "L3", "The board **backed** the chairman's proposal unanimously.", "endorsed",
     [("shouldered", "shade: shoulder means bear a burden"),
      ("abetted", "shade: abet means help someone commit a crime"),
      ("propped", "shade: prop means support physically")],
     "formal; a board endorses a proposal", "formal support for a proposal is endorsement", T_REG),
]


# ═══════════════════════════════ Combine (SW2-b, SW2-c) ═══════════════════════════════

def render(chunks):
    s = " ".join(chunks)
    s = s.replace(" ,", ",").replace(" ;", ";")
    assert s[0].isalpha(), f"sentence starts with punctuation: {s!r}"
    s = s[0].upper() + s[1:]
    return s if s.endswith(".") else s + "."


# ── accepted orders (EWP-SW-2-FIX1, SW2F-a) ──────────────────────────────────
# Every arrangement that builds a correct sentence grades as the key. For a
# subordinating connector the one alternative is the fronted clause:
# "The match went ahead although it had rained" -> "Although it had rained(,)
# the match went ahead". The arrangement is an order of the parts, so the
# missing comma after a fronted clause is not held against it.
FRONTS = {"although", "even-though", "unless", "provided-that", "until", "when", "because", "if",
          "while", "since", "as-soon-as", "despite"}
# SW2F completeness gate: a connector on this list must list its fronted order
# unless the item is excused below.
MUST_FRONT = {"although", "even-though", "unless", "provided-that", "until", "when", "because", "if",
              "while", "since"}
# Connector families that never front, and why.
NO_FRONT = {
    "which": "', which' / 'who' open a relative clause that must follow the noun it describes",
    "who": "a relative clause must follow the noun it describes",
    "however": "the '; however,' part joins two sentences and cannot open one",
    "therefore": "the '; therefore,' part joins two sentences and cannot open one",
    "whereas": "the ', whereas' part begins with a comma, and 'one(s)' would come before its noun",
    "so-that": "exam convention keeps a purpose clause after its action; a fronted 'So that …' reads as a fragment",
}
# Single items whose fronted order is not a correct sentence (first chunk -> reason).
NO_FRONT_ITEM = {
    ("although", "the start-up"): "'until the fourth' needs 'its second year' before it; fronting the "
                                  "although-clause leaves the ellipsis pointing forward to nothing",
    ("because", "the regulator"): "the item turns on 'it' meaning the bank; fronted, 'it' comes before both "
                                  "nouns and could as well be the regulator",
}
ALT_ADDED: list[str] = []   # ids that gained an accepted alternative, for the report


def _fronted(family, chunks):
    """The fronted-clause order (connector part first), or None."""
    conn = family.replace("-", " ")
    idx = next((i for i, c in enumerate(chunks) if c.strip(" ,;") == conn), None)
    if idx is None or idx == 0:
        return None
    return tuple(range(idx, len(chunks))) + tuple(range(idx))


def accepted_alternatives(family, chunks):
    """Index orders, other than the key, that also build a correct sentence."""
    if family not in FRONTS or (family, chunks[0]) in NO_FRONT_ITEM:
        return []
    fr = _fronted(family, chunks)
    return [fr] if fr else []


def combine(micro, band, level, family, chunks, wrongs, steps, formula, trap):
    """``chunks`` in key order; ``wrongs`` = [(index order, reason)] x3 over those chunks.
    Accepted alternatives come from :func:`accepted_alternatives`; none may be an
    option's order (SW2F-d)."""
    n = len(chunks)
    assert 3 <= n <= 5, f"{family}: 3-5 chunks"
    key_order = tuple(range(n))
    orders = [key_order] + [tuple(o) for o, _ in wrongs]
    assert all(sorted(o) == list(range(n)) for o in orders), f"{family}: not a permutation"
    assert len(set(orders)) == 4, f"{family}: duplicate order"
    texts = [render([chunks[i] for i in o]) for o in orders]
    assert len(set(texts)) == 4, f"{family}: duplicate sentence"
    alts = accepted_alternatives(family, chunks)
    for a in alts:
        render([chunks[i] for i in a])  # must start with a word
    assert not set(alts) & set(orders[1:]), f"{family}: a distractor is an accepted order (SW2F-d)"
    # Display labels: a deterministic shuffle, never the key order itself.
    rng = random.Random(f"ENG-SW-{len(B.Q)}-{family}")
    perm = list(range(n))
    while perm == list(range(n)):
        rng.shuffle(perm)
    label_of = {ci: LABELS[perm[ci]] for ci in range(n)}  # chunk index -> its label
    segments = sorted(({"label": label_of[ci], "text": chunks[ci]} for ci in range(n)), key=lambda s: s["label"])
    parts = "\n".join(f"- **{s['label']}** {s['text']}" for s in segments)
    stem = f"{CMB_LEAD}\n\n{parts}\n\nWhich arrangement is correct?"
    qid = B.add(micro=micro, level=level, stem=stem, correct=texts[0],
                wrongs=[(texts[i + 1], wrongs[i][1]) for i in range(3)],
                steps=steps, formula=formula, trap=trap, kind="conceptual", ref=REF, tier=_tier(band, level))
    _tag(band, family=f"SW-CMB-{family}")
    SEQUENCE_PLAN[qid] = {
        "segments": segments,
        "order_by_text": {texts[k]: [label_of[ci] for ci in orders[k]] for k in range(4)},
        "accepted": [[label_of[ci] for ci in key_order]] + [[label_of[ci] for ci in a] for a in alts],
        "family": family,
        "first_chunk": chunks[0],
    }
    if alts:
        ALT_ADDED.append(qid)
    return qid


# 3 chunks [A, connector, B] in key order: the standard foundation distractors.
def b1_wrongs(rev, fronted, stranded):
    return [((2, 1, 0), rev), ((1, 0, 2), fronted), ((0, 2, 1), stranded)]


def _strand(conn):
    return f"leaves '{conn}' stranded at the end, with no clause to introduce"


COMBINE = [
    # ── Connector-based completion · band 1 (foundation) ──
    (CBC, 1, "L1", "although", ["the match went ahead", "although", "it had rained all afternoon"],
     b1_wrongs("makes the rain the surprise, but the surprise is that the match went ahead",
               "puts 'although' on the match, so the contrast runs backwards", _strand("although")),
     ["'although' introduces the fact that makes the main clause surprising.",
      "Rain would normally stop a match, so the rain goes after 'although': 'The match went ahead although it had rained all afternoon.'"],
     "main clause + although + the contrasting fact", "Attaching the concession word to the outcome instead of the obstacle."),
    (CBC, 1, "L1", "because", ["the schools stayed shut", "because", "the roads were flooded"],
     b1_wrongs("turns the effect into the cause: closed schools do not flood roads",
               "fronts 'because' on the effect, so the cause and effect swap", _strand("because")),
     ["'because' introduces the cause.", "Flooded roads caused the closure: 'The schools stayed shut because the roads were flooded.'"],
     "effect + because + cause", "Putting 'because' before the result instead of the reason."),
    (CBC, 1, "L1", "unless", ["the library will close at six", "unless", "the exam schedule is extended"],
     b1_wrongs("turns the condition into the result and puts 'will' after 'unless'",
               "fronts 'unless' on the result clause, so 'will' sits in the condition", _strand("unless")),
     ["'unless' (= if not) introduces the condition, in the present tense.",
      "The closing time depends on the schedule: 'The library will close at six unless the exam schedule is extended.'"],
     "result (will) + unless + condition (present)", "Using 'will' inside an 'unless' clause."),
    (CBC, 1, "L1", "so-that", ["she left home early", "so that", "she could catch the first bus"],
     b1_wrongs("makes catching the bus the reason for leaving early backwards",
               "fronts 'so that' on the action, so the purpose clause has no main clause", _strand("so that")),
     ["'so that' introduces the purpose of the action.", "She left early for a purpose: 'She left home early so that she could catch the first bus.'"],
     "action + so that + purpose (could/would)", "Placing the purpose before the action it explains."),
    (CBC, 1, "L1", "until", ["the counter stays open", "until", "the last token is served"],
     b1_wrongs("makes serving the last token last only while the counter stays open, which reverses the time limit",
               "fronts 'until' on the wrong clause, so the time limit attaches to the counter", _strand("until")),
     ["'until' introduces the point at which the main action stops.",
      "The counter closes once the last token is served: 'The counter stays open until the last token is served.'"],
     "continuing action + until + end point", "Treating 'until' as a cause rather than a time limit."),
    (CBC, 1, "L2", "which", ["the council repaired the old footbridge", ", which", "had been closed for a year"],
     [((2, 1, 0), "starts with a verb phrase that has no subject, and 'which' has no noun before it"),
      ((0, 2, 1), _strand("which")),
      ((2, 0, 1), "runs two clauses together with no link and leaves 'which' stranded at the end")],
     ["', which' begins a clause that describes the noun just before it.",
      "The footbridge had been closed: 'The council repaired the old footbridge, which had been closed for a year.'"],
     "noun + , which + description", "Separating 'which' from the noun it describes."),
    (CBC, 1, "L1", "who", ["we thanked the nurse", "who", "had stayed with the patient all night"],
     b1_wrongs("starts with a verb phrase that has no subject, and 'who' has no person before it",
               "starts with 'who', so it reads as a broken question", _strand("who")),
     ["'who' begins a clause that describes the person just before it.",
      "The nurse stayed all night: 'We thanked the nurse who had stayed with the patient all night.'"],
     "person + who + description", "Leaving 'who' without the person it refers to."),
    (CBC, 1, "L1", "despite", ["the flight landed on time", "despite", "the strong headwinds"],
     b1_wrongs("starts with a noun phrase and puts 'despite' before a full clause",
               "puts 'despite' before a full clause; 'despite' takes a noun phrase", _strand("despite")),
     ["'despite' is followed by a noun phrase, never by a full clause.",
      "The headwinds were the obstacle: 'The flight landed on time despite the strong headwinds.'"],
     "clause + despite + noun phrase", "Following 'despite' with a full clause ('despite the flight landed')."),
    (CBC, 1, "L1", "since", ["the meeting was postponed", "since", "the chairperson was unwell"],
     b1_wrongs("turns the effect into the cause: postponing a meeting does not make someone unwell",
               "fronts 'since' on the effect, so cause and effect swap", _strand("since")),
     ["Here 'since' means 'because' and introduces the reason.",
      "Illness caused the postponement: 'The meeting was postponed since the chairperson was unwell.'"],
     "effect + since (= because) + reason", "Reading 'since' as a time word when it gives a reason."),
    (CBC, 1, "L2", "as-soon-as", ["the results will be published", "as soon as", "the evaluation is complete"],
     b1_wrongs("puts 'will' inside the time clause and reverses which event comes first",
               "fronts 'as soon as' on the clause with 'will', which a time clause cannot take", _strand("as soon as")),
     ["'as soon as' introduces the earlier event, in the present tense even for the future.",
      "Evaluation comes first: 'The results will be published as soon as the evaluation is complete.'"],
     "future result + as soon as + present-tense event", "Using 'will' after 'as soon as'."),
    (CBC, 1, "L2", "provided-that", ["you may join the course", "provided that", "you clear the entrance test"],
     b1_wrongs("makes joining the course the condition for clearing the test, which reverses the requirement",
               "fronts 'provided that' on the permission instead of the condition", _strand("provided that")),
     ["'provided that' introduces the condition that must be met.",
      "Clearing the test is the condition: 'You may join the course provided that you clear the entrance test.'"],
     "permission + provided that + condition", "Attaching the condition marker to the permission."),
    (CBC, 1, "L1", "even-though", ["he kept working", "even though", "he was exhausted"],
     b1_wrongs("makes working the obstacle to being exhausted, which is not a contrast",
               "fronts 'even though' on the working, so the contrast runs backwards", _strand("even though")),
     ["'even though' introduces the fact that would normally stop the main action.",
      "Exhaustion would stop work: 'He kept working even though he was exhausted.'"],
     "main clause + even though + obstacle", "Putting the concession on the outcome."),
    (CBC, 1, "L1", "because", ["the train was cancelled", "because", "a section of the track had been damaged"],
     b1_wrongs("turns the effect into the cause: a cancellation does not damage a track",
               "fronts 'because' on the cancellation, so cause and effect swap", _strand("because")),
     ["'because' introduces the cause.",
      "Track damage caused the cancellation: 'The train was cancelled because a section of the track had been damaged.'"],
     "effect + because + cause", "Swapping cause and effect around 'because'."),
    (CBC, 1, "L2", "so-that", ["the bank extended its hours", "so that", "farmers could deposit their crop payments"],
     b1_wrongs("makes the farmers' deposits the purpose of the extension backwards",
               "fronts 'so that' on the extension, leaving the purpose clause with no main clause", _strand("so that")),
     ["'so that' introduces the purpose.",
      "Longer hours served the farmers: 'The bank extended its hours so that farmers could deposit their crop payments.'"],
     "action + so that + purpose", "Putting the purpose before the action."),
    (CBC, 1, "L1", "unless", ["the shipment will be returned", "unless", "the invoice is paid within a week"],
     b1_wrongs("turns the condition into the result and puts 'will' after 'unless'",
               "fronts 'unless' on the clause with 'will', which a condition cannot take", _strand("unless")),
     ["'unless' (= if not) introduces the condition, in the present tense.",
      "Payment decides the return: 'The shipment will be returned unless the invoice is paid within a week.'"],
     "result (will) + unless + condition (present)", "Using 'will' inside the 'unless' clause."),
    (CBC, 1, "L2", "however", ["the factory met its output target", "; however,", "its costs rose sharply"],
     [((2, 1, 0), "puts 'its' before the noun it refers to, so 'its costs' has nothing to point back to"),
      ((0, 2, 1), _strand("however")),
      ((2, 0, 1), "runs two sentences together with no link and leaves 'however' stranded at the end")],
     ["'; however,' joins two complete sentences that contrast.",
      "'its' must follow 'the factory': 'The factory met its output target; however, its costs rose sharply.'"],
     "sentence 1 ; however, sentence 2", "Using a pronoun before the noun it refers to."),
    # ── Connector-based completion · band 2 (officer) ──
    (CBC, 2, "L2", "because", ["the auditors", "flagged the payment", "because", "no invoice had been attached"],
     [((3, 2, 0, 1), "turns the effect into the cause: flagging a payment does not remove an invoice"),
      ((2, 0, 1, 3), "fronts 'because' on the auditors' action, so cause and effect swap"),
      ((1, 0, 2, 3), "puts the verb phrase before its subject")],
     ["'because' introduces the cause.", "The missing invoice caused the flag: 'The auditors flagged the payment because no invoice had been attached.'"],
     "effect + because + cause", "Swapping cause and effect around 'because'."),
    (CBC, 2, "L2", "although", ["the company", "kept its prices unchanged", "although", "raw-material costs had risen"],
     [((3, 2, 0, 1), "makes the rise in costs the surprise, but the surprise is that prices stayed the same"),
      ((2, 0, 1, 3), "fronts 'although' on the price decision, so the contrast runs backwards"),
      ((0, 3, 2, 1), "puts the cost clause straight after 'the company', leaving 'kept its prices unchanged' with no subject")],
     ["'although' introduces the fact that makes the main clause surprising.",
      "Rising costs would push prices up: 'The company kept its prices unchanged although raw-material costs had risen.'"],
     "main clause + although + contrasting fact", "Attaching the concession word to the outcome."),
    (CBC, 2, "L2", "unless", ["the permit", "will lapse", "unless", "it is renewed by March"],
     [((3, 2, 0, 1), "puts 'it' before 'the permit' and 'will' inside the condition"),
      ((2, 0, 1, 3), "fronts 'unless' on the clause with 'will', which a condition cannot take"),
      ((1, 0, 2, 3), "puts the verb before its subject")],
     ["'unless' introduces the condition in the present tense; 'it' must follow 'the permit'.",
      "'The permit will lapse unless it is renewed by March.'"],
     "result (will) + unless + condition (present)", "Using 'will' in the 'unless' clause."),
    (CBC, 2, "L3", "whereas", ["the older plant", "runs on coal", ", whereas", "the newer one uses solar power"],
     [((3, 2, 0, 1), "puts 'the newer one' before 'plant', so 'one' has no noun to stand for"),
      ((0, 2, 3, 1), "splits the subject from its verb with the whole contrast clause"),
      ((1, 0, 2, 3), "puts the verb phrase before its subject")],
     ["', whereas' sets two facts side by side; 'one' stands for a noun already mentioned.",
      "'one' needs 'plant' first: 'The older plant runs on coal, whereas the newer one uses solar power.'"],
     "fact 1 , whereas fact 2 (with 'one' pointing back)", "Using 'one' before the noun it replaces."),
    (CBC, 2, "L2", "so-that", ["the hospital", "added a night shift", "so that", "patients would not wait till morning"],
     [((3, 2, 0, 1), "makes the patients' waiting the purpose of the shift backwards"),
      ((2, 0, 1, 3), "fronts 'so that' on the hospital's action, so the purpose has no main clause"),
      ((1, 0, 2, 3), "puts the verb phrase before its subject")],
     ["'so that' introduces the purpose of the action.",
      "'The hospital added a night shift so that patients would not wait till morning.'"],
     "action + so that + purpose", "Putting the purpose before the action."),
    (CBC, 2, "L3", "which", ["the panel", "rejected the proposal", ", which", "had been drafted in haste"],
     [((0, 2, 3, 1), "attaches the description to the panel, saying the panel was drafted in haste"),
      ((3, 2, 0, 1), "starts with a verb phrase that has no subject"),
      ((1, 0, 2, 3), "puts the verb phrase before its subject")],
     ["', which' describes the noun just before it.",
      "It was the proposal that was drafted in haste: 'The panel rejected the proposal, which had been drafted in haste.'"],
     "noun + , which + description of that noun", "Attaching 'which' to the wrong noun."),
    (CBC, 2, "L2", "who", ["we wrote to the supplier", "who", "had promised", "delivery by Friday"],
     [((0, 2, 3, 1), "leaves 'who' stranded at the end"),
      ((1, 0, 2, 3), "starts with 'who', so it reads as a broken question"),
      ((2, 3, 1, 0), "starts with a verb that has no subject")],
     ["'who' describes the person just before it.", "'We wrote to the supplier who had promised delivery by Friday.'"],
     "person + who + description", "Separating 'who' from its noun."),
    (CBC, 2, "L2", "despite", ["the flight", "landed on time", "despite", "the strong crosswinds"],
     [((2, 0, 1, 3), "puts 'despite' before a full clause; 'despite' takes a noun phrase"),
      ((3, 2, 0, 1), "starts with a noun phrase that has no verb and puts 'despite' before a clause"),
      ((1, 0, 2, 3), "puts the verb phrase before its subject")],
     ["'despite' takes a noun phrase, never a full clause.", "'The flight landed on time despite the strong crosswinds.'"],
     "clause + despite + noun phrase", "Following 'despite' with a full clause."),
    (CBC, 2, "L2", "since", ["the hearing", "was adjourned", "since", "the judge was on leave"],
     [((3, 2, 0, 1), "turns the effect into the cause: an adjournment does not send a judge on leave"),
      ((2, 0, 1, 3), "fronts 'since' on the adjournment, so cause and effect swap"),
      ((1, 0, 2, 3), "puts the verb before its subject")],
     ["Here 'since' means 'because' and introduces the reason.", "'The hearing was adjourned since the judge was on leave.'"],
     "effect + since (= because) + reason", "Swapping reason and result."),
    (CBC, 2, "L3", "provided-that", ["the loan", "will be sanctioned", "provided that", "the collateral is registered"],
     [((3, 2, 0, 1), "makes sanction the condition for registration and puts 'will' in the condition"),
      ((2, 0, 1, 3), "fronts 'provided that' on the clause with 'will', which a condition cannot take"),
      ((1, 0, 2, 3), "puts the verb before its subject")],
     ["'provided that' introduces the condition, in the present tense.",
      "'The loan will be sanctioned provided that the collateral is registered.'"],
     "result (will) + provided that + condition (present)", "Attaching the condition to the result."),
    (CBC, 2, "L2", "even-though", ["the shop", "stayed open", "even though", "the street was flooded"],
     [((3, 2, 0, 1), "makes the open shop the obstacle to the flood, which is not a contrast"),
      ((2, 0, 1, 3), "fronts 'even though' on the shop, so the contrast runs backwards"),
      ((1, 0, 2, 3), "puts the verb before its subject")],
     ["'even though' introduces the obstacle.", "A flood would close a shop: 'The shop stayed open even though the street was flooded.'"],
     "main clause + even though + obstacle", "Putting the concession on the outcome."),
    (CBC, 2, "L2", "until", ["the gates", "will stay closed", "until", "the inspection is over"],
     [((3, 2, 0, 1), "puts 'will' after 'until' and turns the end point into the continuing action"),
      ((2, 0, 1, 3), "fronts 'until' on the clause with 'will', which a time clause cannot take"),
      ((1, 0, 2, 3), "puts the verb before its subject")],
     ["'until' introduces the end point, in the present tense.", "'The gates will stay closed until the inspection is over.'"],
     "continuing action (will) + until + end point (present)", "Using 'will' after 'until'."),
    (CBC, 2, "L3", "as-soon-as", ["the results", "will be posted online", "as soon as", "the board approves them"],
     [((3, 2, 0, 1), "puts 'them' before 'the results' and 'will' in the time clause"),
      ((2, 0, 1, 3), "fronts 'as soon as' on the clause with 'will', which a time clause cannot take"),
      ((1, 0, 2, 3), "puts the verb before its subject")],
     ["'as soon as' introduces the earlier event in the present tense; 'them' must follow 'the results'.",
      "'The results will be posted online as soon as the board approves them.'"],
     "future result + as soon as + present-tense event", "Using 'will' after 'as soon as'."),
    (CBC, 2, "L2", "however", ["the factory", "met its output target", "; however,", "its costs rose sharply"],
     [((3, 2, 0, 1), "puts 'its' before 'the factory', so it points back to nothing"),
      ((0, 2, 3, 1), "breaks the first sentence after its subject"),
      ((1, 0, 2, 3), "puts the verb phrase before its subject")],
     ["'; however,' joins two complete sentences that contrast.",
      "'The factory met its output target; however, its costs rose sharply.'"],
     "sentence 1 ; however, sentence 2", "Using a pronoun before its noun."),
    (CBC, 2, "L2", "therefore", ["the river", "had burst its banks", "; therefore,", "the highway was closed"],
     [((3, 2, 0, 1), "turns the result into the cause: closing a highway does not make a river flood"),
      ((0, 2, 3, 1), "breaks the first sentence after its subject"),
      ((1, 0, 2, 3), "puts the verb phrase before its subject")],
     ["'; therefore,' introduces a result.", "'The river had burst its banks; therefore, the highway was closed.'"],
     "cause ; therefore, result", "Putting 'therefore' before the cause."),
    (CBC, 2, "L2", "because", ["the tender", "was cancelled", "because", "only one bid was received"],
     [((3, 2, 0, 1), "turns the effect into the cause: a cancellation does not reduce the bids received"),
      ((2, 0, 1, 3), "fronts 'because' on the cancellation, so cause and effect swap"),
      ((1, 0, 2, 3), "puts the verb before its subject")],
     ["'because' introduces the cause.", "'The tender was cancelled because only one bid was received.'"],
     "effect + because + cause", "Swapping cause and effect."),
    # ── Connector-based completion · band 3 (officer, stretch) ──
    (CBC, 3, "L3", "although", ["the start-up", "turned a profit in its second year", "although", "its founders",
                                "had expected losses until the fourth"],
     [((3, 1, 2, 0, 4), "swaps the subjects: 'its founders' comes first with nothing for 'its' to point to"),
      ((0, 4, 2, 3, 1), "says 'the fourth' before any year is named, and makes the profit the surprise"),
      ((2, 3, 4, 1, 0), "leaves the second clause without its subject")],
     ["'although' introduces the expectation that the main clause defies; 'its' and 'the fourth' point back.",
      "'The start-up turned a profit in its second year although its founders had expected losses until the fourth.'"],
     "main clause + although + contrary expectation", "Ignoring what the pronoun and the ellipsis point back to."),
    (CBC, 3, "L3", "because", ["the regulator", "fined", "the bank", "because", "it had ignored repeated warnings"],
     [((2, 1, 0, 3, 4), "swaps the roles: the bank cannot fine the regulator"),
      ((4, 3, 0, 1, 2), "turns the fine into the cause of the ignored warnings"),
      ((0, 3, 4, 1, 2), "puts the reason between subject and verb, so 'it' now means the regulator")],
     ["'because' introduces the cause; 'it' refers to the nearest fitting noun, the bank.",
      "'The regulator fined the bank because it had ignored repeated warnings.'"],
     "effect + because + cause", "Swapping who did what around the verb."),
    (CBC, 3, "L3", "unless", ["the contract", "will be cancelled", "unless", "the vendor", "delivers the remaining units by June"],
     [((3, 1, 2, 0, 4), "swaps the subjects: a vendor is not cancelled and a contract does not deliver"),
      ((0, 4, 2, 3, 1), "makes the contract deliver and puts 'will' in the condition"),
      ((3, 4, 2, 0, 1), "turns the condition into the result and puts 'will' after 'unless'")],
     ["'unless' introduces the condition in the present tense.",
      "'The contract will be cancelled unless the vendor delivers the remaining units by June.'"],
     "result (will) + unless + condition (present)", "Using 'will' in the 'unless' clause."),
    (CBC, 3, "L3", "which", ["the bank", "launched a mobile app", ", which", "crashed", "on its first day"],
     [((0, 2, 3, 4, 1), "attaches the description to the bank, saying the bank crashed on its first day"),
      ((1, 0, 2, 3, 4), "puts the verb phrase before its subject"),
      ((0, 1, 3, 4, 2), "leaves 'which' stranded at the end")],
     ["', which' describes the noun just before it.", "It was the app that crashed: 'The bank launched a mobile app, which crashed on its first day.'"],
     "noun + , which + description of that noun", "Attaching 'which' to the subject instead of the object."),
    (CBC, 3, "L3", "so-that", ["the board", "moved the meeting online", "so that", "members abroad", "could vote"],
     [((3, 4, 2, 0, 1), "makes the members' vote the purpose of the move backwards"),
      ((2, 0, 1, 3, 4), "fronts 'so that' on the board's action, so the purpose has no main clause"),
      ((0, 1, 2, 4, 3), "puts 'could vote' before its subject")],
     ["'so that' introduces the purpose.", "'The board moved the meeting online so that members abroad could vote.'"],
     "action + so that + purpose", "Putting the purpose before the action."),
    (CBC, 3, "L3", "even-though", ["the minister", "defended the scheme", "even though", "the audit",
                                   "had found it poorly targeted"],
     [((3, 1, 2, 0, 4), "swaps the subjects: an audit cannot defend a scheme"),
      ((3, 4, 2, 0, 1), "puts 'it' before 'the scheme' and makes the defence the obstacle"),
      ((0, 4, 2, 3, 1), "makes the minister find fault and the audit defend")],
     ["'even though' introduces the obstacle; 'it' must follow 'the scheme'.",
      "'The minister defended the scheme even though the audit had found it poorly targeted.'"],
     "main clause + even though + obstacle", "Swapping who did what."),
    (CBC, 3, "L3", "whereas", ["urban households", "spend more on transport", ", whereas", "rural ones", "spend more on food"],
     [((3, 1, 2, 0, 4), "puts 'rural ones' before 'households', so 'ones' has no noun to stand for"),
      ((3, 4, 2, 0, 1), "starts with 'rural ones', so 'ones' has no noun to stand for"),
      ((0, 2, 3, 4, 1), "splits the subject from its verb with the whole contrast clause")],
     ["', whereas' sets two facts side by side; 'ones' stands for 'households', already mentioned.",
      "'Urban households spend more on transport, whereas rural ones spend more on food.'"],
     "fact 1 , whereas fact 2 (with 'ones' pointing back)", "Using 'ones' before the noun it replaces."),
    (CBC, 3, "L3", "provided-that", ["the refund", "will be processed", "provided that", "the item",
                                     "is returned unused within ten days"],
     [((3, 1, 2, 0, 4), "swaps the subjects: an item is not processed and a refund is not returned unused"),
      ((3, 4, 2, 0, 1), "turns the condition into the result and puts 'will' in the condition"),
      ((0, 4, 2, 3, 1), "makes the refund be returned unused and the item be processed")],
     ["'provided that' introduces the condition, in the present tense.",
      "'The refund will be processed provided that the item is returned unused within ten days.'"],
     "result (will) + provided that + condition (present)", "Attaching the condition to the wrong noun."),
]


def _corr_b1(pair):
    a, b = pair
    return f"opens with '{a}' before the subject, so '{a}' and '{b}' no longer join matching parts"


def _corr_split(pair):
    a, b = pair
    return f"puts '{a}' after the first element, leaving '{a} … {b}' with nothing to pair"


def _corr_misplaced_verb(pair):
    a, b = pair
    return f"puts '{a}' before the verb but '{b}' before a noun, so the two parts are not parallel"


CORRELATIVE = [
    # ── Correlative conjunctions and parallelism · band 1 (foundation) ──
    # 4 chunks [subject, corr1, element 1, corr2 + element 2]
    ("not-only", 1, "L1", ["the new portal", "not only", "cuts processing time", "but also reduces errors"]),
    ("either", 1, "L1", ["applicants must", "either", "apply online", "or visit the nearest branch"]),
    ("neither", 1, "L1", ["the reply", "neither", "answered our question", "nor explained the delay"]),
    ("both", 1, "L1", ["the course", "both", "builds speed", "and improves accuracy"]),
    ("not-only", 1, "L2", ["the scheme", "not only", "covers hospital bills", "but also pays for medicines"]),
    ("either", 1, "L2", ["you can", "either", "pay the fee in cash", "or transfer it online"]),
    ("neither", 1, "L2", ["the minister", "neither", "confirmed the report", "nor denied it"]),
    ("both", 1, "L1", ["the plan", "both", "lowers costs", "and cuts emissions"]),
    ("not-only", 1, "L2", ["the floods", "not only", "damaged the crops", "but also washed away the bridge"]),
    ("either", 1, "L2", ["the form must be", "either", "signed by the applicant", "or attested by a gazetted officer"]),
    ("neither", 1, "L1", ["the shop", "neither", "accepts cards", "nor gives credit"]),
    ("both", 1, "L2", ["the new rules", "both", "simplify filing", "and reduce penalties"]),
]

# Inverted correlatives (band 1): 4 chunks [corr1, inverted clause, corr2, clause].
INVERTED_B1 = [
    ("whether", 1, "L2", ["the outcome depends on", "whether", "the bank cuts rates", "or holds them steady"]),
    ("no-sooner", 1, "L2", ["no sooner", "had the bell rung", "than", "the students rushed out"]),
    ("hardly", 1, "L2", ["hardly", "had we reached the station", "when", "the train pulled out"]),
    ("scarcely", 1, "L2", ["scarcely", "had the meeting begun", "when", "the power failed"]),
]

# Band 2: 5 chunks [subject, verb, corr1, element 1, corr2 + element 2] — the verb-placement trap.
CORRELATIVE_B2 = [
    ("not-only", "L2", ["the audit", "covered", "not only", "the accounts", "but also the stock records"]),
    ("not-only", "L2", ["the new law", "protects", "not only", "tenants", "but also small landlords"]),
    ("not-only", "L3", ["the training", "improved", "not only", "speed", "but also accuracy"]),
    ("not-only", "L2", ["the storm", "damaged", "not only", "the harbour", "but also the fishing fleet"]),
    ("either", "L2", ["the bank", "will accept", "either", "a passport", "or a voter ID card"]),
    ("either", "L2", ["candidates", "may write in", "either", "Hindi", "or English"]),
    ("either", "L3", ["the hearing", "will be held", "either", "on Monday", "or on Thursday"]),
    ("either", "L3", ["the committee", "can approve", "either", "the original design", "or the revised one"]),
    ("neither", "L2", ["the report", "blamed", "neither", "the staff", "nor the software"]),
    ("neither", "L2", ["the inspector", "found", "neither", "the ledger", "nor the receipts"]),
    ("neither", "L3", ["the tenant", "paid", "neither", "the rent", "nor the deposit"]),
    ("neither", "L3", ["the scheme", "reached", "neither", "the poorest villages", "nor the tribal hamlets"]),
    ("both", "L2", ["the fund", "supports", "both", "farmers", "and fishermen"]),
    ("both", "L2", ["the survey", "covered", "both", "urban wards", "and rural blocks"]),
    ("both", "L3", ["the course", "teaches", "both", "grammar", "and composition"]),
    ("both", "L2", ["the clinic", "treats", "both", "children", "and adults"]),
]

# Band 3: 5 chunks [subject, verb/modal, corr1, clause-length element 1, corr2 + element 2].
CORRELATIVE_B3 = [
    ("both", ["the inquiry", "will examine", "both", "how the funds were spent", "and who approved the payments"]),
    ("either", ["the board", "must", "either", "raise fresh capital", "or sell the loss-making unit"]),
    ("neither", ["the policy", "has", "neither", "reduced the deficit", "nor improved growth"]),
    ("not-only", ["the merger", "will affect", "not only", "the employees of both banks", "but also their millions of customers"]),
    ("both", ["the job", "involves", "both", "drafting reports", "and presenting them to the board"]),
    ("either", ["the auditors", "will", "either", "sign off the accounts", "or qualify their opinion"]),
    ("neither", ["the new rules", "will", "neither", "raise costs", "nor delay approvals"]),
    ("not-only", ["the drought", "has hurt", "not only", "the farmers of the region", "but also the traders who buy from them"]),
]

# Correlative items list no alternative order: the pair is fixed by the
# parallelism rule (the word after each half must match), and the inverted
# forms (no sooner / hardly / scarcely) must open the sentence. A variant such
# as "Either you can pay … or transfer …" is the distractor the item tests.
PAIR = {"not-only": ("not only", "but also"), "either": ("either", "or"), "neither": ("neither", "nor"),
        "both": ("both", "and"), "whether": ("whether", "or"), "no-sooner": ("no sooner", "than"),
        "hardly": ("hardly", "when"), "scarcely": ("scarcely", "when")}


def _corr_steps(fam, key_sentence):
    a, b = PAIR[fam]
    return [f"'{a} … {b}' must join two parts of the same kind: the word after '{a}' and the word after '{b}' match.",
            f"'{key_sentence}'"]


def add_correlatives():
    for fam, band, level, ch in CORRELATIVE:
        pair = PAIR[fam]
        combine(CCP, band, level, fam, ch,
                [((1, 0, 2, 3), _corr_b1(pair)), ((0, 2, 1, 3), _corr_split(pair)),
                 ((0, 3, 1, 2), f"puts '{pair[1]}' before '{pair[0]}', reversing the pair")],
                _corr_steps(fam, render(ch)), f"{pair[0]} + X … {pair[1]} + X (X = same kind of phrase)",
                f"Placing '{pair[0]}' where the two parts after it are not parallel.")
    for fam, band, level, ch in INVERTED_B1:
        pair = PAIR[fam]
        if fam == "whether":
            wr = [((1, 0, 2, 3), "puts 'whether' before the main clause, so the sentence has no main verb"),
                  ((0, 2, 1, 3), "splits 'whether' from the first choice"),
                  ((0, 3, 1, 2), "puts 'or' before 'whether', reversing the pair")]
            formula = "depends on + whether + clause + or + matching verb phrase"
            trap = "Breaking the 'whether … or' pair apart."
        else:
            first = ((2, 3, 0, 1), f"puts '{pair[1]}' first and '{pair[0]}' after the second event")
            if fam in ("hardly", "scarcely"):
                # (2,3,0,1) would read 'When X, hardly had Y' — a fronted time clause, arguably
                # defensible; use an order that is plainly wrong instead.
                first = ((1, 0, 2, 3), f"puts the inverted clause before '{pair[0]}', which must open it")
            wr = [first,
                  ((3, 0, 1, 2), f"opens with the second event and leaves '{pair[1]}' stranded at the end"),
                  ((0, 3, 2, 1), f"puts the plain clause after '{pair[0]}' and the inverted one after '{pair[1]}'")]
            formula = f"{pair[0]} + had + subject + past participle … {pair[1]} + simple past"
            trap = "Using 'than' with 'hardly/scarcely' or 'when' with 'no sooner', or dropping the inversion."
        combine(CCP, band, level, fam, ch, wr, _corr_steps(fam, render(ch)), formula, trap)
    for fam, level, ch in CORRELATIVE_B2:
        pair = PAIR[fam]
        combine(CCP, 2, level, fam, ch,
                [((0, 2, 1, 3, 4), _corr_misplaced_verb(pair)),
                 ((2, 0, 1, 3, 4), _corr_b1(pair)),
                 ((0, 1, 3, 2, 4), _corr_split(pair))],
                _corr_steps(fam, render(ch)), f"subject + verb + {pair[0]} + noun … {pair[1]} + noun",
                f"Putting '{pair[0]}' before the verb when '{pair[1]}' is followed by a noun.")
    for fam, ch in CORRELATIVE_B3:
        pair = PAIR[fam]
        combine(CCP, 3, "L3", fam, ch,
                [((0, 2, 1, 3, 4), f"puts '{pair[0]}' before '{ch[1]}', so '{pair[0]}' and '{pair[1]}' no longer frame matching parts"),
                 ((2, 0, 1, 3, 4), _corr_b1(pair)),
                 ((0, 1, 3, 2, 4), _corr_split(pair))],
                _corr_steps(fam, render(ch)), f"subject + verb + {pair[0]} + X … {pair[1]} + X (X = same kind of phrase)",
                f"Placing '{pair[0]}' before the shared verb or auxiliary instead of directly before the first choice.")


# ═══════════════════════════════ build ═══════════════════════════════

def add_all():
    for micro, band, level, sentence, key, wrongs, note, why, trap in PRECISE_WORD:
        pw(micro, band, level, sentence, key, wrongs, note, why, trap)
    for micro, band, level, fam, chunks, wrongs, steps, formula, trap in COMBINE:
        combine(micro, band, level, fam, chunks, wrongs, steps, formula, trap)
    add_correlatives()


def _attach_sequence_records():
    """After reglib fixes option positions: one signed record per Combine item."""
    for q in B.Q:
        plan = SEQUENCE_PLAN.get(q["id"])
        if plan is None:
            continue
        orders = {str(i): plan["order_by_text"][o["text"]] for i, o in enumerate(q["options"])}
        correct = next(i for i, o in enumerate(q["options"]) if o["is_correct"])
        q["metadata"][SEQ.METADATA_KEY] = SEQ.build_authored_record(
            corpus_id=q["id"], segments=plan["segments"], order=orders[str(correct)],
            option_orders=orders, correct_option_index=correct, lead=CMB_LEAD,
            accepted_orders=plan["accepted"],
        )


def length_cue(q):
    texts = [o["text"] for o in q["options"]]
    c = next(len(o["text"]) for o in q["options"] if o["is_correct"])
    L = sorted(len(t) for t in texts)
    return int(L[-1] >= 25 and c == L[-1] and c > 1.15 * L[-2])


def gates():
    Q = B.Q
    bad = []
    for slug in B.cat:
        mine = [q for q in Q if q["microtopic_slug"] == slug]
        quota = PW_QUOTA if slug in (SWF, FBR) else CMB_QUOTA
        bands = Counter(q["metadata"]["band"] for q in mine)
        if any(bands[b] != quota[b] for b in quota):
            bad.append((slug, dict(bands)))
    if bad:
        for x in bad:
            print("QUOTA MISMATCH:", x)
        raise SystemExit(1)
    for q in Q:
        tier, levels = BANDS[q["metadata"]["band"]]
        assert q["exam_tier"] == tier and q["rubric_level"] in levels, q["id"]
        assert (q["metadata"].get("stretch") is True) == (q["metadata"]["band"] == 3), q["id"]
    stems = Counter(q["stem"] for q in Q)
    assert max(stems.values()) == 1, [s for s, c in stems.items() if c > 1][:2]


def main():
    add_all()
    gates()
    orig = B._finalise

    def _finalise():
        orig()
        _attach_sequence_records()

    B._finalise = _finalise
    B.write()
    Q = B.Q
    cue = [q["id"] for q in Q if length_cue(q)]
    print(f"length-cue: {len(cue)}" + (f" {cue}" if cue else ""))
    if cue:
        raise SystemExit(1)
    seq = [q for q in Q if SEQ.METADATA_KEY in q["metadata"]]
    invalid = [q["id"] for q in seq if not SEQ.validate_authored_record(q["metadata"][SEQ.METADATA_KEY], q["id"])]
    print(f"sequence records: {len(seq)} · invalid {len(invalid)}" + (f" {invalid}" if invalid else ""))
    if invalid:
        raise SystemExit(1)
    # SW2F-d: no option other than the key names an accepted order.
    second_key = [
        q["id"] for q in seq
        for rec in [q["metadata"][SEQ.METADATA_KEY]]
        if any(k != str(rec["correct_option_index"]) and o in rec["accepted_orders"]
               for k, o in rec["option_orders"].items())
    ]
    # Completeness: a connector that can front lists its fronted order, or is excused.
    incomplete = [
        q["id"] for q in seq
        for plan in [SEQUENCE_PLAN[q["id"]]]
        if plan["family"] in MUST_FRONT and (plan["family"], plan["first_chunk"]) not in NO_FRONT_ITEM
        and len(plan["accepted"]) < 2
    ]
    print(f"SW2F-d option-is-accepted: {len(second_key)} · fronting incomplete: {len(incomplete)}"
          + (f" {second_key + incomplete}" if second_key or incomplete else ""))
    if second_key or incomplete:
        raise SystemExit(1)
    print(f"gained an accepted alternative: {len(ALT_ADDED)} {sorted(ALT_ADDED)}")
    kp = Counter(q["correct_label"] for q in Q)
    assert max(kp.values()) <= 0.30 * len(Q), f"key positions unbalanced: {dict(kp)}"
    by = Counter((q["microtopic_name"], q["metadata"]["band"]) for q in Q)
    print("microtopic × band:", {f"{m} · b{b}": n for (m, b), n in sorted(by.items())})
    print(f"keys {dict(sorted(kp.items()))} · families {len({q['metadata']['variant_family'] for q in Q})}")


if __name__ == "__main__":
    main()
