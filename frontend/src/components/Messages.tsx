import { asApiError } from "../api/client";
import { Button } from "./Button";

/** What went wrong with a form. Mistakes in one field are shown next to that field instead. */
export function FormError({ error }: { error: unknown }) {
  if (!error) return null;
  const { message, fields } = asApiError(error);
  if (Object.keys(fields).length > 0) return null;
  return (
    <p role="alert" className="rounded-lg bg-rejected/8 px-3 py-2 text-sm text-rejected">
      {message}
    </p>
  );
}

export function Loading({ what }: { what: string }) {
  return (
    <p role="status" className="py-6 text-sm text-ink-muted">
      Loading {what}
    </p>
  );
}

export function LoadError({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const { message, code } = asApiError(error);
  return (
    <div role="alert" className="max-w-md rounded-xl bg-card p-6 shadow-card">
      <p>{message}</p>
      {code !== "forbidden" && (
        <Button look="secondary" className="mt-4" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}
