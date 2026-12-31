import { type FormEvent, useState } from "react";

import { asApiError } from "../../api/client";
import { useAddPolicy } from "../../api/queries";
import type { Policy } from "../../api/types";
import { Button } from "../../components/Button";
import { SelectField, TextField } from "../../components/Field";
import { FormError } from "../../components/Messages";
import { Panel } from "../../components/Panel";
import { CATEGORIES, READERS } from "./words";

const EMPTY = { title: "", category: "", version: "", effective_date: "", readers: "" };

export function PolicyForm({
  onClose,
  onAdded,
}: {
  onClose: () => void;
  onAdded: (policy: Policy) => void;
}) {
  const [draft, setDraft] = useState(EMPTY);
  const [pdf, setPdf] = useState<File>();
  const add = useAddPolicy();
  const mistakes = add.error ? asApiError(add.error).fields : {};

  const field = (name: keyof typeof EMPTY) => ({
    required: true,
    value: draft[name],
    error: mistakes[name],
    onChange: (event: { target: { value: string } }) =>
      setDraft({ ...draft, [name]: event.target.value }),
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    const form = new FormData();
    Object.entries(draft).forEach(([name, value]) => form.append(name, value));
    if (pdf) form.append("pdf", pdf);
    add.mutate(form, { onSuccess: onAdded });
  }

  return (
    <Panel title="Add policy" onClose={onClose}>
      <form onSubmit={submit} className="space-y-5">
        <TextField label="Title" maxLength={200} {...field("title")} />
        <SelectField label="Category" {...field("category")}>
          <option value="" disabled>
            Choose a category
          </option>
          {Object.entries(CATEGORIES).map(([value, name]) => (
            <option key={value} value={value}>
              {name}
            </option>
          ))}
        </SelectField>
        <TextField label="Version" maxLength={20} {...field("version")} />
        <TextField label="In effect from" type="date" {...field("effective_date")} />
        {/* Nothing is chosen at first, so a private policy isn't published by accident. */}
        <SelectField label="Who can read it" {...field("readers")}>
          <option value="" disabled>
            Choose the readers
          </option>
          {Object.entries(READERS).map(([value, name]) => (
            <option key={value} value={value}>
              {name}
            </option>
          ))}
        </SelectField>
        <TextField
          label="PDF"
          type="file"
          accept="application/pdf"
          hint="At most 10 MB, and not a scan"
          required
          error={mistakes.pdf}
          onChange={(event) => setPdf(event.target.files?.[0])}
        />
        <FormError error={add.error} />
        <Button type="submit" className="w-full" disabled={add.isPending}>
          Save draft
        </Button>
      </form>
    </Panel>
  );
}
