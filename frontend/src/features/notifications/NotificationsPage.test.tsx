import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { App } from "../../App";
import { fakeServer, sara, saraProfile } from "../../test/fakeServer";

const LIST = "GET /api/notifications";
const list = (...items: object[]) => ({ body: { items, next_cursor: null } });
const text = "Maya Chen approved your annual leave, February 1 to February 3.";
const unread = { id: "note", text, created_at: "2027-01-13T02:00:00Z", read: false };
const me = { ...sara, permissions: [...sara.permissions, "notification.read"] };
const routes = {
  "GET /api/auth/me": { body: me },
  "GET /api/me/profile": { body: saraProfile },
  [LIST]: list(unread),
};

test("the menu counts what is unread, and reading it clears the count", async () => {
  const { routes: answers } = fakeServer({
    ...routes,
    "POST /api/notifications/note/read": { status: 204 },
  });
  render(<App />);

  await userEvent.click(await screen.findByRole("link", { name: "Notifications, 1 unread" }));
  const item = within(await screen.findByRole("list", { name: "Notifications" })).getByRole("listitem");
  expect(item).toHaveTextContent(text);
  expect(item).toHaveTextContent("January 12"); // The day in Toronto

  answers[LIST] = list({ ...unread, read: true });
  await userEvent.click(within(item).getByRole("button", { name: "Mark as read" }));

  expect(await screen.findByRole("link", { name: "Notifications" })).toBeVisible();
  expect(screen.queryByRole("button", { name: "Mark as read" })).not.toBeInTheDocument();
});

test("an empty list says so", async () => {
  fakeServer({ ...routes, [LIST]: list() });
  render(<App />);

  await userEvent.click(await screen.findByRole("link", { name: "Notifications" }));

  expect(await screen.findByText("Nothing yet.", { exact: false })).toBeVisible();
});
