/* DEPS-JS-1: known-bad HTML through both DOMPurify profiles — the question-text
 * markdown renderer and the topic-note SVG sanitiser. Guards a DOMPurify
 * upgrade: nothing here may survive as live markup. */
import DOMPurify from "dompurify";
import { MARKDOWN_ALLOWLIST, renderMarkdown } from "../markdown";
import { sanitizeSvg } from "../../../../../../../features/study/topic-note/svgSanitize";

const BAD_HTML = [
  '<script>alert(1)</script>',
  '<img src=x onerror=alert(1)>',
  '<svg onload=alert(1)><script>alert(2)</script></svg>',
  '<a href="javascript:alert(1)">link</a>',
  '<a href="JaVaScRiPt:alert(1)">link</a>',
  '<a href="data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==">link</a>',
  '<iframe src="javascript:alert(1)"></iframe>',
  '<iframe srcdoc="<script>alert(1)</script>"></iframe>',
  '<object data="javascript:alert(1)"></object>',
  '<embed src="javascript:alert(1)">',
  '<form action="javascript:alert(1)"><button formaction="javascript:alert(2)">x</button></form>',
  '<details open ontoggle=alert(1)>x</details>',
  '<div style="background:url(javascript:alert(1))" onclick="alert(1)" data-x="1">x</div>',
  '<math><mi xlink:href="javascript:alert(1)">x</mi></math>',
  '<math><mtext><table><mglyph><style><!--</style><img title="--&gt;&lt;img src=1 onerror=alert(1)&gt;">',
  '<svg><style><img src=x onerror=alert(1)></style></svg>',
  '<noscript><p title="</noscript><img src=x onerror=alert(1)>">',
  '<base href="https://evil.test/">',
  '<meta http-equiv="refresh" content="0;url=javascript:alert(1)">',
  '<link rel="stylesheet" href="https://evil.test/x.css">',
  '<style>*{background:url("javascript:alert(1)")}</style>',
  '<input autofocus onfocus=alert(1)>',
  '<video><source onerror=alert(1)></video>',
  '<a href="https://ok.test" target="_blank" onmouseover="alert(1)">ok</a>',
];

const DANGEROUS_TAGS = "script, img, iframe, object, embed, form, button, input, base, meta, link, style, video, source, details, noscript";

function parse(html) {
  const host = document.createElement("div");
  host.innerHTML = html;
  return host;
}

function expectInert(host) {
  expect(host.querySelectorAll(DANGEROUS_TAGS)).toHaveLength(0);
  host.querySelectorAll("*").forEach((el) => {
    for (const attr of Array.from(el.attributes)) {
      expect(attr.name).not.toMatch(/^on/i);
      expect(attr.name).not.toMatch(/^data-/i);
      expect(attr.name).not.toMatch(/^(srcdoc|formaction|action|xlink:href)$/i);
      expect(attr.value).not.toMatch(/^\s*(javascript|data|vbscript):/i);
    }
  });
}

describe("DOMPurify known-bad HTML (DEPS-JS-1)", () => {
  test("installed DOMPurify is a patched 3.x release", () => {
    const [major, minor] = DOMPurify.version.split(".").map(Number);
    expect(major).toBe(3);
    expect(minor).toBeGreaterThanOrEqual(5);
  });

  // Same options markdown.js hands to DOMPurify, so raw hostile markup is
  // judged by the library itself and not only by the renderer's escaping.
  const MARKDOWN_PROFILE = {
    ALLOWED_TAGS: [...MARKDOWN_ALLOWLIST.tags],
    ALLOWED_ATTR: [...MARKDOWN_ALLOWLIST.attrs],
    ALLOW_DATA_ATTR: false,
    ALLOWED_URI_REGEXP: /^(?:(?:https?|mailto):|[^a-z]|[a-z+.-]+(?:[^a-z+.\-:]|$))/i,
    ADD_ATTR: ["target"],
  };

  test.each(BAD_HTML)("DOMPurify with the question-text allowlist neutralises %s", (bad) => {
    const out = DOMPurify.sanitize(`<p>Before</p>${bad}<p>after</p>`, MARKDOWN_PROFILE);
    expectInert(parse(out));
    // `style` is allowlisted for KaTeX spans; markdown.js strips it from every
    // other element in a hook, so it is ignored here and covered below.
    expect(out.replace(/ style="[^"]*"/g, "")).not.toMatch(/javascript:|evil\.test|<script/i);
  });

  test("the renderer's output never carries style outside KaTeX spans", () => {
    for (const bad of BAD_HTML) {
      parse(renderMarkdown(bad).html).querySelectorAll("*:not(span):not(svg)").forEach((el) => {
        expect(el.hasAttribute("style")).toBe(false);
      });
    }
  });

  test.each(BAD_HTML)("question renderer neutralises %s", (bad) => {
    for (const inline of [false, true]) {
      const { html } = renderMarkdown(`Before ${bad} after`, { inline });
      expectInert(parse(html));
    }
  });

  test.each([
    "[click](javascript:alert(1))",
    "[click](JAVASCRIPT:alert(1))",
    "[click](data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==)",
    "[click](vbscript:msgbox(1))",
    "![x](https://evil.test/pixel.png)",
    '[click](https://ok.test "t" onmouseover=alert(1))',
  ])("markdown syntax cannot smuggle %s", (md) => {
    const host = parse(renderMarkdown(md).html);
    expectInert(host);
    host.querySelectorAll("a").forEach((el) => {
      expect(el.getAttribute("href") || "https:").toMatch(/^(https?|mailto):/i);
    });
  });

  test("question renderer keeps safe formatting and http(s) links", () => {
    const host = parse(renderMarkdown("**bold** and [site](https://example.test/a)").html);
    expect(host.querySelector("strong").textContent).toBe("bold");
    const link = host.querySelector("a");
    expect(link.getAttribute("href")).toBe("https://example.test/a");
    expect(link.getAttribute("rel")).toContain("noopener");
  });

  test.each([
    '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"><script>alert(1)</script><rect width="1" height="1"/></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><a href="javascript:alert(1)"><rect width="1" height="1"/></a></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><foreignObject><img src=x onerror=alert(1)></foreignObject></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><use href="https://evil.test/x.svg#a"/><image href="x" onerror="alert(1)"/></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(https://evil.test/x)" width="1" height="1"/><style>@import "https://evil.test/x.css";</style></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><animate onbegin="alert(1)" attributeName="x"/><set attributeName="onmouseover" to="alert(1)"/></svg>',
  ])("svg sanitiser neutralises %s", (bad) => {
    const out = sanitizeSvg(bad);
    const host = parse(out);
    expectInert(host);
    expect(host.querySelectorAll("a, use, image, foreignObject, animate, set")).toHaveLength(0);
    expect(out).not.toMatch(/evil\.test|javascript:|alert\(/i);
  });

  test("non-svg payload to the svg sanitiser yields nothing", () => {
    expect(sanitizeSvg('<img src=x onerror=alert(1)>')).toBe("");
    expect(sanitizeSvg('<script>alert(1)</script>')).toBe("");
  });
});
