import React from "react";
import { MemoryRouter } from "react-router-dom";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import CommunityScreen from "./CommunityScreen";
import StudyGroupsScreen from "./StudyGroupsScreen";

// COMM-1 — learners create channels and study groups; owners get Edit and
// Archive; everyone else gets Report.

const mockGet = jest.fn();
const mockPost = jest.fn();
const mockPatch = jest.fn();
let mockUser = { id: "u1", is_anonymous: false };

jest.mock("../../lib/api", () => ({
  api: {
    get: (...a) => mockGet(...a),
    post: (...a) => mockPost(...a),
    patch: (...a) => mockPatch(...a),
  },
}));
jest.mock("../../lib/authContext", () => ({ useAuth: () => ({ user: mockUser, isAdmin: false }) }));
// env.js throws without REACT_APP_BACKEND_URL, which the CI test step does not set.
jest.mock("../../shared/config/env", () => ({ ENABLE_DEMO_DATA: false }));
jest.mock("../../shared/ui/core", () => ({
  useToast: () => ({ success: jest.fn(), error: jest.fn() }),
}));
jest.mock("../../shared/hooks/useExamOptions", () => () => [{ value: "upsc-cse", label: "UPSC CSE" }]);

function coded(code, message = "server text") {
  return Object.assign(new Error(message), { code, status: 409 });
}

const channel = (over = {}) => ({
  id: "c1", name: "Prelims prep", slug: "prelims-prep", purpose: "Daily practice.", description: "Daily practice.",
  status: "active", isOwner: false, lockedAdminWrite: false, unread: 0, members: 0, ...over,
});
const space = (channels) => ({ id: "s1", name: "UPSC", slug: "upsc", members: 0, online: 0, channels });
const group = (over = {}) => ({
  id: "g1", name: "Polity sprint", description: "Two chapters a day.", exam: "UPSC CSE", visibility: "open",
  status: "active", members: 1, capacity: 50, isMine: false, isOwner: false, ...over,
});

let spaces;
let groups;

beforeEach(() => {
  mockUser = { id: "u1", is_anonymous: false };
  spaces = [space([channel()])];
  groups = [group()];
  mockGet.mockReset().mockImplementation((path) => {
    if (path === "/api/community/spaces") return Promise.resolve({ spaces });
    if (path === "/api/community/groups") return Promise.resolve({ items: groups });
    return Promise.resolve({ items: [] });
  });
  mockPost.mockReset().mockResolvedValue({});
  mockPatch.mockReset().mockResolvedValue({});
  window.confirm = jest.fn(() => true);
});

function renderCommunity() {
  return render(
    <MemoryRouter initialEntries={["/app/community/s1/c1"]}>
      <CommunityScreen />
    </MemoryRouter>,
  );
}

function renderGroups(url = "/app/groups") {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <StudyGroupsScreen />
    </MemoryRouter>,
  );
}

describe("channels", () => {
  test("a learner creates a channel from the rail", async () => {
    mockPost.mockResolvedValue({ channel: channel({ id: "c2", name: "Essay club", isOwner: true }) });
    renderCommunity();
    fireEvent.click(await screen.findByTestId("new-channel-btn"));
    fireEvent.change(screen.getByTestId("new-channel-name"), { target: { value: "  Essay club " } });
    fireEvent.change(screen.getByTestId("new-channel-description"), { target: { value: "Weekly essays." } });
    fireEvent.click(screen.getByTestId("new-channel-submit"));
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith("/api/community/spaces/s1/channels", {
        name: "Essay club",
        description: "Weekly essays.",
      }),
    );
    await waitFor(() => expect(screen.queryByTestId("new-channel-drawer")).toBeNull());
  });

  test.each([
    ["name_taken", "That name is already in use. Pick a different name for your channel."],
    ["rate_limited", "You've reached the limit of 3 new channels in 7 days. Try again in a few days."],
    ["invalid_name", "Names must be 3 to 60 characters long."],
    ["anonymous_not_allowed", "Create an account to start a channel. Guest sessions can't create one."],
  ])("a %s refusal is shown in plain words and keeps the form open", async (code, copy) => {
    mockPost.mockRejectedValue(coded(code));
    renderCommunity();
    fireEvent.click(await screen.findByTestId("new-channel-btn"));
    fireEvent.change(screen.getByTestId("new-channel-name"), { target: { value: "Essay club" } });
    fireEvent.click(screen.getByTestId("new-channel-submit"));
    expect((await screen.findByTestId("new-channel-error")).textContent).toBe(copy);
    expect(screen.getByTestId("new-channel-drawer")).toBeTruthy();
  });

  test("a name that is too short never reaches the server", async () => {
    renderCommunity();
    fireEvent.click(await screen.findByTestId("new-channel-btn"));
    fireEvent.change(screen.getByTestId("new-channel-name"), { target: { value: "ab" } });
    fireEvent.click(screen.getByTestId("new-channel-submit"));
    expect(screen.getByTestId("new-channel-error").textContent).toBe("Names must be 3 to 60 characters long.");
    expect(mockPost).not.toHaveBeenCalled();
  });

  test("a guest session is not offered channel creation or reporting", async () => {
    mockUser = { id: "anon", is_anonymous: true };
    renderCommunity();
    await screen.findByTestId("channel-c1");
    expect(screen.queryByTestId("new-channel-btn")).toBeNull();
    expect(screen.queryByTestId("channel-report")).toBeNull();
  });

  test("only the owner sees Edit and Archive; others see Report", async () => {
    renderCommunity();
    expect(await screen.findByTestId("channel-report")).toBeTruthy();
    expect(screen.queryByTestId("channel-edit-btn")).toBeNull();
    expect(screen.queryByTestId("channel-archive-btn")).toBeNull();
  });

  test("the owner edits and archives their channel", async () => {
    spaces = [space([channel({ isOwner: true })])];
    renderCommunity();
    fireEvent.click(await screen.findByTestId("channel-edit-btn"));
    expect(screen.queryByTestId("channel-report")).toBeNull();
    expect(screen.getByTestId("new-channel-name").value).toBe("Prelims prep");
    fireEvent.change(screen.getByTestId("new-channel-name"), { target: { value: "Prelims practice" } });
    fireEvent.click(screen.getByTestId("new-channel-submit"));
    await waitFor(() =>
      expect(mockPatch).toHaveBeenCalledWith("/api/community/channels/c1", {
        name: "Prelims practice",
        description: "Daily practice.",
      }),
    );
    fireEvent.click(screen.getByTestId("channel-archive-btn"));
    await waitFor(() => expect(mockPatch).toHaveBeenCalledWith("/api/community/channels/c1", { archive: true }));
    expect(window.confirm).toHaveBeenCalled();
  });

  test("a space with no channels yet still offers the first one", async () => {
    spaces = [space([])];
    renderCommunity();
    expect(await screen.findByText("No channels here yet.")).toBeTruthy();
    expect(screen.getByTestId("new-channel-btn")).toBeTruthy();
    fireEvent.click(screen.getByTestId("space-chip-s1"));
    expect(screen.getByText("No channels here yet.")).toBeTruthy();
  });

  test("reporting a channel files it with the moderation queue", async () => {
    renderCommunity();
    fireEvent.click(await screen.findByTestId("channel-report"));
    fireEvent.change(screen.getByTestId("channel-report-reason"), { target: { value: "Spam links" } });
    fireEvent.click(screen.getByTestId("channel-report-submit"));
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith("/api/moderation/report", {
        entity_type: "community_channel",
        entity_id: "c1",
        reason: "Spam links",
      }),
    );
  });
});

describe("study groups", () => {
  test("Create a group opens the form, submits every field, then goes to the new group", async () => {
    const created = group({ id: "g2", name: "Early risers", isMine: true, isOwner: true, visibility: "invite-only" });
    mockPost.mockImplementation(() => {
      groups = [group(), created];
      return Promise.resolve({ group: created });
    });
    renderGroups();
    fireEvent.click(await screen.findByTestId("create-group-btn"));
    fireEvent.change(screen.getByTestId("group-form-name"), { target: { value: "Early risers" } });
    fireEvent.change(screen.getByTestId("group-form-description"), { target: { value: "5am starts." } });
    fireEvent.change(screen.getByTestId("group-form-exam"), { target: { value: "upsc-cse" } });
    fireEvent.change(screen.getByTestId("group-form-visibility"), { target: { value: "invite" } });
    fireEvent.change(screen.getByTestId("group-form-max-members"), { target: { value: "120" } });
    fireEvent.click(screen.getByTestId("group-form-submit"));
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith("/api/community/groups", {
        name: "Early risers",
        description: "5am starts.",
        exam: "upsc-cse",
        visibility: "invite",
        max_members: 120,
      }),
    );
    expect(await screen.findByTestId("group-detail-g2")).toBeTruthy();
    expect(screen.queryByTestId("group-form")).toBeNull();
    // Its owner gets the owner controls, and a link to share an invite-link group.
    expect(screen.getByTestId("group-edit-btn")).toBeTruthy();
    expect(screen.getByTestId("group-archive-btn")).toBeTruthy();
    expect(screen.getByTestId("group-copy-link-btn")).toBeTruthy();
  });

  test("the form defaults to a public group of 50 with no exam", async () => {
    renderGroups();
    fireEvent.click(await screen.findByTestId("create-group-btn"));
    fireEvent.change(screen.getByTestId("group-form-name"), { target: { value: "Plain group" } });
    fireEvent.click(screen.getByTestId("group-form-submit"));
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith("/api/community/groups", {
        name: "Plain group", description: "", exam: null, visibility: "public", max_members: 50,
      }),
    );
  });

  test.each([
    ["rate_limited", "You've reached the limit of 3 new groups in 7 days. Try again in a few days."],
    ["name_taken", "That name is already in use. Pick a different name for your group."],
    ["anonymous_not_allowed", "Create an account to start a group. Guest sessions can't create one."],
  ])("a %s refusal is shown in plain words", async (code, copy) => {
    mockPost.mockRejectedValue(coded(code));
    renderGroups();
    fireEvent.click(await screen.findByTestId("create-group-btn"));
    fireEvent.change(screen.getByTestId("group-form-name"), { target: { value: "Polity sprint" } });
    fireEvent.click(screen.getByTestId("group-form-submit"));
    expect((await screen.findByTestId("group-form-error")).textContent).toBe(copy);
  });

  test("an out-of-range size is caught before the request", async () => {
    renderGroups();
    fireEvent.click(await screen.findByTestId("create-group-btn"));
    fireEvent.change(screen.getByTestId("group-form-name"), { target: { value: "Huge group" } });
    fireEvent.change(screen.getByTestId("group-form-max-members"), { target: { value: "201" } });
    fireEvent.click(screen.getByTestId("group-form-submit"));
    expect(screen.getByTestId("group-form-error").textContent).toBe("A group can have 2 to 200 members.");
    expect(mockPost).not.toHaveBeenCalled();
  });

  test("a non-owner sees Report but no owner controls; a guest sees neither and cannot create", async () => {
    const view = renderGroups();
    expect(await screen.findByTestId("group-report")).toBeTruthy();
    expect(screen.queryByTestId("group-edit-btn")).toBeNull();
    expect(screen.queryByTestId("group-archive-btn")).toBeNull();
    view.unmount();

    mockUser = { id: "anon", is_anonymous: true };
    renderGroups();
    await screen.findByTestId("group-detail-g1");
    expect(screen.queryByTestId("create-group-btn")).toBeNull();
    expect(screen.queryByTestId("group-report")).toBeNull();
  });

  test("the owner edits the name and archives the group", async () => {
    groups = [group({ isMine: true, isOwner: true })];
    renderGroups();
    fireEvent.click(await screen.findByTestId("group-edit-btn"));
    // Editing offers name and description only.
    expect(screen.queryByTestId("group-form-exam")).toBeNull();
    fireEvent.change(screen.getByTestId("group-form-name"), { target: { value: "Polity marathon" } });
    fireEvent.click(screen.getByTestId("group-form-submit"));
    await waitFor(() =>
      expect(mockPatch).toHaveBeenCalledWith("/api/community/groups/g1", {
        name: "Polity marathon",
        description: "Two chapters a day.",
      }),
    );
    fireEvent.click(screen.getByTestId("group-archive-btn"));
    await waitFor(() => expect(mockPatch).toHaveBeenCalledWith("/api/community/groups/g1", { archive: true }));
  });

  test("an invite link opens a group that is not in the browsable list", async () => {
    const invited = group({ id: "g9", name: "Batch of six", visibility: "invite-only" });
    mockGet.mockImplementation((path) => {
      if (path === "/api/community/groups") return Promise.resolve({ items: groups });
      if (path === "/api/community/groups/g9") return Promise.resolve({ group: invited });
      return Promise.resolve({ items: [] });
    });
    renderGroups("/app/groups?group=g9");
    expect(await screen.findByTestId("group-detail-g9")).toBeTruthy();
    expect(screen.getByTestId("join-g9")).toBeTruthy();
  });
});
