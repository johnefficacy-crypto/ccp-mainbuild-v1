import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import CommunityScreen from "./CommunityScreen";
import PartnersScreen from "./PartnersScreen";
import MentorsScreen from "./MentorsScreen";
import StudyGroupsScreen from "./StudyGroupsScreen";

// SOCIAL-FIX-1 — no sample people on any social screen in a real build.
// Every screen starts empty, loads from the API, and shows an honest empty
// state or an error with Retry. The names below exist only in ./data.

const SEED_NAMES = ["Kavya", "Aarav", "Arjun"];

const mockGet = jest.fn();
const mockPost = jest.fn();
const mockPut = jest.fn();
const mockPatch = jest.fn();

jest.mock("../../lib/api", () => ({
  api: {
    get: (...a) => mockGet(...a),
    post: (...a) => mockPost(...a),
    put: (...a) => mockPut(...a),
    patch: (...a) => mockPatch(...a),
  },
}));
jest.mock("../../lib/authContext", () => ({ useAuth: () => ({ user: { id: "u1", is_anonymous: false }, isAdmin: false }) }));
jest.mock("../../shared/config/env", () => ({ ENABLE_DEMO_DATA: false, PAYMENTS_ENABLED: false }));
jest.mock("../../shared/ui/core", () => ({ useToast: () => ({ success: jest.fn(), error: jest.fn() }) }));
jest.mock("../../shared/hooks/useExamOptions", () => () => [{ value: "upsc-cse", label: "UPSC CSE", name: "UPSC CSE" }]);

let routes; // path → () => Promise

function serve(map) {
  routes = map;
  mockGet.mockReset().mockImplementation((path) => {
    const hit = Object.keys(routes).find((p) => path === p || path.startsWith(`${p}?`));
    if (hit) return routes[hit]();
    return Promise.resolve({ items: [] });
  });
}

const ok = (v) => () => Promise.resolve(v);
const fail = () => () => Promise.reject(new Error("Network error"));

function at(url, element, path = url.split("?")[0]) {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route path={path} element={element} />
      </Routes>
    </MemoryRouter>,
  );
}

function expectNoSeedPeople() {
  const text = document.body.textContent;
  SEED_NAMES.forEach((name) => expect(text).not.toContain(name));
}

beforeEach(() => {
  mockPost.mockReset().mockResolvedValue({});
  mockPut.mockReset();
  mockPatch.mockReset().mockResolvedValue({});
  window.confirm = jest.fn(() => true);
});

// ── Community ───────────────────────────────────────────────────────────────

const realSpaces = [
  {
    id: "s1", name: "SSC", slug: "ssc", members: 0, online: 0,
    channels: [
      { id: "c1", name: "General", slug: "general", purpose: "", status: "active", isOwner: false, unread: 0, members: 0 },
      { id: "c2", name: "Mock reviews", slug: "mock-reviews", purpose: "", status: "active", isOwner: false, unread: 0, members: 0 },
    ],
  },
];

describe("Community", () => {
  test("empty API: honest empty state and no sample people", async () => {
    serve({ "/api/community/spaces": ok({ spaces: [] }) });
    at("/app/community", <CommunityScreen />);
    expect(await screen.findByTestId("community-empty")).toHaveTextContent("Community spaces aren't open yet.");
    expectNoSeedPeople();
  });

  test("error: says so, offers Retry, and Retry refetches", async () => {
    serve({ "/api/community/spaces": fail() });
    at("/app/community", <CommunityScreen />);
    expect(await screen.findByTestId("community-load-error")).toBeInTheDocument();
    expectNoSeedPeople();
    routes["/api/community/spaces"] = ok({ spaces: realSpaces });
    fireEvent.click(screen.getByTestId("community-retry"));
    expect(await screen.findByTestId("space-chip-s1")).toHaveTextContent("SSC");
    expect(mockGet.mock.calls.filter(([p]) => p === "/api/community/spaces")).toHaveLength(2);
  });

  test("real data: shows the API's spaces and threads with authors' display names", async () => {
    serve({
      "/api/community/spaces": ok({ spaces: realSpaces, users: {}, threads: {} }),
      "/api/community/channels/c1/threads": ok({
        items: [{ id: "t1", title: "Tier 2 plan", body: "", author: "a0f1", authorName: "Meera", upvotes: 1, replies: 0, createdAt: "2026-12-20T00:00:00Z" }],
      }),
    });
    at("/app/community", <CommunityScreen />);
    expect(await screen.findByText("Tier 2 plan")).toBeInTheDocument();
    expect(screen.getByText("Meera")).toBeInTheDocument();
    expect(document.body.textContent).not.toContain("a0f1");
    expectNoSeedPeople();
  });

  test("a channel's threads failing to load shows Retry, which refetches", async () => {
    let calls = 0;
    serve({
      "/api/community/spaces": ok({ spaces: realSpaces }),
      "/api/community/channels/c1/threads": () => {
        calls += 1;
        return calls === 1 ? Promise.reject(new Error("boom")) : Promise.resolve({ items: [] });
      },
    });
    at("/app/community", <CommunityScreen />);
    fireEvent.click(await screen.findByTestId("community-retry"));
    expect(await screen.findByText("No threads yet in this channel.")).toBeInTheDocument();
    expect(calls).toBe(2);
  });
});

// ── Partners ────────────────────────────────────────────────────────────────

const noPartner = { you: { id: "u1", name: "Me", exam: null }, partner: null, partnership: null, incoming: [], recentCheckIns: [], thisWeek: {}, weeklyReviewQ: [] };
const savedPrefs = { preferences: { exam: "upsc-cse", examName: "UPSC CSE", stage: "Revision", checkin: "Evening", style: null, availability: null, language: "English", optedIn: true } };

describe("Partners", () => {
  test("empty: no partner, no matches — honest copy, no sample people, no 'coming soon'", async () => {
    serve({
      "/api/community/partner": ok(noPartner),
      "/api/community/partner/preferences": ok(savedPrefs),
      "/api/community/partner/candidates": ok({ optedIn: true, exam: "upsc-cse", examName: "UPSC CSE", items: [] }),
    });
    at("/app/partners", <PartnersScreen />);
    expect(await screen.findByTestId("partner-matches-empty")).toHaveTextContent(
      "No one preparing for UPSC CSE has opted in yet.We'll show matches here as learners join.",
    );
    expect(screen.queryByTestId("partner-hero")).toBeNull();
    expectNoSeedPeople();
    const text = document.body.textContent.toLowerCase();
    expect(text).not.toContain("coming soon");
    expect(text).not.toContain("on this device");
  });

  test("error: Retry refetches the partnership", async () => {
    serve({
      "/api/community/partner": fail(),
      "/api/community/partner/preferences": ok(savedPrefs),
      "/api/community/partner/candidates": ok({ optedIn: true, items: [] }),
    });
    at("/app/partners", <PartnersScreen />);
    expect(await screen.findByTestId("partners-load-error")).toBeInTheDocument();
    expectNoSeedPeople();
    routes["/api/community/partner"] = ok(noPartner);
    fireEvent.click(screen.getByTestId("partners-retry"));
    expect(await screen.findByTestId("accountability-wizard-done")).toBeInTheDocument();
    expect(mockGet.mock.calls.filter(([p]) => p === "/api/community/partner")).toHaveLength(2);
  });

  test("matches error: Retry refetches the candidate list", async () => {
    let calls = 0;
    serve({
      "/api/community/partner": ok(noPartner),
      "/api/community/partner/preferences": ok(savedPrefs),
      "/api/community/partner/candidates": () => {
        calls += 1;
        return calls === 1 ? Promise.reject(new Error("boom")) : Promise.resolve({ optedIn: true, examName: "UPSC CSE", items: [] });
      },
    });
    at("/app/partners", <PartnersScreen />);
    fireEvent.click(await screen.findByTestId("partner-matches-retry"));
    expect(await screen.findByTestId("partner-matches-empty")).toBeInTheDocument();
    expect(calls).toBe(2);
  });

  test("with a match: lists only the allowed details and invites through the existing route", async () => {
    const id = "22222222-2222-4222-8222-222222222222";
    serve({
      "/api/community/partner": ok(noPartner),
      "/api/community/partner/preferences": ok(savedPrefs),
      "/api/community/partner/candidates": ok({
        optedIn: true, exam: "upsc-cse", examName: "UPSC CSE",
        items: [{ id, name: "Ritu", exam: "UPSC CSE", stage: "Revision", checkin: "Evening", language: "Hindi", invited: false }],
      }),
    });
    at("/app/partners", <PartnersScreen />);
    const match = await screen.findByTestId("partner-match");
    expect(match).toHaveTextContent("Ritu");
    expect(match).toHaveTextContent("UPSC CSE · Revision · Evening check-in · Hindi");
    expectNoSeedPeople();
    fireEvent.click(screen.getByTestId(`invite-${id}`));
    await waitFor(() => expect(mockPost).toHaveBeenCalledWith("/api/community/partner/invite", { candidate_id: id }));
  });

  test("an incoming invite can be accepted through the existing respond route", async () => {
    serve({
      "/api/community/partner": ok({ ...noPartner, incoming: [{ id: "r1", from: { id: "x", name: "Ritu", exam: "UPSC" }, at: "2026-12-23" }] }),
      "/api/community/partner/preferences": ok(savedPrefs),
      "/api/community/partner/candidates": ok({ optedIn: true, items: [] }),
    });
    at("/app/partners", <PartnersScreen />);
    fireEvent.click(await screen.findByTestId("accept-r1"));
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith("/api/community/partner/requests/r1/respond", { action: "accept" }),
    );
  });

  test("with a partner: shows the partner from the API, never a sample one", async () => {
    serve({
      "/api/community/partner": ok({ ...noPartner, partner: { id: "p", name: "Ritu", exam: "UPSC" }, partnership: { id: "pair", created_at: "2026-12-01T00:00:00Z" } }),
    });
    at("/app/partners", <PartnersScreen />);
    expect(await screen.findByTestId("partner-hero")).toHaveTextContent("Ritu");
    expect(screen.getByTestId("partner-checkins-empty")).toBeInTheDocument();
    expectNoSeedPeople();
  });
});

// ── Wizard ──────────────────────────────────────────────────────────────────

describe("Accountability wizard", () => {
  test("first visit prefills ?exam=, saves to the server, and refreshes matches", async () => {
    serve({
      "/api/community/partner": ok(noPartner),
      "/api/community/partner/preferences": ok({ preferences: null }),
      "/api/community/partner/candidates": ok({ optedIn: false, items: [] }),
    });
    mockPut.mockResolvedValue(savedPrefs);
    at("/app/partners?exam=upsc-cse", <PartnersScreen />);
    const exam = await screen.findByTestId("wizard-exam");
    expect(exam.value).toBe("upsc-cse");
    expect(await screen.findByTestId("partner-matches-off")).toBeInTheDocument();
    fireEvent.change(screen.getByTestId("wizard-stage"), { target: { value: "Revision" } });
    fireEvent.change(screen.getByTestId("wizard-language"), { target: { value: "English" } });
    fireEvent.click(screen.getByTestId("accountability-wizard-submit"));
    await waitFor(() =>
      expect(mockPut).toHaveBeenCalledWith("/api/community/partner/preferences", {
        exam: "upsc-cse", stage: "Revision", checkin: null, style: null, availability: null, language: "English", opted_in: true,
      }),
    );
    expect(await screen.findByTestId("accountability-wizard-done")).toHaveTextContent("UPSC CSE");
    await waitFor(() => expect(mockGet.mock.calls.filter(([p]) => p === "/api/community/partner/candidates")).toHaveLength(2));
    expect(window.localStorage.getItem("cc.accountability.prefs")).toBeNull();
  });

  test("opting out saves opted_in=false", async () => {
    serve({
      "/api/community/partner": ok(noPartner),
      "/api/community/partner/preferences": ok(savedPrefs),
      "/api/community/partner/candidates": ok({ optedIn: true, items: [] }),
    });
    mockPut.mockResolvedValue({ preferences: { ...savedPrefs.preferences, optedIn: false } });
    at("/app/partners", <PartnersScreen />);
    fireEvent.click(await screen.findByTestId("accountability-wizard-toggle"));
    await waitFor(() =>
      expect(mockPut).toHaveBeenCalledWith("/api/community/partner/preferences", expect.objectContaining({ opted_in: false })),
    );
    expect(await screen.findByText("Partner matching is off")).toBeInTheDocument();
  });

  test("a failed load says so and Retry refetches", async () => {
    let calls = 0;
    serve({
      "/api/community/partner": ok(noPartner),
      "/api/community/partner/preferences": () => {
        calls += 1;
        return calls === 1 ? Promise.reject(new Error("boom")) : Promise.resolve({ preferences: null });
      },
      "/api/community/partner/candidates": ok({ optedIn: false, items: [] }),
    });
    at("/app/partners", <PartnersScreen />);
    fireEvent.click(await screen.findByTestId("accountability-wizard-retry"));
    expect(await screen.findByTestId("accountability-wizard")).toBeInTheDocument();
    expect(calls).toBe(2);
  });
});

// ── Mentors ─────────────────────────────────────────────────────────────────

describe("Mentors", () => {
  test("no mentors: 'Mentors are joining soon' with the Become a mentor link", async () => {
    serve({ "/api/community/mentors": ok({ items: [] }), "/api/community/mentor-sessions": ok({ items: [] }) });
    at("/app/mentors", <MentorsScreen />);
    const empty = await screen.findByTestId("mentors-empty");
    expect(empty).toHaveTextContent("Mentors are joining soon.");
    expect(screen.getByTestId("mentors-empty-become-link").getAttribute("href")).toBe("/sell?type=mentor_lecture");
    expectNoSeedPeople();
  });

  test("error: no sample mentors", async () => {
    serve({ "/api/community/mentors": fail(), "/api/community/mentor-sessions": fail() });
    at("/app/mentors", <MentorsScreen />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Could not load mentors");
    expectNoSeedPeople();
  });

  test("'You as mentor' shows no sample earnings", async () => {
    serve({ "/api/community/mentors": ok({ items: [] }), "/api/community/mentor-earnings": fail() });
    at("/app/mentors", <MentorsScreen />);
    fireEvent.click(await screen.findByText("You as mentor"));
    const earnings = await screen.findByTestId("mentor-earnings");
    expect(earnings).toHaveTextContent("₹0");
    expect(earnings.textContent).not.toContain("43,050");
    expect(earnings.textContent).not.toContain("PAY-2026");
  });
});

// ── Groups ──────────────────────────────────────────────────────────────────

test("a group shows its founder's display name from the API, not an id", async () => {
  serve({
    "/api/community/groups": ok({
      items: [{ id: "g1", name: "Polity sprint", exam: "UPSC CSE", visibility: "open", status: "active", members: 1, capacity: 50, founder: "f-uuid", founderName: "Meera" }],
    }),
  });
  at("/app/groups?group=g1", <StudyGroupsScreen />);
  expect(await screen.findByText(/founded by Meera/)).toBeInTheDocument();
  expect(document.body.textContent).not.toContain("f-uuid");
  expectNoSeedPeople();
});
