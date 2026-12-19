/**
 * LIST-1 — "Pay the seller directly" listings with PAYMENTS_ENABLED off.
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
  useAuth: () => ({ user: { name: "Asha", role: "user" }, isAuthed: true, logout: jest.fn() }),
}));

const { api } = require("../../../lib/api");
// Built at runtime so the linter's no-script-url rule stays quiet.
const JS_URL = ["javascript", "alert(1)"].join(":");
const {
  DIRECT_PAY_DISCLOSURE,
  DirectPayButton,
  isDirectPay,
  isValidSellerUrl,
  upiIdFrom,
} = require("../directPay");

const BASE = { provider: "P", type: "course", rating: 4.5, students: 10, sections: [], reviews: [], refund_window_days: 7 };
const ITEMS = {
  "c-direct": { ...BASE, id: "c-direct", title: "Polity notes", price: 299, listing_type: "notes", seller_name: "Asha Rao", seller_payment_url: "https://rzp.io/l/asha" },
  "c-upi": { ...BASE, id: "c-upi", title: "Mains clinic", price: 499, listing_type: "mentor_lecture", seller_name: "Ravi K", seller_payment_url: "upi://pay?pa=ravi@okaxis&pn=Ravi%20K&am=499" },
  "c-nolink": { ...BASE, id: "c-nolink", title: "Paid course", price: 1500, listing_type: "product" },
  "c-free": { ...BASE, id: "c-free", title: "Free primer", price: 0, listing_type: "notes" },
};

function apiGet(path) {
  const m = path.match(/^\/api\/marketplace\/resources\/([^/]+)$/);
  if (m) return Promise.resolve(ITEMS[m[1]]);
  if (path.endsWith("/access")) return Promise.resolve({ state: "not_enrolled" });
  if (path === "/api/marketplace/resources") return Promise.resolve({ items: Object.values(ITEMS) });
  if (path === "/api/marketplace/mentors/m1") {
    return Promise.resolve({
      id: "m1", name: "Asha Rao", headline: "UPSC mentor", rating: 4.8, sessions: 12, languages: ["English"],
      bio: "Bio", testimonials: [], price_per_hour: 299, availability: [],
      courses: [
        { id: "mc-1", title: "Essay lecture", price_inr: 299, status: "published", listing_type: "mentor_lecture", seller_name: "Asha Rao", seller_payment_url: "https://rzp.io/l/essay" },
        { id: "mc-2", title: "Unlinked lecture", price_inr: 199, status: "published", listing_type: "mentor_lecture" },
      ],
    });
  }
  if (path === "/api/community/mentor-sessions") {
    return Promise.resolve({
      items: [
        { id: "s-direct", title: "Essay lecture", price: 299, booked: 1, capacity: 10, youBooked: false, mentorId: "m1",
          mentor: { id: "m1", name: "Asha Rao" }, at: "Mon", duration: "60m", platform: "Live",
          listing_type: "mentor_lecture", seller_name: "Asha Rao", seller_payment_url: "https://rzp.io/l/essay" },
        { id: "s-paid", title: "Paid session", price: 199, booked: 1, capacity: 10, youBooked: false, mentorId: "m1",
          mentor: { id: "m1", name: "Asha Rao" }, at: "Tue", duration: "60m", platform: "Live" },
      ],
    });
  }
  if (path === "/api/community/mentors") return Promise.resolve({ items: [] });
  return Promise.resolve({ items: [] });
}

function at(path, element, routePath) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes><Route path={routePath || path} element={element} /></Routes>
    </MemoryRouter>,
  );
}

function detail(id) {
  const ResourceDetail = require("../../../pages/ResourceDetail").default;
  return at(`/app/marketplace/${id}`, <ResourceDetail />, "/app/marketplace/:id");
}

let openSpy;
beforeEach(() => {
  api.get.mockReset().mockImplementation(apiGet);
  api.post.mockReset().mockImplementation((path) =>
    path === "/api/marketplace/listings/courses/c-upi/outbound"
      ? Promise.resolve({ url: ITEMS["c-upi"].seller_payment_url })
      : Promise.resolve({ url: "https://rzp.io/l/asha" }),
  );
  api.put.mockReset();
  openSpy = jest.spyOn(window, "open").mockImplementation(() => null);
});
afterEach(() => openSpy.mockRestore());

describe("seller URL rule", () => {
  test.each(["https://rzp.io/l/seller", "upi://pay?pa=seller@okicici"])("accepts %s", (url) => {
    expect(isValidSellerUrl(url)).toBe(true);
  });
  test.each(["http://seller.example", JS_URL, "https://", "upi://pay?", "HTTPS://x.example", "https://a b"])("rejects %s", (url) => {
    expect(isValidSellerUrl(url)).toBe(false);
  });
  test("direct pay needs a price, a valid link and payments off", () => {
    expect(isDirectPay(ITEMS["c-direct"])).toBe(true);
    expect(isDirectPay(ITEMS["c-direct"], true)).toBe(false);
    expect(isDirectPay(ITEMS["c-nolink"])).toBe(false);
    expect(isDirectPay({ ...ITEMS["c-free"], seller_payment_url: "https://rzp.io/l/x" })).toBe(false);
    expect(isDirectPay({ ...ITEMS["c-direct"], seller_payment_url: JS_URL })).toBe(false);
    expect(upiIdFrom(ITEMS["c-upi"].seller_payment_url)).toBe("ravi@okaxis");
  });
});

describe("resource detail", () => {
  test("priced + seller link shows Pay seller directly, the disclosure and Sold by", async () => {
    detail("c-direct");
    const btn = await screen.findByTestId("direct-pay-btn");
    expect(btn.textContent).toBe("Pay seller directly ↗");
    expect(btn.getAttribute("rel")).toBe("noopener noreferrer");
    expect(btn.getAttribute("target")).toBe("_blank");
    expect(screen.getByTestId("direct-pay-btn-disclosure").textContent).toBe(DIRECT_PAY_DISCLOSURE);
    expect(btn.getAttribute("aria-describedby")).toBe("direct-pay-btn-disclosure");
    expect(screen.getByTestId("direct-pay-btn-sold-by").textContent).toBe("Sold by Asha Rao");
    expect(screen.queryByText("Coming soon")).toBeNull();
    expect(screen.queryByTestId("refund-window")).toBeNull();
    expect(screen.queryByText("Lifetime access after purchase")).toBeNull();
    expect(screen.getByTestId("listing-type-notes").textContent).toBe("Notes");
  });

  test("clicking records the outbound call, then opens the stored link in a new tab", async () => {
    detail("c-direct");
    fireEvent.click(await screen.findByTestId("direct-pay-btn"));
    await waitFor(() => expect(openSpy).toHaveBeenCalledWith("https://rzp.io/l/asha", "_blank", "noopener,noreferrer"));
    expect(api.post).toHaveBeenCalledTimes(1);
    expect(api.post.mock.calls[0][0]).toBe("/api/marketplace/listings/courses/c-direct/outbound");
    expect(api.post.mock.invocationCallOrder[0]).toBeLessThan(openSpy.mock.invocationCallOrder[0]);
  });

  test("the stored link still opens if the outbound call fails", async () => {
    api.post.mockImplementation(() => Promise.reject(new Error("offline")));
    detail("c-direct");
    fireEvent.click(await screen.findByTestId("direct-pay-btn"));
    await waitFor(() => expect(openSpy).toHaveBeenCalledWith("https://rzp.io/l/asha", "_blank", "noopener,noreferrer"));
  });

  test("a upi:// link shows the UPI ID on desktop and opens nothing", async () => {
    detail("c-upi");
    const btn = await screen.findByTestId("direct-pay-btn");
    expect(btn.getAttribute("target")).toBeNull();
    fireEvent.click(btn);
    expect((await screen.findByTestId("direct-pay-btn-upi-id")).textContent).toBe("ravi@okaxis");
    expect(api.post).toHaveBeenCalledWith("/api/marketplace/listings/courses/c-upi/outbound", {});
    expect(openSpy).not.toHaveBeenCalled();
    expect(screen.getByTestId("direct-pay-btn-sold-by").textContent).toBe("Sold by Ravi K");
  });

  test("priced without a seller link keeps Coming soon", async () => {
    detail("c-nolink");
    const btn = await screen.findByTestId("buy-btn");
    expect(btn.textContent).toBe("Coming soon");
    expect(btn.disabled).toBe(true);
    expect(screen.queryByTestId("direct-pay-btn")).toBeNull();
    expect(screen.getByTestId("refund-window")).toBeTruthy();
  });

  test("a free item keeps Enrol free", async () => {
    detail("c-free");
    const btn = await screen.findByTestId("buy-btn");
    expect(btn.textContent).toBe("Enrol free");
    expect(btn.disabled).toBe(false);
    expect(screen.queryByTestId("direct-pay-btn")).toBeNull();
  });
});

describe("upi on a phone", () => {
  const { location } = window;
  afterEach(() => {
    window.location = location;
  });

  test("opens the upi:// link in the same tab", async () => {
    delete window.location;
    window.location = { href: "http://app.test/" };
    render(<DirectPayButton listingId="c-upi" sellerName="Ravi K" sellerPaymentUrl={ITEMS["c-upi"].seller_payment_url} isMobile={() => true} />);
    fireEvent.click(screen.getByTestId("direct-pay-btn"));
    await waitFor(() => expect(window.location.href).toBe(ITEMS["c-upi"].seller_payment_url));
    expect(openSpy).not.toHaveBeenCalled();
    expect(screen.queryByTestId("direct-pay-btn-upi")).toBeNull();
  });
});

describe("marketplace", () => {
  test("cards carry a type badge and the type filter narrows the list", async () => {
    const Marketplace = require("../../../pages/Marketplace").default;
    at("/app/marketplace", <Marketplace />);
    const card = await screen.findByTestId("mkt-c-direct");
    expect(within(card).getByTestId("listing-type-notes").textContent).toBe("Notes");
    expect(within(card).getByTestId("mkt-direct-c-direct").textContent).toBe("Paid to the seller directly");
    expect(within(card).queryByText(/refund window/)).toBeNull();
    expect(within(screen.getByTestId("mkt-c-nolink")).getByText("7-day refund window")).toBeTruthy();
    expect(within(screen.getByTestId("mkt-c-upi")).getByTestId("listing-type-mentor_lecture").textContent).toBe("Mentor lecture");
    expect(screen.getByTestId("mkt-filter-notes").textContent).toBe("Notes");
    expect(screen.getByTestId("mkt-filter-mentor_lecture").textContent).toBe("Mentor lectures");
    expect(screen.getByTestId("mkt-filter-product").textContent).toBe("Marketplace products");

    fireEvent.click(screen.getByTestId("mkt-filter-mentor_lecture"));
    expect(screen.getByTestId("mkt-filter-mentor_lecture").getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByTestId("mkt-c-upi")).toBeTruthy();
    expect(screen.queryByTestId("mkt-c-direct")).toBeNull();
    expect(screen.queryByTestId("mkt-c-nolink")).toBeNull();

    fireEvent.click(screen.getByTestId("mkt-filter-notes"));
    expect(screen.getByTestId("mkt-c-direct")).toBeTruthy();
    expect(screen.getByTestId("mkt-c-free")).toBeTruthy();
    expect(screen.queryByTestId("mkt-c-upi")).toBeNull();

    fireEvent.click(screen.getByTestId("mkt-filter-all"));
    expect(screen.getAllByTestId(/^mkt-c-/)).toHaveLength(4);
  });
});

describe("mentors", () => {
  test("a linked mentor session shows the direct-pay button; an unlinked one keeps Coming soon", async () => {
    const MentorsScreen = require("../../community/MentorsScreen").default;
    at("/app/mentors", <MentorsScreen />);
    const btn = await screen.findByTestId("direct-pay-s-direct");
    expect(btn.textContent).toBe("Pay seller directly ↗");
    expect(screen.getByTestId("direct-pay-s-direct-disclosure").textContent).toBe(DIRECT_PAY_DISCLOSURE);
    expect(screen.getByTestId("direct-pay-s-direct-sold-by").textContent).toBe("Sold by Asha Rao");
    expect(screen.getByTestId("price-s-direct").textContent).toBe("₹299");
    expect(screen.queryByTestId("book-s-direct")).toBeNull();
    const paid = screen.getByTestId("book-s-paid");
    expect(paid.textContent).toBe("Coming soon");
    expect(paid.disabled).toBe(true);
  });

  test("mentor detail lists linked lectures with the direct-pay button", async () => {
    const MentorDetail = require("../../../pages/MentorDetail").default;
    at("/app/mentors/m1", <MentorDetail />, "/app/mentors/:id");
    const btn = await screen.findByTestId("direct-pay-mc-1");
    expect(btn.textContent).toBe("Pay seller directly ↗");
    expect(screen.getByTestId("direct-pay-mc-1-disclosure").textContent).toBe(DIRECT_PAY_DISCLOSURE);
    expect(screen.queryByTestId("direct-pay-mc-2")).toBeNull();
    expect(screen.getByTestId("mentor-book").textContent).toMatch(/Coming soon/);
  });
});

describe("admin seller listing editor", () => {
  const SellerListingEditor = require("../SellerListingEditor").default;
  const course = { id: "c1", title: "Polity notes" };

  function editor(onSaved = jest.fn()) {
    render(<SellerListingEditor course={course} onSaved={onSaved} onCancel={jest.fn()} />);
    return onSaved;
  }

  test.each(["http://seller.example/pay", JS_URL, "ftp://x.example"])("rejects %s client-side", (url) => {
    editor();
    fireEvent.change(screen.getByTestId("seller-url-c1"), { target: { value: url } });
    fireEvent.click(screen.getByTestId("seller-confirm-c1"));
    expect(screen.getByTestId("seller-url-hint-c1").textContent).toBe("Seller payment link must start with https:// or upi://pay?");
    expect(screen.getByTestId("seller-save-c1").disabled).toBe(true);
  });

  test("needs the rights confirmation before saving a link", () => {
    editor();
    fireEvent.change(screen.getByTestId("seller-url-c1"), { target: { value: "https://rzp.io/l/seller" } });
    expect(screen.getByTestId("seller-save-c1").disabled).toBe(true);
    expect(screen.getByText("Seller confirmed they own or are licensed to sell this content")).toBeTruthy();
    fireEvent.click(screen.getByTestId("seller-confirm-c1"));
    expect(screen.getByTestId("seller-save-c1").disabled).toBe(false);
  });

  test("saves the listing with the confirmation through the admin API", async () => {
    api.put.mockResolvedValue({ course: { ...course, listing_type: "product", seller_name: "Asha", seller_payment_url: "upi://pay?pa=asha@okaxis" } });
    const onSaved = editor();
    fireEvent.change(screen.getByTestId("seller-type-c1"), { target: { value: "product" } });
    fireEvent.change(screen.getByTestId("seller-name-c1"), { target: { value: " Asha " } });
    fireEvent.change(screen.getByTestId("seller-url-c1"), { target: { value: "upi://pay?pa=asha@okaxis" } });
    fireEvent.click(screen.getByTestId("seller-confirm-c1"));
    fireEvent.click(screen.getByTestId("seller-save-c1"));
    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(api.put).toHaveBeenCalledWith("/api/admin/marketplace/courses/c1", {
      listing_type: "product",
      seller_name: "Asha",
      seller_payment_url: "upi://pay?pa=asha@okaxis",
      seller_rights_confirmed: true,
    });
  });

  test("shows the server's refusal", async () => {
    api.put.mockRejectedValue(new Error("Seller confirmed they own or are licensed to sell this content"));
    editor();
    fireEvent.change(screen.getByTestId("seller-url-c1"), { target: { value: "https://rzp.io/l/seller" } });
    fireEvent.click(screen.getByTestId("seller-confirm-c1"));
    fireEvent.click(screen.getByTestId("seller-save-c1"));
    expect((await screen.findByTestId("seller-error-c1")).textContent).toMatch(/licensed/);
  });
});
