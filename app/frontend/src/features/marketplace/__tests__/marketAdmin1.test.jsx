/**
 * MARKET-ADMIN-1 — admin listing form (create and edit), add / remove mentor,
 * and the learner marketplace's empty state and direct-pay card. API mocked.
 */
import React from "react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

jest.mock("../../../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: false,
}));
jest.mock("../../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn(), put: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
jest.mock("../../../lib/authContext", () => ({
  useAuth: () => ({ user: { name: "Admin", role: "admin" }, isAuthed: true, logout: jest.fn() }),
}));

const { api } = require("../../../lib/api");
const { DIRECT_PAY_DISCLOSURE } = require("../directPay");
const { validateListing, listingPayload, kindOf, isHttpsUrl } = require("../ListingForm");
// Built at runtime so the linter's no-script-url rule stays quiet.
const JS_URL = ["javascript", "alert(1)"].join(":");

const EXAMS = [
  { slug: "upsc-cse", name: "UPSC Civil Services" },
  { slug: "ssc-cgl", name: "SSC CGL" },
];
const PROVIDERS = [{ id: "m1", full_name: "Meera Iyer", email: "meera@example.com", instructor_bio: "Polity", is_instructor: true }];
const DRAFT = {
  id: "c1", title: "Polity notes", status: "draft", price_inr: 199, total_enrollments: 0, language: "Hindi",
  listing_type: "notes", seller_name: "Asha Rao", seller_payment_url: "https://rzp.io/l/asha", exam_tags: ["upsc-cse"],
  delivery_model: "platform_course", instructor_id: "m1", short_description: "Short", original_price_inr: 400,
};
const BOOK = {
  id: "c2", title: "Indian Polity", status: "published", price_inr: 850, listing_type: "product",
  delivery_model: "affiliate_external", external_product_url: "https://store.example.com/polity", is_affiliate: true,
  affiliate_disclosure: "We earn a commission.", exam_tags: [],
};

let courses;
let providers;
let published;

function apiGet(path) {
  if (path === "/api/exams?limit=100") return Promise.resolve({ items: EXAMS });
  if (path === "/api/study/exams") return Promise.resolve({ items: [] });
  if (path.startsWith("/api/admin/marketplace/courses")) return Promise.resolve({ items: courses });
  if (path === "/api/admin/marketplace/providers") return Promise.resolve({ items: providers });
  if (path === "/api/admin/marketplace/providers/lookup?email=nikhil%40example.com") {
    return Promise.resolve({ user: { id: "u2", full_name: "Nikhil", email: "nikhil@example.com", is_instructor: false } });
  }
  if (path.startsWith("/api/admin/marketplace/providers/lookup")) return Promise.reject(new Error("No user has that email or phone"));
  if (path === "/api/admin/marketplace/kpis") return Promise.resolve({ counts: {} });
  if (path === "/api/marketplace/resources") return Promise.resolve({ items: published });
  const m = path.match(/^\/api\/marketplace\/resources\/([^/]+)$/);
  if (m) return Promise.resolve(published.find((r) => r.id === m[1]));
  if (path.endsWith("/access")) return Promise.resolve({ state: "not_enrolled" });
  return Promise.resolve({ items: [] });
}

beforeEach(() => {
  courses = [DRAFT, BOOK];
  providers = [...PROVIDERS];
  published = [];
  api.get.mockReset().mockImplementation(apiGet);
  api.post.mockReset().mockImplementation((path, body) => Promise.resolve({ course: { id: "new-1", status: "draft", ...body } }));
  api.put.mockReset().mockImplementation((path, body) => Promise.resolve({ course: { ...DRAFT, ...body }, provider: { id: "u2", ...body } }));
});

const set = (testId, value) => fireEvent.change(screen.getByTestId(testId), { target: { value } });

async function openListings() {
  const Admin = require("../../../pages/admin/Marketplace").default;
  render(<MemoryRouter><Admin /></MemoryRouter>);
  fireEvent.click(screen.getByTestId("mkt-tab-courses"));
  await screen.findByTestId("admin-course-c1");
}

const VALID = {
  kind: "notes", title: "Polity notes", short_description: "", description: "", exam_tags: [], price: "199",
  original_price: "", language: "Hindi", thumbnail_url: "", preview_url: "", seller_name: "Asha", seller_url: "https://rzp.io/l/a",
  instructor_id: "", external_url: "", is_affiliate: false, affiliate_disclosure: "", confirmed: true,
};

describe("form rules", () => {
  test("a complete notes listing has no errors", () => {
    expect(validateListing(VALID)).toEqual({});
  });
  test.each([
    [{ title: " " }, "title"],
    [{ price: "-1" }, "price"],
    [{ price: "9.5" }, "price"],
    [{ original_price: "100" }, "original_price"],
    [{ thumbnail_url: "http://x.example/t.png" }, "thumbnail_url"],
    [{ preview_url: JS_URL }, "preview_url"],
    [{ seller_url: JS_URL }, "seller_url"],
    [{ seller_url: "http://pay.example" }, "seller_url"],
    [{ seller_url: "" }, "seller_url"],
    [{ seller_name: "" }, "seller_name"],
    [{ confirmed: false }, "confirmed"],
    [{ kind: "book" }, "external_url"],
    [{ kind: "book", external_url: "http://store.example" }, "external_url"],
    [{ kind: "book", external_url: JS_URL }, "external_url"],
    [{ kind: "book", external_url: "https://store.example/b", is_affiliate: true }, "affiliate_disclosure"],
  ])("%j is rejected on %s", (over, field) => {
    expect(validateListing({ ...VALID, ...over })[field]).toBeTruthy();
  });
  test("a free listing needs no seller link, and a book needs no rights tick unless a seller is named", () => {
    expect(validateListing({ ...VALID, price: "0", seller_name: "", seller_url: "" })).toEqual({});
    const book = { ...VALID, kind: "book", external_url: "https://store.example/b", seller_name: "", seller_url: "", confirmed: false };
    expect(validateListing(book)).toEqual({});
    expect(validateListing({ ...book, seller_name: "Asha" }).confirmed).toBeTruthy();
  });
  test("https rule and kind detection", () => {
    expect(isHttpsUrl("https://a.example/x")).toBe(true);
    expect(isHttpsUrl(JS_URL)).toBe(false);
    expect(kindOf(BOOK)).toBe("book");
    expect(kindOf(DRAFT)).toBe("notes");
    expect(kindOf({ listing_type: null })).toBe("product");
  });
  test("a book is saved as a product with the external delivery model", () => {
    const body = listingPayload({ ...VALID, kind: "book", external_url: " https://store.example/b ", seller_name: "", seller_url: "" }, { editing: false });
    expect(body).toMatchObject({ listing_type: "product", delivery_model: "affiliate_external", external_product_url: "https://store.example/b", is_affiliate: false });
    expect(body).not.toHaveProperty("seller_payment_url");
  });
  test("editing sends empty strings so cleared fields are cleared", () => {
    const body = listingPayload({ ...VALID, seller_name: "Asha" }, { editing: true });
    expect(body).toMatchObject({ thumbnail_url: "", instructor_id: "", external_product_url: "", original_price_inr: 0, delivery_model: "platform_course" });
  });
});

describe("admin: new listing", () => {
  test("the button opens the form, which refuses to save until it is valid", async () => {
    await openListings();
    expect(screen.queryByTestId("listing-form")).toBeNull();
    fireEvent.click(screen.getByTestId("new-listing-btn"));
    const form = screen.getByTestId("listing-form");
    expect(within(form).getByRole("heading").textContent).toBe("New listing");
    fireEvent.click(screen.getByTestId("lf-save"));
    expect(screen.getByTestId("lf-title-error").textContent).toMatch(/title/);
    expect(screen.getByTestId("lf-confirmed-error").textContent).toMatch(/Confirm/);
    expect(api.post).not.toHaveBeenCalled();

    set("lf-title", "Economy notes");
    set("lf-price", "299");
    set("lf-seller-name", "Asha Rao");
    set("lf-seller-url", JS_URL);
    fireEvent.click(screen.getByTestId("lf-confirm"));
    fireEvent.click(screen.getByTestId("lf-save"));
    expect(screen.getByTestId("lf-seller_url-error").textContent).toBe("Seller payment link must start with https:// or upi://pay?");
    expect(screen.getByTestId("lf-seller-url").getAttribute("aria-invalid")).toBe("true");
    expect(api.post).not.toHaveBeenCalled();
  });

  test("a valid notes listing is created as a draft with picked exam tags and instructor", async () => {
    await openListings();
    fireEvent.click(screen.getByTestId("new-listing-btn"));
    set("lf-title", "Economy notes");
    set("lf-short", "Crisp notes");
    set("lf-price", "299");
    set("lf-original-price", "499");
    set("lf-language", "English");
    set("lf-thumbnail", "https://cdn.example.com/t.png");
    set("lf-preview", "https://cdn.example.com/sample.pdf");
    set("lf-seller-name", " Asha Rao ");
    set("lf-seller-url", "upi://pay?pa=asha@okaxis");
    fireEvent.click(await screen.findByTestId("lf-exam-upsc-cse"));
    expect(screen.getByTestId("lf-exam-chip-upsc-cse").textContent).toContain("UPSC Civil Services");
    await screen.findByText("Meera Iyer");
    set("lf-instructor", "m1");
    fireEvent.click(screen.getByTestId("lf-confirm"));
    fireEvent.click(screen.getByTestId("lf-save"));

    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    expect(api.post).toHaveBeenCalledWith("/api/admin/marketplace/courses", {
      title: "Economy notes", listing_type: "notes", short_description: "Crisp notes", exam_tags: ["upsc-cse"],
      price_inr: 299, original_price_inr: 499, language: "English", thumbnail_url: "https://cdn.example.com/t.png",
      preview_video_url: "https://cdn.example.com/sample.pdf", seller_name: "Asha Rao",
      seller_payment_url: "upi://pay?pa=asha@okaxis", seller_rights_confirmed: true, instructor_id: "m1",
      delivery_model: "platform_course", is_affiliate: false,
    });
    expect((await screen.findByTestId("listing-notice")).textContent).toMatch(/saved as a draft/);
    expect(screen.queryByTestId("listing-form")).toBeNull();
  });

  test("the exam picker has no free-text entry: only registry exams can be chosen", async () => {
    await openListings();
    fireEvent.click(screen.getByTestId("new-listing-btn"));
    await screen.findByTestId("lf-exam-ssc-cgl");
    set("lf-exam-search", "made up exam");
    expect(within(screen.getByTestId("lf-exam-list")).queryAllByRole("checkbox")).toHaveLength(0);
    expect(screen.getByTestId("lf-exam-list").textContent).toBe("No exam matches.");
    fireEvent.keyDown(screen.getByTestId("lf-exam-search"), { key: "Enter" });
    expect(screen.queryByTestId("lf-exam-selected")).toBeNull();
  });

  test("a book asks for its link and, when affiliate, a disclosure", async () => {
    await openListings();
    fireEvent.click(screen.getByTestId("new-listing-btn"));
    expect(screen.queryByTestId("lf-book-fields")).toBeNull();
    set("lf-kind", "book");
    set("lf-title", "Indian Polity");
    set("lf-price", "850");
    fireEvent.click(screen.getByTestId("lf-affiliate"));
    fireEvent.click(screen.getByTestId("lf-save"));
    expect(screen.getByTestId("lf-external_url-error")).toBeTruthy();
    expect(screen.getByTestId("lf-affiliate_disclosure-error")).toBeTruthy();
    expect(api.post).not.toHaveBeenCalled();
    set("lf-external-url", "https://store.example.com/polity");
    set("lf-disclosure", "We earn a commission.");
    fireEvent.click(screen.getByTestId("lf-save"));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    expect(api.post.mock.calls[0][1]).toMatchObject({
      listing_type: "product", delivery_model: "affiliate_external", external_product_url: "https://store.example.com/polity",
      is_affiliate: true, affiliate_disclosure: "We earn a commission.", seller_rights_confirmed: false,
    });
  });

  test("an API refusal is shown and the form stays open", async () => {
    api.post.mockRejectedValueOnce(new Error("Seller confirmed they own or are licensed to sell this content"));
    await openListings();
    fireEvent.click(screen.getByTestId("new-listing-btn"));
    set("lf-title", "Free primer");
    fireEvent.click(screen.getByTestId("lf-confirm"));
    fireEvent.click(screen.getByTestId("lf-save"));
    expect((await screen.findByTestId("lf-error")).textContent).toMatch(/licensed/);
    expect(screen.getByTestId("listing-form")).toBeTruthy();
  });
});

describe("admin: edit listing", () => {
  test("every row has Edit, Publish and Archive as before", async () => {
    await openListings();
    expect(screen.getByTestId("edit-listing-c1").textContent).toBe("Edit");
    expect(screen.getByTestId("edit-listing-c2")).toBeTruthy();
    expect(screen.getByTestId("publish-c1")).toBeTruthy();
    expect(screen.getByTestId("archive-c2")).toBeTruthy();
    expect(within(screen.getByTestId("admin-course-c2")).getByText("Book")).toBeTruthy();
  });

  test("edit opens the same form prefilled and saves with PUT", async () => {
    await openListings();
    fireEvent.click(screen.getByTestId("edit-listing-c1"));
    const form = within(screen.getByTestId("admin-course-c1")).getByTestId("listing-form");
    expect(within(form).getByRole("heading").textContent).toBe("Edit listing");
    expect(screen.getByTestId("lf-title").value).toBe("Polity notes");
    expect(screen.getByTestId("lf-kind").value).toBe("notes");
    expect(screen.getByTestId("lf-seller-url").value).toBe("https://rzp.io/l/asha");
    expect(screen.getByTestId("lf-original-price").value).toBe("400");
    expect(screen.getByTestId("lf-confirm").checked).toBe(false);

    set("lf-title", "Polity notes 2027");
    set("lf-original-price", "");
    fireEvent.click(screen.getByTestId("lf-save"));
    expect(screen.getByTestId("lf-confirmed-error")).toBeTruthy();
    expect(api.put).not.toHaveBeenCalled();
    fireEvent.click(screen.getByTestId("lf-confirm"));
    fireEvent.click(screen.getByTestId("lf-save"));

    await waitFor(() => expect(api.put).toHaveBeenCalledTimes(1));
    const [path, body] = api.put.mock.calls[0];
    expect(path).toBe("/api/admin/marketplace/courses/c1");
    expect(body).toMatchObject({
      title: "Polity notes 2027", listing_type: "notes", price_inr: 199, original_price_inr: 0, exam_tags: ["upsc-cse"],
      seller_name: "Asha Rao", seller_payment_url: "https://rzp.io/l/asha", seller_rights_confirmed: true, instructor_id: "m1",
    });
    await waitFor(() => expect(screen.queryByTestId("listing-form")).toBeNull());
    expect(within(screen.getByTestId("admin-course-c1")).getByText("Polity notes 2027")).toBeTruthy();
  });

  test("a book opens as a book with its link and disclosure", async () => {
    await openListings();
    fireEvent.click(screen.getByTestId("edit-listing-c2"));
    expect(screen.getByTestId("lf-kind").value).toBe("book");
    expect(screen.getByTestId("lf-external-url").value).toBe("https://store.example.com/polity");
    expect(screen.getByTestId("lf-affiliate").checked).toBe(true);
    expect(screen.getByTestId("lf-disclosure").value).toBe("We earn a commission.");
    fireEvent.click(screen.getByTestId("lf-cancel"));
    expect(screen.queryByTestId("listing-form")).toBeNull();
  });
});

describe("admin: mentors and sellers", () => {
  async function openProviders() {
    const Admin = require("../../../pages/admin/Marketplace").default;
    render(<MemoryRouter><Admin /></MemoryRouter>);
    fireEvent.click(screen.getByTestId("mkt-tab-providers"));
    await screen.findByTestId("provider-m1");
  }

  test("add a mentor by email: exact lookup, then name, bio and photo", async () => {
    await openProviders();
    fireEvent.click(screen.getByTestId("add-mentor-btn"));
    const dialog = screen.getByTestId("add-mentor-dialog");
    expect(dialog.getAttribute("role")).toBe("dialog");
    expect(screen.queryByTestId("am-details")).toBeNull();
    set("am-query", " nikhil@example.com ");
    fireEvent.click(screen.getByTestId("am-lookup"));
    expect((await screen.findByTestId("am-found")).textContent).toBe("nikhil@example.com");
    expect(screen.getByTestId("am-name").value).toBe("Nikhil");

    set("am-name", "Nikhil Verma");
    set("am-bio", "CSAT mentor");
    set("am-topics", "CSAT, Quant , csat");
    set("am-avatar", "http://cdn.example.com/n.png");
    expect(screen.getByTestId("am-avatar-error")).toBeTruthy();
    expect(screen.getByTestId("am-save").disabled).toBe(true);
    set("am-avatar", "https://cdn.example.com/n.png");
    providers = [...PROVIDERS, { id: "u2", full_name: "Nikhil Verma", email: "nikhil@example.com", is_instructor: true }];
    fireEvent.click(screen.getByTestId("am-save"));

    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/admin/marketplace/providers/u2", {
      full_name: "Nikhil Verma", instructor_bio: "CSAT mentor", avatar_url: "https://cdn.example.com/n.png", is_instructor: true,
      instructor_topics: ["CSAT", "Quant"],
    }));
    expect(await screen.findByTestId("provider-u2")).toBeTruthy();
    expect(screen.getByTestId("providers-notice").textContent).toMatch(/Nikhil Verma is a mentor/);
    expect(screen.queryByTestId("add-mentor-dialog")).toBeNull();
  });

  test("topics are listed, prefilled on edit, and limited", async () => {
    providers = [{ ...PROVIDERS[0], instructor_topics: ["Polity", "Essay"] }];
    await openProviders();
    expect(screen.getByTestId("provider-topics-m1").textContent).toBe("PolityEssay");
    fireEvent.click(screen.getByTestId("provider-edit-m1"));
    expect(screen.getByTestId("am-topics").value).toBe("Polity, Essay");
    set("am-topics", Array.from({ length: 13 }, (_, i) => `t${i}`).join(","));
    expect(screen.getByTestId("am-topics-error").textContent).toMatch(/at most 12/);
    expect(screen.getByTestId("am-save").disabled).toBe(true);
    set("am-topics", "x".repeat(41));
    expect(screen.getByTestId("am-topics-error").textContent).toMatch(/40 characters/);
    set("am-topics", "");
    fireEvent.click(screen.getByTestId("am-save"));
    await waitFor(() => expect(api.put.mock.calls[0][1].instructor_topics).toEqual([]));
  });

  test("a phone number is looked up as a phone, and an unknown person shows an error and no form", async () => {
    await openProviders();
    fireEvent.click(screen.getByTestId("add-mentor-btn"));
    set("am-query", "+919800000009");
    fireEvent.click(screen.getByTestId("am-lookup"));
    expect((await screen.findByTestId("am-error")).textContent).toBe("No user has that email or phone");
    expect(api.get).toHaveBeenCalledWith("/api/admin/marketplace/providers/lookup?phone=%2B919800000009");
    expect(screen.queryByTestId("am-details")).toBeNull();
    expect(api.put).not.toHaveBeenCalled();
  });

  test("remove as mentor asks first, then calls the soft-remove route", async () => {
    const confirmSpy = jest.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
    api.post.mockImplementation(() => Promise.resolve({ provider_id: "m1", is_instructor: false, listings_unlinked: 1 }));
    await openProviders();
    fireEvent.click(screen.getByTestId("provider-remove-m1"));
    expect(api.post).not.toHaveBeenCalled();
    providers = [];
    fireEvent.click(screen.getByTestId("provider-remove-m1"));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/api/admin/marketplace/providers/m1/remove", {}));
    expect((await screen.findByTestId("providers-notice")).textContent).toMatch(/1 listing unlinked/);
    await waitFor(() => expect(screen.queryByTestId("provider-m1")).toBeNull());
    expect(confirmSpy.mock.calls[0][0]).toMatch(/listings stay/);
    confirmSpy.mockRestore();
  });
});

describe("learner marketplace", () => {
  const LISTING = {
    id: "p1", title: "Polity notes", provider: "Meera Iyer", type: "course", price: 299, rating: 0, students: 0,
    listing_type: "notes", seller_name: "Asha Rao", seller_payment_url: "https://rzp.io/l/asha", sections: [], reviews: [],
    description: "Full notes for GS2.", preview_url: "https://cdn.example.com/sample.pdf",
  };
  const BOOK_ITEM = {
    id: "p2", title: "Indian Polity", type: "course", price: 850, rating: 0, students: 0, listing_type: "product",
    delivery_model: "affiliate_external", external_url: "https://store.example.com/polity", is_affiliate: true,
    affiliate_disclosure: "We earn a commission.", sections: [], reviews: [],
  };

  function page(path, element, routePath) {
    return render(<MemoryRouter initialEntries={[path]}><Routes><Route path={routePath || path} element={element} /></Routes></MemoryRouter>);
  }

  test("with nothing published it says listings are being added and links to /sell", async () => {
    const Marketplace = require("../../../pages/Marketplace").default;
    page("/app/marketplace", <Marketplace />);
    expect(screen.queryByTestId("mkt-empty")).toBeNull(); // not while loading
    const empty = await screen.findByTestId("mkt-empty");
    expect(empty.textContent).toContain("Listings are being added — check back soon");
    const link = screen.getByTestId("mkt-sell-link");
    expect(link.textContent).toBe("Sell on Career Copilot");
    expect(link.getAttribute("href")).toBe("/sell");
    expect(screen.queryByText("No resources match this filter.")).toBeNull();
    expect(document.querySelectorAll('[data-testid^="mkt-p"]')).toHaveLength(0);
  });

  test("a failed load shows the error, not the empty state", async () => {
    api.get.mockImplementation(() => Promise.reject(new Error("down")));
    const Marketplace = require("../../../pages/Marketplace").default;
    page("/app/marketplace", <Marketplace />);
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(screen.queryByTestId("mkt-empty")).toBeNull();
  });

  test("a published listing replaces the empty state", async () => {
    published = [LISTING, BOOK_ITEM];
    const Marketplace = require("../../../pages/Marketplace").default;
    page("/app/marketplace", <Marketplace />);
    const card = await screen.findByTestId("mkt-p1");
    expect(within(card).getByTestId("mkt-direct-p1").textContent).toBe("Paid to the seller directly");
    expect(within(screen.getByTestId("mkt-p2")).getByTestId("mkt-external-p2").textContent).toBe("Sold on another site");
    expect(screen.queryByTestId("mkt-empty")).toBeNull();
    expect(screen.getByTestId("mkt-sell-link").textContent).toBe("List your notes or course");
    fireEvent.click(screen.getByTestId("mkt-filter-mentor_lecture"));
    expect(screen.getByText("No resources match this filter.")).toBeTruthy();
    expect(screen.queryByTestId("mkt-empty")).toBeNull();
  });

  test("a direct-pay listing shows the seller's link and disclaimer, never a Buy button", async () => {
    published = [LISTING];
    const ResourceDetail = require("../../../pages/ResourceDetail").default;
    page("/app/marketplace/p1", <ResourceDetail />, "/app/marketplace/:id");
    const pay = await screen.findByTestId("direct-pay-btn");
    expect(pay.textContent).toMatch(/^Pay seller directly/);
    expect(pay.getAttribute("href")).toBe("https://rzp.io/l/asha");
    expect(screen.getByTestId("direct-pay-btn-block").textContent).toContain(DIRECT_PAY_DISCLOSURE);
    expect(screen.queryByTestId("buy-btn")).toBeNull();
    expect(screen.queryByText(/^Buy/)).toBeNull();
    expect(screen.queryByText("Coming soon")).toBeNull();
    expect(screen.getByTestId("resource-about").textContent).toContain("Full notes for GS2.");
    expect(screen.getByTestId("resource-preview-link").getAttribute("href")).toBe("https://cdn.example.com/sample.pdf");
  });

  test("a book links to the store with the affiliate disclosure, and no Buy button", async () => {
    published = [BOOK_ITEM];
    const ResourceDetail = require("../../../pages/ResourceDetail").default;
    page("/app/marketplace/p2", <ResourceDetail />, "/app/marketplace/:id");
    const link = await screen.findByTestId("external-link");
    expect(link.getAttribute("href")).toBe("https://store.example.com/polity");
    expect(link.getAttribute("target")).toBe("_blank");
    expect(link.getAttribute("rel")).toBe("noopener noreferrer sponsored");
    expect(screen.getByTestId("affiliate-disclosure").textContent).toContain("We earn a commission.");
    expect(screen.getByTestId("external-note").textContent).toMatch(/does not sell, ship or refund/);
    expect(screen.queryByTestId("buy-btn")).toBeNull();
    expect(screen.queryByTestId("direct-pay-btn")).toBeNull();
  });

  test("a bad external link from the API is never rendered", async () => {
    published = [{ ...BOOK_ITEM, external_url: JS_URL }];
    const ResourceDetail = require("../../../pages/ResourceDetail").default;
    page("/app/marketplace/p2", <ResourceDetail />, "/app/marketplace/:id");
    await screen.findByTestId("resource-p2");
    expect(screen.queryByTestId("external-link")).toBeNull();
  });
});
