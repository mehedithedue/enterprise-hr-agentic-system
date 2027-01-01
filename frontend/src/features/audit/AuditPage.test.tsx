import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { App } from "../../App";
import { fakeServer, hana, sara, saraProfile } from "../../test/fakeServer";

const record = {
  id: "record",
  at: "2027-01-13T02:05:00Z",
  actor: { id: "sara", name: "Sara Khan" },
  action: "leave_request.decide",
  record_type: "leave_request",
  record_id: "waiting",
  result: "denied",
  reason: "forbidden",
};
const routes = {
  "GET /api/auth/me": { body: hana },
  "GET /api/me/profile": { body: saraProfile },
  "GET /api/audit": { body: { items: [record, { ...record, id: "2", actor: null }], next_cursor: null } },
};

test("the history shows who tried what, and offers no way to change it", async () => {
  fakeServer(routes);
  render(<App />);
  await userEvent.click(await screen.findByRole("link", { name: "Audit history" }));

  const [, first, second] = await screen.findAllByRole("row");
  expect(first).toHaveTextContent(/Sara Khan.*Leave request: decide.*Denied.*forbidden/);
  expect(first).toHaveTextContent("Jan");
  expect(second).toHaveTextContent("Nobody signed in");
  expect(document.querySelectorAll("main button")).toHaveLength(0);
});

test("people without the permission don't see it in the menu", async () => {
  fakeServer({ ...routes, "GET /api/auth/me": { body: sara } });
  render(<App />);

  expect(await screen.findByRole("link", { name: "My leave" })).toBeVisible();
  expect(screen.queryByRole("link", { name: "Audit history" })).not.toBeInTheDocument();
});
