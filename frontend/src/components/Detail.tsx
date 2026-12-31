/** One line of a `<dl>`: the name on the left, the value beside it. */
export function Detail({ label, value }: { label: string; value: string | null }) {
  return (
    <div className="grid gap-1 border-b border-line py-4 sm:grid-cols-[160px_1fr] sm:gap-4">
      <dt className="text-sm text-ink-muted sm:leading-6">{label}</dt>
      <dd className="break-words tabular-nums">{value ?? "Not set"}</dd>
    </div>
  );
}
