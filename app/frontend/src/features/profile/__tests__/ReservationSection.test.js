import React from "react";
import { render, screen } from "@testing-library/react";
import { FormProvider, useForm } from "react-hook-form";
import ReservationSection from "../components/ReservationSection";

function Harness() {
  const methods = useForm({ defaultValues: { category: "obc", sub_category: "ncl", pwbd_status: "", ex_serviceman: true, govt_employee: false } });
  return <FormProvider {...methods}><ReservationSection /></FormProvider>;
}

describe("ReservationSection (ELIG-UI-AUDIT-FIX-1)", () => {
  it("no longer offers the legacy free-text Nationality and Service years inputs", () => {
    render(<Harness />);
    expect(screen.getByLabelText("Category")).toBeInTheDocument();
    expect(screen.queryByLabelText("Nationality")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Service years")).not.toBeInTheDocument();
    expect(screen.queryAllByRole("textbox")).toHaveLength(0);
    expect(screen.getByText(/under Eligibility details/)).toBeInTheDocument();
  });
});
