"""QRE-TRA-A part 1: Teaching Aptitude (20); Research Aptitude (20); Communication (20)."""
from fractions import Fraction as F

ST = "Which of the statements given above is/are correct?"


def add_all(k):
    # ───────────────── Teaching Aptitude (6/8/6) ─────────────────
    k.mt("tra-teaching-concept")
    k.e("At which level of teaching is the learner mainly expected to recall facts and reproduce them?", "Memory level",
        ["Understanding level :: expects the learner to see relationships and apply generalisations", "Reflective level :: expects the learner to examine problems critically", "Autonomous level :: is not one of the three standard levels"],
        "Memory-level teaching stresses the presentation and retention of facts. Understanding-level teaching adds meaning and relationships, and reflective-level teaching is centred on problems.",
        basis="UGC NET Paper 1 syllabus, Unit I (levels of teaching)")
    k.m("A teacher gives a class an open problem with no single answer and asks learners to frame and test their own hypotheses. Which level of teaching is this?", "Reflective level",
        ["Memory level :: would stop at recall of facts", "Understanding level :: would explain relationships but not leave the problem open", "Pre-operational level :: is a stage in Piaget's theory, not a level of teaching"],
        "Reflective-level teaching is centred on a problem and calls for critical and creative thinking. The learner is an active inquirer and the teacher acts as a guide.",
        basis="UGC NET Paper 1 syllabus, Unit I (levels of teaching)")
    k.m("Consider the following statements about teaching:\n1. Teaching is a purposeful, goal-directed activity.\n2. Teaching can take place only in a formal institution.\n3. Teaching involves interaction between teacher and learner.\n" + ST, "1 and 3 only",
        ["1 only :: misses that interaction is central to teaching", "2 and 3 only :: teaching also takes place informally, for example at home", "1, 2 and 3 :: wrongly accepts statement 2"],
        "Teaching is intentional and interactive, so statements 1 and 3 are correct. It may be formal, informal or non-formal, so statement 2 is wrong.")
    k.h("In the revised version of Bloom's taxonomy (2001), which cognitive process is placed at the highest level?", "Create",
        ["Evaluate :: is placed just below the highest level", "Analyse :: is placed two levels below the highest", "Synthesis :: is a category of the original version, not of the revised one"],
        "The revised order is remember, understand, apply, analyse, evaluate and create. In the original taxonomy evaluation was the highest and synthesis came just below it.",
        basis="Anderson and Krathwohl, revised Bloom's taxonomy (2001)")

    k.mt("tra-learner-s")
    k.e("According to Piaget, abstract and hypothetical thinking develops in which stage?", "Formal operational stage",
        ["Concrete operational stage :: supports logical thinking about real objects and events only", "Pre-operational stage :: is marked by symbolic but not yet logical thought", "Sensorimotor stage :: is the stage of infancy, based on senses and movement"],
        "The formal operational stage begins at about 11 to 12 years. The learner can now reason about possibilities and hypotheses, not only about concrete objects.",
        basis="Piaget's theory of cognitive development")
    k.m("Which feature best distinguishes adult learners from children, according to Knowles's idea of andragogy?", "They want to know how learning will be useful to them",
        ["They depend fully on the teacher for direction :: describes pedagogy, not andragogy", "They bring little experience to the learning situation :: adults bring rich experience", "They are motivated mainly by marks and external rewards :: andragogy stresses internal motives"],
        "Knowles held that adults are self-directed, bring experience and are ready to learn what they need for real tasks. They want to know why something should be learnt.",
        basis="Knowles's theory of andragogy")
    k.h("A learner can solve a problem with a teacher's hints but not alone. In Vygotsky's terms, the problem lies in the learner's:", "Zone of proximal development",
        ["Zone of actual development :: covers what the learner can already do alone", "Stage of cognitive equilibrium :: is Piaget's idea of balance between schemas and experience", "Level of learned helplessness :: is Seligman's idea of giving up after repeated failure"],
        "The zone of proximal development is the gap between what a learner can do alone and what the learner can do with help. Support given in this zone is often called scaffolding.",
        basis="Vygotsky's socio-cultural theory")

    k.mt("tra-factors")
    k.e("Which of the following is a teacher-related factor affecting teaching?", "Command of the subject",
        ["Prior knowledge of the students :: is a learner-related factor", "Quality of the laboratory :: is an institutional facility", "Size of the classroom :: is part of the learning environment"],
        "Subject knowledge belongs to the teacher. Prior knowledge belongs to the learner, while laboratories and classrooms belong to facilities and environment.")
    k.m("A class with a wide range of prior knowledge is about to begin a new unit. What should the teacher do first?", "Assess what the learners already know",
        ["Teach to the level of the ablest learners :: leaves the others behind", "Group the learners by their previous year's rank :: rank does not show what they know about this unit", "Cover the syllabus at a faster pace :: ignores the differences in readiness"],
        "New learning builds on existing knowledge. A quick diagnostic check shows where learners stand, and teaching can then be adjusted.")
    k.ar("h", "Motivated learners usually learn more effectively than unmotivated ones.", "Motivation directs a learner's attention and sustains effort.", (1, 1, 1),
         "Both statements are accepted findings in the study of learning. Attention and sustained effort are the means by which motivation improves learning, so R explains A.")

    k.mt("tra-methods-of-teaching")
    k.e("Which of these is a learner-centred method of teaching?", "Project method", ["Lecture method :: is teacher-centred, with learners mostly listening", "Demonstration by the teacher :: the teacher performs while learners watch", "Dictation of notes :: the teacher controls all of the content and pace"],
        "In the project method, learners plan and carry out a task and learn by doing it. The teacher acts as a guide.")
    k.m("Consider the following statements:\n1. In a flipped classroom, learners study the content before class and use class time for discussion and problem solving.\n2. In team teaching, two or more teachers share responsibility for planning and teaching the same group.\n3. A MOOC limits enrolment to the students of one institution.\n" + ST, "1 and 2 only",
        ["1 only :: misses that statement 2 describes team teaching correctly", "2 and 3 only :: a MOOC is open to large numbers from anywhere", "1, 2 and 3 :: wrongly accepts statement 3"],
        "Statements 1 and 2 describe the flipped classroom and team teaching correctly. The first O in MOOC stands for 'open', so enrolment is not limited to one institution.")
    k.h("Which sequence shows the four quadrants of a SWAYAM course?", "e-tutorial, e-content, discussion forum, self-assessment",
        ["Lecture, seminar, practical, term paper :: lists traditional teaching activities", "e-tutorial, viva voce, field work, proctored examination :: mixes in activities that are not quadrants", "e-content, webinar, internship, peer review :: only e-content is one of the quadrants"],
        "SWAYAM courses follow a four-quadrant approach: video tutorials, reading material, a discussion forum for doubts, and self-assessment tests and assignments.",
        basis="SWAYAM four-quadrant approach (Ministry of Education / UGC)", doubt=(1, "Quadrant names are worded slightly differently in different official notes (for example 'web resources')"))

    k.mt("tra-teaching-support")
    k.e("Which of the following is a non-projected teaching aid?", "Wall chart", ["Film strip :: needs a projector", "Slide shown through a multimedia projector :: is projected", "Transparency on an overhead projector :: is projected"],
        "A wall chart is seen directly. The other three need light to be thrown on a screen.")
    k.m("In Edgar Dale's Cone of Experience, which kind of experience lies at the base of the cone?", "Direct experience", ["Verbal symbols :: lie at the top, as the most abstract", "Visual symbols :: lie just below the top", "Motion pictures :: lie in the middle of the cone"],
        "The cone runs from the most concrete experience at the base to the most abstract at the top. Direct, purposeful experience is the most concrete.",
        basis="Dale's Cone of Experience")
    k.h("Which use of ICT in teaching is synchronous?", "Live discussion by video conference", ["A recorded lecture watched at home :: learners watch at different times", "Comments posted on a course forum over a week :: replies come after a delay", "An assignment submitted by e-mail :: there is no interaction in real time"],
        "Synchronous communication needs the participants to be present at the same time. The other three can be done at a time chosen by each learner.")

    k.mt("tra-evaluation")
    k.e("Evaluation carried out during a course to improve teaching and learning is called:", "Formative evaluation", ["Summative evaluation :: is carried out at the end to judge achievement", "Placement evaluation :: is carried out before teaching to find the entry level", "Norm-referenced evaluation :: compares a learner with a group"],
        "Formative evaluation gives feedback while learning is still in progress. Summative evaluation comes at the end of a unit or course.")
    k.m("A test gives nearly the same scores when repeated on the same group under similar conditions. Which quality does this show?", "Reliability", ["Validity :: means that the test measures what it claims to measure", "Objectivity :: means that different examiners give the same marks", "Usability :: refers to ease of administration, scoring and cost"],
        "Reliability means consistency of measurement. A reliable test may still lack validity if it measures the wrong thing consistently.")
    cr = [(4, 8), (4, 7), (2, 9)]
    g = F(sum(c * p for c, p in cr), sum(c for c, _ in cr))
    k.h("Under a credit-based system, a student earns 8 grade points in a 4-credit course, 7 in another 4-credit course and 9 in a 2-credit course. What is the student's SGPA?", "7.8",
        ["8.0 :: takes the simple average and ignores the credits", "7.5 :: leaves out the 2-credit course", "6.0 :: leaves the 2-credit course out of the points but not out of the credits"],
        "SGPA is the credit-weighted average of grade points. It is (4 × 8 + 4 × 7 + 2 × 9)/10 = 78/10 = 7.8.", c=str(float(g)),
        basis="UGC guidelines on the Choice Based Credit System")
    k.m("In a criterion-referenced test, a learner's score is judged against:", "A fixed standard of performance", ["The average score of the group :: is the basis of norm-referenced testing", "The learner's own earlier score :: is the basis of self-referenced assessment", "The highest score in the group :: is a comparison with other learners"],
        "Criterion-referenced tests ask whether the learner has reached a stated level of mastery. The performance of other learners does not affect the result.")

    # ───────────────── Research Aptitude (6/8/6) ─────────────────
    k.mt("tra-research-meaning")
    k.e("Research undertaken mainly to add to knowledge, without an immediate practical use in view, is called:", "Fundamental research", ["Applied research :: aims to solve a practical problem", "Action research :: aims to improve the researcher's own practice", "Evaluation research :: judges the worth of a programme"],
        "Fundamental research is also called basic or pure research. Its aim is to build or test theory, although uses may follow later.")
    k.m("A school teacher studies why her students make spelling errors and changes her own classroom practice on the basis of the findings. This is an example of:", "Action research", ["Fundamental research :: aims to build general theory", "Historical research :: studies past events through sources", "Ex post facto research :: studies causes after the event without changing anything"],
        "Action research is carried out by practitioners to solve an immediate problem in their own setting. Its findings are applied there and then reviewed.")
    k.h("Which statement is most consistent with the post-positivist approach to research?", "Reality exists, but it can be known only imperfectly", ["Reality can be known fully through objective observation :: is the positivist position", "There is no reality apart from individual constructions :: is a constructivist position", "Only quantities that can be measured are worth studying :: is closer to a narrow positivist view"],
        "Post-positivists keep the idea of an external reality but accept that observation is fallible and laden with theory. They therefore test claims critically and use more than one method.",
        basis="UGC NET Paper 1 syllabus, Unit II (positivism and post-positivism)")
    k.ar("m", "Research is said to be a systematic process.", "Research always begins with a hypothesis.", (1, 0, 0),
         "Research follows planned, ordered steps, so A is true. Many exploratory, historical and qualitative studies start with questions and not with a hypothesis, so R is false.")

    k.mt("tra-methods-of-research")
    k.e("Which method of research involves the deliberate manipulation of an independent variable?", "Experimental method", ["Historical method :: studies past events from records", "Descriptive survey method :: records conditions as they are", "Case study method :: examines one unit in depth without manipulation"],
        "In an experiment the researcher changes the independent variable and controls other conditions. The effect on the dependent variable is then observed.")
    k.m("Which sampling method gives every member of the population an equal and independent chance of selection?", "Simple random sampling", ["Quota sampling :: fills fixed quotas by the choice of the interviewer", "Snowball sampling :: depends on referrals from earlier respondents", "Purposive sampling :: selects cases by the judgement of the researcher"],
        "Simple random sampling is a probability method in which chance alone decides selection. The other three are non-probability methods.")
    k.h("A researcher lives in a village for a year to describe its customs from the point of view of its people. Which method is this?", "Ethnography", ["Phenomenology :: studies the lived experience of a particular phenomenon", "Grounded theory :: aims to build a theory from the data", "Content analysis :: studies the content of texts or media"],
        "Ethnography studies the culture of a group through long stay and participant observation. Its aim is to describe life as members of the group see it.")

    k.mt("tra-steps")
    k.e("Which of these normally comes first in the research process?", "Identifying the problem", ["Collecting the field data :: follows the choice of design and sample", "Testing the hypothesis :: follows data collection", "Writing the report :: is the final step"],
        "Every later step depends on a clear problem. The review of literature, hypothesis, design, data collection and analysis follow from it.")
    k.m("A researcher rejects a null hypothesis that is actually true. What has occurred?", "Type I error", ["Type II error :: means failing to reject a false null hypothesis", "Sampling error :: is the chance difference between a sample and its population", "Standard error :: measures the spread of a sampling distribution"],
        "Rejecting a true null hypothesis is a Type I error. Its probability is the level of significance chosen by the researcher.")
    k.h("Arrange these steps in the usual order:\n(a) Formulating the hypothesis\n(b) Reviewing the literature\n(c) Analysing the data\n(d) Selecting the sample", "(b), (a), (d), (c)",
        ["(a), (b), (c), (d) :: places analysis before the sample is chosen", "(d), (b), (a), (c) :: chooses the sample before the hypothesis is framed", "(b), (d), (a), (c) :: chooses the sample before the hypothesis is framed, though after the review"],
        "The review of literature helps to sharpen the hypothesis. The sample is then selected to test it, and the data are analysed last.")

    k.mt("tra-thesis")
    k.e("Where are the full details of all the sources cited in a thesis usually listed?", "In the references", ["In the abstract :: gives a short summary of the study", "In the appendix :: holds supporting material such as questionnaires", "In the acknowledgements :: thanks those who helped"],
        "The references give the author, year, title and publication details of each cited source. This lets readers trace the sources.")
    k.m("Which in-text citation follows the APA style for a direct reference to a work by Sharma published in 2015?", "(Sharma, 2015)", ["[1] :: is the numbered form used in IEEE style", "(Sharma 45) :: is the author and page form used in MLA style", "Sharma¹ :: is a footnote number, as in the notes form of Chicago style"],
        "APA uses the author–date system with a comma between the name and the year. A page number is added for a direct quotation.",
        basis="APA Publication Manual (author–date citation)")
    k.h("An article is organised in the IMRaD format. In which section would the reader expect the findings to be interpreted and compared with earlier studies?", "Discussion", ["Results :: reports the findings without much interpretation", "Methods :: explains how the study was done", "Introduction :: gives the background and the research question"],
        "IMRaD stands for Introduction, Methods, Results and Discussion. The discussion explains what the results mean and how they relate to other work.")

    k.mt("tra-application-of-ict")
    k.e("Which software is used mainly to manage references and citations?", "Zotero", ["SPSS :: is used for statistical analysis", "NVivo :: is used to analyse qualitative data", "PowerPoint :: is used to prepare presentations"],
        "Zotero stores bibliographic details and inserts formatted citations in documents. Mendeley and EndNote do similar work.")
    k.m("What does a DOI attached to a journal article provide?", "A permanent identifier for the article", ["A measure of the article's citations :: is given by citation counts", "A licence to reuse the article :: is given by a copyright licence such as Creative Commons", "A record of the reviewers' comments :: is held by the journal"],
        "A Digital Object Identifier is a persistent code that leads to the article even if its web address changes. It says nothing about quality or reuse rights.")
    k.m("Which Indian repository, maintained by INFLIBNET, holds the full text of theses submitted to universities?", "Shodhganga", ["ShodhShuddhi :: provides access to plagiarism-detection software", "Vidwan :: is a database of experts and researchers", "e-ShodhSindhu :: provides access to e-journals and e-books"],
        "Shodhganga is the national repository of Indian electronic theses. Universities deposit theses there so that they are openly available.",
        basis="INFLIBNET Centre (Shodhganga)")

    k.mt("tra-research-ethics")
    k.e("Presenting another person's words or ideas as one's own without credit is called:", "Plagiarism", ["Fabrication :: means making up data", "Falsification :: means altering data or methods", "Paraphrasing :: is acceptable if the source is cited"],
        "Plagiarism is the use of another's work without acknowledgement. Fabrication and falsification concern the data themselves.")
    k.m("A researcher drops the readings that do not support the hypothesis and does not report this. Which form of misconduct is this?", "Falsification", ["Plagiarism :: concerns the use of others' work without credit", "Fabrication :: concerns data that were never collected", "Salami slicing :: means splitting one study into several papers"],
        "Falsification covers changing or omitting data so that the record is not accurate. Fabrication, in contrast, is inventing data.")
    k.h("Under the UGC regulations of 2018 on academic integrity, what is the upper limit of similarity that attracts no penalty (Level 0)?", "10%", ["40% :: is the upper limit of Level 1", "60% :: is the upper limit of Level 2", "25% :: is not one of the limits in the regulations"],
        "The regulations grade similarity as Level 0 (up to 10%), Level 1 (above 10% to 40%), Level 2 (above 40% to 60%) and Level 3 (above 60%). Level 0 carries no penalty.",
        basis="UGC (Promotion of Academic Integrity and Prevention of Plagiarism in Higher Educational Institutions) Regulations, 2018",
        doubt=(2, "Rests on the 2018 UGC regulations as notified; check that they have not been replaced"))
    k.h("In a study with human participants, 'informed consent' mainly requires that participants:", "Understand the study and agree freely to take part", ["Sign the form before the study is explained to them :: consent without understanding is not informed", "Agree to remain until the study is finished :: participants may withdraw at any time", "Accept that their names may be published :: privacy must be protected"],
        "Consent must rest on adequate information and must be voluntary. Participants keep the right to withdraw without loss.",
        doubt=(1, "Key is among the longer options; within the length-cue limit"))

    # ───────────────── Communication (6/8/6) ─────────────────
    k.mt("tra-communication-meaning")
    k.e("In the communication process, the conversion of an idea into words or symbols by the sender is called:", "Encoding", ["Decoding :: is done by the receiver", "Feedback :: is the receiver's response", "Noise :: is any interference with the message"],
        "The sender encodes the idea and sends it through a channel. The receiver decodes it to recover the meaning.")
    k.e("Communication within one's own mind, such as self-talk, is known as:", "Intrapersonal communication", ["Interpersonal communication :: takes place between two or a few people", "Group communication :: takes place among several people", "Mass communication :: reaches a large, scattered audience"],
        "Intrapersonal communication has the same person as sender and receiver. The prefix 'intra' means within, while 'inter' means between.")
    k.m("Information that passes informally among employees, outside the official lines of authority, travels by:", "The grapevine", ["Downward communication :: moves formally from superior to subordinate", "Upward communication :: moves formally from subordinate to superior", "Horizontal communication :: moves formally between people at the same level"],
        "The grapevine is the informal network of an organisation. It is fast but may distort the message.")
    k.m("Consider the following statements:\n1. Communication is a two-way process when it includes feedback.\n2. Communication is always intentional.\n3. The meaning of a message can depend on its context.\n" + ST, "1 and 3 only",
        ["1 only :: misses the role of context", "2 and 3 only :: body language often communicates without intention", "1, 2 and 3 :: wrongly accepts statement 2"],
        "Feedback makes communication two-way, and context shapes meaning. Statement 2 is wrong because facial expression or silence may communicate without any intention.")
    k.h("Which set of elements makes up Berlo's model of communication?", "Source, Message, Channel, Receiver", ["Sender, Medium, Content, Response :: does not match the letters of the SMCR model", "Source, Meaning, Code, Reply :: does not match Berlo's elements", "Signal, Message, Channel, Response :: replaces the source and the receiver"],
        "Berlo's model is known as the SMCR model. It lists the factors, such as skills, attitudes and knowledge, that affect the source and the receiver.",
        basis="Berlo's SMCR model (1960)")

    k.mt("tra-effective")
    k.e("The study of how people use personal space and distance in communication is called:", "Proxemics", ["Kinesics :: is the study of body movement and gesture", "Chronemics :: is the study of the use of time", "Haptics :: is the study of touch"],
        "Proxemics, a term introduced by Edward T. Hall, deals with space and distance. All four are branches of non-verbal communication.")
    k.m("Tone, pitch and speed of speech belong to which kind of communication?", "Paralanguage", ["Sign language :: is a full language made with gestures", "Written language :: has no vocal features", "Metalanguage :: is language used to talk about language"],
        "Paralanguage covers how something is said and not what is said. The same words can carry different meanings when the tone changes.")
    k.m("A teacher wants to find out quickly whether a class has understood a point. Which step is the most effective?", "Asking learners to explain it in their own words", ["Asking 'Have you all understood?' :: learners often say yes without having understood", "Repeating the point more loudly :: does not show whether it was understood", "Moving on and testing it at the end of term :: the feedback comes too late"],
        "Explaining in one's own words shows real understanding and gives immediate feedback. A yes-or-no question rarely does so.",
        doubt=(1, "Judgement-type item; the key rests on accepted classroom practice"))
    k.m("In Hall's terms, members of a 'high-context' culture tend to:", "Rely on shared understanding and unspoken cues", ["State every detail explicitly in words :: describes a low-context culture", "Avoid all non-verbal communication :: high-context communication depends on it", "Use written contracts for every agreement :: is typical of low-context settings"],
        "In high-context cultures much of the meaning lies in the relationship, the setting and non-verbal cues. In low-context cultures the words themselves carry most of the meaning.",
        basis="Hall's theory of high- and low-context cultures")
    k.h("Which response best shows empathetic listening to a student who says, 'I am going to fail this paper'?", "You sound worried. What is troubling you about it?", ["Do not be silly, you always do well. :: dismisses the feeling", "You should have started to study earlier. :: judges the student", "Everyone feels like that before an examination. :: turns attention away from this student"],
        "Empathetic listening reflects the speaker's feeling and invites the speaker to say more. It avoids judging, dismissing or generalising.",
        doubt=(2, "Judgement-type item; the distractors are also things a kind teacher might say"))

    k.mt("tra-barriers")
    k.e("Loud traffic outside a classroom that prevents students from hearing the teacher is an example of a:", "Physical barrier", ["Semantic barrier :: arises from the meaning of words", "Psychological barrier :: arises from emotions or attitudes", "Cultural barrier :: arises from different customs or values"],
        "Physical barriers lie in the environment, such as noise, distance or faulty equipment. They stop the signal from reaching the receiver clearly.")
    k.e("A lecturer uses technical jargon that first-year students cannot follow. Which barrier is this?", "Semantic barrier", ["Physical barrier :: concerns noise, distance and equipment", "Organisational barrier :: concerns rules, status and hierarchy", "Physiological barrier :: concerns bodily conditions such as poor hearing"],
        "Semantic barriers arise when sender and receiver do not share the meaning of the words used. Simple language and examples help to remove them.")
    k.m("A manager passes on only good news to a superior and holds back the bad news. What is this barrier called?", "Filtering", ["Information overload :: means receiving more than one can process", "Selective perception :: is distortion by the receiver, not the sender", "Stereotyping :: means judging people by the group they belong to"],
        "Filtering is the deliberate shaping of information by the sender so that it looks favourable. It grows as the number of levels in a hierarchy grows.")
    k.h("A listener notices only those parts of a speech that agree with what the listener already believes. This is an example of:", "Selective perception", ["Filtering :: is done by the sender", "Premature evaluation :: means judging before the message is complete", "Channel noise :: is interference in the medium"],
        "In selective perception the receiver's needs, beliefs and expectations decide what is noticed. The message is sent in full, but only part of it is received.")
    k.ar("h", "Feedback helps to reduce misunderstanding in communication.", "Feedback allows the sender to check how the message has been understood.", (1, 1, 1),
         "Feedback shows the sender the meaning that the receiver has formed. The sender can then correct any error, so R explains A.")

    k.mt("tra-mass-media")
    k.e("Which of the following is a print medium?", "Magazine", ["Radio :: is a broadcast medium that uses sound", "Television :: is a broadcast medium that uses sound and pictures", "Podcast :: is a digital audio medium"],
        "Print media carry text and pictures on paper, as newspapers, magazines and books do. The other three are electronic or digital.")
    k.m("The agenda-setting theory holds that the mass media are most successful in telling people:", "What to think about", ["How to vote in an election :: claims a direct effect on choice, which the theory does not", "What to buy in the market :: concerns advertising", "Whom to trust in public life :: goes beyond the claim of the theory"],
        "McCombs and Shaw found that issues given prominence in the media come to be seen as important by the public. The theory concerns the importance of issues, not the opinions held on them.",
        basis="McCombs and Shaw, agenda-setting theory")
    k.m("Which feature is typical of mass communication?", "Delayed or limited audience feedback", ["A small audience known to the sender :: is typical of group communication", "Immediate face-to-face response :: is typical of interpersonal communication", "A private message meant for one person :: is typical of a letter or a telephone call"],
        "Mass communication reaches a large, scattered and mostly anonymous audience through a medium. The sender therefore receives feedback late or not at all.")
    k.h("'The medium is the message' is a statement associated with:", "Marshall McLuhan", ["Harold Lasswell :: is known for 'Who says what, in which channel, to whom, with what effect'", "Wilbur Schramm :: is known for the idea of a shared field of experience", "Claude Shannon :: is known for the mathematical model of communication"],
        "McLuhan argued that a medium shapes society through its form, whatever its content. He also popularised the phrase 'global village'.",
        basis="McLuhan, Understanding Media (1964)")
    k.h("In the two-step flow theory, media messages reach most people through:", "Opinion leaders", ["Government officials :: are not the link described by the theory", "Media owners :: control the medium but do not pass messages in person", "Advertising agencies :: prepare messages for the media"],
        "Lazarsfeld and Katz proposed that ideas flow from the media to opinion leaders, and from them to others. Personal influence is thus important in media effects.",
        basis="Lazarsfeld and Katz, two-step flow theory")
