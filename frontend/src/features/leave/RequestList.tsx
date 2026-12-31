import type { LeaveRequest } from "../../api/types";
import { dayRange } from "../../components/format";
import { Stamp } from "./Stamp";
import { days, LEAVE_NAMES } from "./words";

function Status({ request }: { request: LeaveRequest }) {
  switch (request.status) {
    case "pending_approval":
      return <p className="text-sm text-pending">Waiting for {request.approver?.name}</p>;
    case "submitted":
      return <p className="text-sm text-pending">Waiting for HR to choose who decides</p>;
    case "withdrawn":
      return <p className="text-sm text-ink-muted">Withdrawn</p>;
    default:
      return <Stamp request={request} />;
  }
}

function Row({ request }: { request: LeaveRequest }) {
  const comment = request.decision?.comment;
  return (
    <li className="flex flex-col items-start gap-3 border-b border-line px-6 py-4 last:border-0 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
      <div className="min-w-0">
        <p className="font-medium">{dayRange(request.start_date, request.end_date)}</p>
        <p className="text-sm text-ink-secondary">
          {LEAVE_NAMES[request.leave_type]}, {days(request.working_days, "working")}
        </p>
        {request.note && (
          <p className="mt-1 text-sm break-words text-ink-muted">Your note: {request.note}</p>
        )}
        {comment && (
          <p className="mt-1 text-sm break-words text-ink-secondary">
            {request.decision?.decided_by.name} wrote: {comment}
          </p>
        )}
      </div>
      <Status request={request} />
    </li>
  );
}

export function RequestList({ year, requests }: { year: number; requests: LeaveRequest[] }) {
  if (requests.length === 0) {
    return <p className="text-ink-secondary">You haven't asked for leave in {year}.</p>;
  }
  return (
    <ul aria-label={`Your requests in ${year}`} className="rounded-xl bg-card shadow-card">
      {requests.map((request) => (
        <Row key={request.id} request={request} />
      ))}
    </ul>
  );
}
