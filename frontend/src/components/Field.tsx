import { type ComponentProps, type ReactNode, useId, useState } from "react";

const box =
  "w-full rounded-lg bg-card px-3 text-base text-ink shadow-control transition-shadow duration-150 aria-invalid:shadow-invalid";
const control = `h-11 file:mr-3 file:h-full file:text-sm file:font-medium ${box}`;

interface Shared {
  label: string;
  hint?: string;
  error?: string;
}

function Labelled({
  label,
  hint,
  error,
  children,
}: Shared & {
  children: (ids: { id: string; "aria-describedby"?: string; "aria-invalid": boolean }) => ReactNode;
}) {
  const id = useId();
  const note = error ?? hint;
  return (
    <div>
      <label htmlFor={id} className="mb-2 block text-sm font-medium">
        {label}
      </label>
      {children({
        id,
        "aria-describedby": note ? `${id}-note` : undefined,
        "aria-invalid": error !== undefined,
      })}
      {note && (
        <p
          id={`${id}-note`}
          className={`mt-2 text-sm ${error ? "text-rejected" : "text-ink-muted"}`}
        >
          {note}
        </p>
      )}
    </div>
  );
}

export function TextField({ label, hint, error, ...input }: Shared & ComponentProps<"input">) {
  return (
    <Labelled label={label} hint={hint} error={error}>
      {(ids) => <input {...ids} {...input} className={control} />}
    </Labelled>
  );
}

export function TextAreaField({ label, hint, error, ...area }: Shared & ComponentProps<"textarea">) {
  return (
    <Labelled label={label} hint={hint} error={error}>
      {(ids) => <textarea rows={5} {...ids} {...area} className={`${box} py-2`} />}
    </Labelled>
  );
}

export function PasswordField({ label, hint, error, ...input }: Shared & ComponentProps<"input">) {
  const [shown, setShown] = useState(false);
  return (
    <Labelled label={label} hint={hint} error={error}>
      {(ids) => (
        <div className="relative">
          <input
            {...ids}
            {...input}
            type={shown ? "text" : "password"}
            className={`${control} pr-16`}
          />
          <button
            type="button"
            aria-pressed={shown}
            aria-label={`Show ${label.toLowerCase()}`}
            onClick={() => setShown(!shown)}
            className="absolute inset-y-1 right-1 rounded-md px-3 text-sm text-ink-secondary transition-colors duration-150 hover:bg-raised hover:text-ink"
          >
            {shown ? "Hide" : "Show"}
          </button>
        </div>
      )}
    </Labelled>
  );
}

export function SelectField({
  label,
  hint,
  error,
  children,
  ...select
}: Shared & ComponentProps<"select">) {
  return (
    <Labelled label={label} hint={hint} error={error}>
      {(ids) => (
        <select {...ids} {...select} className={control}>
          {children}
        </select>
      )}
    </Labelled>
  );
}
