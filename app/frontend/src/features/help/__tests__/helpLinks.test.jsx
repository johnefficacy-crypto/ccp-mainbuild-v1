import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

jest.mock("../../profile/hooks/useProfileCompletion", () => ({
  __esModule: true,
  default: () => ({ loading: true, error: null, status: null, pct: 0 }),
}));

const UserMenu = require("../../../shared/layouts/UserMenu").default;
const AppSidebar = require("../../../shared/layouts/AppSidebar").default;

const SECTIONS = [{ label: "Main", items: [{ to: "/app/today", label: "Today", icon: () => null }] }];

function sidebar(props) {
  return render(
    <MemoryRouter initialEntries={["/app/today"]}>
      <AppSidebar brandTitle="Career Copilot" brandSubtitle="Aspirant OS" sections={SECTIONS} user={{ role: "user" }} {...props} />
    </MemoryRouter>,
  );
}

test("the user menu has Help & support", () => {
  render(
    <MemoryRouter initialEntries={["/app/today"]}>
      <UserMenu user={{ name: "A Learner" }} onLogout={() => {}} />
    </MemoryRouter>,
  );
  fireEvent.click(screen.getByTestId("user-menu-btn"));
  const link = screen.getByTestId("menu-help");
  expect(link).toHaveTextContent("Help & support");
  expect(link).toHaveAttribute("href", "/app/help");
});

test("the expanded sidebar footer has Help & support", () => {
  sidebar({ collapsed: false, onToggleCollapse: () => {} });
  const link = screen.getByTestId("sidebar-help");
  expect(link).toHaveTextContent("Help & support");
  expect(link).toHaveAttribute("href", "/app/help");
  expect(screen.queryByTestId("sidebar-help-rail")).toBeNull();
});

test("the collapsed sidebar shows it as a labelled icon", () => {
  sidebar({ collapsed: true, onToggleCollapse: () => {} });
  const link = screen.getByTestId("sidebar-help-rail");
  expect(link).toHaveAttribute("href", "/app/help");
  expect(link).toHaveAccessibleName("Help & support");
  expect(screen.queryByTestId("sidebar-help")).toBeNull();
});

test("the mobile drawer has it too, outside the nav destinations", () => {
  sidebar({ onClose: () => {} });
  expect(screen.getByTestId("sidebar-help")).toBeInTheDocument();
  const help = screen.getByTestId("sidebar-help");
  for (const nav of screen.getAllByRole("navigation")) expect(nav).not.toContainElement(help);
});

test("the admin sidebar does not show the learner help link", () => {
  sidebar({ tone: "admin", collapsed: false, onToggleCollapse: () => {} });
  expect(screen.queryByTestId("sidebar-help")).toBeNull();
});
