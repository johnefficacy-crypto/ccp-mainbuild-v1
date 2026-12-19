/**
 * EI-VC-5 — CompetitionPanel inputs for the cycle_summary status keys:
 * metadata.vacancy_basis (VC-D29) and metadata.cutoffs_status /
 * cutoffs_status_note / cutoffs_not_published_phases (VC-D30). Same mocks as
 * PanelWritePayloads.test.jsx.
 */
import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";

jest.mock("../../../../../lib/api", () => ({
  __esModule: true,
  api: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));
jest.mock("../../ExamWorkspaceContext", () => ({
  __esModule: true,
  useExamWorkspace: jest.fn(),
}));
jest.mock("../../../../../lib/authContext", () => ({
  __esModule: true,
  useAuth: () => ({ user: { role: "super_admin", permissions: [] } }),
}));

const { api } = require("../../../../../lib/api");
const { useExamWorkspace } = require("../../ExamWorkspaceContext");
const { default: CompetitionPanel, statusMetadata, CUTOFFS_NOTE_MAX } = require("../CompetitionPanel");

const NOTE = "Checked the results page and the notices archive on 2026-12-01.";

function lastPayload() {
  const calls = api.post.mock.calls;
  return calls[calls.length - 1][1].payload;
}

async function openForm() {
  render(<CompetitionPanel />);
  fireEvent.click(await screen.findByRole("button", { name: "Add competition metric" }));
}

function save() {
  fireEvent.click(screen.getByRole("button", { name: "Save as draft" }));
}

beforeEach(() => {
  api.get.mockReset();
  api.post.mockReset();
  api.patch.mockReset();
  api.get.mockResolvedValue({ items: [] });
  api.post.mockResolvedValue({ ok: true });
  useExamWorkspace.mockReturnValue({
    exam: { id: "exam-1" },
    cycle: { id: "cyc-1", cycle_name: "2026" },
    phases: [
      { id: "phase-1", phase_slug: "phase-i", phase_name: "Phase I" },
      { id: "phase-2", phase_slug: "phase-ii", phase_name: "Phase II" },
      { id: "phase-2b", phase_slug: "phase-ii", phase_name: "Phase II" },
    ],
  });
});

describe("statusMetadata", () => {
  const base = {
    vacancy_basis: "advertised",
    cutoffs_not_published: false,
    cutoffs_status_note: "",
    cutoffs_not_published_phases: [],
  };

  test("vacancy_basis only accompanies a vacancy figure", () => {
    expect(statusMetadata(base, true)).toEqual({ vacancy_basis: "advertised" });
    expect(statusMetadata(base, false)).toEqual({});
  });

  test("not published sends the status and the trimmed note; phases only when ticked", () => {
    const form = { ...base, cutoffs_not_published: true, cutoffs_status_note: `  ${NOTE} ` };
    expect(statusMetadata(form, false)).toEqual({ cutoffs_status: "not_published", cutoffs_status_note: NOTE });
    expect(statusMetadata({ ...form, cutoffs_not_published_phases: ["phase-i"] }, false)).toEqual({
      cutoffs_status: "not_published",
      cutoffs_status_note: NOTE,
      cutoffs_not_published_phases: ["phase-i"],
    });
  });
});

describe("CompetitionPanel status-key inputs", () => {
  test("advertised vacancies send metadata.vacancy_basis alongside the figure", async () => {
    await openForm();
    fireEvent.change(screen.getByPlaceholderText("e.g. 1056"), { target: { value: "120" } });
    fireEvent.change(screen.getByTestId("competition-vacancy-basis-select"), { target: { value: "advertised" } });
    save();
    await waitFor(() => expect(api.post).toHaveBeenCalled());
    expect(lastPayload().vacancy_total).toBe(120);
    expect(lastPayload().metadata).toEqual({ vacancy_basis: "advertised" });
  });

  test("the basis select offers final and advertised, final by default", async () => {
    await openForm();
    const select = screen.getByLabelText("Vacancy figure");
    expect(select).toHaveValue("final");
    expect(Array.from(select.options).map((o) => o.textContent)).toEqual([
      "Final (result)",
      "Advertised (notification)",
    ]);
  });

  test("a cutoffs-only row sends the status, the note and the ticked phases, and no values", async () => {
    await openForm();
    expect(screen.queryByTestId("competition-cutoffs-note")).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("competition-cutoffs-not-published"));
    const note = screen.getByTestId("competition-cutoffs-note");
    expect(note).toHaveAttribute("maxLength", String(CUTOFFS_NOTE_MAX));
    expect(CUTOFFS_NOTE_MAX).toBe(300);
    fireEvent.change(note, { target: { value: NOTE } });
    // Phases come from the cycle, one checkbox per slug.
    expect(screen.getAllByTestId(/^competition-cutoffs-phase-/)).toHaveLength(2);
    fireEvent.click(screen.getByTestId("competition-cutoffs-phase-phase-i"));
    save();
    await waitFor(() => expect(api.post).toHaveBeenCalled());
    const payload = lastPayload();
    expect(payload.metadata).toEqual({
      cutoffs_status: "not_published",
      cutoffs_status_note: NOTE,
      cutoffs_not_published_phases: ["phase-i"],
    });
    expect(payload.vacancy_total).toBeUndefined();
    expect(payload.vacancy_by_category).toBeUndefined();
    expect(payload.exam_phase_id).toBeUndefined();
  });

  test("unticking a phase removes it; none ticked means the whole cycle", async () => {
    await openForm();
    fireEvent.click(screen.getByTestId("competition-cutoffs-not-published"));
    fireEvent.change(screen.getByTestId("competition-cutoffs-note"), { target: { value: NOTE } });
    fireEvent.click(screen.getByTestId("competition-cutoffs-phase-phase-ii"));
    fireEvent.click(screen.getByTestId("competition-cutoffs-phase-phase-ii"));
    save();
    await waitFor(() => expect(api.post).toHaveBeenCalled());
    expect(lastPayload().metadata).not.toHaveProperty("cutoffs_not_published_phases");
  });

  test("not published without a note is refused before any request", async () => {
    await openForm();
    fireEvent.click(screen.getByTestId("competition-cutoffs-not-published"));
    fireEvent.change(screen.getByTestId("competition-cutoffs-note"), { target: { value: "   " } });
    save();
    expect(await screen.findByText(/the note is required when cutoffs were not published/)).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });

  test("source_url and the status keys share metadata", async () => {
    await openForm();
    fireEvent.change(screen.getByPlaceholderText("e.g. 1056"), { target: { value: "40" } });
    fireEvent.click(screen.getByTestId("competition-cutoffs-not-published"));
    fireEvent.change(screen.getByTestId("competition-cutoffs-note"), { target: { value: NOTE } });
    fireEvent.change(screen.getByPlaceholderText("official URL"), { target: { value: "https://example.org/notice.pdf" } });
    save();
    await waitFor(() => expect(api.post).toHaveBeenCalled());
    expect(lastPayload().metadata).toEqual({
      source_url: "https://example.org/notice.pdf",
      vacancy_basis: "final",
      cutoffs_status: "not_published",
      cutoffs_status_note: NOTE,
    });
  });

  test("a phase cutoff row offers none of the status inputs and sends none of the keys", async () => {
    await openForm();
    fireEvent.change(screen.getByTestId("competition-phase-select"), { target: { value: "phase-1" } });
    expect(screen.queryByTestId("competition-vacancy-basis-select")).not.toBeInTheDocument();
    expect(screen.queryByTestId("competition-cutoffs-not-published")).not.toBeInTheDocument();
    fireEvent.change(screen.getByTestId("cutoff-marks-general"), { target: { value: "70" } });
    save();
    await waitFor(() => expect(api.post).toHaveBeenCalled());
    expect(lastPayload().metadata).toBeUndefined();
  });
});
