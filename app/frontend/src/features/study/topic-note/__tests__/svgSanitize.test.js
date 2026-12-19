import { sanitizeSvg, SVG_TAGS } from "../svgSanitize";
import { MARKDOWN_ALLOWLIST } from "../../../../pages/study/mocks/components/questions/shared/markdown";

const NS = 'xmlns="http://www.w3.org/2000/svg"';

describe("sanitizeSvg (NOTES-3 svg_figure profile)", () => {
  test("keeps allowed shapes and attributes", () => {
    const out = sanitizeSvg(
      `<svg ${NS} viewBox="0 0 10 10"><g><rect x="1" y="1" width="4" height="4" fill="red"/>` +
        `<circle cx="5" cy="5" r="2"/><polyline points="0,0 1,1"/><text x="1" y="9">A</text></g></svg>`,
    );
    for (const tag of ["<svg", "<g>", "<rect", "<circle", "<polyline", "<text"]) expect(out).toContain(tag);
    expect(out).toMatch(/viewbox="0 0 10 10"/i);
    expect(out).toContain('fill="red"');
  });

  test("strips script, event handlers, href and style", () => {
    const out = sanitizeSvg(
      `<svg ${NS} viewBox="0 0 10 10" onload="alert(1)" style="color:red">` +
        `<script>alert(1)</script><a href="https://x.test"><rect width="1" height="1"/></a>` +
        `<rect width="2" height="2" onclick="alert(2)" style="fill:red" href="javascript:alert(3)"/>` +
        `<foreignObject><div>x</div></foreignObject><image href="x.png"/></svg>`,
    );
    expect(out).not.toMatch(/script|onload|onclick|style=|href|foreignobject|<image|<a[\s>]|<div/i);
    expect(out).toContain("<rect");
  });

  test("drops non-local url() references, keeps url(#id)", () => {
    const out = sanitizeSvg(
      `<svg ${NS} viewBox="0 0 10 10"><defs><marker id="arr"></marker></defs>` +
        `<line x1="0" y1="0" x2="1" y2="1" marker-end="url(#arr)"/>` +
        `<rect width="1" height="1" fill="url(https://evil.test/x)"/></svg>`,
    );
    expect(out).toContain('marker-end="url(#arr)"');
    expect(out).not.toContain("evil.test");
  });

  test("non-svg input yields nothing", () => {
    expect(sanitizeSvg("<div>hi</div>")).toBe("");
    expect(sanitizeSvg("")).toBe("");
    expect(sanitizeSvg(null)).toBe("");
  });

  test("tag allowlist matches the validator", () => {
    expect([...SVG_TAGS].sort()).toEqual(
      ["circle", "defs", "desc", "ellipse", "g", "line", "marker", "path", "polygon",
        "polyline", "rect", "svg", "text", "title", "tspan"],
    );
  });
});

describe("question-text markdown / KaTeX allowlist is unchanged", () => {
  test("snapshot", () => {
    expect(MARKDOWN_ALLOWLIST).toEqual({
      tags: [
        "p", "br", "strong", "em", "b", "i", "del", "code", "pre", "blockquote", "hr",
        "ul", "ol", "li", "h1", "h2", "h3", "h4", "h5", "h6",
        "table", "thead", "tbody", "tr", "th", "td", "div", "span", "a",
        "svg", "path", "line",
      ],
      attrs: [
        "class", "style", "align", "href", "title", "start", "colspan", "rowspan",
        "aria-hidden", "aria-label", "role",
        "xmlns", "width", "height", "viewBox", "preserveAspectRatio", "d",
        "x1", "x2", "y1", "y2", "stroke-width",
      ],
    });
  });
});
