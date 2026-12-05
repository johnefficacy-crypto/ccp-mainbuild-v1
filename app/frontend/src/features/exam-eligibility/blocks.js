/**
 * ELIG-UI-3: the eligibility page as one compact table per question.
 *
 * Pure helpers that lay verified rules out as rows. Display only:
 *  - rows come from the rules payload; rules of the same type whose values are
 *    equal collapse into one row that lists their categories (D-B);
 *  - "· you" marks the row holding a rule the requirements endpoint says it
 *    applied to this aspirant (its source.rule_id) — nothing is judged here (D-C);
 *  - each block gets one source line built from its rules' clauses and pages (D-D).
 */
import { RULE_TITLE, ruleSummary } from "./ruleText";
import { notificationHref } from "./requirementsText";

const CATEGORY_ORDER = ["general", "ews", "obc", "sc", "st"];
const CATEGORY_LABEL = { general: "General", ews: "EWS", obc: "OBC", sc: "SC", st: "ST" };
const KIND_ORDER = ["all", "category", "pwbd", "ex_serviceman", "other"];

export const VALUE_HEADING = {
  attempts_max: "Attempts",
  age_relaxation: "Extra years",
  min_percentage: "Minimum marks",
};

const years = (n) => `${n} year${Number(n) === 1 ? "" : "s"}`;

/** Who a rule is for: {kind, cats, label}. */
export function ruleWho(rule) {
  const v = rule.value_json || {};
  const scope = rule.scope || null;
  const cat = v.category || (CATEGORY_LABEL[scope] ? scope : null);
  if (rule.rule_type === "age_relaxation") {
    if (v.kind === "category") return { kind: "category", cats: cat ? [cat] : [], label: null };
    if (v.kind === "pwbd" || v.kind === "pwd" || scope === "pwd") return { kind: "pwbd", cats: cat ? [cat] : [], label: null };
    if (v.kind === "ex_serviceman") return { kind: "ex_serviceman", cats: cat ? [cat] : [], label: null };
    return { kind: "other", cats: [], label: v.label || (v.kind ? String(v.kind).replace(/_/g, " ") : "Others") };
  }
  if (scope === "pwd" || scope === "pwbd") return { kind: "pwbd", cats: [], label: null };
  if (cat) return { kind: "category", cats: [cat], label: null };
  return { kind: "all", cats: [], label: null };
}

function catList(cats) {
  return [...cats].sort((a, b) => CATEGORY_ORDER.indexOf(a) - CATEGORY_ORDER.indexOf(b)).map((c) => CATEGORY_LABEL[c] || c).join(", ");
}

/** "SC, ST", "PwBD (General, EWS)", "Ex-servicemen", "Everyone". */
export function whoLabel(kind, cats, label) {
  if (kind === "category") return catList(cats);
  if (kind === "pwbd") return cats.length ? `PwBD (${catList(cats)})` : "PwBD";
  if (kind === "ex_serviceman") return cats.length ? `Ex-servicemen (${catList(cats)})` : "Ex-servicemen";
  if (kind === "other") return label || "Others";
  return "Everyone";
}

/** The value a row shows, and a number to order rows by. */
export function ruleValue(rule) {
  const v = rule.value_json || {};
  if (rule.rule_type === "attempts_max") {
    const unlimited = rule.value_num == null && String(rule.value_text || "").trim().toLowerCase() === "unlimited";
    if (unlimited) return { text: "No limit", sort: Number.POSITIVE_INFINITY };
    return { text: String(rule.value_num), sort: Number(rule.value_num) };
  }
  if (rule.rule_type === "age_relaxation") {
    const extra = [
      v.cumulative_with_category ? "on top of the category relaxation" : null,
      v.requires_reserved_posts ? "only where posts are reserved" : null,
      v.max_years ? `at most ${years(v.max_years)} in total` : null,
    ].filter(Boolean);
    return { text: `+${years(v.years)}${extra.length ? `, ${extra.join(", ")}` : ""}`, sort: Number(v.years) || 0 };
  }
  if (rule.rule_type === "min_percentage" && rule.value_num != null) {
    return { text: `${Number(rule.value_num)}%`, sort: Number(rule.value_num) };
  }
  return { text: ruleSummary(rule), sort: 0 };
}

/**
 * Rules → rows. Rules of one type with the same value (and the same kind of
 * group: category, PwBD, ex-servicemen…) become one row listing every category.
 */
export function mergeRows(rules) {
  const typeOrder = [];
  const groups = new Map();
  for (const rule of rules) {
    if (!typeOrder.includes(rule.rule_type)) typeOrder.push(rule.rule_type);
    const who = ruleWho(rule);
    const value = ruleValue(rule);
    const desirable = rule.is_knockout === false;
    const key = [rule.rule_type, who.kind, who.label || "", value.text, desirable ? "d" : "k"].join("|");
    if (!groups.has(key)) {
      groups.set(key, { key, type: rule.rule_type, kind: who.kind, label: who.label, cats: [], rules: [], value: value.text, sort: value.sort, desirable });
    }
    const row = groups.get(key);
    for (const c of who.cats) if (!row.cats.includes(c)) row.cats.push(c);
    row.rules.push(rule);
  }
  const firstCat = (row) => (row.cats.length ? Math.min(...row.cats.map((c) => CATEGORY_ORDER.indexOf(c))) : -1);
  return [...groups.values()]
    .map((row) => ({ ...row, who: whoLabel(row.kind, row.cats, row.label), ruleIds: row.rules.map((r) => r.id) }))
    .sort((a, b) => typeOrder.indexOf(a.type) - typeOrder.indexOf(b.type)
      || a.sort - b.sort
      || KIND_ORDER.indexOf(a.kind) - KIND_ORDER.indexOf(b.kind)
      || firstCat(a) - firstCat(b));
}

/**
 * A block's rows split into sentences and one table: a rule type with a single
 * row that applies to everyone reads as a sentence; the rest is the table.
 */
export function layoutBlock(rules) {
  const rows = mergeRows(rules);
  const perType = rows.reduce((acc, row) => ({ ...acc, [row.type]: (acc[row.type] || 0) + 1 }), {});
  const sentences = rows
    .filter((row) => row.kind === "all" && perType[row.type] === 1)
    .map((row) => ({ ...row, value: ruleSummary(row.rules[0]) }));
  const sentenceKeys = new Set(sentences.map((row) => row.key));
  const table = rows.filter((row) => !sentenceKeys.has(row.key));
  const types = [...new Set(table.map((row) => row.type))];
  const single = types.length === 1;
  return {
    sentences,
    table: table.map((row) => ({ ...row, head: single ? row.who : `${RULE_TITLE[row.type] || row.type}${row.kind === "all" ? "" : ` · ${row.who}`}` })),
    columns: single ? ["Who", VALUE_HEADING[types[0]] || RULE_TITLE[types[0]] || "Rule"] : ["Rule", "Detail"],
  };
}

/** The rule ids the requirements endpoint applied to this aspirant. */
export function appliedRuleIds(req) {
  const ids = new Set();
  const add = (source) => { if (source && source.rule_id) ids.add(source.rule_id); };
  (req?.age?.applied || []).forEach((x) => add(x.source));
  if (req?.attempts?.known) add(req.attempts.source);
  (req?.education?.paths || []).forEach((p) => add(p.source));
  return ids;
}

const CLAUSE_TOKEN = /^([^()]*)((?:\([^()]*\))*)/;

function clauseTokens(ref) {
  const m = String(ref || "").trim().match(CLAUSE_TOKEN);
  if (!m) return [];
  const head = m[1].trim();
  const parts = (m[2] || "").match(/\([^()]*\)/g) || [];
  return head ? [head, ...parts] : parts;
}

/** "Para 3(II)" for Para 3(II)(1) and Para 3(II)(2)(a); "Para 3, Para 5" when they share nothing. */
export function commonClause(refs) {
  const list = [...new Set(refs.filter(Boolean))];
  if (!list.length) return "";
  if (list.length === 1) return list[0];
  const tokens = list.map(clauseTokens);
  const prefix = [];
  for (let i = 0; ; i += 1) {
    const t = tokens[0][i];
    if (t === undefined || !tokens.every((x) => x[i] === t)) break;
    prefix.push(t);
  }
  if (prefix.length) return prefix.join("");
  return [...new Set(tokens.map((x) => x[0]).filter(Boolean))].join(", ");
}

/** One source line for a block: clause, pages, and where "Open notice" lands. */
export function blockSource(slug, items) {
  const sources = items
    .map((x) => (x && x.source ? { ...x.source, clause_ref: x.clause_ref || x.source.clause_ref } : null))
    .filter(Boolean);
  if (!sources.length) return null;
  const pages = sources.flatMap((s) => [s.page_start, s.page_end || s.page_start]).filter((p) => Number.isFinite(p));
  const lo = pages.length ? Math.min(...pages) : null;
  const hi = pages.length ? Math.max(...pages) : null;
  const pageText = lo == null ? "" : lo === hi ? `p. ${lo}` : `pp. ${lo}–${hi}`;
  const first = sources.filter((s) => s.document_id).sort((a, b) => (a.page_start || 0) - (b.page_start || 0))[0] || null;
  return {
    text: [commonClause(sources.map((s) => s.clause_ref)), pageText].filter(Boolean).join(", "),
    href: first ? notificationHref(slug, { document_id: first.document_id, page_start: first.page_start }) : null,
  };
}

/** Distinct worked examples of a block's rules (one "Example" toggle per block). */
export function blockExamples(rules) {
  return [...new Set(rules.map((r) => r.worked_example).filter(Boolean))];
}
