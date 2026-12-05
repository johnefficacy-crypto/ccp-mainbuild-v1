/* ELIG-UI-3 D-F: automated contrast and type check for the eligibility feature.
 *
 * jsdom cannot lay text out, so axe's colour-contrast rule has nothing to
 * measure there. This test does it from the source instead:
 *  1. every text/background pair the feature can produce (theme tokens from
 *     index.css plus the eligibility-scoped overrides) meets WCAG AA 4.5:1;
 *  2. no file in the feature uses a brown/amber/hex text colour, a faded
 *     foreground, or a size under 13 px;
 *  3. the scoped body/secondary sizes and line-heights are what D-F asks. */
const fs = require("fs");
const path = require("path");

const SRC = path.resolve(__dirname, "../../..");
const CSS = fs.readFileSync(path.join(SRC, "index.css"), "utf8");
const FEATURE = path.join(SRC, "features/exam-eligibility");

function files(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((d) => {
    const p = path.join(dir, d.name);
    if (d.isDirectory()) return d.name === "__tests__" ? [] : files(p);
    return /\.jsx?$/.test(d.name) && !/\.test\.js$/.test(d.name) ? [p] : [];
  });
}
const SOURCES = [...files(FEATURE), path.join(SRC, "pages/NotificationViewer.jsx")];

function block(selector) {
  const i = CSS.indexOf(`${selector} {`);
  if (i < 0) throw new Error(`missing ${selector}`);
  return CSS.slice(i, CSS.indexOf("}", i));
}
function hslVar(body, name) {
  const m = body.match(new RegExp(`--${name}:\\s*([\\d.]+)\\s+([\\d.]+)%\\s+([\\d.]+)%`));
  if (!m) throw new Error(`missing --${name}`);
  return hsl(Number(m[1]), Number(m[2]), Number(m[3]));
}
function hsl(h, s, l) {
  s /= 100; l /= 100;
  const k = (n) => (n + h / 30) % 12;
  const a = s * Math.min(l, 1 - l);
  const f = (n) => l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)));
  return [f(0) * 255, f(8) * 255, f(4) * 255];
}
const hex = (x) => [0, 2, 4].map((i) => parseInt(x.replace("#", "").slice(i, i + 2), 16));
const over = (fg, alpha, bg) => fg.map((v, i) => v * alpha + bg[i] * (1 - alpha));
function luminance(rgb) {
  const [r, g, b] = rgb.map((v) => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const ROOT = block(":root");
const SCOPE = block(".elig-scope");
const cream = hslVar(ROOT, "background");

const TEXT = {
  "primary text (--foreground)": hslVar(ROOT, "foreground"),
  "links and · you (--elig-accent)": hslVar(SCOPE, "elig-accent"),
};
const BACKGROUNDS = {
  "page (--background)": cream,
  "card (--card)": hslVar(ROOT, "card"),
  ".soft-card": over([255, 253, 248], 0.94, cream),
  "own row (--elig-you-bg)": hslVar(SCOPE, "elig-you-bg"),
  "notice (--elig-notice-bg)": hslVar(SCOPE, "elig-notice-bg"),
  "white / tinted card (bg-white/55)": over([255, 255, 255], 0.55, cream),
  "expanded card (#FBF6EF)": hex("#FBF6EF"),
  "count tile (#FBF4E4)": hex("#FBF4E4"),
  "count tile (#F0F5EF)": hex("#F0F5EF"),
  ".pill-amber": hex("#F3E9CF"),
  ".pill-sage": hex("#E4EDE0"),
  ".pill-clay": hex("#F1E1CD"),
  ".pill-rose": hex("#F2DDD6"),
};

describe("eligibility contrast (WCAG AA, 4.5:1 for text under 18 px)", () => {
  const pairs = Object.entries(TEXT).flatMap(([t, fg]) => Object.entries(BACKGROUNDS).map(([b, bg]) => [t, b, contrast(fg, bg)]));
  test.each(pairs)("%s on %s", (_t, _b, ratio) => {
    expect(ratio).toBeGreaterThanOrEqual(4.5);
  });

  test("the theme's --primary fails AA on cream, which is why the scoped accent exists", () => {
    expect(contrast(hslVar(ROOT, "primary"), cream)).toBeLessThan(4.5);
  });

  test("lowest ratio across all pairs (reported in the PR)", () => {
    const lowest = Math.min(...pairs.map((p) => p[2]));
    expect(lowest).toBeGreaterThanOrEqual(4.5);
  });
});

describe("eligibility type and colour classes", () => {
  const BANNED = [
    [/\btext-(clay|dusk|sage|amber|stone|yellow|orange|brown)-\d{2,3}\b/, "brown/amber/tinted text colour"],
    [/\btext-\[#[0-9a-fA-F]{3,6}\]/, "hard-coded hex text colour"],
    [/\btext-(foreground|muted-foreground)\/\d+\b/, "faded text colour"],
    [/\btext-xs\b/, "text-xs is 12 px"],
    [/\btext-\[(\d+(?:\.\d+)?)px\]/, "size under 13 px", (m) => Number(m[1]) < 13],
  ];
  test.each(SOURCES.map((f) => [path.relative(SRC, f), f]))("%s", (_name, file) => {
    const text = fs.readFileSync(file, "utf8");
    const problems = [];
    for (const [re, why, guard] of BANNED) {
      const g = new RegExp(re.source, "g");
      let m;
      while ((m = g.exec(text))) {
        if (!guard || guard(m)) problems.push(`${m[0]} — ${why}`);
      }
    }
    expect(problems).toEqual([]);
  });

  test("scoped sizes: body 15 px / 1.6, secondary 13 px / 1.5, and labels, pills, eyebrows at 13 px", () => {
    expect(SCOPE).toMatch(/font-size:\s*15px/);
    expect(SCOPE).toMatch(/line-height:\s*1\.6/);
    expect(block(".elig-scope .elig-secondary")).toMatch(/font-size:\s*13px;\s*line-height:\s*1\.5/);
    expect(CSS).toMatch(/\.elig-scope \.eyebrow,\s*\n\.elig-scope \.text-xs \{ font-size: 13px; line-height: 1\.5;/);
  });
});
