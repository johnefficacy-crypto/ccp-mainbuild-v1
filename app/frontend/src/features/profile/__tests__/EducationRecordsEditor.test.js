import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import EducationRecordsEditor from "../components/EducationRecordsEditor";
import { formToPayload, EMPTY_RECORD, recordToForm } from "../educationRecord";
import ExperienceSection from "../components/ExperienceSection";

jest.mock("../../../lib/api", () => ({ api: {}, getApiErrorMessage: (e) => e?.message }));

function makeStore(overrides = {}) {
  return {
    items: [], loading: false, error: null, reload: jest.fn(),
    create: jest.fn().mockResolvedValue({}), update: jest.fn().mockResolvedValue({}), remove: jest.fn(),
    searchFormulas: jest.fn().mockResolvedValue([
      { id: "f1", university_name: "Synthetic University", multiplier: "9.5", offset: "0", scale_max: "10" },
    ]),
    ...overrides,
  };
}

describe("formToPayload", () => {
  test("marks: only marks fields and declared date are sent", () => {
    const { payload } = formToPayload({ ...EMPTY_RECORD, marks_obtained: "29", marks_max: "50", result_declared_date: "2024-06-01" });
    expect(payload).toMatchObject({ grading_system: "marks", marks_obtained: 29, marks_max: 50, result_declared_date: "2024-06-01" });
    expect(payload).not.toHaveProperty("cgpa");
    expect(payload).not.toHaveProperty("percentage");
    expect(payload).not.toHaveProperty("result_expected_date");
  });
  test("cgpa: scale defaults to 10 and formula id is carried", () => {
    const { payload } = formToPayload({ ...EMPTY_RECORD, grading_system: "cgpa", cgpa: "7.2", cgpa_basis: "", cgpa_formula_id: "f1" });
    expect(payload).toMatchObject({ cgpa: 7.2, cgpa_basis: 10, cgpa_formula_id: "f1" });
  });
  test("awaited result sends the expected date only", () => {
    const { payload } = formToPayload({ ...EMPTY_RECORD, grading_system: "percentage", percentage: "61", result_status: "awaited", result_expected_date: "2026-08-01" });
    expect(payload.result_expected_date).toBe("2026-08-01");
    expect(payload).not.toHaveProperty("result_declared_date");
  });
  test("rejects marks above maximum and cgpa above scale", () => {
    expect(formToPayload({ ...EMPTY_RECORD, marks_obtained: "60", marks_max: "50" }).errors.marks_obtained).toMatch(/cannot exceed/);
    expect(formToPayload({ ...EMPTY_RECORD, grading_system: "cgpa", cgpa: "8", cgpa_basis: "7" }).errors.cgpa).toMatch(/cannot exceed/);
  });
  test("legacy rows without grading_system open on the right tab", () => {
    expect(recordToForm({ level: "graduation", percentage: 58 }).grading_system).toBe("percentage");
    expect(recordToForm({ level: "graduation", cgpa: 7 }).grading_system).toBe("cgpa");
    expect(recordToForm({ level: "graduation", university: "Old U" }).university_name).toBe("Old U");
  });
});

describe("EducationRecordsEditor", () => {
  test("grading radio swaps the inputs and posts a cgpa record with a verified formula", async () => {
    const store = makeStore();
    render(<EducationRecordsEditor store={store} />);
    fireEvent.click(screen.getByRole("button", { name: "Add qualification" }));
    expect(screen.getByLabelText(/Marks obtained/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("radio", { name: "CGPA" }));
    expect(screen.queryByLabelText(/Marks obtained/)).not.toBeInTheDocument();
    fireEvent.change(screen.getByRole("textbox", { name: /^CGPA/ }), { target: { value: "7.4" } });
    const formulaSelect = screen.getByLabelText(/University conversion formula/);
    fireEvent.focus(formulaSelect);
    await screen.findByRole("option", { name: /Synthetic University/ });
    fireEvent.change(formulaSelect, { target: { value: "f1" } });
    fireEvent.click(screen.getAllByRole("button", { name: "Add qualification" }).at(-1));
    await waitFor(() => expect(store.create).toHaveBeenCalled());
    expect(store.create.mock.calls[0][0]).toMatchObject({ grading_system: "cgpa", cgpa: 7.4, cgpa_basis: 10, cgpa_formula_id: "f1" });
  });

  test("result awaited shows the expected date field", () => {
    render(<EducationRecordsEditor store={makeStore()} />);
    fireEvent.click(screen.getByRole("button", { name: "Add qualification" }));
    expect(screen.getByLabelText("Result declared on")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Result"), { target: { value: "awaited" } });
    expect(screen.getByLabelText("Expected result date")).toBeInTheDocument();
  });

  test("lists records and edits one in place", async () => {
    const store = makeStore({ items: [{ id: "e1", level: "graduation", degree: "B.Com", grading_system: "marks", marks_obtained: 290, marks_max: 500 }] });
    render(<EducationRecordsEditor store={store} />);
    expect(screen.getByText(/Graduation · B.Com · 290\/500 marks/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Edit Graduation/ }));
    fireEvent.change(screen.getByLabelText(/Marks obtained/), { target: { value: "300" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() => expect(store.update).toHaveBeenCalledWith("e1", expect.objectContaining({ marks_obtained: 300 })));
  });

  test("load failure shows a retryable error", () => {
    const store = makeStore({ error: "Unable to load education records." });
    render(<EducationRecordsEditor store={store} />);
    expect(screen.getByText("Unable to load education records.")).toBeInTheDocument();
  });
});

describe("ExperienceSection", () => {
  test("renders the four typed selects and describes typed rows", () => {
    const setNewExp = jest.fn();
    render(
      <ExperienceSection
        newExp={{ sector: "", role: "", organization: "", start_date: "", end_date: "", experience_type: "", role_level: "", organisation_kind: "", employment_basis: "" }}
        setNewExp={setNewExp}
        expRows={[{ id: "x1", organization: "Bank", role: "Manager", experience_type: "lending_credit", role_level: "officer", organisation_kind: "scb", employment_basis: "permanent" }]}
        setExpRows={jest.fn()}
      />,
    );
    for (const label of ["Type of work", "Role level", "Organisation type", "Employment basis"]) {
      expect(screen.getByLabelText(label)).toBeInTheDocument();
    }
    fireEvent.change(screen.getByLabelText("Type of work"), { target: { value: "treasury" } });
    expect(setNewExp).toHaveBeenCalledWith(expect.objectContaining({ experience_type: "treasury" }));
    expect(screen.getByText(/Bank · Manager · Lending \/ credit · Officer · Scheduled commercial bank · Permanent/)).toBeInTheDocument();
  });
});
