"""QRE-TRA-A part 2: Mathematical Reasoning and Aptitude (20); Logical Reasoning (30); Data Interpretation (20).
Every numerical, series, coding and syllogism key is computed here."""
from itertools import product

from sympy import Rational as R

ST = "Which of the statements given above is/are correct?"


def shift(w, n):
    return "".join(chr((ord(c) - 65 + n) % 26 + 65) for c in w)


# ── categorical logic by brute force over the 8 regions of a three-circle Venn diagram ──
REG = list(product([0, 1], repeat=3))  # (S, P, M)
T = {"S": 0, "P": 1, "M": 2}


def holds(form, a, b, m):
    """form A/E/I/O with subject a and predicate b in model m (set of non-empty regions)."""
    i, j = T[a], T[b]
    if form == "A":
        return all(r[j] for r in m if r[i])
    if form == "E":
        return not any(r[i] and r[j] for r in m)
    if form == "I":
        return any(r[i] and r[j] for r in m)
    return any(r[i] and not r[j] for r in m)


MODELS = [frozenset(r for r, b in zip(REG, bits) if b) for bits in product([0, 1], repeat=8)]


def follows(prem, concl, existential=False):
    """Modern reading unless ``existential`` (every class non-empty)."""
    ok = [m for m in MODELS if all(holds(*p, m) for p in prem) and (not existential or all(any(r[i] for r in m) for i in range(3)))]
    return bool(ok) and all(holds(*concl, m) for m in ok)


def two(form1, form2, mode):
    """Square of opposition with a non-empty subject: can S-P forms be both true / both false?"""
    ms = [m for m in MODELS if any(r[0] for r in m)]
    tt = any(holds(form1, "S", "P", m) and holds(form2, "S", "P", m) for m in ms)
    ff = any(not holds(form1, "S", "P", m) and not holds(form2, "S", "P", m) for m in ms)
    return (tt, ff) == mode


def add_all(k):
    # ───────── Mathematical Reasoning and Aptitude (6/8/6) ─────────
    k.mt("tra-types-of-reasoning")
    k.e("Reasoning that moves from particular observations to a general conclusion is called:", "Inductive reasoning", ["Deductive reasoning :: moves from general premises to a conclusion that must follow", "Circular reasoning :: assumes what it sets out to prove", "Abductive reasoning :: moves to the best available explanation of a fact"],
        "Induction generalises from cases, so its conclusion is probable and not certain. Deduction draws out what the premises already contain.")
    k.m("The grass is wet in the morning. The best explanation is that it rained at night, so it probably rained. Which type of reasoning is this?", "Abductive", ["Deductive :: the conclusion does not follow with certainty", "Inductive generalisation :: no general rule is drawn from many cases", "Analogical :: no comparison is made between two similar cases"],
        "Abduction infers the most likely explanation of an observed fact. The conclusion may turn out to be false, for example if a sprinkler was used.")
    k.m("Consider the following statements:\n1. A valid deductive argument can have a false conclusion.\n2. A strong inductive argument guarantees the truth of its conclusion.\n3. A sound deductive argument has true premises.\n" + ST, "1 and 3 only", ["2 and 3 only :: an inductive argument gives only probable support", "3 only :: misses that validity depends on form and not on truth", "1, 2 and 3 :: wrongly accepts statement 2"],
        "A valid argument with a false premise may have a false conclusion, so statement 1 is correct. A sound argument is valid and has true premises. Induction never guarantees its conclusion.")
    k.h("In a room of 13 people, at least two must have been born in the same month. The reasoning that establishes this is:", "Deductive, because the conclusion must be true", ["Inductive, because it is based on a sample of 13 :: no sample is used to generalise", "Statistical, because birth months vary :: no probability is involved", "Analogical, because people are compared with months :: no analogy is drawn"],
        "There are only 12 months, so 13 people cannot all have different birth months. The conclusion follows with certainty from the premises.", c="Deductive, because the conclusion must be true" if 13 > 12 else "")

    k.mt("tra-number-series")
    s1 = [3, 7, 15, 31, 63]
    assert all(b == 2 * a + 1 for a, b in zip(s1, s1[1:]))
    k.e("What is the next term of the series 3, 7, 15, 31, 63, …?", "127", ["126 :: doubles 63 but does not add 1", "95 :: adds 32 instead of 64", "125 :: subtracts 1 after doubling"],
        "Each term is twice the previous term plus 1. So the next term is 2 × 63 + 1 = 127.", c=R(2 * s1[-1] + 1))
    s2 = [n * (n + 1) for n in range(1, 7)]
    assert s2[:5] == [2, 6, 12, 20, 30]
    k.e("What is the next term of the series 2, 6, 12, 20, 30, …?", "42", ["40 :: adds 10 again", "44 :: adds 14", "36 :: takes the square of 6"],
        "The differences are 4, 6, 8 and 10, so the next difference is 12. The next term is 30 + 12 = 42.", c=R(s2[5]))
    k.m("If CHAIR is coded as EJCKT, how is TABLE coded?", shift("TABLE", 2), [f"{shift('TABLE', 1)} :: moves each letter one place instead of two", f"{shift('TABLE', 3)} :: moves each letter three places", f"{shift('TABLE', -2)} :: moves each letter two places back"],
        "Each letter of CHAIR moves two places forward: C to E, H to J, and so on. In the same way TABLE becomes VCDNG.", c=shift("TABLE", 2) if shift("CHAIR", 2) == "EJCKT" else "")
    ls = [chr(64 + n) + chr(64 + 27 - n) for n in (1, 3, 5, 7, 9)]
    k.m("What comes next in the series AZ, CX, EV, GT, …?", ls[4], ["HS :: moves each letter by one place", "IS :: moves the second letter by one place only", "JQ :: moves each letter by three places"],
        "The first letters move two places forward (A, C, E, G, I) and the second letters move two places back (Z, X, V, T, R). The next pair is IR.", c="IR" if ls[:4] == ["AZ", "CX", "EV", "GT"] else "")
    k.m("Pointing to a woman, Ravi said, 'She is the daughter of the only son of my father\'s father.' How is the woman related to Ravi?", "Sister", ["Mother :: she is a daughter of Ravi's father, not his wife", "Aunt :: an aunt would be a daughter of the grandfather", "Cousin :: a cousin would need the grandfather to have another child"],
        "The only son of his father's father is Ravi's own father. A daughter of Ravi's father is Ravi's sister.")
    s3 = [1, 2, 6, 15, 31, 56]
    assert [b - a for a, b in zip(s3, s3[1:])] == [n * n for n in range(1, 6)]
    k.h("What is the next term of the series 1, 2, 6, 15, 31, 56, …?", "92", ["87 :: adds 31 instead of 36", "81 :: adds 25 again", "105 :: adds 49, the square after 36"],
        "The differences are 1, 4, 9, 16 and 25, the squares of 1 to 5. The next difference is 36, so the term is 56 + 36 = 92.", c=R(s3[-1] + 36))
    pos = lambda w: sum(ord(c) - 64 for c in w)
    k.h("In a certain code, BAD is written as 7 and FACE as 15. What is the code for HEAD?", "18", ["17 :: leaves out the letter A", "19 :: takes D as 5", "4 :: counts the letters of the word"],
        "Each word is coded by the sum of the positions of its letters in the alphabet: BAD = 2 + 1 + 4 = 7. So HEAD = 8 + 5 + 1 + 4 = 18.", c=R(pos("HEAD")) if (pos("BAD"), pos("FACE")) == (7, 15) else R(0))

    k.mt("tra-mathematical-aptitude")
    k.e("A shopkeeper buys an article for ₹400 and sells it for ₹460. What is the profit percentage?", "15%", ["13% :: divides the profit by the selling price and rounds", "60% :: takes the profit in rupees as a percentage", "12% :: divides 60 by 500"],
        "The profit is ₹60. As a percentage of the cost price it is (60/400) × 100 = 15%.", c=f"{R(60, 400) * 100}%")
    k.e("What is the average of the first nine natural numbers?", "5", ["4.5 :: divides the largest number by 2", "9 :: gives the largest number", "45 :: gives the sum of the numbers"],
        "The sum of the numbers 1 to 9 is 45. Dividing by 9 gives an average of 5.", c=R(sum(range(1, 10)), 9))
    k.e("A train covers 90 km in 1 hour 30 minutes. What is its speed?", "60 km/h", ["45 km/h :: divides by 2 hours", "69 km/h :: treats 1 hour 30 minutes as 1.3 hours", "135 km/h :: multiplies by 1.5 instead of dividing"],
        "1 hour 30 minutes is 1.5 hours. The speed is 90/1.5 = 60 km/h.", c=f"{R(90) / R(3, 2)} km/h")
    k.m("The ratio of boys to girls in a class is 5 : 4, and there are 45 students. How many girls must join so that the ratio becomes 1 : 1?", "5", ["9 :: gives the total number of parts in the ratio", "20 :: gives the number of girls at the start", "25 :: gives the number of boys"],
        "There are 25 boys and 20 girls. The numbers become equal when 5 more girls join.", c=R(45 * 5, 9) - R(45 * 4, 9))
    k.m("What is the simple interest on ₹8,000 at 7.5% a year for 2 years?", "₹1,200", ["₹600 :: gives the interest for one year", "₹1,245 :: gives compound interest", "₹9,200 :: gives the total amount"],
        "Simple interest = 8,000 × 7.5 × 2/100 = ₹1,200. The interest for each year is ₹600.", c="₹{:,}".format(int(R(8000) * R("7.5") * 2 / 100)))
    k.m("If 40% of a number is 30 more than 25% of it, what is the number?", "200", ["75 :: divides 30 by 40%", "120 :: divides 30 by 25%", "46 :: divides 30 by 0.65"],
        "The difference, 40% − 25% = 15% of the number, is 30. So the number is 30 × 100/15 = 200.", c=R(30) / (R(40, 100) - R(25, 100)))
    k.h("A person travels to a town at 40 km/h and returns by the same road at 60 km/h. What is the average speed for the whole journey?", "48 km/h", ["50 km/h :: takes the simple average of the two speeds", "52 km/h :: weights the higher speed more", "45 km/h :: does not use equal distances"],
        "For equal distances the average speed is 2ab/(a + b). This is 2 × 40 × 60/100 = 48 km/h.", c=f"{2 / (R(1, 40) + R(1, 60))} km/h")
    k.h("A price is increased by 25% and the new price is then reduced by 20%. What is the net change?", "No change", ["5% increase :: adds and subtracts the percentages", "5% decrease :: reverses the sign of that error", "45% increase :: adds the two percentages"],
        "The final price is 1.25 × 0.80 = 1.00 times the original price. The 20% cut acts on a larger base, so it cancels the 25% rise.", c="No change" if R(125, 100) * R(80, 100) == 1 else "")
    k.h("A sum at compound interest, compounded yearly, amounts to ₹6,050 after 2 years and to ₹6,655 after 3 years. What is the rate of interest?", "10%", ["9% :: divides 605 by 6,655 and rounds", "5% :: halves the rate because of the two years", "11% :: divides 665 by 6,050"],
        "The interest for the third year is 6,655 − 6,050 = ₹605, earned on ₹6,050. The rate is (605/6,050) × 100 = 10%.", c=f"{R(6655 - 6050, 6050) * 100}%")

    # ───────── Logical Reasoning (9/12/9) ─────────
    k.mt("tra-understanding-the-structure")
    k.e("In the proposition 'No birds are mammals', which term or terms are distributed?", "Both the subject and the predicate", ["The subject only :: is true of an A proposition", "The predicate only :: is true of an O proposition", "Neither the subject nor the predicate :: is true of an I proposition"],
        "'No S are P' is an E proposition. It says something about every S and every P, so both terms are distributed.")
    names = {"Contradictories": (False, False), "Contraries": (False, True), "Subcontraries": (True, False)}
    k.m("In the traditional square of opposition, how are 'All S are P' and 'Some S are not P' related?", "Contradictories", ["Contraries :: relates the A and E propositions", "Subcontraries :: relates the I and O propositions", "Subalterns :: relates A to I and E to O"],
        "An A proposition and an O proposition with the same terms cannot both be true and cannot both be false. That is the relation of contradiction.",
        c=[n for n, v in names.items() if two("A", "O", v)][0])
    k.m("'You should not accept her argument about taxes, because she once failed in mathematics.' Which fallacy is this?", "Argumentum ad hominem", ["Argumentum ad populum :: appeals to popular opinion", "Argumentum ad ignorantiam :: argues from lack of proof to the contrary", "Post hoc ergo propter hoc :: takes what came earlier as the cause"],
        "The argument attacks the person and not the reasons given. Such a personal attack is irrelevant to whether the argument is sound.")
    k.h("If 'All S are P' is false in the traditional square of opposition, which conclusion can be drawn with certainty?", "'Some S are not P' is true", ["'No S are P' is true :: contraries can both be false", "'Some S are P' is false :: a false A leaves I undetermined", "'No S are P' is false :: E may be true or false when A is false"],
        "'Some S are not P' is the contradictory of 'All S are P', so it must be true when the latter is false. The truth of the other two forms remains undetermined.",
        t=(lambda ms: [all(holds("O", "S", "P", m) for m in ms), all(holds("E", "S", "P", m) for m in ms), all(not holds("I", "S", "P", m) for m in ms), all(not holds("E", "S", "P", m) for m in ms)])(
            [m for m in MODELS if any(r[0] for r in m) and not holds("A", "S", "P", m)]))
    k.h("The connotation of the term 'triangle' is increased by adding 'equilateral'. What happens to its denotation?", "It decreases", ["It increases :: connotation and denotation vary inversely", "It remains the same :: fewer figures fit the fuller description", "It becomes empty :: equilateral triangles do exist"],
        "Connotation is the set of attributes that a term implies, and denotation is the set of things to which it applies. Adding an attribute leaves fewer things that qualify.")

    k.mt("tra-deductive")
    k.e("In a valid deductive argument, if all the premises are true, the conclusion:", "Must be true", ["Is probably true :: describes a strong inductive argument", "May be false :: is ruled out by validity", "Cannot be known :: validity settles the matter"],
        "Validity means that true premises cannot lead to a false conclusion. Inductive arguments give only probable support.")
    k.m("Every swan that a visitor has seen in a district is white. It is concluded that all swans in the district are white. Which statement about this argument is correct?", "It is inductive, and one black swan would refute it", ["It is deductive, and its conclusion is certain :: the conclusion goes beyond the cases seen", "It is inductive, and its conclusion is certain :: induction gives only probability", "It is deductive, and one black swan would refute it :: the movement is from cases to a rule"],
        "The argument moves from observed cases to a general rule, so it is inductive. A single counter-example is enough to show that the rule is false.")
    k.m("If it rains, the match is cancelled. The match was not cancelled. What follows validly?", "It did not rain", ["It rained :: contradicts the premises", "It may have rained :: rain would have led to cancellation", "The match was played in the rain :: rain would have led to cancellation"],
        "The argument has the form: if p then q; not q; therefore not p. This valid form is called modus tollens.",
        t=(lambda w: [all(not p for p, q in w), all(p for p, q in w), any(p for p, q in w), any(p and not q for p, q in w)])([(p, q) for p, q in product([0, 1], repeat=2) if (not p or q) and not q]))
    k.h("If a number is divisible by 6, it is even. The number n is even. Therefore n is divisible by 6. What is wrong with this argument?", "It affirms the consequent", ["It denies the antecedent :: that fault begins from 'n is not divisible by 6'", "It has a false first premise :: every multiple of 6 is even", "It begs the question :: the conclusion is not assumed in a premise"],
        "From 'if p then q' and 'q', nothing follows about p. The number 4 is even but is not divisible by 6, which shows that the form is invalid.",
        c="It affirms the consequent" if any(n % 2 == 0 and n % 6 for n in range(1, 10)) and all(n % 2 == 0 for n in range(6, 600, 6)) else "")

    k.mt("tra-analogies")
    k.e("Complete the analogy — Thermometer : Temperature :: Barometer : ?", "Pressure", ["Humidity :: is measured by a hygrometer", "Wind speed :: is measured by an anemometer", "Rainfall :: is measured by a rain gauge"],
        "The first pair links an instrument with the quantity it measures. A barometer measures atmospheric pressure.")
    k.e("Which pair has the same relation as Author : Book?", "Sculptor : Statue", ["Reader : Library :: links a person with a place", "Painter : Brush :: links a person with a tool", "Teacher : School :: links a person with a place of work"],
        "An author creates a book, so the relation is creator and creation. A sculptor creates a statue.")
    k.m("What makes an argument by analogy stronger?", "More relevant similarities between the things compared", ["More irrelevant similarities between the things compared :: do not support the conclusion", "More relevant differences between the things compared :: weaken the argument", "A bolder conclusion drawn from the same similarities :: is harder to support"],
        "An analogy supports its conclusion only through features that bear on that conclusion. Relevant differences and bolder conclusions weaken it.")
    k.h("'A state is like a ship, and a ship needs one captain, so a state needs one ruler.' What is the main weakness of this argument?", "States and ships differ in relevant ways", ["The conclusion merely repeats a premise :: the conclusion is new, not a repetition", "The argument attacks a person :: no person is attacked", "The argument relies on popular opinion :: no appeal is made to what most people think"],
        "The argument is an analogy, and its strength depends on relevant similarity. A ship has a single agreed destination and a crew under orders, whereas citizens may differ about ends, so the analogy is weak.")

    k.mt("tra-venn")
    k.e("In a Venn diagram of the proposition 'Some S are P', where is the mark 'x' placed?", "In the region common to S and P", ["In the part of S outside P :: represents 'Some S are not P'", "In the part of P outside S :: represents 'Some P are not S'", "In the region outside both S and P :: says nothing about S or P"],
        "An 'x' shows that a region has at least one member. 'Some S are P' says that something is both S and P.")
    ps = [("A", "M", "P"), ("I", "S", "M")]
    k.m("All poets are dreamers. Some teachers are poets. Which conclusion follows validly?", "Some teachers are dreamers", ["All teachers are dreamers :: only some teachers are known to be poets", "No teachers are dreamers :: contradicts the premises", "Some teachers are not dreamers :: nothing is said about teachers who are not poets"],
        "The teachers who are poets lie inside the circle of dreamers. So at least some teachers are dreamers.",
        t=[follows(ps, ("I", "S", "P")), follows(ps, ("A", "S", "P")), follows(ps, ("E", "S", "P")), follows(ps, ("O", "S", "P"))])
    ab = 40 + 30 - (50 - 5)
    k.m("In a group of 50 people, 40 read Hindi, 30 read English and 5 read neither. How many read both languages?", "25", ["20 :: ignores the 5 who read neither", "15 :: gives those who read only Hindi", "10 :: subtracts 30 from 40"],
        "The number who read at least one language is 50 − 5 = 45. Those who read both are 40 + 30 − 45 = 25.", c=R(ab))
    V4 = {"All M are P; all S are M; so all S are P": ([("A", "M", "P"), ("A", "S", "M")], ("A", "S", "P")),
          "All P are M; all S are M; so all S are P": ([("A", "P", "M"), ("A", "S", "M")], ("A", "S", "P")),
          "Some M are P; all M are S; so all S are P": ([("I", "M", "P"), ("A", "M", "S")], ("A", "S", "P")),
          "No M are P; no S are M; so no S are P": ([("E", "M", "P"), ("E", "S", "M")], ("E", "S", "P"))}
    vk = list(V4)
    k.h("Using Venn diagrams, decide which of these syllogisms is valid.", vk[0], [f"{vk[1]} :: the middle term M is not distributed", f"{vk[2]} :: a universal conclusion is drawn from a particular premise", f"{vk[3]} :: nothing follows from two negative premises"],
        "If all S are M and all M are P, then S lies wholly inside M and M wholly inside P, so S lies inside P. In each of the other forms a diagram can be drawn in which the premises are true and the conclusion is false.",
        t=[follows(*V4[v]) for v in vk])

    k.mt("tra-indian-logic")
    k.e("In Indian philosophy, the word 'pramana' means:", "A means of valid knowledge", ["The object of knowledge :: is called prameya", "The knower :: is called pramata", "Valid knowledge itself :: is called prama"],
        "Pramana is the instrument by which prama, or valid knowledge, is gained. The knower is pramata and the thing known is prameya.", basis="Nyaya theory of knowledge")
    k.m("Which school accepts perception as the only means of valid knowledge?", "Charvaka", ["Nyaya :: accepts four pramanas", "Samkhya :: accepts perception, inference and testimony", "Advaita Vedanta :: accepts six pramanas"],
        "The Charvaka school rejects inference because the universal relation on which it rests cannot be perceived. It therefore accepts pratyaksha alone.", basis="Charvaka theory of knowledge")
    k.m("How many pramanas are accepted by the Nyaya school?", "Four", ["Two :: are accepted by the Buddhist and Vaisheshika schools", "Three :: are accepted by Samkhya and Yoga", "Six :: are accepted by the Bhatta Mimamsa and Advaita Vedanta schools"],
        "Nyaya accepts perception, inference, comparison and verbal testimony. These are pratyaksha, anumana, upamana and shabda.", basis="Nyaya Sutra (four pramanas)")
    k.h("Which two pramanas does the Bhatta Mimamsa school accept as separate means but the Nyaya school does not?", "Arthapatti, anupalabdhi", ["Upamana, shabda :: are accepted by Nyaya as separate means", "Pratyaksha, anumana :: are accepted by Nyaya as separate means", "Anumana, upamana :: are accepted by Nyaya as separate means"],
        "Mimamsa treats arthapatti (presumption) as an independent source, and Bhatta Mimamsa adds anupalabdhi (non-cognition) for knowing absences. Nyaya reduces the first to inference and explains absences by perception or inference.",
        basis="Stanford Encyclopedia of Philosophy, Epistemology in Classical Indian Philosophy, 7.2–7.3", doubt=(1, "Transliteration varies: anupalabdhi / anupalabddhi"))

    k.mt("tra-pramanas")
    k.e("Knowledge gained through direct contact of the senses with an object is called:", "Pratyaksha", ["Anumana :: is knowledge by inference", "Upamana :: is knowledge by comparison", "Shabda :: is knowledge from reliable testimony"],
        "Pratyaksha means perception. The other three depend on earlier knowledge of a sign, a likeness or a trustworthy statement.", basis="UGC NET Paper 1 syllabus, Unit VI (pramanas)")
    k.m("A person told that a gavaya looks like a cow sees such an animal in the forest and recognises it as a gavaya. Which pramana is this?", "Upamana", ["Shabda :: gave only the earlier description", "Anumana :: would need an invariable relation between a sign and what it proves", "Arthapatti :: would need an otherwise unexplained fact"],
        "Upamana is knowledge of the link between a name and the thing named, gained through likeness. The gavaya is the standard Nyaya example.", basis="Nyaya theory of upamana")
    k.m("Devadatta is stout but does not eat by day, so it is supposed that he eats at night. Which pramana does this classical example illustrate?", "Arthapatti", ["Anupalabdhi :: is knowledge of absence through non-apprehension", "Upamana :: is knowledge through likeness", "Pratyaksha :: is direct perception, and no one has seen him eat at night"],
        "Arthapatti, or postulation, supposes a fact without which a known fact cannot be explained. Stoutness together with fasting by day is explained only by eating at night.", basis="Mimamsa theory of arthapatti")
    k.m("A person looks at a table and comes to know that there is no jar on it. In Bhatta Mimamsa, this knowledge of absence is gained through:", "Anupalabdhi", ["Shabda :: no one has told the person about the jar", "Upamana :: no likeness is involved", "Arthapatti :: no unexplained fact is being accounted for"],
        "Anupalabdhi means non-apprehension. A thing that would have been perceived if it were present is known to be absent because it is not perceived.", basis="Stanford Encyclopedia of Philosophy, Epistemology in Classical Indian Philosophy, 7.3")

    k.mt("tra-structure-and-kinds")
    k.e("In the inference 'The hill has fire because it has smoke', what is the hetu?", "Smoke", ["The hill :: is the paksha, the subject of the inference", "Fire :: is the sadhya, that which is to be proved", "The kitchen :: is a common example (udaharana), not the reason"],
        "Hetu is the reason or sign from which the inference is drawn. Here smoke is the sign, fire is the sadhya and the hill is the paksha.", basis="Nyaya theory of anumana")
    k.e("The invariable relation between the hetu and the sadhya, on which an inference rests, is called:", "Vyapti", ["Paksha :: is the subject of the inference", "Upanaya :: is a member of the five-membered syllogism", "Pratijna :: is the statement of what is to be proved"],
        "Vyapti is the universal relation, such as 'wherever there is smoke, there is fire'. Without it the hetu cannot prove the sadhya.", basis="Nyaya theory of anumana")
    k.h("What is the correct order of the five members of the Nyaya syllogism?", "Pratijna, hetu, udaharana, upanaya, nigamana", ["Hetu, pratijna, upanaya, udaharana, nigamana :: puts the reason before the thesis", "Pratijna, udaharana, hetu, nigamana, upanaya :: places the conclusion before the application", "Udaharana, hetu, pratijna, upanaya, nigamana :: begins with the example"],
        "The order is thesis, reason, example with the universal rule, application to the case, and conclusion. The five members are used in inference for others (pararthanumana).", basis="Nyaya Sutra (five members of a syllogism)")
    k.h("'Jones was not a kind man, since he gave his life for others.' Among the Nyaya pseudo-provers (hetvabhasa), this argument shows a fallacy of:", "Contradiction", ["Deviation :: arises when the sign is not reliably tied to what is to be proved", "Unestablishment :: arises when the sign is not actually present in the subject", "Counterbalance :: arises when an equally strong argument supports the opposite"],
        "Giving one's life for others is a mark of kindness, so the reason establishes a conclusion opposed to the thesis. Nyaya calls such a pseudo-prover a fallacy of contradiction.", basis="Internet Encyclopedia of Philosophy, Nyaya, 1.b (inferential fallacies)",
        doubt=(2, "Key uses the English names given by the Internet Encyclopedia of Philosophy"))
    k.h("Inferring past rain from a river that is swollen and muddy is which of the three kinds of inference listed in Nyaya-sutra 1.1.5?", "From effect to cause", ["From cause to effect :: would infer coming rain from dark clouds", "From what is commonly seen :: rests on a correlation that is not causal", "From reliable testimony :: is shabda, a separate means of knowledge"],
        "Nyaya-sutra 1.1.5 calls inference threefold: from cause to effect, from effect to cause, and from what is commonly seen. A swollen river is an effect, and past rain is its cause.", basis="Internet Encyclopedia of Philosophy, Nyaya, 1.b.i (Nyaya-sutra 1.1.5)",
        doubt=(3, "Sanskrit names of the three kinds dropped: commentators read them differently"))

    # ───────── Data Interpretation (6/8/6) ─────────
    k.mt("tra-sources")
    k.e("Data collected by an investigator for the first time for a specific purpose are called:", "Primary data", ["Secondary data :: were collected earlier by someone else", "Tertiary data :: are compiled from other compilations", "Grouped data :: are data arranged in classes"],
        "Primary data are original, for example answers to one's own questionnaire. Secondary data are taken from sources such as published reports.")
    k.e("Which of these is a secondary source for a researcher studying literacy?", "A published census report", ["An interview held by the researcher :: yields primary data", "The researcher's own test of reading :: yields primary data", "The researcher's own classroom observation :: yields primary data"],
        "The census report was prepared by another agency for its own purposes. The researcher uses data that already exist, so they are secondary.")
    k.m("Arranging the population of a country by state is an example of which classification of data?", "Geographical", ["Chronological :: arranges data by time", "Qualitative :: arranges data by attributes such as occupation", "Quantitative :: arranges data by the size of a measured variable"],
        "Geographical, or spatial, classification is based on place. A list of the same population by census year would be chronological.")
    k.m("A questionnaire sent by post has a low rate of return. What is the main risk to the findings?", "Non-response bias", ["Interviewer bias :: does not arise, as there is no interviewer", "Rounding error :: concerns how figures are recorded", "Double counting :: concerns repeated entries"],
        "Those who reply may differ from those who do not. The results then do not represent the whole sample.")
    k.e("A marks list is grouped as 0–10, 10–20, 20–30 and so on, by the exclusive method. In which class is a score of exactly 20 placed?", "20–30", ["10–20 :: its upper limit is excluded from the class", "Both 10–20 and 20–30 :: a value is counted only once", "A separate class for 20 :: is not needed when classes are continuous"],
        "In the exclusive method the upper limit of a class is not included in it. So 20 belongs to the class that begins with 20.",
        c="{0}–{1}".format(*[(a, a + 10) for a in range(0, 50, 10) if a <= 20 < a + 10][0]))

    k.mt("tra-quantitative-and-qualitative")
    k.e("Which of the following is qualitative data?", "Blood groups of donors", ["Heights of students in centimetres :: are measured numbers", "Number of books in libraries :: is a count", "Daily rainfall in millimetres :: is a measured number"],
        "Qualitative data describe attributes or categories. A blood group is a category and not a quantity.")
    k.m("Student ranks in a competition (first, second, third) are measured on which scale?", "Ordinal", ["Nominal :: names categories without any order", "Interval :: needs equal gaps between successive values", "Ratio :: needs equal gaps and a true zero"],
        "An ordinal scale shows order but not the size of the gaps. The gap between first and second may differ from the gap between second and third.")
    k.m("Which measure of central tendency can be used with nominal data?", "Mode", ["Mean :: needs values that can be added", "Median :: needs values that can be put in order", "Geometric mean :: needs positive numbers"],
        "Nominal data only name categories, so they cannot be added or ordered. The most frequent category, the mode, can still be found.")
    k.h("Why is 40 °C not 'twice as hot' as 20 °C?", "The Celsius scale has no true zero", ["The Celsius scale has no fixed unit :: its degrees are equal in size", "The Celsius scale gives only an order :: it also gives equal intervals", "The Celsius scale is a nominal scale :: it measures quantity, not category"],
        "Celsius is an interval scale, and its zero is an agreed point and not the absence of heat. Ratios are meaningful only on a ratio scale, such as the kelvin scale.")
    k.h("A study first interviews 20 teachers to find themes and then surveys 500 teachers to measure how common those themes are. Which design is this?", "Exploratory sequential mixed-methods design", ["Explanatory sequential mixed-methods design :: begins with the quantitative phase", "Convergent parallel mixed-methods design :: runs both phases at the same time", "Single-phase quantitative survey design :: has no qualitative phase"],
        "In an exploratory sequential design, qualitative work comes first and shapes the quantitative phase that follows. An explanatory design reverses this order.")

    k.mt("tra-graphical")
    k.e("Which diagram is best for showing the share of each item in a family's total expenditure?", "Pie chart", ["Histogram :: shows the distribution of a continuous variable", "Scatter plot :: shows the relation between two variables", "Ogive :: shows cumulative frequency"],
        "A pie chart divides a circle in proportion to the parts of a whole. It is suited to shares of a total.")
    k.m("Expenditure on rent is shown by a sector of 72° in a pie chart. If total expenditure is ₹25,000, how much is spent on rent?", "₹5,000", ["₹7,200 :: multiplies 72 by 100 and does not use 360°", "₹18,000 :: takes 72% of the total", "₹20,000 :: gives the expenditure on all the other items"],
        "72° is 72/360 = one-fifth of the circle. One-fifth of ₹25,000 is ₹5,000.", c="₹{:,}".format(int(R(72, 360) * 25000)))
    en = {2018: 400, 2019: 500, 2020: 450, 2021: 540}
    gr = {y: R(en[y] - en[y - 1], en[y - 1]) for y in (2019, 2020, 2021)}
    k.m("A college enrolled 400 students in 2018, 500 in 2019, 450 in 2020 and 540 in 2021. In which year was the percentage growth over the previous year the highest?", "2019", ["2021 :: its growth is 20%, less than the 25% of 2019", "2020 :: enrolment fell that year", "2018 :: no earlier figure is given for comparison"],
        "The growth was 100/400 = 25% in 2019 and 90/450 = 20% in 2021. There was a fall of 10% in 2020.", c=str(max(gr, key=gr.get)))
    k.h("The marks of 40 students are shown by a less-than ogive that passes through (30, 10), (40, 20) and (50, 32). What is the median mark?", "40", ["20 :: gives the cumulative frequency at the median", "30 :: is the mark below which 10 students fall", "50 :: is the mark below which 32 students fall"],
        "The median corresponds to a cumulative frequency of 40/2 = 20. On the ogive this occurs at a mark of 40.", c=R([m for m, f in ((30, 10), (40, 20), (50, 32)) if f == 40 // 2][0]))
    k.h("In a table, institution P has 60 passes out of 80 candidates, Q has 90 out of 125, R has 72 out of 90 and S has 110 out of 150. Which institution has the highest pass percentage?", "R", ["P :: has 75%", "Q :: has 72%", "S :: has the most passes but only about 73%"],
        "The pass percentages are 75 for P, 72 for Q, 80 for R and about 73.3 for S. The highest is that of R.", c=max({"P": R(60, 80), "Q": R(90, 125), "R": R(72, 90), "S": R(110, 150)}.items(), key=lambda z: z[1])[0])

    k.mt("tra-data-and-governance")
    k.e("Data that anyone can freely access, use and share are known as:", "Open data", ["Metadata :: are data that describe other data", "Big data :: are data of very large volume, speed and variety", "Personal data :: relate to an identifiable individual"],
        "Open data are published in usable formats with few limits on reuse. Governments release such data to improve transparency.")
    k.m("What is metadata?", "Data that describe other data", ["Data that have been deleted :: are simply lost or archived data", "Data collected by satellites only :: names one source, not a kind of description", "Data that are kept secret by law :: are classified data"],
        "Metadata give details such as the source, date, units and definitions of a data set. They help users to find data and to interpret them correctly.")
    k.m("Which Act gives Indian citizens a legal right to seek information held by public authorities?", "Right to Information Act, 2005", ["Information Technology Act, 2000 :: gives legal recognition to electronic records and signatures", "Official Secrets Act, 1923 :: protects certain official information from disclosure", "Collection of Statistics Act, 2008 :: provides for the collection of statistics"],
        "The Right to Information Act, 2005 lets citizens request information from public authorities, subject to listed exemptions. It aims at transparency and accountability.",
        basis="Right to Information Act, 2005, s. 3")
    k.h("A government uses census data collected ten years earlier to allot school places. What is the main weakness of this use of data?", "The data may no longer reflect the population", ["The data were collected by an official agency :: is not a weakness in itself", "The data cover the entire population :: is a strength of a census", "The data are expressed in numbers :: is needed for planning"],
        "Births, deaths and migration change a population over ten years. Good governance needs data that are timely as well as accurate.")
    k.ar("h", "Personal details are usually removed before government data are published as open data.", "Open data can be freely reused by anyone.", (1, 1, 1),
         "Because anyone may reuse open data, personal details in them could harm the people concerned. Removing such details protects privacy, so R explains A.", doubt=(2, "Whether R 'explains' A is a matter of judgement"))
