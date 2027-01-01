import { useNavigate } from "react-router";

import { Button } from "../../components/Button";
import { type ChatMessage, type Source, sourcesOf, splitAtMarkers, textOf } from "./chat";

/** `opener` gets the focus back when the panel closes. */
export type OpenSources = (opener: HTMLElement, marker?: number) => void;

/** Plain text on purpose: what the model writes never becomes a link, an image or HTML. */
function AnswerText({
  text,
  sources,
  onOpen,
}: {
  text: string;
  sources: Source[];
  onOpen: OpenSources;
}) {
  return (
    <p className="leading-7 break-words whitespace-pre-wrap">
      {splitAtMarkers(text).map((piece, index) => {
        if (index % 2 === 0) return piece;
        const source = sources.find(({ marker }) => String(marker) === piece);
        if (!source) return `[${piece}]`;
        return (
          <button
            key={index}
            type="button"
            aria-label={`Source ${source.marker}: ${source.title}`}
            onClick={(event) => onOpen(event.currentTarget, source.marker)}
            className="inline-grid size-6 place-items-center rounded-lg bg-raised align-middle text-xs font-medium tabular-nums shadow-hairline transition-colors duration-150 hover:bg-line"
          >
            {source.marker}
          </button>
        );
      })}
    </p>
  );
}

export function Answer({
  message,
  isWriting,
  onOpenSources,
}: {
  message: ChatMessage;
  isWriting: boolean;
  onOpenSources: OpenSources;
}) {
  const navigate = useNavigate();
  const text = textOf(message);
  const sources = sourcesOf(message);
  const offer = message.parts.find((part) => part.type === "data-ticket-offer");
  const { status, problem } = message.metadata ?? {};

  return (
    <div className="space-y-3">
      {text && <AnswerText text={text} sources={sources} onOpen={onOpenSources} />}
      {status === "stopped" && <p className="text-sm text-ink-muted">Stopped</p>}
      {status === "failed" && (
        <p className="text-sm text-rejected">
          {problem ?? "This answer couldn't be finished. Please ask again."}
        </p>
      )}
      {status === "unavailable" && (
        <p className="text-sm text-ink-muted">This answer is no longer available</p>
      )}
      {offer && (
        <Button
          look="secondary"
          onClick={() => navigate(`/support?new=${offer.data.category}`)}
        >
          Ask HR
        </Button>
      )}
      {!isWriting && sources.length > 0 && (
        <button
          type="button"
          onClick={(event) => onOpenSources(event.currentTarget)}
          className="block rounded-lg py-1 text-sm text-ink-muted underline-offset-4 hover:text-ink hover:underline"
        >
          {sources.length === 1 ? "1 source" : `${sources.length} sources`}
        </button>
      )}
    </div>
  );
}
