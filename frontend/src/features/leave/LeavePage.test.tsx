import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { App } from "../../App";
import {
  approvedLeave,
  fakeServer,
  refusal,
  sara,
  saraBalance,
  saraProfile,
  waitingLeave,
} from "../../test/fakeServer";

const list = (...items: object[]) => ({ body: { items, next_cursor: null } });

const routes = {
  "GET /api/auth/me": { body: sara },
  "GET /api/me/profile": { body: saraProfile },
  "GET /api/me/leave-balance": { body: saraBalance },
  "GET /api/leave-requests": list(approvedLeave, waitingLeave),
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
  const next = {
    year: 2028,
    balances: [{ ...saraBalance.balances[1], remaining_days: 9 }],
    holidays: [],
  };
  fakeServer({ ...routes, "GET /api/me/leave-balance?year=2028": { body: next } });
  await openPage();

  await userEvent.click(await screen.findByRole("button", { name: "2028" }));

  expect(await screen.findByText("9 days left")).toBeVisible();
  expect(screen.getByRole("button", { name: "2028" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByRole("button", { name: "2027" })).toBeVisible();
});

test("a year without a balance says so", async () => {
  fakeServer({ ...routes, "GET /api/me/leave-balance": { body: { year: 2027, balances: [], holidays: [] } } });
  await openPage();

  expect(await screen.findByText(/no leave balance for 2027 yet/i)).toBeVisible();
});

test("a problem on the server can be tried again", async () => {
  fakeServer({ ...routes, "GET /api/me/leave-balance": refusal(403, "x", "Something broke.") });
  await openPage();

  expect(await screen.findByRole("alert")).toHaveTextContent("Something broke.");
  expect(screen.getByRole("button", { name: "Try again" })).toBeVisible();
});

test("only leave that a person decided gets the stamp", async () => {
  fakeServer(routes);
  await openPage();

  const [approved, waiting] = within(
    await screen.findByRole("list", { name: "Your requests in 2027" }),
  ).getAllByRole("listitem");

  expect(approved).toHaveTextContent("February 1 to February 4");
  expect(approved).toHaveTextContent("ApprovedMaya Chen, January 12");
  expect(approved).toHaveTextContent("Enjoy the snow.");
  expect(waiting).toHaveTextContent("Waiting for Maya Chen");
  expect(waiting).not.toHaveTextContent(/approved/i);
});

test("a request nobody can decide yet says who is next", async () => {
  const stuck = { ...waitingLeave, status: "submitted", approver: null };
  fakeServer({ ...routes, "GET /api/leave-requests": list(stuck) });
  await openPage();

  expect(await screen.findByText("Waiting for HR to choose who decides")).toBeVisible();
});

test("earlier years with leave can be opened", async () => {
  const old = { ...approvedLeave, start_date: "2026-07-06", end_date: "2026-07-17" };
  fakeServer({
    ...routes,
    "GET /api/leave-requests": list(old),
    "GET /api/me/leave-balance?year=2026": { body: { year: 2026, balances: [], holidays: [] } },
  });
  await openPage();

  expect(await screen.findByText("You haven't asked for leave in 2027.")).toBeVisible();
  await userEvent.click(screen.getByRole("button", { name: "2026" }));

  expect(await screen.findByText("July 6 to July 17")).toBeVisible();
});

const CHECK = "POST /api/leave-requests/check";
const CREATE = "POST /api/leave-requests";
const SUBMIT = "POST /api/leave-requests/new/submit";
const fine = { body: { working_days: 3, allowed: true, problems: [] } };
const asked = {
  ...waitingLeave,
  id: "new",
  start_date: "2027-05-03",
  end_date: "2027-05-05",
  working_days: 3,
};
const formRoutes = {
  ...routes,
  [CHECK]: fine,
  [CREATE]: { status: 201, body: { ...asked, status: "draft", approver: null } },
  [SUBMIT]: { body: asked },
};

async function fillIn(first = "2027-05-03", last = "2027-05-05") {
  await openPage();
  await userEvent.click(await screen.findByRole("button", { name: "Request leave" }));
  fireEvent.change(screen.getByLabelText("First day"), { target: { value: first } });
  fireEvent.change(screen.getByLabelText("Last day"), { target: { value: last } });
}

const send = () => userEvent.click(screen.getByRole("button", { name: "Send request" }));

test("you can ask for leave and see who decides", async () => {
  const { routes: answers, calls } = fakeServer({ ...formRoutes });
  await fillIn();
  expect(await screen.findByText("3 working days")).toBeVisible();
  await userEvent.type(screen.getByLabelText(/note/i), "Family visit");

  answers["GET /api/leave-requests"] = list(asked);
  await send();

  expect(await screen.findByText(/sent to maya chen/i)).toBeVisible();
  expect(screen.getByText(/sent to maya chen/i)).not.toHaveTextContent(/approved/i);
  expect(await screen.findByText("May 3 to May 5")).toBeVisible();
  expect(screen.queryByLabelText("First day")).not.toBeInTheDocument();
  expect(calls.find((call) => call.route === CREATE)?.body).toEqual({
    leave_type: "annual",
    start_date: "2027-05-03",
    end_date: "2027-05-05",
    note: "Family visit",
  });
  expect(calls.find((call) => call.route === SUBMIT)?.headers.get("Idempotency-Key")).toBeTruthy();
});

test("problems are shown before sending", async () => {
  const problems = [
    { code: "insufficient_balance", message: "You have 2 annual days left." },
    { code: "overlapping_request", message: "You already asked for leave." },
  ];
  fakeServer({ ...formRoutes, [CHECK]: { body: { working_days: 3, allowed: false, problems } } });
  await fillIn();

  expect(await screen.findByText("You have 2 annual days left.")).toBeVisible();
  expect(screen.getByText("You already asked for leave.")).toBeVisible();
  expect(screen.getByRole("button", { name: "Send request" })).toBeDisabled();
});

test("dates in the wrong order are explained next to the field", async () => {
  const message = "The last day can't be before the first day.";
  fakeServer({
    ...formRoutes,
    [CHECK]: refusal(422, "invalid_input", "Check the highlighted fields.", { end_date: message }),
  });
  await fillIn("2027-05-05", "2027-05-03");

  expect(await screen.findByText(message)).toBeVisible();
  expect(screen.getByLabelText("Last day")).toHaveAccessibleDescription(message);
});

test("trying again after a lost answer sends the same request with the same key", async () => {
  const { routes: answers, calls } = fakeServer({ ...formRoutes, [SUBMIT]: "unreachable" });
  await fillIn();
  await send();
  expect(await screen.findByRole("alert")).toHaveTextContent(/can't reach the server/i);

  answers[SUBMIT] = { body: asked };
  await send();
  await screen.findByText(/sent to maya chen/i);

  const keys = calls
    .filter((call) => call.route === SUBMIT)
    .map((call) => call.headers.get("Idempotency-Key"));
  expect(keys).toHaveLength(2);
  expect(keys[0]).toBe(keys[1]);
  expect(calls.filter((call) => call.route === CREATE)).toHaveLength(1);
});

test("other dates after a lost answer are a new request with a new key", async () => {
  const { routes: answers, calls } = fakeServer({ ...formRoutes, [SUBMIT]: "unreachable" });
  await fillIn();
  await send();
  await screen.findByRole("alert");

  answers[SUBMIT] = { body: asked };
  fireEvent.change(screen.getByLabelText("Last day"), { target: { value: "2027-05-06" } });
  await waitFor(() => expect(screen.getByRole("button", { name: "Send request" })).toBeEnabled());
  await send();
  await screen.findByText(/sent to maya chen/i);

  const keys = calls
    .filter((call) => call.route === SUBMIT)
    .map((call) => call.headers.get("Idempotency-Key"));
  expect(new Set(keys).size).toBe(2);
  expect(calls.filter((call) => call.route === CREATE)).toHaveLength(2);
});

test("you can withdraw a request after a second question", async () => {
  const mine = { ...waitingLeave, actions: ["withdraw", "change_dates"] };
  const WITHDRAW = "POST /api/leave-requests/waiting/withdraw";
  const withdrawn = { ...waitingLeave, status: "withdrawn" };
  const { routes: answers, calls } = fakeServer({
    ...routes,
    "GET /api/leave-requests": list(mine),
    [WITHDRAW]: { body: withdrawn },
  });
  await openPage();

  await userEvent.click(await screen.findByRole("button", { name: "Withdraw" }));
  expect(calls.some((call) => call.route === WITHDRAW)).toBe(false);
  answers["GET /api/leave-requests"] = list(withdrawn);
  await userEvent.click(screen.getByRole("button", { name: "Yes, withdraw it" }));

  expect(await screen.findByText("Withdrawn")).toBeVisible();
  expect(screen.queryByRole("button", { name: "Withdraw" })).not.toBeInTheDocument();
});

test("only what the server allows has a button", async () => {
  fakeServer(routes); // Both requests have an empty list of actions
  await openPage();

  expect(await screen.findByText("Waiting for Maya Chen")).toBeVisible();
  expect(screen.queryByRole("button", { name: "Withdraw" })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Change dates" })).not.toBeInTheDocument();
});

test("new dates for approved leave name the request they replace", async () => {
  const mine = { ...approvedLeave, actions: ["withdraw", "change_dates"] };
  const draft = { ...waitingLeave, id: "new", status: "draft" };
  const { calls } = fakeServer({
    ...routes,
    "GET /api/leave-requests": list(mine),
    "POST /api/leave-requests/check": { body: { working_days: 1, allowed: true, problems: [] } },
    "POST /api/leave-requests": { status: 201, body: draft },
    "POST /api/leave-requests/new/submit": { body: { ...draft, status: "pending_approval" } },
  });
  await openPage();

  await userEvent.click(await screen.findByRole("button", { name: "Change dates" }));
  const panel = screen.getByRole("complementary", { name: "Change dates" });
  expect(panel).toHaveTextContent("Annual leave, February 1 to February 4");
  expect(panel).toHaveTextContent(/approved leave stays until the new dates are approved/i);
  expect(within(panel).queryByLabelText("Type")).not.toBeInTheDocument();

  fireEvent.change(within(panel).getByLabelText("First day"), { target: { value: "2027-03-01" } });
  fireEvent.change(within(panel).getByLabelText("Last day"), { target: { value: "2027-03-01" } });
  await userEvent.click(within(panel).getByRole("button", { name: "Send new dates" }));

  expect(await screen.findByText(/sent to Maya Chen/i)).toBeVisible();
  const created = calls.find((call) => call.route === "POST /api/leave-requests");
  expect(created?.body).toMatchObject({ replaces_id: "approved", start_date: "2027-03-01" });
});
