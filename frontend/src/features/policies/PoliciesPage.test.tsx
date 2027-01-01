import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";

import { App } from "../../App";
import { alex, fakeServer, hana, leavePolicy, refusal, sara, saraProfile } from "../../test/fakeServer";

// The test browser can't draw a PDF. This stands in for a two-page one.
vi.mock("react-pdf", async () => {
  const { useEffect } = await import("react");
  return {
    pdfjs: { GlobalWorkerOptions: {} },
    Document: (props: {
      file: string;
      onLoadSuccess: (pdf: { numPages: number }) => void;
      children: React.ReactNode;
    }) => {
      const { onLoadSuccess } = props;
      useEffect(() => onLoadSuccess({ numPages: 2 }), []);
      return <div data-testid={props.file}>{props.children}</div>;
    },
    Page: (props: { pageNumber: number; onRenderSuccess: () => void }) => {
      useEffect(() => props.onRenderSuccess(), []);
      return <p>PDF page {props.pageNumber}</p>;
    },
  };
});

const LIST = "GET /api/policies";
const ONE = "GET /api/policies/policy";
const list = (...items: object[]) => ({ body: { items, next_cursor: null } });
const routes = {
  "GET /api/auth/me": { body: sara },
  "GET /api/me/profile": { body: saraProfile },
  [LIST]: list(leavePolicy),
  [ONE]: { body: leavePolicy },
};
const asHana = { ...routes, "GET /api/auth/me": { body: hana } };

async function openPage() {
  render(<App />);
  await userEvent.click(await screen.findByRole("link", { name: "Policies" }));
}

test("opening a policy shows its PDF", async () => {
  fakeServer(routes);
  await openPage();

  await userEvent.click(await screen.findByRole("link", { name: "Annual leave" }));

  expect(await screen.findByText("PDF page 2")).toBeVisible();
  expect(screen.getByTestId("/api/policies/policy/file")).toBeVisible();
  expect(screen.getByRole("link", { name: "Open annual-leave.pdf" })).toHaveAttribute(
    "href",
    "/api/policies/policy/file",
  );
  expect(screen.getByText(/version 1.0, in effect from January 1, 2027/i)).toBeVisible();
  expect(screen.queryByRole("button", { name: /retire/i })).not.toBeInTheDocument();
});

test("a search result opens the PDF at its page", async () => {
  const scrolledTo: (string | null)[] = [];
  // The test browser has no scrolling.
  Element.prototype.scrollIntoView = function () {
    scrolledTo.push(this.textContent);
  };
  const hit = {
    policy: { id: "policy", title: "Annual leave", version: "1.0" },
    position: 5,
    number: "4",
    heading: "Carry-Over Rules",
    page: 2,
    score: 0.03,
    found_by: ["semantic"],
  };
  fakeServer({ ...routes, "GET /api/policies/search?q=unused%20days%3F": list(hit) });
  await openPage();

  await userEvent.type(screen.getByLabelText("Search policies"), "unused days?{Enter}");

  const results = within(await screen.findByRole("list", { name: "Search results" }));
  expect(results.getByText("Annual leave, page 2")).toBeVisible();
  await userEvent.click(results.getByRole("link", { name: "4. Carry-Over Rules" }));

  expect(await screen.findByText("PDF page 2")).toBeVisible();
  expect(scrolledTo).toEqual(["PDF page 2"]);
  expect(screen.getByRole("link", { name: "Open annual-leave.pdf" })).toHaveAttribute(
    "href",
    "/api/policies/policy/file#page=2",
  );
});

test("when search is down it says so at once, and can be tried again", async () => {
  const search = "GET /api/policies/search?q=pension";
  const down = "Policy search isn't working right now. Please try again in a few minutes.";
  const { routes: answers, calls } = fakeServer({
    ...routes,
    [search]: refusal(503, "search_unavailable", down),
  });
  await openPage();

  await userEvent.type(screen.getByLabelText("Search policies"), "pension{Enter}");

  expect(await screen.findByRole("alert")).toHaveTextContent(down);
  // The server already tried more than once.
  expect(calls.filter((call) => call.route === search)).toHaveLength(1);
  answers[search] = list();
  await userEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText(/we couldn't find that/i)).toBeVisible();
});

test("a limited search says so, also when it finds nothing", async () => {
  fakeServer({
    ...routes,
    "GET /api/policies/search?q=pension": {
      body: { items: [], next_cursor: null, limited: true },
    },
  });
  await openPage();

  await userEvent.type(screen.getByLabelText("Search policies"), "pension{Enter}");

  expect(await screen.findByText(/search is limited right now/i)).toBeVisible();
  expect(screen.getByText(/we couldn't find that/i)).toBeVisible();
});

test("a policy stays a draft when it can't be made searchable", async () => {
  const draft = { ...leavePolicy, status: "draft" };
  const down = "Policy search isn't working right now.";
  fakeServer({
    ...asHana,
    [LIST]: list(draft),
    [ONE]: { body: draft },
    "POST /api/policies/policy/publish": refusal(503, "search_unavailable", down),
  });
  await openPage();
  await userEvent.click(await screen.findByRole("link", { name: "Annual leave" }));
  await userEvent.click(await screen.findByRole("button", { name: "Publish" }));

  await userEvent.click(screen.getByRole("button", { name: "Yes, publish it" }));

  expect(await screen.findByRole("alert")).toHaveTextContent(down);
  expect(screen.getByRole("button", { name: "Publish" })).toBeVisible();
});

test("publishing shows that it is busy", async () => {
  const draft = { ...leavePolicy, status: "draft" };
  fakeServer({
    ...asHana,
    [LIST]: list(draft),
    [ONE]: { body: draft },
    "POST /api/policies/policy/publish": { body: { ...draft, status: "published" } },
  });
  await openPage();
  await userEvent.click(await screen.findByRole("link", { name: "Annual leave" }));
  await userEvent.click(await screen.findByRole("button", { name: "Publish" }));
  const answer = window.fetch;
  let finish = () => {};
  const waiting = new Promise<void>((resolve) => (finish = resolve));
  vi.stubGlobal("fetch", async (...args: Parameters<typeof fetch>) => {
    await waiting;
    return answer(...args);
  });

  await userEvent.click(screen.getByRole("button", { name: "Yes, publish it" }));

  expect(await screen.findByText("Publishing and making it searchable")).toBeVisible();
  expect(screen.queryByRole("button", { name: "Publish" })).not.toBeInTheDocument();
  finish();
  expect(await screen.findByRole("button", { name: "Retire" })).toBeVisible();
});

test("a search that finds nothing says only that", async () => {
  fakeServer({ ...routes, "GET /api/policies/search?q=pension": list() });
  await openPage();

  await userEvent.type(screen.getByLabelText("Search policies"), "pension{Enter}");

  expect(
    await screen.findByText("We couldn't find that in the policies you can read."),
  ).toBeVisible();
});

test("only HR can add a policy", async () => {
  fakeServer(routes);
  await openPage();

  expect(await screen.findByRole("link", { name: "Annual leave" })).toBeVisible();
  expect(screen.queryByRole("button", { name: "Add policy" })).not.toBeInTheDocument();
});

test("HR adds a policy, and must choose who reads it", async () => {
  const draft = { ...leavePolicy, status: "draft" };
  const { calls } = fakeServer({
    ...asHana,
    "POST /api/policies": { status: 201, body: draft },
    [ONE]: { body: draft },
  });
  await openPage();
  await userEvent.click(screen.getByRole("button", { name: "Add policy" }));

  await userEvent.type(screen.getByLabelText("Title"), "Annual leave");
  await userEvent.selectOptions(screen.getByLabelText("Category"), "Leave");
  await userEvent.type(screen.getByLabelText("Version"), "1.0");
  fireEvent.change(screen.getByLabelText("In effect from"), { target: { value: "2027-01-01" } });
  const pdf = new File(["%PDF-1.7"], "leave.pdf", { type: "application/pdf" });
  await userEvent.upload(screen.getByLabelText("PDF"), pdf);
  expect(screen.getByLabelText("Who can read it")).toHaveValue("");
  await userEvent.click(screen.getByRole("button", { name: "Save draft" }));
  expect(calls.some((call) => call.route === "POST /api/policies")).toBe(false);

  await userEvent.selectOptions(screen.getByLabelText("Who can read it"), "Managers and HR");
  // Not a click: the test browser always sees a required file as missing, even after an upload.
  fireEvent.submit(screen.getByRole("button", { name: "Save draft" }).closest("form")!);

  // The draft opens, ready to publish.
  expect(await screen.findByRole("button", { name: "Publish" })).toBeVisible();
  expect(calls.find((call) => call.route === "POST /api/policies")?.body).toEqual({
    title: "Annual leave",
    category: "leave",
    version: "1.0",
    effective_date: "2027-01-01",
    readers: "managers",
    pdf,
  });
});

test("publishing says who will be able to read it, and asks first", async () => {
  const draft = { ...leavePolicy, status: "draft", readers: "managers" };
  const { calls } = fakeServer({
    ...asHana,
    [LIST]: list(draft),
    [ONE]: { body: draft },
    "POST /api/policies/policy/publish": { body: { ...draft, status: "published" } },
  });
  await openPage();
  await userEvent.click(await screen.findByRole("link", { name: "Annual leave" }));

  await userEvent.click(await screen.findByRole("button", { name: "Publish" }));
  expect(screen.getByText(/managers and hr will be able to read it/i)).toBeVisible();
  expect(calls.some((call) => call.route.startsWith("POST"))).toBe(false);
  await userEvent.click(screen.getByRole("button", { name: "Yes, publish it" }));

  expect(await screen.findByRole("button", { name: "Retire" })).toBeVisible();
  expect(screen.queryByRole("button", { name: "Publish" })).not.toBeInTheDocument();
});

test("a policy you can't read looks like one that doesn't exist", async () => {
  fakeServer({ ...routes, [ONE]: refusal(404, "not_found", "We couldn't find that.") });
  await openPage();
  await userEvent.click(await screen.findByRole("link", { name: "Annual leave" }));

  expect(await screen.findByRole("alert")).toHaveTextContent("We couldn't find that.");
});

test("HR opens a private policy to everyone, after a warning", async () => {
  const policy = { ...leavePolicy, readers: "managers" };
  const { calls } = fakeServer({
    ...asHana,
    [LIST]: list(policy),
    [ONE]: { body: policy },
    "PATCH /api/policies/policy": { body: { ...policy, readers: "everyone" } },
  });
  await openPage();
  await userEvent.click(await screen.findByRole("link", { name: "Annual leave" }));

  await userEvent.selectOptions(await screen.findByLabelText("Who can read it"), "Everyone");
  expect(screen.getByText(/everyone will be able to read it/i)).toBeVisible();
  expect(calls.some((call) => call.route.startsWith("PATCH"))).toBe(false);
  await userEvent.click(screen.getByRole("button", { name: "Change readers" }));

  expect(await screen.findByText("Saved. Readers: Everyone")).toBeVisible();
  expect(calls.find((call) => call.route.startsWith("PATCH"))?.body).toEqual({
    readers: "everyone",
  });
  expect(screen.queryByRole("button", { name: "Change readers" })).not.toBeInTheDocument();
});

test("a system administrator changes readers, but can't open or retire a private policy", async () => {
  const policy = { ...leavePolicy, readers: "hr", can_open: false };
  fakeServer({
    ...routes,
    "GET /api/auth/me": { body: alex },
    [LIST]: list(policy),
    [ONE]: { body: policy },
  });
  await openPage();
  expect(await screen.findByText(/readers: only hr/i)).toBeVisible();
  expect(screen.queryByRole("button", { name: "Add policy" })).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole("link", { name: "Annual leave" }));

  expect(await screen.findByLabelText("Who can read it")).toHaveValue("hr");
  expect(screen.getByText("You aren't one of this policy's readers.")).toBeVisible();
  expect(screen.queryByText("PDF page 1")).not.toBeInTheDocument();
  expect(screen.queryByRole("link", { name: /open annual/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Retire" })).not.toBeInTheDocument();
});
