import { type FormEvent, useState } from "react";

import { useAnswerTicket } from "../../api/queries";
import type { Ticket, TicketStatus } from "../../api/types";
import { Button } from "../../components/Button";
import { SelectField, TextAreaField } from "../../components/Field";
import { FormError } from "../../components/Messages";
import { Panel } from "../../components/Panel";
import { STATUSES } from "./words";

export function AnswerPanel({
  ticket,
  onClose,
  onSaved,
}: {
  ticket: Ticket;
  onClose: () => void;
  onSaved: (ticket: Ticket) => void;
}) {
  const [status, setStatus] = useState(ticket.status);
  const [reply, setReply] = useState(ticket.reply ?? "");
  const answer = useAnswerTicket(ticket.id);

  function submit(event: FormEvent) {
    event.preventDefault();
    answer.mutate({ status, reply }, { onSuccess: onSaved });
  }

  return (
    <Panel title={ticket.reference} subtitle={ticket.requester.name} onClose={onClose}>
      <form onSubmit={submit} className="space-y-5">
        <SelectField
          label="Status"
          value={status}
          onChange={(event) => setStatus(event.target.value as TicketStatus)}
        >
          {Object.entries(STATUSES).map(([value, name]) => (
            <option key={value} value={value}>
              {name}
            </option>
          ))}
        </SelectField>
        <TextAreaField
          label="Reply"
          maxLength={1000}
          value={reply}
          onChange={(event) => setReply(event.target.value)}
        />
        <FormError error={answer.error} />
        <Button type="submit" className="w-full" disabled={answer.isPending}>
          Save answer
        </Button>
      </form>
    </Panel>
  );
}
