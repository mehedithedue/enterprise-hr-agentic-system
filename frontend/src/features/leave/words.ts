import type { LeaveRequest, LeaveType } from "../../api/types";
import { dayRange } from "../../components/format";

export const LEAVE_NAMES: Record<LeaveType, string> = {
  annual: "Annual leave",
  sick: "Sick leave",
  unpaid: "Unpaid leave",
};

export const days = (count: number, kind = "") =>
  `${count} ${kind && `${kind} `}${count === 1 ? "day" : "days"}`;

export const datesOf = (request: { start_date: string; end_date: string }) =>
  dayRange(request.start_date, request.end_date);

export const summaryOf = (request: LeaveRequest) =>
  `${LEAVE_NAMES[request.leave_type]}, ${days(request.working_days, "working")}`;

export function statusOf({ status, approver }: LeaveRequest): string {
  switch (status) {
    case "pending_approval":
      return `Waiting for ${approver?.name}`;
    case "submitted":
      return "Waiting for HR to choose who decides";
    case "approved":
      return "Approved";
    case "rejected":
      return "Rejected";
    case "withdrawn":
      return "Withdrawn";
    case "draft":
      return "Not sent";
  }
}

export const STATUS_COLOURS: Record<LeaveRequest["status"], string> = {
  draft: "text-ink-muted",
  submitted: "text-pending",
  pending_approval: "text-pending",
  approved: "text-approved",
  rejected: "text-rejected",
  withdrawn: "text-ink-muted",
};

/** After a decision. Uses the saved status, never the button that was pressed. */
export const decidedMessage = (request: LeaveRequest) =>
  `You ${request.status} ${request.requester.name}'s leave, ${datesOf(request)}.`;
