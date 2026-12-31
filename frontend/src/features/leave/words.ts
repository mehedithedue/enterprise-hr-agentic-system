import type { LeaveType } from "../../api/types";

export const LEAVE_NAMES: Record<LeaveType, string> = {
  annual: "Annual leave",
  sick: "Sick leave",
  unpaid: "Unpaid leave",
};

export const days = (count: number, kind = "") =>
  `${count} ${kind && `${kind} `}${count === 1 ? "day" : "days"}`;
