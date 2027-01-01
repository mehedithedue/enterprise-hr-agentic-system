import { useEffect, useRef } from "react";

import { type ChatMessage, sourcesOf, stepsOf } from "./chat";
import { SidePanel, panelHeading } from "./SidePanel";
import { SourceList } from "./SourceList";
import { StepList } from "./StepList";

/** What the panel shows. A new object for each click, so each click moves the focus once. */
export interface Shown {
  messageId?: string; // Without one, the newest answer
  marker?: number;
  byPerson: boolean; // A panel that opens by itself never takes the focus
}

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
    <SidePanel label="Steps and sources" ref={aside} onClose={onClose}>
      {steps.length > 0 && (
        <section className="mb-8">
          <h2 id="steps-heading" className={`mb-4 ${panelHeading}`}>
            Steps
          </h2>
          <StepList steps={steps} />
        </section>
      )}
      {sources.length > 0 && (
        <section>
          <h2 id="sources-heading" className={`mb-2 ${panelHeading}`}>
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
    </SidePanel>
  );
}
