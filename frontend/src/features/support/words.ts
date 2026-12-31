import type { TicketCategory, TicketStatus } from "../../api/types";

export const CATEGORIES: Record<TicketCategory, string> = {
  policy: "A policy",
  leave: "Leave",
  payroll: "Payroll",
  other: "Something else",
};

export const STATUSES: Record<TicketStatus, string> = {
  open: "Open",
  in_progress: "In progress",
  resolved: "Resolved",
};
