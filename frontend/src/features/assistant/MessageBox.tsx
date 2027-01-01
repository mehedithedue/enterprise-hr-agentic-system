import { Mic, Square } from "lucide-react";
import { type FormEvent, useRef, useState } from "react";

import { Button } from "../../components/Button";
import { canUseVoice, useVoice } from "./useVoice";

const LONGEST_QUESTION = 4000;

export function MessageBox({
  isAnswering,
  onAsk,
  onStop,
}: {
  isAnswering: boolean;
  onAsk: (text: string) => void;
  onStop: () => void;
}) {
  const [text, setText] = useState("");
  const box = useRef<HTMLTextAreaElement>(null);
  // The words are never sent by themselves, because the model can mishear them.
  const voice = useVoice((said) => {
    setText((typed) => [typed.trimEnd(), said].filter(Boolean).join(" ").slice(0, LONGEST_QUESTION));
    box.current?.focus();
  });
  const isSpeaking = voice.state !== "off";

  function send(event: FormEvent) {
    event.preventDefault();
    if (isAnswering || isSpeaking || !text.trim()) return;
    onAsk(text.trim());
    setText("");
  }

  return (
    <>
      {canUseVoice() && <VoiceStatus {...voice} />}
      <form
        onSubmit={send}
        className="flex items-end gap-2 rounded-xl bg-card p-2 shadow-control focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-accent"
      >
        {/* The focus ring is around the whole box, so the field itself has none. */}
        <textarea
          ref={box}
          aria-label="Your question"
          placeholder="Ask a question"
          autoFocus
          rows={1}
          maxLength={LONGEST_QUESTION}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => {
            // While an input method is composing, Enter only chooses a word.
            if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
            event.preventDefault();
            event.currentTarget.form?.requestSubmit();
          }}
          className="field-sizing-content max-h-40 min-h-9 flex-1 resize-none px-2 py-1.5 outline-none! placeholder:text-ink-muted"
        />
        {canUseVoice() && (
          <VoiceButton state={voice.state} onStart={voice.start} onDone={voice.finish} />
        )}
        {/* One button, so that it keeps the focus when Send becomes Stop. */}
        <Button
          type="submit"
          look={isAnswering ? "secondary" : "primary"}
          disabled={isSpeaking && !isAnswering}
          onClick={(event) => {
            if (!isAnswering) return;
            event.preventDefault(); // Otherwise it could send the next question right away
            onStop();
          }}
        >
          {isAnswering ? "Stop" : "Send"}
        </Button>
      </form>
    </>
  );
}

type Voice = ReturnType<typeof useVoice>;

function VoiceButton({
  state,
  onStart,
  onDone,
}: {
  state: Voice["state"];
  onStart: () => void;
  onDone: () => void;
}) {
  const isListening = state === "listening";
  return (
    <Button
      look={isListening ? "secondary" : "quiet"}
      aria-label={isListening ? undefined : "Ask by voice"}
      title={isListening ? undefined : "Ask by voice"}
      disabled={state === "starting" || state === "writing"}
      onClick={isListening ? onDone : onStart}
      className={isListening ? "" : "w-9 px-0!"}
    >
      {isListening ? (
        <>
          <Square size={12} fill="currentColor" aria-hidden />
          Done
        </>
      ) : (
        <Mic size={18} strokeWidth={1.5} aria-hidden />
      )}
    </Button>
  );
}

function VoiceStatus({ state, seconds, problem, isFirst }: Voice) {
  const time = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
  return (
    <p role="status" className="px-2 text-sm text-ink-secondary not-empty:pb-2">
      {state === "starting" && "Allow the microphone in your browser"}
      {state === "listening" && (
        <>
          Listening in English, only on this device.{" "}
          {/* A screen reader would say every second. */}
          <span aria-hidden className="tabular-nums">
            {time}
          </span>
        </>
      )}
      {state === "writing" &&
        `Writing down what you said.${isFirst ? " The first time takes a little longer." : ""}`}
      {state === "off" && problem}
    </p>
  );
}
