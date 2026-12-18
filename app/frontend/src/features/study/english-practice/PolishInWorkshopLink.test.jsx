import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route, useLocation } from "react-router-dom";

import PolishInWorkshopLink, { WORKSHOP_MAX_WORDS } from "./PolishInWorkshopLink";

const mockLaunch = jest.fn();
jest.mock("./useEnglishPracticeSession", () => ({
  __esModule: true,
  default: () => ({ launchLearnerText: mockLaunch }),
}));

// Echoes where the link landed, so the test can inspect the URL and state.
function Landing() {
  const loc = useLocation();
  return (
    <div data-testid="landing">
      <span data-testid="landing-url">{`${loc.pathname}${loc.search}${loc.hash}`}</span>
      <span data-testid="landing-prefill">{loc.state?.prefill?.text || ""}</span>
    </div>
  );
}

function renderLink(text) {
  return render(
    <MemoryRouter initialEntries={["/app/study/essay/spine"]}>
      <Routes>
        <Route path="/app/study/essay/spine" element={<PolishInWorkshopLink text={text} />} />
        <Route path="/app/study/practice/english/:sessionId" element={<Landing />} />
      </Routes>
    </MemoryRouter>,
  );
}

const BLOCK = "Cities must plan for heat. Trees and cool roofs lower street temperatures cheaply.";

beforeEach(() => mockLaunch.mockReset());

test("is visible with an accessible label and launches the learner-text session", async () => {
  mockLaunch.mockResolvedValue({ session_id: "S9", practice_route: "/app/study/practice/english/S9" });
  renderLink(BLOCK);
  const btn = screen.getByRole("button", { name: "Polish this block in Sentence Workshop" });
  expect(btn).toHaveTextContent("Polish in Sentence Workshop");
  fireEvent.click(btn);
  await screen.findByTestId("landing");
  expect(mockLaunch).toHaveBeenCalledWith("sentence_construction");
  // Prefill travels in router state…
  expect(screen.getByTestId("landing-prefill")).toHaveTextContent(BLOCK);
  // …and never in the URL.
  const url = screen.getByTestId("landing-url").textContent;
  expect(url).toBe("/app/study/practice/english/S9");
  expect(url).not.toContain("Cities");
});

test("the launch request never carries the block text", async () => {
  mockLaunch.mockResolvedValue({ practice_route: "/app/study/practice/english/S9" });
  renderLink(BLOCK);
  fireEvent.click(screen.getByTestId("polish-in-workshop"));
  await screen.findByTestId("landing");
  expect(JSON.stringify(mockLaunch.mock.calls)).not.toContain("Cities");
});

test("is keyboard operable: a native button reachable by Tab", () => {
  renderLink(BLOCK);
  const btn = screen.getByTestId("polish-in-workshop");
  expect(btn.tagName).toBe("BUTTON");
  btn.focus();
  expect(btn).toHaveFocus();
});

test("over 80 words: explains the limit, offers no launch, never truncates", () => {
  const long = Array.from({ length: WORKSHOP_MAX_WORDS + 1 }, (_, i) => `w${i}`).join(" ");
  renderLink(long);
  expect(screen.queryByTestId("polish-in-workshop")).not.toBeInTheDocument();
  expect(screen.getByTestId("polish-in-workshop-too-long")).toHaveTextContent(
    `Sentence Workshop takes up to 80 words; this block has 81.`,
  );
  expect(mockLaunch).not.toHaveBeenCalled();
});

test("exactly 80 words still launches", () => {
  const eighty = Array.from({ length: WORKSHOP_MAX_WORDS }, (_, i) => `w${i}`).join(" ");
  renderLink(eighty);
  expect(screen.getByTestId("polish-in-workshop")).toBeInTheDocument();
});

test("409 no_learner_text_prompt: calm unavailable note, no navigation", async () => {
  const err = new Error("no_learner_text_prompt");
  err.status = 409;
  err.detail = "no_learner_text_prompt";
  mockLaunch.mockRejectedValue(err);
  renderLink(BLOCK);
  fireEvent.click(screen.getByTestId("polish-in-workshop"));
  expect(await screen.findByTestId("polish-in-workshop-unavailable")).toHaveTextContent(
    "Sentence Workshop is not open yet.",
  );
  expect(screen.queryByTestId("landing")).not.toBeInTheDocument();
});

test("other failure: error with retry", async () => {
  mockLaunch.mockRejectedValueOnce(Object.assign(new Error("boom"), { status: 500 }));
  mockLaunch.mockResolvedValueOnce({ practice_route: "/app/study/practice/english/S2" });
  renderLink(BLOCK);
  fireEvent.click(screen.getByTestId("polish-in-workshop"));
  await screen.findByTestId("polish-in-workshop-error");
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  await waitFor(() => expect(screen.getByTestId("landing")).toBeInTheDocument());
});

test("renders nothing for an empty block", () => {
  const { container } = renderLink("   ");
  expect(container).toBeEmptyDOMElement();
});
