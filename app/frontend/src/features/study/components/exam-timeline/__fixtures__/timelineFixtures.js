// Fixtures shaped like GET /api/study/plan/timeline (and /api/exams/:slug/timeline).
// TODAY is fixed so every countdown is deterministic.
export const TODAY = "2026-12-03";

// UPSC CSE 2026 — Prelims and Mains done, Personality Test in 4 days.
export const UPSC_CSE_2026 = {
  exam_context: { exam_name: "UPSC CSE", cycle: "UPSC CSE 2026", phase: "Personality Test", days_remaining: 4 },
  cycle_name: "UPSC CSE 2026",
  cycle_status: "active",
  notification_date: "2026-01-14",
  source_url: "https://upsc.gov.in/sites/default/files/Notif-CSP-26-engl.pdf",
  application_window: { start: "2026-01-14", end: "2026-02-03" },
  phases: [
    { id: "p1", name: "Prelims", kind: "objective_written", start: "2026-05-24", end: "2026-05-24", status: "done", is_target: false, order: 1 },
    { id: "p2", name: "Mains", kind: "descriptive_written", start: "2026-08-21", end: "2026-08-30", status: "done", is_target: false, order: 2 },
    { id: "p3", name: "Personality Test", kind: "interview", start: "2026-12-07", end: "2027-04-16", status: "upcoming", is_target: true, order: 3 },
  ],
  target: { phase: "Personality Test", phase_id: "p3", phase_kind: "interview", date: "2026-12-07", kind: "start", days: 4 },
  phase_bands: [
    { name: "Foundation", days: 30 }, { name: "Coverage", days: 30 }, { name: "Revision", days: 20 },
    { name: "Mock-intensive", days: 15 }, { name: "Final sprint", days: 5 },
  ],
};

// IBPS Clerk 2026 — Prelims done, Mains in 24 days → the 4-way split shows.
export const IBPS_CLERK_2026 = {
  exam_context: { exam_name: "IBPS Clerk", cycle: "IBPS Clerk 2026", phase: "Mains", days_remaining: 24 },
  cycle_name: "IBPS Clerk 2026",
  cycle_status: "active",
  notification_date: "2026-08-01",
  source_url: "https://www.ibps.in/crp-clerk-xvi.pdf",
  application_window: { start: "2026-08-01", end: "2026-08-21" },
  phases: [
    { id: "c1", name: "Prelims", kind: "objective_written", start: "2026-10-04", end: "2026-10-11", status: "done", is_target: false, order: 1 },
    { id: "c2", name: "Mains", kind: "objective_written", start: "2026-12-27", end: "2026-12-27", status: "upcoming", is_target: true, order: 2 },
  ],
  target: { phase: "Mains", phase_id: "c2", phase_kind: "objective_written", date: "2026-12-27", kind: "start", days: 24 },
  phase_bands: [
    { name: "Foundation", days: 36 }, { name: "Coverage", days: 36 }, { name: "Revision", days: 24 },
    { name: "Mock-intensive", days: 18 }, { name: "Final sprint", days: 6 },
  ],
};

// PFRDA Grade A 2026 — Phase I and II done, Interview not yet dated.
export const PFRDA_GRADE_A_2026 = {
  exam_context: { exam_name: "PFRDA Grade A", cycle: "PFRDA Grade A 2026", phase: null, days_remaining: null },
  cycle_name: "PFRDA Grade A 2026",
  cycle_status: "active",
  notification_date: "2026-07-10",
  source_url: "https://www.pfrda.org.in/recruitment-2026.pdf",
  application_window: null,
  phases: [
    { id: "f1", name: "Phase I", kind: "objective_written", start: "2026-09-06", end: "2026-09-06", status: "done", is_target: false, order: 1 },
    { id: "f2", name: "Phase II", kind: "mixed_written", start: "2026-10-18", end: "2026-10-18", status: "done", is_target: false, order: 2 },
    { id: "f3", name: "Interview", kind: "interview", start: null, end: null, status: "tba", is_target: false, order: 3 },
  ],
  target: null,
  phase_bands: [],
};
