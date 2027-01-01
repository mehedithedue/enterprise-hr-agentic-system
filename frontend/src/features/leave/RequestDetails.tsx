import type { LeaveRequest } from "../../api/types";
import { datesOf } from "./words";

/** What the person who decides needs to know. */
export function RequestDetails({ request }: { request: LeaveRequest }) {
  return (
    <div className="space-y-2">
      <p className="font-medium">{datesOf(request)}</p>
      {request.replaces && (
        <p className="text-sm text-ink-secondary">Instead of {datesOf(request.replaces)}</p>
      )}
      {request.note && (
        <p className="text-sm break-words text-ink-secondary">Their note: {request.note}</p>
      )}
    </div>
  );
}
