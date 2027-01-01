import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { App } from "../../App";
import {
  approvedLeave,
  fakeServer,
  hana,
  maya,
  refusal,
  saraProfile,
  waitingLeave,
} from "../../test/fakeServer";

const ALL = "GET /api/leave-requests?scope=all";
const list = (...items: object[]) => ({ body: { items, next_cursor: null } });
const mayas = {
  ...waitingLeave,
  id: "mayas",
  status: "submitted",
  requester: { id: "maya", name: "Maya Chen" },
  approver: null,
  actions: ["assign_approver"],
};
const saras = { ...waitingLeave, actions: ["override_approve", "override_reject"] };
const routes = {
  "GET /api/auth/me": { body: hana },
  "GET /api/me/profile": { body: saraProfile },
  [ALL]: list(saras, mayas),
};

async function open(name: RegExp) {
  render(<App />);
  await userEvent.click(await screen.findByRole("link", { name: "Everyone's leave" }));
  await userEvent.click(await screen.findByRole("button", { name }));
  return screen.getByRole("complementary");
}

test("HR chooses who decides", async () => {
  const ASSIGN = "POST /api/leave-requests/mayas/approver";
  const assigned = { ...mayas, status: "pending_approval", approver: { id: "hana", name: "Hana Sato" } };
  const { calls } = fakeServer({
    ...routes,
    "GET /api/leave-requests/mayas/approvers": list({ id: "hana", name: "Hana Sato" }),
    [ASSIGN]: { body: assigned },
  });
  const panel = await open(/^Maya Chen/);

  await within(panel).findByRole("option", { name: "Hana Sato" });
  await userEvent.selectOptions(within(panel).getByLabelText("Who decides"), "Hana Sato");
  await userEvent.click(within(panel).getByRole("button", { name: "Assign" }));

  expect(await screen.findByText(/Hana Sato now decides Maya Chen's leave/)).toBeVisible();
  expect(calls.find((call) => call.route === ASSIGN)?.body).toEqual({ approver_id: "hana" });
});

test("HR overrides with a reason", async () => {
  const OVERRIDE = "POST /api/leave-requests/waiting/override";
  const { calls } = fakeServer({ ...routes, [OVERRIDE]: { body: { ...approvedLeave, id: "waiting" } } });
  const panel = await open(/Sara Khan/);
  expect(within(panel).queryByLabelText("Who decides")).not.toBeInTheDocument();

  await userEvent.type(within(panel).getByLabelText("Reason"), "A family matter");
  await userEvent.click(within(panel).getByRole("button", { name: "Approve" }));

  expect(await screen.findByText(/you approved Sara Khan's leave/i)).toBeVisible();
  expect(calls.find((call) => call.route === OVERRIDE)?.body).toEqual({
    decision: "approved",
    reason: "A family matter",
  });
});

test("a missing reason is shown beside the field", async () => {
  const message = "Say why you decide this in place of the approver.";
  fakeServer({
    ...routes,
    "POST /api/leave-requests/waiting/override": refusal(422, "reason_required", message, {
      reason: message,
    }),
  });
  const panel = await open(/Sara Khan/);

  await userEvent.click(within(panel).getByRole("button", { name: "Reject" }));

  expect(await within(panel).findByText(message)).toBeVisible();
  expect(within(panel).getByLabelText("Reason")).toBeInvalid();
});

test("a request with nothing to do says so", async () => {
  fakeServer({ ...routes, [ALL]: list(approvedLeave) });
  const panel = await open(/Sara Khan/);

  expect(panel).toHaveTextContent("Nothing can be changed here.");
  expect(within(panel).queryByLabelText("Reason")).not.toBeInTheDocument();
});

test("a manager doesn't see the page in the menu", async () => {
  fakeServer({ ...routes, "GET /api/auth/me": { body: maya } });
  render(<App />);

  expect(await screen.findByRole("link", { name: "Approvals" })).toBeVisible();
  expect(screen.queryByRole("link", { name: "Everyone's leave" })).not.toBeInTheDocument();
});
