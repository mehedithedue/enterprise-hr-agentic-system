import { useEffect, useRef, useState } from "react";

const LONGEST = 120; // Seconds. A forgotten microphone must not stay on
const SAMPLE_RATE = 16_000; // What the model was made for

const BLOCKED =
  "The browser can't use your microphone. Allow it in the browser's settings for this site, or type your question.";
const NO_MICROPHONE = "We couldn't find a microphone. Connect one, or type your question.";
const FAILED = "Voice isn't working right now. Please type your question.";
const NOTHING_HEARD = "We didn't hear any words. Try again, or type your question.";

/** Also false on a page without HTTPS, where browsers hide the microphone. Localhost is fine. */
export const canUseVoice = () =>
  Boolean(navigator.mediaDevices) && typeof MediaRecorder !== "undefined";

/** Speech to text. Nothing is loaded and the microphone is off until `start`. */
export function useVoice(onEnd: (text: string) => void) {
  const [state, setState] = useState<"off" | "starting" | "listening" | "writing">("off");
  const [seconds, setSeconds] = useState(0);
  const [problem, setProblem] = useState("");
  const [hasWorked, setHasWorked] = useState(false);
  const worker = useRef<Worker>(null); // Kept, so that only the first question waits for the model
  const recorder = useRef<MediaRecorder>(null);
  const hasLeft = useRef(false);

  useEffect(() => {
    hasLeft.current = false;
    return () => {
      hasLeft.current = true;
      finish();
      dropModel();
    };
  }, []);

  useEffect(() => {
    if (state !== "listening") return;
    const startedAt = Date.now();
    const timer = setInterval(() => {
      const passed = Math.floor((Date.now() - startedAt) / 1000);
      setSeconds(passed);
      if (passed >= LONGEST) finish();
    }, 1000);
    return () => clearInterval(timer);
  }, [state]);

  function dropModel() {
    worker.current?.terminate();
    worker.current = null;
  }

  function end(text: string, problem = "") {
    setState("off");
    setProblem(problem);
    onEnd(text);
  }

  async function start() {
    setProblem("");
    setSeconds(0);
    setState("starting");
    let turnOff = () => {};
    try {
      const microphone = await navigator.mediaDevices.getUserMedia({ audio: true });
      turnOff = () => microphone.getTracks().forEach((track) => track.stop());
      if (hasLeft.current) return turnOff();

      const pieces: Blob[] = [];
      const recording = new MediaRecorder(microphone);
      recording.ondataavailable = ({ data }) => pieces.push(data);
      recording.onstop = () => {
        turnOff();
        if (!hasLeft.current) void write(new Blob(pieces));
      };
      recording.start();
      recorder.current = recording;
      worker.current ??= openModel(); // Loads while the person speaks
      setState("listening");
    } catch (error) {
      turnOff();
      const name = error instanceof DOMException ? error.name : "";
      end("", { NotAllowedError: BLOCKED, NotFoundError: NO_MICROPHONE }[name] ?? FAILED);
    }
  }

  function openModel() {
    const opened = new Worker(new URL("./voice.worker.ts", import.meta.url), { type: "module" });
    opened.onerror = dropModel;
    return opened;
  }

  function finish() {
    if (recorder.current?.state === "recording") recorder.current.stop();
  }

  async function write(recording: Blob) {
    setState("writing");
    try {
      const text = await recognize(worker.current, await toSamples(recording));
      if (hasLeft.current) return;
      setHasWorked(true);
      end(text, text ? "" : NOTHING_HEARD);
    } catch {
      if (hasLeft.current) return;
      dropModel(); // The next try starts again
      end("", FAILED);
    }
  }

  return { state, seconds, problem, isFirst: !hasWorked, start, finish };
}

/** The recording as the plain numbers the model reads. The browser changes the sample rate itself. */
async function toSamples(recording: Blob): Promise<Float32Array> {
  const context = new OfflineAudioContext(1, 1, SAMPLE_RATE);
  return (await context.decodeAudioData(await recording.arrayBuffer())).getChannelData(0);
}

function recognize(worker: Worker | null, samples: Float32Array): Promise<string> {
  return new Promise((resolve, reject) => {
    if (!worker) throw new Error("The model couldn't start");
    worker.onerror = () => reject(new Error("The model stopped"));
    worker.onmessage = ({ data }: MessageEvent<{ text: string } | { failed: true }>) =>
      "text" in data ? resolve(data.text) : reject(new Error("The model failed"));
    worker.postMessage(samples);
  });
}
