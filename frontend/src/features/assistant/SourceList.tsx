import type { RefObject } from "react";
import { Link } from "react-router";

import type { Source } from "./chat";

export function SourceList({
  sources,
  selected,
  selectedItem,
}: {
  sources: Source[];
  selected?: number; // A marker
  selectedItem: RefObject<HTMLLIElement | null>;
}) {
  return (
    <ul aria-labelledby="sources-heading" className="-mx-3 space-y-2">
      {sources.map((source) => {
        const isSelected = source.marker === selected;
        return (
          <li
            key={source.id}
            ref={isSelected ? selectedItem : undefined}
            tabIndex={-1}
            aria-current={isSelected || undefined}
            className={`flex gap-3 rounded-lg p-3 text-sm ${isSelected ? "bg-raised shadow-hairline" : ""}`}
          >
            <span className="w-4 shrink-0 text-center font-medium tabular-nums">
              {source.marker}
            </span>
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
  );
}
