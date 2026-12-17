"""QRE-CORPUS · ENG-RULES · practice items linked to the CNT-ENG-1 rule cards.

Every item tests one rule and names it in `source_note = {card_code, section_key}`; the section
key is the rule id in workbench/drafts/notes/english-language/notes/<card_code>.json. The link
script (scripts/link_topic_note_questions.py) turns that, once imported, into a pending
content_card_links row. 3-5 items per rule section, at least one foundation and one officer.
Formats: error spotting (exactly one wrong segment, or 'No error' when keyed), fill-in, and
sentence improvement. All sentences are original.

Run (after the notes build): python3 builders/build_QRE-ENG-RULES.py
"""
import os as _os, sys, random, json, csv
from collections import Counter
_REG = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path.insert(0, _REG)
from reglib import Batch

_REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_REG)))
NOTES = _os.path.join(_REPO, "workbench", "drafts", "notes", "english-language")
L = "ABCD"
F, O = "foundation", "officer"

# card_code -> microtopic slug (CE1-b)
ART, QNT, PRP = "eng-rule-articles", "eng-rule-quantifiers", "eng-rule-prepositions"
MICRO = {
    ART: "eng-preposition-and-article-errors-000b76d8",
    QNT: "eng-quantifiers-few-little-much-many-some-any-2a529c84",
    PRP: "eng-preposition-and-phrasal-completion-5c07ccb9",
}
CARD = {"art": ART, "qnt": QNT, "prp": PRP}

# The rule cards: section keys per note (the link target) and each rule's one-liner.
SECTIONS = {}
for card in MICRO:
    with open(_os.path.join(NOTES, "notes", f"{card}.json"), encoding="utf-8") as f:
        SECTIONS[card] = [s["key"] for s in json.load(f)["sections"]]
RULE = {}
with open(_os.path.join(NOTES, "rule_keys.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        RULE[(r["card_code"], r["section_key"])] = r["rule_one_line"]


class EBatch(Batch):
    """Error-spotting items keep segment order (option letters match the marks in the stem);
    every other item is key-balanced by reglib-style shuffling (as QRE-ENG-B)."""
    def _finalise(self):
        free = [q for q in self.Q if "_seq" not in q]
        n = len(free)
        pos = ([0, 1, 2, 3] * (n // 4 + 1))[:n]
        random.Random(self.batch + "-keys").shuffle(pos)
        pmap = {q["id"]: p for q, p in zip(free, pos)}
        for q in self.Q:
            if "_seq" in q:
                seq = q.pop("_seq"); q.pop("_wrongs"); q.pop("_correct")
                opts = [{"text": t, "is_correct": c, "error": e} for t, c, e in seq]
                p = [i for i, o in enumerate(opts) if o["is_correct"]][0]
            else:
                p = pmap[q["id"]]
                wrong = list(q.pop("_wrongs")); random.Random(q["id"]).shuffle(wrong)
                c = q.pop("_correct")
                opts = [{"text": t, "is_correct": False, "error": e} for t, e in wrong]
                opts.insert(p, {"text": c, "is_correct": True, "error": None})
            for i, o in enumerate(opts): o["label"] = L[i]
            q["options"] = opts
            q["correct_label"] = L[p]


B = EBatch("QRE-ENG-RULES", "english-language", "ENR", list_file=_os.path.join(_REG, "lists", "ENG-RULES.tsv"))
REF = "Original sentence(s); rule card {card} § {sk}. Standard British usage per Indian competitive-exam conventions."
ES_LEAD = ("Read the sentence and find the part that contains a grammatical or usage error. "
           "If there is no error, choose (D) 'No error'.")
SI_LEAD = ("Choose the alternative that best replaces the part in bold. "
           "If no improvement is needed, choose 'No improvement'.")
NI = "No improvement"


def _add(sk, tier, level, stem, correct, wrongs, steps, trap):
    card = CARD[sk.split("-")[0]]
    assert sk in SECTIONS[card][:-1], (card, sk)
    qid = B.add(micro=MICRO[card], level=level, stem=stem, correct=correct, wrongs=wrongs,
                steps=steps if isinstance(steps, list) else [steps], formula=RULE[(card, sk)],
                trap=trap, kind="conceptual", tier=tier, ref=REF.format(card=card, sk=sk))
    B.Q[-1]["source_note"] = {"card_code": card, "section_key": sk}
    return qid


def es(sk, tier, level, segs, err, fix, why, trap, bait=None):
    """Error spotting: segs = 3 parts -> (A)(B)(C) + (D) No error; err = 0..2 or None."""
    assert len(segs) == 3 and (err is None or err in (0, 1, 2))
    stem = ES_LEAD + "\n\n" + " ".join(f"({L[i]}) {s}" for i, s in enumerate(segs)) + " (D) No error"
    bait = bait or {}
    seq = [(f"({L[i]}) {segs[i]}", err == i, None if err == i else bait.get(i, "this part is correct as written"))
           for i in range(3)]
    seq.append(("(D) No error", err is None, None if err is None else f"misses the error in part ({L[err]})"))
    corr = [t for t, c, e in seq if c][0]
    steps = [why, ("Corrected: " if err is not None else "The sentence is correct as written: ") + fix]
    qid = _add(sk, tier, level, stem, corr, [(t, e) for t, c, e in seq if not c], steps, trap)
    B.Q[-1]["_seq"] = seq
    return qid


def fb(sk, tier, level, sentence, correct, wrongs, why, trap):
    lead = "Fill in the blanks:" if sentence.count("___") > 1 else "Fill in the blank:"
    return _add(sk, tier, level, f"{lead}\n\n'{sentence}'", correct, wrongs, why, trap)


def si(sk, tier, level, sentence, correct, wrongs, why, trap):
    return _add(sk, tier, level, SI_LEAD + "\n\n" + sentence, correct, wrongs, why, trap)


NA = "no article"

# ══ Articles ═════════════════════════════════════════════════════════════════
es("art-a-an-sound", F, "L1", ["It proved to be an useful exercise", "for the new recruits who joined", "the branch last month."], 0,
   "It proved to be a useful exercise for the new recruits who joined the branch last month.",
   "'Useful' begins with the consonant sound 'you', so it takes a.",
   "The letter u looks like a vowel; the sound decides.")
fb("art-a-an-sound", F, "L1", "The plant manager took ___ hour to inspect the boiler.", "an",
   [("a", "'hour' begins with a vowel sound; the h is silent"),
    (NA, "a singular countable noun needs an article here"),
    ("either a or an", "only one article fits the vowel sound of 'hour'")],
   "The h in 'hour' is silent, so the word begins with a vowel sound and takes an.",
   "Judging by the written h instead of the spoken sound.")
es("art-a-an-sound", O, "L2", ["After the audit,", "the board appointed her", "as a honorary adviser."], 2,
   "After the audit, the board appointed her as an honorary adviser.",
   "The h in 'honorary' is silent; the word begins with a vowel sound, so it takes an.",
   "Readers sound out the h as in 'honey'.")
fb("art-a-an-sound", O, "L3", "He was ___ MLA for two terms before he became ___ union minister.", "an, a",
   [("a, a", "'MLA' is read 'em-el-ay' and begins with a vowel sound"),
    ("an, an", "'union' begins with the consonant sound 'you'"),
    ("a, an", "both articles are reversed")],
   ["'MLA' is read letter by letter; 'em' begins with a vowel sound, so an MLA.",
    "'Union' begins with the sound 'you', a consonant sound, so a union minister."],
   "Going by the letters M and u instead of how they are said.")

fb("art-the-identified", F, "L1", "The farmers waited for ___ sun to come out before spreading the grain.", "the",
   [("a", "there is only one sun, so it is already identified"),
    ("an", "an goes before a vowel sound and does not fit a unique noun"),
    (NA, "a unique noun such as sun needs the")],
   "The sun is unique, so it takes the.", "Treating 'sun' like any first-mention noun.")
es("art-the-identified", F, "L2", ["I ordered a laptop and a printer", "from the same online store, but", "a printer arrived damaged."], 2,
   "I ordered a laptop and a printer from the same online store, but the printer arrived damaged.",
   "The printer is mentioned a second time, so the reader knows which one: the printer.",
   "The first clause uses a correctly, which makes the second a look consistent.")
si("art-the-identified", O, "L2", "**File that you sent on Monday** has not reached the registry.",
   "The file that you sent on Monday",
   [("A file that you sent on Monday", "the clause identifies one particular file, so a does not fit"),
    ("Files that you sent on Monday", "changes the number; 'has' needs a singular subject"),
    (NI, "a singular countable noun cannot stand without an article")],
   "The clause 'that you sent on Monday' makes the file specific, so it takes the.",
   "Missing that a defining clause after the noun calls for the.")
es("art-the-identified", O, "L3", ["According to the report,", "the earth will be closest to", "a moon on Thursday."], 2,
   "According to the report, the earth will be closest to the moon on Thursday.",
   "Earth has one moon; a unique noun takes the.",
   "'A full moon' is correct, which makes 'a moon' look possible here.")

fb("art-the-superlative", F, "L1", "Rani was ___ first woman in her village to open a bank account.", "the",
   [("a", "an ordinal singles out one, so it takes the"),
    ("an", "an is for vowel sounds and does not mark an ordinal"),
    (NA, "an ordinal needs the before it")],
   "'First' is an ordinal; it singles out one woman, so it takes the.",
   "Dropping the article because a name (Rani) begins the sentence.")
es("art-the-superlative", F, "L2", ["This is most reliable estimate", "of the rabi harvest that", "the survey team has made so far."], 0,
   "This is the most reliable estimate of the rabi harvest that the survey team has made so far.",
   "'Most reliable' is a superlative and needs the.", "Short segments make the gap easy to miss.")
es("art-the-superlative", O, "L2", ["The most of the members", "voted in favour", "of the amended bye-laws."], 0,
   "Most of the members voted in favour of the amended bye-laws.",
   "'Most' here means 'the majority of' and takes no article.",
   "Superlatives take the, so 'the most' looks right.")
si("art-the-superlative", O, "L3", "He is **only auditor who** raised an objection to the valuation.",
   "the only auditor who",
   [("an only auditor who", "'only' meaning sole takes the"),
    ("only an auditor who", "changes the meaning to 'merely an auditor'"),
    (NI, "'only' before a singular noun needs the")],
   "'Only' singles out one auditor, so it takes the.",
   "'Only an auditor' is grammatical but changes the meaning.")

fb("art-geography", F, "L1", "Kolkata stands on the banks of ___ Hooghly.", "the",
   [("a", "a river name is unique"), ("an", "an never marks a river name"),
    (NA, "river names take the")],
   "Rivers take the: the Hooghly.", "Treating a river name like a city name.")
es("art-geography", F, "L2", ["Tourists flock to the Lake Pichola", "every winter to enjoy", "the sunset boat rides for which Udaipur is known."], 0,
   "Tourists flock to Lake Pichola every winter to enjoy the sunset boat rides for which Udaipur is known.",
   "'Lake' + name is a single lake and takes no article.",
   "Rivers take the, so learners add it to lakes too.")
es("art-geography", O, "L2", ["The team surveyed glaciers", "in Himalayas before", "returning to Dehradun."], 1,
   "The team surveyed glaciers in the Himalayas before returning to Dehradun.",
   "A mountain range takes the: the Himalayas.", "A single peak takes none, which makes the bare form look possible.")
fb("art-geography", O, "L3", "___ Brahmaputra enters India through ___ Arunachal Pradesh.", "the, no article",
   [("the, the", "a state name takes no article"),
    ("no article, no article", "river names take the"),
    ("no article, the", "both choices are reversed")],
   ["The Brahmaputra is a river, so it takes the.", "Arunachal Pradesh is a state, so it takes no article."],
   "Carrying the article over from the river to the state.")

fb("art-newspapers-instruments", F, "L1", "My grandfather has played ___ shehnai at temple festivals for forty years.", "the",
   [("a", "playing an instrument takes the"), ("an", "an does not fit; the instrument is being played"),
    (NA, "a musical instrument you play takes the")],
   "Playing a musical instrument: play the shehnai.", "Treating an instrument like a game.")
es("art-newspapers-instruments", F, "L2", ["Our team practises", "the cricket every evening", "on the college ground."], 1,
   "Our team practises cricket every evening on the college ground.",
   "Games and sports take no article.", "Instruments take the, so games get it by analogy.")
es("art-newspapers-instruments", O, "L2", ["She reads Indian Express", "every morning before", "leaving for the office."], 0,
   "She reads the Indian Express every morning before leaving for the office.",
   "Newspaper names take the.", "Magazine titles such as India Today take no article, which misleads.")
si("art-newspapers-instruments", O, "L3", "He learnt **to play guitar and the hockey** at the same school.",
   "to play the guitar and hockey",
   [("to play the guitar and the hockey", "hockey is a game and takes no article"),
    ("to play guitar and hockey", "a musical instrument you play takes the"),
    (NI, "the articles are reversed")],
   ["Guitar is an instrument: play the guitar.", "Hockey is a game: play hockey."],
   "One verb governs both nouns, but each keeps its own article rule.")

fb("art-institutions", F, "L1", "The appeal is now pending before ___ Supreme Court.", "the",
   [("a", "there is one Supreme Court; it is a unique institution"),
    ("an", "an does not fit a unique institution"),
    (NA, "a name built from common nouns takes the")],
   "'Supreme Court' is built from common nouns and names a unique body, so it takes the.",
   "Treating it like a proper noun such as a person's name.")
es("art-institutions", F, "L2", ["Reserve Bank of India", "kept the repo rate", "unchanged at its last meeting."], 0,
   "The Reserve Bank of India kept the repo rate unchanged at its last meeting.",
   "A unique institution named with common nouns takes the.", "Capital letters make it look like a proper noun.")
es("art-institutions", O, "L2", ["The proposal was sent", "to the NABARD", "for refinance approval."], 1,
   "The proposal was sent to NABARD for refinance approval.",
   "NABARD is read as one word (an acronym), so it takes no article; letter-by-letter initialisms such as RBI keep the.",
   "'The RBI' is correct, so 'the NABARD' looks parallel.")
si("art-institutions", O, "L3", "The rights of citizens are guaranteed by **Constitution of India**.",
   "the Constitution of India",
   [("a Constitution of India", "there is one Constitution; a unique document takes the"),
    ("Constitutions of India", "changes the number; there is one Constitution"),
    (NI, "a name built from common nouns needs the")],
   "The Constitution of India is a unique document named with common nouns, so it takes the.",
   "Dropping the article after a preposition such as 'by'.")

es("art-zero-meals-games-languages", F, "L1", ["We usually have the breakfast", "at seven in the canteen", "before the morning shift begins."], 0,
   "We usually have breakfast at seven in the canteen before the morning shift begins.",
   "A meal used in a general sense takes no article.", "Habits ('usually') call for the general sense.")
fb("art-zero-meals-games-languages", F, "L2", "Both her children speak ___ Kannada at home.", NA,
   [("the", "a language used generally takes no article"),
    ("a", "a language name is not a countable noun"),
    ("an", "an does not go with a language name")],
   "Languages used in a general sense take no article: speak Kannada.",
   "'The Kannada language' is correct, which tempts the.")
es("art-zero-meals-games-languages", O, "L2", ["The officers discussed", "the chess tournament", "over a working lunch."], None,
   "The officers discussed the chess tournament over a working lunch.",
   "'The chess tournament' is a specific event (chess describes the noun), and 'a working lunch' is a described meal; both articles are correct.",
   "Both segments look like the 'no article for games and meals' error.")
si("art-zero-meals-games-languages", O, "L3", "The delegation **had the lunch** with the Governor and left for the airport.",
   "had lunch",
   [("had a lunch", "a meal used generally takes no article"),
    ("had the lunches", "the plural does not fit one meal"),
    (NI, "the meal is not made specific, so no article")],
   "The meal is not described or identified, so it takes no article: had lunch.",
   "The specific occasion (with the Governor) does not make the meal itself specific.")

es("art-zero-general", F, "L1", ["Before the interview,", "he gave me", "a valuable advice."], 2,
   "Before the interview, he gave me valuable advice.",
   "Advice is uncountable and never takes a or an; use advice or a piece of advice.",
   "An adjective (valuable) between the article and noun hides the error.")
fb("art-zero-general", F, "L2", "___ patience is the first quality a field officer needs.", NA,
   [("The", "an abstract noun used in general takes no article"),
    ("A", "an abstract noun used in general never takes a"),
    ("An", "an abstract noun used in general never takes an")],
   "Patience is an abstract noun used in a general sense, so no article.",
   "Starting a sentence with 'The' feels natural.")
es("art-zero-general", O, "L2", ["The information", "you shared with us", "was accurate."], None,
   "The information you shared with us was accurate.",
   "The clause 'you shared with us' makes the information specific, so the is correct; the verb is singular.",
   "Learners who know 'no article with information' mark part (A).")
si("art-zero-general", O, "L3", "We need **an equipment** that can measure soil moisture.",
   "a piece of equipment",
   [("an equipments", "equipment is uncountable; it has no plural and takes no an"),
    ("a equipment", "equipment never takes a or an"),
    (NI, "an uncountable noun cannot take an")],
   "Equipment is uncountable; for one unit use a piece of (or an item of) equipment.",
   "Fixing only the a/an sound and keeping the article.")

es("art-zero-institution-purpose", F, "L1", ["It is past midnight,", "so the children have", "gone to the bed."], 2,
   "It is past midnight, so the children have gone to bed.",
   "Bed for its purpose (sleep) takes no article.", "'The bed' names the furniture, not sleep.")
fb("art-zero-institution-purpose", F, "L2", "The mason went to ___ school to repair the roof of its library.", "the",
   [(NA, "without the it means he went as a pupil"),
    ("an", "an is for vowel sounds"),
    ("some", "some does not fit a single, identified school")],
   "He went to the building for another purpose (repair), so the school.",
   "'Go to school' is a set phrase, but only for pupils.")
es("art-zero-institution-purpose", O, "L2", ["Visitors may go", "to prison", "only on Sundays."], 1,
   "Visitors may go to the prison only on Sundays.",
   "Visitors go to the building; 'to prison' would mean being jailed.",
   "'Go to prison' is a correct phrase, but not for visitors.")
si("art-zero-institution-purpose", O, "L3", "His father **goes to the church** every Sunday to pray.",
   "goes to church",
   [("goes to a church", "for its purpose (worship), no article"),
    ("goes to churches", "the plural changes the meaning"),
    (NI, "praying is the church's purpose, so no article")],
   "He goes to worship, the main purpose of a church, so no article.",
   "Adding the because the church is a particular building.")

# ══ Quantifiers ═══════════════════════════════════════════════════════════════
fb("qnt-few", F, "L1", "___ members turned up, so the meeting had to be adjourned.", "Few",
   [("A few", "'a few' is positive; the result shows hardly any came"),
    ("The few", "'the few' needs a clause saying which"),
    ("Little", "little goes with uncountable nouns")],
   "The meeting was adjourned for lack of members: hardly any came, so few.",
   "Choosing 'a few' because it sounds more complete.")
es("qnt-few", F, "L2", ["I have few friends", "in Pune, so I never", "feel lonely there."], 0,
   "I have a few friends in Pune, so I never feel lonely there.",
   "The result (never lonely) is positive, so 'a few' (some).", "'Few' and 'a few' differ by one small word.")
es("qnt-few", O, "L2", ["Stranded at the station late at night,", "he bought a ticket for the last bus with", "a few rupees he had left."], 2,
   "Stranded at the station late at night, he bought a ticket for the last bus with the few rupees he had left.",
   "'He had left' identifies them: all of a small number, so 'the few'.", "Reading it as 'some rupees'.")
si("qnt-few", O, "L3", "**Quite few** employees have opted for the new pension scheme, which surprised the union.",
   "Quite a few",
   [("Quite little", "little goes with uncountable nouns"),
    ("Quite the few", "not an English quantifier"),
    (NI, "'quite few' is not idiomatic; the sense is 'a fairly large number'")],
   "'Quite a few' means a fairly large number, which fits a result that surprised the union.",
   "Thinking 'quite' strengthens 'few'.")

fb("qnt-little", F, "L1", "The dal is bland; add ___ salt.", "a little",
   [("little", "'little' means hardly any, which contradicts the request"),
    ("a few", "a few goes with countable nouns"),
    ("few", "few goes with countable nouns")],
   "Salt is uncountable and the sense is 'some', so 'a little'.",
   "Mixing up countable and uncountable quantifiers.")
es("qnt-little", F, "L2", ["There is a little hope", "of rain this week,", "so the farmers are worried."], 0,
   "There is little hope of rain this week, so the farmers are worried.",
   "Worry shows the sense is 'hardly any', so 'little'.", "'A little hope' sounds polite but means some hope.")
fb("qnt-little", O, "L2", "She spent ___ money she had saved on books for her exam.", "the little",
   [("a little", "the clause 'she had saved' makes it all of a small amount"),
    ("the few", "money is uncountable"),
    ("little", "'little money she had saved' needs an article before it")],
   "'She had saved' identifies the amount: all of a small amount, so 'the little'.",
   "Choosing 'a little' because the amount is small.")
es("qnt-little", O, "L3", ["Little did the auditors know", "that the accounts had been", "altered a few days earlier."], None,
   "Little did the auditors know that the accounts had been altered a few days earlier.",
   "'Little' at the start means 'not at all' and takes inversion (did … know); 'a few days' is correct with a countable noun.",
   "The inversion looks like a question.")

fb("qnt-much-many", F, "L1", "How ___ forms do you need to fill in?", "many",
   [("much", "forms are countable"), ("little", "little goes with uncountable nouns"),
    ("less", "less goes with uncountable nouns and is not used after how")],
   "Forms are countable, so how many.", "Using much for any quantity.")
es("qnt-much-many", F, "L2", ["There were much complaints", "from account holders about", "the delay in issuing passbooks."], 0,
   "There were many complaints from account holders about the delay in issuing passbooks.",
   "Complaints are countable, so many.", "Much and many both mean 'a large amount'.")
es("qnt-much-many", O, "L2", ["This paper is so demanding that", "on the first attempt", "many a candidate have failed it."], 2,
   "This paper is so demanding that on the first attempt many a candidate has failed it.",
   "'Many a' takes a singular noun and a singular verb.", "'Many' suggests a plural verb.")
si("qnt-much-many", O, "L3", "The new rules have created **much confusions** among small traders.",
   "much confusion",
   [("many confusions", "confusion is uncountable here"),
    ("many confusion", "many needs a plural countable noun"),
    (NI, "an uncountable noun takes no plural")],
   "Confusion is uncountable: much confusion.", "Fixing only the quantifier and keeping the plural.")

fb("qnt-some-any", F, "L1", "I did not get ___ reply from the bank.", "any",
   [("some", "a negative sentence takes any"), ("much", "reply is countable"),
    ("many", "many needs a plural noun")],
   "In a negative sentence use any.", "Some feels natural after 'get'.")
es("qnt-some-any", F, "L2", ["Please give me any water", "from the cooler, because", "I am very thirsty after the walk."], 0,
   "Please give me some water from the cooler, because I am very thirsty after the walk.",
   "A request that expects yes takes some.", "Any is right in questions, which this resembles.")
es("qnt-some-any", O, "L2", ["Any graduate", "who has two years' experience", "may apply for the post."], None,
   "Any graduate who has two years' experience may apply for the post.",
   "'Any' here means 'no matter which', which is correct in an affirmative.",
   "The rule 'any in negatives' makes this look wrong.")
si("qnt-some-any", O, "L3", "He left the office **without some explanation** for his absence.",
   "without any explanation",
   [("without no explanation", "double negative"),
    ("without much explanations", "explanation here is uncountable; much takes no plural"),
    (NI, "'without' has a negative sense, so any")],
   "'Without' is negative in sense, so any.", "The sentence has no 'not', so some looks right.")

fb("qnt-each-every", F, "L1", "Every employee ___ a locker on the ground floor.", "has",
   [("have", "every takes a singular verb"), ("are having", "plural and continuous"),
    ("were having", "plural and continuous")],
   "Every + singular noun + singular verb: has.", "'Every employee' suggests many people.")
es("qnt-each-every", F, "L2", ["She wore", "a gold bangle", "on every wrist."], 2,
   "She wore a gold bangle on each wrist.",
   "There are two wrists; every needs three or more, so each.", "Every and each both mean 'all'.")
es("qnt-each-every", O, "L2", ["Each of the officers", "have submitted", "a separate report."], 1,
   "Each of the officers has submitted a separate report.",
   "'Each' is the subject, so the verb is singular.", "The plural 'officers' sits next to the verb.")
si("qnt-each-every", O, "L3", "**Every of the files** was checked twice before the audit.",
   "Every one of the files",
   [("Every files", "every takes a singular noun"), ("Each files", "each takes a singular noun"),
    (NI, "every cannot be followed directly by of")],
   "Every cannot take of directly: every one of the files.", "'Each of' is correct, so 'every of' looks parallel.")

fb("qnt-less-fewer", F, "L1", "There were ___ road accidents in the district this year than last year.", "fewer",
   [("less", "accidents are counted"), ("lesser", "lesser is an adjective, not a comparative of quantity"),
    ("little", "little goes with uncountable nouns")],
   "Accidents are countable, so fewer.", "Less is common in speech for everything.")
es("qnt-less-fewer", F, "L2", ["The hostel used fewer water", "this month than it did", "during the summer holidays in May."], 0,
   "The hostel used less water this month than it did during the summer holidays in May.",
   "Water is uncountable, so less.", "Over-correcting to fewer.")
es("qnt-less-fewer", O, "L2", ["The scheme reached", "less than 200 farmers", "in its first year."], 1,
   "The scheme reached fewer than 200 farmers in its first year.",
   "Farmers are counted individually, so fewer than.", "A number makes it look like an amount.")
si("qnt-less-fewer", O, "L3", "The journey now takes **fewer than three hours** because of the new expressway.",
   "less than three hours",
   [("lesser than three hours", "lesser is an adjective, not a comparative of quantity"),
    ("few than three hours", "few is not a comparative"),
    (NI, "time is measured as one amount, so less")],
   "A period of time is treated as one amount, so less than three hours.",
   "Hours can be counted, which tempts fewer.")

fb("qnt-number-of", F, "L1", "A number of applicants ___ rejected for incomplete documents.", "were",
   [("was", "'a number of' means several and takes a plural verb"), ("has been", "singular verb"),
    ("is", "singular and present")],
   "'A number of' = several; the subject is plural, so were.", "'Number' looks singular.")
es("qnt-number-of", F, "L2", ["The number of", "students in the hostel", "have doubled since 2020."], 2,
   "The number of students in the hostel has doubled since 2020.",
   "'The number' (the total) is singular, so has doubled.", "The plural 'students' sits next to the verb.")
es("qnt-number-of", O, "L2", ["Under the merger plan announced in June,", "the bank said that", "a large number of branches has been merged."], 2,
   "Under the merger plan announced in June, the bank said that a large number of branches have been merged.",
   "'A large number of' means many; the verb agrees with 'branches'.", "'Number' looks like the subject.")
fb("qnt-number-of", O, "L3", "___ number of complaints ___ 4,200 last year.", "The, was",
   [("A, was", "'a number of' means several and takes a plural verb"),
    ("The, were", "'the number' is singular"),
    ("A, were", "several complaints cannot equal a total of 4,200; the sentence states a total")],
   ["The sentence gives a total (4,200), so 'the number of'.", "'The number' is singular: was."],
   "Choosing the article and the verb separately.")

fb("qnt-lot-of", F, "L1", "A lot of money ___ wasted on the old project.", "was",
   [("were", "the verb agrees with 'money', which is uncountable"),
    ("have been", "plural verb"), ("are", "plural and present")],
   "After 'a lot of' the verb agrees with the noun: money is uncountable, so was.",
   "'A lot' sounds plural.")
es("qnt-lot-of", F, "L2", ["Lots of people", "was waiting", "outside the bank."], 1,
   "Lots of people were waiting outside the bank.",
   "The verb agrees with 'people', which is plural.", "'Lots' is plural but people decides.")
es("qnt-lot-of", O, "L2", ["When it opens next year, the new hospital", "will need a great deal of", "trained nurses and technicians."], 1,
   "When it opens next year, the new hospital will need a large number of trained nurses and technicians.",
   "'A great deal of' goes with uncountable nouns; nurses are countable.",
   "The error is in the quantifier, not in the noun.")
si("qnt-lot-of", O, "L3", "In a formal report: 'The project created **lots of jobs** in the district.'",
   "a large number of jobs",
   [("a great deal of jobs", "a great deal of goes with uncountable nouns"),
    ("much jobs", "much goes with uncountable nouns"),
    (NI, "'lots of' is informal for a formal report")],
   "Jobs are countable and the register is formal, so a large number of.",
   "Lots of is grammatical; the question is register.")

# ══ Prepositions ══════════════════════════════════════════════════════════════
fb("prp-at-on-in-time", F, "L1", "The branch opens ___ 9.30 a.m.", "at",
   [("on", "on is for days and dates"), ("in", "in is for months, years and longer periods"),
    ("since", "since needs a perfect tense and a starting point")],
   "A clock time takes at.", "Mixing time and date prepositions.")
es("prp-at-on-in-time", F, "L2", ["The new manager joined", "the branch", "in 4 March."], 2,
   "The new manager joined the branch on 4 March.",
   "A date takes on.", "'In March' is correct, which hides the error.")
es("prp-at-on-in-time", O, "L2", ["The results will be declared", "on next Monday", "after the board meets."], 1,
   "The results will be declared next Monday after the board meets.",
   "No preposition before next, last, this or every.", "'On Monday' is correct, so 'on next Monday' looks right.")
fb("prp-at-on-in-time", O, "L3", "She was born ___ 1998, ___ a cold morning ___ January.", "in, on, in",
   [("in, in, in", "a particular morning takes on"),
    ("on, on, in", "a year takes in"),
    ("in, at, on", "a particular morning takes on and a month takes in")],
   ["A year takes in: in 1998.", "A particular morning takes on: on a cold morning.", "A month takes in: in January."],
   "'In the morning' is correct, but a particular morning takes on.")

fb("prp-since-for", F, "L1", "They have lived in Nagpur ___ six years.", "for",
   [("since", "since needs a starting point, not a length"),
    ("from", "from needs an end point or a different tense"),
    ("by", "by marks a deadline")],
   "Six years is a length of time, so for.", "The perfect tense suggests since.")
es("prp-since-for", F, "L2", ["I have been unwell from Monday", "and so I could not", "attend office for the rest of the week."], 0,
   "I have been unwell since Monday and so I could not attend office for the rest of the week.",
   "With a perfect tense, a starting point takes since.", "From is common in Indian English speech.")
es("prp-since-for", O, "L2", ["She has been heading", "the regional office", "since 2021."], None,
   "She has been heading the regional office since 2021.",
   "2021 is a starting point and the tense is perfect continuous, so since is correct.",
   "Learners who remember 'since five years' as an error mark part (C).")
si("prp-since-for", O, "L3", "The bridge **is closed since** the floods last July.",
   "has been closed since",
   [("is closed for", "for needs a length of time, not an event"),
    ("was closed for", "for needs a length; the closure still continues"),
    (NI, "since + a starting point needs a perfect tense")],
   "The closure continues to now and 'the floods' is a starting point: has been closed since.",
   "Keeping the present simple from speech.")

fb("prp-by-till-until", F, "L1", "Submit the completed form ___ Friday at the latest.", "by",
   [("till", "'at the latest' marks a deadline"), ("until", "until means up to, with the action continuing"),
    ("since", "since needs a perfect tense and a starting point")],
   "'At the latest' marks a deadline, so by.", "Till and until feel natural before a day.")
es("prp-by-till-until", F, "L2", ["The shop", "remains open by", "ten at night."], 1,
   "The shop remains open until ten at night.",
   "Staying open continues up to ten, so until (or till).", "By also goes with times.")
es("prp-by-till-until", O, "L2", ["Please wait at the reception", "till the manager", "returns from lunch."], None,
   "Please wait at the reception till the manager returns from lunch.",
   "Waiting continues up to the manager's return, so till is correct.",
   "Till looks informal, but it is standard.")
fb("prp-by-till-until", O, "L3", "The tender will remain open ___ 15 May, and bids must reach us ___ 5 p.m. that day.",
   "until, by",
   [("by, until", "both are reversed"), ("until, until", "a deadline for receipt takes by"),
    ("by, by", "remaining open continues up to the date, so until")],
   ["Remaining open continues up to 15 May: until.", "Bids must arrive not later than 5 p.m.: by."],
   "Treating both blanks as the same kind of time limit.")

fb("prp-in-at-on-place", F, "L1", "Wait for me ___ the bus stop near the college.", "at",
   [("in", "a bus stop is a point, not an enclosed space"), ("on", "on is for surfaces and lines"),
    ("into", "into shows movement")],
   "A point where something happens takes at.", "In feels right for any place.")
es("prp-in-at-on-place", F, "L2", ["The notice about the holiday", "has been put up", "in the notice board."], 2,
   "The notice about the holiday has been put up on the notice board.",
   "A board is a surface, so on.", "'In the office' is correct nearby, which tempts in.")
es("prp-in-at-on-place", O, "L2", ["My cousin works", "at a bank", "in Chennai."], None,
   "My cousin works at a bank in Chennai.",
   "A workplace takes at; a city takes in. Both are correct.",
   "Two different prepositions for place look inconsistent.")
si("prp-in-at-on-place", O, "L3", "We travelled to Pune **in a bus** and returned by train.",
   "on a bus",
   [("by a bus", "'by' takes no article: by bus"), ("at a bus", "at is for points, not vehicles"),
    (NI, "a bus or train you ride takes on")],
   "Public transport you ride takes on: on a bus. 'By bus' takes no article.",
   "'In a car' is correct, which makes 'in a bus' look parallel.")

fb("prp-into-onto", F, "L1", "The boy jumped ___ the pond to save the puppy.", "into",
   [("onto", "onto is for a surface"), ("at", "at does not show movement into a place"),
    ("by", "by means next to and does not show entry")],
   "Jumping ends inside the pond: into.", "'In the pond' is correct for position, which tempts in.")
es("prp-into-onto", F, "L2", ["Pour the milk in the jug", "slowly and carefully so that", "none of it spills."], 0,
   "Pour the milk into the jug slowly and carefully so that none of it spills.",
   "Pouring is movement that ends inside: into.", "In describes where something is, not where it goes.")
es("prp-into-onto", O, "L2", ["The passengers", "arrived into Delhi", "two hours late."], 1,
   "The passengers arrived in Delhi two hours late.",
   "Arrive takes in for a city (at for a station), never into.", "Movement verbs take into, so arrive looks like one.")
si("prp-into-onto", O, "L3", "The thief **threw the bag in the river** and ran off.",
   "threw the bag into the river",
   [("threw the bag onto the river", "onto is for a surface"),
    ("threw the bag inside the river", "inside is not used for throwing into water"),
    (NI, "throwing is movement that ends inside, so into")],
   "Throwing ends inside the river: into.", "'In the river' is natural in speech.")

fb("prp-between-among", F, "L1", "Divide the sweets equally ___ the two children.", "between",
   [("among", "two people take between"), ("amongst", "a variant of among; two people take between"),
    ("with", "with does not show sharing out")],
   "Two people: between.", "'Divide among' is common for groups.")
es("prp-between-among", F, "L2", ["After the wage cut was announced,", "the mood in the mill turned sour, and", "there was resentment between the workers."], 2,
   "After the wage cut was announced, the mood in the mill turned sour, and there was resentment among the workers.",
   "The workers are a group seen as a whole: among.", "Resentment suggests two sides.")
es("prp-between-among", O, "L2", ["This matter must", "stay between", "you and I."], 2,
   "This matter must stay between you and me.",
   "A preposition takes the object form: between you and me.", "'You and I' sounds formal.")
fb("prp-between-among", O, "L3", "She felt at home ___ her new colleagues.", "among",
   [("between", "colleagues here are a group, not two people"),
    ("in between", "in between shows a position between two things"),
    ("within", "within means inside limits")],
   "Her colleagues form a group: among.", "Between is tempting for any 'with people' relation.")

fb("prp-beside-besides", F, "L1", "She sat ___ her grandmother at the function.", "beside",
   [("besides", "besides means in addition to"), ("among", "among needs a group"),
    ("between", "between needs two people on either side")],
   "Next to: beside.", "The two words differ by one letter.")
es("prp-beside-besides", F, "L2", ["Beside English,", "he speaks Odia", "and Bengali fluently."], 0,
   "Besides English, he speaks Odia and Bengali fluently.",
   "In addition to: besides.", "Beside looks like the base form.")
es("prp-beside-besides", O, "L2", ["Besides a salary,", "the post offers", "free housing."], None,
   "Besides a salary, the post offers free housing.",
   "Besides means in addition to, which is the sense here.", "Learners who over-correct mark part (A).")
si("prp-beside-besides", O, "L3", "Your comments about my handwriting are **besides the point**.",
   "beside the point",
   [("besides to the point", "adds a preposition; the phrase is fixed"),
    ("beside to the point", "adds a preposition; the phrase is fixed"),
    (NI, "the fixed phrase is 'beside the point'")],
   "'Beside the point' (irrelevant) is a fixed phrase.", "Besides feels right because it is more common.")

fb("prp-fixed-verbs", F, "L1", "I prefer walking ___ driving to work.", "to",
   [("than", "prefer pairs with to"), ("from", "prefer does not take from"),
    ("rather", "rather needs than and a to-infinitive")],
   "Prefer + -ing … to + -ing.", "'Than' follows comparatives, and prefer feels comparative.")
es("prp-fixed-verbs", F, "L2", ["The members discussed", "about the budget", "for three hours."], 1,
   "The members discussed the budget for three hours.",
   "Discuss takes a direct object.", "'A discussion about' is correct for the noun.")
si("prp-fixed-verbs", O, "L2", "The selection panel **comprises of three judges and a secretary**.",
   "comprises three judges and a secretary",
   [("comprises with three judges and a secretary", "comprise takes no preposition"),
    ("consists three judges and a secretary", "consist needs of"),
    (NI, "comprise takes no of")],
   "Comprise takes a direct object; consist of and be composed of take of.",
   "Mixing comprise with consist of.")
fb("prp-fixed-verbs", O, "L3", "The minister congratulated the team ___ winning the award and insisted ___ meeting each member.",
   "on, on",
   [("for, on", "congratulate takes on"), ("on, for", "insist takes on"), ("for, in", "neither pairs with its verb")],
   ["Congratulate someone on something.", "Insist on doing something."],
   "'Congratulated for' is common in speech.")

fb("prp-fixed-adj-noun", F, "L1", "My younger sister is afraid ___ thunder.", "of",
   [("from", "afraid takes of"), ("with", "afraid takes of"), ("by", "by does not follow afraid")],
   "Afraid of.", "Fear from is common in speech.")
es("prp-fixed-adj-noun", F, "L2", ["This model is", "superior than", "the one we bought last year."], 1,
   "This model is superior to the one we bought last year.",
   "-ior comparatives take to.", "Superior feels like an ordinary comparative.")
es("prp-fixed-adj-noun", O, "L2", ["There is a growing demand", "of skilled nurses", "in the private sector."], 1,
   "There is a growing demand for skilled nurses in the private sector.",
   "The noun demand takes for.", "'Demand of the workers' (their claim) is different.")
si("prp-fixed-adj-noun", O, "L3", "Walking to work is **more preferable than** taking the bus.",
   "preferable to",
   [("more preferable to", "preferable is already comparative"),
    ("preferable than", "preferable takes to"),
    (NI, "preferable takes to and no 'more'")],
   "Preferable takes to and never more.", "It looks like an ordinary comparative.")

fb("prp-no-preposition", F, "L1", "The train reached ___ Shimla at dawn.", "no preposition",
   [("at", "reach takes a direct object"), ("to", "reach takes a direct object"),
    ("in", "reach takes a direct object")],
   "Reach takes a direct object: reached Shimla.", "Arrive at and arrive in are correct, which misleads.")
es("prp-no-preposition", F, "L2", ["Everyone stood up", "as soon as the chief guest", "entered into the auditorium."], 2,
   "Everyone stood up as soon as the chief guest entered the auditorium.",
   "Enter a place takes no preposition.", "'Enter into a contract' is correct, which misleads.")
es("prp-no-preposition", O, "L2", ["Everyone in the family agrees that the child", "resembles with her mother", "in looks as well as in temperament."], 1,
   "Everyone in the family agrees that the child resembles her mother in looks as well as in temperament.",
   "Resemble takes a direct object.", "'Similar to' takes a preposition, so resemble seems to.")
si("prp-no-preposition", O, "L3", "The rebels **attacked on the border post** shortly after midnight.",
   "attacked the border post",
   [("attacked at the border post", "attack takes a direct object"),
    ("made attack the border post", "not idiomatic; the noun would need 'an attack on'"),
    (NI, "attack takes no preposition")],
   "The verb attack takes a direct object; only the noun takes on (an attack on).",
   "'An attack on' is correct for the noun.")

# ── checks ────────────────────────────────────────────────────────────────────
per = Counter((q["source_note"]["card_code"], q["source_note"]["section_key"]) for q in B.Q)
tiers = Counter((q["source_note"]["card_code"], q["source_note"]["section_key"], q["exam_tier"]) for q in B.Q)
for card, keys in SECTIONS.items():
    for sk in keys[:-1]:  # every rule section; how-asked carries no items
        assert 3 <= per[(card, sk)] <= 5, (card, sk, per[(card, sk)])
        assert tiers[(card, sk, F)] >= 1 and tiers[(card, sk, O)] >= 1, (card, sk)
for q in B.Q:
    sn = q["source_note"]
    assert set(sn) == {"card_code", "section_key"} and sn["section_key"] in SECTIONS[sn["card_code"]][:-1], q["id"]
    assert q["microtopic_slug"] == MICRO[sn["card_code"]], q["id"]
    if q["exam_tier"] == F: assert q["rubric_level"] in ("L1", "L2", "L3"), q["id"]
    else: assert q["rubric_level"] in ("L2", "L3", "L4"), q["id"]


def cue(lens, c):
    s = sorted(lens)
    return s[-1] >= 25 and c == s[-1] and c > 1.15 * s[-2]


es_items = [q for q in B.Q if "_seq" in q]
assert sum(1 for q in es_items if q["_seq"][3][1]) >= 0.10 * len(es_items), "need >= 10% 'No error'"
bad = [q["id"] for q in B.Q if cue([len(q["_correct"])] + [len(w) for w, _ in q["_wrongs"]], len(q["_correct"]))]
assert not bad, bad
stems = Counter(q["stem"] for q in B.Q)
assert all(v == 1 for v in stems.values()), [s for s, v in stems.items() if v > 1]

B.write()
keys = Counter(q["correct_label"] for q in B.Q)
assert max(keys.values()) <= 0.30 * len(B.Q), keys
print("items per note:", dict(Counter(q["source_note"]["card_code"] for q in B.Q)),
      "tiers:", dict(Counter(q["exam_tier"] for q in B.Q)))
