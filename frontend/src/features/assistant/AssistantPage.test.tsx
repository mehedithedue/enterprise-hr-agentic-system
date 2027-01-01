import { cleanup, createEvent, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test, vi } from "vitest";

import { App } from "../../App";
import { LiveAnswer, fakeServer, notSignedIn, refusal, sara, saraProfile } from "../../test/fakeServer";

const SEND = "POST /api/chats/chat-1/messages";
const QUESTION = "Can I carry over leave?";

const step = (status: "running" | "done" | "failed", facts: object = {}) => ({
  type: "data-step",
  id: "step-1",
  data: {
    tool: "search_policies",
    status,
    started_at: "2027-01-04T14:05:00Z",
    duration_ms: status === "done" ? 800 : null,
    changes_data: false,
    facts: {
      mode: "hybrid",
      embedding_model: status === "done" ? "text-embedding-3-small" : null,
      sections_found: status === "done" ? 2 : null,
      limited: false,
      ...facts,
    },
    source_ids: [],
  },
});
const source = (marker: number, heading: string) => ({
  type: "source-document",
  sourceId: `source-${marker}`,
  mediaType: "application/pdf",
  title: "Annual Leave Policy",
  providerMetadata: {
    hr: {
      marker,
      policy_id: "policy",
      code: "HR-LEAVE-001",
      version: "1.0",
      number: "4",
      heading,
      page: 2,
    },
  },
});
const START = [{ type: "start" }, step("running")];
const FOUND = [step("done"), source(1, "Carry-Over Rules"), source(2, "Sick Days")];
const TEXT = { type: "text-start", id: "text-1" };
const TEXT_END = { type: "text-end", id: "text-1" };

const atWidth = (width: number) => vi.stubGlobal("innerWidth", width);
beforeEach(() => localStorage.clear());

const messageBox = () => screen.findByRole("textbox", { name: "Your question" });
const status = () => screen.getByRole("status");

function open(path = "/assistant", routes: Parameters<typeof fakeServer>[0] = {}) {
  window.history.replaceState(null, "", path);
  const answer = new LiveAnswer();
  const server = fakeServer({
    "GET /api/auth/me": { body: sara },
    "POST /api/chats": { status: 201, body: { id: "chat-1", title: null } },
    [SEND]: { stream: answer },
    ...routes,
  });
  render(<App />);
  return { ...server, answer, user: userEvent.setup() };
}

async function ask(routes?: Parameters<typeof fakeServer>[0]) {
  const page = open("/assistant", routes);
  await page.user.type(await messageBox(), `${QUESTION}{Enter}`);
  return page;
}

async function askAndAnswer(text = "Yes, up to 5 days [1].") {
  const page = await ask();
  page.answer.send(...START, ...FOUND, TEXT);
  page.answer.write(text);
  page.answer.send(TEXT_END);
  page.answer.end();
  await waitFor(() => expect(status()).toHaveTextContent("Answer ready"));
  return page;
}

function savedChat(...answers: { parts: object[]; status: string }[]) {
  const messages = answers.flatMap(({ parts, status }, index) => [
    {
      id: `question-${index}`,
      role: "user",
      parts: [{ type: "text", text: `Question ${index}` }],
      metadata: { status: null },
    },
    { id: `answer-${index}`, role: "assistant", parts, metadata: { status } },
  ]);
  return { body: { id: "chat-1", title: "Question 0", updated_at: "", messages } };
}

test("an empty chat says what it can do and saves nothing yet", async () => {
  const { calls } = open();

  expect(await messageBox()).toHaveFocus();
  expect(screen.getByText(/can only\s+look things up/)).toBeVisible();
  expect(screen.queryByRole("complementary")).not.toBeInTheDocument();
  expect(calls.filter((call) => call.route.startsWith("POST"))).toEqual([]);
});

test("it says what it is doing, then shows the answer while it is written", async () => {
  const { answer, calls } = await ask();

  expect(screen.getAllByText(QUESTION)[0]).toBeVisible();
  expect(await messageBox()).toHaveValue("");
  expect(status()).toHaveTextContent("Reading your question");

  answer.send(...START);
  await waitFor(() => expect(status()).toHaveTextContent("Searching policies"));
  answer.send(...FOUND);
  await waitFor(() => expect(status()).toHaveTextContent("Reading what was found"));
  answer.send(TEXT);
  answer.write("Yes, up to ");
  expect(await screen.findByText("Yes, up to")).toBeVisible();
  expect(status()).toHaveTextContent("Writing the answer");

  answer.write("5 days [1].");
  answer.send(TEXT_END);
  answer.end();
  await waitFor(() => expect(status()).toHaveTextContent("Answer ready"));
  expect(screen.getByText(/Yes, up to 5 days/)).toBeVisible();
  expect(screen.getByRole("button", { name: "Send" })).toBeVisible();

  const posts = calls.filter((call) => call.route.startsWith("POST"));
  expect(posts.map(({ route, body }) => [route, body])).toEqual([
    ["POST /api/chats", undefined],
    [SEND, { text: QUESTION }], // Only the new message: the server knows the rest
  ]);
  expect(window.location.pathname).toBe("/assistant/chat-1");
});

test("a second question goes to the same chat", async () => {
  const { user, routes, calls } = await askAndAnswer();
  const second = new LiveAnswer();
  routes[SEND] = { stream: second };

  await user.type(await messageBox(), "And sick days?{Enter}");
  second.send({ type: "start" }, TEXT);
  second.write("No.");
  second.end();

  expect(await screen.findByText("No.")).toBeVisible();
  expect(screen.getByText(/Yes, up to 5 days/)).toBeVisible();
  expect(calls.filter((call) => call.route === "POST /api/chats")).toHaveLength(1);
  expect(calls.at(-1)).toMatchObject({ route: SEND, body: { text: "And sick days?" } });
});

test("a marker opens its source, and Esc goes back to the marker", async () => {
  const { user } = await askAndAnswer();
  const marker = screen.getByRole("button", { name: "Source 1: Annual Leave Policy" });

  await user.click(marker);

  const panel = screen.getByRole("complementary", { name: "Steps and sources" });
  const item = within(within(panel).getByRole("list", { name: "Sources" })).getByRole("listitem");
  expect(item).toHaveTextContent("Carry-Over Rules");
  expect(item).toHaveTextContent("HR-LEAVE-001");
  expect(item).toHaveTextContent("Version 1.0");
  expect(item).toHaveAttribute("aria-current", "true");
  expect(item).toHaveFocus();
  expect(within(item).getByRole("link")).toHaveAttribute("href", "/policies/policy?page=2");
  expect(panel).not.toHaveTextContent("Sick Days"); // Found, but the answer doesn't use it

  await user.keyboard("{Escape}");
  expect(screen.queryByRole("complementary")).not.toBeInTheDocument();
  expect(marker).toHaveFocus();
});

test("the line under an answer opens its sources", async () => {
  const { user } = await askAndAnswer("Yes [1], and no [2].");

  await user.click(screen.getByRole("button", { name: "1 step, 2 sources" }));

  const panel = screen.getByRole("complementary", { name: "Steps and sources" });
  const sources = within(panel).getByRole("list", { name: "Sources" });
  expect(within(sources).getAllByRole("listitem")).toHaveLength(2);
  await user.click(within(panel).getByRole("button", { name: "Close" }));
  expect(screen.getByRole("button", { name: "1 step, 2 sources" })).toHaveFocus();
});

test("an open panel leaves the cursor in the message box", async () => {
  const { user, routes } = await askAndAnswer();
  const second = new LiveAnswer();
  routes[SEND] = { stream: second };
  await user.click(screen.getByRole("button", { name: /^Source 1/ }));

  await user.type(await messageBox(), "And sick days?{Enter}");
  second.send({ type: "start" }, TEXT);
  second.write("No.");
  await screen.findByText("No.");

  expect(await messageBox()).toHaveFocus();
  expect(screen.getByRole("complementary", { name: "Steps and sources" })).toBeVisible();
});

test("Stop keeps the text so far and closes the connection", async () => {
  const { user, answer } = await ask();
  answer.send(...START, ...FOUND, TEXT);
  answer.write("Yes, up to ");
  await screen.findByText("Yes, up to");

  await user.click(screen.getByRole("button", { name: "Stop" }));

  await waitFor(() => expect(status()).toHaveTextContent("Stopped"));
  expect(answer.stopped).toBe(true);
  expect(screen.getByText("Yes, up to")).toBeVisible();
  expect(screen.getAllByText("Stopped").length).toBe(2); // On the page, and for a screen reader
  expect(screen.getByRole("button", { name: "Send" })).toHaveFocus();
});

test("Stop works before anything arrived, and never sends the next question", async () => {
  const { user, calls } = await ask();
  await waitFor(() => expect(calls.at(-1)?.route).toBe(SEND));
  await user.type(await messageBox(), "My next question");

  await user.click(screen.getByRole("button", { name: "Stop" }));

  await waitFor(() => expect(status()).toHaveTextContent("Stopped"));
  expect(await messageBox()).toHaveValue("My next question");
  expect(calls.filter((call) => call.route === SEND)).toHaveLength(1);
});

test("leaving the page stops the answer", async () => {
  const { user, answer, routes } = await ask();
  routes["GET /api/me/profile"] = { body: saraProfile };
  answer.send(...START);
  await waitFor(() => expect(status()).toHaveTextContent("Searching policies"));

  await user.click(screen.getByRole("link", { name: "Your profile" }));

  await waitFor(() => expect(answer.stopped).toBe(true));
});

test("a failed answer keeps its text and says so in the server's words", async () => {
  const { answer } = await ask();
  answer.send(...START, ...FOUND, TEXT);
  answer.write("Yes, up to ");
  answer.send(TEXT_END);
  answer.end({ type: "error", errorText: "Sorry, I couldn't finish. Please ask again." });

  await waitFor(() => expect(status()).toHaveTextContent("Sorry, I couldn't finish."));
  expect(screen.getByText("Yes, up to")).toBeVisible();
  expect(screen.getByRole("button", { name: "Send" })).toBeVisible();
});

test.each([
  ["a broken line", (answer: LiveAnswer) => answer.sendLine('{"type":"secret_table"}')],
  ["a lost connection", (answer: LiveAnswer) => answer.breakOff()],
])("%s never shows internal details", async (_, fail) => {
  const { answer } = await ask();
  answer.send(...START);
  await waitFor(() => expect(status()).toHaveTextContent("Searching policies"));

  fail(answer);

  await waitFor(() => expect(status()).toHaveTextContent("Something went wrong."));
  expect(document.body).not.toHaveTextContent(/secret_table|network error|validation/i);
});

test.each([
  ["unreachable" as const, "Can't reach the server."],
  [{ status: 500, body: "Traceback in hr.db" }, "Can't reach the server."],
  [refusal(404, "not_found", "We couldn't find that."), "We couldn't find that."],
])("a question that is refused gets a plain reason", async (reply, message) => {
  await ask({ [SEND]: reply });

  await waitFor(() => expect(status()).toHaveTextContent(message));
  expect(document.body).not.toHaveTextContent("Traceback");
});

test("a session that ended brings back the sign-in page", async () => {
  await ask({ [SEND]: notSignedIn });

  expect(await screen.findByLabelText("Password")).toBeVisible();
});

test("Enter sends, but not for an empty box, a new line, half a word or during an answer", async () => {
  const { user, calls } = open();
  const box = await messageBox();
  const sent = () => calls.filter((call) => call.route === SEND).length;

  await user.type(box, "  {Enter}");
  await user.clear(box);
  await user.type(box, "One{Shift>}{Enter}{/Shift}two");
  expect(box).toHaveValue("One\ntwo");
  const composing = createEvent.keyDown(box, { key: "Enter", isComposing: true });
  fireEvent(box, composing);
  expect(box).toHaveValue("One\ntwo");
  expect(sent()).toBe(0);

  await user.type(box, "{Enter}");
  await waitFor(() => expect(sent()).toBe(1));
  await user.type(box, "Too early{Enter}");
  expect(box).toHaveValue("Too early");
  expect(sent()).toBe(1);
});

test("text from the model is only text", async () => {
  await askAndAnswer('<img src="x"> [click](https://bad.example) [7]');

  expect(screen.getByText(/<img src="x"> \[click\]\(https:\/\/bad.example\) \[7\]/)).toBeVisible();
  expect(document.querySelector("main img, main a")).toBeNull();
  expect(screen.queryByRole("button", { name: /source/i })).not.toBeInTheDocument();
});

test("when it isn't sure, Ask HR opens a new ticket about the same subject", async () => {
  const { user, answer, routes, calls } = await ask();
  routes["GET /api/tickets"] = { body: { items: [] } };
  answer.send({ type: "start" }, TEXT);
  answer.write("I couldn't find that.");
  answer.send(TEXT_END, { type: "data-ticket-offer", data: { category: "payroll" } });
  answer.end();

  await user.click(await screen.findByRole("button", { name: "Ask HR" }));

  expect(await screen.findByLabelText("About")).toHaveValue("payroll");
  expect(calls.some((call) => call.route === "POST /api/tickets")).toBe(false);
});

test("a saved chat opens again, with how each answer ended", async () => {
  open("/assistant/chat-1", {
    "GET /api/chats/chat-1": savedChat(
      { parts: [source(1, "Carry-Over Rules"), { type: "text", text: "Yes [1]." }], status: "done" },
      { parts: [{ type: "text", text: "Half an ans" }], status: "stopped" },
      { parts: [], status: "failed" },
      { parts: [], status: "unavailable" },
    ),
  });

  expect(await screen.findByRole("button", { name: /^Source 1/ })).toBeVisible();
  expect(screen.getByText("Half an ans")).toBeVisible();
  expect(screen.getByText("Stopped")).toBeVisible();
  expect(screen.getByText("This answer couldn't be finished. Please ask again.")).toBeVisible();
  expect(screen.getByText("This answer is no longer available")).toBeVisible();
  expect(status()).toBeEmptyDOMElement(); // Nothing happened just now
});

test("a chat that isn't yours shows nothing of it", async () => {
  open("/assistant/chat-1", {
    "GET /api/chats/chat-1": refusal(404, "not_found", "We couldn't find that."),
  });

  expect(await screen.findByRole("alert")).toHaveTextContent("We couldn't find that.");
  expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
});

test("the menu starts a new chat, and Back returns to the old one", async () => {
  const { user, routes } = await askAndAnswer();
  routes["GET /api/chats/chat-1"] = savedChat({
    parts: [{ type: "text", text: "The saved answer" }],
    status: "done",
  });

  await user.click(screen.getByRole("link", { name: "Ask the assistant" }));
  expect(await screen.findByText(/can only look things up/)).toBeVisible();
  expect(screen.queryByText(/Yes, up to 5 days/)).not.toBeInTheDocument();

  window.history.back();
  expect(await screen.findByText("The saved answer")).toBeVisible();
});

const CHATS = [
  { id: "chat-1", title: "Can I carry over leave?", updated_at: "2027-01-12T15:05:00Z" },
  { id: "chat-2", title: "Do I need a doctor's note?", updated_at: "2027-01-11T15:05:00Z" },
];
const CHAT_ROUTES = {
  "GET /api/chats": { body: { items: CHATS, next_cursor: null } },
  "GET /api/chats/chat-1": savedChat({
    parts: [{ type: "text", text: "The saved answer" }],
    status: "done",
  }),
};

async function openChats(path = "/assistant", routes: Parameters<typeof fakeServer>[0] = CHAT_ROUTES) {
  const page = open(path, routes);
  const button = await screen.findByRole("button", { name: "Chats" });
  await page.user.click(button);
  const list = await screen.findByRole("complementary", { name: "Chats" });
  return { ...page, button, list };
}

test("Chats lists the old chats, and one click opens one", async () => {
  const { user, list } = await openChats();

  const links = await within(list).findAllByRole("link");
  expect(links.map((link) => link.textContent)).toEqual([
    expect.stringContaining("Can I carry over leave?"),
    expect.stringContaining("Do I need a doctor's note?"),
  ]);
  expect(links[0]).toHaveTextContent("Jan 12, 2027");

  await user.click(links[0]!);

  expect(await screen.findByText("The saved answer")).toBeVisible();
  expect(window.location.pathname).toBe("/assistant/chat-1");
  expect(screen.queryByRole("complementary", { name: "Chats" })).not.toBeInTheDocument();
});

test("the list marks the chat that is open, and choosing it only closes the list", async () => {
  const { user, list, calls } = await openChats("/assistant/chat-1");

  const current = await within(list).findByRole("link", { current: "page" });
  expect(current).toHaveTextContent("Can I carry over leave?");
  await user.click(current);

  expect(screen.queryByRole("complementary", { name: "Chats" })).not.toBeInTheDocument();
  expect(screen.getByText("The saved answer")).toBeVisible();
  expect(calls.filter(({ route }) => route === "GET /api/chats/chat-1")).toHaveLength(1);
});

test("Esc closes the list and goes back to its button", async () => {
  const { user, button } = await openChats();

  await user.keyboard("{Escape}");

  expect(screen.queryByRole("complementary", { name: "Chats" })).not.toBeInTheDocument();
  expect(button).toHaveFocus();
});

test("the list says so when there are no chats yet", async () => {
  const { list } = await openChats("/assistant", { "GET /api/chats": { body: { items: [] } } });

  expect(await within(list).findByText("No chats yet.")).toBeVisible();
});

test("a chat that just started is in the list", async () => {
  const { user, routes } = await openChats("/assistant", {
    "GET /api/chats": { body: { items: [] } },
  });
  routes["GET /api/chats"] = { body: { items: CHATS } };

  await user.type(await messageBox(), `${QUESTION}{Enter}`);
  expect(screen.queryByRole("complementary", { name: "Chats" })).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Chats" }));

  const list = screen.getByRole("complementary", { name: "Chats" });
  expect(await within(list).findByRole("link", { current: "page" })).toHaveTextContent(QUESTION);
});

test("deleting a chat asks once more, and starts on Cancel", async () => {
  const { user, list, calls } = await openChats();
  const trash = await within(list).findByRole("button", { name: "Delete Can I carry over leave?" });

  await user.click(trash);
  expect(within(list).getByRole("button", { name: "Cancel" })).toHaveFocus();
  await user.keyboard("{Enter}");

  expect(within(list).queryByRole("button", { name: "Yes, delete it" })).not.toBeInTheDocument();
  expect(trash).toHaveFocus();
  expect(calls.some(({ route }) => route.startsWith("DELETE"))).toBe(false);
});

test("a deleted chat leaves the list, and the open one stays", async () => {
  const { user, list, routes, calls } = await openChats("/assistant/chat-1");
  routes["DELETE /api/chats/chat-2"] = () => {
    routes["GET /api/chats"] = { body: { items: CHATS.slice(0, 1) } };
    return { status: 204 };
  };

  await user.click(await within(list).findByRole("button", { name: /^Delete Do I need/ }));
  await user.click(within(list).getByRole("button", { name: "Yes, delete it" }));

  await waitFor(() => expect(within(list).getAllByRole("link")).toHaveLength(1));
  expect(list).toHaveFocus(); // The button that had it is gone
  expect(calls.filter(({ route }) => route === "DELETE /api/chats/chat-2")).toHaveLength(1);
  expect(screen.getByText("The saved answer")).toBeVisible();
});

test("deleting the open chat starts a new one", async () => {
  const { user, list, routes } = await openChats("/assistant/chat-1");
  routes["DELETE /api/chats/chat-1"] = { status: 204 };

  await user.click(await within(list).findByRole("button", { name: /^Delete Can I carry/ }));
  await user.click(within(list).getByRole("button", { name: "Yes, delete it" }));

  expect(await screen.findByText("What would you like to know?")).toBeVisible();
  expect(window.location.pathname).toBe("/assistant");
});

test("a chat that could not be deleted stays, with the reason", async () => {
  const { user, list, routes } = await openChats();
  routes["DELETE /api/chats/chat-2"] = refusal(500, "internal_error", "Something went wrong.");

  await user.click(await within(list).findByRole("button", { name: /^Delete Do I need/ }));
  await user.click(within(list).getByRole("button", { name: "Yes, delete it" }));

  expect(await within(list).findByRole("alert")).toHaveTextContent("Something went wrong.");
  expect(within(list).getAllByRole("link")).toHaveLength(2);
});

test("the menu hides the assistant from someone who may not use it", async () => {
  open("/", {
    "GET /api/auth/me": { body: { ...sara, permissions: ["profile.read"] } },
    "GET /api/me/profile": { body: saraProfile },
  });

  expect(await screen.findByRole("link", { name: "Your profile" })).toBeVisible();
  expect(screen.queryByRole("link", { name: "Ask the assistant" })).not.toBeInTheDocument();
});

test("it follows new text only when the person is at the bottom", async () => {
  const { user, answer } = await ask();
  const messages = screen.getByRole("region", { name: "Messages" });
  let height = 1000;
  Object.defineProperty(messages, "scrollHeight", { get: () => height });
  Object.defineProperty(messages, "clientHeight", { value: 400 });
  answer.send(...START, TEXT);
  answer.write("First. ");
  await screen.findByText("First.");
  await waitFor(() => expect(messages.scrollTop).toBe(1000));
  fireEvent.scroll(messages);

  messages.scrollTop = 100; // Reading something older
  fireEvent.scroll(messages);
  height = 2000;
  answer.write("Second.");
  await screen.findByText("First. Second.");
  expect(messages.scrollTop).toBe(100);

  await user.click(screen.getByRole("button", { name: "Jump to latest" }));
  expect(messages.scrollTop).toBe(2000);
  expect(screen.queryByRole("button", { name: "Jump to latest" })).not.toBeInTheDocument();
});

const panel = () => screen.queryByRole("complementary", { name: "Steps and sources" });
const steps = () => within(panel()!).getByRole("list", { name: "Steps" });

test("on a wide screen the steps open by themselves and show what runs", async () => {
  atWidth(1440);
  const { answer } = await ask();
  expect(panel()).not.toBeInTheDocument();

  answer.send(...START);
  await waitFor(() => expect(panel()).toBeVisible());
  expect(steps()).toHaveTextContent("Searching policies");
  expect(steps()).toHaveTextContent("search_policies");
  expect(await messageBox()).toHaveFocus(); // Nobody asked for the panel, so it takes nothing

  answer.send(...FOUND);
  await waitFor(() => expect(steps()).toHaveTextContent("Searched policies"));
  expect(steps()).toHaveTextContent("2 sections found");
  expect(steps()).toHaveTextContent("0.8 s");
  expect(steps()).toHaveTextContent("Meaning, words, metadata");
  expect(steps()).toHaveTextContent("text-embedding-3-small");
});

test("the two model calls are steps too, each with the model that did it", async () => {
  atWidth(1440);
  const { answer } = await ask();
  const modelStep = (id: string, tool: string, status: string, facts: object) => {
    const data = { tool, status, duration_ms: status === "done" ? 1200 : null, facts };
    return { type: "data-step", id, data };
  };

  answer.send({ type: "start" }, modelStep("a", "understand_request", "running", { model: null }));
  await waitFor(() => expect(panel()).toBeVisible());
  expect(status()).toHaveTextContent("Reading your question");

  answer.send(
    modelStep("a", "understand_request", "done", { model: "small-model", service: "policies" }),
    modelStep("b", "write_answer", "running", { model: null }),
  );
  await waitFor(() => expect(status()).toHaveTextContent("Writing the answer"));
  expect(steps()).toHaveTextContent("Understood your question");
  expect(steps()).toHaveTextContent("It's about company policies");
  expect(steps()).toHaveTextContent("small-model");

  answer.send(modelStep("b", "write_answer", "done", { model: "big-model", answered: false }));
  await waitFor(() => expect(steps()).toHaveTextContent("big-model"));
  expect(steps()).toHaveTextContent("Read what was found");
  expect(steps()).toHaveTextContent("It doesn't answer the question");
  expect(steps()).not.toHaveTextContent("Wrote the answer");
});

test("a starter question is sent with one click", async () => {
  const { user, calls } = open();

  await user.click(
    await screen.findByRole("button", { name: "Can I carry unused leave into next year?" }),
  );

  await waitFor(() => expect(calls.at(-1)?.route).toBe(SEND));
  expect(calls.at(-1)?.body).toEqual({ text: "Can I carry unused leave into next year?" });
  expect(screen.queryByText("What would you like to know?")).not.toBeInTheDocument();
});

test("the starter questions are only about what the person may see", async () => {
  const questions = async () => {
    const list = await screen.findByRole("list", { name: "Questions to start with" });
    return within(list).getAllByRole("button").map((button) => button.textContent);
  };
  open();
  expect(await questions()).toEqual([
    "How much annual leave do I have left?",
    "Can I carry unused leave into next year?",
    "Show my latest payroll summary",
  ]);
  cleanup();

  const permissions = sara.permissions.filter((name) => name !== "payroll.read");
  open("/assistant", { "GET /api/auth/me": { body: { ...sara, permissions } } });
  expect(await questions()).toHaveLength(2);
});

test("a lookup of the person's own record is a step, with its year or pay period", async () => {
  atWidth(1440);
  const { answer } = await ask();
  const lookup = (id: string, tool: string, facts: object) => ({
    type: "data-step",
    id,
    data: { tool, status: "done", duration_ms: 90, facts },
  });

  answer.send(
    { type: "start" },
    lookup("a", "get_leave_balance", { year: 2027 }),
    lookup("b", "get_payroll_summary", { period: "2026-12" }),
  );

  await waitFor(() => expect(steps()).toHaveTextContent("Checked your leave balance"));
  expect(steps()).toHaveTextContent("Leave year2027");
  expect(steps()).toHaveTextContent("Looked up your payroll summary");
  expect(steps()).toHaveTextContent("Pay period2026-12");
});

test("a smaller screen waits for the line under the answer", async () => {
  atWidth(1024);
  const { user } = await askAndAnswer();
  expect(panel()).not.toBeInTheDocument();

  await user.click(screen.getByRole("button", { name: "1 step, 1 source" }));

  expect(steps()).toHaveTextContent("Searched policies");
});

test("once closed it stays closed, until the person opens it again", async () => {
  atWidth(1440);
  const { user, routes } = await askAndAnswer();
  await waitFor(() => expect(panel()).toBeVisible());
  await user.click(within(panel()!).getByRole("button", { name: "Close" }));
  const askAgain = async () => {
    const next = new LiveAnswer();
    routes[SEND] = { stream: next };
    await user.type(await messageBox(), "And now?{Enter}");
    next.send(...START, TEXT);
    next.write("No.");
    next.end();
    await waitFor(() => expect(status()).toHaveTextContent("Answer ready"));
    await new Promise((later) => setTimeout(later, 50)); // It would open just after the answer
  };

  await askAgain();
  expect(panel()).not.toBeInTheDocument();

  await user.click(screen.getByRole("button", { name: "1 step, 1 source" }));
  await user.click(within(panel()!).getByRole("button", { name: "Close" }));
  await user.click(screen.getByRole("button", { name: "1 step, 1 source" }));
  await askAgain();
  expect(panel()).toBeVisible();
});

test("the panel follows the newest answer after a new question", async () => {
  atWidth(1440);
  const { user, routes } = await askAndAnswer();
  await user.click(screen.getByRole("button", { name: /^Source 1/ }));
  const next = new LiveAnswer();
  routes[SEND] = { stream: next };

  await user.type(await messageBox(), "Hi{Enter}");
  next.send({ type: "start" }, TEXT);
  next.write("Hello!");
  next.end();
  await waitFor(() => expect(status()).toHaveTextContent("Answer ready"));

  expect(panel()).toHaveTextContent("Nothing was looked up for this answer.");
});

test("a step that was running says that it was stopped", async () => {
  atWidth(1440);
  const { user, answer } = await ask();
  answer.send(...START);
  await waitFor(() => expect(steps()).toHaveTextContent("Searching policies"));

  await user.click(screen.getByRole("button", { name: "Stop" }));

  await waitFor(() => expect(steps()).toHaveTextContent("Stopped"));
});

test.each([
  [{ problem: "timed_out", then: "went_on_without" }, "It took too long, so I went on without it."],
  [{ problem: "unavailable", then: "used_backup" }, "It stopped answering, so I used the backup."],
])("a failed step says what happened next", async (facts, words) => {
  atWidth(1440);
  const { answer } = await ask();

  answer.send({ type: "start" }, step("failed", facts));

  await waitFor(() => expect(panel()).toBeVisible());
  expect(steps()).toHaveTextContent("Couldn't search policies");
  expect(steps()).not.toHaveTextContent("Not used"); // We don't know how far it got
  expect(steps()).toHaveTextContent(words);
});

test("a limited search says so, and that no embedding model was used", async () => {
  atWidth(1440);
  const { answer } = await ask();

  answer.send({ type: "start" }, step("done", { limited: true, embedding_model: null }));

  await waitFor(() => expect(panel()).toBeVisible());
  expect(steps()).toHaveTextContent("Search was limited, so something may be missing");
  expect(steps()).toHaveTextContent("EmbeddingNot used");
});

test("a long step counts its seconds", async () => {
  atWidth(1440);
  vi.useFakeTimers({ shouldAdvanceTime: true });
  try {
    const { answer } = await ask();
    answer.send(...START);
    await waitFor(() => expect(panel()).toBeVisible());
    expect(steps()).not.toHaveTextContent(/\d s/);

    await vi.advanceTimersByTimeAsync(4000);

    await waitFor(() => expect(steps()).toHaveTextContent(/[45] s/));
  } finally {
    vi.useRealTimers();
  }
});
