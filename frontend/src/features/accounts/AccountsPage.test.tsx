import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test } from "vitest";

import { App } from "../../App";
import { alex, alexAccount, fakeServer, refusal, saraAccount } from "../../test/fakeServer";

const lists = {
  "GET /api/auth/me": { body: alex },
  "GET /api/accounts": { body: { items: [alexAccount, saraAccount], next_cursor: null } },
  "GET /api/accounts/candidates": {
    body: {
      items: [{ id: "priya", name: "Priya Nair", job_title: "Quality Engineer" }],
      next_cursor: null,
    },
  },
};

beforeEach(() => window.history.replaceState(null, "", "/accounts"));

async function open(name: string) {
  await userEvent.click(await screen.findByRole("button", { name }));
}

test("resetting a password asks first, then shows the new one once", async () => {
  const { calls } = fakeServer({
    ...lists,
    "POST /api/accounts/account-sara/reset-password": {
      body: { account: saraAccount, temporary_password: "one-time-secret" },
    },
  });
  render(<App />);
  await open("Sara Khan");

  await userEvent.click(screen.getByRole("button", { name: "Reset password" }));
  expect(calls.some((call) => call.route.startsWith("POST"))).toBe(false);

  await userEvent.click(screen.getByRole("button", { name: "Yes, reset it" }));
  expect(await screen.findByText("one-time-secret")).toBeVisible();

  await userEvent.click(screen.getByRole("button", { name: "Close" }));
  await open("Sara Khan");
  expect(screen.queryByText("one-time-secret")).not.toBeInTheDocument();
});

test("a new role is saved only after pressing Save", async () => {
  const { calls } = fakeServer({
    ...lists,
    "PATCH /api/accounts/account-sara": { body: { ...saraAccount, role: "manager" } },
  });
  render(<App />);
  await open("Sara Khan");

  await userEvent.click(screen.getByRole("radio", { name: /^Manager/ }));
  expect(calls.some((call) => call.route.startsWith("PATCH"))).toBe(false);
  await userEvent.click(screen.getByRole("button", { name: "Save role" }));

  expect(await screen.findByText("Sara Khan is now a manager")).toBeVisible();
  expect(calls.find((call) => call.route.startsWith("PATCH"))?.body).toEqual({ role: "manager" });
});

test("your own account can't be changed here", async () => {
  fakeServer(lists);
  render(<App />);
  await open("Alex Morgan");

  const panel = screen.getByRole("complementary", { name: "Alex Morgan" });
  expect(panel).toHaveTextContent("You can't change your own account here");
  expect(within(panel).queryByRole("radio")).not.toBeInTheDocument();
  expect(within(panel).queryByRole("button", { name: "Reset password" })).not.toBeInTheDocument();
});

test("adding an account shows a mistake next to its field, then the temporary password", async () => {
  const server = fakeServer({
    ...lists,
    "POST /api/accounts": refusal(409, "email_taken", "Another account uses this email.", {
      email: "Another account uses this email.",
    }),
  });
  render(<App />);
  await open("Add account");

  await userEvent.selectOptions(await screen.findByLabelText("Employee"), "Priya Nair");
  await userEvent.type(screen.getByLabelText("Work email"), "sara@example.com");
  await userEvent.click(screen.getByRole("button", { name: "Create account" }));
  expect(await screen.findByLabelText("Work email")).toHaveAccessibleDescription(
    "Another account uses this email.",
  );

  server.routes["POST /api/accounts"] = {
    status: 201,
    body: {
      account: { ...saraAccount, id: "new", name: "Priya Nair" },
      temporary_password: "first-secret",
    },
  };
  await userEvent.click(screen.getByRole("button", { name: "Create account" }));
  expect(await screen.findByText("first-secret")).toBeVisible();
  expect(server.calls.findLast((call) => call.route === "POST /api/accounts")?.body).toEqual({
    employee_id: "priya",
    email: "sara@example.com",
    role: "employee",
  });
});

test("someone without permission sees the server's refusal", async () => {
  fakeServer({
    ...lists,
    "GET /api/accounts": refusal(403, "forbidden", "Your role can't do this."),
  });
  render(<App />);

  expect(await screen.findByRole("alert")).toHaveTextContent("Your role can't do this.");
});
