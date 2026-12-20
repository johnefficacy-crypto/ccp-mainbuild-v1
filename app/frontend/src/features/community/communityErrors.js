// COMM-1 — plain-word copy for the coded errors the create / edit endpoints
// return. The server sends a message too; these win so the wording stays
// consistent across the channel and group forms.
const COPY = {
  rate_limited: (noun) => `You've reached the limit of 3 new ${noun}s in 7 days. Try again in a few days.`,
  name_taken: (noun) => `That name is already in use. Pick a different name for your ${noun}.`,
  invalid_name: () => "Names must be 3 to 60 characters long.",
  invalid_description: () => "Descriptions can be at most 300 characters long.",
  anonymous_not_allowed: (noun) => `Create an account to start a ${noun}. Guest sessions can't create one.`,
  invalid_max_members: () => "A group can have 2 to 200 members.",
  invalid_exam: () => "Pick an exam from the list.",
  invalid_visibility: () => "Choose public or invite link.",
  not_owner: (noun) => `Only the person who created this ${noun} can change it.`,
  not_editable: (noun) => `This ${noun} is no longer open, so it can't be changed.`,
  space_not_found: () => "This space isn't available right now.",
  group_full: () => "This group is full.",
};

export function communityErrorMessage(error, noun = "group") {
  const copy = COPY[error?.code];
  if (copy) return copy(noun);
  return error?.message || "Something went wrong. Please try again.";
}
