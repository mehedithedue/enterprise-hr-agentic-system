import { X } from "lucide-react";
import type { ReactNode, Ref } from "react";

export const panelHeading = "text-base font-medium outline-none";

/** A third column on wide screens. Otherwise it opens over the chat, which keeps its width. */
export function SidePanel({
  label,
  ref,
  onClose,
  children,
}: {
  label: string;
  ref?: Ref<HTMLElement>;
  onClose: () => void;
  children: ReactNode;
}) {
  return (
    <aside
      ref={ref}
      tabIndex={-1}
      aria-label={label}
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
      {children}
    </aside>
  );
}
