import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { App } from "../../App";
import { fakeServer, hana, refusal, sara, saraProfile, saraTicket } from "../../test/fakeServer";

const LIST = "GET /api/tickets";
const list = (...items: object[]) => ({ body: { items, next_cursor: null } });
const routes = {
  "GET /api/auth/me": { body: sara },
  "GET /api/me/profile": { body: saraProfile },
  [LIST]: list(saraTicket),
};

async function openPage() {
  render(<App />);
  await userEvent.click(await screen.findByRole("link", { name: "Support" }));
}

test("you can follow your ticket and read the reply", async () => {
  const answered = { ...saraTicket, status: "resolved", reply: "It is there now." };
  fakeServer({ ...routes, [LIST]: list(answered) });
  await openPage();

  const ticket = await screen.findByRole("listitem");
  expect(ticket).toHaveTextContent("My December summary is missing.");
  expect(ticket).toHaveTextContent("HR-2026-0003");
  expect(ticket).toHaveTextContent("Resolved");
  expect(ticket).toHaveTextContent("It is there now.");
  expect(screen.queryByRole("button", { name: /answer/i })).not.toBeInTheDocument();
});

test("you can create a ticket and get its number", async () => {
  const { routes: answers, calls } = fakeServer({
    ...routes,
    [LIST]: list(),
    "POST /api/tickets": { status: 201, body: saraTicket },
  });
  await openPage();
  expect(await screen.findByText("There are no tickets yet.")).toBeVisible();

  await userEvent.click(screen.getByRole("button", { name: "New ticket" }));
  await userEvent.selectOptions(screen.getByLabelText("About"), "Payroll");
  await userEvent.type(screen.getByLabelText("What do you need help with?"), saraTicket.summary);
  answers[LIST] = list(saraTicket);
  await userEvent.click(screen.getByRole("button", { name: "Send to HR" }));

  expect(await screen.findByText(/HR has your ticket/)).toHaveTextContent("HR-2026-0003");
  expect(await screen.findByRole("listitem")).toBeVisible();
  expect(screen.queryByLabelText("About")).not.toBeInTheDocument();
  expect(calls.find((call) => call.route === "POST /api/tickets")?.body).toEqual({
    category: "payroll",
    summary: "My December summary is missing.",
  });
});

test("a refused ticket keeps what you typed", async () => {
  const message = "Say what you need help with.";
  fakeServer({
    ...routes,
    "POST /api/tickets": refusal(422, "invalid_input", "Check the fields.", { summary: message }),
  });
  await openPage();

  await userEvent.click(screen.getByRole("button", { name: "New ticket" }));
  await userEvent.type(screen.getByLabelText("What do you need help with?"), " ? ");
  await userEvent.click(screen.getByRole("button", { name: "Send to HR" }));

  expect(await screen.findByText(message)).toBeVisible();
  expect(screen.getByLabelText("What do you need help with?")).toHaveValue(" ? ");
});

test("HR sees who asked and can answer", async () => {
  const answered = { ...saraTicket, status: "resolved", reply: "It is there now." };
  const { routes: answers, calls } = fakeServer({
    ...routes,
    "GET /api/auth/me": { body: hana },
    "PATCH /api/tickets/ticket": { body: answered },
  });
  await openPage();

  expect(await screen.findByRole("listitem")).toHaveTextContent("Sara Khan");
  await userEvent.click(screen.getByRole("button", { name: "Answer HR-2026-0003" }));
  const panel = within(screen.getByRole("complementary", { name: "HR-2026-0003" }));
  await userEvent.selectOptions(panel.getByLabelText("Status"), "Resolved");
  await userEvent.type(panel.getByLabelText("Reply"), "It is there now.");
  answers[LIST] = list(answered);
  await userEvent.click(panel.getByRole("button", { name: "Save answer" }));

  expect(await screen.findByText("Answer to HR-2026-0003 saved.")).toBeVisible();
  expect(await screen.findByText(/It is there now/)).toBeVisible();
  expect(calls.find((call) => call.route.startsWith("PATCH"))?.body).toEqual({
    status: "resolved",
    reply: "It is there now.",
  });
});
