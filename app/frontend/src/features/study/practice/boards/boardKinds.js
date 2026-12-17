/**
 * Reasoning boards on the client (IPL-8).
 *
 * `question.interaction` for these kinds is the public half of the frozen
 * record: clues and statements, never a solution, verdict, tree, answer or
 * map. Each resolver fails closed: anything it cannot use returns null, and
 * the question stays a plain MCQ with no board (IPL-d).
 *
 * The question always grades on its MCQ key; boards are thinking tools.
 */

export const BOARD_KINDS = Object.freeze({
  SEATING: "board_seating",
  GRID: "board_grid",
  SYLLOGISM: "syllogism",
  CHAIN: "inequality_chain",
  FAMILY: "family_tree",
  DIRECTION: "direction_plot",
  CODE: "code_map",
});

/** Kinds drawn once per set, beside the stimulus, with a server board check. */
export const SET_BOARDS = new Set([BOARD_KINDS.SEATING, BOARD_KINDS.GRID]);

const LAYOUTS = new Set(["linear_one_side", "linear_two_side", "circle", "square"]);
const QUANTS = new Set(["all", "some", "no", "some_not"]);
const OPS = new Set([">", ">=", "=", "<", "<="]);
const DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
const TURNS = { left: -2, right: 2, back: 4, none: 0 };

const str = (v) => typeof v === "string" && v.trim().length > 0;
const strList = (v, lo, hi) => Array.isArray(v) && v.length >= lo && v.length <= hi && v.every(str);
const prop = (p) => p && QUANTS.has(p.q) && str(p.a) && str(p.b);
const rel = (p) => p && OPS.has(p.op) && str(p.a) && str(p.b);

/** The usable public record of a board / reasoning-tool kind, or null. */
export function resolveTool(question) {
  const it = question?.interaction;
  if (!it || typeof it !== "object") return null;
  switch (it.kind) {
    case BOARD_KINDS.SEATING:
      return LAYOUTS.has(it.layout) &&
        Number.isInteger(it.seat_count) &&
        it.seat_count >= 2 &&
        it.seat_count <= 12 &&
        strList(it.entities, 2, 12) &&
        strList(it.clues, 1, 20)
        ? it
        : null;
    case BOARD_KINDS.GRID:
      return strList(it.rows, 2, 6) &&
        Array.isArray(it.attributes) &&
        it.attributes.length >= 1 &&
        it.attributes.length <= 3 &&
        it.attributes.every((a) => a && str(a.name) && strList(a.values, 2, 6)) &&
        strList(it.clues, 1, 20)
        ? it
        : null;
    case BOARD_KINDS.SYLLOGISM:
      return Array.isArray(it.statements) &&
        it.statements.length &&
        it.statements.every(prop) &&
        Array.isArray(it.conclusions) &&
        it.conclusions.length &&
        it.conclusions.every(prop) &&
        syllogismTerms(it.statements).length <= 4
        ? it
        : null;
    case BOARD_KINDS.CHAIN:
      return Array.isArray(it.statements) &&
        it.statements.length &&
        it.statements.every(rel) &&
        Array.isArray(it.conclusions) &&
        it.conclusions.every(rel)
        ? it
        : null;
    case BOARD_KINDS.FAMILY:
      return strList(it.persons, 2, 12) && strList(it.statements, 1, 20) ? it : null;
    case BOARD_KINDS.DIRECTION:
      return Array.isArray(it.moves) &&
        it.moves.length &&
        it.moves.every(
          (m) =>
            m &&
            typeof m.distance === "number" &&
            m.distance > 0 &&
            (DIRS.includes(m.dir) || (m.turn in TURNS && DIRS.includes(it.start_facing))),
        )
        ? it
        : null;
    case BOARD_KINDS.CODE:
      return (it.unit === "word" || it.unit === "letter") &&
        Array.isArray(it.pairs) &&
        it.pairs.length &&
        it.pairs.every((p) => p && str(p.plain) && str(p.code))
        ? it
        : null;
    default:
      return null;
  }
}

// ── syllogism case viewer ───────────────────────────────────────────────────

const norm = (t) => String(t || "").trim().toLowerCase();

export function syllogismTerms(statements) {
  const seen = new Map();
  (statements || []).forEach((p) => [p.a, p.b].forEach((t) => !seen.has(norm(t)) && seen.set(norm(t), t.trim())));
  return [...seen.values()];
}

/**
 * Every Venn world consistent with the statements (each term non-empty),
 * computed from the public statements alone. A world is a bitmask over
 * regions; region r holds the members of term i iff bit i of r is set.
 * Returns `{ terms, worlds, regions: [{ region, state: "empty"|"occupied"|"either" }] }`.
 */
export function syllogismCases(statements) {
  const terms = syllogismTerms(statements);
  const k = terms.length;
  const idx = new Map(terms.map((t, i) => [norm(t), i]));
  const nRegions = 1 << k;
  const mask = (pred) => {
    let m = 0;
    for (let r = 1; r < nRegions; r += 1) if (pred(r)) m |= 1 << r;
    return m;
  };
  const prop = (p) => {
    const a = idx.get(norm(p.a));
    const b = idx.get(norm(p.b));
    const both = mask((r) => (r >> a) & 1 && (r >> b) & 1);
    const aNotB = mask((r) => (r >> a) & 1 && !((r >> b) & 1));
    return { all: ["empty", aNotB], no: ["empty", both], some: ["hit", both], some_not: ["hit", aNotB] }[p.q];
  };
  const holds = (w, [type, m]) => (type === "empty" ? (w & m) === 0 : (w & m) !== 0);
  const stmts = statements.map(prop);
  const nonEmpty = terms.map((_, i) => mask((r) => (r >> i) & 1));
  const worlds = [];
  for (let w = 0; w < 1 << nRegions; w += 2) {
    if (nonEmpty.every((m) => w & m) && stmts.every((s) => holds(w, s))) worlds.push(w);
  }
  const regions = [];
  for (let r = 1; r < nRegions; r += 1) {
    const on = worlds.filter((w) => (w >> r) & 1).length;
    regions.push({ region: r, state: on === 0 ? "empty" : on === worlds.length ? "occupied" : "either" });
  }
  return { terms, worlds, regions, holds: (w, p) => holds(w, prop(p)) };
}

/** Up to `max` sample worlds, spread across the list, for the case tabs. */
export function sampleCases(worlds, max = 4) {
  if (worlds.length <= max) return worlds;
  const out = [];
  for (let i = 0; i < max; i += 1) out.push(worlds[Math.round((i * (worlds.length - 1)) / (max - 1))]);
  return [...new Set(out)];
}

// ── direction plot ──────────────────────────────────────────────────────────

const UNIT = DIRS.map((_, i) => [Math.sin((i * Math.PI) / 4), Math.cos((i * Math.PI) / 4)]);

/** Points after each move: `[{x, y, heading}]`, starting at the origin. */
export function plotMoves(startFacing, moves) {
  let x = 0;
  let y = 0;
  let h = DIRS.indexOf(startFacing);
  const pts = [{ x, y, heading: h >= 0 ? DIRS[h] : null }];
  (moves || []).forEach((m) => {
    h = m.dir ? DIRS.indexOf(m.dir) : (((h + TURNS[m.turn]) % 8) + 8) % 8;
    x += UNIT[h][0] * m.distance;
    y += UNIT[h][1] * m.distance;
    pts.push({ x: Math.round(x * 1000) / 1000, y: Math.round(y * 1000) / 1000, heading: DIRS[h] });
  });
  return pts;
}

export const DIRECTION_WORDS = Object.freeze({
  N: "North",
  NE: "North-East",
  E: "East",
  SE: "South-East",
  S: "South",
  SW: "South-West",
  W: "West",
  NW: "North-West",
});

// ── code map ────────────────────────────────────────────────────────────────

/** Plain-side tokens seen in the pairs, in first-seen order. */
export function codeTokens(unit, pairs) {
  const out = [];
  (pairs || []).forEach((p) => {
    const s = String(p.plain).trim().toLowerCase();
    const toks = unit === "word" ? s.split(/\s+/) : s.replace(/\s+/g, "").split("");
    toks.forEach((t) => t && !out.includes(t) && out.push(t));
  });
  return out;
}

// ── seating geometry (display only) ─────────────────────────────────────────

/** Seat positions as percentages of the board box: `[{seat, left, top}]`. */
export function seatPositions(layout, n) {
  const seats = Array.from({ length: n }, (_, i) => i + 1);
  if (layout === "circle") {
    return seats.map((s) => {
      const a = ((s - 1) / n) * 2 * Math.PI - Math.PI / 2;
      return { seat: s, left: 50 + 40 * Math.cos(a), top: 50 + 40 * Math.sin(a) };
    });
  }
  if (layout === "square") {
    const ring = n === 4 ? [[10, 10], [90, 10], [90, 90], [10, 90]]
      : [[10, 10], [50, 10], [90, 10], [90, 50], [90, 90], [50, 90], [10, 90], [10, 50]];
    return seats.map((s) => ({ seat: s, left: ring[s - 1][0], top: ring[s - 1][1] }));
  }
  if (layout === "linear_two_side") {
    const half = n / 2;
    return seats.map((s) => {
      const row = s <= half ? 0 : 1;
      const i = row ? s - half - 1 : s - 1;
      return { seat: s, left: ((i + 0.5) / half) * 100, top: row ? 80 : 20 };
    });
  }
  return seats.map((s) => ({ seat: s, left: ((s - 0.5) / n) * 100, top: 50 }));
}
