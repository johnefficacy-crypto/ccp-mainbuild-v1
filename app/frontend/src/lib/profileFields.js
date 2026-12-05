export const CATEGORY_OPTIONS = ["general", "obc", "sc", "st", "ews"];
// OBC certificates distinguish the non-creamy layer, which most notifications require for OBC relaxations.
export const SUB_CATEGORY_OPTIONS = [{ value: "ncl", label: "Non-creamy layer" }, { value: "creamy_layer", label: "Creamy layer" }];

export const GENDER_OPTIONS = [
  { value: "", label: "Not provided" },
  { value: "female", label: "Female" },
  { value: "male", label: "Male" },
  { value: "other", label: "Other" },
];

export const PWBD_OPTIONS = [
  "none",
  "orthopedic",
  "visual",
  "hearing",
  "intellectual",
  "multiple",
  "other",
];

export const MARITAL_STATUS_OPTIONS = ["not_provided", "single", "married", "divorced", "widowed"];

export const EDUCATION_LEVEL_OPTIONS = [
  "10th",
  "12th",
  "diploma",
  "graduation",
  "post_graduation",
  "phd",
  "other",
];

export const EDUCATION_MODE_OPTIONS = ["regular", "distance", "open_school", "online", "other"];

export const MARKS_TYPE_OPTIONS = ["percentage", "cgpa"];

export const EXAM_FAMILY_OPTIONS = [
  "upsc",
  "ssc",
  "banking",
  "railway",
  "state_psc",
  "defence",
  "teaching",
  "insurance",
  "regulatory_bodies",
  "other",
];

export const EXAM_OPTIONS = EXAM_FAMILY_OPTIONS;

export const SECTOR_OPTIONS = [
  "administration",
  "finance",
  "education",
  "law_enforcement",
  "healthcare",
  "engineering",
  "it",
  "clerical",
  "operations",
  "other",
];

export const PREPARATION_MODE_OPTIONS = ["full_time", "part_time", "student", "working_professional"];
export const CERTIFICATION_TYPE_OPTIONS = ["ca", "cs", "cma", "ctet", "tet", "gate", "net", "set", "typing", "stenography", "iti_trade", "computer_certificate", "other"];
export const EXPERIENCE_SECTOR_OPTIONS = ["government", "psu", "private", "banking", "insurance", "education", "healthcare", "it", "finance", "legal", "other"];

export const INDIAN_STATE_OPTIONS = [
  "andhra_pradesh", "arunachal_pradesh", "assam", "bihar", "chhattisgarh", "goa", "gujarat", "haryana",
  "himachal_pradesh", "jharkhand", "karnataka", "kerala", "madhya_pradesh", "maharashtra", "manipur", "meghalaya",
  "mizoram", "nagaland", "odisha", "punjab", "rajasthan", "sikkim", "tamil_nadu", "telangana", "tripura",
  "uttar_pradesh", "uttarakhand", "west_bengal", "andaman_and_nicobar_islands", "chandigarh",
  "dadra_and_nagar_haveli_and_daman_and_diu", "delhi", "jammu_and_kashmir", "ladakh", "lakshadweep", "puducherry",
];
