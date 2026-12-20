import React, { useState } from "react";
import PropTypes from "prop-types";
import { api } from "../../lib/api";
import useApiAction from "../../lib/hooks/useApiAction";
import useExamOptions from "../../shared/hooks/useExamOptions";
import { communityErrorMessage } from "./communityErrors";
import { FieldButton, FieldDrawer, FieldFieldGroup, FieldInput, FieldTextarea } from "./ui";

const SELECT_CLASS =
  "w-full h-9 px-3 rounded-md border border-field-line bg-field-canvas text-[13px] text-field-ink focus:outline-none focus:border-field-accent focus:ring-1 focus:ring-field-accent/40";

// Create a study group, or — when `group` is passed — edit the name and
// description of one you own. Exam, visibility and size are set once, at
// creation.
export default function CreateGroupForm({ group, onClose, onSaved }) {
  const editing = Boolean(group);
  const [name, setName] = useState(group?.name || "");
  const [description, setDescription] = useState(group?.description || "");
  const [exam, setExam] = useState("");
  const [visibility, setVisibility] = useState("public");
  const [maxMembers, setMaxMembers] = useState("50");
  const [error, setError] = useState(null);
  const examOptions = useExamOptions();
  const { run, busy } = useApiAction();

  function localError() {
    const n = name.trim().length;
    if (n < 3 || n > 60) return "Names must be 3 to 60 characters long.";
    if (description.trim().length > 300) return "Descriptions can be at most 300 characters long.";
    const size = Number(maxMembers);
    if (!editing && (!Number.isInteger(size) || size < 2 || size > 200)) return "A group can have 2 to 200 members.";
    return null;
  }

  async function submit() {
    const problem = localError();
    if (problem) {
      setError(problem);
      return;
    }
    setError(null);
    const base = { name: name.trim(), description: description.trim() };
    const result = await run({
      action: () =>
        editing
          ? api.patch(`/api/community/groups/${group.id}`, base)
          : api.post("/api/community/groups", {
              ...base,
              exam: exam || null,
              visibility,
              max_members: Number(maxMembers),
            }),
      successMessage: editing ? "Group updated." : "Group created.",
      errorMessage: editing ? "Could not update the group." : "Could not create the group.",
    });
    if (result.ok) {
      onSaved(result.data?.group);
      onClose();
    } else if (!result.cancelled) {
      setError(communityErrorMessage(result.error, "group"));
    }
  }

  return (
    <FieldDrawer
      open
      onClose={onClose}
      title={editing ? "Edit group" : "Create a group"}
      width={520}
      footer={
        <div className="flex justify-end gap-2">
          <FieldButton variant="secondary" size="sm" onClick={onClose}>
            Cancel
          </FieldButton>
          <FieldButton variant="primary" size="sm" onClick={submit} disabled={busy} data-testid="group-form-submit">
            {busy ? "Saving…" : editing ? "Save changes" : "Create group"}
          </FieldButton>
        </div>
      }
    >
      <div className="space-y-4" data-testid="group-form">
        <FieldFieldGroup label="Group name" hint="3 to 60 characters.">
          <FieldInput
            value={name}
            maxLength={60}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Polity sprint"
            aria-label="Group name"
            data-testid="group-form-name"
          />
        </FieldFieldGroup>
        <FieldFieldGroup label="Description" hint={`${description.length} / 300`}>
          <FieldTextarea
            rows={3}
            maxLength={300}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="What the group studies and how often it meets."
            aria-label="Group description"
            data-testid="group-form-description"
          />
        </FieldFieldGroup>
        {editing ? null : (
          <>
            <FieldFieldGroup label="Target exam" hint="Optional.">
              <select
                value={exam}
                onChange={(e) => setExam(e.target.value)}
                className={SELECT_CLASS}
                aria-label="Target exam"
                data-testid="group-form-exam"
              >
                <option value="">No specific exam</option>
                {examOptions.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </FieldFieldGroup>
            <FieldFieldGroup
              label="Who can join"
              hint={
                visibility === "public"
                  ? "Anyone can find and join this group."
                  : "Only people you share the link with can find it."
              }
            >
              <select
                value={visibility}
                onChange={(e) => setVisibility(e.target.value)}
                className={SELECT_CLASS}
                aria-label="Who can join"
                data-testid="group-form-visibility"
              >
                <option value="public">Public</option>
                <option value="invite">Invite link</option>
              </select>
            </FieldFieldGroup>
            <FieldFieldGroup label="Maximum members" hint="2 to 200.">
              <FieldInput
                type="number"
                min={2}
                max={200}
                value={maxMembers}
                onChange={(e) => setMaxMembers(e.target.value)}
                aria-label="Maximum members"
                data-testid="group-form-max-members"
              />
            </FieldFieldGroup>
          </>
        )}
        {error ? (
          <div
            role="alert"
            className="rounded-md border border-field-danger/30 bg-field-danger-soft p-3 text-[12px] text-field-danger"
            data-testid="group-form-error"
          >
            {error}
          </div>
        ) : null}
      </div>
    </FieldDrawer>
  );
}

CreateGroupForm.propTypes = {
  group: PropTypes.shape({
    id: PropTypes.string.isRequired,
    name: PropTypes.string,
    description: PropTypes.string,
  }),
  onClose: PropTypes.func.isRequired,
  onSaved: PropTypes.func.isRequired,
};
