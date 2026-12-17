"""CNT-ENG-1: English rule cards as topic notes (ccp.topic_note/v1).

Three notes, one section per rule; the section key is the rule id (art-/qnt-/prp-),
stable and never reused. Every note ends with `how-asked`. All example sentences
are original.

Run:  python workbench/drafts/notes/english-language/build.py
Writes notes/*.json (validated, est_minutes injected), rule_keys.csv, preview.html.

"Preposition and article errors" has a notes_catalogue.csv row, so it goes through
notes_lib.note(). Quantifiers and "Preposition and phrasal completion" have none:
their dicts are built here with the same fields note() produces and a topic_ref by
names only (load_topic_notes.py resolves names in phase 2). `exams` on all three is
ENGLISH_EXAMS (CAT-ENG-3, CE3-d); see the comment there.
"""
import csv, pathlib, subprocess, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parents[2] / 'notes-gen'))
from notes_lib import *  # noqa: E402,F401,F403

TODAY = '2026-12-17'
SUBJECT = 'english-language'
# CAT-ENG-3 (CE3-d): `exams` is a display label, so it names the exams that examine
# English, derived from repo sources (not a single catalogue row):
#   * workbench/pattern/packs/**: an objective section whose label names English and
#     whose subjects include English Language (55555555-…-555555555552), and
#   * authored_scope.EXAM_AGNOSTIC_SUBJECTS entries that include english-language,
# intersected with the topic_note/v1 `exam_slug` enum so the notes still validate.
# The 16 derived slugs outside that enum are listed in the CAT-ENG-3 PR body; adding
# them needs a schema change, which is a separate decision. Same list on all three.
ENGLISH_EXAMS = [
    'ifsca-grade-a',
    'national-nabard-grade-a',
    'national-ssc-combined-graduate-level-cgl',
    'pfrda-grade-a',
    'rbi-grade-b',
    'sebi-grade-a',
]
EXAMS_FALLBACK = ENGLISH_EXAMS
OK, NO = '✓ Correct', '✗ Incorrect'
REFS = ["Standard British English usage, as followed in Indian competitive examinations",
        "Cambridge Dictionary, grammar reference"]


def rule(key, title, text, pairs, exc=None, cp=None):
    """One rule section: rule (P), minimal pairs (T), exceptions (B), optional confusion pair."""
    assert key.startswith(('art-', 'qnt-', 'prp-')), key
    assert 2 <= len(pairs) <= 4, key
    blocks = [P(text), T([OK, NO], [list(p) for p in pairs])]
    if exc:
        blocks.append(B(*exc))
    if cp:
        blocks.append(CP(*cp))
    return S(key, title, *blocks)


def manual_note(card_code, title, topic_name, microtopic_name, one_line, remember, sections):
    """The same fields notes_lib.note() produces, for a unit with no catalogue row."""
    return {"schema": "ccp.topic_note/v1", "card_code": card_code, "title": title, "subject": SUBJECT,
            "topic_ref": {"topic_name": topic_name, "microtopic_name": microtopic_name},
            "exams": EXAMS_FALLBACK, "provenance": "ai_drafted_reviewed", "source_refs": REFS, "one_line": one_line,
            "remember": [{"key": k, "prompt": p, "answer": a, "section_key": s} for k, p, a, s in remember],
            "sections": sections}


# rule_keys.csv: (card_code, section_key) -> (rule_one_line, typical_error_signal)
KEYS = {}


def key(card, sk, one_line, signal):
    KEYS[(card, sk)] = (one_line, signal)


# ══ Articles ══════════════════════════════════════════════════════════════════
ART = 'eng-rule-articles'
art = [
    rule('art-a-an-sound', 'A or an: the first sound decides',
         "Use **a** before a consonant sound and **an** before a vowel sound. Pronunciation decides, not "
         "spelling, so a word or abbreviation takes the article that suits the way its first letter is said.",
         [("She waited for **an hour** at the gate.", "She waited for a hour at the gate."),
          ("He joined **a university** in Pune.", "He joined an university in Pune."),
          ("The branch lodged **an FIR** the same day.", "The branch lodged a FIR the same day."),
          ("It was **a one-sided** debate.", "It was an one-sided debate.")],
         ["Silent h takes an: an hour, an honest officer, an heir, an honorary post.",
          "A sounded h takes a: a hotel, a hundred, a historic judgment.",
          "U and eu said 'you' take a: a union, a useful tool, a European bank.",
          "O said 'w' takes a: a one-time payment, a one-rupee coin.",
          "Letters read one by one go by the letter's name: an MLA, an SP, an X-ray, but a UPSC aspirant."]),
    rule('art-the-identified', 'The: unique, already mentioned or made specific',
         "Use **the** when the noun is unique, has been mentioned before, or is made specific by a phrase or "
         "clause after it. A singular countable noun mentioned for the first time takes a or an.",
         [("**The sun** rises earlier in June.", "A sun rises earlier in June."),
          ("I bought a pen and a diary; **the diary** cost more.", "I bought a pen and a diary; a diary cost more."),
          ("**The file** you sent yesterday is missing.", "File you sent yesterday is missing.")],
         ["A unique thing described in one of its states can take a: a full moon, a clear sky.",
          "Planets named as proper nouns take no article (Mars, Jupiter); the sun, the moon and the sky take the."]),
    rule('art-the-superlative', 'The with superlatives, ordinals, only and same',
         "A superlative, an ordinal (first, second, last) and the words **only** and **same** single out one "
         "thing, so the noun takes **the**.",
         [("She was **the first** woman to head the branch.", "She was first woman to head the branch."),
          ("This is **the most** reliable estimate so far.", "This is most reliable estimate so far."),
          ("He is **the only** auditor who objected.", "He is only auditor who objected.")],
         ["Most meaning 'the majority of' takes no article: Most banks have cut their rates.",
          "Most meaning 'very' takes a: It was a most generous offer.",
          "Next and last counted from today take no article: next week, last Monday."],
         ("the most + adjective", "The superlative: the highest degree, compared with all the others.",
          "most + plural noun", "The majority of; no article before most.",
          "The superlative takes the; the 'majority' sense takes none.",
          "If 'the majority of' fits in its place, drop the.",
          "Writing 'the most of the members' for 'most of the members'.")),
    rule('art-geography', 'Geographical names: rivers and ranges versus lakes and peaks',
         "Rivers, seas, oceans, gulfs, canals, deserts, mountain ranges and groups of islands take **the**. "
         "Single lakes, single peaks, single islands, continents, most countries and cities take no article.",
         [("**The Godavari** flows into **the Bay of Bengal**.", "Godavari flows into Bay of Bengal."),
          ("They trekked in **the Western Ghats**.", "They trekked in Western Ghats."),
          ("**Lake Pichola** is in Udaipur.", "The Lake Pichola is in Udaipur."),
          ("**Kanchenjunga** lies on the border of Sikkim and Nepal.",
           "The Kanchenjunga lies on the border of Sikkim and Nepal.")],
         ["Country names that are plural or built from a common noun take the: the Netherlands, the Maldives, "
          "the United Kingdom, the UAE.",
          "A state or union territory takes no article: Arunachal Pradesh, Ladakh."]),
    rule('art-newspapers-instruments', 'Newspapers and musical instruments; no article for games',
         "Names of newspapers and the musical instrument a person plays take **the**. Games and sports take no "
         "article.",
         [("She reads **the Hindustan Times** every morning.", "She reads Hindustan Times every morning."),
          ("He plays **the tabla** at weddings.", "He plays tabla at weddings."),
          ("They play **cricket** on Sundays.", "They play the cricket on Sundays.")],
         ["An instrument as an object you own or buy takes a: She bought a sitar.",
          "Magazine titles without 'The' in the name are written without it: India Today, Frontline."],
         ("play the violin", "A musical instrument: the + instrument when you mean playing it.",
          "play cricket", "A game or sport: no article.",
          "Instruments take the; games and sports take none.",
          "Can you make music on it? Then use the.",
          "Writing 'play the chess' by analogy with 'play the flute'.")),
    rule('art-institutions', 'Unique institutions and official bodies',
         "The name of a unique institution, office or document built from common nouns takes **the**: the "
         "Supreme Court, the Reserve Bank of India, the Election Commission, the Constitution of India.",
         [("The petition is pending before **the Supreme Court**.", "The petition is pending before Supreme Court."),
          ("**The Reserve Bank of India** sets the repo rate.", "Reserve Bank of India sets the repo rate."),
          ("**The Election Commission** announced the schedule.", "Election Commission announced the schedule.")],
         ["Initialisms read letter by letter keep the: the RBI, the UN, the IMF.",
          "Acronyms read as a word usually drop it: NABARD, NASA, UNESCO.",
          "A name that begins with a place or person usually drops it (Delhi University), but the University of Delhi."]),
    rule('art-zero-meals-games-languages', 'No article: meals, games and languages',
         "Meals, games and languages used in a general sense take no article: have lunch, play chess, speak "
         "Marathi. Add an article only when the noun is made specific or is described.",
         [("We usually have **lunch** in the canteen.", "We usually have the lunch in the canteen."),
          ("She speaks **Telugu** fluently.", "She speaks the Telugu fluently."),
          ("They played **chess** till midnight.", "They played the chess till midnight.")],
         ["A meal made specific or described takes an article: the lunch we had at Rahul's, a working lunch, "
          "a heavy dinner.",
          "With the word language the article returns: the Tamil language.",
          "A game name used as an adjective goes with its noun: the chess tournament."]),
    rule('art-zero-general', 'No article: abstract and uncountable nouns used in general',
         "An abstract noun (honesty, patience, justice) or an uncountable noun (information, advice, furniture, "
         "equipment) used in a general sense takes no article. It takes **the** when a phrase makes it specific, "
         "and it never takes a or an.",
         [("**Patience** is essential in fieldwork.", "The patience is essential in fieldwork."),
          ("She gave me **useful advice**.", "She gave me a useful advice."),
          ("**The information** in your letter was correct.", "Information in your letter was correct.")],
         ["Some abstract nouns take a when described: a good education, a sound knowledge of tax law.",
          "For one unit of an uncountable noun, use a piece of or an item of: a piece of advice, an item of "
          "equipment."]),
    rule('art-zero-institution-purpose', 'School, hospital, prison: purpose versus building',
         "With school, college, hospital, prison, court, church and bed, no article means the place is used for "
         "its main purpose; **the** means the building, or one particular place, visited for another reason.",
         [("It is late; go to **bed**.", "It is late; go to the bed."),
          ("The mason went to **the school** to repair the roof.", "The mason went to school to repair the roof."),
          ("Visitors may go to **the prison** only on Sundays.", "Visitors may go to prison only on Sundays.")],
         ["Indian examinations follow British usage: in hospital, to hospital; American English says in the hospital.",
          "Home takes neither an article nor to after go or come: go home."]),
    S('how-asked', 'How it is asked',
      P("Articles appear in all three formats. SSC and clerk papers test single rules; officer papers put two "
        "articles in one blank pair or hide the error in a long segment. For a few, the few, a little and the "
        "little, see the Quantifiers note."),
      MCQ("Error spotting: an before 'useful', 'union' or 'European', or a before 'hour', 'honest' or 'MLA'; "
          "the keyed segment holds the article.",
          "Error spotting: the missing before a superlative, an ordinal or 'only'; distractors are the verb "
          "segments.",
          "Fill-in: the before rivers, oceans and ranges; trap options add the to a lake or a single peak.",
          "Sentence improvement: 'an advice', 'an equipment' becomes 'advice', 'a piece of equipment'.",
          "Error spotting: the before a meal, game or language used generally, or 'went to school' for a "
          "visitor; officer items use a double blank (first mention a, second mention the).")),
]
for sk, ol, sig in [
    ('art-a-an-sound', "a before a consonant sound, an before a vowel sound; pronunciation decides.",
     "an + useful/union/European; a + hour/honest/MLA"),
    ('art-the-identified', "the for unique things, second mention and nouns made specific by what follows.",
     "a/zero article before 'sun', a second mention or 'the X that …'"),
    ('art-the-superlative', "the before superlatives, ordinals, only and same.",
     "'first woman' or 'most reliable' without the; 'the most of'"),
    ('art-geography', "the before rivers, seas, ranges and island groups; none before single lakes, peaks and most countries.",
     "Godavari/Himalayas without the; 'the Lake Pichola'"),
    ('art-newspapers-instruments', "the before newspapers and instruments you play; no article before games.",
     "'plays tabla', 'the cricket', 'reads Indian Express'"),
    ('art-institutions', "the before names built from common nouns: the Supreme Court, the Reserve Bank of India.",
     "'Supreme Court'/'Constitution' without the; 'the NABARD'"),
    ('art-zero-meals-games-languages', "No article before meals, games and languages used in general.",
     "'the lunch', 'the chess', 'the Telugu'"),
    ('art-zero-general', "No article before abstract or uncountable nouns used in general; never a/an.",
     "'an advice', 'an equipment', 'the patience is'"),
    ('art-zero-institution-purpose', "school/hospital/prison/bed without the for their purpose; the for the building.",
     "'go to the bed'; visitor 'went to prison'"),
]:
    key(ART, sk, ol, sig)

notes = [note(
    ART, "Articles: a, an, the and no article", 'f9c12eec-a497-4d10-b219-2da6b28a92f7',
    "Choose a or an by the first sound, use the for what is unique or already identified, and leave nouns "
    "bare when they are meant in general.",
    REFS,
    [("a-an", "Which article goes before 'hour', 'MLA' and 'union'?",
      "An hour, an MLA (vowel sounds); a union (it begins with the sound 'you').", 'art-a-an-sound'),
     ("second-mention", "Which article does a noun take the second time it is mentioned?",
      "The: the reader now knows which one is meant.", 'art-the-identified'),
     ("most-of", "Is 'the most of the members' correct?",
      "No. Most meaning 'the majority of' takes no article: most of the members.", 'art-the-superlative'),
     ("rivers-lakes", "Which take the: rivers, ranges, single lakes or single peaks?",
      "Rivers and mountain ranges take the; single lakes and single peaks take none.", 'art-geography'),
     ("instrument-game", "Play the tabla or play tabla; play cricket or play the cricket?",
      "Play the tabla (instrument); play cricket (game).", 'art-newspapers-instruments'),
     ("advice", "Can advice, information or equipment take a or an?",
      "No. They are uncountable: use advice, or a piece of advice.", 'art-zero-general'),
     ("bed-school", "What does 'go to school' mean that 'go to the school' does not?",
      "Going as a pupil, for the school's purpose; 'the school' is the building, visited for another reason.",
      'art-zero-institution-purpose')],
    art)]

# ══ Quantifiers ═══════════════════════════════════════════════════════════════
QNT = 'eng-rule-quantifiers'
qnt = [
    rule('qnt-few', 'Few, a few, the few (countable nouns)',
         "With plural countable nouns, **few** means hardly any and sounds negative; **a few** means some, a "
         "small number, and sounds positive; **the few** means all of a small number, usually with a clause "
         "saying which.",
         [("**Few** members attended, so the meeting was adjourned.",
           "A few members attended, so the meeting was adjourned."),
          ("I have **a few** friends in Pune, so I am not lonely there.",
           "I have few friends in Pune, so I am not lonely there."),
          ("He lost **the few** coins he had.", "He lost a few coins he had.")],
         ["Quite a few means a fairly large number: Quite a few staff chose the scheme.",
          "Only a few and very few both stress how small the number is."],
         ("few", "Hardly any; stresses the lack. Negative in tone.",
          "a few", "Some, a small number; stresses that there are some. Positive in tone.",
          "Few points to absence; a few points to presence.",
          "Read the result clause: a bad outcome needs few, a good one a few.",
          "Writing 'a few' where the sentence goes on to complain about the shortage.")),
    rule('qnt-little', 'Little, a little, the little (uncountable nouns)',
         "The same pattern with uncountable nouns: **little** means hardly any (negative), **a little** means "
         "some (positive) and **the little** means all of a small amount.",
         [("There is **little** hope of rain, so farmers are worried.",
           "There is a little hope of rain, so farmers are worried."),
          ("Add **a little** salt; the dal is bland.", "Add little salt; the dal is bland."),
          ("She spent **the little** money she had on books.", "She spent a little money she had on books.")],
         ["Little as an adjective of size is a different word: a little girl, a little house.",
          "Little at the start of a sentence means 'not at all' and takes inversion: Little did he know."]),
    rule('qnt-much-many', 'Much and many',
         "**Many** goes with plural countable nouns and **much** with uncountable nouns. In formal English much "
         "is used mainly in negatives, questions and after too, so, as and how; in a plain affirmative prefer "
         "a great deal of.",
         [("There were **many** complaints about delays.", "There were much complaints about delays."),
          ("How **much** time do we have?", "How many time do we have?"),
          ("We do not have **much** information.", "We do not have many informations.")],
         ["Many a takes a singular noun and a singular verb: Many a candidate has failed this paper.",
          "Too much and so much are normal in affirmatives: You have taken too much leave."]),
    rule('qnt-some-any', 'Some and any',
         "Use **some** in affirmative sentences and in offers or requests that expect yes. Use **any** in "
         "negatives and questions, and in affirmatives that mean 'no matter which'.",
         [("Please give me **some** water.", "Please give me any water."),
          ("I did not get **any** reply.", "I did not get some reply."),
          ("**Any** graduate can apply for this post.", "Some graduate can apply for this post.")],
         ["Words with a negative sense take any: hardly any time, without any help.",
          "If-clauses usually take any: If you have any doubts, call me."]),
    rule('qnt-each-every', 'Each and every',
         "**Each** looks at members one by one and can refer to two or more; **every** looks at a whole group of "
         "three or more. Both take a singular noun and a singular verb.",
         [("She wore a bangle on **each** wrist.", "She wore a bangle on every wrist."),
          ("**Every** employee has a locker.", "Every employees have a locker."),
          ("**Each of** the officers has signed.", "Each of the officers have signed.")],
         ["Every is not followed directly by of: every one of the files, not every of the files.",
          "Every can take a number for intervals: every three months, every few days."],
         ("each", "Members taken one at a time; two or more.",
          "every", "All members of a group of three or more, taken together.",
          "Each works for two; every needs at least three.",
          "Two hands, two sides, two teams: use each.",
          "Writing 'every hand' or 'every of the files'.")),
    rule('qnt-less-fewer', 'Less and fewer',
         "**Fewer** goes with plural countable nouns and **less** with uncountable nouns. Amounts treated as one "
         "quantity, such as money, time, distance and weight, take less.",
         [("There were **fewer** accidents this year.", "There were less accidents this year."),
          ("The hostel used **less** water in May.", "The hostel used fewer water in May."),
          ("The trip takes **less than** three hours.", "The trip takes fewer than three hours.")],
         ["Lesser is an adjective (the lesser evil), not a comparative of quantity.",
          "Counted items take fewer than: fewer than 200 farmers, fewer than ten applicants."]),
    rule('qnt-number-of', 'A number of and the number of',
         "**A number of** means several and takes a plural verb. **The number of** means the total and takes a "
         "singular verb, because its subject is the word number.",
         [("**A number of** applicants **were** rejected.", "A number of applicants was rejected."),
          ("**The number of** applicants **has** doubled.", "The number of applicants have doubled.")],
         ["A large number of and a great number of follow the same pattern: plural verb."],
         ("a number of", "Several; the plural noun after of is the real subject.",
          "the number of", "The total count; 'number' is the singular subject.",
          "A number of takes a plural verb; the number of takes a singular one.",
          "Can you replace it with 'several'? Then the verb is plural.",
          "Writing 'the number of cases are rising'.")),
    rule('qnt-lot-of', 'A lot of, lots of and their formal alternatives',
         "**A lot of** and **lots of** go with both countable and uncountable nouns, and the verb agrees with the "
         "noun after of. Both are informal: in formal writing use many or a large number of (countable) and much "
         "or a great deal of (uncountable).",
         [("**A lot of** money **was** wasted.", "A lot of money were wasted."),
          ("**Lots of** people **were** waiting.", "Lots of people was waiting."),
          ("The scheme needs **a great deal of** funding.", "The scheme needs a great deal of volunteers.")],
         ["A lot without of is an adverb: She travels a lot.",
          "Plenty of works like a lot of and is neutral in register: plenty of time, plenty of seats."]),
    S('how-asked', 'How it is asked',
      P("Quantifiers are tested as countable versus uncountable, as positive versus negative sense, and through "
        "subject–verb agreement. Officer papers bury them in long segments and pair them with an agreement error."),
      MCQ("Fill-in: few or a few, little or a little, decided by whether the result clause is good or bad news.",
          "Error spotting: 'much complaints', 'less accidents', 'fewer water'; the keyed segment holds the "
          "quantifier.",
          "Error spotting: agreement after 'many a', 'each of', 'a number of' and 'the number of'.",
          "Sentence improvement: 'every of the files', 'without some explanation', 'lots of' in a formal report.",
          "Officer double blank: 'The number of … was' against 'A number of … were', where only one pair fits "
          "the meaning.")),
]
for sk, ol, sig in [
    ('qnt-few', "few = hardly any; a few = some; the few = all of a small number (countable).",
     "'a few' before a negative result; 'a few … he had'"),
    ('qnt-little', "little = hardly any; a little = some; the little = all of a small amount (uncountable).",
     "'a little hope, so worried'; 'add little salt'"),
    ('qnt-much-many', "many with countable plurals, much with uncountables; many a + singular verb.",
     "'much complaints', 'many a candidate have'"),
    ('qnt-some-any', "some in affirmatives and offers; any in negatives, questions and 'no matter which'.",
     "'did not get some', 'without some', 'give me any'"),
    ('qnt-each-every', "each for two or more one by one; every for three or more; both singular.",
     "'every wrist', 'each of the officers have', 'every of'"),
    ('qnt-less-fewer', "fewer with countable plurals, less with uncountables and single amounts.",
     "'less accidents', 'fewer water', 'less than 200 farmers'"),
    ('qnt-number-of', "a number of + plural verb; the number of + singular verb.",
     "'a number of … was', 'the number of … have'"),
    ('qnt-lot-of', "a lot of/lots of: verb agrees with the noun after of; informal register.",
     "'a lot of money were', 'a great deal of volunteers'"),
]:
    key(QNT, sk, ol, sig)

notes.append(manual_note(
    QNT, "Quantifiers: few, little, much, many, some, any and their pairs",
    "Grammar", "Quantifiers (few, little, much, many, some, any)",
    "Few and many count; little and much measure. The article changes the sense: a few means some, few "
    "means hardly any, the few means all of a small number.",
    [("few-a-few", "Few members came; a few members came. Which sentence is negative?",
      "Few members came: it means hardly any came.", 'qnt-few'),
     ("the-little", "What does 'the little money he had' mean?",
      "All of the small amount he had.", 'qnt-little'),
     ("many-a", "Which verb follows 'many a candidate'?",
      "A singular verb: Many a candidate has failed.", 'qnt-much-many'),
     ("without-any", "Which quantifier follows 'without' or 'hardly'?",
      "Any: without any help, hardly any time.", 'qnt-some-any'),
     ("each-two", "Which word fits two items: each or every?",
      "Each. Every needs a group of three or more.", 'qnt-each-every'),
     ("less-fewer", "Fewer or less with 'accidents', 'water' and 'three hours'?",
      "Fewer accidents; less water; less than three hours (one amount of time).", 'qnt-less-fewer'),
     ("number-of", "Which takes a singular verb: a number of or the number of?",
      "The number of (the total). A number of means several and takes a plural verb.", 'qnt-number-of')],
    qnt))

# ══ Prepositions ══════════════════════════════════════════════════════════════
PRP = 'eng-rule-prepositions'
prp = [
    rule('prp-at-on-in-time', 'Time: at, on, in',
         "**At** for clock times and points in the day (at 9.30, at noon, at night); **on** for days and dates "
         "(on Monday, on 15 August); **in** for months, years, seasons, centuries and parts of the day "
         "(in May, in 2025, in the evening).",
         [("The office opens **at** 9.30.", "The office opens on 9.30."),
          ("We met **on** Friday morning.", "We met in Friday morning."),
          ("He retired **in** 2019.", "He retired on 2019.")],
         ["No preposition before this, next, last and every: next Monday, every year.",
          "On time means punctual; in time means early enough.",
          "A particular morning or evening takes on: on a cold morning in January."]),
    rule('prp-since-for', 'Since and for',
         "**Since** gives the starting point and **for** gives the length of time. With an action that continues "
         "to now, both need a perfect tense: has worked since 2018, has lived here for six years.",
         [("She has worked here **since** 2018.", "She has worked here from 2018."),
          ("They have lived in Nagpur **for** six years.", "They have lived in Nagpur since six years."),
          ("I have been unwell **since** Monday.", "I have been unwell from Monday.")],
         ["For also goes with the simple past for a finished period: She worked there for six years.",
          "From … to marks both ends of a period: from 2018 to 2022."],
         ("since", "A starting point in time: since 2018, since Monday, since the floods.",
          "for", "A length of time: for six years, for two weeks.",
          "Since answers 'from when?'; for answers 'how long?'.",
          "If 'ago' could follow the time phrase, use for.",
          "Writing 'since five years' or 'from Monday' with a perfect tense.")),
    rule('prp-by-till-until', 'By, till and until',
         "**By** means not later than and marks a deadline; **till** and **until** mean up to a time, with the "
         "action going on until then.",
         [("Submit the form **by** Friday.", "Submit the form till Friday."),
          ("The shop stays open **until** ten.", "The shop stays open by ten."),
          ("Wait here **till** I return.", "Wait here by I return.")],
         ["Till and until mean the same; until is more formal and begins a sentence more naturally.",
          "Not … until means only at that time: The results will not be out until June."]),
    rule('prp-in-at-on-place', 'Place: in, at, on',
         "**In** for enclosed spaces and large areas (in the room, in Bihar); **at** for a point or a place used "
         "for an activity (at the gate, at the airport, at a bank); **on** for surfaces and lines (on the wall, "
         "on the highway).",
         [("She lives **in** Lucknow.", "She lives at Lucknow."),
          ("Wait for me **at** the bus stop.", "Wait for me in the bus stop."),
          ("The notice is **on** the wall.", "The notice is in the wall.")],
         ["Vehicles: in a car or a taxi, but on a bus, a train, a plane or a bike.",
          "At home, at work, at school; in bed, and in hospital in British usage."]),
    rule('prp-into-onto', 'Into and onto: movement',
         "**Into** and **onto** show movement that ends inside or on top of something; **in** and **on** show "
         "position. After verbs of motion (jump, fall, pour, throw, climb) use into or onto.",
         [("He jumped **into** the river.", "He jumped in the river."),
          ("Pour the milk **into** the jug.", "Pour the milk in the jug."),
          ("The cat climbed **onto** the roof.", "The cat climbed in the roof.")],
         ["Arrive never takes into or to: arrive in a city or country, arrive at a station or building.",
          "Put takes in or on for position: put the file in the drawer."]),
    rule('prp-between-among', 'Between and among',
         "**Between** is for two people or things, or for several seen as separate individuals; **among** is "
         "for a group or mass seen together.",
         [("Divide the sweets **between** the two children.", "Divide the sweets among the two children."),
          ("There was unrest **among** the workers.", "There was unrest between the workers."),
          ("Keep this **between** you and me.", "Keep this between you and I.")],
         ["Between takes the object form of a pronoun: between you and me, between him and her.",
          "Between is used for one-to-one links even among more than two: a treaty between three nations."],
         ("between", "Two people or things, or members seen one-to-one.",
          "among", "Within a group or mass seen as a whole.",
          "Between separates individuals; among surrounds a group.",
          "Count them: two means between.",
          "Writing 'among the two' or 'between you and I'.")),
    rule('prp-beside-besides', 'Beside and besides',
         "**Beside** means next to. **Besides** means in addition to, or, at the start of a sentence, moreover.",
         [("She sat **beside** the window.", "She sat besides the window."),
          ("**Besides** English, he speaks Odia.", "Beside English, he speaks Odia.")],
         ["Beside the point is a fixed phrase meaning irrelevant.",
          "Besides as a sentence adverb: Besides, the fee is refundable."],
         ("beside", "Next to; at the side of.",
          "besides", "In addition to; also, moreover.",
          "Beside is place; besides is addition.",
          "Swap in 'next to'; if it fits, use beside.",
          "Writing 'beside his salary, he gets a car'.")),
    rule('prp-fixed-verbs', 'Fixed prepositions after verbs',
         "Many verbs take one fixed preposition (prefer … to, congratulate … on, insist on, depend on), and "
         "some take none. **Comprise** and **discuss** take a direct object: the panel comprises three judges; "
         "we discussed the plan.",
         [("The panel **comprises** three judges.", "The panel comprises of three judges."),
          ("We **discussed** the proposal.", "We discussed about the proposal."),
          ("I **prefer** tea **to** coffee.", "I prefer tea than coffee."),
          ("They **congratulated** her **on** her promotion.", "They congratulated her for her promotion.")],
         ["Is composed of and consists of take of; comprises does not.",
          "Prefer + -ing takes to (prefer walking to driving); prefer + to-infinitive takes rather than."]),
    rule('prp-fixed-adj-noun', 'Fixed prepositions after adjectives and nouns',
         "Adjectives and nouns also fix their preposition: afraid of, capable of, interested in, demand for. "
         "Comparatives ending in -ior (superior, inferior, senior, junior, prior) take **to**, never than.",
         [("She is **afraid of** dogs.", "She is afraid from dogs."),
          ("This model is **superior to** the old one.", "This model is superior than the old one."),
          ("There is a high **demand for** nurses.", "There is a high demand of nurses.")],
         ["Preferable also takes to, and is not used with more: walking is preferable to driving.",
          "Good at, kind to, responsible for, interested in: learn them as pairs."]),
    rule('prp-no-preposition', 'No preposition: enter, reach, attack, resemble',
         "**Enter, reach, attack** and **resemble** take a direct object with no preposition: enter the hall, "
         "reach Shimla, attack the post, resemble her mother.",
         [("He **entered** the hall quietly.", "He entered into the hall quietly."),
          ("We **reached** Shimla at dawn.", "We reached at Shimla at dawn."),
          ("The child **resembles** her mother.", "The child resembles with her mother."),
          ("The rebels **attacked** the post.", "The rebels attacked on the post.")],
         ["Enter into is correct with an agreement, contract or discussion: enter into a contract.",
          "The noun takes a preposition where the verb does not: an attack on the post, an entry into politics."]),
    S('how-asked', 'How it is asked',
      P("Prepositions are the most frequent single-word fill-in in clerk and SSC papers. Officer papers test fixed "
        "pairs inside long sentences and the verbs that take no preposition at all."),
      MCQ("Fill-in: at, on or in before a time, a day or a year; trap options use by or since.",
          "Error spotting: 'since six years', 'from Monday' with a perfect tense, 'by ten' for duration.",
          "Error spotting: 'comprises of', 'discussed about', 'superior than', 'demand of'.",
          "Error spotting: a preposition after enter, reach, attack or resemble.",
          "Sentence improvement: 'besides the point', 'between you and I', 'threw it in the river'; officer "
          "items combine two prepositions in one double blank.")),
]
for sk, ol, sig in [
    ('prp-at-on-in-time', "at for clock times, on for days and dates, in for months, years and longer periods.",
     "'on 9.30', 'in 4 March', 'on next Monday'"),
    ('prp-since-for', "since + starting point, for + length of time; perfect tense for actions continuing to now.",
     "'since six years', 'from Monday' with a perfect"),
    ('prp-by-till-until', "by = not later than; till/until = up to, with the action continuing.",
     "'till Friday' for a deadline; 'open by ten'"),
    ('prp-in-at-on-place', "in for enclosed spaces and large areas, at for points, on for surfaces and lines.",
     "'at Lucknow', 'in the notice board', 'in a bus'"),
    ('prp-into-onto', "into/onto after verbs of movement; in/on for position; arrive in/at.",
     "'jumped in the river', 'arrived into Delhi'"),
    ('prp-between-among', "between for two or one-to-one; among for a group; between you and me.",
     "'among the two', 'between the workers', 'you and I'"),
    ('prp-beside-besides', "beside = next to; besides = in addition to.",
     "'besides the window', 'beside English'"),
    ('prp-fixed-verbs', "comprise and discuss take no preposition; prefer … to; congratulate … on.",
     "'comprises of', 'discussed about', 'prefer … than'"),
    ('prp-fixed-adj-noun', "-ior comparatives take to; afraid of, demand for, interested in.",
     "'superior than', 'demand of', 'afraid from'"),
    ('prp-no-preposition', "enter, reach, attack and resemble take a direct object.",
     "'entered into the hall', 'reached at', 'resembles with'"),
]:
    key(PRP, sk, ol, sig)

notes.append(manual_note(
    PRP, "Prepositions: time, place and fixed pairs",
    "Fill in the Blanks", "Preposition and phrasal completion",
    "At for clock times, on for days, in for longer periods; since for a starting point, for a length; and "
    "learn fixed pairs: superior to, afraid of, no preposition after enter or reach.",
    [("at-on-in", "Which preposition goes with a clock time, a date and a year?",
      "At 9.30; on 15 August; in 2025.", 'prp-at-on-in-time'),
     ("since-for", "Since six years or for six years?",
      "For six years (a length). Since needs a starting point: since 2019.", 'prp-since-for'),
     ("by-till", "Which marks a deadline: by or till?",
      "By (not later than). Till means the action continues up to that time.", 'prp-by-till-until'),
     ("between-you-and-me", "Between you and I or between you and me?",
      "Between you and me: a preposition takes the object form.", 'prp-between-among'),
     ("comprise", "Is 'the board comprises of nine members' correct?",
      "No. Comprise takes no of: the board comprises nine members.", 'prp-fixed-verbs'),
     ("superior-to", "Which preposition follows superior, senior and prior?",
      "To, never than: superior to, senior to, prior to.", 'prp-fixed-adj-noun'),
     ("enter-reach", "Which of these take no preposition: enter, reach, arrive, resemble?",
      "Enter, reach and resemble. Arrive takes in or at.", 'prp-no-preposition')],
    prp))

# ── checks: rule-card shape (CE1-a) ────────────────────────────────────────────
KEY_RE = re.compile(r'^[a-z][a-z0-9-]{1,63}$')
for n in notes:
    keys = [s['key'] for s in n['sections']]
    assert len(keys) == len(set(keys)), n['card_code']
    assert all(KEY_RE.match(k) for k in keys), n['card_code']
    assert keys[-1] == 'how-asked', n['card_code']
    rules = keys[:-1]
    assert 7 <= len(rules) <= 12, (n['card_code'], len(rules))
    assert set(rules) == {sk for (c, sk) in KEYS if c == n['card_code']}, n['card_code']
    assert 6 <= len(n['remember']) <= 8, n['card_code']
    assert all(r['section_key'] in rules for r in n['remember']), n['card_code']

# CE3-d: the catalogue row's exams (ifsca-grade-a) applies to note() output too.
for n in notes:
    n['exams'] = list(ENGLISH_EXAMS)

print(finalize(notes, BASE / 'notes', today=TODAY))

with open(BASE / 'rule_keys.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f)
    w.writerow(['card_code', 'section_key', 'rule_one_line', 'microtopic_name', 'typical_error_signal'])
    for n in notes:
        for s in n['sections'][:-1]:
            ol, sig = KEYS[(n['card_code'], s['key'])]
            w.writerow([n['card_code'], s['key'], ol, n['topic_ref']['microtopic_name'], sig])

subprocess.run([sys.executable, str(BASE.parents[2] / 'notes-gen' / 'render.py'), str(BASE / 'notes'),
                'English Language rule cards', str(BASE / 'preview.html')], check=True)
