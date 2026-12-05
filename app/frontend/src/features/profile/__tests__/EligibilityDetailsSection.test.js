/* ELIG-UI-AUDIT L1–L3: the profile "Eligibility details" forms, the subjects
 * editor and the deep-link map. The API client is a fake; lists come from an
 * options payload shaped like GET /api/profile/eligibility-options. */
import React from "react";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import EligibilityDetailsSection, { PWBD_NOTE, detailsPatch } from "../components/EligibilityDetailsSection";
import PhysicalEditor, { PHYSICAL_NOTE, physicalErrors } from "../components/PhysicalEditor";
import LanguagesEditor from "../components/LanguagesEditor";
import SubjectsEditor, { describeSubjects, durationError } from "../components/SubjectsEditor";
import EducationRecordsEditor from "../components/EducationRecordsEditor";
import { profileFieldHref, profileTarget } from "../profileDeepLink";

jest.mock("../../../lib/api", () => ({
  api: {},
  getApiErrorDetail: (e) => e?.detail,
  getApiErrorMessage: (e) => (e?.detail && e.detail.message) || e?.message,
}));

const OPTIONS = {
  marital_statuses: [{ value: "unmarried", label: "Unmarried" }, { value: "married", label: "Married" }],
  nationality_statuses: [{ value: "indian_citizen", label: "Citizen of India" }, { value: "nepal", label: "Subject of Nepal" }],
  esm_release_modes: [{ value: "completed_term", label: "Completed the term of engagement" }, { value: "medical", label: "Released on medical grounds" }],
  pwbd_types: [{ value: "LV", label: "Low vision", category: "a" }, { value: "OL", label: "One leg", category: "c" }],
  states: [{ value: "KA", label: "Karnataka" }, { value: "MH", label: "Maharashtra" }],
  subjects: [{ value: "physics", label: "Physics" }, { value: "mathematics", label: "Mathematics" }, { value: "statistics", label: "Statistics" }],
  languages: [{ value: "hindi", label: "Hindi" }, { value: "marathi", label: "Marathi" }],
  language_levels: [{ value: "class_10", label: "Class 10" }, { value: "class_12", label: "Class 12" }],
  state_schemes: { MH: [{ value: "sebc", label: "SEBC" }, { value: "nt_b", label: "NT-B" }] },
};

function client({ details = {}, physical = null, languages = [], put } = {}) {
  const get = jest.fn((url) => {
    if (url === "/api/profile/eligibility-options") return Promise.resolve(OPTIONS);
    if (url === "/api/profile/eligibility-details") return Promise.resolve({ item: details });
    if (url === "/api/profile/physical") return Promise.resolve({ item: physical });
    if (url === "/api/profile/languages") return Promise.resolve({ items: languages });
    return Promise.reject(new Error(`unexpected ${url}`));
  });
  return { get, put: put || jest.fn((url, body) => Promise.resolve(url.endsWith("languages") ? { items: body.items } : { item: body })) };
}

const pick = (id) => document.getElementById(id);
const choose = (id, value) => fireEvent.change(pick(id), { target: { value } });

describe("Eligibility details (L1)", () => {
  test("loads saved values and saves only what changed", async () => {
    const api = client({ details: { marital_status: "unmarried", nationality_status: "indian_citizen", domicile_state: "KA" } });
    render(<EligibilityDetailsSection apiClient={api} />);
    await screen.findByTestId("elig-details");
    expect(pick("elig-marital_status").value).toBe("unmarried");
    expect(pick("elig-domicile_state").value).toBe("KA");
    expect(screen.getByTestId("elig-details-save")).toBeDisabled();
    choose("elig-marital_status", "married");
    fireEvent.click(screen.getByTestId("elig-details-save"));
    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/profile/eligibility-details", { marital_status: "married" }));
    expect(await screen.findByText("Eligibility details saved.")).toBeTruthy();
  });

  test("'Not provided' clears a field (sent as null)", async () => {
    const api = client({ details: { nationality_status: "nepal" } });
    render(<EligibilityDetailsSection apiClient={api} />);
    await screen.findByTestId("elig-details");
    choose("elig-nationality_status", "");
    fireEvent.click(screen.getByTestId("elig-details-save"));
    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/profile/eligibility-details", { nationality_status: null }));
  });

  test("state category appears only for a domicile state with a state scheme", async () => {
    const api = client({ details: { domicile_state: "KA" } });
    render(<EligibilityDetailsSection apiClient={api} />);
    await screen.findByTestId("elig-details");
    expect(pick("elig-state_category")).toBeNull();
    choose("elig-domicile_state", "MH");
    expect(within(pick("elig-state_category")).getByText("SEBC")).toBeTruthy();
    choose("elig-state_category", "sebc");
    fireEvent.click(screen.getByTestId("elig-details-save"));
    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/profile/eligibility-details", { domicile_state: "MH", state_category: "sebc" }));
  });

  test("ESM detail only when ex-serviceman is ticked; years are validated", async () => {
    const api = client();
    const { rerender } = render(<EligibilityDetailsSection apiClient={api} exServiceman={false} />);
    await screen.findByTestId("elig-details");
    expect(screen.queryByTestId("elig-esm")).toBeNull();
    rerender(<EligibilityDetailsSection apiClient={api} exServiceman />);
    fireEvent.change(pick("elig-esm_service_years"), { target: { value: "70" } });
    expect(screen.getByText("Enter years of service between 0 and 60.")).toBeTruthy();
    expect(screen.getByTestId("elig-details-save")).toBeDisabled();
    fireEvent.change(pick("elig-esm_service_years"), { target: { value: "6" } });
    choose("elig-esm_release_mode", "medical");
    fireEvent.click(screen.getByTestId("elig-details-save"));
    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/profile/eligibility-details", { esm_service_years: 6, esm_release_mode: "medical" }));
  });

  test("PwBD type only when PwBD is ticked, with its note and a Remove that deletes it", async () => {
    const api = client({ details: { pwd_type: "OL" } });
    const { rerender } = render(<EligibilityDetailsSection apiClient={api} pwbd={false} />);
    await screen.findByTestId("elig-details");
    expect(screen.queryByTestId("elig-pwbd")).toBeNull();
    rerender(<EligibilityDetailsSection apiClient={api} pwbd />);
    expect(screen.getByTestId("elig-pwbd-note")).toHaveTextContent(PWBD_NOTE);
    expect(pick("elig-pwd_type").value).toBe("OL");
    fireEvent.click(screen.getByTestId("elig-pwbd-remove"));
    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/profile/eligibility-details", { pwd_type: null }));
    await waitFor(() => expect(screen.queryByTestId("elig-pwbd-remove")).toBeNull());
  });

  test("422 category_required points to the category", async () => {
    const err = Object.assign(new Error("x"), { detail: { error: "category_required", message: "Save your category before ex-servicemen or PwBD details." } });
    const api = client({ put: jest.fn().mockRejectedValue(err) });
    const goToCategory = jest.fn();
    render(<EligibilityDetailsSection apiClient={api} pwbd onCategoryRequired={goToCategory} />);
    await screen.findByTestId("elig-details");
    choose("elig-pwd_type", "LV");
    fireEvent.click(screen.getByTestId("elig-details-save"));
    const msg = await screen.findByTestId("elig-category-required");
    expect(msg).toHaveTextContent("Save your category first");
    fireEvent.click(within(msg).getByRole("button", { name: "Go to category" }));
    expect(goToCategory).toHaveBeenCalled();
  });

  test("other API errors are shown", async () => {
    const api = client({ put: jest.fn().mockRejectedValue(Object.assign(new Error("Server unavailable"), { detail: "x" })) });
    render(<EligibilityDetailsSection apiClient={api} />);
    await screen.findByTestId("elig-details");
    choose("elig-marital_status", "married");
    fireEvent.click(screen.getByTestId("elig-details-save"));
    expect(await screen.findByTestId("elig-details-error")).toHaveTextContent("Server unavailable");
  });

  test("a load failure says so", async () => {
    const api = { get: jest.fn().mockRejectedValue(new Error("down")), put: jest.fn() };
    render(<EligibilityDetailsSection apiClient={api} />);
    expect(await screen.findByTestId("elig-details-load-error")).toBeTruthy();
  });

  test("detailsPatch skips hidden fields", () => {
    const draft = { marital_status: "", nationality_status: "", domicile_state: "", state_category: "sebc",
      esm_service_years: "4", esm_release_mode: "", pwd_type: "LV" };
    expect(detailsPatch(draft, {}, { state_category: false, esm_service_years: false, pwd_type: true })).toEqual({ pwd_type: "LV" });
  });
});

describe("Physical measurements (L3)", () => {
  test("loads, validates, saves and removes through the API", async () => {
    const api = client({ physical: { height_cm: 170, chest_cm: 80, chest_expanded_cm: 85, weight_kg: null } });
    render(<PhysicalEditor apiClient={api} />);
    await screen.findByTestId("elig-physical");
    expect(screen.getByTestId("elig-physical-note")).toHaveTextContent(PHYSICAL_NOTE);
    expect(pick("elig-height_cm").value).toBe("170");
    fireEvent.change(pick("elig-chest_expanded_cm"), { target: { value: "75" } });
    expect(screen.getByText("Expanded chest cannot be less than chest.")).toBeTruthy();
    fireEvent.click(screen.getByTestId("elig-physical-save"));
    expect(api.put).not.toHaveBeenCalled();
    fireEvent.change(pick("elig-chest_expanded_cm"), { target: { value: "86" } });
    fireEvent.change(pick("elig-weight_kg"), { target: { value: "62.5" } });
    fireEvent.click(screen.getByTestId("elig-physical-save"));
    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/profile/physical",
      { height_cm: 170, chest_cm: 80, chest_expanded_cm: 86, weight_kg: 62.5 }));
    fireEvent.click(await screen.findByTestId("elig-physical-remove"));
    await waitFor(() => expect(api.put).toHaveBeenLastCalledWith("/api/profile/physical",
      { height_cm: null, chest_cm: null, chest_expanded_cm: null, weight_kg: null }));
    await waitFor(() => expect(screen.queryByTestId("elig-physical-remove")).toBeNull());
  });

  test("no Remove button when nothing is saved; bounds are checked", async () => {
    render(<PhysicalEditor apiClient={client()} />);
    await screen.findByTestId("elig-physical");
    expect(screen.queryByTestId("elig-physical-remove")).toBeNull();
    expect(physicalErrors({ height_cm: "0", chest_cm: "", chest_expanded_cm: "", weight_kg: "400" }))
      .toEqual({ height_cm: "Enter a value above 0 and up to 250.", weight_kg: "Enter a value above 0 and up to 300." });
  });
});

describe("Languages (L3)", () => {
  test("adds, edits, removes and saves the whole list", async () => {
    const api = client({ languages: [{ language: "hindi", can_read: true, can_write: true, can_speak: true, studied_at_level: null }] });
    render(<LanguagesEditor options={OPTIONS} apiClient={api} />);
    await screen.findByTestId("elig-language-hindi");
    const add = screen.getByTestId("elig-language-add-select");
    expect(within(add).queryByText("Hindi")).toBeNull(); // already chosen
    fireEvent.change(add, { target: { value: "marathi" } });
    fireEvent.click(screen.getByTestId("elig-language-add"));
    const marathi = screen.getByTestId("elig-language-marathi");
    fireEvent.click(within(marathi).getByLabelText("Speak"));
    fireEvent.change(within(marathi).getByLabelText("Marathi studied up to"), { target: { value: "class_10" } });
    fireEvent.click(within(screen.getByTestId("elig-language-hindi")).getByRole("button", { name: "Remove Hindi" }));
    fireEvent.click(screen.getByTestId("elig-languages-save"));
    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/profile/languages", {
      items: [{ language: "marathi", can_read: null, can_write: null, can_speak: true, studied_at_level: "class_10" }],
    }));
    expect(await screen.findByText("Languages saved.")).toBeTruthy();
  });
});

describe("Subjects and course duration (L2)", () => {
  const record = { id: "e1", level: "graduation", subjects: ["physics"], duration_years: null };

  test("searches the controlled list (no free text) and saves", async () => {
    const onSave = jest.fn().mockResolvedValue({});
    render(<SubjectsEditor record={record} onSave={onSave} onCancel={() => {}} apiClient={client()} />);
    await screen.findByTestId("subjects-editor-e1");
    fireEvent.change(screen.getByTestId("subjects-search"), { target: { value: "stat" } });
    expect(screen.queryByRole("button", { name: "+ Mathematics" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "+ Statistics" }));
    fireEvent.change(screen.getByTestId("subjects-duration"), { target: { value: "4" } });
    fireEvent.click(screen.getByTestId("subjects-save"));
    await waitFor(() => expect(onSave).toHaveBeenCalledWith({ subjects: ["physics", "statistics"], duration_years: 4 }));
  });

  test("empty values keep working; a bad duration blocks the save", async () => {
    const onSave = jest.fn().mockResolvedValue({});
    render(<SubjectsEditor record={record} onSave={onSave} onCancel={() => {}} apiClient={client()} />);
    await screen.findByTestId("subjects-editor-e1");
    fireEvent.click(screen.getByRole("button", { name: "Remove Physics" }));
    fireEvent.change(screen.getByTestId("subjects-duration"), { target: { value: "11" } });
    expect(screen.getByTestId("subjects-save")).toBeDisabled();
    fireEvent.change(screen.getByTestId("subjects-duration"), { target: { value: "" } });
    fireEvent.click(screen.getByTestId("subjects-save"));
    await waitFor(() => expect(onSave).toHaveBeenCalledWith({ subjects: [], duration_years: null }));
    expect(durationError("3.5")).toBeNull();
    expect(describeSubjects({ subjects: ["computer_science"], duration_years: 4 }, OPTIONS.subjects)).toBe("Subjects: Computer science · 4-year course");
    expect(describeSubjects({ subjects: [], duration_years: null })).toBe("");
  });

  test("education records get a Subjects action that uses the store", async () => {
    const updateSubjects = jest.fn().mockResolvedValue({});
    const store = {
      items: [{ id: "e1", level: "graduation", degree: "B.Sc.", subjects: ["physics"], duration_years: 3 }],
      loading: false, error: null, reload: jest.fn(), create: jest.fn(), update: jest.fn(), remove: jest.fn(),
      searchFormulas: jest.fn(), updateSubjects,
    };
    jest.spyOn(require("../hooks/useEligibilityProfile"), "useEligibilityOptions").mockReturnValue({ options: OPTIONS, loading: false, error: null });
    render(<EducationRecordsEditor store={store} />);
    expect(screen.getByTestId("subjects-summary-e1")).toHaveTextContent("3-year course");
    fireEvent.click(screen.getByRole("button", { name: /Subjects and course duration/ }));
    await act(async () => { fireEvent.click(await screen.findByTestId("subjects-save")); });
    expect(updateSubjects).toHaveBeenCalledWith("e1", { subjects: ["physics"], duration_years: 3 });
  });
});

describe("profile deep links (U1)", () => {
  test("every requirements field maps to a section; eligibility fields to their element", () => {
    expect(profileFieldHref("marital_status")).toBe("/app/profile?field=marital_status");
    expect(profileTarget("languages")).toEqual({ section: "eligibility-details", elementId: "elig-languages" });
    expect(profileTarget("subjects")).toEqual({ section: "education", elementId: null });
    expect(profileTarget("nope")).toBeNull();
    expect(profileFieldHref("nope")).toBe("/app/profile");
  });
});
