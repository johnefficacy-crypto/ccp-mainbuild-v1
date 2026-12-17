import React, { useState } from "react";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";

import PracticeShell from "../PracticeShell";
import { correctAnswerText } from "../CheckBar";
import { mapTokensToOptions, normText, resolveInteraction } from "./interaction";
import { selectionWithin } from "./EvidencePin";

jest.mock("../../../../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
}));
jest.mock("../../../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
jest.mock("../../../../shared/ui/core", () => ({
  useToast: () => ({ success: jest.fn(), error: jest.fn() }),
}));

const { api } = require("../../../../lib/api");

const PASSAGE = "Rivers carve valleys over time. Glaciers move faster in summer.";
const opts = (qid, texts) =>
  texts.map((t, i) => ({ id: `${qid}-o${i}`, option_text: t, display_order: i + 1, source_label: `(${"abcde"[i]})` }));

const Q = {
  token: {
    question_id: "qt",
    question_text: "Spot the error.",
    options: opts("qt", ["He go", "to school", "every day", "No error"]),
    stimuli: [],
    interaction: { kind: "token_select", tokens: ["He go", "to school", "every day"] },
  },
  text: {
    question_id: "qx",
    question_text: "One word for a fear of heights.",
    options: opts("qx", ["Acrophobia", "Hydrophobia"]),
    stimuli: [],
    interaction: { kind: "text_entry", max_len: 20 },
  },
  elim: {
    question_id: "qe",
    question_text: "Which is supported?",
    options: opts("qe", ["Alpha", "Beta", "Gamma"]),
    stimuli: [],
    interaction: { kind: "reasoned_elimination", vocabulary: ["too_broad", "not_supported", "out_of_scope"] },
  },
  pin: {
    question_id: "qp",
    question_text: "What carves valleys?",
    options: opts("qp", ["Rivers", "Glaciers"]),
    stimuli: [{ id: "st-1", stimulus_type: "passage", content_text: PASSAGE, display_order: 1 }],
    stimulus_set_key: "pyq_stimulus:p1",
    interaction: { kind: "evidence_pin", stimulus_id: "st-1" },
  },
};

function attemptOf(...qs) {
  return { attempt_id: "att-5", status: "in_progress", presentation_mode: "learn", questions: qs.map((q) => ({ checked: false, ...q })) };
}

function Tenant({ data }) {
  const [answers, setAnswers] = useState({});
  const [texts, setTexts] = useState({});
  return (
    <PracticeShell
      attempt={data}
      isAnswered={(q) => answers[q.question_id] != null || !!texts[q.question_id]}
      answerFor={(q) => ({ selectedOptionId: answers[q.question_id] || null, textAnswer: texts[q.question_id] || "" })}
      onAnswer={(qid, patch) =>
        "text_answer" in patch
          ? setTexts((t) => ({ ...t, [qid]: patch.text_answer }))
          : setAnswers((a) => ({ ...a, [qid]: patch.selected_option_id }))
      }
      renderQuestion={(q, { primitive, locked }) => (
        <div>
          <p>{q.question_text}</p>
          {primitive || (
            <div data-testid={`mcq-${q.question_id}`}>
              {q.options.map((o) => (
                <button
                  key={o.id}
                  type="button"
                  disabled={locked}
                  aria-pressed={answers[q.question_id] === o.id}
                  onClick={() => setAnswers((a) => ({ ...a, [q.question_id]: o.id }))}
                >
                  {o.option_text}
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    />
  );
}

const KEY_WORDS = ["error_index", "accept", "reasons", "spans", "interaction_reveal"];

beforeEach(() => {
  api.post.mockReset();
  api.post.mockResolvedValue({ accepted: 1, duplicates: 0, rejected: [] });
});

describe("helpers", () => {
  test("normText matches the server's comparison form", () => {
    expect(normText("  Hello,   World!  ")).toBe("hello, world");
    expect(normText('"(Quote)"')).toBe("quote");
  });

  test("token map: by text, with the leftover option as No error", () => {
    const m = mapTokensToOptions(Q.token.interaction.tokens, Q.token.options);
    expect(m).toEqual({ tokenOptionIds: ["qt-o0", "qt-o1", "qt-o2"], noErrorOptionId: "qt-o3" });
  });

  test("token map: by position when texts differ; none when counts don't fit", () => {
    const o = opts("q", ["(a)", "(b)", "(c)", "(d)"]);
    expect(mapTokensToOptions(["x", "y", "z"], o)).toEqual({ tokenOptionIds: ["q-o0", "q-o1", "q-o2"], noErrorOptionId: "q-o3" });
    expect(mapTokensToOptions(["x", "y", "z", "w"], o).noErrorOptionId).toBeNull();
    expect(mapTokensToOptions(["x", "y"], o)).toBeNull();
  });

  test("resolveInteraction fails closed", () => {
    expect(resolveInteraction({ ...Q.token, interaction: undefined })).toBeNull();
    expect(resolveInteraction({ ...Q.token, interaction: { kind: "wordle" } })).toBeNull();
    expect(resolveInteraction({ ...Q.token, interaction: { kind: "token_select", tokens: ["a", "b"] } })).toBeNull();
    expect(resolveInteraction({ ...Q.text, interaction: { kind: "text_entry" } })).toBeNull();
    expect(resolveInteraction({ ...Q.elim, interaction: { kind: "reasoned_elimination", vocabulary: [] } })).toBeNull();
    expect(resolveInteraction({ ...Q.pin, interaction: { kind: "evidence_pin", stimulus_id: "other" } })).toBeNull();
    expect(resolveInteraction(Q.pin).stimulus.id).toBe("st-1");
  });

  test("correctAnswerText names the token or the accepted form", () => {
    expect(correctAnswerText({ interaction_reveal: { kind: "token_select", tokens: ["a", "b"], error_index: 1 } })).toBe("“b”");
    expect(correctAnswerText({ interaction_reveal: { kind: "token_select", tokens: ["a", "b"], error_index: null } })).toBe("No error");
    expect(correctAnswerText({ interaction_reveal: { kind: "text_entry", answer: "Acrophobia" } })).toBe("“Acrophobia”");
  });
});

describe("MCQ fallback (IPL-d)", () => {
  test.each([
    ["no interaction", { ...Q.token, interaction: undefined }],
    ["unknown kind", { ...Q.token, interaction: { kind: "drag_map" } }],
    ["unmappable tokens", { ...Q.token, interaction: { kind: "token_select", tokens: ["a", "b"] } }],
    ["pin naming a missing stimulus", { ...Q.pin, interaction: { kind: "evidence_pin", stimulus_id: "nope" } }],
  ])("%s renders the plain MCQ", (_label, q) => {
    render(<Tenant data={attemptOf(q)} />);
    expect(screen.getByTestId(`mcq-${q.question_id}`)).toBeInTheDocument();
    expect(screen.queryByTestId(`ps-tokens-${q.question_id}`)).toBeNull();
    expect(screen.queryByTestId(`ps-pin-${q.question_id}`)).toBeNull();
  });

  test("without answerFor/onAnswer the shell builds no primitive", () => {
    render(
      <PracticeShell
        attempt={attemptOf(Q.token)}
        isAnswered={() => false}
        renderQuestion={(q, { primitive }) => <div data-testid="body">{primitive ? "primitive" : "mcq"}</div>}
      />,
    );
    expect(screen.getByTestId("body")).toHaveTextContent("mcq");
  });
});

describe("TokenSelect", () => {
  test("keyboard: arrows move, Enter selects the mapped option; No error is a choice", () => {
    render(<Tenant data={attemptOf(Q.token)} />);
    const t0 = screen.getByTestId("ps-token-qt-0");
    expect(t0).toHaveAttribute("tabindex", "0");
    act(() => t0.focus());
    fireEvent.keyDown(t0, { key: "ArrowRight" });
    const t1 = screen.getByTestId("ps-token-qt-1");
    expect(document.activeElement).toBe(t1);
    fireEvent.keyDown(t1, { key: "Enter" });
    expect(t1).toHaveAttribute("aria-checked", "true");
    fireEvent.keyDown(t1, { key: "End" });
    const none = screen.getByTestId("ps-token-none-qt");
    expect(document.activeElement).toBe(none);
    fireEvent.keyDown(none, { key: " " });
    expect(none).toHaveAttribute("aria-checked", "true");
    expect(t1).toHaveAttribute("aria-checked", "false");
  });

  test("after check the reveal marks the wrong token and locks the sentence", async () => {
    api.post.mockResolvedValueOnce({
      question_id: "qt",
      is_correct: false,
      correct_option_id: "qt-o0",
      question_snapshot: { options: Q.token.options },
      interaction_reveal: { kind: "token_select", tokens: Q.token.interaction.tokens, error_index: 0 },
    });
    render(<Tenant data={attemptOf(Q.token)} />);
    fireEvent.click(screen.getByTestId("ps-token-qt-2"));
    await act(async () => {
      fireEvent.click(screen.getByTestId("ps-check-qt"));
    });
    await waitFor(() => expect(screen.getByTestId("ps-token-qt-0")).toHaveAttribute("data-state", "answer"));
    expect(screen.getByTestId("ps-token-qt-2")).toHaveAttribute("data-state", "wrong");
    expect(screen.getByTestId("ps-verdict-qt")).toHaveTextContent("the answer is “He go”");
    fireEvent.click(screen.getByTestId("ps-token-qt-1"));
    expect(screen.getByTestId("ps-token-qt-1")).toHaveAttribute("aria-checked", "false");
  });
});

describe("TextEntry", () => {
  test("typing answers the question; the cap is the record's max_len", () => {
    render(<Tenant data={attemptOf(Q.text)} />);
    const input = screen.getByTestId("ps-text-qx");
    expect(input).toHaveAttribute("maxLength", "20");
    expect(screen.queryByTestId("ps-check-qx")).toBeNull();
    fireEvent.change(input, { target: { value: "acrophobia" } });
    expect(input).toHaveValue("acrophobia");
    expect(screen.getByTestId("ps-check-qx")).toBeInTheDocument();
  });

  test("after check the accepted answer shows and the input is read-only", async () => {
    api.post.mockResolvedValueOnce({
      question_id: "qx",
      is_correct: false,
      correct_option_id: "qx-o0",
      question_snapshot: { options: Q.text.options },
      interaction_reveal: { kind: "text_entry", max_len: 20, answer: "Acrophobia" },
    });
    render(<Tenant data={attemptOf(Q.text)} />);
    fireEvent.change(screen.getByTestId("ps-text-qx"), { target: { value: "vertigo" } });
    await act(async () => {
      fireEvent.click(screen.getByTestId("ps-check-qx"));
    });
    await waitFor(() => expect(screen.getByTestId("ps-text-reveal-qx")).toHaveTextContent("Acrophobia"));
    expect(screen.getByTestId("ps-text-qx")).toHaveAttribute("readonly");
    expect(screen.getByTestId("ps-verdict-qx")).toHaveTextContent("the answer is “Acrophobia”");
  });
});

describe("EliminationPanel", () => {
  test("rule out with a reason by keyboard: greyed, still selectable, one event", async () => {
    render(<Tenant data={attemptOf(Q.elim)} />);
    const ruleOut = screen.getByTestId("ps-elim-ruleout-qe-1");
    act(() => ruleOut.focus());
    fireEvent.click(ruleOut);
    const pick = screen.getByTestId("ps-elim-reason-qe-1");
    expect(document.activeElement).toBe(pick);
    fireEvent.change(pick, { target: { value: "not_supported" } });
    expect(screen.getByTestId("ps-elim-row-qe-1").className).toContain("ps-elim-row--out");
    expect(screen.getByTestId("ps-elim-mine-qe-1")).toHaveTextContent("Not supported by the passage");
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    const [url, body] = api.post.mock.calls[0];
    expect(url).toBe("/api/study/mocks/attempts/att-5/events");
    expect(body.events[0]).toMatchObject({
      event_type: "elimination_reason",
      sequence_no: null,
      payload: { question_id: "qe", option_id: "qe-o1", reason_code: "not_supported" },
    });
    fireEvent.click(screen.getByTestId("ps-elim-opt-qe-1"));
    expect(screen.getByTestId("ps-elim-opt-qe-1")).toHaveAttribute("aria-pressed", "true");
  });

  test("Escape closes the picker without ruling out", () => {
    render(<Tenant data={attemptOf(Q.elim)} />);
    fireEvent.click(screen.getByTestId("ps-elim-ruleout-qe-0"));
    fireEvent.keyDown(screen.getByTestId("ps-elim-reason-qe-0"), { key: "Escape" });
    expect(screen.queryByTestId("ps-elim-reason-qe-0")).toBeNull();
    expect(api.post).not.toHaveBeenCalled();
  });

  test("after check the reviewed reasons show beside the learner's", async () => {
    render(<Tenant data={attemptOf(Q.elim)} />);
    fireEvent.click(screen.getByTestId("ps-elim-ruleout-qe-1"));
    fireEvent.change(screen.getByTestId("ps-elim-reason-qe-1"), { target: { value: "too_broad" } });
    fireEvent.click(screen.getByTestId("ps-elim-opt-qe-0"));
    api.post.mockResolvedValueOnce({
      question_id: "qe",
      is_correct: true,
      correct_option_id: "qe-o0",
      question_snapshot: { options: Q.elim.options },
      interaction_reveal: {
        kind: "reasoned_elimination",
        vocabulary: Q.elim.interaction.vocabulary,
        reasons: { "qe-o1": "too_broad", "qe-o2": "out_of_scope" },
      },
    });
    await act(async () => {
      fireEvent.click(screen.getByTestId("ps-check-qe"));
    });
    await waitFor(() => expect(screen.getByTestId("ps-elim-reviewed-qe-1")).toHaveTextContent("Too broad · matches yours"));
    expect(screen.getByTestId("ps-elim-reviewed-qe-2")).toHaveTextContent("Out of scope");
    expect(screen.queryByTestId("ps-elim-ruleout-qe-2")).toBeNull();
  });
});

describe("EvidencePin", () => {
  function selectText(root, start, end) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const at = (offset) => {
      let n;
      walker.currentNode = root;
      let left = offset;
      while ((n = walker.nextNode())) {
        if (left <= n.textContent.length) return [n, left];
        left -= n.textContent.length;
      }
      return null;
    };
    const [sn, so] = at(start);
    const [en, eo] = at(end);
    const range = document.createRange();
    range.setStart(sn, so);
    range.setEnd(en, eo);
    const sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  }

  test("selection maps to UTF-16 offsets in content_text, edge whitespace trimmed", () => {
    const div = document.createElement("div");
    div.textContent = "😀 ab cd";
    document.body.appendChild(div);
    selectText(div, 2, 6);
    expect(selectionWithin(div)).toEqual({ start: 3, end: 5 });
    div.remove();
  });

  test("pins post events, cap at three, and are removable", async () => {
    render(<Tenant data={attemptOf(Q.pin)} />);
    expect(screen.getByTestId("mcq-qp")).toBeInTheDocument(); // the MCQ stays
    const root = screen.getByTestId("ps-pin-text-qp");
    const add = screen.getByTestId("ps-pin-add-qp");
    [
      [0, 6],
      [7, 12],
      [13, 20],
    ].forEach(([s, e]) => {
      selectText(root, s, e);
      fireEvent.click(add);
    });
    expect(screen.getByTestId("ps-pin-count-qp")).toHaveTextContent("3/3 pinned");
    expect(add).toBeDisabled();
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(3));
    expect(api.post.mock.calls[0][1].events[0]).toMatchObject({
      event_type: "evidence_pinned",
      payload: { question_id: "qp", start: 0, end: 6 },
    });
    expect(root.querySelectorAll("mark[data-pinned]")).toHaveLength(3);
    fireEvent.click(screen.getByRole("button", { name: "Remove pin 2" }));
    expect(screen.getByTestId("ps-pin-count-qp")).toHaveTextContent("2/3 pinned");
    expect(add).not.toBeDisabled();
    expect(root.textContent).toBe(PASSAGE);
  });

  test("after check the reviewed spans show alongside the pins", async () => {
    render(<Tenant data={attemptOf(Q.pin)} />);
    const root = screen.getByTestId("ps-pin-text-qp");
    selectText(root, 0, 12);
    fireEvent.click(screen.getByTestId("ps-pin-add-qp"));
    fireEvent.click(within(screen.getByTestId("mcq-qp")).getByText("Rivers"));
    api.post.mockResolvedValueOnce({
      question_id: "qp",
      is_correct: true,
      correct_option_id: "qp-o0",
      question_snapshot: { options: Q.pin.options },
      interaction_reveal: { kind: "evidence_pin", stimulus_id: "st-1", spans: [{ start: 0, end: 31 }] },
    });
    await act(async () => {
      fireEvent.click(screen.getByTestId("ps-check-qp"));
    });
    await waitFor(() => expect(screen.getByTestId("ps-pin-reveal-qp")).toBeInTheDocument());
    const both = root.querySelectorAll("mark[data-pinned][data-reviewed]");
    expect(both.length).toBe(1);
    expect(both[0].textContent).toBe("Rivers carve");
    expect(screen.queryByTestId("ps-pin-add-qp")).toBeNull();
  });
});

describe("no key before a check", () => {
  test("no rendered markup or primitive prop names a key", () => {
    const seen = [];
    function Spy({ data }) {
      return (
        <PracticeShell
          attempt={data}
          isAnswered={() => false}
          answerFor={() => ({ selectedOptionId: null, textAnswer: "" })}
          onAnswer={() => {}}
          renderQuestion={(q, ctx) => {
            if (ctx.primitive) seen.push(JSON.stringify(ctx.primitive.props));
            return <div>{ctx.primitive}</div>;
          }}
        />
      );
    }
    [Q.token, Q.text, Q.elim, Q.pin].forEach((q) => {
      const { container, unmount } = render(<Spy data={attemptOf(q)} />);
      expect(container.querySelector("[data-state='answer'], [data-reviewed]")).toBeNull();
      unmount();
    });
    expect(seen.length).toBeGreaterThanOrEqual(3);
    seen.forEach((props) => {
      KEY_WORDS.forEach((k) => expect(props).not.toContain(k));
      expect(props).toContain('"reveal":null');
    });
  });
});
