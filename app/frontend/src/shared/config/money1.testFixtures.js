// MONEY-1 shared fixtures for the payments-off / payments-on screen tests.
export const PAID_COURSE = {
  id: "c-paid", title: "Paid course", provider: "P", type: "course", price: 1500,
  rating: 4.5, students: 10, sections: [], reviews: [], refund_window_days: 7,
};
export const FREE_COURSE = { ...PAID_COURSE, id: "c-free", title: "Free course", price: 0 };
export const MENTOR = {
  id: "m1", name: "Asha Rao", headline: "UPSC mentor", rating: 4.8, sessions: 12,
  languages: ["English"], bio: "Bio", testimonials: [], price_per_hour: 999,
  availability: [{ day: "Mon", slots: ["10:00"] }],
};
export const SESSIONS = [
  { id: "s-paid", title: "Paid session", price: 299, booked: 1, capacity: 10, youBooked: false, mentorId: "m1",
    mentor: { id: "m1", name: "Asha Rao" }, at: "Mon", duration: "60m", platform: "Jitsi" },
  { id: "s-free", title: "Free session", price: 0, booked: 1, capacity: 10, youBooked: false, mentorId: "m1",
    mentor: { id: "m1", name: "Asha Rao" }, at: "Tue", duration: "60m", platform: "Jitsi" },
];
export function notesAtCap({ capEnforced }) {
  return {
    notes: [], count: 25, free_limit: 25, plan: "free", is_pro: false,
    ...(capEnforced === undefined ? {} : { cap_enforced: capEnforced }),
  };
}
export function apiGet(path) {
  if (path === "/api/marketplace/resources/c-paid") return Promise.resolve(PAID_COURSE);
  if (path === "/api/marketplace/resources/c-free") return Promise.resolve(FREE_COURSE);
  if (path.endsWith("/access")) return Promise.resolve({ state: "not_enrolled" });
  if (path === "/api/marketplace/mentors/m1") return Promise.resolve(MENTOR);
  if (path === "/api/community/mentor-sessions") return Promise.resolve({ items: SESSIONS });
  if (path === "/api/community/mentors") return Promise.resolve({ items: [] });
  return Promise.resolve({});
}
