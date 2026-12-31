import { useState } from "react";

import { useAssignedRequests } from "../../api/queries";
import type { LeaveRequest } from "../../api/types";
import { dayRange } from "../../components/format";
import { LoadError, Loading } from "../../components/Messages";
import { DecisionPanel } from "./DecisionPanel";
import { days, LEAVE_NAMES } from "./words";

function Row({
  request,
  selected,
  onSelect,
}: {
  request: LeaveRequest;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <li className="border-b border-line last:border-0">
      <button
        type="button"
        aria-pressed={selected}
        onClick={onSelect}
        className={`flex w-full flex-col gap-1 px-6 py-4 text-left transition-colors duration-150 sm:flex-row sm:items-center sm:justify-between sm:gap-6 ${
          selected ? "bg-raised" : "hover:bg-page"
        }`}
      >
        <span>
          <span className="block font-medium">{request.requester.name}</span>
          <span className="block text-sm text-ink-secondary">
            {LEAVE_NAMES[request.leave_type]}, {days(request.working_days, "working")}
          </span>
        </span>
        <span className="text-sm">{dayRange(request.start_date, request.end_date)}</span>
      </button>
    </li>
  );
}

/** Uses the saved status, never the button that was pressed. */
const decidedMessage = ({ status, requester, start_date, end_date }: LeaveRequest) =>
  `You ${status} ${requester.name}'s leave, ${dayRange(start_date, end_date)}.`;

export function ApprovalsPage() {
  const { data, error, refetch } = useAssignedRequests();
  const [open, setOpen] = useState<string | null>(null);
  const [decided, setDecided] = useState<LeaveRequest>();
  const selected = data?.items.find((request) => request.id === open);

  return (
    <>
      <title>Approvals | HR Assistant</title>
      <div className="mb-8">
        <h1 className="text-3xl font-medium">Approvals</h1>
        <p className="mt-2 text-ink-secondary">Leave requests waiting for your decision</p>
      </div>
      <p role="status" className="mb-6 rounded-lg bg-raised px-4 py-3 text-sm empty:hidden">
        {decided && decidedMessage(decided)}
      </p>
      {data ? (
        <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
          {data.items.length > 0 ? (
            <ul
              aria-label="Waiting for your decision"
              className="min-w-0 flex-1 overflow-hidden rounded-xl bg-card shadow-card"
            >
              {data.items.map((request) => (
                <Row
                  key={request.id}
                  request={request}
                  selected={request.id === open}
                  onSelect={() => {
                    setDecided(undefined);
                    setOpen(request.id);
                  }}
                />
              ))}
            </ul>
          ) : (
            <p className="text-ink-secondary">Nothing is waiting for you.</p>
          )}
          {/* The key starts each request with an empty comment. */}
          {selected && (
            <DecisionPanel
              key={selected.id}
              request={selected}
              onClose={() => setOpen(null)}
              onDecided={(request) => {
                setOpen(null);
                setDecided(request);
              }}
            />
          )}
        </div>
      ) : error ? (
        <LoadError error={error} onRetry={refetch} />
      ) : (
        <Loading what="requests" />
      )}
    </>
  );
}
