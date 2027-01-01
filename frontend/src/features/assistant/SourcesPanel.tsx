import { X } from "lucide-react";
import { useEffect, useRef } from "react";
import { Link } from "react-router";

import type { Source } from "./chat";

/** A third column on wide screens. Otherwise it opens over the chat, which keeps its width. */
export function SourcesPanel({
  sources,
  selected,
  onClose,
}: {
  sources: Source[];
  selected: { marker?: number }; // A new object for each click, so each click moves the focus once
  onClose: () => void;
}) {
  const heading = useRef<HTMLHeadingElement>(null);
  const item = useRef<HTMLLIElement>(null);

  useEffect(() => {
    (item.current ?? heading.current)?.focus();
  }, [selected]);

  return (
    <aside
      aria-labelledby="sources-heading"
      onKeyDown={(event) => event.key === "Escape" && onClose()}
      className="fixed inset-0 z-20 overflow-y-auto border-line bg-card p-5 transition-[translate,opacity] duration-200 ease-out motion-reduce:transition-none sm:absolute sm:left-auto sm:w-80 sm:border-l sm:shadow-object xl:static xl:shrink-0 xl:shadow-none starting:translate-x-4 starting:opacity-0"
    >
      <div className="mb-4 flex items-center justify-between">
        <h2
          id="sources-heading"
          ref={heading}
          tabIndex={-1}
          className="text-base font-medium outline-none"
        >
          Sources
        </h2>
        <button
          type="button"
          aria-label="Close"
          onClick={onClose}
          className="-mr-2 grid size-9 place-items-center rounded-lg text-ink-secondary transition-colors duration-150 hover:bg-raised"
        >
          <X size={16} strokeWidth={1.5} aria-hidden />
        </button>
      </div>
      <ul className="space-y-2">
        {sources.map((source) => {
          const isSelected = source.marker === selected.marker;
          return (
            <li
              key={source.id}
              ref={isSelected ? item : undefined}
              tabIndex={-1}
              aria-current={isSelected || undefined}
              className={`flex gap-3 rounded-lg p-3 text-sm ${isSelected ? "bg-raised shadow-hairline" : ""}`}
            >
              <span className="font-medium tabular-nums">{source.marker}</span>
              <div className="min-w-0 space-y-1 break-words">
                <p className="font-medium">{source.title}</p>
                <p>{[source.number, source.heading].filter(Boolean).join(". ")}</p>
                <p className="text-ink-muted">
                  {[source.code, `Version ${source.version}`].filter(Boolean).join(", ")}
                </p>
                <Link
                  to={`/policies/${source.policy_id}?page=${source.page}`}
                  className="inline-block text-accent underline underline-offset-4"
                >
                  Open page {source.page}
                </Link>
              </div>
            </li>
          );
        })}
      </ul>
    </aside>
  );
}
