import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { App } from "../../App";
import { fakeServer, refusal, sara, saraProfile } from "../../test/fakeServer";

const routes = { "GET /api/auth/me": { body: sara }, "GET /api/me/profile": { body: saraProfile } };

async function openForm() {
  render(<App />);
  await userEvent.click(await screen.findByRole("button", { name: "Edit contact details" }));
}

async function retype(label: string, value: string) {
  await userEvent.clear(screen.getByLabelText(label));
  await userEvent.type(screen.getByLabelText(label), value);
}

test("you can change your phone number and address", async () => {
  const saved = { ...saraProfile, phone: "416-555-0199" };
  const { calls } = fakeServer({ ...routes, "PATCH /api/me/contact": { body: saved } });
  await openForm();

  expect(screen.getByLabelText("Phone")).toHaveValue("416-555-0106");
  await retype("Phone", "416-555-0199");
  await userEvent.click(screen.getByRole("button", { name: "Save" }));

  expect(await screen.findByText("416-555-0199")).toBeVisible();
  expect(screen.getByText("Contact details saved.")).toBeVisible();
  expect(screen.queryByLabelText("Phone")).not.toBeInTheDocument();
  expect(calls.find((call) => call.route.startsWith("PATCH"))?.body).toEqual({
    phone: "416-555-0199",
    address: "6 Example Street, Toronto",
  });
});

test("a refused value is explained next to its field and keeps what you typed", async () => {
  const message = "Enter a phone number, such as 416-555-0100.";
  fakeServer({
    ...routes,
    "PATCH /api/me/contact": refusal(422, "invalid_input", "Check the highlighted fields.", {
      phone: message,
    }),
  });
  await openForm();

  await retype("Phone", "call me");
  await userEvent.click(screen.getByRole("button", { name: "Save" }));

  expect(await screen.findByText(message)).toBeVisible();
  expect(screen.getByLabelText("Phone")).toHaveValue("call me");
});

test("cancelling keeps the old details", async () => {
  const { calls } = fakeServer(routes);
  await openForm();

  await retype("Phone", "416-555-0199");
  await userEvent.click(screen.getByRole("button", { name: "Cancel" }));

  expect(screen.getByText("416-555-0106")).toBeVisible();
  expect(calls.some((call) => call.route.startsWith("PATCH"))).toBe(false);
});
