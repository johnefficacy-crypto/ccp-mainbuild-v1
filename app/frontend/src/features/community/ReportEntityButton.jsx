import React, { useState } from "react";
import PropTypes from "prop-types";
import { api } from "../../lib/api";
import useApiAction from "../../lib/hooks/useApiAction";
import { FieldButton, FieldDrawer, FieldFieldGroup, FieldTextarea } from "./ui";

// Reports a learner-created channel or study group into the moderation queue
// (the same queue every other community report lands in).
export default function ReportEntityButton({ entityType, entityId, label, testId }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const { run, busy } = useApiAction();
  const ready = reason.trim().length >= 4;

  async function submit() {
    if (!ready) return;
    await run({
      action: () =>
        api.post("/api/moderation/report", { entity_type: entityType, entity_id: entityId, reason: reason.trim() }),
      successMessage: "Thanks — our moderators will take a look.",
      errorMessage: "Could not send your report. Please try again.",
      onSuccess: () => {
        setReason("");
        setOpen(false);
      },
    });
  }

  return (
    <>
      <FieldButton variant="ghost" size="xs" onClick={() => setOpen(true)} data-testid={testId}>
        Report
      </FieldButton>
      <FieldDrawer
        open={open}
        onClose={() => setOpen(false)}
        title={`Report ${label}`}
        footer={
          <div className="flex justify-end gap-2">
            <FieldButton variant="secondary" size="sm" onClick={() => setOpen(false)}>
              Cancel
            </FieldButton>
            <FieldButton
              variant="primary"
              size="sm"
              onClick={submit}
              disabled={busy || !ready}
              data-testid={`${testId}-submit`}
            >
              {busy ? "Sending…" : "Send report"}
            </FieldButton>
          </div>
        }
      >
        <FieldFieldGroup label="What's wrong?" hint="A moderator reads every report.">
          <FieldTextarea
            rows={4}
            maxLength={2000}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Spam, abuse, misleading information…"
            aria-label="Reason for reporting"
            data-testid={`${testId}-reason`}
          />
        </FieldFieldGroup>
      </FieldDrawer>
    </>
  );
}

ReportEntityButton.propTypes = {
  entityType: PropTypes.oneOf(["community_channel", "study_group"]).isRequired,
  entityId: PropTypes.string.isRequired,
  label: PropTypes.string.isRequired,
  testId: PropTypes.string.isRequired,
};
