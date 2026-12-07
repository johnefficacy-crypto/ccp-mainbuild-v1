// SYL-1 (L5): the roadmap's Schedule link opens Arrange filtered to one topic
// via `?tab=arrange&topic_id=<id>`.
import React from "react";
import { act, fireEvent, render, screen } from "@testing-library/react";

const mockGet = jest.fn();

jest.mock("../../lib/api", () => ({
  __esModule: true,
  api: {
    get: (...args) => mockGet(...args),
    put: jest.fn(() => Promise.resolve({})),
    post: jest.fn(() => Promise.resolve({})),
    del: jest.fn(() => Promise.resolve({})),
  },
}));

jest.mock("../../features/study/components/PlanChangeLogCard", () => () => null);
jest.mock("../../features/study/components/PlanByTopic", () => () => null);
jest.mock("../../features/study/components/ExamCycleTimeline", () => () => null);
jest.mock("../../lib/hooks/useApiAction", () => ({
  __esModule: true,
  default: () => ({ run: jest.fn() }),
}));
// The board itself is covered by PlannerBoard.test.jsx; here only the props.
jest.mock("../../features/study/components/planner-board/PlannerBoard", () => {
  // eslint-disable-next-line global-require
  const PropTypes = require("prop-types");
  function MockBoard({ topicId, onClearTopic }) {
    return (
      <div data-testid="mock-board" data-topic-id={topicId || ""}>
        <button type="button" onClick={onClearTopic}>
          clear
        </button>
      </div>
    );
  }
  MockBoard.propTypes = { topicId: PropTypes.string, onClearTopic: PropTypes.func };
  return { __esModule: true, default: MockBoard };
});

// eslint-disable-next-line import/first
import StudyPlan from "../StudyPlan";

beforeEach(() => {
  mockGet.mockReset();
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/plan") return Promise.resolve({ plan: null, tasks: [] });
    if (path === "/api/study/exams") return Promise.resolve({ items: [] });
    if (path === "/api/study/tracked-exams") return Promise.resolve({ items: [] });
    if (path === "/api/study/target-exam") return Promise.resolve({ selected_exam: null });
    return Promise.resolve({});
  });
});

afterEach(() => {
  window.history.replaceState({}, "", "/");
});

test("?tab=arrange&topic_id opens Arrange filtered to that topic", async () => {
  window.history.replaceState({}, "", "/app/study/plan?tab=arrange&topic_id=topic-42");
  await act(async () => {
    render(<StudyPlan />);
  });
  const board = await screen.findByTestId("mock-board");
  expect(board.getAttribute("data-topic-id")).toBe("topic-42");
  // Clearing the filter keeps Arrange open with every block.
  fireEvent.click(screen.getByRole("button", { name: "clear" }));
  expect(screen.getByTestId("mock-board").getAttribute("data-topic-id")).toBe("");
});

test("without the link the plan page opens on This week", async () => {
  await act(async () => {
    render(<StudyPlan />);
  });
  expect(screen.queryByTestId("mock-board")).toBeNull();
});
