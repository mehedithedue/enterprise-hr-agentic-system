import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { App } from "../../App";
import { fakeServer, refusal, sara, saraPayroll, saraProfile } from "../../test/fakeServer";

const routes = {
  "GET /api/auth/me": { body: sara },
  "GET /api/me/profile": { body: saraProfile },
  "GET /api/me/payroll": { body: saraPayroll },
};

async function openPage() {
  render(<App />);
  await userEvent.click(await screen.findByRole("link", { name: "Payroll" }));
}

test("the latest summary shows the pay and only the end of the bank account", async () => {
  fakeServer(routes);
  await openPage();

  expect(await screen.findByRole("heading", { name: "December 2026" })).toBeVisible();
  expect(screen.getByText("$4,712.00")).toBeVisible();
  expect(screen.getByText("$6,200.00")).toBeVisible();
  expect(screen.getByText("$1,488.00")).toBeVisible();
  expect(screen.getByText("December 31, 2026")).toBeVisible();
  expect(screen.getByText("Ending in 4822")).toBeVisible();
});

test("someone without a summary is told so", async () => {
  fakeServer({
    ...routes,
    "GET /api/me/payroll": refusal(404, "not_found", "We couldn't find that."),
  });
  await openPage();

  expect(await screen.findByText("You don't have a payroll summary yet.")).toBeVisible();
});

test("the menu hides pages the server doesn't allow", async () => {
  fakeServer({ ...routes, "GET /api/auth/me": { body: { ...sara, permissions: ["profile.read"] } } });
  render(<App />);

  expect(await screen.findByText("Maya Chen")).toBeVisible();
  expect(screen.queryByRole("link", { name: "Payroll" })).not.toBeInTheDocument();
  expect(screen.queryByRole("link", { name: "My leave" })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Edit contact details" })).not.toBeInTheDocument();
});
