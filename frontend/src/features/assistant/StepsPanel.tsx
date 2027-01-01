import { X } from "lucide-react";
import { useEffect, useRef } from "react";

import { type ChatMessage, sourcesOf, stepsOf } from "./chat";
import { SourceList } from "./SourceList";
import { StepList } from "./StepList";

/** What the panel shows. A new object for each click, so each click moves the focus once. */
export interface Shown {
  messageId?: string; // Without one, the newest answer
  marker?: number;
  byPerson: boolean; // A panel that opens by itself never takes the focus
}

const heading = "text-base font-medium outline-none";

/** A third column on wide screens. Otherwise it opens over the chat, which keeps its width. */
export function StepsPanel({
  message,
  isWriting,
  shown,
  onClose,
}: {
  message?: ChatMessage;
  isWriting: boolean;
  shown: Shown;
  onClose: () => void;
}) {
  const aside = useRef<HTMLElement>(null);
  const item = useRef<HTMLLIElement>(null);
  const steps = message ? stepsOf(message, isWriting) : [];
  const sources = message ? sourcesOf(message) : [];

  useEffect(() => {
    if (shown.byPerson) (item.current ?? aside.current)?.focus();
  }, [shown]);

  return (
    <aside
      ref={aside}
      tabIndex={-1}
      aria-label="Steps and sources"
      onKeyDown={(event) => event.key === "Escape" && onClose()}
      className="fixed inset-0 z-20 overflow-y-auto border-line bg-card p-5 outline-none! transition-[translate,opacity] duration-200 ease-out motion-reduce:transition-none sm:absolute sm:left-auto sm:w-80 sm:border-l sm:shadow-object xl:static xl:shrink-0 xl:shadow-none starting:translate-x-4 starting:opacity-0"
    >
      <button
        type="button"
        aria-label="Close"
        onClick={onClose}
        className="float-right -mt-1.5 -mr-2 grid size-9 place-items-center rounded-lg text-ink-secondary transition-colors duration-150 hover:bg-raised"
      >
        <X size={16} strokeWidth={1.5} aria-hidden />
      </button>
      {steps.length > 0 && (
        <section className="mb-8">
          <h2 id="steps-heading" className={`mb-4 ${heading}`}>
            Steps
          </h2>
          <StepList steps={steps} />
        </section>
      )}
      {sources.length > 0 && (
        <section>
          <h2 id="sources-heading" className={`mb-2 ${heading}`}>
            Sources
          </h2>
          <SourceList sources={sources} selected={shown.marker} selectedItem={item} />
        </section>
      )}
      {steps.length + sources.length === 0 && (
        <p className="text-sm text-ink-muted">
          {isWriting ? "Nothing to show yet." : "Nothing was looked up for this answer."}
        </p>
      )}
    </aside>
  );
}
