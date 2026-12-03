import React from "react";
import { useFormContext } from "react-hook-form";
import { InputField } from "../../../shared/ui/core";
import { Grid, Section } from "./shared";
import EducationRecordsEditor from "./EducationRecordsEditor";

export default function EducationSection() {
  const { register, formState: { errors, touchedFields } } = useFormContext();
  const err = (k) => (touchedFields[k] ? errors[k]?.message : undefined);
  return (
    <>
      <Section title="Qualifications" helper="Add each qualification with marks exactly as printed. Eligibility is checked against these records.">
        <EducationRecordsEditor />
      </Section>
      <Section title="Highest qualification" helper="A quick summary used for recommendations.">
        <Grid>
          <InputField label="Education level" {...register("education_level")} />
          <InputField label="Qualification" {...register("qualification")} />
          <InputField label="Stream" {...register("stream")} />
          <InputField label="Passing year" {...register("qualification_year")} error={err("qualification_year")} />
          <InputField label="Percentage" {...register("percentage")} />
          <InputField label="CGPA" {...register("cgpa")} />
        </Grid>
      </Section>
    </>
  );
}
