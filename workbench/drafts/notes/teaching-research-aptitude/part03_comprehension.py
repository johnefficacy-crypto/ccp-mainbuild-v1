"""Teaching and research aptitude notes, part 3: Comprehension (1 topic-level note)."""
from notes_lib import *

SYL = "UGC NET Paper 1 syllabus, Unit III Comprehension (National Testing Agency)"
NTA = "National Testing Agency, UGC NET information bulletin (Paper 1 scheme of examination)"


def build():
    notes = []

    notes.append(note("tra-comp-reading-comprehension", "Comprehension: reading a passage and answering NET questions",
        "5f0ef210-d356-40ab-8203-89c689d7ce85",
        "NET Paper 1 sets one unseen passage with five questions; answers must rest on the passage alone, separating stated facts, inferences, main idea, tone and assumptions.",
        [SYL, NTA, "Mortimer J. Adler and Charles Van Doren, How to Read a Book (1972 revision)"],
        [("format", "How is comprehension usually set in NET Paper 1?", "One passage followed by five questions of two marks each.", "context"),
         ("basis", "What is the basis for every comprehension answer?", "The passage alone; outside knowledge, even if true, is not the test.", "method"),
         ("main", "How do you find the main idea?", "Ask what every paragraph supports; it is usually stated at the start or end and is broader than any one example.", "types"),
         ("inference", "What is an inference?", "A conclusion that must follow from the passage but is not stated in it.", "types"),
         ("assumption", "What is an assumption in a passage question?", "An unstated premise the author's argument needs in order to hold.", "types"),
         ("tone", "Give three common tone labels.", "Objective or neutral, critical, appreciative, sarcastic, optimistic, pessimistic, didactic.", "types"),
         ("extreme", "Why are options with 'always' or 'never' risky?", "Passages rarely support absolute claims; such options usually go beyond the text.", "method")],
        [S("context", "What is tested",
            P("The syllabus unit is a single line, **Comprehension**: a passage is given and questions test the candidate's ability to **understand, infer and evaluate** it. The passage is usually on education, environment, society, science or philosophy, with **five questions** (10 of the 100 marks). There is no negative marking, so every question should be answered."),
            B(("Skills tested", "Literal understanding, inference, main idea, vocabulary in context, author's purpose and tone, title, and occasionally assumption or conclusion."),
              ("Not tested", "Subject knowledge. A true statement absent from the passage is a wrong answer if the question asks what the passage says.")),
            FIG(fig("comp-pattern", "Comprehension in UGC NET Paper 1", "One passage with five questions, two marks each, within the 50-question paper", as_of="2024-08-21", stale_by="2027-06-15", inst="National Testing Agency"))),
         S("types", "Question types and how to handle them",
            T(["Type", "Typical stem", "How to answer"], [
                ["**Main idea or central theme**", "'The passage is mainly about …'", "Pick the option that covers all paragraphs; reject options true of one paragraph"],
                ["**Specific detail**", "'According to the passage …'", "Locate the line; match meaning, not just words"],
                ["**Inference**", "'It can be inferred that …'", "Must follow necessarily; reject options needing outside facts"],
                ["**Vocabulary in context**", "'The word X as used means …'", "Substitute each option into the sentence"],
                ["**Tone or attitude**", "'The author's tone is …'", "Look at adjectives and qualifiers the author chooses"],
                ["**Title**", "'The most suitable title is …'", "Short, covers the whole, neither too broad nor too narrow"],
                ["**Author's purpose**", "'The author wants to …'", "Inform, argue, criticise, describe, warn"],
                ["**Assumption**", "'The author assumes …'", "The unstated link without which the argument fails"],
                ["**Not stated / except**", "'Which of the following is not mentioned?'", "Check each option against the text; one is missing"]])),
         S("method", "A five-step method",
            B(("1. Skim the questions", "Read the five stems, not the options, so you know what to look for."),
              ("2. Read actively", "One full reading; note the topic sentence of each paragraph and signal words: **however, therefore, but, moreover, in contrast**."),
              ("3. Answer detail questions first", "They are quickest and reacquaint you with the text."),
              ("4. Then inference, tone, title", "These need the whole passage; eliminate options that are too extreme, too narrow, out of scope, or that contradict the text."),
              ("5. Check against the text", "Every chosen option should be traceable to a line or a necessary inference.")),
            P("**Elimination patterns**: options with absolute words (always, never, only, all) usually overreach; options that repeat passage words but change the relation (cause becomes effect) are traps; options true in the world but absent from the passage are distractors.")),
         S("apply", "Applying it",
            WE("Passage (excerpt): 'Universities that measure success only by placement figures risk narrowing education to training. Yet employability matters to students who borrow to study. The answer is not to ignore jobs but to treat them as one outcome among several, alongside citizenship and inquiry.' Which is the best inference? (A) Placement figures are irrelevant. (B) The author opposes training. (C) The author favours a balanced set of outcomes. (D) Students should not take loans.",
               ["(A) Too extreme: the author says employability matters.", "(B) Out of scope: the author warns against narrowing, not training itself.", "(D) Not supported: loans are mentioned only as a reason jobs matter.", "(C) Follows from 'one outcome among several'."],
               "(C): the author favours balanced outcomes."),
            CP("Stated fact", "Information written explicitly in the passage, perhaps in other words.",
               "Inference", "A conclusion that must follow from what is written but is not itself written.",
               "Explicit versus necessarily implied.",
               "If you can point to the sentence, it is stated; if you must reason one step, it is inferred.",
               "Choosing an option that is merely possible as an inference."),
            FAQ(("Should I read the passage or the questions first?", "Glance at the question stems first, then read the passage once in full. Reading only around keywords misses the main idea and the author's tone, which several questions need."),
                ("How long should comprehension take?", "About 10 to 12 minutes of the three hours. Spending longer rarely helps; if two options remain, pick the one closer to the passage's own wording and meaning."))),
         S("vocab", "Tone words to know",
            T(["Tone", "Signals"], [
                ["Objective", "Neutral reporting, data, no evaluative adjectives"],
                ["Critical", "Points out flaws; words like 'fails', 'unfortunately', 'risk'"],
                ["Appreciative", "Praises; 'remarkable', 'commendable'"],
                ["Sarcastic or ironic", "Says the opposite of what is meant"],
                ["Didactic", "Instructs or moralises; 'should', 'must'"],
                ["Analytical", "Weighs causes and effects in a balanced way"]])),
         S("how-asked", "How it is asked",
            MCQ("Main idea: the trap option is true of only one paragraph.",
                "Inference: the trap uses outside knowledge or overstates with 'always'.",
                "Title: the trap is too broad (the whole subject) or too narrow (one example).",
                "Tone: the trap confuses critical (balanced fault-finding) with cynical or hostile.",
                "'Which is not stated': the trap is an option paraphrased from the passage that looks unfamiliar."))]))

    return notes
