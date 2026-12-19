"""QRE-ENG-REF-CLZ builder (EN-REF-1): Cloze — 4 microtopics × 40 (16 · 16 · 8).

Calibrated (pattern / difficulty only) against the coaching reference set; every passage and sentence
here is original. Multi-blank passage cloze is built as 10 passages × 4 blanks sharing a
``stimulus_group`` (family = the passage); connector items name the transition they test; single- and
double-blank items are vocabulary items (family = the item).
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from enref_common import EnBatch  # noqa: E402

X = EnBatch("CLZ")

CT = "eng-connector-and-transition-cloze-adcb36dd"
DB = "eng-double-blank-sentence-completion-86aae4e4"
MP = "eng-multi-blank-passage-cloze-85f89037"
SB = "eng-single-blank-contextual-cloze-cd934632"

CT_LEAD = "Choose the most appropriate connector for the blank."
DB_LEAD = "Choose the pair of words that best fills the two blanks in the sentence, in order."
SB_LEAD = "Choose the word that best fills the blank in the passage."
MP_LEAD = ("In the passage below, some blanks are numbered. Read the passage and choose the most appropriate "
           "option for the blank asked about.")


def M(rule, text, key, wrongs, why):
    return ("M", rule, text, key, wrongs, why)


# ════════════════════════ Connector and transition cloze ════════════════════════
R_CT = {
    "ct-result": ("Result: consequently / as a result / accordingly / hence — the second sentence follows from the first", "A contrast word where the outcome is expected."),
    "ct-contrast": ("Contrast: however / yet / nonetheless / in reality / on the other hand — the second sentence goes against the first", "A result word where the outcome is unexpected."),
    "ct-addition": ("Addition: moreover / in addition / furthermore / besides / what is more — a second point in the same direction", "A contrast word between two points that agree."),
    "ct-example": ("Example: for instance / for example / to illustrate — the second sentence is a case of the first", "A result word before an example."),
    "ct-sequence": ("Sequence: then / afterwards / subsequently / thereafter / eventually — the next step in time", "A contrast word between two steps."),
    "ct-summary": ("Summary: in short / all in all / in conclusion — the sentence sums up what came before", "An example word before a summing-up."),
    "ct-clarification": ("Clarification: in other words / that is — the second sentence restates the first in plainer terms", "A contrast or example word before a restatement."),
    "ct-simultaneous": ("Same time: meanwhile / simultaneously — two things happen at once", "A result word between two parallel actions."),
}
ROWS_CT = [
    # B1 · L1
    M("ct-result", "The bus broke down on the highway. ______, we reached the wedding two hours late.", "Consequently",
      [("However", "being late is expected after a breakdown"), ("For instance", "the lateness is not an example"), ("Meanwhile", "the lateness came after the breakdown, not at the same time")], "Lateness is the result of the breakdown."),
    M("ct-contrast", "Ravi practised every day for the race. ______, he finished only fifth.", "However",
      [("Therefore", "practice does not cause a poor finish"), ("For example", "the result is not an example"), ("Moreover", "the result does not add to the practice")], "A poor finish after daily practice is unexpected."),
    M("ct-addition", "The new library is spacious. ______, it stays open till ten at night.", "Moreover",
      [("However", "the two points both praise the library"), ("Therefore", "the hours do not follow from the space"), ("In contrast", "the two points agree")], "A second point in the library's favour."),
    M("ct-example", "Many fruits are rich in vitamin C. ______, a single orange gives most of a day's need.", "For instance",
      [("However", "the orange supports the first sentence"), ("Otherwise", "there is no alternative"), ("Nevertheless", "the orange supports the first sentence")], "The orange is an example."),
    M("ct-sequence", "First, wash the rice in cold water. ______, soak it for twenty minutes.", "Then",
      [("However", "the steps do not contrast"), ("Therefore", "soaking does not follow logically from washing"), ("For example", "soaking is not an example of washing")], "The next step in order."),
    M("ct-summary", "We packed food, water, maps and torches. ______, we were ready for the trek.", "In short",
      [("However", "being ready agrees with the packing"), ("For instance", "being ready is not an example"), ("Otherwise", "there is no alternative")], "The second sentence sums up the first."),
    M("ct-clarification", "The doctor said the tumour was benign. ______, it was not cancerous.", "In other words",
      [("However", "the second sentence agrees with the first"), ("For example", "the second sentence restates, it does not illustrate"), ("Otherwise", "there is no alternative")], "'Benign' restated in plain words."),
    M("ct-simultaneous", "The guests chatted in the garden. ______, the cooks prepared dinner in the kitchen.", "Meanwhile",
      [("Therefore", "the cooking is not caused by the chatting"), ("For example", "the cooking is not an example of chatting"), ("In conclusion", "the second sentence does not sum up")], "Two actions at the same time."),
    # B1 · L2
    M("ct-result", "The river rose above the danger mark. ______, the villages on its banks were evacuated.", "As a result",
      [("Nevertheless", "evacuation is the expected response"), ("In other words", "evacuation is not a restatement"), ("For instance", "evacuation is not an example")], "Evacuation follows from the rising river."),
    M("ct-contrast", "Most people expected the new film to fail. ______, it became the year's biggest hit.", "Yet",
      [("Hence", "success does not follow from expected failure"), ("Besides", "the second point does not add to the first"), ("For example", "success is not an example of failure")], "The success goes against the expectation."),
    M("ct-addition", "The scheme gives farmers cheap loans. ______, it offers free training in modern methods.", "In addition",
      [("On the other hand", "the two benefits do not contrast"), ("Consequently", "training does not follow from loans"), ("Instead", "training does not replace the loans")], "A second benefit."),
    M("ct-example", "Some birds cannot fly. ______, the ostrich runs fast but never takes to the air.", "For example",
      [("However", "the ostrich supports the first sentence"), ("Hence", "the ostrich is not a result"), ("Meanwhile", "there is no second action at the same time")], "The ostrich is a case of a flightless bird."),
    M("ct-sequence", "The candidates first take a written test. ______, those who pass it are called for an interview.", "Afterwards",
      [("Nevertheless", "the interview does not go against the test"), ("For instance", "the interview is not an example"), ("In other words", "the interview is not a restatement")], "The next stage."),
    M("ct-summary", "The plan is cheap, quick and easy to run. ______, it is the best option we have.", "In short",
      [("However", "the conclusion agrees with the points"), ("For example", "the conclusion is not an example"), ("Meanwhile", "there is no second action")], "The verdict sums up the three points."),
    M("ct-clarification", "The bridge is closed to heavy vehicles. ______, trucks and buses must take the old road.", "In other words",
      [("However", "the second sentence agrees with the first"), ("Meanwhile", "nothing happens at the same time"), ("On the contrary", "nothing is denied")], "The rule restated in practical terms."),
    M("ct-simultaneous", "The firemen fought the blaze for hours. ______, the police kept the crowd away.", "Meanwhile",
      [("Therefore", "crowd control is not caused by the firefighting"), ("For instance", "crowd control is not an example"), ("In short", "the second sentence does not sum up")], "Two actions at the same time."),
    # B2 · L2
    M("ct-result", "The company lost its biggest client in March. ______, it had to cut costs sharply.", "Consequently",
      [("Nevertheless", "cost-cutting is the expected outcome"), ("Similarly", "nothing is being compared"), ("For instance", "cost-cutting is not an example")], "Cost-cutting follows from the loss."),
    M("ct-contrast", "The task looked simple on paper. ______, it took the team three weeks.", "In reality",
      [("Accordingly", "three weeks does not follow from 'simple'"), ("Likewise", "nothing is being compared"), ("For example", "the delay is not an example")], "The real difficulty contrasts with the paper view."),
    M("ct-addition", "The new phone has a larger screen. ______, its battery lasts longer than before.", "Furthermore",
      [("Nonetheless", "the two improvements agree"), ("Hence", "battery life does not follow from screen size"), ("Instead", "the battery does not replace the screen")], "A second improvement."),
    M("ct-example", "Several states have banned plastic bags. ______, Maharashtra imposed a ban in 2018.", "For instance",
      [("Nevertheless", "the ban supports the first sentence"), ("Therefore", "the ban is a case, not a result"), ("In contrast", "the ban agrees with the first sentence")], "Maharashtra is one such state."),
    M("ct-sequence", "The minister laid the foundation stone in 2019. ______, the building was opened in 2023.", "Subsequently",
      [("Nevertheless", "the opening does not go against the foundation"), ("For example", "the opening is not an example"), ("In other words", "the opening is not a restatement")], "A later event in time."),
    M("ct-summary", "Prices are rising, jobs are scarce and savings are shrinking. ______, ordinary families are under great strain.", "All in all",
      [("However", "the strain agrees with the points"), ("For instance", "the strain is not an example"), ("Meanwhile", "there is no second action at the same time")], "The last sentence sums up."),
    M("ct-clarification", "The officer was asked to 'step aside' from the inquiry. ______, he was removed from it.", "In other words",
      [("Moreover", "removal is not an extra point"), ("Nevertheless", "removal does not go against stepping aside"), ("For instance", "removal is not an example")], "The polite phrase restated plainly."),
    M("ct-simultaneous", "The engineers repaired the main pipeline. ______, tankers supplied water to the colony.", "Meanwhile",
      [("In conclusion", "the second sentence does not sum up"), ("For example", "the tankers are not an example of repair"), ("Likewise", "the two actions are not similar")], "Supply continued during the repair."),
    # B2 · L3
    M("ct-result", "The witness changed his statement twice. ______, the court refused to rely on his evidence.", "Accordingly",
      [("Nonetheless", "refusing to rely on him is expected"), ("Similarly", "nothing is being compared"), ("For instance", "the refusal is not an example")], "The refusal follows from the changes."),
    M("ct-contrast", "The scheme was well funded. ______, it failed because no one explained it to the villagers.", "Nonetheless",
      [("Hence", "failure does not follow from good funding"), ("Likewise", "nothing is being compared"), ("Furthermore", "failure does not add to good funding")], "Failure despite funding."),
    M("ct-addition", "Regular exercise strengthens the heart. ______, it improves mood and sleep.", "Besides",
      [("Conversely", "the two benefits agree"), ("Thus", "better mood does not follow from a stronger heart"), ("Otherwise", "there is no alternative")], "A further benefit."),
    M("ct-example", "Some words have changed meaning over time. ______, 'nice' once meant 'foolish'.", "To illustrate",
      [("Nevertheless", "the example supports the first sentence"), ("Consequently", "the example is not a result"), ("Meanwhile", "there is no second action")], "'nice' is a case of changed meaning."),
    M("ct-sequence", "The bill was passed by the Lok Sabha in July. ______, the Rajya Sabha approved it in August.", "Thereafter",
      [("Conversely", "approval does not oppose passage"), ("For instance", "approval is not an example"), ("In short", "the second sentence does not sum up")], "The next stage in time."),
    M("ct-summary", "The report finds the roads poor, the hospitals understaffed and the schools crowded. ______, the district needs urgent investment.", "In conclusion",
      [("For instance", "the need is not an example"), ("Meanwhile", "there is no second action at the same time"), ("Conversely", "the need agrees with the findings")], "The final verdict on the findings."),
    M("ct-clarification", "The new rule is 'revenue-neutral'. ______, it will neither raise nor lower the government's income.", "That is",
      [("However", "the second sentence agrees with the first"), ("Similarly", "nothing is being compared"), ("Meanwhile", "nothing happens at the same time")], "The term explained."),
    M("ct-simultaneous", "The patient slept for most of the afternoon. ______, his family waited anxiously outside.", "Meanwhile",
      [("Therefore", "the waiting is not caused by the sleep"), ("For instance", "the waiting is not an example"), ("In short", "the second sentence does not sum up")], "Two things at the same time."),
    # B3 · L3
    M("ct-result", "The evidence of tampering was overwhelming. ______, the election in that ward was declared void.", "Hence",
      [("Nonetheless", "voiding the election is expected"), ("Conversely", "nothing is reversed"), ("For instance", "the decision is not an example")], "The decision follows from the evidence."),
    M("ct-contrast", "Critics called the reform hasty. ______, its supporters argued that delay would cost lives.", "On the other hand",
      [("Consequently", "the supporters' view does not follow from the critics'"), ("For instance", "the supporters' view is not an example"), ("In other words", "the supporters' view is not a restatement")], "The opposing view."),
    M("ct-addition", "The treaty secures the border. ______, it opens new routes for trade.", "What is more",
      [("Even so", "the second benefit does not go against the first"), ("Hence", "trade routes do not follow from border security"), ("Instead", "the trade routes do not replace security")], "A further benefit."),
    M("ct-example", "Many Indian languages borrow freely from one another. ______, Marathi has absorbed hundreds of Persian words.", "For instance",
      [("Nevertheless", "the example supports the first sentence"), ("Conversely", "the example agrees with the first sentence"), ("In short", "the example does not sum up")], "Marathi is a case of borrowing."),
    M("ct-sequence", "The committee studied the complaints for six months. ______, it published a report recommending reforms.", "Eventually",
      [("Conversely", "the report does not reverse the study"), ("For example", "the report is not an example"), ("In other words", "the report is not a restatement")], "The end of a long process."),
    M("ct-summary", "The study had a small sample, no control group and a short time frame. ______, its findings should be treated with caution.", "In short",
      [("For instance", "the caution is not an example"), ("Meanwhile", "there is no second action at the same time"), ("Conversely", "the caution agrees with the flaws")], "The flaws summed up into a verdict."),
    M("ct-clarification", "The firm operates on a 'just-in-time' basis. ______, it keeps almost no stock and orders parts only when they are needed.", "In other words",
      [("Nonetheless", "the second sentence agrees with the first"), ("Conversely", "nothing is reversed"), ("For instance", "the sentence explains the term rather than giving a case")], "The term explained."),
    M("ct-simultaneous", "The rescue boats searched the flooded streets. ______, volunteers set up kitchens in the school building.", "Simultaneously",
      [("In conclusion", "the second sentence does not sum up"), ("Conversely", "the two actions do not oppose each other"), ("For example", "the kitchens are not an example of searching")], "Two efforts at the same time."),
]

# ════════════════════════ Double-blank sentence completion ════════════════════════
R_DB = {"*": ("Fill each blank in turn: the first word must fit the sentence's logic, and the second must follow from it", "A pair where one word fits and the other contradicts it.")}


def D(key, sent, wrongs, why):
    return ("V", key, DB_LEAD + "\n\n" + sent, key, wrongs, why)


ROWS_DB = [
    # B1 · L1
    D("sowed, harvested", "The farmer ______ the seeds in June and ______ the crop in October.",
      [("harvested, sowed", "seeds are sown, crops harvested"), ("sold, bought", "one does not buy one's own crop"), ("ate, planted", "a crop is not planted in October after sowing")], "Seeds are sown; the crop is harvested later."),
    D("cold, wear", "It was so ______ outside that we had to ______ our coats.",
      [("hot, wear", "heat is no reason to wear coats"), ("cold, remove", "cold is no reason to remove coats"), ("warm, button", "warmth is no reason to button coats")], "Cold → wear coats."),
    D("crying, hungry", "The baby was ______ because it was ______.",
      [("laughing, hungry", "hunger does not make a baby laugh"), ("crying, full", "a full baby has no reason to cry"), ("sleeping, shouting", "a baby cannot sleep because it shouts")], "Hunger makes a baby cry."),
    D("open, stuffy", "Please ______ the window; the room is too ______.",
      [("close, stuffy", "closing would make it stuffier"), ("open, cold", "opening would make it colder"), ("shut, hot", "shutting would make it hotter")], "A stuffy room needs an open window."),
    D("kind, cross", "The ______ boy helped the old woman ______ the road.",
      [("cruel, cross", "a cruel boy would not help"), ("kind, sleep", "one does not sleep a road"), ("lazy, build", "one does not help someone build a road here")], "A kind act: helping her cross."),
    D("studied, passed", "She ______ hard, so she ______ the exam.",
      [("studied, failed", "study does not lead to failure"), ("slept, passed", "sleeping hard does not explain passing"), ("rested, topped", "resting does not explain topping")], "Study → pass."),
    D("rises, sets", "The sun ______ in the east and ______ in the west.",
      [("sets, rises", "the sun rises in the east"), ("shines, rises", "the sun does not rise in the west"), ("rises, melts", "the sun does not melt in the west")], "Fact."),
    D("won, played", "We ______ the match because our team ______ better.",
      [("lost, played", "playing better does not lose a match"), ("won, slept", "sleeping better does not win a match"), ("lost, scored", "scoring better does not lose a match")], "Playing better → winning."),
    # B1 · L2
    D("inaugurated, thanked", "The minister ______ the new hospital and ______ the doctors for their service.",
      [("demolished, thanked", "a new hospital is not demolished"), ("inaugurated, scolded", "service is not scolded"), ("closed, punished", "service is not punished")], "Opening a hospital and thanking its doctors."),
    D("crowded, slowly", "The road was ______, so the bus moved very ______.",
      [("empty, slowly", "an empty road does not slow a bus"), ("crowded, quickly", "a crowded road does not speed a bus"), ("clear, late", "'moved very late' is not a manner of moving")], "Crowded → slow."),
    D("full, finished", "Although he was ______, he ______ the whole meal.",
      [("hungry, finished", "no contrast with 'although'"), ("full, refused", "no contrast with 'although'"), ("starving, ate", "no contrast with 'although'")], "Finishing a meal while full is the contrast."),
    D("caught, sent", "The thief was ______ by the police and ______ to jail.",
      [("caught, invited", "a thief is not invited to jail"), ("praised, sent", "the police do not praise a thief"), ("helped, welcomed", "neither fits arrest")], "Caught → sent to jail."),
    D("heavy, flooded", "The ______ rain ______ the low-lying areas.",
      [("light, flooded", "light rain does not flood"), ("heavy, dried", "rain does not dry land"), ("gentle, destroyed", "gentle rain does not destroy")], "Heavy rain floods."),
    D("delighted, won", "She was ______ to hear that her friend had ______ the scholarship.",
      [("sad, won", "a friend's success is not sad news"), ("delighted, lost", "a friend's loss is not delightful"), ("delighted, failed", "a friend's failure is not delightful")], "Good news → delight."),
    D("closed, wait", "The shop was ______, so we had to ______ till morning.",
      [("open, wait", "an open shop needs no waiting"), ("closed, enter", "one cannot enter a closed shop"), ("busy, sleep", "a busy shop does not make one sleep till morning")], "Closed → wait."),
    D("salty, more", "Because the soup was too ______, the child added ______ water.",
      [("salty, less", "less water would not dilute it"), ("bland, more", "water makes bland soup blander"), ("sweet, no", "adding no water is not adding water")], "Too salty → dilute."),
    # B2 · L2
    D("theory, confirmed", "The scientist's ______ was finally ______ by the experiment.",
      [("theory, eaten", "a theory cannot be eaten"), ("kitchen, confirmed", "a kitchen is not confirmed by an experiment"), ("lunch, proved", "a lunch is not proved")], "An experiment confirms a theory."),
    D("acquitted, weak", "The court ______ the accused because the evidence was ______.",
      [("convicted, weak", "weak evidence does not convict"), ("acquitted, strong", "strong evidence does not acquit"), ("punished, missing", "missing evidence does not punish")], "Weak evidence → acquittal."),
    D("reduce, protect", "The new rule is meant to ______ pollution and ______ public health.",
      [("increase, protect", "a rule would not aim to increase pollution"), ("reduce, harm", "a rule would not aim to harm health"), ("spread, damage", "neither is a rule's aim")], "Less pollution, better health."),
    D("dull, yawned", "Her speech was so ______ that the audience ______ throughout.",
      [("dull, cheered", "a dull speech is not cheered"), ("lively, yawned", "a lively speech does not cause yawning"), ("funny, slept", "a funny speech does not send people to sleep")], "Dull → yawns."),
    D("rise, increases", "Prices ______ when supply falls and demand ______.",
      [("fall, increases", "less supply with more demand pushes prices up"), ("drop, rises", "less supply with more demand pushes prices up"), ("vanish, sleeps", "neither word fits")], "Scarcity and demand raise prices."),
    D("increased, cutting", "The company ______ its profits by ______ costs.",
      [("increased, raising", "raising costs does not raise profits"), ("reduced, cutting", "cutting costs does not reduce profits"), ("lost, saving", "saving does not lose profits")], "Cutting costs raises profits."),
    D("unreliable, rejected", "The witness was ______, so the judge ______ his statement.",
      [("unreliable, accepted", "an unreliable statement is not accepted"), ("honest, rejected", "an honest statement is not rejected for that reason"), ("truthful, ignored", "truthfulness is no reason to ignore")], "Unreliable → rejected."),
    D("turns, falls", "Water ______ into ice when the temperature ______ below zero.",
      [("turns, rises", "a temperature cannot rise below zero"), ("melts, falls", "water does not melt into ice"), ("boils, drops", "water does not boil into ice")], "Fact."),
    # B2 · L3
    D("deadlock, refused", "The negotiations reached a ______, and both sides ______ to meet again.",
      [("breakthrough, refused", "a breakthrough is no reason to refuse to meet"), ("deadlock, rushed", "a deadlock is no reason to rush"), ("settlement, declined", "a settlement is no reason to decline")], "Deadlock → refusal."),
    D("insensitive, sparked", "The minister's ______ remarks ______ widespread protests.",
      [("kind, sparked", "kind remarks do not spark protests"), ("insensitive, prevented", "insensitive remarks do not prevent protests"), ("tactful, caused", "tactful remarks do not cause protests")], "Insensitivity → protests."),
    D("thrifty, saved", "Being ______, she ______ every rupee she earned.",
      [("thrifty, wasted", "a thrifty person does not waste"), ("extravagant, saved", "an extravagant person does not save"), ("generous, hoarded", "a generous person does not hoard")], "Thrift → saving."),
    D("construction, displaced", "The ______ of the dam ______ thousands of villagers.",
      [("construction, invented", "villagers are not invented"), ("painting, displaced", "painting a dam does not displace people"), ("colour, uprooted", "a colour cannot uproot people")], "Building a dam displaces people."),
    D("humble, won", "His ______ attitude ______ him many friends.",
      [("arrogant, won", "arrogance does not win friends"), ("humble, lost", "humility does not lose friends"), ("rude, gained", "rudeness does not gain friends")], "Humility wins friends."),
    D("rejected, costly", "The plan was ______ because it was too ______.",
      [("approved, costly", "cost is no reason to approve"), ("rejected, cheap", "being cheap is no reason to reject"), ("accepted, expensive", "expense is no reason to accept")], "Too costly → rejected."),
    D("diagnosed, saved", "The doctor ______ the disease early and ______ the patient's life.",
      [("diagnosed, ended", "early diagnosis does not end a life"), ("missed, saved", "a missed disease does not save a life"), ("caused, protected", "a doctor does not cause the disease")], "Early diagnosis saves lives."),
    D("unites, promotes", "The festival ______ people of all faiths and ______ communal harmony.",
      [("divides, promotes", "division does not promote harmony"), ("unites, destroys", "unity does not destroy harmony"), ("separates, builds", "separation does not build harmony")], "Unity → harmony."),
    # B3 · L3
    D("succinct, covered", "The report was ______; it ______ every relevant fact in just three pages.",
      [("verbose, covered", "three pages is not verbose"), ("succinct, omitted", "the point is that it was complete"), ("lengthy, ignored", "three pages is not lengthy")], "Short and complete."),
    D("timely, saved", "The general's ______ retreat ______ the army from certain defeat.",
      [("belated, saved", "a late retreat would not save it"), ("timely, condemned", "a timely retreat does not condemn"), ("reckless, rescued", "recklessness does not rescue")], "Timely → saved."),
    D("cogent, convinced", "Her ______ arguments ______ even the sceptics on the panel.",
      [("feeble, convinced", "feeble arguments do not convince sceptics"), ("cogent, bored", "'even the sceptics' signals persuasion"), ("weak, persuaded", "weak arguments do not persuade sceptics")], "Strong arguments convince."),
    D("succeeded, failed", "The scheme ______ on paper but ______ in practice.",
      [("failed, failed", "'but' needs a contrast"), ("succeeded, thrived", "'but' needs a contrast"), ("collapsed, collapsed", "'but' needs a contrast")], "Paper success, practical failure."),
    D("flimsy, weakened", "The ______ evidence ______ the prosecution's case.",
      [("flimsy, strengthened", "flimsy evidence does not strengthen"), ("solid, weakened", "solid evidence does not weaken"), ("conclusive, undermined", "conclusive evidence does not undermine")], "Flimsy → weakened."),
    D("denied, demanded", "The minister ______ the allegations and ______ an inquiry to clear her name.",
      [("admitted, demanded", "admitting them would not clear her name"), ("denied, avoided", "avoiding an inquiry does not clear one's name"), ("accepted, blocked", "neither clears her name")], "Denial + inquiry to clear her name."),
    D("heavy, weakened", "Years of ______ use had ______ the old bridge.",
      [("light, weakened", "light use does not weaken a bridge much"), ("heavy, strengthened", "use does not strengthen a bridge"), ("rare, damaged", "rare use does not damage")], "Heavy use → weakening."),
    D("quashed, arbitrary", "The court ______ the order, calling it ______ and unfair.",
      [("upheld, arbitrary", "an arbitrary order is not upheld"), ("quashed, reasonable", "a reasonable order is not quashed for that"), ("confirmed, just", "'just' clashes with 'unfair'")], "An unfair, arbitrary order is quashed."),
]

# ════════════════════════ Single-blank contextual cloze ════════════════════════
R_SB = {"*": ("Read the whole passage: the sentence before or after the blank gives the clue that fixes the word", "A word that fits the blank's own sentence but not the passage.")}


def B_(key, text, wrongs, why):
    return ("V", key, SB_LEAD + "\n\n" + text, key, wrongs, why)


ROWS_SB = [
    # B1 · L1
    B_("soaked", "Meera forgot her umbrella at home. When the rain started, she was completely ______ by the time she reached school.",
       [("dry", "rain without an umbrella does not keep her dry"), ("warm", "rain does not make her warm"), ("clean", "being clean is not the effect of rain here")], "Clue: no umbrella, rain."),
    B_("quiet", "The library was very ______. Not a single sound could be heard, and everyone was reading.",
       [("noisy", "contradicts 'not a single sound'"), ("loud", "contradicts 'not a single sound'"), ("chaotic", "contradicts everyone reading")], "Clue: 'Not a single sound'."),
    B_("hungry", "Arjun had not eaten since morning. By evening he was so ______ that he finished two plates of rice.",
       [("full", "a full person would not eat two plates"), ("sleepy", "sleepiness does not explain eating two plates"), ("thirsty", "thirst does not explain eating rice")], "Clue: 'had not eaten since morning'."),
    B_("weak", "The old bridge was very ______. The council closed it after cracks appeared in its pillars.",
       [("strong", "a strong bridge would not be closed"), ("new", "contradicts 'old'"), ("wide", "width is no reason to close it")], "Clue: cracks, closure."),
    B_("generous", "Our neighbour is a very ______ man. He helps everyone and never asks for anything in return.",
       [("selfish", "contradicts helping everyone"), ("greedy", "contradicts asking for nothing"), ("rude", "contradicts helping everyone")], "Clue: 'never asks for anything in return'."),
    B_("ripe", "The mango was ______ and sweet. The children asked for another one.",
       [("raw", "a raw mango is not sweet"), ("rotten", "a rotten mango would not be wanted"), ("sour", "contradicts 'sweet'")], "Clue: 'sweet', asked for more."),
    B_("clear", "The night was ______. We could see thousands of stars in the sky.",
       [("cloudy", "clouds would hide the stars"), ("foggy", "fog would hide the stars"), ("stormy", "a storm would hide the stars")], "Clue: thousands of stars visible."),
    B_("nervous", "Rina was ______ before her first stage show. Her hands shook as she waited behind the curtain.",
       [("calm", "contradicts shaking hands"), ("relaxed", "contradicts shaking hands"), ("bored", "contradicts shaking hands")], "Clue: 'Her hands shook'."),
    # B1 · L2
    B_("crowded", "The market was ______ on Sunday morning. Shoppers pushed past one another to reach the stalls.",
       [("empty", "contradicts shoppers pushing"), ("deserted", "contradicts shoppers pushing"), ("closed", "a closed market has no shoppers")], "Clue: 'pushed past one another'."),
    B_("kind", "The new teacher was strict but ______. She listened to every student's problem with care.",
       [("cruel", "contradicts listening with care"), ("careless", "contradicts 'with care'"), ("rude", "contradicts listening with care")], "Clue: 'listened … with care'."),
    B_("heavy", "The traffic was ______. It took us two hours to travel five kilometres.",
       [("light", "light traffic would be quick"), ("thin", "thin traffic would be quick"), ("smooth", "smooth traffic would be quick")], "Clue: two hours for five kilometres."),
    B_("won", "Sohan ______ the competition. He received a gold medal and a cash prize.",
       [("lost", "losers do not get a gold medal"), ("missed", "he could not get a medal if he missed it"), ("skipped", "he could not get a medal if he skipped it")], "Clue: gold medal."),
    B_("boring", "The film was so ______ that half the audience fell asleep.",
       [("exciting", "an exciting film keeps people awake"), ("thrilling", "a thrilling film keeps people awake"), ("gripping", "a gripping film keeps people awake")], "Clue: 'fell asleep'."),
    B_("scarce", "Water is ______ in the desert. Travellers carry every drop with great care.",
       [("plentiful", "plenty would not need such care"), ("abundant", "abundance would not need such care"), ("cheap", "cheapness does not explain the care")], "Clue: 'every drop with great care'."),
    B_("avoid", "The doctor told the patient to ______ sugar, as his blood sugar was very high.",
       [("increase", "high blood sugar is not treated with more sugar"), ("enjoy", "high blood sugar is not treated with more sugar"), ("add", "high blood sugar is not treated with more sugar")], "Clue: 'blood sugar was very high'."),
    B_("summit", "The climbers reached the ______ of the mountain at dawn and planted a flag.",
       [("foot", "a flag is planted at the top"), ("base", "a flag is planted at the top"), ("valley", "a valley is not part of reaching the top")], "Clue: planted a flag after climbing."),
    # B2 · L2
    B_("close", "The company's profits fell for three years in a row. The board finally decided to ______ the loss-making unit.",
       [("expand", "losses are no reason to expand"), ("reward", "losses are no reason to reward"), ("enlarge", "losses are no reason to enlarge")], "Clue: 'loss-making'."),
    B_("accurate", "Ravi's account of the accident was ______. Every other witness described the same events in the same order.",
       [("misleading", "the others confirmed it"), ("false", "the others confirmed it"), ("confused", "the others confirmed it in order")], "Clue: confirmed by every witness."),
    B_("brief", "The minister's speech was ______. In ten minutes she covered every point and sat down.",
       [("lengthy", "ten minutes is not lengthy"), ("rambling", "covering every point is not rambling"), ("endless", "ten minutes is not endless")], "Clue: 'In ten minutes'."),
    B_("withered", "The rains failed this year. As a result, the farmers' crops ______ in the fields.",
       [("flourished", "failed rains do not make crops flourish"), ("thrived", "failed rains do not make crops thrive"), ("bloomed", "failed rains do not make crops bloom")], "Clue: 'The rains failed'."),
    B_("reconciliation", "The two brothers had not spoken for years. A family wedding finally brought about a ______.",
       [("quarrel", "they were already estranged"), ("separation", "they were already apart"), ("dispute", "'finally' signals an end to the rift")], "Clue: 'finally' after years of silence."),
    B_("diverse", "The museum's collection is ______. It includes coins, paintings, weapons, textiles and manuscripts.",
       [("limited", "contradicts the long list"), ("uniform", "contradicts the variety"), ("narrow", "contradicts the variety")], "Clue: the varied list."),
    B_("unbearable", "The noise from the factory was ______. Residents complained that they could not sleep at night.",
       [("pleasant", "pleasant noise would not cause complaints"), ("soothing", "soothing noise would not stop sleep"), ("faint", "faint noise would not stop sleep")], "Clue: could not sleep."),
    B_("ambiguous", "Because the instructions were ______, half the candidates misunderstood the question.",
       [("clear", "clear instructions are not misunderstood"), ("precise", "precise instructions are not misunderstood"), ("simple", "simple instructions are rarely misunderstood")], "Clue: 'misunderstood'."),
    # B2 · L3
    B_("flaws", "The new law was passed in haste. Within a month, its many ______ became obvious, and it had to be amended.",
       [("merits", "merits do not require amendment"), ("strengths", "strengths do not require amendment"), ("benefits", "benefits do not require amendment")], "Clue: 'had to be amended'."),
    B_("forged", "The auditor found that several bills were ______. The amounts on them had been altered after payment.",
       [("genuine", "altered bills are not genuine"), ("authentic", "altered bills are not authentic"), ("original", "altered bills are not original")], "Clue: 'altered after payment'."),
    B_("precocity", "The child's ______ was remarkable. At six she could already read newspapers and solve simple puzzles.",
       [("dullness", "contradicts early ability"), ("slowness", "contradicts early ability"), ("clumsiness", "has nothing to do with reading early")], "precocity = early development."),
    B_("balanced", "The committee's report was ______. It did not take sides and presented both views fairly.",
       [("biased", "contradicts 'did not take sides'"), ("partisan", "contradicts 'did not take sides'"), ("one-sided", "contradicts 'both views'")], "Clue: 'presented both views fairly'."),
    B_("ruin", "The old palace had fallen into ______. Its roof had collapsed and weeds grew in every room.",
       [("splendour", "contradicts the collapse"), ("glory", "contradicts the collapse"), ("luxury", "contradicts the weeds")], "fall into ruin."),
    B_("tactless", "The speaker's ______ remarks offended many in the hall, and she later apologised.",
       [("tactful", "tactful remarks do not offend"), ("gracious", "gracious remarks do not offend"), ("polite", "polite remarks do not need an apology")], "Clue: 'offended … apologised'."),
    B_("littered", "After the storm, the beach was ______ with plastic bottles, nets and broken wood.",
       [("spotless", "contradicts the debris"), ("clean", "contradicts the debris"), ("bare", "contradicts the debris")], "littered with = strewn with."),
    B_("cost-effective", "The scheme was ______; it cost little but benefited thousands of families.",
       [("wasteful", "contradicts 'cost little'"), ("extravagant", "contradicts 'cost little'"), ("ruinous", "contradicts 'cost little'")], "Low cost, high benefit."),
    # B3 · L3
    B_("forthcoming", "The witness was ______; she answered every question at length and volunteered details no one had asked for.",
       [("reticent", "contradicts volunteering details"), ("evasive", "contradicts answering at length"), ("guarded", "contradicts volunteering details")], "forthcoming = willing to share."),
    B_("spurious", "His claims of success proved ______. When the accounts were checked, the company had made a loss every year.",
       [("genuine", "losses disprove the claims"), ("valid", "losses disprove the claims"), ("sound", "losses disprove the claims")], "spurious = false."),
    B_("placate", "The minister tried to ______ the critics by announcing a small increase in funds, but the protests continued.",
       [("provoke", "more funds are not meant to provoke"), ("enrage", "more funds are not meant to enrage"), ("inflame", "more funds are not meant to inflame")], "placate = calm; 'but the protests continued' shows it failed."),
    B_("abstruse", "The scholar's prose is ______: every sentence is dense with references that only specialists will understand.",
       [("lucid", "contradicts 'only specialists will understand'"), ("simple", "contradicts the dense references"), ("plain", "contradicts the dense references")], "abstruse = hard to understand."),
    B_("optimistic", "Despite years of hardship, she remained ______, always believing that better days would come.",
       [("pessimistic", "contradicts 'better days would come'"), ("despondent", "contradicts 'better days would come'"), ("gloomy", "contradicts 'better days would come'")], "Clue: 'always believing that better days would come'."),
    B_("irreconcilable", "The two reports were ______; one claimed the river was clean, the other that it was badly polluted.",
       [("consistent", "the reports contradict each other"), ("identical", "the reports contradict each other"), ("compatible", "the reports contradict each other")], "irreconcilable = impossible to bring into agreement."),
    B_("ephemeral", "The firm's success was ______; it collapsed within a year when the market changed.",
       [("lasting", "contradicts collapsing within a year"), ("enduring", "contradicts collapsing within a year"), ("permanent", "contradicts collapsing within a year")], "ephemeral = short-lived."),
    B_("magnanimous", "The general was ______ in victory; he released the prisoners and fed the defeated soldiers.",
       [("vindictive", "contradicts releasing and feeding them"), ("ruthless", "contradicts releasing and feeding them"), ("spiteful", "contradicts releasing and feeding them")], "magnanimous = generous to a defeated enemy."),
]

# ════════════════════════ Multi-blank passage cloze (10 passages × 4 blanks) ════════════════════════
MP_FORMULA = "Read the whole passage first; each blank must fit grammar, collocation and the passage's line of argument."
MP_TRAP = "A word that fits its own sentence but contradicts the passage."
PASSAGES = [
    # (band, level, text, [(key, [(wrong, why)x3], why) x4])
    (1, "L1",
     "Last year, the students of a government school in Nashik started a small kitchen garden behind their classrooms. "
     "At first, the soil was hard and (1) ______, and nothing would grow. The children mixed in cow dung and dry leaves, "
     "and watered the beds every morning before (2) ______. Within two months, the first spinach leaves appeared. Soon the "
     "garden was producing tomatoes, beans and (3) ______ chillies. The vegetables are now used in the school's midday meal, "
     "and the students are (4) ______ of what they have grown.",
     [("dry", [("fertile", "fertile soil would grow plants"), ("soft", "contradicts 'hard'"), ("rich", "rich soil would grow plants")], "Hard, dry soil explains why nothing grew."),
      ("classes", [("sleeping", "a morning task does not come before sleeping"), ("dinner", "dinner is not in the morning"), ("midnight", "midnight is not in the morning")], "Watering before classes begin."),
      ("green", [("wooden", "chillies are not wooden"), ("frozen", "a garden does not grow frozen chillies"), ("metal", "chillies are not metal")], "green chillies — a natural description."),
      ("proud", [("ashamed", "a successful garden is no cause for shame"), ("afraid", "a successful garden is no cause for fear"), ("jealous", "one is not jealous of one's own produce")], "proud of their own achievement.")]),
    (1, "L1",
     "Every evening, Asha took her dog, Moti, for a walk to the lake. One day, a loud (1) ______ of crackers frightened "
     "Moti, and he ran away into the crowd. Asha searched for him until it was (2) ______, but she could not find him. She put "
     "up posters with his photograph all over the colony. Two days later, a vegetable seller (3) ______ her. He had seen Moti "
     "sleeping outside his shop. Asha rushed there and found her dog, hungry but (4) ______.",
     [("burst", [("smell", "a smell is not loud"), ("taste", "a taste is not loud"), ("colour", "a colour is not loud")], "a burst of crackers."),
      ("dark", [("breakfast", "'it was breakfast' does not describe the time of searching"), ("early", "searching 'until it was early' makes no sense in the evening"), ("yesterday", "'until it was yesterday' is impossible")], "She searched into the night."),
      ("called", [("chased", "he was bringing news, not chasing her"), ("bit", "he was bringing news"), ("ignored", "he had news to share")], "He called her with news."),
      ("safe", [("dead", "'hungry but dead' makes no sense"), ("lost", "she had just found him"), ("missing", "she had just found him")], "hungry but safe.")]),
    (1, "L2",
     "Ramesh has run a tea stall near the bus depot for twenty years. Until recently, he (1) ______ only cash, and he often "
     "lost customers who had no change. Last year his daughter helped him set up a QR code. Now most of his customers pay with "
     "their phones, and his (2) ______ has risen by almost a third. Ramesh admits that he was (3) ______ at first, because he "
     "feared he would be cheated. But the money reaches his bank account within seconds, and he no longer has to (4) ______ "
     "about change.",
     [("accepted", [("refused", "he lost customers because cash was the only option, so he took cash"), ("printed", "a tea seller does not print cash"), ("spent", "the sentence is about how customers paid him")], "He took only cash."),
      ("income", [("debt", "more customers paying does not raise debt"), ("loss", "more customers paying does not raise losses"), ("rent", "rent is unrelated to payments")], "More sales → higher income."),
      ("doubtful", [("eager", "contradicts fearing he would be cheated"), ("delighted", "contradicts fearing he would be cheated"), ("confident", "contradicts fearing he would be cheated")], "Clue: 'feared he would be cheated'."),
      ("worry", [("smile", "one does not 'smile about change' as a burden"), ("dream", "the burden removed is worry"), ("sing", "one does not 'sing about change' here")], "no longer has to worry about change.")]),
    (1, "L2",
     "The village of Kherwadi had a large pond that once supplied water all year round. Over the years, people (1) ______ "
     "rubbish into it, and silt filled its bottom. Soon it held water for only two months after the monsoon. The panchayat "
     "decided to (2) ______ the pond. Villagers removed the silt, built stone steps and planted trees along the banks. The next "
     "monsoon, the pond filled to the brim and stayed full for most of the (3) ______. Wells nearby, which had been dry for "
     "years, also began to (4) ______ water again.",
     [("dumped", [("planted", "rubbish is not planted"), ("cleaned", "'cleaned rubbish into it' makes no sense"), ("drank", "rubbish is not drunk")], "dumped rubbish."),
      ("revive", [("abandon", "the villagers then restored it"), ("poison", "the villagers then restored it"), ("sell", "the villagers then restored it")], "revive = bring back to life."),
      ("year", [("hour", "staying full for an hour is no achievement"), ("minute", "staying full for a minute is no achievement"), ("afternoon", "staying full for an afternoon is no achievement")], "Full for most of the year, as it once was."),
      ("yield", [("lose", "the wells were dry and are now improving"), ("waste", "wells do not waste water"), ("refuse", "wells do not refuse water")], "yield water = produce water.")]),
    (2, "L2",
     "When the city introduced its first electric buses, many commuters were (1) ______. They doubted that the buses could "
     "climb the steep roads of the old town or run through a full day on one charge. Three years on, the doubts have largely "
     "(2) ______. The fleet has grown from twenty buses to two hundred, and breakdowns are rarer than on the old diesel buses. "
     "Residents along the main roads say the air feels (3) ______ and the streets are quieter. The transport department now "
     "plans to (4) ______ diesel buses entirely by the end of the decade.",
     [("sceptical", [("delighted", "contradicts 'They doubted'"), ("certain", "contradicts 'They doubted'"), ("grateful", "contradicts 'They doubted'")], "Clue: 'They doubted'."),
      ("faded", [("grown", "the fleet's success removed the doubts"), ("deepened", "the fleet's success removed the doubts"), ("multiplied", "the fleet's success removed the doubts")], "The doubts have faded."),
      ("cleaner", [("dirtier", "electric buses do not dirty the air"), ("heavier", "contradicts the improvement described"), ("smokier", "electric buses emit no smoke")], "Fewer diesel fumes."),
      ("phase out", [("bring in", "the plan is to replace diesel buses"), ("multiply", "the plan is to replace diesel buses"), ("favour", "the plan is to replace diesel buses")], "phase out = withdraw gradually.")]),
    (2, "L2",
     "In an age of instant messages, handwritten letters have become (1) ______. Yet many people still keep the letters their "
     "grandparents wrote, tied in bundles at the back of a cupboard. Such letters do more than carry news; they (2) ______ the "
     "voice of the writer, with its crossings-out, its doodles and its familiar turns of phrase. A typed message can be "
     "(3) ______ in a second, but a letter written by hand asks for time and care. Perhaps that is why a single page in a loved "
     "one's handwriting can (4) ______ memories that no photograph can.",
     [("rare", [("common", "instant messages have replaced them"), ("compulsory", "nothing makes them compulsory"), ("frequent", "instant messages have replaced them")], "Clue: 'In an age of instant messages'."),
      ("preserve", [("erase", "the letters keep the writer's voice"), ("hide", "the letters show the writer's voice"), ("forbid", "a letter cannot forbid a voice")], "preserve = keep."),
      ("deleted", [("framed", "the contrast is with the time a letter takes"), ("treasured", "the contrast is with the care a letter asks for"), ("inherited", "a message is not inherited in a second")], "Typed messages vanish in a second."),
      ("stir", [("erase", "the page brings memories back"), ("forbid", "the page brings memories back"), ("spoil", "the page brings memories back")], "stir memories = bring them back.")]),
    (2, "L3",
     "Mangrove forests along India's coasts are often (1) ______ as useless swamps, fit only to be cleared for ports and "
     "housing. In fact, they perform services that would cost a fortune to (2) ______. Their tangled roots trap silt and hold "
     "the shoreline together, and their dense canopy breaks the force of cyclones before they reach the villages behind. When a "
     "severe storm struck the Odisha coast in 1999, villages sheltered by mangroves suffered far fewer deaths than those where "
     "the forest had been (3) ______. Protecting what remains is therefore not a matter of sentiment but of plain (4) ______.",
     [("dismissed", [("admired", "'useless swamps' is not admiration"), ("celebrated", "'useless swamps' is not celebration"), ("protected", "they are 'fit only to be cleared'")], "dismissed as useless."),
      ("replicate", [("ignore", "the point is the cost of replacing their services"), ("forget", "the point is the cost of replacing their services"), ("destroy", "the point is the cost of replacing their services")], "replicate = reproduce artificially."),
      ("cleared", [("planted", "the contrast is with sheltered villages"), ("protected", "the contrast is with sheltered villages"), ("expanded", "the contrast is with sheltered villages")], "Villages without mangroves suffered more."),
      ("prudence", [("sentiment", "the sentence contrasts the word with sentiment"), ("folly", "protection is presented as wise"), ("extravagance", "protection is presented as wise")], "prudence = good sense.")]),
    (2, "L3",
     "Every year, lakhs of students sit for competitive examinations, and many of them suffer from anxiety that (1) ______ their "
     "performance. Some freeze at the sight of the question paper; others cannot sleep for days before the test. Counsellors "
     "say that a certain amount of stress is (2) ______: it sharpens attention and pushes students to prepare. The trouble "
     "begins when worry becomes so (3) ______ that it crowds out clear thought. Simple habits — regular sleep, short breaks and "
     "practice under timed conditions — can help students (4) ______ their nerves.",
     [("impairs", [("improves", "freezing and sleeplessness do not improve performance"), ("rewards", "anxiety does not reward performance"), ("doubles", "anxiety does not double performance")], "impairs = damages."),
      ("useful", [("fatal", "the colon explains a benefit"), ("illegal", "the colon explains a benefit"), ("unbearable", "the colon explains a benefit")], "Clue: 'it sharpens attention'."),
      ("intense", [("mild", "mild worry does not crowd out thought"), ("faint", "faint worry does not crowd out thought"), ("slight", "slight worry does not crowd out thought")], "so intense that …"),
      ("steady", [("shatter", "the habits are meant to help"), ("lose", "the habits are meant to help"), ("inflame", "the habits are meant to help")], "steady one's nerves = calm down.")]),
    (3, "L3",
     "Linguists estimate that a language (1) ______ somewhere in the world roughly every few weeks. The last fluent speakers "
     "are usually elderly, and their grandchildren, schooled in a dominant language, understand the old tongue but no longer "
     "speak it. A language's decline is rarely (2) ______; it happens over two or three generations, as parents decide that "
     "their children will get ahead faster in the language of jobs and government. What is lost is not merely a set of words "
     "but a way of (3) ______ the world — names for plants that botanists have never recorded, stories that map the land, ways "
     "of counting kinship. Recording these languages is (4) ______, but it is no substitute for children who speak them.",
     [("disappears", [("emerges", "the passage is about language loss"), ("flourishes", "the passage is about language loss"), ("multiplies", "the passage is about language loss")], "The passage describes languages dying out."),
      ("sudden", [("gradual", "'rarely gradual' contradicts 'over two or three generations'"), ("slow", "'rarely slow' contradicts 'over two or three generations'"), ("prolonged", "'rarely prolonged' contradicts the generations")], "Clue: it takes generations, so it is rarely sudden."),
      ("perceiving", [("ignoring", "the examples show a way of understanding"), ("abandoning", "the examples show a way of understanding"), ("forgetting", "the examples show a way of understanding")], "a way of perceiving the world."),
      ("valuable", [("useless", "'but … no substitute' grants some value first"), ("harmful", "'but … no substitute' grants some value first"), ("pointless", "'but … no substitute' grants some value first")], "Concession: valuable, but not enough.")]),
    (3, "L4",
     "Cities are often several degrees warmer than the countryside around them, an effect known as the urban heat island. "
     "Concrete and asphalt (1) ______ heat during the day and release it slowly at night, so that the city never quite cools "
     "down. The problem is (2) ______ by air-conditioners, which pump hot air into the streets even as they cool the rooms "
     "inside. Planners have proposed remedies ranging from reflective roofs to rows of street trees, whose shade and moisture "
     "can lower the temperature of a street by several degrees. Such measures are (3) ______ cheap, but they demand patience: "
     "a tree planted today will not cast useful shade for a decade. Cities that (4) ______ them now will be grateful when the "
     "summers grow harsher.",
     [("absorb", [("repel", "heat that is repelled cannot be released later"), ("reflect", "heat that is reflected cannot be released later"), ("destroy", "heat cannot be destroyed and then released")], "Absorbed by day, released by night."),
      ("worsened", [("solved", "pumping hot air outside adds to the heat"), ("eased", "pumping hot air outside adds to the heat"), ("cured", "pumping hot air outside adds to the heat")], "Air-conditioners add heat to the streets."),
      ("relatively", [("prohibitively", "'prohibitively cheap' is a contradiction"), ("unaffordably", "'unaffordably cheap' is a contradiction"), ("ruinously", "'ruinously cheap' is a contradiction")], "relatively cheap, but slow."),
      ("adopt", [("reject", "the gratitude follows from taking the measures"), ("postpone", "the gratitude follows from acting now"), ("abandon", "the gratitude follows from taking the measures")], "adopt = take up.")]),
]

X.run(CT, ROWS_CT, R_CT, lead=CT_LEAD)
X.run(DB, ROWS_DB, R_DB)
for n, (band, level, text, blanks) in enumerate(PASSAGES, 1):
    gid = f"ENRCLZ-P{n}"
    assert len(blanks) == 4
    for i, (key, wrongs, why) in enumerate(blanks, 1):
        X.mcq(MP, band, level, f"{MP_LEAD}\n\n{text}\n\nWhich of the following best fills blank ({i})?",
              key, wrongs, why, MP_FORMULA, MP_TRAP, group=gid)
X.run(SB, ROWS_SB, R_SB)
X.finish()
