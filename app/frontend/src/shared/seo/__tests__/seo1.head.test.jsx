/**
 * SEO-1 — every public route sets its own title, description and link-preview
 * title; learner app pages set a title only; the public assets exist and the
 * sitemap is built from the same route list.
 */
import React, { Suspense } from "react";
import fs from "fs";
import os from "os";
import path from "path";
import { MemoryRouter, Routes, Route, Link } from "react-router-dom";
import { act, render, screen, waitFor } from "@testing-library/react";

jest.mock("../../config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: false,
  SUBSCRIPTIONS_ENABLED: false,
  LEGAL_NAME: "John Example",
  LEGAL_EMAIL: "seller@example.com",
  LEGAL_CITY: "Chennai",
}));
jest.mock("../../../lib/api", () => ({
  __esModule: true,
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
jest.mock("../../../lib/supabase", () => ({
  __esModule: true,
  supabase: { auth: { getSession: jest.fn() } },
}));
jest.mock("../../../lib/authContext", () => ({
  useAuth: () => ({
    user: null, isAuthed: false, hasBackendSession: false, loading: false,
    login: jest.fn(), signup: jest.fn(), logout: jest.fn(), loginWithGoogle: jest.fn(),
  }),
}));
jest.mock("../../../lib/ProtectedRoute", () => ({
  GuestOnly: ({ children }) => children,
  ProtectedRoute: ({ children }) => children,
}));
jest.mock("../../../features/onboarding-chat/UnifiedOnboardingShell", () => () => <div data-testid="onboarding-shell" />);
jest.mock("../../../features/onboarding-chat/ProfileOnboardingShell", () => () => <div data-testid="onboarding-shell" />);

const config = require("../publicPages.json");
const { publicRouteElements } = require("../../../routes/publicRoutes");
const { default: ToastProvider } = require("../../ui/ToastProvider");
const { default: useDocumentHead, formatTitle, DEFAULT_TITLE, DEFAULT_DESCRIPTION, SITE_URL } = require("../useDocumentHead");
const { appTitleFor } = require("../appTitles");
const seo = require("../../../../scripts/generate-seo");

const FRONTEND = path.resolve(__dirname, "../../../..");
const PUBLIC_DIR = path.join(FRONTEND, "public");
const meta = (selector) => document.head.querySelector(selector)?.getAttribute("content");
const concrete = (pattern) =>
  pattern.replace(":slug", "first-post").replace(":intent", "apply").replace(":recruitmentSlug", "rbi-grade-b").replace(":postSlug", "officer");

// Route patterns declared in a routes file, read from its source so the test
// follows the real route table.
function routePaths(file) {
  const src = fs.readFileSync(path.join(FRONTEND, "src/routes", file), "utf8");
  return [...src.matchAll(/<Route\s+path="([^"]+)"/g)].map((m) => m[1]);
}

const POST = { title: "How eligibility works", excerpt: "Age, attempts and education, explained.", content: "…", updated_at: "2026-12-01" };

// CRA resets mocks before each test, so the implementations are set here.
beforeEach(() => {
  const { api } = require("../../../lib/api");
  const { supabase } = require("../../../lib/supabase");
  api.get.mockImplementation((url) => Promise.resolve(url === "/api/blogs/first-post" ? POST : {}));
  api.post.mockImplementation(() => Promise.resolve({}));
  supabase.auth.getSession.mockImplementation(() => Promise.resolve({ data: { session: null }, error: null }));
  document.title = "";
  document.head.querySelectorAll("meta").forEach((el) => el.remove());
});

describe("public pages", () => {
  test("the route list and publicRoutes.jsx name the same routes", () => {
    expect(config.pages.map((p) => p.path).sort()).toEqual(routePaths("publicRoutes.jsx").sort());
    for (const page of config.pages) {
      expect(page.title).toBeTruthy();
      expect(page.description.length).toBeGreaterThan(30);
    }
  });

  test.each(config.pages.map((p) => [p.path, p]))("%s sets title, description and og:title", async (pattern, page) => {
    const url = concrete(pattern);
    if (pattern === "/auth/callback") {
      // Keep the callback page mounted: with no session it redirects to /login at once.
      require("../../../lib/supabase").supabase.auth.getSession.mockImplementation(() => new Promise(() => {}));
    }
    render(
      <MemoryRouter initialEntries={[url]}>
        <ToastProvider>
          <Suspense fallback={null}>
            <Routes>{publicRouteElements}</Routes>
          </Suspense>
        </ToastProvider>
      </MemoryRouter>,
    );
    const expected = formatTitle(page.title);
    if (pattern === "/blog/:slug") {
      // A post replaces the generic blog title once it has loaded.
      await waitFor(() => expect(document.title).toBe("How eligibility works · Career Copilot"));
      expect(meta('meta[name="description"]')).toBe("Age, attempts and education, explained.");
      expect(meta('meta[property="og:title"]')).toBe("How eligibility works · Career Copilot");
      return;
    }
    await waitFor(() => expect(document.title).toBe(expected));
    expect(meta('meta[name="description"]')).toBe(page.description);
    expect(meta('meta[property="og:title"]')).toBe(expected);
    expect(meta('meta[property="og:description"]')).toBe(page.description);
    expect(meta('meta[name="twitter:title"]')).toBe(expected);
    expect(meta('meta[name="twitter:description"]')).toBe(page.description);
    expect(meta('meta[property="og:url"]')).toMatch(new RegExp(`^${SITE_URL}/`));
  });

  test("titles are distinct across the listed pages", () => {
    const listed = config.pages.filter((p) => p.sitemap);
    expect(new Set(listed.map((p) => p.title)).size).toBe(listed.length);
    expect(new Set(listed.map((p) => p.description)).size).toBe(listed.length);
  });
});

describe("useDocumentHead", () => {
  function Page({ title, description }) {
    useDocumentHead({ title, description });
    return <Link to="/other">go</Link>;
  }

  test("appends the site name unless the title already has it", () => {
    expect(formatTitle("Today")).toBe("Today · Career Copilot");
    expect(formatTitle("Sell on Career Copilot")).toBe("Sell on Career Copilot");
    expect(formatTitle("")).toBe(DEFAULT_TITLE);
  });

  test("a title-only page leaves the description and preview tags alone", () => {
    render(<MemoryRouter><Page title="Today" /></MemoryRouter>);
    expect(document.title).toBe("Today · Career Copilot");
    expect(meta('meta[name="description"]')).toBeUndefined();
    expect(meta('meta[property="og:title"]')).toBeUndefined();
  });

  test("leaving a page restores the site defaults", () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route path="/" element={<Page title="Privacy Policy" description="About your data." />} />
          <Route path="/other" element={<div>other</div>} />
        </Routes>
      </MemoryRouter>,
    );
    expect(document.title).toBe("Privacy Policy · Career Copilot");
    act(() => screen.getByText("go").click());
    expect(document.title).toBe(DEFAULT_TITLE);
    expect(meta('meta[name="description"]')).toBe(DEFAULT_DESCRIPTION);
    expect(meta('meta[property="og:title"]')).toBe(DEFAULT_TITLE);
    expect(meta('meta[property="og:url"]')).toBe(`${SITE_URL}/`);
  });
});

describe("learner app titles", () => {
  test("every route in appRoutes.jsx has a title", () => {
    const src = fs.readFileSync(path.join(FRONTEND, "src/routes/appRoutes.jsx"), "utf8");
    // Nested routes are declared relative to their parent; the tests below name
    // them in full. Here: every absolute /app path that renders a page.
    const absolute = [...src.matchAll(/<Route\s+path="(\/app[^"]*)"\s+element=\{(?!<Navigate)/g)].map((m) => m[1]);
    expect(absolute.length).toBeGreaterThan(30);
    const missing = absolute
      .map((p) => p.replace(/\/:[A-Za-z]+\?/g, "").replace(/:[A-Za-z]+/g, "x1"))
      .filter((p) => !appTitleFor(p));
    expect(missing).toEqual([]);
  });

  test.each([
    ["/app/today", "Today"],
    ["/app/eligibility/exams", "Eligibility"],
    ["/app/eligibility/recruitments/42", "Recruitments"],
    ["/app/eligibility/tracker", "Application tracker"],
    ["/app/exam-intelligence/exams/rbi-grade-b", "Exam Intelligence"],
    ["/app/study", "Study"],
    ["/app/study/plan", "Study plan"],
    ["/app/study/learning", "Learning"],
    ["/app/study/progress", "Progress"],
    ["/app/study/improvement-lab", "Improvement Lab"],
    ["/app/study/topics/t1", "Topic"],
    ["/app/study/mocks", "Mocks"],
    ["/app/study/mocks/attempts/a1", "Mock attempt"],
    ["/app/study/mocks/attempts/a1/result", "Mock result"],
    ["/app/study/mocks/attempts/a1/review", "Mock review"],
    ["/app/study/review", "Report Card"],
    ["/app/notifications/preferences", "Notification preferences"],
    ["/app/marketplace/r1/learn", "Course"],
  ])("%s -> %s", (pathname, title) => {
    expect(appTitleFor(pathname)).toBe(title);
  });

  test("paths outside the learner app have no app title", () => {
    expect(appTitleFor("/")).toBeNull();
    expect(appTitleFor("/admin/exams")).toBeNull();
    expect(appTitleFor("/app/not-a-route")).toBeNull();
  });

  test("the app shell sets the tab title from the route", () => {
    const shell = fs.readFileSync(path.join(FRONTEND, "src/pages/DashShell.jsx"), "utf8");
    expect(shell).toMatch(/useDocumentHead\(\{ title: appTitleFor\(pathname\)/);
  });
});

describe("public assets", () => {
  const index = fs.readFileSync(path.join(PUBLIC_DIR, "index.html"), "utf8");

  test("icons, manifest, robots and the preview image exist", () => {
    for (const name of ["favicon.ico", "favicon-32.png", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "og-image.png", "manifest.json", "robots.txt"]) {
      expect(fs.statSync(path.join(PUBLIC_DIR, name)).size).toBeGreaterThan(100);
    }
  });

  // PNG: 8-byte signature, then the IHDR chunk with width and height.
  test.each([["favicon-32.png", 32, 32], ["apple-touch-icon.png", 180, 180], ["icon-192.png", 192, 192], ["icon-512.png", 512, 512], ["og-image.png", 1200, 630]])(
    "%s is %i×%i",
    (name, width, height) => {
      const buf = fs.readFileSync(path.join(PUBLIC_DIR, name));
      expect(buf.subarray(1, 4).toString()).toBe("PNG");
      expect([buf.readUInt32BE(16), buf.readUInt32BE(20)]).toEqual([width, height]);
    },
  );

  test("manifest is installable: names, start_url, standalone, 192 and 512 icons", () => {
    const manifest = JSON.parse(fs.readFileSync(path.join(PUBLIC_DIR, "manifest.json"), "utf8"));
    expect(manifest).toMatchObject({
      name: "Career Copilot", short_name: "Career Copilot", start_url: "/app/today", display: "standalone",
      theme_color: "#2F7E7E", background_color: "#FBF4E6",
    });
    for (const size of ["192x192", "512x512"]) {
      const icons = manifest.icons.filter((i) => i.sizes === size);
      expect(icons.map((i) => i.purpose).sort()).toEqual(["any", "maskable"]);
      for (const icon of icons) expect(fs.existsSync(path.join(PUBLIC_DIR, icon.src))).toBe(true);
    }
    // The manifest colours are the landing design tokens and match the page's theme-color.
    const css = fs.readFileSync(path.join(FRONTEND, "src/landing.css"), "utf8");
    expect(css).toMatch(/--teal:\s*#2F7E7E/);
    expect(css).toMatch(/--cream:\s*#FBF4E6/);
    expect(index).toContain('<meta name="theme-color" content="#2F7E7E" />');
  });

  test("index.html links the icons and manifest and carries the preview defaults", () => {
    for (const snippet of [
      'href="%PUBLIC_URL%/favicon.ico"', 'href="%PUBLIC_URL%/favicon-32.png"', 'href="%PUBLIC_URL%/apple-touch-icon.png"',
      'rel="manifest" href="%PUBLIC_URL%/manifest.json"',
      'property="og:type" content="website"', 'property="og:site_name" content="Career Copilot"',
      `property="og:title" content="${config.defaultTitle}"`, `name="twitter:title" content="${config.defaultTitle}"`,
      `property="og:image" content="${config.defaultSiteUrl}/og-image.png"`, `name="twitter:image" content="${config.defaultSiteUrl}/og-image.png"`,
      'property="og:image:width" content="1200"', 'property="og:image:height" content="630"',
      'name="twitter:card" content="summary_large_image"', `<title>${config.defaultTitle}</title>`,
    ]) {
      expect(index).toContain(snippet);
    }
    expect(index.split(config.defaultDescription).length - 1).toBe(3); // description, og, twitter
    expect(index).not.toMatch(/serviceWorker|service-worker/i);
  });

  test("robots.txt allows the public pages, blocks /app/ and /admin/, links the sitemap", () => {
    const lines = fs.readFileSync(path.join(PUBLIC_DIR, "robots.txt"), "utf8").split("\n").filter((l) => l && !l.startsWith("#"));
    expect(lines).toEqual([
      "User-agent: *",
      "Allow: /", "Allow: /privacy", "Allow: /terms", "Allow: /refund-policy", "Allow: /contact", "Allow: /sell", "Allow: /help",
      "Disallow: /app/", "Disallow: /admin/",
      `Sitemap: ${config.defaultSiteUrl}/sitemap.xml`,
    ]);
  });
});

describe("sitemap build script", () => {
  const LISTED = ["/", "/privacy", "/terms", "/refund-policy", "/contact", "/sell", "/help"];
  const locs = (xml) => [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);

  function fakeBuild() {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "seo1-"));
    fs.copyFileSync(path.join(PUBLIC_DIR, "index.html"), path.join(dir, "index.html"));
    fs.copyFileSync(path.join(PUBLIC_DIR, "robots.txt"), path.join(dir, "robots.txt"));
    return dir;
  }

  test("lists exactly the public routes, as absolute URLs on the fallback domain", () => {
    const dir = fakeBuild();
    seo.run(dir, {});
    const xml = fs.readFileSync(path.join(dir, "sitemap.xml"), "utf8");
    expect(xml.startsWith('<?xml version="1.0" encoding="UTF-8"?>')).toBe(true);
    expect(locs(xml)).toEqual(LISTED.map((p) => `https://ccp-web-demo.vercel.app${p}`));
    expect(fs.readFileSync(path.join(dir, "robots.txt"), "utf8")).toContain("Sitemap: https://ccp-web-demo.vercel.app/sitemap.xml");
  });

  test("every listed URL is a real public route and is allowed by robots.txt", () => {
    const routes = routePaths("publicRoutes.jsx");
    const robots = fs.readFileSync(path.join(PUBLIC_DIR, "robots.txt"), "utf8");
    for (const p of seo.sitemapPaths()) {
      expect(routes).toContain(p);
      expect(robots).toContain(`Allow: ${p}\n`);
    }
  });

  test("REACT_APP_SITE_URL moves the sitemap, the robots link and the preview URLs", () => {
    const dir = fakeBuild();
    seo.run(dir, { REACT_APP_SITE_URL: "https://careercopilot.example/" });
    expect(locs(fs.readFileSync(path.join(dir, "sitemap.xml"), "utf8"))).toEqual(LISTED.map((p) => `https://careercopilot.example${p}`));
    expect(fs.readFileSync(path.join(dir, "robots.txt"), "utf8")).toContain("Sitemap: https://careercopilot.example/sitemap.xml");
    const html = fs.readFileSync(path.join(dir, "index.html"), "utf8");
    expect(html).toContain('property="og:image" content="https://careercopilot.example/og-image.png"');
    expect(html).toContain('property="og:url" content="https://careercopilot.example/"');
    expect(html).not.toContain("ccp-web-demo.vercel.app");
  });

  test("a site URL that is not an origin is refused", () => {
    expect(() => seo.siteUrl({ REACT_APP_SITE_URL: "careercopilot.example/app" })).toThrow(/origin/);
  });

  test("npm run build runs the script after the CRA build", () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(FRONTEND, "package.json"), "utf8"));
    expect(pkg.scripts.build).toBe("react-scripts build && node scripts/generate-seo.js");
  });
});
