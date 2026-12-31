import { X } from "lucide-react";
import { type ReactNode, useEffect, useId, useRef, useState } from "react";

import { Button } from "../../components/Button";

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

export function TemporaryPassword({ name, password }: { name: string; password: string }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(password);
    setCopied(true);
  }

  return (
    <div role="status">
      <p className="text-sm font-medium">Temporary password for {name}</p>
      <p className="mt-2 rounded-lg bg-raised px-3 py-3 font-mono text-base break-all select-all">
        {password}
      </p>
      <Button look="secondary" className="mt-3 w-full" onClick={copy}>
        {copied ? "Copied" : "Copy password"}
      </Button>
      <p className="mt-3 text-sm text-ink-secondary">
        You won't see it again after closing this. They choose their own password when they sign in.
      </p>
    </div>
  );
}
