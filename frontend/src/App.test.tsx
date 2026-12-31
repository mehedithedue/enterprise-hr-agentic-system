import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { alex, fakeServer, notSignedIn, refusal, sara, saraProfile } from "./test/fakeServer";

async function fillIn(email: string, password: string) {
  await userEvent.type(await screen.findByLabelText("Work email"), email);
  await userEvent.type(screen.getByLabelText("Password"), password);
  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
}

test("a visitor can sign in but not register", async () => {
  fakeServer({ "GET /api/auth/me": notSignedIn });
  render(<App />);

  expect(await screen.findByRole("heading", { name: "Sign in" })).toBeVisible();
  expect(screen.queryByText(/register|sign up|create an account/i)).not.toBeInTheDocument();
});

test("the sign-in page shows only the form, without the leave planner", async () => {
  fakeServer({ "GET /api/auth/me": notSignedIn });
  render(<App />);

  await screen.findByRole("heading", { name: "Sign in" });
  expect(screen.queryByRole("img", { name: /planner/i })).not.toBeInTheDocument();
});

afterEach(() => vi.unstubAllEnvs());

test("choosing a demo login fills in the form", async () => {
  fakeServer({ "GET /api/auth/me": notSignedIn });
  render(<App />);

  const hint = await screen.findByRole("region", { name: "Demo logins" });
  expect(hint).toHaveTextContent("hr-demo-2026");
  await userEvent.click(within(hint).getByRole("button", { name: /maya@example.com/ }));

  expect(screen.getByLabelText("Work email")).toHaveValue("maya@example.com");
  expect(screen.getByLabelText("Password")).toHaveValue("hr-demo-2026");
});

test("a published version doesn't show the demo logins", async () => {
  vi.stubEnv("DEV", false);
  fakeServer({ "GET /api/auth/me": notSignedIn });
  render(<App />);

  await screen.findByRole("heading", { name: "Sign in" });
  expect(screen.queryByText(/hr-demo-2026/)).not.toBeInTheDocument();
});

test("signing in opens your profile with your name and role", async () => {
  const { calls } = fakeServer({
    "GET /api/auth/me": notSignedIn,
    "POST /api/auth/sign-in": { body: sara },
    "GET /api/me/profile": { body: saraProfile },
  });
  render(<App />);

  await fillIn("sara@example.com", "her password");

  expect(await screen.findByText("Maya Chen")).toBeVisible();
  const menu = screen.getByRole("navigation", { name: "Main menu" });
  expect(menu).toHaveTextContent("Sara Khan");
  expect(menu).toHaveTextContent("Employee");
  expect(calls[1]?.body).toEqual({ email: "sara@example.com", password: "her password" });
});

test("a wrong password shows the server's message and keeps the email", async () => {
  fakeServer({
    "GET /api/auth/me": notSignedIn,
    "POST /api/auth/sign-in": refusal(
      401,
      "wrong_credentials",
      "That email and password don't match.",
    ),
  });
  render(<App />);

  await fillIn("sara@example.com", "nope");

  expect(await screen.findByRole("alert")).toHaveTextContent("That email and password don't match.");
  expect(screen.getByLabelText("Work email")).toHaveValue("sara@example.com");
});

test("when the server is down, the page says so and can try again", async () => {
  const server = fakeServer({ "GET /api/auth/me": "unreachable" });
  render(<App />);

  expect(await screen.findByRole("alert", {}, { timeout: 3000 })).toHaveTextContent(
    "Can't reach the server",
  );

  server.routes["GET /api/auth/me"] = notSignedIn;
  await userEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("a temporary password must be changed before anything else opens", async () => {
  const server = fakeServer({
    "GET /api/auth/me": { body: { ...sara, must_change_password: true } },
    "POST /api/auth/change-password": { status: 204 },
    "GET /api/me/profile": { body: saraProfile },
  });
  render(<App />);

  expect(await screen.findByRole("heading", { name: "Choose your own password" })).toBeVisible();
  expect(screen.queryByRole("navigation", { name: "Main menu" })).not.toBeInTheDocument();

  await userEvent.type(screen.getByLabelText("Temporary password"), "temporary one");
  await userEvent.type(screen.getByLabelText("New password"), "a much better password");
  server.routes["GET /api/auth/me"] = { body: sara };
  await userEvent.click(screen.getByRole("button", { name: "Save password" }));

  expect(await screen.findByText("Maya Chen")).toBeVisible();
});

test("the menu shows Accounts only when the server allows it", async () => {
  const server = fakeServer({
    "GET /api/auth/me": { body: sara },
    "GET /api/me/profile": { body: saraProfile },
  });
  const { unmount } = render(<App />);
  await screen.findByText("Maya Chen");
  expect(screen.queryByRole("link", { name: "Accounts" })).not.toBeInTheDocument();
  unmount();

  server.routes["GET /api/auth/me"] = { body: alex };
  render(<App />);
  expect(await screen.findByRole("link", { name: "Accounts" })).toBeVisible();
});

test("signing out returns to the sign-in page", async () => {
  fakeServer({
    "GET /api/auth/me": { body: sara },
    "GET /api/me/profile": { body: saraProfile },
    "POST /api/auth/sign-out": { status: 204 },
  });
  render(<App />);

  await userEvent.click(await screen.findByRole("button", { name: "Sign out" }));

  expect(await screen.findByRole("heading", { name: "Sign in" })).toBeVisible();
  expect(screen.queryByText("Sara Khan")).not.toBeInTheDocument();
});

test("when a session ends, the next request returns to the sign-in page", async () => {
  fakeServer({ "GET /api/auth/me": { body: sara }, "GET /api/me/profile": notSignedIn });
  render(<App />);

  await waitFor(() => expect(screen.getByRole("heading", { name: "Sign in" })).toBeVisible());
});
