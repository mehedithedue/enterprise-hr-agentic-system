import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { App } from "../../App";
import {
  approvedLeave,
  fakeServer,
  maya,
  refusal,
  sara,
  saraProfile,
  waitingLeave,
} from "../../test/fakeServer";

const ASSIGNED = "GET /api/leave-requests?scope=assigned";
const DECIDE = "POST /api/leave-requests/waiting/decision";
const list = (...items: object[]) => ({ body: { items, next_cursor: null } });
const saras = { ...waitingLeave, note: "Easter with family" };
const routes = {
  "GET /api/auth/me": { body: maya },
  "GET /api/me/profile": { body: saraProfile },
  [ASSIGNED]: list(saras),
};

async function openPage() {
  render(<App />);
  await userEvent.click(await screen.findByRole("link", { name: "Approvals" }));
}

async function openRequest() {
  await openPage();
  await userEvent.click(await screen.findByRole("button", { name: /Sara Khan/ }));
  return screen.getByRole("complementary", { name: "Sara Khan" });
}

test("an approver opens a request and approves it", async () => {
  const approved = { ...approvedLeave, id: "waiting" };
  const { routes: answers, calls } = fakeServer({ ...routes, [DECIDE]: { body: approved } });
  const panel = await openRequest();

  expect(panel).toHaveTextContent("March 25 to March 29");
  expect(panel).toHaveTextContent("Annual leave, 2 working days");
  expect(panel).toHaveTextContent("Easter with family");

  answers[ASSIGNED] = list();
  await userEvent.type(within(panel).getByLabelText(/comment/i), "Enjoy");
  await userEvent.click(within(panel).getByRole("button", { name: "Approve" }));

  expect(await screen.findByText(/you approved Sara Khan's leave/i)).toBeVisible();
  expect(await screen.findByText("Nothing is waiting for you.")).toBeVisible();
  expect(calls.find((call) => call.route === DECIDE)?.body).toEqual({
    decision: "approved",
    comment: "Enjoy",
  });
});

test("rejecting needs no comment", async () => {
  const rejected = { ...approvedLeave, id: "waiting", status: "rejected" };
  const { calls } = fakeServer({ ...routes, [DECIDE]: { body: rejected } });
  const panel = await openRequest();

  await userEvent.click(within(panel).getByRole("button", { name: "Reject" }));

  expect(await screen.findByText(/you rejected Sara Khan's leave/i)).toBeVisible();
  expect(calls.find((call) => call.route === DECIDE)?.body).toEqual({
    decision: "rejected",
    comment: null,
  });
});

test("a refused decision is explained and changes nothing on the page", async () => {
  const message = "Sara Khan no longer has enough days for this request.";
  fakeServer({ ...routes, [DECIDE]: refusal(422, "insufficient_balance", message) });
  const panel = await openRequest();

  await userEvent.click(within(panel).getByRole("button", { name: "Approve" }));

  expect(await within(panel).findByRole("alert")).toHaveTextContent(message);
  expect(screen.queryByText(/you approved/i)).not.toBeInTheDocument();
});

test("people who can't decide don't see the page in the menu", async () => {
  fakeServer({ ...routes, "GET /api/auth/me": { body: sara } });
  render(<App />);

  expect(await screen.findByRole("link", { name: "My leave" })).toBeVisible();
  expect(screen.queryByRole("link", { name: "Approvals" })).not.toBeInTheDocument();
});
