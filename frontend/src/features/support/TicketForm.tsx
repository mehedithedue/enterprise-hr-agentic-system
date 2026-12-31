import { type FormEvent, useState } from "react";

import { asApiError } from "../../api/client";
import { useCreateTicket } from "../../api/queries";
import type { Ticket, TicketCategory } from "../../api/types";
import { Button } from "../../components/Button";
import { SelectField, TextAreaField } from "../../components/Field";
import { FormError } from "../../components/Messages";
import { Panel } from "../../components/Panel";
import { CATEGORIES } from "./words";

export function TicketForm({
  onClose,
  onCreated,
}: {
  onClose: () => void;
  onCreated: (ticket: Ticket) => void;
}) {
  const [category, setCategory] = useState<TicketCategory>("policy");
  const [summary, setSummary] = useState("");
  const create = useCreateTicket();
  const mistakes = create.error ? asApiError(create.error).fields : {};

  function submit(event: FormEvent) {
    event.preventDefault();
    create.mutate({ category, summary }, { onSuccess: onCreated });
  }

  return (
    <Panel title="New ticket" onClose={onClose}>
      <form onSubmit={submit} className="space-y-5">
        <SelectField
          label="About"
          value={category}
          onChange={(event) => setCategory(event.target.value as TicketCategory)}
        >
          {Object.entries(CATEGORIES).map(([value, name]) => (
            <option key={value} value={value}>
              {name}
            </option>
          ))}
        </SelectField>
        <TextAreaField
          label="What do you need help with?"
          hint="Only you and HR can read this."
          required
          maxLength={1000}
          value={summary}
          error={mistakes.summary}
          onChange={(event) => setSummary(event.target.value)}
        />
        <FormError error={create.error} />
        <Button type="submit" className="w-full" disabled={create.isPending}>
          Send to HR
        </Button>
      </form>
    </Panel>
  );
}
