import React from "react";
import { render, screen, within } from "@testing-library/react";

import { api } from "../../lib/api";
import PaperCompositionCard, { rankedTopicRows } from "./PaperCompositionCard";

jest.mock("../../lib/api", () => ({ api: { get: jest.fn() } }));

// A microtopic-tagged paper: the nine GS-I papers look like this.
const MICROTOPIC_PAPER = {
  paper_id: "p-gs1-2025",
  found: true,
  verified_only: true,
  tag_level: "microtopic",
  total_questions: 100,
  tagged_questions: 100,
  untagged_questions: 0,
  multi_tagged_questions: 0,
  groups: [
    {
      topic_id: "t-polity",
      topic_name: "Polity",
      questions: 24,
      children: [
        { topic_id: "m-fr", topic_name: "Fundamental Rights", questions: 14 },
        { topic_id: "m-parl", topic_name: "Parliament", questions: 10 },
      ],
    },
    {
      topic_id: "t-eco",
      topic_name: "Economy",
      questions: 18,
      children: [{ topic_id: "m-fiscal", topic_name: "Fiscal policy", questions: 18 }],
    },
  ],
};

// 2025 CSAT: eighty tags, every one a TOP-LEVEL topic. Same shape on screen,
// different meaning — which is why the card has to say which it is showing.
const TOPIC_PAPER = {
  paper_id: "p-csat-2025",
  found: true,
  verified_only: true,
  tag_level: "topic",
  total_questions: 80,
  tagged_questions: 80,
  untagged_questions: 0,
  multi_tagged_questions: 0,
  groups: [
    { topic_id: "t-compre", topic_name: "Comprehension", questions: 45, children: [] },
    { topic_id: "t-reason", topic_name: "Reasoning", questions: 35, children: [] },
  ],
};

const UNTAGGED_PAPER = {
  paper_id: "p-mains-2024",
  found: true,
  verified_only: true,
  tag_level: null,
  total_questions: 20,
  tagged_questions: 0,
  untagged_questions: 20,
  multi_tagged_questions: 0,
  groups: [],
};

beforeEach(() => api.get.mockReset());

function mount(body, props = {}) {
  api.get.mockResolvedValue(body);
  return render(<PaperCompositionCard paperId={body.paper_id} {...props} />);
}

describe("no internal state reaches the reader", () => {
  it("shows no tagging coverage, tag role or topic-tree explanation", async () => {
    mount(MICROTOPIC_PAPER);
    const card = await screen.findByTestId("paper-composition-card");
    expect(screen.queryByTestId("paper-composition-tag-level")).toBeNull();
    expect(screen.queryByTestId("paper-composition-counts")).toBeNull();
    const text = card.textContent;
    expect(text).not.toMatch(/untagged/i);
    expect(text).not.toMatch(/primary tag/i);
    expect(text).not.toMatch(/microtopic/i);
    expect(text).not.toMatch(/parent topic/i);
    expect(text).not.toMatch(/verified/i);
  });

  it("says nothing at all when the breakdown covers the whole paper", async () => {
    mount(MICROTOPIC_PAPER);
    await screen.findByTestId("paper-composition-card");
    expect(screen.queryByTestId("paper-composition-basis")).toBeNull();
  });

  it("states what a partial breakdown is based on, once, and nothing more", async () => {
    mount({ ...MICROTOPIC_PAPER, tagged_questions: 90, untagged_questions: 10 });
    const basis = await screen.findByTestId("paper-composition-basis");
    expect(basis).toHaveTextContent("Based on 90 of 100 questions.");
    // Not what is missing, not why.
    expect(basis).not.toHaveTextContent(/untagged/i);
    expect(basis).not.toHaveTextContent(/missing|pending|tag/i);
  });
});

describe("ranked topic list", () => {
  it("lists each topic with its name, question count and share of the paper", async () => {
    mount(MICROTOPIC_PAPER);
    const polity = await screen.findByTestId("paper-composition-row-t-polity");
    expect(polity).toHaveTextContent("Polity");
    expect(polity).toHaveTextContent("24 questions · 24%");
    expect(screen.getByTestId("paper-composition-row-t-eco")).toHaveTextContent(
      "18 questions · 18%"
    );
  });

  it("ranks topics by question count, largest first", async () => {
    mount({
      ...TOPIC_PAPER,
      groups: [...TOPIC_PAPER.groups].reverse(),
    });
    const chart = await screen.findByTestId("paper-composition-chart");
    const names = within(chart)
      .getAllByRole("listitem")
      .map((li) => li.textContent);
    expect(names[0]).toMatch(/^Comprehension/);
    expect(names[1]).toMatch(/^Reasoning/);
  });

  it("shows topics only — no microtopic rows and nothing to expand", async () => {
    mount(MICROTOPIC_PAPER);
    const card = await screen.findByTestId("paper-composition-card");
    expect(within(card).queryByText(/Fundamental Rights/)).toBeNull();
    expect(screen.queryByTestId("paper-composition-toggle-all")).toBeNull();
    expect(screen.queryByTestId("paper-composition-expand-t-polity")).toBeNull();
  });

  it("keeps the top ten and folds the rest into one Other topics row", async () => {
    const groups = Array.from({ length: 13 }, (_, i) => ({
      topic_id: `t-${i}`,
      topic_name: `Topic ${String(i).padStart(2, "0")}`,
      questions: 20 - i,
      children: [],
    }));
    const total = groups.reduce((n, g) => n + g.questions, 0);
    mount({ ...TOPIC_PAPER, total_questions: total, tagged_questions: total, groups });

    const chart = await screen.findByTestId("paper-composition-chart");
    expect(within(chart).getAllByRole("listitem")).toHaveLength(11);
    expect(screen.getByTestId("paper-composition-row-t-9")).toBeInTheDocument();
    expect(screen.queryByTestId("paper-composition-row-t-10")).toBeNull();

    // The three smallest topics: 10 + 9 + 8 questions.
    const other = screen.getByTestId("paper-composition-other");
    expect(other).toHaveTextContent("Other topics (3)");
    expect(other).toHaveTextContent("27 questions");
    expect(screen.getAllByTestId("paper-composition-other")).toHaveLength(1);
  });

  it("adds no Other row for ten topics or fewer", async () => {
    mount(TOPIC_PAPER);
    await screen.findByTestId("paper-composition-card");
    expect(screen.queryByTestId("paper-composition-other")).toBeNull();
  });

  it("takes the share against the whole paper, not just the part with a breakdown", () => {
    const rows = rankedTopicRows([{ topic_id: "a", topic_name: "A", questions: 45 }], 90);
    expect(rows[0].percent).toBe(50);
    // No paper total: fall back to the listed questions.
    expect(rankedTopicRows([{ topic_id: "a", topic_name: "A", questions: 45 }], 0)[0].percent).toBe(
      100
    );
  });
});

describe("bars, not a pie", () => {
  it("draws one horizontal bar per row and no chart library output", async () => {
    mount(MICROTOPIC_PAPER);
    const chart = await screen.findByTestId("paper-composition-chart");
    expect(chart.querySelectorAll("li")).toHaveLength(2);
    expect(chart.querySelector("svg")).toBeNull();
  });
});

describe("empty states", () => {
  it("renders the empty state for a paper with no tags", async () => {
    mount(UNTAGGED_PAPER, { paperLabel: "2024 · Mains · GS-1" });
    const empty = await screen.findByTestId("paper-composition-empty");
    expect(empty).toHaveTextContent(/no topic breakdown is available/i);
    expect(empty).toHaveTextContent("2024 · Mains · GS-1");
    expect(empty.textContent).not.toMatch(/tag/i);
    expect(screen.queryByTestId("paper-composition-chart")).toBeNull();
  });

  it("renders nothing without a paper id", () => {
    const { container } = render(<PaperCompositionCard />);
    expect(container).toBeEmptyDOMElement();
    expect(api.get).not.toHaveBeenCalled();
  });

  it("surfaces a read failure instead of an empty chart", async () => {
    api.get.mockRejectedValue(new Error("boom"));
    render(<PaperCompositionCard paperId="p-1" />);
    expect(await screen.findByTestId("paper-composition-error")).toHaveTextContent(
      "boom"
    );
  });
});
