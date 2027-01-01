import { useState } from "react";

import { useLeaveRequests } from "../../api/queries";
import type { LeaveRequest } from "../../api/types";
import { LoadError, Loading } from "../../components/Messages";
import { DecisionPanel } from "./DecisionPanel";
import { RequestRow } from "./RequestRow";
import { decidedMessage } from "./words";

function TeamLeave() {
  const { data, error, refetch } = useLeaveRequests("team");
  return (
    <section className="mt-10">
      <h2 className="mb-4 text-xl font-medium">Your team's leave</h2>
      {data ? (
        data.items.length > 0 ? (
          <ul aria-label="Your team's leave" className="rounded-xl bg-card shadow-card">
            {data.items.map((request) => (
              <RequestRow key={request.id} request={request} showStatus />
            ))}
          </ul>
        ) : (
          <p className="text-ink-secondary">
            None of the people who report to you has leave coming up.
          </p>
        )
      ) : error ? (
        <LoadError error={error} onRetry={refetch} />
      ) : (
        <Loading what="your team's leave" />
      )}
    </section>
  );
}

export function ApprovalsPage() {
  const { data, error, refetch } = useLeaveRequests("assigned");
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
                <RequestRow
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
      <TeamLeave />
    </>
  );
}
