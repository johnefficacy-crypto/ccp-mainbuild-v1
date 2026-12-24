/**
 * READ-1 — deterministic reading structure for question text, at display time.
 *
 * `structureQuestionText(text, { kind })` returns markdown for MarkdownSafe /
 * MathRenderer. It never changes a word, number or math segment: it only
 * collapses runs of spaces and inserts line breaks, list markers ("- ", "1. ")
 * and bold around a block label ("**Statements:**"). Stored text is never
 * touched; this runs on the string the page is about to render.
 *
 * It runs ONLY when the text has no "\n". Text with author line breaks (most
 * authored rows) is returned unchanged and renders as written.
 *
 * Math is tokenised out first (the `$…$` / `$$…$$` rules of mathSegments.js,
 * plus `\(…\)` and `\[…\]`), so nothing inside a math segment can ever be split.
 *
 * Rules, in order:
 *   1. Labelled blocks — break before Directions/Instructions lead-ins,
 *      Statements:, Conclusions:, Assumptions:, Arguments:, Courses of action:,
 *      Inferences:, Given:, Note:, Question:, and before the trailing question
 *      sentence ("Which of the following…", "Find…"). Labels render bold.
 *   2. Enumerators — I./II., (i)/(ii), (a)/(b), 1./2., A./B., P:/Q:/R:/S:
 *      become list items, only for two or more consecutive markers whose items
 *      each hold real words (so "A. K. Sharma", "2.5", "Rs. 40" never split).
 *   3. Condition sets (kind "conditions": puzzles, arrangements, scheduling,
 *      blood relations, directions, input-output) — one sentence per line after
 *      the lead-in sentence.
 *   4. Caselets (kind "caselet": DI caselets, long Quant word problems) —
 *      paragraphs of at most 3 sentences, question sentence on its own line.
 *   5. Passages (kind "passage": RC, cloze, précis) — no sentence splitting and
 *      no lists; only the lead-in and the question sentence get their own line.
 */
import { splitMath } from "./mathSegments";

export const KINDS = Object.freeze(["default", "conditions", "caselet", "passage"]);

// ── Math tokenising ────────────────────────────────────────────────────────
// Private-use code points (not the ones markdown.js uses) — never in real text.
const M_OPEN = "\uE010";
const M_CLOSE = "\uE011";
const M_RE = /\uE010(\d+)\uE011/g;
const TEX_PAREN = /\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]/g;

/**
 * Replace every math segment with an opaque placeholder. The round trip is
 * byte-exact: raw source is sliced from the input at each segment's offset
 * (splitMath trims display bodies, so they are never rebuilt from the value).
 */
function protectMathExact(text) {
  const store = [];
  const keep = (raw) => {
    store.push(raw);
    return `${M_OPEN}${store.length - 1}${M_CLOSE}`;
  };
  let cursor = 0;
  let out = "";
  for (const seg of splitMath(text)) {
    if (seg.type === "text") {
      out += seg.value.replace(TEX_PAREN, keep);
      cursor += seg.value.length;
      continue;
    }
    let end;
    if (seg.display) {
      const close = text.indexOf("$$", cursor + 2);
      end = close === -1 ? text.length : close + 2;
    } else {
      end = cursor + seg.value.length + 2;
    }
    out += keep(text.slice(cursor, end));
    cursor = end;
  }
  return { text: out, store };
}

function restoreMath(text, store) {
  return text.replace(M_RE, (_m, i) => store[Number(i)] ?? "");
}

// ── Sentence splitting ─────────────────────────────────────────────────────
const ABBREVIATIONS = new Set(
  [
    "rs", "re", "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "no", "nos", "vs", "viz", "etc",
    "approx", "fig", "figs", "q", "qs", "ltd", "co", "inc", "govt", "dept", "sh", "smt", "shri", "kum",
    "km", "kms", "cm", "mm", "kg", "gm", "hrs", "hr", "min", "mins", "sec", "secs", "sq", "ft", "yr", "yrs",
    "rd", "ave", "mt", "pvt", "corp", "est", "ca", "cf", "al", "ed", "eds", "vol", "pp", "art", "sec",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec", "ch", "ex",
  ],
);
// A title before an initial ("Mr. A. Sharma") keeps the initial attached.
const TITLES = new Set(["mr", "mrs", "ms", "dr", "prof", "shri", "smt", "sh", "kum", "sri", "st"]);

const CLOSERS = "\"'”’)]»";
const OPENERS = "\"'“‘([«";

function isUpper(ch) {
  return !!ch && ch !== ch.toLowerCase() && ch === ch.toUpperCase();
}

/** The word that ends at `i` (exclusive), without leading punctuation. */
function wordBefore(text, i) {
  let j = i;
  while (j > 0 && !/\s/.test(text[j - 1])) j -= 1;
  return text.slice(j, i).replace(/^[("'“‘[]+/, "");
}

function wordAfter(text, i) {
  let j = i;
  while (j < text.length && !/\s/.test(text[j])) j += 1;
  return text.slice(i, j);
}

const INITIAL = /^\p{Lu}\.$/u;

/** Quote spans [start, end) where no sentence may end; only when quotes balance. */
function quoteSpans(text) {
  const spans = [];
  const curly = [];
  for (let i = 0; i < text.length; i += 1) {
    if (text[i] === "“") curly.push(i);
    else if (text[i] === "”" && curly.length) spans.push([curly.pop(), i]);
  }
  const straight = [];
  for (let i = 0; i < text.length; i += 1) if (text[i] === '"') straight.push(i);
  if (straight.length % 2 === 0) {
    for (let k = 0; k < straight.length; k += 2) spans.push([straight[k], straight[k + 1]]);
  }
  return spans;
}

function insideQuote(spans, i) {
  return spans.some(([a, b]) => i > a && i < b);
}

/**
 * Split prose into sentences. Returns the sentences; joining them with a single
 * space reproduces the (space-collapsed) input. Handles abbreviations ("Rs.",
 * "i.e.", "etc.", "No."), decimals ("2.5"), initials ("A. K. Sharma"), currency
 * ("Rs. 2,500", "₹ 40") and quoted speech ("…," he said. / “Stop. Now.” Then…).
 */
export function splitSentences(input) {
  const text = String(input || "").replace(/\s+/g, " ").trim();
  if (!text) return [];
  const spans = quoteSpans(text);
  const out = [];
  let start = 0;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (ch !== "." && ch !== "?" && ch !== "!") continue;
    // Absorb a run of terminal punctuation and closing quotes/brackets.
    let end = i + 1;
    while (end < text.length && (".?!".includes(text[end]) || CLOSERS.includes(text[end]))) end += 1;
    if (text[end] !== " ") continue; // "2.5", "Q.21", "U.S.A" — never a boundary
    const next = text[end + 1];
    if (!next) continue;
    const startsSentence = isUpper(next) || OPENERS.includes(next) || next === M_OPEN || next === "₹"
      || ((ch === "?" || ch === "!") && /\d/.test(next));
    if (!startsSentence) continue;
    // Inside a balanced quotation: the quote ends the sentence, not this mark.
    // (Checked at the last absorbed character, so a closing quote ends it.)
    if (insideQuote(spans, end - 1)) continue;
    if (ch === ".") {
      const before = wordBefore(text, i + 1); // includes this "."
      const bare = before.slice(0, -1);
      const low = bare.toLowerCase();
      if (ABBREVIATIONS.has(low)) continue;
      if (/\./.test(bare)) continue; // "i.e.", "e.g.", "a.m.", "U.S."
      if (INITIAL.test(before)) {
        // An initial chain ("A. K. Sharma", "Mr. A. Sharma") never ends a sentence;
        // a lone capital ("…left of B. C sits…") does.
        const after = wordAfter(text, end + 1);
        const prev = wordBefore(text, i + 1 - before.length - 1);
        const prevBare = prev.replace(/\.$/, "").toLowerCase();
        if (INITIAL.test(after) || INITIAL.test(prev) || (prev.endsWith(".") && TITLES.has(prevBare))) continue;
      }
    }
    out.push(text.slice(start, end));
    start = end + 1;
  }
  if (start < text.length) out.push(text.slice(start));
  return out.map((s) => s.trim()).filter(Boolean);
}

// ── Rule 1: labels ─────────────────────────────────────────────────────────
// A block label: capitalised, ends in a colon (or dash for Statement-I style),
// and starts at the text start or after a space.
const LABEL_RE = new RegExp(
  "(^|\\s)(" +
    [
      "Statements?\\s*[-–]?\\s*(?:I{1,3}|IV|[1-4])?\\s*:",
      "Conclusions?\\s*:",
      "Assumptions?\\s*:",
      "Arguments?\\s*:",
      "Courses?\\s+of\\s+[Aa]ction\\s*:",
      "Inferences?\\s*:",
      "Given\\s*:",
      "Note\\s*:",
      "Question\\s*:",
      "Quantity\\s*(?:I{1,2}|[12])\\s*:",
      "Expression\\s*[12]\\s*:",
    ].join("|") +
    ")",
  "g",
);

// Directions / instructions lead-in at the very start:
//   "Directions (Q. 1–5): Study the following information … below."
//   "(Instructions for Q.11 to Q.14) Answer the questions based on …"
//   "Instructions for Q.21 to Q.25 - Read the following passage and …:"
const DIRECTIONS_HEAD = /^(\(?\s*(?:Directions?|Instructions?)\b[^:)]{0,60}?(?:\)\s*:?|:|\s[-–—]\s))\s*/i;
const DIRECTIONS_SENTENCE = /^(?:Read|Study|Answer|Consider|Go through|Refer|Based on|Each|In each|Below|The following|Following)\b/i;
const DIRECTIONS_MID = /\s((?:Read|Study|Go through) the (?:following|given|below) (?:passage|paragraph|text|extract)\b[^.?!:]{0,80}[.:])(?=\s)/;
const DIRECTIONS_LONE = /^(?:Read|Study) the (?:following|given|below)\b[^.?!:]*?(?:answer|questions?)[^.?!:]*?(?:[.:]|$)/i;

function splitDirections(text) {
  const head = text.match(DIRECTIONS_HEAD);
  if (head) {
    const rest = text.slice(head[0].length);
    const first = leadSentence(rest);
    if (first && DIRECTIONS_SENTENCE.test(first) && first.length < rest.length) {
      return { label: head[1].trim(), lead: first, rest: rest.slice(first.length).trim() };
    }
    return { label: head[1].trim(), lead: "", rest };
  }
  const lone = text.match(DIRECTIONS_LONE);
  if (lone && lone[0].length < text.length - 20) {
    return { label: "", lead: lone[0].trim(), rest: text.slice(lone[0].length).trim() };
  }
  return null;
}

/** The first sentence, or up to a colon that introduces the material. */
function leadSentence(text) {
  const colon = text.search(/:\s/);
  const first = splitSentences(text)[0] || "";
  if (colon !== -1 && colon + 1 < first.length) return text.slice(0, colon + 1);
  return first;
}

// ── Trailing question sentence ─────────────────────────────────────────────
// Openers that make a question on their own; any other sentence counts only
// when it ends in "?" ("When input prices fall…" is prose, "When did…?" is not).
const QUESTION_OPENER = /^(?:Which\b|What (?:is|are|was|were|will|would|should|can|could|must|does|do|did|percentage|fraction|part|number|ratio|value|time|distance)\b|Find\b|Choose\b|Select\b|Identify\b|Determine\b|Calculate\b|Compute\b|Evaluate\b|Pick out\b|Mark\b|Arrange\b|Rearrange\b|Fill in\b|How many\b|How much\b|How long\b|How far\b|In which\b|In what\b|According to the (?:passage|author|given|above)\b|As per the (?:passage|given|above)\b)/;
const INSTRUCTION_OPENER = /^(?:In the following|In each|In the question|The following|Below|Read the|Study the|Out of the|Of the|Select|Choose|Identify|Find out|Arrange|Rearrange|Pick|Mark|Fill|(?:Two|Three|Four|Five) of the following|Consider the (?:above|following|given))/;
// An instruction glued onto the previous clause without a full stop (OCR):
// "…caved in to pressure In the following question, …".
const GLUED_INSTRUCTION = /\s(?=(?:In the following (?:question|sentence|passage)|In each of the (?:following|given)|In the question below|Given below are|Below the sentence)\b)/;

function isQuestionSentence(s) {
  return /\?["'”’)]*$/.test(s) || QUESTION_OPENER.test(s);
}

/**
 * Split prose into [body, question]: the trailing run of question sentences.
 * `strict` (passages) only looks at the final sentence.
 */
function splitTrailingQuestion(text, { strict = false } = {}) {
  const sentences = splitSentences(text);
  const n = sentences.length;
  if (n < 2) return { body: text, question: "" };
  // A bracketed note after the question ("(Enter the amount in rupees.)") rides with it.
  let j = n;
  while (j > 1 && /^\(/.test(sentences[j - 1])) j -= 1;
  const notes = j;
  if (strict) {
    if (isQuestionSentence(sentences[j - 1])) j -= 1;
  } else {
    while (j > 1 && (isQuestionSentence(sentences[j - 1]) || (j < notes && INSTRUCTION_OPENER.test(sentences[j - 1])))) j -= 1;
  }
  if (j === notes || j === 0) return { body: text, question: "" };
  return { body: sentences.slice(0, j).join(" "), question: sentences.slice(j).join(" ") };
}

// ── Rule 2: enumerators ────────────────────────────────────────────────────
const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"];
const ROMAN_LOW = ROMAN.map((r) => r.toLowerCase());
const ALPHA = "abcdefgh".split("");
const ALPHA_UP = "ABCDEFGH".split("");
const PJ = ["P", "Q", "R", "S", "T", "U"];
const NUM = ["1", "2", "3", "4", "5", "6", "7", "8"];

// Each family: values in order, the marker regex (value captured), and whether
// a later marker may follow a plain word (unambiguous shapes only).
// `paren`: a bracketed or colon shape ("(i)", "I)", "P:") that prose rarely
// produces, so a marker may follow a plain word when its item starts with a
// capital. Dot shapes ("1.", "A.") need a sentence boundary unless a run of
// three or more makes the list unambiguous.
const FAMILIES = [
  { name: "roman", values: ROMAN, re: /(?:^|(?<=\s))(I{1,3}|IV|VI{0,3})\.(?=\s)/g, paren: false },
  { name: "roman-close", values: ROMAN, re: /(?:^|(?<=\s))(I{1,3}|IV|VI{0,3})\)(?=\s)/g, paren: true },
  { name: "roman-paren-up", values: ROMAN, re: /(?:^|(?<=\s))\((I{1,3}|IV|VI{0,3})\)(?=\s)/g, paren: true },
  { name: "roman-paren", values: ROMAN_LOW, re: /(?:^|(?<=\s))\((i{1,3}|iv|vi{0,3})\)(?=\s)/g, paren: true },
  { name: "alpha-paren", values: ALPHA, re: /(?:^|(?<=\s))\(([a-h])\)(?=\s)/g, paren: true },
  { name: "alpha-up-paren", values: ALPHA_UP, re: /(?:^|(?<=\s))\(([A-H])\)(?=\s)/g, paren: true },
  { name: "numeric-paren", values: NUM, re: /(?:^|(?<=\s))\(([1-8])\)(?=\s)/g, paren: true },
  { name: "numeric-close", values: NUM, re: /(?:^|(?<=\s))([1-8])\)(?=\s)/g, paren: true },
  { name: "numeric", values: NUM, re: /(?:^|(?<=\s))([1-8])\.(?=\s)/g, paren: false },
  { name: "alpha-up-close", values: ALPHA_UP, re: /(?:^|(?<=\s))([A-H])\)(?=\s)/g, paren: true },
  { name: "alpha-up", values: ALPHA_UP, re: /(?:^|(?<=\s))([A-H])\.(?=\s)/g, paren: false },
  { name: "parajumble", values: PJ, re: /(?:^|(?<=\s))([P-U])\s?:(?=\s)/g, paren: true },
];

/** True when the marker at `pos` starts at a boundary: text start or after .:?!;) */
function atBoundary(text, pos) {
  const before = text.slice(0, pos).trimEnd();
  if (!before) return true;
  if (M_RE.test(before.slice(-8))) {
    M_RE.lastIndex = 0;
    return false;
  }
  M_RE.lastIndex = 0;
  const last = before[before.length - 1];
  if (!".:?!;)\"'”’".includes(last)) return false;
  // "Rs. 2." / "No. 3." / "Mr. A." are not boundaries.
  if (last === ".") {
    const w = wordBefore(before, before.length).slice(0, -1).toLowerCase();
    if (ABBREVIATIONS.has(w) || TITLES.has(w)) return false;
  }
  return true;
}

function wordCount(s) {
  return (s.match(/[\p{L}\p{N}\uE010]+/gu) || []).length;
}

/**
 * Find the best enumerator run in `text`: two or more consecutive markers of
 * one family, each item holding at least two words. Returns
 * { lead, items: [{ marker, body }], tail } or null.
 */
export function findEnumeration(text) {
  let best = null;
  for (const fam of FAMILIES) {
    const hits = [];
    fam.re.lastIndex = 0;
    let m;
    while ((m = fam.re.exec(text))) hits.push({ value: m[1], index: m.index, marker: m[0] });
    if (hits.length < 2) continue;
    for (const hit of hits) {
      hit.anchored = atBoundary(text, hit.index);
      // Parajumble parts ("P: the old man Q: walked …") are lower-case fragments.
      hit.capital = fam.name === "parajumble" || /^[\p{Lu}\p{N}"'“‘(\uE010]/u.test(text.slice(hit.index + hit.marker.length).trimStart());
    }
    // Try each occurrence of the family's first value as the run start.
    for (let h = 0; h < hits.length; h += 1) {
      if (hits[h].value !== fam.values[0]) continue;
      const collect = (loose) => {
        const r = [hits[h]];
        let want = 1;
        for (let k = h + 1; k < hits.length && want < fam.values.length; k += 1) {
          if (hits[k].value !== fam.values[want]) continue;
          if (!hits[k].anchored && !(loose && hits[k].capital)) continue;
          r.push(hits[k]);
          want += 1;
        }
        return r;
      };
      let run = collect(fam.paren);
      if (!fam.paren && run.length < 3) {
        const loose = collect(true);
        if (loose.length >= 3) run = loose;
      }
      if (run.length < 2) continue;
      // The first marker needs a boundary too, unless it is a bracketed shape
      // opening a run of three or more capitalised items ("Taken aback I) She…").
      if (!hits[h].anchored && !(fam.paren && hits[h].capital && run.length >= 3)) continue;
      const items = run.map((hit, idx) => {
        const bodyStart = hit.index + hit.marker.length;
        const bodyEnd = idx + 1 < run.length ? run[idx + 1].index : text.length;
        return { marker: hit.marker.trim(), body: text.slice(bodyStart, bodyEnd).trim() };
      });
      // Every item but the last must hold real words; the last is checked
      // after its trailing question/instruction is detached.
      if (items.slice(0, -1).some((it) => wordCount(it.body) < 2)) continue;
      const lead = text.slice(0, run[0].index).trim();
      const last = items[items.length - 1];
      const { keep, tail } = detachTail(last.body);
      if (wordCount(keep) < 1) continue;
      last.body = keep;
      const cand = { lead, items, tail, start: run[0].index, family: fam.name };
      if (!best || cand.items.length > best.items.length || (cand.items.length === best.items.length && cand.start < best.start)) {
        best = cand;
      }
      break;
    }
  }
  if (!best) return null;
  return { lead: best.lead, items: best.items, tail: best.tail, family: best.family };
}

/** The last list item often runs into the question/instructions: split them off. */
function detachTail(body) {
  const glued = body.search(GLUED_INSTRUCTION);
  if (glued > 0) return { keep: body.slice(0, glued).trim(), tail: body.slice(glued).trim() };
  const sentences = splitSentences(body);
  for (let k = 1; k < sentences.length; k += 1) {
    if (isQuestionSentence(sentences[k]) || INSTRUCTION_OPENER.test(sentences[k])) {
      return { keep: sentences.slice(0, k).join(" "), tail: sentences.slice(k).join(" ") };
    }
  }
  return { keep: body, tail: "" };
}

// ── Markdown assembly ──────────────────────────────────────────────────────
/** Escape what markdown would read as block syntax at a line start. */
function escapeLineStart(s) {
  return s
    .replace(/^(\d+)([.)])(?=\s|$)/, "$1\\$2")
    .replace(/^([-+*])(?=\s)/, "\\$1")
    .replace(/^(#+)/, "\\$1")
    .replace(/^>/, "\\>")
    .replace(/^(={3,}|-{3,})$/, "\\$1");
}

function boldLabel(label) {
  return `**${label}**`;
}

/**
 * Blocks → markdown. Block shapes:
 *   { type: "p", text }                       paragraph
 *   { type: "label", label, text }            **Label:** text
 *   { type: "ol", items: [text] }             enumerated, original markers kept as text
 *   { type: "ul", items: [text] }             one condition per line
 */
function toMarkdown(blocks) {
  return blocks
    .filter((b) => (b.items ? b.items.length : (b.text || b.label)))
    .map((b) => {
      if (b.type === "label") return [boldLabel(b.label), b.text ? escapeInline(b.text) : ""].filter(Boolean).join(" ");
      if (b.type === "ol") return b.items.map((t, i) => `${i + 1}. ${escapeLineStart(t)}`).join("\n");
      if (b.type === "ul") return b.items.map((t) => `- ${escapeLineStart(t)}`).join("\n");
      return escapeLineStart(b.text);
    })
    .join("\n\n");
}

function escapeInline(s) {
  // Text after a bold label is not at a line start; only guard a leading "1." that
  // would otherwise sit right after "** " — markdown does not treat that as a list.
  return s;
}

// ── Structuring ────────────────────────────────────────────────────────────
function splitLabels(text) {
  // → [{ label, text }]; the first entry may have an empty label (lead prose).
  const parts = [];
  let last = 0;
  let lastLabel = "";
  LABEL_RE.lastIndex = 0;
  let m;
  while ((m = LABEL_RE.exec(text))) {
    const at = m.index + m[1].length;
    parts.push({ label: lastLabel, text: text.slice(last, at).trim() });
    lastLabel = m[2].trim();
    last = at + m[2].length;
  }
  parts.push({ label: lastLabel, text: text.slice(last).trim() });
  return parts.filter((p) => p.label || p.text);
}

function proseBlocks(text, kind, { leadIn }) {
  if (!text) return [];
  if (kind === "conditions") {
    const s = splitSentences(text);
    if (s.length >= 3) {
      const lead = leadIn ? s.slice(0, 1) : [];
      const conds = leadIn ? s.slice(1) : s;
      return [...(lead.length ? [{ type: "p", text: lead.join(" ") }] : []), { type: "ul", items: conds }];
    }
  }
  if (kind === "caselet") {
    const s = splitSentences(text);
    if (s.length > 3) {
      const out = [];
      for (let i = 0; i < s.length; i += 3) out.push({ type: "p", text: s.slice(i, i + 3).join(" ") });
      return out;
    }
  }
  return [{ type: "p", text }];
}

/** Blocks for one labelled segment: lead prose, an enumeration, then any tail. */
function segmentBlocks(seg, kind, opts) {
  const blocks = [];
  const enumeration = kind === "passage" ? null : findEnumeration(seg.text);
  if (seg.label) {
    const lead = enumeration ? enumeration.lead : seg.text;
    blocks.push({ type: "label", label: seg.label, text: enumeration ? lead : (kind === "conditions" || kind === "caselet" ? "" : lead) });
    if (!enumeration && (kind === "conditions" || kind === "caselet")) blocks.push(...proseBlocks(lead, kind, opts));
  } else if (enumeration) {
    blocks.push(...proseBlocks(enumeration.lead, kind, opts));
  } else {
    blocks.push(...proseBlocks(seg.text, kind, opts));
  }
  if (enumeration) {
    blocks.push({ type: "ol", items: enumeration.items.map((it) => `${it.marker} ${it.body}`) });
    if (enumeration.tail) blocks.push({ type: "p", text: enumeration.tail });
  }
  return blocks;
}

/** Pull the trailing question out of the last prose-bearing block. */
function isolateQuestion(blocks, kind) {
  for (let i = blocks.length - 1; i >= 0; i -= 1) {
    const b = blocks[i];
    if (b.type === "p" || (b.type === "label" && b.text)) {
      const { body, question } = splitTrailingQuestion(b.text, { strict: kind === "passage" });
      if (!question) return blocks;
      const out = blocks.slice(0, i);
      if (body) out.push({ ...b, text: body });
      else if (b.type === "label") out.push({ ...b, text: "" });
      out.push({ type: "p", text: question }, ...blocks.slice(i + 1));
      return out;
    }
    if (b.type === "ul") {
      const lastItem = b.items[b.items.length - 1];
      const { body, question } = splitTrailingQuestion(lastItem);
      const items = [...b.items];
      let q = question;
      if (!q && b.items.length > 1 && isQuestionSentence(lastItem)) {
        items.pop();
        q = lastItem;
      } else if (q) {
        items[items.length - 1] = body;
      }
      if (!q) return blocks;
      return [...blocks.slice(0, i), { ...b, items }, { type: "p", text: q }, ...blocks.slice(i + 1)];
    }
    return blocks;
  }
  return blocks;
}

function structureBlocks(text, kind) {
  const blocks = [];
  let rest = text;
  const dir = splitDirections(rest);
  if (dir) {
    if (dir.label) blocks.push({ type: "label", label: dir.label, text: dir.lead });
    else blocks.push({ type: "p", text: dir.lead });
    rest = dir.rest;
  }
  if (kind === "passage") {
    // A question (and its statements) printed BEFORE the passage's own lead-in:
    // "Identify the CORRECT statement. (I) … (II) … Read the following passage
    // and answer the given questions. Dr. Choudhry, …" — the lead-in gets its own
    // line, the material before it is structured as an ordinary question.
    const mid = rest.match(DIRECTIONS_MID);
    if (mid && mid.index > 0) {
      const before = rest.slice(0, mid.index).trim();
      const lead = mid[1].trim();
      const passage = rest.slice(mid.index + mid[0].length).trim();
      const head = splitLabels(before).flatMap((seg) => segmentBlocks(seg, "default", { leadIn: false }));
      blocks.push(...head, { type: "p", text: lead });
      if (passage) blocks.push({ type: "p", text: passage });
      return blocks;
    }
    if (rest) blocks.push({ type: "p", text: rest });
    return isolateQuestion(blocks, kind);
  }
  // Conditions: the trailing question comes off first so it is never a condition.
  let question = "";
  if (kind === "conditions" || kind === "caselet") {
    const segs = splitLabels(rest);
    if (segs.length === 1 && !segs[0].label) {
      const split = splitTrailingQuestion(rest);
      rest = split.body;
      question = split.question;
    }
  }
  const segs = splitLabels(rest);
  segs.forEach((seg, idx) => {
    blocks.push(...segmentBlocks(seg, kind, { leadIn: idx === 0 && !dir?.lead && !dir?.label ? true : idx === 0 }));
  });
  if (question) return [...blocks, { type: "p", text: question }];
  return isolateQuestion(blocks, kind);
}

// ── Public API ─────────────────────────────────────────────────────────────
const CACHE_MAX = 600;
const SHORT_STEM = 160;
const cache = new Map();

/**
 * Structure question text for reading. Returns `{ markdown, structured }`;
 * `structured` is true when anything beyond space-collapsing was inserted.
 */
export function structureQuestion(text, { kind = "default" } = {}) {
  const src = typeof text === "string" ? text : "";
  const k = KINDS.includes(kind) ? kind : "default";
  const key = `${k}\u0000${src}`;
  const hit = cache.get(key);
  if (hit) return hit;
  const result = compute(src, k);
  if (cache.size >= CACHE_MAX) cache.delete(cache.keys().next().value);
  cache.set(key, result);
  return result;
}

export function structureQuestionText(text, opts) {
  return structureQuestion(text, opts).markdown;
}

function compute(src, kind) {
  if (!src || src.includes("\n")) return { markdown: src, structured: false };
  const collapsed = src.replace(/[ \t\u00a0]{2,}/g, " ").trim();
  if (collapsed.length < 80) return { markdown: collapsed, structured: false };
  const { text, store } = protectMathExact(collapsed);
  const blocks = structureBlocks(text, kind);
  // A short stem whose only change would be the question on its own line reads
  // fine as one paragraph.
  const onlyQuestionSplit = blocks.length === 2 && blocks.every((b) => b.type === "p");
  if (onlyQuestionSplit && collapsed.length < SHORT_STEM) return { markdown: collapsed, structured: false };
  const structured = blocks.length > 1 || blocks.some((b) => b.type !== "p");
  const markdown = structured ? restoreMath(toMarkdown(blocks), store) : collapsed;
  return { markdown, structured };
}

// ── Kind inference ─────────────────────────────────────────────────────────
const TOPIC_PASSAGE = /comprehension|passage|cloze|pr[ée\u00c3\u00e9]?.?cis|reading|explicit detail|inference and implied|main idea|central theme|author tone|argument evaluation|vocabulary in context|title of the passage/i;
const TOPIC_CONDITIONS = /puzzle|(?<!re)arrangement|seating|linear row|circular|scheduling|blood relation|family tree|direction|input.?output|floor|\bbox|ranking|comparison and ordering|machine input/i;
const TOPIC_CASELET = /caselet|data interpretation|\bdi\b|word problem/i;

const TEXT_PASSAGE = /\bread the (?:following|given|below) (?:passage|paragraph|text|extract)|\bpassage (?:given )?below\b|\bcomprehension\b/i;
// Condition-set cues; two distinct hits are needed so one stray word
// ("lecture", "floor") never turns prose into a list.
const CONDITION_CUES = [
  /\b(?:sitting|seated|sits)\b/i,
  /\bfacing (?:north|south|east|west|the cent|towards|away|outside|inside)/i,
  /\b(?:circular|rectangular|square|linear) (?:table|row)\b|\bin a (?:row|line)\b/i,
  /\bfloors?\b|\bstorey\b/i,
  /\blives? on\b/i,
  /\bboxes\b|\bplaced one above\b|\bstack\b/i,
  /\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b|\bdays of (?:a|the) week\b|\bmonths of\b/i,
  /\bschedul/i,
  /\bblood relation|\bfamily of\b|\bgenerations?\b|\bmarried to\b/i,
  /\binput line\b|\brearranges? them\b|\bstep [IV1-9]+\b/i,
  /\bnot necessarily in the same order\b/i,
  /\b(?:north|south|east|west)(?:-?(?:east|west))? of\b/i,
];
const TABLE_RUN = /(?:[\d][\d,.]*\s*(?:[,/|]\s*|\s+-\s+)){5,}[\d]/;

/** A DI table that arrived flattened to one line ("2020 - 17,500, 14,180, …"). */
export function looksLikeFlattenedTable(text) {
  const t = String(text || "");
  if (t.includes("\n")) return false;
  return TABLE_RUN.test(t) || /\[TABLE\]|(?:\|[^|]*){4,};;/.test(t);
}

const TEXT_CASELET = /\bcaselet\b|\bstudy the following information carefully\b|\bfollowing (?:data|information) (?:carefully|shows)\b/i;

/**
 * Deterministic kind for a question. `topic` (a topic or microtopic name) and
 * `subject` come from the row when the surface has them; otherwise the text's
 * own cues decide. `stimulusType` marks a question whose passage lives in a
 * separate stimulus (the stem is then just the question).
 */
export function inferQuestionKind({ text = "", topic = "", subject = "" } = {}) {
  const t = String(topic || "");
  const subj = String(subject || "").toLowerCase();
  const body = String(text || "");
  const sentences = body && !body.includes("\n") ? splitSentences(body).length : 0;
  // A flattened DI table is left as it arrived (out of scope to rebuild).
  if (looksLikeFlattenedTable(body)) return "default";
  if (t) {
    if (TOPIC_PASSAGE.test(t)) return "passage";
    // "Races and circular tracks" is Quant, not a seating puzzle.
    if (TOPIC_CONDITIONS.test(t) && !/quant|math|arith|aptitude|english|verbal/.test(subj)) return "conditions";
    if (TOPIC_CASELET.test(t)) return "caselet";
  }
  if (TEXT_PASSAGE.test(body) && body.length > 600) return "passage";
  // Text cues decide a condition set only when the row's topic is unknown.
  if (!t && !/quant|math|arith|english|verbal/.test(subj)) {
    const hits = CONDITION_CUES.filter((re) => re.test(body)).length;
    if (hits >= 2 && sentences >= 4) return "conditions";
  }
  if (TEXT_CASELET.test(body) && sentences >= 4) return "caselet";
  if (/quant|math|arith|aptitude/.test(subj) && sentences > 3) return "caselet";
  if (body.length > 1500 && sentences > 8) return "passage";
  return "default";
}

// Exposed for the word-preservation tests.
export const __test__ = { protectMathExact, restoreMath, splitTrailingQuestion, splitDirections, toMarkdown };
