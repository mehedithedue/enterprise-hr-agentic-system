import { Plus } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";

import { useTickets } from "../../api/queries";
import type { Me, Ticket } from "../../api/types";
import { Button } from "../../components/Button";
import { companyDay, dayAndMonth } from "../../components/format";
import { LoadError, Loading } from "../../components/Messages";
import { AnswerPanel } from "./AnswerPanel";
import { TicketForm } from "./TicketForm";
import { CATEGORIES, STATUSES } from "./words";

/** `onAnswer` is only there for people who may answer. */
function Row({ ticket, onAnswer }: { ticket: Ticket; onAnswer?: () => void }) {
  return (
    <li className="flex flex-col items-start gap-3 border-b border-line px-6 py-4 last:border-0 sm:flex-row sm:justify-between sm:gap-6">
      <div className="min-w-0">
        <p className="font-medium break-words whitespace-pre-line">{ticket.summary}</p>
        <p className="mt-1 text-sm text-ink-secondary">
          {onAnswer && `${ticket.requester.name}, `}
          {ticket.reference}, {CATEGORIES[ticket.category]},{" "}
          {dayAndMonth(companyDay(ticket.created_at))}
        </p>
        {ticket.reply && (
          <p className="mt-2 text-sm break-words whitespace-pre-line">HR replied: {ticket.reply}</p>
        )}
      </div>
      <div className="flex shrink-0 items-center gap-4">
        <p className="text-sm text-ink-secondary">{STATUSES[ticket.status]}</p>
        {onAnswer && (
          <Button look="secondary" aria-label={`Answer ${ticket.reference}`} onClick={onAnswer}>
            Answer
          </Button>
        )}
      </div>
    </li>
  );
}

export function SupportPage({ me }: { me: Me }) {
  const { data, error, refetch } = useTickets();
  const about = useSearchParams()[0].get("new"); // The assistant's offer: /support?new=policy
  const [open, setOpen] = useState<string | null>(about && "new"); // A ticket's ID, or "new"
  const [message, setMessage] = useState("");
  const mayAnswer = me.permissions.includes("ticket.update");
  const answering = data?.items.find((ticket) => ticket.id === open);

  const show = (what: string) => {
    setMessage("");
    setOpen(what);
  };
  const close = () => setOpen(null);
  const finish = (done: string) => {
    close();
    setMessage(done);
  };

  return (
    <>
      <title>Support | HR Assistant</title>
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-medium">Support</h1>
          <p className="mt-2 text-ink-secondary">
            {mayAnswer ? "Questions people asked HR" : "Ask HR a question and follow the answer"}
          </p>
        </div>
        <Button onClick={() => show("new")}>
          <Plus size={16} strokeWidth={1.5} aria-hidden />
          New ticket
        </Button>
      </div>
      <p role="status" className="mb-6 rounded-lg bg-raised px-4 py-3 text-sm empty:hidden">
        {message}
      </p>
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <div className="min-w-0 flex-1">
          {!data ? (
            error ? (
              <LoadError error={error} onRetry={refetch} />
            ) : (
              <Loading what="tickets" />
            )
          ) : data.items.length === 0 ? (
            <p className="text-ink-secondary">There are no tickets yet.</p>
          ) : (
            <ul aria-label="Tickets" className="rounded-xl bg-card shadow-card">
              {data.items.map((ticket) => (
                <Row
                  key={ticket.id}
                  ticket={ticket}
                  onAnswer={mayAnswer ? () => show(ticket.id) : undefined}
                />
              ))}
            </ul>
          )}
        </div>
        {open === "new" && (
          <TicketForm
            about={about}
            onClose={close}
            onCreated={({ reference }) =>
              finish(`HR has your ticket, ${reference}. You'll see the reply here.`)
            }
          />
        )}
        {answering && (
          <AnswerPanel
            key={answering.id}
            ticket={answering}
            onClose={close}
            onSaved={({ reference }) => finish(`Answer to ${reference} saved.`)}
          />
        )}
      </div>
    </>
  );
}
