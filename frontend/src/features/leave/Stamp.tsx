import type { LeaveRequest } from "../../api/types";
import { companyDay, dayAndMonth } from "../../components/format";

/** The ink stamp of a person's decision. Without a decision there is nothing to stamp. */
export function Stamp({ request }: { request: LeaveRequest }) {
  const { status, decision } = request;
  if (!decision || (status !== "approved" && status !== "rejected")) return null;
  return (
    <div
      className={`inline-block -rotate-3 rounded-lg border-2 p-0.5 text-center ${
        status === "approved" ? "border-approved text-approved" : "border-rejected text-rejected"
      }`}
    >
      <div className="rounded-sm border border-current px-3 py-1">
        <p className="text-base font-medium">{status === "approved" ? "Approved" : "Rejected"}</p>
        <p className="text-xs">
          {decision.decided_by.name}, {dayAndMonth(companyDay(decision.decided_at))}
        </p>
      </div>
    </div>
  );
}
