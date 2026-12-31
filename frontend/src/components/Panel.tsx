import { X } from "lucide-react";
import { type ReactNode, useEffect, useId, useRef } from "react";

/** Sits beside the list on wide screens and above it on small ones. */
export function Panel({
  title,
  subtitle,
  onClose,
  children,
}: {
  title: string;
  subtitle?: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const id = useId();
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    const cameFrom = document.activeElement;
    heading.current?.focus();
    return () => {
      if (cameFrom instanceof HTMLElement) cameFrom.focus();
    };
  }, []);

  return (
    <aside
      aria-labelledby={id}
      onKeyDown={(event) => event.key === "Escape" && onClose()}
      className="order-first w-full shrink-0 rounded-xl bg-card p-5 shadow-card xl:sticky xl:top-12 xl:order-none xl:w-80"
    >
      <div className="mb-6 flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h2 id={id} ref={heading} tabIndex={-1} className="scroll-mt-20 text-xl font-medium outline-none">
            {title}
          </h2>
          {subtitle && <p className="mt-1 text-sm text-ink-muted">{subtitle}</p>}
        </div>
        <button
          type="button"
          aria-label="Close"
          onClick={onClose}
          className="-mt-1 -mr-2 grid size-9 shrink-0 place-items-center rounded-lg text-ink-secondary transition-colors duration-150 hover:bg-raised"
        >
          <X size={16} strokeWidth={1.5} aria-hidden />
        </button>
      </div>
      {children}
    </aside>
  );
}
