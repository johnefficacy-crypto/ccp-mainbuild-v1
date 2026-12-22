import React from "react";
import { render, screen, fireEvent, within } from "@testing-library/react";
import ToastProvider from "../../shared/ui/ToastProvider";

jest.mock("react-router-dom", () => ({
  useNavigate: () => jest.fn(),
  useSearchParams: () => [new URLSearchParams()],
}));
jest.mock("../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
const { api } = require("../../lib/api");
const PyqExplorerSection = require("./PyqExplorerSection").default;

const PAPER_ID = "44444444-4444-4444-4444-444444444444";

// One verified question row; `topics` is a list of {id, name} pairs exactly as
// the /pyqs endpoint returns them.
const questionRow = (overrides = {}) => ({
  id: "q1",
  paper_id: PAPER_ID,
  paper_year: 2024,
  subject_name: "General Studies I",
  question_text: "A question",
  options: [],
  ...overrides,
});

const payloadWith = (overrides) => ({ exam_id: "e1", total: 1, items: [questionRow(overrides)] });

const renderExplorer = () =>
  render(
    <ToastProvider>
      <PyqExplorerSection examSlug="upsc-cse" />
    </ToastProvider>
  );

// The question cards live inside the collapsible Browse section.
async function openBrowseAndGetCard() {
  renderExplorer();
  fireEvent.click(await screen.findByTestId("pyq-browse-toggle"));
  return within(await screen.findByTestId("pyq-question-card"));
}

beforeEach(() => {
  api.get.mockReset();
  api.post.mockReset();
});

test("renders exactly one topic pill for a question with a single topic tag", async () => {
  api.get.mockResolvedValue(payloadWith({ topics: [{ id: "t1", name: "Ancient India" }] }));
  const card = await openBrowseAndGetCard();

  const pills = card.getAllByTestId("pyq-topic-pill");
  expect(pills).toHaveLength(1);
  expect(pills[0]).toHaveTextContent("Ancient India");
  // Topic uses pill-amber so it is visually distinct from the pill-sage subject.
  expect(pills[0]).toHaveClass("pill-amber");
  expect(card.getByText("General Studies I")).toHaveClass("pill-sage");
});

test("renders no topic pill when the question has zero topics", async () => {
  api.get.mockResolvedValue(payloadWith({ topics: [] }));
  const card = await openBrowseAndGetCard();

  expect(card.queryAllByTestId("pyq-topic-pill")).toHaveLength(0);
  // Card itself still renders normally.
  expect(card.getByText("A question")).toBeInTheDocument();
});

test("renders no topic pill and does not crash when the topics field is missing entirely", async () => {
  api.get.mockResolvedValue(payloadWith({})); // no topics key
  const card = await openBrowseAndGetCard();

  expect(card.queryAllByTestId("pyq-topic-pill")).toHaveLength(0);
});

test("renders one pill per pair for a multi-topic question", async () => {
  api.get.mockResolvedValue(
    payloadWith({
      topics: [
        { id: "t1", name: "Ancient India" },
        { id: "t2", name: "Medieval India" },
      ],
    })
  );
  const card = await openBrowseAndGetCard();

  const pills = card.getAllByTestId("pyq-topic-pill");
  expect(pills.map((p) => p.textContent)).toEqual(["Ancient India", "Medieval India"]);
});

test("skips an incomplete pair instead of rendering 'undefined'", async () => {
  api.get.mockResolvedValue(
    payloadWith({
      topics: [{ id: "t1", name: "Only One" }, { id: "t2" }, { name: "No id" }],
    })
  );
  const card = await openBrowseAndGetCard();

  const pills = card.getAllByTestId("pyq-topic-pill");
  expect(pills).toHaveLength(1);
  expect(pills[0]).toHaveTextContent("Only One");
  expect(card.queryByText(/undefined/i)).toBeNull();
});

test("never renders an 'Unknown' difficulty pill", async () => {
  api.get.mockResolvedValue(payloadWith({ difficulty: "unknown" }));
  const card = await openBrowseAndGetCard();
  expect(card.queryByText(/unknown/i)).toBeNull();
});
