import { useWithdraw } from "../../api/queries";
import type { LeaveRequest } from "../../api/types";
import { AskFirst } from "../../components/AskFirst";
import { Button } from "../../components/Button";
import { FormError } from "../../components/Messages";
import { Stamp } from "./Stamp";
import { datesOf, STATUS_COLOURS, statusOf, summaryOf } from "./words";

function Status({ request }: { request: LeaveRequest }) {
  if (request.status === "approved" || request.status === "rejected") {
    return <Stamp request={request} />;
  }
  return <p className={`text-sm ${STATUS_COLOURS[request.status]}`}>{statusOf(request)}</p>;
}

function Actions({ request, onChange }: { request: LeaveRequest; onChange: () => void }) {
  const withdraw = useWithdraw(request.id);
  return (
    <div className="mt-3 flex flex-wrap items-start gap-2 empty:hidden">
      {request.actions.includes("change_dates") && (
        <Button look="secondary" onClick={onChange}>
          Change dates
        </Button>
      )}
      {request.actions.includes("withdraw") && (
        <div>
          <AskFirst
            action="Withdraw"
            warning="This takes the request back for good. You can ask again with a new one."
            yes="Yes, withdraw it"
            busy={withdraw.isPending}
            onYes={() => withdraw.mutate()}
          />
        </div>
      )}
      <FormError error={withdraw.error} />
    </div>
  );
}

function Row({ request, onChange }: { request: LeaveRequest; onChange: () => void }) {
  const comment = request.decision?.comment;
  return (
    <li className="flex flex-col items-start gap-3 border-b border-line px-6 py-4 last:border-0 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
      <div className="min-w-0">
        <p className="font-medium">{datesOf(request)}</p>
        <p className="text-sm text-ink-secondary">{summaryOf(request)}</p>
        {request.replaces && (
          <p className="text-sm text-ink-secondary">Instead of {datesOf(request.replaces)}</p>
        )}
        {request.note && (
          <p className="mt-1 text-sm break-words text-ink-muted">Your note: {request.note}</p>
        )}
        {comment && (
          <p className="mt-1 text-sm break-words text-ink-secondary">
            {request.decision?.decided_by.name} wrote: {comment}
          </p>
        )}
        <Actions request={request} onChange={onChange} />
      </div>
      <Status request={request} />
    </li>
  );
}

export function RequestList({
  year,
  requests,
  onChange,
}: {
  year: number;
  requests: LeaveRequest[];
  onChange: (request: LeaveRequest) => void;
}) {
  if (requests.length === 0) {
    return <p className="text-ink-secondary">You haven't asked for leave in {year}.</p>;
  }
  return (
    <ul aria-label={`Your requests in ${year}`} className="rounded-xl bg-card shadow-card">
      {requests.map((request) => (
        <Row key={request.id} request={request} onChange={() => onChange(request)} />
      ))}
    </ul>
  );
}
