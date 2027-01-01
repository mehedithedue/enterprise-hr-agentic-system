import { useState } from "react";

import { useLeaveRequests } from "../../api/queries";
import type { LeaveRequest } from "../../api/types";
import { LoadError, Loading } from "../../components/Messages";
import { HrPanel } from "./HrPanel";
import { RequestRow } from "./RequestRow";

export function AllLeavePage() {
  const { data, error, refetch } = useLeaveRequests("all");
  const [open, setOpen] = useState<string | null>(null);
  const [done, setDone] = useState("");
  const selected = data?.items.find((request) => request.id === open);

  // First the ones that can't move on without HR
  const waitsForHr = (request: LeaveRequest) => Number(request.status === "submitted");
  const requests = data?.items.toSorted((a, b) => waitsForHr(b) - waitsForHr(a)) ?? [];

  return (
    <>
      <title>Everyone's leave | HR Assistant</title>
      <div className="mb-8">
        <h1 className="text-3xl font-medium">Everyone's leave</h1>
        <p className="mt-2 text-ink-secondary">
          Choose who decides when nobody can, or decide in the approver's place
        </p>
      </div>
      <p role="status" className="mb-6 rounded-lg bg-raised px-4 py-3 text-sm empty:hidden">
        {done}
      </p>
      {data ? (
        <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
          {requests.length > 0 ? (
            <ul
              aria-label="Everyone's leave"
              className="min-w-0 flex-1 overflow-hidden rounded-xl bg-card shadow-card"
            >
              {requests.map((request) => (
                <RequestRow
                  key={request.id}
                  request={request}
                  showStatus
                  selected={request.id === open}
                  onSelect={() => {
                    setDone("");
                    setOpen(request.id);
                  }}
                />
              ))}
            </ul>
          ) : (
            <p className="text-ink-secondary">Nobody has asked for leave yet.</p>
          )}
          {selected && (
            <HrPanel
              key={selected.id}
              request={selected}
              onClose={() => setOpen(null)}
              onDone={(message) => {
                setOpen(null);
                setDone(message);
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
