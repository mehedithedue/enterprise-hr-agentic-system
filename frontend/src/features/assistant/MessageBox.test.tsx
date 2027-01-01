import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { MessageBox } from "./MessageBox";

/** The browser parts that jsdom doesn't have. The real model is never loaded in a test. */
const microphone = { stop: vi.fn() };
const getUserMedia = vi.fn();

class FakeRecorder {
  state = "inactive";
  ondataavailable?: (event: { data: Blob }) => void;
  onstop?: () => void;
  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["sound"]) });
    this.onstop?.();
  }
}

class FakeWorker {
  static all: FakeWorker[] = [];
  heard: unknown[] = [];
  closed = false;
  onmessage?: (event: { data: unknown }) => void;
  onerror?: () => void;
  constructor() {
    FakeWorker.all.push(this);
  }
  postMessage(audio: unknown) {
    this.heard.push(audio);
  }
  terminate() {
    this.closed = true;
  }
  reply(data: unknown) {
    act(() => this.onmessage?.({ data }));
  }
}

class FakeAudio {
  async decodeAudioData() {
    return { getChannelData: () => new Float32Array(16000) };
  }
}

beforeEach(() => {
  FakeWorker.all = [];
  microphone.stop.mockReset();
  getUserMedia.mockReset().mockResolvedValue({ getTracks: () => [microphone] });
  vi.stubGlobal("MediaRecorder", FakeRecorder);
  vi.stubGlobal("Worker", FakeWorker);
  vi.stubGlobal("OfflineAudioContext", FakeAudio);
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: { getUserMedia } });
});
afterEach(() => {
  vi.useRealTimers();
  Reflect.deleteProperty(navigator, "mediaDevices");
});

function open({ isAnswering = false } = {}) {
  const onAsk = vi.fn();
  const page = render(<MessageBox isAnswering={isAnswering} onAsk={onAsk} onStop={vi.fn()} />);
  return { ...page, onAsk, user: userEvent.setup() };
}
const box = () => screen.getByRole("textbox", { name: "Your question" });
const voice = () => screen.getByRole("button", { name: "Ask by voice" });
const done = () => screen.findByRole("button", { name: "Done" });

async function speak(user: ReturnType<typeof userEvent.setup>) {
  await user.click(voice());
  await user.click(await done());
  await waitFor(() => expect(FakeWorker.all.at(-1)?.heard).toHaveLength(1));
  return FakeWorker.all.at(-1)!;
}

test("nothing is loaded and the microphone stays off until the button is pressed", async () => {
  const { user } = open();
  await user.type(box(), "Hello");

  expect(getUserMedia).not.toHaveBeenCalled();
  expect(FakeWorker.all).toHaveLength(0);
});

test("spoken words go into the box to be checked, and are not sent", async () => {
  const { user, onAsk } = open();

  const worker = await speak(user);
  expect(microphone.stop).toHaveBeenCalled();
  worker.reply({ text: "How much annual leave do I have left?" });

  await waitFor(() => expect(box()).toHaveValue("How much annual leave do I have left?"));
  expect(onAsk).not.toHaveBeenCalled();
  expect(box()).toHaveFocus();

  await user.keyboard("{Enter}");
  expect(onAsk).toHaveBeenCalledWith("How much annual leave do I have left?");
});

test("spoken words are added after typed ones", async () => {
  const { user } = open();
  await user.type(box(), "Short answer please.");

  (await speak(user)).reply({ text: "Can I carry over leave?" });

  await waitFor(() => expect(box()).toHaveValue("Short answer please. Can I carry over leave?"));
});

test("it shows that it is listening, and nothing can be sent meanwhile", async () => {
  const { user, onAsk } = open();
  await user.type(box(), "Half a question");
  await user.click(voice());
  await done();

  expect(screen.getByText(/Listening/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();
  await user.type(box(), "{Enter}");
  expect(onAsk).not.toHaveBeenCalled();
});

test("an answer can still be stopped while listening", async () => {
  const { user } = open({ isAnswering: true });
  await user.click(voice());
  await done();

  expect(screen.getByRole("button", { name: "Stop" })).toBeEnabled();
});

test("the model stays loaded for the next question", async () => {
  const { user } = open();
  (await speak(user)).reply({ text: "One." });
  await waitFor(() => expect(voice()).toBeEnabled());

  await user.click(voice());
  await done();

  expect(FakeWorker.all).toHaveLength(1);
});

test.each([
  ["NotAllowedError", /can't use your microphone/],
  ["NotFoundError", /couldn't find a microphone/],
  ["NotReadableError", /Voice isn't working/],
])("%s gives a plain message, and typing still works", async (name, message) => {
  getUserMedia.mockRejectedValue(new DOMException("internal detail", name));
  const { user, onAsk } = open();
  await user.click(voice());

  expect(await screen.findByText(message)).toBeInTheDocument();
  expect(screen.queryByText(/internal detail/)).not.toBeInTheDocument();
  await user.type(box(), "Hello{Enter}");
  expect(onAsk).toHaveBeenCalledWith("Hello");
});

test("a recording that can't start turns the microphone off again", async () => {
  vi.stubGlobal(
    "MediaRecorder",
    class {
      constructor() {
        throw new DOMException("internal detail", "NotSupportedError");
      }
    },
  );
  const { user } = open();
  await user.click(voice());

  expect(await screen.findByText(/Voice isn't working/)).toBeInTheDocument();
  expect(microphone.stop).toHaveBeenCalled();
});

test("silence says that nothing was heard", async () => {
  const { user } = open();
  (await speak(user)).reply({ text: "" });

  expect(await screen.findByText(/didn't hear any words/)).toBeInTheDocument();
  expect(box()).toHaveValue("");
});

test("after a failure, the next try starts a fresh model", async () => {
  const { user } = open();
  const broken = await speak(user);
  broken.reply({ failed: true });

  expect(await screen.findByText(/Voice isn't working/)).toBeInTheDocument();
  expect(broken.closed).toBe(true);
  await speak(user);
  expect(FakeWorker.all).toHaveLength(2);
});

test("a model that can't start while the person speaks is a failure, not an endless wait", async () => {
  const { user } = open();
  await user.click(voice());
  await done();
  act(() => FakeWorker.all[0]!.onerror?.());
  await user.click(await done());

  expect(await screen.findByText(/Voice isn't working/)).toBeInTheDocument();
});

test("leaving the page turns the microphone off and drops the recording", async () => {
  const { user, unmount } = open();
  await user.click(voice());
  await done();
  unmount();

  expect(microphone.stop).toHaveBeenCalled();
  expect(FakeWorker.all[0]!.closed).toBe(true);
  expect(FakeWorker.all[0]!.heard).toHaveLength(0);
});

test("leaving while the browser still asks for permission turns the microphone off too", async () => {
  let allow!: (stream: object) => void;
  getUserMedia.mockReturnValue(new Promise((resolve) => (allow = resolve)));
  const { user, unmount } = open();
  await user.click(voice());
  unmount();
  await act(async () => allow({ getTracks: () => [microphone] }));

  expect(microphone.stop).toHaveBeenCalled();
  expect(FakeWorker.all).toHaveLength(0);
});

test("a forgotten microphone turns itself off after two minutes", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  open();
  await act(async () => voice().click());
  expect(microphone.stop).not.toHaveBeenCalled();
  await act(async () => vi.advanceTimersByTime(121_000));

  expect(microphone.stop).toHaveBeenCalled();
});

test("a browser that can't record gets no button", () => {
  Reflect.deleteProperty(navigator, "mediaDevices");
  open();

  expect(screen.queryByRole("button", { name: "Ask by voice" })).not.toBeInTheDocument();
});
