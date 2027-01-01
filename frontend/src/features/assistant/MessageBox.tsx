import { type FormEvent, useState } from "react";

import { Button } from "../../components/Button";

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

  function send(event: FormEvent) {
    event.preventDefault();
    if (isAnswering || !text.trim()) return;
    onAsk(text.trim());
    setText("");
  }

  return (
    <form
      onSubmit={send}
      className="flex items-end gap-2 rounded-xl bg-card p-2 shadow-control focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-accent"
    >
      {/* The focus ring is around the whole box, so the field itself has none. */}
      <textarea
        aria-label="Your question"
        placeholder="Ask a question"
        autoFocus
        rows={1}
        maxLength={4000}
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
      {/* One button, so that it keeps the focus when Send becomes Stop. */}
      <Button
        type="submit"
        look={isAnswering ? "secondary" : "primary"}
        onClick={(event) => {
          if (!isAnswering) return;
          event.preventDefault(); // Otherwise it could send the next question right away
          onStop();
        }}
      >
        {isAnswering ? "Stop" : "Send"}
      </Button>
    </form>
  );
}
