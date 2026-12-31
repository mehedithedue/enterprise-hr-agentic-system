import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { App } from "../../App";
import { fakeServer, refusal, sara, saraBalance, saraProfile } from "../../test/fakeServer";

const routes = {
  "GET /api/auth/me": { body: sara },
  "GET /api/me/profile": { body: saraProfile },
  "GET /api/me/leave-balance": { body: saraBalance },
};

async function openPage() {
  render(<App />);
  await userEvent.click(await screen.findByRole("link", { name: "My leave" }));
}

test("the balance shows every number from the server", async () => {
  fakeServer(routes);
  await openPage();

  const annual = await screen.findByRole("region", { name: "Annual leave" });
  expect(annual).toHaveTextContent("17 days left");
  expect(annual).toHaveTextContent("Allowance20");
  expect(annual).toHaveTextContent("Carried from last year, use by March 313");
  expect(annual).toHaveTextContent("Used4");
  expect(annual).toHaveTextContent("Waiting for a decision2");
  const sick = screen.getByRole("region", { name: "Sick leave" });
  expect(within(sick).queryByText(/carried/i)).not.toBeInTheDocument();
});

test("you can look at next year", async () => {
  const next = { year: 2028, balances: [{ ...saraBalance.balances[1], remaining_days: 9 }] };
  fakeServer({ ...routes, "GET /api/me/leave-balance?year=2028": { body: next } });
  await openPage();

  await userEvent.click(await screen.findByRole("button", { name: "2028" }));

  expect(await screen.findByText("9 days left")).toBeVisible();
  expect(screen.getByRole("button", { name: "2028" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByRole("button", { name: "2027" })).toBeVisible();
});

test("a year without a balance says so", async () => {
  fakeServer({ ...routes, "GET /api/me/leave-balance": { body: { year: 2027, balances: [] } } });
  await openPage();

  expect(await screen.findByText(/no leave balance for 2027 yet/i)).toBeVisible();
});

test("a problem on the server can be tried again", async () => {
  fakeServer({ ...routes, "GET /api/me/leave-balance": refusal(403, "x", "Something broke.") });
  await openPage();

  expect(await screen.findByRole("alert")).toHaveTextContent("Something broke.");
  expect(screen.getByRole("button", { name: "Try again" })).toBeVisible();
});
