/** Typed experience vocabularies (ELIG-1). Mirrors app/backend/app/eligibility/experience.py. */
export const EXPERIENCE_TYPE_OPTIONS = [
  ["lending_credit", "Lending / credit"], ["risk_management", "Risk management"], ["treasury", "Treasury"],
  ["audit_compliance", "Audit / compliance"], ["vc_pe_debt", "VC / PE / debt funds"],
  ["retail_lending_only", "Retail lending only"], ["legal_law_officer", "Law officer"],
  ["advocate_practice", "Practice as advocate"], ["recovery", "Recovery"],
  ["contract_management", "Contract management"], ["translation_rajbhasha", "Translation / Rajbhasha"],
  ["it_systems", "IT systems"], ["ai_ml", "AI / ML"], ["web_app_dev", "Web / app development"],
  ["rdbms_sql", "Databases / SQL"], ["it_security", "IT security"], ["it_infra_network", "IT infrastructure / network"],
  ["research_teaching", "Research / teaching"], ["other", "Other"],
];
export const ROLE_LEVEL_OPTIONS = [["officer", "Officer"], ["clerical", "Clerical"], ["other", "Other"]];
export const EMPLOYMENT_BASIS_OPTIONS = [
  ["permanent", "Permanent"], ["direct_contract", "Contract (direct)"], ["third_party", "Third-party / outsourced"],
  ["self_employed", "Self-employed"],
];
export const ORGANISATION_KIND_OPTIONS = [
  ["scb", "Scheduled commercial bank"], ["aifi", "All-India financial institution"], ["rbi", "RBI"], ["sebi", "SEBI"],
  ["psu_insurer", "Public-sector insurer"], ["nbfc", "NBFC"], ["fintech", "Fintech"], ["mfi", "Microfinance institution"],
  ["cpse", "Central PSU"], ["government", "Government"], ["court_tribunal", "Court / tribunal"], ["private", "Private company"],
  ["startup_dpiit", "DPIIT-recognised startup"], ["other", "Other"],
];
export const labelFor = (options, value) => (options.find(([v]) => v === value) || [null, null])[1];
