/**
 * READ-1 — structureQuestionText: rules, splitter edge cases, math safety and
 * word preservation over the whole live fixture.
 */
import fs from "fs";
import path from "path";
import {
  findEnumeration,
  inferQuestionKind,
  looksLikeFlattenedTable,
  splitSentences,
  structureQuestion,
  structureQuestionText,
} from "../structureQuestionText";
import { renderMarkdown } from "../markdown";

// The fixture was written by PowerShell with a UTF-8 BOM; strip it on load.
const FIXTURE = JSON.parse(
  fs.readFileSync(path.join(__dirname, "../__fixtures__/read1_live_samples.json"), "utf8").replace(/^\uFEFF/, "")
);

const kindOf = (r) => inferQuestionKind({ text: r.question_text, topic: r.topic, subject: r.subject });

// Words as the reader sees them: rendered through the real markdown pipeline,
// tags dropped, all whitespace removed.
function renderedText(md) {
  const div = document.createElement("div");
  div.innerHTML = renderMarkdown(md).html;
  return (div.textContent || "").replace(/\s+/g, "");
}

// Words of the markdown source with only what the structurer may add removed:
// whitespace, list markers, bold, and line-start escapes.
function sourceWords(md) {
  return md
    .replace(/^(\d+\. |- )/gm, "")
    .replace(/\*\*/g, "")
    .replace(/\\([.)#>+\-*=])/g, "$1")
    .replace(/\s+/g, "");
}

describe("splitSentences", () => {
  test.each([
    ["decimals", "The price rose 2.5 times in a year. It then fell to 1.75 times.", 2],
    ["initials", "A. K. Sharma wrote the report. It was praised.", 2],
    ["title + initial", "Mr. R. Gupta is the manager. He joined in 2019.", 2],
    ["Rs. abbreviation", "He paid Rs. 2,500 for the bag. It was costly.", 2],
    ["rupee sign starts a sentence", "The bag was sold at a loss. ₹ 300 was lost on it.", 2],
    ["i.e. and e.g.", "Pick a prime, i.e. a number with two factors. Some, e.g. 2, are even.", 2],
    ["etc.", "Buy pens, pencils, erasers etc. The shop is near.", 1],
    ["No.", "Read clause No. 5 carefully. It is binding.", 2],
    ["quoted speech", 'He said, "Wait here. I will return." Then he left.', 2],
    ["curly quoted speech", "She asked, “Is it late? Should we go?” Nobody replied.", 2],
    ["question then lower-case attribution", '"Where are you going?" asked Ravi. He waited.', 2],
    ["lone capital ends a puzzle sentence", "D sits to the left of B. C sits at an end.", 2],
  ])("%s", (_name, text, n) => {
    const out = splitSentences(text);
    expect(out).toHaveLength(n);
    expect(out.join(" ")).toBe(text);
  });
});

describe("rule 1 — labelled blocks", () => {
  test("Statements / Conclusions become bold labels with real lists, then the question", () => {
    const md = structureQuestionText(
      "Statements: I. All cats are dogs. II. Some dogs are pets. Conclusions: I. Some cats are pets. II. All pets are cats. Which of the following conclusions follow?"
    );
    expect(md).toContain("**Statements:**");
    expect(md).toContain("**Conclusions:**");
    expect(md).toMatch(/\n\nWhich of the following conclusions follow\?$/);
    const html = renderMarkdown(md).html;
    expect(html.match(/<ol/g)).toHaveLength(2);
    expect(html).toContain("<strong>Statements:</strong>");
  });

  test("Directions lead-in is labelled and the material starts on a new block", () => {
    const md = structureQuestionText(
      "Directions (Q. 1–5): Study the following information carefully and answer the questions given below. Seven boxes are kept one above another. Box P is at the top. Which box is at the bottom?"
    );
    expect(md.startsWith("**Directions (Q. 1–5):** Study the following information carefully and answer the questions given below.\n\n")).toBe(true);
    expect(md).toMatch(/\n\nWhich box is at the bottom\?$/);
  });

  test.each([
    ["Assumptions:"], ["Arguments:"], ["Courses of action:"], ["Inferences:"], ["Given:"], ["Note:"],
  ])("%s is a label", (label) => {
    const md = structureQuestionText(
      `A city plans to ban plastic bags from next month to reduce waste. ${label} I. People will carry cloth bags. II. Shops will lose customers. Which of these is implicit?`
    );
    expect(md).toContain(`**${label}**`);
  });

  test("a colon-less 'statement' in prose is not a label", () => {
    const md = structureQuestionText(
      "Decide which statement is true for the given conclusion and choose the correct answer from the four options that are listed below for you."
    );
    expect(md).not.toContain("**");
  });
});

describe("rule 2 — enumerators", () => {
  test.each([
    ["roman", "Consider the following facts about the plan carefully. I. It saves water daily. II. It costs very little money. Which are true?"],
    ["(i)", "Consider the following facts about the plan carefully: (i) It saves water daily. (ii) It costs very little money. Which are true?"],
    ["(a)", "Consider the following facts about the plan carefully: (a) It saves water daily. (b) It costs very little money. Which are true?"],
    ["1.", "Consider the following facts about the plan carefully. 1. It saves water daily. 2. It costs very little money. Which are true?"],
    ["A.", "Consider the following facts about the plan carefully. A. It saves water daily. B. It costs very little money. Which are true?"],
    ["P:", "Rearrange the parts to form a meaningful sentence: P: the old man Q: walked slowly R: to the market S: every morning. Choose the order."],
  ])("%s markers become list items", (_name, text) => {
    const html = renderMarkdown(structureQuestionText(text)).html;
    expect((html.match(/<li>/g) || []).length).toBeGreaterThanOrEqual(2);
  });

  test("a single marker is not a list", () => {
    expect(findEnumeration("Consider statement I. It is the only one given here for you to read.")).toBeNull();
  });

  test.each([
    ["decimal", "The ratio moved from 1. 2.5 to 3.5 over the period while costs stayed flat throughout the year."],
    ["initials", "The essay by A. B. Vajpayee and the speech by A. K. Sharma were both read aloud at the event."],
    ["Rs.", "He paid Rs. 1. 5 lakh to the builder and Rs. 2. 5 lakh later as the second instalment."],
  ])("no false split: %s", (_name, text) => {
    expect(findEnumeration(text)).toBeNull();
  });

  test("the last item's trailing instruction is split off, not left in the item", () => {
    const md = structureQuestionText(
      "A. The museum's archives was opened last month. B. After the storm, residents began to rebuild. C. The book comprise essays on migration. In the following question, four sentences are given. Identify the INCORRECT sentence."
    );
    expect(md).toMatch(/3\. C\. The book comprise essays on migration\.\n\nIn the following question/);
  });
});

describe("rule 3 — condition sets", () => {
  test("puzzle conditions go one per line after the lead-in, question last", () => {
    const text =
      "Seven persons A, B, C, D, E, F and G are sitting in a row facing north. D sits third from the left end. B sits to the immediate right of D. Only two persons sit between B and F. G sits at an extreme end. Who sits at the right end?";
    const md = structureQuestionText(text, { kind: "conditions" });
    expect(md).toBe(
      "Seven persons A, B, C, D, E, F and G are sitting in a row facing north.\n\n" +
        "- D sits third from the left end.\n- B sits to the immediate right of D.\n- Only two persons sit between B and F.\n- G sits at an extreme end.\n\n" +
        "Who sits at the right end?"
    );
  });
});

describe("rule 4 — caselets", () => {
  test("paragraphs of at most three sentences, question on its own line", () => {
    const text =
      "A shop sold 120 pens in May. It sold 20% more in June. In July it sold 30 fewer than June. In August sales doubled from July. September matched August. What was the total sale?";
    const md = structureQuestionText(text, { kind: "caselet" });
    const paras = md.split("\n\n");
    expect(paras[paras.length - 1]).toBe("What was the total sale?");
    paras.slice(0, -1).forEach((p) => expect(splitSentences(p).length).toBeLessThanOrEqual(3));
  });
});

describe("rule 5 — passages", () => {
  test("no sentence splitting; only spaces collapse and the question gets its own line", () => {
    const text =
      "The river  rose for three days.   Farmers moved their cattle to higher ground. The village council met twice and opened the school as a shelter for families. Which of the following is true according to the passage?";
    const md = structureQuestionText(text, { kind: "passage" });
    expect(md).toBe(
      "The river rose for three days. Farmers moved their cattle to higher ground. The village council met twice and opened the school as a shelter for families.\n\nWhich of the following is true according to the passage?"
    );
  });

  test("passages never become lists", () => {
    const md = structureQuestionText(
      "The report lists two causes. I. Heavy rain fell for a week. II. The drains were blocked by waste. Officials blamed both and promised repairs before the next monsoon arrived.",
      { kind: "passage" }
    );
    expect(md).not.toMatch(/^\d+\. /m);
  });
});

describe("guards", () => {
  test("text with author line breaks is returned unchanged", () => {
    const text = "Statements: I. All cats are dogs.\nII. Some dogs are pets.\nWhich follows?";
    expect(structureQuestionText(text)).toBe(text);
    expect(structureQuestion(text).structured).toBe(false);
  });

  test("math is never split: $…$, $$…$$, \\(…\\) and \\[…\\]", () => {
    const text =
      "Consider the following carefully. I. The value of $x. Y$ is fixed. II. The value \\(a. B\\) is known. III. And $$p. Q$$ holds too. Find \\[m. N\\] now?";
    const md = structureQuestionText(text);
    ["$x. Y$", "\\(a. B\\)", "$$p. Q$$", "\\[m. N\\]"].forEach((m) => expect(md).toContain(m));
    expect(sourceWords(md)).toBe(sourceWords(text));
  });

  test("results are memoised per question", () => {
    const text = "Statements: I. All cats are dogs. II. Some dogs are pets. Which of the following conclusions follow?";
    expect(structureQuestion(text)).toBe(structureQuestion(text));
  });

  test("a flattened DI table is detected and left alone", () => {
    const t =
      "The table shows sales. Year - Farm L, M, N, O, P: 2020 - 17,500, 14,180, 16,300, 17,405, 15,805. 2021 - 11,200, 13,900, 14,600, 15,304, 16,207. What is the ratio?";
    expect(looksLikeFlattenedTable(t)).toBe(true);
    expect(inferQuestionKind({ text: t, topic: "Tabular data interpretation" })).toBe("default");
  });
});

describe("word preservation across the whole live fixture", () => {
  test("the fixture has 120 rows across the three subjects", () => {
    expect(FIXTURE).toHaveLength(120);
    expect(new Set(FIXTURE.map((r) => r.subject)).size).toBe(3);
  });

  test.each(FIXTURE.map((r) => [r.id, r]))("%s keeps every word", (_id, row) => {
    const { markdown } = structureQuestion(row.question_text, { kind: kindOf(row) });
    expect(sourceWords(markdown)).toBe(sourceWords(row.question_text));
    expect(renderedText(markdown)).toBe(renderedText(row.question_text));
  });

  test("stimulus text keeps every word too", () => {
    FIXTURE.flatMap((r) => r.stimuli || []).forEach((s) => {
      const kind = s.stimulus_type === "caselet" ? "caselet" : s.stimulus_type === "passage" ? "passage" : null;
      if (!kind) return;
      const { markdown } = structureQuestion(s.content_text, { kind });
      expect(renderedText(markdown)).toBe(renderedText(s.content_text));
    });
  });
});

describe("word preservation across 200 authored QRE rows", () => {
  // The same deterministic sample the P2 report uses: every QRE batch of the
  // three subjects, sorted by id, 200 rows evenly spaced.
  const OUT = path.join(__dirname, "../../../../../../../../../../workbench/corpus/qre/out");
  const SUBJECTS = new Set(["general-intelligence-reasoning", "quantitative-aptitude", "english-language"]);
  const rows = [];
  if (fs.existsSync(OUT)) {
    for (const f of fs.readdirSync(OUT).filter((n) => /^QRE-.*\.json$/.test(n)).sort()) {
      const d = JSON.parse(fs.readFileSync(path.join(OUT, f), "utf8").replace(/^\uFEFF/, ""));
      if (!SUBJECTS.has(d.subject)) continue;
      for (const q of d.questions) rows.push({ id: q.id, subject: d.subject, topic: q.microtopic_name || "", question_text: q.stem });
    }
  }
  rows.sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  const step = rows.length / 200;
  const sample = rows.length ? Array.from({ length: 200 }, (_, i) => rows[Math.floor(i * step)]) : [];

  test("the authored sample is present", () => {
    expect(sample).toHaveLength(200);
  });

  test("every authored row keeps every word", () => {
    const bad = sample.filter((r) => {
      const { markdown } = structureQuestion(r.question_text, { kind: kindOf(r) });
      return sourceWords(markdown) !== sourceWords(r.question_text) || renderedText(markdown) !== renderedText(r.question_text);
    });
    expect(bad.map((r) => r.id)).toEqual([]);
  });
});
