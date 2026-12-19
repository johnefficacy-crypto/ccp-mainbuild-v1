import React from "react";
import { render, screen } from "@testing-library/react";
import { NoteBlock, BLOCK_COMPONENTS } from "../NoteBlocks";
import page from "./fixtures/fin-tvm-annuities.page.json";

const blocks = [];
page.notes[0].sections.forEach((s) =>
  s.blocks.forEach((b) => {
    blocks.push(b);
    (b.blocks || []).forEach((c) => blocks.push(c));
  }),
);
const byType = (t) => blocks.find((b) => b.type === t);

describe("topic note block renderer", () => {
  let warn;
  beforeEach(() => {
    warn = jest.spyOn(console, "warn").mockImplementation(() => {});
  });
  afterEach(() => warn.mockRestore());

  test("the fixture covers every block type", () => {
    for (const type of Object.keys(BLOCK_COMPONENTS)) expect(byType(type)).toBeTruthy();
  });

  test.each(Object.keys(BLOCK_COMPONENTS))("%s renders", (type) => {
    const { container } = render(<NoteBlock block={byType(type)} />);
    expect(container.querySelector(`[data-block-type="${type}"]`)).toBeTruthy();
    expect(container.textContent.length).toBeGreaterThan(0);
  });

  test("bullets show the bold label", () => {
    render(<NoteBlock block={{ type: "bullets", items: [{ label: "Rule", text: "Pay first" }] }} />);
    expect(screen.getByText("Rule:").tagName).toBe("STRONG");
  });

  test("key terms render as a definition list", () => {
    const { container } = render(<NoteBlock block={byType("key_terms")} />);
    expect(container.querySelector("dl dt").textContent).toBe("Annuity");
  });

  test("table sits in an overflow wrapper", () => {
    render(<NoteBlock block={byType("table")} />);
    expect(screen.getByTestId("note-table-scroll").className).toContain("overflow-x-auto");
  });

  test("mcq angles: heading shown, question refs never rendered", () => {
    const { container } = render(
      <NoteBlock block={{ type: "mcq_angles", items: [{ angle: "Pick the larger PV", question_refs: ["q-secret-1"] }] }} />,
    );
    expect(screen.getByText("How it's asked")).toBeTruthy();
    expect(container.textContent).not.toContain("q-secret-1");
  });

  test("worked example numbers its steps and shows the answer", () => {
    const { container } = render(<NoteBlock block={byType("worked_example")} />);
    expect(container.querySelector("ol li")).toBeTruthy();
    expect(screen.getByText("Answer:", { exact: false })).toBeTruthy();
  });

  test("confusion pair shows both sides and the test", () => {
    render(<NoteBlock block={byType("confusion_pair")} />);
    expect(screen.getByText("Quick test:")).toBeTruthy();
    expect(screen.getByText("Common error:")).toBeTruthy();
  });

  test("figures: stale badge only when the server says stale", () => {
    render(
      <NoteBlock
        block={{
          type: "figures",
          items: [
            { key: "old", claim: "Old", value: "1", as_of: "2020-01-01", institution: "RBI", stale: true },
            { key: "new", claim: "New", value: "2", as_of: "2026-01-01", institution: "RBI", stale: false },
          ],
        }}
      />,
    );
    expect(screen.getByTestId("note-figure-stale-old")).toBeTruthy();
    expect(screen.queryByTestId("note-figure-stale-new")).toBeNull();
  });

  test("faq items are expandable", () => {
    const { container } = render(<NoteBlock block={byType("faq")} />);
    expect(container.querySelector("details summary")).toBeTruthy();
  });

  test("svg figure is sanitised and labelled with its alt", () => {
    render(
      <NoteBlock
        block={{
          type: "svg_figure",
          key: "k",
          alt: "A labelled timeline",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1" onload="x()"><script>x()</script><rect width="1" height="1"/></svg>',
        }}
      />,
    );
    const fig = screen.getByRole("img", { name: "A labelled timeline" });
    expect(fig.innerHTML).toContain("<rect");
    expect(fig.innerHTML).not.toMatch(/script|onload/);
  });

  test("unknown block type renders nothing and warns", () => {
    const { container } = render(<NoteBlock block={{ type: "hologram", text: "x" }} />);
    expect(container.innerHTML).toBe("");
    expect(warn).toHaveBeenCalledWith("topic note: unknown block type", "hologram");
  });
});
