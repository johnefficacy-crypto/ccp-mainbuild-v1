/**
 * LIST-1 — with PAYMENTS_ENABLED on, a listing with a seller link keeps
 * MONEY-1's in-app Buy button; no direct-pay button renders.
 */
import React from "react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { render, screen } from "@testing-library/react";

jest.mock("../../../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: true,
}));
jest.mock("../../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));

const { api } = require("../../../lib/api");

test("a linked, priced listing still shows Buy when payments are on", async () => {
  api.get.mockImplementation((path) =>
    path.endsWith("/access")
      ? Promise.resolve({ state: "not_enrolled" })
      : Promise.resolve({
          id: "c-direct", title: "Polity notes", provider: "P", type: "course", price: 299, rating: 4.5, students: 1,
          sections: [], reviews: [], refund_window_days: 7,
          listing_type: "notes", seller_name: "Asha Rao", seller_payment_url: "https://rzp.io/l/asha",
        }),
  );
  const ResourceDetail = require("../../../pages/ResourceDetail").default;
  render(
    <MemoryRouter initialEntries={["/app/marketplace/c-direct"]}>
      <Routes><Route path="/app/marketplace/:id" element={<ResourceDetail />} /></Routes>
    </MemoryRouter>,
  );
  const btn = await screen.findByTestId("buy-btn");
  expect(btn.textContent).toBe("Buy · ₹299");
  expect(screen.queryByTestId("direct-pay-btn")).toBeNull();
  expect(screen.queryByText(/Payment goes directly to the seller/)).toBeNull();
});
